# LifeMate End-to-End — Phased Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans for the selected phase. Use subagent-driven-development only if the operator explicitly requests delegation. Checkboxes record evidence-backed completion, not intent.

**Goal:** Tiếp tục starter thành pipeline LifeMate offline thật, theo phase nhỏ, có gate/report riêng. Batch hiện hành (operator mở rộng ba lần 27/10/2026) là P00–P29 gồm nhánh tùy chọn (làm hoặc skipped-with-reason); dừng ở gate bên ngoài thật hoặc blocker thật, không chạy toàn roadmap.

**Architecture:** Giữ data/catalog/agent/SDK/JSONL đang có; bổ sung ASR và LLM qua Protocol hiện tại. Tách model selection, implementation, evaluation và deployment thành các phase riêng; không thay demo giả thành kết quả thi.

**Tech Stack:** Python 3.10+; unittest; ML dependencies/backends chỉ chọn sau inventory phần cứng và license/release audit. Không mặc định CUDA, Transformers, vLLM hoặc model cụ thể khi chưa kiểm chứng.

**Spec:** [End-to-end scope](../specs/2026-10-26-lifemate-end-to-end-scope.md).

**Status:** Roadmap bàn giao. **P00–P29 và các phase con chưa được thực hiện.** Quyền cài công cụ/Docker trên E và routing server trường được bổ sung trong [AUTHORIZATION.md](../../handoff/AUTHORIZATION.md); quyền này không gộp nhiều phase hoặc bỏ qua site policy. Đây không phải một implementation plan khóa sẵn cho những model/hợp đồng chưa biết. Trước mỗi phase, tạo một plan nhỏ từ [phase template](../../handoff/PHASE_TEMPLATE.md), khóa đúng API/tests và quyết định còn thiếu. Không tạo lại hoặc chạy lại các phase đã có evidence ở [tracker](../../handoff/PHASE_STATUS.md).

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

## Review Focus

1. Dataset chuyển vào workspace vẫn không được lọt Git/Docker/package context: P00, P24.
2. ASR/history, dev labels và tool results tương lai không được leak thành đầu vào inference: P02, P06, P13, P14.
3. Model output lỗi, missing-info và out-of-scope không được biến thành hành động bịa hoặc [] che lỗi: P10–P12.
4. Timeout/crash/resume không được mở lại cùng mẫu để thử nhánh khác hoặc giả hash: P15–P18.
5. Scorer thiếu, CPU-only benchmark hoặc Docker mount chưa rõ không được báo thành điểm/hiệu năng/container chính thức: P14, P20, P23–P29.

## Quy tắc thực hiện một phase

1. Đọc tracker và source đúng phạm vi. Xác nhận dependency thật, không dựa vào mô tả “đã làm”.
2. Chốt một deliverable, file/API/tests, điều kiện pass và phần tuyệt đối không làm trong phase.
3. Code theo RED → GREEN → full suite; configuration/research phases dùng kiểm tra hành vi/evidence phù hợp, không tạo test chỉ grep văn bản.
4. Review diff, staged files và hạn chế cuộc thi. Commit source/docs theo quyền được cấp; không auto push dữ liệu hoặc thay nhánh của người khác.
5. Cập nhật tracker: status, commit, test command/result, artifacts, limitations, next phase. Ngoài batch được giao, tạo prompt rồi dừng. Trong batch hiện hành, chỉ sau gate đạt mới tiếp tục checkpoint kế tiếp.

**Batch được operator yêu cầu (mở rộng 27/10/2026, lần ba):** P00 → … → P29. Không hỏi lại quyền tiếp tục giữa các gate đã đạt; dừng ở gate bên ngoài thật. Nếu thiếu input/quyền/tài nguyên bắt buộc, ghi blocked và dừng đúng dependency; không tự bỏ qua checkpoint. Mỗi phase vẫn có plan/tests/report riêng, không gộp các subsystem vào một phase hoặc triển khai P20.a–P29. Nếu phase quá rộng, tách Pxx.a/Pxx.b trước code. Ngoài batch được giao, mặc định một session = một phase.

## Dependency map và các phase

| ID | Một đầu ra chính | Dependency | Mảng gợi ý |
|---|---|---|---|
| P00 | Xác nhận root dataset local và biên an toàn Git/build | Người dùng chuyển/chốt đường dẫn | Data/runtime |
| P01 | Inventory phần cứng/môi trường local | P00 | Evaluation/deployment |
| P01.a | Toolchain local và Docker trên E | P01 | Evaluation/deployment |
| P01.b | UIT HPC policy/access/storage preflight | P01, `.agents` policy + issued account | Data/runtime |
| P02 | Train/holdout ID split tái lập, không leakage | P00 | Data/runtime |
| P03 | Quyết định và manifest ASR artifact | P01; P01.b nếu chạy trên trường | ASR/history |
| P04 | Quyết định và manifest LLM artifact + tổng tham số | P01, P03; P01.b nếu chạy trên trường | Planner |
| P05 | Offline ASR adapter cho một WAV | P03 | ASR/history |
| P06 | History audio được ASR đúng thứ tự trong request | P05 | ASR/history |
| P07 | Báo cáo chất lượng ASR trên train holdout | P02, P06 | ASR/history |
| P08 | Context/prompt builder có token budget | P04 | Planner |
| P09 | Backend LLM local deterministic | P04 | Planner |
| P10 | Decoder model output → ToolCall hoặc stop | Hợp đồng output từ P04/P08 | Planner |
| P11 | Planner.next_call dùng backend thật | P08–P10 | Planner |
| P12 | Hành vi hỏi thiếu thông tin/ngoài phạm vi | P11 | Planner |
| P13 | Một mẫu dev chạy end-to-end bằng audio thật | P02, P06, P12 | Data/runtime |
| P14 | Dev evaluator có provenance và giới hạn rõ | P02, P13, scorer evidence | Evaluation/deployment |
| P15 | Hard deadline cho inference worker | P13 | Data/runtime |
| P16 | Batch runner theo danh sách ID | P13, P15 | Data/runtime |
| P17 | Checkpoint/resume không reset trajectory | P16 | Data/runtime |
| P18 | CLI real inference + output preflight | P16, P17 | Data/runtime |
| P19 | Báo cáo deterministic rerun | P18 | Evaluation/deployment |
| P20 | Benchmark end-to-end | P14, P18, P19 | Evaluation/deployment |
| P20.a | Tối ưu một bottleneck, nếu cần | P20 | Chủ module bottleneck |
| P21 | ASR fine-tune, chỉ nếu có evidence cần thiết | P07, P20, P01.b cho HPC | ASR/history |
| P22.a | Dữ liệu SFT planner, chỉ nếu cần fine-tune | P14, P20 | Planner |
| P22.b | Planner checkpoint mới từ bộ SFT đã khóa | P22.a, P01.b cho HPC | Planner |
| P23 | Hợp đồng Docker/mount/entrypoint BTC đã xác nhận | Tài liệu BTC | Evaluation/deployment |
| P24 | Image Docker chứa solution, không dataset | P01.a, P18, P23 | Evaluation/deployment |
| P25 | Kiểm chứng container offline thật | P19, P20, P24 | Evaluation/deployment |
| P26 | Public inference artifact hợp lệ | P25, model/config chốt | Cả nhóm review |
| P27 | Bản đóng băng solution và checksum giao nộp | P26 | Cả nhóm review |
| P28 | Private compatibility/artifact | P27, private release | Cả nhóm review |
| P29 | Audit cuối + tài liệu vận hành/bàn giao | Các phase bắt buộc đã đạt | Cả nhóm review |

P03/P04 có thể chuẩn bị song song với P02 ở các workspace riêng nếu người dùng cho phép. Không tự dispatch agents. P20.a, P21 và P22.a/P22.b là nhánh tùy chọn, **không phải điều kiện bắt buộc để có pipeline thật**; bỏ qua chỉ sau quyết định có evidence và ghi `skipped-with-reason`, không đánh dấu implemented. Nếu có fine-tune hoặc đổi runtime/model, phải chạy lại P19/P20/P25 với cấu hình mới trước public/freeze.

---

### P00 — Dataset local và biên an toàn

**Deliverable:** Dataset root đã xác minh và cấu hình local không bị đưa vào Git/build.

**Files:** `.env.example` (chỉ placeholder `LIFEMATE_DATA_ROOT=./dataset/train+public_test`), `.dockerignore`, `.gitignore` nếu thực sự thiếu rule, `docs/local-data-setup.md`; không sửa product code khi adapter hiện tại đã hỗ trợ root.

**Consumes/produces:** Root do người dùng chuyển/chốt → giá trị `LIFEMATE_DATA_ROOT`; CLI hiện tại vẫn phải truyền `--data-root`, không tự đọc `.env`.

- [ ] Kiểm git status/branch và các file README/VERSION tại root mới; thiếu root thì hỏi đường dẫn thực, không tự move/copy dataset.
- [ ] Kiểm `.gitignore` thực sự ignore toàn `dataset/`, SDK/weights/outputs/secrets; kiểm `git ls-files -- dataset` rỗng. Nếu đã tracked, dừng và xin xử lý index/history, không tự xóa dữ liệu/lịch sử.
- [ ] Bổ sung build-context/package guards; không build Docker hoặc tạo archive cả repo ở phase này.
- [ ] Chạy full suite; chạy `inspect` train/public bằng `--data-root` mới, không SDK execution. So release/counts với dữ liệu thực, không ép đúng count nếu là version khác.
- [ ] Ghi root/version/commands/evidence vào local artifact và tracker; không commit dữ liệu cá nhân.

**Gate:** Existing tests pass, `inspect` chạy, không tracked assets; `.dockerignore` được review, còn xác nhận context thật ở P24. **Không làm:** model, GPU setup, training, scorer hoặc batch inference.

### P01 — Phần cứng và môi trường local

**Deliverable:** Báo cáo khả năng chạy, không cài ML stack hàng loạt.

**Files:** `outputs/environment/<run-id>.json` (ignored); tóm tắt portable trong phase report.

**Consumes/produces:** Python/OS/GPU/driver/disk/RAM hiện có → giới hạn lựa chọn backend ở P03/P04.

**Gate:** Lệnh thực tế như Python version và `nvidia-smi` nếu có được ghi lại; CPU-only/không Docker/không GPU được báo đúng. Không suy A30 từ tên thư mục hoặc từ luật chấm. Không in secrets, quét toàn máy hoặc thay driver. Nếu phần cứng không phù hợp, xin quyết định máy chạy trước tải/training nặng.

### P01.a — Toolchain local và Docker trên E

**Deliverable:** Công cụ local cần thiết đã cài/kiểm chứng đúng vị trí; không train/build solution.

**Files:** Tool versions/install receipt trong ignored outputs; portable notes dưới `docs/local-toolchain.md`.

**Gate:** User đã cấp quyền cài tools trong AUTHORIZATION; chỉ cài phần cần thiết, official installer/license, kiểm OS/WSL/virtualization/disk trước. Docker application đề xuất `E:\Tools\Docker`, WSL/image data `E:\DockerData\wsl`, cache `E:\AI-Cache`; kiểm actual locations sau cài. Các Windows system components có thể còn trên C phải được thông báo, không âm thầm fallback. UAC/reboot/BIOS/driver/paid license cần phối hợp, không tự mở quyền admin hoặc xóa data. `docker version` client/server + container smoke phải chạy thật trước khi gọi ready. Nếu chưa prerequisites, ghi blocked; không build Docker solution ở phase này.

### P01.b — UIT HPC preflight

**Deliverable:** Receipt quyền/account/VPN/quota/Datastore/scheduler và kế hoạch allocation tương thích workload ML.

**Files:** `docs/hpc-execution.md` (tóm tắt sạch), ignored metadata/evidence dưới outputs; đọc đầy đủ skill/policy theo `AGENTS.md` trước bất kỳ runnable server commands.

**Gate:** Xác nhận issued account/target/scope thật; không credentials trong chat/log. Chỉ queries/file-prep nhẹ được phép trên login; installs/tests/build/data processing/probe/train qua Slurm allocation. Code/venv/cache/checkpoint dưới `/datastore/<username>`, shared read-only, quota/home/queue actual. Nếu có GPU probe, cần plan/job được phép trước, không lấy synthetic IDs làm allocation. Renderer restriction trong source lịch sử không tự chặn CUDA ML; cần kiểm architecture/VRAM/backend thực cho model. Không sudo, không cài Docker daemon lên server, không sửa policy limits. Thiếu account/quota/policy hoặc dữ liệu không được phép truyền thì block đúng dependency; không bắt đầu training. Checker pass không thay live evidence.

### P02 — Tách train/holdout

**Deliverable:** Danh sách ID train/dev cố định, chỉ từ split train.

**Files/API dự kiến:** `src/lifemate/dev_split.py`: `make_dev_split(train_ids, groups, seed) -> dict[str, list[str]]`; `tests/test_dev_split.py`; outputs dưới `outputs/dev_split/`.

**Tests/gate:** Disjointness, bao phủ đúng ID train, seed tái lập, nhóm hội thoại/kịch bản không bị chia chéo; không đọc public/private làm gold. Khóa tỷ lệ/seed/grouping bằng spec phase trước khi code; không giả định có group ID chính thức. Nếu thiếu group metadata, ghi giới hạn và dùng tiêu chí từ train hợp lệ, không tuyên bố hoàn toàn không gần trùng.

**Không làm:** train model hoặc in/chuyển toàn bộ nhãn vào Git.

### P03 — Chọn ASR artifact

**Deliverable:** Một quyết định ASR có nguồn/license/revision và ngân sách tham số.

**Files:** `configs/asr-model.example.json`, model selection note; weights tải local ignored sau khi điều kiện tài nguyên/quyền tải được xác nhận.

**Gate:** Xác minh ngày phát hành trước 26/10/2026 theo luật đã đọc, license, exact revision, parameter count, local-load capability, tiếng Việt và yêu cầu phần cứng; chừa ngân sách cho LLM. Nếu không tìm được nguồn đáng tin, hỏi người dùng, không bịa metadata. Chưa implementation ASR hoặc gọi API ASR test.

### P04 — Chọn LLM artifact và khóa hợp đồng backend

**Deliverable:** Một quyết định LLM/backend cùng manifest toàn hệ.

**Files:** `configs/llm-model.example.json`, `configs/resource-manifest.example.json`, model selection note.

**Gate:** LLM <5B; tổng ASR+LLM+mọi thành phần <6B; context ≤16,384. Ghi revision/license/release/source, prompt format, output contract, precision và dependency versions. Quantization không giảm parameter count. Không tự thêm model phụ không tính tham số. Chốt quyết định còn thiếu trước tải nặng; chưa code planner.

### P05 — ASR cho một audio

**Deliverable:** `OfflineTranscriber` thực hiện Protocol `transcribe(audio: Path) -> str`.

**Files:** `src/lifemate/asr.py`, optional dependencies trong `pyproject.toml`, `tests/test_asr.py`.

**Tests/gate:** Đường dẫn WAV hợp lệ, thiếu file/format không hợp lệ, load local-only, deterministic config, smoke một WAV train hợp lệ. Unit tests dùng fixture tự tạo; model integration opt-in, không tải weights trong CI. Không dùng `audio_text` để giả transcribe. Chưa xử lý toàn history hoặc đánh giá WER.

### P06 — History audio

**Deliverable:** Request có transcript từ ASR thật cho các user turns, đúng thứ tự.

**Files:** `src/lifemate/history.py` nếu cần; chỉnh `agent.build_request` có kiểm soát; `tests/test_history.py`.

**Tests/gate:** User audio + assistant text/calls/results, history rỗng, assistant thiếu results, tham chiếu nhiều lượt; không leak train transcript, không replay history calls. Tái sử dụng logic đã có nếu đủ, không viết lại vô cớ. Cache chỉ hợp lệ trong phạm vi run/model, không dùng cache bên ngoài để loại chi phí ASR khỏi thời gian chấm.

### P07 — Đánh giá ASR trên dev

**Deliverable:** Báo cáo WER/chẩn đoán ASR trên holdout của train.

**Files:** `src/lifemate/evaluate_asr.py`, `tests/test_asr_metrics.py`, ignored outputs.

**Tests/gate:** Cặp transcript có WER biết trước, quy tắc chuẩn hóa ghi rõ, report ID coverage/latency/model revision. Phân tích số tiền/giờ/tên/địa chỉ từ dữ liệu train được phép. Không tuyên bố ASR accuracy hoặc điểm tác vụ trên public; chưa fine-tune.

### P08 — Context và token budget

**Deliverable:** Prompt builder giữ đúng context/schema/observations trong giới hạn tokenizer thật.

**Files/API dự kiến:** `src/lifemate/context_builder.py`: `build_messages(request, tools, observations, tokenizer, budget) -> list[dict]`; `tests/test_context_builder.py`.

**Tests/gate:** `home_address`/`work_address`, tọa độ, timezone/current_time từ sample, history đã transcribe, schema chưa thấy ở train; không label/raw state. Tổng input cộng phần reserve generation không vượt cấu hình ≤16K; không âm thầm cắt bỏ required schema/thông tin thiết yếu. Không code LLM generation.

### P09 — Backend LLM offline

**Deliverable:** Backend load artifact P04 và sinh output deterministic.

**Files/API dự kiến:** `src/lifemate/llm_backend.py`: `generate(messages, generation_config) -> str`; `tests/test_llm_backend.py`.

**Tests/gate:** Local-only load, không API/network, seed/temperature/greedy rõ, generation/token limits; model integration opt-in. Unit tests không cần GPU, nhưng pass mocks không thay thế smoke model thật. Chưa thực thi tools.

### P10 — Decoder quyết định

**Deliverable:** Parse model response thành `ToolCall` hoặc stop theo contract đã chốt.

**Files/API dự kiến:** `src/lifemate/decision_decoder.py`: `decode_decision(text) -> ToolCall | None`; `tests/test_decision_decoder.py`.

**Tests/gate:** JSON hợp lệ, stop rõ ràng, lỗi syntax/duplicate keys/NaN/wrong types/multiple calls bị xử lý xác định. `None` chỉ xuất hiện khi model thực sự chọn stop, không dùng làm fallback cho mọi lỗi parse. Không bịa tool name/arguments và không gọi ToolEnv.

### P11 — Planner thật

**Deliverable:** `OfflinePlanner.next_call(request, tools, observations)` nối P08–P10.

**Files:** `src/lifemate/planner.py`, `tests/test_planner.py`.

**Tests/gate:** Call sau phụ thuộc observation trước, `executed=False`, `ok:false`, `done:false`, tools chỉ trong installed set; model/plugin state tách giữa sample. Decode repair nếu dùng phải có giới hạn và tính vào budget; chưa chạy batch SDK hoặc fine-tune.

### P12 — Hỏi thêm và ngoài phạm vi

**Deliverable:** Hành vi stop/ask/out-of-scope của planner có tests và dev evidence.

**Files:** Chỉnh `planner.py`/prompt khi cần, `tests/test_planner_policies.py`.

**Tests/gate:** Thiếu required/x-one-of gọi đúng `sys.ask_missing_info(tool_name, params)`; không bịa ID. Hoàn thành một phần rồi hỏi khi hợp lý; request chỉ đọc không bị coi là OOS; unsupported apps trả không calls. Không hard-code theo ID/gold public. Đây là policy phase, không thêm model/tool ngoài scope.

### P13 — Một mẫu end-to-end thật

**Deliverable:** Một mẫu dev từ audio đến SDK log/hash bằng ASR/planner thật.

**Files/API dự kiến:** `src/lifemate/inference.py`: `infer_one(sample, catalog, transcriber, planner, factory, config) -> dict`; `tests/test_inference_one.py`.

**Gate:** Reuse `run_sample`; đúng một ToolEnv; không nhãn vào model, không replay history, không full-state API. Đầu ra do SDK, trace đủ để audit và nằm ignored. Có integration smoke không suy thành accuracy toàn tập. Chưa batch, timeout worker hoặc public predictions.

### P14 — Dev evaluator

**Deliverable:** Evaluator đối chiếu predictions với gold train/dev, có provenance metric.

**Files:** `src/lifemate/evaluation.py`, `tests/test_evaluation.py`, ignored reports.

**Tests/gate:** Matching one-to-one, calls thừa/lỗi schema, gold rỗng, M=0, threshold fuzzy >0.6, hash gate nếu có reference hash hợp lệ; mean×100. Có script BTC thì dùng làm chuẩn. Nếu thiếu tokenizer/scorer/gold hash, xin nguồn hoặc công bố metric proxy/những phần chưa xác minh; **không báo điểm chính thức đầy đủ**. `label.final_state` là partial state, không tự hash nó. Không mở ToolEnv thứ hai để chạy gold trong cùng inference nhằm tìm đáp án. Không đọc raw environment trong evaluator của đội.

### P15 — Hard timeout worker

**Deliverable:** Worker có deadline thật, không chỉ check trước/sau model call.

**Files:** `src/lifemate/worker.py`, `tests/test_worker_deadline.py`.

**Tests/gate:** Stub model treo bị chặn/terminate, GPU/model lifecycle có thiết kế rõ, sample bị timeout không bị chạy lại để thử nhánh khác. Giữ artifact lỗi/partial logs có thật; không hash giả hoặc [] giả. Nếu chưa có hướng dẫn output cho crash/timeout, fail-closed và chưa tạo file final hoàn chỉnh, hỏi BTC/user thay vì phát minh định dạng. Chưa auto resume hoặc batch full.

### P16 — Batch runner

**Deliverable:** Chạy nhiều sample theo manifest bằng pipeline thật, output preflight trước ToolEnv đầu tiên.

**Files/API dự kiến:** `src/lifemate/batch.py`: `run_batch(samples, pipeline, output, config) -> RunReport`; `tests/test_batch.py`.

**Tests/gate:** Output tồn tại/duplicate IDs/config lỗi bị từ chối trước execution; mỗi ID một môi trường; thứ tự/coverage; lỗi giữa batch không giả thành prediction thành công. Model được load/tái dùng theo thiết kế worker, không mặc định reload mỗi sample mà bỏ qua chi phí. Chưa checkpoint/resume.

### P17 — Checkpoint và resume

**Deliverable:** Resume dựa trên journal tương thích, không reset sample đã khởi chạy.

**Files:** `src/lifemate/checkpoint.py`, `tests/test_checkpoint.py`; journal dưới ignored outputs.

**Tests/gate:** completed IDs không chạy lại; chưa bắt đầu mới được chạy; inflight/failed/unknown sau crash không tự retry. Kiểm model/tokenizer/SDK/split/config/seed fingerprints; mismatch phải từ chối. Không phát lại gold hoặc calls cũ để tạo môi trường mới thuận lợi. Quy tắc phục hồi sample không rõ phải được chốt trước khi code; không hứa cứu được hash khi worker đã chết.

### P18 — CLI inference thật

**Deliverable:** Lệnh `infer` nối model config, batch và JSONL output.

**Files:** `src/lifemate/cli.py`, `tests/test_cli_infer.py`, README usage.

**Gate:** Flags root/split/model config/output rõ; không dùng DemoTranscriber/Planner; lỗi config/weights/paths phát hiện sớm; CLI exit code phản ánh run thất bại. JSONL có đúng ID/log/hash, không lẫn stdout logs. Test bằng fixtures tự tạo và model integration opt-in. Chưa nộp portal.

### P19 — Deterministic rerun

**Deliverable:** Báo cáo hai run độc lập tái lập calls/hash trên dev.

**Files:** `src/lifemate/repro_check.py`, `tests/test_repro_check.py`, ignored report.

**Gate:** So sánh artifact thật, cùng model/config/revision/SDK/seeds; phát hiện khác biệt theo ID. Mỗi run có ID riêng và đúng một môi trường/mẫu, không reset giữa trajectory để thử lựa chọn. Đây là kiểm chứng tái lập, không tìm kiếm gold. Không nói deterministic chỉ vì temperature=0.

### P20 — Tốc độ và tài nguyên

**Deliverable:** Báo cáo benchmark end-to-end, chưa thay thuật toán/model để tối ưu.

**Files:** `src/lifemate/benchmark.py`, `tests/test_benchmark.py`; report ignored.

**Gate:** Latency gồm audio cuối/history ASR, planner nhiều bước, tools/output; ghi p50/p95/max/timeout, RAM/VRAM, tham số và phần cứng. Không chỉ lấy mean; cold/warm model loading theo contract BTC còn phải xác nhận. Không đạt 30 giây/A30 hoặc chưa có máy đích thì ghi chưa đạt/chưa xác nhận; không bịa. Chỉ xác định bottleneck và đề xuất phase tối ưu riêng.

### P20.a — Một thay đổi tối ưu có đo đối chứng

**Deliverable:** Một thay đổi ở bottleneck P20 và báo cáo before/after cùng dev/config kiểm soát.

**Files:** Chỉ module bottleneck đã xác định và test regression tương ứng.

**Gate:** Đo lợi ích thật về latency/tài nguyên, kiểm chất lượng không bị đánh tráo; không bỏ history, required tools hoặc chi phí ASR để làm đẹp benchmark. Không gộp nhiều tối ưu không tách được tác dụng. Cần vòng tối ưu khác thì tạo phase con mới; không coi phase này là quyền thay toàn bộ architecture.

### P21 — ASR fine-tune tùy chọn

**Deliverable:** Checkpoint ASR mới và so sánh holdout, chỉ nếu P07/P20 chứng minh cần.

**Files:** `training/train_asr.py`, `tests/test_asr_training_data.py`, ignored configs/results/weights thực tế.

**Gate:** Chỉ train hợp lệ, không đụng holdout/public/private; nguồn/license/seed/checkpoint chốt. Không cài training stack/thuê GPU/huấn luyện dài khi chưa có quyết định tài nguyên phù hợp. Nếu baseline đủ hoặc không có bằng chứng lợi ích: ghi skipped-with-reason, không giả completed training.

### P22.a — Dữ liệu fine-tune planner tùy chọn

**Deliverable:** Bộ ví dụ SFT chỉ từ train hợp lệ, đúng ngữ cảnh từng bước; chưa huấn luyện.

**Files:** `training/prepare_planner_data.py`, `tests/test_planner_training_data.py`; dataset SFT thực tế ignored.

**Gate:** Target call kế tiếp chỉ thấy results của calls trước, không nhãn tương lai; train/dev tách biệt. Không gán nhãn test bằng LLM ngoài. Sample provenance, template và tokenizer chốt; có test phát hiện future-result leakage. Bỏ qua có lý do nếu baseline không cần SFT.

### P22.b — Huấn luyện planner tùy chọn

**Deliverable:** Planner checkpoint mới từ bộ SFT P22.a đã khóa, có so sánh dev.

**Files:** `training/train_planner.py`, tests config/training smoke phù hợp; weights/results ignored.

**Gate:** Không lẫn validation/public/private vào training, license/tổng tham số vẫn đúng, seeds/dependencies/resource budget chốt trước job dài. Báo lợi/hại thật so baseline, không chỉ training loss. Checkpoint mới yêu cầu revalidation P19/P20/P25; chưa có GPU/time phù hợp thì ghi dependency, không giả kết quả.

### P23 — Chốt hợp đồng Docker BTC

**Deliverable:** Spec container dựa trên hướng dẫn chính thức, không suy đoán.

**Files:** `docs/container-contract.md`.

**Gate:** Entry command, Python/CUDA assumptions, mount layout, root SDK, working dir, output path, network/time/model warmup, export image/checksum đã xác nhận hoặc ghi dependency còn thiếu. Rule có `/data` và `result/submission.jsonl`, nhưng chưa đủ biết `/data` là root chứa split hay chính split folder. Không tự symlink/copy environment để vá layout chưa rõ. Chưa Docker build.

### P24 — Docker image

**Deliverable:** Image chạy entrypoint P23, chứa code/deps/model được phép, không dataset/secrets.

**Files:** `Dockerfile`, `.dockerignore`, `scripts/container_entrypoint.py` hoặc entrypoint đã chốt; tests build-context/entrypoint.

**Gate:** Inspect build context thật không có dataset/SDK input của BTC/outputs/secrets; không `COPY . .` trước kiểm context. Weights không vào Git, có provenance và được cung cấp build theo quyền hợp lệ. Runtime nhận đúng SDK split từ tài nguyên BTC theo contract; không sửa SDK. Không tuyên bố offline khi chưa P25.

### P25 — Kiểm chứng container offline

**Deliverable:** Container chạy pipeline thật với network disabled, input mount đúng, output hợp lệ.

**Files:** `tests/integration/test_container.py` hoặc script opt-in; ignored logs/results.

**Gate:** Thực thi command thật, không gọi mạng, không tải model, dữ liệu input read-only khi contract cho phép, đủ ID, log/hash từ SDK, timing/resource thực. Máy không có Docker/GPU tương ứng thì ghi chưa kiểm chứng và dừng gate, không thay bằng unit mock pass.

### P26 — Public artifact

**Deliverable:** `submission.jsonl` public sinh tự động từ phiên bản solution chốt.

**Files:** Ignored `result/<run-id>/submission.jsonl`, report coverage/config/SDK hashes.

**Gate:** Đúng manifest của release thực (gói cũ 634 mẫu), không gán nhãn test/tune theo gold, không sửa tay file để che lỗi. Nếu timeout/crash thì áp dụng policy hợp lệ đã chốt; không báo đủ khi có mẫu mất/hash giả. Upload portal chỉ khi người dùng cho phép, quota theo nguồn đã đọc; không tự nộp bằng phiên đăng nhập chưa được cấp quyền.

### P27 — Đóng băng solution

**Deliverable:** Source/model/config/SDK compatibility manifest, image/archive/checksum và hướng dẫn tái lập.

**Files:** `docs/release.md`, source tag theo quy trình được duyệt; artifact thực tế ignored.

**Gate:** Tests, dev metrics với giới hạn rõ, container và parameter/time audits hiện tại; dependencies không còn trôi. Không publish dataset/weights/image lên GitHub chỉ vì source repo private. Hạn/cách nộp/Google Drive/checksum theo BTC, không tự thay settings Billing/visibility. Giữ bản đóng băng trước private.

### P28 — Private compatibility và artifact

**Deliverable:** Kết quả từ frozen solution trên gói private chính thức đã phát hành.

**Files:** Ignored run artifacts + report.

**Gate:** Xác minh root/catalog/runtime/version private mới, không fine-tune hoặc sửa policy theo nhãn private. Nếu có incompatibility cần làm theo luật và quyết định BTC, không âm thầm thay frozen model. Chưa có private release thì phase pending-external, không đánh dấu hoàn tất trước.

### P29 — Audit bàn giao cuối

**Deliverable:** Báo cáo evidence từng yêu cầu và prompt vận hành cho người tiếp quản.

**Files:** `docs/final-handoff.md`, cập nhật README/roadmap/tracker.

**Gate:** Map scope → file/commit/test/artifact; phân biệt implemented/tested/measured/submitted/verified. Không hứa hạng/điểm private, không gọi toàn dự án hoàn tất nếu còn required gate chưa đạt. Lưu cả limitation và dependency bên ngoài; không cần tái implement phần đã được audit.

---

## Handoff sau mỗi phase

Dùng [PHASE_TEMPLATE.md](../../handoff/PHASE_TEMPLATE.md). Phải có:

- Phase đã làm và phase **chưa** làm.
- Commit/branch, files changed, tests đã chạy và kết quả thực.
- DATA_ROOT đã quan sát, không đoán người dùng đã chuyển xong.
- Model/runtime/config provenance nếu liên quan.
- Artifact paths local ignored, không đính kèm raw dữ liệu hạn chế vào Git.
- Dependency/blocker còn lại; test pass không chứng minh score/latency/container nếu chưa chạy các bước đó.
- Nếu dừng giữa batch, prompt nêu checkpoints đã có evidence và phần batch còn lại; không lặp phase complete. Sau P20 prompt chỉ giao phase kế tiếp. Ngoài batch cụ thể được cấp quyền, prompt chỉ giao phase kế tiếp, không “làm hết các bước còn lại”.
