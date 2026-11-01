# v4: nghiên cứu và kế hoạch planner tới final submission (01/11 → 16/11/2026)

> Viết ngày 01/11/2026, dựa trên `main` `d13244c` (đã có PR #203 sửa DPO). Đây là **kế hoạch planner duy nhất** của nhóm cho tới final submission v4. Tài liệu tự đứng được: phần cần dùng của [v4_3110_end-to-end-plan.md](v4_3110_end-to-end-plan.md) (research model/ASR/dữ liệu, kỹ thuật, tốc độ A30, tuân thủ, nguồn) đã được **chép lại** vào mục 4.5, 5.3, 6.3, 7 và 9. Nhóm không cần đọc v4_3110 nữa.
>
> Nhãn: **[số đo]** là số đã đo, kèm job, file hoặc URL; **[ước tính]** là suy luận có cơ sở; **[đề xuất]** là việc chưa làm; `[chưa kiểm chứng]` là claim chỉ có trong issue/brief/memory, chưa đọc được bằng chứng; `[uncertain]` là thông tin ngoài chưa kiểm hết. Tài liệu không trích văn bản dataset, không mở `train+public_test/`, không đọc `*_environment/`.
>
> Cách lấy số: đầu ra các job đọc qua SSH chỉ bằng `cat`/`ls`/`grep`/`sacct`/`squeue` ngày 01/11 (10:00–10:40), rồi tính cục bộ bằng logic của [compare_runs.py](../../training/compare_runs.py) và [analyze_errors.py](../../training/analyze_errors.py). Đầu ra public chỉ dùng để thống kê **không nhãn**, không dùng để chọn tham số.

## 0. Tóm tắt

1. **v3 không tăng public vì số fold bị thổi phồng, không phải lỗi ống nước.** 8011 chạy sạch: 631 ok, 3 lỗi, 0 timeout, đúng config [số đo: `runs/public_8011`].
2. **Mốc 7989 nhiều khả năng là một lần train rút thấp** (chưa có đối chứng seed). Bốn can thiệp khác hẳn nhau (think0, v5, augfix, mask) đều "thắng" 7989 +3.5…+5 nhưng hòa nhau (Δ ≤ 1.5, P 0.52–0.75) và cùng thắng một lõi 12 mẫu. Trên lõi đó 7989 đạt 0.08, model cũ 7463 đạt 0.70. Bỏ lõi, think0 chỉ còn khoảng +2 fold, v5/augfix/mask +0.3…+0.8 [số đo + ước tính, §1.3].
3. **Fold khác public về cấu trúc.** Fold dev 100% là mẫu phải ghi lên app lạ, không có mẫu gold rỗng; public có 54% mẫu chỉ dùng app quen. Snaps được thiết kế từ chính lỗi fold dev: fold bắn 13 lần (+3.30), public chỉ 3/634 lần [số đo, §1.4].
4. **Điểm mất lớn nhất là chọn sai tập tool trên app lạ** (fold 16.9 điểm; 24.5 trên 66 mẫu ASR chưa nghe), rồi giá trị và giờ (9.8), hỏi lại (8.0) [số đo, §2]. ASR trên public **không nhỏ** như fold báo: ước 5–9 điểm, vì public toàn giọng chưa nghe [ước tính].
5. **Ba đòn bẩy ưu tiên:** (1) sửa thước đo: fold-744 + đối chứng seed, cần decision; (2) dữ liệu app giả có nhãn sinh bằng code, cần decision; (3) rail giá trị/giờ theo luật và DPO/RPO lỗi của chính model, không cần decision (§5).
6. **Khả thi:** 70 chỉ đạt trong kịch bản lạc quan (≈ 10–20%), 80 và 90 không khả thi trước 16/11. Kỳ vọng thực tế 64–66 [ước tính, §5].
7. **Bước 0 hôm nay:** quota Datastore (chưa kiểm được), nộp lại DPO (PR #203 đã merge), đọc 8235/8244/8245 (8231 xong: an toàn, Δ 0), Docker bảo đảm bằng think0 62.14. Config container trên `main` vẫn là B0 [số đo, §6].

## 1. Vì sao v3 không tăng public

### 1.1. Số đã chốt (khớp [STATE](../STATE.md) §3, §5)

| Bản | Fold dev 291 (so mốc cùng lát) | Public 634 |
|---|---|---|
| final v2: Qwen3.5 + v3 (7898 → 7728) | mốc 7989 = 54.96 (model 7729 = 7907, lát normal) [số đo: `runs/e2e_7989/eval.json`] | **61.89** [số đo: portal, STATE §3] |
| think0 (7972 → 7973/8131) | 59.92, Δ +4.96, CI90 [+1.48, +8.47], P 0.99, W/L 47/35 [số đo: 8131 vs 7989] | — |
| snaps + rail (8009, model 7907) | 58.26, Δ +3.30, CI90 [+1.72, +5.03], P 1.00, W/L 11/0 [số đo] | — |
| **final v3 think0** + snaps (8005 → 8011) | (không có bản fold ghép) | **62.14**, Δ +0.25 so v2 [số đo: portal] |
| final v3 think, nghĩ mọi bước (8007 → 8008) | 7912: 60.63 vs 7730 55.29, Δ +5.33, P 0.99 (lát small) [số đo] | **61.46**, Δ −0.43 [số đo] |

Tổng kỳ vọng từ fold cho think0 + snaps vào khoảng +5…+8. Public thực tế +0.25, nằm trong mức nhiễu ±1.5 của public (STATE §6 mục 9).

### 1.2. Đã loại giả thuyết "ống nước" (H1–H8 của v4_3110)

- **8011 chạy sạch** [số đo: `runs/public_8011/run/journal.jsonl`, `llm.json`]:
  - 631 ok, 3 lỗi (0141 và 0511 gọi tool không được cài, 0388 hết bước), 0 timeout;
  - p50/p95/max 10.93 / 20.78 / 29.12 s trên lát 1g, 5 mẫu > 25 s;
  - config đúng: `planner_8005/merged`, `prompt_version` v3, `think_max_step` 0, `think_budget` 64, `value_snaps` [date, minutes, free_text, email].
  - Vậy loại H1 (trọng số dở), H2 (lệch config), H3 (timeout), H5 (decoder).
- H4 (Docker) không áp dụng vì điểm là JSONL public. Tuy vậy `configs/container/llm.json` vẫn là Qwen3-4B-2507 / prompt v1 / `prefix_cache: true`, và `asr.json` vẫn là PhoWhisper-medium [số đo: [llm.json](../../configs/container/llm.json), [asr.json](../../configs/container/asr.json)]. Đây là việc của bước 0 (§6).

### 1.3. Phát hiện 1: mốc fold là một lần train rút thấp; P(Δ>0) không tính phương sai giữa các lần train

**Số đo** (cục bộ, logic `compare_runs.py`, seed 20261029):

| So sánh | Δ | CI90 | P(Δ>0) | W/L |
|---|---|---|---|---|
| augfix 8001 (recipe 7907 y hệt, chỉ khác cây code đã sửa rò tên c431d14) vs 7989 | +3.52 | [+0.48, +6.59] | 0.97 | 37/31 |
| mask 0.4 8002 vs 7989 | +3.92 | [+0.27, +7.64] | 0.96 | 45/38 |
| v5 7987 vs 7989 | +3.99 | [+0.73, +7.22] | 0.98 | 39/28 |
| think0 8131 vs 7989 | +4.96 | [+1.48, +8.47] | 0.99 | 47/35 |
| **giữa các ứng viên:** 8001→7987 / 8001→8131 / 7987→8131 / 7987→8132 | +0.46 / +1.44 / +0.97 / +0.07 | rộng, đều cắt 0 | 0.60 / 0.75 / 0.67 / 0.52 | cân bằng |
| mask so với augfix (8002 vs 8001) | +0.40 | [−2.72, +3.65] | 0.59 | 37/36 |
| hai mốc cũ: 7463 (v1) vs 7730 (v3) | +0.49 | [−3.11, +4.16] | 0.59 | 40/36 |

- **Chồng lấn mẫu thắng** [số đo]: think0 ∩ v5 có 23 mẫu thắng chung; nếu độc lập chỉ kỳ vọng 6.3. Mọi cặp khác chung 20–26 mẫu. 12 mẫu được cả bốn can thiệp cùng thắng.
- **Trên 12 mẫu lõi đó** [số đo]:
  - mốc 7729 (7989/7730/7942) chỉ đạt **0.08**;
  - model cũ 7463 (không thuộc nhóm ứng viên) đạt **0.70**; 7912 đạt 0.74; 8132 đạt 0.81.
  - Đếm không vòng: có 20 mẫu 7729 = 0 mà 7463 = 1, chiều ngược lại 13 mẫu.
- **Bỏ 12 mẫu lõi**, Δ so 7989 còn [số đo; lõi chọn theo chính các run này nên phần "còn lại" bị thiên thấp, xem như ước tính dưới]:
  - think0 +1.95, v5 +0.69, augfix +0.30, mask +0.76;
  - think (7912, khác lát) +2.98;
  - snaps (8009) +2.79: snaps không nằm trong lõi.
- **Kết luận:** gate #128 so ứng viên với **một** lần train mốc. Bootstrap theo mẫu không thấy phương sai giữa hai lần train (seed, thứ tự dữ liệu, luồng ngẫu nhiên của augment). Nhiều "thắng" +3.5…+5 trên fold gần như chỉ là lần train 7729 xui trên ~12–20 mẫu [ước tính]. Phần thật của think0 trên fold vào khoảng **+2**. Nhân với tỉ lệ mẫu app lạ trên public (46%) thì còn khoảng **+0.9 public**, khớp với +0.25 ± 1.5 đo được [ước tính].
- **Chưa loại hẳn khả năng thứ hai:** có thay đổi chung nào đó ở mọi lần train sau trưa 31/10. Đã rà commit train/render giữa cây 7907 và các cây sau (2d16958, 903b490, 968f84b, c431d14): chỉ thấy augfix và các công tắc mặc định tắt [số đo: `git log`]. Phép thử quyết định là train lại recipe 7907 với seed khác (job M1, §6).

### 1.4. Phát hiện 2: fold đo trên một quần thể khác public, và fold dev đã bị dùng để thiết kế luật

**Cấu trúc fold** [số đo: [dev_split.py:50-61](../../src/lifemate/dev_split.py)]:
- dev = **mọi** mẫu có gold gọi một trong 10 app hold-out;
- train = mẫu **không cài** app hold-out nào.

Hệ quả:
- **Fold dev không có mẫu gold rỗng.** Vì vậy mọi thay đổi "hành động nhiều hơn" đều được thưởng: think0 hạ tỉ lệ rỗng 2.7% → 0.7%, nhóm "rỗng → có call" 5 thắng / 0 thua, +1.60 [số đo]. Train có 111/1545 mẫu gold rỗng (7.2%) và 217 mẫu có ask (14%) [số đo: phân tích đề bài §4.7].
- **Fold dev không có mẫu "chỉ dùng app quen".** Public thì có: 290/634 mẫu (45.7%) chạm 11 app lạ ở ít nhất một trong hai run 7728/8011, còn **344 mẫu (54%) chỉ dùng app quen** [số đo]. Fold không đo được tác dụng của think0 trên 344 mẫu này.
- **Fold dev cùng 18 persona với fold train** (split persona chỉ có 15 + 3 persona [số đo: `data/split.json`]). Public có vẻ dùng persona mới: chỉ 6/107 giá trị kiểu địa chỉ trong đầu ra public trùng với đầu ra fold [ước tính, bằng chứng yếu].
- **ASR fold lạc quan** (ASR đã nghe 225/291 clip), nhưng đây **không** phải lý do think0 lệch: think0 tăng +4.41 trên 225 mẫu đã nghe và +6.83 trên 66 mẫu chưa nghe [số đo; n = 66 nhỏ].

**Fold dev đã thành dữ liệu thiết kế:**
- Snaps (commit `763f130`) được viết từ audit 161 mẫu fail của 7942 **trên chính fold dev**. 7/14 call đổi đã khớp gold ngay trên fold trước khi chạy gate, và 8009 đo lại trên cùng 291 mẫu, nên đó là số **trong mẫu**.
- Số lần snap bắn [số đo: journal]: fold 8009 bắn **13 lần** / 291 mẫu (date 5, email 3, minutes 3, text 2), 11 thắng 0 thua; public 8011 chỉ bắn **3 lần** / 634 mẫu (email 2, date 1). Lợi thật trên public ≤ 3/634 mẫu ≈ ≤ 0.5 điểm [ước tính].
- #200 cũng đi theo lối đó: retry nhắm `train_1141` của fold, taxonomy chạy trên 8131.

### 1.5. Phát hiện 3: think0 xáo trộn public nhiều như fold, nhưng đúng/sai gần ngang nhau

Phân loại thay đổi đầu ra, loại trừ nhau theo thứ tự ưu tiên:
1. rỗng ↔ có call;
2. thêm/bớt ask;
3. đổi tập tool ghi;
4. cùng tool ghi nhưng đổi giá trị;
5. chỉ đổi read;
6. chỉ đổi thứ tự.

Đọc/ghi phân theo động từ tên tool. Phép phân này kiểm được: mọi mẫu "chỉ đổi read" đều giữ nguyên `state_hash` [số đo]. "App lạ" nghĩa là call thuộc 11 app chỉ có ở public ([phân tích đề bài §4.5](../LifeMate_Zalo_AI_Challenge_2026_Phan_tich_de_bai_va_hang_muc_code.md)) trên public, hoặc 10 app hold-out trên fold.

| Kiểu thay đổi | Public 8011 vs 7728: app lạ / app quen (số đổi hash) | Fold 8131 vs 7989: số mẫu (đổi hash) | Fold W/L | Fold Δ điểm |
|---|---|---|---|---|
| Đổi tập tool ghi | 59 (55) / 23 (22) | 42 (38) | 14/8 | +2.13 |
| Cùng tool ghi, đổi giá trị | 57 (36) / 62 (32) | 52 (22) | 16/11 | +1.81 |
| Rỗng ↔ có call | 8 (5) / 16 (8) | 8 (5) | 5/0 | +1.60 |
| Thêm/bớt ask | 11 (9) / 15 (12) | 19 (16) | 4/5 | −0.23 |
| Chỉ đổi read (hoặc nội dung ask) | 40 (0) / 21 (0) | 27 (0) | 7/11 | −0.69 |
| Chỉ đổi thứ tự | 2 (0) / 3 (0) | 4 (1) | 1/0 | +0.34 |
| **Tổng** | **317 (179)**: 177/290 mẫu app lạ, 140/344 mẫu app quen | **152 (82)** / 291 | 47/35 | **+4.96** |

[số đo: `runs/public_{7728,8011}/submission.jsonl`, `runs/e2e_{7989,8131}`]

- **Tỉ lệ đổi gần như bằng nhau:** fold 52% (đổi hash 28%), public 50% (đổi hash 28%). Phân bố kiểu đổi cũng giống nhau. Giá trị bị đổi trên public chủ yếu là văn bản tự do (68 mẫu), giờ (30), ID (24) [số đo].
- **Áp tỉ lệ thắng của fold cho từng kiểu sang số đếm public thì dự báo +5.3 public; thực tế +0.25** [ước tính]. Nghĩa là trên public, các thay đổi của think0 đúng/sai gần ngang nhau.
- **Thống kê không nhãn gần như không đổi** [số đo]:

  | | 7728 (v2) | 8011 (think0) | 8008 (think) |
  |---|---|---|---|
  | rỗng | 7.9% | 6.3% | 6.5% |
  | ask | 9.9% | 9.8% | **12.3%** |
  | call/mẫu | 2.24 | 2.29 | 2.27 |
  | read/mẫu | 1.11 | 1.11 | 1.07 |
  | mẫu chạm app lạ | 43.1% | 44.0% | 42.9% |
  | bước LLM/mẫu | 3.15 | 3.21 | 3.16 |

- **Cơ chế khớp với tài liệu** (chi tiết §4.1):
  - Lý do teacher viết khi **đã thấy gold**, nên dạy model "chốt tên tool trước" (answer-conditioned rationalization).
  - Lý do chưng cất chỉ thêm khoảng +1 trên SFT mạnh (Tool-N1).
  - Nghĩ làm model hăng chọn tool quen khi có tool gây nhiễu (Reasoning Trap, Qwen3-4B: DT 24.0 → 32.1%).

### 1.6. Kết luận và thước đo đề xuất

**Nguyên nhân, xếp theo bằng chứng:**
1. **Mốc rút thấp + gate không tính phương sai train** (§1.3), mạnh. Giải thích được vì sao bốn can thiệp không liên quan đều "thắng".
2. **Quần thể fold khác public** (§1.4), mạnh. Không có mẫu gold rỗng, không có mẫu chỉ dùng app quen, cùng persona với train.
3. **Fold dev bị dùng để thiết kế luật** (§1.4), mạnh với snaps (in-sample, 13 vs 3 lần bắn).
4. **Lý do teacher thấy đáp án** (§1.5, §4.1), trung bình. Giải thích vì sao phần thật của think0 nhỏ.

**Không phải nguyên nhân:** ống nước (§1.2), ASR sạch trên fold (§1.4), kiểu thay đổi (§1.5).

**Thước đo đề xuất [đề xuất, đổi thước đo là thứ đã chốt ở STATE §4 → cần issue `decision` + người dùng duyệt]:**

- **(M-a) Fold-744 = 291 fold dev + 453 mẫu "bị loại".** 453 mẫu này cài app hold-out nhưng gold không gọi nó; model fold chưa từng thấy chúng vì chúng bị loại khỏi train fold [số đo: 1545 − 801 − 291 = 453; 75/453 thuộc persona dev nên ASR chưa nghe].
  - Tập này có đủ những gì fold thiếu: mẫu gold rỗng, ask, mẫu chỉ app quen có app lạ cài làm nhiễu. Tỉ lệ mẫu app lạ là 39%, gần public 46%.
  - Báo kèm tập con 141 mẫu ASR chưa nghe (66 + 75).
  - **Không** trọng số theo phân bố đầu ra public, để tránh vùng xám "tune trên public".
- **(M-b) Gate có phương sai train:** mốc là **≥ 2 lần train** của recipe mốc (seed khác). Ứng viên thắng khi Δ so với **trung bình** các mốc > 0 với P ≥ 0.8, **và** Δ lớn hơn độ chênh giữa hai mốc. Nếu Δ < 2 thì ứng viên cũng phải chạy 2 seed.
- **(M-c) Kỷ luật thiết kế luật:** luật/rail chỉ được thiết kế trên train gold (replay) hoặc trên nửa A của fold dev (`data/app_holdout10_dev_half_a`, 147 mẫu); gate chạy trên nửa B + 453.
- **Kiểm ngược trước khi chốt:** M-a/M-b phải dự báo đúng chiều hai điểm public đã có: think0 +0.25, think −0.43 (sai lệch ≤ 1.5). Cần 4 e2e trên 453 mẫu (job M2, §6).

## 2. Ngân sách lỗi

### 2.1. Bảng loại trừ nhau (mỗi mẫu một nhóm, gán theo tag của evaluator)

Phương pháp: `errors.json` của evaluator ([analyze_errors.py:20-44](../../training/analyze_errors.py)), ưu tiên theo thứ tự act/rỗng → ask → tập tool → tham số thừa/thiếu → giờ → giá trị → thứ tự. Điểm mất = Σ(1 − score)/N × 100. Thứ tự ưu tiên ảnh hưởng cách chia; "tập tool" gồm cả read thừa/thiếu.

| Nhóm lỗi | Fold 8131 think0, app lạ (291) | Trong đó ASR chưa nghe (66) | dev291 7464 Qwen3.5 v1, app quen (291) | Public 62.14 [ước tính] | Độ tin cậy |
|---|---|---|---|---|---|
| Sai tập tool (gọi tool khác, thiếu, thừa) | **16.86** (65 mẫu) | **24.50** | 9.60 | **≈ 16** | mạnh (fold, dev); ước tính cho public |
| Hỏi lại sai chỗ (thừa hoặc thiếu ask) | 8.02 (24) | 6.06 | 4.12 | ≈ 5 | mạnh |
| Sai giá trị: văn bản, ID, số | 6.01 (26) | 9.09 | 4.18 | ≈ 6.5 | mạnh |
| Sai giờ/ngày | 3.78 (11) | 3.03 | 1.37 | ≈ 2 | mạnh |
| Tham số tùy chọn thừa/thiếu | 4.73 (23) | 4.04 | 4.10 | ≈ 4 | mạnh |
| Hành động khi gold rỗng / không gọi gì | 0.69 (2) | 0 | 3.09 | ≈ 1.7 | mạnh (fold không có gold rỗng) |
| **Tổng mất** | **40.08** | 46.73 | 26.47 | 37.86 thật; mô hình ước 35.8 | — |

- Nguồn: [số đo: `runs/e2e_8131`, `runs/e2e_7464` eval.json + errors.json; tập ASR chưa nghe = persona dev `data/split.json`].
- Cột public là [ước tính] theo mô hình hỗn hợp: public ≈ 0.46 × (app lạ, giọng chưa nghe ≈ fold 66 mẫu) + 0.54 × (app quen ≈ dev291). Mô hình ước tổng mất 35.8, thực tế 37.86. Hai model khác nhau (think0 và v1), nên đây chỉ là bậc độ lớn.
- **Mô hình hỗn hợp cũng giải thích public** [ước tính]: phần app lạ của public vào khoảng 50–54, phần app quen khoảng 70–72 → 0.46 × 52 + 0.54 × 71 ≈ 62.3. Thu hẹp **hết** khoảng cách app lạ/app quen chỉ cho khoảng **+8 public**.

### 2.2. Cách nhìn thứ hai: call lệch đầu tiên (#200)

[`training/fold_errors.py`](../../training/fold_errors.py) trên 8131, số lấy từ README "Tiến độ thí nghiệm" (`[chưa kiểm chứng]`: output gốc nằm trong #200, tôi không chạy lại vì script cần train gold mà task này không được mở):

| Nhóm (call lệch đầu tiên) | Điểm mất |
|---|---|
| Sai giá trị tham số (văn bản tự do, giờ kiểu "10 giờ tối") | 13.4 |
| Sai tool | 8.4 |
| Tham số tùy chọn / sai tên tham số | 6.2 |
| Hỏi lại (thừa + lẽ ra phải hỏi) | 5.5 |
| Còn lại (không gọi gì, thiếu/thừa call, lỗi) | ≈ 6.6 [ước tính: 40.1 − 33.5] |
| Lát chồng: ASR WER > 0.15 | 4.3 (chồng lên các nhóm trên) |

Hai cách chia khác nhau ở chỗ quy lỗi. Một mẫu vừa thiếu một read vừa sai giá trị sẽ vào "tập tool" ở 2.1, nhưng vào "giá trị" ở 2.2 nếu call lệch đầu tiên là call có giá trị sai. Cộng hai cách nhìn, **ba nhóm lớn nhất** là:
1. chọn tool / tập tool trên app lạ;
2. giá trị (văn bản tự do + giờ);
3. tham số tùy chọn và hỏi lại.

### 2.3. ASR: fold báo thấp hơn thực tế trên public

- Oracle transcript gold, Qwen3 [số đo: STATE §3]:
  - dev291 +8.0 (7082 vs 6852, ASR medium 6462);
  - fold +3.55 tổng (7241 vs 7240), nhưng **+14.4 trên 66 clip ASR chưa nghe**.
- Public toàn giọng ASR chưa nghe (persona mới). Ước phần ASR gây ra trên public là **5–9 điểm**, chồng lên các nhóm planner [ước tính, có tính ASR large 7244 tốt hơn 6462: entity-error 12.71% vs 17.53%].
- "ASR chỉ 4.3" (#200) đúng cho fold, **không** đúng cho public.

### 2.4. Số còn thiếu → phân tích đề xuất

| Thiếu | Cách lấy | Tài nguyên |
|---|---|---|
| Tách ngân sách 2.1/2.2 theo app của call lệch (hold-out hay quen) trong cùng mẫu fold | Mở rộng `fold_errors.py` thêm cột "app của call lệch đầu tiên" | CPU cục bộ, train gold, vài giây [đề xuất] |
| Oracle ASR cho planner hiện tại (Qwen3.5 think0) trên 141 mẫu ASR chưa nghe | e2e với transcript gold (`TRANSCRIPTS=gold`, như 7082/7241) | 1 job normal ≈ 40 phút [đề xuất] |
| Ngân sách trên 453 mẫu bị loại (app quen + app lạ cài làm nhiễu, có gold rỗng) | Job M2 (§6) | 4 × ≈ 55 phút normal |

## 3. Không phải ở đâu

Mỗi hàng là một hướng đã đo, hoặc trần quá thấp để chiếm slot trước 16/11. "Trần" là mức tối đa có thể lấy được, không phải kỳ vọng.

| Hướng | Số đo | Trần còn lại | Ghi chú |
|---|---|---|---|
| Đổi LLM < 5B khác | Không có model < 5B thô, permissive, có tiếng Việt mà mạnh hơn Qwen3.5-4B (bảng 4.5.2) | 0 | Qwen3 → Qwen3.5 là bước base cuối cùng (+8.36 fold, +8.23 public) |
| Đổi ASR khác | Không có ASR permissive nào có số tiếng Việt độc lập tốt hơn PhoWhisper-large FT (bảng 4.5.1); Qwen3-ASR-0.6B zero-shot WER 32.92% [số đo: #28] | 0 cho tới 16/11 | Qwen3-ASR-1.7B làm tổng 6.55B > 6B |
| Speech-LLM hợp nhất | Không model nào thỏa cả bốn điều kiện (bảng 4.5.5) | 0 | — |
| Constrained decoding | 0 lỗi định dạng, 0 call bị SDK từ chối (L10, v2.1 §2.1) | ≈ 0 | — |
| Query snap (`SNAP=1`) | 7950 vs 7942: 291/291 hòa, Δ 0.00 [số đo] | ≈ 0 | gold đã nguyên văn 256/279 |
| Hammer che tên thêm trên augfix | 8002 vs 8001 +0.40, P 0.59 [số đo] | < 1 | Augfix là sửa lỗi đúng, giữ cho mọi lần train sau (§5) |
| Prompt v5 | Không nghĩ: +3.99 vs 7989, nhưng chủ yếu từ lõi 12 mẫu (§1.3); với think0: 8132 vs 8131 −0.90, P 0.32 [số đo] | < 1 | Đổi prompt cần decision; không đáng |
| Think ở mọi bước | public 61.46 vs 61.89 (−0.43) [số đo]; ask tăng lên 12.3%; max 29.3 s | âm | Giữ think0 |
| D4 trên Qwen3.5 | 7732 vs 7730: −1.11, P 0.30 [số đo] | âm | — |
| WiSE-FT α 0.6 / 0.8 | −0.43 / −0.87 [số đo] | âm | — |
| Prompt v4 (query nguyên văn bằng luật trong prompt) | −0.75 so v3 [số đo] | âm | — |
| Ask bias logit | +1 trên nửa A (144 mẫu): 43.98 vs 45.65 [số đo: 7978]; −1/−2/−4 đều 45.65 [số đo: 7951–7953], có thể vì bias chưa bắn ở định dạng XML trước bản sửa #172 (e3ecb31) `[chưa kiểm chứng]` | ≈ 0 | Lệch ask theo chiều khác nhau giữa các tập (L3) |
| ASR `context_prompt` dán cả mẫu | entity-error 15.12% vs 12.71%, WER 17.2% vs 8.80% [số đo: 7928] | âm | Khác với danh sách bias **ngắn, có thứ tự** (§5, L5) |
| Beam lớn hơn / trung bình checkpoint ASR | Không giúp (L8) [số đo: handoff 30/10] | ≈ 0 | — |
| RL nhiều ToolEnv (#25) | +0.32 dev291 [số đo]; vi phạm tinh thần "một ToolEnv/mẫu" | — | Đã khóa code (2d16958) |
| D5 synth do teacher sinh cả hội thoại | G0 không đạt: 36/109 lặp câu vào history, 5/15 giọng trợ lý [số đo: 7733/7734] | — | Synth kiểu mới (nhãn sinh bằng code) là hướng khác, §4.3 |
| Value snaps hiện có trên public | Bắn 3/634 [số đo] | ≤ 0.5 | Đã có trong 62.14 |
| Retry sau tool không được cài (#200) | 8231 vs 8131: 59.92 = 59.92, 291/291 hòa; chỉ `train_1141` đổi (giờ có call, điểm vẫn 0); lỗi 1 → 0; max 18.3 s [số đo: `runs/e2e_8231`]. Public có 2 mẫu như vậy (0141, 0511) | ≤ 0.3 | An toàn, giữ trong code; không cần chạy lại public chỉ vì nó |
| Snapshot prefix (#183) | 8079: Δ +0.02, p50 −13% nhưng 1 timeout 32.1 s, 14 dòng khác [số đo] | 0 điểm | Chỉ giá trị latency, chưa an toàn |
| causal_conv1d | probe 8234: mỗi bước 0.273 → 0.258 s (1.06×), sai khác trọng số ≤ 0.044 trong ngưỡng 0.05 [số đo: `logs/conv1d_probe_8234.out`]; e2e 8235 đang chạy | 0 điểm, ≈ 6% latency | Bật nếu 8235 không đổi điểm |
| Few-shot truy hồi từ train | ToolACE App. G: LLaMA-3.1-8B + top-3 kém cả zero-shot [số đo: ToolACE] | âm | Kéo model về tool quen, tăng prefill |
| GER: LLM tự sửa transcript (zero-shot) | 0–9% tương đối, thường âm với Whisper đã FT [số đo: HyPoradise, Ma 2024] | âm | — |
| Kiểm top-2 / bỏ phiếu K lần sinh | Chỉ có số ở 70B; tốn 3–5 lần sinh mỗi bước | — | Không vừa ngân sách 30 s |
| Merge adapter FC tổng quát (TIES/DARE) | Không có paper / adapter cho Qwen3.5-4B | — | — |
| GRPO một bước trên SFT mạnh | Tool-N1: SFT → RL 83.17 vs RL thuần 83.24 vs Reason-SFT 82.71 [số đo: 2505.00024 Bảng 3] | ≈ +0.5 | Cần decision; chi phí 3–5× DPO |

## 4. Research

**Cách làm (01/11/2026):** ba lượt research song song, mỗi lượt một câu hỏi: (a), (b), (c)+(d). Mỗi lượt phải mở paper/model card (bản HTML hoặc abs) trước khi ghi số. Tôi tự kiểm lại abstract của hai nguồn 2026 quan trọng nhất (Answer-Conditioned CoT, Execution-First). Số nào abstract không xác nhận được đều ghi `[uncertain]`. Ngày truy cập mọi URL ngoài: **2026-11-01**, trừ mục 4.5 (31/10/2026). Paper chỉ là tài liệu tham khảo; luật "phát hành trước 26/10/2026" áp cho **model và dữ liệu dùng để train/chạy**, không áp cho paper.

### 4.1. (a) Vì sao nghĩ trước call giúp tool quen mà không giúp tool lạ

| Nguồn | Model | Số chính [số đo của paper] | Áp dụng cho LifeMate |
|---|---|---|---|
| The Reasoning Trap, [2510.22977](https://arxiv.org/html/2510.22977v2) (10/2025, v2 04/2026) | Qwen3-4B-2507, Qwen3-8B, Qwen2.5-7B | Ảo giác tool, NTA (không có tool) / DT (chỉ có tool gây nhiễu):<br>• Qwen3-4B Instruct → Thinking: 3.4/24.0 → 29.4/32.1% (Bảng 5)<br>• Qwen3-8B tắt → bật nghĩ: 4.1/36.2 → 5.4/56.8%<br>Biện pháp trên ReCall-7B:<br>• prompt: 90.2/100 → 87.5/98.9 (gần như vô ích)<br>• DPO: 55.8/71.4, nhưng reward 0.45 → 0.34 | Kịch bản DT giống tool lạ: nghĩ làm model hăng chọn tool quen. Khớp với 8008: ask tăng, public −0.43 |
| FunReason, [2505.20192](https://arxiv.org/html/2505.20192v1) (05/2025) | Qwen2.5-Coder-7B, Llama-3.2-3B | • CoT trung bình 350.7 token, call 31.1 token: loss bị lý do chi phối<br>• HumanEval: base 0.866, SFT thường 0.470, FunReason 0.841<br>• Loss tách α·L_think + β·L_call; lý do lọc bằng LLM-judge | Cân loss giữa lý do và call; lý do dài làm quên. Bản HTML mới đổi tên phương pháp (SSB/HDR) `[uncertain]` |
| Nemotron Tool-N1, [2505.00024](https://arxiv.org/html/2505.00024) (04/2025) | Qwen2.5-7B/14B | Bảng 3, cùng 5,518 vết:<br>• SFT không lý do 81.47<br>• SFT có lý do chưng cất 82.71<br>• SFT → RL 83.17; RL thuần 83.24<br>Bảng 4 (reward): nhị phân + format think 84.82, nhị phân không think 81.94, chi tiết 83.74 | Lý do chưng cất chỉ +1.2 trên SFT mạnh ("imitative reasoning"); khớp với phần thật của think0 (§1.3) |
| ToolRL, [2504.13958](https://arxiv.org/html/2504.13958) (04/2025) | Qwen2.5 1.5B/3B/7B, Llama-3.2-3B | Qwen2.5-3B BFCL:<br>• raw 33.04<br>• SFT400 + GRPO 46.42<br>• GRPO cold start 52.98<br>Reward độ dài làm tụt: 52.98 → 48.89 | SFT trên vết chưng cất dễ học thuộc; không thưởng lý do dài |
| Hammer, [2410.04587](https://arxiv.org/html/2410.04587v2) (10/2024) | 1.5B/4B/7B | BFCL Hammer-4B 76.05, 7B 83.92; ablation che tên chỉ có hình `[uncertain]` | Model dựa vào tên. Nội bộ: che tên trên augfix chỉ +0.40 (8002 vs 8001) |
| ToolGT (template), [2509.18076](https://arxiv.org/html/2509.18076) (09/2025) | LLaMA-3.1-8B, Mistral-7B | Không nghĩ / CoT tự do / template:<br>• LLaMA-3.1-8B: 72.16 / 74.74 / 75.28<br>• Mistral-7B: 66.51 / 69.16 / 71.40 | Template "đọc tài liệu tool → trích tham số → kiểm call" tốt hơn CoT tự do |
| R2IF, [2604.20316](https://arxiv.org/html/2604.20316) (04/2026) | Qwen2.5 1.5–7B, Llama3.2-3B | • ACE (lý do có thật sự giúp ra call đúng): reward nhị phân −0.12 → R2IF +0.05<br>• BFCL Llama3.2-3B 72.21; bỏ reward "nhắc đúng đặc tả tham số" còn 69.26 | Lý do tự do có thể không giúp ra call; nên thưởng lý do bám đặc tả schema |
| Execution-First traces, [2607.29175](https://arxiv.org/abs/2607.29175) (07/2026) | "Qwen variants", tới 9B | Abstract (tôi tự kiểm): không tính loss trên lý do (masked) cho đáp án tốt hơn tính loss toàn bộ, nhất là ở 9B. Bảng 2 (subagent đọc): 4B 59.5% vs 35.0%, 9B 86.0% vs 17.5% `[uncertain]`; abstract không nêu Qwen3.5-4B | Loss trên lý do viết sau khi biết đáp án (post-hoc) có hại |
| Answer-Conditioned CoT, [2607.14552](https://arxiv.org/abs/2607.14552) (07/2026) | "instruction-tuned reasoning model" | Abstract (tôi tự kiểm):<br>• train trên chuỗi viết **khi đã thấy đáp án** làm giảm độ chính xác, tới ~27 điểm ở bài khó nhất<br>• hại đến từ chỉ dẫn "lập luận tới đáp án", không phải từ việc thấy đáp án<br>• bộ lọc đúng/sai không phát hiện được<br>Subagent: MATH-500 95.1 vs 78.9; prompt "suy ra trước" gỡ ~2/3 mức hại `[uncertain]` | Đúng tình huống của mình: teacher Qwen3.5-35B-A3B viết lý do khi thấy gold call (#148) |
| Ada-RS, [2602.19519](https://arxiv.org/html/2602.19519v1) (02/2026) | Qwen3-8B LoRA | Đúng 89.24% khi chỉ nghĩ ở 6.1% mẫu, so mốc DPO 63.82% khi nghĩ 100% `[uncertain về thiết lập]` | Dạy model tự quyết khi nào nghĩ |

**Cơ chế, có bằng chứng:**
1. **Lý do viết khi đã thấy đáp án** dạy model chốt tên tool ngay từ đầu. Với tool lạ, cái tên được chốt là lấy từ trí nhớ train (Answer-Conditioned CoT; mạnh với toán, gián tiếp với tool).
2. **SFT trên lý do chưng cất là bắt chước** (Tool-N1 +1.2; ToolRL; Execution-First). Lợi nhỏ trong phân phối, có thể âm ngoài phân phối.
3. **Nghĩ làm model hăng hành động** (Reasoning Trap, đo trên đúng họ Qwen3-4B). Nội bộ: trên fold, think0 hạ rỗng 2.7% → 0.7%, được thưởng chỉ vì fold không có gold rỗng (§1.4).
4. **CoT tự do không bám tài liệu tool** (ToolGT, R2IF ACE âm). Khớp với public: 317 mẫu đổi mà net chỉ +0.25.

**Công thức huấn luyện để lý do bám mô tả tool lạ [đề xuất]** (cả năm đều chỉ dùng train gold khi train, không đổi input inference):

| # | Công thức | Bằng chứng | Chi phí cho 4B LoRA [ước tính] |
|---|---|---|---|
| R1 | **Lý do không thấy gold, lọc bằng code** (kiểu STaR, [2203.14465](https://arxiv.org/abs/2203.14465)): model hiện tại (hoặc teacher **không** được xem gold) sinh K = 4 lý do cho bước 0; chỉ giữ lý do mà call sinh ngay sau nó khớp gold (tên + tham số đã chuẩn hóa). Mẫu không có lý do nào đạt thì dùng teacher với prompt "suy ra trước, chỉ đối chiếu ở cuối" | Answer-Conditioned CoT, STaR; trung bình | Sinh 801 × 4 lý do ≤ 64 token, chủ yếu là prefill ~8K token: 1–2 h lát normal; cộng 1 lần SFT ≈ 2 h |
| R2 | **Template trích từ schema, kiểm bằng code:** ý định → cụm mô tả tool (trích nguyên văn từ `description`) → tham số bắt buộc lấy đúng tên trong schema, giá trị lấy từ transcript/gợi ý ITN → thiếu gì thì hỏi. Code loại lý do khi: nhắc tham số không có trong schema, giá trị không có trong lời nói, hoặc nêu tên tool trước cụm mô tả | ToolGT, R2IF, FunReason; trung bình | ≈ 1 lần SFT (lý do sinh bằng code + teacher viết lại) |
| R3 | **Giảm trọng số loss trên lý do** (α 0.1–0.3); giữ nguyên lý do lúc chạy | Execution-First, FunReason; trung bình | Chỉ đổi loss; 1 lần SFT |
| R4 | **Lý do sinh trên bản ghi đã đổi tên** (augfix rename 0.3): lý do không thể bám tên thật | Hammer; yếu–trung bình | Gộp vào R1/R2 |
| R5 | GRPO reward nhị phân chỉ trên call (không thưởng độ dài), trộn mẫu "phải hỏi / không có tool phù hợp" | Tool-N1, ToolRL, Reasoning Trap | 5–15× SFT; **cần issue decision** (operator đã dừng hướng RL, #25) |

**Cách đo:** e2e trên fold-744 (M-a), **2 seed** cho cả mốc think0 hiện tại lẫn ứng viên (M-b). Đo thêm tỉ lệ rỗng/ask trên 453 mẫu: không được tăng hành động khi gold rỗng.

### 4.2. (b) Preference/RL từ lỗi của chính model, trên model đã SFT mạnh

| Nguồn | Model | Trước → sau [số đo của paper] | Dữ liệu preference | Mốc có phải SFT mạnh? |
|---|---|---|---|---|
| When2Call, [2504.18851](https://arxiv.org/abs/2504.18851) (NAACL 2025) | Minitron 4B / 8B | • MC F1 48.1 → 51.0 / 49.4 → 52.4<br>• ảo giác tool 4.3 → 1.9% / 7.0 → 1.2%<br>• BFCL AST 51.7 → 54.0 / 57.5 → 62.5<br>• irrelevance 67.5 → 77.4 / 61.0 → 78.1 | 10,500 cặp off-policy tổng hợp (gọi / hỏi / không trả lời được), KL 0.05 | Có (SFT in-domain) |
| DiaTool-DPO, [2504.02882](https://arxiv.org/abs/2504.02882) (SIGDIAL 2025) | LLaMA3-8B | • slot 0.639 → 0.917; relevance 0.826 → 0.913; call 0.843 → 0.857<br>• model 8B riêng: relevance tụt 0.913 → 0.826<br>• DPO **không** SFT trước: sụp (0.205) | 16,794 cặp off-policy, β 0.5 | Có (CPT + SFT) |
| ToolRL, [2504.13958](https://arxiv.org/abs/2504.13958) | Qwen2.5-3B / 7B | 3B: SFT400 34.08 → +GRPO 46.42, cold start 52.98; 7B: SFT4k 36.53 (tụt so raw 41.97) | 4k mẫu | **Không** (SFT yếu) |
| Tool-N1, [2505.00024](https://arxiv.org/abs/2505.00024) | Qwen2.5-7B | SFT → RL 83.17 vs Reason-SFT 82.71 (**+0.46**) | xLAM + ToolACE | Có |
| Magnet, [2503.07826](https://arxiv.org/abs/2503.07826) | Qwen2.5-Coder 7B / 14B | • BFCL-v3 62.73 → 64.64 / 66.83 → 68.01<br>• relevance 66.7 → 83.3 / 72.2 → 88.9 | 4,556 cặp gần on-policy (negative do chính model SFT sinh), loss SFT + λ·mDPO | Có |
| Iterative RPO, [2404.19733](https://arxiv.org/abs/2404.19733) | Llama-2-70B | GSM8K: SFT 63.5; DPO **không NLL** 60.3 (tụt); DPO + NLL 73.1 → 81.6 sau 4 vòng | cặp on-policy chấm theo gold, không env | Có |
| Tajwar et al., [2404.14367](https://arxiv.org/abs/2404.14367) (ICML 2024) | — | Dữ liệu on-policy + gradient âm thắng offline/MLE (định tính) | — | — |
| Nemotron 3 Nano, [2512.20848](https://arxiv.org/abs/2512.20848) (App. C) | — | DPO on-policy sau SFT/RL: ảo giác tool GPQA 8.33 → 0.7%; ~10k cặp đủ cho lợi tương tự | loss SFT 0.2 + DPO 1.0 + KL 0.05 | Có |

**Kết luận (b):**
- **Lợi điển hình trên SFT mạnh** là +0.5…+3 tổng điểm (Tool-N1 +0.46, Magnet +1.2/+1.9, When2Call MC F1 +3). Trên mốc yếu thì +6…+17 (ToolRL). Lợi dồn vào **ask/act, ảo giác tool, irrelevance**; bằng chứng cho giá trị tham số yếu.
- **Điều kiện thất bại:**
  - không SFT trước;
  - **thiếu số hạng NLL**: log-prob của chosen giảm;
  - cặp lệch về phía hỏi/từ chối: model quá thận trọng, AST tụt;
  - lớp có ít cặp thì bị quên;
  - cặp off-policy quá dễ phân biệt;
  - < ~2k cặp.
- **Cho LifeMate [đề xuất]:** DPO + NLL (RPO; `loss_type ['sigmoid','sft']`, đúng như train_dpo trên TRL 1.17.1).
  - Pipeline hiện có đã sinh **2,385 dòng cặp** (bỏ 109 dòng quá dài, 829 dòng do nguồn) [số đo: `logs/dpo_8003.out`], tức là đủ ngưỡng thử.
  - Cặp hiện sinh từ model **không nghĩ** (cross-fit 7958). Nếu thắng thì phải sinh lại từ adapter think0 trước khi gộp.
  - Thêm cặp on-policy: teacher-forced, mỗi bước lấy 4–8 mẫu ở T ≈ 0.7, giữ mẫu sai so với gold step. Không mở ToolEnv.
  - Đầu vào phải là transcript ASR như lúc chạy.
- **Kỳ vọng [ước tính]:** fold +0.5…+2.5 (giữa ≈ +1.5), public +0.3…+1.5. Rủi ro −1 nếu model quá thận trọng.
- **GRPO một bước** để sau: trên SFT mạnh chỉ thêm khoảng +0.5 mà tốn gấp 3–5 lần; **cần issue decision**.

### 4.3. (c) Sinh app/tool giả với nhãn kiểm bằng code, tránh lỗi đã làm D5 thất bại

| Nguồn | Pipeline và bước kiểm | Kích cỡ / tỉ lệ lọc | Kết quả model ≤ 8B [số đo của paper] | License |
|---|---|---|---|---|
| APIGen-MT, [2504.03601](https://arxiv.org/abs/2504.03601) (04/2025) | Pha 1 sinh **blueprint** (task + action gold) → kiểm JSON → thực thi trong env, so diff state → kiểm policy bằng unit test → LLM committee bầu đa số, sửa qua reflection. Pha 2 mới sinh hội thoại bằng simulator người dùng; chỉ giữ trajectory qua cả kiểm state lẫn kiểm output | Task đạt 70% khi có feedback (28% khi không); trajectory 67% | xLAM-2-8b: BFCL v3 72.83, τ-bench retail 58.2 | **Data và model CC-BY-NC-4.0 → loại**, chỉ dùng phương pháp |
| ToolACE, [2409.00920](https://arxiv.org/abs/2409.00920) (09/2024) | API tự tiến hóa (26,507 API, 390 domain) → hội thoại multi-agent → kiểm bằng rule (API rõ, call chạy được, nhất quán, bắt câu trộn ngôn ngữ) + model checker | 11.3k dòng trên HF; tỉ lệ lọc không công bố | ToolACE-8B: API-Bank call 71.18 → 75.94 (so Llama-3.1-8B) | Dataset Apache-2.0 |
| Toucan, [2510.01179](https://arxiv.org/abs/2510.01179) (10/2025) | 495 MCP server chạy thật → task do 5 model mở sinh → LLM judge 6 tiêu chí → trajectory do teacher → lọc bằng rule (lỗi kết nối, không call, tool lỗi, PII) | 1,527,259 trajectory; SFT 119.3K | Qwen2.5-7B: BFCL v3 55.10 → 58.26; τ²-telecom tụt 16.70 → 10.50 `[uncertain: bảng HTML vỡ]` | Apache-2.0 |
| BUTTON, [2410.12952](https://arxiv.org/abs/2410.12952) (ICLR 2025) | Bottom-up: task nguyên tử → ghép thành task phức → sinh hàm; user agent được dặn "giữ kín các bước giải"; kiểm bằng LLM yes/no | 8k mẫu (GPT-4o) | Llama3-8B GTA: Arg 2.2 → 32.3 | Repo CC-BY-4.0; output GPT-4o có thể kèm điều khoản `[uncertain]` |
| Schema-Guided Dialogue, [1909.05855](https://arxiv.org/abs/1909.05855) (2019) | **Simulator bằng code** sinh outline có nhãn → người viết lại thành lời, bị buộc "lặp chính xác giá trị slot", giao diện chặn nộp nếu thiếu | — | — | Tiền lệ sát nhất: nhãn từ code, lời từ người/LLM |

**Vì sao D5 hỏng và cách tránh:**
- D5 cho teacher sinh **cả** hội thoại lẫn history, rồi tin nhãn teacher. Hậu quả: 36/109 mẫu lặp câu hiện tại vào history, 5/15 câu người dùng có giọng trợ lý [số đo: 7733/7734].
- Mọi pipeline thành công ở bảng trên đều tách hai việc: **code sinh và thực thi nhãn**, teacher **chỉ viết lời**, và code có quyền bác.

**Công thức tối thiểu ~5 ngày, 1 lát normal [đề xuất; mở lại synth là "cần issue decision + người dùng duyệt" vì STATE §5 đã bỏ D5]:**

1. **Catalog bịa** (ngày 1):
   - khoảng 30 app / 100 tool, tạo bằng cách **biến đổi schema của train**: đổi tên app/tool/param và mô tả theo taxonomy trung lập D1, giữ nguyên kiểu (fuzzy, enum, ngày giờ, số, `x-ref`, `x-one-of`);
   - kiểm bằng JSON Schema validator;
   - **không** nhìn hay chép 11 app public.
2. **Simulator + blueprint** (ngày 1–2):
   - Simulator Python riêng: CRUD trên state giả, hash bằng code. Không dùng SDK BTC, không đọc `*_environment/`.
   - Blueprint theo mẫu kịch bản train: search → read → write qua `x-ref`; create có giờ; thiếu slot → `sys.ask_missing_info`; không có tool phù hợp → gold rỗng. Giá trị lấy từ state.
   - Thực thi blueprint, rồi kiểm schema, kiểm `x-ref` resolve được, kiểm diff state.
   - Dạng nói của giờ/số do code sinh ("22:00" → "mười giờ tối", "22 giờ").
3. **Lời người dùng do teacher viết, code kiểm** (ngày 2–3):
   - Input chỉ gồm ý định của lượt hiện tại, các chuỗi bắt buộc và persona. **Không đưa history thô** (gốc của lỗi lặp 36/109).
   - Code kiểm:
     1. mọi slot xuất hiện nguyên văn (NFC, lowercase);
     2. không chứa slot của lượt khác;
     3. không chung n-gram ≥ 5 với các lượt trước;
     4. regex chặn giọng trợ lý;
     5. round-trip ITN (`vi_itn`) ra đúng giờ/số gold;
     6. giới hạn độ dài;
     7. viết theo phong cách ASR.
   - Trượt thì sinh lại tối đa 3 lần rồi bỏ.
4. **Train và đo** (ngày 4–5):
   - Synth chiếm ≤ 30–40% hỗn hợp với 1545 bản ghi thật.
   - Đo trên fold-744, 2 seed. Ở bước đo trên fold, synth **không** được sinh từ 10 app hold-out (biến đổi schema chỉ dùng app trong fold train).

**Chi phí [ước tính]:**
- khoảng 4–5k hội thoại × ~3 lượt × ≤ 2 lần thử ≈ 30k lần sinh × ~150 token;
- teacher Qwen3.5-35B-A3B cần lượng tử 4-bit để vừa 32 GB (hoặc chạy trên lát large);
- tổng 2–6 GPU-giờ sinh dữ liệu + 1 lần train fold + 1 lần train final.

**Kỳ vọng [ước tính]:** +1…+4 trên phần app lạ, ≈ 0 trên app quen, tức +0.5…+2 public; có thể âm (Toucan có tập con tụt).

**Rủi ro luật:** dữ liệu synth tự sinh sau 26/10 có bị coi là "dữ liệu ngoài" không là câu hỏi cho BTC (Q3, §8). License teacher phải ghi vào ledger.

### 4.4. (d) Chép nguyên văn / copy span cho giá trị văn bản tự do và giờ

**Bằng chứng nội bộ** [số đo]:
- L4: 256/279 query của gold là nguyên văn lời người dùng (v2.1 §2.2).
- Query snap (F1 ≥ 0.8) không đổi gì trên fold (7950: 291/291 hòa), nên model **đã** chép query đúng ở hầu hết các ca chấm fuzzy.
- Lỗi giá trị còn lại tập trung ở **trường không-fuzzy** (title, tên, nội dung phải khớp chính xác) và **giờ trong ngày** ("10 giờ tối", #200).
- Snap `free_text` chỉ bắn 2 lần trên fold, 0 lần trên public.

| Nguồn | Số chính [số đo của paper] | Áp dụng |
|---|---|---|
| Spoken Function Calling, [2608.05126](https://arxiv.org/abs/2608.05126) (08/2026) | Qwen3-32B: 64.02 trên text → 48.96 qua ASR; nút thắt là tên riêng và số | Ưu tiên snap giá trị + biasing ASR hơn giảm WER chung |
| When the API Speaks the Wrong Language, [2608.11715](https://arxiv.org/abs/2608.11715) (08/2026) | Lỗi trội: đúng tool nhưng giá trị sai ngôn ngữ; Qwen2.5-7B ALC 41.51 → 65.14 (SFT) → 68.10 (GRPO); khi dịch dữ liệu họ giữ nguyên enum, ID, tên riêng | Nếu trộn dữ liệu tiếng Anh dịch: giá trị phải giữ đúng ngôn ngữ người dùng |
| Lost in Execution, [2601.05366](https://arxiv.org/abs/2601.05366) (01/2026) | Lỗi trội đa ngữ là giá trị tham số sai ngôn ngữ (định tính) | Như trên |
| ToolSandbox, [2408.04682](https://arxiv.org/abs/2408.04682) (08/2024) | Canonicalization: GPT-4o 76.6, Hermes-2-Pro-7B 19.9, Mistral-7B 6.1 | Đừng để model nhỏ tự chuẩn hóa giờ; dùng luật |
| ToolDec, [2310.07075](https://arxiv.org/abs/2310.07075) (2023) | FSM theo schema: lỗi cú pháp → 0; tác giả ghi rõ chuỗi tự do không được ràng buộc | Constrained decoding không sửa giá trị (khớp L10) |
| TRADE, [1905.08743](https://arxiv.org/abs/1905.08743) (2019) | Copy từ hội thoại đoán được giá trị chưa thấy; MultiWOZ JGA 48.62% | Copy span là cơ chế đúng cho slot mở |
| SGD, [1909.05855](https://arxiv.org/abs/1909.05855) | Slot non-categorical đoán bằng span start/end, categorical bằng phân loại | Đúng phép tách fuzzy / không-fuzzy / enum của LifeMate |
| Duckling `Time/VI`, [github.com/facebook/duckling](https://github.com/facebook/duckling) (BSD) | Corpus: "8 giờ tối nay" → 20:00, "3 giờ rưỡi chiều" → 15:30, "11 giờ kém 15" → 10:45; không có ca "10 giờ tối" | Tham chiếu để viết luật và test; không cần ship Duckling (Haskell) |
| NeMo-text-processing ITN `vi`, [github.com/NVIDIA/NeMo-text-processing](https://github.com/NVIDIA/NeMo-text-processing) (Apache-2.0) | Có giờ/phút/rưỡi/kém, **không** đổi sáng/chiều/tối sang 24h | Thiếu đúng phần mình cần |
| Streaming ITN tiếng Việt, [2505.24229](https://arxiv.org/abs/2505.24229) | Neural, dữ liệu 50k câu không công khai | Không dùng được |

Không có paper nào đo trực tiếp "ràng buộc span" cho LLM tool calling; bằng chứng là gián tiếp (DST copy, SGD).

**Kết luận (d) [đề xuất]:**
1. **Đo trước, không đổi inference** (CPU, train gold + transcript ASR cross-fit):
   - với từng tên tham số, đo tỉ lệ gold là span của **transcript ASR** (sau NFC, lowercase, bỏ dấu câu) và tỉ lệ dự đoán của model là span;
   - mô phỏng rail rồi đếm số ca lật đúng → sai và sai → đúng.
   - Chỉ bật cho tham số có gold-span ≥ 90% và số ca lật xấu ≈ 0 trên replay 3,541 gold call (như R1 đã làm: 0 đổi).
2. **Giờ trong ngày bằng luật**, không giao cho model:
   - "sáng": giữ nguyên;
   - "trưa": 11–12 giữ, 1–2 → +12;
   - "chiều"/"tối": h < 12 → h + 12;
   - "đêm"/"khuya": 9–11 → +12, 1–4 giữ;
   - "12 giờ đêm" → 00:00 `[cần đối chiếu gold]`.
   - Hai cách áp:
     - **(i) rail hẹp** sau decode: khi lời nói có từ chỉ buổi rõ ràng và giờ model ghi lệch **đúng 12 giờ** so với luật thì thay. Không đổi prompt, **không cần decision**.
     - **(ii) sửa khối gợi ý v3** để nêu giờ 24h. Đổi nội dung prompt và parity train/inference, nên **cần decision**.
   - Bật khi precision ≥ 98% trên replay train gold.
3. **Trường fuzzy:** giữ như hiện tại (query snap đo = 0). Chỉ cân nhắc rail span khi giá trị chứa token không có trong lời nói.
4. **Trường không-fuzzy văn bản** (title, name):
   - không snap về ASR thô vì gold là chữ chuẩn (hoa/thường, dấu);
   - snap về enum, `x-ref` hoặc giá trị đã đọc được từ kết quả tool;
   - với title, đo trước rồi mới cắt filler đầu câu ("nhắc tôi…").
   - Khi train: giữ nhãn nguyên văn nhất quán (dữ liệu đã có sẵn).

### 4.5. Kế thừa research 31/10/2026 (chép từ v4_3110 §3, kèm lượt phản bác)

Cách làm ngày 31/10: ba lượt research độc lập (ASR tiếng Việt; LLM function-calling < 5B; kỹ thuật tool lạ + speech-LLM + tốc độ A30), rồi một lượt phản bác từng ứng viên chưa bị loại (ngày phát hành, license, số tham số thô, tiếng Việt). Số tham số lấy từ HF API `safetensors.total` khi có; model chỉ ship ONNX/.pt/.nemo ghi `[uncertain]`. Luật áp dụng:
- < 6B tổng (đếm thô; lượng tử hóa không làm giảm), LLM < 5B;
- phát hành trước 26/10/2026;
- license không NC hay research-only (Gemma/Llama/NVIDIA Open Model License = "cần operator duyệt");
- đầu vào là tiếng Việt nói;
- ≤ 30 s/mẫu trên A30.

#### 4.5.1. ASR tiếng Việt: ứng viên thay hoặc bổ trợ PhoWhisper-large

| Model | Tham số thô | License | Phát hành | WER tiếng Việt (nguồn) | Kết luận |
|---|---|---|---|---|---|
| **vinai/PhoWhisper-large** (đang dùng) | 1,609,692,160 (đếm trong repo, job 7774) | BSD-3 | 2023-12-19 | Paper: VIVOS 4.67, CMV-vi 8.14; bảng gipformer cùng evaluator: VIVOS 4.73, CV 8.60, FLEURS 12.62. In-domain dev291 sau FT: WER 8.80, entity-error 12.71 **[số đo]** | Giữ làm mốc; chỉ thay nếu model nhỏ hơn đạt ≤ 8.80 / ≤ 12.71 trên dev291 |
| vinai/PhoWhisper-medium | 763,857,920 (thô) | BSD-3 | 2024-02-18 | Paper: VIVOS 4.97, CMV-vi 8.27; in-domain FT 7121: WER 9.15, entity 14.78 **[số đo]** | Dự phòng nếu cần dư 0.8B tham số cho LLM |
| openai/whisper-large-v3-turbo | 808,878,080 | MIT | 2024-10-01 | Không có số vi chính thức; bên thứ ba 9.02 trên VIVOS+FLEURS `[uncertain]` | Chỉ là base để FT nếu cần giảm latency ASR (decoder 4 lớp) |
| Qwen/Qwen3-ASR-0.6B | 938,008,576 | Apache-2.0 | 2026-01-28 | Tech report: FLEURS vi 8.52; bảng gipformer: VIVOS 10.23, CV 16.68. Nội bộ zero-shot dev 32.92% (#28) | Cân nhắc chỉ vì có biasing qua prompt; phải FT và vượt 8.80 in-domain. Tổng 5.14B |
| Qwen/Qwen3-ASR-1.7B | 2,349,217,408 | Apache-2.0 | 2026-01-28 | FLEURS vi 5.55, VIVOS 7.17, CV 10.76 | **Loại với LLM 4.2B**: tổng 6.55B > 6B; decoder Qwen3-1.7B bên trong có thể bị tính là "LLM thứ hai" `[chưa kiểm chứng với BTC]` |
| nvidia/parakeet-ctc-0.6b-Vietnamese | ~600M (.nemo) `[uncertain]` | NVIDIA Open Model License → cần operator duyệt | 2026-01-15 | Tự báo VIVOS 5.96, CV20 8.58, FLEURS 6.86; evaluator gipformer: VIVOS 7.76, CV 11.40, FLEURS 16.11 | Cân nhắc thấp; bản code-switching Việt–Anh, chỉ ship `.nemo` |
| g-group-ai-lab/gipformer1.5-68M-rnnt | 68M `[uncertain]` | MIT (chỉ tag) | 2026-08-21 | Tự báo VIVOS 4.25, CV 6.45, FLEURS 12.65 | Không công bố dữ liệu train (rủi ro trùng test), cần runtime sherpa-onnx |
| zzasdf/viet_iter3_pseudo_label (Zipformer ~68M) | ~68M `[uncertain]` | Apache-2.0 (chỉ tag) | 2025-04-20 | Bên thứ ba: FLEURS 10.19, CV13 9.58 | Cân nhắc thấp: nhãn giả, không model card |
| Meta Omnilingual ASR (CTC_1B / LLM_300M) | 975M / 1.63B | Apache-2.0 | 2025-11 | Chỉ có số cho bản 7B (CER vi 5.4) | Chỉ xét sau khi đo trên dev; runtime fairseq2 |
| openai/whisper-large-v3 | 1,543,490,560 | Apache-2.0 | 2023-11-07 | large-v2 zero-shot FLEURS vi 10.3 | Loại: không hơn PhoWhisper |
| nvidia/canary-1b-v2, parakeet-tdt-0.6b-v3 | — | CC-BY-4.0 | 2025-08 | Không hỗ trợ tiếng Việt | Loại |
| facebook/mms-1b-all, seamless-m4t-v2-large, khanhld/chunkformer-large-vie, hynt/Zipformer-30M, wav2vec2 vi (3 bản) | — | **CC-BY-NC** (Zipformer-30M: NC-ND) | — | ChunkFormer VIVOS 4.18 / CV 6.66 | **Loại vì license** |
| Qualcomm PhoASR-whisper-small | 241,734,912 | BSD-3-Clear + Qualcomm Responsible AI License ("research and educational") | 2026-07-06 | N-WER 8.20 | Loại chờ operator |
| doanhlt/cabin-asr-vi-zipformer-offline-r4 | 68.6M | Apache-2.0 | **2026-10-30** | FLEURS 7.54, CV13 8.10 | **Loại: sau hạn 26/10/2026** |

Dữ liệu ASR thêm:
- `thanhnew2001/VietSuperSpeech`: paper ghi "non-commercial research purposes only" → **loại**.
- `linhtran92/viet_bud500`: cc-by-nc-sa-4.0 → **loại**.
- Common Voice vi / FLEURS vi đã có ledger ([data-ledger.md](data-ledger.md)).

Lượt phản bác đã xác nhận ngày, license, tham số. Đính chính:
- PhoWhisper chỉ có tag BSD-3 trên HF, text license nằm ở GitHub VinAI;
- Qwen3-ASR-0.6B nêu rõ tiếng Việt;
- gipformer/zzasdf không có file LICENSE.

**Kết luận ASR [ước tính]:** không có model nào vừa permissive vừa có số tiếng Việt độc lập tốt hơn PhoWhisper-large đã FT in-domain. Hướng còn lại là biasing theo ngữ cảnh với danh sách **ngắn, có thứ tự** trên PhoWhisper hiện có (4.5.3 A1–A2).

#### 4.5.2. LLM function-calling < 5B

| Model | Tham số thô | License | Phát hành | Tool-calling (nguồn) | Tiếng Việt | Prefix cache | Kết luận |
|---|---|---|---|---|---|---|---|
| **Qwen/Qwen3.5-4B** (đang dùng) | 4,659,865,088 (HF, có vision); **bản text ship trong repo 4,205,751,296** (job 7774) | Apache-2.0 | 2026-03-02 | Card tự báo: BFCL-V4 50.3, TAU2 79.9 | Card "201 ngôn ngữ", không nêu tên tiếng Việt `[uncertain]`; nội bộ: fold +8.36, public +8.23 so Qwen3 **[số đo]** | Không (GDN hybrid) | **Giữ**; chi phí là latency |
| Qwen/Qwen3-4B-Instruct-2507 | 4,022,468,096 | Apache-2.0 | 2025-08-05 | BFCL-v3 61.9; Gorilla V4 35.68 / multi-turn 22.12 | Blog Qwen3 nêu tiếng Việt | Có | Dự phòng duy nhất có prefix cache; thua 8.36 fold |
| Qwen/Qwen3-4B-Thinking-2507 | 4,022,468,096 | Apache-2.0 | 2025-08-05 | BFCL-v3 71.2 | Như Qwen3 | Có | **Không**: Reasoning Trap (ảo giác tool 3.4 → 29.4%) |
| Qwen/Qwen3.5-2B | 2,274,069,824 | Apache-2.0 | 2026-03-02 | BFCL-V4 43.6, TAU2 48.8 (card) | Như Qwen3.5 | Không | Chỉ để nhường tham số cho Qwen3-ASR-1.7B; planner yếu hơn |
| Nanbeige/Nanbeige4-3B-Thinking-2511 | 3,933,637,120 | Apache-2.0 | 2025-11-20 | Gorilla V4 51.40 / multi-turn 51.12 | en, zh | Có | Không: không có tiếng Việt |
| nvidia/NVIDIA-Nemotron-3-Nano-4B-BF16 | 3,973,556,832 | NVIDIA Nemotron Open Model License | 2026-03-16 | BFCL-v3 61.1 | Chỉ English | Không | Không |
| microsoft/Phi-4-mini-instruct | 3,836,021,760 | MIT | 2025-02-19 | — | Không có vi | Có | Loại |
| HuggingFaceTB/SmolLM3-3B | 3,075,098,624 | Apache-2.0 | 2025-07-08 | "BFCL 92.3", không rõ bản | 6 ngôn ngữ châu Âu | Có | Loại |
| ibm-granite/granite-4.0-micro / h-micro | 3,402,836,480 / 3,191,396,096 | Apache-2.0 | 2025-10-02 | BFCL-v3 59.98 / 57.56 | Không có vi | Có / Không | Loại |
| mistralai/Ministral-3-3B-Instruct-2512 | 3,849,090,048 | Apache-2.0 | 2025-12-02 | — | Không vi | Có | Loại |
| google/gemma-3-4b-it | 4,300,079,472 | Gemma Terms | 2025-03-10 | Gorilla V4 19.62 / multi-turn 0.38 | 140+ | Có | Loại |
| google/gemma-4-E2B-it / E4B-it | 5,123,178,051 / 7,996,156,490 | Apache-2.0 | 2026-04-02 | TAU2 24.5 / 42.2 | SEA-HELM vi 61.19 (E2B) | Có | **Loại vì vượt 5B thô** |
| meta-llama/Llama-3.2-3B-Instruct | 3,212,749,824 | Llama Community | 2024-09-25 | Gorilla V4 21.95 / 4.00 | Không vi | Có | Loại |
| Salesforce/xLAM-2-3b-fc-r | 3,085,938,688 | **CC-BY-NC-4.0** | 2025-03-26 | Gorilla V4 41.22 / multi-turn 58.38 | en | Có | Loại vì license |
| MadeAgents/Hammer2.1-3b; katanemo/Arch-Agent-3B | ~3.09B | NC / research | 2024-12 / 2025-06 | V4 29.71 / 35.36 | — | Có | Loại vì license |
| LiquidAI/LFM2-2.6B; arcee-ai/AFM-4.5B; tiiuae/Falcon-H1-3B | 2.57B / 4.62B / 3.15B | LFM / Apache-2.0 / Falcon-LLM | 2025 | — | Không vi | — | Loại |

Lượt phản bác:
- Checkpoint HF của Qwen3.5-4B là `Qwen3_5ForConditionalGeneration` (có vision encoder 24 lớp). BTC sẽ đếm **4,659,865,088** nếu ship nguyên checkpoint, nên **phải ship bản text-only** (4,205,751,296).
- Không model card nào của Qwen3.5 hay Qwen3-2507 nêu tên tiếng Việt; bằng chứng tiếng Việt là gián tiếp cộng nội bộ.

**Kết luận:** chỉ còn họ Qwen. "Mới" chỉ có thể nằm ở dữ liệu, mục tiêu huấn luyện và runtime.

**Ba sự thật về runtime:**
1. Qwen3.5 (GDN hybrid) **không có prefix cache đầy đủ** trong vLLM/SGLang trước 26/10/2026 (vLLM chỉ có `align` theo block 528 token; PR "all" đóng không merge; issue #45238). Snapshot trạng thái phải tự làm trong `llm_backend` (#183, 8079 chưa an toàn).
2. **flash-linear-attention trên sm_80** (A30): có bug bf16 ở backward (fla 0.5.2, issue #1598). Forward chưa ai kiểm trên A30, nên phải kiểm trong Docker.
3. Qwen3-4B-Instruct-2507 là **dự phòng có prefix cache** (p95 LLM 16.0 → 11.4 s, A/B 6445), đổi lại mất ~8 điểm.

#### 4.5.3. Kỹ thuật có bằng chứng (ASR → LLM, tool lạ)

| # | Kỹ thuật | Bằng chứng | Áp dụng | Mức |
|---|---|---|---|---|
| A1 | Prompt biasing cho Whisper, có xếp hạng từ (Hou et al., Interspeech 2025) | whisper-large-v3-turbo: prompt 100 từ giảm B-WER 10.4/19.7 → 7.8/15.2; > 500 từ mất tác dụng; top-50 bằng scorer → 5.4/10.0; thứ tự quan trọng; prompt chỉ toàn từ đúng làm WER tổng 3.23 → 4.93 | Danh sách **ngắn, có thứ tự** (tên liên hệ trong history/tool_results, app đã cài); khác `context_prompt` dán cả mẫu đã thua (7928) | Trung bình (chỉ tiếng Anh) |
| A2 | Lớp biasing học được vs prompt speech-LLM (Huber & Waibel 2026) | Whisper + lớp biasing: Earnings-21 B-WER 18.73 → 9.79; Qwen3-ASR-1.7B qua prompt 21.59 → 11.28 nhưng 15.69 với 250 distractor | Chỉ đưa thực thể liên quan tới mẫu | Trung bình |
| A3 | Trie-based biasing zero-shot (Liu, Peng, Chng 2025) | B-WER −43/−44% | Cần biến thể chữ, không dùng TTS (operator đã loại TTS) | Trung bình |
| A4 | GER bằng LLM (HyPoradise; Ma 2024) | Zero-shot 0–9% tương đối, thường âm với Whisper đã FT | **Không** cho planner tự sửa transcript | Mạnh (âm) |
| A5 | Xếp hạng N-best theo ngữ cảnh + khớp phiên âm (Asano, COLING 2025) | Recall sửa lỗi +34% | So tên trong kết quả `contacts.search` với transcript theo âm tiết | Yếu–trung bình |
| A6 | Spoken Function Calling (ACM MM 2026) | whisper-turbo làm Qwen3-32B tụt 64.02 → 48.96 | Ưu tiên biasing + snap giá trị | Trung bình |
| B1 | Che tên tool/tham số (Hammer) | BFCL 73.04/76.05/83.92 | Nội bộ: +0.40 trên augfix (8002 vs 8001) | Trung bình → **nội bộ yếu** |
| B2 | Prompt dựa trên mô tả tool (Hsieh 2023; EasyTool) | Docs 0-shot ≥ 10–16-shot; EasyTool giảm 70–97% token docs | Prompt v5 đi hướng này: không cộng dồn với think0 | Trung bình |
| B3 | Preference từ lỗi của chính model | §4.2 | §4.2 | Mạnh |
| B4 | RL reward kiểm được, không env | §4.1, §4.2 | Cần decision | Mạnh trên SFT yếu; yếu trên SFT mạnh |
| B5 | Sinh quỹ đạo có kiểm (APIGen-MT, ToolACE, Toucan, BUTTON) | §4.3 | §4.3 | Mạnh về nguyên tắc |
| B6 | Few-shot truy hồi từ train | ToolACE App. G: kém cả zero-shot | Không làm | Trung bình (âm) |
| B7 | Nghĩ ngắn trước call | §4.1 | Giữ think0; không think dài/mọi bước | Mạnh |
| B8 | Kiểm top-2 / self-consistency (ToolVerifier) | Chỉ có số ở 70B (81.43 → 89.52) | Loại dưới 30 s | Yếu |
| B9 | Merge adapter (TIES/DARE) | Không có paper tool-calling | Loại | Yếu |
| B10 | Chuyển giao xuyên ngữ (English Is Not All You Need 2026; 2608.11715; 2601.05366) | Thêm 1 ngôn ngữ vào SFT: +9.27% ngôn ngữ đó, +3.38% zero-shot | Trộn Toucan/ToolACE dịch phần lời người dùng; giữ giá trị đúng ngôn ngữ; **cần decision** | Trung bình |

#### 4.5.4. Dữ liệu tool-calling công khai (đều tiếng Anh trừ ghi chú; dùng bất kỳ cái nào **cần issue decision + ledger**)

| Dataset | License | Phát hành | Kích cỡ | Kết luận |
|---|---|---|---|---|
| Agent-Ark/Toucan-1.5M | Apache-2.0 | 2025-10-01 | 1,527,259 quỹ đạo (paper) | Dùng được: subset đa dạng tool |
| Team-ACE/ToolACE | Apache-2.0 | 2024-08-21 | 11.3k hội thoại | Dùng được |
| nvidia/When2Call | CC-BY-4.0 | 2025-04-26 | 15k SFT + 9k cặp preference | Dùng được; trúng lỗi act/ask |
| glaiveai/glaive-function-calling-v2 | Apache-2.0 (tag) | 2023-08-15 | 113k | Ưu tiên thấp |
| NousResearch/hermes-function-calling-v1 | Apache-2.0 (tag) | 2024-08-14 | ~11k | Định dạng `<tool_call>` khớp |
| ToolBench | Apache-2.0 | 2023-07-27 | 126k | Nhiễu; nguồn cặp DPO |
| phamhai/Vietnamese-Function-Calling-Test | Apache-2.0 | 2024-11-19 | 2,899 mẫu **tiếng Việt**, single-turn | Dev probe hoặc trộn nhỏ |
| AmazonScience/massive-agents | `[chưa kiểm chứng]` | 2025 | MASSIVE định dạng BFCL, có vi-VN | Kiểm license trước |
| Salesforce/xlam-function-calling-60k | tag CC-BY-4.0 nhưng text "research purposes only" | 2024-06-13 | 60k | **Loại** |
| Salesforce/APIGen-MT-5k | CC-BY-NC-4.0 | 2025-04-29 | 5k | **Loại** (chỉ dùng phương pháp) |
| BFCL data | Apache-2.0 | — | eval | Không train |

Vùng xám phải tránh: chọn subset theo **tiêu chí đa dạng** (số tham số, độ sâu lượt, họ domain trung lập), **không** mở catalog public để chọn.

#### 4.5.5. Speech-LLM hợp nhất: không có ứng viên

| Model | Tham số thô | License | Tiếng Việt nói | Kết luận |
|---|---|---|---|---|
| Qwen3-Omni-30B-A3B-Instruct | 35,259,818,545 | Apache-2.0 | Có | Loại (35B); teacher tiềm năng cho dev |
| Qwen2.5-Omni-3B | 5,537,120,672 | Qwen Research (NC) | — | Loại |
| Voxtral-Mini-3B-2507 | 4,676,271,104 | Apache-2.0 | Không | Loại |
| Phi-4-multimodal-instruct | 5,574,460,384 | MIT | Không | Loại |
| gemma-3n-E2B-it | 5,439,438,272 | Gemma (cần duyệt) | "140 ngôn ngữ nói", không có danh sách | Borderline, không đủ bằng chứng |
| gemma-3n-E4B-it | 7,849,978,192 | Gemma | — | Loại |
| granite-speech-3.3-2b | 3,009,285,376 | Apache-2.0 | Không | Loại |
| ultravox-v0_5-llama-3_2-1b | ~1.9B `[uncertain]` | MIT + Llama | Có tag vi | Loại: planner 1B |
| Step-Audio-2-mini, Kimi-Audio, MiniCPM-o-2.6, GLM-4-Voice | 8–10B | — | en/zh | Loại |

#### 4.5.6. Tốc độ trên A30 so với lát MIG đã đo

Nguồn: trang NVIDIA A30/H200 và MIG user guide (31/10/2026). A30: BF16 165 TFLOPS dense, 933 GB/s, 24 GB. MIG H200: 1g.18gb = 1/7 SM, 1/8 bộ nhớ; 2g.35gb = 2/7 SM, 2/8 bộ nhớ.

| | 1g.18gb | 2g.35gb | A30 | A30 / 1g | A30 / 2g |
|---|---|---|---|---|---|
| Băng thông (decode) | ~600 GB/s | ~1,200 GB/s | 933 GB/s | 1.56× nhanh hơn | 0.78× |
| BF16 dense (prefill) | ~141 TFLOPS | ~283 TFLOPS | 165 TFLOPS | 1.17× nhanh hơn | 0.58× |

[ước tính, `[uncertain]`: H200 dense ≈ 989 TFLOPS, chia tuyến tính theo lát, bỏ qua khác biệt kernel Ampere/Hopper.]

**Đính chính v4_3110 §3.5 và handoff 30/10:** cả bốn job public 7728 (final v2), 8008, 8011, 8012 đều chạy trên **small 1g.18gb**, không phải 2g [số đo: `sacct -j 7728,8008,8011` → `gres/gpu:1g.18gb=1`; 8012 partition small]. Kịch bản xấu "A30 chậm hơn 2g 42%, max 25.6 s thành ~44 s" vì vậy không áp dụng.

Hệ quả:
- **Mọi số public đều đo trên lát 1g** (8011: max 29.12 s; 7728: 25.59 s). Theo bảng trên, A30 nhanh hơn 1g cả prefill (1.17×) lẫn decode (1.56×), nên max dự kiến trên A30 ≈ **≤ 25 s** [ước tính].
- Thời gian trên 1g dao động tới ~2.5× giữa hai lần chạy cùng mẫu (8012 public_0055: 30.3 s, trong khi 8008 cùng mẫu 12.3 s) [số đo]. Dao động này có thể do lát MIG dùng chung; A30 của BTC là GPU riêng `[uncertain]`.
- Mốc e2e fold chạy trên normal 2g (7989: max 15.4 s), nên không dùng được để suy ra timing public.
- Lề chọn: max ≤ 25 s trên 1g (STATE §4) **và** đo lại trong Docker trên GPU Ampere nếu có (§8).

## 5. Đòn bẩy và dải điểm

### 5.1. Đòn bẩy

Mốc là public **62.14** (think0, 8011). Nhiễu public ±1.5 (STATE §6 mục 9).
- **Trần** = số điểm public tối đa của nhóm lỗi mà đòn bẩy nhắm tới (§2.1, cột public [ước tính]).
- **Δ public** ghi theo ba mức thận trọng / kỳ vọng / lạc quan, đều là [ước tính].
- **Lề thời gian:** max ≤ 25 s trên 1g; A30 dự kiến nhanh hơn 1g (§4.5.6).

| # | Đòn bẩy | Nhóm lỗi nhắm | Trần | Bằng chứng | GPU-giờ [ước tính] | Thời gian chạy | Rủi ro luật | Decision? | Δ public |
|---|---|---|---|---|---|---|---|---|---|
| **L0** | **Sửa thước đo:** fold-744 + mốc 2 seed + kỷ luật nửa A/B (M-a, M-b, M-c ở §1.6) | Không tự thêm điểm. Là điều kiện để thấy được các đòn bẩy +1…+2 | — | §1.3, §1.4 | M1 2 × 2.6 h + M2 4 × 0.9 h ≈ 9 h (normal) | 0 | Không | **Có** (STATE §4 thước đo/gate) | 0 / 0 / 0, nhưng tránh chọn nhầm |
| **L1** | **Rail giờ trong ngày** (buổi → 24h, chỉ khi lệch đúng 12h) + **rail giá trị không-fuzzy** về enum / `x-ref` / giá trị đã đọc | Giờ ≈ 2, giá trị ≈ 6.5 | ≈ 8 | #200 ("10 giờ tối"), ToolSandbox, phương pháp replay của R1 (0/3,541 đổi) | 1 e2e fold-744 ≈ 1.5 h | ≈ 0 | Không: chỉ dùng input inference | Rail: không. Sửa gợi ý v3: **có** | 0 / +0.7 / +1.5 |
| **L2** | **DPO/RPO** từ lỗi cross-fit + on-policy, có NLL; nếu thắng thì sinh lại cặp từ adapter think0 | Ask ≈ 5, ảo giác trong tập tool | ≈ 8 | §4.2 (mạnh cho ask/act); 2,385 cặp sẵn có | DPO 3–5 h + sinh lại cặp 1.5 h + e2e | 0 | Không: không mở ToolEnv, chỉ train gold | Không (đề xuất 1 của v2.1, 8003 đã chạy không cần decision) | 0 / +0.8 / +2 |
| **L3** | **Lý do v2:** không thấy gold, lọc bằng code (R1) + template trích schema (R2) + α loss lý do 0.2 (R3) | Tập tool trên app lạ, ask | ≈ 16 (chung với L4) | §4.1 (trung bình) | sinh 1–2 h + train fold 2 × 2 h + e2e 2 × 1.5 h | Như think0 (≤ 64 token ở bước 0) | Không: teacher chỉ dùng khi phát triển | Không | 0 / +0.7 / +2 |
| **L4** | **App giả, nhãn sinh bằng code** (§4.3) | Tập tool trên app lạ | Thu hẹp hết khoảng cách app lạ ≈ +8 | §4.3 (mạnh về nguyên tắc; D5 nội bộ thất bại) | sinh 2–6 h + train fold + final | 0 | Synth sau 26/10 có thể bị coi là dữ liệu ngoài (Q3) | **Có** (mở lại synth, STATE §5) | 0 (không duyệt) / +1 / +3 |
| **L5** | **ASR biasing danh sách ngắn, có thứ tự** (tên liên hệ trong history/kết quả tool, tên app đã cài) qua `initial_prompt` PhoWhisper | ASR trên public ≈ 5–9 (chồng lên các nhóm planner) | ≈ 5 | A1/A2 (chỉ tiếng Anh); nội bộ: dán cả mẫu thì thua (7928) | ASR eval dev291 ≈ 1 h small + e2e | + vài trăm ms/clip [ước tính] | Không: không đổi model | Không | 0 / +0.5 / +1.5 |
| **L6** | **Augfix có sẵn trong mọi lần train từ nay** (main có c431d14) | Tập tool / `x-ref` khi đổi tên | — | 8001 +3.52, nhưng chủ yếu từ lõi 12 mẫu (§1.3) | 0 thêm (đi kèm final) | 0 | Không | Không | 0 / +0.3 / +1 |
| L7 | Dữ liệu ngoài dịch: When2Call (ask/act), ToolACE/Toucan subset | Ask, tập tool | chung với L2/L4 | §4.2, §4.5.4 | dịch + train ≈ 4–6 h | 0 | License đã kiểm (Apache/CC-BY); ledger | **Có** | 0 / +0.5 / +2 |
| L8 | Latency: causal_conv1d (1.06×), snapshot prefix (#183) | Rủi ro timeout | 0 điểm | 8234; 7988: p50 LLM/mẫu −28%, 97/97 giống, nhưng có call 13.5 s; 8079: 1 timeout | e2e 8235 đang chạy | −6% (conv1d) | Không | Không | 0, giảm rủi ro |
| L9 | GRPO một bước không env | Tập tool, ask | chung | Tool-N1: +0.46 trên SFT mạnh | 12–20 h | 0 | RL đã bị dừng | **Có** | 0 / +0.3 / +1 |

### 5.2. Cộng theo kịch bản (không cộng tuyến tính)

Các đòn bẩy chồng nhau: L2, L3, L4, L7 cùng nhắm vào tập tool và ask trên app lạ. Vì vậy dùng hệ số chồng lấn: 0.75 cho kịch bản kỳ vọng, 0.6 cho lạc quan [ước tính].

| Kịch bản | Giả định | Public [ước tính] |
|---|---|---|
| Thận trọng | Chỉ L1 và L6 qua gate; L4/L7 không được duyệt; các đòn khác hòa | **62–63** |
| Kỳ vọng | L1 + L2 + L3 + L5 + L6 ≈ +3.0 × 0.75; L4 được duyệt ngày 03/11 và cho +1 | **64.5–66** |
| Lạc quan | Mọi đòn ở mức lạc quan, L4 + L7 được duyệt sớm: tổng 13 × 0.6 | **≈ 70** |

**Kết luận thẳng:**
- **70: khó nhưng có đường đi.** Chỉ đạt trong kịch bản lạc quan, khi L4 được duyệt trước 03/11 và ít nhất bốn đòn bẩy thắng thật dưới gate có seed. Xác suất ≈ 10–20% [ước tính].
- **80: không khả thi trước 16/11** (< 2% [ước tính]). Cần +18: thu hẹp hết khoảng cách app lạ (tối đa ≈ +8), **cộng** ASR gần oracle trên giọng mới (+5…+8), **cộng** giảm nửa lỗi planner trên app quen (dev291 vẫn mất 26.5).
- **90: không khả thi.** Không kỹ thuật nào trong tài liệu cho thấy planner 4B lên mức đó dưới giới hạn tham số, context và thời gian này.

**Điều kiện cho 80–90 (để nhóm biết nó trông như thế nào):**
1. Planner trên app lạ đạt ngang app quen (≥ 72, hiện ≈ 52). Cần dữ liệu app giả quy mô hàng nghìn hội thoại trên hàng chục app, cộng preference/RL on-policy; vài tuần GPU.
2. ASR gần như không sai thực thể trên giọng mới (oracle dev291 +8.0). Cần biasing hoạt động tốt và thêm dữ liệu giọng có license.
3. Lỗi giá trị, ask và tham số tùy chọn trên app quen giảm một nửa.
4. Thước đo đủ nhạy để thấy +1 (seed, fold-744).
5. Dư thời gian để thêm tính toán lúc chạy (self-consistency), tức snapshot prefix phải chạy ổn định.

Hạng 1 leaderboard đạt 97.1 (STATE §1). Đội đó làm thế nào thì không rõ `[uncertain]`.

### 5.3. Trạng thái các hạng mục của v4_3110 (chép và cập nhật)

| Hạng mục v4_3110 | Job | Kết quả 01/11 | Còn dùng trong v4_0111? |
|---|---|---|---|
| A. Sửa ống nước, nộp lại think/think0 | 8008, 8011 | Không có lỗi ống nước; think0 62.14, think 61.46 [số đo] | Xong; think0 là bản nộp chính |
| T1 snapshot prefix | 7988, 8079 | 7988: output 97/97 giống, p50 LLM/mẫu 3.47 → 2.51 s nhưng có call 13.47 s; 8079: 1 timeout, 14 dòng khác [số đo: `runs/prefix_ab_7988.json`, `e2e_8079`] | Chỉ nếu có người sửa đỉnh 13 s; không bắt buộc (A30 nhanh hơn 1g) |
| T2 think0 | 7972 → 7973/8131; 8005 → 8011 | Fold +4.96 (≈ +2 thật, §1.3); public +0.25 | Giữ làm mốc |
| T3 / prompt v5 | 7986 → 7987; 8130 → 8132 | +3.99 không nghĩ (chủ yếu lõi); −0.90 với think0 | Bỏ |
| R1 value snaps | 8009 | +3.30 fold (trong mẫu); 3 lần bắn trên public | Giữ, không kỳ vọng thêm |
| Hammer che tên | 8000 → 8001/8002 | augfix +3.52, mask +0.40 trên augfix | Mask: bỏ. Augfix: đã ở main (L6) |
| DPO/RPO cross-fit | 7958 → 7961/8076 → 8003 → 8004 | 8003 FAILED (PicklingError `MonthDayNano` ở `Dataset.from_list`); sửa ở PR #203, đã merge `d13244c` 10:02 01/11; 8004 kẹt `DependencyNeverSatisfied` [số đo: sacct, git log] | L2: nộp lại |
| GRPO không env | — | Chưa chạy | L9, cần decision |
| Dữ liệu ngoài | — | Chưa làm | L7, cần decision |
| ASR biasing ngắn | — | Chưa làm | L5 |
| C1: đổi base về Qwen3-4B-2507 (prefix cache) | — | Không cần: A30 nhanh hơn 1g, max 1g 29.1 s | Dự phòng cuối nếu Docker A30 timeout |
| C2: Qwen3.5-2B + Qwen3-ASR-1.7B | — | Loại: planner là nút thắt; rủi ro đếm "LLM thứ hai" | Loại |
| D: giữ bản cũ | — | Chuỗi dự phòng mới: think0 62.14 → final v2 61.89 → final v1 53.66 | Giữ |

## 6. Kế hoạch chi tiết

### 6.0. Quy tắc chung cho mọi bước

- **Gate #128:** Δ > 0 và P(Δ>0) ≥ 0.8 bằng [compare_runs.py](../../training/compare_runs.py), **cùng lát GPU, cùng cây code** (mốc normal: 7989; mốc small: 7942/7730).
- **Bổ sung đề xuất M-b** (cần decision #N1): với thay đổi **cần train lại**, mốc là trung bình ≥ 2 seed. Với thay đổi **chỉ ở inference** (rail, snap, ASR prompt) trên cùng một model, bootstrap theo mẫu vẫn đúng vì không có phương sai train.
- **M1/M2 chỉ là phép đo, không cần decision.** Chạy e2e trên 453 mẫu train và train lại một seed không đổi thứ gì đã chốt. Chỉ việc **dùng** chúng làm quy tắc chọn mới cần #N1. Khi #N1 chưa duyệt, mọi quyết định vẫn theo gate #128 trên fold 291; số M1/M2 được báo kèm làm tham khảo.
- **Đặt tên job:** `<github-user>_<issue>_<việc>`. Issue mới tạo theo template trước khi nộp, đặt tạm là #N1–#N6:

  | Issue | Nội dung | Loại |
  |---|---|---|
  | #N1 | thước đo fold-744 + seed | decision |
  | #N2 | lý do v2 | task |
  | #N3 | synth app giả | decision |
  | #N4 | ASR biasing ngắn | task |
  | #N5 | final v4 + Docker | task |
  | #N6 | dữ liệu ngoài | decision |

- **Hàng đợi:** tối đa 3 job chạy cùng lúc cho cả nhóm; xem issue đang mở trước khi `sbatch`.
- **Trước mỗi lần nộp:** chạy `check_plan.py`, rồi `sbatch --test-only`.
- **Profile:** small cho e2e/public/ASR eval; normal cho train Qwen3.5 và cho e2e cần cùng lát với 7989; large chỉ khi teacher không vừa 32 GB.
- **Thời lượng [số đo từ sacct]:**

  | Việc | Thời lượng |
  |---|---|
  | e2e fold 291 trên normal | 33–40 phút |
  | e2e 453 mẫu | ≈ 55–65 phút [ước tính] |
  | train fold không nghĩ | ≈ 2 h (7986: 2 h 01) |
  | train fold think0 | 1 h 57 (7972) |
  | final think0 1545 | 3 h 32 (8005) |
  | public 634 trên small | 2 h 07 |
  | sinh cặp DPO | 1 h 35 (8076) |
  | train DPO | 3–5 h [ước tính] |

- **Public chỉ để xác nhận:** ≤ 1 lần nộp cho mỗi ứng viên cuối, không chọn tham số theo public.

### 6.1. Bước 0 (01/11, bắt buộc trước mọi thí nghiệm mới)

Trạng thái hàng đợi lúc 10:45 [số đo: squeue]:
- đang chạy: 8231 (#200 retry), 8235 (#190 conv1d e2e), 8244 (#204 snaps4);
- chờ: 8245 (#204 snaps4clock), 8004 (kẹt vĩnh viễn).

| # | Việc | Đầu ra | Gate | Job | Stop-loss / dự phòng |
|---|---|---|---|---|---|
| 0.1 | **Quota Datastore:** đo `du -sh /datastore/hangdv/*`. Lệnh này nằm ngoài danh sách chỉ-đọc của phiên viết tài liệu, nên người vận hành phải làm. Handoff 09:54 ghi đã dọn còn lifemate ≈ 175 GB (tổng ≈ 275 GB); brief của phiên này ghi 320 GB `[chưa kiểm chứng: hai số mâu thuẫn]`. Nếu vượt: xoá `merged/` của planner đã đo xong theo memory `datastore-cleanup-allowed` | Số đo `du` ghi vào issue | Tổng < 280 GB [đề xuất] trước mọi job train | Không (đo trên login) | **Chặn mọi job train** cho tới khi đạt. 8219 đã chết vì `Disk quota exceeded` [số đo: `logs/e2e_8219.err`]. Giữ `merged/` của 7907, 7972, 8000a, 7986 (cần cho M2), của 8005 (bản nộp) và 7898 (dự phòng) |
| 0.2 | **DPO:** PR #203 đã merge (`d13244c`, 10:02) [số đo: git log]. Chủ job huỷ 8004 (phiên này không được `scancel`), rồi nộp lại train DPO bằng cặp `pairs` của 8076 trên cây có `d13244c` | adapter DPO + e2e | so 7989 **và** 8001 (cùng cây code mới, augfix); #128 | `DungTruong1610_173_dpo-r2` (normal, 3–5 h) → `DungTruong1610_173_e2e-dpo-r2` (normal, 40 phút) | Lỗi lại thì ghi log đầy đủ vào #173, không nộp lần 3 trong ngày |
| 0.3 | Đọc **8231** (#200 retry): **xong 11:00**. 290 mẫu giống hệt, `train_1141` có call, 59.92 = 59.92, 0 lỗi [số đo] | ghi vào #200 | Đạt | xong | Trần ≤ 0.3 public (2 mẫu public). Không chạy lại public chỉ vì nó; đi kèm bản final kế tiếp |
| 0.4 | Đọc **8235** (#190 conv1d e2e). Probe 8074 → 8232 FAILED với log rỗng → 8234 COMPLETED: pass, 1.06× [số đo] | so 7989 | ≥ 289/291 dòng giống và p50 giảm | đang chạy | Không đạt thì không bật conv1d trong Docker |
| 0.5 | Đọc **8244/8245** (#204, "snaps4", "snaps4clock") `[chưa kiểm chứng nội dung: chỉ thấy tên job]` | — | Nếu đó là rail giờ thì gộp với L1, không làm trùng | đang chạy/chờ | — |
| 0.6 | **Docker bảo đảm = think0 62.14:**<br>(a) PR nhỏ đồng bộ `configs/container/llm.json` với `runs/public_8011/llm.json`: `planner_8005/merged` text-only, revision pin, `prompt_version` v3, `think_max_step` 0, `think_budget` 64, `value_snaps`, `prefix_cache: false`, `enable_thinking`; `asr.json` = 7244 large<br>(b) build image có fla (`EXTRA_PIP`), thêm causal_conv1d nếu 0.4 đạt<br>(c) `model_audit`<br>(d) `docker run --network none` 634 mẫu<br>(e) timing<br>(f) SHA256 | image `lifemate:v3-think0` + báo cáo | 634/634 giống từng byte với `runs/public_8011/submission.jsonl` (dòng khác thì giải thích được bằng timing); 0 timeout; tổng 5,815,443,456 < 6B | Build cục bộ trên máy có Docker + GPU NVIDIA; **máy nào chưa xác định** (Q6). AGENTS.md ghi Docker chưa cài trong audit `[chưa kiểm chứng hiện trạng]` | Image think0 vượt thời gian → Docker bảo đảm dùng final v2 (7728). Không có Docker nào chạy được trước 05/11 → báo người dùng, mọi thí nghiệm hạ ưu tiên |

### 6.2. Lịch 02/11 → 16/11

Mỗi bước ghi: đầu ra; gate; job; thời lượng; stop-loss; dự phòng. "Slot" là slot chung của nhóm.

| Ngày | Bước | Đầu ra | Gate | Job đề xuất (profile, thời lượng) | Stop-loss | Dự phòng |
|---|---|---|---|---|---|---|
| **02/11** | **M2 – kiểm thước đo fold-744** (không train). Cần PR nhỏ: `dev_split --holdout-rest` sinh `data/app_holdout10_rest453/split.json` (453 ID, có test, kiểm không giao với train fold) | Điểm 453 + 744 cho 7907 (=7729), 7972 (think0), 8000a (augfix), 7986 (v5) | Thước đo đạt khi Δ744(think0 − 7907) nằm trong +0.25 ± 1.5 **và** Δ744(v5 − 7907) ≤ +1.5 (khớp việc v5 không chuyển sang public) | `<user>_N1_e2e453-7907`, `…-7972`, `…-8000a`, `…-7986` (normal, ≈ 1 h mỗi job, xếp nối tiếp trong 1 slot) | Không đạt thì giữ fold 291 làm thước đo; M-b vẫn đề xuất qua #N1 | Báo cáo kèm tập con 141 mẫu ASR chưa nghe |
| 02/11 | **M1 – đo phương sai seed:** recipe 7907 trên `main` (đã có augfix, nên so với 8000a = seed 20261027), seed 20261028 | σ_seed của fold 291 và 744 | Ghi số, không có gate | `<user>_N1_seed2-fold` (normal, 2 h) → `<user>_N1_e2e-seed2-fold` (normal, 40 phút); thêm seed 20261029 nếu còn slot | — | Không có slot: dùng 7463/7730/7989 làm ước lượng thô |
| 02/11 | DPO r2 (từ 0.2) | adapter DPO | (bước 03/11) | (đang chiếm 1 slot) | — | — |
| 02/11 (CPU) | **L1 code:** rail giờ buổi → 24h (chỉ khi lệch đúng 12 h) + rail giá trị không-fuzzy về enum/`x-ref`/kết quả đã đọc; replay trên 3,541 gold call train; mở rộng `fold_errors.py` theo app của call lệch (§2.4) | PR có test | Replay: đổi ≤ 0.5% call gold, precision ≥ 98% | không (CPU) | — | Phối hợp với #204 |
| 02/11 | **Hỏi người dùng** #N1 (thước đo), #N3 (synth), #N6 (dữ liệu ngoài) | Quyết định | — | — | Hạn trả lời 03/11 12:00. Chưa có thì L4/L7 coi như không duyệt | — |
| **03/11** | **L1 e2e** trên model 7972 (think0), nửa B fold (144) + 453 | Δ so cùng model không rail | #128 (chỉ inference nên bootstrap mẫu là đủ) | `<user>_204_e2e-rail-fold744` (normal, 1.5 h) | 04/11 | Rail chỉ cho giờ, bỏ phần giá trị |
| 03/11 | **L3 sinh lý do v2** (R1: model 7972 tự sinh K = 4 lý do, không thấy gold; lọc bằng code; mẫu trượt thì teacher dùng prompt "suy ra trước") + R2 template | `rationales_v2.json` cho 801 mẫu fold train | ≥ 85% mẫu có lý do qua bộ lọc [đề xuất] | `<user>_N2_rat2-gen` (normal, 1.5–2 h) | 05/11 | Chỉ dùng R3 (α 0.2) với lý do cũ |
| 03/11 | **L5 ASR biasing** danh sách ≤ 50 thực thể, có thứ tự | entity-error/WER dev291 | entity-error < 12.71% và WER ≤ 8.80% (quy tắc ASR #128) | `<user>_N4_asr-bias-dev291` (small, 1 h) | 04/11 | Bỏ |
| 03/11 | DPO e2e (nếu train xong) | Δ | #128 so 8001; so thêm 2 seed nếu có M1 | `DungTruong1610_173_e2e-dpo-r2` | — | — |
| **04–05/11** | **L3 train fold** lý do v2, 2 seed | 2 adapter | — | `<user>_N2_rat2-fold-s1`, `-s2` (normal, 2 h mỗi job) | 06/11 | — |
| 04–05/11 | DPO thắng → sinh lại cặp từ think0 7972, DPO trên think0 | adapter think0 + DPO | — | `DungTruong1610_173_pairs-think0` (normal, 1.5 h) → `…_dpo-think0` (normal, 3–5 h) | 07/11 | DPO chỉ cho bản không nghĩ: bỏ khỏi final |
| 04–05/11 | **L4 (nếu duyệt):** catalog bịa + simulator + blueprint (CPU), pilot 200 hội thoại | báo cáo G0 | ≥ 80% qua bộ kiểm code; đọc tay 30 mẫu: 0 lặp history, 0 giọng trợ lý | `<user>_N3_synth-pilot` (normal hoặc large tùy VRAM teacher, 1–2 h) | **05/11:** G0 trượt thì dừng L4 | Dồn slot cho L2/L3 |
| **06/11** | e2e L3 (2 seed) trên fold-744; L4 sinh đầy đủ (4–5k hội thoại) | Δ | M-b: Δ so mốc think0 trung bình 2 seed > 0, P ≥ 0.8, lớn hơn độ lệch giữa 2 seed | `<user>_N2_e2e-rat2-s1/s2` (normal, 1.5 h mỗi job); `<user>_N3_synth-gen` (4–6 h) | — | — |
| **07/11** | **L4 train fold** với synth ≤ 35% hỗn hợp (2 seed) → e2e fold-744; **gộp** các mục thắng thành một recipe fold | Recipe v4 | M-b so think0 ×2 seed | `<user>_N3_synth-fold-s1/s2` (normal, 2.5 h) + e2e | Gộp thua từng phần thì giữ mục thắng lớn nhất | — |
| **08/11** | **Train final v4** trên 1545 (+ synth nếu thắng); recipe thắng + augfix (L6) + rail (L1) | `runs/planner_<job>` | — | `<user>_N5_final-v4-train` (normal, 3.5–5 h) | — | Không có mục nào thắng: final v4 = think0 hiện có (không train) |
| **09/11** | **Public final v4** + snaps/rail; nộp portal **một lần** | `outputs/public/submission_final_v4.jsonl` + SHA256 | Public > 62.14; max ≤ 25 s trên 1g; 0 timeout; validate OK | `<user>_N5_final-v4-public` (small, 2.1 h) | 61.5–63 (trong nhiễu): chọn theo fold-744 và thời gian, ưu tiên bản đơn giản hơn | — |
| **10–11/11** | **Docker #1** với bản chọn, chạy checklist 6.3 | Image + báo cáo | Checklist 6.3 đủ | build cục bộ | — | Docker bảo đảm ở 0.6 |
| **11/11** | **Nộp Docker #1** | — | — | — | — | — |
| 12–14/11 | Vòng 2 nếu còn slot: L4 v2 (thêm synth), L7 hoặc L9 nếu được duyệt. **Freeze code 14/11 23:59** | Ứng viên #2 | Hơn #1 ≥ +1 public **và** không tụt trên fold-744 | tùy hạng mục | — | Không nộp #2 |
| 15–16/11 | **Docker #2** chỉ khi hơn #1; BTC chỉ xét bản cuối (tối đa 2 lần) | Docker cuối | Checklist 6.3 | build cục bộ | 16/11 18:00 | Giữ #1 |
| 20–23/11 | Private: chỉ chạy image đã freeze (runbook [v2 §8.8](v2_2910_baseline-v2.md)) | JSONL private | validate, đủ dòng, SHA256 | — | — | — |

**Ước lượng tải slot [ước tính]:**

| Khoảng ngày | Việc | Slot-giờ |
|---|---|---|
| 02–03/11 | M2 4 h + M1 2.6–5.2 h + DPO 4–5 h + L1 1.5 h + L3 sinh 2 h + L5 1 h | ≈ 17 |
| 04–07/11 | L3 2 × 3.5 h + DPO lại 6 h + L4 8–10 h + gộp 3 h | ≈ 25 |
| 08–09/11 | final 5 h + public 2 h | 7 |

Tổng vừa 3 slot chung nếu các thành viên khác dùng ≤ 1 slot. Không vừa thì bỏ theo thứ tự L9 → L7 → L5 → L4.

**Chuỗi dự phòng:** final v4 → **think0 62.14 (8011)** → final v2 61.89 (7728) → final v1 53.66. Không bao giờ nộp bản chưa qua checklist chỉ vì "mới hơn".

### 6.3. Checklist nộp (Docker #1/#2; bổ sung cho [v2 §8.7](v2_2910_baseline-v2.md))

- [ ] **Tham số** đếm từ safetensors trong image bằng `model_audit`:
  - LLM text-only **4,205,751,296** (không ship vision tower; checkpoint đầy đủ 4,659,865,088 sẽ làm tổng 6.27B, **vượt**) + ASR 1,609,692,160 = **5,815,443,456** < 6B; LLM < 5B;
  - adapter đã merge, không thêm tham số.
- [ ] **Context:** đo max prompt token trên train và trên input public (không nhãn) ≤ 16,384, gồm cả lịch sử 24 lượt và lý do ≤ 64 token ở bước 0.
- [ ] **Timing:**
  - p50/p95/max trên 1g cho public 634; max ≤ 25 s, 0 timeout, `soft_stop` = 0;
  - nếu có GPU Ampere thì đo lại trong Docker;
  - ghi vào STATE §3.
- [ ] **Tất định:** 2 lần chạy `--network none` giống từng byte trên 634 mẫu (như 7775 vs 7464 trên dev291); greedy, seed 20261027, reset KV mỗi mẫu.
- [ ] **Offline:** weights bake vào image, `HF_HUB_OFFLINE=1`, `local_files_only`.
- [ ] **Config:** `configs/container/{llm,asr}.json` khớp weights nộp (repo, revision, `prompt_version`, `think_budget`, `think_max_step`, `value_snaps`, rail mới, `prefix_cache: false`); fingerprint run trong Docker khớp public_run.
- [ ] **fla trên sm_80:** có bằng chứng forward chạy đúng trên GPU Ampere, hoặc image dùng fallback torch và đã đo lại timing.
- [ ] **VRAM** đỉnh ≤ 20 GiB (A30 24 GB; v2 đỉnh 13.65 GiB).
- [ ] **License/ledger:**
  - Qwen3.5-4B Apache-2.0 (2026-03-02), PhoWhisper-large BSD-3 (2023-12-19);
  - mọi dữ liệu synth/ngoài đã có decision + dòng trong [data-ledger.md](data-ledger.md);
  - teacher chỉ dùng khi phát triển, không có trong image.
- [ ] **Không rò dữ liệu:** không có ID/audio/text public trong dữ liệu train; `.dockerignore` loại `*_environment/`, `dataset/`, `outputs/`.
- [ ] **Đầu ra:** `lifemate validate` OK, 634 dòng, mọi call thực tế (kể cả bị từ chối) lấy từ `env.get_tool_calls()`.
- [ ] **SHA256** của `submission_final_v4.jsonl`, image và weights ghi vào STATE §2.
- [ ] **STATE:**
  - §3 (số đo), §5 (quyết định);
  - §4 nếu decision #N1 đổi thước đo;
  - comment vào các issue có "Dựa trên" bị ảnh hưởng.

## 7. Tuân thủ luật BTC

| Ràng buộc BTC ([AGENTS.md](../../AGENTS.md), [phân tích đề bài §5](../LifeMate_Zalo_AI_Challenge_2026_Phan_tich_de_bai_va_hang_muc_code.md)) | Cách v4 thỏa | Bằng chứng / cách kiểm |
|---|---|---|
| Tổng tham số < 6B, LLM < 5B (đếm thô) | Qwen3.5-4B **text-only** 4,205,751,296 + PhoWhisper-large 1,609,692,160 = 5,815,443,456. Mọi đòn bẩy là adapter merge, rail hoặc dữ liệu, không thêm tham số. Loại: checkpoint có vision (tổng 6.27B), Qwen3-ASR-1.7B (6.55B), gemma-4-E2B (> 5B) | `model_audit` [số đo: job 7774]; checklist 6.3 |
| Context ≤ 16,384 | Prompt 6–9K + lịch sử ≤ 24 lượt + lý do ≤ 64 token chỉ ở bước 0; template L3 không dài hơn budget 64 | Đo max token trên train và input public (không nhãn) |
| ≤ 30 s/mẫu trên A30 | Public đo trên 1g: max 29.12 s (8011); A30 nhanh hơn 1g theo spec (§4.5.6). Có `soft_reserve` 3 s, `max_steps` 8, partial rows. Lề: max ≤ 25 s trên 1g | `journal.jsonl` p95/max; đo trong Docker trên Ampere nếu có |
| Offline hoàn toàn | Weights trong image, `HF_HUB_OFFLINE=1`, `--network none` khi kiểm | Checklist 6.3 |
| Tất định | greedy, seed cố định, reset KV mỗi mẫu (R1), cờ tất định (R2); rail L1 tất định (chỉ dùng chuỗi đầu vào) | 2 lần giống từng byte (đã đạt 291/291 ở 7775 vs 7464) |
| Không đọc/copy/parse `*_environment/` | Không đổi. Simulator synth L4 là code riêng, không dùng SDK BTC hay state | Review PR; `check_leak`; `.dockerignore` |
| Một ToolEnv/mẫu, không reset/clone/replay | Không đổi runtime agent. DPO (L2), lý do v2 (L3), GRPO (L9) chấm với gold trên prefix gold, không mở ToolEnv. RL nhiều env (#25) vẫn khóa | `agent.py` giữ hợp đồng |
| Mọi call thực tế (kể cả bị từ chối) vào submission | `env.get_tool_calls()`; rail veto trước SDK nên không tạo call giả; không lọc call lỗi | Đã kiểm trên SDK train (#56) |
| Không gán nhãn / tune trên public/private | Thống kê public ở §1 chỉ dùng đầu ra của mình, không nhãn, **chỉ để chẩn đoán**. Fold-744 **không** trọng số theo phân bố public. Public chỉ xác nhận ứng viên cuối (≤ 1 lần mỗi ứng viên). Catalog bịa L4 **không** suy ra từ 11 app public | Nhật ký nộp public; review PR synth |
| Train gold/transcript không vào input inference | Rail L1 và ASR biasing L5 chỉ dùng lời nói, history, kết quả tool đã chạy, `current_time`; lý do v2 chỉ dùng khi train | Test của rail (replay trên gold chỉ để đo, không đưa vào input) |
| Model/dữ liệu phát hành trước 26/10/2026, license không NC | Qwen3.5-4B (2026-03-02, Apache-2.0), PhoWhisper (BSD-3); dữ liệu ngoài L7 chỉ Apache/CC-BY (loại xLAM-60k, APIGen-MT); synth L4 do đội tự sinh sau 26/10 → hỏi BTC (Q3) | [data-ledger.md](data-ledger.md); decision #N3/#N6 |
| Teacher chỉ dùng khi phát triển | Qwen3.5-35B-A3B (lý do, lời người dùng synth); không có trong image | Image chỉ có 2 model |
| Docker: mount `/data`, output `result/submission.jsonl` | Giữ [container-contract.md](../container-contract.md) (giả định của đội); đối chiếu khi BTC công bố | Checklist 6.3 |
| Thay đổi thứ đã chốt (STATE §4) | Fold-744/seed (#N1), sửa khối gợi ý v3 (L1-ii), synth (#N3), dữ liệu ngoài (#N6), GRPO (L9): **cần issue decision + người dùng duyệt**. Rail L1-i, DPO L2, lý do v2 L3, ASR biasing L5 không đổi thứ đã chốt | Issue template `decision` |

## 8. Rủi ro và câu hỏi cho nhóm

**Rủi ro, xếp theo ảnh hưởng:**

1. **Quota Datastore** chặn mọi job. 8219 đã chết vì `Disk quota exceeded` [số đo]. Số hiện tại mâu thuẫn: handoff ≈ 275 GB, brief 320 GB `[chưa kiểm chứng]`. Mỗi planner `merged/` tốn 8 GB, nên L3/L4/M1 sẽ sinh thêm 5–8 bản.
2. **Docker chưa từng chạy với Qwen3.5 + fla.** Config container trên `main` vẫn là B0 [số đo]. Chưa rõ máy build có GPU (Q6). fla forward trên sm_80 chưa ai kiểm (fla issue #1598 là bug backward).
3. **Gate hiện tại không thấy phương sai train** (§1.3). Nếu không có M-b, nhóm có thể chọn một "thắng" +3…+5 không có thật, như v5, augfix, mask.
4. **Thời gian:** max 29.12 s trên 1g, dao động 2.5× giữa các lần chạy. A30 dự kiến nhanh hơn nhưng chưa đo. L3 không được làm lý do dài hơn.
5. **3 slot cho cả nhóm**, ≈ 50 slot-giờ cho 02–09/11. Một job train kẹt hàng đợi là trượt Docker #1 ngày 11/11. Docker bảo đảm (0.6) phải xong trước.
6. **Fold dev đã bị dùng để thiết kế luật** (snaps, #200). Mọi luật mới phải thiết kế trên train gold hoặc nửa A (M-c).
7. **DPO cần làm lại cặp trên think0** (thêm ≈ 6 h GPU); không kịp thì DPO chỉ dùng được cho bản không nghĩ.
8. **Synth (L4) có thể bị BTC coi là dữ liệu ngoài phát hành sau 26/10** (Q3). Teacher có thể tái phạm lỗi D5 nếu bộ kiểm code yếu.
9. **8004 kẹt `DependencyNeverSatisfied`**: không tốn GPU nhưng chiếm chỗ trong hàng đợi và gây nhầm khi đọc `squeue`.
10. **Mọi số issue #N1–#N6 là tạm.** Các claim chỉ có trong issue (nội dung #204, số 40.1 của #200) chưa đọc được trực tiếp `[chưa kiểm chứng]`: máy này không có `gh`.

**Câu hỏi cho người dùng/nhóm:**

- **Q1 (decision #N1):** duyệt fold-744 + mốc 2 seed + kỷ luật nửa A/B làm gate mới, thay "một mốc, bootstrap theo mẫu"?
- **Q2 (decision #N3):** mở lại synth theo kiểu mới (nhãn sinh và kiểm bằng code, teacher chỉ viết lời, catalog bịa từ schema train)? Điều kiện mở D5 ở STATE §5 chưa xảy ra, nhưng đây là phương pháp khác D5.
- **Q3 (hỏi BTC):** dữ liệu tổng hợp đội tự sinh sau 26/10/2026 bằng model phát hành trước hạn có hợp lệ không? Decoder LLM bên trong ASR kiểu Qwen3-ASR có bị tính là "LLM" không?
- **Q4 (decision #N6):** duyệt When2Call (CC-BY-4.0) / ToolACE / Toucan (Apache-2.0) + dịch máy lời người dùng?
- **Q5:** sửa khối gợi ý v3 để nêu giờ 24h (đổi prompt, cần decision) hay chỉ rail sau decode (không cần)?
- **Q6:** ai build Docker, trên máy nào có Docker + GPU NVIDIA? Có ai truy cập được GPU Ampere (A30/A100) để đo timing một lần trước 10/11 không?
- **Q7:** con số `du` thật của Datastore hiện là bao nhiêu? Ai được xoá `merged/` nào?
- **Q8:** nếu final v4 hòa think0 trên public (trong ±1.5), ưu tiên bản nào cho private: bản ít thay đổi hơn hay bản tốt hơn trên fold-744?

## 9. Nguồn

Ngày truy cập: **2026-11-01** cho nguồn mới (mục 4.1–4.4); **2026-10-31** cho nguồn kế thừa (mục 4.5). Nguồn sơ cấp là paper, model card, leaderboard chính thức; aggregator (benchmarklist.com) là thứ cấp.

**Nội bộ (repo)**
- Tài liệu:
  - [STATE.md](../STATE.md)
  - [SESSION_HANDOFF_2026-10-30.md](../handoff/SESSION_HANDOFF_2026-10-30.md) §2, §3
  - [README](../../README.md) "Tiến độ thí nghiệm"
  - [v2_2910_baseline-v2.md](v2_2910_baseline-v2.md)
  - [v2.1_3110_planner-tool-la-va-state-hash.md](v2.1_3110_planner-tool-la-va-state-hash.md)
  - [v4_3110_end-to-end-plan.md](v4_3110_end-to-end-plan.md) (đã chép phần cần dùng)
  - [phân tích đề bài](../LifeMate_Zalo_AI_Challenge_2026_Phan_tich_de_bai_va_hang_muc_code.md) §3–§5
  - [container-contract.md](../container-contract.md), [data-ledger.md](data-ledger.md), [AUTHORIZATION.md](../handoff/AUTHORIZATION.md)
- Code:
  - [dev_split.py:50-61](../../src/lifemate/dev_split.py) (định nghĩa fold)
  - [analyze_errors.py:20-44](../../training/analyze_errors.py) (tag lỗi)
  - [compare_runs.py](../../training/compare_runs.py) (bootstrap ghép cặp)
  - [fold_errors.py](../../training/fold_errors.py) (#200)
  - [augment.py](../../training/augment.py) (augfix)
  - [configs/container/llm.json](../../configs/container/llm.json), [asr.json](../../configs/container/asr.json)
- Commit:
  - `763f130` (R1 snaps, thiết kế từ 7942 fold)
  - `c431d14` (augfix, rail `done:false`, DPO TRL 1.x; ghi rõ 7907/7898/7958/7986/7972 dùng augment cũ)
  - `903b490` (v2.1: query snap, ask bias, Hammer, v5, DPO pairs)
  - `2d16958`, `968f84b` (#177 think0)
  - `34e35c4` / `d13244c` (#173 fingerprint DPO)
  - `1f7eb43` (quota 01/11)
- Đầu ra HPC đọc ngày 01/11 (chỉ đọc), dưới `/datastore/hangdv/lifemate/`:
  - `runs/public_{7728,8008,8011}/{submission.jsonl,run/journal.jsonl,llm.json}`
  - `runs/e2e_{7240,7241,7252,7463,7464,7730,7775,7912,7942,7950,7951,7952,7953,7973,7978,7987,7989,8001,8002,8009,8079,8131,8132}/{eval,errors,llm,timing}.json` + `run/{predictions,journal}.jsonl`
  - `runs/planner_{7907,7972,7986,7898,8000a,8000b,8005,8007,8130}/train_log.jsonl` (dòng đầu)
  - `runs/prefix_ab_7988.json`
  - `data/{split.json,app_holdout10/split.json,app_holdout10_dev_half_*}`
  - `logs/{dpo_8003,conv1d_probe_8232,conv1d_probe_8234,e2e_8219}.*`
  - `sacct`/`squeue` lúc 10:00–10:45
  - `grep -c _renamed_ref` trên các cây `lifemate*/src/training/augment.py`

**(a) Nghĩ trước call**
- The Reasoning Trap: https://arxiv.org/html/2510.22977v2
- FunReason: https://arxiv.org/html/2505.20192v1
- Nemotron-Research-Tool-N1: https://arxiv.org/html/2505.00024
- ToolRL: https://arxiv.org/html/2504.13958
- Hammer: https://arxiv.org/html/2410.04587v2
- ToolGT: https://arxiv.org/html/2509.18076
- R2IF: https://arxiv.org/html/2604.20316
- Execution-First Synthetic Tool-Use Trace Generation: https://arxiv.org/abs/2607.29175
- Answer-Conditioned Chains of Thought Degrade Verifiable-Reasoning Distillation: https://arxiv.org/abs/2607.14552
- SSR: https://arxiv.org/abs/2602.14469
- Ada-RS: https://arxiv.org/html/2602.19519v1
- STaR: https://arxiv.org/abs/2203.14465

**(b) Preference / RL**
- When2Call: https://arxiv.org/abs/2504.18851
- DiaTool-DPO: https://arxiv.org/abs/2504.02882
- Magnet: https://arxiv.org/abs/2503.07826
- Iterative RPO: https://arxiv.org/abs/2404.19733
- Tajwar et al. (on-policy + negative gradient): https://arxiv.org/abs/2404.14367
- Nemotron 3 Nano: https://arxiv.org/abs/2512.20848
- TP-LLaMA: https://arxiv.org/html/2406.07115v2
- KTO: https://arxiv.org/abs/2402.01306
- SFT Memorizes, RL Generalizes: https://arxiv.org/html/2501.17161v2
- ToolRM: https://arxiv.org/abs/2509.11963

**(c) Sinh dữ liệu có kiểm**
- APIGen-MT: https://arxiv.org/abs/2504.03601
- ToolACE: https://arxiv.org/abs/2409.00920
- Toucan: https://arxiv.org/abs/2510.01179
- BUTTON: https://arxiv.org/abs/2410.12952
- Schema-Guided Dialogue: https://arxiv.org/abs/1909.05855

**(d) Copy span, giờ, giá trị**
- Spoken Function Calling: https://arxiv.org/abs/2608.05126 (bản HTML v2: https://arxiv.org/html/2608.05126v2)
- When the API Speaks the Wrong Language: https://arxiv.org/abs/2608.11715
- Lost in Execution: https://arxiv.org/abs/2601.05366
- ToolSandbox: https://arxiv.org/abs/2408.04682 (repo: https://github.com/apple/ToolSandbox)
- ToolDec: https://arxiv.org/abs/2310.07075
- TRADE: https://arxiv.org/abs/1905.08743
- Duckling: https://github.com/facebook/duckling
- NeMo-text-processing: https://github.com/NVIDIA/NeMo-text-processing
- Streaming ITN tiếng Việt: https://arxiv.org/abs/2505.24229

**Kế thừa từ research 31/10: luật và phần cứng**
- Zalo AI Challenge LifeMate: Description / Evaluation / Rule / Submission Guidance (xem [phân tích đề bài §12.1](../LifeMate_Zalo_AI_Challenge_2026_Phan_tich_de_bai_va_hang_muc_code.md))
- NVIDIA A30: https://www.nvidia.com/en-us/data-center/products/a30-gpu/
- NVIDIA H200: https://www.nvidia.com/en-us/data-center/h200/
- MIG profiles: https://docs.nvidia.com/datacenter/tesla/mig-user-guide/supported-mig-profiles.html
- MIG concepts: https://docs.nvidia.com/datacenter/tesla/mig-user-guide/concepts.html

**Kế thừa: LLM < 5B**
- Qwen3.5-4B: https://huggingface.co/Qwen/Qwen3.5-4B ; https://huggingface.co/api/models/Qwen/Qwen3.5-4B ; https://github.com/QwenLM/Qwen3.5
- Qwen3.5-2B: https://huggingface.co/api/models/Qwen/Qwen3.5-2B
- Qwen3-4B-Instruct-2507: https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507
- Qwen3-4B-Thinking-2507: https://huggingface.co/Qwen/Qwen3-4B-Thinking-2507
- Blog Qwen3 (119 ngôn ngữ): https://qwenlm.github.io/blog/qwen3/
- Benchmark:
  - BFCL-V4 official CSV: https://gorilla.cs.berkeley.edu/data_overall.csv
  - ACEBench: https://github.com/ACEBench/ACEBench
  - SEA-HELM: https://leaderboard.sea-lion.ai/detailed/SEA
  - VMLU: https://vmlu.ai/leaderboard
  - (thứ cấp) https://benchmarklist.com/benchmarks/bfcl_v4/
- Các model khác, trên huggingface.co theo tên: Nanbeige4-3B-Thinking-2511, Phi-4-mini-instruct, SmolLM3-3B, granite-4.0-{micro,h-micro,h-tiny}, Ministral-3-3B-Instruct-2512, gemma-3-4b-it, gemma-3n-E4B-it, gemma-4-E2B/E4B-it, Llama-3.2-3B-Instruct, xLAM-2-3b-fc-r, Hammer2.1-3b, Arch-Agent-3B, Nemotron-3-Nano-4B-BF16, LFM2-2.6B, AFM-4.5B, Falcon-H1-3B-Instruct.
- Trang bổ sung:
  - Mistral 3: https://mistral.ai/news/mistral-3
  - Gemma releases: https://ai.google.dev/gemma/docs/releases
  - Gemma 4: https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/
  - Falcon-H1: https://falcon-lm.github.io/blog/falcon-h1/
  - LFM license: https://www.liquid.ai/lfm-license
- Serving hybrid:
  - vLLM prefix caching: https://docs.vllm.ai/en/stable/features/automatic_prefix_caching/
  - vLLM Qwen3.5 recipe: https://docs.vllm.ai/projects/recipes/en/stable/Qwen/Qwen3.5.html
  - vLLM v0.17.0: https://github.com/vllm-project/vllm/releases/tag/v0.17.0
  - vLLM issue #40696, #45238; PR #36649, #26807
  - SGLang PR #14792
  - SGLang hybrid: https://pytorch.org/blog/hybrid-models-meet-sglang-more-than-full-attention/
  - flash-linear-attention: https://github.com/fla-org/flash-linear-attention (issue #1598)

**Kế thừa: ASR tiếng Việt**
- PhoWhisper: https://arxiv.org/abs/2406.02555 ; https://huggingface.co/vinai/PhoWhisper-large (và -medium)
- Qwen3-ASR: https://huggingface.co/Qwen/Qwen3-ASR-0.6B (và -1.7B; tech report 01/2026)
- Whisper: https://huggingface.co/openai/whisper-large-v3 ; https://huggingface.co/openai/whisper-large-v3-turbo
- NVIDIA: parakeet-ctc-0.6b-Vietnamese, canary-1b-v2, parakeet-tdt-0.6b-v3 (huggingface.co/nvidia)
- Omnilingual ASR (github.com/facebookresearch)
- gipformer: https://github.com/ggroup-ai-lab/gipformer ; https://huggingface.co/g-group-ai-lab/gipformer1.5-68M-rnnt
- Khác: zzasdf/viet_iter3_pseudo_label; doanhlt/cabin-asr-vi-zipformer-offline-r4; Qualcomm PhoASR-whisper-small; sherpa-onnx Zipformer vi
- "Vietnamese ASR: A Revisit": https://arxiv.org/html/2603.14779v1
- Loại vì license: facebook/mms-1b-all, seamless-m4t-v2-large, khanhld/chunkformer-large-vie, hynt/Zipformer-30M, nguyenvulebinh/wav2vec2-base-vi, dragonSwing/wav2vec2-base-vn-270h, khanhld/wav2vec2-base-vietnamese-160h
- Dữ liệu: linhtran92/viet_bud500; thanhnew2001/VietSuperSpeech (+ https://arxiv.org/abs/2603.01894)
- Biasing / GER:
  - Hou et al. Interspeech 2025: https://www.isca-archive.org/interspeech_2025/hou25_interspeech.pdf
  - Huber & Waibel 2026: https://arxiv.org/html/2608.05759v1
  - Trie biasing: https://arxiv.org/abs/2508.17796
  - CB-Whisper: https://aclanthology.org/2024.lrec-main.262/
  - Whisper + GPT-2 biasing: https://arxiv.org/abs/2306.01942
  - HyPoradise: https://ar5iv.labs.arxiv.org/html/2309.15701
  - Whispering LLaMA: https://arxiv.org/abs/2310.06434
  - Ma et al. 2024: https://arxiv.org/html/2409.09554v1
  - Child speech GER: https://arxiv.org/html/2505.16212
  - Contextual ASR error handling: https://arxiv.org/abs/2501.06129

**Kế thừa: tool lạ, dữ liệu**
- Tool docs zero-shot: https://ar5iv.labs.arxiv.org/html/2308.00675
- EasyTool: https://ar5iv.labs.arxiv.org/html/2401.06201
- ToolVerifier: https://ar5iv.labs.arxiv.org/html/2402.14158
- AskToAct: https://arxiv.org/abs/2503.01940
- CRITIC: https://arxiv.org/abs/2305.11738
- LLMs cannot self-correct reasoning yet: https://arxiv.org/abs/2310.01798
- Merge adapter:
  - TIES: https://arxiv.org/abs/2306.01708
  - DARE: https://arxiv.org/abs/2311.03099
  - PEFT merging: https://huggingface.co/docs/peft/developer_guides/model_merging
- Đa ngữ:
  - International Tool Calling: https://arxiv.org/html/2603.05515
  - MASSIVE-Agents: https://aclanthology.org/2025.findings-emnlp.1099/
- Dataset (huggingface.co/datasets): Agent-Ark/Toucan-1.5M, Team-ACE/ToolACE, nvidia/When2Call, glaiveai/glaive-function-calling-v2, NousResearch/hermes-function-calling-v1, Salesforce/xlam-function-calling-60k, Salesforce/APIGen-MT-5k, phamhai/Vietnamese-Function-Calling-Test, 5CD-AI/Vietnamese-Locutusque-function-calling-chatml-gg-translated, AmazonScience/massive-agents
- ToolBench: https://github.com/OpenBMB/ToolBench
- BFCL: https://github.com/ShishirPatil/gorilla/tree/main/berkeley-function-call-leaderboard
- vLLM speculative decoding: https://docs.vllm.ai/en/stable/features/speculative_decoding/

**Kế thừa: speech-LLM hợp nhất** (trên huggingface.co theo tên): Qwen2.5-Omni-3B (+ LICENSE), Qwen3-Omni-30B-A3B-Instruct, Voxtral-Mini-3B-2507, Phi-4-multimodal-instruct, gemma-3n-E2B/E4B-it (+ https://ai.google.dev/gemma/terms), granite-speech-3.3-2b, fixie-ai/ultravox-v0_5-llama-3_2-1b, Step-Audio-2-mini, Kimi-Audio-7B-Instruct (+ https://arxiv.org/abs/2504.18425), MiniCPM-o-2_6, glm-4-voice-9b.
