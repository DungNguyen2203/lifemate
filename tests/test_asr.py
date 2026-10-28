import json
import os
import tempfile
import unittest
import wave
from pathlib import Path

from lifemate.asr import OfflineTranscriber, read_wav

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "asr-model.example.json"


def write_wav(path: Path, *, channels=1, rate=16000, width=2, frames=1600):
    with wave.open(str(path), "wb") as stream:
        stream.setnchannels(channels)
        stream.setsampwidth(width)
        stream.setframerate(rate)
        stream.writeframes(b"\x01\x00" * (frames * channels * width // 2))


class ReadWavTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def test_valid_pcm16_mono_16k(self):
        path = self.dir / "ok.wav"
        write_wav(path, frames=800)
        pcm = read_wav(path)
        self.assertEqual(len(pcm), 1600)
        self.assertIsInstance(pcm, bytes)

    def test_rejects_wrong_format(self):
        cases = {"stereo": dict(channels=2), "8k": dict(rate=8000), "8bit": dict(width=1)}
        for name, kwargs in cases.items():
            path = self.dir / f"{name}.wav"
            write_wav(path, **kwargs)
            with self.subTest(name), self.assertRaisesRegex(ValueError, "16 kHz mono 16-bit"):
                read_wav(path)

    def test_rejects_missing_empty_and_non_wav(self):
        with self.assertRaises(FileNotFoundError):
            read_wav(self.dir / "missing.wav")
        junk = self.dir / "junk.wav"
        junk.write_bytes(b"not a wav file")
        with self.assertRaisesRegex(ValueError, "WAV"):
            read_wav(junk)
        long = self.dir / "long.wav"
        write_wav(long, frames=16000 * 31)
        with self.assertRaisesRegex(ValueError, "truncated"):
            read_wav(long)
        empty = self.dir / "empty.wav"
        write_wav(empty, frames=0)
        with self.assertRaisesRegex(ValueError, "empty"):
            read_wav(empty)


class TranscriberConfigTests(unittest.TestCase):
    def test_example_config_is_pinned_and_offline(self):
        config = json.loads(CONFIG.read_text(encoding="utf-8"))
        self.assertRegex(config["revision"], r"^[0-9a-f]{40}$")
        self.assertEqual(config["language"], "vi")
        self.assertEqual(config["num_beams"], 1)

    def test_validation_happens_before_model_load(self):
        transcriber = OfflineTranscriber.from_config(CONFIG)
        with self.assertRaises(FileNotFoundError):
            transcriber.transcribe(Path("definitely/missing.wav"))
        self.assertIsNone(transcriber._model)  # no torch/weights needed to reject bad input

    def test_rejects_unpinned_revision(self):
        config = json.loads(CONFIG.read_text(encoding="utf-8"))
        for revision in ("main", "", None):
            config["revision"] = revision
            with self.subTest(revision=revision), self.assertRaisesRegex(ValueError, "revision"):
                OfflineTranscriber(**{k: config[k] for k in ("repo", "revision")})


@unittest.skipUnless(os.environ.get("LIFEMATE_ASR_SMOKE_WAV"), "opt-in real-model smoke")
class RealModelSmoke(unittest.TestCase):
    def test_transcribes_one_real_wav_offline(self):
        os.environ["HF_HUB_OFFLINE"] = "1"
        transcriber = OfflineTranscriber.from_config(CONFIG)
        text = transcriber.transcribe(Path(os.environ["LIFEMATE_ASR_SMOKE_WAV"]))
        self.assertTrue(text.strip())
        self.assertEqual(text, transcriber.transcribe(Path(os.environ["LIFEMATE_ASR_SMOKE_WAV"])))


if __name__ == "__main__":
    unittest.main()
