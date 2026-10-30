import json
import random
import unittest

from training.synth_data import (app_errors, app_prompt, assemble_record, extract_json, history_errors,
                                 pick_scenario, record_errors, record_prompt)

APP = {"id": "pet_care", "name_vi": "Chăm thú cưng", "group": "life", "description": "Đặt lịch cho thú cưng",
       "tools": [{"name": "pet_care.list_pets", "kind": "read", "description": "Danh sách thú cưng",
                  "parameters": {"type": "object", "properties": {}}},
                 {"name": "pet_care.book_grooming", "kind": "write", "description": "Đặt lịch tắm",
                  "parameters": {"type": "object", "required": ["pet_id", "time"],
                                 "properties": {"pet_id": {"type": "string", "x-ref": "pet_care.pets"},
                                                "time": {"type": "string", "format": "date-time"},
                                                "note": {"type": "string", "x-match": "fuzzy"},
                                                "size": {"type": "string", "enum": ["small", "large"]}}}}]}
ASK = {"name": "sys.ask_missing_info", "kind": "meta", "parameters": {"type": "object", "required": ["tool_name", "params"],
       "properties": {"tool_name": {"type": "string"}, "params": {"type": "array"}}}}
TOOLS = {t["name"]: t for t in APP["tools"]} | {ASK["name"]: ASK}
CONTEXT = {"current_time": "2026-10-01T10:00:00+07:00", "timezone": "Asia/Ho_Chi_Minh", "location": {"lat": 1, "lng": 2},
           "user_profile": {"name": "Demo"}, "installed_apps": {"other": {"tools": []}}}


def reply(calls, results, history=()):
    return {"history": list(history), "audio_text": "tắm cho bé Mực lúc 5 giờ chiều mai",
            "tool_calls": calls, "tool_results": results}


LIST = {"name": "pet_care.list_pets", "arguments": {}}
BOOK = {"name": "pet_care.book_grooming", "arguments": {"pet_id": "p7", "time": "2026-10-02T17:00:00+07:00"}}
PETS = {"ok": True, "pets": [{"id": "p7", "name": "Mực"}]}


class SynthAppTests(unittest.TestCase):
    def test_valid_app_passes(self):
        self.assertEqual(app_errors(APP, set()), [])

    def test_app_problems_are_reported(self):
        self.assertTrue(app_errors(APP, {"pet_care.list_pets"}))  # clashes with an existing tool
        self.assertTrue(app_errors({"id": "Bad App", "tools": []}, set()))
        self.assertTrue(app_errors({"id": "sys", "tools": []}, set()))
        broken = json.loads(json.dumps(APP))
        broken["tools"][1]["parameters"]["required"] = ["missing"]
        broken["tools"][0]["name"] = "other.list"
        broken["tools"][1]["parameters"]["properties"]["size"]["type"] = "enumish"
        self.assertEqual(len(app_errors(broken, set())), 3)

    def test_prompt_carries_exemplar_and_rules(self):
        prompt = app_prompt("chăm sóc thú cưng", 2, [APP])
        self.assertIn("pet_care.book_grooming", prompt)
        self.assertIn("x-one-of", prompt)


class SynthRecordTests(unittest.TestCase):
    def record(self, calls, results, history=()):
        return assemble_record(3, reply(calls, results, history), CONTEXT, {"pet_care": {"tools": list(TOOLS)[:2]}})

    def test_assembled_record_has_train_format_and_passes(self):
        record = self.record([LIST, BOOK], [PETS, {"ok": True}],
                             [{"role": "user", "audio_text": "chào"}, {"role": "assistant", "text": "Chào bạn"}])
        self.assertEqual(record["id"], "synth_00003")
        self.assertEqual(record["history"][0]["audio"], "synthetic/synth_00003_u1.wav")
        self.assertEqual(record["context"]["installed_apps"], {"pet_care": {"tools": list(TOOLS)[:2]}})
        self.assertEqual(record_errors(record, TOOLS) + history_errors(record, TOOLS), [])

    def test_invented_ids_and_short_times_rejected(self):
        invented = self.record([BOOK], [{"ok": True}])
        self.assertTrue(any("not returned" in e for e in record_errors(invented, TOOLS)))
        short = dict(BOOK, arguments={"pet_id": "p7", "time": "2026-10-02T17:00"})
        self.assertTrue(any("date-time" in e for e in record_errors(self.record([LIST, short], [PETS, {"ok": True}]), TOOLS)))

    def test_ask_rules(self):
        ask = {"name": "sys.ask_missing_info", "arguments": {"tool_name": "pet_care.book_grooming", "params": ["time"]}}
        self.assertEqual(record_errors(self.record([LIST, ask], [PETS, {"ok": True}]), TOOLS), [])
        fake = dict(ask, arguments={"tool_name": "pet_care.book_grooming", "params": ["hour"]})
        self.assertTrue(record_errors(self.record([fake], [{"ok": True}]), TOOLS))
        early = self.record([ask, LIST], [{"ok": True}, PETS])
        self.assertTrue(any("last call" in e for e in record_errors(early, TOOLS)))

    def test_shape_problems_rejected(self):
        self.assertTrue(record_errors(self.record([LIST], []), TOOLS))
        self.assertTrue(record_errors(self.record([{"name": "tv.on", "arguments": {}}], [{"ok": True}]), TOOLS))
        self.assertTrue(record_errors(self.record([LIST], [{"ok": False}]), TOOLS))
        unknown = dict(BOOK, arguments={**BOOK["arguments"], "repeat": "daily"})
        self.assertTrue(record_errors(self.record([LIST, unknown], [PETS, {"ok": True}]), TOOLS))
        self.assertTrue(history_errors(self.record([], [], [{"role": "user", "audio_text": ""}]), TOOLS))
        repeated = self.record([], [])
        repeated["history"] = [{"role": "user", "audio_text": " " + repeated["audio_text"]}]
        self.assertEqual(history_errors(repeated, TOOLS), ["history already contains the current request"])

    def test_extract_json_and_prompts(self):
        self.assertEqual(extract_json('Đây:\n```json\n{"a": {"b": 1}}\n```'), {"a": {"b": 1}})
        with self.assertRaises(ValueError):
            extract_json("không có json")
        self.assertIn("2026-10-01T10:00:00+07:00", record_prompt(list(TOOLS.values()), CONTEXT, "act", 1))
        self.assertIn(pick_scenario(random.Random(0)), ("act", "multi", "read_only", "ask_missing", "out_of_scope"))


class RationaleTests(unittest.TestCase):  # #148
    def test_prompt_shows_gold_and_filter_rejects_names_and_markup(self):
        from tests.helpers import record_fixture
        from training.synth_data import rationale_errors, rationale_prompt

        record, tools = record_fixture(), APP["tools"]
        gold = {"name": "pet_care.book_grooming", "arguments": {"pet_id": "p1", "time": "2026-10-02T09:00:00+07:00"}}
        record["label"]["tool_calls"] = [gold]
        self.assertIn('"pet_id": "p1"', rationale_prompt(record, tools, 0))
        self.assertIn('{"name": "pet_care.list_pets", "description": "Danh sách thú cưng"}',
                      rationale_prompt(record, tools, 0))  # uncalled tool: no schema (7792, 8192 window)
        self.assertIn('"name": "pet_care.book_grooming", "kind"', rationale_prompt(record, tools, 0))
        self.assertIn("dừng", rationale_prompt(record, tools, 1))
        self.assertNotIn("Không giải thích thêm", rationale_prompt(record, tools, 0))
        self.assertEqual(rationale_errors("Người dùng muốn tắm cho thú cưng p1 lúc 9 giờ mai.", tools, gold), [])
        self.assertEqual(rationale_errors("Gọi pet_care.book_grooming.", tools, gold),
                         ["names tool pet_care.book_grooming"])
        self.assertEqual(rationale_errors("Đã có pet_id nên đặt.", tools, gold), ["names parameter pet_id"])
        self.assertEqual(rationale_errors('{"x": 1}', tools, None), ["markup or JSON"])
        self.assertEqual(rationale_errors(" ", tools, None), ["empty"])
        self.assertEqual(rationale_errors(None, tools, None), ["empty"])

    def test_rationale_reply_formats_seen_in_7895(self):
        from training.synth_data import parse_rationale

        self.assertEqual(parse_rationale('{"rationale": "Vì trời mưa."}'), "Vì trời mưa.")
        self.assertEqual(parse_rationale('{ "ration": "Vì trời mưa." }'), "Vì trời mưa.")
        self.assertEqual(parse_rationale(" Vì trời mai có mưa nên dời lịch. "), "Vì trời mai có mưa nên dời lịch.")
        self.assertIsNone(parse_rationale('{"a": "x", "b": "y"}'))
        self.assertIsNone(parse_rationale('{"rationale": '))


if __name__ == "__main__":
    unittest.main()
