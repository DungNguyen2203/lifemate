# 17 — Review read-loss và workflow FTD, 07/11/2026

Tiếp [report15](15-quality-increment-20261107.md) và
[preregistration16](16-read-loss-experiment.md), HEAD đầu phiên `140e9eb`.
Scope #367 / draft PR #369, chỉ branch `codex/planner-improvements`.

## Kế hoạch thực hiện theo spec operator

Thực thi trực tiếp, không subagent/worktree. Thiết kế đã được operator giới hạn:
thêm orchestration `training/analyze_ftd.py`, tái dùng `compare_runs.compare` nguyên trạng
và taxonomy `postopd_audit.failure_class`; không viết evaluator hoặc thay gate.
Receipt JSON tùy chọn trỏ artifacts/configs và ghi metadata/completion có nguồn;
thiếu receipt vẫn tính full453, ghi UNKNOWN thay vì suy completion từ file.
Output JSON/Markdown chỉ aggregate; example diagnostics chỉ trong ignored outputs.

- [x] Review spans/offsets/causal shift/packing/optimizer, thêm CPU characterization
  trong `tests/test_read_target_loss.py`; chỉ sửa production khi tái hiện lỗi thật.
- [x] TDD `tests/test_analyze_ftd.py`: exact full IDs, score validity, incomplete/duplicate
  journal, compatibility, completion checksum, subsets/exposure, missing metadata,
  stable reads, no overwrite, authorized example diagnostics.
- [x] Chạy CLI trên 9121/9574, ghi NOT_FTD; final11312 chỉ khi có bằng chứng hoàn tất.
- [x] Synthetic chưa được giao: ghi dependency cụ thể dưới đây, không quét workspace owner.
- [x] Full suite, self-review tooling mới, report kết quả; commit/push ghi tại #367 cuối phiên;
  giữ draft PR. Không đổi STATE nếu model/score/selection không đổi.

Review focus: file có đủ dòng nhưng run chưa final; same-size wrong IDs; metadata thiếu
không được coi là matched; subset không che full-run mismatch; state đúng/calls khác
không chứng minh read-only hoặc observation-use failure.

Read-loss giữ **PREPARED_NOT_AUTHORIZED**. Không jobs, GPU, model weights, upload hoặc
schedule changes. Giữ nguyên normalization/arms/budget và historical reports15/16.

## A. Review mới đối với implementation tại140e9eb

Đây là review của session mới, độc lập với tự review của tác giả ở16; không phải review
con người hoặc subagent. **Không phát hiện defect chức năng của read-loss trong phạm vi
đã đăng ký. Không sửa `read_target_loss.py`, `train_planner.py` hoặc normalization.**
Tooling mới ở phầnB do cùng session viết và tự review.

| Mức | Finding / bằng chứng | Tái hiện và disposition |
|---|---|---|
| Không có defect | `read_target_loss.py:10`, `train_planner.py:60,86`: lấy structured call và catalog sau augmentation; serializer kiểm target chính xác | Tests rename/recovery/mixed calls; giữ nguyên. Rationale có tên/tag read không được chọn chỉ vì text |
| Không có defect | `read_target_loss.py:36`: offsets đầy đủ, monotonic coverage; overlap Unicode cùng ký tự được phép, crossing boundary/truncation bị từ chối | Fixtures Unicode, byte offsets chồng lấp, token qua biên, thiếu offsets; không âm thầm gán mask gần đúng |
| Không có defect | `train_planner.py:107,152,173`: mask theo span; logit `s-1` dự đoán token `s`; cộng mean từng target, không global token mean | Test packed/unpacked, gradient trên prompt/observations bằng0; end/write/stop/rationale không nhân2 |
| Không có defect | `prepare_planner_data.py:67` bỏ `no_target_steps`; `train_planner.py:346,353` kiểm offset IDs bằng old encoding; `:620` chặn mode/KD/OPD/extra-records/rationale weight không hỗ trợ | Giữ default1; không thêm scheme padding/ignore-index mà trainer này không dùng. Tập không còn target nào là outside recipe, không suy thành valid training |
| P2 coverage gap | Tests cũ kiểm builder/packing/loss nhưng CLI mock toàn `train`, chưa chứng minh dây nối encode→optimizer | Thêm `tests/test_read_target_loss.py:165` chạy vòng train thật với tokenizer và model đồ chơi CPU; kiểm gradient trước clip, final partial accumulation và AdamW update với reference độc lập. Không tải model/PEFT |
| P2 diễn giải evidence | Report15 nói “source fingerprints khác”; header journal thực tế chỉ chứa composite hash (`src/lifemate/models.py:52`, `checkpoint.py:12`) | 9121/9574 khác model path đã đủ làm fingerprint khác. Chưa có source digest riêng để kết luận source code thay đổi; report17 và workflow ghi **UNKNOWN**. Giữ snapshot lịch sử, không khẳng định source bằng nhau |

Vòng optimizer hiện hữu chia mỗi chain loss cho `grad_accum=8`; `step_flags` đếm targets,
flush khi đủ8 hoặc cuối epoch. Có thể overshoot8 hoặc flush ít hơn8, vẫn chia8; đây là
hành vi nền **giống cả hai arm**, không được đổi trong increment. Clip global norm1 trước
AdamW (`train_planner.py:435–460`), weight_decay0. Test mới kiểm cả bước flush3targets/8;
packing nhiều targets đã có test riêng. Model đồ chơi không chứng minh backend/GPU fit.

### Objective và causal claim

Với chain C, target j dài n_j, CE token ℓ_jt(θ), mask r_jt∈{0,1}, multiplier w:

```text
L_C(w) = Σ[j in C] (1/n_j) Σ[t=1..n_j] [1 + (w−1) r_jt] ℓ_jt(θ)
J_update(w) = (1/A) Σ[C accumulated before step] L_C(w), A=grad_accum
∇J(w) = G_nonread + w G_read = ∇J(1) + (w−1) G_read
```

Các G đã gồm hệ số1/n_j và1/A. Đẳng thức so sánh ở cùng θ, batch và randomness;
sau update hai trajectory có thể khác. Tại fixed logits, L2=L1+read contribution≥L1;
không có công thức tăng19% từ tỷ lệ token19%. Các token có CE/gradient khác nhau,
target có độ dài khác nhau, gradient có thể đổi hướng hoặc triệt tiêu nhau.

Ví dụ CPU tất định trong `test_read_fraction_does_not_determine_loss_or_gradient_scale`:
hai target-token, một read (50% token), θ=0:

| CE(read,other) | L1 | L2 | L2/L1 | ∇L1 | ∇L2 |
|---|---:|---:|---:|---|---|
| (1+θ0, 4−2θ1) |2.5|3.0|1.2|(0.5,−1)|(1,−1)|
| (4+θ0, 1−2θ1) |2.5|4.5|1.8|(0.5,−1)|(1,−1)|

Read coefficient gấp2; non-read coefficient và denominator giữ nguyên. Gradient norm ở
ví dụ tăng khoảng26.5%, không50%; hướng cũng đổi. AdamW dùng moments theo tọa độ vàε;
clipping tác động lên gradient đã cộng. Ngay một bước AdamW có thể gần như bằng nhau khi
dấu các tọa độ giống nhau. Không đồng nhất weighted CE với tăng learning rate; cũng không
suy gradient norm luôn tăng. Accumulation/clip/scheduler giữ cùng cấu hình không làm hiệu
ứng scale biến mất, nhưng giúp hai arm so đúng intervention đã đăng ký.

1. **Implementation khớp intervention16:** toàn read-call block×2, original per-target
   denominator, các token khác×1. Không đổi scientific specification.
2. **Control1 versus read2** hỗ trợ ước lượng hiệu ứng tổng thể của recipe weighting này
   khi inputs/source/seeds/soup/eval được matched. Bao gồm relative emphasis và mọi scale/
   clipping/optimizer interaction. Hai seed + hai soup không xác lập uncertainty trên seed
   population; bootstrap453 là sample uncertainty theo protocol, exploratory do exposure.
3. Claim hẹp “gain chỉ do emphasis, không do scale” cần thiết kế/control khác được đăng ký
   riêng trước kết quả. Chia cho tổngweights sẽ là objective mới, còn đổi chuẩn hóa từng
   target đổi cả đóng góp giữa targets. **Không cần các thay đổi đó để hiểu experiment16**;
   không thêm arm/budget, không sửa preregistration hoặc tự cho phép execution.

3.8784 điểm loss trong audit801 thuộc configuration khác, không phải gain public dự báo.

## B. Workflow dùng ngay khi có final

`training/analyze_ftd.py` gọi nguyên `compare_runs.load_scores/compare`; bootstrap10,000,
seed20261029 và CI90 không đổi. `compare_runs --ids` không bị sửa. Expected manifest là
full JSON array hoặc `split.json["dev"]`, mặc định453; phải khớp **đúng tập** ở cả hai run
trước lọc subset. Duplicate/null/NaN/infinity/out-of-range/missing rows bị lỗi, không lấy
giao. Nếu có predictions/journal, kiểm start/terminal duy nhất, embedded ID, calls/hash
parity, finite nonnegative timing; terminal error/timeout vẫn được báo riêng.

Receipt optional ghi paths tương đối với receipt hoặc absolute. Ví dụ schema (placeholders
phải thay bằng evidence thật; thiếu metadata thì bỏ field, không tự điền):

```json
{
  "artifacts": {
    "predictions": "run/predictions.jsonl",
    "journal": "run/journal.jsonl",
    "asr_config": "asr.json",
    "llm_config": "llm.json"
  },
  "sha256": {"predictions": "<actual-sha256>"},
  "completion": {
    "status": "completed",
    "observed_at": "<ISO-8601-with-timezone>",
    "evidence": "<owner-final-receipt-or-scheduler-evidence>",
    "eval_sha256": "<actual-eval-sha256>"
  },
  "metadata": {
    "source": "<source-commit-and-diff-identity>",
    "evaluator": "<evaluator-identity>",
    "sdk": "<SDK-identity>",
    "training_seeds": [20261027, 20261028],
    "recipe": "<actual-recipe-and-soup-lineage>",
    "evidence": "<source-of-metadata>"
  }
}
```

Config differences được ghi đầy đủ; riêng LLM `repo` khác là expected model location
difference, không che mất giá trị. ASR/decoder/config/source/seed/recipe thiếu hoặc lệch
được báo UNKNOWN/DIFFERENT. Config equality không chứng nhận runtime overrides hoặc
model bytes. Completion là **REPORTED_COMPLETE** khi receipt có timestamp/evidence và
eval checksum khớp; đầy đủ file/journal đơn thuần vẫn **UNKNOWN**, không tự đoán final.
Hashes được kiểm lại cuối phân tích để phát hiện input đổi; không chứng minh producer đã dừng.

Lệnh PowerShell tối thiểu (thay `$studentEval` bằng file owner đã giao, không phải lệnh job):

```powershell
$env:PYTHONPATH='src'
$base='outputs/planner_next/quality-increment-20261107'
$studentEval='<completed-student-directory>/eval.json'
.\.venv\Scripts\python.exe -X utf8 training/analyze_ftd.py `
  --a "$base/e2e_9121/eval.json" --b $studentEval `
  --expected-ids "$base/rest453-split.json" `
  --a-manifest outputs/planner_next/review-ftd-20261107/run-9121.json `
  --out outputs/planner_next/review-ftd-20261107/ftd-11312-final
```

Thêm `--b-manifest <student-receipt.json>` khi có. Bỏ manifest không chặn full453;
metadata/completion chưa có sẽ hiện UNKNOWN. Output directory phải mới. Output gồm
`result.json` (inputs SHA256/bytes/mtime/observed time, tool hashes/Python, provenance,
full/subset comparisons, compatibility, gate) và `report.md` ngắn.

Thêm `--subset <named-subset.json>` nhiều lần, schema
`{"name":"t40","ids":["<actual-id>"],"exposure":"labeler-selection-used","evidence":"<owner-comment>"}`.
Không có manifests t120/t183c/rd thì không tính subgroup và không gọi tập nào untouched.
Subset thiếu exposure mặc định UNKNOWN. Numerical screen Δ≥2/P≥0.8 báo từng nhóm riêng;
**UNRESOLVED_OWNER_PRIMARY** luôn giữ cho gate#368 chưa được owner giải nghĩa. Tool không
chọn primary từ scores và không promote candidate. Khi owner đưa protocol đã chốt trước
kết quả, diễn giải theo evidence đó riêng; không sửa threshold hồi cứu.

Example diagnostics optional: thêm `--records <train.jsonl> --catalog <train_tools_catalog.json>
--evidence-scope development`. Chỉ nhận IDs `train_*`, output bắt buộc ignored trong repo.
`examples.jsonl` giữ changed IDs/deltas/categories; `result.json` chỉ aggregate transitions.
Tái dùng taxonomy có sẵn, đổi nhãn state-match thành “calls differ; read-only cause unproven”.
Thiếu prediction/hash_match ghi unknown; không suy observation-use từ mismatch, không replay
SDK và không cộng categories thành recoverable score. Không dùng public/private evidence.

### Tooling verification — NOT_FTD

Output thật, source cuối: `outputs/planner_next/review-ftd-20261107/not-ftd-9121-9574-reviewed/`.
CLI chạy trên historical#320, không khám phá gain mới: **453 mẫu,62.38→63.17,Δ+0.79,
CI90[−1.92,3.50],P0.684,W/L/T54/48/351**;102changed examples trong ignored output.
Completion dựa receipt `completed-runs.txt` đã thu; cả hai journal đủ453 terminals/parity.
ASR config giống nhau, LLM chỉ khác model path; source/evaluator/SDK/seed parity chưa đủ
receipt nên compatibility **INCOMPLETE**, không gọi synthetic causal gain. Không có subset
manifests, không tự tạo t120/t183c. Input outputs cũ và audit incumbent không chạy lại.

## C. Synthetic và waiting register

`outputs/duy-frontier-20261107/` không có trong checkout lúc kiểm; #368 chưa giao exact
record/catalog/ancestry files được phép. **Không audit synthetic**, không quét remote runs
hoặc workspace private.2518 là owner-reported, không phải actual count đã kiểm trong phiên.
Request cũ [#368 comment6706087782](https://github.com/DungNguyen2203/lifemate/issues/368#issuecomment-6706087782)
vẫn chưa được trả lời. Tối thiểu còn cần JSONL2518 thực dùng và catalog tương ứng; manifest
record→parent/base train801 + few-shot IDs, hashes/recipe/seeds; subset IDs/exposure và
gate interpretation như request cũ. Không cần environment/weights hoặc job mới.

Khi artifacts được giao mới có thể kiểm duplicates/repeated requests/lineage/tool schemas/
sequence coverage/truncation. Variants cùng parent phải coi dependent. Schema validity
không chứng minh semantic correctness hoặc execution success; không sửa dataset owner.

| Dependency | Snapshot và evidence | Next action |
|---|---|---|
|FTD#368|07/11 **19:39:18ICT**: sacct11309/10/11/12 đềuPENDING; e2e_11312 path chưa tồn tại. `ftd-status.txt`|Thu final11312/replacement có mapping, eval/predictions/journal/configs; chạy full453 ngay, không chờ subsets |
|Synthetic/subsets/gate#368|Issue comments đọc đầu phiên chưa có trả lời request cũ; local root không có|Owner giao exact artifacts/receipts; chỉ lineage/subgroup/gate claim chờ thêm, không chặn full453 |
|OPD#249|Owner comment07/11 **19:30ICT**: soup11353→public11354; chưa owner-reported final mới trong snapshot đọc|Owner tiếp tục; không đổi scheduler hoặc takeover |
|ASR#359|Comment mới nhất đã đọc giữ queueON66.33; selector còn chờ measured result|Đọc result owner khi có; không coi oracle là achieved gain |
|Read-loss#367|PREPARED_NOT_AUTHORIZED, review không thay quyền|Giữ chuẩn bị; không chạy workload hoặc xin approval ngân sách trong increment này |

Không có student/public score mới hoặc submission mới; incumbent OPD7/ON/ASR7244 public66.33
do owner báo vẫn giữ. Không cập nhật STATE vì established model/score/selection không đổi.

## Verification

Raw logs/receipts trong `outputs/planner_next/review-ftd-20261107/` (ignored).
TDD workflow: import feature chưa tồn tại→GREEN; regression metadata/config rỗng và embedded-ID
sai được thấy RED rồi sửa. Input-change checksum, absent completion, partial errors,
subset/exposure, scope privacy và overwrite có fixtures.30focused tests đạt, không skip.
Test harness integration ban đầu lỗi do mock `sys.modules` xóa lazy torch imports; đã sửa
boundary mock chỉ restore hai module keys, không thay trainer hoặc cài dependency.

Full suite ban đầu **514 tests =509 pass +5 skip,0failures/errors,184.431s,exit0**.
Self-review cuối phát hiện empty configs có thể được báo MATCH_CONFIG; thêm regression
RED và sửa thành UNKNOWN/INCOMPLETE. **Suite cuối515tests =510pass +5skip,
0failures/errors,206.345s,exit0**, log `full-suite-final.log`.
Skips:3real-model smoke (ASR/history/LLM),1real-tokenizer opt-in,1Windows symlink.
Test tích hợp mới không skip. Không repeat suite sau documentation-only edits.

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -t . -v
```

Self-review cuối tooling: full validation trước subset/bootstrap, không conflation
data-validity/completion/compatibility/gate; SHA input/tooling và timestamp có thật;
không overwrite, không raw example output vào tracked files. `git diff --check` và
compile3Python files đạt. Scope commit chỉ4files: `training/analyze_ftd.py`,
`tests/test_analyze_ftd.py`, `tests/test_read_target_loss.py`, report17.
Không sửa user files, reports15/16, STATE, evaluator hoặc inference. Không independent
review cho codeB mới do operator cấm subagent; fresh review codeA tách khỏi self-reviewB.
Dependency đã [gom tại#368](https://github.com/DungNguyen2203/lifemate/issues/368#issuecomment-6707230802).
