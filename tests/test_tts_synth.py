import importlib.util
import tempfile
import unittest
import wave
from pathlib import Path

from training.tts_synth import assign_voices, keep_rows, texts_by_record, write_pcm16


def record(rid, final, history=()):
    return {"id": rid, "audio": f"audio/{rid}.wav", "audio_text": final,
            "history": [{"role": "user", "audio": f"audio/{rid}_{i}.wav", "audio_text": t} for i, t in enumerate(history)]
            + [{"role": "assistant", "text": "ok"}]}


class TtsSynthTests(unittest.TestCase):  # v5 T5-c (#263), invented records only
    def test_unique_train_texts_keep_every_record_that_says_them(self):
        records = [record("a", "Bật đèn", ["Xin chào"]), record("b", "Bật đèn"), record("d", "Tắt quạt")]
        texts = texts_by_record(records, {"a", "b"})
        self.assertEqual(texts, {"Bật đèn": ["a", "b"], "Xin chào": ["a"]})

    def test_voices_are_distinct_per_text_and_deterministic(self):
        voices = ["v1", "v2", "v3", "v4"]
        jobs = assign_voices(["x", "y", "z"], voices, 2, seed=7)
        self.assertEqual(jobs, assign_voices(["z", "y", "x"], voices, 2, seed=7))  # order of input does not matter
        self.assertEqual(len(jobs), 6)
        for text in "xyz":
            picked = [v for t, v in jobs if t == text]
            self.assertEqual(len(set(picked)), 2)

    def test_central_dialect_texts_get_a_central_voice_first(self):
        voices = ["v1", "v2", "c1", "c2"]
        texts = ["Cái ni để ở mô rứa", "Mở mô hình nhà", "Đi mô rồi", "Bật đèn"]
        jobs = assign_voices(texts, voices, 2, seed=3, central=["c1", "c2"])
        for text in texts:
            picked = [v for t, v in jobs if t == text]
            self.assertEqual(len(set(picked)), 2)
            if text != "Mở mô hình nhà" and text != "Bật đèn":
                self.assertIn(picked[0], {"c1", "c2"})
        self.assertEqual(assign_voices(texts, voices, 2, seed=3), assign_voices(texts, voices, 2, seed=3, central=()))

    def test_holdout_pairs_drop_texts_any_dev_record_says(self):
        rows = [{"text": "a", "ids": ["r1"]}, {"text": "b", "ids": ["r1", "r9"]}, {"text": "c", "ids": ["r2"]}]
        self.assertEqual(keep_rows(rows, {"r1", "r2"}), [rows[0], rows[2]])

    @unittest.skipUnless(importlib.util.find_spec("numpy"), "numpy is an ML extra")
    def test_writes_16k_mono_pcm16_that_read_wav_accepts(self):
        from lifemate.asr import read_wav
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x" / "a.wav"
            seconds = write_pcm16(path, [0.0, 0.5, -1.0, 2.0] * 4000)
            self.assertEqual(seconds, 1.0)
            with wave.open(str(path), "rb") as stream:
                self.assertEqual((stream.getnchannels(), stream.getframerate(), stream.getsampwidth()), (1, 16000, 2))
            self.assertEqual(len(read_wav(path)), 32000)


if __name__ == "__main__":
    unittest.main()
