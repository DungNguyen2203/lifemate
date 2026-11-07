import json
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from training.compare_runs import compare, load_scores, main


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

    def test_duplicate_eval_ids_cannot_silently_replace_scores(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "eval.json"
            path.write_text(json.dumps({"per_sample": [
                {"id": "a", "score": 0}, {"id": "a", "score": 1}]}), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_scores(path)

    def test_invalid_scores_and_empty_runs_fail_before_bootstrap(self):
        for bad in (None, float("nan"), float("inf"), -0.1, 1.1, True, "0.5"):
            with self.subTest(score=bad), self.assertRaises(ValueError):
                compare({"a": 0.5}, {"a": bad}, samples=10)
        with self.assertRaises(ValueError):
            compare({}, {}, samples=10)
        for count in (0, -1, 1.5, True):
            with self.subTest(count=count), self.assertRaises(ValueError):
                compare({"a": 0.5}, {"a": 0.5}, samples=count)

    def test_subset_cli_pairs_requested_ids_without_changing_bootstrap(self):
        with tempfile.TemporaryDirectory() as folder:
            a = write(folder, "a.json", {"one": 0, "two": 0.5, "excluded": 1})
            b = write(folder, "b.json", {"excluded": 0, "two": 1, "one": 0.5})
            ids = Path(folder) / "ids.json"
            ids.write_text('["two", "one"]', encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main(["--a", str(a), "--b", str(b), "--ids", str(ids),
                                       "--samples", "100", "--seed", "1"]), 0)
            report = json.loads(output.getvalue())
            self.assertEqual((report["samples"], report["a_x100"], report["b_x100"]), (2, 25, 75))
            self.assertEqual(report["delta_x100"], 50)
            self.assertEqual(report["ci90_x100"], [50, 50])
            self.assertEqual((report["wins"], report["losses"], report["ties"]), (2, 0, 0))

    def test_subset_cli_rejects_missing_duplicate_empty_or_nonarray_ids(self):
        with tempfile.TemporaryDirectory() as folder:
            a = write(folder, "a.json", {"a": 0.5})
            ids = Path(folder) / "ids.json"
            for requested in (["absent"], ["a", "a"], [], "a", [None]):
                ids.write_text(json.dumps(requested), encoding="utf-8")
                with self.subTest(ids=requested), self.assertRaises(ValueError):
                    main(["--a", str(a), "--b", str(a), "--ids", str(ids)])

    def test_subset_cannot_hide_incomplete_candidate(self):
        with tempfile.TemporaryDirectory() as folder:
            a = write(folder, "a.json", {"a": 0.5, "missing": 0.5})
            b = write(folder, "b.json", {"a": 0.5})
            ids = Path(folder) / "ids.json"
            ids.write_text('["a"]', encoding="utf-8")
            with self.assertRaises(ValueError):
                main(["--a", str(a), "--b", str(b), "--ids", str(ids)])


if __name__ == "__main__":
    unittest.main()
