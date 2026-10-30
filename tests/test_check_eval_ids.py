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


if __name__ == "__main__":
    unittest.main()
