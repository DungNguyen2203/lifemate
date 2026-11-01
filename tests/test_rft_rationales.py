import unittest

from training.rft_rationales import collect

GOLD = {"a": ["x.list", "x.set"], "b": ["x.list"], "c": ["x.set"]}


def trace(rationales, *names):
    return {"rationales": rationales, "names": list(names)}


class CollectTests(unittest.TestCase):
    def test_first_full_score_episode_with_rationales_wins(self):
        runs = [
            ({"a": 0.5, "b": 1.0, "c": 1.0}, {"a": trace({"0": "a1"}, "x.list", "x.set"),
                                              "b": trace({"0": "b1"}, "x.list"), "c": trace({}, "x.set")}),
            ({"a": 1.0, "b": 1.0, "c": 1.0}, {"a": trace({"0": "a2", "1": "a2s1"}, "x.list", "x.set"),
                                              "b": trace({"0": "b2"}, "x.list"), "c": trace({"0": "c2"}, "x.set")}),
        ]
        self.assertEqual(collect(runs, GOLD), {"b#0": "b1", "a#0": "a2", "a#1": "a2s1", "c#0": "c2"})

    def test_no_full_score_no_rationale(self):
        self.assertEqual(collect([({"b": 0.99}, {"b": trace({"0": "x"}, "x.list")})], GOLD), {})

    def test_steps_must_line_up_with_gold_calls(self):  # rationale k is trained on gold call k
        reordered = trace({"0": "r"}, "x.set", "x.list")  # order-free matching can still score 1.0
        vetoed = trace({"0": "v", "1": "v1"}, "x.list", "x.list", "x.set")  # a rail veto / cached read adds a step
        self.assertEqual(collect([({"a": 1.0}, {"a": reordered})], GOLD), {})
        self.assertEqual(collect([({"a": 1.0}, {"a": vetoed})], GOLD), {})


if __name__ == "__main__":
    unittest.main()
