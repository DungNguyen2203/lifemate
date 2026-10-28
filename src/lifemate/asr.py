"""Offline Whisper-family ASR. ML packages are optional and imported only on first use."""
from __future__ import annotations

import json
import re
import wave
from pathlib import Path

SAMPLE_RATE = 16000
MAX_SECONDS = 30


def read_wav(path: Path) -> bytes:
    """Return raw PCM frames of a 16 kHz mono 16-bit WAV; reject anything else."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(path)
    try:
        with wave.open(str(path), "rb") as stream:
            if (stream.getnchannels(), stream.getframerate(), stream.getsampwidth()) != (1, SAMPLE_RATE, 2):
                raise ValueError("audio must be 16 kHz mono 16-bit PCM WAV")
            frames = stream.readframes(stream.getnframes())
    except (wave.Error, EOFError) as exc:
        raise ValueError(f"not a readable PCM WAV: {exc}") from None
    if not frames:
        raise ValueError("audio is empty")
    # ponytail: one Whisper window; dataset max is 22.3s. Chunk if longer audio ever appears.
    if len(frames) > 2 * SAMPLE_RATE * MAX_SECONDS:
        raise ValueError(f"audio longer than {MAX_SECONDS}s would be truncated")
    return frames


class OfflineTranscriber:
    """`Transcriber` protocol: local pinned weights only, greedy, language forced."""

    def __init__(self, repo: str, revision: str, *, language: str = "vi", num_beams: int = 1,
                 max_new_tokens: int = 225, device: str | None = None):
        if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
            raise ValueError("revision must be a pinned 40-hex commit")
        self.repo, self.revision = repo, revision
        self.language, self.num_beams, self.max_new_tokens = language, num_beams, max_new_tokens
        self.device = device
        self._model = None
        self._processor = None

    @classmethod
    def from_config(cls, path: Path, **overrides) -> "OfflineTranscriber":
        config = json.loads(Path(path).read_text(encoding="utf-8"))
        keys = ("repo", "revision", "language", "num_beams", "max_new_tokens")
        return cls(**{k: config[k] for k in keys if k in config}, **overrides)

    def load(self) -> None:
        if self._model is not None:
            return
        import torch
        from transformers import WhisperForConditionalGeneration, WhisperProcessor

        device = self.device or ("cuda" if torch.cuda.is_available() else "cpu")
        dtype = torch.float16 if device == "cuda" else torch.float32
        kwargs = dict(revision=self.revision, local_files_only=True)  # never download at inference
        self._processor = WhisperProcessor.from_pretrained(self.repo, **kwargs)
        model = WhisperForConditionalGeneration.from_pretrained(self.repo, dtype=dtype, **kwargs)
        self._model = model.to(device).eval()
        self.device = device

    def transcribe(self, audio: Path) -> str:
        frames = read_wav(audio)  # validate before paying for model load
        self.load()
        import numpy as np
        import torch

        samples = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0
        features = self._processor(samples, sampling_rate=SAMPLE_RATE, return_tensors="pt").input_features
        features = features.to(self.device, dtype=self._model.dtype)
        with torch.inference_mode():
            ids = self._model.generate(features, language=self.language, task="transcribe",
                                       do_sample=False, num_beams=self.num_beams,
                                       max_new_tokens=self.max_new_tokens)
        return self._processor.batch_decode(ids, skip_special_tokens=True)[0].strip()
