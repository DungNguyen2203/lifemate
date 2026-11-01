import unittest

from training.ensemble_runs import summary


class EnsembleRunsTests(unittest.TestCase):  # v5 T0
    def test_vote_oracle_pass_at_k(self):
        a, b = '[{"name": "x"}]', '[{"name": "y"}]'
        runs = [({"s1": 1.0, "s2": 0.5}, {"s1": a, "s2": a}),
                ({"s1": 0.0, "s2": 0.0}, {"s1": b, "s2": b}),
                ({"s1": 1.0, "s2": 0.0}, {"s1": a, "s2": b})]
        got = summary(runs)  # vote: s1 -> a (1.0), s2 -> b (0.0)
        self.assertEqual((got["vote"], got["oracle"], got["pass_at_k"]), (50.0, 75.0, 50.0))
        self.assertEqual(got["single_mean"], 41.67)
        self.assertEqual((got["all_agree"], got["all_zero"]), (0, 0))


if __name__ == "__main__":
    unittest.main()
