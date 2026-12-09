import unittest
from pathlib import Path

HPC = Path(__file__).resolve().parents[1] / "hpc"
BACKSLASH_N = "\\" + "n"  # the two characters backslash, n


class SbatchScriptTests(unittest.TestCase):
    def test_no_literal_backslash_n_in_commands(self):
        # e1baca7 (#56) wrote a literal backslash-n instead of a line continuation; python saw an extra
        # argument "n" and every e2e job submitted afterwards failed in one second (7117, found 29/10).
        for path in HPC.glob("*.sbatch"):
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                self.assertNotIn(f" {BACKSLASH_N} ", line, f"{path.name}:{number}")

    def test_no_rails_flag_reaches_infer(self):
        lines = (HPC / "e2e_dev.sbatch").read_text(encoding="utf-8").splitlines()
        index = next(i for i, line in enumerate(lines) if "--partial-rows" in line and "lifemate" not in line)
        self.assertTrue(lines[index].rstrip().endswith("--partial-rows \\"))
        self.assertEqual(lines[index + 1].strip(), "${NO_RAILS:+--no-rails}")

    def test_qwen35_jobs_keep_the_fla_path_from_env_sh(self):
        # 30/10: planner_train.sbatch reset PYTHONPATH after env.sh, so LIFEMATE_FLA_TRAIN never reached
        # training (7727/7729/7731 ran the 1.57x slower torch fallback).
        # 31/10: planner_pair.sbatch had the same reset (#173), so both runs of a pair job lost fla.
        for name in ("planner_train.sbatch", "e2e_dev.sbatch", "public_run.sbatch", "planner_pair.sbatch",
                     "dpo_pairs.sbatch"):
            text = (HPC / name).read_text(encoding="utf-8")
            self.assertIn("PYTHONPATH=$PWD/src/src${PYTHONPATH:+:$PYTHONPATH}", text, name)

    def test_public_run_takes_the_split_for_infer_and_validate(self):
        # #405: the same job runs private_test; SPLIT already means a split json in planner_train.sbatch.
        text = (HPC / "public_run.sbatch").read_text(encoding="utf-8")
        self.assertIn("split=${DATA_SPLIT:-public_test}", text)
        self.assertEqual(text.count('--split "$split"'), 2)
        self.assertNotIn("--split public_test", text)


if __name__ == "__main__":
    unittest.main()
