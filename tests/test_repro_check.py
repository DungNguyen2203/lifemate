import copy
import json
import tempfile
import unittest
from pathlib import Path

from lifemate.repro_check import compare

H1, H2 = "a" * 64, "b" * 64
OK = {"id": "s1", "status": "ok", "event": "ok",
      "row": {"id": "s1", "tool_calls": [{"name": "x.y", "arguments": {}}], "state_hash": H1}}
TIMEOUT = {"id": "s2", "status": "timeout", "event": "timeout", "partial": {"tool_calls": [], "state_hash": H2}}


class ReproCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def journal(self, name, fp, *entries):
        path = Path(self.tmp.name) / name
        lines = [{"fingerprint": fp}] + [e for x in entries for e in ({"id": x["id"], "event": "started"}, x)]
        path.write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
        return path

    def test_identical_runs_reproduce(self):
        report = compare(self.journal("a", "f", OK, TIMEOUT), self.journal("b", "f", OK, TIMEOUT))
        self.assertTrue(report["reproduced"])
        self.assertEqual(report["identical_samples"], 2)

    def test_hash_and_call_differences_reported_per_id(self):
        changed = copy.deepcopy(OK)
        changed["row"]["state_hash"] = H2
        changed["row"]["tool_calls"] = []
        report = compare(self.journal("a", "f", OK), self.journal("b", "f", changed))
        self.assertFalse(report["reproduced"])
        self.assertEqual({d["field"] for d in report["differences"]}, {"tool_calls", "state_hash"})

    def test_fingerprint_and_coverage(self):
        report = compare(self.journal("a", "f", OK, TIMEOUT), self.journal("b", "g", OK))
        self.assertFalse(report["same_fingerprint"])
        self.assertEqual(report["differences"], [{"id": "s2", "field": "coverage"}])

    def test_same_file_rejected(self):
        path = self.journal("a", "f", OK)
        with self.assertRaises(ValueError):
            compare(path, path)


if __name__ == "__main__":
    unittest.main()
