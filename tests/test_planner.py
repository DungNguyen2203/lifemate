import json
import unittest

from lifemate.contracts import Observation, Request, ToolCall
from lifemate.decision_decoder import DecisionDecodeError
from lifemate.planner import OfflinePlanner, PlannerError

CONTEXT = {"current_time": "2026-10-01T10:00:00+07:00", "timezone": "Asia/Ho_Chi_Minh",
           "location": {"lat": 10.0, "lng": 106.0},
           "user_profile": {"name": "Demo", "home_address": "H", "work_address": "W", "city": "C"},
           "installed_apps": {"lamp": {"tools": ["lamp.list", "lamp.set"]}}}
TOOLS = [{"name": "lamp.list", "description": "List lamps", "parameters": {"type": "object", "properties": {}}},
         {"name": "lamp.set", "description": "Set lamp", "parameters": {
             "type": "object", "required": ["id"], "properties": {"id": {"type": "string"}}}}]


def call(name, arguments):
    return f'<tool_call>\n{json.dumps({"name": name, "arguments": arguments})}\n</tool_call>'


class ScriptedLLM:
    """Test double for LocalLLM.generate; records what the planner sends."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.seen = []

    def generate(self, messages, chat_tools):
        self.seen.append((messages, chat_tools))
        return self.replies.pop(0)


def request(text="bật đèn bếp"):
    return Request("s1", text, CONTEXT, [])


class OfflinePlannerTests(unittest.TestCase):
    def test_call_then_follow_up_uses_observation(self):
        llm = ScriptedLLM(call("lamp.list", {}), call("lamp.set", {"id": "k1"}), "Đã bật đèn bếp.")
        planner = OfflinePlanner(llm)
        first = planner.next_call(request(), TOOLS, [])
        self.assertEqual(first, ToolCall("lamp.list", {}))
        obs = [Observation(first, {"ok": True, "lamps": [{"id": "k1", "room": "bếp"}]}, True)]
        second = planner.next_call(request(), TOOLS, obs)
        self.assertEqual(second, ToolCall("lamp.set", {"id": "k1"}))
        self.assertIn('"k1"', llm.seen[1][0][-1]["content"])
        obs.append(Observation(second, {"ok": True, "done": True}, True))
        self.assertIsNone(planner.next_call(request(), TOOLS, obs))

    def test_sends_only_given_tools(self):
        llm = ScriptedLLM("xong")
        OfflinePlanner(llm).next_call(request(), TOOLS[:1], [])
        self.assertEqual([t["function"]["name"] for t in llm.seen[0][1]], ["lamp.list"])

    def test_rejected_and_not_done_observations_reach_model(self):
        llm = ScriptedLLM("Không tìm thấy đèn.")
        obs = [Observation(ToolCall("lamp.set", {}), {"ok": False, "error": "thiếu id"}, False),
               Observation(ToolCall("lamp.set", {"id": "zz"}), {"ok": True, "done": False, "message": "không có"}, True)]
        self.assertIsNone(OfflinePlanner(llm).next_call(request(), TOOLS, obs))
        tool_messages = [json.loads(m["content"]) for m in llm.seen[0][0] if m["role"] == "tool"]
        self.assertEqual(tool_messages, [{"executed": False, "ok": False, "error": "thiếu id"},
                                         {"ok": True, "done": False, "message": "không có"}])

    def test_tool_outside_given_set_is_an_error(self):
        with self.assertRaisesRegex(PlannerError, "not available"):
            OfflinePlanner(ScriptedLLM(call("tv.power", {}))).next_call(request(), TOOLS, [])

    def test_contract_violation_propagates(self):
        with self.assertRaises(DecisionDecodeError):
            OfflinePlanner(ScriptedLLM("<tool_call>{oops</tool_call>")).next_call(request(), TOOLS, [])

    def test_no_state_between_samples(self):
        llm = ScriptedLLM("a", "b")
        planner = OfflinePlanner(llm)
        planner.next_call(request("MARKER_SAMPLE_ONE"), TOOLS, [])
        planner.next_call(request("hai"), TOOLS, [])
        self.assertNotIn("MARKER_SAMPLE_ONE", json.dumps(llm.seen[1][0]))



class CacheResetTests(unittest.TestCase):
    def test_kv_cache_reset_on_each_new_sample_only(self):
        class CountingLLM(ScriptedLLM):
            resets = 0

            def reset_cache(self):
                CountingLLM.resets += 1

        llm = CountingLLM(call("lamp.list", {}), "xong", call("lamp.list", {}), "xong", call("lamp.list", {}))
        planner = OfflinePlanner(llm)
        listed = Observation(ToolCall("lamp.list", {}), {"ok": True, "lamps": []}, True)
        for sample_id, observations in (("a", []), ("a", [listed]), ("b", []), ("b", [listed]), ("a", [])):
            planner.next_call(Request(sample_id, "bật đèn", CONTEXT, []), TOOLS, observations)
        self.assertEqual(CountingLLM.resets, 3)  # a, b, a again; never between steps of one sample


class ThinkMaxStepTests(unittest.TestCase):  # #177: think only at steps <= N, rationale kept in history
    class KwargLLM(ScriptedLLM):
        def generate(self, messages, chat_tools, template_kwargs=None):
            self.seen.append((messages, template_kwargs))
            return self.replies.pop(0)

    def test_only_steps_up_to_the_limit_think_and_the_rationale_stays_in_history(self):
        llm = self.KwargLLM("Cần danh sách đèn.\n</think>\n\n" + call("lamp.list", {}), call("lamp.set", {"id": "k"}))
        planner = OfflinePlanner(llm, think_max_step=0)
        first = planner.next_call(request(), TOOLS, [])
        self.assertEqual(first.name, "lamp.list")
        planner.next_call(request(), TOOLS, [Observation(first, {"ok": True, "items": [{"id": "k"}]}, True)])
        (_, kw0), (messages, kw1) = llm.seen
        self.assertEqual((kw0, kw1), ({"enable_thinking": True}, {"enable_thinking": False}))
        turn = [m for m in messages if m["role"] == "assistant"][-1]
        self.assertEqual(turn["reasoning_content"], "Cần danh sách đèn.")

    def test_without_the_limit_the_llm_is_called_as_before(self):
        llm = ScriptedLLM(call("lamp.list", {}))
        OfflinePlanner(llm).next_call(request(), TOOLS, [])  # ScriptedLLM.generate takes no keyword
        self.assertNotIn("reasoning_content", json.dumps(llm.seen[0][0]))


if __name__ == "__main__":
    unittest.main()


class TurnQueueTests(unittest.TestCase):
    """Several calls in one model turn are replayed in order without new generations."""

    TWO = call("lamp.list", {}) + "\n" + call("lamp.set", {"id": "k1"})

    def test_two_call_turn_drained_then_model_asked_again(self):
        llm = ScriptedLLM(self.TWO, "Xong.")
        planner = OfflinePlanner(llm)
        first = planner.next_call(request(), TOOLS, [])
        obs = [Observation(first, {"ok": True, "lamps": []}, True)]
        second = planner.next_call(request(), TOOLS, obs)
        self.assertEqual(second, ToolCall("lamp.set", {"id": "k1"}))
        self.assertEqual(len(llm.seen), 1)  # no generation for the queued call
        obs.append(Observation(second, {"ok": True, "done": True}, True))
        self.assertIsNone(planner.next_call(request(), TOOLS, obs))
        self.assertEqual(len(llm.seen), 2)
        self.assertEqual(planner.generations, 2)

    def test_queue_off_generates_again_after_each_result(self):  # #359
        llm = ScriptedLLM(self.TWO, call("lamp.set", {"id": "k2"}), "Xong.")
        planner = OfflinePlanner(llm, queue_turns=False)
        first = planner.next_call(request(), TOOLS, [])
        obs = [Observation(first, {"ok": True, "lamps": [{"id": "k2"}]}, True)]
        self.assertEqual(planner.next_call(request(), TOOLS, obs), ToolCall("lamp.set", {"id": "k2"}))
        self.assertEqual(len(llm.seen), 2)  # the queued lamp.set k1 was not replayed

    def test_queue_dropped_after_rejected_or_not_done_result(self):
        for result, executed in (({"ok": False, "error": "x"}, False), ({"ok": True, "done": False}, True)):
            llm = ScriptedLLM(self.TWO, "Không làm được.")
            planner = OfflinePlanner(llm)
            first = planner.next_call(request(), TOOLS, [])
            with self.subTest(result=result):
                self.assertIsNone(planner.next_call(request(), TOOLS, [Observation(first, result, executed)]))
                self.assertEqual(len(llm.seen), 2)

    def test_queue_never_crosses_samples(self):
        llm = ScriptedLLM(self.TWO, "khác")
        planner = OfflinePlanner(llm)
        first = planner.next_call(request(), TOOLS, [])
        other = Request("s2", "x", CONTEXT, [])
        self.assertIsNone(planner.next_call(other, TOOLS, [Observation(first, {"ok": True}, True)]))

    def test_queue_requires_the_observed_call_to_be_ours(self):
        llm = ScriptedLLM(self.TWO, "khác")
        planner = OfflinePlanner(llm)
        planner.next_call(request(), TOOLS, [])
        foreign = Observation(ToolCall("lamp.set", {"id": "zz"}), {"ok": True}, True)
        self.assertIsNone(planner.next_call(request(), TOOLS, [foreign]))

    def test_queue_survives_argument_normalization_by_the_agent(self):
        llm = ScriptedLLM(call("lamp.set", {"id": " k1 "}) + call("lamp.list", {}), "xong")
        planner = OfflinePlanner(llm)
        first = planner.next_call(request(), TOOLS, [])
        normalized = Observation(ToolCall(first.name, {"id": "k1"}), {"ok": True}, True)
        self.assertEqual(planner.next_call(request(), TOOLS, [normalized]), ToolCall("lamp.list", {}))
        self.assertEqual(len(llm.seen), 1)

    def test_bad_later_call_fails_before_first_is_returned(self):
        llm = ScriptedLLM(call("lamp.list", {}) + call("tv.power", {}))
        with self.assertRaises(PlannerError):
            OfflinePlanner(llm).next_call(request(), TOOLS, [])

    def test_invalid_turn_retried_with_error_feedback(self):
        llm = ScriptedLLM("<tool_call>{oops</tool_call>", call("tv.power", {}), call("lamp.list", {}))
        planner = OfflinePlanner(llm, max_retries=2)
        self.assertEqual(planner.next_call(request(), TOOLS, []), ToolCall("lamp.list", {}))
        self.assertEqual((planner.generations, planner.retries), (3, 2))
        last = llm.seen[-1][0]
        self.assertEqual([m["role"] for m in last[-4:]], ["assistant", "user", "assistant", "user"])
        self.assertIn("invalid JSON", last[-3]["content"])
        self.assertIn("tv.power", last[-1]["content"])

    def test_unavailable_tool_retry_lists_the_offered_names(self):  # #200: think0 public_0141/0511, fold train_1141
        llm = ScriptedLLM(call("tv.power", {}), call("lamp.list", {}))
        planner = OfflinePlanner(llm, max_retries=1)
        self.assertEqual(planner.next_call(request(), TOOLS, []), ToolCall("lamp.list", {}))
        note = llm.seen[-1][0][-1]["content"]
        self.assertIn("lamp.list, lamp.set", note)
        llm = ScriptedLLM("<tool_call>{oops</tool_call>", call("lamp.list", {}))
        OfflinePlanner(llm, max_retries=1).next_call(request(), TOOLS, [])
        self.assertNotIn("lamp.set", llm.seen[-1][0][-1]["content"])  # other errors: note unchanged

    def test_retries_exhausted_still_raise(self):
        llm = ScriptedLLM(call("tv.power", {}), call("tv.power", {}))
        with self.assertRaises(PlannerError):
            OfflinePlanner(llm, max_retries=1).next_call(request(), TOOLS, [])
        with self.assertRaises(ValueError):
            OfflinePlanner(llm, max_retries=-1)

    def test_prompt_version_reaches_messages_and_tools(self):
        llm = ScriptedLLM("xong")
        OfflinePlanner(llm, prompt_version="v2").next_call(request(), TOOLS, [])
        self.assertIn("Ngày mai", llm.seen[0][0][0]["content"])

    def test_decode_error_carries_raw_text(self):
        with self.assertRaisesRegex(DecisionDecodeError, "oops"):
            OfflinePlanner(ScriptedLLM("<tool_call>{oops</tool_call>")).next_call(request(), TOOLS, [])
