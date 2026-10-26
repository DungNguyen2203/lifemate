# Prompt session tiếp theo — P00 đến P05

Sao chép khối dưới vào session mới. Đây là **batch được người dùng yêu cầu**, thay prompt cũ chỉ giao P00; không phải quyền chạy hết roadmap. “P0–P5” dùng ID hiện có P00–P05, bao gồm hai checkpoint P01.a/P01.b, không đổi số phase.

```text
Tiếp tục LifeMate tại E:\LifeMate, repository hiện có:
https://github.com/DungNguyen2203/lifemate-starter (private).
Nhóm có 4 người; tài liệu dùng chung, portable, không cá nhân hóa.

NHIỆM VỤ SESSION NÀY
Thực hiện tuần tự batch:
P00 → P01 → P01.a → P01.b → P02 → P03 → P04 → P05.

Giữ một plan nhỏ, tests/evidence, report và gate riêng cho MỖI phase.
Gate phase trước đạt thì tự tiếp tục phase kế tiếp trong batch, không hỏi lại
“có làm tiếp không” và không dừng chỉ vì quy ước cũ một phase/session.
Không gộp batch thành một phase lớn. Dừng sau P05 và tạo prompt P06.
Không triển khai P06–P29, training/fine-tune, full-history ASR, WER evaluation,
real planner, batch inference hay Docker solution build trong batch này.
P01.a được cài/kiểm Docker toolchain, không build image lời giải.
P01.b chỉ preflight và probe đúng scope được phép, không training.

Nếu thiếu dependency/user decision, quyền remote, UAC/reboot/license/cost
hoặc tài nguyên bắt buộc: ghi BLOCKED ở đúng checkpoint, liệt kê việc cần
người dùng/admin xử lý rồi dừng. Không fake complete, bỏ qua checkpoint,
tự cấp quyền hoặc dùng phase khác để che blocker. Nếu session bị gián đoạn,
bàn giao phần batch còn lại và evidence đã có, không chạy lại phase complete.

ĐỌC TRƯỚC KHI THAO TÁC
1. AGENTS.md, docs/handoff/AUTHORIZATION.md.
2. docs/handoff/CONTEXT.md, PHASE_STATUS.md, AGENTS_ADAPTATION.md.
3. docs/superpowers/specs/2026-10-26-lifemate-end-to-end-scope.md.
4. docs/superpowers/plans/2026-10-26-lifemate-end-to-end-phases.md:
   toàn bộ global constraints/dependencies và chi tiết P00–P05/P01.a/P01.b.
5. docs/handoff/PHASE_TEMPLATE.md, README.md, CONTRIBUTING.md, .gitignore,
   source/tests và các report đã tồn tại đúng phase.
6. .agents/README.md và .agents/skills/lifemate-project/SKILL.md;
   dùng thêm các support skills phù hợp, không coi role Markdown là tool.

Kiểm Git status/branch/log, Python và files thực trước khi làm. Snapshot
không thay evidence mới. Starter có data/catalog/agent/runtime/submission
và baseline 42 unittest; tiếp tục code này, không tạo repo/project rỗng hay
rewrite. Tất cả 34 phase/subphase còn pending ở handoff hiện tại; việc sửa
.agents/prompt không phải implementation P00. Nếu sau đó tracker/report
đã thay đổi, xác minh evidence và bắt đầu checkpoint đầu tiên chưa hoàn tất.
Không reset về SHA baseline hoặc ghi đè công việc đồng đội.

CÁC DELIVERABLE/GATE TRONG BATCH

P00 — Dataset root và biên Git/build:
- Xác minh README/VERSION và root thật, trực tiếp chứa các splits.
- Root quan sát gần nhất E:\LifeMate\dataset\train+public_test;
  release v3.2.0, train 1545/public 634, schema 2.7.0. Đây là snapshot,
  không ép counts nếu release mới. Không tự move/copy/delete dữ liệu.
- Review/bổ sung .env.example (placeholder), .dockerignore và
  docs/local-data-setup.md; chỉ sửa .gitignore nếu thiếu guard thực.
- CLI chưa auto đọc .env/LIFEMATE_DATA_ROOT: truyền --data-root rõ ràng.
- Full tests + CLI help + inspect train/public; không ToolEnv actions.
- Kiểm dữ liệu/SDK/weights/outputs/secrets không tracked/staged và guards
  Git/package/build phù hợp. Không build Docker/archive toàn repo ở P00.
- Chưa có .env.example/.dockerignore tại snapshot; inspect pass không đủ
  gọi P00 complete. Ghi report P00 trước P01.

P01 — Inventory local:
- Python/OS/CPU/RAM/disk/GPU/driver/WSL/Docker hiện có bằng bounded checks.
- Ghi khả năng/giới hạn máy thật và target đề xuất cho lựa chọn model.
  Không suy máy local là A30, không cài ML hàng loạt hoặc đổi driver/BIOS.

P01.a — Toolchain local/Docker:
- Chỉ cài các tool cần thiết từ nguồn chính thức, license phù hợp.
- Docker application dự kiến E:\Tools\Docker; WSL/image/volume data
  E:\DockerData\wsl; caches E:\AI-Cache. Kiểm current installer/mode/flags
  và actual paths, không chỉ đổi .exe rồi để virtual disk lớn trên C.
- Một số Windows/WSL integration nhỏ có thể vẫn ở C: báo trước, không hứa
  zero C usage. Nếu không đáp ứng E, báo lựa chọn, không silent fallback.
- Docker chưa cài trong snapshot. WSL 2.6.3.0/default2 từng quan sát không
  chứng minh đủ prerequisites. Verify client/server docker version và
  container smoke thực trước READY, ghi versions/source/install receipt.
- UAC/reboot/BIOS/driver/cost/license/destructive operations cần phối hợp;
  không tự reboot, accept-license ẩn, thêm nhóm privileged hoặc mở TCP daemon.

P01.b — UIT HPC preflight:
- TRƯỚC mọi planning/commands/access/installs/jobs, đọc đầy đủ:
  .agents/skills/run-uit-hpc/SKILL.md
  .agents/skills/run-uit-hpc/references/uit-policy.md
- Missing file → BLOCKED_POLICY_UNAVAILABLE. References nội bộ không tự
  có từ Git clone; nhận hợp lệ qua kênh nội bộ, không tạo policy thay thế.
- Xác nhận issued account, đúng target/VPN, authorized workload/data
  transfer, actual quota/Datastore/own queue/resources. Không xin passwords,
  tokens/private keys trong chat hoặc dùng sample job ID làm evidence.
- Login chỉ light preparation/approved scheduler/account/quota queries.
  Compute/pip install/build/tests/processing/probe/train qua Slurm allocation;
  không direct GPU SSH/nohup bypass, sudo, MIG/partition/driver changes.
- Code/venv/data/models/cache/checkpoint/log/temp ở /datastore/<username>;
  verify resolved paths/quota/free space thật; shared read-only.
- Small/normal/large MIG resources theo full policy; nhỏ nhất đủ dùng,
  max72h/job, max50 queued/submitted jobs, Home bảo thủ10GB vì source conflict.
  Đây không phải allocation hiện tại. Không sửa policy/checker limits.
- MIG renderer note lịch sử không tự chặn CUDA ML hoặc đảm bảo model fit.
  Backend/architecture/VRAM cần evidence trong authorized allocation.
- Local metadata checker pass không phải SSH/Slurm/training evidence.
  Không tự cài Docker daemon trên HPC; theo site container policy.
- Thiếu account/permission/quota/live allocation thì block đúng dependency,
  không bắt đầu training và không tuyên bố preflight đạt từ fixtures local.

P02 — Train/holdout ID split:
- Chỉ split train, disjoint/coverage/deterministic seed/grouping có tests.
- Khóa tỷ lệ/seed/grouping trong spec/plan nhỏ trước code; dùng metadata
  hợp lệ thật, không bịa group ID hoặc hứa loại hết near-duplicates.
- Manifest/labels thực ở ignored outputs, không đẩy vào Git.

P03 — Chọn ASR:
- Một artifact cụ thể, exact revision, official source, license, release
  trước 26/10/2026 theo luật đã đọc, parameter count, Vietnamese/offline
  capability và hardware/backend requirements được kiểm chứng.
- Giữ ngân sách cho LLM; chỉ tải artifact sau license/resource/target checks.
  Chưa implementation ASR trong phase chọn model; không ASR API bên ngoài.

P04 — Chọn LLM/backend và resource manifest:
- Một LLM/backend/revision cụ thể; license/release/parameters/precision,
  tokenizer/prompt/output contract và dependency versions rõ.
- LLM <5B; tổng ASR+LLM+mọi model phụ <6B; context <=16,384 tokens.
  Quantization không giảm parameter count. Không tải nhiều model ngẫu nhiên
  hoặc tự thêm model phụ không tính vào manifest. Chưa code real planner.

P05 — Offline ASR adapter cho một WAV:
- Implement OfflineTranscriber theo Transcriber.transcribe(audio: Path) -> str
  và backend/artifact đã chốt ở P03, optional dependencies khóa phù hợp.
- TDD với WAV fixture tự tạo, missing/invalid file/format, local-only load,
  deterministic config; CI không tự tải weights hoặc đòi GPU.
- Integration opt-in phải thực sự load model local và transcribe một WAV
  train hợp lệ. Không lấy audio_text/gold làm output giả hoặc đổi mock pass
  thành real inference evidence. Lưu config/revision/output/timing local ignored.
- Gate cần model smoke thật; thiếu model/hardware/dependency thì chưa complete.
- Chưa triển khai full history/WER/LLM generation/SDK agent/batch solution.

LUẬT DỮ LIỆU VÀ QUYỀN ÁP DỤNG MỌI PHASE
- Cài legitimate tools/packages cần thiết đã được cho phép theo phase;
  không hỏi lại quyền chung, không cài mọi thứ cùng lúc. Heavy caches trên E.
- Dataset/SDK/audio/labels/weights/outputs/secrets không được track/push,
  kể cả private repo. Review named staging, không git add ., git clean,
  force-add, force-push hoặc sửa Git history. Nếu restricted file đã tracked,
  dừng và xin cách xử lý; không tự xóa/index-rewrite.
- Không đọc/copy/parse file dưới *_environment/; không recursive search,
  zip/tar/upload/build context đi qua dataset. Chỉ SDK chính thức nạp state.
- Một ToolEnv/mẫu/run, không reset/clone thử alternative trajectories,
  không replay history. SDK log/hash bao gồm rejected executed calls.
- Chỉ installed tools + sys.ask_missing_info; train gold/transcripts không
  vào inference, không public/private labeling để train/tune.
- Inference offline; parameter/context/time limits theo nguồn BTC. Không
  gọi proxy metric, CPU smoke, cooperative budget hoặc mock integration là
  official score/A30<=30s/container validation.
- .agents instruction/source/template đã review có thể commit theo quyền;
  run-uit-hpc/references/ là internal local/Git-ignore, không tự push raw
  policy/source/images. Backup import nằm ignored outputs, không đóng gói lên Git.
- Giữ nguyên file phân tích untracked do user thêm:
  docs/LifeMate_Zalo_AI_Challenge_2026_Phan_tich_de_bai_va_hang_muc_code.md.
- Không tự tạo tracking goal hoặc spawn subagents, không remote mới hoặc
  paid service. Markdown roles không phải delegation authority.
- CI từng bị account Billing chặn trước steps, không phải code failure;
  kiểm trạng thái mới nếu cần, không thay billing/visibility để né blocker.

THAO TÁC NGHIỆM THU VÀ KẾT THÚC
- Với mỗi phase: plan nhỏ khóa files/API/tests → tests/evidence đúng loại
  (TDD khi code) → full relevant suite → self-review/diff/data guards →
  report docs/handoff/reports/Pxx.md → cập nhật đúng hàng PHASE_STATUS.
- Commit/push chỉ reviewed named source/docs theo quyền đã cấp, không data
  hoặc private refs. Ghi SHA thực, không tự chèn SHA của chính commit đang viết.
- Sau mỗi gate đạt: tiếp tục checkpoint kế trong batch. Không đánh dấu
  phase khác complete, không lặp ToolEnv hoặc phase đã có evidence.
- Sau P05: tóm tắt P00/P01/P01.a/P01.b/P02/P03/P04/P05 cùng tests/artifacts/
  model manifests/limitations; tạo PROMPT_NEXT_SESSION.md CHỈ giao P06 rồi DỪNG.
- Nếu dừng sớm: report checkpoint blocked, missing input/external action,
  phần batch chưa làm và prompt resume đúng phạm vi; không báo đã xong P00–P05.

Lệnh baseline từ root (verify venv trước):
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
.\.venv\Scripts\python.exe -m lifemate --help
.\.venv\Scripts\python.exe -m lifemate inspect --data-root ".\dataset\train+public_test" --split train
.\.venv\Scripts\python.exe -m lifemate inspect --data-root ".\dataset\train+public_test" --split public_test

git check-ignore -v -- dataset/train+public_test/train/train.jsonl
git ls-files -- dataset
git diff --cached --name-only

Trả lời tiếng Việt, ngắn gọn, báo kết quả thực và checkpoint kế tiếp.
```

## Khi mở lại sau gián đoạn

Đọc tracker/report/commit và actual tool/model state. Bỏ qua checkpoint **đã nghiệm thu có evidence**, tiếp tục phần batch còn lại, không suy “đã có code” là complete. Nếu chưa vượt blocker, nêu đúng dependency chứ không reset/retry hoặc bỏ qua gate. Sau khi batch hoàn tất mới thay prompt bằng P06.
