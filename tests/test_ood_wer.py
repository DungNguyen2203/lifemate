import json
import tempfile
import unittest
from pathlib import Path

from training.ood_wer import ood_wer


class Fake:
    def transcribe(self, path):
        return "xin chào hà nội" if "a.wav" in str(path) else "sai hết"


class OodWerTests(unittest.TestCase):  # #120: ASR error on audio unlike train (FLEURS test, never trained on)
    def test_only_the_requested_source_counts_and_wer_pools_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            pairs = Path(tmp) / "pairs.jsonl"
            rows = [{"audio": "pcm16/test/a.wav", "text": "Xin chào, Hà Nội.", "source": "fleurs_vi/test"},
                    {"audio": "pcm16/test/b.wav", "text": "đúng rồi", "source": "fleurs_vi/test"},
                    {"audio": "pcm16/train/c.wav", "text": "bỏ qua", "source": "fleurs_vi/train"}]
            pairs.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
            report, per_clip = ood_wer(Fake(), pairs, "fleurs_vi/test", limit=None)
            self.assertEqual(report["clips"], 2)
            self.assertEqual(report["errors"], 2)
            self.assertEqual(report["reference_words"], 6)
            self.assertEqual([c["errors"] for c in per_clip], [0, 2])


if __name__ == "__main__":
    unittest.main()
