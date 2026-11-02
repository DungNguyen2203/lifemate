"""v5 T5-c (D4, #263): new voices for ASR training - train transcripts read by open TTS preset voices.

VieNeu-TTS v3 Turbo (pnnbao-ump, Apache-2.0, 25 preset voices, SDK `vieneu` 3.8.3; codec MOSS-Audio-Tokenizer-Nano,
Apache-2.0) reads every unique train-side transcript (final request + history user turns) in `--voices-per-text`
preset voices. Clips: 16 kHz mono PCM16 WAV; pairs.jsonl rows {"audio", "text", "seconds", "source", "voice", "ids"}
for `train_asr.py --extra-pairs`. `--keep-split NAME=SPLIT` also writes pairs_NAME.jsonl without any text that a record
outside SPLIT's train says, so a holdout ASR never hears dev text. Training data only, never inference; never public audio.
Provenance: docs/architecture/data-ledger.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
import time
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lifemate.asr import SAMPLE_RATE  # noqa: E402
from training.train_asr import _clips  # noqa: E402

MIN_SECONDS, MAX_SECONDS = 0.3, 30.0  # drop broken generations and anything past one Whisper window
# Central-dialect words ("mô" only after ở/đi/chỗ: "mô hình", "mô tả" are standard Vietnamese)
CENTRAL = re.compile(r"(?<!\w)(?:ni|rứa|nớ|hỉ|chừ|(?:ở|đi|chỗ) mô)(?!\w)", re.IGNORECASE)


def texts_by_record(records, train_ids: set) -> dict[str, list[str]]:
    """Unique transcript -> sorted IDs of the train records whose clips say it."""
    out: dict[str, set] = {}
    for item in records:
        if item["id"] in train_ids:
            for _, text in _clips(item):
                if text and text.strip():
                    out.setdefault(text.strip(), set()).add(item["id"])
    return {text: sorted(ids) for text, ids in out.items()}


def assign_voices(texts, voices: list[str], per_text: int, seed: int, central=()) -> list[tuple[str, str]]:
    """(text, voice) jobs: `per_text` distinct voices for each text, independent of input order. A text with
    Central-dialect words gets one `central` voice first: Central speakers are where ASR 7244 fails worst on
    dev291 (8665 vs gold 8666), and 2 of 25 presets would read only ~9% of those texts."""
    rng = random.Random(seed)
    jobs = []
    for text in sorted(texts):
        first = [rng.choice(central)] if central and CENTRAL.search(text) else []
        jobs += [(text, voice) for voice in first + rng.sample([v for v in voices if v not in first], per_text - len(first))]
    return jobs


def keep_rows(rows: list[dict], train_ids: set) -> list[dict]:
    return [row for row in rows if set(row["ids"]) <= train_ids]


def write_pcm16(path: Path, samples) -> float:
    """Float samples at 16 kHz (clipped to [-1, 1]) -> PCM16 WAV; returns seconds."""
    import numpy as np

    pcm = np.round(np.clip(np.asarray(samples, dtype=np.float32), -1.0, 1.0) * 32767).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(SAMPLE_RATE)
        stream.writeframes(pcm.tobytes())
    return round(len(pcm) / SAMPLE_RATE, 3)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--split-file", type=Path, required=True, help="texts come from its train IDs")
    parser.add_argument("--keep-split", action="append", default=[], help="NAME=split.json (repeatable)")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--voices-per-text", type=int, default=2)
    parser.add_argument("--seed", type=int, default=20261102)
    parser.add_argument("--limit", type=int, help="smoke: first N texts")
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--backend", help="vieneu backend override, e.g. onnx")
    parser.add_argument("--central-voices", default="", help="comma list of Central-accent presets (model card)")
    args = parser.parse_args(argv)

    import numpy as np
    import soxr
    from vieneu import Vieneu

    with (args.data_root / "train" / "train.jsonl").open(encoding="utf-8") as stream:
        records = [json.loads(line) for line in stream if line.strip()]
    split = json.loads(args.split_file.read_text(encoding="utf-8"))
    texts = texts_by_record(records, set(split["train"]))
    chosen = sorted(texts)[:args.limit]
    tts = Vieneu(**({"backend": args.backend} if args.backend else {}))
    presets = tts.list_preset_voices()  # [(label 'Name — Giới · Miền · Phong cách', voice id)]; infer takes the id
    voices = [voice for _, voice in presets]
    rate = int(getattr(tts, "sample_rate", 0) or 48000)
    central = [v for v in args.central_voices.split(",") if v]
    if set(central) - set(voices):
        raise SystemExit(f"unknown preset voices: {sorted(set(central) - set(voices))}")
    jobs = assign_voices(chosen, voices, args.voices_per_text, args.seed, central)
    by_voice: dict[str, list[str]] = {}
    for text, voice in jobs:
        by_voice.setdefault(voice, []).append(text)
    rows, dropped, started, spoken = [], 0, time.time(), 0.0
    for v, (voice, batch_texts) in enumerate(sorted(by_voice.items())):
        for i in range(0, len(batch_texts), args.batch_size):
            part = batch_texts[i:i + args.batch_size]
            for text, audio in zip(part, tts.infer_batch(part, voice=voice, batch_size=args.batch_size)):
                samples = np.asarray(audio, dtype=np.float32).reshape(-1)
                if rate != SAMPLE_RATE:
                    samples = soxr.resample(samples, rate, SAMPLE_RATE)
                seconds = len(samples) / SAMPLE_RATE
                if not MIN_SECONDS <= seconds <= MAX_SECONDS:
                    dropped += 1
                    continue
                rel = f"audio/v{v:02d}/{hashlib.sha1(text.encode('utf-8')).hexdigest()[:16]}.wav"
                spoken += write_pcm16(args.out / rel, samples)
                rows.append({"audio": rel, "text": text, "seconds": round(seconds, 3), "source": "vieneu_v3turbo",
                             "voice": voice, "ids": texts[text]})
        print(json.dumps({"voice": voice, "rows": len(rows), "audio_s": round(spoken), "wall_s": round(time.time() - started)}),
              flush=True)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "pairs.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    kept = {}
    for keep in args.keep_split:
        label, path = keep.split("=", 1)
        subset = keep_rows(rows, set(json.loads(Path(path).read_text(encoding="utf-8"))["train"]))
        name = f"pairs_{label}.jsonl"
        (args.out / name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in subset), encoding="utf-8")
        kept[name] = len(subset)
    summary = {"texts": len(chosen), "voices": [label for label, _ in presets], "sample_rate_in": rate,
               "rows": len(rows), "dropped": dropped,
               "audio_hours": round(spoken / 3600, 2), "wall_s": round(time.time() - started), "kept": kept}
    (args.out / "manifest.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
