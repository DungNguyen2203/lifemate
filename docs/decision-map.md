# Bản đồ quyết định kỹ thuật LifeMate

> Issue: #114. Cập nhật: 29/10/2026. Người duyệt: operator (`duytran2525`).
> Trạng thái: **tầng A (A1, A2), khung B (L0, L1), nối A → B, tầng meta, L2 cho trục 6, 7, 11, 12 và L0.1, L0.2, L0.5: đã duyệt.** **L3/L4 cùng phạm vi, và L2/L3/L4 cho các trục còn lại (1, 2, 3, 4a, 4b, 5, 8, 9) và L0.3, L0.4: đã duyệt 02/11** (#134; phiên duyệt theo ủy quyền của người dùng, sau lượt kiểm cuối ở mục 8). Chưa làm: chọn L0 (cần thí nghiệm). **Hoàn thiện 02/11 tối:** kiểm chéo 205 phương pháp việc G, sửa 11 dòng ⚠, A2 nhóm âm thanh (mục 4F, 8, 9).

## 0. Đọc nhanh

**Rủi ro lớn nhất của đội là đi sai hướng mà không biết.** Bản đồ này liệt kê những gì đặc tả và dữ liệu nói (tầng A), và những quyết định kỹ thuật phải chọn (B), rồi nối hai phần với nhau.

Ngày 29/10: điểm public của đội 49.22 (hạng 99/228; nay điểm được xếp hạng cao nhất là 63.09, xem dòng dưới), top 97.63, khoảng 23 đội ≥ 90. Bài nộp public không có call bị từ chối, nên điểm thấp không do lỗi chạy mà do chất lượng từng mẫu.

**Cập nhật 02/11 (portal):** leaderboard **chỉ xếp hạng theo điểm SLM** (S10). Đội đang **hạng 16, SLM 60.94**: đó là bài nộp duy nhất gắn loại SLM. Bài tốt nhất **63.21** (final v5 B) bị gắn "APIs/Others" nên không được xếp hạng. Hạng 1 SLM là 96.51; 3 đội trên 90.

**Cập nhật 03/11 10:15 (bài nộp):** điểm SLM cao nhất là **63.81** (soup 5 seed B, 03/11 10:14) = bản nộp chính. Bảng 19 bài nộp và việc nhóm đã làm theo từng họ: mục 8d.

**Cập nhật 03/11 (hoàn thiện bản đồ):** L3 có 1192 dòng, mỗi dòng đã mở bản gốc; L4 đủ 316 dòng + 12 dòng họ mới, mọi nhận định gắn nhãn căn cứ / suy luận; thêm 4 họ (1.15, 2.11, 6.17, L0.2-h); A1 phủ hết 181 câu đặc tả (83 mục). Số L3 là sự thật về bài gốc, còn áp cho LifeMate là giả thuyết cần thử (mục 1). Việc người dùng cần quyết: D1b (mục 9).

**Sự thật có thể sửa vào pipeline ngay** (đều đã đo trên ToolEnv train, xem A2):
| Sự thật | Hệ quả |
|---|---|
| Thêm khóa ngoài schema vào write làm đổi hash ở 44% trường hợp; `validate` không chặn | Decode ràng buộc theo schema, cấm khóa lạ |
| Định dạng giờ nằm trong hash (bỏ phần giây là đổi hash 100%); gold chỉ dùng `YYYY-MM-DDTHH:MM:SS+HH:MM` hoặc `YYYY-MM-DD` | Chuẩn hóa giờ đúng từng ký tự |
| Lặp write làm đổi hash ở 32/84 tool (loại tạo mới); đảo hai write cùng tool đổi hash 34% | Khử trùng write theo loại tool; giữ thứ tự write cùng tool |
| `validate` không chặn ID `x-ref` không tồn tại | Tự kiểm ID có trong kết quả read hoặc lịch sử |
| 36% mẫu có `ask` đã write trước khi hỏi; `ask` luôn 1 tham số, luôn là call cuối | Quyết định hỏi nằm trong vòng lặp, không chỉ ở cổng đầu |
| Tổng audio mỗi mẫu (cả lịch sử) tới 69 giây (train), 83 giây (public) | Rủi ro timeout khi ASR toàn bộ lịch sử |
| Dev291 chấm lại theo đặc tả: mất điểm lớn nhất là "có call khớp nhưng hash sai" (21% mẫu) | Ưu tiên độ đúng của write |
| Proxy dev291 (57.86) cao hơn điểm thật (49.22): dev chỉ chứa tool đã thấy, còn 65% mẫu public có app lạ | Dev giữ lại theo app: đã có từ 30/10: fold lớn `app_holdout10` giữ riêng 10 app (#45, #64); từ 01/11 chọn model bằng e2e 453 mẫu (#208), dev291 cũ chỉ để tham khảo |
| ASR 7244 làm mất 7,5 điểm proxy dev291 (oracle 72,3 → 64,8); lỗi dồn vào nội dung tự do (38%) và tên riêng (20%), số và tên người gần như không lỗi (A2 mục 4F) | Ưu tiên biasing/neo cho trường fuzzy và tên riêng hơn là ITN số |
| A1-R7: dừng mềm theo thời gian còn lại (P30) làm kết quả phụ thuộc đồng hồ thật; A1-R12: temperature fallback của ASR họ Whisper không tất định | Kiểm hai chỗ này trong code |

## 1. Khung và quy ước (đã chốt)

- **Tầng A** = sự thật. **A1**: rút từ đặc tả chính thức (tập hữu hạn). **A2**: đo từ dữ liệu train và generator (tập mở). A tự nó chỉ ghi sự thật và quyết định bị ảnh hưởng.
- **B** = quyết định kỹ thuật. **L0** cách đặt bài toán; **L1** trục; **L2** họ phương pháp; **L3** phương pháp cụ thể có bằng chứng; **L4** biến số (chỉ ghi biến → ảnh hưởng → trade-off); **L5** chi tiết triển khai (không liệt kê).
- **Nối A → B**: mỗi đòn bẩy A trỏ tới các trục/phương pháp B tận dụng được nó ("tận dụng" nằm ở chỗ nối).
- **Nhãn sự thật / giả thuyết (thêm 02/11).** *Sự thật kiểm chứng được:* A1 (câu trích đối chiếu nguyên văn với đặc tả), A2 (chạy lại script ra cùng số), cột "Số đo" của L3 (mở bản gốc, câu trích nguyên văn). *Giả thuyết cần thử trên LifeMate:* khung L0, L1, L2; cột "Luật BTC", "Mã A" và mọi suy luận "dùng cho LifeMate" ở L3; cột ảnh hưởng / trade-off của L4. Số của L3 là sự thật **về bài gốc**, không phải dự đoán cho LifeMate: chúng là cơ sở để chọn phương án thử nghiệm.
- **Tầng meta**: validation, đóng gói Docker, tái lập.
- **Tiêu chí giữ một mục**: phải chạm ít nhất một số hạng điểm (hash, số call khớp, số call thừa, số call gold, mẫu bị 0 vì quá giờ/lỗi, tie-break) và qua luật BTC; mục chỉ nêu điều hiển nhiên, không làm đổi quyết định nào là rác. Ràng buộc của đội (thời gian, HPC) không dùng để lọc.
- **Luật mập mờ**: mang tính lựa chọn thì test nhanh; mang tính tận dụng thì "luật không cấm trực tiếp tức là được"; mệnh đề chính đã cấm thì là cấm trực tiếp.
- **Quy trình cho mỗi phần**: (1) đề xuất + tự kiểm đúng/đủ/dư/cơ sở → (2) agent khác làm mù → (3) gộp, ghi lại quá trình → (4) kiểm chéo bản gộp. Nguồn agent: agy (Gemini 3.8 Flash), Muse, Gemini 4 (Task, Deep Research), Sonnet 5.5 (low/medium/high/extra).

## 2. Cập nhật bản đồ
- Ai có số đo hoặc phát hiện mới thì sửa dòng tương ứng trong PR của issue mình, ghi nguồn (job, script, file).
- A2.3 (lỗi của hệ thống) phải đo lại sau mỗi phiên bản hệ thống.
- Phần L2/L3/L4 làm ở issue riêng, theo đúng quy trình 4 bước ở trên.

---

> Hồ sơ quy trình (bản gộp từng bước, log review, kết quả của agent, script đo) nằm ngoài repo, liệt kê ở issue #114.

## 3. A1: sự thật từ đặc tả (83 mục: 69 + 8 bổ sung 02/11 + S10 thêm 02/11 ở nhóm S + 5 thêm 03/11; 12 mục sửa 03/11)

> **Chốt (29/10/2026).** Dựa trên bản A1 đầu của phiên điều phối cộng 9 lần rà độc lập (3 bản agy, Muse, Gemini 4 Argon, Sonnet 5.5 low/medium/high/extra). Sonnet max không ra được kết quả (hết quota trước khi in xong), nên chốt theo 9 nguồn. **Còn mở:** ước lượng còn sót khoảng 5 chủ đề; phần gộp chỉ do phiên điều phối tự review, chưa có agent độc lập soát lại. Chủ đề mới phát hiện về sau sẽ bổ sung qua PR.
> Bản gộp chi tiết, chấm từng nguồn và mâu thuẫn giữa các nguồn: `A1-consolidated.md` (mã G trong đó chỉ dùng để truy ngược).

### Quy ước (người dùng duyệt 29/10)

- Mã có tiền tố theo nhóm: **M** metric · **E** môi trường, catalog, ngữ cảnh · **D** dữ liệu · **R** luật tài nguyên và tất định · **S** nộp bài. Mục của bản A1 đầu giữ mã cũ; mục mới đánh số tiếp. Nhóm N cũ được chia về đúng nhóm, mã cũ ghi ở cột "Gộp từ".
- Loại ghi bằng chữ đầy đủ:
  - **đòn bẩy**: tận dụng để tăng điểm.
  - **bẫy**: làm sai thì mất điểm.
  - **mập mờ-lựa chọn**: đặc tả có hai cách hiểu → test nhanh.
  - **mập mờ-tận dụng**: luật không cấm trực tiếp → mặc định được dùng.
  - **cấm trực tiếp**: mệnh đề chính của luật cấm.
- Lọc rác (tiêu chí đã chốt): mục chỉ nêu điều hiển nhiên, không làm đổi quyết định nào là rác; mỗi mục phải trỏ tới ít nhất một quyết định hoặc một phép thử. Chi tiết triển khai (L5) không liệt kê. Gộp các mục có cùng câu cơ sở và làm đổi cùng một quyết định.
- Cột "Nguồn" = số trên 9 nguồn rà độc lập nêu mục đó có suy luận (bản đầu của phiên điều phối không tính).

### M: metric (20)

| Mã | Mục | Loại | Trích đặc tả | Nguồn | Gộp từ |
|---|---|---|---|---|---|
| M1 | Hash là cổng: sai là 0. Một write thừa "vô hại", hoặc dừng sau khi mới xong một phần, cũng làm đổi hash. Write phải chính xác hơn read | bẫy | "otherwise the sample scores 0"; "leaves every app in the state the user asked for" | 9 | G02, G87 |
| M2 | Call bị từ chối vẫn tính vào U. `validate` có ghi log không? Nếu không ghi thì kiểm trước mỗi call được miễn phí. Phép thử: so `get_tool_calls()` trước và sau `validate` trên env train | mập mờ-lựa chọn | "including calls rejected with a schema error"; "(nothing is executed)" | 9 | G13, G14 |
| M3 | Ghép cặp không xét thứ tự; thứ tự chỉ cần đúng cho replay. Phép thử: hoán vị hai write độc lập của gold rồi replay, xem hash có đổi không | đòn bẩy | "order is not considered"; "replay the submitted tool_calls in order" | 8 | G10, G11 |
| M4 | Trường fuzzy không vào hash, nên dồn độ chính xác vào tham số non-fuzzy | đòn bẩy | "Free-text (fuzzy) fields do not affect the hash." | 9 | G03 |
| M5 | Gold có chứa read không, read nào; read có tác dụng phụ làm đổi hash không. Phép thử: thống kê `kind` của call gold train; so hash trước và sau một read trên env train | mập mờ-lựa chọn | "the agent first reads the device list" | 7 | G26, cũ M5 |
| M6 | Đặt cược ngoài phạm vi: gold rỗng thì chỉ `[]` được 1, gold có thì `[]` được 0. Sai cả hai chiều đều mất trắng, nên ngưỡng theo kỳ vọng điểm. Vẫn tạo env và nộp hash. Quyết định trước mọi call | bẫy | "scores 1 only when the submitted list is also empty" | 9 | G17, G18, G19 |
| M7 | Điểm cuối là trung bình đều: mẫu dễ (ngoài phạm vi, hỏi thiếu) nặng ngang mẫu nhiều bước, nên ưu tiên cải thiện theo số mẫu bị sai, không theo độ khó | đòn bẩy | "Final score = (100/N) * sum_{i=1..N} Score_i" | 2 (4 nguồn loại) | G89, cũ M7 |
| M8 | `params` của `ask_missing_info`: thứ tự, tập (chỉ required? có ID tra được không?). Phép thử trên gold train | mập mờ-lựa chọn | `"params": ["playlist_id", "track_id"]` | 6 | G23 |
| M9 | Tie-break: F1 bỏ qua hash, rồi thời gian. Mẫu hỏng hash vẫn nên giữ các call đúng | đòn bẩy | "re-score their tool_calls with the F1 formula, ignoring the state_hash check" | 7 | G75 |
| M10 | Cách sinh trường fuzzy: ngưỡng > 0.6 (**sửa 02/11:** gold 1 token thì phải khớp hết; gold 2 token mà đoán đúng 1 token vẫn qua (F1 ≈ 0,667), còn đoán 2 token sai 1 thì trượt (0,5): span ngắn mà chắc đúng an toàn hơn span dài lẫn sai); NFC không bỏ dấu, nên ASR phải giữ dấu thanh; nên chép nguyên span từ transcript | đòn bẩy | "token-F1 > 0.6 (after lowercasing and Unicode NFC)" | 5 | G04, G06, G07 |
| M11 | Cách tách token và xử lý dấu câu, số của scorer chưa nêu. Phép thử: tính F1 gold với span `audio_text` theo 2–3 cách tách | mập mờ-lựa chọn | như M10 | 5 | G05 |
| M12 | Call trùng chỉ khớp một lần; bản thừa thành U. Khử trùng, cache kết quả read **[Sửa 03/11: xem "Bổ sung 03/11"]** | bẫy | "Each call can match at most one call" | 4 | G12 |
| M13 | Thêm một call có xác suất khớp p chỉ lợi khi p > F1/2 (khoảng 0.4 khi F1 khoảng 0.8). Áp cho call không đổi hash | đòn bẩy | "P = M/(M+U), R = M/\|G\|" | 2 | G27 |
| M14 | Hash đúng mà M = 0 vẫn 0 điểm. Khi nhiều tool cho cùng hiệu ứng, phải dùng đúng tool gold dùng | bẫy | "Score = 0 if hash_sys != hash_gold or M = 0" | 2 | G28 |
| M15 | Sau call lỗi: call lỗi đã là U dù có gọi lại hay không; bản gọi lại chỉ thêm U nếu không khớp, khớp thì thêm M (**sửa 02/11**), và có thể cứu hash. Nên gọi lại khi xác suất cứu được hash đủ cao. Các nguồn mâu thuẫn ở đây; tính toán thì ủng hộ gọi lại | đòn bẩy | "A call fails with "ok": false and an error message" | 4 (2 ủng hộ, 2 phản đối) | G16 |
| M16 | Chính sách hỏi thiếu: làm xong phần đủ thông tin rồi mới hỏi; thông tin tra được (ngữ cảnh, history, read) thì không tính là thiếu. Phép thử: loại call đứng trước `ask` trong gold train | mập mờ-lựa chọn | "This may happen after other tool calls have already been executed." | 8 | G22, G24, cũ N1 |
| M17 | Ngoài phạm vi tính theo app hay theo tool; yêu cầu nhiều ý có một vế ngoài phạm vi. Phép thử trên mẫu gold rỗng của train | mập mờ-lựa chọn | "if none of the available apps can handle the request" | 5 | G20 |
| M18 | Tham số tùy chọn suy ngầm (`mode: "cool"`); đối số thừa có làm mất khớp không. Phép thử: tần suất tham số tùy chọn trong gold so với lời nói | mập mờ-lựa chọn | `"mode": "cool", "temperature": 26` | 6 | G25 |
| M20 | Chỉ chấm hành động: bỏ sinh lời đáp; token sinh ngoài tool call (kể cả chuỗi suy luận dài) chỉ tốn thời gian, nên chỉ dùng khi đáng | đòn bẩy | "The agent is judged on what it does, not what it says." | 8 | G01 |
| M19 | Mọi đối số không gắn `x-match` (kể cả chuỗi tự do như `color`) phải giống hệt. Chuẩn hóa tất định: số, tiền, thời gian neo theo `current_time` của mẫu (không dùng đồng hồ máy); chép nguyên văn chuỗi từ ngữ cảnh và kết quả read | bẫy | "every non-fuzzy argument is identical" | 7 | G08, G09, G35, G37 |

### E: môi trường, catalog, ngữ cảnh (17)

| Mã | Mục | Loại | Trích đặc tả | Nguồn | Gộp từ |
|---|---|---|---|---|---|
| E1 | Kết quả tool dùng được ở bước sau: cho phép vòng lặp kín. Đây là cơ sở của lựa chọn L0 (sinh từng bước hay cả chuỗi). Mỗi vòng LLM ăn vào ngân sách 30 giây | đòn bẩy | "returns the result, which the agent can use in its next step" | 5 | cũ E1 |
| E2 | Một ToolEnv mỗi mẫu lúc inference: không tạo env thứ hai, không deepcopy để thử. Lập kế hoạch hoặc mô phỏng trong model thì được **[Sửa 03/11: xem "Bổ sung 03/11"]** | cấm trực tiếp | "Each sample runs in its own ToolEnv, which must be created only once." | 9 | cũ E2 |
| E3 | Chỉ gọi tool của `installed_apps` **cộng `sys.ask_missing_info`** (sửa 02/11): lọc tool ở prompt và khi decode | đòn bẩy | "the tools a sample may call are those of its context.installed_apps" | 9 | G61 |
| E4 | History đã được áp vào state, không làm lại. Lượt cuối có thể là câu trả lời cho lần hỏi thiếu trước đó | bẫy | "with the actions of history already applied" | 7 | G43, G52b |
| E5 | Mỗi split có `zaic_tools` riêng: import từ thư mục được mount, không dựa vào hành vi riêng của bản public | bẫy | "Each split comes with its own version of zaic_tools." | 9 | G59 |
| E6 | Mọi call trên env phải có trong bài nộp: không lọc call lỗi hay call thăm dò **[Sửa 03/11: xem "Bổ sung 03/11"]** | cấm trực tiếp | "every call made on it must appear in the submission" | 9 | (mới; bản gộp G bỏ sót) |
| E7 | `x-ref`: ID chỉ có qua read hoặc history, không đoán **[Sửa 03/11: xem "Bổ sung 03/11"]** | bẫy | "x-ref (must be a valid ID in the app data)" | 9 | G29, cũ N7 |
| E8 | Tận dụng `x-ref` và mô tả tham số: tự chèn read cần thiết (dựng đồ thị read → write từ catalog) và ràng buộc ID vào tập vừa đọc khi decode. Tổng quát được sang tool lạ | đòn bẩy | "ID thiết bị, lấy từ smart_home.get_status" | 4 | G30, G31 |
| E9 | `x-one-of`: gold chọn nhóm nào, có điền cả hai không. Phép thử trên gold train | mập mờ-lựa chọn | "x-one-of (at least one of the listed groups is required" | 6 | G32 |
| E10 | Thực thể theo quan hệ hoặc thuộc tính ("mẹ", "hết đèn tầng một"): lọc tập bằng code trên kết quả read, mỗi thiết bị một call | đòn bẩy | "Tắt hết đèn tầng một"; "Chuyển cho mẹ 500 nghìn" | 5 | G33 |
| E11 | Thiết bị đã ở trạng thái đích: gold có gọi nữa không. Phép thử qua `tool_results` của gold train (không đọc state.json) | mập mờ-lựa chọn | `"state": {"power": "off", "brightness": 40}` | 1 | G34 |
| E12 | Ngữ cảnh là nguồn điền tham số (`from` = vị trí hiện tại, `to` = nhà). Đặc tả viết tên khóa không nhất quán (`home` / `home_address`), nên không hard-code tên khóa | đòn bẩy | "User context: current time, timezone, location and a user profile" | 6 | G36, cũ N3 |
| E13 | History ở test có thể chỉ có audio, phải chạy ASR mọi lượt (tốn thời gian). Phép thử: xem trường `history` của public | mập mờ-lựa chọn | "every earlier user turn in history" | 7 | G42 |
| E14 | `final_state` chỉ chứa các app bị đổi, không dùng để tính hash | bẫy | "the full data of every app the gold calls changed" | 1 | G46 |
| E15 | Đọc mã nguồn `zaic_tools` khi phát triển là hợp lệ (không thuộc `*_environment/`) | đòn bẩy | "The organisers provide the zaic_tools Python library" | 2 | G57 |
| E16 | Decode có ràng buộc theo JSON Schema của tool đã lọc **[Sửa 03/11: xem "Bổ sung 03/11"]** | đòn bẩy | "each exposing a set of tools described by a JSON schema" | 4 | G62 |
| E17 | Nếu `validate` kiểm cả `x-ref` thì dùng nó để dò ID mà không tốn call | mập mờ-tận dụng | "Check arguments against the tool schema (nothing is executed)" | 1 | G15 |

### D: dữ liệu (8)

| Mã | Mục | Loại | Trích đặc tả | Nguồn | Gộp từ |
|---|---|---|---|---|---|
| D1 | Train có `audio_text` cho mọi lượt, cùng `tool_calls` và `tool_results`. Dùng để fine-tune ASR, huấn luyện planner theo bước với observation thật, huấn luyện trên đầu ra ASR nhiễu; dev lấy từ train | đòn bẩy | "Train samples also include audio_text … and the label" | 9 | G45 |
| D1b | Tạo nhiều ToolEnv trên train (replay gold lấy hash, RL dùng env làm thưởng) **[Đề xuất 03/11 chưa áp: xem "Bổ sung 03/11"]** | mập mờ-tận dụng | "Create exactly one ToolEnv per sample inside infer()." | 4 | G55 |
| D3 | Description viết "giọng tổng hợp và giọng thật", Data viết "khoảng 100% giọng thật": quyết định có augment bằng TTS không. Phép thử: nghe và thống kê âm học | mập mờ-lựa chọn | "synthetic and real voices"; "about 100% recorded by real speakers" | 6 | G39 |
| D4 | Năng lực phải tổng quát; catalog đổi theo split. Thiết kế dựa trên schema, kiểm định bằng cách giữ lại cả app | đòn bẩy | "the capability you build is general"; "The catalog covers the whole split" | 6 | G60, cũ D2 |
| D5 | Tiếng Việt chen từ tiếng Anh: chọn ASR, hotword từ catalog | bẫy | "possibly mixed with common English words" | 9 | G38, cũ N4 |
| D6 | Giọng ba miền, **nhiều tuổi và giới, nhiều kênh thu** (loa, xe, tai nghe, đồng hồ; sửa 02/11): cân bằng hoặc augment dữ liệu ASR; đo WER theo nhóm **[Sửa 03/11: xem "Bổ sung 03/11"]** | bẫy | "regions (North, Central, South)" | 4 | G40, cũ N5 |
| D7 | Cùng câu nói, đổi `installed_apps` là đổi đáp án (làm / hỏi / `[]`): augment bằng cách gỡ app khỏi mẫu train | đòn bẩy | "if none of the available apps can handle the request" | 4 | G21 |
| D8 | Lọc dữ liệu synthetic bằng replay qua ToolEnv train (chỉ giữ mẫu hợp lệ). Phụ thuộc D1b | đòn bẩy | "The environment checks each call against the tool schema, executes it" | 3 | G48 |

### R: luật tài nguyên và tất định (16)

| Mã | Mục | Loại | Trích đặc tả | Nguồn | Gộp từ |
|---|---|---|---|---|---|
| R1 | Teacher sinh synthetic có thể là API đóng; mốc ngày phát hành chỉ áp cho model dùng trong giải pháp, không áp cho model sinh dữ liệu. Phải đọc ToS | mập mờ-tận dụng | "Synthetic data may be generated with other services or models (LLM, TTS, …) during development" | 9 | G47 |
| R2 | Dùng catalog và thống kê không nhãn của public (vd sinh dữ liệu cho 34 tool lạ): luật chỉ cấm gán nhãn | mập mờ-tận dụng | "Labelling public_test … to train or tune a solution is not allowed" | 4 | G49 |
| R3 | Gán nhãn test, kể cả pseudo-label bằng model của đội và dò nhãn từng mẫu qua leaderboard | cấm trực tiếp | như R2 | 6 | G50, G51 |
| R4 | Context 16K là giới hạn cấu hình hay số token thực dùng. Đặt `max_model_len=16384` thì thỏa cả hai cách hiểu | mập mờ-lựa chọn | "a context length of at most 16K (16,384) tokens" | 9 | G65 |
| R5 | Cách đếm tham số: MoE, adapter, embedding. Lượng tử hóa không làm giảm số tham số. Phép thử: đếm cả hai cách **[Sửa 03/11: xem "Bổ sung 03/11"]** | mập mờ-lựa chọn | "fewer than 6B parameters in total" | 9 | G63, G66 |
| R6a | 30 giây có tính thời gian nạp model không. Phép thử: nạp model + mẫu đầu có dưới 30 giây không | mập mờ-lựa chọn | "each sample must be processed within 30 seconds" | 4 | G67 |
| R6b | Chạy song song nhiều mẫu, mỗi mẫu một ToolEnv | mập mờ-tận dụng | "The template below runs the agent on every sample" | 2 | G68 |
| R7 | Chạy lại khác kết quả thì BTC lấy trung bình 5 lần. Các nguồn gây lệch: batch phụ thuộc mẫu, khác phần cứng (MIG vs A30), **rẽ nhánh theo đồng hồ thật** (dừng mềm theo thời gian còn lại) **[Sửa 03/11: xem "Bổ sung 03/11"]** | bẫy | "If a re-run differs from the submitted results … 5 times" | 5 | G72, G73, G74 |
| R8 | "open-source" nghĩa chặt (OSI) hay open-weights | mập mờ-lựa chọn | "open-source models" | 2 | G84 |
| R9 | Quá giờ hoặc lỗi là 0: watchdog, try/except, vẫn ghi dòng và giữ các call đã chạy | bẫy | "samples that time out or fail to execute score 0" | 9 | G67 |
| R10 | Ngày phát hành trước 26/10/2026 và license phù hợp là điều kiện bắt buộc, áp cả cho checkpoint fine-tune và bản lượng tử hóa của bên thứ ba | bẫy | "released before 26 October 2026, provided their licences allow it" | 9 | G83 |
| R11 | Beam search, constrained decoding, N-best + rescoring tất định đều được | mập mờ-tận dụng | "such as greedy decoding or temperature = 0" | 5 | G71 |
| R12 | Self-consistency bằng sampling không seed và **temperature fallback của ASR họ Whisper**: không tất định, cấm. **Sửa 02/11:** sampling **có seed** chuyển sang mập mờ-lựa chọn (đặc tả chỉ nêu ví dụ "such as greedy decoding or temperature = 0"); mặc định an toàn vẫn là không sampling khi nộp, hỏi BTC (S7) | cấm trực tiếp | "use deterministic decoding for ASR and LLM" | 5 | G71, G71b |
| R13 | Thành phần viết bằng luật không có tham số, nên đưa phần chuẩn hóa sang luật để dành ngân sách cho ASR và LLM | đòn bẩy | "(ASR, LLM and any other components)" | 1 | G64 |
| R14 | Inference offline: trọng số và tokenizer nằm trong image; dịch vụ sinh dữ liệu không được dùng lúc inference | cấm trực tiếp | "must run fully offline, with no external APIs or services at inference" | 9 | (mới; bản gộp G bỏ sót) |
| R15 | Template chỉ là chú thích gợi ý cascade ASR → LLM, không bắt buộc. Speech-LLM đầu-cuối vẫn hợp lệ trong ngân sách tham số: **L0 vẫn mở** | mập mờ-tận dụng | "# Your pipeline: ASR (…) -> LLM -> env.call" | 2 (aL hiểu ngược) | G85, G94 |

### S: nộp bài (9, gồm S10 thêm 02/11)

| Mã | Mục | Loại | Trích đặc tả | Nguồn | Gộp từ |
|---|---|---|---|---|---|
| S1 | `/data` là chính thư mục split hay thư mục chứa split; `result/` nằm ở đâu. Phép thử: chạy container với cả hai layout | mập mờ-lựa chọn | "mount the private test folder … at /data"; "result/submission.jsonl" | 9 | G76 |
| S2 | README và "separate guidelines" cho Docker chưa có trong đặc tả | mập mờ-lựa chọn | "Other notes are described in README.md"; "following the organisers' separate guidelines" | 4 | G77 |
| S3 | `sample_submission` chỉ có ở public: script private không được phụ thuộc vào file này | bẫy | "sample_submission.jsonl # public_test only" | 4 | G78 |
| S4 | Docker gồm code huấn luyện + dữ liệu, có review mã: huấn luyện tái lập được, ghi nguồn dữ liệu, không bảng tra theo id | bẫy | "including training code, inference code, and data"; "review source code" | 9 | G79, cũ N6 |
| S5 | Tối đa 2 lần nộp Docker, chỉ chấm bản cuối: chỉ nộp lần 2 khi chắc chắn tốt hơn | bẫy | "Each team is allowed up to 2 submissions." | 9 | G80 |
| S6 | Vòng private: số lần nộp, "chronological order" nghĩa là gì **[Sửa 03/11: xem "Bổ sung 03/11"]** | mập mờ-lựa chọn | "displayed in chronological order" | 2 | G81 |
| S7 | Email BTC là kênh giải các mập mờ không tự test được | đòn bẩy | "You may email to aichallenge@zalo.me" | 3 | G82 |
| S8 | Leaderboard 5 lượt/ngày dùng làm A/B cho phần chấm không tái hiện được ở local, mỗi lần chỉ đổi một biến. Điểm public chỉ để tham khảo, dev chính lấy từ train **[Sửa 03/11: xem "Bổ sung 03/11"]** | đòn bẩy | "up to 5 submissions per day"; "for reference only" | 6 | G52, G53 |
| S10 | **Leaderboard chỉ xếp hạng theo điểm SLM** (model < 6B). Loại model được chọn khi nộp; gắn nhầm "APIs/Others" thì bài không được xếp hạng (đo ngày 02/11: bài 63.21 bị gắn APIs/Others) | bẫy | "Public Leaderboard rankings are based solely on SLM scores." (portal, không phải đặc tả) | — | (mới 02/11) |

### Bổ sung 02/11 (rà bão hòa: Claude web và một bản web thứ hai; câu trích đã đối chiếu bằng script với đặc tả, 22/22 khớp)

| Mã | Mục | Loại | Trích đặc tả | Nguồn |
|---|---|---|---|---|
| E18 | Phạm vi cấm đọc `<split>_environment/`: luật nói "solution / agent", và Docker nộp kèm training code, nên có thể áp cả cho khâu huấn luyện. Mặc định: chỉ dùng ToolEnv và `label`; hỏi BTC | mập mờ-lựa chọn | "must not read, copy or parse any file under <split>_environment/ (including state.json)" | 2 |
| E19 | Dữ liệu app chỉ đọc/ghi qua tool call: không dùng thuộc tính hay hàm nội bộ của `ToolEnv` để lấy dữ liệu (đọc mã nguồn thì được, E15) | cấm trực tiếp | "which the agent can read and change only through tool calls" | 1 |
| E20 | Tên riêng (liên hệ, bài hát, địa chỉ) có trong dữ liệu env, đọc được qua tool: có thể sửa transcript bằng danh sách thực thể sau khi read | đòn bẩy | "which the agent can read and change only through tool calls" | 1 |
| R16 | Mốc 26/10/2026 và điều kiện license có thể áp cả cho **public data**, không chỉ model. Mặc định: áp cho cả hai | mập mờ-lựa chọn | "teams may use public data and open-source models released before 26 October 2026, provided their licences allow it" | 2 |
| R17 | Phần cứng chấm là A30, kiến trúc Ampere (theo hiểu biết ngoài đặc tả: không có FP8 phần cứng). Lượng tử hóa và thời gian phải đo đúng cấu hình này | bẫy | "1 NVIDIA A30 GPU, a 16-core Intel Xeon Gold 6442Y CPU and 64 GB RAM" | 1 |
| M21 | Hash do BTC replay là cuối cùng: env sinh ID / thời gian khi tạo thực thể thì hash local có thể lệch. A2-H9: replay gold khớp 1545/1545, nhưng chưa thử đổi thứ tự lệnh tạo **[Sửa 03/11: xem "Bổ sung 03/11"]** | bẫy | "if the results differ, the organisers' result is final" | 1 |
| M22 | Số lần ask, `tool_name` của ask, và có call nào sau ask không. A2-G5 đã đo: ask luôn 1 tham số, luôn là call cuối. Còn mở: `tool_name` là tool write đích hay không **[Sửa 03/11: xem "Bổ sung 03/11"]** | mập mờ-lựa chọn | "Call sys.ask_missing_info to specify the intended tool and missing parameters" | 1 |
| S9 | `sample_submission.jsonl` của public trông như đáp án thật. Dùng nó để hiệu chỉnh tỉ lệ `[]` có thể rơi vào luật cấm gán nhãn (R3). Mặc định: chỉ dùng làm mẫu định dạng | mập mờ-lựa chọn | "Submission file example (three lines of public_test/sample_submission.jsonl)" | 1 |

**Bác:** đề xuất hạ R3 (pseudo-label bằng model của đội) thành mập mờ. Mệnh đề chính "Labelling public_test or private_test … to train or tune a solution is not allowed" đã cấm; phần trong ngoặc chỉ nêu cách gán nhãn. Theo luật mập mờ đã chốt, như vậy là cấm trực tiếp. **Bác:** "hai trần tham số" (R5 và K8 đã phủ).
**Còn sót** (người rà tự nêu): khối mã mẫu, JSON ví dụ, lịch nộp private. Sau bổ sung, A1 có **77 mục**; cộng S10 lấy từ portal là **78 mục**.

### Bổ sung 03/11 (ma trận phủ đặc tả: 181 câu)

Đặc tả cắt thành 181 câu (U001–U181), không bỏ câu nào. Luna gán mỗi câu một loại (CO: A1 đã nắm cùng ý; MOI: chưa nắm hoặc nắm thiếu/sai; KHONG: bối cảnh, lặp, hiển nhiên, ví dụ), Astra rà lại toàn bộ và chốt: **66 CO, 31 MOI, 84 KHONG** (đổi loại 52 câu so với Luna). 31 câu MOI gộp thành 17 đề xuất: 5 mục mới, 12 mục sửa. Mục sửa giữ câu cũ ở bảng trên, có đánh dấu trỏ xuống đây. 4 mục không câu nào trỏ tới: D8, E20, R6b (chiến lược suy ra, không phải câu luật) và S10 (lấy từ portal). Câu trích dưới đây chép từ `units.md`; script đối chiếu với đặc tả: 30/31 khớp nguyên văn, câu còn lại là khối cây thư mục (chỉ khác xuống dòng; từng dòng có trong đặc tả).

| Mã | Thao tác | Nội dung | Trích đặc tả (câu U) | Quyết định bị ảnh hưởng |
|---|---|---|---|---|
| M12 | sửa | Mỗi call chỉ ghép với tối đa một call phía kia, nên call trùng chỉ thành thừa khi không còn call gold tương ứng để ghép; khử trùng phải dựa trên số lần thực sự cần, không làm vô điều kiện. | "Each call can match at most one call; order is not considered." (U037) | Tránh làm mất call khớp hoặc giữ call thừa khi tối ưu precision/recall. |
| M21 | sửa | state_hash phải lấy từ env.get_state_hash() của zaic_tools, BTC replay tool_calls theo thứ tự bằng đúng phiên bản tương ứng và kết quả BTC là cuối nếu khác kết quả gửi. | "• Final state hash: Along with the tool calls, the agent submits a state_hash generated by the execution environment (env.get_state_hash()), which is used to verify the …" (U022); "The state_hash must be computed by the zaic_tools environment (env.get_state_hash()) and can be reproduced by the organisers, who replay the submitted tool_calls in …" (U035) | Chọn đúng nguồn hash, phiên bản replay và kiểm chứng trạng thái cuối; giữ các quan sát thử nghiệm riêng với phạm vi của chúng. |
| M22 | sửa | Khi cần thông tin còn thiếu, gọi sys.ask_missing_info để chỉ tool đích và các tham số thiếu, và call này được chấm như mọi tool khác. | "• Request missing information: Call sys.ask_missing_info to specify the intended tool and missing parameters when additional information is needed." (U019); "• Missing information: sys.ask_missing_info is scored like any other tool;" (U039) | Tính ask vào ghép call và điểm; giữ câu hỏi về số lần/vị trí ask, không biến quan sát một tham số trên train thành giới hạn của params. |
| M23 | thêm | Với gold rỗng, điểm là 1 chỉ khi danh sách gửi rỗng, còn với gold không rỗng thì điểm bằng 0 nếu hash sai hoặc M = 0, nếu không bằng 2PR/(P+R), trong đó P = M/(M+U), R = M/G, M là số call khớp, U là call gửi không khớp kể cả lỗi schema, G là số call gold và điểm toàn bộ là 100/N lần tổng điểm trên N mẫu. | "• Out-of-scope samples: if the gold list is empty, the sample scores 1 only when the submitted list is also empty." (U038); "If the gold list is empty, the sample scores 1 only when the submitted list is also empty; otherwise it scores 0." (U041) | Có công thức đầy đủ để tính điểm, kiểm tra suy luận M13 và so chính sách thêm/bớt call; phần trung bình đã có ở M7. |
| E2, D1b | sửa E2; D1b: **đề xuất, chưa áp** | Đặc tả yêu cầu đúng một ToolEnv mỗi mẫu và không nêu ngoại lệ cho train, nên E2 phải ghi nguyên phạm vi luật và D1b phải chuyển việc tạo nhiều env train thành câu hỏi chờ BTC xác nhận trước khi dùng để replay lặp hoặc RL. | "Each sample runs in its own ToolEnv, which must be created only once." (U069); "Rule: The agent/solution must not read, copy or parse any file under <split>_environment/ (including state.json); all app data is accessed only through the organisers' …" (U088) | Không triển khai ngoại lệ train chỉ suy từ vị trí infer trong template; các cách dùng env của D8 vẫn phải tuân thủ phạm vi được phép. Mâu thuẫn với quy ước "mập mờ-tận dụng" (mục 3): người dùng quyết định (mục 9) |
| E6 | sửa | Mọi call trên env, thành công hay thất bại, đều được ghi log và phải xuất nguyên log bằng env.get_tool_calls() cùng hash cuối, không lọc call lỗi hoặc call thăm dò. | "Every call, successful or not, is logged; this call log, together with the final state hash, forms the submission." (U073); "env.get_tool_calls(), env.get_state_hash()" (U087) | Xuất đúng các call đã thực hiện, giữ đúng số call thừa và khả năng replay. |
| E7 | sửa | x-ref yêu cầu đối số là ID hợp lệ trong dữ liệu app; lấy ID từ read/history là chiến lược có ích nhưng câu luật không giới hạn nguồn ID chỉ ở hai nơi đó. | "○ Parameters may carry x-ref (must be a valid ID in the app data), x-match: "fuzzy" (free text, scored by token-F1) and x-one-of (at least one of the listed groups is …" (U056) | Kiểm tra tính hợp lệ của ID, tránh bịa ID hoặc ép read không cần thiết chỉ do suy diễn về nguồn ID. |
| E16 | sửa | Catalog của split mô tả mỗi tool bằng tên app.tool, mô tả, kind read/write/meta với sys.ask_missing_info thuộc meta, tham số JSON Schema và tóm tắt trường kết quả; dùng các thông tin này để chọn tool, ràng buộc đối số và nối các bước. | "• Available apps: the apps connected to the device (smart home, banking, ride-hailing, food delivery, email, …), each exposing a set of tools described by a JSON schema." (U012); "• (3) <split>_tools_catalog.json: the apps of the split and the schema of every tool — name (app.tool), description, kind (read, write, or meta for …" (U055) | Đọc đủ metadata để sinh call hợp lệ và dùng đúng kết quả read. |
| D6 | sửa | Audio là WAV 16 kHz, mono, 16-bit, có người nói nhiều tuổi, giới và ba miền Bắc/Trung/Nam; danh sách thiết bị agent có thể chạy không chứng minh các kênh thu âm của dữ liệu. | "The next generation of devices - smart speakers, in-car assistants, smart TVs, earbuds, watches, home robots - will have small screens or none at all, yet they will …" (U002); "The competition data is anchored in everyday Vietnamese digital life - smart home, banking, ride-hailing, food delivery, email - with requests spoken in synthetic and …" (U008) | Cấu hình bộ đọc/tiền xử lý audio và đánh giá ASR theo nhóm có căn cứ; bỏ khẳng định nhiều kênh thu, giữ mâu thuẫn giọng tổng hợp/thật ở D3. |
| D9 | thêm | Ba split cùng bố cục, train khoảng 1.600 mẫu có nhãn và public/private khoảng 600 mẫu mỗi split, với audio tại audio/<id>/<id>.wav, đầu vào <split>.jsonl có id/audio/context/history, catalog tại <split>_tools_catalog.json, dữ liệu môi trường tại <split>_environment/<id>/state.json chỉ để env nạp, thư viện zaic_tools riêng và sample_submission.jsonl chỉ có ở public. | "The data has three splits with the same layout: train (about 1,600 with labels), public_test (about 600 samples, for the public leaderboard) and private_test (about 600 …" (U046); "<split>/ # train / public_test / private_test ├── audio/<id>/<id>.wav # spoken request of each sample ├── <split>.jsonl # one sample per line ├── …" (U048) | Thiết kế bộ nạp đúng đường dẫn và trường dữ liệu, dự trù số mẫu/đánh giá, tránh đọc file cấm hoặc phụ thuộc file mẫu khi chạy private. |
| R5 | sửa | Tổng số tham số của ASR, LLM và mọi thành phần khác phải nhỏ hơn 6B, đồng thời riêng LLM phải nhỏ hơn 5B; cách tính MoE/adapter/embedding còn cần làm rõ và lượng tử hóa không tự giảm số tham số. | "• Model size: the whole system (ASR, LLM and any other components) must have fewer than 6B parameters in total." (U133); "The LLM must have fewer than 5B parameters and a context length of at most 16K (16,384) tokens." (U134) | Chọn cấu hình thỏa đồng thời hai trần; context tối đa 16.384 token tiếp tục ở R4. |
| R7 | sửa | Phải cố định mọi seed ngẫu nhiên và dùng giải mã tất định cho ASR/LLM, chẳng hạn greedy hoặc temperature = 0; nếu lần chạy lại khác kết quả đã nộp, BTC chạy Docker 5 lần và lấy điểm trung bình chính thức. | "• Reproducibility: fix all random seeds (Python, NumPy, PyTorch, …) and use deterministic decoding for ASR and LLM, such as greedy decoding or temperature = 0." (U142); "If a re-run differs from the submitted results, the organisers run the Docker image 5 times and use the average score as the official score." (U143) | Thiết lập seed cho toàn bộ pipeline và kiểm tra tái lập, không chỉ cấu hình decoder; vẫn giữ phân tích nguồn gây lệch riêng. |
| S6 | sửa | Sau khi giải pháp được nộp và đóng băng, private_test cùng môi trường được phát hành lúc 09:00 ngày 20/11 trong vòng 20–23/11, đội chạy giải pháp đã nộp với zaic_tools được cấp và gửi JSONL qua Submission trước 23:59 GMT+7 ngày 23/11, BTC chạy lại Docker xác minh và xếp hạng cuối theo điểm private, còn bảng private hiển thị theo thời gian nộp. | "The data has three splits with the same layout: train (about 1,600 with labels), public_test (about 600 samples, for the public leaderboard) and private_test (about 600 …" (U046); "• Round 2 — Private Test: after teams submit and freeze their solutions, the organisers release private_test and its environment." (U128) | Chốt giải pháp trước khi thấy private, lập lịch chạy/nộp đúng hạn và phân biệt hiển thị với xếp hạng; không suy số lượt nộp private hoặc tự gán múi giờ cho mốc 09:00. |
| S8 | sửa | Vòng public cho tối đa 5 lượt nộp mỗi ngày, quota đặt lại cuối ngày và điểm chỉ tham khảo trong phát triển. | "Scores appear on the public leaderboard and are for reference only during development." (U124); "Teams are allowed up to 5 submissions per day, and the quota will be reset at the end of each day." (U150) | Lập lịch thử nghiệm trong quota; giữ đề xuất A/B như chiến lược, không coi đó là quyền gán nhãn test. |
| S11 | thêm | Nộp submission.jsonl dạng UTF-8 JSON Lines, đúng một dòng mỗi mẫu của split gồm id, tool_calls là log có thứ tự với name/arguments lấy từ env.get_tool_calls(), và state_hash lấy từ env.get_state_hash(), theo quy cách file mẫu. | "The agent produces an ordered list of tool calls (tool name and arguments) to handle the user's request." (U016); "• Final state hash: Along with the tool calls, the agent submits a state_hash generated by the execution environment (env.get_state_hash()), which is used to verify the …" (U022) | Tạo đầu ra đủ mẫu/đủ trường để BTC đọc và replay; không bắt buộc ensure_ascii=False nếu JSON vẫn hợp lệ và đúng dữ liệu. |
| S12 | thêm | Vòng public từ 26/10 đến 16/11 nhận JSONL qua Submission trên portal, còn Docker đầy đủ code train, code inference và dữ liệu phải nộp qua Solution Submission ngày 16/11 trước 23:59 GMT+7. | "Public Test Round (October 26 – November 16) - Participating teams build their own solutions, run them on the organizers’ public test set, and submit result files …" (U149); "Scores and rankings will be displayed on the public leaderboard. - On November 16, participating teams must submit their complete solutions, including training code, …" (U151) | Đóng gói và chuyển đúng loại bài qua đúng kênh trước hạn; giới hạn hai lần và chỉ chấm bản cuối tiếp tục ở S5. |
| S13 | thêm | Hướng dẫn chuyển giao Docker khuyến nghị cung cấp checksum và liên kết Google Drive công khai để BTC tải gói. | "Since the Docker file is usually quite large, teams should provide a checksum and a public Google Drive link so that the organizer can download it." (U152) | Chuẩn bị artifact tải được và thông tin đối chiếu; không tự thêm thuật toán checksum, không đổi should thành một lệnh cấm mới. |

### Kết quả review

**Đúng.** Kiểm bằng script: các câu trích của 9 nguồn đều có trong đặc tả, chỉ có 6 lỗi nhỏ (ghép dòng code với dòng chú thích, lệch dấu phẩy) và không câu nào bịa. Từng suy luận được kiểm tay khi gộp. Đã sửa ba chỗ:
- phép thử E11 của Gemini đọc state.json (vi phạm luật);
- D1b của Sonnet low bị đọc sai thành "đọc `train_environment`"; phần đọc thư mục đó bị cấm, đã gộp vào luật E2/R3;
- aM và aH khẳng định `validate` không ghi log mà không có cơ sở; chuyển thành phép thử M2.

**Đủ.**
- (a) Hợp các bảng truy vết của 9 nguồn phủ mọi đoạn đặc tả. Bảng dưới gán mỗi đoạn vào mã mới.
- (b) Mọi mục của bản A1 đầu đều có mã trong bản này. Khi kiểm lại phát hiện bản gộp G trước đó **bỏ sót 4 chủ đề** dù nhiều nguồn đã nêu: E1 (vòng lặp kín), E2 (một ToolEnv), E6 (không lọc log), R14 (offline). Câu "mọi mục cũ đều có trong bản gộp" nói ở tin nhắn trước là sai với E1 và E2; nay đã sửa.
- (c) Chưa bão hòa: ước lượng Chao1 còn sót khoảng 5 chủ đề (xem `A1-consolidated.md`). Sonnet max không ra kết quả nên không có lần kiểm tra thứ 10.

**Dư.** Từ khoảng 90 chủ đề, gộp còn 69 mục. Loại 3 chủ đề:
- G41 định dạng WAV: chi tiết triển khai;
- G86 lịch chạy private: chi tiết triển khai;
- G69 "A30 24GB": không có trong đặc tả, chuyển sang danh sách cần đo.

**Cơ sở.** Mỗi mục có câu trích và số nguồn. Mục chỉ 1–2 nguồn nêu (M13, M14, E11, E14, E15, E17, R6b, R8, R13, R15, S6) vẫn giữ vì qua được tiêu chí lọc; số nguồn thấp nghĩa là ít người thấy, không có nghĩa là sai.

#### Bảng truy vết đặc tả → mã

| Đoạn đặc tả | Mã |
|---|---|
| Description: bối cảnh thiết bị, động cơ | không có (không đổi quyết định) |
| Description: 4 câu nói mẫu | E10, M19 |
| Description: mục tiêu LifeMate (làm / hỏi / không làm) | M1, M6, M16 |
| Description: "judged on what it does" | M20 |
| Description: giọng tổng hợp và thật, ba miền, "general" | D3, D6, D4 |
| Input: audio chen tiếng Anh | D5 |
| Input: context | E12, M19 |
| Input: available apps, JSON schema | E3, E16 |
| Input: history | E4, E13 |
| Input: simulated environment | E2, E7 |
| Output: thực thi / hỏi thiếu / `[]` / hash | M1, M16, M6 |
| Output: ví dụ (get_status → climate_set → ride.book) | M5, M18, E12 |
| Evaluation: state match, replay | M1, M3, M4 |
| Evaluation: tool-call match | M10, M11, M12, M19, M3 |
| Evaluation: out-of-scope, missing info | M6, M8 |
| Evaluation: công thức, P, R, U | M13, M14, M2 |
| Data: ba split, kích thước | D1, S8 |
| Data: cây thư mục | E5, S3 |
| Data: (1) audio | D5, D6, D3, E13 |
| Data: (2) jsonl, `audio_text`, label | D1, E14 |
| Data: (3) catalog, `x-ref`, `x-match`, `x-one-of` | E7, E8, E9, M10, M19, D4 |
| Data: (4) state.json | E4, E2 |
| Data: ví dụ record / tool / state | E8, E10, E11 |
| Execution environment: mô tả ToolEnv, lỗi `ok:false` | E2, E3, E5, E6, M15 |
| Execution environment: code `validate`/`call` | M2, E17, E15 |
| Execution environment: Rule không đọc environment | E2, E6, R3 |
| Template inference | R15, R6b, D1b |
| Submission file format + 3 dòng mẫu | R9, S3, M8, M6 |
| "Other notes … README.md" | S2 |
| "Data … Download" | không có (liên kết) |
| Rule: các vòng thi, Docker, `/data`, offline | S1, R14, S2 |
| Rule: model size, context | R5, R4, R13 |
| Rule: data access | E2 |
| Rule: dữ liệu và tài nguyên được dùng | R10, R8, R1, R2, R3 |
| Rule: runtime, phần cứng | R6a, R9, R7 |
| Rule: tái lập | R7, R11, R12 |
| Rule: tie-break | M9 |
| Submission Guide I (5 lượt/ngày, Docker 16/11, 2 lần nộp) | S8, S4, S5 |
| Submission Guide II (private, review mã) | S6, S4 |
| FAQ 1–5 | không có (hành chính) |
| FAQ 6 email | S7 |

#### Việc rút ra
- **11 phép thử trên train:** M2, M3, M5, M8, M11, M16, M17, M18, E9, E11, E13 (thêm D3: nghe audio).
- **7 câu hỏi BTC:** R4, R5, R6a, R8, S1, S2, S6, cộng phạm vi của D1b.
- **Báo đội ngay:** R7 (dừng mềm của P30 rẽ nhánh theo đồng hồ thật), R12 (temperature fallback của PhoWhisper).

## 4. A2: sự thật đo từ dữ liệu (bản 2)

Thay cho `A2-facts.md` (bản 1). Số thô: `A2-v2-results.md`; script `a25.py` (scratchpad của phiên tiếp nối). Kiểm chéo: `A2-review-merge.md`.
Cách đo bản 2: so khớp **lá JSON bằng nhau** (không dùng chuỗi con), bỏ dấu câu khi tách token, mẫu ngẫu nhiên có seed, có **kiểm chứng dương** cho call bị từ chối, và dùng **bộ khớp theo đặc tả** (ghép tối ưu một-một, fuzzy token-F1 > 0.6) khi chấm dev291.
Cột "Đổi so với bản 1": **giữ** / **sửa số** / **đảo kết luận** / **mới**.

### A. Hash và SDK (chạm thẳng số hạng hash)

| # | Sự thật | Số liệu | Đổi so với bản 1 | Quyết định bị ảnh hưởng (trục B) |
|---|---|---|---|---|
| H1 | Call bị từ chối trả `{"ok": false, "error": ...}` (đã kiểm chứng dương); bài nộp public có 0 call bị từ chối là kết quả thật | 487 call bị từ chối đều có dạng này | **mới** (làm T14 có giá trị) | — |
| H2 | `validate`, read, call bị từ chối: **không đổi hash** | validate trước mỗi call 300/300; chèn read sau mỗi write 221/221; call bị từ chối 487/487 | giữ, nay đo trên mẫu ngẫu nhiên | được validate và đọc thêm mà không sợ sai hash (7, 6) |
| H3 | **`validate` chỉ bắt lỗi schema**: bắt thiếu required, enum sai, sai kiểu; **không bắt** ID `x-ref` không tồn tại, **không bắt** tham số lạ | bắt 287 + 63 + 137; cho qua 202 (ID sai) và 300 (tham số lạ) | **mới** | validate không thay được bước kiểm ngữ nghĩa (7, 12) |
| H4 | **Thêm tham số lạ vào write làm đổi hash ở 44%** | 133/300 | **mới** | cấm sinh khóa ngoài schema; decode ràng buộc theo schema (5, 7) |
| H5 | **Trường fuzzy không vào hash; định dạng giờ thì vào hash** | thêm 1 token vào fuzzy: hash giữ 643/643; bỏ phần giây của giờ: hash đổi 454/454 | **mới**: xác nhận đặc tả, và cho thấy giờ phải đúng từng ký tự | chuẩn hóa giờ là việc phải đúng tuyệt đối (12) |
| H6 | Giờ trong gold chỉ có hai dạng: `YYYY-MM-DDTHH:MM:SS+HH:MM` hoặc `YYYY-MM-DD` | 455 / 148 | **sửa** (bản 1: "luôn ISO", quá rộng) | (12) |
| H7 | **Lặp write: 32/84 tool làm đổi hash** (tool tạo mới: nhắc nhở, báo thức, đặt xe, chuyển tiền…); tool đặt trạng thái (đèn, khóa cửa, thanh toán hóa đơn) thì không | theo tool | **sửa** (bản 1: "66%" là trung bình) | khử trùng write theo loại tool (6) |
| H8 | **Đảo hai write cùng tool đổi hash 34%; khác tool chỉ 3%** | 50/146 và 7/246 | **sửa** (bản 1 chỉ đo khác tool) | giữ thứ tự cho write cùng tool (6) |
| H9 | Gold sạch về mặt thực thi và tất định | replay khớp 1545/1545; 2 mẫu có call trùng hẳn | giữ; bỏ cụm "dùng làm thưởng RL" | thưởng RL phải là bộ chấm chính thức (3) |

### B. Cấu trúc gold và quy ước

| # | Sự thật | Số liệu | Đổi so với bản 1 | Quyết định |
|---|---|---|---|---|
| G1 | Read chiếm 45% call; trong 1599 read: **59% có giá trị được chép vào call sau**, 10% đứng trước `ask`, 9% là đáp án (call cuối), **22% không thấy dùng** (304/348 thuộc app khác app đích, tức đọc để quyết định có điều kiện) | 948 / 165 / 138 / 348 | **sửa số** (bản 1: "20% không dùng" do đếm sai; lần sửa đầu: 40%) | chính sách read (6) |
| G2 | **75% giá trị `x-ref` chỉ lấy được từ kết quả read trước**; 25% từ lịch sử trợ lý; gần như không có trong lời nói hay ngữ cảnh | 961 / 316 / 1 | **mới** | bắt buộc đọc trước write có ID, trừ khi ID có trong lịch sử (6, 12) |
| G3 | Phụ thuộc giữa call: **41% mẫu có call (589/1434) cần đúng 1 bước read → write, 9% (126/1434) cần 2 bước** (sửa 02/11 khi kiểm lại A2: mẫu số là 1434 mẫu có call; bản trước ghi 46%/8%); **write gần như không phụ thuộc write** | độ sâu 0/1/2/3+: 716/589/126/3; write → write: 7/475 | **đảo kết luận** (bản 1: "427/475 phụ thuộc" do lỗi chỉ số) | vòng lặp ngắn là đủ (L0.2) |
| G4 | Call đầu: read 64%, write 25%, ask 4%; 29% write không có read đứng trước | 984 / 390 / 60; 498/1725 | **mới** | (6) |
| G5 | `ask`: luôn 1 tham số, luôn là call cuối; tham số hỏi là required đầu tiên 48%, required thứ 2–3 16%, **không thuộc required 36%** (thường là nhóm `x-one-of` hoặc tool không có required); 36% mẫu có `ask` đã write trước đó (5.1% toàn bộ mẫu) | 105 / 34 / 78; 79 | giữ + **mới** (tham số nào được hỏi) | chính sách ask (11), vị trí L0.4 |
| G6 | Trường fuzzy: **88% đạt > 0.6 nếu tìm ở mọi nguồn** (lời nói, kết quả tool trước, ngữ cảnh, lời trợ lý); chỉ lời nói thì 60% | 649/740; 445/740 | **đảo kết luận** (bản 1: "42% bị viết lại") | lấy trường fuzzy từ đúng nguồn, không chỉ từ lời nói (12) |
| G7 | Tham số tùy chọn: nhiều cái gold không bao giờ điền; phép đo có điều kiện theo việc người dùng nhắc **không đo được** vì hiếm khi có nhắc | `repeat`, `type`… 0%; `gold_price.type` 24/24 khi có nhắc | giữ, ghi giới hạn | (12) |
| G8 | `x-one-of`: **khi ID có sẵn trong kết quả trước thì gần như luôn chọn nhóm ID** (sms 69/70, ví 28/28); riêng gọi điện thì lẫn lộn | theo tool | **sửa** (thêm điều kiện "ID có sẵn") | chọn nhóm theo ID có sẵn (12) |
| G9 | Câu nói **không** sinh theo khuôn nông: sau khi che khe bằng giá trị đối số, vẫn 1543/1545 khuôn khác nhau, độ giống láng giềng gần nhất p50 0.07 | 13 mẫu ≥ 0.8 | **giữ kết luận, nay đo đúng** (bản 1 đo sai) | không có lối tắt truy hồi theo khuôn câu |
| G10 | **Cấu trúc gold có đuôi dài**: 731 chữ ký cấu trúc / 1545 mẫu; top 50 phủ 43%; 544 chữ ký chỉ xuất hiện một lần | — | **mới** | chia dev theo chữ ký hiệu quả hơn theo câu; few-shot theo cấu trúc phủ được tối đa khoảng 43% |
| G11 | Phân bố: gold rỗng 7.2%; **mẫu không lịch sử rỗng 11%, có lịch sử 5%**; có `ask` 14% | 59/527 và 52/1018 | **mới** (điều kiện theo lịch sử) | ngưỡng cổng ngoài phạm vi (11) |
| G12 | **Mẫu rỗng có ít tool write được cài hơn** (15.8 so với 19.7; AUC 0.68 theo chiều ngược): ủng hộ vừa phải giả thuyết "mẫu ngoài phạm vi sinh bằng cách gỡ app" | — | **mới** (bản 1: chưa kết luận) | cổng ngoài phạm vi nên xét `installed_apps` (11) |

### C. Đầu vào, train và public

| # | Sự thật | Số liệu | Đổi so với bản 1 | Quyết định |
|---|---|---|---|---|
| I1 | **Tổng audio mỗi mẫu (lượt cuối + lịch sử): p99 56s, max 69s (train), max 83s (public)** | p50 khoảng 13s | **mới** | ASR mọi lượt lịch sử có nguy cơ vượt 30 giây (8, 4a) |
| I2 | Lịch sử ở public chỉ có `role` + `audio`, không có transcript | 1299/1299 | **mới** (xác nhận) | phải ASR lịch sử khi chạy public (4a) |
| I3 | 34 tool lạ: 13 tool không có tool train nào giống (Jaccard tên tham số ≥ 0.5); tỉ lệ x-ref/fuzzy/write tương tự train | p50 0.50 | **mới** | dữ liệu tổng hợp cho tool lạ thật sự cần (1) |
| I4 | 88 tool chung giống hệt schema; cùng khoảng ngày; lệch đầu vào nhỏ (audio lượt cuối public dài hơn khoảng 7%) | — | gộp F17, F25 | — |
| I5 | Chỉ 1/147 tool train không xuất hiện trong gold | — | **mới** | không có tool "chết" để cắt khỏi prompt |
| I6 | Mỗi lượt lịch sử là một file wav riêng | 3491/3491 | giữ | — |

### D. Lỗi dev291 (A2.3, phụ thuộc phiên bản hệ thống; chấm lại bằng bộ khớp theo đặc tả)

| # | Sự thật | Số liệu |
|---|---|---|
| E1 | **Hash sai dù có call khớp là nhóm mất điểm lớn nhất** | 60/291 (21%) |
| E2 | Không call nào khớp | 38 (13%) |
| E3 | Hash đúng nhưng F1 < 1 | 31 (11%) |
| E4 | Gold rỗng nhưng nộp có call / gold có call nhưng nộp rỗng | 7 / 6 |
| E5 | Đúng hoàn toàn (kể cả 13 mẫu rỗng đúng) | 149 (51%) |
| E6 | Đối số làm hỏng call không khớp: sai hoặc thiếu tool 68, fuzzy 44, thời gian 31, khác 27, x-ref 11, enum 8 | — |
| E7 | 31/162 mẫu lỗi có transcript ASR khớp hoàn toàn, tức lỗi thuần do planner (so sánh 43% với 34% ở bản 1 bị bỏ vì không có ý nghĩa thống kê) | — |

### D2. Lỗi của final v5 B trên 453 mẫu (A2.3 đo lại 02/11; e2e_8621, proxy 62.38; script `a23.py`, cùng bộ khớp theo đặc tả)
| # | Sự thật | Số liệu |
|---|---|---|
| E8 | Nhóm mất điểm lớn nhất là **không call nào khớp**, tiếp theo là **có call khớp nhưng hash sai** | 64 (14,1%) và 50 (11,0%) mẫu; mất 14,1 và 11,0 điểm |
| E9 | Hash đúng nhưng F1 < 1 (thừa hoặc thiếu call, chủ yếu là read) | 86 mẫu (19,0%); mất 7,8 điểm. Dự đoán đọc nhiều hơn gold ở 49 mẫu, ít hơn ở 25 mẫu |
| E10 | **Thiếu hỏi:** gold có `ask` mà dự đoán không hỏi; chiều ngược lại ít hơn nhiều | 42 mẫu (9%) so với 11 |
| E11 | Đòn bẩy A2-H4 (khóa lạ), H5/H6 (định dạng giờ), H7 (write lặp), G5 (ask cuối) **đã về 0** trên bản này: rail hiện có đã xử lý | 0 / 0 / 0 / 0 |
| E12 | Gold rỗng mà nộp có call; gold có call mà nộp rỗng | 13 / 8 mẫu; mất 2,9 / 1,8 điểm |
| E13 | Lý do hỏng ở cấp call: sai hoặc thiếu tool áp đảo; sau đó là fuzzy và giá trị "khác" | 114 / 51 / 50 call gold |

Giới hạn: 453 chỉ gồm app quen (fold bỏ ra); public có 46% phần app lạ (plan v5 §1.4). Proxy không phải scorer BTC.

### F. Âm thanh (đo 02/11, #134)
Nguồn: transcript có sẵn trên Datastore, không chạy job mới. `asr_ft_7244/dev_eval` (PhoWhisper-large fine-tune, beam 5, lượt cuối của dev291, WER 8,80%); `e2e_8665` (ASR 7244 + planner_8664, prompt v3, proxy **64,8**); `e2e_8666` (cùng planner, đọc `audio_text` gốc, proxy **72,3**). Script `a2audio.py`, `tokcount.py` (scratchpad phiên #134). Proxy không phải scorer BTC; dev291 chỉ có app quen.

| # | Sự thật | Số liệu | Quyết định bị ảnh hưởng |
|---|---|---|---|
| AU1 | **ASR 7244 làm mất 7,5 điểm proxy trên dev291** (oracle transcript 72,3 → ASR 64,8). Đây là số đo H-e1 còn thiếu | 291 mẫu | L0.1 (cascade hay đầu-cuối), 4a |
| AU2 | **Phần mất tập trung ở mẫu sai giá trị đối số:** 19 mẫu có giá trị đối số nói ra bị ASR chép sai mất 40,5 điểm (81,6 → 41,1), đóng góp 2,6/7,5 điểm. 37 mẫu `entity_error` mất 26,7 điểm, đóng góp 3,4. 89 mẫu WER = 0 (sau chuẩn hóa) không mất điểm (oracle 73,3, ASR 75,0; khác nhau ở dấu câu, cách viết số) | 19 / 37 / 89 mẫu | 4a (biasing theo danh bạ, catalog), 12 (neo đối số) |
| AU3 | **Token đối số bị sai nhiều hơn token còn lại:** lỗi 9,9% (31/312) so với 7,9% (495/6235). Token đối số là các token của giá trị gold xuất hiện nguyên văn trong `audio_text`, căn hàng từ | 312 / 6235 token | 4a |
| AU4 | **Lỗi theo loại giá trị** (120 giá trị nói nguyên văn): nội dung, tiêu đề tự do **38%** (15/39); tên riêng khác, truy vấn, loại **20%** (5/25); tên người 2,4% (1/41); địa điểm, phòng 0% (0/15); số điện thoại 0/6, số tiền, số lượng 0/22 (so sau khi đổi chữ số nói ra) | xem `a2audio.json` | Lỗi nặng nhất ở trường fuzzy (nội dung) và tên riêng (sách, podcast, kênh), không ở số |
| AU5 | **Chỉ 120/759 giá trị đối số gold dạng chuỗi (16%) xuất hiện nguyên văn trong lời nói** (828 giá trị nếu tính cả số và bool); phần còn lại là ID, enum, giờ, số đã chuẩn hóa hoặc nội dung viết lại. Khớp với G2, G6 | 120 / 759 | phép đo AU3, AU4 chỉ phủ phần nói nguyên văn |
| AU6 | **Prompt v3 thật** (tokenizer Qwen3.5-4B rev 851bf6e, chat template + tools, `enable_thinking`): bước đầu p50 4.868, p95 7.495, max 8.920 token (train 1545); bước cuối (thêm call và kết quả gold) p50 5.233, p95 8.010, **max 9.718**. Tools chiếm khoảng 77% (JSON tools p50 3.747; 32 tool/mẫu). Không mẫu nào vượt 16.384 kể cả dự phòng 448 token sinh; 59 mẫu vượt 8.192 | 1545 mẫu | còn khoảng 6.200 token trống cho few-shot hoặc lịch sử dài (4b); cắt tool chỉ cần khi thêm ngữ cảnh lớn |

Giới hạn: chỉ lượt cuối (lượt lịch sử không có gold). Đặc trưng người nói (giọng vùng, tốc độ) chưa đo. Bước cuối ở AU6 dùng kết quả gold làm proxy độ dài.

### E. Meta (không phải A2)
- Bài nộp public: 0 call bị từ chối (đã kiểm chứng dương); hash chạy lại khớp hash đã nộp, nhưng đó chỉ là tự nhất quán.
- **Sửa suy luận cũ**: proxy dev291 (57.86) cao hơn điểm thật (49.22) nghĩa là **proxy lạc quan**, đúng với giả thuyết dev chỉ có tool đã thấy. Dev giữ lại theo app đã có từ 30/10: fold lớn `app_holdout10` giữ riêng 10 app (#45, #64); từ 01/11 chọn model bằng e2e 453 mẫu (#208), dev291 cũ chỉ để tham khảo.
- 6% gold rỗng ở public: chỉ là suy đoán từ leaderboard, không dùng cho quyết định.
- Cần HPC (việc của đội): ~~ASR trên audio train (lỗi ở token đối số), chạy oracle transcript (H-e1), đếm token thật~~ đã đo 02/11 (mục F); còn đặc trưng người nói.

### Các mục bị bỏ hoặc gộp so với bản 1
- Bỏ: F10 (mẫu số sai, thay bằng H2/H7), F22 (suy luận sai, thay bằng G1), F24 (giả thuyết rỗng sai; chưa đo lại được ca mơ hồ), F26 (regex đa nghĩa, không baseline), F14 (chuyển sang meta).
- Gộp: F2 + F3 + F21 → H2; F4 + F5 → G5; F16 + F17 + F25 + F27 → I4, I6.

## 5. B: khung L0 + L1 (bản 2, sau kiểm chéo)

Người kiểm: `Mu` Muse · `GT` Gemini Task (gồm cả bản Task + Deep Research, tính là một) · `sM` Sonnet medium · `aH` agy high. Họ model: Google 2, Meta 1, Anthropic 1. Đề kiểm: `TASK-B-review.md`.

### K. Kết quả kiểm nguồn (K1–K10)

| Mã | Kết luận đồng thuận | Số người kiểm đồng ý | Sửa trong bản gộp |
|---|---|---|---|
| K1 Audio2Tool | **Đúng**: câu "end-to-end SpeechLMs do not yet consistently outperform strong ASR–LLM pipelines" và số 87.9 / 79.5 | 4/4 | Bỏ nhãn "chưa kiểm" |
| K2 Confetti | **Đúng** (62.2 / 60.4 / 58.9). Nhưng **cascade trong bài dùng GPT-4o-Transcribe (API đóng)** (sM) | 4/4 | Không dùng 58.9 làm mốc cho cascade offline |
| K3 BFCL Audio | **Đúng** ("~10–20% drop"; hệ đầu-cuối tụt nhiều hơn) | 4/4 | Bỏ "chưa kiểm" |
| K4 VoiceAgentBench | **Đúng ở v1** (52.69). Bản v3 (02/2026) đổi thành 56.26 (Mu, sM) | 4/4 | Luôn ghi phiên bản khi trích |
| K5 "18–24% WER nhờ hotword" | **Không có trong nguồn được gán** | 4/4 | **Xóa.** Số thật gần nhất là R-WER (từ hiếm), không phải WER tổng (GT: TCPGen giảm 13–16% R-WER trên SLURP; sM: 2306.01942 giảm khoảng 28–40% R-WER; hai bài khác nhau, chưa đối chiếu) |
| K6 "~75% prompt, +12%" | **Bịa** | 4/4 | **Xóa** |
| K7 tác giả BFCL | **Bản gộp đoán sai.** OpenReview và ICML 2025 cùng thứ tự (Patil đứng đầu); thứ tự Yan đứng đầu đến từ blog/trang dự án BFCL năm 2024 | 3/4 (GT, sM, aH; Mu dẫn qua trích dẫn gián tiếp) | Sửa lời giải thích |
| K8 tham số | **1.55B + 4.0B = 5.55B < 6B, LLM 4.0B < 5B: hợp lệ.** GT (bước 2) loại là sai số học. Dư địa còn **0.45B**: mọi mô-đun có trọng số thêm vào (VAD, reranker, bộ phân loại) đều cộng vào (sM). Voxtral-Mini tổng 4.7B, **không hỗ trợ tiếng Việt** (sM). Phi-4-MM tổng 5.6B, LLM 3.8B. Qwen2.5-Omni-3B tổng khoảng 5.5–6B, license **qwen-research (phi thương mại)** | 4/4 | Khôi phục cấu hình; ghi dư địa và các cảnh báo |
| K9 Octopus / TinyAgent | Octopus gắn mỗi hàm một token cố định: **đúng**. TinyAgent dùng bộ phân loại 16 nhãn cố định: đúng về kiến trúc; câu "không thêm tool được" là **suy ra**, bài không nói thẳng | 4/4 | Ghi "suy ra từ kiến trúc" |
| K10 license / ngày | PhoWhisper BSD-3-Clause (card HF; sM thấy trang GitHub hiện Apache-2.0, có mâu thuẫn); Voxtral 15/07/2025, Apache-2.0 | 4/4 | Ghi cả hai license của PhoWhisper, cần chọn một khi lập hồ sơ |

**Sửa phần "Bằng chứng L0" của bản 1** (sM chỉ ra, đã kiểm lại với bảng của Audio2Tool qua 3 người kiểm):
- Câu cũ "tất cả đều là model lớn hơn ngân sách" là **sai một phần**: Audio2Tool có cascade Whisper-v3 + Qwen3-4B, **nằm trong ngân sách**. Tier-1 đạt 72.9, so với 80.2 khi LLM đọc transcript gốc, tức mất khoảng 7.3 điểm do ASR. Confetti có Phi-4-MM 5.6B, cũng trong ngân sách, chỉ đạt 23.3.
- Bản 1 nghiêng về cascade, nhưng **bằng chứng thực ra trái chiều**: trong Audio2Tool, Qwen2.5-Omni-7B hơn Whisper + Qwen3-8B ở 7/8 tier; VoiceAgentBench và BFCL Audio thì nghiêng về cascade. Mọi số đo đều zero-shot, tiếng Anh, giọng TTS. **Chưa kết luận được L0.1.**

### L0 bản 2

| Chiều | Lựa chọn sau khi sửa | Thay đổi so với bản 1 (người kiểm đề xuất) |
|---|---|---|
| **L0.1 Âm thanh đi qua dạng gì** | 1-best cascade · N-best/lattice vào LLM (gộp với "khối sửa lỗi ASR riêng") · trung gian âm vị (tiếng Việt chen tiếng Anh) · nhúng liên tục, một hoặc **nhiều encoder** · token rời rạc · lai transcript + audio · khung ngữ nghĩa trực tiếp từ audio · **lịch sử: audio mọi lượt, hay văn bản/trạng thái cho lượt cũ + audio lượt cuối** | Chuyển đi: "hợp nhất nhiều hệ" → trục 9 (GT, sM); "bộ kiểm đối chiếu audio" → trục 7 (GT, sM); "tự phiên âm rồi hành động trong một lượt" → trục 5 (GT); "truy hồi thực thể từ audio" → trục 12 (sM). Thêm "nhiều encoder" (GT) và "lịch sử bất đối xứng" (GT) |
| **L0.2 Sinh hành động theo thời gian** | một lần cả chuỗi · vòng kín ReAct · kế hoạch DAG có biến giữ chỗ · DAG theo chặng + lập lại kế hoạch · code làm hành động · **planner + executor tách hai model** · mô phỏng trạng thái nội bộ trước khi gọi Env · **dự đoán tập call song song + executor lập thứ tự (L0.2-h, thêm 03/11, đã duyệt 03/11 (người dùng))** | "Hai LLM planner/executor" chuyển từ L0.3 sang (sM). "Tìm kiếm cây trong model" đổi thành "mô phỏng trạng thái nội bộ"; phần tìm kiếm nhiều nhánh khi sinh token chuyển về trục 5 (GT) |
| **L0.3 Phân rã mô-đun** | một model đa phương thức · chuỗi model tuần tự (ASR → [sửa lỗi] → LLM) · router + chuyên gia LoRA theo app (nhãn **tool lạ: rủi ro cao**) | Bỏ "retriever + bộ sinh" (trùng L0.5) và "model + khối tất định" (hệ nào cũng có; thuộc trục 4, 7, 12) (GT) |
| **L0.4 Vị trí đặt quyết định làm / hỏi / `[]`** | trong vòng lặp agent (`ask` là một tool) · hai tầng: cổng chặn sớm cho `[]` + vòng lặp cho làm/hỏi · kiểm sau khi sinh | Chỉ giữ **vị trí**; chính sách và ngưỡng chuyển về trục 11 (GT, sM). Bỏ "luôn gọi tool" (GT). Ghi chú: cổng chặn trước không xử lý được trường hợp "làm một phần rồi hỏi" (GT). aH đề xuất gộp hẳn vào L0.3: thiểu số, ghi lại |
| **L0.5 Tri thức về tool nằm ở đâu** | trong trọng số (token chức năng, nhãn **tool lạ: rủi ro cao**) · trong prompt (đọc schema) · lai: embedding cho tool + nạp schema khi cần (ToolkenGPT) | Cách **chọn tập con** (top-k, phân cấp, bộ phân loại đa nhãn, DTDR) chuyển về L1 trục "dựng ngữ cảnh" (sM). Thêm ToolkenGPT (GT) |

Phụ thuộc cần ghi rõ: cách lấy ID kiểu đọc-rồi-ghi (trục 12) đòi L0.2 phải là vòng kín hoặc DAG có biến giữ chỗ (GT, sM).

### L1 bản 2

| # | Trục | Thay đổi |
|---|---|---|
| 1 | Dữ liệu | thêm họ phương pháp: tổng hợp từ dưới lên, neo vào thực thể Env (GT) |
| 2 | Model nền / kiến trúc | — |
| 3 | Huấn luyện | tách trong trục: **chế độ** (đông lạnh / SFT-LoRA / RL với sandbox: đắt để đổi) và **thuật toán/thưởng** (rẻ) (GT, Mu) |
| **4a** | **Tiền xử lý audio/ASR** (VAD, contextual biasing từ hồ sơ và catalog, khử nhiễu, tách người nói chính, chặn ASR ảo giác trên đoạn không có lời) | **tách từ trục 4 cũ** (sM). Khử nhiễu và lọc ý định của giọng nền: GT, sM (Audio2Tool Tier 6, 8). GT đề xuất contextual biasing là một chiều L0 (nhận dạng có định hướng bởi catalog): thiểu số, ghi lại |
| **4b** | **Dựng ngữ cảnh văn bản** (catalog, chọn tập con tool, lịch sử, few-shot, ngân sách 16K) | tách từ trục 4 cũ; nhận thêm phần chọn tool từ L0.5 và ngân sách context (Mu) |
| 5 | Tính toán lúc inference (decode ràng buộc, **định dạng đầu ra**, suy luận trước khi gọi, nhiều ứng viên **tất định**) | định dạng đầu ra chuyển từ trục 4 sang (GT); ghi rõ nhiều ứng viên chỉ được dùng beam hoặc đa prompt có greedy (GT) |
| 6 | Điều phối với Env: **số, thứ tự, phụ thuộc call; xử lý phản hồi hợp lệ của Env**; khai báo tác dụng phụ đọc/ghi | phân ranh giới với trục 7 (GT, sM); thêm "khai báo tác dụng phụ" (GT) |
| 7 | Kiểm tra **trước khi** gọi Env (schema, kiểu, `x-one-of`, ID `x-ref` có tồn tại) | call bị từ chối vẫn tính là call thừa, nên phải chặn trước (GT) |
| 8 | Hiệu năng / nén | thêm họ: giải mã song song có chung KV cache (GT) |
| 9 | Ensemble / merge | nhận "hợp nhất nhiều hệ" từ L0.1 |
| 11 | Chính sách hành vi: ngưỡng, hiệu chỉnh, nội dung `ask` | chỉ còn chính sách; vị trí đặt quyết định nằm ở L0.4 |
| 12 | Điền và neo đối số: nguồn và chuẩn hóa giá trị | ranh giới: 6 = điều phối, 7 = kiểm hợp lệ, 12 = giá trị |
| ~~10~~ | ~~Đóng gói và tái lập~~ | **Chuyển sang tầng meta/ràng buộc** (Mu, sM, aH; GT chuyển phần pass^k). Lý do: đó là ràng buộc bắt buộc, không phải lựa chọn phương pháp. Ghi chú của phiên điều phối: Docker hỏng thì mọi mẫu bị 0, nên vẫn **chạm** số hạng "mẫu bị 0 vì lỗi"; nhưng không có nhiều cách làm để chọn giữa, nên để ở tầng ràng buộc là hợp lý |

**Nhãn cắt ngang:**
- **"tool lạ"**: mở rộng lên cả L0.3, L0.5, trục 5 và trục 12 (GT).
- **"tiếng Việt chen tiếng Anh"**: *đề xuất của phiên điều phối*. Mu và GT đề xuất thành trục, nhưng phương pháp của nó rải ở trục 2, 3, 4a, 12, nên áp cùng quy tắc như "tool lạ".

**Tầng meta:** validation phải tách theo app để mô phỏng tool lạ; chấm cả điểm chuẩn (hash × F1) lẫn tie-break và latency p99 (GT, sM); thêm Docker, tái lập và pass^k.

**Chuyển xuống L2, không thành trục** (ghi lại để không mất): RL gán điểm theo từng hành động (EGPO, GT) → trục 3; thiên lệch xác suất slot + TCPGen cho slot chưa thấy (GT) → trục 4a/12; grammar động sinh từ catalog (aH) → trục 5; "chỉ hỏi" (Mu) → trục 11; theo dõi trạng thái Env (aH) → trục 6 (lưu ý: chỉ được bù bằng call mới, không được reset); thực thi sớm khi audio đang chạy (aH) → trục 8, có thể không áp dụng vì bài chạy offline.

### Đã loại / chưa rõ (thêm theo sM)
| Mục | Trạng thái |
|---|---|
| Qwen3-Omni-30B-A3B, Qwen2.5-Omni-7B, Kimi-Audio-7B và các model ≥ 7B | Loại (vượt ngân sách) |
| Qwen2.5-Omni-3B | **Chưa rõ**: tổng khoảng 5.5–6B, sát trần; license qwen-research (phi thương mại) |
| Voxtral-Mini-3B | Qua ngân sách (4.7B), nhưng **không hỗ trợ tiếng Việt** chính thức |
| Pseudo-label audio của tập public_test | Loại (A1-R3, mệnh đề chính). sM nói đúng một điểm: audio công khai **ngoài** tập test thì không bị cấm, và thuộc trục 1 |

## 6. Nối A → B

Nối ở **mức chiều L0 / trục L1**, vì L2/L3 (họ và phương pháp cụ thể) chưa dựng. Mỗi dòng: trục B ← các sự thật A trỏ tới nó, và **cách tận dụng** rút từ chính câu chữ của mục A.
Mã: A1 dùng mã gốc (`A1-final.md`); A2 dùng tiền tố `A2-` (`A2-v2.md`; mục lỗi dev291 E1–E7 ghi là `A2-E…` để không trùng mã E của A1).

### L0: cách đặt bài toán

| Chiều | Sự thật A trỏ tới | Cách tận dụng |
|---|---|---|
| L0.1 Âm thanh đi qua dạng gì | R15, D3, D5, E13; A2-I1, A2-I2, A2-E7 | Template không bắt buộc cascade nên L0.1 còn mở. Lịch sử ở public chỉ có audio, tổng audio tới 83 giây, nên ASR toàn bộ lịch sử có rủi ro timeout. 31/162 mẫu lỗi không do ASR, nên đổi L0.1 không giải quyết hết lỗi |
| L0.2 Sinh hành động theo thời gian | E1, E2, M15; A2-G3, A2-G1 | Kết quả tool dùng được ở bước sau; không thử-sai trên env. 41% mẫu có call cần 1 bước read → write, 9% cần 2 bước (589 và 126 trên 1434; sửa 02/11); write gần như độc lập, nên vòng lặp ngắn (hoặc kế hoạch DAG nông) là đủ |
| L0.3 Phân rã mô-đun | R13, R5; A2-H3 | Khối luật không tốn tham số. `validate` chỉ bắt lỗi schema, nên cần một khối kiểm ngữ nghĩa riêng (ID có thật, không có khóa lạ) |
| L0.4 Vị trí quyết định làm / hỏi / `[]` | M6, M16, M17; A2-G5, A2-G11, A2-G12 | 36% mẫu có `ask` đã write trước, nên cổng chặn trước không đủ: quyết định hỏi phải nằm trong vòng lặp. Cổng `[]` dùng được tín hiệu lịch sử và số tool được cài |
| L0.5 Tri thức tool nằm ở đâu | D4, E3, E16; A2-I3, A2-I5 | 34 tool lạ, 13 trong đó không giống tool train nào, nên tri thức "trong trọng số" thất bại với tool lạ. Đọc schema trong prompt là bắt buộc (nhãn "tool lạ") |

### L1: trục

| Trục | Sự thật A trỏ tới | Cách tận dụng |
|---|---|---|
| 1 Dữ liệu | D1, D1b, D6, D7, D8, R1, R2, R3 (cấm), A2-H9, A2-G9, A2-G10, A2-I3 | Có `audio_text`, `tool_results` để giám sát theo bước. Augment bằng cách gỡ app. Lọc synthetic bằng replay. Teacher có thể là API. Dùng catalog public không nhãn để sinh dữ liệu cho tool lạ. Không có lối tắt khuôn câu. Cấu trúc gold có đuôi dài, nên dữ liệu phải phủ rộng |
| 2 Model nền | R5, R8, R10, R4, D5; A2-I1 | Ngân sách 6B (còn dư khoảng 0.45B với cấu hình hiện tại). License và ngày phát hành bắt buộc. ASR phải chịu được tiếng Anh chen và audio dài |
| 3 Huấn luyện | D1b, M7, E14; A2-H9 | RL với thưởng là **bộ chấm chính thức** trên env train (tất định). Ưu tiên lỗi theo số mẫu. Không dùng `final_state` làm hash |
| 4a Tiền xử lý audio/ASR | D3, D5, D6, E13; A2-I1, A2-I2, A2-I6, A2-E7 | Mỗi lượt lịch sử một file; public không có transcript lịch sử; cần ngân sách thời gian cho ASR lịch sử (cắt lượt cũ, chạy song song) |
| 4b Dựng ngữ cảnh văn bản | E3, E4, E8, E12, E13, R4; A2-G2, A2-I5 | Lọc tool theo `installed_apps`. 25% ID có sẵn trong lịch sử trợ lý, nên đưa lịch sử vào ngữ cảnh. Dựng đồ thị read → write từ `x-ref`. Ngân sách 16K |
| 5 Tính toán lúc inference | E16, M20, R11, R12 (cấm); A2-H4, A2-H6 | Decode ràng buộc theo JSON Schema để **không bao giờ sinh khóa lạ** (khóa lạ đổi hash 44%) và giờ đúng hai dạng của gold. Không suy luận dài. Beam/N-best tất định được; sampling bị cấm |
| 6 Điều phối với Env | M1, M3, M5, M12, M13, M14, M15, E7, E10, E11; A2-G1, A2-G2, A2-G4, A2-H7, A2-H8 | Read: 59% nuôi call sau, 22% để quyết định có điều kiện, nên chính sách read phải học được. 75% ID chỉ có qua read. **Khử trùng write theo loại tool** (32/84 tool lặp là đổi hash). **Giữ thứ tự cho write cùng tool** (đảo đổi hash 34%) |
| 7 Kiểm trước khi gọi | M2, E6, E17; A2-H2, A2-H3, A2-H4 | `validate` miễn phí (không đổi log, không đổi hash) nhưng chỉ bắt lỗi schema. Phải tự kiểm: ID có trong kết quả read hay lịch sử, không có khóa ngoài schema |
| 8 Hiệu năng / nén | R6a, R6b, R9, M9; A2-I1 | Audio tới 83 giây mỗi mẫu là rủi ro lớn nhất về thời gian; watchdog; tie-break theo thời gian |
| 9 Ensemble / merge | R11 | Chỉ có một mục A trỏ tới: A không cung cấp đòn bẩy riêng cho ensemble |
| 11 Chính sách hành vi | M6, M8, M16, M17; A2-G5, A2-G11, A2-G12 | `ask` luôn 1 tham số, luôn là call cuối; tham số hỏi thường là required đầu tiên (48%), 36% không thuộc required. Mẫu không có lịch sử rỗng nhiều gấp đôi (11% so với 5%). Ít tool được cài thì dễ rỗng hơn |
| 12 Điền và neo đối số | M4, M10, M11, M18, M19, E8, E9, E12, E14; A2-H5, A2-H6, A2-G2, A2-G6, A2-G7, A2-G8 | Giờ phải đúng từng ký tự (bỏ giây là đổi hash 100%). Fuzzy không vào hash, và 88% lấy được từ đúng nguồn (lời nói, kết quả tool, ngữ cảnh), nên chọn nguồn quan trọng hơn viết lại. `x-one-of`: có ID thì dùng nhóm ID. Tham số tùy chọn gold hiếm khi điền |

### Tầng meta
| Nội dung | Sự thật A trỏ tới |
|---|---|
| Nộp bài, Docker, tái lập | S1–S8, R7, R14, E5, E15 |
| Validation / đo lường | S8, M7; A2-G10 (chia dev theo chữ ký cấu trúc), A2-E1…E6 (phân rã lỗi dev291), A2-H1; meta "proxy lạc quan → dev giữ lại theo app" (đã có: fold lớn, gate 453 #208) |

### Tự kiểm
- **Đủ:** mọi mã của A1 (69 mục) và A2 bản 2 (H1–H9, G1–G12, I1–I6, E1–E7) đều xuất hiện ít nhất một lần trong bảng trên. Đã đối chiếu từng mã khi lập bảng.
- **Trục ít đòn bẩy từ A:** trục 9 (ensemble), chỉ R11; trục 2 (model nền) chủ yếu là ràng buộc. Nghĩa là quyết định ở hai trục này phải dựa vào bằng chứng của B (tài liệu, thí nghiệm), không dựa vào đặc tả hay dữ liệu.
- **Trục nhiều đòn bẩy nhất:** 6 (điều phối), 12 (điền đối số), 11 (chính sách hành vi), 7 (kiểm trước khi gọi). Cả bốn đều chạm hash hoặc M trực tiếp, và khớp với nhóm mất điểm lớn nhất ở dev291 ("hash sai dù có call khớp" 21%).
- **Đúng:** mỗi liên kết lấy từ cột "quyết định bị ảnh hưởng" của chính mục A; không thêm suy luận mới.
- **Giới hạn:** bảng trên nối ở mức trục. Nối xuống họ (L2) nằm ở mục 7, xuống phương pháp (L3) nằm ở mục 8 và `decision-map-l3.md`.

## 7. B: L2 họ phương pháp (bản 3, đã duyệt 29/10, giữ 7.11)

Phạm vi: trục 6, 7, 11, 12 và chiều L0.1, L0.2, L0.5 (ưu tiên đã duyệt). Quy trình 4 bước:
1. phiên đề xuất 60 họ;
2. 6 bản làm mù: Gemini Flash, Claude 4.6, Muse, Gemini Deep Research, Gemini Task (2 bản);
3. gộp;
4. 6 người kiểm chéo: Gemini Flash, Claude 4.6, DeepSeek, Muse, Gemini Deep Research, Gemini Task. Bản Gemini Task kiểm một bản mà nó tự dựng lại, nên chỉ nhận những ý có người khác cùng nêu.

Cột "Mã A" là chỗ nối A → L2. Mã còn trống (6.12, 7.10, 11.3, 11.4, 11.13, 11.14, 12.13) là mã đã chuyển đi hoặc bỏ; không đánh số lại để truy ngược được.


Cột "Chạm" dùng tên số hạng theo tiêu chí đã chốt: hash, M (số call khớp), U (số call thừa), |G| (số call gold), quá giờ/lỗi, tie-break; thêm "gold rỗng" cho mẫu có gold `[]`. Cột "Nguồn" đếm trên 7 bản (C + 6 bản mù); `*` = mục ở phần "Thiếu trong khung"; `+r…` = do người kiểm thêm, không tính vào số nguồn.

#### Trục 6: Điều phối với Env (17 họ, thêm 6.17 ngày 03/11)
| Mã | Họ | Chạm | Mã A | Luật BTC | Nguồn |
|---|---|---|---|---|---|
| 6.1 | Read bắt buộc trước write có `x-ref` (đồ thị read → write dựng từ catalog) | hash, M | E7, E8, A2-G2, A2-G4 | có | 7 |
| 6.2 | Read có điều kiện, kể cả khác app, để rẽ nhánh | M, U, hash | M5, E11, A2-G1, A2-H2 | có | 6: C, GD, GK, GT, aF, aS |
| 6.3 | Đọc tối thiểu; cache read; gọi trước các read không tác dụng phụ; lập lịch theo chi phí | U, tie-break | M12, M13, A2-G1, A2-H2 | có (read vẫn phải nộp, E6) | 6: C, GD, GK, GT, Mu, aF |
| 6.4 | Khử trùng write theo loại tác dụng phụ (gồm phân loại tool tạo mới / đặt trạng thái) | hash, U | M12, A2-H7 | có | 7 |
| 6.5 | Giữ thứ tự write cùng tool; sắp xếp tô-pô | hash | M3, A2-H8 | có | 7 |
| 6.6 | Mở rộng theo tập: mỗi đối tượng một call; biến thể: phép hiệu tập | M, \|G\|, hash | E10, A2-G1 | có | 4: C, GD, GK, GT |
| 6.7 | Bỏ write vô tác dụng khi đối tượng đã ở trạng thái đích | U, hash | E11, M14, A2-H7 | có; phụ thuộc phép thử E11 | 4: C, GD, GK, GT |
| 6.8 | `ok:false`: sửa đối số rồi gọi lại theo ngưỡng kỳ vọng; biến thể: gọi tool thay thế | hash, U | M15, M13, E6, A2-H1 | có (call lỗi vẫn nộp, E6) | 7 |
| 6.9 | Read hợp lệ nhưng rỗng / nhiều bản ghi | hash, M | M16, E10 | có | 3: C, Mu*, GT* |
| 6.10 | Trần số bước và token tĩnh | quá giờ, tie-break | R7, R9, A2-G3, A2-I1 | có; dừng theo đồng hồ thật thì không tất định (R7) | 4: C, GD, GK, Mu |
| 6.11a | Theo dõi trạng thái Env trong mẫu | hash, U | E2, A2-H7 | có (chỉ trong bộ nhớ, không reset) | 3: C, Mu, aS* |
| 6.11b | Dựng lại trạng thái từ lịch sử đã áp, trước lượt cuối | hash, U | E4, A2-G2, A2-H7 | có | 1: GD* |
| 6.13 | Chọn đúng tool chuẩn khi nhiều tool cho cùng hiệu ứng | M | M14, A2-G10 | có | 1: GT |
| 6.14 | Call bù khi chuỗi write lỗi giữa chừng | hash | E2, E6, A2-H7 | có, nếu chỉ dùng call mới; không áp được cho tool tạo mới | 2: aF, GK* |
| 6.15 | Gọi theo lô các call độc lập trong một lượt, không chờ LLM | quá giờ, tie-break | E1, M9, A2-G3, A2-I1 | có | 2: C, Mu (+rD, rF, rDR) |
| 6.16 | Phân rã câu nhiều ý thành nhánh độc lập | hash, M, \|G\| | M16, M17, A2-G5 | có | 1: C (+rDR) |
| 6.17 | Planner biểu tượng, phân cấp và solver ràng buộc: tổng hợp kế hoạch từ mục tiêu và action model bằng PDDL/STRIPS, tìm kiếm trên biến hữu hạn, HTN hoặc SMT/OMT; LLM chỉ dịch yêu cầu thành mục tiêu có kiểu | hash, M, U, quá giờ/lỗi | M1, M3, M12, M14, E1, E2, E6, E7, E19, D4, R5, R7, R9, R14, A2-G2, A2-G3 | có (planner cục bộ; trạng thái chỉ từ context/history và tool hợp lệ; không nhân bản Env; model dịch phải đúng ngân sách, offline và tất định; giới hạn tìm kiếm tĩnh) | 0 (+dò ngoài khung 03/11); đã duyệt 03/11 (người dùng) |

#### Trục 7: Kiểm trước khi gọi Env (12 họ)
| Mã | Họ | Chạm | Mã A | Luật BTC | Nguồn |
|---|---|---|---|---|---|
| 7.1 | `validate` của SDK trước mỗi call | U | M2, E17, A2-H2, A2-H3 | có; SDK ở test có thể khác (E5) | 7 |
| 7.2 | Kiểm JSON Schema phía client (không chạm env) | U | E16, R13, A2-H3 | có | 2: Mu, aF |
| 7.3 | Cấm khóa ngoài schema | hash | A2-H3, A2-H4 | có | 7 |
| 7.4 | ID `x-ref` thuộc tập ID đã thấy | U, M | E7, E17, A2-H3, A2-G2 | có | 7 |
| 7.5 | `x-one-of` và phụ thuộc chéo giữa các trường | U | E9, A2-H3, A2-G8 | có | 7 |
| 7.6 | Định dạng (giờ, đơn vị) bằng regex; biên số và độ dài | hash, M | M19, A2-H5, A2-H6 | có; chưa đo `validate` có bắt biên không | 5: C, GD, GK, GT, aS |
| 7.7 | Đối chiếu giá trị với nguồn văn bản (chặn giá trị bịa) | M, hash | M18, M19, E12, A2-G6, A2-G7 | có | 4: GD, GK, GT, Mu |
| 7.8 | Verifier bằng model (một lượt LLM thứ hai) | M, U | E6 | có, nếu trong ngân sách R5 và giải mã greedy (R11) | 2: C, Mu |
| 7.9 | Đối chiếu giá trị với audio / âm vị | M | D5, A2-E6 | có, nếu trong ngân sách R5 | 2: C, GD |
| 7.11 | Tên tool thuộc `installed_apps` | U | E3, M2 | có | 1: C. **Còn mở** |
| 7.12 | Nhất quán giữa các call, giữa các tham số; tiền điều kiện trên trạng thái đã đọc | hash, M | M1, M19, A2-H7 | có | 1: Mu* (+rM, rDR) |
| 7.13 | Nhầm chữ ký giữa các tool cùng app | M, hash | M14 | có | 0 (+rDR) |

#### Trục 11: Chính sách hành vi (13 họ)
| Mã | Họ | Chạm | Mã A | Luật BTC | Nguồn |
|---|---|---|---|---|---|
| 11.1 | Cổng `[]` theo đặc trưng `installed_apps` + có lịch sử hay không | gold rỗng, U | M6, M17, A2-G11, A2-G12 | có | 7 |
| 11.2 | Ngoài phạm vi theo khoảng cách nhúng / điểm truy hồi | gold rỗng | M6, D4 | có, nếu bộ nhúng trong ngân sách R5 | 2: C, GD |
| 11.5 | Quyết định theo kỳ vọng điểm (MBR) | gold rỗng, M, U | M6, M7, M13 | có, chỉ với ứng viên tất định (R12) | 5: C, GD, GK, GT, Mu |
| 11.6 | Hiệu chỉnh độ tin cậy và ngưỡng; biến thể: ngưỡng riêng cho `[]` / ask, ngưỡng cho từng call, tín hiệu ngập ngừng | gold rỗng, U | M6, M13, A2-G11 | có (biến đổi tất định) | 6: C, GD, GK, Mu, aF, aS |
| 11.7 | Chọn tham số để hỏi theo thứ tự schema; biến thể: yêu cầu nhiều ý | M | M8, A2-G5 | có | 7 |
| 11.8 | Làm phần đủ thông tin trước, hỏi sau | hash, M | M16, A2-G5 | có | 7 |
| 11.9 | Tra trước khi hỏi | M, U | M16, E12, A2-G2 | có | 4: C, GK, Mu, aF |
| 11.10 | Hỏi khi thực thể mơ hồ | M, hash | E10, M16 | có | 3: C, Mu, GD |
| 11.11 | Chuyển write bị chặn sang `ask` | hash, U | M16, A2-H3 | có | 2: C, GD |
| 11.12 | Giảm thiên lệch "không từ chối" do decode ràng buộc | gold rỗng | M6, E16 | có | 1: GK |
| 11.15 | LLM tự nhận biết có cần tool hay không | gold rỗng, U | M6, M17 | có | 0 (+rD) |
| 11.16 | Bất định theo từng tham số + EVPI để chọn ask / `[]` / làm | M, gold rỗng | M6, M8, M16, A2-G5 | có, tất định | 2: GT, GK (+rF, rDR) |
| 11.17 | Câu nhiều ý có một vế ngoài phạm vi: làm vế trong phạm vi hay trả `[]` | gold rỗng, hash | M17, M6 | có; phụ thuộc phép thử M17 | 0 (+rDR) |

#### Trục 12: Điền và neo đối số (17 họ)
| Mã | Họ | Chạm | Mã A | Luật BTC | Nguồn |
|---|---|---|---|---|---|
| 12.1 | ID từ kết quả read | hash, M | E7, E8, A2-G2 | có | 7 |
| 12.2 | ID từ lịch sử trợ lý | hash, M | E4, A2-G2 | có | 6: C, GD, GK, GT, Mu, aS |
| 12.3 | Liên kết thực thể: tên nói → bản ghi (chuỗi / âm vị / embedding; không phân biệt dấu thanh) | M, hash | D5, E10, A2-E6 | có | 6: C, GD, GK, GT, Mu, aF |
| 12.4 | Truy hồi thực thể từ audio | M | D5, A2-G6 | có, nếu trong ngân sách R5 | 3: C, GD, Mu |
| 12.5 | Fuzzy: chép span từ nhiều nguồn | M | M4, M10, A2-G6 | có | 7 |
| 12.6 | Fuzzy: rút gọn, cắt hư từ ở biên span | M | M10, M11 | có | 1: C (+rD, rF, rDR) |
| 12.7 | Thời gian bằng luật, neo `current_time`, đúng hai định dạng | hash, M | M19, A2-H5, A2-H6 | có | 7 |
| 12.8 | Chuẩn hóa thời gian / số bằng model | hash, M | M19, A2-H6 | có, nếu greedy và trong ngân sách | 2: aS, GD |
| 12.9 | ITN số, tiền bằng luật/WFST; quy đổi đơn vị | M | M19, R13 | có | 6: C, GD, GK, GT, Mu, aF |
| 12.10 | Điền từ ngữ cảnh / hồ sơ; khóa không phụ thuộc tên | M | E12, A2-G6 | có | 6: C, GD, GK, GT, Mu, aS |
| 12.11 | Chỉ điền tham số tùy chọn khi được nhắc | M, hash | M18, A2-G7 | có | 7 |
| 12.12 | `x-one-of`: chọn nhóm ID khi có sẵn | M | E9, A2-G8 | có | 7 |
| 12.14 | Đồng tham chiếu nhiều lượt | M | E4 | có | 2: C, GK |
| 12.15 | Sửa lỗi ASR ở mức giá trị (N-best) | M | D5, A2-E6 | có | 1: C |
| 12.16 | Tính giá trị bằng code: model sinh biểu thức hoặc DSL, engine tất định tính (gồm thời gian hai pha) | hash, M | R13, M19, A2-H6 | có | 3: C, GT, GK* |
| 12.17 | Chọn nguồn khi các nguồn mâu thuẫn | M | M19, A2-G6 | có | 2: Mu*, aF* |
| 12.18 | Người nói tự sửa trong câu | M, hash | D3, M19 | có | 1: GD* |

#### L0.1 Âm thanh đi qua dạng gì
| Lựa chọn | Họ | Chạm | Mã A | Luật BTC | Nguồn |
|---|---|---|---|---|---|
| a. 1-best | Giải mã tất định greedy/beam, tắt temperature fallback · transcript kèm điểm tin cậy mức từ | M, quá giờ | R12, R15, D5, A2-E7 | có (R12: fallback bị cấm) | 7 |
| b. N-best/lattice | N-best vào LLM · sửa lỗi sinh (GER) · LLM sửa 1-best · confusion network | M, hash | D5, R11, A2-E6 | có (beam tất định) | 7 |
| c. Âm vị | ASR hai giai đoạn lấy âm vị làm trung tâm | M | D5, D6 | có, nếu trong ngân sách R5 | 7 (aS*) |
| d. Nhúng liên tục | Một encoder + adapter · nhiều encoder | M, quá giờ | R5, R10, R15, A2-I1 | có, nếu tổng < 6B, license và ngày hợp lệ | 7 |
| e. Token rời rạc | Đơn vị SSL / RVQ / codec | M, quá giờ | R4, R5 | có, nếu trong ngân sách | 7 (aS*) |
| f. Lai | Hai luồng một lượt · hai lượt | M | R5, D5, A2-E7 | có, nếu tái dùng encoder | 6 |
| g. Khung ngữ nghĩa | SLU đầu-cuối intent/slot | M | D4, A2-I3 | có; rủi ro với tool lạ | 6 |
| h. Lịch sử | ASR mọi lượt · bất đối xứng (văn bản/trạng thái cho lượt cũ, audio cho lượt cuối) · chọn lượt cần ASR theo hành vi hội thoại | quá giờ, M | E13, A2-I1, A2-I2, A2-I6, A2-G2 | có | 7 |

Chuyển sang 4a: contextual biasing, TCPGen, gán nhãn ngôn ngữ mức khung, VAD / cắt đoạn. Chuyển sang 8: chạy theo lô, chạy ASR song song với bước sinh.

#### L0.2 Sinh hành động theo thời gian
| Lựa chọn | Họ | Chạm | Mã A | Luật BTC | Nguồn |
|---|---|---|---|---|---|
| a. Một lần cả chuỗi | Sinh cả danh sách trong một lần decode | tie-break, quá giờ; thiếu ID khi cần read | E1, A2-G2, A2-G3 | có | 7 |
| b. ReAct | Không suy nghĩ / suy nghĩ ngắn · tự phản tư | hash, M, quá giờ | E1, M20, R9 | có | 7 |
| c. DAG biến giữ chỗ | Kiểu ReWOO · kiểu LLMCompiler (ứng viên L3: Chain-of-Abstraction) | quá giờ, tie-break, hash | E1, E8, A2-G3 | có | 7 |
| d. DAG theo chặng | Lập lại kế hoạch khi có ngoại lệ · gom read rồi lập lại write/ask | hash, M, \|G\| | E1, M15, M16, A2-G5 | có | 6 |
| e. Code làm hành động | CodeAct / PAL | hash, M | E6, E10 | có; mọi call do code sinh ra đều phải nộp (E6) | 6 |
| f. Planner + executor | Hai model · chung model nền + 2 LoRA | hash, M | R5 | có, nếu tổng < 6B và LLM < 5B | 6 |
| g. Mô phỏng nội bộ | World model / rollout chỉ trong model | hash, U | E2 | có (không đụng env) | 7 |
| h. Dự đoán tập call song song | Kiểu DETR: query học được + nhãn no-call, Hungarian matching loss bất biến hoán vị; executor giải phụ thuộc vào observation, gọi read trước, gắn ID thật rồi xếp thứ tự replay (xem L3 `L0.2-h`) | hash, M, U, gold rỗng, quá giờ/lỗi, tie-break | E1, E6, E7, E8, A2-G2, A2-H8, A2-H9 | có cho cách đặt bài toán (một ToolEnv, nộp mọi call đã thực thi, decode và phá hòa tất định, R4, R5, R7, R9, R10, R14); chưa có phép đo trên LifeMate | 0 (+dò ngoài khung 03/11); đã duyệt 03/11 (người dùng) |

#### L0.5 Tri thức về tool nằm ở đâu
| Lựa chọn | Họ | Chạm | Mã A | Luật BTC | Nguồn |
|---|---|---|---|---|---|
| a. Trong trọng số | Token chức năng · SFT ghi nhớ chữ ký hàm | M | D4, A2-I3 | có; nhãn "tool lạ: rủi ro cao" | 7 |
| b. Trong prompt | Schema đầy đủ (7) · schema rút gọn (C, Mu) · chữ ký hàm kiểu Python/TS (C, GT, GK*) · làm giàu mô tả schema bằng ràng buộc suy ra từ catalog (+rDR) | M, hash, quá giờ | E3, E16, R4, A2-I5 | có (trong 16K, R4) | 7 |
| c. Lai | Embedding tool + nạp schema khi cần · khởi tạo embedding từ mô tả | M | D4, R4, A2-I3 | có | 5 |

Chuyển sang trục 3: huấn luyện ép đọc schema (che tên hàm, xáo thứ tự).

#### Những mục chuyển sang trục khác (để không mất)
| Sang | Mục |
|---|---|
| Trục 1 | Dữ liệu âm (gỡ app → `[]`, ẩn tham số → ask) |
| Trục 3 | Huấn luyện ép đọc schema |
| Trục 4a | Contextual biasing, TCPGen, gán nhãn ngôn ngữ mức khung, VAD / cắt đoạn |
| Trục 4b | Tool RAG, ví dụ phủ định trong prompt |
| Trục 5 | Decode ràng buộc và ràng buộc giá trị khi decode |
| Trục 8 | Chạy theo lô, chạy ASR song song với bước sinh |
| L0.4 | Bộ phân loại hành vi riêng, phần "quyết định trong cùng lần sinh" |

## 7b. B: L2 các phần còn lại (bản 2, đã duyệt 02/11)

Phạm vi: trục 1, 2, 3, 4a, 4b, 5, 8, 9 và L0.3, L0.4. Quy trình 4 bước:
1. phiên đề xuất;
2. làm mù: Claude 4.6, DeepSeek, Gemini Flash, Muse;
3. gộp;
4. kiểm chéo: Muse, DeepSeek.

Nhật ký nhận/bác nằm trong hồ sơ quy trình (`L2b-v2.md`). Cột "Nguồn" đếm trên 5 bản (C + 4 bản mù); `+rM`/`+rD` là họ do người kiểm thêm. Mã còn trống là mã đã gộp hoặc chuyển.


#### Trục 1: Dữ liệu
| Mã | Họ | Chạm | Mã A | Luật BTC | Nguồn |
|---|---|---|---|---|---|
| 1.1 | Tổng hợp call có kiểm chứng nhiều tầng; tổng hợp từ dưới lên theo schema và trạng thái Env | M, hash | D8, D1b, R1, A2-H9 | có (teacher API chỉ khi phát triển, R1) | 5 |
| 1.2 | Sinh dữ liệu cho tool lạ từ catalog public / chỉ từ schema | M, \|G\| | R2, D4, A2-I3 | có (không gán nhãn test, R3) | 4: C, aS, D, aF |
| 1.3 | Dữ liệu âm: gỡ app → `[]` (5 nguồn); che required → ask (2: C, D) | gold rỗng, M | D7, M6, M8, A2-G12 | có | 5 |
| 1.4 | TTS đa giọng, ba miền, trộn nhiễu và ý định nền (gồm 4a.8 cũ) | M | D3, D6 | có (TTS chỉ khi phát triển) | 5 |
| 1.5 | Lời nói tự nhiên: chen tiếng Anh, tự sửa, back-translation | M | D5, D3 | có | 4: C, D, aF, Mu |
| 1.6 | Lọc synthetic bằng replay qua ToolEnv train | hash, M | D8, D1b, A2-H9 | có | 5 |
| 1.7 | Cân bằng dữ liệu theo chữ ký cấu trúc gold | M | A2-G10 | có | 2: C, D |
| 1.8 | Quỹ đạo đa bước có observation thật / neo vào thực thể Env (biến thể: graph translation + mDPO, +rD) | hash, M | E1, E7, A2-G1, A2-G3 | có | 2: D, aF |
| 1.9 | Hard-negative mining từ lỗi dev; curriculum theo độ khó | M, hash | A2-E1, A2-E6 | có | 2: D, Mu |
| 1.10 | Sinh dữ liệu bằng teacher API (xem 3.8 cho chưng cất trọng số) | M | R1, D1 | có (chỉ khi phát triển) | 3: aS, D, Mu |
| 1.11 | Audio công khai ngoài tập test | M | R3 | có | 1: C |
| 1.12 | Đa dạng hóa khuôn câu nói | M | A2-G9 | có | 1: Mu |
| 1.13 | Mẫu hỏi thiếu cho nhóm `x-one-of` (tham số hỏi không thuộc required) | M | A2-G5, M8 | có | 0 (+rM) |
| 1.14 | Dữ liệu đối kháng gần-đúng cho cổng `[]` | gold rỗng | M6, M17 | có | 0 (+rM) |
| 1.15 | Gán nhãn yếu / data programming: nhiều labeling function có quyền bỏ phiếu trắng, học độ tin cậy và tương quan để hợp nhất nhãn xung đột, tạo nhãn xác suất mở rộng train | M, U, hash, gold rỗng | D1, D4, D7, D8, R3, R5, R7, R14, A2-G5, A2-G12 | có (chỉ tạo nhãn cho dữ liệu phát triển hợp lệ; cấm gán nhãn public/private test để train hoặc tune theo R3; mô hình nộp phải thỏa R5, R7, R14) | 0 (+dò ngoài khung 03/11); đã duyệt 03/11 (người dùng) |

#### Trục 2: Model nền / kiến trúc
| Mã | Họ | Chạm | Mã A | Luật BTC | Nguồn |
|---|---|---|---|---|---|
| 2.1 | ASR encoder-decoder tiếng Việt / đa ngữ (họ Whisper, PhoWhisper) | M, quá giờ | D5, R5, R10, R12 | có, nếu tắt temperature fallback (R12) | 5 |
| 2.2 | ASR CTC / transducer (ChunkFormer, Zipformer) | M, quá giờ | R5, R10 | có, nếu license phù hợp | 2: C, Mu (+rD) |
| 2.3 | LLM nhỏ đa dụng (≤ 4B) | M, hash | R5, R4, R10 | có (LLM < 5B) | 5 |
| 2.4 | LLM có sẵn template tool-call / chuyên function-calling | M | E16, D4, R10 | có, nếu license phù hợp | 3: C, D, Mu |
| 2.5 | Audio-LLM đầu-cuối ≤ 6B | M, quá giờ | R5, R8, R15 | chưa rõ (sát trần; license) | 5 |
| 2.6 | Encoder đông lạnh + projector (kiểu Ultravox) | M | R5, R15 | có | 2: D, Mu |
| 2.7 | MoE thưa trong ngân sách | M | R5 | chưa rõ (cách đếm tham số MoE, R5) | 1: D |
| 2.8 | Tokenizer / backbone đa ngữ hoặc tiếng Việt; tiếp tục pretrain tiếng Việt (+rM) | M | D5 | có | 2: C, D |
| 2.10 | ASR siêu nhẹ ngoài họ Whisper (Moonshine) | quá giờ | R5, R10 | chưa rõ (hỗ trợ tiếng Việt) | 1: Mu (+rD) |
| 2.11 | NLU văn bản nhỏ không sinh tự do: encoder phân loại intent, gán nhãn slot hoặc khớp schema/template; compiler/policy tất định chuyển khung sang tool call, cập nhật theo kết quả read | hash, M, U, gold rỗng, quá giờ/lỗi, tie-break | M1, M6, M19, M20, E1, E3, E7, E16, D4, R5, R10, R11, R13, R14, A2-G2, A2-G9, A2-I3 | có (kiến trúc được phép; phải kiểm license, tổng tham số, thời gian và tất định của toàn pipeline theo R5, R9–R14) | 0 (+dò ngoài khung 03/11); đã duyệt 03/11 (người dùng) |
| — | **Ràng buộc** (không phải họ): ngân sách tổng < 6B, LLM < 5B; mọi mô-đun có trọng số đều tính vào (2.9 cũ) | | R5 | | |

#### Trục 3: Huấn luyện
| Mã | Họ | Chạm | Mã A | Luật BTC | Nguồn |
|---|---|---|---|---|---|
| 3.1 | Đông lạnh, chỉ prompt / few-shot | M | R5, D4, A2-G10 | có | 4: aS, D, aF, C |
| 3.2a | SFT đầy đủ trên gold train | M, hash | D1, A2-H9 | có | 2: D, C |
| 3.2b | LoRA / QLoRA | M, hash | D1, R5 | có | 5 |
| 3.3 | SFT có mặt nạ theo lượt / trace đa lượt có observation | M | D1, E1, A2-G3 | có | 2: aF, Mu |
| 3.4 | RL trong sandbox, thưởng = bộ chấm chính thức (GRPO, thưởng nhị phân kiểu Tool-N1) | hash, M, U | D1b, M1, M7, A2-H9 | có (RL chỉ trên train) | 5 |
| 3.5 | Thiết kế thưởng: theo bước; F1 mềm; tổng hợp hash + call thừa + x-ref; thưởng read trước write; reward model theo bước (PRM, +rD) | hash, M, U | M1, M12, M13, E7, A2-G2 | có | 1: D |
| 3.6 | DPO / tối ưu sở thích trên cặp call chain | M | D1, M13 | có | 4: C, aS, D, Mu |
| 3.7 | Rejection-sampling fine-tuning / STaR | M, hash | D1b, A2-H9 | có (sampling chỉ khi huấn luyện; inference vẫn tất định) | 2: D, aF |
| 3.8 | Chưng cất trọng số teacher → student (gồm teacher = ensemble, 9.6 cũ) | M | R1, D1 | có | 4: C, D, aS, Mu |
| 3.9 | Curriculum theo tier / độ sâu phụ thuộc; guide-assisted starts | M | A2-G3, A2-G10 | có | 2: D, Mu |
| 3.10 | Multi-task ASR + planner; huấn luyện trên đầu ra ASR nhiễu | M | D5, A2-E7 | có | 3: C, D, Mu |
| 3.11 | Đông lạnh encoder, huấn luyện projector + LoRA | M | R5, R15 | có | 3: C, D, Mu |
| 3.12 | Ép đọc schema: che tên hàm, xáo thứ tự | M (tool lạ) | D4, A2-I3 | có | 1: C |
| 3.13 | Tự tiến hóa dữ liệu tool mới | M (tool lạ) | D4, R2, A2-I3 | có | 1: D |
| 3.14 | Fine-tune ASR trên audio train | M | D1, D5, D6 | có | 2: C, Mu |
| 3.15 | RLAIF (thưởng từ model chấm) | M | R1 | có (model chấm chỉ dùng khi huấn luyện) | 0 (+rM) |

#### Trục 4a: Tiền xử lý audio / ASR
| Mã | Họ | Chạm | Mã A | Luật BTC | Nguồn |
|---|---|---|---|---|---|
| 4a.1 | VAD cắt im lặng / cắt đoạn + ghép đoạn (Cut & Merge) | quá giờ | A2-I1, R6a, R9 | có | 5 |
| 4a.2 | Contextual biasing / hotword từ catalog và hồ sơ (decode-time, TCPGen) | M | D5, E12, E8, A2-E6 | có | 5 |
| 4a.3 | Chặn ảo giác ASR trên đoạn không lời (VAD, ngưỡng xác suất / entropy) | M, U | R12, A2-E7 | có | 5 |
| 4a.4a | Khử nhiễu (có hệ số pha trộn α) | M | A2-I1 | có, nếu trong ngân sách R5 | 4: aS, D, aF, Mu |
| 4a.4b | Tách / chọn người nói chính (cả khi không có mẫu giọng, +rM) | M | A2-I1 | có, nếu trong ngân sách R5 | 3: C, D, aF |
| 4a.6 | Cắt / rút gọn lịch sử audio cũ; ASR bất đối xứng theo lượt | quá giờ, M | E13, A2-I1, A2-I2 | có | 5 |
| 4a.7 | Gán nhãn ngôn ngữ mức khung | M | D5 | có | 1: C |
| 4a.9 | Chuẩn hóa âm lượng / AGC | M | — | có | 0 (+rM) |
| 4a.10 | Từ điển phát âm cho từ tiếng Anh đọc theo giọng Việt (G2P) | M | D5 | có | 0 (+rM) |
| 4a.11 | Chọn định dạng đầu ra ASR: thô / đã ITN / có trường cấu trúc | M, hash | M19 | có | 0 (+rM) |
| — | 4a.5 cũ → gộp vào 8.7. 4a.8 cũ → gộp vào 1.4 | | | | |

#### Trục 4b: Dựng ngữ cảnh văn bản
| Mã | Họ | Chạm | Mã A | Luật BTC | Nguồn |
|---|---|---|---|---|---|
| 4b.1 | Lọc cứng tool theo `installed_apps` (**còn mở**: có thể hiển nhiên do E3) | U, gold rỗng | E3 | có | 5 |
| 4b.2a | Truy hồi tool top-k bằng embedding; truy hồi bằng cách sinh tên tool (+rM) | M, U | E3, R4, A2-I3 | có | 5 |
| 4b.2b | Truy hồi phân cấp app → tool → schema | M, U | E3, D4 | có | 2: D, Mu |
| 4b.2c | Truy hồi tool động theo phụ thuộc + hard masking (DTDR) | M, U | E3, E8, A2-G2 | có | 3: aF, Mu (+rD), D |
| 4b.3 | Nén schema; nạp schema theo nhu cầu; alias tiếng Việt; rút gọn schema bằng model (+rM) | M | R4, E16, D5 | có | 3: C, D, Mu |
| 4b.4 | Biểu diễn / nén lịch sử: thành call + kết quả, trạng thái có cấu trúc, tóm tắt nhiều mức | M, hash | E4, R4, A2-G2 | có | 5 |
| 4b.5 | Few-shot động theo chữ ký cấu trúc gold (5 nguồn); ví dụ phủ định (C, chuyển từ 11.4) | M, gold rỗng | A2-G10, M6 | có | 5 |
| 4b.6 | Ngân sách token: phân bổ cứng / động; thứ tự vị trí catalog và lịch sử | quá giờ, M | R4 | có | 5 |
| 4b.7 | Đưa ngữ cảnh người dùng vào prompt | M | E12, M19 | có | 1: C |

#### Trục 5: Tính toán lúc inference
| Mã | Họ | Chạm | Mã A | Luật BTC | Nguồn |
|---|---|---|---|---|---|
| 5.1 | Decode ràng buộc theo JSON Schema; đóng vocabulary tên tool; ép thứ tự khóa | hash, U | E16, A2-H4, E3 | có (R11) | 5 |
| 5.2 | Grammar động sinh từ catalog theo từng mẫu (lai cú pháp + ngữ nghĩa, +rM) | hash, U | E16, E9, A2-H6 | có | 4: C, aS, D, Mu |
| 5.3 | Ràng buộc giá trị bằng regex / FSM (giờ, số) và trie cho ID `x-ref` | hash, M | M19, E7, A2-H5, A2-H6 | có | 3: D, aF, Mu |
| 5.4 | Định dạng đầu ra: JSON / tag / token gốc của model (Hermes) | M | E16, M20 | có | 3: C, D, Mu |
| 5.5 | Suy luận ngắn trước khi gọi / CoT ngắn có kiểm soát | M, quá giờ | M20, R9 | có | 5 |
| 5.6 | Beam / N-best tất định + rerank | M | R11, M13 | có (chỉ beam, R11/R12) | 5 |
| 5.8 | Verifier tất định chấm từng ứng viên; rerank bằng mô phỏng khô nội bộ (9.4 cũ) | M, hash | M13, M14, E2 | có | 2: D, aF |
| 5.9 | Dừng sớm khi đủ call | U, quá giờ | M20, R9 | có | 2: D, Mu |
| 5.11 | Điền giá trị vào khung JSON cố định (JSONformer) | hash, U | E16, A2-H4 | có | 1: Mu |
| 5.12 | Tự sửa lỗi tất định theo vòng lặp (trong model, trước khi gọi env) | M, U | R11, E6 | có | 1: Mu |
| — | 5.7 cũ → gộp vào 9.1. 5.10 cũ và "suy luận đan xen audio–văn bản" → L0.1 | | | | |

#### Trục 8: Hiệu năng / nén
| Mã | Họ | Chạm | Mã A | Luật BTC | Nguồn |
|---|---|---|---|---|---|
| 8.1 | Lượng tử hóa trọng số LLM (INT4/INT8, AWQ/GPTQ, FP8) | quá giờ | R5, R6a, R7 | có (không giảm số tham số, R5; phải tất định, R7) | 5 |
| 8.2 | Lượng tử hóa KV cache | quá giờ | R6a, R4 | có | 1: D |
| 8.3 | Cache tiền tố KV cho catalog (RadixAttention) | quá giờ, tie-break | R6a, R9, M9 | có | 4: aS, D, aF, C |
| 8.4 | Speculative decoding bảo toàn greedy (draft model / prompt lookup) | quá giờ, tie-break | R11, R6a | có, nếu draft model trong ngân sách R5 | 5 |
| 8.5a | Serving: PagedAttention, continuous batching, chunked prefill (+rD) | quá giờ | R6a, R6b | có | 3: C, D, Mu |
| 8.5b | Kernel: FlashAttention, biên dịch đồ thị (torch.compile, +rM) | quá giờ | R6a, R7 | có, nếu không đổi kết quả | 1: D |
| 8.5c | Runtime CPU: ONNX / OpenVINO | quá giờ | R6a | có | 1: D |
| 8.6 | ASR nhẹ: chưng cất (distil), runtime lượng tử hóa (faster-whisper / CTranslate2) | quá giờ, M | A2-I1, R6a | có | 4: C, D, Mu, aF |
| 8.7 | Chạy ASR các lượt theo lô / song song (gồm 4a.5 cũ) | quá giờ | A2-I1, R6b | có | 5 |
| 8.8 | Nén prompt | quá giờ, M | R4, R6a | có | 1: D |
| 8.9a | Ngân sách tĩnh theo bước / token; nộp kết quả từng phần | quá giờ/lỗi, tie-break | R9, M9 | có | 4 |
| 8.9b | Watchdog theo đồng hồ thật | quá giờ/lỗi | R7, R9 | chưa rõ: chỉ dùng làm lưới an toàn; rẽ nhánh theo đồng hồ thì vướng R7 | 4 |
| 8.10 | Chạy ASR song song với bước sinh đầu | quá giờ | A2-I1 | có | 1: C |
| 8.11 | Batch song song nhiều mẫu trên 1 GPU | quá giờ | R6b, R7 | có, nếu batch không làm lệch kết quả (R7) | 1: Mu |
| 8.12 | Early exit / bỏ bớt tầng tất định | quá giờ | R11 | có | 0 (+rM) |

#### Trục 9: Ensemble / merge
| Mã | Họ | Chạm | Mã A | Luật BTC | Nguồn |
|---|---|---|---|---|---|
| 9.1 | Ensemble đầu ra: bỏ phiếu / rerank tất định nhiều model hoặc nhiều prompt greedy, ở mức call (gồm 5.7, 9.2 cũ) | M, U | R11, R12, M12 | có (tổng tham số < 6B; sampling cấm) | 5 |
| 9.3 | Hợp nhất trọng số: model soup, SWA / EMA, task arithmetic, TIES / DARE, SLERP, merge LoRA | M | R5, R11 | có (một model sau merge) | 4: aS, D, aF, Mu |
| 9.5 | ROVER cho ASR; ensemble ASR + LLM sửa lỗi | M | R11, D5 | có, nếu tổng < 6B | 1: D |
| 9.7 | Cascade fallback (model nhỏ, lỗi thì sang model khác) | M, quá giờ | R6a, M13 | có | 1: D |
| 9.8 | Sinh lại từ N-best | M | R11 | có | 1: C |
| 9.9 | Chọn hệ theo từng mẫu lúc inference | M, quá giờ | R6a | có | 0 (+rM) |
| 9.10 | Stacking / rank-and-fuse (meta-model nhỏ, kiểu LLM-Blender) | M | R5 | có, nếu tổng < 6B | 0 (+rM, rD) |

#### L0.3 Phân rã mô-đun (chỉ phần phân rã)
| Lựa chọn | Họ | Nguồn |
|---|---|---|
| Một model đa phương thức | Speech-LLM đơn khối; speech-to-tool đầu-cuối; encoder đông lạnh + adapter | 5 |
| Chuỗi model tuần tự | ASR → LLM; ASR → sửa lỗi → LLM; ASR N-best → LLM; LLM điều phối + model chuyên gia ngoài (Mu; **không qua R5 ở dạng gốc**); lai: cascade trước, fallback sang speech-LLM khi độ tin ASR thấp (+rM) | 5 |
| Router + chuyên gia theo app | Router cứng + LoRA theo app; router + LoRA tổng quát dự phòng cho app lạ; router học được / MoE gating; soft routing token-wise kiểu Arrow (Mu) | 5 (nhãn "tool lạ: rủi ro cao") |

Đã chuyển khỏi L0.3: khối ITN → 12.7/12.9; đầu phân loại tool → 4b; fallback model lớn → 9.7; hợp nhất LoRA → 9.3.

#### L0.4 Vị trí quyết định làm / hỏi / `[]` (chỉ vị trí)
| Lựa chọn | Họ | Nguồn |
|---|---|---|
| Trong vòng lặp | `ask` là tool thường trực; control token ASK; hỏi sau khi thực thi thăm dò | 5 |
| Hai tầng | Cổng `[]` / khả thi trước vòng lặp (theo `installed_apps`, lịch sử, tiền điều kiện thực thi); quyết định hỏi ở pha lập kế hoạch riêng (+rM) | 5 |
| Kiểm sau khi sinh | Kiểm tính hoàn chỉnh rồi đổi sang ask; kiểm tool rồi thu về `[]` | 4 |

Đã chuyển khỏi L0.4: ngưỡng, xác suất từ chối, conformal, cascade tin cậy → 11.6; classifier, truy hồi catalog → 11.1 / 4b; self-critique, hai lượt sinh → 5.8; nội dung câu hỏi → 11.7; slot-filling dừng khi thiếu required → 11.7. Loại biến thể "self-check bằng sampling" (R12); biến thể nhiều prompt greedy vẫn có ở 9.1.

Chuyển sang **L0.1:** tự phiên âm rồi hành động trong một lượt (5.10 cũ); suy luận đan xen audio–văn bản.

## 8. B: L3 và L4 (đã duyệt 02/11)

### Hoàn thiện 02/11 (sau khi duyệt)
| Việc | Ai | Kết quả |
|---|---|---|
| V1: kiểm lại lần hai 97 dòng ⚠ | DeepSeek (105 nguồn) | 86 đúng, 9 vẫn sai (đã ghi số theo bản gốc), 2 chưa kiểm được |
| V2: kiểm 145 nguồn không phải arXiv | Gemini Flash (46 lượt tra) | 90 đúng, 19 URL sai nhưng nguồn có thật, 26 sai tên/tác giả/năm, 10 không tồn tại. Đã gắn vào 212 dòng L3; 2 dòng dẫn nguồn không tồn tại bị gắn ⚠ |
| G: bổ sung bằng chứng cho 26 họ mỏng | Muse (118 nguồn) + Gemini Deep Research (108 nguồn), làm mù độc lập | +205 phương pháp; nguồn arXiv: 120 khớp, 14 lệch tiêu đề, 71 không có arXiv ID |
| A1: rà bão hòa | Claude web + một bản web thứ hai | +8 mục, sửa 5 mục (mục 3, "Bổ sung 02/11"). Câu trích: 22/22 khớp đặc tả |
| Kiểm chéo 205 phương pháp của G (tối 02/11) | DeepSeek 21 dòng (sau đó OpenCode free hết hạn mức), Gemini Flash 184 dòng (5 lô, mỗi lô trên 100 nguồn) | **139 đúng, 44 đúng một phần, 4 sai số, 4 sai ý nghĩa, 11 không có số đo, 3 chưa kiểm được.** Đã thay số theo bản gốc ở 52 dòng (dấu ⚠); 11 dòng không có số đo ghi "đề xuất bỏ". Khôi phục số đầy đủ cho khoảng 100 dòng bị cắt ở 220 ký tự |
| Kiểm mẫu việc G (phiên mở bản gốc) | phiên, 20 dòng (khoảng 10%), seed cố định | 18 đúng, 1 đúng một phần (OP-MBRD), 1 sai số (AskToAct: không có 3.684 truy vấn hay ICR 83,82; bản gốc ICR 63,88, CPS 65,92). **Kết luận của người kiểm khớp phiên 16/16 dòng trùng.** Hai lô Flash chạy chồng 19 dòng: khớp 17/19; 2 dòng lệch phiên mở bản gốc, đều theo kết luận chặt hơn (HyPoradise: 1,7 trên ATIS là H2T-ft T5, không phải H2T-LoRA) |
| Kiểm chéo G lần 2 bằng họ model khác (tối 02/11) | Codex GPT-6.1 Sol high (184 dòng, 4 lô, 101–113 nguồn mỗi lô); Muse kiểm phụ 7 dòng | **Kết luận cuối 205 dòng** (theo Codex, dòng Codex không mở được thì theo người kiểm trước): **86 đúng, 59 đúng một phần, 45 sai ý nghĩa, 5 sai số, 9 không có số đo, 1 chưa kiểm.** Codex lệch Flash 89/184 dòng, gần như luôn theo hướng chặt hơn; lỗi hay gặp là sai ý nghĩa: win-rate ghi thành accuracy (ToolDec), trung bình trộn CER và WER (Uni-ASR), learned tool retriever ghi thành lọc theo app (TinyAgent), số FP32 ghi thành INT8 (Zipformer). Phiên mở bản gốc 3 dòng Codex bác: cả 3 Codex đúng. Muse khớp Codex 2/7. Codex mở được 2/3 dòng trước đó "chưa xác minh" (số khớp). **Bài học:** Flash, Muse và kiểm mẫu của phiên chủ yếu xác nhận con số có trong bài, ít bắt lỗi ý nghĩa; kiểm mẫu của phiên cũng sai một dòng (AskToAct: số khớp bản v1, phiên đọc bản v2) |
| 9 dòng ⚠ vẫn sai + 2 dòng chưa kiểm | phiên | Đã thay cột số đo bằng số bản gốc. 2 dòng chưa kiểm phiên tự mở: 2407.21414 (7,55 là ngưỡng 0,5, Whisper Tiny, dev-clean; LLM sửa là GPT-3.5/4), 2605.15104 (Phi-4-MM 23,3; 62,2/60,4/58,9 là riêng Qwen3-Omni). Mở lại AnyTool (abstract +35,4%) và GPTQ (không có LLaMA; OPT-175B 8,34 → 8,37) |
| Kiểm lại 766 dòng L3 cũ (phần 1, phần 2; tối 02/11) | Codex GPT-6.1 Sol high (20 lô, 100–120 nguồn mỗi lô); Muse kiểm phụ 60 dòng mẫu | **197 đúng, 366 đúng một phần, 127 sai ý nghĩa, 39 sai số, 19 không có số đo, 18 chưa kiểm.** Phần 1 (294 dòng): 66 / 148 / 48 / 11 / 10 / 11; phần 2 (472 dòng): 131 / 218 / 79 / 28 / 9 / 7. "Đúng một phần" phần lớn là số khớp nhưng thiếu điều kiện (model 8B không phải <5B, chỉ trên tập con, số trong abstract khác bảng): giữ số, ghi lưu ý. 166 dòng sai số hoặc sai ý nghĩa đã thay số theo bản gốc; 19 dòng không có số đo **bỏ** (duyệt theo ủy quyền). 86 dòng ⚠ đã sửa ở lượt trước: 31 đúng, 40 đúng một phần, 15 vẫn sai. Phiên mở bản gốc 3 dòng mẫu Codex bác (9.8-d đảo cột WSJ/ATIS và nhầm oracle; 8.4-e gán số PLD+ cho PLD; 3.2b-g +6,5 là multi-turn không phải Live): cả 3 Codex đúng. Muse khớp Codex 38/60; 19/22 dòng lệch là Codex thấy lỗi mà Muse cho đúng. Làn OpenRouter nemotron free không dùng được (không mở web, không ghi file) |
| 19 dòng chưa mở được (18 dòng L3 cũ + 11.9-g) | Codex, lô bổ sung (66 nguồn, thử Semantic Scholar, OpenReview, DBLP, bản HTML, v1) | 6 đúng một phần, 8 sai ý nghĩa (đã thay số), 3 không có số đo và 2 vẫn không xác định được nguồn (12.12-a, 11.9-g): 5 dòng này **bỏ** (duyệt theo ủy quyền) |
| Rà L4 sau lượt kiểm L3 | phiên | 23/316 dòng L4 có số cụ thể; dò từng số về dòng L3 hoặc A2 nguồn. 21 dòng khớp dòng L3 đúng / đúng một phần hoặc A2 (TinyAgent 80,06%, 1.397/2.762 token, recall 0,998 khớp bản gốc theo Codex). Sửa 2 dòng có số không nguồn: L0.1-h "giảm 80% thời gian xử lý âm thanh" (dòng L3 nguồn chỉ có ~80 MB bộ nhớ), 6.10 "đảm bảo 100% không quá 30s" (chưa có số đo) |
| **Kiểm lần ba toàn bộ L3 theo bộ quy tắc (02–03/11)**: 936 dòng (743 L3 cũ + 193 dòng G; 124 dòng A2 kiểm riêng ở hàng dưới) | Luna (GPT-6, 39 lô, quy tắc R1: URL có phiên bản, câu trích nguyên văn, bảng quyết định 7 code) → script tải URL và dò câu trích → Astra (GPT-6, 40 lô, quy tắc R2: bắt buộc mở bản gốc khi hai người kiểm lệch, script không khớp, hoặc sắp thay số/bỏ dòng) → phiên tự mở bản gốc 60 dòng ngẫu nhiên | **290 đúng, 408 đúng nhưng thiếu điều kiện, 172 sai ý nghĩa, 30 sai số, 26 không có số đo, 10 chưa mở được bản gốc.** Astra mở bản gốc ở khoảng 98% số dòng. Script: câu trích của 841 dòng có nguyên văn trong bản gốc, 41 khớp một phần, 15 không tìm thấy, 3 không tải được (trạng thái ghi ở từng dòng). Đã gắn vào `decision-map-l3.md`: sai số / sai ý nghĩa thay số theo bản gốc (⚠); thiếu điều kiện giữ số, thêm điều kiện; không có số đo / chưa mở được **bỏ** (36 dòng). **Phiên tự kiểm 60 dòng ngẫu nhiên (seed 211): 60/60 kết luận khớp bản gốc**, nên tỷ lệ lỗi còn lại dưới khoảng 5% (độ tin cậy 95%). Lô Luna bỏ sót 28 dòng: đã chạy lô bù đủ ba bước |
| **Kiểm chữ L4 (R3, 03/11)** | Astra, 8 gói; mỗi dòng L4 kèm các dòng L3 cùng họ đã chốt | 316 dòng L4. 112 dòng có sẵn chữ, 446 nhận định: **69 có căn cứ L3/A2, 69 quá mức căn cứ, 306 suy luận, 2 mâu thuẫn căn cứ.** Quá mức và mâu thuẫn đã có câu viết lại đúng mức căn cứ (ghi `[Kiểm R3 …]` ngay trong ô); suy luận giữ nguyên, đánh dấu là giả thuyết. 8 dòng L3 sửa số ở lô bù không làm căn cứ cho nhận định L4 nào. 204 dòng trước đó chỉ có tên biến: Sol viết cột Ảnh hưởng / Trade-off ngày 03/11, mỗi nhận định ghi `(căn cứ: mã)` hoặc `(suy luận)`, rồi Astra kiểm R3: **940 nhận định, 92 có căn cứ, 1 quá mức (đã viết lại), 847 suy luận, 0 mâu thuẫn**. Giới hạn: 204 dòng này chỉ có một người viết và một người kiểm; phần suy luận là giả thuyết, chưa thử trên LifeMate |
| **A2 chạy lại (02/11)** | phiên | Chạy lại `a25.py`, `a2audio`, `tokcount`: ra **cùng số**. Kiểm thêm G1 45% (1599/3541), G5 79/217, I4 88/88, I6 3491, AU1–AU6: khớp. Sửa 2 mục do mẫu số: G3 (41%/9% trên 1434 mẫu có call), AU5 (759 giá trị chuỗi). Sửa 10 dòng L3 dẫn sai số A2. D2 chạy lại 03/11 trên máy local (bản sao `outputs/a23/e2e_8621` có sẵn, không cần job HPC; `a23.py` chỉ đọc `train.jsonl` và catalog): **ra kết quả giống hệt từng dòng** |
| **A1 đối chiếu câu trích (02/11)** | script, với văn bản đặc tả | 91/92 câu trích có nguyên văn trong đặc tả; câu còn lại là S10, lấy từ portal |
| **Nhất quán nội bộ (script, 03/11)** | phiên | Chạy lại sau mọi bổ sung: 1192 dòng L3 đủ 11 cột; mọi mã A1 (83) và A2 (46) được dẫn đều tồn tại; 0 lỗi |
| **Dò ngoài khung (02/11)** | Codex Sol 128 hướng + Muse 99 hướng, không nhìn khung; Codex xếp vào khung; bằng chứng kiểm như L3 | Mục 8c: 21 nhóm khoảng trống, 3 họ L2 đề xuất mới (2.11, 6.17, 1.15) và L0.2-h |
| **4 họ mới (03/11, người dùng duyệt)** | Sol viết, Luna R1 + Astra R2 kiểm | 1.15 gán nhãn yếu, 2.11 NLU nhỏ + compiler tất định, 6.17 planner biểu tượng (trục 6 thành 17 họ), L0.2-h dự đoán tập call. Mỗi họ: hàng L2, 4 dòng L3 (16/16 đúng; script khớp nguyên văn 13, một phần 2, 1 PDF Astra mở tay), 3 dòng L4 (52 nhận định: 19 có căn cứ, 31 suy luận, 1 quá mức và 1 mâu thuẫn đã viết lại) |
| **Làm mù độ phủ 4 họ mới (03/11)** | Muse 78 dòng, agy 29, Sonnet 22 nguồn (hết hạn mức, tự ghi chưa xong), Claude web 32, Gemini 28; lọc trùng và ngoài họ còn 82 dòng; Luna R1 → script → Astra R2 | **17 đúng, 26 thiếu điều kiện (đã bổ sung), 19 sai số và 19 sai ý nghĩa (đã thay số theo bản gốc), 1 chưa mở được (bỏ)**; 81 dòng gắn vào L3 (1.15: 21, 2.11: 21, 6.17: 23, L0.2-h: 16). Câu trích cuối của Astra (82 dòng): script khớp nguyên văn 78, khớp một phần 2, không thấy 1, không chạy 1. Tỉ lệ đúng nguyên dạng theo nguồn: Muse 7/36, agy 2/9, Sonnet 3/4, Claude web 2/19 (11 sai số), Gemini 3/14 (7 sai ý nghĩa): số đo của bản web không dùng được nếu chưa kiểm. Lý do lọc: `hoan-thien-0211/blind-nf/loc-muse.md` |
| **Ma trận phủ A1 (03/11)** | Luna gán 181 câu đặc tả, Astra chốt | 66 CO, 31 MOI, 84 KHONG; +5 mục (M23, D9, S11, S12, S13), sửa 12 mục, D1b để người dùng quyết (mục 3 "Bổ sung 03/11", mục 9). Câu trích 30/31 khớp đặc tả |
| **Giới hạn còn lại (03/11)** | phiên | (1) 4 họ mới đi quy trình ngắn hơn họ cũ: không có vòng gộp 5 bản mù trước khi viết L2; làm mù chỉ bổ sung L3 sau đó. (2) 204 + 12 dòng L4 mới: một người viết, một người kiểm. (3) Câu portal (lịch, quota) nằm ngoài `dac-ta.md`, chỉ kiểm được theo bản đã chép. (4) 81 dòng mù chưa xét cột "Luật BTC" và "Ngôn ngữ, giọng". (5) Không có lượt tự kiểm mẫu riêng cho dòng mù; dựa vào Astra mở bản gốc và script câu trích |

### Lượt kiểm cuối trước khi duyệt (02/11; người dùng ủy quyền cho phiên tự kiểm và tự duyệt)
| Kiểm | Kết quả |
|---|---|
| Cấu trúc (script) | 146/146 họ L2 có bảng L3; mọi mã A ở L2 và L3 đều thuộc tập hợp lệ (69 mã A1 + A2); 0 URL bọc google.com/search; 890 dòng L3, 98 dòng ⚠ |
| Kiểm lại lần hai số đã thay | Mở bản gốc 4 dòng ⚠ chọn ngẫu nhiên trong 26 dòng có link arXiv (WhisperX, When2Call, LongFuncEval, GPTQ): **4/4 số người kiểm thay vào là đúng** |
| Còn lại | 94 dòng ⚠ chưa kiểm lại lần hai; phần 2 chỉ có người kiểm cùng họ model với người làm mù. Các đề xuất bỏ/chuyển ở cột "Ghi chú gộp" được duyệt cùng |

### Phần 1: trục 6, 7, 11, 12 và L0.1, L0.2, L0.5 (30/10)

Bảng đầy đủ: [`decision-map-l3.md`](decision-map-l3.md). Có 387 phương pháp cho 77 phần: 58 họ L2 và 18 lựa chọn L0, cộng một số phương pháp của trục 4a mà các bản làm mù tìm thêm.

### Quyết định của người dùng áp cho L3 (29/10)
- Bằng chứng được tính: **bài công bố có số đo** và **số đo A2**. Mỗi dòng ghi rõ loại bằng chứng.
- Bảng L3 thêm cột "loại bằng chứng" và cột "ngôn ngữ, giọng".

### Quy trình
| Bước | Ai | Kết quả |
|---|---|---|
| 1 Đề xuất | phiên (không tra web) | khoảng 30 mục, chủ yếu A2; dùng để so độ phủ |
| 2 Làm mù | 9 bản, chia 3 nhóm. Trục 6, 7: DeepSeek, Gemini Flash. Trục 11, 12: Muse, Claude 4.6, Gemini Task. L0: DeepSeek, Gemini Flash, Gemini Task, Gemini Deep Research | 387 mục sau gộp |
| 3 Gộp | phiên + script | Kiểm **313 nguồn arXiv bằng API** (so tiêu đề thật): 233 mục ✓, 93 mục A2, 52 mục chưa kiểm, 6 mục ID trỏ sang bài khác. Phiên mở bản gốc 4 số: 3 đúng, 1 đọc sai đến mức đảo kết luận (Audio2Tool, xem dưới) |
| 4 Kiểm chéo | Trục 11, 12: DeepSeek, Gemini Flash. Trục 6, 7 và L0: Muse. Người kiểm khác họ model với người làm mù khi có thể | **215 dòng** có kết luận của người kiểm; **42 dòng ⚠** sai số hoặc sai ý nghĩa |

**Giới hạn:** trục 6, 7 và nhóm L0 chỉ có một người kiểm, vì quota Claude trên 3 tài khoản agy đều đã hết, và quota của các model web cũng hết.

### Điều rút ra
- **Tiêu đề khớp không có nghĩa là số đúng.** Lỗi hay gặp nhất là **sai ý nghĩa**: đúng con số nhưng sai model, sai điều kiện, hoặc dùng model gốc vượt 5B mà vẫn ghi "qua luật BTC". Nhóm L0 có nhiều lỗi kiểu này nhất.
- **Audio2Tool (bảng 3 của 2604.22821, phiên đã mở):**
  - text oracle Qwen 8B: 85,6
  - text oracle Qwen 4B: 80,2
  - đầu-cuối Qwen2.5-Omni-7B: 79,5
  - cascade whisper-v3 + Qwen 8B: 78,1
  - cascade whisper-v3 + Qwen 4B: 72,9

  Một bản làm mù đã lấy 85,6 làm số của model đầu-cuối. Bằng chứng L0.1 vẫn **trái chiều**, như mục 5 đã ghi.
- **Bằng chứng tiếng Việt chỉ có ở L0.1:** PhoWhisper-large (WER VIVOS 4,67 / CMV 8,14 / VLSP-2020 T1 13,75), TSPC (WER code-switch 19,06), nhận dạng âm vị tiếng Việt, ViSpeechFormer.
- **Trục 6, 7, 12** phần lớn dựa vào số đo A2. Bài công bố có số đo sát nhất là:
  - "Exactly-once" (2609.29095): write trùng 28% → 4% khi mọi write có khóa idempotent; 0,5% khi đọc lại được trạng thái; 25.930 episode. Cùng hướng với A2-H7;
  - các bài về kiểm hậu điều kiện trước khi ghi.
- Ví dụ số đã khớp bản gốc: TCPGen + Whisper large, SLURP R-WER 61,6 → 37,1, DSTC2 69,1 → 33,5. Phương pháp này thuộc **trục 4a**.

### Bỏ hoặc chuyển (ghi ở cột "Ghi chú gộp"; **đã duyệt 02/11**, theo ủy quyền của người dùng: khớp ranh giới trục đã chốt và tiêu chí giữ)
- **Bỏ vì liên quan yếu hoặc không có số đo:** SayCan, FrugalGPT, MINT, Saga, Toolformer (ở 12.11), ClariQ.
- **Chuyển sang trục 5:** decode ràng buộc (XGrammar, Outlines, ToolDec, Guidance).
- **Chuyển sang trục 4a:** TCPGen, contextual biasing, VAD (WhisperX).
- **Chuyển sang trục 4b:** truy hồi tool.

### L4
Phần 1: 128 biến / 77 phần. Phần 2: 188 biến / 92 phần. Mỗi phần là hợp các biến người kiểm đề xuất giữ (1–3 biến mỗi người kiểm); cột ảnh hưởng / trade-off lấy từ các bản làm mù (`decision-map-l3.md`).

### Phần 2: trục 1, 2, 3, 4a, 4b, 5, 8, 9 và L0.3, L0.4 (02/11)
| Bước | Ai | Kết quả |
|---|---|---|
| L2 làm mù | Claude 4.6, DeepSeek, Gemini Flash, Muse (qua SSH, 117 nguồn) | Khoảng 90 họ sau gộp (mục 7b) |
| L2 kiểm chéo | Muse, DeepSeek | Khoảng 60 lỗi: nguồn đếm sai, gộp sai nghĩa, sai ranh giới, trùng; đã sửa trong bản 2 |
| L3 làm mù | 3 nhóm × (DeepSeek, Gemini Flash, Muse) | **503 phương pháp / 97 phần**. Kiểm tiêu đề arXiv: 369 mục ✓, 31 mục A2, 82 mục chưa kiểm, 16 mục ✗ |
| L3 kiểm chéo | 2 người kiểm mỗi nhóm (DeepSeek, Gemini Flash, Muse; xoay vòng) | **290 dòng** có kết luận; **53 dòng ⚠**, đã thay số theo bản gốc |
| L4 | hợp đề xuất của người kiểm | **188 biến / 92 phần** |

**Giới hạn của phần 2:** quota Claude đã hết (84 giờ) và Gemini web cũng hết quota. Vì vậy người kiểm chéo cũng là người đã làm mù (cùng ba họ model). L2 phần 2 đã duyệt 02/11 (ủy quyền của người dùng).

**Lỗi nguồn thường gặp:** ID arXiv trỏ sang bài khác hẳn. Ví dụ, Distil-Whisper và PyTorch 2 được ghi bằng ID của một bài toán học và một bài thống kê. Muse hay ghi tên mô tả thay cho tiêu đề thật.

### Nối A → L2/L3
- L2: cột "Mã A" của từng họ ở mục 7.
- L2 phần 2: cột "Mã A" ở mục 7b.
- L3: cột "Mã A" của từng phương pháp trong `decision-map-l3.md` (cả hai phần). Các dòng có loại bằng chứng A2 nối thẳng một sự thật A2 vào phương pháp tận dụng nó.

## 8b. Cơ hội: ẩn số trong cách BTC đo giờ (thêm 02/11)

Không phải rủi ro: đây là các điểm đặc tả chưa nói rõ, khai thác được bằng lý thuyết, tiền lệ các cuộc thi khác và đo trên phần cứng tương đương; **không hỏi BTC** (người dùng chốt 03/11). Câu trích lấy nguyên văn từ đặc tả. Tiền lệ đã tìm (#311): `docs/competition-lessons.md` mục 3.

| Ẩn số | Câu trích đặc tả | Vì sao là cơ hội | Tiền lệ (#311) và cách làm rõ |
|---|---|---|---|
| 30 giây tính từ đâu tới đâu: có gồm nạp model, khởi động container, ASR lịch sử không (A1-R6a) | "each sample must be processed within 30 seconds; samples that time out or fail to execute score 0" | Nếu nạp model không tính vào từng mẫu thì ngân sách thật cho mỗi mẫu lớn hơn; có thể dùng model hoặc số bước suy luận nhiều hơn | **Chốt 03/11: từng mẫu, không tính nạp model.** Không ZAC nào nói có tính nạp model; cuộc thi khác chia hai phe (AI City, MLPerf không tính; Kaggle tính). ZAC 2025 RoadBuddy cũng ≤ 30 s/mẫu. Đo riêng thời gian nạp và cộng vào mẫu đầu |
| Ai đo giờ ở vòng private | "Participating teams will run their submitted solutions on this set and submit the result files (JSONL)"; "The organizer will evaluate the submitted solutions to verify results" | Kết quả private do đội tự chạy; giờ chỉ được BTC kiểm khi xác minh lại trên A30. Cần biết BTC chạy lại toàn bộ hay lấy mẫu, đo theo từng mẫu hay trung bình | ZAC 2023 chạy lại mô hình trên tập đánh giá; thường chạy toàn bộ (Kaggle, AIMO). Giữ log thời gian từng mẫu của lần chạy private |
| "Thời gian xử lý trung bình mỗi mẫu" dùng cho tie-break đo thế nào (A1-M9) | "the team with the lower average processing time per sample ranks higher" | Tie-break thứ hai: mẫu nhanh có lợi khi bằng điểm. Biết cách đo (gồm nạp model hay không) thì tối ưu đúng chỗ | Không ZAC nào công bố công thức; rõ nhất là AI City: cộng thời gian xử lý từng mẫu chia số mẫu, không tính nạp model |
| Chạy lại 5 lần lấy trung bình khi kết quả khác (A1-R7) | "the organisers run the Docker image 5 times and use the average score as the official score" | Giải mã tất định thì lần chạy lại trùng kết quả nộp; biết điều kiện kích hoạt chạy lại thì biết cần tất định tới mức nào | Không nguồn nào công bố ngưỡng "differs". Kiểm tất định: chạy hai lần cùng máy, so call và hash từng mẫu |

## 8c. Dò ngoài khung: 21 nhóm khoảng trống (thêm 02/11)

Mục đích: giảm thiên lệch do khung L0–L2 tự đặt ra (chỉ tìm trong các ô đã có thì không thấy hướng nằm ngoài ô). Hai danh mục liệt kê hướng giải **không nhìn khung**: Codex GPT-6.1 Sol (128 hướng) và Muse (99 hướng). Sau đó Codex xếp 227 hướng vào khung: **120 khớp họ đã có, 53 khớp một phần, 6 ngoài khung, 32 trùng nhau, 16 loại** (meta hoặc không phải policy). 59 hướng khớp một phần hoặc ngoài khung gom thành 21 nhóm dưới đây. Bằng chứng của mỗi nhóm được Luna kiểm theo R1, rồi Astra mở bản gốc và chốt theo R2, giống các dòng L3.

Mọi nhóm là **giả thuyết** (mục 1, nhãn sự thật / giả thuyết): chúng là ứng viên thử nghiệm, chưa có số đo LifeMate. Ưu tiên cao/vừa/thấp là thứ tự ablation trên holdout train, không phải dự báo điểm. Nhóm có bằng chứng "bỏ" vẫn giữ làm hướng thử nhưng không có số làm căn cứ. Chi tiết từng hướng: thư mục ghi chú `hoan-thien-0211/oof/` (map.md, oof-sol.md, oof-muse.md; ngoài repo); kết luận Astra của từng lô ở `hoan-thien-0211/l3-v3/`.

| Nhóm | Số hướng | Vị trí đề xuất | Ưu tiên | Bằng chứng sau kiểm (Astra, 02/11) |
|---|---|---|---|---|
| G01. Giá trị thông tin của read (tính cả hash, U, thời gian) | 2 | L3 dưới 11.16; nối 11.5, 6.3 | cao | **Không có số đo**: chỉ là suy luận từ đặc tả (ví dụ giả định); nguồn thực nghiệm không định danh được |
| G02. Trace chuẩn và thư viện chương trình học từ nhãn | 4 | L3 6.13, 1.8, 3.5 | vừa | Voyager (GPT-4, Minecraft): 15,3× là số vòng prompting để mở wooden tool, không phải thời gian chạy. DreamCoder không có số gain. Khác miền |
| G03. Chọn fuzzy theo rủi ro qua ngưỡng từng trường | 2 | L3 12.6; nối 11.5 | cao | **Nguồn dẫn không tồn tại** (ID trỏ sang bài khác). Còn lại suy luận số học từ công thức token-F1 của đặc tả |
| G04. Tập tham số thiếu tối thiểu khi có nhiều nhóm thay thế | 1 | L3 11.7; nối 7.5, 12.12, 1.13 | cao | **Không có số đo**: chuẩn JSON Schema chỉ định nghĩa anyOf/oneOf |
| G05. NLU văn bản nhỏ thay bộ sinh LLM tự do | 9 | **L2 2.11 đề xuất, trục 2** | cao | Đúng: JointBERT, SNIPS intent 98,6%, slot-F1 97,0%, sentence acc 92,8%; ATIS 97,5/96,1/88,2% (Bảng 2). Tiếng Anh, văn bản sạch |
| G06. Biểu diễn ngữ nghĩa có cấu trúc, scope, compiler | 8 | L3 12.5, 6.16, L0.2-e, 12.3 | vừa | TRANX GEO 87,7%, ATIS 86,2%, DJANGO 73,7%, WikiSQL EM 62,9%/EX 71,7%; điều kiện: GEO/ATIS/DJANGO có parent feeding, WikiSQL không (Bảng 1–3) |
| G07. Search có cấu trúc trên subtree/cây/graph nháp | 3 | L3 5.6 | thấp | ToT GPT-4 Game of 24 74% so CoT 4% (b=5); GoT giảm median sorting error khoảng 62% và cost >31% so ToT (P=128, 100 mẫu, temperature 1) |
| G08. Belief state, revision, provenance, bất định hội thoại | 8 | L3 4b.4, 12.14, 12.5 | cao | SOM-DST JGA 51,38%/52,57% (MultiWOZ 2.0/2.1); 61,3% thuộc TripPy-LSTM, MRF 60,1% |
| G09. Planner biểu tượng, phân cấp, solver ràng buộc | 7 | **L2 6.17 đề xuất, trục 6** | vừa | LLM+P/GPT-4, 7 miền × 20 bài, có ví dụ in-context và domain PDDL do người viết; 90/95/85% giải tối ưu Blocksworld/Grippers/Storage |
| G10. Truy hồi theo token, utility demonstration, bộ nhớ skeleton | 4 | L3 4b.2a, 4b.5 | vừa | kNN-LM 247M + cache, WikiText-103 PPL 15,79 so 18,65; khác bài toán |
| G11. Audio theo chunk, decoder lai, semantic deliberation | 4 | L3 2.2, 8.10, L0.1-g | thấp | Đúng: streaming multi-intent SLU, intent detection khoảng 97% trên FSC multi-intent |
| G12. Tích hợp bất định âm thanh ở tầng ngữ nghĩa | 2 | L3 L0.1-b; nối 4a | vừa | **Sai ý nghĩa đã sửa**: 59% giảm WER tương đối là của RoSI (trie động + beam search sửa đổi, wav2vec2-large, 735 lệnh robot tiếng Anh), không phải WFST |
| G13. Chuẩn hóa Unicode/kiểu theo đúng chế độ match | 2 | L3 12.5, 7.6 | cao | **Không có số đo**: UAX #15 chỉ quy định cơ chế chuẩn hóa |
| G14. Học từ lỗi và chứng cứ ngoài gold trace tĩnh | 5 | L3 1.8, 1.9, 3.3 | vừa | Đúng ở mức cơ chế (DAgger); không có số gain |
| G15. Gán nhãn yếu bằng nhiều luật có mô hình nhiễu | 1 | **L2 1.15 đề xuất, trục 1** | vừa | Snorkel user study: 2,5 giờ viết labeling function so 7 giờ gán tay (suy từ 10 giây/nhãn) |
| G16. Tối ưu nhóm khó bằng mục tiêu worst-group | 1 | L3 3.9; nối 1.7 | vừa | Group DRO: worst-group accuracy hơn ERM 10–40 điểm, cần regularization mạnh hoặc early stopping (Waterbirds, CelebA, MultiNLI) |
| G17. Điều phối lượng tính toán trong cùng hệ | 2 | L3 8.12, 9.9 | vừa | PaLM 2-S* fine-tune revision/verifier, MATH 500 câu: >4× hiệu quả ngân sách so best-of-N khi phân bổ theo độ khó |
| G18. Hậu điều kiện và bảo vệ phần trạng thái không được đổi | 1 | L3 7.12; nối 6.11a | cao | AppWorld GPT-4o + ReAct: task goal completion 48,8% Test-N, 30,2% Test-C |
| G19. Dự đoán tập call với no-call và Hungarian loss | 1 | **L0.2-h đề xuất** | thấp | Nguồn thứ cấp thay bằng DETR v1: ResNet-50 khoảng 41M, COCO val box AP 42,0, train 500 epoch, 100 query; khác miền |
| G20. Ranh giới áp grammar giữa reasoning và action | 1 | L3 5.1, 5.5 | vừa | **Chưa mở được bản gốc** (trang dẫn không mở được): không có số làm căn cứ |
| G21. Phản biện tương tác trước khi hợp nhất ứng viên | 1 | L3 9.1 | thấp | Multiagent Debate gpt-3.5-turbo, 3 agent/2 vòng: Arithmetic 67,0→81,8%, GSM8K 77,0→85,0% (100 bài mỗi tập) |

Điều rút ra: khung bao phủ phần lớn hướng (120/227 khớp, 6/227 ngoài khung). Ba chỗ khung thiếu cả một họ L2: **NLU văn bản nhỏ + compiler (2.11)**, **planner biểu tượng (6.17)**, **gán nhãn yếu (1.15)**; cộng một cách đặt L0 mới (**L0.2-h**, dự đoán tập call). Bốn nhóm ưu tiên cao nhưng không có số đo ngoài (G01, G03, G04, G13) đều là logic nhỏ suy từ đặc tả: kiểm được trực tiếp bằng ablation trên train.

## 8d. Việc nhóm đã làm, đặt lên bản đồ (03/11, #297)

Nguồn: tiêu đề và comment của 71 issue, mô tả 226 PR, trang Public Submissions của portal (19 bài, người dùng chép 03/11 sau 10:15). Không đọc code của người khác. Gắn họ là suy từ mô tả, có thể lệch; sai thì sửa ở dòng đó.

### Bài nộp public

Leaderboard chỉ xếp hạng bài gắn loại **SLM** (S10). **Điểm được xếp hạng cao nhất là 63.81** (soup 5 seed B, 03/11 10:14, SLM). Các bài gắn "APIs/Others" (gồm B 63.21, soup3 63.69) không được xếp hạng.

| Lúc | Người nộp | Điểm | Loại | Cấu hình | Issue |
|---|---|---|---|---|---|
| 29/10 00:25 | Nguyễn Trung Dũng | 49.22 | APIs/Others | B0: Qwen3 LoRA v3 (6619) + ASR 6462 beam 5 | #16 |
| 29/10 08:56 | Nguyễn Trung Dũng | 48.44 | APIs/Others | LLM 6769 | #16 |
| 29/10 17:47 | Nguyễn Trung Dũng | 48.55 | APIs/Others | A1: 6769 + augmentation | #9, #16 |
| 29/10 21:47 | Nguyễn Trung Dũng | 49.11 | APIs/Others | B0 + ASR medium 7121 | #73 |
| 29/10 23:32 | Nguyễn Trung Dũng | 50.93 | APIs/Others | B0 + ASR large 7244 | #73 |
| 30/10 20:12 | Nguyễn Trung Dũng | 53.66 | APIs/Others | final v1: Qwen3 + v3 + augmentation, 1545 mẫu | #126 |
| 31/10 09:43 | Trương Đình Việt Dũng | 61.89 | APIs/Others | final v2: Qwen3.5-4B + v3 | #126 |
| 01/11 08:54 | Nguyễn Trung Dũng | 62.14 | APIs/Others | final v3 think0 | #177 |
| 01/11 08:55 | Nguyễn Trung Dũng | 61.46 | APIs/Others | final v3 think (nghĩ mọi bước) | #148 |
| 01/11 19:46 | Nguyễn Trung Dũng | 60.44 | APIs/Others | final v4 think0 + augfix | #218 |
| 02/11 09:07 | Nguyễn Trung Dũng | 61.87 | APIs/Others | final v5 A: soup augfix | #237 |
| 02/11 10:18 | Nguyễn Trung Dũng | 63.21 | APIs/Others | final v5 B: soup 2 seed think0 + augfix | #237 |
| 02/11 13:37 | Nguyễn Trung Dũng | 60.94 | SLM | think0 (8005) + ASR all 8662 | #263 |
| 02/11 21:27 | Nguyễn Trung Dũng | 62.25 | SLM | DPO r2 trên B | #239 |
| 02/11 23:39 | Nguyễn Trung Dũng | 63.09 | SLM | B + ASR all 8662 | #263 |
| 03/11 02:51 | Trần Hoàng Đức | 16.89 | SLM | Qwen3-4B-Instruct (mô tả bị cắt) | không có issue |
| 03/11 07:01 | Trần Hoàng Đức | 20.75 | SLM | mô tả "aaa" | không có issue |
| 03/11 10:14 | Nguyễn Trung Dũng | **63.81** | SLM | soup 5 seed B (8005 + 8320 + 8575 + 8716 + 8717), ASR 7244: **bản nộp chính** | #237 |
| 03/11 10:15 | Nguyễn Trung Dũng | 63.69 | APIs/Others | soup 3 seed B (8005 + 8320 + 8575), ASR 7244 | #237 |

### Theo họ phương pháp

Ký hiệu: ✅ đang dùng trong bản nộp hoặc mặc định trong code · ✗ đã thử, bỏ · ◐ đã thử, chưa xong · ⏳ đang làm (03/11). Một việc có thể chạm hai họ; khi đó ghi ở cả hai.

| Họ | Trạng thái | Việc nhóm làm | Kết quả | Issue / PR |
|---|---|---|---|---|
| L0.1-a | ✅ đang dùng | ASR 1-best (PhoWhisper, beam 5) rồi đưa chữ cho planner | đang trong mọi bài nộp | #16, #73 |
| L0.1-b | ✗ đã thử, bỏ | N-best của ASR cho câu cuối | dừng: chỉ 3/600 clip khác chữ | #24 |
| L0.2-b | ✅ đang dùng | Vòng lặp gọi tool từng bước với ToolEnv; think0 = nghĩ ngắn ở bước đầu | think0 vào final v3 (62.14) và v5 B (63.21) | #148, #177 |
| L0.3-Chuỗi model | ✅ đang dùng | ASR → LLM planner | cấu trúc hiện tại | #16 |
| L0.4-Trong vòng | ✅ đang dùng | `ask` là một tool trong vòng lặp planner | cấu trúc hiện tại | A2 (ask luôn là call cuối) |
| L0.5-b | ✅ đang dùng | Schema tool đầy đủ trong prompt (prompt v3) | cấu trúc hiện tại | #105 |
| 1.1 | ✗ đã thử, bỏ | Synth có teacher kiểm (D1 taxonomy, D3 teacher thứ hai, D5) | D5 bỏ ngày 31/10 để dồn sức cho think | #65 |
| 1.2 | ◐ đã thử, chưa xong | Re-skin app/tool (D2, rồi L4): đổi tên schema, teacher viết lời | D2 chưa đo được; L4 pilot 62% qua kiểm code (< 80%), chưa quyết làm tiếp | #65, #209 |
| 1.3 | ✗ đã thử, bỏ | Phản ví dụ D4 (gỡ app, 2 ứng viên, read rỗng) | +3.82 trên Qwen3, nhưng −1.11 trên Qwen3.5 | #80, #104 |
| 1.3 | ✗ đã thử, bỏ | ask_cf: thêm ví dụ "hai mục giống nhau → hỏi lại id" (v5 T1) | hoà (453 +0.15, f291 −0.50) → cổng tự động chặn final; #238 đóng 03/11 | #238, PR #293 |
| 1.4 | ✗ đã thử, bỏ | TTS 2 giọng cho ASR (v5 T5-c) | hoà (65.20 vs 64.80, P 0.58), dừng hướng TTS | #263 |
| 1.11 | ◐ đã thử, chưa xong | FLEURS cho ASR; Common Voice chưa làm | ASR large + FLEURS chết vì Datastore đầy; ASR chính vẫn 7244 (không FLEURS) | #66, #73 |
| 2.1 | ✅ đang dùng | PhoWhisper medium → large fine-tune (7244) | large: public +1.71 (50.93 vs 49.22) | #73 |
| 2.1 | ✗ đã thử, bỏ | Qwen3-ASR-0.6B zero-shot | WER 32.92% vs 10.34% PhoWhisper fine-tune | #28 |
| 2.3 | ✅ đang dùng | Qwen3-4B → Qwen3.5-4B | fold lớn 55.79 vs 47.43; final v2 61.89 | #104, #126 |
| 3.2b | ✅ đang dùng | LoRA trên planner, lr 2e-4 | lr 1e-4 kém trên fold lớn (−3.26) | #70 |
| 3.4 | ✗ đã thử, bỏ | RL v1 (nhiều ToolEnv cho mỗi mẫu train) | 63.84 vs 63.52: không đổi; on-policy mở lại trong v5 (D1 #232) | #25 |
| 3.6 | ✗ đã thử, bỏ | DPO cross-fit; DPO r2 trên bản B (v5 T3) | r2 public 62.25 < B 63.21 → giữ B | #173, #239 |
| 3.7 | ✗ đã thử, bỏ | RFT cross-fit (v5 T3) | bỏ phần RFT riêng (chỉ đổi lời lý do, hành động vẫn là gold) | #239 |
| 3.7 | ⏳ đang làm | RFT bằng vết thầy 27B + mẫu T3 đã kiểm (v5 T4/T3), soup 2 seed | fold: 453 **64.13** vs 62.38 (Δ +1.75, P 0.87), tốt nhất trên 453 tới nay; bản 1545 đang train → public | #249 |
| 3.8 | ✗ đã thử, bỏ | Chưng cất từ teacher Qwen3.5-9B | 60.89 vs 64.03 trên 453: dừng | #219 |
| 3.8 | ⏳ đang làm | Teacher Qwen3.8-27B → KD / vết suy luận cho 4B (v5 T4) | vết thầy đã dùng cho RFT (3.7); nhánh KD 27B đang chạy | #249 |
| 3.8 | ✗ đã thử, bỏ | Lý do v2 không thấy gold + trọng số loss lý do | trung tính (+0.01 trên 453) | #214 |
| 3.12 | ✅ đang dùng | Augmentation đổi tên schema (A1, sau đó augfix sửa lỗi lộ tên) | augfix nằm trong bản B 63.21 | #9, #218, PR #186 |
| 3.12 | ◐ đã thử, chưa xong | Hammer masking (che tên ngẫu nhiên 0.3/0.5) | chạy lại sau khi sửa lỗi lộ tên; issue chưa ghi kết quả cuối | #174 |
| 3.14 | ✅ đang dùng | Fine-tune toàn bộ PhoWhisper-large trên audio train (7244) | WER dev291 8.80%; bản train trên đủ 1545 (ASR all) public 63.09 vs 63.21: hoà, giữ 7244 | #73, #263 |
| 4a.1 | ✅ đang dùng | Cắt clip > 30s ở khoảng lặng (R4) | test đạt, mặc định bật | #58 |
| 4a.2 | ✗ đã thử, bỏ | Gợi ý tên cho ASR (ASR_PROMPT), context prompt | 57.48 vs 57.86; context prompt làm entity-error tăng | #13, #120 |
| 4b.4 | ✗ đã thử, bỏ | Prompt v5 | không cộng dồn với think0 (−0.90); giữ v3 | #181 |
| 5.1 | ✗ đã thử, bỏ | Decode ràng buộc (ép khuôn) | không làm: 0 lỗi định dạng, 0 SDK reject trên fold (L10) | #123 |
| 5.5 | ✅ đang dùng | think0: nghĩ ngắn ở bước 0, lý do từ teacher | final v3 think0 62.14 > think mọi bước 61.46 | #148, #177 |
| 9.1 | ✗ đã thử, bỏ | Lấy mẫu k lần + bỏ phiếu (v5 T0, chỉ để đo trần) | vote@4 62.87 < greedy 64.03; trần oracle@4 69.69, 2 model khác nhau ~79 | #235 |
| 6.4 | ✅ đang dùng | Chặn lặp write done:false (rail R6) | mặc định bật | #56, PR #61, #186 |
| 6.8 | ✅ đang dùng | Retry nêu tool được phép sau lỗi tool không có | 1/291 mẫu đổi, điểm không đổi | #200 |
| 6.10 | ✅ đang dùng | Giới hạn số bước planner; giữ call đã làm khi chạm giới hạn | có mẫu partial ở mọi bài nộp final | #126 |
| 7.2 | ✗ đã thử, bỏ | Rail schema ở bước chạy (v5 T1-a) | không cần: 0 tham số lạ, 0 thiếu required, 0 sai enum | #238 |
| 7.4 | ✅ đang dùng | Rail nguồn x-ref: ID phải lấy từ kết quả read, chặn trước SDK (R6) | mặc định bật | #56, PR #61 |
| 7.11 | ✅ đang dùng | Như 6.8: báo lại danh sách tool được phép | xem 6.8 | #200 |
| 8.3 | ✗ đã thử, bỏ | Snapshot prefix cache cho Qwen3.5 | p95 giảm nhưng max 32.1s (timeout) → không bật | #183 |
| 8.5b | ✅ đang dùng | fla + Triton cho Qwen3.5 khi train; causal_conv1d | fla dùng khi train; causal_conv1d không bật (15/291 dòng khác) | #108, #190 |
| 8.9a | ✅ đang dùng | Chặn lặp một token 32 lần (TokenRunGuard) | mặc định bật | #53 |
| 9.3 | ✅ đang dùng | Soup trọng số nhiều seed think0+augfix (bản B) | 2 seed 63.21 → 3 seed 63.69 → **5 seed 63.81** (bản nộp chính, SLM); tăng đều theo số seed nhưng mỗi bước < 2 điểm (hoà theo luật) | #237 |
| 9.3 | ✗ đã thử, bỏ | WiSE-FT (α 0.6/0.8); soup ASR | WiSE-FT thua 7730; soup ASR kém 7244 | #87, #263 |
| 11.6 | ✗ đã thử, bỏ | ASK_BIAS: tăng xác suất hỏi | −1.67 trên nửa A; hỏi nhiều hơn nhưng không đúng hơn | #172 |
| 11.10 | ✗ đã thử, bỏ | Rail hỏi lại theo luật (v5 T1-b) | mô phỏng xong, không bật | #238 |
| 11.10 | ✗ đã thử, bỏ | Như 1.3: dạy model hỏi lại id khi có 2 mục giống nhau (ask_cf) | hoà, dừng (xem 1.3) | #238 |
| 12.5 | ✅ đang dùng | Snap chuỗi tự do và email từ lời nói (R1) | vô hại, không kỳ vọng điểm (0 thay đổi trên 453) | #188, #204 |
| 12.5 | ✗ đã thử, bỏ | Prompt v4 tìm kiếm nguyên văn; snap query; rail chép cụm từ (v5 T1-c) | v4 −0.75 vs v3; snap query không kích hoạt; T1-c không bật | #124, #171, #238 |
| 12.7 | ✅ đang dùng | Prompt v3: khối gợi ý số/giờ; snap ngày và phút | v3 +4.89 trên fold lớn | #105, #188 |
| 12.7 | ✗ đã thử, bỏ | Snap giờ trong ngày | 453/453 hoà, không bật | #204 |
| 12.7 | ⏳ đang làm | Prompt v6 = v3 + lịch 14 ngày (v5 T6-a) | đang chạy lại 2 seed | #242 |
| 12.9 | ✅ đang dùng | vi_itn: số/giờ nói bằng chữ (R5) | mặc định bật | #82 |
| 12.15 | ✗ đã thử, bỏ | Như L0.1-b (N-best) | dừng | #24 |

Ngoài họ (không thuộc ô nào ở L2): thước đo (dev291 #8, fold lớn #64, gate 453 #208, bootstrap ghép cặp #57, entity-error #71, WER ngoài phân phối #120, transcript gold #48 #70 #235); tất định (reset KV cache, #55); chặn rò dữ liệu (PR #94); Docker và đếm tham số (#92, #211); sổ quy luật (#123).

### Chưa ai làm

Đã chạm **42/176** ô L2 (kể cả lựa chọn L0). Các ô còn lại, theo trục:

| Trục | Đã chạm | Ô chưa ai làm |
|---|---|---|
| Trục 6: Điều phối với Env | 3/17 | 6.1, 6.2, 6.3, 6.5, 6.6, 6.7, 6.9, 6.11a, 6.11b, 6.13, 6.14, 6.15, 6.16, 6.17 |
| Trục 7: Kiểm trước khi gọi Env | 3/12 | 7.1, 7.3, 7.5, 7.6, 7.7, 7.8, 7.9, 7.12, 7.13 |
| Trục 11: Chính sách hành vi | 2/13 | 11.1, 11.2, 11.5, 11.7, 11.8, 11.9, 11.11, 11.12, 11.15, 11.16, 11.17 |
| Trục 12: Điền và neo đối số | 4/17 | 12.1, 12.2, 12.3, 12.4, 12.6, 12.8, 12.10, 12.11, 12.12, 12.14, 12.16, 12.17, 12.18 |
| L0.1 Âm thanh đi qua dạng gì | 2/8 | L0.1-c, L0.1-d, L0.1-e, L0.1-f, L0.1-g, L0.1-h |
| L0.2 Sinh hành động theo thời gian | 1/8 | L0.2-a, L0.2-c, L0.2-d, L0.2-e, L0.2-f, L0.2-g, L0.2-h |
| L0.5 Tri thức về tool nằm ở đâu | 1/3 | L0.5-a, L0.5-c |
| Trục 1: Dữ liệu | 5/15 | 1.5, 1.6, 1.7, 1.8, 1.9, 1.10, 1.12, 1.13, 1.14, 1.15 |
| Trục 2: Model nền / kiến trúc | 2/10 | 2.2, 2.4, 2.5, 2.6, 2.7, 2.8, 2.10, 2.11 |
| Trục 3: Huấn luyện | 7/16 | 3.1, 3.2a, 3.3, 3.5, 3.9, 3.10, 3.11, 3.13, 3.15 |
| Trục 4a: Tiền xử lý audio / ASR | 2/10 | 4a.3, 4a.4a, 4a.4b, 4a.6, 4a.7, 4a.9, 4a.10, 4a.11 |
| Trục 4b: Dựng ngữ cảnh văn bản | 1/9 | 4b.1, 4b.2a, 4b.2b, 4b.2c, 4b.3, 4b.5, 4b.6, 4b.7 |
| Trục 5: Tính toán lúc inference | 2/10 | 5.2, 5.3, 5.4, 5.6, 5.8, 5.9, 5.11, 5.12 |
| Trục 8: Hiệu năng / nén | 3/15 | 8.1, 8.2, 8.4, 8.5a, 8.5c, 8.6, 8.7, 8.8, 8.9b, 8.10, 8.11, 8.12 |
| Trục 9: Ensemble / merge | 2/7 | 9.5, 9.7, 9.8, 9.9, 9.10 |
| L0.3 Phân rã mô-đun | 1/3 | L0.3-Một model, L0.3-Router + |
| L0.4 Vị trí quyết định làm / hỏi / `[]` | 1/3 | L0.4-Hai tầng, L0.4-Kiểm sau |

"Chưa ai làm" chỉ nghĩa là không thấy trong issue hoặc PR; không có nghĩa là nên làm. Chọn ô nào làm tiếp thì đối chiếu L3 (số đo ngoài) và mục 8c (khoảng trống ưu tiên).

## 9. Việc còn mở
| Việc | Ghi chú |
|---|---|
| ~~Kiểm chéo thêm phần 2 bằng họ model khác~~ | **Xong 02/11** (Codex kiểm lại toàn bộ L3 cũ, mục 8) |
| ~~A2 nhóm âm thanh: ASR train, lỗi token đối số, đếm token thật~~ | **Xong 02/11** (mục 4F, từ transcript có sẵn, không chạy job). Còn: đặc trưng người nói; lượt lịch sử (không có gold); đo trên 453 mẫu hoặc tập giữ app |
| ~~9 dòng ⚠ vẫn sai, 2 dòng chưa kiểm, kiểm chéo việc G~~ | **Xong 02/11** (mục 8). Đã duyệt: 11 dòng không có số đo **bỏ**; 3 dòng không mở được bản gốc **giữ, không dùng làm căn cứ** |
| Chọn L0.1 (cascade hay speech-LLM) | Bằng chứng tài liệu trái chiều, không có số tiếng Việt. **Đã có số tách lỗi ASR/planner trên dev291 (AU1, AU2): ASR mất 7,5 điểm proxy, oracle transcript 72,3.** Còn cần: đo tách lỗi ASR/planner trên fold lớn (app lạ) |
| ~~Kiểm chéo việc G bằng họ model khác~~ | **Xong 02/11** (Codex, mục 8). 11.9-g không mở được sau hai lượt: đã bỏ |
| ~~Kiểm lại ý nghĩa ở L3 phần 1, phần 2~~ | **Xong 02/11** (mục 8): 766 dòng ngoài A2 |
| ~~18 dòng L3 cũ Codex không mở được bản gốc~~ | **Xong 02/11** (mục 8): 14 dòng giữ có số theo bản gốc, 5 dòng bỏ (gồm 11.9-g) |
| ~~Rà lại L4 sau lượt kiểm L3 cũ~~ | **Xong 02/11** (mục 8): sửa 2 dòng số không nguồn |
| ~~A1 chưa bão hòa~~ | **Xong 03/11** (mục 3, "Bổ sung 03/11"): ma trận phủ 181 câu đặc tả, +5 mục, sửa 12 mục. Câu từ portal ngoài `dac-ta.md` (lịch, quota) chỉ kiểm được trong phạm vi bản đã chép |
| **Người dùng quyết: D1b (nhiều ToolEnv trên train)** | Astra đề nghị chuyển thành câu hỏi BTC vì luật "exactly one ToolEnv per sample" không nêu ngoại lệ train; trái quy ước "mập mờ-tận dụng" đã duyệt nên chưa áp. Ảnh hưởng: replay gold lấy hash, RL dùng env làm thưởng (trục 1, 3) |
| ~~Kiểm toàn bộ L3 theo bộ quy tắc, kiểm chữ L4, chạy lại A2, đối chiếu A1, dò ngoài khung~~ | **Xong 03/11** (mục 8, 8c) |
| ~~Thêm 4 họ từ dò ngoài khung và làm mù độ phủ~~ | **Xong 03/11** (mục 8): 4 họ gắn vào L2/L3/L4; 81 dòng L3 từ 5 bản mù. Còn: cột "Luật BTC" và "Ngôn ngữ, giọng" của dòng mù |
| ~~Hỏi BTC 4 ẩn số đo giờ (mục 8b)~~ | **Đổi 03/11** (người dùng): không hỏi BTC, tìm tiền lệ. **Xong** (#311): `competition-lessons.md` mục 3; Q1–Q4 vẫn chưa xác định, có thiết kế an toàn |
| Thử các nhóm khoảng trống ưu tiên cao (mục 8c: G01, G03, G04, G05, G08, G13, G18) | Giả thuyết; ablation trên holdout train |
| 10 dòng L3 chưa mở được bản gốc và 15 dòng script không tìm thấy câu trích | Đã bỏ hoặc ghi trạng thái ở từng dòng; không dùng làm căn cứ |

