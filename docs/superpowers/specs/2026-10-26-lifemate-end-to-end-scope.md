# LifeMate end-to-end — phạm vi cho các session tiếp theo

## Yêu cầu mới

Người dùng muốn đưa dataset vào thư mục workspace local, phát triển lời giải từ starter đến end-to-end theo các phase nhỏ và chuyển việc sang session mới bằng handoff prompt. Nhóm có **4 thành viên**, README/tài liệu hướng dẫn phải dùng chung, không cá nhân hóa hoặc giới hạn số người tham gia.

Đây là **phạm vi/định hướng và tài liệu bàn giao**, không phải bằng chứng đã code lời giải hoàn chỉnh. Lựa chọn ASR/LLM/backend, quyền sử dụng weights, phần cứng và hợp đồng Docker chưa được chốt; từng quyết định phải được kiểm chứng tại phase tương ứng. Không lấy tài liệu này làm giấy phép để tự đoán model, tạo số đo hoặc đánh dấu tất cả phase hoàn tất.

## Bổ sung quyền và routing công cụ/HPC

Sau handoff đầu tiên, người dùng cho phép cài toàn bộ công cụ hợp lệ cần thiết theo phase, Docker application/data nặng ưu tiên ổ E, và yêu cầu dùng `.agents` cho code/train trên server trường. [AUTHORIZATION.md](../../handoff/AUTHORIZATION.md) quy định chi tiết; `AGENTS.md` root là entry point mới. Không phải quyền reboot/phí/dọn dữ liệu hoặc bypass Slurm/site policy. Các phase P01.a (local tools) và P01.b (HPC preflight) tách riêng, chưa thực hiện. Audit quyền này không tự cài Docker hoặc submit training.

## Mục tiêu

Xây dựng pipeline offline: audio cuối và user history → ASR → context/schema → planner theo từng bước → SDK đúng split → đầy đủ tool calls và state hash → UTF-8 submission JSONL. Có dev evaluation hợp lệ, giới hạn tài nguyên, khả năng tái lập, batch inference và Docker theo hướng dẫn BTC.

**Tiếp tục code đang có**, không tạo project rỗng hoặc viết lại toàn bộ starter. Phạm vi cũ “chỉ demo, chưa làm model” là trạng thái của bản starter; yêu cầu mới cho phép lập lộ trình làm model thật ở các phase sau, không xóa các ràng buộc cuộc thi.

## Dữ liệu local và Git là hai việc khác nhau

- Có thể đặt dataset tại `E:\LifeMate\dataset\train+public_test` trên máy hiện tại.
- `DATA_ROOT` phải là thư mục trực tiếp chứa `train/`, `public_test/`, sau này `private_test/`.
- Quan sát đầu phiên: root cũ còn tồn tại, root mới chưa có. Trong lúc tạo handoff, dữ liệu đã xuất hiện tại `E:\LifeMate\dataset\train+public_test`; root cũ `E:\dataset\train+public_test` không còn được quan sát thấy. README/VERSION và `inspect` hai split ở root mới đã được kiểm tra. Trợ lý không thực hiện move/copy/delete dữ liệu.
- Nếu người dùng chọn layout khác, xác minh bằng README/VERSION/manifest ở root, không dò file môi trường.
- `dataset/` là dữ liệu local bị Git bỏ qua, **không được commit/push**, kể cả repository private.
- Không tự thực hiện lệnh chuyển/copy toàn bộ dataset. Tôn trọng việc người dùng tự quản lý gói gốc; không đọc/copy/parse `*_environment/` bằng code của solution.
- Khi dataset nằm dưới workspace, cần bảo vệ cả Git, Docker build context, package build và lệnh tìm kiếm/đóng gói toàn repo. Không dùng `git add -f`, không gửi dataset cho agent/web service hoặc CI artifact.

## Các hướng kỹ thuật

- Hướng khuyến nghị: ASR nhỏ + LLM nhỏ hỗ trợ tool calling; phù hợp cấu trúc plugin đang có và dễ tách lỗi.
- Speech-to-tool trực tiếp: chỉ xem xét nếu chứng minh được lợi ích và tuân thủ ngân sách; là thay đổi kiến trúc cần thống nhất trước.
- Rule-based/fake demo: giữ để test hạ tầng, không quảng bá là giải pháp hiểu audio thật.

**Chưa có model/backend nào được chọn hoặc duyệt.** Model manifest phải chứa revision, license, thời điểm phát hành, số tham số và đường dẫn artifact; tải/huấn luyện nặng chỉ sau khi kiểm tra tài nguyên và phạm vi được phép.

## Global Constraints

- Python 3.10+; giữ core nhẹ, dependencies ML là optional và khóa theo backend đã chọn.
- Dataset/SDK BTC/weights/outputs/secrets không được Git theo dõi hoặc phát tán.
- Solution không đọc/copy/parse bất kỳ file nào dưới `*_environment/`; chỉ SDK BTC tự nạp.
- Một ToolEnv cho mỗi mẫu trong một run; không reset/clone để thử các phương án.
- Đổi split phải dùng runtime đúng split trong process phù hợp; không dùng SDK train để chạy public/private.
- Không dùng raw state/full-state debug API hoặc nhãn/transcript gold làm đầu vào planner inference.
- Không replay history; chỉ hành vi của yêu cầu cuối được xuất thành execution log hiện tại.
- Chỉ được gọi installed tool names của mẫu cộng `sys.ask_missing_info`; giữ cả calls bị từ chối đã thực thi.
- Calls và hash của submission lấy từ `env.get_tool_calls()` và `env.get_state_hash()`.
- Không gán nhãn public/private test để train/tune; dev chỉ từ train hoặc dữ liệu được phép.
- Inference hoàn toàn offline; không gọi API/dịch vụ ngoài hoặc tải weights khi chạy.
- Toàn hệ thống <6B tham số; LLM <5B; context tối đa 16,384 tokens.
- Runtime tối đa 30 giây/mẫu trên cấu hình chấm BTC; không chứng nhận bằng số trung bình hoặc giả định máy local tương đương A30.
- Seeds/decoding phải deterministic; mọi báo cáo chất lượng/tốc độ phải có evidence thật.
- Không tạo hash giả/prediction rỗng để che timeout, model crash hoặc task chưa hoàn thành.

Các giới hạn theo nguồn đã đọc ngày 26/10/2026; khi BTC cập nhật, phải đối chiếu và ghi thay đổi, không âm thầm bỏ luật cũ.

## Ranh giới từng phase

- Mỗi phase chỉ có **một đầu ra chính**, một bộ kiểm tra chấp nhận và một báo cáo handoff.
- Tách quyết định model, implementation và benchmark; không gộp tải model + ASR + planner + Docker vào một phase.
- Trước code phase: khóa hợp đồng nhỏ, tên file/API/test, viết plan TDD cho đúng phase đó.
- Nếu phát hiện phase quá rộng, tách thành phase con và cập nhật tracker trước khi code.
- Mặc định một phase/session, trừ batch operator giao rõ. Yêu cầu hiện tại là **P00 → P01 → P01.a → P01.b → P02 → P03 → P04 → P05** trong session tiếp theo: nghiệm thu/report từng phase rồi tự tiếp tục, dừng sau P05 và handoff P06 hoặc sớm hơn nếu blocked/cần phối hợp quyền. Không thực hiện P06–P29, không gộp phase hay bỏ qua dependency.
- Có thể chia bốn mảng ASR/history, planner, data/runtime, evaluation/deployment. Một người/agent ghi vào một branch/workspace tại một thời điểm; không tự chạy subagents khi chưa được yêu cầu.

## Chứng minh hoàn thành end-to-end

Không chỉ tests xanh: cần model artifacts hợp lệ, ASR/planner thật, pipeline không lộ gold, SDK đúng, output đầy đủ, dev evaluation có giới hạn công bố rõ, thời gian/tham số/VRAM được đo, deterministic rerun và container offline chạy đúng hợp đồng BTC. Public/private ranking không được hứa hoặc tự dựng. Private compatibility chỉ kiểm được sau khi BTC phát hành gói private.

Scorer đầy đủ và Docker mount/entrypoint là dependency cần xác nhận. Không có scorer chuẩn thì chỉ báo metric chẩn đoán/proxy, không gọi là điểm chính thức. `label.final_state` chỉ chứa app thay đổi, không đủ để tự hash state chuẩn; không tạo ToolEnv thứ hai để chạy gold nhằm làm đường tắt.

## Không làm trong phiên tạo handoff

Không chuyển dataset; không sửa product code; không tải model; không cài ML stack; không huấn luyện; không chạy public/private inference; không nộp portal; không thay repo visibility/billing. Phiên này chỉ viết tài liệu, kiểm baseline và bảo đảm đường dẫn dữ liệu được ignore.
