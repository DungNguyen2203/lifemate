"""R5 (#82): how many gold numbers and times L1 (`lifemate.vi_itn`) derives from what the user said.

Reads train gold only to measure the parser; nothing here runs at inference. A gold value counts as
derivable when the parser finds it in the final utterance or an earlier user turn. Values that also
appear in a tool result of the record (bills, durations) are counted apart as `from_results`; the
rest still include arithmetic and references ("đúng giờ đó"), so 100% is not reachable.

    python training/check_itn.py --data-root <root> [--split-file split.json --key train] [--misses 20]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lifemate.vi_itn import find_vi_numbers, find_vi_times  # noqa: E402


def gold_values(record: dict, specs: dict) -> list[tuple[str, object]]:
    """(kind, value) for numeric and date/time arguments of the gold calls."""
    out = []
    for call in record["label"]["tool_calls"]:
        props = specs.get(call["name"], {})
        for name, value in call["arguments"].items():
            spec = props.get(name, {})
            if spec.get("type") in ("integer", "number") and isinstance(value, (int, float)):
                out.append(("number", value))
            elif spec.get("format") in ("date-time", "date", "time") and isinstance(value, str):
                out.append((spec["format"], value))
    return out


def _in_results(value, record: dict) -> bool:
    results = record["label"]["tool_results"] + [r for t in record["history"] for r in t.get("tool_results") or []]
    text = json.dumps(results, ensure_ascii=False)
    if isinstance(value, str):
        return value in text
    return json.dumps(value) in re.findall(r"-?\d+(?:\.\d+)?", text)


def derivable(kind: str, value, texts: list[str], now: datetime) -> bool:
    if kind == "number":
        found = [n for t in texts for n in find_vi_numbers(t)]
        return value in found or value in [n * 1000 for n in found if n < 1000]  # money: "hai trăm" = 200,000
    times = [t for text in texts for t in find_vi_times(text, now) if t is not None]
    if kind == "date-time":
        return any(t.isoformat(timespec="seconds") == value for t in times)
    if kind == "date":
        return any(t.date().isoformat() == value for t in times)
    return any(t.strftime("%H:%M") == value for t in times)


def check(records, specs) -> tuple[dict, list]:
    hits, totals, misses = Counter(), Counter(), []
    for record in records:
        texts = [record["audio_text"]] + [t["audio_text"] for t in record["history"] if t["role"] == "user"]
        now = datetime.fromisoformat(record["context"]["current_time"])
        for kind, value in gold_values(record, specs):
            key = f"{kind}/from_results" if _in_results(value, record) else kind
            totals[key] += 1
            if derivable(kind, value, texts, now):
                hits[key] += 1
            else:
                misses.append({"id": record["id"], "kind": key, "gold": value, "text": record["audio_text"]})
    report = {k: {"derivable": hits[k], "of": totals[k], "rate": round(hits[k] / totals[k], 4)} for k in totals}
    return report, misses


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/check_itn.py")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--split-file", type=Path)
    parser.add_argument("--key", default="train")
    parser.add_argument("--misses", type=int, default=0, help="print this many misses")
    args = parser.parse_args(argv)
    folder = args.data_root / "train"
    catalog = json.loads((folder / "train_tools_catalog.json").read_text(encoding="utf-8"))
    specs = {t["name"]: t["parameters"].get("properties", {}) for a in catalog["apps"] for t in a["tools"]}
    with (folder / "train.jsonl").open(encoding="utf-8") as stream:
        records = [json.loads(line) for line in stream if line.strip()]
    if args.split_file:
        ids = set(json.loads(args.split_file.read_text(encoding="utf-8"))[args.key])
        records = [r for r in records if r["id"] in ids]
    report, misses = check(records, specs)
    print(json.dumps(report, indent=1))
    for miss in misses[:args.misses]:
        print(json.dumps(miss, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
