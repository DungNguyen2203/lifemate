"""End-to-end latency/resource report from run journals. Measures; does not optimize."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from .inference import OFFICIAL_BUDGET_SECONDS
from .repro_check import read_journal

QUEUED_CALL_MAX_SECONDS = 1.0


def percentile(values: list[float], q: float) -> float:
    """Nearest-rank percentile (q in [0, 100])."""
    if not values:
        raise ValueError("no values")
    ordered = sorted(values)
    return ordered[max(0, math.ceil(q / 100 * len(ordered)) - 1)]


def summarize(entries: list[dict]) -> dict:
    total = [e["seconds"] for e in entries]
    asr = [e["trace"]["asr_seconds"] for e in entries]
    steps = [s for e in entries for s in e["trace"]["llm_step_seconds"]]
    # ponytail: queued calls (P13 turn queue) return without generating; separated by a 1s
    # threshold because the worker does not report per-call generation counts.
    generations = [s for s in steps if s >= QUEUED_CALL_MAX_SECONDS]

    def stats(values):
        return {"n": len(values), "p50": percentile(values, 50), "p95": percentile(values, 95),
                "max": max(values)} if values else {"n": 0}

    return {"samples": len(entries), "per_sample_s": stats(total), "asr_per_sample_s": stats(asr),
            "planner_call_s": stats(steps), "llm_generation_s": stats(generations),
            "queued_calls": len(steps) - len(generations), "llm_steps_per_sample": stats([len(e["trace"]["llm_step_seconds"]) for e in entries]),
            "status": {k: sum(e["status"] == k for e in entries) for k in ("ok", "timeout", "error")},
            "over_official_30s": sum(t > OFFICIAL_BUDGET_SECONDS for t in total)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m lifemate.benchmark")
    parser.add_argument("journals", type=Path, nargs="+")
    parser.add_argument("--hardware", required=True, help="free text, e.g. 'i5-12500H CPU fp32, RTX3050 4GB'")
    parser.add_argument("--resources", type=Path, help="JSON with peak RAM/VRAM measured during the runs")
    parser.add_argument("--manifest", type=Path, default=Path("configs/resource-manifest.example.json"))
    args = parser.parse_args(argv)
    entries = [e for path in args.journals for e in read_journal(path)[1].values()]
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    report = {"hardware": args.hardware, "journals": [str(p) for p in args.journals],
              "total_parameters": manifest["total_parameters"], **summarize(entries),
              "resources": json.loads(args.resources.read_text(encoding="utf-8")) if args.resources else None,
              "official_target": "30s/sample on BTC A30: NOT measured; local numbers are not a compliance claim"}
    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
