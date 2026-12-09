import json
import tempfile
import unittest
from pathlib import Path

from training.check_eval_ids import main


class CheckEvalIdsTests(unittest.TestCase):
    def test_blocks_eval_ids_the_planner_trained_on_also_through_wise_ft(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "data").mkdir()
            (root / "data" / "persona.json").write_text(json.dumps({"train": ["a", "b"], "dev": ["c"]}))
            (root / "data" / "fold.json").write_text(json.dumps({"train": ["a"], "dev": ["b", "c"]}))
            for name, split in (("ok", "fold"), ("bad", "persona")):
                (root / name).mkdir()
                (root / name / "train_log.jsonl").write_text(json.dumps({"split_file": f"../data/{split}.json"}) + "\n")
            (root / "wise" / "merged").mkdir(parents=True)
            (root / "wise" / "merged" / "wise_ft.json").write_text(json.dumps({"adapters": [str(root / "bad" / "adapter")]}))
            run = lambda llm: main(["--llm-run", str(root / llm), "--ids", str(root / "data" / "fold.json"),  # noqa: E731
                                    "--src", str(root / "src")])
            self.assertEqual(run("ok"), 0)
            self.assertEqual(run("bad"), 2)
            self.assertEqual(run("wise"), 2)


class DpoRunTests(unittest.TestCase):  # 31/10 audit: a DPO run has no train_log.jsonl of its own
    def test_a_dpo_run_is_checked_against_its_sft_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "data").mkdir()
            (root / "data" / "persona.json").write_text(json.dumps({"train": ["a", "b"], "dev": ["c"]}))
            (root / "data" / "fold.json").write_text(json.dumps({"train": ["a"], "dev": ["b", "c"]}))
            for name, split in (("sft_fold", "fold"), ("sft_persona", "persona")):
                (root / name / "merged").mkdir(parents=True)
                (root / name / "train_log.jsonl").write_text(json.dumps({"split_file": f"../data/{split}.json"}) + "\n")
                (root / f"dpo_{name}").mkdir()
                (root / f"dpo_{name}" / "dpo.json").write_text(json.dumps({"sft_base": str(root / name / "merged")}))
            run = lambda llm: main(["--llm-run", str(root / llm), "--ids", str(root / "data" / "fold.json"),  # noqa: E731
                                    "--src", str(root / "src")])
            self.assertEqual(run("dpo_sft_fold"), 0)
            self.assertEqual(run("dpo_sft_persona"), 2)


if __name__ == "__main__":
    unittest.main()
