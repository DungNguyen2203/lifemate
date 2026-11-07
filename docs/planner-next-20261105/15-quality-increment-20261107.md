# 15 — Increment chất lượng và paired FTD, 07/11/2026

**Continuation sau80a9011:** [report16 — opt-in read-target loss và matched-control specification](16-read-loss-experiment.md).
Report15 giữ nguyên snapshot lịch sử; implementation/budget mới được ghi riêng tại16.

Task #367, PR #369, branch `codex/planner-improvements`; baseline source `9e3f0fc`.
Mục tiêu increment: thu bằng chứng thật, chuẩn bị quyết định student và một thí nghiệm tiếp theo.
Không thay mục tiêu ≥90 bằng hoàn tất code. Không làm packaging hoặc can thiệp jobs owner.

## Kế hoạch triển khai đã giới hạn

Spec: yêu cầu operator ngày07/11; scope đăng ký tại
[#367](https://github.com/DungNguyen2203/lifemate/issues/367#issuecomment-6706064215).
Thực thi trực tiếp, không subagent theo chỉ thị operator.

- [x] Đối chiếu STATE/issues/PR và một snapshot scheduler mới; thu baseline và trace ở đường dẫn cụ thể.
- [x] TDD `training/compare_runs.py` / `tests/test_compare_runs.py`: từ chối ID trùng,
  score null/nonfinite/out-of-range, tập rỗng, bootstrap count không hợp lệ;
  hỗ trợ `--ids` là JSON array ID không trùng. Hai run phải có cùng full ID set trước khi lọc;
  thiếu bất kỳ ID yêu cầu thì lỗi, không tự lấy giao. Bootstrap 10,000 / seed20261029 không đổi.
- [x] Tái dùng audit train, kiểm artifact/lineage; ghi các thiếu hụt mà code không tự chứng nhận.
- [x] Đăng ký một thí nghiệm dựa trên train/design, tách confirmation khỏi dữ liệu đã inspect.
- [x] Focused RED→GREEN, full suite, self-review; commit/push đúng file và cập nhật PR/issues ở bước kết phiên.

Lựa chọn: mở rộng collector hiện có thay vì viết evaluator mới hoặc tự thay protocol của owner.
Validation chỉ ngăn báo cáo sai do đầu vào; không tự chứng nhận source tương thích, completion,
lineage, độc lập base ID hay gate FTD. Nhiều variant/base vẫn phải aggregate trước bootstrap.
Review tập trung vào duplicate bị dict ghi đè, NaN che lỗi, intersection làm mất mẫu, subset rỗng
và CLI giữ nguyên default. Không đổi evaluator, split, prompt hay inference.

## Bằng chứng mới, giới hạn và incumbent

Raw evidence riêng: `outputs/planner_next/quality-increment-20261107/` (ignored).
Scheduler ngày07/11 **18:12:39 ICT**:10747/48/49 RUNNING;10750/51 dependency;
10516 chờslot,10517 held,10518/19 dependency;11309/10 chờslot,11311/12 dependency;
11262 chờslot. Không có final mới để thu. Đây là snapshot, không lời hứa tiến độ.
`scheduler.txt`, `artifact-paths.txt`, `completed-runs.txt` giữ raw lệnh/kết quả;
0 job mới,0GPU slice-hour. Không polling lặp, thả hold hoặc can thiệp owner.

**Incumbent public66.33** có nguồn
[artifact owner](https://github.com/DungNguyen2203/lifemate/issues/249#issuecomment-6650435614) và
[score owner](https://github.com/DungNguyen2203/lifemate/issues/249#issuecomment-6650769233).
Không truy cập portal hoặc tạo score mới trong increment này.
Tên handoff `outputs/public/submission_v5_t4_opd7.jsonl` **không tồn tại trong checkout này**;
bản bytes thật đã có và rehash tại:
`outputs/planner_next/reconcile-20261107/public_9731/submission.jsonl`.
SHA256 `2d56c576a30e987405d795b4720ee1fe5758f8561be823a31f8f668a23386498`.
Không copy/đổi tên incumbent thành “candidate mới”.

Audit CPU lúc18:17ICT, `analysis.json`: đối chiếu **đúng manifest public** đã thu,
SHA `6274f4ff32ab03c33350029a0672a67884209b7d97f66e80181e446dd955f604`;
không giả định dải ID liên tiếp. Cả ba artifacts đủ634unique IDs,0missing/duplicate,
634started+terminal, calls/state_hash khớp từng dòng journal. Không chạy lại SDK để “kiểm”.

| Run namespace | Public do owner báo | OK / step-limit | p50 / p95 / p99 / max (s) | SHA256 JSONL |
|---|---:|---:|---|---|
|9731 OPD7|66.33|627 / 7|10.925 / 21.146 / 25.045 / 28.598|`2d56c576a30e987405d795b4720ee1fe5758f8561be823a31f8f668a23386498`|
|9911 R2 2seed|65.40|627 / 7|8.663 / 16.303 / 21.668 / 25.580|`1b2f22f244c49e8fe0d97e319758f22fabbdf17c3bfc1201f87290e773415d10`|
|9361 teacher-bf16 2seed|65.37|630 / 4|11.120 / 21.284 / 25.926 / 29.308|`8f194ea877af14675155f79f3af4e7657482cfee770b5d0f0326ce441293908f`|

Không timeout hoặc >30s trong journals này; partial rows không phải mẫu hoàn tất thành công.
Timing lịch sử không phải paired hardware A/B hay qualification GPU BTC.
Config/fingerprint SHA từng run nằm trong `analysis.json`; identity recipe tái dùng
[hồ sơ12](12-release-freeze.md), không tải/hash weights lại. OPD7 gồm9334/9335/9725–9729,
baseQwen3.5 revision851bf6e, r16/alpha32, B+OPD dump9333/soup5, train1545,
ASR7244, v3/think0/64/greedy448/retry1/snaps/ON. Recipe/seed lineage R2 và bf16 là
owner evidence#249, không giả vờ đã khôi phục immutable receipt của mọi job.

**Sai khác mới cần owner xử lý:** sacct hiện ghi9911 `CANCELLED`, Start=None,
End06/11 13:52:13; journal remote lại cómtime18:01 cùng ngày. Artifact đủ không chứng minh
actual execution ID là9911. Đã [báo #249](https://github.com/DungNguyen2203/lifemate/issues/249#issuecomment-6706130254)
xin mapping actual job/attempt→SHA; không phủ nhận score đã báo, không rerun.
9731/9361 đều COMPLETED exit0 qua sacct mới. QueueOFF66.02 đã kết thúc; không mở lại.

## FTD: baseline sẵn sàng, gain chưa đo được

Đã copy các file nhỏ `eval.json`, `asr.json`, `llm.json`, `run/journal.jsonl`,
`run/predictions.jsonl` của9121/9574/10511/10512 ở chính xác đường dẫn runs đã xác minh.
Chỉ train manifest/catalog/crossfit/split được đọc local; không environment/audio/weights.
Root dataset E trong handoff không tồn tại tại path kiểm tra, nên dùng bản train metadata
được phép thu vào namespace ignored, không giả nó có sẵn local.

Baseline9121 **62.38/453**,451OK/2unavailable-tool errors;0timeout, max15.323s.
Predictions SHA `ec09c203b936dcbdb098f2253099a67e53b80078871d38c10d17de69b1b0b9a6`;
journal SHA `a5022ad2b09a661de8f83bf29343754e372e834d52c493efeacf4b3c1f2f33ca`.
LLM wise9110 (soup8326+8504, seeds20261027/28 theo#320); ASR6462 beam5/history1,
v3/think0/64/greedy448/retry1. Đây không phải public66.33/ASR7244.

Kiểm actual ID: foldtrain801 và full453 không giao nhau; folddev291 cũng không giao full453.
Split SHA lần lượt `03ac855e421e80eae5cd2a676d41856cec041849398635369832c1c7a4ab9cb4`
và `61874492f96cb601f483ed72dabe8e39f0fd74ada7b500a91f4069cab7fc22d6`.
**Chưa** có manifests t40/t80b/t183c/rd60/rd90 hoặc parent/few-shot lineage2518,
nên chưa kiểm overlap giữa chúng hoặc xác nhận “100%envtrain801” ngoài lời owner.

Gate #368 giữ nguyên **Δ≥2 và P(Δ>0)≥0.8**. Body ghi t120 và453, chưa rõ primary hay
phải qua cả hai: đã [hỏi owner trước kết quả](https://github.com/DungNguyen2203/lifemate/issues/368#issuecomment-6706087782).
Trạng thái **CANNOT_EVALUATE**, không PASS/FAIL:11312 chưa chạy, chưa có student scores/W-L/CI.
rd60/rd90 là design-used. t183c được owner gọi sạch nhưng comment14:30 đã so rules1
(88.66) với rules3(83.76) rồi chọnrules1: tối thiểu đã được xem kết quả phục vụ selection.
Không gọi t183c hoặc full453 untouched mà không có lịch sử exposure. t120 cũng chưa chứng minh
sạch: owner đã thử labeler Opus trên t40. Các score teacher/student cũ không thay matched FTD.

Sanity thực dữ liệu cho công cụ (không FTD):9121→9574 = **62.38→63.17,Δ+0.79**,
CI90[-1.92,3.50], P0.684, W/L/T54/48/351, bootstrap10,000 seed20261029.
ASR JSON giống byte; LLM JSON chỉ khác weights path, nhưng source fingerprints khác.
Đây là kết quả #320 B/D/E+C nhiều thay đổi, **không** suy synthetic effect hoặc isolated causal gain.
Không đạt gate+2/P0.8 nếu áp như diagnostic; không dùng làm kết luận về11312.

Khi11312 final: yêu cầu cùng453IDs/scored rows, stable final journal+predictions+config,
source delta không thay inference/scorer, seeds/recipe/soup và synthetic ancestry. So9121
trên full453; dùng `--ids` cho từng manifest t183c/t120/rd riêng. Không tạo intersection
để che missing IDs, không lấy synthetic variants làm samples độc lập. Nếu source/ASR/seed
khác, ghi mixed effect; chỉ matched control đủ mới quy nguyên nhân cho synthetic data.

## Lỗi còn lại: tái dùng audit, không cộng trần

`postopd_audit.py rollouts` tái hiện báo cáo#357:3090episode,mean82.21,
loss17.79/100;269base IDs sai cả hai lần,loss12.93/100. Đây là train đã học,
wise9910,T0.7,crossfit ASRmedium; không phải OPD7/greedy/ASR7244.
Full1545 đã được audit trước đó; lần này tái hiện aggregate, không làm sạch lại exposure.
Thiết kế thí nghiệm bổ sung chỉ dựa **train801**:

| Nhóm chính của heuristic scorer | Episode /1602 | Loss/100 |
|---|---:|---:|
|State đúng, call lệch|128|3.8784|
|Thiếu write|24|1.4981|
|Write sai đối tượng|22|1.3733|
|Hỏi hay làm|18|1.1236|
|Write thừa|11|0.6866|
|Làm khi gold rỗng|11|0.6866|
|Write sai số/enum|10|0.6242|
|Write sai thời gian|8|0.4994|
|Sai tool write|8|0.4994|
|Write sai văn bản|3|0.1873|

Nhóm128 không tự chứng minh mọi mismatch là read-only (hash đúng vẫn có thể có no-op write).
Kiểm trực tiếp unmatched gold-read calls tìm **81 cùng tên tool nhưng khácargs**,15missingread.
Fields nổi bật:contacts.search.query20;calendar date_from/date_to15/15;weather.location11.
Đây là call/field counts **chồng lấp**, không cộng vào episode hoặc suy gain3.8784.

ASR flags trên train801:động từ214episode,WER>30%94,slot32,số/giờ44; **chồng lấp** với nhau
và nhóm planner. Không cộng ASR ceiling+planner loss. Thiếu write có thể do premature stop,
ASR hoặc chọnnhánh sai; journal thiếu raw tool observations nên observation-use/multi-step cause
**chưa xác định**, không tự gán lỗi queue. Events done_false12,wasted_steps_stop3,cached_read3;
1600OK/2error. Step-limit/loop stop rule cũ#249 không giúp; không tái thử hoặc replay SDK.

## Một thí nghiệm tiếp theo — đã đăng ký, chưa chạy

[Preregistration#367](https://github.com/DungNguyen2203/lifemate/issues/367#issuecomment-6706135584).
**Ưu tiên1: read-call target loss×2**, giả thuyết student thiếu khả năng học quy ước args/read
trong gold, nên tăng gradient cho đúng target sẽ giảm mismatch mà không áp rail inference.
Rủi ro: gold không nhất quán, tăng trọng số có thể overfit; loss ceiling không phải gain dự đoán.

- Baseline: B fold801 recipe8326/8504→wise9110→9121; seeds20261027/28, cùng ASR6462.
  Candidate duy nhất: nhân2 loss của token target call có catalog kind=read; rationale/write/stop
  giữ1; normalization theo tổng số target tokens gốc. Giữ records, augmentation, batches,
  optimizer/steps/seeds/soup/prompt/decoder; không thêm dữ liệu hoặc đổi tool outputs.
- Vì sao chưa trùng: #320 đổi record weighting+augment/hist-search; #249 đổi OPD targets;
  #368 thêm synthetic; #359 chọnASR. Chưa có kết quả tách riêng read-target loss ở các nguồn đã đọc.
- Thiết kế chỉ dùng gold của801 và audit801 trên. Full453 đã development-used qua teacher/analysis;
  **chưa có tập local untouched được xác lập**. Cần owner exposure manifests trước khi khóa tập
  confirmation còn sạch trong split sẵn có; không tự cắt/chuyển locked split hoặc lấy phần bù rồi
  gọi sạch. Nếu không còn tập sạch, thí nghiệm chỉ exploratory; public634 sau freeze dùng aggregate
  làm xác nhận thi đấu, không là untouched statistical holdout sau nhiều lần chọn public.
- Gate đăng ký trước: pairedΔ≥2,P≥0.8 trên primary confirmation được khóa **trước chạy**;
  full453 chỉ developmental screen khi bị exposure; không timeout/SDK regression mới, không mẫu>30s.
  Không qua thì dừng, không sweep trọng số. Public vẫn quy tắc cao nhất hợp lệ, không áp+2 public.
- Owner đề xuất#367, phối hợp ownertraining sau khi pipeline hiện hữu có quyết định; **không takeover**.
  Chưa viết trainer/submit. Dự toán candidate2normal train≤2.5h mỗiseed +soup/eval≤1h =≤6sliceh,
  không số đo hoặc approval. Nếu không chứng minh source baseline tương thích, cần matched control
  cùng source; phải sửa dự toán/được duyệt trước, không lén chạy thêm trong6h.
- Chưa READY: cần freeze recipe/source/weights đủ để paired comparison, clean confirmation hoặc
  chấp nhận exploratory rõ ràng, owner coordination và ngân sách/workload cụ thể vượt budget2h cũ.
  Sau đó mới live queue/quota/checker/allocation với profile đủ dùng; không chuẩn bị launch mù.

## Kiểm chứng và cách tiếp tục

TDD RED: duplicate bị dict ghi đè, NaN/range không bị chặn, CLI chưa có subsets;
GREEN8tests. Full suite **484tests,479pass,5skip,0failure/error,67.071s**, Python local.
Skip4real-model/tokenizer opt-in và1Windows symlink. CPU checks không chứng minh model gain/timing.
Self-review theo skillcode-review-4eyes/verification-before-completion; không independent review
vì operator cấm subagent. Raw logs `tests-red.log`, `tests-green.log`, `full-suite.log`.
Review không thấy blocker trong diff comparison: valid-input bootstrap giữ nguyên; subset không
che full-run mismatch; invalid scores/IDs fail trước thống kê. Source/model/lineage checks vẫn thủ công,
không tự gắn PASS từ JSONL đầy đủ. Relative links và `git diff --check` đạt.

Chạy lại tại root (PowerShell):

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -X utf8 -m unittest tests.test_compare_runs -v
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -t . -v
.\.venv\Scripts\python.exe -X utf8 outputs/planner_next/quality-increment-20261107/analyze.py
```

Comparison khi owner đã giao artifacts hoàn chỉnh (paths là đầu vào cần có, không lệnh launch):

```text
python training/compare_runs.py --a <9121/eval.json> --b <11312/eval.json>
python training/compare_runs.py --a <9121/eval.json> --b <11312/eval.json> --ids <owner-t120-ids.json>
```

| Chờ ai | Artifact/quyết định chính xác | Trigger tiếp tục |
|---|---|---|
|#368 Duy|11312 final hoặc replacement đã xác minh; configs/journal/eval/predictions; subset+ancestry manifests; primary gate interpretation|paired full453/t120/t183c riêng, kiểm compatibility, báo pass/fail/cannot-evaluate|
|#249|10751/10519 final+SHA+aggregate score; actual job mapping9911|thu stable artifact, validateIDs/calls/hash/timing, public cao hơn mới promote|
|#359|selector thực đo trên split đã đăng ký|đọc achieved gain và compatibility; oracle không thay kết quả|
|#367/operator|đủ prereqs thí nghiệm read-target, budget và coordination|freeze trước execution, không tự chiGPU|

**Chưa có JSONL mới**, chưa public inference/upload; incumbent66.33 giữ nguyên.
Increment này hoàn tất phần thu/chuẩn bị độc lập; mục tiêu≥90 **chưa đạt**, còn23.67điểm.
