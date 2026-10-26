# LifeMate starter — thiết kế phạm vi cơ bản

## Phạm vi đã thống nhất

Người dùng đồng ý starter chạy được, ASR/planner giả lập cho demo, kiểm thử, adapter SDK, hướng dẫn cộng tác; yêu cầu tiếp tục và tạo repo private mới `lifemate-starter`. Workspace: `E:\LifeMate`. Triển khai trực tiếp trong workspace mới, trên nhánh bootstrap; chưa có code/nhánh cộng tác để bảo vệ. Không dùng subagent khi chưa được yêu cầu.

## Mục tiêu và giới hạn

- Python 3.10+, core chỉ thư viện chuẩn; setuptools chỉ phục vụ đóng gói.
- Đọc manifest/catalog từ root ngoài repo, ví dụ `E:\dataset\train+public_test`.
- Bỏ label/audio_text khỏi đầu vào inference; không replay lịch sử.
- Không đọc/copy/parse file dưới `*_environment/`; chỉ SDK chính thức tự nạp khi cần.
- Một ToolEnv/mẫu/run; runtime đúng split; lấy mọi calls và hash từ SDK.
- Demo có dữ liệu tự tạo, transcriber/planner giả lập, môi trường in-memory tự tạo. Không phải lời giải ASR/LLM và không phải simulator/hash chính thức.
- Không nộp public/private test, không tạo nhãn test, không tải mô hình, không huấn luyện, không tự chấm điểm chính thức.
- Không đưa dataset, SDK BTC, trọng số, outputs hoặc secrets vào Git; remote private.

## Các hướng và lựa chọn

1. Starter module hóa + demo giả lập: chọn theo phạm vi người dùng đồng ý; nhẹ, dễ chia việc, chạy CI không có dataset/GPU.
2. ASR + LLM thật ngay: hoãn vì cần chọn model, license, tốc độ và ngân sách tham số.
3. Notebook/rules đơn lẻ: không chọn vì khó mở rộng và cộng tác.

## Thành phần

- `data.py`: Dataset(root, split), load_samples(), load_catalog(), sanitize input, resolve audio paths; từ chối traversal, symlink ra ngoài audio, duplicate IDs, dữ liệu không hợp lệ.
- `catalog.py`: lọc tool schema theo từng installed tool name, thêm sys; giữ nguyên extension x-ref/x-match/x-one-of.
- `contracts.py`: Sample, ToolCall, Request, Observation và Protocol Transcriber/Planner/Environment.
- `agent.py`: build_request và run_sample; gọi planner theo từng bước, validate trước khi call, chuyển quan sát về planner, dừng khi hỏi thêm/thành công hoặc hết giới hạn. Max 8 quyết định; deadline 30 giây dạng cooperative, không bảo đảm ngắt model bị treo.
- `runtime.py`: import SDK ngoài repo, chặn cached module khác split; factory giữ ID đã tạo; chỉ expose validate/call/log/hash, không expose full state cho planner.
- `submission.py`: kiểm cấu trúc, hash hex 64 ký tự, ID coverage; JSONL nghiêm ngặt; writer không ghi đè, không ghi vào dataset.
- `demo.py`: ba kịch bản tự tạo: nhiều bước, hỏi thiếu thông tin, không call; không đọc dataset.
- CLI: `demo`, `inspect`, `validate`; không cung cấp inference giả trên dataset thật. Người làm tiếp cắm ASR/planner thật vào run_sample.
- README/CONTRIBUTING/roadmap + CI unittest Python 3.10/3.12 Windows/Linux.

## Cách chứng minh

Tests dùng fixture tự tạo trong TemporaryDirectory; không copy SDK/dataset BTC. Kiểm tra đường dẫn, bỏ nhãn/history, permission, nhiều bước phụ thuộc kết quả, call lỗi vẫn giữ, max steps/deadline, SDK import split, JSONL/coverage/no-overwrite. Chạy inspect trên manifest/catalog local (không env). Chỉ smoke integration SDK trên một mẫu train với planner dừng ngay để xác minh tạo môi trường và hash; không coi đây là baseline giải bài. Outputs nằm ngoài Git và không push. Demo chạy không cần dataset.

## Handoff cộng tác

README tiếng Việt ghi rõ thiếu ASR/LLM; chia hai nhánh `feat/asr-history`, `feat/planner`; PR vào main, CI phải xanh. Repo private do tài khoản GitHub hiện có sở hữu; chưa mời cộng tác viên vì chưa có username. Người dùng tự mời trong Settings hoặc cung cấp username sau.
