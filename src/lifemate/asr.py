"""Offline Whisper-family ASR. ML packages are optional and imported only on first use."""
from __future__ import annotations

import json
import re
import wave
from pathlib import Path

from .asr_context import build_prompt
from .text_normalize import format_nbest, spoken_digits_to_numerals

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


def _pcm(frames: bytes):
    import numpy as np

    return np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0


def strip_prompt(text: str, prompt: str | None) -> str:
    """Some transformers versions return the prompt in front of the transcript."""
    text = text.strip()
    if prompt and text.startswith(prompt.strip()):
        return text[len(prompt.strip()):].strip()
    return text


class OfflineTranscriber:
    """`Transcriber` protocol: local pinned weights only, deterministic, language forced.

    P30/P32 options (config keys, all optional; defaults keep the earlier output):
    - `history_num_beams`: beams for history clips (default `num_beams`). Only the final request
      is scored, so the container uses 1 here and keeps beam 5 for the final clip.
    - `context_prompt`: condition the final clip on `asr_context.build_prompt(history, profile)`.
    - `prompt_max_tokens`: cap for that prompt (keeps the tail).
    - `normalize_digits`: `text_normalize.spoken_digits_to_numerals` on every transcript.
    - `nbest` (decision #24): the final clip returns `format_nbest` of this many beam hypotheses
      (needs `num_beams >= nbest`); 1 keeps the plain best transcript.
    """

    def __init__(self, repo: str, revision: str, *, language: str = "vi", num_beams: int = 1,
                 max_new_tokens: int = 225, device: str | None = None, history_num_beams: int | None = None,
                 context_prompt: bool = False, prompt_max_tokens: int = 96, normalize_digits: bool = False,
                 nbest: int = 1):
        if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
            raise ValueError("revision must be a pinned 40-hex commit")
        self.repo, self.revision = repo, revision
        self.language, self.num_beams, self.max_new_tokens = language, num_beams, max_new_tokens
        self.history_num_beams = num_beams if history_num_beams is None else history_num_beams
        self.context_prompt, self.prompt_max_tokens = context_prompt, prompt_max_tokens
        self.normalize_digits = normalize_digits
        if not 1 <= nbest <= max(1, num_beams):
            raise ValueError("nbest must be between 1 and num_beams")
        self.nbest = nbest
        self.device = device
        self._model = None
        self._processor = None

    @classmethod
    def from_config(cls, path: Path, **overrides) -> "OfflineTranscriber":
        config = json.loads(Path(path).read_text(encoding="utf-8"))
        keys = ("repo", "revision", "language", "num_beams", "max_new_tokens", "history_num_beams",
                "context_prompt", "prompt_max_tokens", "normalize_digits", "nbest")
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

    def _generate(self, clips: list[bytes], num_beams: int, prompt: str | None = None, num_return: int = 1):
        """One text per clip, or (num_return > 1) a list of the top hypotheses per clip."""
        self.load()
        import torch

        features = self._processor([_pcm(c) for c in clips], sampling_rate=SAMPLE_RATE,
                                   return_tensors="pt").input_features
        features = features.to(self.device, dtype=self._model.dtype)
        extra = {}
        if prompt:
            prompt_ids = self._processor.get_prompt_ids(prompt, return_tensors="pt")
            extra["prompt_ids"] = prompt_ids[-self.prompt_max_tokens:].to(self.device)
        with torch.inference_mode():
            ids = self._model.generate(features, language=self.language, task="transcribe",
                                       do_sample=False, num_beams=num_beams,
                                       max_new_tokens=self.max_new_tokens, num_return_sequences=num_return, **extra)
        texts = [strip_prompt(t, prompt) for t in self._processor.batch_decode(ids, skip_special_tokens=True)]
        texts = [spoken_digits_to_numerals(t) if self.normalize_digits else t for t in texts]
        if num_return == 1:
            return texts
        return [texts[i:i + num_return] for i in range(0, len(texts), num_return)]

    def transcribe(self, audio: Path) -> str:
        frames = read_wav(audio)  # validate before paying for model load
        return self._generate([frames], self.num_beams)[0]

    def transcribe_sample(self, audio: Path, history_audio: list[Path], history: list[dict],
                          profile: dict | None = None) -> tuple[list[str], str]:
        """All user clips of one sample: history clips in one batch, then the final clip alone
        (optionally with the context prompt). Returns (history texts in order, final text)."""
        final = read_wav(audio)
        clips = [read_wav(path) for path in history_audio]
        earlier = self._generate(clips, self.history_num_beams) if clips else []
        prompt = build_prompt(history, profile) if self.context_prompt else None
        if self.nbest == 1:
            return earlier, self._generate([final], self.num_beams, prompt)[0]
        return earlier, format_nbest(self._generate([final], self.num_beams, prompt, self.nbest)[0], self.nbest)

    def warm_up(self) -> None:
        """One short generate so CUDA kernels are ready before the first sample's clock starts."""
        self._generate([bytes(2 * SAMPLE_RATE)], 1)
