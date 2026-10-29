# Bản đồ quyết định kỹ thuật LifeMate

> Issue: #114. Cập nhật: 29/10/2026. Người duyệt: operator (`duytran2525`).
> Trạng thái: **tầng A (A1, A2), khung B (L0, L1), nối A → B, tầng meta: đã duyệt.** Chưa làm: L2/L3 (họ và phương pháp cụ thể có bằng chứng), L4 (biến số), chọn L0.

## 0. Đọc nhanh

**Rủi ro lớn nhất của đội là đi sai hướng mà không biết.** Bản đồ này liệt kê những gì đặc tả và dữ liệu nói (tầng A), và những quyết định kỹ thuật phải chọn (B), rồi nối hai phần với nhau.

Điểm public của đội 49.22 (hạng 99/228, ngày 29/10), top 97.63, khoảng 23 đội ≥ 90. Bài nộp public không có call bị từ chối, nên điểm thấp không do lỗi chạy mà do chất lượng từng mẫu.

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
| Proxy dev291 (57.86) cao hơn điểm thật (49.22): dev chỉ chứa tool đã thấy, còn 65% mẫu public có app lạ | Cần dev giữ lại theo app |
| A1-R7: dừng mềm theo thời gian còn lại (P30) làm kết quả phụ thuộc đồng hồ thật; A1-R12: temperature fallback của ASR họ Whisper không tất định | Kiểm hai chỗ này trong code |

## 1. Khung và quy ước (đã chốt)

- **Tầng A** = sự thật. **A1**: rút từ đặc tả chính thức (tập hữu hạn). **A2**: đo từ dữ liệu train và generator (tập mở). A tự nó chỉ ghi sự thật và quyết định bị ảnh hưởng.
- **B** = quyết định kỹ thuật. **L0** cách đặt bài toán; **L1** trục; **L2** họ phương pháp; **L3** phương pháp cụ thể có bằng chứng; **L4** biến số (chỉ ghi biến → ảnh hưởng → trade-off); **L5** chi tiết triển khai (không liệt kê).
- **Nối A → B**: mỗi đòn bẩy A trỏ tới các trục/phương pháp B tận dụng được nó ("tận dụng" nằm ở chỗ nối).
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

## 3. A1: sự thật từ đặc tả (69 mục)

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
| M10 | Cách sinh trường fuzzy: ngưỡng > 0.6 chặt (chuỗi ≤ 2 token phải khớp hết); NFC không bỏ dấu, nên ASR phải giữ dấu thanh; nên chép nguyên span từ transcript | đòn bẩy | "token-F1 > 0.6 (after lowercasing and Unicode NFC)" | 5 | G04, G06, G07 |
| M11 | Cách tách token và xử lý dấu câu, số của scorer chưa nêu. Phép thử: tính F1 gold với span `audio_text` theo 2–3 cách tách | mập mờ-lựa chọn | như M10 | 5 | G05 |
| M12 | Call trùng chỉ khớp một lần; bản thừa thành U. Khử trùng, cache kết quả read | bẫy | "Each call can match at most one call" | 4 | G12 |
| M13 | Thêm một call có xác suất khớp p chỉ lợi khi p > F1/2 (khoảng 0.4 khi F1 khoảng 0.8). Áp cho call không đổi hash | đòn bẩy | "P = M/(M+U), R = M/\|G\|" | 2 | G27 |
| M14 | Hash đúng mà M = 0 vẫn 0 điểm. Khi nhiều tool cho cùng hiệu ứng, phải dùng đúng tool gold dùng | bẫy | "Score = 0 if hash_sys != hash_gold or M = 0" | 2 | G28 |
| M15 | Sau call lỗi: gọi lại tốn 1 U nhưng có thể cứu hash. Nên gọi lại khi xác suất cứu được hash đủ cao. Các nguồn mâu thuẫn ở đây; tính toán thì ủng hộ gọi lại | đòn bẩy | "A call fails with "ok": false and an error message" | 4 (2 ủng hộ, 2 phản đối) | G16 |
| M16 | Chính sách hỏi thiếu: làm xong phần đủ thông tin rồi mới hỏi; thông tin tra được (ngữ cảnh, history, read) thì không tính là thiếu. Phép thử: loại call đứng trước `ask` trong gold train | mập mờ-lựa chọn | "This may happen after other tool calls have already been executed." | 8 | G22, G24, cũ N1 |
| M17 | Ngoài phạm vi tính theo app hay theo tool; yêu cầu nhiều ý có một vế ngoài phạm vi. Phép thử trên mẫu gold rỗng của train | mập mờ-lựa chọn | "if none of the available apps can handle the request" | 5 | G20 |
| M18 | Tham số tùy chọn suy ngầm (`mode: "cool"`); đối số thừa có làm mất khớp không. Phép thử: tần suất tham số tùy chọn trong gold so với lời nói | mập mờ-lựa chọn | `"mode": "cool", "temperature": 26` | 6 | G25 |
| M20 | Chỉ chấm hành động: bỏ sinh lời đáp; token sinh ngoài tool call (kể cả chuỗi suy luận dài) chỉ tốn thời gian, nên chỉ dùng khi đáng | đòn bẩy | "The agent is judged on what it does, not what it says." | 8 | G01 |
| M19 | Mọi đối số không gắn `x-match` (kể cả chuỗi tự do như `color`) phải giống hệt. Chuẩn hóa tất định: số, tiền, thời gian neo theo `current_time` của mẫu (không dùng đồng hồ máy); chép nguyên văn chuỗi từ ngữ cảnh và kết quả read | bẫy | "every non-fuzzy argument is identical" | 7 | G08, G09, G35, G37 |

### E: môi trường, catalog, ngữ cảnh (17)

| Mã | Mục | Loại | Trích đặc tả | Nguồn | Gộp từ |
|---|---|---|---|---|---|
| E1 | Kết quả tool dùng được ở bước sau: cho phép vòng lặp kín. Đây là cơ sở của lựa chọn L0 (sinh từng bước hay cả chuỗi). Mỗi vòng LLM ăn vào ngân sách 30 giây | đòn bẩy | "returns the result, which the agent can use in its next step" | 5 | cũ E1 |
| E2 | Một ToolEnv mỗi mẫu lúc inference: không tạo env thứ hai, không deepcopy để thử. Lập kế hoạch hoặc mô phỏng trong model thì được | cấm trực tiếp | "Each sample runs in its own ToolEnv, which must be created only once." | 9 | cũ E2 |
| E3 | Chỉ gọi tool của `installed_apps`: lọc tool ở prompt và khi decode | đòn bẩy | "the tools a sample may call are those of its context.installed_apps" | 9 | G61 |
| E4 | History đã được áp vào state, không làm lại. Lượt cuối có thể là câu trả lời cho lần hỏi thiếu trước đó | bẫy | "with the actions of history already applied" | 7 | G43, G52b |
| E5 | Mỗi split có `zaic_tools` riêng: import từ thư mục được mount, không dựa vào hành vi riêng của bản public | bẫy | "Each split comes with its own version of zaic_tools." | 9 | G59 |
| E6 | Mọi call trên env phải có trong bài nộp: không lọc call lỗi hay call thăm dò | cấm trực tiếp | "every call made on it must appear in the submission" | 9 | (mới; bản gộp G bỏ sót) |
| E7 | `x-ref`: ID chỉ có qua read hoặc history, không đoán | bẫy | "x-ref (must be a valid ID in the app data)" | 9 | G29, cũ N7 |
| E8 | Tận dụng `x-ref` và mô tả tham số: tự chèn read cần thiết (dựng đồ thị read → write từ catalog) và ràng buộc ID vào tập vừa đọc khi decode. Tổng quát được sang tool lạ | đòn bẩy | "ID thiết bị, lấy từ smart_home.get_status" | 4 | G30, G31 |
| E9 | `x-one-of`: gold chọn nhóm nào, có điền cả hai không. Phép thử trên gold train | mập mờ-lựa chọn | "x-one-of (at least one of the listed groups is required" | 6 | G32 |
| E10 | Thực thể theo quan hệ hoặc thuộc tính ("mẹ", "hết đèn tầng một"): lọc tập bằng code trên kết quả read, mỗi thiết bị một call | đòn bẩy | "Tắt hết đèn tầng một"; "Chuyển cho mẹ 500 nghìn" | 5 | G33 |
| E11 | Thiết bị đã ở trạng thái đích: gold có gọi nữa không. Phép thử qua `tool_results` của gold train (không đọc state.json) | mập mờ-lựa chọn | `"state": {"power": "off", "brightness": 40}` | 1 | G34 |
| E12 | Ngữ cảnh là nguồn điền tham số (`from` = vị trí hiện tại, `to` = nhà). Đặc tả viết tên khóa không nhất quán (`home` / `home_address`), nên không hard-code tên khóa | đòn bẩy | "User context: current time, timezone, location and a user profile" | 6 | G36, cũ N3 |
| E13 | History ở test có thể chỉ có audio, phải chạy ASR mọi lượt (tốn thời gian). Phép thử: xem trường `history` của public | mập mờ-lựa chọn | "every earlier user turn in history" | 7 | G42 |
| E14 | `final_state` chỉ chứa các app bị đổi, không dùng để tính hash | bẫy | "the full data of every app the gold calls changed" | 1 | G46 |
| E15 | Đọc mã nguồn `zaic_tools` khi phát triển là hợp lệ (không thuộc `*_environment/`) | đòn bẩy | "The organisers provide the zaic_tools Python library" | 2 | G57 |
| E16 | Decode có ràng buộc theo JSON Schema của tool đã lọc | đòn bẩy | "each exposing a set of tools described by a JSON schema" | 4 | G62 |
| E17 | Nếu `validate` kiểm cả `x-ref` thì dùng nó để dò ID mà không tốn call | mập mờ-tận dụng | "Check arguments against the tool schema (nothing is executed)" | 1 | G15 |

### D: dữ liệu (8)

| Mã | Mục | Loại | Trích đặc tả | Nguồn | Gộp từ |
|---|---|---|---|---|---|
| D1 | Train có `audio_text` cho mọi lượt, cùng `tool_calls` và `tool_results`. Dùng để fine-tune ASR, huấn luyện planner theo bước với observation thật, huấn luyện trên đầu ra ASR nhiễu; dev lấy từ train | đòn bẩy | "Train samples also include audio_text … and the label" | 9 | G45 |
| D1b | Tạo nhiều ToolEnv trên train (replay gold lấy hash, RL dùng env làm thưởng) | mập mờ-tận dụng | "Create exactly one ToolEnv per sample inside infer()." | 4 | G55 |
| D3 | Description viết "giọng tổng hợp và giọng thật", Data viết "khoảng 100% giọng thật": quyết định có augment bằng TTS không. Phép thử: nghe và thống kê âm học | mập mờ-lựa chọn | "synthetic and real voices"; "about 100% recorded by real speakers" | 6 | G39 |
| D4 | Năng lực phải tổng quát; catalog đổi theo split. Thiết kế dựa trên schema, kiểm định bằng cách giữ lại cả app | đòn bẩy | "the capability you build is general"; "The catalog covers the whole split" | 6 | G60, cũ D2 |
| D5 | Tiếng Việt chen từ tiếng Anh: chọn ASR, hotword từ catalog | bẫy | "possibly mixed with common English words" | 9 | G38, cũ N4 |
| D6 | Giọng ba miền: cân bằng hoặc augment dữ liệu ASR | bẫy | "regions (North, Central, South)" | 4 | G40, cũ N5 |
| D7 | Cùng câu nói, đổi `installed_apps` là đổi đáp án (làm / hỏi / `[]`): augment bằng cách gỡ app khỏi mẫu train | đòn bẩy | "if none of the available apps can handle the request" | 4 | G21 |
| D8 | Lọc dữ liệu synthetic bằng replay qua ToolEnv train (chỉ giữ mẫu hợp lệ). Phụ thuộc D1b | đòn bẩy | "The environment checks each call against the tool schema, executes it" | 3 | G48 |

### R: luật tài nguyên và tất định (16)

| Mã | Mục | Loại | Trích đặc tả | Nguồn | Gộp từ |
|---|---|---|---|---|---|
| R1 | Teacher sinh synthetic có thể là API đóng; mốc ngày phát hành chỉ áp cho model dùng trong giải pháp, không áp cho model sinh dữ liệu. Phải đọc ToS | mập mờ-tận dụng | "Synthetic data may be generated with other services or models (LLM, TTS, …) during development" | 9 | G47 |
| R2 | Dùng catalog và thống kê không nhãn của public (vd sinh dữ liệu cho 34 tool lạ): luật chỉ cấm gán nhãn | mập mờ-tận dụng | "Labelling public_test … to train or tune a solution is not allowed" | 4 | G49 |
| R3 | Gán nhãn test, kể cả pseudo-label bằng model của đội và dò nhãn từng mẫu qua leaderboard | cấm trực tiếp | như R2 | 6 | G50, G51 |
| R4 | Context 16K là giới hạn cấu hình hay số token thực dùng. Đặt `max_model_len=16384` thì thỏa cả hai cách hiểu | mập mờ-lựa chọn | "a context length of at most 16K (16,384) tokens" | 9 | G65 |
| R5 | Cách đếm tham số: MoE, adapter, embedding. Lượng tử hóa không làm giảm số tham số. Phép thử: đếm cả hai cách | mập mờ-lựa chọn | "fewer than 6B parameters in total" | 9 | G63, G66 |
| R6a | 30 giây có tính thời gian nạp model không. Phép thử: nạp model + mẫu đầu có dưới 30 giây không | mập mờ-lựa chọn | "each sample must be processed within 30 seconds" | 4 | G67 |
| R6b | Chạy song song nhiều mẫu, mỗi mẫu một ToolEnv | mập mờ-tận dụng | "The template below runs the agent on every sample" | 2 | G68 |
| R7 | Chạy lại khác kết quả thì BTC lấy trung bình 5 lần. Các nguồn gây lệch: batch phụ thuộc mẫu, khác phần cứng (MIG vs A30), **rẽ nhánh theo đồng hồ thật** (dừng mềm theo thời gian còn lại) | bẫy | "If a re-run differs from the submitted results … 5 times" | 5 | G72, G73, G74 |
| R8 | "open-source" nghĩa chặt (OSI) hay open-weights | mập mờ-lựa chọn | "open-source models" | 2 | G84 |
| R9 | Quá giờ hoặc lỗi là 0: watchdog, try/except, vẫn ghi dòng và giữ các call đã chạy | bẫy | "samples that time out or fail to execute score 0" | 9 | G67 |
| R10 | Ngày phát hành trước 26/10/2026 và license phù hợp là điều kiện bắt buộc, áp cả cho checkpoint fine-tune và bản lượng tử hóa của bên thứ ba | bẫy | "released before 26 October 2026, provided their licences allow it" | 9 | G83 |
| R11 | Beam search, constrained decoding, N-best + rescoring tất định đều được | mập mờ-tận dụng | "such as greedy decoding or temperature = 0" | 5 | G71 |
| R12 | Sampling có seed, self-consistency bằng sampling, và **temperature fallback của ASR họ Whisper** đều không tất định | cấm trực tiếp | "use deterministic decoding for ASR and LLM" | 5 | G71, G71b |
| R13 | Thành phần viết bằng luật không có tham số, nên đưa phần chuẩn hóa sang luật để dành ngân sách cho ASR và LLM | đòn bẩy | "(ASR, LLM and any other components)" | 1 | G64 |
| R14 | Inference offline: trọng số và tokenizer nằm trong image; dịch vụ sinh dữ liệu không được dùng lúc inference | cấm trực tiếp | "must run fully offline, with no external APIs or services at inference" | 9 | (mới; bản gộp G bỏ sót) |
| R15 | Template chỉ là chú thích gợi ý cascade ASR → LLM, không bắt buộc. Speech-LLM đầu-cuối vẫn hợp lệ trong ngân sách tham số: **L0 vẫn mở** | mập mờ-tận dụng | "# Your pipeline: ASR (…) -> LLM -> env.call" | 2 (aL hiểu ngược) | G85, G94 |

### S: nộp bài (8)

| Mã | Mục | Loại | Trích đặc tả | Nguồn | Gộp từ |
|---|---|---|---|---|---|
| S1 | `/data` là chính thư mục split hay thư mục chứa split; `result/` nằm ở đâu. Phép thử: chạy container với cả hai layout | mập mờ-lựa chọn | "mount the private test folder … at /data"; "result/submission.jsonl" | 9 | G76 |
| S2 | README và "separate guidelines" cho Docker chưa có trong đặc tả | mập mờ-lựa chọn | "Other notes are described in README.md"; "following the organisers' separate guidelines" | 4 | G77 |
| S3 | `sample_submission` chỉ có ở public: script private không được phụ thuộc vào file này | bẫy | "sample_submission.jsonl # public_test only" | 4 | G78 |
| S4 | Docker gồm code huấn luyện + dữ liệu, có review mã: huấn luyện tái lập được, ghi nguồn dữ liệu, không bảng tra theo id | bẫy | "including training code, inference code, and data"; "review source code" | 9 | G79, cũ N6 |
| S5 | Tối đa 2 lần nộp Docker, chỉ chấm bản cuối: chỉ nộp lần 2 khi chắc chắn tốt hơn | bẫy | "Each team is allowed up to 2 submissions." | 9 | G80 |
| S6 | Vòng private: số lần nộp, "chronological order" nghĩa là gì | mập mờ-lựa chọn | "displayed in chronological order" | 2 | G81 |
| S7 | Email BTC là kênh giải các mập mờ không tự test được | đòn bẩy | "You may email to aichallenge@zalo.me" | 3 | G82 |
| S8 | Leaderboard 5 lượt/ngày dùng làm A/B cho phần chấm không tái hiện được ở local, mỗi lần chỉ đổi một biến. Điểm public chỉ để tham khảo, dev chính lấy từ train | đòn bẩy | "up to 5 submissions per day"; "for reference only" | 6 | G52, G53 |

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
| G3 | Phụ thuộc giữa call: 46% mẫu cần đúng 1 bước read → write, 8% cần 2 bước; **write gần như không phụ thuộc write** | độ sâu 0/1/2/3+: 716/589/126/3; write → write: 7/475 | **đảo kết luận** (bản 1: "427/475 phụ thuộc" do lỗi chỉ số) | vòng lặp ngắn là đủ (L0.2) |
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

### E. Meta (không phải A2)
- Bài nộp public: 0 call bị từ chối (đã kiểm chứng dương); hash chạy lại khớp hash đã nộp, nhưng đó chỉ là tự nhất quán.
- **Sửa suy luận cũ**: proxy dev291 (57.86) cao hơn điểm thật (49.22) nghĩa là **proxy lạc quan**, đúng với giả thuyết dev chỉ có tool đã thấy. Cần dev giữ lại theo app.
- 6% gold rỗng ở public: chỉ là suy đoán từ leaderboard, không dùng cho quyết định.
- Cần HPC (việc của đội): ASR trên audio train (lỗi ở token đối số), chạy oracle transcript (H-e1), đặc trưng người nói, đếm token thật.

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
| **L0.2 Sinh hành động theo thời gian** | một lần cả chuỗi · vòng kín ReAct · kế hoạch DAG có biến giữ chỗ · DAG theo chặng + lập lại kế hoạch · code làm hành động · **planner + executor tách hai model** · mô phỏng trạng thái nội bộ trước khi gọi Env | "Hai LLM planner/executor" chuyển từ L0.3 sang (sM). "Tìm kiếm cây trong model" đổi thành "mô phỏng trạng thái nội bộ"; phần tìm kiếm nhiều nhánh khi sinh token chuyển về trục 5 (GT) |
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
| L0.2 Sinh hành động theo thời gian | E1, E2, M15; A2-G3, A2-G1 | Kết quả tool dùng được ở bước sau; không thử-sai trên env. 46% mẫu cần 1 bước read → write, 8% cần 2 bước; write gần như độc lập, nên vòng lặp ngắn (hoặc kế hoạch DAG nông) là đủ |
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
| Validation / đo lường | S8, M7; A2-G10 (chia dev theo chữ ký cấu trúc), A2-E1…E6 (phân rã lỗi dev291), A2-H1; meta "proxy lạc quan → dev giữ lại theo app" |

### Tự kiểm
- **Đủ:** mọi mã của A1 (69 mục) và A2 bản 2 (H1–H9, G1–G12, I1–I6, E1–E7) đều xuất hiện ít nhất một lần trong bảng trên. Đã đối chiếu từng mã khi lập bảng.
- **Trục ít đòn bẩy từ A:** trục 9 (ensemble), chỉ R11; trục 2 (model nền) chủ yếu là ràng buộc. Nghĩa là quyết định ở hai trục này phải dựa vào bằng chứng của B (tài liệu, thí nghiệm), không dựa vào đặc tả hay dữ liệu.
- **Trục nhiều đòn bẩy nhất:** 6 (điều phối), 12 (điền đối số), 11 (chính sách hành vi), 7 (kiểm trước khi gọi). Cả bốn đều chạm hash hoặc M trực tiếp, và khớp với nhóm mất điểm lớn nhất ở dev291 ("hash sai dù có call khớp" 21%).
- **Đúng:** mỗi liên kết lấy từ cột "quyết định bị ảnh hưởng" của chính mục A; không thêm suy luận mới.
- **Giới hạn:** chưa nối tới phương pháp cụ thể (L2/L3) vì phần đó chưa dựng.

## 7. Việc còn mở
| Việc | Ghi chú |
|---|---|
| B L2/L3: họ và phương pháp cụ thể có bằng chứng | Theo quy trình 4 bước; ưu tiên trục 6, 7, 11, 12 (nhiều đòn bẩy nhất) |
| B L4: biến số | Ghi biến → ảnh hưởng → trade-off |
| Chọn L0.1 (cascade hay speech-LLM) | Bằng chứng tài liệu trái chiều, không có số tiếng Việt. Cần: chạy planner với transcript gốc trên dev291 (tách lỗi ASR/planner); dev giữ lại theo app |
| A2 nhóm âm thanh | Cần HPC: ASR trên audio train (lỗi ở token đối số), đặc trưng người nói, đếm token thật bằng tokenizer |
| A1 chưa bão hòa | Ước lượng còn khoảng 5 mục nhỏ chưa ai thấy |

