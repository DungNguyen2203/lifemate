import json
import os
import unittest

from lifemate.context_builder import (ContextBudgetError, build_messages, calendar_facts, render_prompt,
                                      to_chat_tools, value_hints)
from lifemate.context_builder import V4_RULE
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


class PromptV2Tests(unittest.TestCase):
    def test_v1_is_default_and_unchanged_by_v2(self):
        self.assertEqual(build_messages(request(), []), build_messages(request(), [], "v1"))
        self.assertNotIn("Thứ Năm", build_messages(request(), [])[0]["content"])

    def test_v2_adds_calendar_facts_and_iso_example(self):
        system = build_messages(request(), [], "v2")[0]["content"]
        self.assertIn("Thứ Năm 2026-10-01", system)  # 01/10/2026 is a Thursday
        self.assertIn("Ngày mai: Thứ Sáu 2026-10-02", system)
        self.assertIn("Thứ Hai 2026-09-28", system)  # this week's Monday
        self.assertIn("Chủ nhật 2026-10-11", system)  # next week's Sunday
        self.assertIn("2026-10-01T11:00:00+07:00", system)
        self.assertIn("đến giờ", system)
        self.assertIn("Demo An", system)

    def test_v2_tags_tool_kind(self):
        meta = {**UNSEEN, "name": "sys.ask_missing_info", "kind": "meta"}
        read = {**UNSEEN, "kind": "read"}
        descriptions = [t["function"]["description"] for t in to_chat_tools([UNSEEN, read, meta], "v2")]
        self.assertTrue(descriptions[0].startswith("[ghi] Invented tool"))
        self.assertTrue(descriptions[1].startswith("[đọc] "))
        self.assertTrue(descriptions[2].startswith("Invented tool"))
        self.assertTrue(to_chat_tools([UNSEEN])[0]["function"]["description"].startswith("Invented tool"))

    def test_unknown_version_and_bad_time(self):
        with self.assertRaises(ValueError):
            build_messages(request(), [], "v9")
        self.assertEqual(calendar_facts("garbage")["today"], "")

    def test_template_kwargs_reach_the_template(self):
        seen = {}

        class Spy(FakeTokenizer):
            def apply_chat_template(self, messages, tools=None, add_generation_prompt=False, tokenize=False, **kw):
                seen.update(kw)
                return super().apply_chat_template(messages, tools, add_generation_prompt, tokenize)

        render_prompt(build_messages(request(), []), [], Spy(), template_kwargs={"enable_thinking": False})
        self.assertEqual(seen, {"enable_thinking": False})


class PromptV3Tests(unittest.TestCase):  # L1 step 2 (decision #105)
    def test_hints_list_parsed_spoken_numbers_and_times(self):
        self.assertEqual(value_hints("chuyển hai trăm năm mươi nghìn lúc tám giờ tối mai", CONTEXT["current_time"]),
                         "[gợi ý: số 250000; giờ 2026-10-02T20:00:00+07:00]")
        self.assertEqual(value_hints("bật đèn bếp", CONTEXT["current_time"]), "")
        self.assertEqual(value_hints("đặt 26 độ", CONTEXT["current_time"]), "")  # digits already literal
        self.assertEqual(value_hints("tám giờ nhé", CONTEXT["current_time"]), "")  # ambiguous hour: no hint
        self.assertEqual(value_hints("không, tắt một đèn tầng hai", CONTEXT["current_time"]), "")  # not slot values

    def test_v3_is_v1_plus_hints_on_user_turns_only(self):
        history = [{"role": "user", "text": "nhắc tôi lúc sáu giờ sáng mai"},
                   {"role": "assistant", "text": "ok", "tool_calls": [], "tool_results": []}]
        req = Request("s1", "chuyển ba trăm nghìn", CONTEXT, history)
        v1, v3 = build_messages(req, [], "v1"), build_messages(req, [], "v3")
        self.assertEqual(v1[0], v3[0])  # system byte-identical to v1
        self.assertEqual(v3[1]["content"], "nhắc tôi lúc sáu giờ sáng mai\n[gợi ý: giờ 2026-10-02T06:00:00+07:00]")
        self.assertEqual(v3[-1]["content"], "chuyển ba trăm nghìn\n[gợi ý: số 300000]")
        self.assertEqual(v1[2], v3[2])
        self.assertEqual(to_chat_tools([UNSEEN], "v3"), to_chat_tools([UNSEEN], "v1"))
        self.assertEqual(build_messages(request(), [], "v3"), build_messages(request(), [], "v1"))  # nothing to hint


class PromptV4Tests(unittest.TestCase):  # decision #124
    def test_v4_is_v3_plus_one_search_rule(self):
        req = Request("s1", "chuyển ba trăm nghìn cho Sếp Dũng", CONTEXT, [])
        v1, v3, v4 = (build_messages(req, [], v) for v in ("v1", "v3", "v4"))
        self.assertEqual(v4[1:], v3[1:])  # same user turns and hints
        self.assertIn("nguyên văn", v4[0]["content"])
        self.assertNotIn("nguyên văn", v1[0]["content"])
        rule_free = v4[0]["content"].replace(V4_RULE + "\n", "")
        self.assertEqual(rule_free, v1[0]["content"])  # nothing else in the system prompt changes
        self.assertEqual(to_chat_tools([UNSEEN], "v4"), to_chat_tools([UNSEEN], "v1"))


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


class AttachRationalesTests(unittest.TestCase):  # #177: the think block of an earlier step stays in the prompt
    def test_rationales_land_on_this_samples_assistant_turns_only(self):
        from lifemate.context_builder import attach_rationales
        history = [{"role": "user", "text": "chào"},
                   {"role": "assistant", "text": "ok", "tool_calls": [{"name": "lamp.list", "arguments": {}}],
                    "tool_results": [{"ok": True}]}]
        obs = [Observation(ToolCall("lamp.list", {}), {"ok": True}, True),
               Observation(ToolCall("lamp.set", {"id": "k"}), {"ok": True}, True)]
        messages = attach_rationales(build_messages(request(history), obs), [" Cần ID đèn.\n", None])
        assistants = [m for m in messages if m["role"] == "assistant"]
        self.assertEqual(len(assistants), 3)
        self.assertNotIn("reasoning_content", assistants[0])  # history turn, never this sample's rationale
        self.assertEqual(assistants[1]["reasoning_content"], "Cần ID đèn.")  # trimmed like the template does
        self.assertNotIn("reasoning_content", assistants[2])
        with self.assertRaises(ValueError):
            attach_rationales(build_messages(request(), obs), ["a", "b", "c"])


if __name__ == "__main__":
    unittest.main()


class PromptV5Tests(unittest.TestCase):  # v2.1 #8
    def test_v5_tags_kind_and_id_provenance(self):
        tool = {"name": "pet.book", "kind": "write", "description": "Đặt lịch",
                "parameters": {"type": "object", "properties": {"pet_id": {"type": "string", "x-ref": "pet.pets"}}}}
        description = to_chat_tools([tool], "v5")[0]["function"]["description"]
        self.assertTrue(description.startswith("[GHI] Đặt lịch"))
        self.assertIn("pet_id: ID lấy từ kết quả pet.pets", description)
        self.assertEqual(to_chat_tools([tool], "v3")[0]["function"]["description"], "Đặt lịch")

    def test_v5_adds_elapsed_minutes_and_v3_hints_are_unchanged(self):
        from lifemate.context_builder import value_hints
        now = "2026-10-31T17:05:00+07:00"
        self.assertIn("đã 35 phút", value_hints("chạy từ bốn rưỡi đến giờ", now, elapsed=True))
        self.assertNotIn("phút", value_hints("chạy từ bốn rưỡi đến giờ", now))
        v3 = build_messages(request(), [], "v3")
        v5 = build_messages(request(), [], "v5")
        self.assertEqual(v3[0], v5[0])  # same (v1) system prompt


class PromptV6Tests(unittest.TestCase):  # v5 T6-a (D2, #232): 14-day calendar in the system prompt
    def test_v6_is_v3_plus_a_fourteen_day_calendar_line(self):
        v3 = build_messages(Request("s1", "mai họp lúc tám giờ sáng", CONTEXT, []), [], "v3")
        v6 = build_messages(Request("s1", "mai họp lúc tám giờ sáng", CONTEXT, []), [], "v6")
        self.assertEqual(v6[1:], v3[1:])  # user turns and hints byte-identical to v3
        line = next(l for l in v6[0]["content"].splitlines() if l.startswith("- Lịch"))
        self.assertEqual(v6[0]["content"], v3[0]["content"].replace("\n- Vị trí", f"\n{line}\n- Vị trí", 1))
        days = line.removeprefix("- Lịch 14 ngày: ").split(", ")
        self.assertEqual((len(days), days[0], days[3], days[-1]),
                         (14, "Thứ Năm 2026-10-01 (hôm nay)", "Chủ nhật 2026-10-04", "Thứ Tư 2026-10-14"))
