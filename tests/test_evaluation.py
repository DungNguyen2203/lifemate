import unittest

from lifemate.evaluation import fuzzy_fields, match_count, score_sample, token_f1

CATALOG = {"apps": [{"id": "alarm", "tools": [
    {"name": "alarm.create", "parameters": {"properties": {
        "time": {"type": "string"}, "label": {"type": "string", "x-match": "fuzzy"}}}},
    {"name": "alarm.list", "parameters": {"properties": {}}}]}]}
FUZZY = fuzzy_fields(CATALOG)


def c(name, **arguments):
    return {"name": name, "arguments": arguments}


class TokenF1Tests(unittest.TestCase):
    def test_values(self):
        self.assertEqual(token_f1("Uống thuốc", "uống  THUỐC"), 1.0)
        self.assertAlmostEqual(token_f1("uống vitamin D", "uống vitamin"), 0.8)
        self.assertEqual(token_f1("a", "b"), 0.0)
        self.assertEqual(token_f1("", ""), 1.0)

    def test_nfc(self):
        self.assertEqual(token_f1("Vế", "Vế"), 1.0)


class MatchTests(unittest.TestCase):
    def test_exact_and_fuzzy_threshold_is_strict(self):
        gold = [c("alarm.create", time="07:00", label="uống vitamin D buổi sáng")]
        self.assertEqual(match_count(gold, [c("alarm.create", time="07:00", label="uống vitamin D buổi sáng")], FUZZY), 1)
        self.assertEqual(match_count(gold, [c("alarm.create", time="07:01", label="uống vitamin D buổi sáng")], FUZZY), 0)
        # 3 of 5 gold tokens, 3 of 3 predicted: F1 = 0.75 > 0.6
        self.assertEqual(match_count(gold, [c("alarm.create", time="07:00", label="uống vitamin D")], FUZZY), 1)
        # F1 exactly 0.6 must not match: 3/5 vs 3/5
        self.assertEqual(match_count([c("alarm.create", time="1", label="a b c d e")],
                                     [c("alarm.create", time="1", label="a b c x y")], FUZZY), 0)

    def test_argument_keys_must_agree(self):
        self.assertEqual(match_count([c("alarm.create", time="1")], [c("alarm.create", time="1", label="x")], FUZZY), 0)

    def test_one_to_one(self):
        gold = [c("alarm.list")]
        self.assertEqual(match_count(gold, [c("alarm.list"), c("alarm.list")], FUZZY), 1)
        self.assertEqual(match_count(gold * 2, [c("alarm.list")], FUZZY), 1)

    def test_order_does_not_matter_for_matching(self):
        gold = [c("alarm.list"), c("alarm.create", time="1")]
        self.assertEqual(match_count(gold, list(reversed(gold)), FUZZY), 2)


class ScoreTests(unittest.TestCase):
    def test_f1_when_hash_matches(self):
        gold = [c("alarm.list"), c("alarm.create", time="1"), c("alarm.create", time="2")]
        extra = gold + [c("alarm.list")]
        self.assertAlmostEqual(score_sample(gold, extra, "h", "h", FUZZY), 6 / 7)
        self.assertAlmostEqual(score_sample(gold, gold[:2], "h", "h", FUZZY), 0.8)

    def test_hash_mismatch_or_no_match_is_zero(self):
        gold = [c("alarm.list")]
        self.assertEqual(score_sample(gold, gold, "h", "other", FUZZY), 0.0)
        self.assertEqual(score_sample(gold, [c("alarm.create", time="1")], "h", "h", FUZZY), 0.0)

    def test_empty_gold(self):
        self.assertEqual(score_sample([], [], "h", "x", FUZZY), 1.0)
        self.assertEqual(score_sample([], [c("alarm.list")], "h", "h", FUZZY), 0.0)

    def test_unknown_reference_hash_is_rejected(self):
        with self.assertRaises(ValueError):
            score_sample([c("alarm.list")], [c("alarm.list")], "h", None, FUZZY)


if __name__ == "__main__":
    unittest.main()
