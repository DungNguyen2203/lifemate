import json
import tempfile
import unittest
from pathlib import Path

from training.compare_runs import compare, load_scores


def write(folder, name, scores):
    path = Path(folder) / name
    path.write_text(json.dumps({"per_sample": [{"id": k, "score": v} for k, v in scores.items()]}), encoding="utf-8")
    return path


class CompareRunsTests(unittest.TestCase):
    def test_known_delta_and_win_loss(self):
        a = {f"s{i}": 0.0 for i in range(40)}
        b = {**a, **{f"s{i}": 1.0 for i in range(10)}}  # b wins 10 samples, loses none
        result = compare(a, b, samples=2000, seed=1)
        self.assertAlmostEqual(result["delta_x100"], 25.0)
        self.assertEqual((result["wins"], result["losses"], result["ties"]), (10, 0, 30))
        self.assertGreater(result["p_delta_gt_0"], 0.99)
        self.assertLess(result["ci90_x100"][0], 25.0)
        self.assertGreater(result["ci90_x100"][1], 25.0)

    def test_same_seed_same_result(self):
        a = {f"s{i}": i % 3 / 2 for i in range(30)}
        b = {f"s{i}": (i + 1) % 3 / 2 for i in range(30)}
        self.assertEqual(compare(a, b, samples=500, seed=7), compare(a, b, samples=500, seed=7))

    def test_mismatched_ids_and_unscored_rejected(self):
        with self.assertRaises(ValueError):
            compare({"a": 1.0}, {"b": 1.0}, samples=10, seed=0)
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                load_scores(write(folder, "x.json", {"a": None}))
            self.assertEqual(load_scores(write(folder, "y.json", {"a": 0.5})), {"a": 0.5})


if __name__ == "__main__":
    unittest.main()
