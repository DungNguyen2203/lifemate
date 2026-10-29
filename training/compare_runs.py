"""Paired comparison of two e2e runs on the same IDs (Baseline v2 E2, issue #57).

Reads two `eval.json` files (`per_sample[].score`), pairs them by ID and bootstraps the mean
difference B - A with a fixed seed: mean delta, 90% CI, P(delta > 0), wins/losses/ties.
Gate (2910_baseline-v2 §8.0.6): delta >= +2 points and P(delta > 0) >= 0.8.
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path


def load_scores(path: Path) -> dict[str, float]:
    rows = json.loads(Path(path).read_text(encoding="utf-8"))["per_sample"]
    if any(r["score"] is None for r in rows):
        raise ValueError(f"{path}: unscored samples (reference hash unknown)")
    return {r["id"]: r["score"] for r in rows}


def compare(a: dict, b: dict, *, samples: int = 10_000, seed: int = 20261029) -> dict:
    if set(a) != set(b):
        raise ValueError(f"runs cover different IDs ({len(set(a) ^ set(b))} differ)")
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
    parser.add_argument("--samples", type=int, default=10_000)
    parser.add_argument("--seed", type=int, default=20261029)
    args = parser.parse_args(argv)
    print(json.dumps(compare(load_scores(args.a), load_scores(args.b), samples=args.samples, seed=args.seed)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
