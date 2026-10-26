# Prompt mở session tiếp theo

Sao chép toàn bộ khối dưới đây vào session mới. Prompt mặc định chỉ giao **P00**, không giao toàn roadmap trong một lần.

```text
Bạn tiếp tục dự án LifeMate tại E:\LifeMate.
Remote hiện có: https://github.com/DungNguyen2203/lifemate-starter (private).
Nhóm có 4 người; tài liệu dùng chung, không cá nhân hóa theo máy hoặc giới hạn nhóm hai người.

Mục tiêu dài hạn: lời giải offline thật từ audio/history → ASR → LLM tool-calling agent → zaic_tools → submission.jsonl → Docker theo luật BTC. Tuy nhiên session NÀY CHỈ làm P00, không làm ASR/LLM/training/batch/Docker cùng lúc.

Trước khi làm, đọc AGENTS.md tại root và docs/handoff/AUTHORIZATION.md, sau đó:
1. docs/handoff/CONTEXT.md
2. docs/handoff/PHASE_STATUS.md
3. docs/superpowers/specs/2026-10-26-lifemate-end-to-end-scope.md
4. docs/superpowers/plans/2026-10-26-lifemate-end-to-end-phases.md, đặc biệt P00
5. docs/handoff/PHASE_TEMPLATE.md
6. README.md, CONTRIBUTING.md, .gitignore và source/tests liên quan.

Không tin snapshot thay trạng thái thật: kiểm git status/branch/log và phiên bản Python trước. Không reset/ghi đè file của thành viên khác. Starter đã có data/catalog/agent/runtime/submission và 42 tests ở baseline a6ae074; tiếp tục trên code đó, không tạo project rỗng hay viết lại toàn bộ. HEAD hiện tại có thể mới hơn vì handoff docs.

Dataset đã xuất hiện trong thư mục repo local: E:\LifeMate\dataset\train+public_test (thư mục chứa train/ và public_test/), KHÔNG phải mặc định E:\LifeMate\dataset. Lần kiểm cuối ở root mới: release v3.2.0, train 1545/public 634, inspect hai split chạy được; root cũ E:\dataset\train+public_test không còn quan sát thấy. Trợ lý không thực hiện move/copy/delete. Hãy xác minh lại, không tự di chuyển/copy/xóa dataset. Nếu layout thay đổi, hỏi đường dẫn thực tế; không đánh dấu P00 đạt chỉ bằng giả định hoặc vì inspect đã pass.

Quyền mới: tôi cho phép cài các công cụ hợp lệ cần thiết để hoàn thành dự án, theo đúng phase. Nếu cài Docker, ưu tiên application tại E:\Tools\Docker và WSL/image data tại E:\DockerData\wsl; caches lớn trên E. Đọc AUTHORIZATION.md và kiểm official installer options trước chạy, không âm thầm dùng C defaults; system integration nhỏ có thể vẫn trên C và phải thông báo. Không tự reboot, vượt UAC, sửa driver/BIOS, bật trả phí hoặc xóa data. Docker chưa được cài trong snapshot; không tự gọi trạng thái ready. P01.a riêng cho local tool setup, không lồng vào P00.

Tôi bổ sung .agents để hướng dẫn code/train trên server trường. Trước bất kỳ HPC planning/commands/installs/jobs nào, đọc đầy đủ .agents/skills/run-carla-uit-hpc/SKILL.md và references/uit-policy.md của skill. Thiếu policy/account/VPN/quota/allocation/scope job thật thì block và hỏi đúng dependency, không xin passwords trong chat. Compute/install/tests/train qua Slurm, bulk data/cache/venv ở /datastore/<username>, không compute trên login, không sudo/cài Docker daemon trên HPC. MIG renderer blocker là của CARLA, không tự chặn CUDA ML hoặc tự chứng nhận model chạy được. P01.b riêng cho HPC preflight; chưa remote login/submit job ở phiên audit này.

Dataset chỉ nằm local và phải bị Git bỏ qua, kể cả repo private. Không git add -f, không push dataset/SDK/weights/outputs/secrets. Kiểm git check-ignore và git ls-files -- dataset. Nếu có restricted file đã tracked, dừng và xin cách xử lý, không tự sửa lịch sử. Không đọc/copy/parse bất kỳ file dưới *_environment/; state chỉ do SDK chính thức tự nạp. Tránh recursive search/archive/build context đi qua dataset.

P00 có một đầu ra: root đã xác minh và biên an toàn dữ liệu/Git/build. .env.example và .dockerignore còn thiếu ở snapshot, nên P00 chưa hoàn tất. Review/bổ sung .env.example (placeholder, không secret), .dockerignore và hướng dẫn local nếu cần; giữ core API đang có, không thêm model hoặc feature khác. CLI hiện chưa auto đọc .env/LIFEMATE_DATA_ROOT: truyền --data-root rõ ràng.

Có .agents/ và docs/LifeMate_Zalo_AI_Challenge_2026_Phan_tich_de_bai_va_hang_muc_code.md untracked khi handoff. .agents nay đã được yêu cầu sử dụng, nhưng không có quyền tự push cả bundle/internal policy evidence. Không xóa, ghi đè hoặc tự stage chúng; tránh git add . và git clean. Đọc project instructions hiện tại theo quy tắc harness, nhưng không coi file mới là bằng chứng harness discovery, remote access hoặc phase đã được thực hiện.

Kiểm tra bắt buộc:
- .\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
- .\.venv\Scripts\python.exe -m lifemate --help
- Inspect train/public với root THẬT bằng CLI hiện có; không ToolEnv actions.
- Git diff/check-ignore/ls-files chứng minh không stage dữ liệu.
Không ép count 1545/634 nếu user có release mới; ghi VERSION/count thực.

Sau P00: ghi report theo PHASE_TEMPLATE, cập nhật đúng hàng P00 trong PHASE_STATUS (status, commit, commands/results, artifact paths, limitations), tạo prompt chỉ giao P01 rồi DỪNG. Nếu P00 chưa đủ evidence hoặc thiếu user input, ghi pending/blocked với dependency rõ; không đánh dấu complete, không bắt đầu P01 để lấp chỗ trống. Không đổi các phase khác thành done.

Các phase sau phải có spec/plan nhỏ và tests riêng; quyết định model/backend cần evidence license/release/parameters/hardware trước. Không quảng bá demo giả thành real inference, không tạo hash/prediction rỗng để che lỗi. Không gọi điểm chính thức/30s/A30/container validated nếu chưa có phép kiểm thật. CI trước đây bị chặn bởi account Billing, không phải tests fail; kiểm trạng thái mới nếu cần và không thay billing/visibility.

Không tự dùng subagents hoặc bắt đầu tracking goal nếu tôi chưa yêu cầu. Không tạo repo mới. Commit/push chỉ source/docs đã review theo quyền tôi cho; tuyệt đối không force-push hoặc commit dữ liệu hạn chế. Trả lời tiếng Việt, ngắn gọn, báo kết quả thực và đúng phase kế tiếp.
```

## Khi chuyển sang phase khác

Sau mỗi phase, tạo prompt mới theo template, thay rõ ID/đầu ra/dependencies/commands cho phase kế tiếp. Đừng chỉ thay “P00” bằng một số khác mà giữ nguyên acceptance của P00. Nếu session trước đã hoàn tất P00, đọc report/tracker rồi dùng prompt P01 do session đó bàn giao, không chạy lại dữ liệu hoặc reset môi trường theo prompt mặc định cũ.
