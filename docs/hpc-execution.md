# UIT HPC execution — preflight gate

Đây là guide portable, không phải receipt server READY. Xem [report P01.b](handoff/reports/P01.b.md), [tracker](handoff/PHASE_STATUS.md) và [authorization](handoff/AUTHORIZATION.md).

## Trạng thái hiện hành

**Cập nhật 27/10/2026 (AUTHORIZATION §10, operator chọn “a”):** HPC đã chạy workload thật qua Slurm (`-A uit -p small --qos=mig1-18`, 4CPU, ≤32G, 1×1g.18gb). Đăng nhập bằng key qua Windows OpenSSH agent (operator tự cài public key). Job: probe 6293 (x86_64, Ubuntu 24.04.4, H200 MIG 1g.18gb, driver 580.126.20, compute node có internet, manifest sha256 OK), setup 6298 (venv `venv/lm` torch 2.11.0+cu128, transformers 5.21.0; weights pin trong `cache/huggingface`), timing 6311 (P20.a), ASR smoke 6308, ASR fine-tune 6310 (P21). Mọi cache/tmp trên Datastore (`hpc/env.sh`); Home 2.0G không đổi. Quota Datastore vẫn chưa biết (dùng ~20G). Scripts trong `hpc/`; chạy từ `/datastore/<username>/lifemate` với `sbatch --chdir=$PWD src/hpc/<job>.sbatch` sau `bash -l`, fresh queue và checker.

**Cập nhật 27/10/2026:** P01.b đã đóng theo **operator waiver** (Home 15GB theo lời operator; quota/usage Datastore **unknown**); **HPC workload vẫn NOT READY**. Mọi job tương lai: fresh own queue bằng shell login (`bash -l`, vì `bash -s` không có PATH Slurm), plan explicit `-A uit -p small --qos=mig1-18` trong ≤4CPU/40G/1×1g.18gb/≤72h, checker, probe trong allocation thật, và quyền upload dữ liệu cụ thể. Xem [AUTHORIZATION mục 7–9](handoff/AUTHORIZATION.md).

**Lịch sử:** **P01.b BLOCKED_HPC_USER_QUOTA**. Operator bridge đã cung cấp metadata thật03:00:01Z: owned/private Datastore resolve đúng, `test -w` pass, displayed own queue rỗng tại snapshot và associationuit/visible QOS. Home/Datastore là NFS4 pool free2.4T/84T, **không** user allowance. `quota -s` exit127/command unavailable; actual usage/quota(space/inodes/enforcement) và allocation/probe còn thiếu. Operator đã gửi resource outputs: client25.05.8, selected QoS/own association caps bên dưới; không yêu cầu rerun packet2. Message mới không có server timestamp/exit markers; không tự thêm. Cập nhật04:51:27Z: agent SSH trực tiếp hoạt động (mật khẩu operator cung cấp theo chỉ thị, không ghi lại); login node chỉ có `xfs_quota`, không quota viewer cho mounts NFS4 `/home`/`/datastore`, nên quota vẫn cần BQT. Shell non-login (`bash -s`) không có Slurm PATH — dùng `bash -l` khi refresh queue.

P01.a đã cài/verify Docker thật trên E; điều này **không** cấp quyền remote, không chứng minh quota/allocation/backend compatibility, không cho cài Docker daemon lên trường. Operator không cần duyệt lại các thao tác Docker đã chấp thuận, nhưng account/VPN/live quotas là dữ kiện thực phải có.

## Inputs không bí mật cần có

- Username UIT thực sự được cấp và target/SSH alias do operator xác nhận được phép dùng; không lấy Windows username/GitHub account/example account làm username server.
- Mạng UIT hoặc VPN hợp lệ đã sẵn sàng; không đoán từ IP hoặc tự scan/connect endpoint.
- Scope lightweight preflight được phép và quyền lưu/chuyển dữ liệu BTC vào vùng Datastore được cấp; chưa upload chỉ vì repo private hoặc đã cho cài tools.
- Credentials chỉ được cấu hình qua kênh/local authentication hợp lệ; **không gửi password/token/private key trong chat/Git/log**. Một alias SSH được phép dùng có thể đủ để bắt đầu xác minh, không cần lộ secret.

## Bắt buộc trước remote planning/commands

Đọc full `.agents/skills/run-uit-hpc/SKILL.md` và full local `references/uit-policy.md`; thiếu → BLOCKED_POLICY_UNAVAILABLE. References nội bộ bị Git ignore; clone khác nhận qua kênh được phép, không tạo policy giả hoặc upload raw nguồn.

Sau khi access inputs hợp lệ, chỉ làm account/quota/scheduler queries và file-prep nhẹ được phép trên login. Giữ actual output trong ignored owned namespace; không in credentials hoặc labels. `uit` trong policy resource table là scheduler account, không phải username SSH đã cấp cho operator.

## Bridge qua SSH shell operator đang mở

Packet1 bên dưới là các query operator đã chạy tương đương và gửi actual metadata; agent không chạy trực tiếp. Giữ để tái lập khi cần, **không yêu cầu rerun identity/path/queue đã có**. Không cần lộ secret hoặc đổi auth. Không sudo/apt/pip, project tests/build, recursive scans, data transfer, GPU query hoặc submit jobs. `test -w` chỉ kiểm quyền metadata, không ghi file. Mỗi query có exit marker; `df` chỉ pool free space, không user quota. Command missing/denied/timeout vẫn unknown, không cài thêm trên login.

```bash
(
  u="$(id -un)"
  d="/datastore/$u"
  run() { printf '\n$ '; printf '%s ' "$@"; printf '\n'; "$@"; rc=$?; printf '[exit=%s]\n' "$rc"; }
  printf '\nP01B_READONLY_PREFLIGHT_BEGIN\n'
  run date -u +%Y-%m-%dT%H:%M:%SZ
  run id -un
  run hostname -s
  run uname -sm
  run ls -ld -- "$HOME" "$d"
  run readlink -f -- "$d"
  run test -w "$d"
  run timeout 10s df -hPT -- "$HOME" "$d"
  run timeout 10s quota -s
  run timeout 10s squeue -h -u "$u" -o '%i|%P|%t|%C|%m|%l'
  run timeout 10s sinfo -h -o '%P|%a|%l|%G|%c|%m'
  run timeout 10s sacctmgr -nP show assoc where "user=$u" format=Cluster,Account,User,Partition,QOS,DefaultQOS
  printf '\nP01B_READONLY_PREFLIGHT_END\n'
)
```

Không tự tạo/copy SSH keys hoặc chỉnh `authorized_keys` để giải quyết tool-auth; chỉ dùng authentication do operator cấu hình qua kênh hợp lệ. Không làm theo gợi ý update/sudo trong login banner. Scope hiện tại không chuyển dữ liệu BTC; access/metadata có thể tiếp tục qua output operator, nhưng mọi runtime/allocation gate vẫn phải có evidence thật.

## Quota/admin gate và packet2 cho giới hạn thực

Cần BQT hoặc approved site quota viewer cung cấp current usage + effective per-user quota trên **Home và Datastore**: space, inodes, enforcement/remaining allowance, Home lock threshold10hay15GB. Nếu không áp per-user quota thì cần xác nhận rõ. Không suy unlimited từ `df` hoặc bytes của directory entry, không apt/pip/cài quota client trên login, không recursive `du`/data scans để thay quota. Source conflict chưa resolved thì giữ Home10GB bảo thủ.

`infinite`/extra partition hoặc QOS/profile hiện ra không tự nâng quyền/policy ceilings; node CPU/RAM/GRES counts không per-job limits hay free GPU allocation. Không chọn full/141GB hoặc sửa checker/policy từ visibility. Giữ <=72h/<=50 own queued-submitted và documented ceilings; refresh own queue trước actual submit nếu sau này đủ gates.

**Packet2 đã có outputs do operator cung cấp**, không phải direct agent execution; code dưới chỉ giữ để tái lập, không yêu cầu chạy lại. Native headers cho biết:

| Scope | Reported limits / áp dụng |
|---|---|
| Client | `scontrol --version`:25.05.8, không phải daemon/GPU compatibility proof |
| `mig1-18` per job | MaxTRES CPU4, RAM56G, GPU1 loại1g.18gb, các MIG khác0; MaxWall72h |
| `mig1-18` per user aggregate | MaxTRESPU CPU12/RAM168G/3 MIG1g; MaxJobsPU3 running; MaxSubmitPU50 pending+running. **Không** 12CPU/168G mỗi job |
| Own association | GrpJobs3 qua association, không3 jobs thêm cho mỗi QoS. Assigned4 QoS thường, defaultQoS blank; truncated table không dùng để suy tên |
| Planning intersection | Reported QoS ∩ loaded policy: **<=4CPU/<=40G RAM/một1g.18gb/<=72h**. Ceilings không default request/allocation; không nâng policy40G lên56G |

Partition AllowQos có `*-unlimited` không chứng minh own association được cấp chúng; partition MaxTimeUNLIMITED không vượt QoS72h. Khi đủ storage gate, plan phải bind explicit account/partition/QoS và nhỏ nhất đủ nhu cầu. Parent/account/cluster có thể hạn chế thêm; blank fields không chứng minh unlimited. Queue snapshot cũ phải refresh trước actual submit; configured GRES không free GPU. Nếu query bị denied, giữ error, không elevate hoặc đổi config. Syntax reference: [official SchedMD sacctmgr source](https://github.com/SchedMD/slurm/blob/master/doc/man/man1/sacctmgr.1) và [scontrol source](https://github.com/SchedMD/slurm/blob/master/doc/man/man1/scontrol.1); upstream docs không thay quyền/limits UIT.

```bash
(
  run() { printf '\n$ '; printf '%s ' "$@"; printf '\n'; "$@"; rc=$?; printf '[exit=%s]\n' "$rc"; }
  printf '\nP01B_RESOURCE_LIMITS_BEGIN\n'
  run timeout 10s scontrol --version
  run timeout 10s scontrol show partition small
  run timeout 10s sacctmgr -P show qos where name=mig1-18
  run timeout 10s sacctmgr -P show assoc where "user=$(id -un)"
  printf '\nP01B_RESOURCE_LIMITS_END\n'
)
```

Resource outputs đã nhận; **next là authoritative quota/current usage**, không lặp các query đã có. Sau storage gate mới review minimum permitted Slurm probe, stricter inherited limits và fresh queue; chưa job script/submit/GPU/training/data transfer ở checkpoint này. Agent không SSH retry/đổi auth; mọi raw output/identifiers giữ ignored evidence, không đưa vào Git.

## Gate trước workload/probe

- Actual own account/queue/partition/GRES/CPU/RAM/time limits và quota/free space, không dùng ceilings làm live allocation hoặc sample job IDs làm job thật.
- Code/data/Linux venv/model/cache/temp/checkpoint/logs ở resolved `/datastore/<username>`; shared read-only, không copy Windows venv. Home dùng ngưỡng bảo thủ10GB khi policy10/15GB còn conflict; cần admin/live quota evidence.
- Chọn smallest sufficient documented profile theo nhu cầu thật; <=72h/job và <=50 own queued/submitted theo policy. Không tự đổi policy/checker/GRES/full-GPU flags để pass.
- Mọi compute/install/build/tests/processing/GPU probe qua Slurm allocation được phép; không login compute/direct GPU SSH/nohup/sudo/MIG/partition/driver changes/cancel job người khác.
- Probe architecture/OS/GPU/MIG/driver/CUDA/backend/VRAM bên trong authorized allocation đúng scope; chưa chọn model thì không tuyên bố model fit. Historical renderer finding không tự chặn CUDA ML, cũng không đảm bảo ML compatibility.
- Local checker chỉ declared metadata, không chứng minh SSH/Slurm/storage/quota/VRAM. Site container policy áp dụng; không suy quyền Docker local thành admin trường.

Thiếu bất kỳ required live evidence thì giữ blocked. Trong batch hiện tại chỉ preflight/approved probe, **không training**. Không chuyển sang P02 để né blocker; khi P01.b đạt mới tự tiếp tục P02→P03→P04→P05, sau đó handoff P06 và dừng.
