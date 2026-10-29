import tempfile
import unittest
from pathlib import Path

import json

from lifemate.evaluate_asr import (corpus_wer, edit_distance, entity_error, entity_report, load_train_gold, main,
                                   normalize)
from tests.helpers import make_dataset, record_fixture


class NormalizeTests(unittest.TestCase):
    def test_nfc_lowercase_and_punctuation(self):
        decomposed = "Vế"  # "Vế" in NFD
        self.assertEqual(normalize(f"{decomposed}, Sếp Dũng; 7:30!"), ["vế", "sếp", "dũng", "7", "30"])
        self.assertEqual(normalize("  "), [])


class WerTests(unittest.TestCase):
    def test_known_edit_distances(self):
        self.assertEqual(edit_distance(list("abc"), list("abc")), 0)
        self.assertEqual(edit_distance(["a", "b", "c"], ["a", "x", "c"]), 1)
        self.assertEqual(edit_distance(["a", "b"], []), 2)
        self.assertEqual(edit_distance([], ["a"]), 1)
        self.assertEqual(edit_distance(["a", "b", "c", "d"], ["b", "c", "d", "e"]), 2)

    def test_corpus_wer_pools_errors(self):
        pairs = [("nhắn sếp dũng", "nhắn xếp dũng"), ("bật đèn", "bật đèn bếp")]
        self.assertEqual(corpus_wer(pairs), {"errors": 2, "reference_words": 5, "wer": 0.4})

    def test_corpus_wer_rejects_empty_reference_corpus(self):
        with self.assertRaises(ValueError):
            corpus_wer([("", "x")])


class TrainGoldTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_reads_only_requested_train_ids(self):
        make_dataset(self.root)
        gold = load_train_gold(self.root, ["invented_1"])
        self.assertEqual(gold, {"invented_1": record_fixture()["audio_text"]})

    def test_missing_id_is_an_error(self):
        make_dataset(self.root)
        with self.assertRaisesRegex(ValueError, "missing"):
            load_train_gold(self.root, ["invented_1", "nope"])

    def test_never_reads_other_splits(self):
        make_dataset(self.root, split="public_test")
        with self.assertRaises(FileNotFoundError):
            load_train_gold(self.root, ["invented_1"])
        self.assertNotIn("split", load_train_gold.__code__.co_varnames)


class EntityTests(unittest.TestCase):  # A3 (#71)
    CALLS = [{"name": "msg.send", "arguments": {"to": "Sếp Dũng", "body": "trễ", "id": "contact_7"}}]
    FUZZY = {"msg.send": {"body"}}

    def test_missing_exact_value_is_an_error_fuzzy_and_unspoken_values_are_not(self):
        ref = "Nhắn cho Sếp Dũng là trễ"
        self.assertTrue(entity_error(ref, "nhắn cho xếp dũng là trễ", self.CALLS, self.FUZZY))
        self.assertFalse(entity_error(ref, "nhắn cho sếp dũng, là chậm", self.CALLS, self.FUZZY))

    def test_changed_action_verb_is_an_error(self):
        self.assertTrue(entity_error("bật đèn bếp", "tắt đèn bếp", [], {}))
        self.assertFalse(entity_error("bật đèn bếp", "bật đèn bết", [], {}))
        self.assertFalse(entity_error("huỷ hẹn, xoá lịch", "hủy hẹn xóa lịch", [], {}))  # old/new tone placement

    def test_spoken_numbers_and_times_count_once_r5_reads_them(self):
        from datetime import datetime
        calls = [{"name": "pay.send", "arguments": {"amount": 200000, "at": "2026-10-02T20:00:00+07:00"}}]
        now = datetime.fromisoformat("2026-10-01T10:00:00+07:00")
        ref = "chuyển hai trăm nghìn lúc tám giờ tối mai"
        self.assertFalse(entity_error(ref, "chuyển 200 nghìn lúc tám giờ tối mai", calls, {}, now))
        self.assertTrue(entity_error(ref, "chuyển hai trăm nghìn lúc tám giờ sáng mai", calls, {}, now))
        self.assertTrue(entity_error(ref, "chuyển hai năm nghìn lúc tám giờ tối mai", calls, {}, now))
        self.assertFalse(entity_error(ref, "chuyển hai trăm nghìn lúc tám giờ sáng mai", calls, {}))  # no time
        money = [{"name": "pay.send", "arguments": {"amount": 300000}}]
        self.assertTrue(entity_error("chuyển ba trăm nhé", "chuyển ba chăm nhé", money, {}))  # "ba trăm" = 300k

    def test_report_rates_and_cer(self):
        rows = [("Nhắn cho Sếp Dũng là trễ", "nhắn cho xếp dũng là trễ", self.CALLS),
                ("bật đèn", "bật đèn", [])]
        report = entity_report(rows, self.FUZZY)
        self.assertEqual(report["entity_errors"], 1)
        self.assertEqual(report["entity_error_rate"], 0.5)
        self.assertEqual(report["samples_with_entities"], 2)
        self.assertEqual(report["cer"], round(1 / (len("nhắn cho sếp dũng là trễ") + len("bật đèn")), 4))

    def test_cli_rescores_existing_hypotheses_without_asr(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_dataset(root / "data")
            (root / "split.json").write_text(json.dumps({"dev": ["invented_1"]}), encoding="utf-8")
            (root / "hyp.jsonl").write_text(json.dumps({"id": "invented_1", "hyp": "train transcript must leak"})
                                            + "\n", encoding="utf-8")
            self.assertEqual(main(["--data-root", str(root / "data"), "--split-file", str(root / "split.json"),
                                   "--hypotheses", str(root / "hyp.jsonl"), "--entity", "--out",
                                   str(root / "out")]), 0)
            summary = json.loads((root / "out" / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["errors"], 1)
            self.assertEqual(summary["entity"]["entity_error_rate"], 0.0)


if __name__ == "__main__":
    unittest.main()
