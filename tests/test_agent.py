import copy
import tempfile
import unittest
from pathlib import Path

from tests.helpers import MemoryEnvironment, catalog_fixture, make_dataset


class TextFixture:
    def __init__(self):
        self.seen = []

    def transcribe(self, audio):
        self.seen.append(audio.name)
        return {"earlier.wav": "earlier user speech", "latest.wav": "turn on lamp"}[audio.name]


class SequencePlanner:
    def __init__(self, decisions):
        self.decisions = iter(decisions)
        self.requests = []
        self.observations = []

    def next_call(self, request, tools, observations):
        self.requests.append(copy.deepcopy(request))
        self.observations.append(copy.deepcopy(observations))
        return next(self.decisions)


class AgentTests(unittest.TestCase):
    def setUp(self):
        from lifemate.data import Dataset
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        make_dataset(Path(self.tmp.name))
        self.sample = Dataset(Path(self.tmp.name), "train").load_samples()[0]
        self.env = MemoryEnvironment()
        self.creations = []
        self.transcriber = TextFixture()

    def factory(self, sample_id):
        self.creations.append(sample_id)
        return self.env

    def run_agent(self, planner, **kwargs):
        from lifemate.agent import run_sample
        return run_sample(self.sample, catalog_fixture(), self.transcriber,
                          planner, self.factory, **kwargs)

    def test_history_transcribed_and_not_replayed(self):
        result = self.run_agent(SequencePlanner([None]))
        self.assertEqual(self.transcriber.seen, ["earlier.wav", "latest.wav"])
        self.assertEqual(result["tool_calls"], [])
        self.assertEqual(self.creations, ["invented_1"])
        self.assertEqual(result["state_hash"], self.env.get_state_hash())

    def test_request_contains_no_gold_and_history_audio_is_text(self):
        planner = SequencePlanner([None])
        self.run_agent(planner)
        request = planner.requests[0]
        self.assertEqual(request.text, "turn on lamp")
        self.assertEqual(request.history[0], {"role": "user", "text": "earlier user speech"})
        self.assertNotIn("SECRET", repr(request))
        self.assertNotIn("label", request.__dict__)

    def test_second_call_uses_real_first_result(self):
        from lifemate.contracts import ToolCall
        class DependentPlanner:
            def next_call(inner, request, tools, observations):
                if not observations:
                    return ToolCall("lamp.list", {})
                if len(observations) == 1:
                    device = observations[0].result["devices"][0]["id"]
                    return ToolCall("lamp.set", {"id": device})
                return None
        result = self.run_agent(DependentPlanner())
        self.assertEqual(result["tool_calls"], [
            {"name": "lamp.list", "arguments": {}},
            {"name": "lamp.set", "arguments": {"id": "invented_lamp"}}])
        self.assertTrue(self.env.power)
        self.assertEqual(len(self.creations), 1)

    def test_missing_info_ends_turn_without_extra_planner_calls(self):
        from lifemate.contracts import ToolCall
        call = ToolCall("sys.ask_missing_info", {"tool_name": "lamp.set", "params": ["id"]})
        result = self.run_agent(SequencePlanner([call]))
        self.assertEqual(result["tool_calls"], [{"name": call.name, "arguments": call.arguments}])

    def test_uninstalled_tool_blocked_even_if_present_in_catalog(self):
        from lifemate.contracts import ToolCall
        with self.assertRaisesRegex(ValueError, "allowed"):
            self.run_agent(SequencePlanner([ToolCall("lamp.hidden", {})]))
        self.assertEqual(self.env.get_tool_calls(), [])

    def test_validation_failure_becomes_nonexecuted_observation(self):
        from lifemate.contracts import ToolCall
        planner = SequencePlanner([ToolCall("lamp.set", {}), None])
        result = self.run_agent(planner)
        self.assertFalse(planner.observations[1][0].executed)
        self.assertFalse(planner.observations[1][0].result["ok"])
        self.assertEqual(result["tool_calls"], [])

    def test_actual_rejected_call_stays_in_submission(self):
        from lifemate.contracts import ToolCall
        class RejectingEnv(MemoryEnvironment):
            def call(inner, name, arguments):
                super().call(name, arguments)
                return {"ok": False, "error": "fixture runtime rejection"}
        self.env = RejectingEnv()
        planner = SequencePlanner([ToolCall("lamp.list", {}), None])
        result = self.run_agent(planner)
        self.assertTrue(planner.observations[1][0].executed)
        self.assertFalse(planner.observations[1][0].result["ok"])
        self.assertEqual(len(result["tool_calls"]), 1)

    def test_done_false_passed_to_planner_not_claimed_success(self):
        from lifemate.contracts import ToolCall
        planner = SequencePlanner([ToolCall("lamp.set", {"id": "missing"}), None])
        self.run_agent(planner)
        self.assertEqual(planner.observations[1][0].result["done"], False)
        self.assertFalse(self.env.power)

    def test_loop_limit_raises_instead_of_returning_false_success(self):
        from lifemate.contracts import ToolCall
        with self.assertRaisesRegex(RuntimeError, "step"):
            self.run_agent(SequencePlanner([ToolCall("lamp.list", {})] * 2), max_steps=2)
        self.assertEqual(len(self.env.get_tool_calls()), 2)

    def test_deadline_counts_transcription_and_does_not_create_env_after_timeout(self):
        ticks = iter([0.0, 0.0, 31.0])
        with self.assertRaises(TimeoutError):
            self.run_agent(SequencePlanner([None]), clock=lambda: next(ticks))
        self.assertEqual(self.creations, [])

    def test_bad_limits_rejected_before_work(self):
        for kwargs in ({"max_steps": 0}, {"budget_seconds": 0}, {"budget_seconds": float("nan")}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.run_agent(SequencePlanner([None]), **kwargs)
        self.assertEqual(self.creations, [])


if __name__ == "__main__":
    unittest.main()
