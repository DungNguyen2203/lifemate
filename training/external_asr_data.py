"""A1 (#66): license-free external ASR corpora -> pairs.jsonl for ASR training only (never inference).

FLEURS vi (CC-BY 4.0): `--fleurs-dir` holds `{split}.tsv` and the extracted `{split}/*.wav` (16 kHz mono).
Provenance, licence and sha256 of every download: docs/architecture/data-ledger.md.
Common Voice vi: only via Mozilla Data Collective (account + terms); add a reader once it is obtained.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lifemate.asr import SAMPLE_RATE, read_wav  # noqa: E402

MAX_SECONDS = 30.0  # one Whisper window; longer clips would train on truncated audio


def fleurs_pairs(root: Path, split: str) -> tuple[list[dict], int]:
    """Rows keep FLEURS `raw_transcription` (cased, punctuated, like train `audio_text`)."""
    pairs, dropped = [], 0
    with (root / f"{split}.tsv").open(encoding="utf-8", newline="") as stream:
        for row in csv.reader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
            rel = f"{split}/{row[1]}"
            seconds = len(read_wav(root / rel)) / 2 / SAMPLE_RATE  # read_wav rejects non 16 kHz mono 16-bit
            if seconds > MAX_SECONDS or not row[2].strip():
                dropped += 1
                continue
            pairs.append({"audio": rel, "text": row[2].strip(), "seconds": round(seconds, 3),
                          "source": f"fleurs_vi/{split}"})
    return pairs, dropped


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/external_asr_data.py")
    parser.add_argument("--fleurs-dir", type=Path, required=True)
    parser.add_argument("--splits", default="train,dev,test", help="FLEURS splits to include (all are training data here)")
    args = parser.parse_args(argv)
    rows, dropped = [], 0
    for split in args.splits.split(","):
        pairs, n = fleurs_pairs(args.fleurs_dir, split)
        rows += pairs
        dropped += n
    with (args.fleurs_dir / "pairs.jsonl").open("x", encoding="utf-8") as stream:
        stream.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    print(json.dumps({"pairs": len(rows), "dropped": dropped,
                      "hours": round(sum(r["seconds"] for r in rows) / 3600, 2)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
