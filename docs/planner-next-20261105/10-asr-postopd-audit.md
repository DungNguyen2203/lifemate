# 10 — Audit CPU sau OPD: trần ASR và lỗi còn lại

Ngày 06/11/2026 tối, issue [#357](https://github.com/DungNguyen2203/lifemate/issues/357). Đây là P0.2 của [08-feedback](08-feedback.md) §3. Không chạy job GPU nào; chỉ đọc artifact có sẵn trên Datastore và train gold. Script: `training/postopd_audit.py`.

## Kết luận

1. **ASR vẫn mất nhiều điểm.** Cùng một planner chưa học dev291 (8664, công thức think0 8005), giọng chưa nghe:
   - ASR 7244: **64.80** (8665);
   - transcript gold: **72.30** (8666).

   Chênh **+7.50 điểm, CI90 [4.43, 10.76]**, W/L 40/13. Đây là trần của mọi cải tiến ASR trên giọng giống dev291.
2. **Trần này không gom vào một loại lỗi, nên không có cách sửa rẻ.**
   - 45% phần mất nằm ở 37 clip có lỗi thực thể (tên, số, động từ).
   - 55% nằm ở clip không bị cờ thực thể. Đó là các từ đổi nghĩa: "đừng" → "rồi", "à thôi" → "với tôi", "dời" → "giờ", "120" → "122".
   - Gợi ý ngữ cảnh (biasing) có trần nhỏ: chỉ 6/54 giá trị slot bị nghe sai có trong profile hoặc history.
   - Các hướng ASR đã thử đều hoà: N-best, ASR all, soup ASR, FLEURS + TTS, gợi ý tên (mục 5).
3. **Giọng miền Trung/Nam sai nhiều hơn.**
   - Giọng Đà Nẵng của dev291 (Anh Phúc): WER 17.7%, mất 13.5 điểm/mẫu.
   - Giọng Hà Nội: WER 8–9%.
   - Cross-fit cho thấy cùng xu hướng: Huế, Đà Nẵng và TP.HCM 15–20%, Hà Nội 10–14%.
   - Tuy vậy, 69% tổng phần mất đến từ giọng chiếm đa số (Em Linh/Hà Nội, 176/291 clip). Vì vậy, chỉ sửa giọng vùng miền không lấy lại được phần lớn trần.
4. **Lỗi của học sinh vòng 2 trên train (in-sample) chủ yếu là quy ước call đọc.**
   - 34% điểm mất ở các bản ghi sai ở cả hai lần lấy mẫu là "state đúng, chỉ lệch call đọc". Gold tự nó không nhất quán: chỉ 17% call `calendar.list_events` có khoảng ngày; `loyalty.get_points` có `program` ở 58%.
   - Không nên thêm luật cho nhóm này: các rail trước đây (#123, #165, #315) đều thua trên public.
5. **Điều kiện mở lại hướng 3 (08 §4) chưa đạt chắc.**
   - Lỗi điều kiện, chọn đối tượng và write thừa cộng lại khoảng **3.3 điểm/100 episode**, đúng ở ngưỡng 3.
   - Nhưng số này đo in-sample, lấy mẫu T 0.7, và chưa kiểm "sửa được bằng bằng chứng có trước bước lỗi".
   - Điều kiện 2 (đuôi thời gian) và điều kiện 3 (giữ OPD) vẫn chưa có.
   - **Giữ hướng 3 ngoài bản final.**
6. **Không đổi ước tính bản cuối 67–68.**
   - Thay đổi ASR ghép được với OPD mà không train lại planner. Vì vậy mỗi ứng viên ASR chỉ cần một lần public với đúng trọng số OPD.
   - Chưa ứng viên ASR nào có bằng chứng thắng 7244.

## 1. Trần ASR trên dev291 (planner chưa học dev291)

`postopd_audit.py asr-gap runs/e2e_8665 runs/e2e_8666 runs/asr_ft_7244/dev_eval/per_sample.json <data>`

| Nhóm | n | WER 7244 | gold − ASR mỗi mẫu | Phần của tổng |
|---|---|---|---|---|
| Em Linh / Hà Nội | 176 | 7.9% | 8.53 | 69% |
| Anh Phúc / Đà Nẵng | 37 | 17.7% | 13.51 | 23% |
| Em Linh / TP.HCM | 23 | 5.5% | 6.52 | 7% |
| Chị Hạnh / Hà Nội | 35 | 8.6% | 0.90 | 1% |
| Em Linh / Đà Nẵng | 20 | 4.4% | 0.00 | 0% |
| Clip có lỗi thực thể (`evaluate_asr --entity`) | 37 | 18.5% | 26.65 | 45% |
| Clip không lỗi thực thể | 254 | 7.1% | 4.71 | 55% |

**Clip không lỗi thực thể mà gold vẫn hơn:** 25 clip. 24/25 có lỗi từ thật; chỉ 1 clip lệch do định dạng. Nơi mất điểm phân tán:
- giá trị write không mờ: 1.89 điểm/100;
- call thừa hoặc chỉ lệch hash: 1.72;
- sai hoặc thiếu write: 1.20;
- văn bản tự do có F1 ≤ 0.6: 1.03.

So với số cũ: 6769 + gold trên dev291 là +8.0 (6462) và +5.2 (7121); fold 291 trên 66 clip chưa nghe là +13.46 (ASR 6462). Số +7.50 là phép đo mới nhất với đúng ASR đang nộp. Planner 8664 cũ hơn OPD. Planner hiện tại train với input nhiễu nên có thể chịu nhiễu tốt hơn, nhưng chưa đo.

## 2. Lỗi của ASR 7244 trên dev291 (291 clip, giọng chưa nghe)

| Loại (một clip có thể thuộc nhiều loại) | Số clip |
|---|---|
| Đổi động từ hành động: mở → gọi, gửi → cưa, đóng → trống, sửa → xổ | 30 |
| WER > 30% (nói nhanh, giọng địa phương: "răng", "ni", "rứa") | 15 |
| Slot không mờ bị nghe sai: Priya Sharma → visa sama, Ryan → Brian | 6 |
| Số hoặc giờ (theo R5) | 3 |

## 3. Học sinh vòng 2 trên train: in-sample, lấy mẫu T 0.7

`postopd_audit.py rollouts <data> data/crossfit_transcripts.json runs/e2e_10511 runs/e2e_10512` (wise_9910, 1545 bản ghi × 2 mẫu, trung bình 82.21).

**Ba điều cần nhớ khi đọc mục này:**
- Học sinh đã học chính các bản ghi này, nên con số nói về phần chưa thuộc, không phải lỗi trên public (public 65.40).
- Transcript cross-fit đến từ ASR v2 medium train trên nửa kia. Nó nhiễu hơn ASR đang nộp: WER 13.3% và lỗi thực thể 22.3%, so với 8.8% và 12.7% của 7244.
- 582 episode dùng gold là 291 bản ghi dev, tức là bản ghi khác. Không đọc dòng đó như hiệu ứng bật/tắt ASR.

| Transcript học sinh đọc | Episode | Điểm TB |
|---|---|---|
| Cross-fit, không lỗi thực thể | 1842 | 84.04 |
| Có đổi động từ | 422 | 75.42 |
| WER > 30% | 232 | 66.77 |
| Slot bị nghe sai | 96 | 57.58 |
| Số hoặc giờ sai | 74 | 54.95 |

Khoảng 63% (38/60) lỗi giá trị chuỗi có nói ra trong câu là do ASR: giá trị không còn trong transcript. Ví dụ: Ben Taylor → "bên Taylor", anh Long → anh Lâm, Crestview → Redville.

**Điểm mất theo cách scorer tính.** Hash sai thì điểm mẫu là 0; hash đúng thì chỉ mất phần F1 của các call không khớp.

| Loại | Mọi lỗi (/100 episode) | Bản ghi sai ở cả 2 mẫu (269), /100 |
|---|---|---|
| State đúng, chỉ lệch call đọc (tham số tuỳ chọn, query, thừa/thiếu call đọc) | 6.53 | 4.46 (34%) |
| Hỏi lại hay làm luôn | 2.62 | 2.01 (16%) |
| Thiếu write | 1.72 | 1.26 (10%) |
| Write sai đối tượng (id / x-ref) | 1.59 | 1.13 (9%) |
| Write sai số / enum / khác | 1.42 | 1.13 (9%) |
| Sai tool write | 0.97 | 0.81 (6%) |
| Write sai văn bản tự do | 0.65 | 0.65 (5%) |
| Làm khi gold không làm gì | 0.91 | 0.58 (4%) |
| Write sai thời gian | 0.81 | 0.55 (4%) |
| Write thừa | 0.58 | 0.36 (3%) |
| **Tổng** | **17.79** | **12.93** |

Tỉ lệ gold có các tham số hay lệch nhất:

| Tool | Tham số | Gold có tham số |
|---|---|---|
| `contacts.search` | `query` | 87% |
| `calendar.create_event` | `end` | 69% |
| `loyalty.get_points` | `program` | 58% |
| `calendar.list_events` | `date_from` / `date_to` | 17% |
| `weather.get_forecast` | `location` | 10% |
| `smart_home.get_status` | `room` | 8% |

Đây là nhiễu quy ước của nhãn, không phải mục tiêu cho luật.

**Biến thể app (10513/10514 so với 10511/10512, cùng bản ghi):** biến thể 88.99 / 88.70, gốc 90.70 / 89.22. Học sinh đã học chính các biến thể này ở vòng 2, nên số này không đại diện cho tool lạ trên public.

## 4. Điều kiện mở lại hướng 3 (08 §4)

| Điều kiện | Kết quả |
|---|---|
| 1. ≥ 3 điểm mất do điều kiện / chọn đối tượng / write thừa, sửa được bằng bằng chứng có trước bước lỗi | Khoảng 3.3/100: thiếu write 1.26 + sai đối tượng 1.13 + làm khi gold rỗng 0.58 + write thừa 0.36. Đo in-sample, lấy mẫu, chưa đọc vết để biết có sửa được không → **chưa đạt chắc** |
| 2. Đuôi thời gian khi có `<plan>` ≤ 28s | Chưa đo |
| 3. Giữ được OPD | Chưa có cách |

## 5. Hướng cải thiện ASR

**Ràng buộc chung:**
- Còn 0.18B tham số.
- Max hiện 25.6s/30s.
- ASR chọn theo lỗi thực thể rồi WER trên dev291 (decision #128), sau đó xác nhận bằng public. Nhiễu seed ASR khoảng 0.6 WER và 2.8 điểm lỗi thực thể (#263).

| Hướng | Bằng chứng | GPU | Đánh giá |
|---|---|---|---|
| Thêm dữ liệu trong miền (ASR all 1545) | public −1.20 (8663) | — | Đã thử, không hơn |
| Soup ASR; FLEURS + TTS (T5-c) | 9.12% / 8.95% WER, so với 8.80% | — | Đã thử, hoà |
| N-best vào planner | 3/600 clip khác chữ (#24) | — | Đã thử, không đa dạng |
| Gợi ý tên / biasing (`ASR_PROMPT`) | e2e −0.38; trần 6/54 slot nằm trong ngữ cảnh | — | Không làm |
| Dữ liệu giọng địa phương ngoài | ViMD CC BY-NC-ND, Bud500 CC BY-NC-SA, VietSpeech gated (#263) | — | Không qua license |
| ASR thứ hai / ROVER | 0.18B; ghép 2 hệ cần train lại planner | — | Không làm trước 16/11 |
| Thầy OPD đọc transcript gold (học sinh đọc ASR) | Hiện thầy và học sinh đọc cùng transcript (`opd_records.py`); có nguy cơ dạy đoán khi thông tin đã mất | ~18h (dump + 2 train) | Gác, chỉ làm nếu dư slot |
| **Quét decode** (beam 5 → 8/10, length penalty) trên dev291 | Chưa đo; rẻ | < 1h | **1** khi có slot (chỉ eval, không train) |
| **Fine-tune ASR nhân mẫu giọng Trung/Nam** (công thức 7244) | Giọng Đà Nẵng mất 13.5 điểm/mẫu; nhưng chỉ 23% tổng | ~5h | **2**: chọn theo WER/thực thể từng giọng |
| **Fine-tune từ Whisper-large-v3** (công thức 7244, cùng cỡ 1.55B) | Chưa đo; tên tiếng Anh (Priya Sharma, Ben Taylor) là điểm yếu của PhoWhisper | ~6h | **3**: chỉ khi hai hướng trên xong |

Ứng viên ASR nào thắng 7244 trên dev291 (vượt nhiễu seed) thì chạy public với trọng số OPD đang nộp (`runs/wise_9730/merged`, sau này là bản 7 seed vòng 2). Planner giữ nguyên, nên Δ public là của ASR. Thắng thì vào gói final; Docker vẫn build ngày cuối.

**Lịch:** chưa nộp job nào. Seed 3–7 vòng 2 (10745–10749) và train vòng 3 cần đủ 3 slot tới khoảng 08–09/11. Job ASR chỉ chen khi có slot thừa.
