import json
import unittest

from lifemate.contracts import Request, ToolCall
from lifemate.context_builder import SYSTEM
from lifemate.planner import OfflinePlanner, PlannerError
from tests.test_planner import CONTEXT, ScriptedLLM, call

ASK = {"name": "sys.ask_missing_info", "description": "Báo tham số thiếu", "parameters": {
    "type": "object", "required": ["tool_name", "params"],
    "properties": {"tool_name": {"type": "string"}, "params": {"type": "array", "items": {"type": "string"}}}}}
SEND = {"name": "sms.send", "description": "Gửi tin", "parameters": {
    "type": "object", "required": ["text"], "x-one-of": [["contact_id"], ["phone"]],
    "properties": {"contact_id": {"type": "string"}, "phone": {"type": "string"}, "text": {"type": "string"}}}}
TOOLS = [SEND, ASK]


def decide(reply):
    return OfflinePlanner(ScriptedLLM(reply)).next_call(Request("s", "nhắn tin", CONTEXT, []), TOOLS, [])


class AskMissingInfoPolicyTests(unittest.TestCase):
    def test_valid_ask_passes_through(self):
        args = {"tool_name": "sms.send", "params": ["contact_id", "phone"]}
        self.assertEqual(decide(call("sys.ask_missing_info", args)), ToolCall("sys.ask_missing_info", args))

    def test_ask_must_target_an_offered_tool_and_real_params(self):
        bad = [{"tool_name": "music.play", "params": ["track_id"]},       # tool not installed
               {"tool_name": "sys.ask_missing_info", "params": ["x"]},    # asking about itself
               {"tool_name": "sms.send", "params": ["recipient"]},        # invented parameter
               {"tool_name": "sms.send", "params": []},                   # nothing missing
               {"tool_name": "sms.send", "params": "phone"},              # wrong type
               {"tool_name": "sms.send"}]                                 # schema violation
        for args in bad:
            with self.subTest(args=args), self.assertRaisesRegex(PlannerError, "ask_missing_info"):
                decide(call("sys.ask_missing_info", args))

    def test_out_of_scope_is_plain_text_stop(self):
        self.assertIsNone(decide("Xin lỗi, mình chưa hỗ trợ đặt xe."))


class PromptPolicyTests(unittest.TestCase):
    def test_system_prompt_states_the_three_outcomes(self):
        for phrase in ("sys.ask_missing_info", "ngoài phạm vi", "chỉ đọc", "một phần"):
            self.assertIn(phrase, SYSTEM)


if __name__ == "__main__":
    unittest.main()
