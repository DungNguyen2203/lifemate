import copy
import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import catalog_fixture, make_dataset, record_fixture


class DatasetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.folder = make_dataset(self.root)

    def load(self):
        from lifemate.data import Dataset
        return Dataset(self.root, "train").load_samples()

    def test_strips_training_targets_and_transcripts_preserves_history(self):
        sample = self.load()[0]
        self.assertEqual(sample.id, "invented_1")
        self.assertEqual(sample.audio, (self.folder / "audio/invented_1/latest.wav").resolve())
        self.assertEqual([x["role"] for x in sample.history], ["user", "assistant"])
        self.assertNotIn("audio_text", sample.history[0])
        self.assertNotIn("SECRET", repr(sample))
        self.assertNotIn("TRAIN TRANSCRIPT", repr(sample))
        self.assertNotIn("label", sample.__dict__)
        self.assertEqual(sample.history[1]["tool_calls"][0]["arguments"], {"id": "old"})

    def test_duplicate_ids_rejected_before_inference(self):
        make_dataset(self.root, rows=[record_fixture(), record_fixture()])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.load()

    def test_bad_split_rejected(self):
        from lifemate.data import Dataset
        for split in ("../train", "train_environment", "", "invented"):
            with self.subTest(split=split), self.assertRaises(ValueError):
                Dataset(self.root, split)

    def test_audio_traversal_and_environment_paths_rejected(self):
        manifest = self.folder / "train.jsonl"
        for rel in ("../outside.wav", "train_environment/id/state.json", "audio/../../private.wav"):
            item = record_fixture()
            item["audio"] = rel
            manifest.write_text(json.dumps(item) + "\n", encoding="utf-8")
            with self.subTest(rel=rel), self.assertRaises(ValueError):
                self.load()

    def test_missing_audio_rejected(self):
        (self.folder / "audio/invented_1/earlier.wav").unlink()
        with self.assertRaisesRegex(ValueError, "audio"):
            self.load()

    def test_symlink_escape_rejected(self):
        target = self.root / "outside.wav"
        target.write_bytes(b"outside")
        link = self.folder / "audio/link.wav"
        try:
            link.symlink_to(target)
        except OSError:
            self.skipTest("Creating symlinks is not permitted on this host")
        item = record_fixture()
        item["audio"] = "audio/link.wav"
        (self.folder / "train.jsonl").write_text(json.dumps(item), encoding="utf-8")
        with self.assertRaises(ValueError):
            self.load()

    def test_invalid_json_reports_line_without_dumping_record(self):
        (self.folder / "train.jsonl").write_text('{"secret": bad}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "line 1") as err:
            self.load()
        self.assertNotIn("secret", str(err.exception))

    def test_catalog_loading(self):
        from lifemate.data import Dataset
        self.assertEqual(Dataset(self.root, "train").load_catalog()["schema_version"], "demo-1")


class CatalogTests(unittest.TestCase):
    def test_installed_tool_names_not_all_tools_of_installed_app(self):
        from lifemate.catalog import tools_for_sample
        result = tools_for_sample(catalog_fixture(), record_fixture()["context"])
        self.assertEqual([x["name"] for x in result], ["lamp.list", "lamp.set", "sys.ask_missing_info"])
        self.assertEqual(result[1]["parameters"]["properties"]["id"]["x-ref"], "lamp.devices")
        self.assertEqual(result[1]["parameters"]["x-one-of"], [["id"]])

    def test_catalog_return_is_independent_and_supports_unseen_schema(self):
        from lifemate.catalog import tools_for_sample
        cat = catalog_fixture()
        result = tools_for_sample(cat, record_fixture()["context"])
        result[1]["parameters"]["required"].clear()
        self.assertEqual(cat["apps"][0]["tools"][1]["parameters"]["required"], ["id"])

    def test_unknown_or_wrong_app_tool_rejected(self):
        from lifemate.catalog import tools_for_sample
        for tools in (["unknown.read"], ["sys.ask_missing_info"]):
            context = copy.deepcopy(record_fixture()["context"])
            context["installed_apps"] = {"lamp": {"tools": tools}}
            with self.assertRaises(ValueError):
                tools_for_sample(catalog_fixture(), context)

    def test_sys_available_with_no_installed_apps(self):
        from lifemate.catalog import tools_for_sample
        self.assertEqual([t["name"] for t in tools_for_sample(catalog_fixture(), {"installed_apps": {}})],
                         ["sys.ask_missing_info"])


if __name__ == "__main__":
    unittest.main()
