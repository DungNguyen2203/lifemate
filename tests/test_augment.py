import copy
import json
import random
import unittest

from lifemate.catalog import tools_for_sample
from tests.helpers import catalog_fixture
from training.augment import (AugmentConfig, augment_record, drop_unused_apps, rejected_variant,
                              rename_record)
from training.train_planner import build_examples, merge_catalogs


def catalog():
    data = catalog_fixture()
    data["apps"].append({"id": "radio", "tools": [
        {"name": "radio.play_station", "kind": "write", "description": "Phát kênh; cần station_id từ radio.list",
         "parameters": {"type": "object", "required": ["station_id"],
                        "properties": {"station_id": {"type": "string"}, "volume": {"type": "integer"}}}},
        {"name": "radio.list", "kind": "read", "description": "Danh sách kênh", "parameters": {"type": "object"}}]})
    data["apps"][0]["tools"][1]["description"] = "Đặt đèn theo id lấy từ lamp.list"
    return data


def record():
    return {"id": "r1", "audio": "audio/r1/r1.wav", "audio_text": "bật đèn và hỏi kênh",
            "context": {"current_time": "2026-10-01T10:00:00+07:00", "timezone": "Asia/Ho_Chi_Minh",
                        "location": {"lat": 10, "lng": 106},
                        "user_profile": {"name": "Demo", "home_address": "H", "work_address": "W", "city": "C"},
                        "installed_apps": {"lamp": {"tools": ["lamp.list", "lamp.set"]},
                                           "radio": {"tools": ["radio.play_station", "radio.list"]}}},
            "history": [{"role": "user", "audio": "audio/r1/r1_u1.wav", "audio_text": "chào"},
                        {"role": "assistant", "text": "Chào", "tool_calls": [{"name": "lamp.list", "arguments": {}}],
                         "tool_results": [{"ok": True}]}],
            "label": {"tool_calls": [{"name": "lamp.set", "arguments": {"id": "k", "note": "bếp"}},
                                     {"name": "sys.ask_missing_info",
                                      "arguments": {"tool_name": "radio.play_station", "params": ["station_id"]}}],
                      "tool_results": [{"ok": True}, {"ok": True}], "final_state": {}}}


class AugmentTests(unittest.TestCase):
    def setUp(self):
        self.item, self.tools = record(), tools_for_sample(catalog(), record()["context"])

    def test_rename_is_consistent_everywhere(self):
        before = copy.deepcopy(self.item)
        item, tools = rename_record(self.item, self.tools, random.Random(3))
        self.assertEqual(self.item, before)  # original untouched
        names = {t["name"] for t in tools}
        self.assertIn("sys.ask_missing_info", names)
        self.assertFalse(names & {"lamp.set", "radio.play_station"})
        installed = {n for e in item["context"]["installed_apps"].values() for n in e["tools"]}
        self.assertEqual(installed | {"sys.ask_missing_info"}, names)
        set_call, ask = item["label"]["tool_calls"]
        self.assertIn(set_call["name"], names)
        self.assertEqual(sorted(set_call["arguments"].values()), ["bếp", "k"])  # values never change
        target = next(t for t in tools if t["name"] == ask["arguments"]["tool_name"])
        self.assertEqual(ask["arguments"]["params"], target["parameters"]["required"])
        self.assertIn(item["history"][1]["tool_calls"][0]["name"], names)
        play = next(t for t in tools if t["name"] == ask["arguments"]["tool_name"])
        listing = item["history"][1]["tool_calls"][0]["name"]
        self.assertNotIn("radio.list", play["description"])
        self.assertNotIn("lamp.list", json.dumps(tools, ensure_ascii=False).replace(listing, ""))

    def test_parameter_rename_follows_schema_lists(self):
        _, tools = rename_record(self.item, self.tools, random.Random(0))
        play = next(t for t in tools if t["description"].startswith("Phát kênh"))
        params = play["parameters"]
        self.assertEqual(set(params["required"]), {"station_ref"})
        self.assertEqual(set(params["properties"]), {"station_ref", "volume"})
        self.assertIn("station_ref", play["description"])

    def test_drop_keeps_every_used_app(self):
        item = record()
        item["label"]["tool_calls"] = [{"name": "lamp.set", "arguments": {"id": "k"}}]
        item["label"]["tool_results"] = [{"ok": True}]
        kept, tools = drop_unused_apps(item, tools_for_sample(catalog(), item["context"]), random.Random(0), 1.0)
        self.assertEqual(list(kept["context"]["installed_apps"]), ["lamp"])
        self.assertEqual({t["name"] for t in tools}, {"lamp.list", "lamp.set", "sys.ask_missing_info"})
        kept, _ = drop_unused_apps(self.item, self.tools, random.Random(0), 1.0)  # radio used by the ask
        self.assertEqual(set(kept["context"]["installed_apps"]), {"lamp", "radio"})

    def test_shuffle_keeps_system_tool_last(self):
        for seed in range(5):
            _, tools = augment_record(self.item, self.tools, random.Random(seed), AugmentConfig(shuffle_tools=True))
            self.assertEqual(tools[-1]["name"], "sys.ask_missing_info")
            self.assertEqual({t["name"] for t in tools}, {t["name"] for t in self.tools})

    def test_rejected_variant(self):
        bad, rejection = rejected_variant({"name": "radio.play_station", "arguments": {"station_id": "s"}}, self.tools)
        self.assertEqual(bad, {"name": "radio.play_station", "arguments": {}})
        self.assertEqual(rejection, {"ok": False, "error": "thiếu tham số bắt buộc: station_id"})
        self.assertIsNone(rejected_variant({"name": "lamp.list", "arguments": {}}, self.tools))
        self.assertIsNone(rejected_variant({"name": "sys.ask_missing_info", "arguments": {}}, self.tools))


class BuildExamplesTests(unittest.TestCase):
    def test_defaults_unchanged_and_recovery_adds_rejected_context(self):
        data, ids = catalog(), {"r1"}
        plain = build_examples([record()], data, ids)
        self.assertEqual([e["target"] for e in plain][-1], "Đã xong.")
        self.assertFalse(any(e.get("recovery") for e in plain))
        mixed = build_examples([record()], data, ids, augment=AugmentConfig(recovery_prob=1.0), prompt_version="v2")
        recovery = [e for e in mixed if e.get("recovery")]
        self.assertEqual(len(recovery), 1)  # lamp.set has no required arg; the ask is never corrupted
        self.assertTrue(any("Ngày mai" in m["content"] for m in mixed[0]["messages"] if m["role"] == "system"))

    def test_merge_catalogs_rejects_clashes(self):
        extra = {"apps": [{"id": "novel", "tools": [{"name": "novel.go", "parameters": {"type": "object"}}]},
                          {"id": "sys", "tools": []}]}
        merged = merge_catalogs(catalog(), extra)
        self.assertEqual(merged["apps"][-1]["id"], "novel")
        with self.assertRaisesRegex(ValueError, "reuses"):
            merge_catalogs(catalog(), {"apps": [{"id": "lamp2", "tools": [{"name": "lamp.set"}]}]})


if __name__ == "__main__":
    unittest.main()
