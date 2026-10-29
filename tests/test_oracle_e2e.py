import unittest

from training.oracle_e2e import gold_texts
from tests.helpers import record_fixture


class OracleTests(unittest.TestCase):
    def test_gold_texts_cover_final_and_history_clips(self):
        item = record_fixture()
        texts = gold_texts([item])
        self.assertEqual(texts[item["audio"]], item["audio_text"])
        for turn in item["history"]:
            if turn["role"] == "user":
                self.assertEqual(texts[turn["audio"]], turn["audio_text"])


if __name__ == "__main__":
    unittest.main()
