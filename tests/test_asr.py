import json
import os
import tempfile
import unittest
import wave
from pathlib import Path

from lifemate.asr import SAMPLE_RATE, OfflineTranscriber, read_wav, split_frames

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
        self.assertEqual(len(read_wav(long)), 2 * 16000 * 31)  # Baseline v2 R4: chunked later, not rejected
        empty = self.dir / "empty.wav"
        write_wav(empty, frames=0)
        with self.assertRaisesRegex(ValueError, "empty"):
            read_wav(empty)



def tone_with_gaps(seconds: float, gaps: list[float]) -> bytes:
    """Loud alternating samples, with 0.3s of silence starting at each gap (seconds)."""
    import array
    samples = array.array("h", [8000, -8000] * int(seconds * SAMPLE_RATE / 2))
    for start in gaps:
        a = int(start * SAMPLE_RATE)
        samples[a:a + int(0.3 * SAMPLE_RATE)] = array.array("h", [0] * int(0.3 * SAMPLE_RATE))
    return samples.tobytes()


class LongClipTests(unittest.TestCase):
    def test_65s_clip_is_cut_in_silence_into_three_pieces_of_at_most_30s(self):
        frames = tone_with_gaps(65, [27.0, 55.0])
        chunks = split_frames(frames)
        self.assertEqual(len(chunks), 3)
        self.assertEqual(b"".join(chunks), frames)  # nothing lost or reordered
        self.assertTrue(all(len(c) <= 2 * SAMPLE_RATE * 30 for c in chunks))
        first = len(chunks[0]) / 2 / SAMPLE_RATE
        self.assertTrue(27.0 <= first <= 27.3, first)

    def test_short_clip_unchanged(self):
        frames = tone_with_gaps(12, [])
        self.assertEqual(split_frames(frames), [frames])

    def test_transcripts_of_pieces_are_joined_in_order(self):
        class Fake(OfflineTranscriber):
            def _generate(self, clips, num_beams, prompt=None, num_return=1):
                return [f"p{round(len(c) / 2 / SAMPLE_RATE)}" for c in clips]

        fake = Fake("repo", "0" * 40)
        self.assertEqual(fake._transcribe([tone_with_gaps(65, [27.0, 55.0]), tone_with_gaps(5, [])], 1),
                         ["p27 p28 p10", "p5"])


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


class CachedTranscriberTests(unittest.TestCase):  # e2e speed (#108): ASR is deterministic, ~45% of e2e time
    class Fake:
        def __init__(self, beams=5):
            self.calls, self.repo, self.revision, self.num_beams = 0, "/runs/asr_x", "0" * 40, beams

        def transcribe_sample(self, audio, history_audio, history, profile=None):
            self.calls += 1
            return [f"h:{p}" for p in history_audio], f"f:{audio}"

    def test_hits_persist_across_instances_and_key_on_settings(self):
        import tempfile
        from lifemate.asr import CachedTranscriber
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cache.jsonl"
            first = self.Fake()
            cached = CachedTranscriber(first, path)
            out = cached.transcribe_sample(Path("a.wav"), [Path("h.wav")], [], None)
            self.assertEqual(out, (["h:h.wav"], "f:a.wav"))
            self.assertEqual(cached.transcribe_sample(Path("a.wav"), [Path("h.wav")], [], None), out)
            self.assertEqual(first.calls, 1)
            again = self.Fake()
            self.assertEqual(CachedTranscriber(again, path).transcribe_sample(Path("a.wav"), [Path("h.wav")], []), out)
            self.assertEqual(again.calls, 0)
            other = self.Fake(beams=1)  # different decoding settings: never served from this entry
            CachedTranscriber(other, path).transcribe_sample(Path("a.wav"), [Path("h.wav")], [])
            self.assertEqual(other.calls, 1)
