import tempfile
import unittest
from pathlib import Path

from lifemate.contracts import ToolCall
from lifemate.inference import InferenceConfig, infer_one
from tests.helpers import MemoryEnvironment, catalog_fixture, make_dataset
from tests.test_agent import SequencePlanner, TextFixture


class Hang:
    def next_call(self, request, tools, observations):
        raise TimeoutError("sample exceeded cooperative time budget")


class InferOneTests(unittest.TestCase):
    def setUp(self):
        from lifemate.data import Dataset
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        make_dataset(Path(self.tmp.name))
        self.sample = Dataset(Path(self.tmp.name), "train").load_samples()[0]
        self.env = MemoryEnvironment()
        self.created = []

    def factory(self, sample_id):
        self.created.append(sample_id)
        return self.env

    def infer(self, planner, **config):
        return infer_one(self.sample, catalog_fixture(), TextFixture(), planner, self.factory,
                         InferenceConfig(**config))

    def test_success_row_and_trace(self):
        planner = SequencePlanner([ToolCall("lamp.set", {"id": "k"}), None])
        result = self.infer(planner)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["row"]["tool_calls"], self.env.get_tool_calls())
        self.assertEqual(result["row"]["state_hash"], self.env.get_state_hash())
        self.assertEqual(self.created, ["invented_1"])
        self.assertEqual(result["trace"]["request_text"], "turn on lamp")
        self.assertEqual(result["trace"]["decisions"], [{"name": "lamp.set", "arguments": {"id": "k"}}, None])
        self.assertNotIn("TRAIN TRANSCRIPT", repr(result))

    def test_trace_keeps_this_samples_rationales_for_rft(self):  # v5 T3: verified traces become SFT data
        class Thinking(SequencePlanner):
            def rationales(self, sample_id):
                return {0: "đèn k", 2: "xong"} if sample_id == "invented_1" else {0: "khác"}
        result = self.infer(Thinking([ToolCall("lamp.set", {"id": "k"}), None]))
        self.assertEqual(result["trace"]["rationales"], {"0": "đèn k", "2": "xong"})
        self.assertNotIn("rationales", self.infer(SequencePlanner([None]))["trace"])

    def test_rails_reach_the_agent(self):
        result = self.infer(SequencePlanner([ToolCall("lamp.set", {"id": "k"}), None]), rails=True)
        self.assertEqual(result["row"]["tool_calls"], [])  # "k" never appeared in a result

    def test_failure_keeps_real_partial_log_not_a_prediction(self):
        planner = SequencePlanner([ToolCall("lamp.set", {"id": "k"}), ToolCall("lamp.set", {"id": "j"})])
        result = self.infer(planner, max_steps=2)
        self.assertEqual(result["status"], "error")
        self.assertIn("step limit", result["error"])
        self.assertNotIn("row", result)
        self.assertEqual(len(result["partial"]["tool_calls"]), 2)
        self.assertEqual(result["partial"]["state_hash"], self.env.get_state_hash())

    def test_timeout_status(self):
        result = self.infer(Hang())
        self.assertEqual(result["status"], "timeout")
        self.assertEqual(result["partial"]["tool_calls"], [])

    def test_error_before_env_has_no_partial(self):
        class BadTranscriber:
            def transcribe(self, audio):
                raise ValueError("audio is empty")
        result = infer_one(self.sample, catalog_fixture(), BadTranscriber(), SequencePlanner([None]),
                           self.factory, InferenceConfig())
        self.assertEqual((result["status"], result["partial"]), ("error", None))
        self.assertEqual(self.created, [])

    def test_config_validated(self):
        for bad in ({"max_steps": 0}, {"budget_seconds": 0}, {"budget_seconds": float("inf")}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                InferenceConfig(**bad)


if __name__ == "__main__":
    unittest.main()
