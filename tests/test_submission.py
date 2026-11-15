import json
import tempfile
import unittest
from pathlib import Path


def row(sample_id="invented_1"):
    return {"id": sample_id, "tool_calls": [], "state_hash": "a" * 64}


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root / "result/submission.jsonl"

    def test_round_trip_utf8_one_line_per_sample_and_coverage(self):
        from lifemate.submission import validate_submission, write_submission
        rows = [row(), row("invented_2")]
        rows[0]["tool_calls"] = [{"name": "lamp.set", "arguments": {"note": "đèn phòng khách"}}]
        write_submission(self.path, rows)
        self.assertIn("đèn phòng khách", self.path.read_text(encoding="utf-8"))
        self.assertEqual(len(self.path.read_text(encoding="utf-8").splitlines()), 2)
        self.assertEqual(validate_submission(self.path, ["invented_2", "invented_1"]), rows)

    def test_organizer_time_field_in_ms_is_accepted_but_nothing_else(self):
        from lifemate.submission import validate_submission, write_submission
        write_submission(self.path, [dict(row(), time=8457)])
        self.assertEqual(validate_submission(self.path, ["invented_1"])[0]["time"], 8457)
        for bad in ("8", -1, 1.5, True):
            with self.subTest(time=bad), self.assertRaises(ValueError):
                write_submission(self.root / f"bad_{bad}.jsonl", [dict(row(), time=bad)])

    def test_existing_file_not_overwritten(self):
        from lifemate.submission import write_submission
        self.path.parent.mkdir()
        self.path.write_text("keep me", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            write_submission(self.path, [row()])
        self.assertEqual(self.path.read_text(encoding="utf-8"), "keep me")

    def test_output_not_allowed_in_dataset_or_environment(self):
        from lifemate.submission import write_submission
        for target, forbidden in ((self.root / "dataset/output.jsonl", self.root / "dataset"),
                                  (self.root / "train_environment/out.jsonl", None)):
            with self.subTest(target=target), self.assertRaises(ValueError):
                write_submission(target, [row()], forbidden_root=forbidden)
            self.assertFalse(target.exists())

    def test_invalid_row_rejected_before_file_creation(self):
        from lifemate.submission import write_submission
        bad_rows = [dict(row(), state_hash="short"), dict(row(), tool_calls={}),
                    dict(row(), tool_calls=[{"name": "lamp.set", "arguments": []}]),
                    dict(row(), tool_calls=[{"name": "lamp.set", "arguments": {"x": float("nan")}}]),
                    dict(row(), id=""), dict(row(), extra="not a submission field")]
        for item in bad_rows:
            with self.subTest(item=item), self.assertRaises(ValueError):
                write_submission(self.path, [item])
            self.assertFalse(self.path.exists())

    def test_nested_nonstring_keys_and_python_only_values_rejected(self):
        from lifemate.submission import write_submission
        for index, args in enumerate(({"nested": {1: "first", "1": "collision"}}, {"nested": (1, 2)})):
            with self.subTest(args=args):
                path = self.root / f"invalid-{index}.jsonl"
                item = row()
                item["tool_calls"] = [{"name": "lamp.set", "arguments": args}]
                with self.assertRaisesRegex(ValueError, "JSON"):
                    write_submission(path, [item])
                self.assertFalse(path.exists())

    def test_duplicate_ids_rejected(self):
        from lifemate.submission import write_submission
        with self.assertRaisesRegex(ValueError, "duplicate"):
            write_submission(self.path, [row(), row()])
        self.assertFalse(self.path.exists())

    def test_missing_extra_ids_rejected(self):
        from lifemate.submission import validate_submission, write_submission
        write_submission(self.path, [row()])
        for expected in (["invented_1", "invented_2"], ["different"]):
            with self.subTest(expected=expected), self.assertRaisesRegex(ValueError, "coverage"):
                validate_submission(self.path, expected)

    def test_duplicate_keys_nonfinite_and_blank_lines_rejected(self):
        from lifemate.submission import validate_submission
        self.path.parent.mkdir()
        bodies = ['{"id":"one","id":"two","tool_calls":[],"state_hash":"' + "a"*64 + '"}\n',
                  json.dumps(row()) + "\n\n", json.dumps(row()) + "\nNaN\n"]
        for body in bodies:
            self.path.write_text(body, encoding="utf-8")
            with self.subTest(body=body), self.assertRaises(ValueError):
                validate_submission(self.path, ["invented_1"])

    def test_validator_cannot_read_environment_file(self):
        from lifemate.submission import validate_submission
        with self.assertRaises(ValueError):
            validate_submission(self.root / "train_environment/anything.jsonl", [])


if __name__ == "__main__":
    unittest.main()
