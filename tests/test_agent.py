import copy
import tempfile
import unittest
from pathlib import Path

from lifemate.contracts import ToolCall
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
        events = []
        self.run_agent(planner, events=events)
        self.assertEqual(events, ["done_false"])  # #92: counted by training/diagnose_outputs.py
        self.assertEqual(planner.observations[1][0].result["done"], False)
        self.assertFalse(self.env.power)

    def test_loop_limit_raises_instead_of_returning_false_success(self):
        from lifemate.contracts import ToolCall
        with self.assertRaisesRegex(RuntimeError, "step"):
            self.run_agent(SequencePlanner([ToolCall("lamp.list", {}), ToolCall("lamp.set", {"id": "x"})]),
                           max_steps=2)
        self.assertEqual(len(self.env.get_tool_calls()), 2)

    def test_identical_read_answered_from_cache_until_a_write(self):
        from lifemate.contracts import ToolCall
        lamp_list, lamp_set = ToolCall("lamp.list", {}), ToolCall("lamp.set", {"id": "invented_lamp"})
        events = []
        planner = SequencePlanner([lamp_list, lamp_list, lamp_set, lamp_list, None])
        result = self.run_agent(planner, events=events)
        self.assertEqual([c["name"] for c in result["tool_calls"]], ["lamp.list", "lamp.set", "lamp.list"])
        self.assertEqual(planner.observations[2][1].result, planner.observations[2][0].result)
        self.assertEqual(events, ["cached_read"])

    def test_two_wasted_steps_stop_the_sample(self):
        from lifemate.contracts import ToolCall
        events = []
        result = self.run_agent(SequencePlanner([ToolCall("lamp.list", {})] * 3), events=events)
        self.assertEqual(len(result["tool_calls"]), 1)
        self.assertEqual(events, ["cached_read", "cached_read", "wasted_steps_stop"])

    def test_identical_rejected_call_stops_instead_of_looping(self):
        from lifemate.contracts import ToolCall
        events = []
        result = self.run_agent(SequencePlanner([ToolCall("lamp.set", {})] * 3), events=events)
        self.assertEqual(result["tool_calls"], [])
        self.assertEqual(events, ["validate_rejected", "repeated_rejection_stop"])

    def test_arguments_normalized_before_validate(self):
        from lifemate.contracts import ToolCall
        events = []
        planner = SequencePlanner([ToolCall("lamp.set", {"id": " invented_lamp ", "repeat": None}), None])
        result = self.run_agent(planner, events=events)
        self.assertEqual(result["tool_calls"], [{"name": "lamp.set", "arguments": {"id": "invented_lamp"}}])
        self.assertEqual(planner.observations[1][0].call.arguments, {"id": "invented_lamp"})
        self.assertEqual(events, ["normalized"])
        raw = SequencePlanner([ToolCall("lamp.set", {"id": "invented_lamp", "repeat": None}), None])
        self.env = MemoryEnvironment()
        self.assertIn("repeat", self.run_agent(raw, normalize_args=False)["tool_calls"][0]["arguments"])

    def test_soft_reserve_stops_before_a_late_planner_step(self):
        from lifemate.contracts import ToolCall
        events = []
        planner = SequencePlanner([ToolCall("lamp.list", {}), ToolCall("lamp.set", {"id": "x"})])
        clock = lambda: 27.0 if planner.requests else 0.0  # the first planner step takes 27s
        result = self.run_agent(planner, clock=clock, soft_reserve_seconds=5.0, events=events)
        self.assertEqual([c["name"] for c in result["tool_calls"]], ["lamp.list"])
        self.assertEqual(events, ["soft_stop"])

    def test_deadline_counts_transcription_and_does_not_create_env_after_timeout(self):
        ticks = iter([0.0, 0.0, 31.0])
        with self.assertRaises(TimeoutError):
            self.run_agent(SequencePlanner([None]), clock=lambda: next(ticks))
        self.assertEqual(self.creations, [])

    def test_bad_limits_rejected_before_work(self):
        for kwargs in ({"max_steps": 0}, {"budget_seconds": 0}, {"budget_seconds": float("nan")},
                       {"soft_reserve_seconds": 30.0}, {"soft_reserve_seconds": -1.0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.run_agent(SequencePlanner([None]), **kwargs)
        self.assertEqual(self.creations, [])



class RailTests(unittest.TestCase):
    """Baseline v2 R6 (#56): vetoed calls never reach the SDK (validate is not logged either)."""
    setUp, factory, run_agent = AgentTests.setUp, AgentTests.factory, AgentTests.run_agent

    def rails(self, decisions):
        events = []
        planner = SequencePlanner(decisions)
        result = self.run_agent(planner, rails=True, events=events)
        return result, planner, events

    def test_invented_id_is_vetoed_before_the_sdk(self):
        result, planner, events = self.rails([ToolCall("lamp.set", {"id": "ghost"}), None])
        self.assertEqual(result["tool_calls"], [])
        vetoed = planner.observations[-1][-1]
        self.assertFalse(vetoed.executed)
        self.assertIn("ghost", vetoed.result["error"])
        self.assertIn("rail_veto", events)

    def test_id_from_an_earlier_result_is_accepted(self):
        result, _, events = self.rails([ToolCall("lamp.list", {}), ToolCall("lamp.set", {"id": "invented_lamp"}), None])
        self.assertEqual([c["name"] for c in result["tool_calls"]], ["lamp.list", "lamp.set"])
        self.assertNotIn("rail_veto", events)

    def test_id_from_the_history_is_accepted(self):
        result, _, events = self.rails([ToolCall("lamp.set", {"id": "old"}), None])  # "old" is in the history
        self.assertEqual(result["tool_calls"], [{"name": "lamp.set", "arguments": {"id": "old"}}])
        self.assertNotIn("rail_veto", events)

    def test_identical_write_after_done_false_is_vetoed(self):
        result, planner, events = self.rails([ToolCall("lamp.set", {"id": "old"}), ToolCall("lamp.set", {"id": "old"}), None])
        self.assertEqual(result["tool_calls"], [{"name": "lamp.set", "arguments": {"id": "old"}}])
        self.assertFalse(planner.observations[-1][-1].executed)
        self.assertIn("rail_veto", events)
        self.env = MemoryEnvironment()
        again, _, again_events = self.rails([ToolCall("lamp.set", {"id": "old"})] * 3 + [None])
        self.assertEqual(len(again["tool_calls"]), 1)  # never re-sent after done=false
        self.assertIn("repeated_rejection_stop", again_events)

    def test_integer_and_array_ids_are_checked(self):
        from lifemate.agent import _rail_veto
        from lifemate.contracts import Request
        tool = {"parameters": {"properties": {"ids": {"type": "array", "items": {"type": "integer", "x-ref": "a.b"}},
                                              "n": {"type": "integer", "x-ref": "a.c"}}}}
        request = Request("s", "t", {}, [{"role": "assistant", "tool_results": [{"rows": [{"id": 123}, {"id": 7}]}]}])
        veto = lambda args: _rail_veto(ToolCall("a.x", args), tool, ("a.x", ""), request, [], set())
        self.assertIsNone(veto({"ids": [123, 7], "n": 7}))
        self.assertIn("12", veto({"n": 12}))  # 12 is not the number 123
        self.assertIn("99", veto({"ids": [7, 99]}))
        self.assertIsNone(veto({"ids": [True]}))  # booleans are not IDs

    def test_insisting_after_a_veto_goes_to_validate_instead_of_stopping(self):
        result, _, events = self.rails([ToolCall("lamp.set", {"id": "ghost"}), ToolCall("lamp.set", {"id": "ghost"}), None])
        self.assertEqual(result["tool_calls"], [{"name": "lamp.set", "arguments": {"id": "ghost"}}])
        self.assertEqual(events.count("rail_veto"), 1)
        self.assertIn("rail_override", events)
        self.assertNotIn("repeated_rejection_stop", events)

    def test_override_never_resends_a_write_answered_done_false(self):
        # 31/10 audit: veto -> override -> SDK says done=false -> the same call was "overridden" again and re-sent
        result, _, events = self.rails([ToolCall("lamp.set", {"id": "ghost"})] * 4 + [None])
        self.assertEqual(result["tool_calls"], [{"name": "lamp.set", "arguments": {"id": "ghost"}}])
        self.assertIn("rail_override", events)
        self.assertIn("repeated_rejection_stop", events)

    def test_value_snaps_reach_the_sdk_only_when_enabled(self):  # R1 (31/10 audit)
        from lifemate.agent import run_sample
        catalog = catalog_fixture()
        catalog["apps"][0]["tools"][1]["parameters"]["properties"]["label"] = {"type": "string"}
        self.transcriber.transcribe = lambda audio: {"earlier.wav": "x", "latest.wav": "bật đèn CineViệt"}[audio.name]
        call = ToolCall("lamp.set", {"id": "old", "label": "Cine Việt"})
        for snaps, label in ((frozenset({"free_text"}), "CineViệt"), (frozenset(), "Cine Việt")):
            self.env, events = MemoryEnvironment(), []
            run_sample(self.sample, catalog, self.transcriber, SequencePlanner([call, None]), self.factory,
                       value_snaps=snaps, events=events)
            self.assertEqual(self.env.calls[0]["arguments"]["label"], label)
            self.assertEqual("text_snapped" in events, bool(snaps))

    def test_rails_off_by_default(self):
        result = self.run_agent(SequencePlanner([ToolCall("lamp.set", {"id": "ghost"}), None]))
        self.assertEqual(len(result["tool_calls"]), 1)


if __name__ == "__main__":
    unittest.main()
