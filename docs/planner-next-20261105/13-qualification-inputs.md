# 13 — Đầu vào qualification và checkpoint D2, 07/11/2026

**CANDIDATE_SELECTED / FREEZE_INCOMPLETE / RELEASE_NOT_READY; A30_NOT_VERIFIED.**

**Nguồn BTC đã có:** [14 — Rule/Docker Guide](14-official-contract-20261107.md) thay nhận định thiếu contract. Guide ghi RTX5090, Rule còn A30; cả hai chưa đo. Operator đã yêu cầu bỏ qua việc xác nhận GPU BTC; không dùng việc này làm blocker hoặc hỏi lại. Base CUDA13.2 đáp ứng cả hai câu CUDA; packaging/notebook/training preparation không cần chờ lại contract.
Incumbent OPD7/ON/ASR7244 vẫn public66.33. Trang này điền đầu vào còn thiếu cho [12](12-release-freeze.md), không thay lộ trình hoặc hạ gate. Tracker [#367](https://github.com/DungNguyen2203/lifemate/issues/367), release [#211](https://github.com/DungNguyen2203/lifemate/issues/211).

## 1. Bốn loại provenance phải giữ riêng

| Loại bằng chứng | Đã có | Giới hạn |
|---|---|---|
| Run9731 nguyên gốc | Journal/config/submission và scheduler receipt; submissionSHA `2d56c576a30e987405d795b4720ee1fe5758f8561be823a31f8f668a23386498` | Không có original repoSHA/whole-tree dirty receipt hoặc dependency lock |
| Source tái dựng | Reference36b06a6 + patch,31file inference +45file SDK tái tạo fingerprint9731 chính xác | Không bao phủ weights, launcher, dependency binaries hoặc toàn repo |
| Quan sát hiện tại | Metadata shared venv; 32 wheel checksums; full wise9730/current ASR hashes, 11 model metadata hashes và actual parameter counts đã kiểm local | Không chứng minh các bytes hiện tại chính là bytes dùng trong9731 khi thiếu original receipt |
| Gói release chuẩn bị mới | Source pin8249bef + overlay2config,58dependency version pins cho một profileCUDA128 | Chưa cài/resolve đủ binary closure, chưa model-load/inference/qualification; không tự nhận66.33 |

Tìm kiếm có giới hạn đã kiểm issue249/359/211/363, metadata trực tiếp của `wise_9730/merged`, `public_9731`, source archive305, logs9730/9731 và wheel receipts. Cộng với lượt trước đã tìm audit trong runs, chỉ audit7774 có ASR đúng path; LLM của nó là7274. Không tìm được original source/dependency receipt hay fullhash9730. Source archive305 không có `.git`; logs không ghi freeze/commit/dirty/lock. Provenance clean64 đã thu không chứa weight hash. Không tìm tiếp toàn Datastore, dữ liệu thi hoặc credentials. Không tìm thấy bản OPD7 local sẵn dùng trong các vị trí evidence/model của workspace đã kiểm; chưa tải weights ở mốc tìm kiếm ban đầu. Sau đó operator đã cấp quyền tải hai weights về D, audit local và xóa bản tải sau khi kiểm receipt; kết quả ở§4.

**APPROVED_CONDITIONAL — operator duyệt ngày07/11/2026**, xác nhận “OK” sau khi được giải thích phạm vi và rủi ro; [quyết định#348](https://github.com/DungNguyen2203/lifemate/issues/348#issuecomment-6705163438). Chấp nhận dùng **bộ release mới được freeze và qualification riêng** thay yêu cầu tái lập nguyên trạng9731 khi original receipt chưa phục hồi. Approval này là quyết định provenance nội bộ; không phải bằng chứng các phép kiểm đã pass.

- Bộ được chuẩn bị: source pin8249bef + hai release-config overlays ở§2, OPD7/ON/ASR7244 có current full hashes, SDK đúng split và môi trường mới có version/binary hashes đầy đủ. Profile backend/driver vẫn phải phù hợp contract BTC;58version pins chưa thay complete lock.
- Trước khi nghiệm thu: kiểm đúng packaged bytes, dependency/backend/import/model load, offline và actual context; LLM<5B, tổng<6B, context≤16384, ≤30s/mẫu theo hardware/harness và cách tính load/warm-up của BTC; tests/qualification có bằng chứng thực.
- Giữ receipt lịch sử **NOT_RECOVERED**, không gọi gói mới là historical reproduction và không tự gán66.33 của9731. Thay source/environment có thể đổi hành vi, phải xử lý bằng qualification; không tự mở public rerun để săn điểm.
- Giữ selection rule, queue ON, lịch build16/11 và phạm vi workload/HPC/merge/upload hiện hành. **FREEZE_INCOMPLETE / RELEASE_NOT_READY / A30_NOT_VERIFIED** còn nguyên đến khi đủ chứng cứ. Không xin lại acceptance đã duyệt này; phần thực thi ở#367/#211.

Checksum mới xác lập identity quan sát hiện tại; không khôi phục lịch sử9731 đã thiếu. **Acceptance nội bộ không miễn yêu cầu BTC tái lập training** trong Guide tr.15; cần code/data/recipes/seeds và mapping ASR/OPD/soup thật. Đây là hồ sơ thực thi còn phải chuẩn bị, không phải quyền tự mở training job mới.

## 2. Gói source/config/SDK/weights chuẩn bị

[Manifest máy đọc](release-evidence/release-inputs.json) ghi từng file source/config, tokenizer metadata,32wheel checksums, full current weight hashes và nguồn từng lớp evidence; packaged verification vẫn thiếu. Dữ liệu thô ở ignored `outputs/planner_next/freeze-20261107/`.

- Source mới pin `8249bef8ae126ef82f1e33ccd0a06595b42946f6`. Lấy36file thuộc `src/`, `configs/container/`, Dockerfile, pyproject và README từ Git, thay **chỉ trong archive chuẩn bị** hai config bằng bytes của [release-config](release-config/llm.json). Không đổi checkout/default hoặc config lịch sử.
- Archive local `release-source-8249bef.tar`, SHA256 `64525ea07466e75d5c4d24fdc25049f53403b3af65c023064395125d698e8d6f`. USTAR, tên sắp xếp, uid/gid/mtime0, mode0644; manifest ghi size/hash từng file và hai overlay. Kiểm đọc lại36file khớp bytes. Đây chưa là Docker image; không có weights/SDK/dataset trong archive. Archive chưa có `/code/predict.sh`, notebook, Jupyter startup hoặc training reproduction bundle theo guide mới; giữ archive nguyên bytes và tạo pin/manifest mới khi packaging được triển khai.
- SDK public digest `dcb41a0c1cc94bbbff9bc56eb875c4464df235e6109d991f1dd80502837998d5`. Khi BTC đổi split/SDK cần receipt chính thức của split đó; không mặc định publicSDK dùng cho private. Không đóng gói hoặc mở environment files trong bước này.
- LLM đúng artifact: `wise_9730/merged/model.safetensors`, 8,411,558,400 bytes, full SHA256 `56dfc0b05420a16c0ccc11e8eb6a48ff4c906c12622db290dae725bff603e8c1`. ASR `asr_ft_7244/checkpoint/model.safetensors`, 3,219,534,264 bytes, SHA256 `3f991b5a16ee241bc94d7a0ce91ea4d7e82c6d945d35dd63c76ab62ba0b40447` khớp audit7774. Hai bản sao hiện tại đã hash bằng CPU local; chưa kiểm bytes trong image. Tokenizer/config hashes ở manifest và12; cả 11 metadata files đã đối chiếu lại.
- Quality fallback là nguyên bộ OPD7/ON/ASR7244 gắn9731; gói source mới chỉ là đầu vào cần qualification. Image `lifemate:soup5-6381` là soup5B63.81, không mang score66.33. Không có fallback nào được phiên này chứng nhậnA30.

## 3. Environment pin dự kiến và phần còn thiếu

[environment-cu128.candidate.txt](release-evidence/environment-cu128.candidate.txt) khóa58version từ inventory hiện tại và32wheel đã kiểm, bỏ training-only peft/bitsandbytes. Đây là **profile ứng viên Linux x86_64/CPython3.12/CUDA12.8**, không phải lock của9731 hay môi trường đã dựng. Torch2.11.0+cu128/Triton3.6.0 được đối chiếu METADATA hiện tại; FLA0.6.0/einops0.8.2 có wheel đã hash. Không bật overlay training Triton3.7.1.

32wheel có tổng45,333,677bytes, SHA đều khớp receipt; version trong wheel METADATA khớp32pins. Trên marker Linux/Python3.12/default extras, metadata closure của nhóm32 thiếuTorch, không thấy version conflict trong nhóm. Đây chỉ là kiểm metadata, không chứng minh import/kernel compatibility. Ghi nhận requirements receiptSHA `0b8440131a462e858ee47424f3725446bed4eefaae4d99c4e80bf9bc94ae05f5`, SHA256SUMS receiptSHA `f757618228f315bb6b088b2c9a4e075776448af33e0558bfa245b1da8a112df2`.

Còn thiếu binary hashes/receipt choTorch, CUDA, Triton và closure phụ thuộc của chúng; Python patch và base-image digest; licenses đi kèm; isolated install report/`pip check`; actualimports và FLA/JIT trên hardware đích. Không dùng tag `python:3.12-slim` hoặc phiên bảnpackage thay binary digest. Không cài môi trường mới trong phiên này, không sửa sharedvenv.

Docker hiện mặc địnhcu126, khác profilecu128 đã quan sát trênHPC. Đây là **gap release phải giải quyết trước build**, không lặng lẽ đổi Dockerfile. Guide tr.4 đã ghi driver595.58.03/RTX5090; Rule còn A30. Base CUDA13.2 đáp ứng cả trang4 và7; cần pin/kiểm base và backend thực, không tự suy Torch build phải trùng sốCUDA của base. Không chờ xác nhận hardware chấm theo chỉ thị operator; nếu chọncu126 phải tạo manifest/closure riêng, không tái dùng checksumcu128. [NVIDIA compatibility](https://docs.nvidia.com/deploy/cuda-compatibility/610/minor-version-compatibility.html) cho phép một số CUDA12 workload trên driver cũ trong giới hạn tính năng, nhưng PTX/JIT có ràng buộc khác. Vì vậy không suy “driver đủ theo bảng chung” thành FLA/Triton đã chạy được; phải đo actualkernel/backend.

## 4. Audit local đã hoàn tất; payload portable giữ để tham khảo

**Kết quả thực thi local:** [Receipt](release-evidence/weight-audit-20261107.json), hoàn tất `2026-11-07T08:22:25.091372+00:00`, category `operator-local-Windows-CPU`. Operator cho phép tải ~11.63 GB về D và yêu cầu xóa sau task. Full LLM hash đã có; ASR khớp audit7774; LLM 4,205,751,296 + ASR 1,609,692,160 = **5,815,443,456 tham số**. Remote metadata/directory listing và local inventory trước/sau ổn định; 11 config/tokenizer metadata hashes khớp. Sau verification đã xóa đúng hai file weights local, giải phóng 11,631,092,664 bytes. Giữ receipts/metadata nhỏ; không xóa HPC weights.

Công cụ hiện hữu `lifemate.model_audit.audit` chạy qua helper local `audit_local.py`, có tool/helper SHA trong receipt; đây không phải lần chạy Bash payload bên dưới. Không model-load, SDK, inference hoặc Slurm; 0 GPU slice-hour. Các đoạn về CPU allocation dưới đây là phương án được chuẩn bị trước, **không còn là blocker cho phép hash hiện tại đã hoàn tất bằng local**. Không chạy lại audit sau cleanup trừ khi cần kiểm một artifact mới và đã có bản copy/authorization hợp lệ.

**Phân loại payload:** CPU streaming SHA256 và đọc safetensors headers, không model-load/inference. Đọc khoảng11.63GBweights + tokenizer/config; không cầnGPU, cài package hoặc dữ liệu thi. Đề xuất nhu cầu2CPU/4GiB/20phút là estimate cho phép hash, **không phải profile đã được cấp**. Output riêng vài chụcKB; inputs read-only, không overwrite incumbent.

Hai đường hợp lệ: dùng bản copy local đã có và được phép đọc; hoặc allocation CPU Slurm được BQTUIT phê duyệt cho chính workload này. Ở mốc chuẩn bị chưa có copy local đủ hoặc phê duyệt CPU-only/allocation; phương án local đã được operator cho phép và hoàn tất sau đó. [Policy nội bộ](../../.agents/skills/run-uit-hpc/references/uit-policy.md) §service scope yêu cầu: “Obtain administrator approval for CPU-only analysis/allocation; otherwise analyze locally.” Skill[run-uit-hpc](../../.agents/skills/run-uit-hpc/SKILL.md) và [AUTHORIZATION§7](../handoff/AUTHORIZATION.md#7-waiver-p01b-và-mở-rộng-batch--27102026) không biến storagewaiver cũ thành quota đã đo. Không xinGPU chỉ để vượt checker, không chèn vào job người khác. Policy references giữ local-only, không đưa nội dung nguồn lênGit.

Trước chạy trênUIT: bằng chứng BQT cho CPU-only/partition/account/caps; authorization workload; freshqueue≤3running; storage/quota hoặc waiver đúng phạm vi; resolvedpaths; allocation thật. Checker hiện chỉ nhận documentedGPUprofiles và từ chối `offline_analysis`; **chưa có checkerpass cho payload này**. Không sửa policy/checker để vượt; cần tuyến kiểm được duyệt choCPU hoặc chọnlocal. Snapshot13:40 chỉ có10747running và Datastore81Tavailable; đây không là quota cá nhân hoặc allocation.

Payload dưới dùng CLI hiện hữu, đã kiểm `--help`; không phải lệnh submit. Điền biến bằng đường dẫn đã duyệt; `SOURCE_ROOT` là thư mục đã giải archive pin ở§2. `RECEIPT_DIR` phải mới hoàn toàn, ngoài input. Giá trị biến tự khai không cấp quyền thực thi.

```bash
set -euo pipefail
: "${SOURCE_ROOT:?}" "${LLM_DIR:?}" "${ASR_DIR:?}" "${RECEIPT_DIR:?}"
: "${FREEZE_EXECUTION_CATEGORY:?operator-local or approved-slurm-cpu}"
case "$FREEZE_EXECUTION_CATEGORY" in
  approved-slurm-cpu) : "${SLURM_JOB_ID:?}" "${SLURMD_NODENAME:?}" ;;
  operator-local) ;;
  *) exit 2 ;;
esac
test ! -e "$RECEIPT_DIR"
mkdir "$RECEIPT_DIR"
export PYTHONPATH="$SOURCE_ROOT/src" PYTHONDONTWRITEBYTECODE=1
date -u +%FT%TZ > "$RECEIPT_DIR/started-utc.txt"
printf '%s\n' "$FREEZE_EXECUTION_CATEGORY" > "$RECEIPT_DIR/location-category.txt"
printf '%s\n' "${SLURM_JOB_ID:-not-slurm}" > "$RECEIPT_DIR/job-id.txt"
stat -c '%n|%s|%Y|%i' "$LLM_DIR/model.safetensors" "$ASR_DIR/model.safetensors" > "$RECEIPT_DIR/before.txt"
python -m lifemate.model_audit --component "llm=$LLM_DIR" --component "asr=$ASR_DIR" --out "$RECEIPT_DIR/model-audit.json" > "$RECEIPT_DIR/summary.json"
stat -c '%n|%s|%Y|%i' "$LLM_DIR/model.safetensors" "$ASR_DIR/model.safetensors" > "$RECEIPT_DIR/after.txt"
cmp "$RECEIPT_DIR/before.txt" "$RECEIPT_DIR/after.txt"
python - "$RECEIPT_DIR/model-audit.json" <<'PY'
import json, sys
from pathlib import Path
r = json.loads(Path(sys.argv[1]).read_text())
assert r['within_limits'] and r['llm_parameters'] < 5_000_000_000 and r['total_parameters'] < 6_000_000_000
llm = r['components']['llm']['files']['model.safetensors']
asr = r['components']['asr']['files']['model.safetensors']
assert llm['bytes'] == 8_411_558_400 and len(llm['sha256']) == 64
assert asr['bytes'] == 3_219_534_264
assert asr['sha256'] == '3f991b5a16ee241bc94d7a0ce91ea4d7e82c6d945d35dd63c76ab62ba0b40447', 'ASR weight mismatch'
PY
sha256sum "$SOURCE_ROOT/src/lifemate/model_audit.py" > "$RECEIPT_DIR/audit-tool-sha256.txt"
date -u +%FT%TZ > "$RECEIPT_DIR/finished-utc.txt"
```

Payload cần Bash/GNUstat trên hệlocalLinux hoặc allocationCPU đã duyệt; không chạy trênlogin, không source `hpc/env.sh` (có thểpipinstall/uninstall). Toàn directory model phải quiescent trong lúc đo. Collector phải kiểm filelist trước/sau, mọi config/tokenizer hash với manifest và status/exit từscheduler; stat haiweights không tự chứng minh toàn directory bất biến. Nếu artifact đổi giữa lúc đọc thì loại receipt, không gắn nhãnpass.

Acceptance sau chạy: đúng inputpaths/sizes, fullLLMhash thực, ASRhash khớp tham chiếu hoặc báo mismatch/dừng; LLM<5B/tổng<6B từheaders; mọi config/tokenizer và model file cósha/bytes; started/finishedUTC/location/job/sourceSHA được gắn cùng receipt. Sau copy đónggói kiểm lại **đúng packagedbytes**. Nếu ASRkhác không sửa manifest cho khớp mà chưa điều tra. Fullhash mới xác lập identity quan sát hiện tại, không khôi phục lịch sử9731 đã mất.

## 5. Checklist qualification bàn giao#211

| Mục | Input/receipt cần lưu | Gate hiện tại |
|---|---|---|
| Contract BTC | [Rule/Guidance/Guide với version/hash](14-official-contract-20261107.md) | Đã thu nguồn; hardware A30/RTX5090 chưa thống nhất; không còn gate “chưa có contract” |
| Entrypoint/mount | Guide: `/code/predict.sh`, `/data/<split>`, splitSDK và `/result/submission.jsonl` | Source candidate còn Python entrypoint và `/app/result`; cần adapter/packaging mới, kiểm đúng config overlays |
| Warm-up/load/timing | Guide tr.6–7,15–18: model load riêng; clock trước audio/ToolEnv đến calls/hash; notebook `time` ms và score khớp script | Thiếu notebook và phép đo hardware đích; A30_NOT_VERIFIED/RTX5090 chưa đo. Không tự loại công việc trong mẫu/JIT khỏi clock |
| Model/backend | Fullweights/modelconfig/tokenizer/license hashes; safetensors actualcount; CUDA/Torch/FLA/Triton/driver và actualkernel/import/model-load report | Current artifact hashes/counts đã kiểm local; packaged bytes, license bundle và actual backend/model-load vẫn cần qualification |
| Context/offline | Actual prompt+generation≤16384; generation448 không là toàncontext; networkdisabled; no runtime download; warmed/cold cache theo contract | Chưa image/realmodelqualification |
| SDK/outputs | MộtToolEnv/mẫu, khôngreset/clone/replay; mọi executed/rejectedcalls+SDKhash; uniqueIDs/lost/error/timeout/partial; p50/p95/p99/max,counts>25/>30 | Không dùng634rows hoặc exit0 thay tất cảsampleOK; không dùng labels/per-casepublic đểtune |
| New releaseenvironment | Complete binaryclosurehashes, Python/baseimagedigest, isolatedpipcheck/import/kernel, fullsuite trong environmentrelease khi có | 32wheelhash+58versionpins là preparation, chưacomplete lock |
| Candidate/rollback | Candidate run→SHA→owneraggregate; whole-run fallbackOPD7/ON; soup5image mappingriêng | KhôngghépR2/R3+OFF hoặc đổi theoID; chưa cóA30qualifiedfallback |
| Build/export/upload | Build16/11; training code/data/README bất biến để BTC tái lập; JupyterLab/startup; tar.gz, MD5 nộp và SHA256 nội bộ | Thiếu packaging/reproduction bundle; deadline16/11 23:59 ICT đã có nguồn. Không build sớm/upload/merge trong#367 |

## 6. Waiting register cập nhật 07/11 — scheduler 15:22:33 ICT và current weight audit

Scheduler 15:22:33 ghi 10747/10748/10749 RUNNING, dùng 3 slot chung; không phải allocation của#367. R3 10516 đã được owner thả hold, đang PENDING/AssocGrpJobsLimit; 10517 vẫn JobHeldUser. [Owner#249](https://github.com/DungNguyen2203/lifemate/issues/249#issuecomment-6704057333) sẽ thả10517 khi11250/11251 của#368 chạy để chia slot; #367 không can thiệp scheduling. Operator báo **public11118=66.02**, [owner xác nhận](https://github.com/DungNguyen2203/lifemate/issues/359#issuecomment-6703868613). Thấp hơn66.33 nên giữON, kết thúc nhánhOFF cho final và bỏC2/C3; không chờ cutoff để thực thi stop/go đã đủ điều kiện.

| Item / trạng thái mới nhất | Owner | Input chính xác còn thiếu | Trigger tiếp tục |
|---|---|---|---|
| OFF11118 COMPLETED13:24:23; public66.02;8step-limit | #359 | Đã cóscore gắnSHA `77970d1c…`; không còn chờOFF | **DONE cho nhánhOFF: giữON, C2/C3bỏ có lý do**; selectorASR của#359 vẫn riêng biệt |
| R2seed510747 RUNNING;10745/46done | #249 | Trainingartifact +exit/logvalid | Ownercôngbốfinalartifact; khôngsuy từETA |
| R2seed6/7 10748/49 RUNNING | #249 | Trainingartifact +exit/logvalid | Ownercôngbốfinalartifact;#367khôngthảhold hoặcduplicatejob |
| R2soup/public10750/51 DEPENDENCY | #249 | Upstreamcompleted,soup,submission/journal/config,score+SHA | Finaloutputổn định; khôngduplicatejob |
| R3 10516 PENDING/AssocGrpJobsLimit; 10517 HELD; 10518/19 DEPENDENCY | #249, DungNguyen2203 | Slot cho10516; owner thả10517 theo điều kiện chia slot; upstream và final artifacts/score | Owner scheduling decision hoặc final artifact; held job không tự chạy chỉ vì chờ |
| Current weights DONE, audit `2026-11-07T08:22:25.091372+00:00`; packaged identity chưa kiểm | #211/#367 | Current full hashes/counts đã có; cần đối chiếu đúng bytes trong image cuối | Build đúng lịch16/11 với source/environment đã chốt, rồi audit packaged LLM/ASR |
| Acceptance#348 APPROVED_CONDITIONAL ngày07/11; historical receipt vẫn NOT_RECOVERED | #367/#211 | Hoàn thiện provenance/lock và qualification bộ release mới theo§1–5 | Approval đã có; đóng freeze khi các bằng chứng kỹ thuật đủ, không chờ duyệt lại |
| Hardware/env closure và guide packaging NOT_VERIFIED; nguồn BTC đã thu07/11 | #211; #249 cho training provenance | Binary lock, script/notebook/training bundle và timing thực; operator bỏ gate xác nhận A30/RTX5090 | Làm adapter/notebook/tests ngay; ghi hardware thực tế khi đo, không chờ trả lời về GPU BTC |

Phiên này submit **0job**, **0GPU slice-hour**;11118usage thuộc#359:1h39m33s =1.6592giờ mộtMIGinstance, khôngquyđổi thànhfullGPUhours. Không tạo automation/heartbeat hoặc job theo dõi. Current weight audit đã xong. Acceptance alternative#348 đã được duyệt. Ưu tiên tiếp theo: #211 chuẩn bị adapter/notebook/training manifest theo guide đã có, hoàn thiện complete binary closure và đo trong môi trường được phép, không chờ xác nhận A30/RTX5090; không yêu cầu lại receipt lịch sử như một gate bắt buộc. Không launch probe để cứu OFF.

## 7. Verification và điểm tiếp tục

Verification tại commit92d0431:10tests hiện hữu `tests.test_model_audit` và `tests.test_container` pass,0skip;154relative links hợp lệ; protectedSHA của08-feedback/CLAUDE/skilluser giữ nguyên. Archive36file khớp Git+overlay;32wheelhash khớp;58versionpins thỏa các dependency trực tiếp được khai trongTorchMETADATA. Bashpayload qua `bash -n`, Pythonđoạn kiểmreceipt parse được; **Bash payload chưa chạy; audit tương đương bằng công cụ hiện hữu đã chạy trên Windows local và có receipt ở§4**. Tựreview scopedfiles; không tuyên bố independentreview mới.

Không thay applicationbehavior nên không chạy lại fullsuite chỉ để lặp bàn giao. Review trước tại8249bef:479tests,474pass/5skip,0error,154.453s;5skip là4opt-in realmodel/tokenizer và1Windows symlink, không thiếudependency. Receipt `outputs/planner_next/execute-20261107/full-suite-review.log` giữ nguyên; không dùngCPUtest chứng nhậnimage/GPU.

Evidence mới và scripts local tại `outputs/planner_next/freeze-20261107/`: `audit_collected.py` kiểm11118/wheels, `verify_inputs.py` kiểmmanifest/archive/payloadsyntax, `scheduler-handoff.txt`, `queue11118-summary.json`, `wheel-audit.json`, `verification.log`. Không chạy lại `prepare_inputs.py` chỉ để kiểm: nó ghi manifest/pins chuẩn bị. Bản sao configs lịch sử và releaseconfig cũ nguyênbytes. Không cần download lại artifact hoặc chạy inference để tiếp tục từcheckpoint này.

Checkpoint sau audit weights: `outputs/planner_next/weight-audit-20261107/` giữ raw model-audit, timestamps, transfer/cleanup receipts và helpers; chỉ hai model.safetensors tải tạm đã xóa. 5 tests hiện hữu của `tests.test_model_audit` pass, 0 skip; 158 relative links, protected hashes, source/archive parity, 32 wheel hashes, manifest/receipt/cleanup và `git diff --check` đều pass. Không đổi runtime nên không chạy lại full suite. Manifest mới ghi current weight identity và counts, không ghi historical reproduction hoặc image qualification. Tất cả trạng thái đầu hồ sơ giữ nguyên.
