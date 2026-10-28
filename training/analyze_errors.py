"""Bucket end-to-end errors of a finished run against train gold (dev IDs only; never inside inference).

Prints counts only; per-sample details go to --out (ignored outputs/), never into tracked docs.
"""
from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

TIME_KEYS = ("date", "time", "start", "end", "due", "since", "until", "schedule")


def _is_time(key: str) -> bool:
    return any(k in key for k in TIME_KEYS)


def classify(gold: list[dict], pred: list[dict]) -> list[str]:
    """Error tags for one sample; [] means the call lists are identical."""
    if gold == pred:
        return []
    tags = []
    gold_names, pred_names = [c["name"] for c in gold], [c["name"] for c in pred]
    if not gold and pred:
        tags.append("acted_when_gold_empty")
    if gold and not pred:
        tags.append("no_call_when_gold_acts")
    if ("sys.ask_missing_info" in gold_names) != ("sys.ask_missing_info" in pred_names):
        tags.append("ask_missing_mismatch")
    if sorted(gold_names) != sorted(pred_names):
        tags.append("tool_set_differs")
    elif gold_names != pred_names:
        tags.append("order_differs")
    pairs = [(g, p) for g in gold for p in pred if g["name"] == p["name"]]
    for g, p in pairs:
        ga, pa = g["arguments"], p["arguments"]
        if set(pa) - set(ga):
            tags.append("extra_args")
        if set(ga) - set(pa):
            tags.append("missing_args")
        for key in set(ga) & set(pa):
            if ga[key] != pa[key]:
                tags.append("time_value" if _is_time(key) else "value")
    return sorted(set(tags)) or ["other"]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/analyze_errors.py")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    rows = {json.loads(x)["id"]: json.loads(x) for x in args.predictions.read_text(encoding="utf-8").splitlines() if x.strip()}
    gold = {}
    with (args.data_root / "train" / "train.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            item = json.loads(line)
            if item["id"] in rows:
                gold[item["id"]] = item["label"]["tool_calls"]
    per = {sid: classify(gold[sid], rows[sid]["tool_calls"]) for sid in rows}
    counts = collections.Counter(tag for tags in per.values() for tag in tags)
    summary = {"samples": len(per), "exact_calls": sum(not t for t in per.values()), "tags": dict(counts.most_common())}
    args.out.write_text(json.dumps({"summary": summary, "per_sample": per}, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
