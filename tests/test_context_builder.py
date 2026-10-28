import json
import os
import unittest

from lifemate.context_builder import ContextBudgetError, build_messages, render_prompt, to_chat_tools
from lifemate.contracts import Observation, Request, ToolCall

CONTEXT = {
    "current_time": "2026-10-01T10:00:00+07:00", "timezone": "Asia/Ho_Chi_Minh",
    "location": {"lat": 10.77, "lng": 106.7},
    "user_profile": {"name": "Demo An", "home_address": "12 Demo Home St",
                     "work_address": "34 Demo Work Rd", "city": "Demo City"},
    "installed_apps": {"lamp": {"tools": ["lamp.set"]}},
}
UNSEEN = {"name": "novel.send", "kind": "write", "description": "Invented tool", "returns": "message",
          "app": "novel",
          "parameters": {"type": "object", "required": ["to"],
                         "properties": {"to": {"type": "string", "x-ref": "contacts.contacts"},
                                        "phone": {"type": "string"}, "email": {"type": "string"}},
                         "x-one-of": [["phone"], ["email"]]}}


def request(history=()):
    return Request("s1", "bật đèn bếp", CONTEXT, list(history))


class FakeTokenizer:
    """Whitespace 'tokens' over a JSON rendering: enough to test budgeting logic."""

    def apply_chat_template(self, messages, tools=None, add_generation_prompt=False, tokenize=False):
        return json.dumps({"tools": tools, "messages": messages}, ensure_ascii=False)

    def __call__(self, text, add_special_tokens=False):
        return type("Enc", (), {"input_ids": text.split()})()


class BuildMessagesTests(unittest.TestCase):
    def test_system_carries_sample_context(self):
        system = build_messages(request(), [])[0]
        self.assertEqual(system["role"], "system")
        for value in ("2026-10-01T10:00:00+07:00", "Asia/Ho_Chi_Minh", "10.77", "106.7", "Demo An",
                      "12 Demo Home St", "34 Demo Work Rd", "Demo City"):
            self.assertIn(value, system["content"])

    def test_history_request_and_observations_in_order(self):
        call = {"name": "lamp.set", "arguments": {"id": "k"}}
        history = [{"role": "user", "text": "chào"},
                   {"role": "assistant", "text": "Chào bạn", "tool_calls": [call], "tool_results": [{"ok": True}]},
                   {"role": "assistant", "text": "Đang chờ", "tool_calls": [call]}]
        observations = [Observation(ToolCall("lamp.set", {"id": "x"}), {"ok": False, "error": "bad id"}, False),
                        Observation(ToolCall("lamp.set", {"id": "k"}), {"ok": True, "done": True}, True)]
        messages = build_messages(request(history), observations)
        roles = [m["role"] for m in messages]
        self.assertEqual(roles, ["system", "user", "assistant", "tool", "assistant", "user",
                                 "assistant", "tool", "assistant", "tool"])
        self.assertEqual(messages[2]["tool_calls"][0]["function"], call)
        self.assertEqual(json.loads(messages[3]["content"]), {"ok": True})
        self.assertEqual(messages[5]["content"], "bật đèn bếp")
        self.assertEqual(json.loads(messages[7]["content"]), {"executed": False, "ok": False, "error": "bad id"})
        self.assertEqual(json.loads(messages[9]["content"]), {"ok": True, "done": True})

    def test_unseen_schema_passes_through_untouched(self):
        chat = to_chat_tools([UNSEEN])
        self.assertEqual(chat[0]["type"], "function")
        self.assertEqual(chat[0]["function"]["name"], "novel.send")
        self.assertEqual(chat[0]["function"]["parameters"], UNSEEN["parameters"])
        self.assertIn("message", chat[0]["function"]["description"])

    def test_deterministic(self):
        self.assertEqual(build_messages(request(), []), build_messages(request(), []))


class RenderPromptTests(unittest.TestCase):
    def test_counts_and_fits(self):
        messages = build_messages(request(), [])
        text, count = render_prompt(messages, to_chat_tools([UNSEEN]), FakeTokenizer(),
                                    max_context_tokens=10_000, max_new_tokens=10)
        self.assertEqual(count, len(text.split()))
        exact = render_prompt(messages, to_chat_tools([UNSEEN]), FakeTokenizer(),
                              max_context_tokens=count + 10, max_new_tokens=10)
        self.assertEqual(exact[1], count)

    def test_over_budget_raises_never_truncates(self):
        messages = build_messages(request(), [])
        with self.assertRaises(ContextBudgetError):
            render_prompt(messages, to_chat_tools([UNSEEN]), FakeTokenizer(),
                          max_context_tokens=20, max_new_tokens=10)

    def test_bad_budget_rejected(self):
        for context, new in ((100, 100), (100, 0), (16_385, 10)):
            with self.subTest(context=context, new=new), self.assertRaises(ValueError):
                render_prompt([], [], FakeTokenizer(), max_context_tokens=context, max_new_tokens=new)


@unittest.skipUnless(os.environ.get("LIFEMATE_LLM_TOKENIZER_TEST"), "opt-in real tokenizer")
class RealTokenizerTests(unittest.TestCase):
    def test_qwen_template_renders_tools_and_tool_responses(self):
        from transformers import AutoTokenizer
        config = json.load(open("configs/llm-model.example.json", encoding="utf-8"))
        tokenizer = AutoTokenizer.from_pretrained(config["repo"], revision=config["revision"],
                                                  local_files_only=True)
        observations = [Observation(ToolCall("novel.send", {"to": "c1", "phone": "0900"}), {"ok": True}, True)]
        text, count = render_prompt(build_messages(request(), observations), to_chat_tools([UNSEEN]),
                                    tokenizer, max_context_tokens=16_384, max_new_tokens=256)
        self.assertIn('"x-one-of"', text)
        self.assertIn("<tool_response>", text)
        self.assertTrue(text.endswith("<|im_start|>assistant\n"))
        self.assertLess(count, 16_384 - 256)


if __name__ == "__main__":
    unittest.main()
