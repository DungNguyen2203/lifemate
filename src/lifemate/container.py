"""Container entrypoint (P23 assumption, AUTHORIZATION §11 — not a BTC contract).

Assumes the organizer mounts a data root at /data holding `<split>/<split>.jsonl`, the split's
`zaic_tools` SDK and its environment (the SDK itself requires root/split). Writes
`$LIFEMATE_RESULT_DIR/submission.jsonl` (default /app/result). Override with LIFEMATE_DATA_ROOT /
LIFEMATE_SPLIT / LIFEMATE_RESULT_DIR when the real guide says otherwise.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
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


def main() -> int:
    from .cli import main as cli_main

    root, split = resolve_layout(Path(os.environ.get("LIFEMATE_DATA_ROOT", "/data")), os.environ)
    result = Path(os.environ.get("LIFEMATE_RESULT_DIR", "/app/result"))
    run_dir = result / "run"
    print(json.dumps({"data_root": str(root), "split": split, "result": str(result)}), flush=True)
    code = cli_main(infer_args(root, split, run_dir, os.environ))
    predictions = run_dir / "predictions.jsonl"
    if predictions.is_file():
        shutil.copyfile(predictions, result / "submission.jsonl")
    return code


if __name__ == "__main__":
    sys.exit(main())
