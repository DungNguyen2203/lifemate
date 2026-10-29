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
    return frames


def split_frames(frames: bytes, piece_seconds: float = 28.0, search_seconds: float = 2.0) -> list[bytes]:
    """Baseline v2 R4: a clip longer than one Whisper window (30s) is cut into pieces, each cut at the
    quietest 100 ms within +-`search_seconds` of `piece_seconds`, so no piece exceeds 30s and no
    audio is dropped. Shorter clips come back unchanged."""
    import array

    samples = array.array("h")
    samples.frombytes(frames)
    window, step = SAMPLE_RATE // 10, SAMPLE_RATE // 100
    limit = MAX_SECONDS * SAMPLE_RATE
    cuts, start = [], 0
    while len(samples) - start > limit:
        target = start + int(piece_seconds * SAMPLE_RATE)
        lo = target - int(search_seconds * SAMPLE_RATE)
        hi = min(target + int(search_seconds * SAMPLE_RATE), start + limit) - window
        quietest = min(range(lo, hi + 1, step), key=lambda a: sum(abs(x) for x in samples[a:a + window]))
        start = quietest + window // 2
        cuts.append(start)
    bounds = [0] + cuts + [len(samples)]
    return [frames[2 * a:2 * b] for a, b in zip(bounds, bounds[1:])]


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
        return self._clean(texts, num_return)

    def _clean(self, texts: list[str], num_return: int):
        texts = [t.strip() for t in texts]
        texts = [spoken_digits_to_numerals(t) if self.normalize_digits else t for t in texts]
        if num_return == 1:
            return texts
        return [texts[i:i + num_return] for i in range(0, len(texts), num_return)]

    def _transcribe(self, clips: list[bytes], num_beams: int, prompt: str | None = None) -> list[str]:
        """One text per clip; clips over 30s are transcribed piece by piece (R4) and joined."""
        pieces = [split_frames(c) for c in clips]
        texts = iter(self._generate([p for group in pieces for p in group], num_beams, prompt))
        return [" ".join(next(texts) for _ in group).strip() for group in pieces]

    def transcribe(self, audio: Path) -> str:
        frames = read_wav(audio)  # validate before paying for model load
        return self._transcribe([frames], self.num_beams)[0]

    def transcribe_sample(self, audio: Path, history_audio: list[Path], history: list[dict],
                          profile: dict | None = None) -> tuple[list[str], str]:
        """All user clips of one sample: history clips in one batch, then the final clip alone
        (optionally with the context prompt). Returns (history texts in order, final text)."""
        final = read_wav(audio)
        clips = [read_wav(path) for path in history_audio]
        earlier = self._transcribe(clips, self.history_num_beams) if clips else []
        prompt = build_prompt(history, profile) if self.context_prompt else None
        if self.nbest == 1 or len(split_frames(final)) > 1:  # ponytail: no N-best for a chunked final clip
            return earlier, self._transcribe([final], self.num_beams, prompt)[0]
        return earlier, format_nbest(self._generate([final], self.num_beams, prompt, self.nbest)[0], self.nbest)

    def warm_up(self) -> None:
        """One short generate so CUDA kernels are ready before the first sample's clock starts."""
        self._generate([bytes(2 * SAMPLE_RATE)], 1)


class QwenASRTranscriber(OfflineTranscriber):
    """Qwen3-ASR backend (`"backend": "qwen3_asr"`, transformers >= 5.13). Same options and protocol
    as the Whisper backend; the context prompt goes in as Qwen's context text, the language is forced."""

    LANGUAGES = {"vi": "Vietnamese"}

    def load(self) -> None:
        if self._model is not None:
            return
        import torch
        from transformers import AutoProcessor, Qwen3ASRForConditionalGeneration

        device = self.device or ("cuda" if torch.cuda.is_available() else "cpu")
        dtype = torch.bfloat16 if device == "cuda" else torch.float32
        kwargs = dict(revision=self.revision, local_files_only=True)
        self._processor = AutoProcessor.from_pretrained(self.repo, **kwargs)
        model = Qwen3ASRForConditionalGeneration.from_pretrained(self.repo, dtype=dtype, **kwargs)
        self._model = model.to(device).eval()
        self.device = device

    def _generate(self, clips: list[bytes], num_beams: int, prompt: str | None = None, num_return: int = 1):
        self.load()
        import torch

        language = self.LANGUAGES.get(self.language, self.language)
        inputs = self._processor.apply_transcription_request(
            audio=[_pcm(c) for c in clips], language=[language] * len(clips),
            prompt=[prompt] * len(clips) if prompt else None).to(self._model.device, self._model.dtype)
        with torch.inference_mode():
            ids = self._model.generate(**inputs, do_sample=False, num_beams=num_beams,
                                       num_return_sequences=num_return, max_new_tokens=self.max_new_tokens)
        texts = self._processor.decode(ids[:, inputs["input_ids"].shape[1]:], return_format="transcription_only")
        return self._clean(list(texts), num_return)


BACKENDS = {"whisper": OfflineTranscriber, "qwen3_asr": QwenASRTranscriber}


class CachedTranscriber:
    """Dev-only speed-up (#108): reuse `transcribe_sample` results of an identical earlier decode.

    Decoding is deterministic (7101/7102 byte-identical), so planner-only e2e comparisons can skip ASR.
    Key = model dir + revision + every decoding option + the clip paths (+ history/profile when the
    context prompt is on). Never set in the container: its timing would not measure ASR.
    """

    OPTIONS = ("repo", "revision", "language", "num_beams", "max_new_tokens", "history_num_beams",
               "context_prompt", "prompt_max_tokens", "normalize_digits", "nbest")

    def __init__(self, transcriber, path: Path):
        self.transcriber, self.path = transcriber, Path(path)
        self.settings = {k: getattr(transcriber, k, None) for k in self.OPTIONS}
        self.entries = {}
        if self.path.is_file():
            with self.path.open(encoding="utf-8") as stream:
                for line in stream:
                    if line.strip():
                        row = json.loads(line)
                        self.entries[row["key"]] = (row["earlier"], row["final"])

    def load(self) -> None:  # the model loads lazily on the first miss
        pass

    def warm_up(self) -> None:
        pass

    def _key(self, audio, history_audio, history, profile) -> str:
        import hashlib
        extra = [history, profile] if self.settings.get("context_prompt") else []
        blob = json.dumps([self.settings, str(audio), [str(p) for p in history_audio], extra], ensure_ascii=False,
                          sort_keys=True, default=str)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

    def transcribe_sample(self, audio, history_audio, history, profile=None):
        key = self._key(audio, history_audio, history, profile)
        if key not in self.entries:
            earlier, final = self.transcriber.transcribe_sample(audio, history_audio, history, profile)
            self.entries[key] = (list(earlier), final)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as stream:  # one line per append: safe for parallel jobs
                stream.write(json.dumps({"key": key, "audio": str(audio), "earlier": list(earlier), "final": final},
                                        ensure_ascii=False) + "\n")
        earlier, final = self.entries[key]
        return list(earlier), final


def transcriber_from_config(path: Path, **overrides) -> OfflineTranscriber:
    """Pick the ASR backend from the config's `backend` key (default Whisper)."""
    backend = json.loads(Path(path).read_text(encoding="utf-8")).get("backend", "whisper")
    if backend not in BACKENDS:
        raise ValueError(f"unknown ASR backend {backend!r}; expected one of {sorted(BACKENDS)}")
    transcriber = BACKENDS[backend].from_config(path, **overrides)
    cache = json.loads(Path(path).read_text(encoding="utf-8")).get("cache")
    return CachedTranscriber(transcriber, cache) if cache else transcriber
