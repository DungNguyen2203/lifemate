import copy
import json
import random
import re
import unittest

from lifemate.catalog import tools_for_sample
from tests.helpers import catalog_fixture, record_fixture
from training.augment import (AugmentConfig, augment_record, drop_unused_apps, empty_read_counterfactual,
                              rejected_variant, rename_record, two_candidates_counterfactual,
                              uninstall_counterfactual)
from training.prepare_planner_data import examples_for_record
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


class MaskTests(unittest.TestCase):  # v2.1 #3 (Hammer function masking)
    def test_masked_names_are_meaningless_and_consistent(self):
        from training.augment import rename_record
        item, tools = rename_record(record(), tools_for_sample(catalog(), record()["context"]), random.Random(1), mask=True)
        names = {t["name"] for t in tools}
        self.assertIn("sys.ask_missing_info", names)
        others = [n for n in names if n != "sys.ask_missing_info"]
        self.assertTrue(all(re.fullmatch(r"app_[0-9a-f]{6}\.fn_[0-9a-f]{6}", n) for n in others), others)
        for t in tools:
            if t["name"] != "sys.ask_missing_info":
                self.assertTrue(all(k.startswith("arg_") for k in (t["parameters"].get("properties") or {})))
        set_call, ask = item["label"]["tool_calls"]
        self.assertIn(set_call["name"], names)
        target = next(t for t in tools if t["name"] == ask["arguments"]["tool_name"])
        self.assertTrue(set(ask["arguments"]["params"]) <= set(target["parameters"]["properties"]))
        self.assertEqual(sorted(set_call["arguments"].values()), ["bếp", "k"])  # values never change

    def test_param_descriptions_and_x_ref_follow_the_new_names(self):
        # 31/10 audit: 78 catalog param descriptions say "lấy từ <app.tool>" and 68 params carry an x-ref; both kept
        # the original names, so a renamed record pointed at a tool that does not exist and a masked one leaked it.
        data = catalog()
        lamp_set = data["apps"][0]["tools"][1]
        lamp_set["parameters"]["properties"]["id"]["description"] = "ID đèn, lấy từ lamp.list"
        lamp_set["parameters"]["properties"]["ids"] = {"type": "array", "items": {"type": "string", "x-ref": "lamp.devices"}}
        tools = tools_for_sample(data, record()["context"])
        for mask in (False, True):
            _, new = rename_record(record(), tools, random.Random(5), mask=mask)
            text = json.dumps([t for t in new if t["name"] != "sys.ask_missing_info"], ensure_ascii=False)
            self.assertNotIn("lamp.list", text, mask)
            self.assertNotIn('"lamp.devices"', text, mask)
            setter = next(t for t in new if "x-ref" in json.dumps(t))
            app = setter["name"].split(".")[0]
            props = setter["parameters"]["properties"]
            ref = next(v for v in props.values() if "x-ref" in v)
            self.assertEqual(ref["x-ref"], f"{app}.devices")  # collection kept: it must match result keys / returns
            self.assertEqual(next(v for v in props.values() if "items" in v)["items"]["x-ref"], f"{app}.devices")
            listing = next(t for t in new if t["kind"] == "read" and t["name"].startswith(app + "."))
            self.assertIn(listing["name"], ref["description"])

    def test_mask_prob_in_augment(self):
        _, tools = augment_record(record(), tools_for_sample(catalog(), record()["context"]), random.Random(0),
                                  AugmentConfig(mask_prob=1.0))
        self.assertTrue(any(t["name"].startswith("app_") for t in tools))
        self.assertTrue(AugmentConfig(mask_prob=0.5).active)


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



def cf_tools():
    return [{"name": "contacts.search", "kind": "read", "parameters": {
                "type": "object", "properties": {"query": {"type": "string"}}, "required": []}},
            {"name": "phone.call", "kind": "write", "parameters": {
                "type": "object", "properties": {"contact_id": {"type": "string", "x-ref": "contacts.contacts"},
                                                 "phone_number": {"type": "string"}}, "required": []}},
            {"name": "sys.ask_missing_info", "kind": "meta", "parameters": {"type": "object"}}]


def cf_record(calls=None, results=None):
    calls = calls or [{"name": "contacts.search", "arguments": {"query": "Minh"}},
                      {"name": "phone.call", "arguments": {"contact_id": "c_05"}}]
    results = results or [{"ok": True, "contacts": [{"id": "c_05", "name": "Minh", "relation": "bạn"}]}, {"ok": True}]
    return {"id": "r9", "audio": "audio/r9.wav", "audio_text": "gọi Minh", "history": [],
            "context": {**record_fixture()["context"],
                        "installed_apps": {"contacts": {"tools": ["contacts.search"]}, "phone": {"tools": ["phone.call"]}}},
            "label": {"tool_calls": calls, "tool_results": results}}


class CounterfactualTests(unittest.TestCase):  # D4 (#65)
    def test_uninstall_only_for_single_app_records(self):
        self.assertIsNone(uninstall_counterfactual(cf_record(), cf_tools()))
        item = cf_record([{"name": "phone.call", "arguments": {"phone_number": "0912"}}], [{"ok": True}])
        original = copy.deepcopy(item)
        new, tools = uninstall_counterfactual(item, cf_tools())
        self.assertEqual(item, original)
        self.assertEqual(list(new["context"]["installed_apps"]), ["contacts"])
        self.assertNotIn("phone.call", [t["name"] for t in tools])
        self.assertEqual(new["label"]["tool_calls"], [])
        self.assertEqual(new["label"]["tool_results"], [])
        self.assertNotEqual(new["id"], item["id"])

    def test_two_candidates_turn_the_write_into_a_final_ask(self):
        new, tools = two_candidates_counterfactual(cf_record(), cf_tools(), random.Random(0))
        found = new["label"]["tool_results"][0]["contacts"]
        self.assertEqual([c["id"] for c in found][0], "c_05")
        self.assertEqual(len({c["id"] for c in found}), 2)
        self.assertNotIn(found[1]["id"], json.dumps(cf_record()))  # a fresh ID in the same format
        self.assertRegex(found[1]["id"], r"^c_\d\d$")
        self.assertEqual(new["label"]["tool_calls"][-1], {"name": "sys.ask_missing_info", "arguments": {
            "tool_name": "phone.call", "params": ["contact_id"]}})
        self.assertEqual(len(new["label"]["tool_calls"]), 2)
        self.assertEqual(new["label"]["tool_results"][-1], {"ok": True, "waiting_for_user": True})

    def test_two_candidates_skip_actions_on_several_listed_items(self):  # "tắt hết đèn": a twin is one more item
        both = cf_record(calls=[{"name": "contacts.search", "arguments": {"query": "Minh"}},
                                {"name": "phone.call", "arguments": {"contact_id": "c_05"}},
                                {"name": "phone.call", "arguments": {"contact_id": "c_06"}}],
                         results=[{"ok": True, "contacts": [{"id": "c_05", "name": "Minh"}, {"id": "c_06", "name": "Lan"}]},
                                  {"ok": True}, {"ok": True}])
        self.assertIsNone(two_candidates_counterfactual(both, cf_tools(), random.Random(0)))
        unrelated = cf_record(calls=[{"name": "contacts.search", "arguments": {"query": "Minh"}},
                                     {"name": "phone.call", "arguments": {"phone_number": "0912"}}])
        self.assertIsNone(two_candidates_counterfactual(unrelated, cf_tools(), random.Random(0)))

    def test_two_candidates_twin_the_picked_item_of_a_longer_list(self):  # #238: unseen tools list many items
        listed = [{"id": "c_04", "name": "Lan", "relation": "vợ"}, {"id": "c_05", "name": "Minh", "relation": "bạn"},
                  {"id": "c_07", "name": "Hà", "relation": "sếp"}]
        item = cf_record(results=[{"ok": True, "contacts": listed}, {"ok": True}])
        new, _ = two_candidates_counterfactual(item, cf_tools(), random.Random(0))
        shown = new["label"]["tool_results"][0]["contacts"]
        self.assertEqual(len(shown), 4)
        twin = next(c for c in shown if c["id"] not in {"c_04", "c_05", "c_07"})
        self.assertEqual({k: v for k, v in twin.items() if k != "id"}, {"name": "Minh", "relation": "bạn"})
        self.assertEqual(new["label"]["tool_calls"][-1]["arguments"], {"tool_name": "phone.call", "params": ["contact_id"]})
        self.assertEqual(new["no_target_steps"], [0])  # the read is the original's step: shown, not trained twice
        self.assertEqual(new["rationale_id"], "r9")

    def test_fresh_ids_for_ids_without_a_number(self):
        from training.augment import _fresh_ids
        self.assertEqual(_fresh_ids("light_bedroom", {"x": "light_bedroom2"}, 1), ["light_bedroom3"])
        self.assertEqual(_fresh_ids("c_05", {"x": "c_06"}, 2), ["c_07", "c_08"])

    def test_empty_read_then_list_then_pick(self):
        new, _ = empty_read_counterfactual(cf_record(), cf_tools(), random.Random(0))
        calls, results = new["label"]["tool_calls"], new["label"]["tool_results"]
        self.assertEqual([c["name"] for c in calls], ["contacts.search", "contacts.search", "phone.call"])
        self.assertEqual(calls[0]["arguments"]["query"], "Ninh")  # misheard initial, shown but never a target
        self.assertEqual(results[0], {"ok": True, "contacts": []})
        self.assertEqual(calls[1]["arguments"], {})
        listed = results[1]["contacts"]
        self.assertIn({"id": "c_05", "name": "Minh", "relation": "bạn"}, listed)
        self.assertEqual(len({c["id"] for c in listed}), len(listed))
        self.assertNotIn("Minh", [c["name"] for c in listed if c["id"] != "c_05"])
        self.assertEqual(calls[2], cf_record()["label"]["tool_calls"][1])
        self.assertEqual(new["no_target_steps"], [0])

    def test_mishear_survives_diacritic_insensitive_search(self):
        from training.augment import _mishear, _plain
        self.assertEqual(_mishear("Sếp Dũng"), "Sếp Giũng")
        self.assertEqual(_mishear("chị Trang"), "chị Chang")
        self.assertEqual(_mishear("Lan ạ"), "Nan ạ")
        self.assertIsNone(_mishear("Ánh"))
        self.assertEqual(_mishear("Nam Nhung"), "Lam Nhung")
        self.assertEqual(_plain("Đặng Ánh"), "dang anh")

    def test_no_target_steps_are_shown_but_not_trained(self):
        new, tools = empty_read_counterfactual(cf_record(), cf_tools(), random.Random(0))
        steps = [e["step"] for e in examples_for_record(new, tools=tools)]
        self.assertEqual(steps, [1, 2, 3])

    def test_build_examples_adds_counterfactual_records_only_when_asked(self):
        data = {"apps": [{"id": a, "tools": [t for t in cf_tools() if t["name"].startswith(a + ".")]}
                         for a in ("contacts", "phone", "sys")]}
        plain = build_examples([cf_record()], data, {"r9"})
        self.assertEqual({e["id"] for e in plain}, {"r9"})
        mixed = build_examples([cf_record()], data, {"r9"},
                               augment=AugmentConfig(ask_cf_prob=1.0, empty_read_prob=1.0, uninstall_prob=1.0))
        self.assertEqual({e["id"] for e in mixed}, {"r9", "r9#ask_cf", "r9#empty_read"})
        self.assertEqual(len(mixed), len(plain) + 2 + 3)  # ask_cf: the ask and the stop after it

    def test_counterfactual_context_keeps_the_original_step_rationale(self):  # think0 (#177) + ask_cf
        data = {"apps": [{"id": a, "tools": [t for t in cf_tools() if t["name"].startswith(a + ".")]}
                         for a in ("contacts", "phone", "sys")]}
        out = build_examples([cf_record()], data, {"r9"}, augment=AugmentConfig(ask_cf_prob=1.0), thinking=True,
                             rationales={"r9#0": "Tìm Minh trong danh bạ."}, think_max_step=0)
        ask = next(e for e in out if e["id"] == "r9#ask_cf" and e["step"] == 1)
        turns = [m for m in ask["messages"] if m["role"] == "assistant"]
        self.assertEqual(turns[-1].get("reasoning_content"), "Tìm Minh trong danh bạ.")
        self.assertNotIn("</think>", ask["target"])
        self.assertIn("sys.ask_missing_info", ask["target"])



class ThinkingTargetTests(unittest.TestCase):  # #148
    def test_targets_carry_the_step_rationale_then_close_think(self):
        data, ids = catalog(), {"r1"}
        plain = build_examples([record()], data, ids)
        rationales = {"r1#0": "Cần bật đèn nên gọi lệnh bật."}
        thought = build_examples([record()], data, ids, thinking=True, rationales=rationales)
        self.assertEqual(len(thought), len(plain))
        self.assertEqual(thought[0]["target"], "Cần bật đèn nên gọi lệnh bật.\n</think>\n\n" + plain[0]["target"])
        self.assertEqual(thought[-1]["target"], "\n</think>\n\n" + plain[-1]["target"])  # no rationale: empty
        self.assertNotIn("</think>", plain[0]["target"])

    def test_rationale_max_step_keeps_only_early_steps(self):
        import argparse
        import tempfile
        from pathlib import Path

        from training.train_planner import _rationales

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "r.json"
            path.write_text(json.dumps({"a#0": "x", "a#1": "y", "b_1#0": "z"}), encoding="utf-8")
            args = argparse.Namespace(rationales=path, rationale_max_step=0)
            self.assertEqual(_rationales(args), {"a#0": "x", "b_1#0": "z"})
            args.rationale_max_step = None
            self.assertEqual(len(_rationales(args)), 3)


if __name__ == "__main__":
    unittest.main()
