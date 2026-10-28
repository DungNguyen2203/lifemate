import json
import tempfile
import unittest
from pathlib import Path

from lifemate.checkpoint import Journal, fingerprint, sdk_digest


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "journal.jsonl"
        self.fp = fingerprint({"llm": "rev1", "split": "train"})

    def test_new_journal_refuses_existing_file_without_resume(self):
        Journal(self.path, self.fp, resume=False)
        with self.assertRaises(FileExistsError):
            Journal(self.path, self.fp, resume=False)
        with self.assertRaises(FileNotFoundError):
            Journal(Path(self.tmp.name) / "none.jsonl", self.fp, resume=True)

    def test_resume_skips_done_and_never_retries_inflight(self):
        journal = Journal(self.path, self.fp, resume=False)
        journal.start("a")
        journal.finish({"id": "a", "status": "ok", "row": {"id": "a"}})
        journal.start("b")
        journal.finish({"id": "b", "status": "timeout"})
        journal.start("c")  # crash here: no terminal line
        resumed = Journal(self.path, self.fp, resume=True)
        self.assertEqual(set(resumed.done), {"a", "b"})
        self.assertEqual(resumed.lost, {"c"})
        self.assertEqual([i for i in "abcd" if resumed.should_run(i)], ["d"])
        with self.assertRaises(RuntimeError):
            resumed.start("c")

    def test_fingerprint_mismatch_refused(self):
        Journal(self.path, self.fp, resume=False)
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            Journal(self.path, fingerprint({"llm": "rev2", "split": "train"}), resume=True)

    def test_fingerprint_is_order_independent(self):
        self.assertEqual(fingerprint({"a": 1, "b": 2}), fingerprint({"b": 2, "a": 1}))

    def test_started_line_is_durable_before_return(self):
        journal = Journal(self.path, self.fp, resume=False)
        journal.start("x")
        lines = [json.loads(x) for x in self.path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(lines[-1], {"id": "x", "event": "started"})

    def test_sdk_digest_changes_with_code(self):
        sdk = Path(self.tmp.name) / "sdk"
        sdk.mkdir()
        (sdk / "a.py").write_text("x = 1", encoding="utf-8")
        before = sdk_digest(sdk)
        (sdk / "a.py").write_text("x = 2", encoding="utf-8")
        self.assertNotEqual(before, sdk_digest(sdk))


if __name__ == "__main__":
    unittest.main()
