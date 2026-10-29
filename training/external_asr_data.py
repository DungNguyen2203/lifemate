"""A1 (#66): license-free external ASR corpora -> pairs.jsonl for ASR training only (never inference).

FLEURS vi (CC-BY 4.0): `--fleurs-dir` holds `{split}.tsv` and the extracted `{split}/*.wav` (16 kHz mono,
IEEE float32); each clip is written once as 16-bit PCM under `pcm16/{split}/`, the only format read_wav takes.
Provenance, licence and sha256 of every download: docs/architecture/data-ledger.md.
Common Voice vi: only via Mozilla Data Collective (account + terms); add a reader once it is obtained.
"""
from __future__ import annotations

import argparse
import csv
import json
import struct
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lifemate.asr import SAMPLE_RATE, read_wav  # noqa: E402

MAX_SECONDS = 30.0  # one Whisper window; longer clips would train on truncated audio


def to_pcm16(src: Path, dst: Path) -> None:
    """Mono 16 kHz WAV (PCM16 or IEEE float32) -> PCM16 WAV; float samples clipped to [-1, 1]."""
    data = src.read_bytes()
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise ValueError(f"{src}: not a WAV file")
    fmt = samples = None
    pos = 12
    while pos + 8 <= len(data):
        chunk, size = data[pos:pos + 4], struct.unpack("<I", data[pos + 4:pos + 8])[0]
        body = data[pos + 8:pos + 8 + size]
        if chunk == b"fmt ":
            fmt = struct.unpack("<HHIIHH", body[:16])
        elif chunk == b"data":
            samples = body
        pos += 8 + size + size % 2
    if fmt is None or samples is None:
        raise ValueError(f"{src}: missing fmt or data chunk")
    code, channels, rate, _, _, bits = fmt
    if (channels, rate) != (1, SAMPLE_RATE):
        raise ValueError(f"{src}: need 16 kHz mono, got {channels} ch {rate} Hz")
    if (code, bits) == (3, 32):
        import numpy as np  # ships with torch; a Python loop over ~750M FLEURS samples takes minutes

        floats = np.frombuffer(samples[:len(samples) // 4 * 4], dtype="<f4")
        samples = np.round(np.clip(floats, -1.0, 1.0) * 32767).astype("<i2").tobytes()
    elif (code, bits) != (1, 16):
        raise ValueError(f"{src}: unsupported WAV format {code}/{bits} bit")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(dst), "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(SAMPLE_RATE)
        stream.writeframes(samples)


def fleurs_pairs(root: Path, split: str) -> tuple[list[dict], int]:
    """Rows keep FLEURS `raw_transcription` (cased, punctuated, like train `audio_text`)."""
    pairs, dropped = [], 0
    with (root / f"{split}.tsv").open(encoding="utf-8", newline="") as stream:
        for row in csv.reader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
            rel = f"pcm16/{split}/{row[1]}"
            if not (root / rel).exists():
                src = root / split / row[1]
                if not src.is_file():
                    raise FileNotFoundError(src)
                to_pcm16(src, root / rel)
            seconds = len(read_wav(root / rel)) / 2 / SAMPLE_RATE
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
