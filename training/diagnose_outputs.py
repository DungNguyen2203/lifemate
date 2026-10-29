"""Baseline v2 §8.6 step 2 (#92): diagnose a run from its own outputs only, no labels (works on public).

Rates of samples with no call, with an ask, and with each runtime event (rail veto, SDK validate
rejection, done:false, soft stop, ...), next to the same structural rates of the train gold, so a
shift on public (e.g. far more empty or ask turns than train's ~7% / ~14%) shows without any label.

    python training/diagnose_outputs.py runs/public_<job>/run/journal.jsonl [--data-root <root with train/>]
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ASK = "sys.ask_missing_info"


def _rates(call_lists: list[list]) -> dict:
    n = len(call_lists)
    return {"samples": n, "zero_call_rate": round(sum(not c for c in call_lists) / n, 4),
            "ask_rate": round(sum(any(x["name"] == ASK for x in c) for c in call_lists) / n, 4)}


def diagnose(entries: list[dict]) -> dict:
    calls = [((e.get("row") or e.get("partial") or {}).get("tool_calls") or []) for e in entries]
    events = Counter(k for e in entries for k in set(e["trace"]["events"]))
    return {**_rates(calls), "samples_with_event": dict(sorted(events.items())),
            "status": dict(Counter(e["status"] for e in entries)),
            "calls_per_sample": round(sum(map(len, calls)) / len(calls), 3)}


def train_base_rates(data_root: Path) -> dict:
    with (Path(data_root) / "train" / "train.jsonl").open(encoding="utf-8") as stream:
        return _rates([json.loads(line)["label"]["tool_calls"] for line in stream if line.strip()])


def main(argv=None) -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from lifemate.repro_check import read_journal

    parser = argparse.ArgumentParser(prog="python training/diagnose_outputs.py")
    parser.add_argument("journals", type=Path, nargs="+")
    parser.add_argument("--data-root", type=Path, help="adds train gold base rates (train split only)")
    args = parser.parse_args(argv)
    report = {str(p): diagnose(list(read_journal(p)[1].values())) for p in args.journals}
    if args.data_root:
        report["train_gold"] = train_base_rates(args.data_root)
    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
