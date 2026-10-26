# LifeMate Starter Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Starter nhẹ, chạy demo và tests, có adapter SDK thật, rồi push repo private cho hai người cộng tác.

**Architecture:** Core Python stdlib, chia data/catalog, agent contracts/loop, SDK adapter, JSONL và CLI. Các plugin ASR/planner thật chưa triển khai; demo giả lập độc lập với dataset BTC.

**Tech Stack:** Python 3.10+, unittest, argparse, setuptools, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-10-26-lifemate-starter-design.md`

## Global Constraints

- Python 3.10+, core chỉ thư viện chuẩn; setuptools chỉ phục vụ đóng gói.
- Bỏ label/audio_text khỏi đầu vào inference; không replay lịch sử.
- Không đọc/copy/parse file dưới `*_environment/`; chỉ SDK chính thức tự nạp khi cần.
- Một ToolEnv/mẫu/run; runtime đúng split; lấy mọi calls và hash từ SDK.
- Không đưa dataset, SDK BTC, trọng số, outputs hoặc secrets vào Git; remote private.
- Demo là fake transcriber/planner/runtime, không phải baseline hiểu tiếng nói hoặc scorer.

## Review Focus

1. Đường dẫn audio traversal/symlink không được đọc ngoài cây audio (Task 1).
2. Label/transcript train và history calls không được tái thực thi hoặc lọt vào inference (Tasks 1–2).
3. Python module cache không được âm thầm dùng SDK khác split (Task 3).
4. Tool validation/call failures không được xóa log hoặc coi done:false là thành công tự động (Task 2).
5. Output không ghi đè file cũ hoặc chạm dataset; ID coverage/hash/JSON không hợp lệ phải bị từ chối (Task 3).

---

### Task 1: Safe input và tool permissions

**Files:** `pyproject.toml`, `.gitignore`, `src/lifemate/{__init__,contracts,data,catalog}.py`, `tests/{__init__,helpers,test_data}.py`.

**Interfaces:** `Sample(id: str, audio: Path, context: dict, history: list[dict])`; `Dataset(root: Path, split: str).load_samples() -> list[Sample]`; `.load_catalog() -> dict`; `tools_for_sample(catalog: dict, context: dict) -> list[dict]`.

- [x] Viết tests fixtures tự tạo: train input strips label/audio_text, user/assistant history giữ thứ tự, duplicate ID, invalid split, traversal/forbidden audio, symlink escape, tool name chưa cài/sys/extensions.
- [x] Chạy `python -m unittest tests.test_data -v`; expected RED vì chưa có implementation.
- [x] Implement typed contracts, root/path/schema checks và permission resolver, không mở environments.
- [x] Chạy `python -m unittest discover -s tests -t . -v`; expected GREEN.
- [x] Commit `feat: add safe dataset and tool catalog adapters`.

### Task 2: Agent loop và plugin contracts

**Files:** `src/lifemate/agent.py`, cập nhật `contracts.py`; `tests/test_agent.py`.

**Interfaces:** `Transcriber.transcribe(audio: Path) -> str`; `Planner.next_call(request: Request, tools: list[dict], observations: list[Observation]) -> ToolCall | None`; Environment validate/call/get_tool_calls/get_state_hash; `run_sample(sample, catalog, transcriber, planner, env_factory, *, max_steps=8, budget_seconds=30.0, clock=time.monotonic) -> dict`.

- [x] Viết tests: history ASR, bỏ replay, read result→write, thiếu thông tin dừng, OOS rỗng, permissions, validation observation chưa execute, rejected call giữ trong SDK log, done:false được planner quan sát, loop/deadline.
- [x] Chạy `python -m unittest tests.test_agent -v`; expected RED.
- [x] Implement loop, observation và defensive copying; không fake hoàn thành khi lỗi/hết budget, không đọc full state.
- [x] Chạy full suite; expected GREEN.
- [x] Commit `feat: add pluggable agent loop with execution guards`.

### Task 3: Runtime adapter và JSONL an toàn

**Files:** `src/lifemate/{runtime,submission}.py`; `tests/{test_runtime,test_submission}.py`.

**Interfaces:** `ToolEnvFactory(dataset)(sample_id: str) -> Environment`; `write_submission(path: Path, rows: list[dict], *, forbidden_root: Path | None = None) -> None`; `validate_submission(path: Path, expected_ids: list[str]) -> list[dict]`.

- [x] Viết tests fake SDK source tự tạo (không SDK BTC): đúng root/split, cached split mismatch, một ID không tạo hai lần; JSONL cấu trúc/hash/coverage/duplicate keys/NaN/no-overwrite/forbidden root.
- [x] Chạy hai test modules; expected RED.
- [x] Implement lazy SDK import kiểm origin, tránh ghi pycache vào SDK; writer validates toàn bộ trước khi tạo file, tạo exclusive, cleanup file do chính nó tạo nếu ghi lỗi.
- [x] Chạy full suite; expected GREEN.
- [x] Commit `feat: integrate external SDK and strict submission IO`.

### Task 4: Demo, CLI và cộng tác

**Files:** `src/lifemate/{demo,cli,__main__}.py`, `tests/test_cli.py`, `README.md`, `CONTRIBUTING.md`, `docs/roadmap.md`, `.github/workflows/tests.yml`, `.github/pull_request_template.md`.

**Interfaces:** `python -m lifemate demo --output result/demo.jsonl`; `inspect --data-root ROOT --split train`; `validate --data-root ROOT --split public_test --submission PATH` (format/coverage, không official scoring/schema replay).

- [x] Viết subprocess tests: demo 3 dòng, chạy không dataset, output tồn tại báo lỗi; inspect count; validate missing ID báo lỗi; help.
- [x] Chạy tests.test_cli; expected RED.
- [x] Implement demo fake và CLI; docs tiếng Việt mô tả đúng giới hạn, cách cắm plugins, không public dataset; CI Windows/Linux Python 3.10/3.12.
- [x] Chạy full suite, demo, inspect local, smoke SDK train một mẫu; scan git filelist/history không có dữ liệu BTC/secrets.
- [x] Commit; review riêng toàn bộ code/plan/spec; không dùng subagent chưa được yêu cầu.
- [x] Đổi nhánh bootstrap thành main; tạo repo private `DungNguyen2203/lifemate-starter`, push; kiểm remote SHA, visibility và CI.

**Kết quả publication:** Repo private và remote SHA đã xác minh. GitHub Actions bị chặn trước khi chạy bất kỳ step nào do Billing/spending limit tài khoản; chưa có bằng chứng CI pass. Local Python 3.10/3.12 đều 42/42 tests pass. Cần chủ tài khoản giải quyết Billing rồi re-run workflow; không đổi repo public hoặc cài đặt trả phí để né vấn đề.

## Audit thực hiện

Cập nhật checklist sau khi có evidence, không đánh dấu work chưa làm. Theo dõi RED/GREEN, commit, rulings trong `docs/implementation-log.md`. User đã yêu cầu bắt đầu code và tiếp tục theo phạm vi starter; không dừng giữa các task để hỏi lại.
