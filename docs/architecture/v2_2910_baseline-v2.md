# Baseline v2: kiến trúc và hướng dẫn triển khai hướng tới 90 điểm

> Viết ngày 29/10/2026, dựa trên `main` `ae875ff`.
>
> - Người đọc: thành viên sẽ code, train và vận hành Baseline v2.
> - Kiến trúc đang chạy: [2810_training-architecture.md](v1_2810_training-architecture.md).
> - Sự thật đã chốt: [STATE.md](../STATE.md).
>
> Mọi con số đều có nguồn (issue, job, report). Chỗ nào là **ước tính** thì ghi rõ. Tài liệu không trích văn bản dataset.

## Mục lục

0. [Tóm tắt](#0-tóm-tắt)
1. [Bối cảnh và các mốc](#1-bối-cảnh-và-các-mốc)
2. [Đề bài: những điểm không được làm sai](#2-đề-bài-những-điểm-không-được-làm-sai)
3. [Quy luật của dataset và hệ quả thiết kế](#3-quy-luật-của-dataset-và-hệ-quả-thiết-kế)
4. [Kiến trúc hiện tại và vì sao chạm trần](#4-kiến-trúc-hiện-tại-và-vì-sao-chạm-trần)
5. [Red team: phản biện và các phương án đã loại](#5-red-team-phản-biện-và-các-phương-án-đã-loại)
6. [Kiến trúc Baseline v2](#6-kiến-trúc-baseline-v2)
7. [Kiến thức cần có](#7-kiến-thức-cần-có)
8. [Hướng dẫn thực thi theo phase](#8-hướng-dẫn-thực-thi-theo-phase)
9. [So sánh baseline hiện tại và Baseline v2](#9-so-sánh-baseline-hiện-tại-và-baseline-v2)
10. [Đánh giá các GitHub issue](#10-đánh-giá-các-github-issue)
11. [Tài liệu tham khảo](#11-tài-liệu-tham-khảo)
12. [Giới hạn của tài liệu](#12-giới-hạn-của-tài-liệu)

---

## 0. Tóm tắt

**Điểm public thật:** B0 đạt 49.22, LLM 6769 đạt 48.44. Mục tiêu của đội là **90**; hạng 1 leaderboard đang là 97.1. Muốn lên 90 phải lấy lại khoảng **41 điểm**.

**Điểm public bị kéo xuống bởi hai trần, không phải một.**

- Đặt public ≈ 0.65 × dev-unseen + 0.35 × dev291 ≈ 0.65 × 46 + 0.35 × 58 ≈ 50, khớp với 49.22. Hệ số 0.65 là tỉ lệ mẫu public dùng app không có trong train.
- **Trần A (tool lạ):** đưa phần tool lạ lên bằng mức tool quen chỉ thêm khoảng **+9…14** điểm public (ước tính).
- **Trần B (tool quen):** dev291 tốt nhất mới 63.5, tức 37% mẫu vẫn sai dù tool đã được học. Lỗi nằm ở giá trị đối số, ASR, cách chọn hành động và số liệu.
- Muốn đạt 90 thì **cả hai trần đều phải lên khoảng 90**.

**Điều kiện cần cho 90.** Hiện chưa có bằng chứng cho cả hai điều kiện, và Phase 0 sẽ đo chúng:

1. Planner chạy với transcript gold (oracle) đạt ≥90 trên dev-unseen.
2. ASR sai token quyết định hash ở dưới khoảng 3% số mẫu.

**Dải kỳ vọng thực tế** cho cascade có WER khoảng 10%: **62–75** (ước tính, theo review độc lập). 90 là mục tiêu kéo. Thứ tự làm việc vì vậy là: **thay đổi rẻ, ít rủi ro, có số đo trước; đặt cược lớn sau.**

**Baseline v2 giữ khung cascade ASR → LLM planner → SDK, nhưng xây lại mọi lớp:**

| Lớp | Việc                      | Nhắm vào                                                                                                                                  |
| ---- | -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| L0   | ASR                        | Medium và large train cùng công thức trên toàn bộ dữ liệu và corpus license tự do; chọn theo entity-WER; chia đoạn clip dài. |
| L1   | Lớp giá trị tất định | Parser số và thời gian tiếng Việt. Bước 1 không cần train lại; bước 2 đưa gợi ý vào prompt.                                |
| L2   | Planner                    | Dữ liệu re-skin giữ cấu trúc, app mới từ taxonomy trung lập, phản ví dụ, WiSE-FT, base model chọn bằng bake-off.               |
| L3   | Rails bất biến           | Veto trước khi gọi SDK rồi retry (không bị log): chỉ dùng tool đã cài, ID phải có nguồn, ask phải đứng cuối.              |
| L4   | Runtime tất định        | Reset KV cache mỗi mẫu, cờ tất định, giới hạn theo số bước thay vì đồng hồ.                                                  |

**Phần cứng:**

- Mỗi job dùng tối đa **32GB VRAM** (lát MIG H200 2g.35gb). Cả đội chạy tối đa **3 job cùng lúc**, tổng khoảng **1,150 slot-giờ** tới 14/11.
- Không dùng 3g.71gb, không dùng GPU của thành viên.
- Máy chấm là 1 × A30 24GB.

**Nguồn dữ liệu được phép:**

- Teacher sinh dữ liệu: **chỉ model mở**, không dùng API trả phí.
- ASR: chỉ thêm **corpus có license tự do**, không dùng TTS.

---

## 1. Bối cảnh và các mốc

| Đo                                                | Cấu hình                                      | Giá trị                  | Nguồn       |
| -------------------------------------------------- | ----------------------------------------------- | -------------------------- | ------------ |
| Public (portal BTC)                                | B0: ASR 6462 beam 5 + LoRA v3 (6619)            | **49.22**            | #16          |
| Public                                             | LLM 6769, còn lại như B0                     | 48.44                      | #16          |
| dev291 proxy                                       | B0                                              | 57.86                      | #8, #13      |
| dev291 proxy                                       | 6769 (lr 2e-4)                                  | **63.52**            | #2           |
| dev291 proxy                                       | RL GRPO từ 6769                                | 63.84, coi như bằng 6769 | #25          |
| dev-unseen (app-holdout, 154 mẫu)                 | H0 (prompt v2, không augment) / H1 (+ augment) | 41.70 / **45.82**    | #9           |
| WER ASR (291 clip cuối dev)                       | PhoWhisper-medium fine-tune + beam 5            | 10.34%                     | P22.d        |
| Oracle ASR (transcript gold, LLM 6769)             | e2e dev291                                      | **TBD** (job 7082)   | #48          |
| A1 (6769 + augment), Q1 (Qwen3.5-4B), P2 (+ synth) |                                                 | **TBD**              | #9, #33, #13 |
| Thời gian/mẫu p50 / p95 / max                    | MIG 1g.18gb, không phải A30                   | 5.0 / 9.4 / 11.6s          | #2           |

Ba điều rút ra từ bảng:

- **dev291 không dự đoán được public**: 6769 hơn B0 5.66 điểm trên dev291 nhưng thua 0.78 trên public. Từ #45, chọn model theo dev-unseen và chỉ dùng public để xác nhận.
- **Lỗi dev291 theo nhóm (B0):**

  | Nhóm lỗi            | Số mẫu |
  | --------------------- | -------- |
  | value                 | 105      |
  | tool_set_differs      | 79       |
  | ask_missing           | 26       |
  | time_value            | 21       |
  | missing_args          | 15       |
  | acted_when_gold_empty | 7        |
  | no_call               | 6        |
  | extra_args            | 6        |

  Lưu ý: `analyze_errors.py` gắn nhãn `value` cho mọi khác biệt chính xác, kể cả khi tham số fuzzy vẫn khớp, nên nhóm `value` bị đếm dư.
- **Chưa từng đo end-to-end với transcript gold.** #48 đang đo.

---

## 2. Đề bài: những điểm không được làm sai

Nguồn: `train+public_test/README.md` (chỉ có ở local) và `docs/LifeMate_Zalo_AI_Challenge_2026_Phan_tich_de_bai_va_hang_muc_code.md`.

### 2.1. Cách chấm

- **Gold rỗng:** 1 điểm nếu không gọi tool nào, 0 nếu gọi bất kỳ tool nào, kể cả tool đọc.
- **Gold không rỗng:** 0 điểm nếu state hash sai hoặc không call nào khớp. Ngược lại tính F1:

  - P = M / (M + U), trong đó U gồm cả call bị SDK từ chối vì sai schema;
  - R = M / |G|.
- **Hai call được tính là khớp** khi:

  - cùng tên tool;
  - đối số không fuzzy giống hệt;
  - đối số `x-match: fuzzy` có token-F1 **> 0.6**, tính sau khi chuyển chữ thường và chuẩn hóa NFC.

  Ghép cặp một-một, không xét thứ tự. Nhưng thứ tự vẫn quyết định state.
- **Hash là SHA-256 của state đã chuẩn hóa, và cách chuẩn hóa khác nhau giữa train và public:** chữ thường, bỏ các trường free-text, bỏ các app chỉ để tra thông tin. **Không được tự tính hash.**
- **Khi bằng điểm:** so call-F1 bỏ qua bước kiểm hash, rồi so thời gian trung bình mỗi mẫu.

### 2.2. Giới hạn

- Tổng tham số **< 6B** và LLM **< 5B**. Đây là giới hạn chặt, và lượng tử hóa không làm giảm số tham số được tính.
- Context ≤ 16,384 token.
- ≤ 30 giây/mẫu trên A30 + Xeon Gold 6442Y 16 nhân + 64GB RAM. Timeout = 0 điểm.
- Chạy offline hoàn toàn.
- Decoding tất định. Nếu chạy lại ra kết quả khác, BTC chạy Docker 5 lần rồi lấy trung bình.

### 2.3. Dữ liệu và model

- Model và dữ liệu công khai phải **phát hành trước 26/10/2026** và có license phù hợp.
- Được dùng model khác để **sinh dữ liệu trong giai đoạn phát triển**, nhưng không được dùng chúng lúc inference.
- **Cấm gán nhãn public/private test** để train hoặc tune, dù làm bằng tay hay bằng model.
- Không đọc, copy hay parse bất kỳ file nào dưới `*_environment/`.
- Mỗi mẫu đúng **một ToolEnv**: không reset, không clone để thử nhiều cách. Bài nộp phải có mọi call thực tế, lấy từ `get_tool_calls()`.

### 2.4. Quy trình

- Nộp public tối đa 5 lần/ngày, tới 16/11.
- Lời giải Docker (code train + inference, dữ liệu, weights offline) nộp trước **16/11 23:59**, tối đa 2 lần. **BTC chỉ xét lần cuối.**
- Private phát hành 20/11, nộp JSONL trước 23/11. Top 2 bị kiểm code.
- Hướng dẫn Docker chính thức chưa có, nên hợp đồng hiện tại là giả định ([container-contract.md](../container-contract.md)).

### 2.5. Rủi ro tuân thủ đang tồn tại (phải xử lý)

| Rủi ro                                                                                                                                                      | Ở đâu                                     | Xử lý trong v2                                                                                    |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| RL mở ToolEnv mới cho mỗi rollout, tức nhiều env cho cùng một mẫu train. Luật "một ToolEnv mỗi mẫu" viết chung, không giới hạn ở tập test. | `training/train_rl.py`, #25                | **Dừng hẳn hướng RL** (cũng đã không học được: 63.84 so với 63.52).              |
| `synth_data.DOMAINS` gần như trùng một-một với 11 app chỉ có ở public. Đây là vùng xám.                                                      | `training/synth_data.py`                   | Thay bằng taxonomy trung lập có ghi nguồn (mục 8, D1).                                         |
| KV cache giữ qua các mẫu: chỉ 83/101 lượt ra giống bản không cache.                                                                                 | `LocalLLM._cache` trong `llm_backend.py` | Reset mỗi mẫu (R1).                                                                               |
| Nhánh rẽ theo đồng hồ (soft stop 5s, kill ở 30s) cho kết quả khác nhau khi chạy lại trên máy khác.                                             | `agent.py`, `worker.py`                  | Thiết kế để max ≤ 20s và giới hạn theo số bước; soft stop chỉ là lưới an toàn (R3). |
| Clip dài hơn 30s bị báo lỗi, nên mẫu đó được 0 điểm.                                                                                           | `asr.read_wav`                             | Chia đoạn (R4).                                                                                   |
| `configs/llm-qwen35-4b.json` ghi `revision_committed` chép từ Qwen3-4B.                                                                                | config                                       | Sửa provenance trước khi nộp.                                                                   |
| Chọn model lặp đi lặp lại theo điểm public dễ trượt thành tune trên public.                                                                      | quy trình                                   | Public chỉ để xác nhận; quyết định dựa trên dev-unseen.                                   |

---

## 3. Quy luật của dataset và hệ quả thiết kế

Các quy luật dưới đây được rút ra bằng thống kê trên 1545 mẫu train, 634 mẫu public (chỉ phần input), hai catalog và mã nguồn SDK. Không mở `*_environment`.

| # | Quy luật                                                                                                                                                                                                         | Số liệu                                                                                                                                                                                                      | Hệ quả cho thiết kế                                                                                                                            |
| - | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1 | **ID (x-ref) luôn lấy từ kết quả tool**, không bao giờ từ câu nói                                                                                                                                 | 1277/1278: 75% từ kết quả trước đó trong cùng quỹ đạo, 24.5% từ `tool_results` của history (99% dùng lại, không tra lại)                                                                    | Rail L3: veto mọi ID không có nguồn. Học "dùng lại ID trong history".                                                                       |
| 2 | **Ask** (14% mẫu) luôn là call cuối, đúng 1 ask, đúng 1 tham số                                                                                                                                    | Ask theo ID (131): 113 xảy ra khi read trả về ≥2 ứng viên. `contacts.search`: 1 kết quả thì dùng (105/131); ≥2 kết quả thì ask (74/103)                                                        | Rail "ask phải ở cuối". Phản ví dụ "2 ứng viên thì ask". **Không** dùng guard cứng, vì ≥2 ứng viên mà vẫn dùng có 11 ca. |
| 3 | **Gold rỗng** (7.2%) gồm các trường hợp: rút lại yêu cầu, chit-chat, điều kiện sai, app chưa cài hoặc không có tool, giá trị không hợp lệ. Gold không bao giờ gọi tool chưa cài | Train gắn nhãn rỗng cho vài yêu cầu thuộc domain chỉ có ở public                                                                                                                                     | Phản ví dụ "gỡ app thì không gọi", để model học quyết định theo `installed_apps` thay vì theo chủ đề.                           |
| 4 | **Gold tối thiểu:** tham số tùy chọn chỉ có khi người dùng nói ra                                                                                                                                | `repeat` 0/115, `attendees` 0/39, `limit` không bao giờ có…                                                                                                                                          | Giữ nguyên cách bỏ khóa rỗng của normalizer. Dữ liệu synth phải theo đúng nguyên tắc này.                                           |
| 5 | **Số tiền luôn được đọc bằng chữ**                                                                                                                                                                | 0/146 viết bằng chữ số; toàn số nguyên, phần lớn là bội của 1000. Chỉ 207/1545 câu có chữ số                                                                                                  | Lớp L1, parser số tiếng Việt, là **bắt buộc**.                                                                                        |
| 6 | **Datetime luôn có dạng** `YYYY-MM-DDTHH:MM:SS+07:00`                                                                                                                                                  | "mai" là +1 ngày ở 261/270 ca; thứ X là lần gần nhất sắp tới. Tham số giờ của alarm/reminder/calendar **không có** `format`, nên viết sai dạng vẫn được lưu và làm hỏng hash | Normalizer ISO (đã có) cộng bộ phân giải thời gian L1.                                                                                     |
| 7 | **11 app chỉ có ở public dùng cùng ngữ pháp** list/search → act-on-ID như app train                                                                                                                | train_bus_tickets ≈ flights; grocery/ecommerce ≈ food_delivery + shopping_list… 184/634 mẫu public có call minh họa tool lạ trong history; 30/34 tool lạ được minh họa ở đâu đó               | Re-skin giữ cấu trúc là cách sinh dữ liệu đúng nhất cho tool lạ.                                                                        |
| 8 | **Train và public do cùng một generator tạo ra**                                                                                                                                                        | 1018/1299 chuỗi tool call trong history của public cũng có trong train; câu assistant theo khuôn mẫu                                                                                                    | Dữ liệu synth phải bắt chước phong cách của generator.                                                                                     |
| 9 | **Có khoảng 6–7 app gây nhiễu mỗi mẫu**                                                                                                                                                              | ~31 tool được cài, gold chỉ chạm ~1.4 app                                                                                                                                                                | Phản ví dụ thêm hoặc bớt app; prompt có thể rút gọn (A/B).                                                                               |

**Số liệu audio:**

|        | Clip cuối, median | Tổng audio mỗi mẫu, median / p90 / max | Số clip mỗi mẫu |
| ------ | ------------------ | ----------------------------------------- | ------------------ |
| Public | 7.2s               | 12.7 / 26.5 / **83s**               | 1–13              |

Clip dài nhất của public là 20.2s, nhưng private có thể dài hơn, vì vậy phải chia đoạn.

---

## 4. Kiến trúc hiện tại và vì sao chạm trần

Chi tiết: [2810_training-architecture.md](v1_2810_training-architecture.md).

```text
audio ─► PhoWhisper-medium FT (beam 5 clip cuối, greedy history)
       ─► text ─► Qwen3-4B-Instruct-2507 + LoRA r16 (prompt v1, ≤1 call/lượt, ~31 schema/lượt)
       ─► normalizer đối số ─► validate (không log) ─► SDK call ─► … tối đa 8 bước
```

**Tám nguyên nhân chạm trần.** Bảng không cộng dồn được, vì các nguyên nhân chồng lấn lên nhau.

| # | Nguyên nhân                                                                                  | Trần | Bằng chứng                                                                                           |
| - | ---------------------------------------------------------------------------------------------- | ----- | ------------------------------------------------------------------------------------------------------ |
| 1 | Planner không tổng quát sang tool lạ: SFT trên ~25 app nhớ luôn tên và mẫu đối số | A     | Public 49 vs dev291 58–64; dev-unseen 42–46; augment +4.1                                            |
| 2 | ASR sai đúng những token quyết định hash (tên, động từ, số)                         | A + B | Chỉ 68/291 clip dev không có lỗi nào; đọc tay dev30 thấy khoảng ½ lỗi do ASR; #48 đang đo |
| 3 | Một LLM 4B tự tính số tiền và thời gian                                                 | B     | value + time_value là nhóm lỗi lớn nhất; số tiền luôn đọc bằng chữ                         |
| 4 | Lệch chính sách act / ask / rỗng                                                           | A + B | ask_missing 26, acted_when_gold_empty 7, no_call 6; nhãn rỗng theo domain                            |
| 5 | Model nộp chưa được train trên toàn bộ 1545 bản ghi; ASR chỉ 3 epoch, không augment | B     | 6462/6769 train trên 1254 ID                                                                          |
| 6 | Prompt dài: ~31 schema, tới 9.2K token                                                       | A     | tool_set_differs 79; train chậm                                                                       |
| 7 | Không tất định                                                                             | —    | KV cache giữa các mẫu; nhánh theo đồng hồ                                                       |
| 8 | Cách đo yếu                                                                                 | —    | n=154, SE ±4; so không ghép cặp; P1 đổi 3 biến cùng lúc                                       |

**Những dữ kiện còn yếu, đừng coi là chân lý:**

- Tỉ lệ lỗi do ASR so với do planner (mới có N=30 đọc tay).
- Kết luận "digits và v2 làm hại": bị nhiễu vì P1 đổi 3 biến cùng lúc.
- Kết luận "noisy SFT không giúp": mới đo teacher-forced, chưa đo end-to-end.
- Kết luận "GRPO không học": do triển khai (nhóm rollout cùng điểm), không phải bằng chứng chống RL.
- Timing trên A30: chưa đo.

---

## 5. Red team: phản biện và các phương án đã loại

Kiến trúc ban đầu được hai vòng phản biện độc lập: một agent red team và một review bằng Fable 5.1, kết luận *APPROVE WITH CHANGES*. Các kết luận đã được đưa vào mục 6 và mục 8.

### 5.1. Đã loại, kèm lý do

| Phương án                                                                                     | Lý do loại                                                                                                                                                                                                                                                             |
| ------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Speech-LLM hợp nhất** (Qwen2.5-Omni-3B, Phi-4-multimodal, Voxtral-Mini-3B, Gemma 3n/4) | Không có model nào vừa < 6B, có LLM < 5B, hỗ trợ tiếng Việt và license tự do cùng lúc. VoiceAgentBench cho thấy cascade thắng speech-LLM với ngôn ngữ không phải tiếng Anh. 1545 mẫu không đủ dựng lại khả năng agent.                      |
| **ASR thứ hai + ROVER/hotword** (gipformer-65M)                                           | Cần runtime sherpa-onnx/icefall mới trong Docker. Kết quả là tự công bố. Với hai hệ thống, ROVER thực chất chỉ còn là chọn theo confidence. Tên liên hệ không có trong context lúc chép lời. "ASR gợi ý tên" đã thử: 57.48, không giúp. |
| **N-best từ beam search**                                                                 | Chỉ 3/600 clip có phương án khác về chữ (#24).                                                                                                                                                                                                                   |
| **GRPO / RL nhiều env**                                                                   | 63.84 so với 63.52 (#25), lại có rủi ro luật.                                                                                                                                                                                                                       |
| **Simulator tự viết để kiểm quỹ đạo**                                              | Sẽ lệch với SDK thật ở fuzzy search, `done:false`, dạng ID, cách chuẩn hóa.                                                                                                                                                                                   |
| **Constrained decoding bằng grammar** (XGrammar)                                          | Tập ID cho phép đổi ở từng bước nên phải dựng lại grammar, và phải bọc cả định dạng text lẫn XML. Chỉ nhắm vào lỗi định dạng và ID, vốn là nhóm nhỏ. Veto + retry (L3) cho phần lớn lợi ích với khoảng 1 ngày công.              |
| **Guard cứng ghi đè quyết định**                                                     | Ngay quy luật "≥2 ứng viên thì ask" cũng chỉ đúng 74/103, và "khớp chính xác" phải phán đoán trên text ASR có nhiễu. Chỉ giữ những veto đúng 100%.                                                                                              |
| **Thinking ở bước 0, retrieval few-shot**                                               | Tốn thời gian và token, lệch phân phối so với SFT, đi ngược mục tiêu rút gọn prompt.                                                                                                                                                                       |
| **Planner sinh cả chương trình rồi interpreter thực thi**                            | Phải chuyển gold sang dạng chương trình, kể cả các điều kiện ngầm (461 read chỉ để kiểm điều kiện). Quá rủi ro với hạn 16/11.                                                                                                                    |
| **Ensemble nhiều LLM**                                                                    | LLM phải < 5B, và gấp đôi latency.                                                                                                                                                                                                                                  |
| **TTS sinh audio**                                                                         | Operator quyết định không dùng. License TTS tiếng Việt phần lớn là NC.                                                                                                                                                                                         |
| **Qwen3-ASR-1.7B**                                                                         | 2.04B tham số + 4.02B = **6.06B**, vượt giới hạn (#28). Bản 0.6B zero-shot có WER 32.9%.                                                                                                                                                                    |

### 5.2. Đính chính

`docs/training-plan.md` ghi "Qwen3-ASR-1.7B + LLM = 5.72B". Con số này **sai**; tổng thực tế là 6.06B.

---

## 6. Kiến trúc Baseline v2

```text
                     ┌──────────────────────────── L4 runtime tất định ────────────────────────────┐
audio (cuối + history)│                                                                              │
   │                 │  reset KV cache mỗi mẫu · cờ tất định · giới hạn theo số bước · warm-up      │
   ▼                 │                                                                              │
 L0 ASR ─────────────┼─► text ─► L1 lớp giá trị (parser số/thời gian) ─► khối gợi ý (bước 2)       │
 PhoWhisper (medium  │                                                    │                         │
 hoặc large, chọn    │                                                    ▼                         │
 theo entity-WER)    │   context + schema tool ─────────────────► L2 planner (LoRA, base qua bake-off)
 chia đoạn > 30s     │                                                    │ <tool_call>             │
                     │                                                    ▼                         │
                     │   L1 bước 1: arg_normalizer + parser số/giờ ─► L3 rails (veto → retry, không log)
                     │                                                    │                         │
                     │                                                    ▼                         │
                     │                                     SDK (một ToolEnv/mẫu) ─► log + state hash │
                     └──────────────────────────────────────────────────────────────────────────────┘
```

### 6.1. L4: runtime tất định (làm đầu tiên)

- **Reset KV cache khi đổi mẫu.** Prefix cache vẫn được dùng giữa các bước *trong cùng một mẫu*, vì phần này tất định.
- **Cờ tất định**, đặt trước khi import torch trong worker:
  - `CUBLAS_WORKSPACE_CONFIG=:4096:8`
  - `torch.backends.cuda.matmul.allow_tf32 = False`
  - `torch.backends.cudnn.allow_tf32 = False`
  - `torch.use_deterministic_algorithms(True, warn_only=True)`
  - Giữ `enable_cudnn_sdp(False)` như hiện tại.
- **Không rẽ nhánh theo đồng hồ khi chạy bình thường.**
  - Thiết kế để max ≤ 20s/mẫu trên lát 1g.18gb.
  - Giới hạn bằng `max_steps`.
  - `soft_reserve_seconds` hạ xuống 3s, chỉ là lưới an toàn. Thống kê `trace.events` phải cho thấy nó không bao giờ kích hoạt.
- **Warm-up ngoài deadline:** đã có từ P30.

### 6.2. L1: lớp giá trị tất định

Dữ kiện: số tiền luôn được nói bằng chữ, giờ toàn là biểu thức tương đối. Một model 4B tính những thứ này kém hơn một parser.

**Bước 1, không cần train lại:**

- Module `vi_itn.py` với hai hàm:
  - `parse_vi_number`: "hai trăm năm mươi nghìn" → 250000; "một triệu rưỡi" → 1500000; "năm trăm k"; "hai mươi lăm"; "mốt", "tư", "linh", "lẻ".
  - `resolve_vi_time`: mai/kia/mốt, thứ X tuần này/tuần sau, sáng/trưa/chiều/tối/đêm, rưỡi, kém 15, "X nữa", "từ X đến giờ".
- `arg_normalizer` gọi parser khi tham số kiểu `integer`/`number` nhận chuỗi chữ.

**Bước 2, cần train lại và một issue decision vì đổi prompt:**

- Gắn **khối gợi ý** vào lượt người dùng, ví dụ `[số: 250000] [giờ: 2026-11-02T19:00:00+07:00]`.
- Bỏ gợi ý khi parse mơ hồ.
- Dữ liệu train được render bằng **cùng annotator trên transcript cross-fit**, không phải trên text gold, để train và inference cùng phân phối.

Parser L1 còn dùng làm **bộ kiểm nhãn** cho synth: mọi số và giờ trong gold phải suy ra được từ câu nói.

### 6.3. L3: rails bất biến (veto rồi retry)

`validate()` không bị log, và một lượt bị veto không sinh call nào cho SDK. Vì vậy veto + retry không tốn precision. **Phải kiểm lại điều này trên SDK đi kèm private.**

| Rail                   | Điều kiện veto                                                                                                        | Phản hồi cho model                                                                           |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------- |
| Tool đã cài         | Tên không có trong `installed_apps` ∪ sys                                                                          | Đã có (`PlannerError` → retry)                                                           |
| **Nguồn x-ref** | Tham số có `x-ref` mà giá trị không xuất hiện trong observation nào hoặc trong `tool_results` của history | "ID {v} chưa xuất hiện trong kết quả nào; hãy tra cứu bằng công cụ đọc phù hợp" |
| Ask đứng cuối       | Một call nằm sau ask thành công                                                                                      | Dừng (đã có)                                                                               |
| Write `done:false`   | Lặp y hệt một write đã trả `done:false`                                                                          | "Lệnh trước chưa thực hiện được; kiểm tra lại ID"                                   |
| Dedupe read            | Read trùng hệt trước khi có write                                                                                   | Đã có (`cached_read`)                                                                     |

**Phục hồi khi read trả rỗng** (ASR nghe sai tên): không làm bằng rail. Phần này học qua **phản ví dụ** ở L2: read rỗng → list → chọn ứng viên gần âm nhất. Sai hash là mất trọn điểm mẫu, nên thêm một read vẫn có lợi.

### 6.4. L2: planner

**Base model, quyết định bằng bake-off ở Phase 1:**

| Ứng viên                                                                                           | Tham số text | Ưu                                                   | Rủi ro                                                                                 | Điều kiện được chọn                                                                                                                         |
| ---------------------------------------------------------------------------------------------------- | ------------- | ----------------------------------------------------- | --------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Qwen3-4B-Instruct-2507** @`cdbee75f17c01a7cc42f958dc650907174af0554` (Apache-2.0, 08/2025) | 4,022,468,096 | Đang chạy ổn, có prefix cache, đã đo tốc độ | BFCL-v3 61.9 (card)                                                                     | Mặc định                                                                                                                                        |
| Qwen3.5-4B (Apache-2.0, 02–03/2026)                                                                 | 4,205,751,296 | τ2 79.9 (card, nhiều khả năng đo với thinking)  | Không crop được prefix cache; FLA/Triton phải JIT trên Ampere (sm_80); format XML | Hơn ≥ 3 điểm ghép cặp trên fold lớn **và** p95 ≤ 12s trên 1g.18gb **và** chạy 2 lần ra giống từng byte. Stop-loss 5/11 |

**Dữ liệu, theo thứ tự ưu tiên:**

1. **Bản ghi thật + augmentation A1:**
   - `--rename-prob 0.3 --shuffle-tools --drop-app-prob 0.3 --recovery-prob 0.15`;
   - `--noisy-fraction 0.7` với transcript cross-fit.
2. **Phản ví dụ** (code mới trong `augment.py`):
   - *gỡ app*: target rỗng; chỉ áp cho mẫu mà mọi call gold thuộc một app;
   - *2 ứng viên thì ask*;
   - *read rỗng thì list rồi chọn*.
3. **Re-skin giữ cấu trúc:**
   - Lấy một bản ghi train, đổi tên app/tool/tham số bằng code (như `augment.rename_record`).
   - Teacher **chỉ viết lại phần chữ**: mô tả tool, câu nói, câu assistant, giá trị free-text trong kết quả. Giá trị slot được bọc bằng dấu `⟦…⟧` để teacher không được sửa.
   - Vì vậy nhãn đúng theo cấu trúc, không phụ thuộc chất lượng teacher.
4. **App mới từ taxonomy trung lập:**
   - Dùng `generate_synth.py` với danh sách domain mới.
   - Lọc bằng **hai teacher đồng thuận**: teacher B giải lại yêu cầu do teacher A sinh, chỉ giữ bản ghi khi call khớp theo `evaluation._matches`.
5. **Trần quy mô:** **8K bản ghi synth hoặc 1 epoch synth.** Trước khi scale, đo đường cong 2K/5K trên fold lớn.

**Recipe gốc** (giữ những gì đã thắng, đổi từng biến một):

| Tham số  | Giá trị                                                                |
| --------- | ------------------------------------------------------------------------ |
| LoRA      | r 32 (thử thêm 64), α = 2r, dropout 0.05, target q,k,v,o,gate,up,down |
| Optimizer | lr 2e-4 (công thức 6769), warmup 20, linear, clip 1.0, grad-accum 8    |
| Epoch     | 2 cho dữ liệu thật, 1 cho synth                                       |
| Packing   | Bật (#47); `--ckpt-min-tokens 2048`                                   |
| Prompt    | v1 cho tới khi issue decision chấp nhận prompt v3 (có khối gợi ý) |

**Chọn checkpoint:**

- **WiSE-FT:** merged = base + α · ΔLoRA với α ∈ {0.6, 0.8, 1.0}.
- Trung bình adapter của 2–3 checkpoint cuối.
- Chọn trên fold lớn.

### 6.5. L0: ASR

**Không chốt trước model lớn.** PhoWhisper-large lần trước chỉ hơn medium 0.26 điểm WER (17 lỗi trên 6547 từ) với công thức dữ liệu nhỏ. Lần này chạy **cùng một công thức** trên cả hai:

- dữ liệu: 5036 clip của cuộc thi (cả clip history), Common Voice vi bản phát hành trước 26/10/2026 (CC0, khoảng 6 giờ validated), FLEURS vi (CC-BY 4.0, khoảng 10 giờ, cần NOTICE);
- augmentation: SpecAugment, speed perturbation 0.9/1.0/1.1;
- epoch: 5–8;
- chọn theo **entity-WER** (mục 8, A3).

Hai lưu ý:

- Clip dài hơn 30s được **chia đoạn**, không cắt.
- Corpus ngoài nhỏ và khác domain (văn bản đọc to). Giới hạn tỉ lệ corpus ngoài ≤ 40% số bước, và luôn so với bản chỉ dùng dữ liệu của cuộc thi.

| Model                       | Tham số                            | License                 | Pin                                          |
| --------------------------- | ----------------------------------- | ----------------------- | -------------------------------------------- |
| `vinai/PhoWhisper-medium` | 763,857,920                         | BSD-3                   | `55a7e3eb6c906de891f8f06a107754427dd3be79` |
| `vinai/PhoWhisper-large`  | ~1.55B (đếm lại từ safetensors) | BSD-3 (kiểm lại card) | Pin commit lúc tải về                     |

### 6.6. Ngân sách tham số: dùng hết 6B khi đo được là có lợi

| Phương án | Planner           | ASR                      | Tổng              | Khi nào chọn                    |
| ------------ | ----------------- | ------------------------ | ------------------ | --------------------------------- |
| **A**  | Qwen3-4B 4.022B   | PhoWhisper-large ~1.55B  | **≈ 5.57B** | Large thắng entity-WER           |
| **B**  | Qwen3.5-4B 4.206B | PhoWhisper-large ~1.55B  | **≈ 5.76B** | Large thắng và Qwen3.5 qua gate |
| Fallback     | Qwen3-4B 4.022B   | PhoWhisper-medium 0.764B | 4.79B              | Large không thắng               |

**Vì sao không "nhét" thêm tham số cho đủ 6B:**

- LLM phải < 5B, và không có LLM mạnh nào ở khoảng 4.5–4.99B.
- Hai LLM thì gấp đôi latency.
- ASR là chỗ duy nhất tham số mua thêm được độ chính xác, và chỉ khi có thêm dữ liệu.
- Mỗi model đưa vào image phải được đếm tham số từ safetensors. Riêng Qwen3.5 chỉ ship phần text.

### 6.7. Ràng buộc 32GB VRAM

| Việc                    | Cách cho vừa 32GB                                                                                                                                                                                      | VRAM ước tính                 |
| ------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------- |
| Train planner 4B         | LoRA bf16 + gradient checkpointing + packing. Không full FT được: trọng số + Adam khoảng 64GB                                                                                                     | 13–22GB (lần chạy cũ 12.8GB) |
| Train PhoWhisper-large   | Trọng số bf16, AdamW 8-bit (bitsandbytes), gradient checkpointing, batch 4 × accum 4. Nếu vẫn vượt: đóng băng nửa dưới encoder                                                              | 20–30GB                         |
| Teacher sinh dữ liệu   | Lượng tử 4-bit trên vLLM. Teacher A: `Qwen/Qwen3-14B-AWQ` (bản AWQ chính thức) hoặc một bản AWQ đã kiểm của Qwen3-30B-A3B-Instruct-2507. Teacher B: `Qwen/Qwen3-8B` bf16 (đang dùng) | 9–20GB                          |
| Eval / public            | Lát 1g.18gb, cũng là proxy cho A30                                                                                                                                                                    | 10–12GB                         |
| Inference trên A30 24GB | Planner bf16 ~8.4GB + large fp16 ~3.1GB + KV cache                                                                                                                                                       | Vừa                             |

---

## 7. Kiến thức cần có

| Chủ đề                               | Cần biết gì                                                                                                                                  | Đọc ở đâu                                                                                                                      |
| --------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| Fine-tune Whisper                       | Train cả encoder; token prefix ngôn ngữ/task; beam search; prompt_ids                                                                        | [PhoWhisper](https://arxiv.org/abs/2406.02555), `training/train_asr.py`                                                            |
| SpecAugment, speed perturbation         | Che dải thời gian/tần số; đổi tốc độ 0.9/1.1; trộn dữ liệu thật                                                                    | [SpecAugment](https://arxiv.org/abs/1904.08779)                                                                                      |
| entity-WER                              | Đo lỗi trên token quyết định (tên, số, giờ, động từ) thay vì WER toàn câu                                                        | Mục 8, A3                                                                                                                          |
| ITN tiếng Việt                        | Đổi lời nói sang dạng viết: số đếm (trăm/nghìn/triệu, mươi/lăm/mốt/tư, linh/lẻ, rưỡi), biểu thức thời gian tương đối | Tự viết, có test; tham khảo cách ITN dùng WFST                                                                                |
| LoRA, packing                           | Rank và alpha, target module; packed training không đổi loss (#45)                                                                          | [LoRA](https://arxiv.org/abs/2106.09685), `training/train_planner.py`                                                              |
| WiSE-FT, trung bình checkpoint         | Nội suy base và bản fine-tune để bớt overfit, tổng quát tốt hơn ngoài phân phối                                                    | [WiSE-FT](https://arxiv.org/abs/2109.01903), [LiNeS](https://arxiv.org/abs/2410.17146)                                                |
| Dữ liệu cho tool lạ                  | Che tên function (Hammer), API tổng hợp (ToolACE), quỹ đạo có kiểm (APIGen-MT), dữ liệu "không liên quan"                           | [Hammer](https://arxiv.org/abs/2410.04587), [ToolACE](https://arxiv.org/abs/2409.00920), [APIGen-MT](https://arxiv.org/abs/2504.03601) |
| Lọc bằng teacher đồng thuận        | Teacher B giải lại, chỉ giữ bản ghi khớp, như ý tưởng rejection sampling / self-consistency                                           | [STaR](https://arxiv.org/abs/2203.14465)                                                                                             |
| Leave-apps-out CV, bootstrap ghép cặp | Hold-out theo nhóm app; so hai hệ thống trên cùng mẫu; CI và P(Δ > 0)                                                                   | `src/lifemate/dev_split.py`; mục 8, E2                                                                                           |
| Tất định trên GPU                   | TF32, cuBLAS workspace, thuật toán tất định, KV cache, Triton JIT                                                                          | [PyTorch reproducibility](https://pytorch.org/docs/stable/notes/randomness.html)                                                     |
| vLLM + AWQ                              | Chạy teacher lượng tử 4-bit trên 32GB; batch nhiều prompt                                                                                 | [vLLM quantization](https://docs.vllm.ai/en/latest/features/quantization/)                                                           |
| Docker offline có GPU                  | Bake weights vào image; `--network none`; chọn driver/CUDA (cu128 cần driver ≥ 570, nếu cần dùng cuda-compat hoặc cu124)              | [container-contract.md](../container-contract.md)                                                                                    |
| Quy trình nhóm                        | Issue → branch → TDD → PR → STATE; đặt tên job                                                                                           | [AGENTS.md](../../AGENTS.md)                                                                                                         |

---

## 8. Hướng dẫn thực thi theo phase

### 8.0. Quy tắc chung (bắt buộc)

1. **Mỗi hạng mục có một issue** theo template `task`. Riêng hạng mục đổi thứ đã chốt (prompt, dev split, evaluator, cấu hình chấm, `contracts.py`) dùng template `decision` và phải được operator đồng ý trước.
2. **Branch** đặt tên `<loại>/<số-issue>-<mô-tả>`. **TDD:** viết test (fixture tự tạo trong `tests/helpers.py`) và cho nó fail (RED) trước, rồi implement, rồi chạy full suite `python -m unittest discover -s tests -t . -v`.
3. **PR vào `main`.** Ghi kết quả vào issue. Nếu đổi sự thật đã chốt thì sửa `docs/STATE.md` trong cùng PR.
4. **Job HPC:**
   - Đặt tên `<github-user>_<issue>_<việc>`.
   - Chạy `python .agents/skills/run-uit-hpc/scripts/check_plan.py <plan.json>` trước khi submit.
   - **Chỉ dùng lát ≤ 32GB:**
     - small `--partition small --qos=mig1-18 --gres=gpu:1g.18gb:1`
     - normal `--partition normal --qos=mig2-35 --gres=gpu:2g.35gb:1 --cpus-per-task=8 --mem=64G`
   - Xem các issue đang mở trước khi submit; cả đội tối đa 3 job.
5. **Mỗi thí nghiệm đổi đúng một biến** so với mốc của nó.
6. **Gate thống kê**, đo trên **fold lớn** (E1):
   - Δ ghép cặp ≥ +2 điểm và P(Δ > 0) ≥ 0.8 theo bootstrap (E2);
   - dev291 không giảm quá 1 điểm.

### 8.1. Phân công 4 track

| Track                            | Phạm vi                                | Phase 0                                               | Phase 1                                                                        | Phase 2–3                                     |
| -------------------------------- | --------------------------------------- | ----------------------------------------------------- | ------------------------------------------------------------------------------ | ---------------------------------------------- |
| **R, runtime và Docker**  | L3, L4, Docker, timing                  | R1–R4, R6, ảnh F0                                   | R5 (L1 bước 1), R7 Docker, đo timing                                        | Tích hợp, checklist, Docker #1/#2            |
| **D, data engine**         | Taxonomy, re-skin, synth, phản ví dụ | D1 taxonomy, pilot throughput D5                      | D2 re-skin, D3 synth hai teacher, D4 phản ví dụ, đường cong 2K/5K        | Vòng dữ liệu thứ hai theo lỗi còn lại   |
| **P, planner**             | Recipe, bake-off, WiSE-FT, train cuối  | Kết quả A1/Q1, recipe gốc trên fold lớn          | P1 bake-off, P2 recipe có phản ví dụ + re-skin, L1 bước 2 (sau decision) | P3 WiSE-FT, P4 train trên toàn bộ dữ liệu |
| **A, ASR và đo lường** | ASR, entity-WER, fold, bootstrap        | E1 fold lớn, E2 bootstrap, A3 entity-WER, oracle #48 | A1 corpus ngoài + ledger, A2 medium vs large                                  | ASR cuối trên toàn bộ dữ liệu            |

**Thứ tự ưu tiên slot HPC:** train planner > sinh dữ liệu > train ASR > eval. Riêng ảnh F0 và public xác nhận được ưu tiên khi có gate.

### 8.2. Ngân sách GPU-giờ (29/10–14/11, khoảng 1,150 slot-giờ)

Thời lượng ước tính lấy từ #45 (packing 11.7s/bước, nhanh 2.7×) và các job cũ; sẽ đo lại ở pilot.

| Track | Hạng mục                                                       | Số lần × giờ (ước tính) | Slot-giờ        |
| ----- | ---------------------------------------------------------------- | ------------------------------ | ---------------- |
| P     | Pilot trên tập con (~2K bản ghi, 1 epoch)                     | 8 × 4h                        | 32               |
| P     | Train đầy đủ trên fold lớn (dữ liệu thật + ≤ 8K synth) | 5 × 20h                       | 100              |
| P     | Train cuối trên toàn bộ dữ liệu (+ bản dự phòng)        | 2 × 30h                       | 60               |
| P     | Qwen3.5 (chậm hơn vì không có FLA lúc train)               | 1 × 36h                       | 36               |
| D     | Teacher sinh dữ liệu (re-skin + app mới + teacher B kiểm)    | 6 × 24h                       | 144              |
| A     | ASR medium vs large × có/không corpus ngoài                  | 4 × 24h                       | 96               |
| A     | ASR cuối trên toàn bộ dữ liệu                              | 1 × 30h                       | 30               |
| Đo   | e2e fold lớn / dev291 / public / oracle                         | 45 × 1.5h                     | 68               |
| R     | Timing, tất định, Docker                                      | 10 × 2h                       | 20               |
|       | **Cộng**                                                  |                                | **≈ 586** |
|       | Dự phòng cho job lỗi, chờ hàng, chạy lại                  |                                | ≈ 560           |

Bảng còn dư khá nhiều, nhưng thực tế ràng buộc chặt hơn là **3 job đồng thời** và **thứ tự phụ thuộc**, không phải tổng số giờ. Không chiếm slot bằng job không có trong plan. **Dừng ngay:** RL (#25), synth chạy theo `DOMAINS` cũ (#13), F1 với công thức cũ (#4).

### 8.3. Phase 0 — 29/10 → 2/11: đo và bảo vệ

**Mục tiêu:** biết trần thật, có kết quả tất định, có sẵn một bài nộp bảo đảm.

#### Code

| ID           | File / hàm                                                                                                                | Thay đổi                                                                                                                                                                                                                                                                                                                                                                                                            | Test (viết trước)                                                                                                                                         |
| ------------ | -------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **R1** | `src/lifemate/llm_backend.py` → `LocalLLM.reset_cache()`; `src/lifemate/planner.py` → `OfflinePlanner.next_call` | `reset_cache()` đặt `_cache = None` và `_cached_ids = []`. Planner gọi nó khi `request.sample_id` khác mẫu trước. Prefix cache trong cùng mẫu vẫn giữ.                                                                                                                                                                                                                                           | `tests/test_planner.py`: fake LLM đếm số lần reset; hai mẫu xen kẽ thì mỗi lần đổi mẫu reset 1 lần, các bước cùng mẫu không reset.      |
| **R2** | `src/lifemate/worker.py` (`_serve`, trước `build()`), `models.build_models`                                      | Đặt `CUBLAS_WORKSPACE_CONFIG` trước khi import torch; tắt TF32; `use_deterministic_algorithms(True, warn_only=True)`.                                                                                                                                                                                                                                                                                        | Test đơn vị: biến môi trường đã có trong process con (stub build đọc `os.environ`).                                                            |
| **R3** | `src/lifemate/cli.py` (`--soft-reserve-seconds` mặc định 3), `configs/container/*`                                | Hạ soft reserve xuống 3s. Báo cáo số lần `soft_stop` trong report.                                                                                                                                                                                                                                                                                                                                            | Cập nhật `tests/test_cli_infer.py` (help/mặc định).                                                                                                   |
| **R4** | `src/lifemate/asr.py` → `read_wav`, `OfflineTranscriber._generate`                                                  | Bỏ lỗi "longer than 30s". Chia clip thành các đoạn ≤ 28s cắt tại đoạn năng lượng thấp nhất trong cửa sổ ±2s, chép lời từng đoạn rồi nối lại.                                                                                                                                                                                                                                               | `tests/test_asr.py`: WAV tự tạo 65s cho 3 đoạn; ghép lại đúng thứ tự; clip ngắn không đổi.                                                   |
| **R6** | `src/lifemate/agent.py` → `run_sample`                                                                                | Rail **nguồn x-ref**: trước `validate`, mọi tham số có `x-ref` phải có giá trị xuất hiện (`json.dumps(v)` là chuỗi con) trong observation hoặc trong `tool_results` của history. Nếu không: tạo observation bị từ chối (executed=False, không gọi SDK) với thông báo hướng dẫn, rồi cho planner chọn lại. Rail `done:false`: chặn lặp lại y hệt. Ghi `events`. | `tests/test_agent.py`: ID bịa bị veto, `env.get_tool_calls()` không có call đó; ID từ history được chấp nhận; lặp `done:false` bị chặn. |
| **E2** | **mới** `training/compare_runs.py`                                                                                | Đọc hai `eval.json` (`per_sample[].score`), ghép theo ID, bootstrap B=10,000 với seed cố định. In Δ trung bình, CI 90%, P(Δ > 0), và số mẫu thắng/thua.                                                                                                                                                                                                                                             | `tests/test_compare_runs.py`: input tự tạo cho Δ đã biết; hai bộ ID lệch nhau thì báo lỗi.                                                      |
| **A3** | `src/lifemate/evaluate_asr.py` → cờ `--entity`                                                                       | **Tỉ lệ mẫu sai token quyết định.** Một mẫu tính là sai nếu có giá trị không fuzzy trong gold call (chuỗi, hoặc số đổi sang chữ bằng L1 ngược) xuất hiện trong `audio_text` mà không xuất hiện trong bản ASR, hoặc động từ hành động bị đổi. Báo kèm WER và CER.                                                                                                  | Test với cặp gold/hyp tự tạo.                                                                                                                            |
| **E1** | `src/lifemate/dev_split.py` (`--holdout-apps`, đã có)                                                               | Fold lớn: hold-out khoảng **10 app chỉ có ở train**. Gợi ý: learning, video_meeting, bike_rental, loyalty, library, podcast_radio, home_energy, package_tracking, household_chores, subscriptions. Mục tiêu khoảng 300 mẫu dev; in số thật. **Cần issue decision** vì thêm dev split.                                                                                                     | Đã có test; thêm test cho danh sách 10 app.                                                                                                             |
| **R0** | —                                                                                                                         | Truy lại và pin đúng cấu hình B0 (job 6939): ASR `runs/asr_ft_6462`, LLM 6619, prompt v1.                                                                                                                                                                                                                                                                                                                     | —                                                                                                                                                           |

#### Chạy (HPC)

1. **Oracle #48** (job 7082): đọc kết quả.
   - Chạy thêm `ORACLE=1` trên **fold lớn**, với một planner đã train trên phần train của fold đó (P0-b bên dưới).
   - Ghi hai trần vào STATE: ASR (dev291 thật so với oracle) và planner (oracle so với 100).
2. **Tất định:** cùng cấu hình (R1 + R2), chạy 100 ID dev hai lần theo hai thứ tự khác nhau. `predictions.jsonl` sau khi sắp theo ID phải **giống từng byte**.
3. **P0-b:** train recipe gốc (6769 + A1) trên phần train của fold lớn, làm mốc cho mọi gate sau.
   ```bash
   SPLIT=../data/app_holdout10/split.json sbatch --chdir=/datastore/$USER/lifemate --export=ALL \
     -J <user>_<issue>_p0b -p normal --qos=mig2-35 --gres=gpu:2g.35gb:1 --cpus-per-task=8 --mem=64G --time=24:00:00 \
     src/hpc/planner_train.sbatch --epochs 2 --lr 2e-4 --rank 32 --noisy-fraction 0.7 \
     --transcripts ../data/crossfit_transcripts.json \
     --rename-prob 0.3 --shuffle-tools --drop-app-prob 0.3 --recovery-prob 0.15 --ckpt-min-tokens 2048
   ```
4. **Pilot teacher (D5):** 200 bản ghi bằng teacher A và teacher B. Đo bản ghi/giờ, tỉ lệ qua bộ lọc, và đọc tay 30 bản ghi.
5. **Ảnh F0** (ngày 3/11): B0 + R1–R4 + R6.
   - Build Docker, chạy offline `--network none` đủ 634 mẫu public, so từng byte với bản chạy native.
   - Nộp public để xác nhận.
   - Đây là **bài nộp bảo đảm**: nếu mọi thứ sau đó thất bại, đây là Docker được nộp.

#### Gate G0 (2/11)

Qua khi đủ tất cả:

- Tất định đạt.
- F0 đạt public ≥ 49.
- Có số oracle trên dev291 và trên fold lớn.
- Pilot teacher có tỉ lệ lọc qua ≥ 60%, và đọc tay ≥ 27/30 bản ghi đúng.

Sau G0, **viết lại bảng ngân sách lỗi** (mục 0) bằng số thật:

- Nếu khoảng cách oracle trên dev291 ≥ 8 điểm: track A ưu tiên ASR.
- Nếu < 4 điểm: chuyển slot ASR sang planner và data.

### 8.4. Phase 1 — 3/11 → 7/11: các track song song

#### Code và data

| ID                         | File / hàm                                                                                                                                                                 | Thay đổi                                                                                                                                                                                                                                                                                                                                                                                                                             | Test / đo                                                                                                                                                                                                                                                                                                                               |
| -------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **R5** (L1 bước 1) | **mới** `src/lifemate/vi_itn.py` (`parse_vi_number(text) -> int \| None`, `resolve_vi_time(text, now: datetime) -> datetime \| None`); `arg_normalizer._value` | Tham số `integer`/`number` nhận chuỗi chữ thì gọi `parse_vi_number`. Mơ hồ thì trả `None` và giữ nguyên giá trị.                                                                                                                                                                                                                                                                                                | `tests/test_vi_itn.py` với các biểu thức tự tạo (trăm/nghìn/triệu, linh/lẻ, mốt/tư/lăm, rưỡi, "k", kém, X nữa, thứ X, tuần sau). **Đo:** `training/check_itn.py` báo tỉ lệ số tiền và giờ trong gold suy ra được từ `audio_text`; mục tiêu ≥ 95%. Sau đó e2e trên fold lớn và dev291. |
| **D1**               | **mới** `training/synth_taxonomy.json`                                                                                                                             | Teacher liệt kê khoảng 150 loại app di động phổ biến ở Việt Nam, theo danh mục cửa hàng ứng dụng, seed cố định. Người duyệt **không mở catalog public**. Lưu prompt, model, seed và ngày vào file. `synth_data.DOMAINS` đọc từ file này.                                                                                                                                                        | Test: đọc được taxonomy; không còn danh sách cũ.                                                                                                                                                                                                                                                                                |
| **D2**               | **mới** `training/reskin.py`                                                                                                                                       | `reskin_record(item, tools, domain, teacher)`:(1) đổi tên app/tool/tham số bằng code (dùng lại `augment.rename_record`);(2) bọc mọi giá trị slot (ID, số, giờ, enum) bằng `⟦…⟧`;(3) teacher viết lại mô tả, câu nói, câu assistant, free-text kết quả sang domain mới, giữ nguyên các `⟦…⟧`;(4) gỡ dấu bọc, kiểm (schema, nguồn x-ref, L1 suy ra được, mọi `⟦…⟧` còn nguyên). | Test với teacher giả: nhãn sau re-skin bằng nhãn gốc qua phép đổi tên; teacher làm mất `⟦…⟧` thì bản ghi bị loại.                                                                                                                                                                                                   |
| **D3**               | `training/generate_synth.py`                                                                                                                                              | Stage `verify`: teacher B nhận yêu cầu + tool và sinh quỹ đạo; giữ bản ghi khi call của B khớp gold của A (`evaluation._matches`, đủ số call). Mỗi bản ghi lưu provenance: model, seed.                                                                                                                                                                                                                          | Test với hai teacher giả, khớp và không khớp.                                                                                                                                                                                                                                                                                      |
| **D4**               | `training/augment.py`                                                                                                                                                     | `uninstall_counterfactual(item, tools, rng)`: mọi call gold thuộc một app → gỡ app đó, target rỗng. `two_candidates_counterfactual`: chỉ áp khi read của gold trả đúng 1 kết quả; thêm một ứng viên gần giống vào kết quả, target thành ask với tham số ID. `empty_read_recovery`: read trả rỗng → list → chọn. Các cờ mới: `--uninstall-prob`, `--ask-cf-prob`, `--empty-read-prob`.  | Test: nhãn đúng quy luật (ask đứng cuối, 1 tham số, tool đã cài); không áp cho mẫu nhiều app.                                                                                                                                                                                                                             |
| **A1**               | **mới** `training/external_asr_data.py`, **mới** `docs/architecture/data-ledger.md`                                                                       | Chuyển Common Voice vi (validated, bản trước 26/10/2026) và FLEURS vi sang WAV 16 kHz mono + text. Chuẩn hóa text theo phong cách `audio_text` của train (đọc vài mẫu train để so). Ledger ghi nguồn, phiên bản, ngày, license, NOTICE, sha256.                                                                                                                                                                   | Test chuyển định dạng với file tự tạo.                                                                                                                                                                                                                                                                                            |
| **A2**               | `training/train_asr.py`                                                                                                                                                   | Thêm cờ:• `--extra-pairs <jsonl>` cùng `--extra-max-share 0.4`;• `--optim adamw8bit` (bitsandbytes, mặc định giữ AdamW);• `--bf16-weights` cho large;• `--save-every-epoch` để chọn checkpoint.                                                                                                                                                                                                                | Test `asr_pairs` có extra; test chia tỉ lệ.                                                                                                                                                                                                                                                                                         |

#### Thí nghiệm

| Track | Thí nghiệm                                                                                                                                    | So với            | Lệnh / ghi chú                                                                                                            |
| ----- | ----------------------------------------------------------------------------------------------------------------------------------------------- | ------------------ | --------------------------------------------------------------------------------------------------------------------------- |
| P     | **P1 bake-off:** Qwen3.5-4B (`--target-format xml`, `LLM_BASE_CONFIG=src/configs/llm-qwen35-4b.json LIFEMATE_FLA=1`) với recipe P0-b | P0-b               | Gate base: Δ ≥ +3, p95 ≤ 12s, tất định. **Stop-loss 5/11**                                                      |
| P     | **P2a:** P0-b + phản ví dụ D4                                                                                                          | P0-b               | Một biến                                                                                                                  |
| P     | **P2b:** P2a + re-skin 2K                                                                                                                 | P2a                | Đường cong: 2K, rồi 5K nếu 2K thắng                                                                                   |
| P     | **P2c:** P2b + synth hai teacher (≤ 8K tổng)                                                                                            | P2b                | **Stop-loss synth 6/11**                                                                                              |
| P     | **P2d:** khối gợi ý L1 (prompt v3, sau issue decision)                                                                                 | bản P2 tốt nhất | Render trên transcript cross-fit                                                                                           |
| A     | **A2:** medium vs large × (thi / thi + corpus ngoài), cùng công thức                                                                 | medium 6462        | Chọn theo entity-WER của A3 trên dev291: giảm ≥ 15% tương đối và WER không tăng. **Stop-loss large 6/11** |
| R     | **R7 Docker:** wheel cu124 hoặc cuda-compat; `TRITON_CACHE_DIR` ghi được; `HF_HUB_OFFLINE=1`; đếm tham số từ safetensors      | F0                 | Chạy đủ 634 mẫu offline, so từng byte                                                                                  |
| R     | **Timing:** e2e trên 1g.18gb, ghi p50/p95/max và tách thời gian ASR/LLM                                                               | —                 | max ≤ 20s                                                                                                                  |

**Lệnh e2e mẫu** cho một ứng viên trên fold lớn:

```bash
ASR_RUN=runs/asr_ft_6462 LLM_RUN=runs/planner_<job> IDS=data/app_holdout10/split.json \
  sbatch --chdir=/datastore/$USER/lifemate --export=ALL -J <user>_<issue>_e2e src/hpc/e2e_dev.sbatch
python training/compare_runs.py --a runs/e2e_<mốc>/eval.json --b runs/e2e_<ứng viên>/eval.json --seed 20261029
```

**Gate G1 (7/11):** giữ những thay đổi qua gate thống kê ở 8.0.6. Nộp public cho tổ hợp tốt nhất **một lần** để xác nhận; không tune theo public.

### 8.5. Phase 2 — 7/11 → 11/11: tích hợp và train bản cuối

| Bước | Việc                           | Chi tiết                                                                                                                                                                                                                                                               |
| ------ | ------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P3     | WiSE-FT, trung bình checkpoint | **mới** `training/merge_scale.py --base <dir> --adapters <a1> [<a2> …] --alpha 0.6,0.8,1.0 --out <dir>`: trung bình adapter rồi nhân α khi merge; xuất `merged/` cho từng α. Chọn trên fold lớn. Test: α = 1 cho kết quả bằng merge thường. |
| P4     | Train planner cuối             | Recipe thắng trên `SPLIT=../data/split_all.json` (1545 ID) + synth. Dùng 2g.35gb ≤ 32GB, `--time` 36–48h. Song song một bản dự phòng (recipe thắng nhưng không có synth).                                                                              |
| A4     | Train ASR cuối                 | Model và công thức thắng ở A2, trên toàn bộ clip train + corpus ngoài.                                                                                                                                                                                         |
| R8     | Tích hợp + checklist          | Config container mới (`configs/container/{asr,llm}.json`: repo, revision, sha256, `prompt_version`, tham số). Đi qua checklist ảnh cuối (8.7).                                                                                                                 |
| —     | **Docker #1**             | Build, chạy offline đủ 634 mẫu, nộp public, **nộp Docker #1 ngày 11/11**.                                                                                                                                                                                  |

**Gate G2:** public ≥ F0 + 10, tức ≥ 59. Mục tiêu ≥ 65.

- Không đạt: nộp lại F0 làm Docker; tìm nguyên nhân bằng các bản ablation đã có.

### 8.6. Phase 3 — 12/11 → 15/11: vòng dữ liệu thứ hai, freeze

1. Phân loại lỗi trên fold lớn và dev291 bằng `analyze_errors.py`.
2. Chẩn đoán public **không dùng nhãn**, chỉ từ đầu ra của mình. So với tỉ lệ nền của train:
   - tỉ lệ mẫu 0 call (train: 7.2% rỗng);
   - tỉ lệ ask (14%);
   - tỉ lệ call bị veto hoặc retry;
   - tỉ lệ `done:false`.
3. Sinh thêm synth **nhắm đúng nhóm lỗi** (D2/D3/D4), train lại một lần.
4. **Freeze code ngày 14/11.**
5. **Docker #2 ngày 15/11** chỉ khi hơn #1 ≥ 1 điểm public và không tụt trên fold lớn. Phải qua đúng checklist như #1, vì **BTC chỉ xét bản cuối**. Nếu không chắc chắn thì không nộp #2.
6. 16/11 để dự phòng.

### 8.7. Checklist ảnh cuối (Docker #1 và #2)

- [ ] Đếm tham số từ safetensors cho mọi model trong image: tổng < 6B, LLM < 5B. Không ship vision tower của Qwen3.5.
- [ ] Ledger license và ngày phát hành cho model, corpus và teacher, có NOTICE CC-BY.
- [ ] Kiểm bằng hash: dữ liệu train không chứa ID, audio hay text của public/private.
- [ ] Provenance của taxonomy synth (D1).
- [ ] `docker run --network none`: đủ 634 mẫu, 0 lỗi; `--partial-rows` bật; một ToolEnv mỗi mẫu.
- [ ] Hai lần chạy cho kết quả giống từng byte.
- [ ] Timing: max ≤ 20s trên 1g.18gb. Số lần `soft_stop` = 0.
- [ ] `lifemate validate` đạt; sha256 của image và weights ghi vào STATE.
- [ ] Clip dài hơn 30s được chia đoạn (test).
- [ ] Đối chiếu với hướng dẫn Docker của BTC, khi có. Bảng giả định nằm ở `container-contract.md`.

### 8.8. Runbook private (20–23/11)

1. **Chỉ chạy image đã freeze.** Không đổi code, config hay weights.
2. Người chạy được chỉ định trước, và luôn có một người kiểm tra lại.
3. **GPU:**
   - JSONL nên sinh trên GPU gần A30 nhất.
   - Đội chỉ có H200 MIG, và bf16 trên H200 có thể khác A30. Đây là **rủi ro đã biết**: nếu BTC chạy lại Docker trên A30 và ra kết quả khác, họ lấy trung bình 5 lần.
   - Giảm rủi ro bằng cách bảo đảm tất định (R1, R2) và dư thời gian.
4. **Kiểm JSONL:**
   - đủ số dòng, đúng ID;
   - `lifemate validate` đạt;
   - không có timeout;
   - sha256 ghi vào issue.
5. Nộp trước 23/11 23:59, chừa ít nhất 24 giờ dự phòng.

### 8.9. Danh sách KHÔNG làm

- Không đọc, copy hay parse `*_environment/`. Không mở nhiều ToolEnv cho một mẫu, kể cả mẫu train (đã dừng RL).
- Không dùng public/private để train, tune hay gán nhãn. Không mở catalog public khi thiết kế taxonomy.
- Không dùng API trả phí, không dùng TTS, không dùng corpus NC (VIVOS, ChunkFormer, VieGem…).
- Không tự tính hash, không lọc call bị từ chối khỏi bài nộp.
- Không đổi prompt, dev split, evaluator hay cấu hình chấm khi chưa có issue decision.
- Không nộp Docker #2 nếu chưa qua đủ checklist.

---

## 9. So sánh baseline hiện tại và Baseline v2

Cột Δ là ước tính và sẽ được thay bằng số đo sau mỗi gate. Không cộng dồn được vì các mục chồng lấn.

| Lớp              | Hiện tại                                                    | Baseline v2                                                                                                  | Δ public (ước tính)                     |
| ----------------- | ------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ | ------------------------------------------- |
| Runtime           | KV cache giữ qua các mẫu; soft stop 5s                     | Reset mỗi mẫu, cờ tất định, giới hạn theo số bước                                                 | ±1, chủ yếu là giảm rủi ro tuân thủ |
| ASR               | Medium, 1254 ID, 3 epoch, không augment; lỗi khi clip > 30s | Medium hoặc large, toàn bộ dữ liệu + corpus tự do, SpecAugment/speed-perturb, entity-WER, chia đoạn  | +1…+5, tùy khoảng cách oracle           |
| Lớp giá trị    | LLM tự tính; chỉ đổi chuỗi chữ số                     | Parser số/giờ trong normalizer (bước 1), khối gợi ý (bước 2)                                        | +2…+5                                      |
| Rails             | Tool đã cài, ask, retry 1 lần                             | + nguồn x-ref, chặn lặp `done:false`                                                                    | +1…+2                                      |
| Dữ liệu planner | 1254 bản ghi + augment A1; synth theo domain trùng public   | + phản ví dụ, re-skin giữ cấu trúc, app từ taxonomy trung lập lọc bằng hai teacher, toàn bộ 1545 | +5…+12                                     |
| Base planner      | Qwen3-4B-Instruct-2507                                        | Như cũ, hoặc Qwen3.5-4B nếu qua gate                                                                     | −2…+4                                     |
| Chọn checkpoint  | Chỉ checkpoint cuối                                         | WiSE-FT, trung bình checkpoint                                                                              | 0…+2                                       |
| Đo lường       | dev291, so không ghép cặp                                  | Fold lớn ~300 mẫu, bootstrap ghép cặp, oracle, public chỉ để xác nhận                               | Gián tiếp: ít quyết định sai hơn     |
| **Tổng**   | **49.22**                                               | **62–75**, mục tiêu kéo 90                                                                         |                                             |

---

## 10. Đánh giá các GitHub issue

| Issue | Nội dung                 | Đề xuất                          | Lý do                                                                         |
| ----- | ------------------------- | ----------------------------------- | ------------------------------------------------------------------------------ |
| #1    | Quy trình nhóm          | **Giữ**                      | Luật làm việc                                                               |
| #2    | Chọn LLM 6768/6769       | **Đóng**                    | Đã chốt 6769 trong STATE; public cho thấy dev291 không dự đoán được |
| #3    | Phân tích lỗi dev30    | **Đóng, thay thế**         | dev30 quá nhỏ; thay bằng phân loại lỗi trên fold lớn ở Phase 3        |
| #4    | Train cuối + build image | **Giữ, đổi phạm vi**      | Thành P4/A4/R8 ở Phase 2, chạy với recipe thắng thay vì 6769             |
| #5    | Biên thời gian 30s      | **Giữ**                      | Gộp vào R3 và đo timing; mục tiêu max ≤ 20s                             |
| #9    | H0/H1 augmentation        | **Đóng sau khi có A1/H3**  | Gate đã đạt (+4.12); kết quả đi vào recipe gốc P0-b                   |
| #13   | P1/P2, synth Qwen3-8B     | **Đổi phạm vi**            | Dừng synth theo `DOMAINS` cũ (vùng xám); chuyển sang D1–D3             |
| #24   | N-best                    | **Đóng**                    | 3/600 clip có khác biệt                                                     |
| #25   | RL nhiều env             | **Đóng, dừng**             | 63.84 so với 63.52, và có rủi ro luật                                     |
| #28   | Qwen3-ASR                 | **Đóng**                    | 0.6B có WER 32.9%; 1.7B tổng 6.06B, vượt giới hạn                        |
| #33   | Qwen3.5-4B                | **Giữ, có điều kiện**    | Là ứng viên ở bake-off P1. Phải train trên fold lớn; stop-loss 5/11     |
| #45   | Thước đo chọn model   | **Giữ, mở rộng**           | Thêm fold lớn, bootstrap ghép cặp, oracle                                  |
| #48   | Trần ASR (oracle)        | **Giữ, ưu tiên cao nhất** | Quyết định chia slot giữa ASR và planner                                  |

**Issue mới cần mở:**

| Loại    | Issue                                                    |
| -------- | -------------------------------------------------------- |
| decision | Fold lớn (E1)                                           |
| decision | Prompt v3 với khối gợi ý L1                          |
| decision | Taxonomy synth thay `DOMAINS`                          |
| decision | Corpus ASR ngoài và ledger                             |
| task     | R1–R8, E2, A1–A4, D1–D5, P1–P4: mỗi cụm một issue |

---

## 11. Tài liệu tham khảo

Ngày phát hành đều trước 26/10/2026. Kiểm lại license trên model card trước khi dùng.

**ASR**

- PhoWhisper (06/2024): https://arxiv.org/abs/2406.02555
- SpecAugment: https://arxiv.org/abs/1904.08779
- Prompt-biasing Whisper (02/2025): https://arxiv.org/abs/2502.11572
- HyPoradise (GER, 2023): https://arxiv.org/abs/2309.15701
- VoiceAgentBench (cascade và speech-LLM): https://alphaxiv.org/benchmarks/krutrim-ai/voiceagentbench
- Qwen3-ASR (01/2026): https://arxiv.org/abs/2601.21337
- gipformer (đã loại): https://huggingface.co/g-group-ai-lab/gipformer-65M-rnnt

**Planner và dữ liệu tool**

- Hammer (10/2024): https://arxiv.org/abs/2410.04587
- ToolACE (ICLR 2025): https://arxiv.org/abs/2409.00920
- APIGen-MT (04/2025): https://arxiv.org/abs/2504.03601
- ToolRL (04/2025): https://arxiv.org/abs/2504.13958
- SFT Memorizes, RL Generalizes (ICML 2025): https://arxiv.org/abs/2501.17161
- WiSE-FT: https://arxiv.org/abs/2109.01903
- LiNeS (ICLR 2025): https://arxiv.org/abs/2410.17146
- STaR: https://arxiv.org/abs/2203.14465
- LoRA: https://arxiv.org/abs/2106.09685

**Model**

- Qwen3-4B-Instruct-2507: https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507
- Qwen3.5-4B: https://huggingface.co/Qwen/Qwen3.5-4B
- Qwen3-14B-AWQ: https://huggingface.co/Qwen/Qwen3-14B-AWQ
- Qwen3-8B: https://huggingface.co/Qwen/Qwen3-8B

**Hạ tầng**

- vLLM quantization: https://docs.vllm.ai/en/latest/features/quantization/
- PyTorch reproducibility: https://pytorch.org/docs/stable/notes/randomness.html

**Nội bộ**

- [STATE.md](../STATE.md)
- [2810_training-architecture.md](v1_2810_training-architecture.md)
- [report P30](../handoff/reports/P30.md)
- [container-contract.md](../container-contract.md)

---

## 12. Giới hạn của tài liệu

- **Các con số Δ và dải 62–75 là ước tính.** Bảng ngân sách lỗi phải viết lại sau khi có #48 và oracle trên fold lớn.
- **Kết quả A1, Q1, P2 chưa có** khi viết tài liệu này.
- **Thời lượng train và VRAM là ước tính**, phải đo lại ở pilot.
- **Có hai chỗ chưa xác minh:**
  - Số giờ của Common Voice vi và FLEURS vi phải kiểm lại khi tải về.
  - Bản AWQ của Qwen3-30B-A3B-Instruct-2507 có nhiều nguồn cộng đồng. Chỉ dùng bản có provenance rõ, nếu không thì dùng Qwen3-14B-AWQ chính thức.
- **Không có GPU Ampere** để đo timing hay tất định như trên A30. Lát 1g.18gb chỉ là proxy.
- **Hướng dẫn Docker của BTC chưa có.** Mục 8.7 phải đối chiếu lại khi BTC công bố.
