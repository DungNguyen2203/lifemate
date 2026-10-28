# LifeMate — context bàn giao cho session mới

> **Lịch sử.** Trạng thái hiện hành: [docs/STATE.md](../STATE.md); việc đang làm: GitHub Issues.

**Snapshot:** 26/10/2026. Đọc file trên đĩa và Git trước khi làm; snapshot không thay thế trạng thái hiện tại.

## Trạng thái hiện hành — 28/10/2026 (đọc trước)

Đọc [SESSION_HANDOFF_2026-10-28](SESSION_HANDOFF_2026-10-28.md) và [tracker](PHASE_STATUS.md) trước.
- ASR PhoWhisper-medium đã fine-tune (job 6462), beam 5: WER dev 10.34%.
- Planner Qwen3-4B + LoRA: next-call dev (input ASR thật, khớp theo luật proxy) đạt 78.5%; dev30 end-to-end proxy đạt 64.44 (LoRA v1).
- P20.a: LLM/mẫu p95 11.4s trên MIG 1g.18gb.
- Image Docker offline chạy được (P24/P25, giả định hợp đồng).
- Đang chạy: siêu tham số LoRA (P22.d), model cuối train trên toàn bộ train.
- Chưa có: đo A30/30s end-to-end, điểm chính thức, hướng dẫn Docker của BTC.

## Trạng thái 27/10/2026 (lịch sử)

Cập nhật sau AUTHORIZATION §10 (operator chọn “a”): HPC đã chạy thật — P21 complete (WER dev 27.84% → 15.49%), P20.a reopened (đuôi ước tính có thể vượt 30s), P22.b chờ quyền upload catalog. Batch đã mở rộng đến P29 và chạy tới các gate bên ngoài: P00–P20 + P22.a complete (P01.b theo operator waiver, P14 proxy, P20 đo local), P20.a skipped, P21/P22.b/P24–P27 blocked, P23 blocked-external, P28 pending-external, P29 audit tạm. Pipeline offline thật đã có (`python -m lifemate infer`). Xem [final-handoff](../final-handoff.md), [tracker](PHASE_STATUS.md), [prompt](PROMPT_NEXT_SESSION.md). Mọi đoạn bên dưới là **lịch sử**, có thể đã lỗi thời (vd. “P01.b BLOCKED”, “batch đến P05”, “chưa có ASR/LLM”).

## Cập nhật thực thi — 26–27/10/2026 (lịch sử)

**P00 COMPLETE** trên branch `feat/p00-p05-preflight`, base `1af302f`, resume `4756775`. Operator đã tạo `.env.example` đúng placeholder sau khi extension Pi chặn write; không bypass/sửa guard. Nghiệm thu mới `outputs/phase_reports/P00/20261026_2356/audit.json`: 42/42 tests, help/inspect hai splits/25 ignore probes pass; v3.2.0/schema2.7.0 train1545/public634, không ToolEnv BTC. `.dockerignore`/guide/package src-layout đã review; chưa actual build. **P01 cũng COMPLETE**: inventory `outputs/environment/20261027_0001.json`, i5-12500H/16 logical CPUs/RAM31.63GiB, RTX3050 Laptop4GiB/driver621.01; E free125.08GiB. WSL2.6.3/default2 chưa distro, Docker chưa có, shell không elevated; chưa model/backend readiness. P01 suite42/42 pass. Tiếp tục **P01.b → P02 → P03 → P04 → P05** với gates riêng, không lặp P00/P01/P01.a. Xem [report P00](reports/P00.md), [tracker](PHASE_STATUS.md), [prompt resume](PROMPT_NEXT_SESSION.md). **P01.a COMPLETE / local Docker toolchain READY** sau approval cụ thể (AUTHORIZATION mục6, không hỏi lại): official Desktop4.97.0/build244584 checksum/signature/version verified; real elevated install exit0 trên E. Actual application `E:\Tools\Docker`, WSL boot/data/swap VHDX `E:\DockerData\wsl`; new scoped `.wslconfig` không overwrite. Client/server29.9.2, local Linux engine và real hello-world offline smoke/owned empty-volume probe pass; suite42/42 pass1.084s. Installer terms/side effects công khai theo approval, không bypass UAC/manual group/TCP/reboot/Billing. Chưa ML/backend/model/A30/solution validation. Evidence mới `outputs/phase_reports/P01.a/20261027_0021/`. Tiếp tục P01.b rồi P02–P05 nếu gate đạt, không lặp P00/P01/P01.a. Xem [report P01.a](reports/P01.a.md) và [toolchain guide](../local-toolchain.md). **P01.b BLOCKED_HPC_USER_QUOTA** (operator metadata03:00:01Z): identity/login target, private owned Datastore/resolved/writable-permission metadata, empty displayed own queue và accountuit/QoS visibility đã có. `quota -s` exit127/missing; shared NFS4 pool free2.4T/84T không per-user allowance, directory-entry bytes không usage. Cần BQT/approved quota mechanism xác nhận actual Home/Datastore usage/quota (space/inodes/enforcement; Home10/15GB conflict), trước allocation/probe. Resource outputs mới nhận27/10: Slurm client25.05.8; QoSmig1-18 job4CPU/56G/MIG1/72h, per-user aggregate12CPU/168G/3MIG, MaxJobsPU3/MaxSubmitPU50; own associationGrpJobs3 quaQoS. Conservative intersection4CPU/40G/MIG1, không đổi policy40G thành56G hay dùng12CPU/job. Parent limits có thể chặt hơn, own defaultQoS blank; partition allowlist*-unlimited không user grant. `infinite`/extra full/141GB visibility không mở quyền/policy caps. Direct agent auth last-tested255, no retry; operator bridge đang cung cấp evidence nên không coi auth là blocker duy nhất. No login install/recursive scans/data transfer/submit/GPU/train; packet2 đã có outputs operator, không yêu cầu rerun, không phải agent server execution; message mới không timestamp/exit markers, giữ unknown. Ownqueue0 chỉ snapshot03:00:01Z cũ, cần refresh trước eventual submit. Local42/42 pass1.965s không HPC READY. New ignored resource receipts `outputs/phase_reports/P01.b/20261027_1105/`, storage receipt1006 giữ nguyên. Không skip P02. Xem [report P01.b](reports/P01.b.md)/[HPC guide](../hpc-execution.md). P01.a accepted `6cb6918`; phase tiếp tục là resume P01.b sau actual quota/usage, rồi bounded minimum allocation/probe (fresh queue/stricter parent limits); không rerun resource metadata đã nhận. Các mục snapshot handoff bên dưới giữ lịch sử, không thay evidence hiện hành.

## 1. Người dùng muốn gì?

- Tiếp tục dự án LifeMate từ starter đến lời giải offline end-to-end thật.
- Chia nhỏ theo phase; không dồn nhiều subsystem vào một phase/session.
- Yêu cầu mới cho session tiếp theo: chạy liên tiếp **P00 → P01 → P01.a → P01.b → P02 → P03 → P04 → P05**. Mỗi phase vẫn có plan/tests/report/gate riêng; tự đi tiếp khi gate đạt, dừng sau P05 và handoff P06 hoặc sớm hơn vì blocker/quyền cần phối hợp. Ngoài batch được giao, mặc định một phase/session.
- Nhóm có **4 người**. README dùng chung, không cá nhân hóa theo máy hoặc cố định nhóm hai người. Cụm “hai người bắt đầu cộng tác” đã được bỏ; cảnh báo demo giả lập vẫn giữ.
- Người dùng yêu cầu đặt dataset trong workspace repository; dữ liệu đã xuất hiện tại root mới trong lúc bàn giao. **Đặt dữ liệu trong folder local không có nghĩa commit dataset lên GitHub.**

### Quyền cài công cụ và server trường — cập nhật mới

Người dùng đã cho phép cài các công cụ cần thiết để hoàn thành dự án. Đọc [AUTHORIZATION.md](AUTHORIZATION.md) và `AGENTS.md` tại root: cài dependency đúng phase, official source/license; Docker application và WSL/image data nặng ưu tiên E. Không cần hỏi lại quyền cài package chung, nhưng UAC/reboot/BIOS/driver/chi phí vẫn cần phối hợp.

`.agents` được người dùng yêu cầu sửa trực tiếp cho LifeMate. Canonical route mới là `.agents/skills/run-uit-hpc/SKILL.md` và `references/uit-policy.md` của skill. README/roles/rules/workflows và project-context skill đã đồng bộ, legacy ledger/check logs được giữ recoverable ngoài active root; xem [AGENTS_ADAPTATION.md](AGENTS_ADAPTATION.md). Site policy/nguồn giữ nguyên; renderer blocker lịch sử không áp dụng tự động cho CUDA ML. Trước HPC planning/commands đọc đủ skill và policy; thiếu thì fail-closed. Chưa có issued account/target/quota/allocation được xác nhận, chưa SSH/submit/training trong phiên audit.

Docker CLI chưa có trên PATH và chưa thấy Desktop ở các vị trí thông dụng đã kiểm. WSL package 2.6.3.0/kernel 6.6.87.2-1 đã được quan sát, default2, shell không elevated; không coi đó là đã cài Docker hoặc đủ mọi prerequisites. Tool setup và HPC preflight là P01.a/P01.b, **không làm chung P00**.

## 2. Repo và baseline

- Workspace hiện tại: `E:\LifeMate`.
- Remote: `https://github.com/DungNguyen2203/lifemate` (**private**; trước 28/10/2026 tên là `lifemate-starter`).
- Branch khi bắt đầu viết handoff: `main`.
- Baseline source/docs đã publish trước handoff: `a6ae0748ecccf48143675e1b34a264a820a6d11f`.
- Commit này đã chứa starter + README portable. Sau khi thêm handoff, HEAD có thể mới hơn: luôn `git log`/`git status`, không reset về SHA baseline.
- Python virtualenv đã có tại `.venv`; core Python >=3.10, chỉ stdlib. `pyproject.toml` có setuptools để đóng gói, chưa có ML dependencies.
- Kiểm baseline trong phiên bàn giao: **42/42 unittest pass trên Python virtualenv hiện tại**, CLI help hoạt động. Trước đó cả Python 3.10 và 3.12 local đã pass; không coi đó là kiểm mới của session tương lai.
- CI có workflow 4 jobs Linux/Windows × Python 3.10/3.12. Lần kiểm trước báo Billing/spending limit, jobs bị chặn trước steps (run `40344555938`), không phải test code fail. Chưa xác minh tài khoản đã được xử lý; không thay Billing hoặc visibility để né vấn đề.

Lệnh baseline:

```powershell
Set-Location E:\LifeMate
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
.\.venv\Scripts\python.exe -m lifemate --help
git status --short
git log -3 --oneline
```

## 3. Dataset: đã làm và chưa làm

**Quan sát khi viết handoff:**

- Đầu phiên root cũ còn có, root mới chưa có; trong lần kiểm cuối, `E:\LifeMate\dataset\train+public_test` **đã tồn tại**, root cũ `E:\dataset\train+public_test` không còn được quan sát thấy.
- Đã đọc README/VERSION tại root mới và chạy CLI inspect: train 1545/46 apps/147 tools, public 634/36 apps/122 tools, schema 2.7.0, không mở môi trường.
- Trợ lý không thực hiện move/copy/delete dataset; chỉ ghi nhận thay đổi và kiểm allowed inputs. Session mới vẫn phải xác minh lại root hiện tại.
- `.gitignore` đã có `dataset/`, `data/`, các split, `**/*_environment/`, `**/zaic_tools/`, audio/JSONL/weights/outputs/secrets. `git check-ignore` đã xác nhận các path dataset dự kiến bị ignore.
- Dataset gói đã kiểm tra: release **v3.2.0**, catalog **2.7.0**, **1.545 train**, **634 public**; chưa có private trong lần kiểm trước. Nếu version khác, đọc evidence thật, không ép counts cũ.
- WAV đã kiểm header trước đây: 16 kHz/mono/16-bit PCM, tổng 6.969 file kể cả user history. Không có đánh giá ASR thật từ thống kê header.
- Catalog train 46 apps/147 tools, public 36 apps/122 tools (bao gồm sys). Public có 11 apps/34 tool names ngoài train catalog; cần schema-driven, không hard-code theo tập train.

Với layout đã quan sát ở root mới:

```powershell
$env:LIFEMATE_DATA_ROOT = (Resolve-Path '.\dataset\train+public_test').Path
.\.venv\Scripts\python.exe -m lifemate inspect `
  --data-root "$env:LIFEMATE_DATA_ROOT" --split train
.\.venv\Scripts\python.exe -m lifemate inspect `
  --data-root "$env:LIFEMATE_DATA_ROOT" --split public_test
```

CLI **không tự đọc `.env` hoặc biến `LIFEMATE_DATA_ROOT`**. Phải truyền `--data-root`; biến chỉ giúp viết lệnh. `Dataset(root, split)` đã nhận root bất kỳ hợp lệ; chuyển folder không đòi viết lại adapter.

Không dùng `Get-ChildItem -Recurse`, search toàn dataset, zip/tar cả repo, Docker build hoặc upload artifacts mà chưa loại dữ liệu hạn chế. Không đọc/copy/parse file dưới `*_environment/` để “kiểm tra nhanh”. Có thể đọc README/VERSION/manifest/catalog, audio được phép và mã SDK; state chỉ do SDK chính thức tự nạp.

### Những việc local còn thiếu và file ngoài phạm vi

- `.dockerignore` và `.env.example` **chưa tồn tại** khi kiểm cuối. P00 vẫn pending vì chưa hoàn tất các guard/setup artifact; không đánh dấu complete chỉ vì root/inspect đã kiểm được.
- Trước adaptation, `.agents/` và `docs/LifeMate_Zalo_AI_Challenge_2026_Phan_tich_de_bai_va_hang_muc_code.md` do người dùng thêm đang untracked. Theo yêu cầu mới, chỉ `.agents` routing/instructions đã được sửa có backup và review. Tài liệu phân tích vẫn giữ nguyên/untracked. Không `git add .` hoặc `git clean`; kiểm trạng thái thật trước staging.
- File phân tích đề bài trên có thể đọc thêm nếu cần, nhưng handoff không phụ thuộc việc file đó đã được Git theo dõi.
- Instruction/source/template `.agents` đã review có thể được chia sẻ, nhưng `skills/run-uit-hpc/references/` chứa policy/source/images nội bộ giữ local, Git-ignore. Clone khác phải nhận qua kênh nội bộ hợp lệ trước HPC; không giả policy/discovery đã có. Không tự push raw evidence của trường.

## 4. Code hiện có: tiếp tục, không viết lại

| File | Chức năng và giới hạn |
|---|---|
| `src/lifemate/contracts.py` | Dataclasses `Sample`, `ToolCall`, `Request`, `Observation`; Protocols `Transcriber`, `Planner`, `Environment`. Docstring cũ còn nhắc two contributors, không phải giới hạn kỹ thuật hoặc thông tin team hiện tại. |
| `data.py` | `Dataset(root, split).load_samples()`/`.load_catalog()`. Input sạch, không trả label/audio_text; user history audio thành Path; không scan environment. |
| `catalog.py` | `tools_for_sample(catalog, context)` lọc đúng installed tool names + `sys.ask_missing_info`, giữ extensions. |
| `agent.py` | `build_request` ASR các user history rồi audio cuối; `run_sample` loop validate → call → observations, lấy SDK log/hash. Mặc định 8 quyết định, 30s **cooperative**, chưa hard preemption. |
| `runtime.py` | `ToolEnvFactory(dataset)(sample_id)` import SDK đúng split, từ chối cache sai; nhớ IDs đã tạo trong factory. Một factory/run, không tạo factory mới để reset; synchronous adapter, không coi là sandbox hoặc thread-safe global enforcement. |
| `submission.py` | UTF-8 JSONL strict types/duplicate IDs/coverage/hash hex64, no overwrite; pass `forbidden_root=dataset.root`. Không replay, không chấm điểm, không chứng minh hash đúng. |
| `demo.py` | Scripted transcriber/planner/toy memory environment, 3 kịch bản tự tạo. **Không phải ASR/LLM thật hoặc SDK/hash BTC.** |
| `cli.py` | Chỉ `demo`, `inspect`, `validate`; chưa `infer`, `train`, `score`. |
| `tests/` | 42 tests với fixtures tự tạo và SDK double; không dataset/GPU required. |

API phải giữ hoặc đổi có kế hoạch/tests:

```text
Transcriber.transcribe(audio: Path) -> str
Planner.next_call(request: Request, tools: list[dict], observations: list[Observation]) -> ToolCall | None
ToolEnvFactory(dataset)(sample_id: str) -> Environment
run_sample(sample, catalog, transcriber, planner, env_factory,
           *, max_steps=8, budget_seconds=30.0, clock=time.monotonic) -> dict
write_submission(path, rows, *, forbidden_root=None) -> None
validate_submission(path, expected_ids) -> list[dict]
```

`Request` chứa `sample_id`, `text`, `context`, `history`. `Observation` chứa `call`, `result`, `executed`; validation không thực thi có `executed=False`. `None` là stop, không tự khẳng định tác vụ thành công. `ok:true, done:false` phải được planner xử lý như no-op, không phải thành công mặc định.

## 5. Những gì CHƯA được thực hiện

- Chưa chọn/download ASR hoặc LLM, chưa cài ML stack, chưa code plugin model thật.
- Chưa có GPU inventory/khả năng A30 local, model parameter manifest, token-budget prompt, training/holdout pipeline hoặc WER/dev task score.
- Chưa batch inference, checkpoint/resume, hard timeout worker, real infer CLI.
- Chưa có scorer đầy đủ được kiểm chứng, Docker contract/image/offline container test, public/private inference hoặc portal submission.
- SDK smoke trước đây chỉ một train ToolEnv, zero calls, log/hash từ SDK. **Không dùng evidence đó để gọi là agent giải đúng một mẫu.**

## 6. Luật không được quên

- Không đọc/copy/parse `*_environment/`; không full-state shortcut vào planner.
- Đúng một ToolEnv/mẫu/run; không clone/reset để thử trajectories hoặc replay gold.
- History đã áp dụng vào initial environment; không chạy lại, không chép history calls vào log lượt cuối.
- Train `audio_text` và `label` là gold cho phát triển, không được lọt vào input inference/holdout test. Nếu cần đọc gold để train/evaluate, tạo reader train-only riêng; không sửa `Dataset.load_samples()` để trả nhãn cho agent.
- Public/private không được gán nhãn bằng tay hay external model để train/tune.
- Runtime/canonical hash khác nhau theo split; đổi split phải dùng SDK tương ứng, tránh module cache.
- `sys.ask_missing_info` arguments là `tool_name` và `params`; `x-one-of` yêu cầu ít nhất một nhóm; `x-ref` không được bịa ID.
- Tool đặt xe local là `ride_hailing.book`, bắt buộc `pickup/dropoff/vehicle`; không copy `ride.book` với `from/to` từ ví dụ Description.
- Mọi executed calls, cả rejected calls, lấy từ SDK log; `state_hash` lấy qua SDK. `label.final_state` chỉ chứa app thay đổi, không phải full state để hash gold.
- Tổng <6B, LLM <5B, context ≤16,384, offline và 30s/mẫu theo phần cứng BTC; model/data public đúng điều kiện phát hành trước 26/10/2026 và license.
- State hash mismatch hoặc M=0 → 0 khi gold không rỗng; tool matching one-to-one, fuzzy token-F1 >0.6 sau lowercase/NFC; gold rỗng chỉ đúng khi submitted calls rỗng. Không có scorer chuẩn thì ghi rõ proxy/giới hạn.

## 7. Tài liệu cần đọc và thứ tự

1. `AGENTS.md` ở root, [AUTHORIZATION.md](AUTHORIZATION.md), [audit quyền/routing](FINAL_AUDIT.md), file này, [phase status](PHASE_STATUS.md) và [prompt tiếp tục](PROMPT_NEXT_SESSION.md).
2. [Scope end-to-end](../superpowers/specs/2026-10-26-lifemate-end-to-end-scope.md).
3. [Roadmap P00–P29](../superpowers/plans/2026-10-26-lifemate-end-to-end-phases.md) và [phase template](PHASE_TEMPLATE.md).
4. README, CONTRIBUTING, code/tests liên quan phase.
5. `docs/implementation-log.md` và starter plan/spec để hiểu lịch sử, không coi non-goals cũ là lệnh cấm mở rộng dự án sau yêu cầu mới.
6. README/VERSION/README SDK trong gói dữ liệu tại root thực tế, không mở state files.

Không cần đọc memory của agent hoặc các project khác để tiếp tục. Source luật ưu tiên [portal BTC](https://challenge.zalo.ai/portal/lifemate); phải kiểm nguồn mới khi model/Docker/rules thay đổi.

## 8. Việc đầu tiên của session mới

Dùng [prompt batch P00–P05](PROMPT_NEXT_SESSION.md), bắt đầu ở checkpoint đầu tiên chưa có evidence. P00 vẫn cần local config/Git/build guards, baseline tests và report trước P01. Sau mỗi phase trong batch đạt gate thì tiếp tục checkpoint kế tiếp; không dừng chỉ vì default cũ một phase/session. Không cài Docker hoặc truy cập trường trong P00. Thiếu root/account/quota/UAC/quyền thì dừng đúng dependency, không fake complete hoặc tự bỏ qua checkpoint để đến P05. Sau P05 tạo handoff P06 và dừng. Không tự tracking goal, delegation, remote mới hay paid service.
