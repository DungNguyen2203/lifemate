"""Container entrypoint, started by /code/predict.sh (organizer's Docker guide, 15/11/2026).

The organizer mounts the folder holding the split at /data (`/data/private_test/` with `private_test.jsonl`,
`private_test_tools_catalog.json`, `audio/`, `zaic_tools/`, `private_test_environment/`; the SDK itself requires
root/split) and collects `/result/submission.jsonl`: rows `{id, tool_calls, state_hash, time}`, `time` in
milliseconds per sample. Override with LIFEMATE_DATA_ROOT / LIFEMATE_SPLIT / LIFEMATE_RESULT_DIR.
The notebook /code/predict_notebook.ipynb calls `load_worker()` and `main(worker=..., prefix="jupyter_")`.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import time
from functools import partial
from pathlib import Path

from .data import SPLITS

CONFIGS = Path(__file__).resolve().parents[2] / "configs" / "container"


def resolve_layout(data_root: Path, env) -> tuple[Path, str]:
    if env.get("LIFEMATE_SPLIT"):
        return data_root, env["LIFEMATE_SPLIT"]
    found = [s for s in SPLITS if (data_root / s / f"{s}.jsonl").is_file()]
    if not found:
        raise ValueError(f"no split found under {data_root} (expected <split>/<split>.jsonl)")
    if len(found) > 1:
        raise ValueError(f"several splits {found}; set LIFEMATE_SPLIT")
    return data_root, found[0]


def infer_args(data_root: Path, split: str, run_dir: Path, env=None) -> list[str]:
    env = env or {}
    local = []  # local-smoke deviations only (small GPU); the graded run uses the bundled bf16 config
    if env.get("LIFEMATE_LLM_DTYPE"):
        local += ["--llm-dtype", env["LIFEMATE_LLM_DTYPE"]]
    if env.get("LIFEMATE_LLM_MAX_MEMORY"):
        local += ["--llm-max-memory", env["LIFEMATE_LLM_MAX_MEMORY"]]
    if env.get("LIFEMATE_IDS"):
        local += ["--ids", env["LIFEMATE_IDS"]]
    if env.get("LIFEMATE_BUDGET_SECONDS"):
        local += ["--budget-seconds", env["LIFEMATE_BUDGET_SECONDS"]]
    return ["infer", "--data-root", str(data_root), "--split", split,
            "--asr-config", str(CONFIGS / "asr.json"), "--llm-config", str(CONFIGS / "llm.json"),
            "--out", str(run_dir), "--budget-seconds", "30", "--partial-rows",
            *(["--resume"] if (run_dir / "journal.jsonl").is_file() else []), *local]  # resume: restarted


def load_worker(env=None):
    """Start the model worker and load ASR + LLM (outside any sample's clock); prints the load time."""
    from .models import build_models
    from .worker import ModelWorker

    env = os.environ if env is None else env
    max_memory = json.loads(env["LIFEMATE_LLM_MAX_MEMORY"]) if env.get("LIFEMATE_LLM_MAX_MEMORY") else None
    worker = ModelWorker(partial(build_models, str(CONFIGS / "asr.json"), str(CONFIGS / "llm.json"),
                                 env.get("LIFEMATE_LLM_DTYPE") or None, max_memory))
    start = time.perf_counter()
    worker.warm()
    print(json.dumps({"model_load_seconds": round(time.perf_counter() - start, 3)}), flush=True)
    return worker


def timed_rows(run_dir: Path) -> list[dict]:
    """The run's predictions plus `time` (ms, whole sample: ASR + planner + tools) from its journal."""
    seconds = {}
    for line in (run_dir / "journal.jsonl").read_text(encoding="utf-8").splitlines():
        entry = json.loads(line)
        if "seconds" in entry:
            seconds[entry["id"]] = entry["seconds"]
    rows = [json.loads(line) for line in (run_dir / "predictions.jsonl").read_text(encoding="utf-8").splitlines()]
    return [{**row, "time": int(round(seconds.get(row["id"], 30.0) * 1000))} for row in rows]


def sample_problems(run_dir: Path) -> list[dict]:
    """Non-ok samples of the run with their error text (truncated), from the journal."""
    journal = run_dir / "journal.jsonl"
    if not journal.is_file():
        return []
    problems = []
    for line in journal.read_text(encoding="utf-8").splitlines():
        entry = json.loads(line)
        if entry.get("status") not in (None, "ok"):
            problems.append({"id": entry.get("id"), "status": entry["status"],
                             "error": str(entry.get("error", ""))[:500]})
    return problems


def main(worker=None, prefix: str = "") -> int:
    from .cli import main as cli_main

    root, split = resolve_layout(Path(os.environ.get("LIFEMATE_DATA_ROOT", "/data")), os.environ)
    result = Path(os.environ.get("LIFEMATE_RESULT_DIR", "/result"))
    run_dir = result / f"{prefix}run"
    if (run_dir / "predictions.jsonl").is_file():
        shutil.rmtree(run_dir)  # a finished earlier run in this result dir: start fresh instead of "already final"
    run_dir.mkdir(parents=True, exist_ok=True)
    print(json.dumps({"data_root": str(root), "split": split, "result": str(result)}), flush=True)
    owned = worker is None
    worker = worker or load_worker()
    start = time.perf_counter()
    try:
        code = cli_main(infer_args(root, split, run_dir, os.environ), worker=worker)
    finally:
        if owned:
            worker.close()
    for problem in sample_problems(run_dir):  # the organizer only shows stdout: make failures visible there
        print(json.dumps(problem, ensure_ascii=False), flush=True)
    if (run_dir / "predictions.jsonl").is_file():
        rows = timed_rows(run_dir)
        with open(result / f"{prefix}submission.jsonl", "w", encoding="utf-8") as out:
            for row in rows:
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
        times = [row["time"] for row in rows]
        print(json.dumps({"predict_seconds": round(time.perf_counter() - start, 3), "samples": len(rows),
                          "mean_ms": int(sum(times) / max(len(times), 1)), "max_ms": max(times, default=0)}), flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
