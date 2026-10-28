"""Cross-fitted ASR transcripts for planner SFT: split P02 train IDs into two profile-grouped halves,
or transcribe every user clip (final + history) of the given records with a given ASR checkpoint.

Each half's clips are transcribed by a model trained only on the other half, so the noise matches
what the planner sees at inference. Output: JSON {audio path: text}; the final clip's text is `format_nbest` when the ASR config sets `nbest`. Not used at inference time.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from lifemate.dev_split import make_dev_split, profile_group  # noqa: E402


def halves(records, split: dict, seed: int) -> dict:
    """Two disjoint profile-grouped halves of the P02 train side; P02 dev stays excluded from both."""
    train = set(split["train"])
    groups = {r["id"]: profile_group(r["context"]) for r in records if r["id"] in train}
    half = make_dev_split(sorted(groups), groups, seed, dev_fraction=0.5)
    return {"a": half["train"], "b": half["dev"]}


def crossfit_split(halves_: dict, split: dict, keep: str) -> dict:
    """Train on half `keep`; every clip of the other half and of P02 dev is excluded by train_asr."""
    other = "b" if keep == "a" else "a"
    return {"train": halves_[keep], "dev": sorted(set(halves_[other]) | set(split["dev"]))}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/transcribe_clips.py")
    commands = parser.add_subparsers(dest="cmd", required=True)
    s = commands.add_parser("split")
    s.add_argument("--data-root", type=Path, required=True)
    s.add_argument("--split-file", type=Path, required=True)
    s.add_argument("--keep", choices=("a", "b"), required=True)
    s.add_argument("--seed", type=int, default=20261028)
    s.add_argument("--out", type=Path, required=True)
    t = commands.add_parser("transcribe")
    t.add_argument("--data-root", type=Path, required=True)
    t.add_argument("--ids", type=Path, required=True, help="JSON list of record IDs")
    t.add_argument("--asr-config", type=Path, required=True)
    t.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    folder = args.data_root / "train"
    with (folder / "train.jsonl").open(encoding="utf-8") as stream:
        records = [json.loads(line) for line in stream if line.strip()]
    if args.cmd == "split":
        split = json.loads(args.split_file.read_text(encoding="utf-8"))
        h = halves(records, split, args.seed)
        result = crossfit_split(h, split, args.keep)
        held_out = h["b" if args.keep == "a" else "a"]
        args.out.write_text(json.dumps({**result, "held_out": held_out}), encoding="utf-8")
        print(json.dumps({"train": len(result["train"]), "held_out": len(held_out)}))
        return 0
    from lifemate.asr import OfflineTranscriber

    ids = set(json.loads(args.ids.read_text(encoding="utf-8")))
    asr = OfflineTranscriber.from_config(args.asr_config)
    out = {}
    for item in records:  # the inference path: history clips with history beams, final clip (N-best) last
        if item["id"] in ids:
            history = [turn["audio"] for turn in item["history"] if turn["role"] == "user"]
            earlier, final = asr.transcribe_sample(folder / item["audio"], [folder / h for h in history], [], None)
            out.update(zip(history, earlier))
            out[item["audio"]] = final
    args.out.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"records": len(ids), "clips": len(out)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
