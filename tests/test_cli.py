import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import make_dataset
from tests.test_submission import row


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def cli(self, *args):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
        env["PYTHONUTF8"] = "1"
        return subprocess.run([sys.executable, "-m", "lifemate", *map(str, args)],
                              cwd=self.root, env=env, capture_output=True, text=True,
                              encoding="utf-8", timeout=30)

    def test_demo_three_cases_no_dataset_or_models(self):
        output = self.root / "result/demo.jsonl"
        process = self.cli("demo", "--output", output)
        self.assertEqual(process.returncode, 0, process.stderr)
        status = json.loads(process.stdout)
        self.assertEqual(status["mode"], "simulated-demo")
        rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([r["id"] for r in rows], ["demo_action", "demo_missing", "demo_no_action"])
        self.assertEqual([c["name"] for c in rows[0]["tool_calls"]], ["lamp.list", "lamp.set"])
        self.assertEqual(rows[1]["tool_calls"][0]["name"], "sys.ask_missing_info")
        self.assertEqual(rows[2]["tool_calls"], [])
        self.assertNotEqual(rows[0]["state_hash"], rows[2]["state_hash"])

    def test_demo_refuses_overwrite_with_nonzero_exit(self):
        output = self.root / "keep.jsonl"
        output.write_text("keep", encoding="utf-8")
        process = self.cli("demo", "--output", output)
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("exist", process.stderr.lower())
        self.assertEqual(output.read_text(encoding="utf-8"), "keep")

    def test_inspect_only_reports_metadata(self):
        make_dataset(self.root / "dataset")
        process = self.cli("inspect", "--data-root", self.root / "dataset", "--split", "train")
        self.assertEqual(process.returncode, 0, process.stderr)
        data = json.loads(process.stdout)
        self.assertEqual(data["samples"], 1)
        self.assertEqual(data["catalog_tools"], 4)
        self.assertNotIn("SECRET", process.stdout)
        self.assertNotIn("TRAIN TRANSCRIPT", process.stdout)

    def test_validate_format_and_coverage_not_official_score(self):
        make_dataset(self.root / "dataset")
        output = self.root / "valid.jsonl"
        output.write_text(json.dumps(row()) + "\n", encoding="utf-8")
        process = self.cli("validate", "--data-root", self.root / "dataset", "--split", "train",
                           "--submission", output)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(json.loads(process.stdout)["validation"], "format-and-id-coverage-only")
        output.write_text(json.dumps(row("missing")) + "\n", encoding="utf-8")
        process = self.cli("validate", "--data-root", self.root / "dataset", "--split", "train",
                           "--submission", output)
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("coverage", process.stderr)

    def test_help(self):
        process = self.cli("--help")
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertIn("inspect", process.stdout)


if __name__ == "__main__":
    unittest.main()
