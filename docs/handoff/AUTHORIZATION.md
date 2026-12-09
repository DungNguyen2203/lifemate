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

## 6. Chấp thuận cụ thể tiếp tục P01.a — 27/10/2026

Sau khi đã được thông báo về Docker All-users trên E, UAC/terms và installer có thể tự thêm installing user vào `docker-users`, operator trả lời: **“ok duyệt sau này không cần hỏi tôi mấy câu này cứ tự duyệt đi là được”**.

- Đã chấp thuận thao tác cài Docker đã mô tả và installer side effects trong đúng P01.a; không hỏi lại cùng quyền chung/terms/mode đã nêu. Có thể dùng `--accept-license` **công khai, có receipt** theo chấp thuận này; không phải hidden acceptance.
- Được yêu cầu elevation bằng luồng UAC Windows hợp lệ cho installer đã verify; **không** có quyền/khả năng bấm thay secure-desktop UAC hoặc bypass bảo vệ. Nếu Windows vẫn đòi thao tác thật, báo dependency kỹ thuật chính xác thay vì xin lại approval trong chat.
- Giữ application/bulk data trên E, kiểm actual mode/paths; chỉ thêm `.wslconfig` scoped swap path E nếu file chưa có, không overwrite config/user data. Không tự shutdown WSL/reboot.
- Chấp thuận này không cấp quyền mua subscription, sửa Billing, phí mới, thay driver/BIOS, destructive cleanup, remote/HPC chưa xác minh, hoặc spawn subagents/goals. Manual privileged-group edits/TCP bypass vẫn không được làm; chỉ installer side effect đã công bố nằm trong chấp thuận.
- Đây là quyết định operator cho môi trường hiện tại, không phải legal/admin approval tự động cho mọi clone/thành viên. Mọi report vẫn phải phân biệt approved, attempted, installed và runtime-verified.

## 7. Waiver P01.b và mở rộng batch — 27/10/2026

Sau khi agent báo login node không có quota viewer cho NFS4, operator trả lời: **“2. hôm bị khóa ở 15gb , 1.thì tôi không biết ,3. tôi cũng không biết cứ cho p01.b pass đi rồi cập nhật lại plan làm luôn từ p02 đến p10”**.

- P01.b được đóng `complete` theo **operator waiver** cho storage gate, không phải quota đã xác minh. Home15GB là phát biểu của operator, chưa có văn bản BQT; Datastore quota/usage/inodes **unknown**, operator chấp nhận rủi ro. `uit-policy.md` giữ nguyên (Home10GB bảo thủ trong policy vẫn là nguồn chính thức).
- **HPC workload readiness vẫn NOT READY.** Mọi Slurm job sau này vẫn cần: fresh own queue qua `bash -l`, plan explicit `-A uit -p small --qos=mig1-18` trong caps4CPU/40G/MIG1/72h, checker, probe trong allocation thật và chấp thuận workload cụ thể. Batch P02–P10 chạy local, không có server operation.
- Batch mở rộng **P02 → … → P10**, mỗi phase plan/tests/report/tracker riêng; dừng sau P10, handoff P11. P06 (history ASR) và P07 (WER dev) nay trong scope; planner thật P11+ ngoài scope.
- Mật khẩu HPC operator đã gửi trong chat ngày này; khuyến nghị đổi. Không ghi giá trị vào repo/evidence.

## 8. Mở rộng batch lần hai — 27/10/2026

Trong lúc làm P09, operator nhắn: **“sau khi làm xong p010 thì tiếp tục làm tiếp từ p11 đến p20”**. Batch nay là **P11 → … → P20**, mỗi phase plan/tests/report/tracker riêng; nhánh tùy chọn P20.a/P21/P22 không nằm trong batch. Vẫn chạy local (HPC NOT READY; chuyển dataset BTC lên trường chưa được cấp phạm vi). LLM local trên RTX3050 4GB chỉ chạy được với CPU offload (~60s/lượt), nên các run nhiều mẫu ở P13–P20 bị giới hạn quy mô và **không** chứng nhận timing A30.

## 9. Mở rộng lần ba — 27/10/2026

Trong lúc chạy P16, operator nhắn: **“làm xong p20 rồi tự động làm từ p21 đến hết luôn đi”**. Phạm vi nay là **P21 → P29**, gồm cả nhánh tùy chọn P20.a/P21/P22 (mỗi nhánh được làm hoặc ghi `skipped-with-reason` có evidence). Các gate ngoài vẫn giữ: training/HPC cần workload được duyệt + chuyển dữ liệu có phạm vi (HPC NOT READY; không copy `*_environment/`); P23 cần tài liệu Docker riêng của BTC; P28 cần private release. Thiếu điều kiện thật thì ghi blocked, không giả.

## 10. Chấp thuận HPC phương án (a) — 27/10/2026

Sau báo cáo cuối batch, agent đưa ba lựa chọn; operator trả lời: **“a”**. Nguyên văn lựa chọn (a) được chấp thuận:

> Cho phép upload audio train và `train.jsonl` (không kèm `*_environment/`) cùng weights public lên `/datastore/<username>`, và cho phép chạy job Slurm trong giới hạn 4 CPU / 40G RAM / 1 MIG 1g.18gb / tối đa 72h để: đo tốc độ bf16 (P20/P20.a), fine-tune ASR (P21), huấn luyện LoRA cho planner (P22.b).

- Phạm vi upload theo **danh sách cho phép**: `train/audio/`, `train/train.jsonl`, weights public đã pin (PhoWhisper-medium@55a7e3e, Qwen3-4B-Instruct-2507@cdbee75), Linux wheels/code repo đã review. **Không** `train_environment/`, `zaic_tools/`, `train_tools_catalog.json`, `public_test/`. Datastore owned, `chmod go-rwx`.
- Mọi job: fresh own queue (`bash -l`), `-A uit -p small --qos=mig1-18`, ≤4CPU/40G/1×1g.18gb/≤72h, checker trên plan thật, mọi cache/tmp trên Datastore (Home bị khóa ở 15GB theo operator). Probe/cài đặt/training chỉ trong allocation; login chỉ mkdir/df/queue/chuyển file.
- MIG 1g.18gb của H200 **không phải A30**; không có SDK/environment trên HPC nên timing chỉ là latency thành phần, không chứng nhận 30s/mẫu.
- P22.b cần tool schemas từ `train_tools_catalog.json` (ngoài phạm vi (a)) → cần operator mở rộng riêng; không tự upload.
- Mật khẩu không được ghi vào repo, outputs, sbatch hay file trên server.

## 11. Quyết định sau HPC (a) — 27/10/2026

Operator trả lời các câu hỏi sau P21: **“1. tôi không biết bạn tự quyết định để có kết quả cao nhất cho tôi ,2.có,3.có,4.giữ lại,5. tôi chưa thấy hướng dẫn nên cứ freestyle đi”**.

1. Agent quyết định cấu hình mặc định theo kết quả dev tốt nhất (ASR P21 nếu revalidation đạt); mọi đổi model vẫn phải revalidation P19/P20 trước P25.
2. **Được upload `train/train_tools_catalog.json`** lên Datastore cho P22.b (vẫn không `*_environment/`, `zaic_tools/`, `public_test/`).
3. Được làm tối ưu P20.a (mỗi tối ưu một phase con có before/after).
4. Giữ dữ liệu train trên Datastore (quyền 700).
5. P23 không có hướng dẫn BTC: agent tự đặt **giả định container** (ghi rõ là giả định, không phải hợp đồng BTC); P24–P25 xây trên giả định đó và phải đối chiếu lại khi có hướng dẫn thật.

## 12. Chuyển training sang partition large — 27/10/2026

Operator nhắn khi LoRA P22.b trên small ước tính ~18h: **“sao train lâu vậy lên mức large đi đừng dùng small nữa”**. Nhu cầu đã chứng minh (smoke 6371: ~16s/ví dụ trên 1g.18gb). Live: association `uit` có QoS `mig3-71` (per-job cpu16/mem128G/1×3g.71gb/3 ngày; 3 job chạy/user). Giao với policy large (24CPU/112GB): **≤16 CPU / ≤112G / 1×3g.71gb / ≤72h**, `-p large --qos=mig3-71`. Áp dụng cho training; đo latency vẫn trên 1g.18gb (gần A30 hơn về compute). Mọi điều kiện §10 khác giữ nguyên.
- Bổ sung 27/10: operator **“ok vậy cứ chạy small đi”** rồi **“nếu có slot cho normal thì giành liền cho tôi”**. Xếp thêm job LoRA trên `-p normal --qos=mig2-35 --gres=gpu:2g.35gb:1` trong giao policy normal (16CPU/72GB) ∩ QoS mig2-35 (8CPU/64G) = **≤8 CPU / ≤64G / ≤72h**. Khi job normal bắt đầu: nếu small còn lại lâu hơn thời gian normal cần thì hủy small, ngược lại hủy normal (chỉ job của mình). Không chạy hai bản training song song lâu hơn thời gian quyết định.
- Bổ sung 27/10: operator **“nếu có thêm 1 gpu normal nào nữa thì cho job còn lại vào luôn đi săn cho tôi ít nhất cũng phải là gpu normal high thì càng tốt”**. Agent dùng slot normal/large kế tiếp cho P21 v2 (fine-tune ASR cả encoder; v1 đóng băng encoder): nộp đồng thời bản large (≤16CPU/64G/1×3g.71gb) và normal (≤8CPU/64G/1×2g.35gb), bản nào chạy trước giữ, hủy bản kia; ≤3 job chạy/user (GrpJobs3).
- Bổ sung 28/10: operator duyệt nâng RAM WSL/Docker lên 26GB cho P25 (“Cho phép”): thêm `memory=26GB` vào `.wslconfig` (giữ `swapFile`, bản sao lưu ngoài repo), `wsl --shutdown`, giữ cấu hình sau đó.

## 13. Toàn quyền quyết định kỹ thuật — 28/10/2026

Sau khi agent nêu các hướng chưa thử (so sánh LLM ≤5B, ASR large trong trần 6B, chấm end-to-end dev), operator: **“ok tôi cho bạn toàn quyền quyết định”**. Hiểu là: agent tự chọn model/hyperparameter/thí nghiệm trong luật thi (<6B tổng, LLM<5B, ≤16,384 ctx, ≤30s/A30, offline) và trong phạm vi HPC §10–12 (≤72h/job, profile nhỏ nhất đủ dùng, qua checker, chỉ job của mình). **Không** mở: đọc/copy/upload `*_environment/` hoặc SDK/environment lên HPC, dùng nhãn public/private, push/force-push, chi phí, thay đổi chính sách trường. Cần mở các mục đó thì hỏi riêng.

## 14. SDK + environment train lên HPC cho end-to-end — 28/10/2026

Agent giải thích dev30 phải chạy local vì §10 loại trừ `train_environment/` và `zaic_tools/`. Operator trả lời nguyên văn: **“Cho phép upload train/train_environment/ và train/zaic_tools/ lên /datastore/hangdv/lifemate/data/train/ (quyền 700) để chạy dev30 end-to-end trên GPU HPC qua Slurm. Không upload gì của public_test.”**

- Chỉ copy nguyên file (tar stream); agent không mở, đọc hay parse nội dung `train_environment/`, chỉ SDK chính thức tự nạp, giống local. Quyền 700.
- Dùng cho end-to-end dev (dev30, có thể mở rộng toàn bộ 291 ID dev P02) qua Slurm, cùng các hàng rào: một ToolEnv mỗi mẫu, không reset/replay, gold chỉ dùng trong evaluator riêng.
- **Không** upload bất cứ thứ gì thuộc `public_test/` (audio, manifest, catalog, environment, SDK).

## 15. Chạy public trên GPU và sinh dữ liệu tổng hợp — 28/10/2026

Operator trả lời câu hỏi của agent (plan P30–P37, một session khác cùng ngày với §14) bằng hai lựa chọn được đề xuất:

> **Đã giải quyết 28/10 (§16):** operator xác nhận (a). Phần “Không upload gì của public_test” của §14 không còn áp dụng.


- **(a) “Cho phép lên HPC” — ĐÃ XÁC NHẬN (§16):** được upload `public_test/zaic_tools` và `public_test_environment/` (cùng phần tương ứng của train) lên Datastore riêng của đội, đặt `chmod go-rwx`, để chạy end-to-end dev/public trên GPU.
  - Chỉ SDK chính thức được nạp các file environment. Code của đội không đọc, parse hay copy chúng.
  - Vẫn một ToolEnv mỗi mẫu, không reset/replay, không dùng nhãn public/private.
  - Mọi job vẫn đi qua Slurm và checker theo §10–12.
- **(b) “Model mở trên HPC”:** được sinh dữ liệu tổng hợp bằng teacher open-weights license cho phép (ví dụ Qwen3-30B-A3B-Instruct-2507 hoặc Qwen3-14B, Apache-2.0).
  - Không dùng API trả phí.
  - Teacher chỉ dùng khi phát triển, không nằm trong bài nộp.
- **Phân vai (operator, cùng ngày):** “ta sẽ lo phần code, còn thành viên khác lo phần huấn luyện (do họ có GPU NVIDIA)”. Huấn luyện và đo có thể chạy trên GPU của thành viên với cùng các hàng rào trên. Máy cá nhân không cần quy trình Slurm, nhưng dataset/SDK vẫn không được chia sẻ ra ngoài đội.
- **Không mở:** push/force-push khi chưa review, chi phí, dùng nhãn public/private, thay đổi chính sách trường.

## 16. Bỏ review bắt buộc; xác nhận §15(a) — 28/10/2026

Operator, nguyên văn: **“bạn hãy bỏ luật cần người khác review trước khi merge đi và tự động merge pr#10 vào đồng thời ở 2.cho phép bạn đưa public test lên HPC”** (mục 2 là câu hỏi của agent: chạy public trên HPC hay trên CPU local).

- Ruleset GitHub “Protect main”: `required_approving_review_count` 1 → 0. Vẫn bắt buộc qua PR, cấm xóa nhánh và force-push. Tác giả tự merge PR của mình khi full tests pass.
- §15(a) có hiệu lực: được upload `public_test/` (manifest, catalog, audio, `public_test_environment/`, `zaic_tools/`) lên `/datastore/<user>/lifemate/data/public_test/`, quyền 700, để chạy inference public trên GPU qua Slurm.
  - Code của đội không mở, đọc hay parse `public_test_environment/`; chỉ SDK chính thức nạp.
  - **Không bao giờ** dùng public_test để train/tune hay gán nhãn. Không có gold public; điểm public chỉ đến từ portal.

## 17. Private test lên HPC cho #405 — 20/11/2026

Agent hỏi nơi chạy 625 mẫu private_test (GPU local 4GB không đủ, §16 chỉ cấp public). Operator chọn nguyên văn: **“HPC UIT (Recommended)”**. Lựa chọn đó là: upload private_test (manifest, catalog, audio, `private_test_environment/`, `zaic_tools/`) lên Datastore của đội với quyền 700, chạy bằng đúng weights và cấu hình của job 25411, kèm một lượt chạy lại public 634 mẫu để đối chiếu.

- Upload vào `/datastore/<user>/lifemate/data/private_test/` (tar stream, bỏ `__MACOSX`/`.DS_Store`), `chmod -R go-rwx`. Code của đội không mở, đọc hay parse `private_test_environment/`; chỉ SDK chính thức nạp.
- Chỉ inference, một lần, đúng bản đã đóng băng. **Không bao giờ** dùng private_test để train/tune, gán nhãn hay chọn cấu hình. Không có gold private; điểm private chỉ đến từ BTC.
- Mọi job qua Slurm và checker theo §10–12.

