import json
import tempfile
import unittest
from pathlib import Path

from lifemate.asr import OfflineTranscriber, QwenASRTranscriber, transcriber_from_config

PINNED = "0" * 40


class BackendTests(unittest.TestCase):
    def config(self, **extra):
        d = tempfile.mkdtemp()
        path = Path(d, "asr.json")
        path.write_text(json.dumps({"repo": "r", "revision": PINNED, "num_beams": 5, **extra}), encoding="utf-8")
        return path

    def test_default_backend_is_whisper(self):
        t = transcriber_from_config(self.config())
        self.assertIs(type(t), OfflineTranscriber)

    def test_qwen3_asr_backend_keeps_shared_options(self):
        t = transcriber_from_config(self.config(backend="qwen3_asr", nbest=3, language="vi"))
        self.assertIsInstance(t, QwenASRTranscriber)
        self.assertEqual((t.num_beams, t.nbest, t.language), (5, 3, "vi"))

    def test_unknown_backend_rejected(self):
        with self.assertRaises(ValueError):
            transcriber_from_config(self.config(backend="nope"))

    def test_qwen_text_postprocessing(self):
        t = QwenASRTranscriber("r", PINNED, num_beams=2, normalize_digits=True)
        self.assertEqual(t._clean(["  gọi số không chín không một  "], 1), ["gọi số 0901"])
        self.assertEqual(t._clean(["a", "b", "c", "d"], 2), [["a", "b"], ["c", "d"]])


if __name__ == "__main__":
    unittest.main()
