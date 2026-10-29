import json
import tempfile
import unittest
from pathlib import Path

from lifemate.batch import Pipeline, run_batch
from lifemate.contracts import ToolCall
from lifemate.inference import InferenceConfig
from tests.helpers import MemoryEnvironment, catalog_fixture, make_dataset, record_fixture
from tests.test_agent import TextFixture


class ByIdPlanner:
    """Sample 'boom' makes the planner fail; others call one tool then stop."""

    def next_call(self, request, tools, observations):
        if request.sample_id == "boom":
            raise ValueError("model output broke the contract")
        return None if observations else ToolCall("lamp.set", {"id": request.sample_id})


class BatchTests(unittest.TestCase):
    def setUp(self):
        from lifemate.data import Dataset
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        rows = []
        for sid in ("s1", "boom", "s3"):
            row = record_fixture()
            row["id"] = sid
            rows.append(row)
        make_dataset(root, rows=rows)
        self.samples = Dataset(root, "train").load_samples()
        self.created = []
        self.deadlines = []
        self.out = root / "run"

    def factory(self, sample_id):
        self.created.append(sample_id)
        return MemoryEnvironment()

    def pipeline(self):
        return Pipeline(TextFixture(), ByIdPlanner(), self.factory, self.deadlines.append)

    def run_batch(self, samples, **kwargs):
        return run_batch(samples, catalog_fixture(), self.pipeline(), self.out, InferenceConfig(),
                         fingerprint_parts={"test": 1}, **kwargs)

    def test_all_ok_writes_predictions_in_order_one_env_each(self):
        samples = [s for s in self.samples if s.id != "boom"]
        report = self.run_batch(samples)
        self.assertTrue(report["complete"])
        self.assertEqual(report["soft_stops"], 0)  # Baseline v2 R3: reported, must stay 0
        rows = [json.loads(x) for x in (self.out / "predictions.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([r["id"] for r in rows], ["s1", "s3"])
        self.assertEqual(self.created, ["s1", "s3"])
        self.assertEqual(self.deadlines[1::2], [None, None])

    def test_prepare_runs_before_each_sample_clock_starts(self):
        order = []
        pipeline = Pipeline(TextFixture(), ByIdPlanner(), self.factory,
                            lambda d: order.append("deadline" if d else "clear"), lambda: order.append("prepare"))
        run_batch([s for s in self.samples if s.id != "boom"], catalog_fixture(), pipeline, self.out,
                  InferenceConfig(), fingerprint_parts={"test": 1})
        self.assertEqual(order, ["prepare", "deadline", "clear"] * 2)

    def test_failure_is_journaled_and_no_final_file(self):
        report = self.run_batch(self.samples)
        self.assertEqual((report["ok"], report["error"], report["complete"]), (2, 1, False))
        self.assertFalse((self.out / "predictions.jsonl").exists())
        lines = [json.loads(x) for x in (self.out / "journal.jsonl").read_text(encoding="utf-8").splitlines()]
        failed = [x for x in lines if x.get("event") == "error"]
        self.assertEqual(failed[0]["partial"]["tool_calls"], [])
        self.assertEqual(self.created, ["s1", "boom", "s3"])  # batch continues after a failure

    def test_partial_rows_mode_writes_real_partial_log_for_failed_samples(self):
        report = self.run_batch(self.samples, partial_rows=True)
        self.assertEqual((report["error"], report["complete"], report["partial_rows"]), (1, True, ["boom"]))
        rows = [json.loads(x) for x in (self.out / "predictions.jsonl").read_text(encoding="utf-8").splitlines()]
        journal = [json.loads(x) for x in (self.out / "journal.jsonl").read_text(encoding="utf-8").splitlines()]
        failed = next(x for x in journal if x.get("event") == "error")
        self.assertEqual([r["id"] for r in rows], ["s1", "boom", "s3"])
        self.assertEqual(rows[1], {"id": "boom", **failed["partial"]})

    def test_partial_rows_for_failure_before_any_env_use_one_fresh_env(self):
        class DeafTranscriber:
            def transcribe(self, audio):
                raise TimeoutError("sample exceeded hard deadline; model worker killed")
        pipeline = Pipeline(DeafTranscriber(), ByIdPlanner(), self.factory, self.deadlines.append)
        report = run_batch(self.samples[:1], catalog_fixture(), pipeline, self.out, InferenceConfig(),
                           fingerprint_parts={"test": 1}, partial_rows=True)
        self.assertEqual((report["timeout"], report["complete"]), (1, True))
        rows = [json.loads(x) for x in (self.out / "predictions.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(rows, [{"id": "s1", "tool_calls": [], "state_hash": MemoryEnvironment().get_state_hash()}])
        self.assertEqual(self.created, ["s1"])  # exactly one env, created only for the partial log

    def test_preflight_rejects_before_any_environment(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.run_batch(self.samples + self.samples[:1])
        self.run_batch(self.samples[:1])
        with self.assertRaises(FileExistsError):
            self.run_batch(self.samples[:1])
        self.assertEqual(self.created, ["s1"])

    def test_resume_runs_only_unstarted_samples(self):
        boom = [s for s in self.samples if s.id == "boom"]
        self.run_batch(boom)  # incomplete run: no final file
        report = self.run_batch(self.samples, resume=True)
        self.assertEqual(self.created, ["boom", "s1", "s3"])  # failed sample not re-opened
        self.assertEqual((report["error"], report["complete"]), (1, False))


if __name__ == "__main__":
    unittest.main()
