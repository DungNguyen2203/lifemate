import unittest

from training.check_itn import check

SPECS = {"pay.send": {"amount": {"type": "number"}, "at": {"type": "string", "format": "date-time"}}}


def record(text, args, results=({"ok": True},)):
    return {"id": "r", "audio_text": text, "history": [],
            "context": {"current_time": "2026-10-01T10:00:00+07:00"},
            "label": {"tool_calls": [{"name": "pay.send", "arguments": args}], "tool_results": list(results)}}


class CheckItnTests(unittest.TestCase):  # R5 (#82)
    def test_spoken_money_and_times_count_and_result_values_are_apart(self):
        report, misses = check([
            record("chuyển hai trăm lúc tám giờ tối mai", {"amount": 200000, "at": "2026-10-02T20:00:00+07:00"}),
            record("chuyển đúng tiền điện", {"amount": 845000}, [{"ok": True, "bills": [{"amount": 845000}]}]),
        ], SPECS)
        self.assertEqual(report["number"], {"derivable": 1, "of": 1, "rate": 1.0})
        self.assertEqual(report["date-time"]["derivable"], 1)
        self.assertEqual(report["number/from_results"]["derivable"], 0)
        self.assertEqual([m["gold"] for m in misses], [845000])


if __name__ == "__main__":
    unittest.main()
