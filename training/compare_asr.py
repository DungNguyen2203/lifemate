"""#120: select ASR by its own low-variance metrics, not by e2e on 291 samples.

e2e dev291 said ASR large < medium (-2.74, CI [-5.6, 0.05]); public said the opposite (50.93 vs 49.11), while
WER and entity-error (thousands of tokens) favoured large all along. This compares two ASR evals
(`evaluate_asr --entity` output dirs, `per_sample.json`) paired by clip: entity-error rate and WER with
paired-bootstrap probabilities, and ranks several runs by entity-error, then WER.

    python training/compare_asr.py --a <eval dir> --b <eval dir>
    python training/compare_asr.py --rank <eval dir> <eval dir> ...
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path


def _rows(folder: Path) -> dict[str, dict]:
    return {r["id"]: r for r in json.loads((Path(folder) / "per_sample.json").read_text(encoding="utf-8"))}


def _rates(rows: dict) -> tuple[float, float]:
    words = sum(r["ref_words"] for r in rows.values())
    return (round(sum(bool(r["entity_error"]) for r in rows.values()) / len(rows), 4),
            round(sum(r["errors"] for r in rows.values()) / words, 4))


def compare_asr(a: Path, b: Path, *, samples: int = 10_000, seed: int = 20261029) -> dict:
    x, y = _rows(a), _rows(b)
    if set(x) != set(y):
        raise ValueError(f"evals cover different clips ({len(set(x) ^ set(y))} differ)")
    ids = sorted(x)
    rng = random.Random(seed)
    fewer_entity = lower_wer = 0
    for _ in range(samples):
        pick = [ids[rng.randrange(len(ids))] for _ in ids]
        entity = sum(bool(y[i]["entity_error"]) - bool(x[i]["entity_error"]) for i in pick)
        words = sum(x[i]["ref_words"] for i in pick)
        wer = sum(y[i]["errors"] - x[i]["errors"] for i in pick) / words
        fewer_entity += entity < 0
        lower_wer += wer < 0
    (ea, wa), (eb, wb) = _rates(x), _rates(y)
    return {"clips": len(ids), "entity_error_rate": {"a": ea, "b": eb}, "wer": {"a": wa, "b": wb},
            "p_b_fewer_entity_errors": round(fewer_entity / samples, 4), "p_b_lower_wer": round(lower_wer / samples, 4),
            "entity_relative_change": round((eb - ea) / ea, 4) if ea else None}


def rank(folders: list[Path]) -> list[dict]:
    rows = [{"run": str(f), **dict(zip(("entity_error_rate", "wer"), _rates(_rows(f))))} for f in folders]
    return sorted(rows, key=lambda r: (r["entity_error_rate"], r["wer"]))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/compare_asr.py")
    parser.add_argument("--a", type=Path)
    parser.add_argument("--b", type=Path)
    parser.add_argument("--rank", type=Path, nargs="+")
    args = parser.parse_args(argv)
    result = rank(args.rank) if args.rank else compare_asr(args.a, args.b)
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
