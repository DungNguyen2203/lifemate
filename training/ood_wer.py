"""#120: ASR WER on out-of-distribution audio (FLEURS vi test: other speakers, read Wikipedia text).

dev291 shares speakers and vocabulary with train; public does not (new apps, entities). ASR 7121 beat 6462
on dev291 WER but not on public; 7244 beat both on both. This measures what dev291 cannot: robustness
outside the training distribution. FLEURS must not be in the ASR's training data (7268/7269 used it).

    python training/ood_wer.py --config <asr-config.json> --pairs data/external/fleurs_vi/pairs.jsonl \
        --source fleurs_vi/test --out <dir>
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lifemate.evaluate_asr import corpus_wer, edit_distance, normalize  # noqa: E402


def ood_wer(transcriber, pairs: Path, source: str, limit: int | None) -> tuple[dict, list[dict]]:
    with Path(pairs).open(encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream if line.strip()]
    rows = [r for r in rows if r["source"] == source][:limit]
    per_clip = []
    for row in rows:
        hyp = transcriber.transcribe(Path(pairs).parent / row["audio"])
        per_clip.append({"audio": row["audio"], "ref": row["text"], "hyp": hyp,
                         "errors": edit_distance(normalize(row["text"]), normalize(hyp))})
    report = {"source": source, "clips": len(rows), **corpus_wer((c["ref"], c["hyp"]) for c in per_clip)}
    return report, per_clip


def main(argv=None) -> int:
    from lifemate.asr import transcriber_from_config

    parser = argparse.ArgumentParser(prog="python training/ood_wer.py")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--pairs", type=Path, required=True)
    parser.add_argument("--source", default="fleurs_vi/test")
    parser.add_argument("--limit", type=int, default=400)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    transcriber = transcriber_from_config(args.config)
    transcriber.load()
    report, per_clip = ood_wer(transcriber, args.pairs, args.source, args.limit)
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "per_clip.json").write_text(json.dumps(per_clip, ensure_ascii=False, indent=1), encoding="utf-8")
    (args.out / "summary.json").write_text(json.dumps({**report, "config": str(args.config)}, indent=1), encoding="utf-8")
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
