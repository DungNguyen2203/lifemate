"""Paired comparison of two e2e runs on the same IDs (Baseline v2 E2, issue #57).

Reads two `eval.json` files (`per_sample[].score`), pairs them by ID and bootstraps the mean
difference B - A with a fixed seed: mean delta, 90% CI, P(delta > 0), wins/losses/ties.
Gate (2910_baseline-v2 §8.0.6): delta >= +2 points and P(delta > 0) >= 0.8.
Optional --ids selects a predeclared JSON array of IDs after validating both full runs.
This tool does not establish run completion, compatible configs or clean evaluation lineage.
"""
from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path


def load_scores(path: Path) -> dict[str, float]:
    rows = json.loads(Path(path).read_text(encoding="utf-8"))["per_sample"]
    if any(r["score"] is None for r in rows):
        raise ValueError(f"{path}: unscored samples (reference hash unknown)")
    ids = _validate_ids([r["id"] for r in rows])
    scores = dict(zip(ids, (r["score"] for r in rows)))
    _validate_scores(scores)
    return scores


def _validate_ids(ids: list) -> list[str]:
    if not isinstance(ids, list) or not ids:
        raise ValueError("IDs must be a nonempty JSON array")
    if any(not isinstance(i, str) or not i.strip() for i in ids):
        raise ValueError("IDs must be nonempty strings")
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate IDs")
    return ids


def _validate_scores(scores: dict) -> None:
    _validate_ids(list(scores))
    if any(isinstance(s, bool) or not isinstance(s, (int, float))
           or not math.isfinite(s) or not 0 <= s <= 1 for s in scores.values()):
        raise ValueError("scores must be finite numbers in [0, 1]")


def _validate_pair(a: dict, b: dict) -> None:
    _validate_scores(a)
    _validate_scores(b)
    if set(a) != set(b):
        raise ValueError(f"runs cover different IDs ({len(set(a) ^ set(b))} differ)")


def compare(a: dict, b: dict, *, samples: int = 10_000, seed: int = 20261029) -> dict:
    _validate_pair(a, b)
    if isinstance(samples, bool) or not isinstance(samples, int) or samples <= 0:
        raise ValueError("bootstrap samples must be a positive integer")
    ids = sorted(a)
    deltas = [b[i] - a[i] for i in ids]
    rng = random.Random(seed)
    n = len(deltas)
    means = sorted(sum(deltas[rng.randrange(n)] for _ in range(n)) / n for _ in range(samples))
    pct = lambda q: round(100 * means[min(samples - 1, int(q * samples))], 2)
    return {"samples": n, "a_x100": round(100 * sum(a.values()) / n, 2), "b_x100": round(100 * sum(b.values()) / n, 2),
            "delta_x100": round(100 * sum(deltas) / n, 2), "ci90_x100": [pct(0.05), pct(0.95)],
            "p_delta_gt_0": round(sum(m > 0 for m in means) / samples, 4),
            "wins": sum(d > 0 for d in deltas), "losses": sum(d < 0 for d in deltas),
            "ties": sum(d == 0 for d in deltas)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/compare_runs.py")
    parser.add_argument("--a", type=Path, required=True, help="baseline eval.json")
    parser.add_argument("--b", type=Path, required=True, help="candidate eval.json")
    parser.add_argument("--ids", type=Path, help="predeclared subset: JSON array of unique IDs")
    parser.add_argument("--samples", type=int, default=10_000)
    parser.add_argument("--seed", type=int, default=20261029)
    args = parser.parse_args(argv)
    a, b = load_scores(args.a), load_scores(args.b)
    _validate_pair(a, b)
    if args.ids:
        ids = _validate_ids(json.loads(args.ids.read_text(encoding="utf-8")))
        missing = set(ids) - set(a)
        if missing:
            raise ValueError(f"requested subset has {len(missing)} missing IDs")
        a, b = {i: a[i] for i in ids}, {i: b[i] for i in ids}
    print(json.dumps(compare(a, b, samples=args.samples, seed=args.seed)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
