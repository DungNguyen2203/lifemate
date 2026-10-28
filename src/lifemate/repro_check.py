"""Compare two independent run journals sample by sample (calls, hash, status)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def read_journal(path: Path) -> tuple[str, dict[str, dict]]:
    lines = [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    finished = {x["id"]: x for x in lines[1:] if x.get("event") in ("ok", "timeout", "error")}
    return lines[0]["fingerprint"], finished


def _outcome(entry: dict) -> dict:
    data = entry.get("row") or entry.get("partial") or {}
    return {"status": entry["status"], "tool_calls": data.get("tool_calls"), "state_hash": data.get("state_hash")}


def compare(journal_a: Path, journal_b: Path) -> dict:
    fp_a, a = read_journal(journal_a)
    fp_b, b = read_journal(journal_b)
    if Path(journal_a).resolve() == Path(journal_b).resolve():
        raise ValueError("need two independent runs")
    diffs = []
    for sid in sorted(set(a) | set(b)):
        if sid not in a or sid not in b:
            diffs.append({"id": sid, "field": "coverage"})
            continue
        oa, ob = _outcome(a[sid]), _outcome(b[sid])
        diffs += [{"id": sid, "field": k, "a": oa[k], "b": ob[k]} for k in oa if oa[k] != ob[k]]
    return {"same_fingerprint": fp_a == fp_b, "samples": len(set(a) | set(b)),
            "identical_samples": len(set(a) & set(b)) - len({d["id"] for d in diffs if d["field"] != "coverage"}),
            "reproduced": fp_a == fp_b and not diffs, "differences": diffs}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m lifemate.repro_check")
    parser.add_argument("journal_a", type=Path)
    parser.add_argument("journal_b", type=Path)
    args = parser.parse_args(argv)
    report = compare(args.journal_a, args.journal_b)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0 if report["reproduced"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
