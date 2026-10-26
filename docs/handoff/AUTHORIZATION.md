# LifeMate — quyền thực hiện và điều kiện an toàn

**Cập nhật theo yêu cầu người dùng ngày 26/10/2026.** File này bổ sung quyền cho các phase tiếp theo; không phải báo cáo đã cài công cụ hoặc đã truy cập HPC.

## 1. Quyền đã được cấp

Người dùng cho phép cài **các công cụ hợp lệ, thực sự cần thiết** để hoàn thành LifeMate, bao gồm Docker nếu cần. Không phải hỏi lại quyền chung cho từng package thuộc phase đã chốt.

| Công việc | Quyền / điều kiện |
|---|---|
| Cài Python packages, backend ML, tokenizer, build/test tools | Được phép trong môi trường dự án, đúng phase, nguồn chính thức/license phù hợp và phiên bản được khóa. |
| Cài Docker Desktop và thành phần WSL cần thiết | Được phép khi đến phase chuẩn bị công cụ; ưu tiên chương trình và dữ liệu nặng trên **ổ E** theo mục 2. |
| Tải model artifacts hợp lệ | Được phép phục vụ model đã chọn, sau kiểm nguồn/license/ngày phát hành/tham số/dung lượng; không tải ngẫu nhiên nhiều model hoặc dùng API inference ngoài. |
| Dùng `.agents` để hướng dẫn code/HPC training | Được yêu cầu; phải đọc routing ở `AGENTS.md`, skill/policy trường trước công việc HPC. |
| Chuẩn bị code/config/Slurm plan cho LifeMate | Được phép theo đúng phase; không đồng nghĩa có account hoặc allocation thực tế. |
| Remote login, chuyển dữ liệu, install trên HPC, submit training job | Chỉ khi xác định đúng account/VPN/quyền sử dụng dữ liệu, quota và kế hoạch workload cụ thể được operator cho phép. Chưa có endpoint/account/job plan được xác nhận trong phiên audit này. |
| Commit/push source/docs đã review vào repo hiện có | Theo quy trình cộng tác và quyền đã cấp; không bao gồm dữ liệu/SDK/weights/secrets hoặc lịch sử Git của người khác. |

Quyền cài công cụ không yêu cầu cài tất cả cùng lúc. Theo yêu cầu mới, session tiếp theo được làm batch **P00 → P01 → P01.a → P01.b → P02 → P03 → P04 → P05**, giữ plan/tests/report/gate riêng từng phase và chỉ cài dependency đúng phase. Sau mỗi gate đạt tự tiếp tục trong batch, không hỏi lại quyền đi tiếp; dừng sau P05 hoặc blocker/quyền cần phối hợp. Ngoài batch được giao, mặc định một phase/session. P00 không phải phase download model, train hoặc Docker build.

## 2. Vị trí cài local — ưu tiên ổ E

Các đường dẫn dưới đây là định hướng cho máy Windows hiện tại, không phải requirement của mọi thành viên:

| Thành phần | Vị trí đề xuất |
|---|---|
| Docker Desktop application | `E:\Tools\Docker` |
| Docker WSL virtual disk / image & volume data | `E:\DockerData\wsl` |
| Windows-container data, chỉ nếu thực sự cần | `E:\DockerData\windows` |
| Installer tải về | `E:\Installers` |
| Python môi trường dự án | `E:\LifeMate\.venv` |
| pip/Hugging Face/Torch caches | `E:\AI-Cache\pip`, `E:\AI-Cache\huggingface`, `E:\AI-Cache\torch` |
| Dataset local | `E:\LifeMate\dataset\train+public_test`, bị Git bỏ qua |

Không cài vào C theo mặc định chỉ vì installer không được cấu hình. Đối chiếu installer được tải từ nguồn chính thức với các tùy chọn hiện hành trước khi chạy. Nếu phiên bản/chế độ cài không hỗ trợ application/data trên E như yêu cầu, dừng và báo lựa chọn; không âm thầm fallback sang C hoặc tạo junction thay thế.

### Docker: application directory khác data directory

Nguồn chính thức đã kiểm ngày 26/10/2026: [Docker Desktop Windows install](https://docs.docker.com/desktop/setup/install/windows-install/).

Các flag được tài liệu hiện tại mô tả:

- `--installation-dir=<path>`: đổi thư mục ứng dụng.
- `--wsl-default-data-root=<path>`: vị trí WSL virtual disk.
- `--windows-containers-default-data-root=<path>` và `--hyper-v-default-data-root=<path>`: chỉ cho backend thực sự dùng.
- `--backend=wsl-2`: backend Linux container dự kiến; xác minh compatibility thay vì tự thêm Hyper-V/Windows containers.

Không chỉ đổi vị trí `.exe` rồi để virtual disk/images hàng chục GB trên C. Cần xác minh **vị trí thật sau cài**, daemon chạy, `docker version` có client/server và container smoke hợp lệ; có file installer hay CLI trên PATH chưa đủ.

Tài liệu Docker hiện phân biệt per-user/all-users. Per-user có vị trí mặc định trong LocalAppData; không suy mọi phiên bản/mode kết hợp được với custom path. Chọn đúng installer/mode đã xác minh hỗ trợ E và tối thiểu quyền cần thiết.

**Không cam kết tuyệt đối không có file trên C:** Windows/WSL integration, registry, small user config hoặc system components có thể vẫn dùng ổ hệ thống. Nếu phải thay đổi đáng kể system component, cần thông báo trước; không di chuyển `AppData`, Program Files hoặc WSL distro hiện có bằng cách xóa/copy tùy ý.

Không tự thêm thành viên `docker-users` hoặc mở Docker daemon qua TCP để tránh UAC; các quyền này có thể tương đương admin. WSL2 Linux-container workflow thường không cần mở rộng nhóm đó. Chỉ thay đổi khi có lý do và xác nhận phù hợp.

### Các việc vẫn cần phối hợp riêng

- UAC/admin prompt: yêu cầu người dùng xử lý, không giả có elevation hoặc vượt quyền.
- Reboot, BIOS/UEFI virtualization, driver changes hoặc gián đoạn công việc đang chạy: báo tác động và xin thời điểm thực hiện; **không tự reboot**.
- Điều khoản license cần được xem/đồng ý hợp lệ; không dùng `--accept-license` như một bước ẩn. Docker có điều kiện miễn phí/thuê bao theo loại sử dụng; không tự bật trả phí.
- Nếu ổ E không đủ dung lượng, báo và chờ phương án, không tự xóa dataset/models/cache của người khác.
- Không di chuyển hoặc cài lại các công cụ đang hoạt động trên C chỉ để “tất cả đều ở E”. Yêu cầu E áp dụng cho cài mới và dữ liệu nặng có thể cấu hình.

## 3. Server trường — routing bắt buộc

Routing `.agents` đã được chuyển sang LifeMate theo yêu cầu người dùng; institutional source được giữ nguyên, không sửa để bypass. Các file bắt buộc trước planning/command/operation liên quan UIT HPC/H200/Slurm:

1. `.agents/skills/run-uit-hpc/SKILL.md` — đọc đầy đủ.
2. `.agents/skills/run-uit-hpc/references/uit-policy.md` — đọc đầy đủ.
3. Source transcript/metadata và checker của skill khi cần đối chiếu chi tiết; kiểm các cập nhật từ quản trị trường trước job thực.

Nếu thiếu skill/policy → `BLOCKED_POLICY_UNAVAILABLE`, không tự đặt giới hạn hoặc bypass.

**Phân biệt phạm vi:** LifeMate là ASR/LLM CUDA/ML, không phải CARLA/Unreal renderer. `BLOCKED_MIG_RENDERER` chặn graphics workload CARLA trên MIG; **không tự động chặn mọi ML training**. Ngược lại, “ML chạy CUDA” cũng không chứng minh model fit VRAM, account có allocation hoặc job được phép. Checker hỗ trợ metadata `gpu_workload`/`submit_gpu_job`; không đổi `policy.json` hoặc giả `gpu_mode=full` để được pass.

### Hàng rào phải giữ

- SSH bằng issued account và UIT network/VPN; không yêu cầu mật khẩu/private key/token trong chat hoặc commit.
- Login node chỉ cho chuẩn bị nhẹ/kiểm account/quota/scheduler được phép. **Không chạy pip install/build/tests/data processing/train/benchmark trên login**; compute qua Slurm allocation hợp lệ.
- Không SSH trực tiếp GPU node để chạy, không `nohup`/background bypass scheduler.
- Code/venv/models/cache/dataset/checkpoints/logs/temp trên `/datastore/<username>`; kiểm resolved paths, quota/free space thật. Không copy venv Windows lên Linux.
- Shared mounts read-only; không root/sudo, đổi MIG/partition/driver hoặc quản lý job/process của người khác.
- Profile nhỏ nhất đủ nhu cầu. Giới hạn trong policy import: small `gpu:1g.18gb:1`, 12 CPU/40GB RAM; normal `gpu:2g.35gb:1`, 16 CPU/72GB; large `gpu:3g.71gb:1`, 24 CPU/112GB; account `uit`, max72h/job, max50 queued/submitted jobs/user. Đây là ceilings lịch sử theo policy, **không phải allocation hiện tại** và không phải request mặc định.
- Home source có mâu thuẫn 10/15GB: dùng ngưỡng bảo thủ 10GB, xác nhận actual quota trước workload. Chưa biết quota/usage/Datastore allocation thì chưa READY.
- Không tự cài Docker daemon hoặc dùng sudo trên HPC. Container runtime trên trường phải theo site policy/admin (nếu cần Apptainer/Singularity, xác nhận hỗ trợ trước).
- GPU probe/job metadata, parameter count/latency và training results phải có log thật. Local checker pass không chứng minh server/GPU/VPN đã truy cập hoặc Slurm job đã chạy.

Dataset BTC chỉ được lưu/truyền lên vùng được cấp quyền theo điều kiện dữ liệu và chính sách trường; quyền cài tools không mở quyền phân phối dataset cho public/shared mount hoặc external service.

## 4. `.agents` và Git/discovery

- `AGENTS.md` ở root là entry point LifeMate, phân biệt policy HPC dùng chung với chi tiết CARLA không áp dụng.
- Các role Markdown trong `.agents/agents/` **không phải tool/subagent đã cài**. Không tự spawn agents, tạo tracking goal hoặc tuyên bố independent review.
- README/skills/rules/roles/workflows đang dùng đã được sửa cho LifeMate; ledger và verification import phụ thuộc archive cũ được giữ recoverable ngoài active root. Xem [AGENTS_ADAPTATION.md](AGENTS_ADAPTATION.md). Không kế thừa claim Pi discovery/ignore/archive của repository khác.
- Chỉ instruction/source/template đã review được chia sẻ; `run-uit-hpc/references/` là local-only, Git-ignore. Policy source/internal images cần quyền phân phối phù hợp, kể cả repo private. Team clone phải nhận policy qua kênh nội bộ hợp lệ; thiếu file thì HPC fail-closed. Không stage toàn bộ bundle; giữ nguyên tài liệu phân tích untracked của người dùng.
- Không thay site safety rules, không biến metadata pass thành sự chấp thuận của nhà trường.

## 5. Trạng thái tại audit này

- Docker CLI không có trên PATH; chưa thấy Docker Desktop ở các vị trí thông dụng đã kiểm. Người dùng xác nhận chưa cài.
- Đã chạy `wsl --version`: WSL **2.6.3.0**, kernel **6.6.87.2-1**; `wsl --status` báo default version2. Version này vượt mức WSL 2.1.5 của tài liệu Docker đã đọc, nhưng chưa chứng minh virtualization/prerequisites còn lại, Docker daemon hoặc disk location trên E.
- Shell hiện tại không elevated. Chưa cài Docker/WSL component, chưa download installer/model, chưa reboot.
- Chưa SSH/VPN login, chưa upload dataset, chưa submit Slurm/training job. Account/endpoint/quota/live allocation vẫn cần xác nhận khi đến phase HPC.
- P00 vẫn là checkpoint đầu tiên chưa hoàn tất. Prompt mới giao liên tiếp đến P05; tool installation và HPC preflight vẫn là P01.a/P01.b riêng sau inventory, không lồng vào P00. Việc sửa routing/prompt không thực hiện các phase đó.

Quyền trên không bao gồm xóa dữ liệu, force-push, sửa Billing, thuê GPU/dịch vụ trả phí, bypass site policy hoặc công bố raw dataset/secrets.
