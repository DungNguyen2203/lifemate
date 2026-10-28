"""Train-holdout ASR evaluation. Gold is read train-only here, never by the agent path."""
from __future__ import annotations

import argparse
import json
import statistics
import time
import unicodedata
from pathlib import Path

from .data import Dataset


def normalize(text: str) -> list[str]:
    """NFC, lowercase, every Unicode punctuation char -> space. Numbers are NOT verbalized."""
    text = unicodedata.normalize("NFC", text).lower()
    return "".join(" " if unicodedata.category(c).startswith("P") else c for c in text).split()


def edit_distance(ref: list[str], hyp: list[str]) -> int:
    row = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        prev, row[0] = row[0], i
        for j, h in enumerate(hyp, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (r != h))
    return row[-1]


def corpus_wer(pairs) -> dict:
    errors = words = 0
    for ref, hyp in pairs:
        ref_words = normalize(ref)
        errors += edit_distance(ref_words, normalize(hyp))
        words += len(ref_words)
    if not words:
        raise ValueError("reference corpus is empty")
    return {"errors": errors, "reference_words": words, "wer": round(errors / words, 4)}


def load_train_gold(root: Path, ids) -> dict[str, str]:
    """Final-turn `audio_text` for the given train IDs only (history turns carry no gold)."""
    wanted = set(ids)
    path = Dataset(root, "train")._input_file("train.jsonl")
    gold = {}
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                item = json.loads(line)
                if item["id"] in wanted:
                    gold[item["id"]] = item["audio_text"]
    if wanted - set(gold):
        raise ValueError(f"missing gold for {len(wanted - set(gold))} IDs")
    return gold


def main(argv=None) -> int:
    from .asr import OfflineTranscriber

    parser = argparse.ArgumentParser(prog="python -m lifemate.evaluate_asr")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--split-file", type=Path, required=True, help="P02 split.json")
    parser.add_argument("--config", type=Path, default=Path("configs/asr-model.example.json"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--whole-sample", action="store_true",
                        help="P32: transcribe each sample like inference (history clips + final clip with the "
                             "config's context prompt); seconds then cover the whole sample's ASR")
    args = parser.parse_args(argv)
    dev = json.loads(args.split_file.read_text(encoding="utf-8"))["dev"]
    samples = {s.id: s for s in Dataset(args.data_root, "train").load_samples() if s.id in set(dev)}
    transcriber = OfflineTranscriber.from_config(args.config)
    transcriber.load()
    args.out.mkdir(parents=True, exist_ok=False)
    rows = []
    with (args.out / "hypotheses.jsonl").open("x", encoding="utf-8") as stream:
        for sample_id in dev:  # hypotheses first; gold is joined only after all ASR is done
            start = time.perf_counter()
            sample = samples[sample_id]
            if args.whole_sample:
                user_audio = [t["audio"] for t in sample.history if t["role"] == "user"]
                _, text = transcriber.transcribe_sample(sample.audio, user_audio,
                                                        [t for t in sample.history if t["role"] != "user"],
                                                        sample.context.get("user_profile"))
            else:
                text = transcriber.transcribe(sample.audio)
            rows.append({"id": sample_id, "hyp": text, "seconds": round(time.perf_counter() - start, 3)})
            stream.write(json.dumps(rows[-1], ensure_ascii=False) + "\n")
    gold = load_train_gold(args.data_root, dev)
    seconds = sorted(r["seconds"] for r in rows)
    summary = {
        "repo": transcriber.repo, "revision": transcriber.revision, "device": transcriber.device,
        "scope": "final-turn audio of P02 dev IDs (history turns have no gold)",
        "mode": "whole-sample (inference path)" if args.whole_sample else "final clip only",
        "options": {k: getattr(transcriber, k) for k in ("num_beams", "history_num_beams", "context_prompt",
                                                          "normalize_digits")},
        "coverage": f"{len(rows)}/{len(dev)}",
        **corpus_wer((gold[r["id"]], r["hyp"]) for r in rows),
        "latency_s": {"p50": statistics.median(seconds), "p95": seconds[int(0.95 * (len(seconds) - 1))],
                      "max": seconds[-1]},
        "normalization": "NFC, lowercase, Unicode punctuation -> space; digits not verbalized",
    }
    per_sample = [{**r, "ref": gold[r["id"]],
                   "errors": edit_distance(normalize(gold[r["id"]]), normalize(r["hyp"])),
                   "ref_words": len(normalize(gold[r["id"]]))} for r in rows]
    (args.out / "per_sample.json").write_text(json.dumps(per_sample, ensure_ascii=False, indent=1), encoding="utf-8")
    (args.out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
