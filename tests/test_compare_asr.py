import json
import tempfile
import unittest
from pathlib import Path

from training.compare_asr import compare_asr, rank


def per_sample(path: Path, rows):
    path.mkdir(parents=True)
    (path / "per_sample.json").write_text(json.dumps(
        [{"id": i, "errors": e, "ref_words": 10, "entity_error": ent} for i, e, ent in rows]), encoding="utf-8")
    return path


class CompareAsrTests(unittest.TestCase):  # #120: select ASR by entity-error, then WER (paired)
    def test_paired_bootstrap_on_entity_error_and_wer(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = per_sample(Path(tmp) / "a", [(f"s{i}", 2, i < 4) for i in range(20)])  # 4/20 entity errors
            b = per_sample(Path(tmp) / "b", [(f"s{i}", 1, i < 1) for i in range(20)])  # 1/20, fewer word errors
            report = compare_asr(a, b, samples=2000)
            self.assertEqual(report["entity_error_rate"], {"a": 0.2, "b": 0.05})
            self.assertEqual(report["wer"], {"a": 0.2, "b": 0.1})
            self.assertGreater(report["p_b_fewer_entity_errors"], 0.9)
            self.assertGreater(report["p_b_lower_wer"], 0.99)
            with self.assertRaises(ValueError):
                compare_asr(a, per_sample(Path(tmp) / "c", [("x", 0, False)]))

    def test_rank_is_entity_error_then_wer(self):
        with tempfile.TemporaryDirectory() as tmp:
            x = per_sample(Path(tmp) / "x", [("s", 1, True), ("t", 1, False)])
            y = per_sample(Path(tmp) / "y", [("s", 3, False), ("t", 3, False)])
            z = per_sample(Path(tmp) / "z", [("s", 2, False), ("t", 2, False)])
            self.assertEqual([r["run"] for r in rank([x, y, z])], [str(z), str(y), str(x)])


if __name__ == "__main__":
    unittest.main()
