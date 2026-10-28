import unittest

from training.analyze_errors import classify


def call(name, **arguments):
    return {"name": name, "arguments": arguments}


class ClassifyTests(unittest.TestCase):
    def test_identical_is_clean(self):
        self.assertEqual(classify([call("a.x", id="1")], [call("a.x", id="1")]), [])

    def test_extra_and_time_value(self):
        gold = [call("fit.log", minutes=35, date="2026-10-01")]
        pred = [call("fit.log", minutes=35, date="2026-10-02", time="08:00")]
        self.assertEqual(classify(gold, pred), ["extra_args", "time_value"])

    def test_ask_missing_and_empty_cases(self):
        self.assertEqual(classify([], [call("a.x")]), ["acted_when_gold_empty", "tool_set_differs"])
        self.assertIn("ask_missing_mismatch", classify([call("sys.ask_missing_info")], [call("a.x")]))
        self.assertIn("no_call_when_gold_acts", classify([call("a.x")], []))

    def test_order_only(self):
        self.assertEqual(classify([call("a.x"), call("b.y")], [call("b.y"), call("a.x")]), ["order_differs"])


if __name__ == "__main__":
    unittest.main()
