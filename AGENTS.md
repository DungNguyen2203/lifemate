# LifeMate — project instructions

This repository is the LifeMate Zalo AI Challenge project, **not CARLA**. Continue the existing Python starter; do not replace it with another project or follow CARLA runtime/version/frozen-experiment instructions for ASR/LLM work.

## Cách làm việc nhóm (bắt buộc với mọi agent)

Nhóm 4 người, mỗi người làm qua AI. Ba nơi ghi thông tin, mỗi nơi một việc:

| Nơi | Chứa gì | Khi nào sửa |
|---|---|---|
| `AGENTS.md` (file này) | Luật | Hiếm, qua PR |
| [`docs/STATE.md`](docs/STATE.md) | Sự thật **đã chốt**: cấu hình đang chọn, số đo mới nhất, quyết định, rủi ro | Trong PR làm thay đổi sự thật đó |
| [GitHub Issues](https://github.com/DungNguyen2203/lifemate/issues) | Việc **đang làm**: ai làm, dựa trên giả định gì, job HPC nào, kết quả | Trong lúc làm |

**Đầu session:**
1. `git switch main && git pull --ff-only`.
2. Đọc `docs/STATE.md`.
3. Đọc issue của task mình (`gh issue view <số>`; danh sách: `gh issue list`). Chưa có issue thì tạo trước khi làm, theo template `task`.
4. So mục "Dựa trên" của issue với `docs/STATE.md`. Lệch (model, prompt, split, metric đã đổi) thì báo người dùng trước khi làm tiếp.
5. Chỉ đọc thêm report, code hoặc docs khác khi task cần. **Không** đọc mặc định: `docs/handoff/CONTEXT.md`, `docs/handoff/PROMPT_NEXT_SESSION.md`, `docs/roadmap.md`, `docs/superpowers/`, `docs/implementation-log.md`, các report phase cũ. Đó là lịch sử.

**Trong lúc làm:**
- Mỗi issue một branch `<loại>/<số-issue>-<mô-tả>`, ví dụ `feat/12-dev30-hpc`. **Không push thẳng vào `main`**; mọi thay đổi vào `main` qua PR.
- Chỉ sửa file thuộc phạm vi issue; không refactor tiện tay. File cần sửa ngoài phạm vi thì ghi vào issue trước.
- Job HPC đặt tên `<github-user>_<số-issue>_<việc>` và ghi job ID vào issue. Cả nhóm dùng chung một tài khoản HPC, tối đa 3 job chạy cùng lúc: xem các issue đang mở trước khi submit.
- Không đọc code của người khác để biết họ làm gì; đọc issue và mô tả PR.

**Cuối session:**
1. Comment kết quả vào issue theo mục "Kết quả" của template (số đo, đường dẫn đầu ra, lệnh chạy lại, ảnh hưởng tới người khác). Ngắn, không dán log dài.
2. Nếu PR làm đổi sự thật trong `docs/STATE.md` thì sửa `docs/STATE.md` trong cùng PR, và comment vào các issue đang mở có mục "Dựa trên" bị ảnh hưởng.
3. Commit/push branch của issue. Chưa xong thì ghi rõ "đang dở ở đâu" trong issue.
4. **Xong thì đóng issue**, để danh sách issue mở chỉ còn việc đang làm:
   - PR làm xong issue ghi `Closes #<số>` trong mô tả, để issue tự đóng khi merge.
   - Việc không qua PR (chỉ chạy job, đo, phân tích) xong thì `gh issue close <số>` sau khi comment kết quả.
   - Bỏ hoặc hủy việc (thua A/B, cấu hình lỗi thời, đã chuyển sang issue khác) thì comment một dòng lý do, dẫn issue thay thế nếu có, rồi đóng.
   - Issue `decision`: đóng khi người dùng đã duyệt và quyết định đã ghi vào `docs/STATE.md` (hoặc đã bị từ chối). Việc thực hiện theo dõi ở issue task riêng.
   - Còn dở thì để mở và làm theo mục 3. Đóng nhầm thì mở lại (`gh issue reopen`).

**Đổi thứ đã chốt** (mục 4 của `docs/STATE.md`: dev split, prompt, `contracts.py`, evaluator, cấu hình chấm) phải mở issue template `decision` và được người dùng đồng ý trước.

Quyền thực hiện vẫn theo [`docs/handoff/AUTHORIZATION.md`](docs/handoff/AUTHORIZATION.md); đọc mục liên quan khi task chạm HPC, dữ liệu, cài đặt hoặc push. Report chi tiết từng phase nằm trong `docs/handoff/reports/`. Preserve other contributors' files and branch state. Do not create goals or spawn subagents unless the operator requests it; Markdown role definitions are not native tool installations or delegation authority.

## Installation permission and storage

The operator authorized legitimate tools needed for this project, including Docker when needed. Install dependencies only for the selected phase, from official sources with appropriate licenses; use a project environment and record versions.

For the current Windows machine, put new Docker application files on E where supported, and explicitly put large Docker/WSL disks/images/volumes and ML caches on E. Proposed paths: `E:\Tools\Docker`, `E:\DockerData\wsl`, `E:\AI-Cache`. Do not silently use C defaults if the installer cannot satisfy the E requirement. Some Windows/WSL system integration may necessarily remain on C: disclose that, do not promise zero C usage. Do not migrate existing tools or user directories without approval.

UAC, reboot/BIOS/driver changes, costs/license decisions and destructive cleanup still require coordination. Never reboot, bypass elevation, change Billing, open Docker TCP access or broaden privileged groups as a hidden installation step. Docker has not yet been installed in the audit snapshot; do not claim otherwise.

## Competition data and inference

- Dataset may live in local ignored `dataset/`; it must never be tracked/pushed. Root observed: `E:\LifeMate\dataset\train+public_test`, verify again before use.
- Do not read, copy or parse files under `*_environment/`. Only the official split-specific SDK loads state. No full-state shortcut into the planner.
- One ToolEnv per sample/run; no resets/clones to try alternate actions. Do not replay history actions. Include every executed call, including rejected calls, using SDK log/hash.
- Never label public/private tests to train/tune. Keep train gold/transcripts out of inference inputs.
- Inference offline; total parameters <6B, LLM <5B, context <=16,384 tokens and <=30 seconds/sample under the official hardware/timing contract.
- No fake scores, hashes, empty predictions or validation claims to hide failures. Format validation and toy demo are not official scoring or real speech inference.

## Required UIT HPC routing

Before **any** HPC planning, runnable server commands, installs, remote access, GPU probes or Slurm/training operation, read in full these user-supplied local files:

1. `.agents/skills/run-uit-hpc/SKILL.md`
2. `.agents/skills/run-uit-hpc/references/uit-policy.md`

If unavailable: STOP `BLOCKED_POLICY_UNAVAILABLE`. The adapted project instructions can be shared, but `run-uit-hpc/references/` contains local-only, Git-ignored institutional source/policy evidence. Another clone must receive it through an authorized internal channel; never upload it or credentials automatically.

Apply the shared UIT rules to LifeMate: issued account and authorized UIT network/VPN, Slurm-only compute, smallest sufficient documented profile, Datastore for bulk data/code/venvs/cache, actual quota/queue/resource evidence, shared read-only, no sudo/MIG/partition changes or unrelated job cancellation. No installs/build/tests/train on the login node. Do not guess account/endpoint/quotas or reuse synthetic example job IDs.

The imported `BLOCKED_MIG_RENDERER` finding concerns CARLA/Unreal graphics. It does **not** by itself block CUDA ML training, and it does not approve any ML job either. Use the checker for the actual ML operation and verify the live allocation separately; never edit policy limits or fake full-GPU flags to get a pass. Architecture/model/VRAM compatibility must be checked under an authorized allocation. Follow site container policy, not local Docker administrator assumptions.

A general permission to install project tools is not proof of HPC credentials, a permitted data transfer, or approval of an unspecified training job. See `docs/handoff/AUTHORIZATION.md` for the precise gates.

## Local skills and review

Relevant project instructions live under `.agents/skills/`: start project/phase work with `lifemate-project`; use `run-uit-hpc` for school-server work and the applicable support skills. Routing, roles and workflows have been adapted to LifeMate. The retired ledger/import verification is recoverable outside active discovery; see `docs/handoff/AGENTS_ADAPTATION.md`. Historical simulator notes remain only in unchanged institutional references and negative checker regression tests, not as LifeMate launch requirements. Never claim harness discovery, model compliance, independent review or server execution merely from Markdown/checker existence.

Use TDD for behavior changes and the full test suite. Preserve the user's untracked analysis document, local internal references and unrelated changes. No blanket `git add .`, `git clean`, force-add or force-push. Commit/push only reviewed source/docs within granted scope. Do not alter institutional policy/checker limits to manufacture successful tests.
