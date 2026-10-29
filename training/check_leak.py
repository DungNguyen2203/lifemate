"""Final-image checklist §8.7 (#92): training data must not contain public/private test material.

Checks every training record file (train.jsonl, synthetic, re-skinned, counterfactual) and ASR pair file
against one test split: no test sample ID, no long test history sentence (assistant text or user
`audio_text`, >= MIN_CHARS) that the official train split does not already contain (BTC reuses template
replies across splits), and no audio file whose sha256 equals a test clip. Reads the test manifest
and audio only to hash them; never labels (test has none) and never `*_environment/`.

    python training/check_leak.py --data-root <root> --split public_test \
        --records <root>/train/train.jsonl runs/synth_x/records.jsonl --pairs data/external/fleurs_vi/pairs.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

MIN_CHARS = 30  # shorter strings ("Dạ vâng ạ") repeat naturally and are not evidence of a leak


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _jsonl(path: Path) -> list[dict]:
    with Path(path).open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def _texts(record: dict) -> set[str]:
    texts = {record.get("audio_text") or ""}
    texts |= {t.get("audio_text") or t.get("text") or "" for t in record.get("history") or []}
    return {t.strip() for t in texts if len(t.strip()) >= MIN_CHARS}


def _audio(record: dict) -> list[str]:
    return [record["audio"]] + [t["audio"] for t in record.get("history") or [] if t.get("audio")]


def leaks(data_root: Path, split: str, records: list[Path], pairs=()) -> list[dict]:
    folder = Path(data_root) / split
    test = _jsonl(folder / f"{split}.jsonl")
    ids = {r["id"] for r in test}
    official = Path(data_root) / "train" / "train.jsonl"
    shared = set().union(*(_texts(r) for r in _jsonl(official))) if official.is_file() else set()
    texts = set().union(*(_texts(r) for r in test)) - shared
    audio = {_sha(folder / a) for r in test for a in _audio(r) if (folder / a).is_file()}
    found = []
    for path in records:
        base = Path(path).parent
        for record in _jsonl(path):
            if record.get("id") in ids or str(record.get("id", "")).split("#")[0] in ids:
                found.append({"kind": "id", "file": str(path), "id": record["id"]})
            for text in _texts(record) & texts:
                found.append({"kind": "text", "file": str(path), "id": record.get("id"), "text": text[:80]})
            for rel in _audio(record) if record.get("audio") else []:
                clip = base / rel
                if clip.is_file() and _sha(clip) in audio:
                    found.append({"kind": "audio", "file": str(path), "id": record.get("id"), "audio": rel})
    for path in pairs:
        for row in _jsonl(path):
            clip = Path(path).parent / row["audio"]
            if clip.is_file() and _sha(clip) in audio:
                found.append({"kind": "audio", "file": str(path), "audio": row["audio"]})
    return found


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/check_leak.py")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--split", default="public_test", choices=("public_test", "private_test"))
    parser.add_argument("--records", type=Path, nargs="+", required=True)
    parser.add_argument("--pairs", type=Path, nargs="*", default=[])
    args = parser.parse_args(argv)
    found = leaks(args.data_root, args.split, args.records, args.pairs)
    print(json.dumps({"split": args.split, "records": [str(p) for p in args.records], "leaks": len(found),
                      "examples": found[:20]}, ensure_ascii=False, indent=1))
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
