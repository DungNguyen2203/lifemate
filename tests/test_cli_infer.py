import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import make_dataset

ROOT = Path(__file__).resolve().parents[1]


class CliInferPreflightTests(unittest.TestCase):
    """Failures that must surface before any model load or ToolEnv; real runs are opt-in elsewhere."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        make_dataset(self.root)

    def infer(self, *extra):
        env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONUTF8="1")
        args = ["infer", "--data-root", self.root, "--split", "train", "--out", self.root / "run",
                "--asr-config", ROOT / "configs/asr-model.example.json",
                "--llm-config", ROOT / "configs/llm-model.example.json", *extra]
        return subprocess.run([sys.executable, "-m", "lifemate", *map(str, args)], cwd=self.root, env=env,
                              capture_output=True, text=True, encoding="utf-8", timeout=60)

    def assert_preflight_failure(self, process, message):
        self.assertEqual(process.returncode, 1, process.stdout)
        self.assertIn(message, process.stderr)
        self.assertFalse((self.root / "run").exists())

    def test_unknown_id(self):
        self.assert_preflight_failure(self.infer("--ids", "invented_1,nope"), "not in split")

    def test_missing_model_config(self):
        process = self.infer("--llm-config", self.root / "missing.json")
        self.assert_preflight_failure(process, "missing.json")

    def test_bad_budget(self):
        self.assert_preflight_failure(self.infer("--budget-seconds", "0"), "positive")

    def test_missing_sdk(self):
        self.assert_preflight_failure(self.infer(), "SDK")

    def test_help_lists_infer_flags(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
        out = subprocess.run([sys.executable, "-m", "lifemate", "infer", "--help"], env=env,
                             capture_output=True, text=True, timeout=30).stdout
        for flag in ("--asr-config", "--llm-config", "--budget-seconds", "--resume", "--ids"):
            self.assertIn(flag, out)


if __name__ == "__main__":
    unittest.main()
