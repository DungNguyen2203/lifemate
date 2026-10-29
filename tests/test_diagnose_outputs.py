import json
import tempfile
import unittest
from pathlib import Path

from training.diagnose_outputs import diagnose, train_base_rates

ASK = {"name": "sys.ask_missing_info", "arguments": {"tool_name": "a.b", "params": ["x"]}}


def entry(sid, calls, events=(), status="ok"):
    return {"id": sid, "event": status, "status": status, "row": {"id": sid, "tool_calls": calls},
            "trace": {"events": list(events), "decisions": []}}


class DiagnoseTests(unittest.TestCase):  # §8.6 step 2 (#92): own outputs only, no labels
    def test_rates_from_a_journal(self):
        entries = [entry("p1", []), entry("p2", [{"name": "a.b", "arguments": {}}, ASK], ["rail_veto"]),
                   entry("p3", [{"name": "a.b", "arguments": {}}], ["done_false", "validate_rejected"]),
                   entry("p4", [{"name": "a.b", "arguments": {}}], status="error")]
        report = diagnose(entries)
        self.assertEqual(report["samples"], 4)
        self.assertEqual(report["zero_call_rate"], 0.25)
        self.assertEqual(report["ask_rate"], 0.25)
        self.assertEqual(report["samples_with_event"]["rail_veto"], 1)
        self.assertEqual(report["samples_with_event"]["done_false"], 1)
        self.assertEqual(report["status"], {"ok": 3, "error": 1})

    def test_train_base_rates_use_gold_labels_of_train_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "train"
            folder.mkdir()
            rows = [{"id": "a", "label": {"tool_calls": []}}, {"id": "b", "label": {"tool_calls": [ASK]}},
                    {"id": "c", "label": {"tool_calls": [{"name": "a.b", "arguments": {}}]}},
                    {"id": "d", "label": {"tool_calls": [{"name": "a.b", "arguments": {}}]}}]
            (folder / "train.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            self.assertEqual(train_base_rates(Path(tmp)), {"samples": 4, "zero_call_rate": 0.25, "ask_rate": 0.25})


if __name__ == "__main__":
    unittest.main()
