import argparse
import json
import tempfile
import unittest
from pathlib import Path

import training.synth_data as synth_data
from training.generate_synth import make_taxonomy
from training.synth_data import STORE_CATEGORIES, load_domains


class FakeTeacher:
    def __init__(self):
        self.prompts = []

    def __call__(self, prompts):
        self.prompts += prompts
        return ['{"domains": ["Đặt lịch hẹn", "ghi chú"]}', "không phải JSON"][:len(prompts)] + \
            ['{"domains": ["đặt lịch hẹn ", "Nghe radio"]}'] * max(0, len(prompts) - 2)


class TaxonomyTests(unittest.TestCase):  # D1 (#65)
    def test_old_domain_list_is_gone(self):
        self.assertFalse(hasattr(synth_data, "DOMAINS"))

    def test_teacher_lists_per_store_category_dedupes_and_keeps_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = argparse.Namespace(out=Path(tmp), teacher="/models/teacher/snapshots/abc", seed=7,
                                      temperature=0.8, batch=16, per_category=5)
            teacher = FakeTeacher()
            make_taxonomy(args, teacher)
            self.assertEqual(len(teacher.prompts), len(STORE_CATEGORIES))
            data = json.loads((Path(tmp) / "taxonomy.json").read_text(encoding="utf-8"))
            self.assertEqual([d["name"] for d in data["domains"]], ["đặt lịch hẹn", "ghi chú", "nghe radio"])
            self.assertEqual((data["model"], data["seed"]), ("/models/teacher/snapshots/abc", 7))
            self.assertIn("{category}", data["prompt_template"])
            self.assertEqual(len(data["rejected"]), 1)
            self.assertEqual(load_domains(Path(tmp) / "taxonomy.json"), ("đặt lịch hẹn", "ghi chú", "nghe radio"))
            with self.assertRaises(FileExistsError):
                make_taxonomy(args, FakeTeacher())

    def test_empty_taxonomy_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "t.json"
            path.write_text(json.dumps({"domains": []}), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_domains(path)


if __name__ == "__main__":
    unittest.main()
