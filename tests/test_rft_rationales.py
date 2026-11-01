import unittest

from training.rft_rationales import collect


class CollectTests(unittest.TestCase):
    def test_first_full_score_episode_with_rationales_wins(self):
        runs = [
            ({"a": 0.5, "b": 1.0, "c": 1.0}, {"a": {"0": "a1"}, "b": {"0": "b1", "1": "b1s1"}, "c": {}}),
            ({"a": 1.0, "b": 1.0, "c": 1.0}, {"a": {"0": "a2"}, "b": {"0": "b2"}, "c": {"0": "c2"}}),
        ]
        self.assertEqual(collect(runs), {"b#0": "b1", "b#1": "b1s1", "a#0": "a2", "c#0": "c2"})

    def test_no_full_score_no_rationale(self):
        self.assertEqual(collect([({"a": 0.99}, {"a": {"0": "x"}})]), {})


if __name__ == "__main__":
    unittest.main()
