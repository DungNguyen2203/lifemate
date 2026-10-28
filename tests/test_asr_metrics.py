import tempfile
import unittest
from pathlib import Path

from lifemate.evaluate_asr import corpus_wer, edit_distance, load_train_gold, normalize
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


if __name__ == "__main__":
    unittest.main()
