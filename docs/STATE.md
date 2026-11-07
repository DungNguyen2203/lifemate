# LifeMate — trạng thái hiện tại

> Nguồn sự thật **đã chốt** cho cả nhóm, đọc đầu mỗi session. Chỉ sửa trong PR khi một quyết định hoặc số đo thay đổi. Việc **đang làm** và job HPC đang chạy nằm trên [GitHub Issues](https://github.com/DungNguyen2203/lifemate/issues), không ghi ở đây.
>
> Cập nhật: 07/11/2026, **bản nộp chính: OPD 7 seed, public 66.33** (9334 + 9335 + 9725–9729 → 9730 → 9731, `outputs/public/submission_v5_t4_opd7.jsonl`, trọng số `runs/wise_9730/merged` (chỉ đọc); luật mới: bản public cao nhất là bản chính, Docker chỉ build lại ngày cuối). Docker hiện có: soup5 B 63.81 (8005 + 8320 + 8575 + 8716 + 8717 → 8718 → 8719, `outputs/public/submission_v5_t2_soup5B.jsonl`); OPD 2 seed 64.43, soup7 64.31, soupmix7 64.27, RFT+KD 63.25, B 3 epoch 62.99, LoRA rank 64 62.35; soup3 63.69, B (2 seed) 63.21, B + ASR all 63.09, DPO r2 62.25, final v3 think0 62.14.

## 1. Mục tiêu và hạn

- Zalo AI Challenge 2026, LifeMate: giọng nói tiếng Việt → chuỗi tool call qua SDK BTC. Mục tiêu đội: vượt hạng 1 leaderboard (97.1).
- **16/11 23:59:** hạn nộp lời giải Docker (tối đa 2 lần, BTC chỉ xét lần cuối). Public test nộp được tới 16/11, 5 lần/ngày.
- **20/11:** phát hành private test. **23/11:** hạn nộp JSONL private.

## 2. Cấu hình đang chọn

| Thành phần | Model | Vị trí (Datastore `/datastore/hangdv/lifemate/`) |
|---|---|---|
| ASR | **PhoWhisper-large** fine-tune toàn bộ, 6 epoch + SpecAugment + speed perturb (job 7244, A2 #73), beam 5. Thay 6462 ngày 29/10: public 50.93 vs 49.22 | `runs/asr_ft_7244` |
| LLM | **Qwen3.5-4B OPD 7 seed**, rank 16 / alpha 32, prompt v3, think bước 0 / budget 64, greedy 448, retry 1, snaps date/minutes/free_text/email, queue ON. Public **66.33**, submission9731; R2 hai seed **65.40**, teacher bf16 **65.37** chưa vượt incumbent | `runs/wise_9730/merged` (full SHA256 từ bản sao được phép, CPU local 07/11; chưa kiểm bytes trong image) |

Tổng **5,815,443,456** tham số (Qwen3.5 merged 4,205,751,296 + ASR large 7244 1,609,692,160), đếm từ safetensors bởi `model_audit` (job 7774, 31/10; giới hạn <6B, LLM <5B: đạt). Còn dư 0.18B. Docker gần nhất theo quyết định 03/11 là `lifemate:soup5-6381`, chứa soup5 B63.81; **chưa chứa OPD7**. Build lại ngày 16/11. Audit CPU local 07/11 trên bản sao chính xác của wise9730/ASR7244 xác nhận lại cùng số tham số; full ASR hash khớp audit7774. Xem [receipt mới](planner-next-20261105/release-evidence/weight-audit-20261107.json). Vẫn cần đối chiếu artifact trong image cuối; audit7774 không phải receipt LLM wise9730.

## 3. Số đo mới nhất (proxy, không phải scorer BTC)

| Đo | Giá trị | Nguồn |
|---|---|---|
| **Điểm public thật (portal BTC)** — B0: v3 + ASR 6462 beam 5, code P30 | **49.22** (634 mẫu, 0 timeout, max 12.7s/mẫu) | job 6939, #16 |
| **Điểm public thật** — LLM 6769, còn lại như B0 | **48.44** (−0.78 so với B0, trong mức nhiễu) | job 6970, #16 |
| **Điểm public thật** — A1 (6769 + augmentation, job 7007), code R1–R6 + R5 | **48.55** (−0.67 so với B0, +0.11 so với 6769) | job 7039, #16 |
| **Điểm public thật** — B0 + ASR A2 medium 7121 | **49.11** (−0.11 so B0; 265/634 mẫu đổi đầu ra) | job 7288, #16 |
| **Điểm public thật** — B0 + **ASR A2 large 7244** | **50.93** (+1.71 so B0): cao nhất; p50/max 7.1/18.1s/mẫu trên MIG | job 7346, #16 |
| **Điểm public thật** — **final v1**: Qwen3 + prompt v3 + augmentation, toàn bộ 1545 bản ghi, ASR large | **53.66** (+2.73 so B0 + ASR large) | job 7449→7450, #126 |
| **Điểm public thật** — **final v5 B** (#237): soup trọng số 2 LoRA think0 + augfix (8320, 8575) trên 1545, gộp bf16, v3, value snaps 4 loại, ASR large 7244 | **63.21** (+1.07 so final v3 think0): **cao nhất, bản nộp chính** `outputs/public/submission_final_v5_soup_t0aug.jsonl`; max 26.6s trên MIG small, 2 dòng partial |
| Trước đó — **final v3 think0** (DungTruong1610, #177): Qwen3.5-4B + LoRA think0 (nghĩ ở bước 0, lý do teacher), v3, value snaps (date, minutes, free_text, email), 1545, ASR large 7244 | **62.14** (+0.25 so final v2): cao nhất. 634 mẫu, 3 lỗi, max 29.1s trên MIG 1g (5 mẫu > 25s). Bản think (nghĩ mọi bước, không snaps, 8008): **61.46** | job 8005→8011, #177; 8007→8008, #148 |
| Điểm public — **final v2**: Qwen3.5-4B + LoRA, prompt v3, augmentation A1, toàn bộ 1545 bản ghi, ASR large 7244 | **61.89** (+8.23 so final v1): cao nhất. 634 mẫu, 0 timeout, 1 lỗi (`public_0547` chạm giới hạn bước planner, giữ call partial), VRAM đỉnh 13.65 GiB | job 7898→7728, #126 |
| **dev291 end-to-end, LLM 6769, code R1–R6 + R5** (mốc mới) | **63.95** (163/291 trọn điểm); so code cũ 6852 Δ +0.43 | job 7101, #55 |
| Tất định: 2 lần chạy dev291 khác thứ tự | giống từng byte (291/291) | job 7101/7102, #55 |
| **Fold lớn e2e, P0-b** (6769 + A1, train 801) | **47.43** (113/291): mốc fold lớn | job 7240, #70 |
| Fold lớn, P0-b + **transcript gold** (trần planner với tool lạ) | 50.98 (+3.55; 66 clip ASR chưa nghe: +14.4) | job 7241, #70 |
| **Fold lớn, P0-b + prompt v3** | **52.32** (+4.89 so P0-b, P 0.99) | job 7302, #105 |
| **Fold lớn, Qwen3.5-4B** (công thức P0-b, prompt v1) | **55.79** (+8.36 so Qwen3, P 0.9997) | job 7463, #104 |
| Fold lớn, Qwen3 + D4 0.15 / + prompt v4 | 51.25 (+3.82, P 0.97) / 51.57 (v4 −0.75 so v3) | job 7453/7454 |
| dev291 Qwen3.5 + ASR large: thời gian p50/p95/max | 9.3 / 18.6 / 23.5s, 0 timeout (MIG) | job 7464 |
| WER ngoài phân phối (FLEURS test 400 clip): 6462 / 7121 / 7244 | 11.33% / 13.43% / 11.76% | job 7461, #120 |
| **dev291 end-to-end, LLM 6769** (cấu hình như dưới) | **63.52** (143/291 khớp, 0 timeout, max 11.6s) | job 6852, #2 |
| dev291, LLM 6769 + **transcript gold** thay ASR (chẩn đoán trần ASR) | 71.56 (161 khớp): ASR hoàn hảo +8.0 | job 7082, #48 |
| dev291, P1 (prompt v2 + digits + augmentation) | 55.60: kém v3 | job 6850, #13 |
| dev291 end-to-end, code P30, cấu hình container (v3 + ASR beam 5, MIG 1g.18gb bf16, budget 30s) | **57.86** (129/291 khớp, 0 timeout) | job 6842, #8/#13 |
| Thời gian/mẫu p50 / p95 / max (như trên) | 5.1 / 9.3 / **13.4s** (không phải A30) | job 6842 |
| + ASR gợi ý tên (`ASR_PROMPT=1`) | 57.48: không giúp, giữ tắt | job 6843 |
| dev30 trước P30 (mẫu nhỏ, chỉ để tham khảo) | 72.22 | job 6823 |
| WER ASR dev (291 clip) | 10.34% | [P22d](handoff/reports/P22d.md) |
| Entity-error ASR 6462 beam 5 (dev291, `evaluate_asr --entity`, có số/giờ qua R5) | 17.53% (51/291), CER 5.92% | #71 |
| ASR A2 medium, dữ liệu thi, 6 epoch + SpecAugment + speed perturb (dev291, beam 5) | WER **9.15%**, entity-error **14.78%**: qua gate A2, chưa đo e2e | job 7121, #73 |
| ASR A2 **large** (PhoWhisper-large, cùng công thức), dev291 beam 5 | WER **8.80%**, entity-error **12.71%**: tốt nhất, chưa đo e2e | job 7244, #73 |
| **e2e dev291, ASR A2 medium 7121 + LLM 6769** | **66.33** (+2.38 so 7101, P(Δ>0) 0.93: qua gate) | job 7252, #73 |
| e2e dev291, ASR A2 **large** 7244 + LLM 6769 | 63.59 (−2.74 so medium, P 0.05); p50/max 6.6/15.2s → không chọn large | job 7313, #73 |
| Tham số đếm từ safetensors (6769 merged + ASR 6462) | 4,786,326,016 (LLM 4,022,468,096) | job 7199, #92 |
| Next-call dev, input ASR thật (`match`) | v2 78.50%, v3 78.25% | [P22d](handoff/reports/P22d.md) |

Lỗi dev291 (B0): value 105, tool_set_differs 79, ask_missing 26, time_value 21, missing_args 15, acted_when_gold_empty 7, no_call 6, extra_args 6.

## 4. Những thứ đã chốt (đổi phải mở issue `decision` trước)

**Thứ tự hiệu lực metric:** quyết định operator 04/11 “public cao nhất là bản chính” thay các gate chọn bản chính trước đó. Các gate fold291/744/453 bên dưới là lịch sử theo ngày, dùng chẩn đoán/sàng lọc khi phù hợp lineage; không tự khôi phục +2 hoặc P≥0.8 làm điều kiện thay bản chính. Chọn về chất lượng vẫn tách khỏi qualification để release. Chi tiết [planner11](planner-next-20261105/11-current-roadmap.md#3-quy-tắc-chọn-ứng-viên--khóa-trước-kết-quả-tiếp-theo).

- Dev split `outputs/dev_split/20261027/split.json` (SHA `e0c40d1b…`), dev30 `outputs/dev_split/20261027/dev30.json`.
- **Quy tắc chọn (decision #128, 30/10, thay các gate cũ):** planner mạnh hơn trên e2e **fold lớn** (Δ > 0, P(Δ>0) ≥ 0.8) thì **đổi ngay**, kể cả đổi base (Qwen3.5); ASR chọn theo entity-error rồi WER (`training/compare_asr.py`, thêm WER FLEURS); **e2e dev291 chỉ tham khảo**; thời gian chỉ cần đúng điều kiện BTC ≤ 30s/mẫu (lề: max ≤ 25s trên MIG 1g.18gb).
- **Thước đo chọn model (#45, E1 #64, 29/10):** chính là e2e trên **fold lớn** `data/app_holdout10/split.json` (SHA `03ac855e…`): hold-out 10 app chỉ có ở train (learning, video_meeting, bike_rental, loyalty, library, podcast_radio, home_energy, package_tracking, household_chores, subscriptions), base toàn bộ 1545 mẫu → **train 801 / dev 291**; planner chỉ train trên `train` 801. Xác nhận bằng public (không tune trên public). Gate: Δ ghép cặp ≥ +2 và P(Δ>0) ≥ 0.8 (`training/compare_runs.py`). Fold 5 app cũ (`data/app_holdout/split.json`, 154 mẫu, nằm trọn trong dev fold lớn) chỉ còn cho HB/H2/H3 (#45).
  - Lưu ý fold lớn: 150/291 mẫu dev291 nằm trong train fold lớn, nên dev291 của model fold lớn chỉ bắt tụt trên tool quen, nên báo thêm trên 141 mẫu dev291 ngoài train fold lớn. ASR 6462 train trên persona train, đã thấy 225/291 clip dev fold lớn: điểm tuyệt đối và oracle trên fold lớn lạc quan về ASR; Δ planner ghép cặp vẫn dùng được. 66 mẫu (dev fold lớn ∩ dev291) sạch cả ASR lẫn planner.
- **Gate chính từ 01/11 13:00 (operator duyệt, #208 sau M2): e2e trên 453 mẫu fold bỏ ra** `data/app_holdout10_rest453/split.json` (SHA `61874492`; train = fold train 801, dev = 453 mẫu cài app hold-out mà gold không gọi). Chỉ tập này qua kiểm ngược: think0 +0.51 vs 7907 (public +0.25), v5 +1.47; fold 291 (và 744) thổi phồng (think0 +4.96 / +2.25) → **291 chỉ tham khảo**. Ứng viên cần train lại: Δ453 > 0, P ≥ 0.8, Δ lớn hơn độ chênh seed (M1); luật/rail chỉ ở inference: bootstrap mẫu trên 453 (+ nửa B fold nếu luật thiết kế từ fold).
- **Thước đo v4 (decision #208, 01/11, operator duyệt; đã thay bằng gate 453 ở trên):** fold-744 = 291 dev fold + 453 mẫu "bị loại" (cài app hold-out, gold không gọi), báo kèm tập con ASR chưa nghe; thay đổi **cần train lại** so với mốc trung bình ≥ 2 seed (Δ > 0, P ≥ 0.8 và Δ > độ chênh hai mốc; Δ < 2 thì ứng viên cũng 2 seed); thay đổi chỉ ở inference trên cùng model: bootstrap mẫu như cũ. Luật/rail mới chỉ thiết kế trên train gold hoặc nửa A fold dev, gate trên nửa B + 453. **Áp dụng sau khi M2 qua kiểm ngược** (Δ744(think0 − 7907) trong +0.25 ± 1.5, Δ744(v5 − 7907) ≤ +1.5); trước đó vẫn gate #128 trên fold 291 kèm số 744 tham khảo. Kế hoạch: `docs/architecture/v4_0111_planner-research.md`.
- Prompt hệ thống và output contract của planner (P12, P13).
- `src/lifemate/contracts.py` và evaluator proxy `src/lifemate/evaluation.py`.
- Cấu hình chấm: LLM bf16 greedy, context ≤16,384, budget 30s/mẫu.
- Prompt planner mặc định `prompt_version: v1` (giữ nguyên từng byte so với P12/P13). `v2` chỉ dùng với adapter được train trên dữ liệu v2.
- **`v3` (decision #105, 29/10):** v1 giữ nguyên từng byte + khối gợi ý `[gợi ý: số …; giờ …]` do `vi_itn` tính sau mỗi lượt người dùng (số ≥ 10 nói bằng chữ, giờ có đồng hồ; mơ hồ thì bỏ). Chỉ dùng với adapter train bằng `--prompt-version v3`; mặc định vẫn v1.
- **`v4` (decision #124, 30/10):** v3 + một quy tắc trong system v1: tìm kiếm dùng nguyên văn lời người dùng, không có gì để lọc thì liệt kê không tham số. Chỉ dùng với adapter train bằng `--prompt-version v4`.

## 5. Quyết định gần đây

- 07/11, increment chất lượng#367: **incumbent66.33 không đổi**. Bản JSONL thật có trong checkout tại
  `outputs/planner_next/reconcile-20261107/public_9731/submission.jsonl`, SHA256
  `2d56c576a30e987405d795b4720ee1fe5758f8561be823a31f8f668a23386498`; tên `outputs/public/submission_v5_t4_opd7.jsonl`
  trong handoff không có local. Recheck634uniqueIDs theo manifest, calls/hash khớpjournal,627OK/7step-limit,
  0timeout,max28.598s. FTD chưa có studentgain; t183c đã dùng so rules1/rules3 nên chưa chứng minh untouched,
  full453 có phần design-used. Chi tiết [increment15](planner-next-20261105/15-quality-increment-20261107.md).
  CPU audit riêng train801/1602episodes: state đúng/call lệch là nhóm lớn nhất3.8784loss/100,
  không phải publicgain. Kết quả #320 đã thu9121→9574:62.38→63.17,Δ0.79,P0.684; không phảiFTD.
  Mapping execution9911 chưa khớp sacctCANCELLED với artifact đã có, đã báo#249. Không đổi selection/split/evaluator.

- 07/11, operator làm rõ **ưu tiên hiện tại là tăng điểm public hướng tới90, không triển khai Docker/notebook**. Hạ ưu tiên công việc packaging chủ động của#367/#211; giữ evidence đã thu và lịch build16/11. OPD7/ON/ASR7244 public66.33 vẫn incumbent; còn23.67điểm tới mục tiêu90, chưa có bằng chứng đường cải tiến hiện tại bù đủ khoảng này. Theo dõi kết quả chất lượng R2/R3#249, ASR selector#359 và FTD của Duy#368; không takeover workstream hoặc tạo jobs trùng. Teacher88.66 trên t183c của#368 là diagnostic riêng, chưa student gain hoặc public score; không cộng vào66.33. Chi tiết checkpoint chất lượng ở[planner11](planner-next-20261105/11-current-roadmap.md#10-ưu-tiên-chất-lượng-theo-operator-0711-1737-ict).

- 07/11, operator chỉ thị bỏ qua việc xác nhận A30 hay RTX5090: **không dùng câu trả lời về GPU BTC làm blocker hoặc tiếp tục yêu cầu operator xác nhận**. Tiếp tục packaging, notebook timing, dependency lock và hồ sơ training theo guide đã thu; khi có phép đo thì ghi đúng hardware thực tế và số đo, không tự gắn chứng nhận một máy chưa đo. Giới hạn30s/mẫu, lựa chọn OPD7/ON, build16/11 và quyền HPC/upload/merge không đổi. Ưu tiên kế tiếp#367/#211: adapter `/code/predict.sh`, `/result`, notebook chung inference path và tests; không cần chờ seed hoặc tải lại weights cho phần CPU này.

- 07/11: đã đối chiếu Rule API (03/11), Submission Guidance (05/11) và Docker Guide19 trang (PDF04/11), [receipt và mapping](planner-next-20261105/14-official-contract-20261107.md). Không còn thiếu toàn bộ contract: đã rõ `/code/predict.sh`, `/data/<split>`, `/result`, notebook timing/JupyterLab, training code/data để BTC tái lập, MD5 export và hạn16/11 23:59 ICT. **Rule ghi A30, Guide ghi RTX5090/driver595.58.03**; hardware chấm cần xác nhận, cả hai chưa qualification. Base CUDA13.2 đáp ứng điều kiện≤13.2 trang4 và yêu cầu13.2 trang7, không cần chờ một approval riêng cho khác biệt này. Source bundle8249bef chưa có đủ packaging/notebook/training bundle theo guide; chưa đổi runtime hoặc build. Acceptance#348 vẫn được duyệt và chỉ áp dụng provenance nội bộ, không miễn BTC training reproduction. Giữ OPD7/ON, FREEZE_INCOMPLETE / RELEASE_NOT_READY và build16/11.

- 07/11, [acceptance #348 được operator duyệt có điều kiện](https://github.com/DungNguyen2203/lifemate/issues/348#issuecomment-6705163438) sau lời xác nhận “OK”: cho phép freeze và qualification **bộ release mới** thay yêu cầu tái lập nguyên trạng run9731 khi original source/whole-tree dirty/dependency receipt chưa phục hồi. Bộ chuẩn bị pin source8249bef + hai config release, OPD7/ON/ASR7244 đã hash, SDK đúng split và complete binary lock mới. Giữ ghi nhận receipt lịch sử NOT_RECOVERED; không gọi bộ mới là historical reproduction hoặc tự gán66.33 của9731. Chỉ đóng gate khi provenance/packaged bytes, dependencies/backend, model load/offline/context, giới hạn tham số và timing theo hardware/harness BTC đều có bằng chứng. **Acceptance đã duyệt; FREEZE_INCOMPLETE / RELEASE_NOT_READY vẫn giữ.** Không đổi quality rule, queue ON, build16/11 hoặc quyền workload/merge/upload. Phần thực thi tiếp tục tại#367/#211; không cần xin lại acceptance này.

- 07/11: **giữ hướng 2 OPD + soup, incumbent OPD7/ON 66.33**. R2 hai seed 65.40 (+0.97 so với R1 hai seed 64.43), teacher bf16 hai seed 65.37 (+0.94 cùng đối chứng) đều chưa vượt incumbent. Đây là tăng quan sát nhỏ; không dùng hai ngưỡng “thắng/hòa” khác nhau. Mở rộng R2 là quyết định ngân sách riêng, không tự mở rộng bf16.
- 07/11, operator giao thực thi roadmap trên một branch `codex/planner-improvements`: tiếp nhận queue OFF PR360 như thí nghiệm, không mặc định promote; chỉ bù phép đo còn thiếu sau thu kết quả. **Bản chính vẫn ON**. Phạm vi ở decision#348 và [planner11](planner-next-20261105/11-current-roadmap.md); không đổi prompt/SDK/evaluator/deadline hoặc tự train hướng 3. Tiến độ jobs theo issue#367/#249/#359.
- 07/11: rehash submission9731 khớp `2d56c576a30e987405d795b4720ee1fe5758f8561be823a31f8f668a23386498`; 634 unique IDs, 627 ok / 7 step-limit, 0 lost/timeout, p95/max 21.146/28.598s từ journal MIG. Đây là kiểm lại artifact, không phải chạy inference mới hoặc chứng nhận A30. [Hồ sơ freeze](planner-next-20261105/12-release-freeze.md) đã bổ sung current weight hashes ở audit local bên dưới; original source receipt và qualification vẫn thiếu.
- 07/11, tiếp nhận thực thi#367: đã thu31file inference của cây chạy9731 và45file SDK, tái tạo đúng fingerprint journal `3c43d5f9…`; hash tokenizer OPD7/ASR mới tính local, checksum ASR7244 tái dùng audit7774 có matching path/metadata. Bản config release riêng đã kiểm CPU constructor, runtime bản chính giữ nguyên. **Original repo/dirty receipt, dependency lock của run và A30 qualification vẫn thiếu; current full weight audit đã bổ sung ở dưới**; vẫn CANDIDATE_SELECTED / FREEZE_INCOMPLETE / RELEASE_NOT_READY. Chi tiết[freeze§6](planner-next-20261105/12-release-freeze.md#6-bằng-chứng-thu-thêm-trong-phiên-thực-thi).
- 07/11, D2: full weights wise9730 SHA256 `56dfc0b05420a16c0ccc11e8eb6a48ff4c906c12622db290dae725bff603e8c1`; ASR7244 `3f991b5a16ee241bc94d7a0ce91ea4d7e82c6d945d35dd63c76ab62ba0b40447` khớp audit7774. Audit tại `2026-11-07T08:22:25.091372+00:00` bằng CPU local trên bản sao được operator cho phép; 11 metadata hashes khớp receipts, remote metadata trước/sau và local inventory ổn định. Đã xóa đúng hai weights vừa tải, giải phóng 11,631,092,664 bytes; giữ receipt nhỏ. Đây là identity quan sát hiện tại, không khôi phục receipt weights của9731. Original source/dependency receipt, complete binary lock, packaged audit và hardware/harness vẫn thiếu; giữ FREEZE_INCOMPLETE / RELEASE_NOT_READY. [Dossier](planner-next-20261105/13-qualification-inputs.md).
- 07/11, queue OFF11118 **public66.02**, operator báo và [owner xác nhận#359](https://github.com/DungNguyen2203/lifemate/issues/359#issuecomment-6703868613), thấp hơn OPD7/ON66.33 **0.31 điểm**. SubmissionSHA `77970d1c3f6b42618f6b0b4e714c9ce344074e54563d98febd7087f25c4962d9`;634unique,626ok/8step-limit,0lost/timeout, p95/max16.601/24.945s. Theo stop/go đã khóa: **giữON, kết thúc nhánhOFF cho final, bỏC2/C3**, không chạy train probe/public rerun để cứu candidate. Đây là chênh aggregate quan sát, không kết luận ý nghĩa thống kê hoặc hiệu ứng queue thuần vì khácsource/allocation. D2/release vẫn chưa đủ bằng chứng; selectorASR của#359 là việc riêng còn mở.

- 04/11 22:00 (người dùng: "học trò phải hấp thụ toàn bộ thầy"): **OPD vòng 2** = rollout OPD-7 trên 1220 record thầy giải đúng + 1086 biến thể app (`opd_records.py --synthetic-runs`, PR #337) → dump 8656 NF4 → B + KD, 2 seed (9885–9893, `outputs/hpc/scripts/opdmax.sh`, cây `lifemate337`). Thầy 1545 bf16 (9884, PR #338) chờ large cho vòng 3. Huỷ OPD-ext 9733–9739 và 9757–9764.
- 05/11 trưa: **OPD 7 seed public 66.33** (+1.90 so OPD 2 seed) → bản nộp chính mới; seed và OPD cộng dồn. Vòng 2/3 thắng 64.43 ở 2 seed thì làm 7 seed.
- 05/11: **LoRA rank 64 public 62.35** (−0.86 so B 2 seed) → giữ rank 16 (alpha 32; adapter_config 9334/9729/8320). Chỉ 2 thứ từng tăng điểm public: thêm seed vào soup và OPD; bản cuối = OPD 7 seed (9731). Vòng 2/3 chỉ gom vào nếu điểm public cao hơn (khi đó thêm seed 3–7 dùng lại dump `opd2`).
- 04/11 tối: **B 3 epoch public 62.99** (−0.22 so B 2 epoch) → thêm epoch không lợi, giữ 2 epoch. synthfull 9666: thầy giải 1086/1544 biến thể app → OPD + biến thể (9841/9842 → 9843 → 9844, `outputs/hpc/scripts/synthopd.sh`).
- 04/11 trưa (người dùng): **bản public nào cao hơn thì làm bản chính** (bỏ ngưỡng +2 khi chọn bản chính); **Docker chỉ build lại ngày cuối**. → Bản chính: **OPD 64.43**. Final đang chạy: OPD 7 seed (9725–9729 → 9730 → 9731), OPD mở rộng 9733–9739.
- 04/11: **4 public, đều hoà với soup5 63.81 (< 2) → giữ soup5, không build lại Docker.** Chưng cất on-policy (OPD, 2 seed) **64.43** (+1.22 so B 2 seed), soup 7 seed 64.31 (seed 2→3→5→7: 63.21/63.69/63.81/64.31, dừng thêm seed), soupmix7 64.27, RFT + KD logit 63.25 (= RFT/B: KD offline không thêm gì). Hướng còn đáng: OPD (bản bf16 9357–9361 chờ large; soup OPD nhiều seed).
- 03/11 tối: **kiểm thước đo** (handoff 03/11 mục 7): không thước đo offline nào đoán được thay đổi < ~4 điểm public (f291 thổi phồng "nghĩ", 453 thổi phồng thay đổi dính seed, dev291 vô dụng) → offline chỉ để lọc, chọn bằng public (< 2 = hoà). Người dùng đồng ý **việc 4: dữ liệu app tổng hợp có thầy 27B gán nhãn** (thiết kế ở handoff mục 8, chưa bắt đầu).
- 03/11 17:30: đọc bản đồ quyết định + bài học các cuộc thi → (1) **mọi bài nộp gắn loại SLM** (chỉ SLM được xếp hạng); (2) huỷ đo N-best 9537 vì N-best đã thử ở #24 (3/600 clip khác chữ); (3) G13 (chuẩn hoá Unicode/kiểu bỏ dấu): 0/369 lệch tham số khớp chính xác do dấu hay NFC → không làm. Các hướng đang chạy khớp bài học "chọn bằng phép đo ổn định": soup nhiều seed, chưng cất 27B, biến thể công thức (V1–V4).
- 03/11 chiều: **RFT 1545 public 63.02** (= B 2 seed, < soup5 63.81) → giữ soup5. Docker `lifemate:soup5-6381` build offline (PR #314), audit 5,815,443,456 tham số. Đang chạy: RFT + KD 27B NF4 (9321–9324), soup7 (9294), chưng cất on-policy (9331–9337), bản bf16 trên large (9353, 9357).
- 03/11: **soup5 B (5 LoRA think0, 4 có augfix; ASR 7244) public 63.81 → bản nộp chính + bản cho Docker.** Soup tăng đều theo số seed: 2 → 63.21, 3 → 63.69, 5 → 63.81. Δ +0.60 so B vẫn < 2 (hoà theo luật) nhưng chọn bản trung bình nhiều seed hơn vì ổn định hơn cho private (tool lạ). Trọng số merge lại ở `runs/wise_9275/merged` (8718 đã xoá). ask_cf (#238) hoà → dừng; RFT fold (#249) 453 64.13 vs 62.38 (P 0.87), bản 1545 đang train.
- 02/11 21:30: **DPO r2 trên soup B (8843 → 8844) public 62.25** < B 63.21 (Δ −0.96, hoà nghiêng xấu) → giữ B. **T5-c ASR + FLEURS + TTS** (8917) hoà trên dev291 (WER 8.95% vs 8.80%, e2e 65.20 vs 64.80, P 0.58) → giữ ASR 7244. Bản nộp chính vẫn **final v5 B 63.21**.
- 02/11 14:00: **ASR all (8662, recipe 7244 trên đủ 1545) public 60.94** < 62.14 cùng planner 8005 (Δ −1.20, hoà nhưng nghiêng xấu) → **giữ ASR 7244**; ASR mới chọn bằng soup trên dev291 chưa nghe (#263). Hướng tiếp: **DPO r2 trên soup B** (#239, on-policy theo D1): cặp từ decode cross-fit cả 1545 mẫu, sai theo scorer; nhận nếu public ≥ B + 2. Không còn LLM < 5B nào mạnh hơn Qwen3.5-4B (khảo sát HF 02/11).
- 01/11 22:00: **plan v5 bản 2** (`docs/architecture/v5_0111_plan.md`, mục tiêu operator 90): oracle 7 run 4B trên 453 = **81.7**, vote 64.0, pass@7 72.2%, 56 mẫu sai mọi run → lỗi chủ yếu là dao động. Thứ tự: T0 đo pass@k một model + oracle transcript, T1 rail ở bước chạy, T2 soup seed, T3 RFT/RL cross-fit (cần duyệt), T6 bảng lịch / tool tính toán (cần duyệt), T5 ASR. 90 chỉ còn khả thi nếu đạt mốc A (04/11, ≥ 64 trên 453) và B (07/11, ≥ 70 trên 453, public ≥ 66).
- 02/11 10:40: **final v5 B (soup think0 + augfix, 2 seed) đạt public 63.21** > v3 think0 62.14 → **bản nộp chính**; A (soup augfix) 61.87. Một seed của B (8320) chỉ được 60.44 → soup gỡ được seed xấu trên public. 453 xếp A > B (64.00 / 62.38 trên fold) ngược với public → không dùng 453 để chọn bản nộp; thước đo mới dev291 với ASR chưa nghe (#263) đang đo.
- 01/11 20:30: **final v4 think0 + augfix đạt public 60.44** < final v3 think0 **62.14** → bản nộp chính giữ v3 think0. Trên 453 v4 +3.74 (P 0.99) nhưng public −1.70: gate 453 không đoán đúng cho thay đổi train này (cùng chiều nhiễu seed M1 ~7.7). So sánh retrain trên 453 phải có ≥ 2 seed (8424 → 8426 đang chạy).
- 01/11 20:00: **final v4 think0 + augfix** sẵn sàng (`outputs/public/submission_final_v4_think0aug.jsonl`, max 26.6s): 453 61.30 vs think0 57.56 (+3.74, P 0.99, cùng seed), fold hoà. Teacher 9B trên 453 65.73, chỉ +1.70 so seed tốt của 8000a. Mỗi bản nộp kèm `.describe.md` (operator).
- 01/11 17:00: **M1 (#208): nhiễu seed lớn trên 453**: cùng recipe 8000a, seed 20261028 được 56.32 vs 64.03 (Δ −7.71, CI90 [−10.87, −4.58]); fold ngược chiều (+3.32). → +6.98 của augfix chủ yếu là may seed; so sánh retrain trên 453 cần ≥ 2 seed hoặc Δ vượt rõ ~7.7. R3 (rationale-weight 0.2) trung tính (57.57 vs 57.56), L4 G0 không đạt → cả hai không vào final v4. Bản nộp chính vẫn **final v3 think0 62.14** cho tới khi final v4 (8320 → 8321) thắng rõ.
- 31/10 15:02: **hướng 3 thắng trên fold** (#148, quy tắc #128): Qwen3.5 + v3 + nghĩ ở bước 0 (lý do teacher Qwen3.5-35B-A3B, `configs/llm-qwen35-4b-think.json`, think_budget 64) 60.63 vs 55.29 (7912 vs 7730, P 0.99), max 21.4s trên MIG 1g. Bản final think đang train trên 1545 (8007 → public 8008); final v2 vẫn là bản nộp tới khi có điểm public của bản think.
- 31/10: **final v2** (Qwen3.5 + v3, 7898→7728) đạt public **61.89**, thành bản nộp chính; final v1 (53.66) là dự phòng.
- 01/11 12:50: **M2 (#208)**: trên 453 mẫu fold bỏ ra, think0 chỉ +0.51 so 7907 (khớp public +0.25), v5 +1.47, **augfix (8000a) +6.98, P 1.00**. Kiểm ngược trên 744 không đạt (phần 291 thổi phồng), trên 453 đạt → đề xuất gate = 453, chờ operator. Bản nộp think0 (8005) train **trước** augfix (c431d14) → #218 think0 + augfix (8302 → 8303/8304). Teacher #219: operator chọn Qwen3.5-9B (8308 → 8309 → 8310/8311). Datastore dọn 288 → 202.8GB (operator duyệt: merged/ Qwen3 cũ 6619/6769/7449/7274, cache Qwen3-4B-2507, merged/ 7958a/b + 8000b theo nhờ của DungTruong1610; adapter/ giữ).
- 01/11 11:00: **plan v4** (`docs/architecture/v4_0111_planner-research.md`) là kế hoạch planner tới 16/11. Operator duyệt #208 (thước đo) và giao chọn hướng dữ liệu: **mở L4** (app giả, nhãn sinh + kiểm bằng code, teacher chỉ viết lời; khác D5) qua #209, **không mở L7** (dữ liệu ngoài dịch). Docker để sau (từ 10/11). causal_conv1d (#190, 8235): 55.42 vs 54.96 (P 0.79) nhưng 15/291 dòng khác, p50 chỉ −2%, max +1.5s → **không bật**.
- 01/11 08:40: **final v3 think0 đạt public 62.14** (> final v2 61.89, think 61.46) → **bản nộp chính** `outputs/public/submission_final_v3_think0.jsonl`; final v2 là dự phòng. Fold dự báo +5 (7973/8009) nhưng public chỉ +0.25: fold đánh giá quá cao bước nghĩ trên tool lạ. Rủi ro: max 29.1s, thời gian MIG 1g dao động ~2.5× giữa các lần chạy → cần giảm latency trước Docker (#190).
- 01/11 07:10: **v5 không cộng dồn với think0** (#181): 8132 (think0 + v5) 59.02 vs 8131 (think0 + v3, cùng cây main eece0c2) 59.92, Δ −0.90, P 0.32 → **giữ v3** (§4 không đổi); lợi của v5 và của bước nghĩ trùng nhau.
- 01/11 01:30: **prompt v5 thắng v3 trên fold** (#181, Qwen3.5 không nghĩ): 58.95 vs 54.96 (7987 vs 7989, cùng lát normal), Δ +3.99, P 0.98, max 22.9s. Chưa đổi §4: v5 chưa thử cùng nghĩ. Phép thử ghép: think0 + v5 (8130 → 8132) vs think0 + v3 trên cùng cây code main eece0c2 (8131). Thắng (P ≥ 0.8) → final think0 + v5 và đổi §4 sang v5.
- 31/10 22:50: **lát GPU ảnh hưởng kết quả** (#181): cùng model 7729, normal 2g (7989) 54.96 vs small 1g (7942) 55.29, 3/291 mẫu khác. A/B phải cùng lát: job e2e trên normal so với **7989**, trên small so với 7942/7730. think0 của DungTruong1610 (7973, normal) 59.92 vs 7989: Δ +4.96, P 0.99 (#177).
- 31/10: operator **bỏ D5** (distill qua synth teacher; pilot 7733/7734 không đạt G0, #65). Dồn sức cho hướng 3 (lý do trước tool call, #148) và WiSE-FT (#87). Gemma đã xoá khỏi cache; 7385 đã hủy. **Chỉ mở lại D5 khi cả hướng 3 (7912 vs 7730) và WiSE-FT (7784/7786 vs 7730) đều thua.**
- 29/10: operator đồng ý:
  - **E1**: fold lớn hold-out 10 app (#64), base 1545, train 801 / dev 291. **Đã tạo** (`python -m lifemate.dev_split --holdout-apps <10 app> --name app_holdout10`), thay dev-unseen 5 app làm thước đo chính (§4).
  - **D1**: taxonomy synth trung lập thay `DOMAINS`, hủy P2 (#65). `runs/synth_6845` không dùng để train.
  - **A1**: thêm Common Voice vi / FLEURS vi + ledger (#66).
  - **Dừng Q1** (Qwen3.5 trên persona split); Qwen3.5 thử lại ở bake-off trên fold lớn.
  - **Dừng RL** (#25).
  - Kế hoạch theo [2910_baseline-v2](architecture/v2_2910_baseline-v2.md).
- 29/10: runtime Baseline v2 R1–R4, R6 đã vào `main` (#55, #56, #58): reset KV cache mỗi mẫu, cờ tất định, soft reserve 3s, rails x-ref/`done:false` (bật mặc định), chia đoạn clip > 30s. Mốc dev291 cũ (63.52) chạy **trước** các thay đổi này; mốc mới là job 7101.
- 28/10: operator chọn đưa P30 thẳng vào `main`, không qua PR ([report P30](handoff/reports/P30.md)). Có hai thay đổi output contract của planner, áp dụng mặc định:
  - một lượt sai định dạng hoặc gọi tool không được cung cấp được thử lại 1 lần (`planner_retries`);
  - block `<tool_call>` cuối bị cắt mà JSON đã đủ thì vẫn nhận.
  Ngoài ra luôn bật:
  - chuẩn hóa đối số trước validate: hash khớp 0/40 → 40/40 trên mẫu train có ngày giờ viết tắt;
  - nạp model ngoài deadline;
  - dừng mềm khi còn dưới 5 giây;
  - dùng lại kết quả read lặp y hệt.
  Tùy chọn ASR `context_prompt` và `normalize_digits` mặc định **tắt**, chờ A/B trên 291 mẫu dev (`hpc/e2e_dev.sbatch`, công tắc `ASR_PROMPT=1` / `DIGITS=1`). Kế hoạch huấn luyện: [training-plan](training-plan.md).
- 28/10: operator xác nhận AUTHORIZATION §15(a) (§16): `public_test` được đưa lên HPC (quyền 700) để chạy inference public trên GPU; không bao giờ dùng để train/tune. §15(b) (teacher open-weights sinh dữ liệu) có hiệu lực.
- 28/10: bỏ yêu cầu review trước khi merge (ruleset vẫn bắt buộc PR); tác giả tự merge khi full tests pass (§16).
- 28/10: §14 cho phép `train_environment/` + `train/zaic_tools/` lên Datastore để chạy end-to-end dev trên GPU ([AUTHORIZATION](handoff/AUTHORIZATION.md)). Không có gì của `public_test`.
- 28/10: chạy end-to-end dev bằng `hpc/e2e_dev.sbatch` thay cho chạy CPU local.
- 28/10: noisy SFT (v3) không hơn v2 trên eval teacher-forced; chọn bằng end-to-end ([P22c](handoff/reports/P22c.md)).
- 27/10: giữ PhoWhisper-medium, bỏ large (lợi ích nhỏ, +0.78B tham số) ([P21](handoff/reports/P21.md)).

## 6. Rủi ro đang mở

1. Thời gian: OPD7 public9731 max28.598s, 7/634 mẫu >25s trên MIG; R2 hai seed max25.580s, bf16 max29.308s. Không là timing A/B cùng allocation; **A30/harness BTC chưa xác minh**, ảnh hưởng release. Image hiện có còn là soup5 B63.81.
2. ASR nghe nhầm tên riêng, động từ vẫn là nguồn mất điểm lớn nhất: với ASR 7244 trên dev291 (giọng chưa nghe, planner 8664 chưa học dev291), transcript gold hơn **+7.50** (CI90 [4.43, 10.76], 8665 vs 8666, #357); giọng Đà Nẵng WER 17.7% so với Hà Nội 8–9%.
3. [Contract chính thức đã đọc](planner-next-20261105/14-official-contract-20261107.md); còn mâu thuẫn A30 trong Rule và RTX5090 trong Guide. Packaging/notebook/training reproduction theo guide chưa hoàn thiện. Base CUDA13.2 đáp ứng cả hai câu CUDA; không chờ lại toàn bộ contract.
4. Bảng dev30 trộn ba thay đổi cùng lúc (v1→v3, greedy→beam 5, CPU→GPU); N=30.
5. ~~Mọi so sánh dùng dev291~~ → thay bằng dev-unseen (#45). dev30 quá nhỏ và lạc quan. dev-unseen 154 mẫu: sai số chuẩn khoảng ±4 điểm mỗi số.
6. Public (49.22) thấp hơn proxy dev291 (57.86) 8.6 điểm. Lý do chính có lẽ là tool lạ: 282/634 dự đoán public gọi tool không có trong train. Dev291 không đo được phần này; dùng dev-unseen (app-holdout) để đo.
7. **dev291 không dự đoán public**: 6769 hơn B0 5.66 trên dev291 nhưng public 48.44 so với 49.22. Chọn model theo dev291 có thể sai; từ giờ mọi ứng viên cần đo cả dev-unseen hoặc public trước khi chốt.
8. **Public ~49 không nhúc nhích** qua 4 bài nộp (lr, augmentation, ASR tốt hơn): 48.44–49.22. Trần planner với tool lạ khi ASR hoàn hảo (oracle fold lớn 7241) ≈ 51 → nút thắt public là planner trên tool lạ, không phải ASR. **31/10: đã vượt** — đổi base sang Qwen3.5 (final v2) đưa public lên 61.89 (final v1 Qwen3: 53.66), khớp với hướng fold lớn (#128).
9. **Quy luật đo (29/10):** e2e trên 291 mẫu dao động ±2–3 điểm vì planner đổi đáp án ở nhiều mẫu; public 634 mẫu dao động ±1.5. Chọn ASR theo **entity-error/WER** (hàng nghìn token, phương sai thấp), không theo e2e dev291: e2e large −2.74 nhưng public +1.82 so với medium. Thời gian max 18.1s trên MIG với ASR large: còn dư so với 30s nhưng phải đo lại trong Docker.
