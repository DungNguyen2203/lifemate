import unittest

from training.train_asr import asr_pairs
from tests.helpers import record_fixture


def records():
    a = record_fixture()
    a["id"], a["audio"], a["audio_text"] = "a", "audio/a/latest.wav", "a final"
    a["history"][0].update(audio="audio/a/earlier.wav", audio_text="a earlier")
    b = record_fixture()
    b["id"], b["audio"], b["audio_text"] = "b", "audio/b/latest.wav", "b final"
    b["history"][0].update(audio="audio/b/earlier.wav", audio_text="b earlier")
    return [a, b]


class AsrTrainingDataTests(unittest.TestCase):
    def test_final_and_history_turns_of_train_ids_only(self):
        pairs = asr_pairs(records(), train_ids={"a"}, dev_ids={"b"})
        self.assertEqual(pairs, [("audio/a/latest.wav", "a final"), ("audio/a/earlier.wav", "a earlier")])

    def test_dev_audio_never_trains_even_if_shared_with_train_record(self):
        rows = records()
        rows[0]["history"][0]["audio"] = "audio/b/earlier.wav"  # train record reusing a dev history clip
        pairs = asr_pairs(rows, train_ids={"a"}, dev_ids={"b"})
        self.assertNotIn("audio/b/earlier.wav", [p for p, _ in pairs])
        self.assertTrue(all(not p.startswith("audio/b/") for p, _ in pairs))

    def test_overlapping_splits_rejected(self):
        with self.assertRaises(ValueError):
            asr_pairs(records(), train_ids={"a", "b"}, dev_ids={"b"})

    def test_duplicate_clip_kept_once_and_empty_text_rejected(self):
        rows = records()
        rows[0]["history"][0]["audio"] = rows[0]["audio"]
        rows[0]["history"][0]["audio_text"] = rows[0]["audio_text"]
        self.assertEqual(len(asr_pairs(rows, train_ids={"a"}, dev_ids=set())), 1)
        rows[0]["audio_text"] = " "
        with self.assertRaises(ValueError):
            asr_pairs(rows, train_ids={"a"}, dev_ids=set())


if __name__ == "__main__":
    unittest.main()
