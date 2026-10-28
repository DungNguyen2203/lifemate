import tempfile
import unittest
from pathlib import Path

from lifemate.container import infer_args, resolve_layout


def split(root: Path, name: str) -> None:
    (root / name).mkdir(parents=True)
    (root / name / f"{name}.jsonl").write_text("", encoding="utf-8")


class ContainerLayoutTests(unittest.TestCase):
    def test_single_split_under_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            split(Path(tmp), "private_test")
            self.assertEqual(resolve_layout(Path(tmp), {}), (Path(tmp), "private_test"))

    def test_ambiguous_or_missing_needs_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "no split"):
                resolve_layout(Path(tmp), {})
            split(Path(tmp), "private_test")
            split(Path(tmp), "public_test")
            with self.assertRaisesRegex(ValueError, "LIFEMATE_SPLIT"):
                resolve_layout(Path(tmp), {})
            self.assertEqual(resolve_layout(Path(tmp), {"LIFEMATE_SPLIT": "public_test"}),
                             (Path(tmp), "public_test"))

    def test_infer_args_use_bundled_configs_and_partial_rows(self):
        args = infer_args(Path("/data"), "private_test", Path("/app/result/run"))
        self.assertEqual(args[:5], ["infer", "--data-root", str(Path("/data")), "--split", "private_test"])
        self.assertIn("--partial-rows", args)
        self.assertEqual(args[args.index("--budget-seconds") + 1], "30")
        self.assertNotIn("--resume", args)
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "journal.jsonl").write_text("{}", encoding="utf-8")
            self.assertIn("--resume", infer_args(Path("/data"), "private_test", Path(tmp)))

    def test_local_smoke_overrides_come_last(self):
        args = infer_args(Path("/data"), "train", Path("/x"), {"LIFEMATE_LLM_DTYPE": "float32",
                                                               "LIFEMATE_BUDGET_SECONDS": "3600"})
        self.assertEqual(args[-4:], ["--llm-dtype", "float32", "--budget-seconds", "3600"])


if __name__ == "__main__":
    unittest.main()
