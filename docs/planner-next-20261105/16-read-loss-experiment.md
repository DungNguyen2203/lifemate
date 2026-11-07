# 16 — Read-target loss ×2: continuation ngày 07/11/2026

Tiếp [report15](15-quality-increment-20261107.md), source nền `80a9011`, #367 / PR #369.
Operator cho phép chuẩn bị implementation và CPU tests, **không submit training**.

## Thiết kế và kế hoạch thực thi

- [x] Refresh chỉ comments/scheduler có thể đổi. Snapshot18:41:51ICT:11312,10751,10519,
  11262 vẫn pending; không final mới. Không có câu trả lời mới về gate/lineage FTD hoặc mapping9911.
- [x] Đọc trainer: mỗi example một next-call/stop; packing giữ span mỗi target;
  loss hiện tại là tổng mean của từng target, không mean toàn chain. Giữ chuẩn hóa này.
- [x] TDD helper `training/read_target_loss.py` và integration `training/train_planner.py`.
  Chỉ `--read-loss-weight 2` bật; default1 giữ đường encode/loss cũ.
- [x] CPU fixtures: exact loss+gradient, rationale/write/stop, mixed multi-call, augmentation,
  offsets qua biên, Unicode, truncation, masked prompt/context, packing; kiểm CLI fail closed.
- [x] Preflight dữ liệu801 bằng tokenizer local đã có, cả hai seed, so tokens/chains/control.
- [x] Full suite và self-review; chốt spec/control/budget. Kết quả commit/push được ghi trong #367;
  PR #369 tiếp tục giữ draft.

Mask dựa **structured gold calls + catalog sau augmentation**, không tìm tên tool trong rationale
hoặc parse output bằng regex. Xác minh target text bằng serializer đang dùng. Trong mỗi read call,
toàn bộ block từ `<tool_call>` đến hết `</tool_call>` được nhân2: tool name, argument keys/values,
JSON/XML delimiters và whitespace nội bộ. Rationale, THINK_END, whitespace giữa blocks,
write/ask/stop và token turn-end `<|im_end|>` giữ1. Helper hỗ trợ nhiều block mixed kinds;
builder hiện tại vẫn một call/example, không đổi trajectory.

Fast-tokenizer offsets ánh xạ full target một lần, không tokenize riêng từng đoạn rồi nối.
Token cắt qua biên read/non-read phải lỗi; không tự nhân2 token rationale. Truncation/offset thiếu
phải lỗi; max-chain filter cũ vẫn bỏ cả chain, không cắt target. Prompt/observations nằm ngoài
supervised spans nên không có loss/mask; trainer này không padding hoặc dùng -100 bên trong spans.
Không thêm ignore-label/padding scheme mới. Không cho phối hợp option mới với KD/OPD, extra-records
hoặc rationale-weight khác1 trong thí nghiệm này.

Mẫu số mỗi target vẫn là số token target **gốc**, kể cả rationale và turn-end; không chia tổng weights.
Optimizer/batches/steps/seed/data order không đổi. Multiplier1 không sinh metadata/mask mới.
Chọn metadata có cấu trúc vì parse target dễ nhầm tool tags trong args/rationale; không đổi
serializer hoặc inference để tiện tạo mask. Nếu preflight không chứng minh mask trung thực thì
dừng option, không lén thay biên hoặc bỏ ca khó.

## Kết quả refresh và quyết định control

[Scope triển khai](https://github.com/DungNguyen2203/lifemate/issues/367#issuecomment-6706466891)
đăng ký trước khi sửa code. Bằng chứng mới nằm cùng namespace ignored report15:
`continuation-scheduler.txt`, `readloss-baseline-recipe.txt`, `readloss-input-paths.txt`.

FTD **CANNOT_EVALUATE — thiếu final11312**, không có điểm/CI/P/W-L mới. Owner chưa trả lời
primary gate, subset manifests hoặc exposure history; không tự chọn cách diễn giải gate.
Khi có eval/predictions/journal/configs hoàn chỉnh, chạy full453 developmental comparison ngay,
**không chờ subset manifests**. Thiếu manifests chỉ chặn subgroup/clean-lineage claims.
Baseline9121/62.38/ASR6462 đã thu ở report15; không chạy lại comparison9574 để tạo hoạt động.
Không có public candidate/selector mới; mapping9911 vẫn chưa được owner giải thích.

Đã đọc đúng dòng recipe của8326/8504, không đọc workspace code của owner hoặc quét runs.
Hai run historical có3006/2988examples, source rootslifemate223/lifemate227;
sacct xác nhận normal2g35,8CPU/64G,elapsed1:57:36/1:55:46.
File `wise_9110/merged/wise_ft.json` không có tại path kiểm tra; không suy weights đã mất hoặc
tiếp tục provenance archaeology. Soup8326+8504→9110 vẫn là mapping owner công bố ở#320.

**Recipe có thể dựng trên source hiện tại; chưa chứng minh tái lập numerical historical baseline.**
Vì vậy cần **contemporary control 2seed** cùng source/caches/data với candidate2seed;
9121 chỉ là historical reference, không thay control mới. Không giữ ngân sách6h cũ bằng cách
âm thầm bỏ control. [Đã đăng ký quyết định/budget trước kết quả](https://github.com/DungNguyen2203/lifemate/issues/367#issuecomment-6706553762).

## Một experiment duy nhất: control1 versus read2

**Status: PREPARED_NOT_AUTHORIZED.** Chủ trì và executor đề xuất: DungTruong1610 + Codex trong#367,
không giao cho Duy hoặc sửa#368. Khác công việc được công bố:#368 thêm synthetic,
#249 OPD/seeds,#359 ASRselector; chưa có owner mô tả một paired read-target-loss experiment.
Phải đối chiếu owner updates trước đặt lịch; nếu đã có phép thử tương đương thì thu kết quả, không duplicate.

### Source/config/data đóng băng

Cả4train +2soup +2eval dùng cùng commit chứa report16 và implementation sau `80a9011`,
ghi full commit/diff/config hashes trong receipt trước submit. Không dùng main tự cập nhật hoặc
chép code owner. Không sửa default của run hiện hữu.

Base `Qwen/Qwen3.5-4B@851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a`, bf16 text-only,
LoRA rank16/alpha32/dropout0.05; cùng target modules đang có trong train_planner.
Config `configs/llm-qwen35-4b-think0.json` SHA256
`1d0ce05fe660ec86ded4cb144bd328279c2f5ea94e84864a02b3c29e7ce4b6a8`.
Effective train promptv3 được truyền qua CLI như recipe gốc; không sửa config defaultv1 trong file.
Tokenizer local hiện có từ receipt trước; không download weights hoặc tokenizer mới.

Input identity thu local và dùng cho **cả hai arm**, đường dẫn remote đọc-only dưới
`/datastore/hangdv/lifemate/`:

| Input | SHA256 |
|---|---|
|`data/train/train.jsonl`|`24c42c79fbe8db932fe9817d041c0d0ca422ac8177b413cc1be0cda1fd8941a8`|
|`data/train/train_tools_catalog.json`|`a994984bb580d7e0d60166641858901d428549682ba3614dbf9269037a33cce0`|
|`data/app_holdout10/split.json` train801|`03ac855e421e80eae5cd2a676d41856cec041849398635369832c1c7a4ab9cb4`|
|`data/app_holdout10_rest453/split.json` eval453|`61874492f96cb601f483ed72dabe8e39f0fd74ada7b500a91f4069cab7fc22d6`|
|`data/crossfit_transcripts.json`|`23a7cd0e293bf52dcd03bf03aa6b97b8478bfaf69ddabf927962a5a88b90e600`|
|`runs/asr_dev_v2/transcripts.json`|`bbdad9dd21ad8dfc990a84d29e02442109308d762ca4ff482c876114638d75d5`|
|`runs/synth_7910/rationales.json`|`f1fb592257f820adb66a2c40b73bec1b64e4ecb4051a6a18d4bce3df984995cf`|

Train builder chỉ lấy IDs thuộc801; transcripts/rationales có thể chứa IDs khác nhưng không lấy
eval453 làm targets. Không gọi study sạch mọi thành phần: teacher rationale/ASR exposure lịch sử
chưa được chứng minh sạch, dù hai arm dùng cùng inputs. Không đọc environment trực tiếp.

### Recipe và trình tự cố định

Train arguments chung, `train_planner.py train`, không phải lệnh submit:

```text
--epochs 2 --lr 0.0002 --rank 16 --lora-alpha 32
--grad-accum 8 --warmup-steps 20 --noisy-fraction 0.7
--rationale-weight 1 --prompt-version v3 --target-format xml
--rename-prob 0.3 --shuffle-tools --drop-app-prob 0.3 --recovery-prob 0.15
--rationale-max-step 0 --think-max-step 0 --ckpt-min-tokens 0 --no-merge
```

`--data-root`, `--split-file`, `--config`, hai `--transcripts`, `--rationales` trỏ đúng identity
trên. Các augmentation còn lại0, khôngKD/OPD/extra records, khôngmax-chain filter hoặc limit,
không probe/save-every-epoch. AdamW weight_decay0,clip1,warmup/linear schedule giữ code hiện tại.
`--no-merge` chung để giữ adapter cho soup; không làm đổi optimizer/data/updates.

| Arm | Seed | Khác biệt duy nhất | Output leaf đề xuất |
|---|---:|---|---|
|control1|20261027|`--read-loss-weight 1`|`control1/s27/adapter`|
|control1|20261028|`--read-loss-weight 1`|`control1/s28/adapter`|
|read2|20261027|`--read-loss-weight 2`|`read2/s27/adapter`|
|read2|20261028|`--read-loss-weight 2`|`read2/s28/adapter`|

Namespace mới do#367 sở hữu đề xuất:`/datastore/hangdv/lifemate367/readloss-20261107/`;
chưa tạo/chưa ghi. Nếu tồn tại phải chọn suffix mới trướcfreeze, không overwrite.
Job names `DungTruong1610_367_readloss_<arm>_<step>`; jobID ghi issue khi thực sự được cấp phép.
Chỉ1job của thí nghiệm chạy tại một thời điểm để tránh chiếm nhiều slot của nhóm; tổng nhóm≤3.

Hai soup độc lập bằng `training/wise_ft.py --alpha 1`: control chỉ gộp s27+s28 củacontrol,
read2 chỉ gộp hai adapter read2. Không trộn arms/seeds từ model khác, không sweepalpha/multiplier.
Mỗi soup eval đúng453 qua existing `hpc/e2e_dev.sbatch`, cùng ASR6462 và LLM config9121
ngoài đường weights; v3/think0=64/greedy448/retry1/ON,30s/sample. SDK/evaluator/source/hash
giống nhau giữa arms. Freeze predictions trước scoring; một ToolEnv/sample/run, không replay/reset.

### Đánh giá và stop/go đã định nghĩa trước execution

**Không có tập local untouched được xác lập.** Giữ nguyên split453, coi full453 là primary
**exploratory screen**, không đổi tên nó thành clean confirmation hoặc tự lấy phần bù t183c/t120.
Đây là làm rõ đề xuất report15 trước bất kỳ kết quả read-loss nào; không thay gate của#368.

So contemporary control1 versus read2 bằng compare_runs (10,000paired bootstrap,
seed20261029), đầy đủ cùng453IDs. Báo absolute scores,Δ,CI90,P,W/L/T; per-seed training losses
chỉ là diagnostic, không tăngn từ2seed thành906sample. Primary result là hai soup.

- Go để **xem xét** bước xác nhận tiếp: Δ≥2 và P≥0.8, không thêm timeout/SDK error so control,
  khôngsample>30s, đủ artifact/lineage/source parity. Gate số giữ như đề xuất đã đăng ký;
  chỉ được gọi `PASS_EXPLORATORY`, không clean-confirmed gain.
- Δ<2 hoặc P<0.8 hoặc guard fail: dừng read-loss, báo regression; không quétmultiplier,
  thêmseed/epoch/data để cứu kết quả. Input mismatch/partial output/OOM/time-limit là
  `CANNOT_EVALUATE`/technical failure, không gán score0 hay gọi student kém.
- Khi có kết quả, phân tích improved/regressed IDs **chỉ trên train/dev đã đánh dấu**;
  dùng heuristic read mismatch và SDK/ASR errors riêng, không cộng categories chồng lấp.
- Public là bước khác: sau một quyết định full1545 riêng và freeze candidate, một aggregate public
  có thể xác nhận điểm thi đấu. Không nằm trong13h, không upload tự động, khôngper-ID tuning.
  Public promotion vẫn cao nhất hợp lệ; không áp gate+2 ở portal.

### Tài nguyên và quyền còn thiếu

| Công đoạn | Số job | Profile đề xuất | Giới hạn mỗi job | Tổng trần |
|---|---:|---|---:|---:|
|Train2seed×2arm|4|normal,1×2g.35gb,8CPU/64G|2.5h|10normal-sliceh|
|Soup từngarm|2|small,1×1g.18gb,4CPU/40G|0.25h|0.5small-sliceh|
|Eval453 từngsoup|2|normal,1×2g.35gb,4CPU/40G|1.25h|2.5normal-sliceh|

**Tổng8jobs,13slice-hours** =12.5normal+0.5small; chạy nối tiếp theo dependencies,
không hiểu13h là thời gian chờ hoặc cam kết wallclock. Dự toán có control mới; thay estimate≤6h cũ.
Historical train khoảng1.96h/seed làm cơ sở cho2.5h; eval9121 khoảng54phút làm cơ sở75phút.
Soup15phút là trần dự toán, chưa đo run mới. Không có quyền retry ngoài budget hoặc hủy jobs owner.

**Cần operator duyệt workload8job/13sliceh và tính exploratory của full453 trước submit.**
Quyền local implementation/tests đã có, không xin lại. Chưa thực hiện live quota/allocation readiness
cho workload này. Sau approval vẫn phải kiểm exact inputs/code on server, base cache offline,
slot/queue, quota/Datastore, checker trong caps, model/backend fit trong allocation hợp lệ.
Không tăng profile/giờ hoặc đổi shared environment để vượt failure; báo lại concrete blocker.
Các yêu cầu này không biến thiếu quyền hiện tại thành `READY`.

## Bằng chứng CPU của implementation

Preflight hoàn tất **07/11 18:50:41 ICT**, dùng tokenizer hiện có offline, không tải/load weights:

| Seed | Examples | Chains | Target tokens | Read tokens | Optimizer steps epoch1/2 | Max chain |
|---|---:|---:|---:|---:|---|---:|
|20261027|3006|990|123409|23518 (19.06%)|315 /316|9569|
|20261028|2988|972|122271|23324 (19.08%)|319 /317|9554|

Hai seed đều0skipped-over-budget, không boundary/truncation error; control vàread2 giống từng
example/token/chain/order/step flag. Chỉ read mask/loss khác. Example counts khớp historical recipes,
**không đủ để suy weights/score sẽ tái lập**. Đây là lý do vẫn giữ contemporarycontrol.
Chain-token SHA seed27 `00c1a6ef7840df91297d4a9712cca28bba1d250986008a183511d49b2febbfa3`;
seed28 `8b084fdf03e86f5098d820d96422bf9ae7066759e1ee1f5234786f2d4276b375`.
Read fraction là tỷ lệ target tokens, không tỷ lệ recoverable score.

Các receipt dưới `outputs/planner_next/quality-increment-20261107/`:

- `readloss_preflight.py`, `readloss-preflight.json`, `readloss-preflight.log`: kiểm toàn train801,
  cả2seed, tokenizer/config/input SHA và chain identities. Không chạy SDK, không dùng labels453.
- `readloss-red.log`, `readloss-green.log`: TDD10tests mới; test import helper độc lập phát hiện
  ModuleNotFoundError, đã sửa và giữ `readloss-import-red.log` làm bằng chứng.
- `readloss-focused.log`:26tests gồm trainer cũ và các tests mới ban đầu đều đạt.
- `readloss-full-suite-final.log`: full suite cuối cho source/tests hiện tại; kết quả ghi dưới.

Tự review theo `code-review-4eyes`: kiểm default path không đổi, post-augmentation kind,
không leak label vào inference, mask/causal shift và denominator đúng, no-target steps không
được đưa lại vào loss, KD/OPD không bị bật weighting, scope không chạm owner files.
Không independent review/subagent. Chưa chứng minh GPU timing/fit hoặc scoregain.

Full suite cuối: **494 tests, 489 pass, 5 skip, không failure/error, 58.018 giây**, exit code 0.
Năm skip gồm bốn kiểm tra model/tokenizer cần bật riêng và một kiểm tra symlink không được
Windows cho phép. Mười test mới đều chạy và pass; preflight tokenizer thật ở trên là kiểm tra
riêng, không thay cho real-model smoke hoặc timing trên GPU. Không rerun suite sau sửa docs.

Lệnh tests đã chạy trong venv hiện có:

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -X utf8 -m unittest tests.test_read_target_loss tests.test_planner_training -v
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -t . -v
```

Không chạy lại audit incumbent/weights/compare_runs đã hoàn tất. Không đổi STATE vì model,
score, selection rule và locked evaluation không đổi. Report15 được thêm liên kết continuation,
snapshot cũ giữ nguyên. Không tạoJSONL mới; best owner-reported officialpublic vẫn66.33.

**Bước duy nhất tiếp theo cho experiment:** operator xem spec/code và duyệt hoặc từ chối
8job/13sliceh exploratory theo bảng trên; chưa có approval nên không submit. FTD được tiếp nhận
độc lập ngay khi owner#368 có final; phép so full453 không phụ thuộc trả lời về subsets.
