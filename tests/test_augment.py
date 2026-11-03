import copy
import json
import random
import re
import unittest
from dataclasses import asdict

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


def cf_listed():
    return [{"id": "c_04", "name": "Lan", "relation": "vợ", "phone": "0911000004"},
            {"id": "c_05", "name": "Minh", "relation": "bạn", "phone": "0911000005"},
            {"id": "c_07", "name": "Hà", "relation": "sếp", "phone": "0911000007"}]


def cf_data():
    return {"apps": [{"id": a, "tools": [t for t in cf_tools() if t["name"].startswith(a + ".")]}
                     for a in ("contacts", "phone", "sys")]}


class DescribedTwinTests(unittest.TestCase):  # #320 group B: ask when >= 2 items still match what the user said
    def variants(self, text="gọi Minh", seed=0, **kwargs):
        from training.augment import described_twin_counterfactual
        item = cf_record(results=[{"ok": True, "contacts": cf_listed()}, {"ok": True}], **kwargs)
        item["audio_text"] = text
        original = copy.deepcopy(item)
        out = described_twin_counterfactual(item, cf_tools(), random.Random(seed))
        self.assertEqual(item, original)
        return out

    def test_ask_side_renames_the_picked_item_and_adds_a_twin_neither_matches_exactly(self):
        (ask, _), _ = self.variants()
        self.assertEqual(ask["id"], "r9#desc_ask")
        shown = ask["label"]["tool_results"][0]["contacts"]
        self.assertEqual(len(shown), 4)
        picked = next(c for c in shown if c["id"] == "c_05")
        twin = next(c for c in shown if c["id"] not in {"c_04", "c_05", "c_07"})
        self.assertRegex(twin["id"], r"^c_\d\d$")
        for contact in (picked, twin):
            self.assertTrue(contact["name"].startswith("Minh "), contact)
        self.assertNotEqual(picked["name"], twin["name"])
        self.assertEqual(ask["label"]["tool_calls"], [cf_record()["label"]["tool_calls"][0], {
            "name": "sys.ask_missing_info", "arguments": {"tool_name": "phone.call", "params": ["contact_id"]}}])
        self.assertEqual(ask["label"]["tool_results"][-1], {"ok": True, "waiting_for_user": True})
        self.assertEqual(ask["no_target_steps"], [0])
        self.assertEqual(ask["rationale_id"], "r9")

    def test_act_side_keeps_the_exact_name_and_the_gold_calls(self):  # "Kevin Park" vs "Kevin Parker"
        _, (act, _) = self.variants()
        self.assertEqual(act["id"], "r9#desc_act")
        self.assertEqual(act["label"]["tool_calls"], cf_record()["label"]["tool_calls"])
        shown = act["label"]["tool_results"][0]["contacts"]
        self.assertIn(cf_listed()[1], shown)
        twin = next(c for c in shown if c["id"] not in {"c_04", "c_05", "c_07"})
        self.assertTrue(twin["name"].startswith("Minh ") and twin["name"] != "Minh")
        self.assertNotEqual(twin["phone"], "0911000005")
        self.assertEqual(act["no_target_steps"], [0, 2])  # only the write is a target
        self.assertEqual(act["rationale_id"], "r9")

    def test_suffixes_never_come_from_the_user_s_words(self):
        from training.augment import _plain
        for seed in range(30):
            (ask, _), (act, _) = self.variants("gọi Minh ở công ty hàng xóm", seed)
            names = [c["name"] for v in (ask, act) for c in v["label"]["tool_results"][0]["contacts"]]
            for name in names:
                if name.startswith("Minh "):
                    self.assertNotIn(_plain(name[5:]), _plain("gọi Minh ở công ty hàng xóm"))

    def test_contacts_get_a_relation_that_matches_the_suffix(self):
        (ask, _), (act, _) = self.variants()
        for variant in (ask, act):
            for contact in variant["label"]["tool_results"][0]["contacts"]:
                if contact["name"].startswith("Minh "):
                    self.assertEqual(contact["relation"], contact["name"][5:])

    def test_skipped_unless_the_name_is_said_as_a_whole_phrase(self):
        self.assertIsNone(self.variants("gọi bạn tôi"))
        self.assertIsNone(self.variants("gọi Minhh"))
        self.assertIsNotNone(self.variants("Gọi dùm tôi MINH, nha."))

    def test_skipped_when_the_user_names_the_item_s_relation(self):  # the said relation picks it already
        self.assertIsNone(self.variants("gọi Minh bạn tôi"))

    def test_skipped_when_the_action_uses_several_listed_items(self):
        both = cf_record(calls=[{"name": "contacts.search", "arguments": {}},
                                {"name": "phone.call", "arguments": {"contact_id": "c_05"}},
                                {"name": "phone.call", "arguments": {"contact_id": "c_04"}}],
                         results=[{"ok": True, "contacts": cf_listed()}, {"ok": True}, {"ok": True}])
        both["audio_text"] = "gọi Minh rồi gọi Lan"
        from training.augment import described_twin_counterfactual
        self.assertIsNone(described_twin_counterfactual(both, cf_tools(), random.Random(0)))

    def test_devices_get_a_place_suffix(self):
        from training.augment import described_twin_counterfactual
        tools = [{"name": "home.list", "kind": "read", "parameters": {"type": "object", "properties": {}}},
                 {"name": "home.set", "kind": "write", "parameters": {"type": "object", "properties": {
                     "device_id": {"type": "string", "x-ref": "home.devices"}}}},
                 {"name": "sys.ask_missing_info", "kind": "meta", "parameters": {"type": "object"}}]
        lamp = {"id": "light_bedroom", "name": "đèn phòng ngủ", "room": "phòng ngủ", "state": {"power": "off"}}
        item = cf_record(calls=[{"name": "home.list", "arguments": {}}, {"name": "home.set", "arguments": {"device_id": "light_bedroom"}}],
                         results=[{"ok": True, "devices": [lamp]}, {"ok": True}])
        item["audio_text"] = "bật đèn phòng ngủ"
        (ask, _), _ = described_twin_counterfactual(item, tools, random.Random(0))
        shown = ask["label"]["tool_results"][0]["devices"]
        self.assertEqual({d["id"] for d in shown}, {"light_bedroom", "light_bedroom2"})
        from training.augment import PLACE_SUFFIXES
        self.assertTrue(all(d["name"][len("đèn phòng ngủ "):] in PLACE_SUFFIXES for d in shown))


class HistorySearchTests(unittest.TestCase):  # #320 group D: an ID already in the history is not searched again
    def record(self, calls=None, results=None):
        return cf_record(calls, results or [{"ok": True, "contacts": [cf_listed()[1]]}, {"ok": True}])

    def test_the_search_moves_into_a_new_history_turn(self):
        from training.augment import history_search_counterfactual
        item = self.record()
        original = copy.deepcopy(item)
        new, tools = history_search_counterfactual(item, cf_tools())
        self.assertEqual(item, original)
        self.assertEqual(tools, cf_tools())
        self.assertEqual(new["id"], "r9#hist_search")
        user, assistant = new["history"][-2:]
        self.assertEqual(user["role"], "user")
        self.assertEqual(user["audio_text"], "Tìm số của Minh")
        self.assertEqual(assistant, {"role": "assistant", "text": "Số của Minh là 0911000005.",
                                     "tool_calls": [original["label"]["tool_calls"][0]],
                                     "tool_results": [original["label"]["tool_results"][0]]})
        self.assertEqual(new["label"]["tool_calls"], [{"name": "phone.call", "arguments": {"contact_id": "c_05"}}])
        self.assertEqual(new["label"]["tool_results"], [{"ok": True}])
        self.assertEqual(new["audio_text"], item["audio_text"])

    def test_steps_before_the_search_stay_as_context(self):
        from training.augment import history_search_counterfactual
        alarm = {"name": "phone.call", "arguments": {"phone_number": "0912"}}
        item = self.record([alarm] + cf_record()["label"]["tool_calls"],
                           [{"ok": True}, {"ok": True, "contacts": [cf_listed()[1]]}, {"ok": True}])
        new, _ = history_search_counterfactual(item, cf_tools())
        self.assertEqual(new["label"]["tool_calls"], [alarm, cf_record()["label"]["tool_calls"][1]])
        self.assertEqual(new["no_target_steps"], [0])
        self.assertEqual(new["rationale_id"], "r9")
        self.assertNotIn("step_rationales", new)

    def test_a_first_step_search_gets_its_own_step_0_rationale(self):  # think0: the original's is about searching
        from training.augment import history_search_counterfactual
        new, _ = history_search_counterfactual(self.record(), cf_tools())
        self.assertNotIn("rationale_id", new)
        self.assertIn("c_05", new["step_rationales"][0])
        self.assertIn("Minh", new["step_rationales"][0])

    def test_skipped_without_a_used_contact_or_its_phone(self):
        from training.augment import history_search_counterfactual
        unused = self.record([{"name": "contacts.search", "arguments": {"query": "Minh"}},
                              {"name": "phone.call", "arguments": {"phone_number": "0912"}}])
        self.assertIsNone(history_search_counterfactual(unused, cf_tools()))
        no_phone = self.record(results=[{"ok": True, "contacts": [{"id": "c_05", "name": "Minh"}]}, {"ok": True}])
        self.assertIsNone(history_search_counterfactual(no_phone, cf_tools()))


class NewCounterfactualFlagTests(unittest.TestCase):  # #320
    def item(self):
        item = cf_record(results=[{"ok": True, "contacts": cf_listed()}, {"ok": True}])
        return item

    def test_flags_add_copies_only_when_asked(self):
        plain = build_examples([self.item()], cf_data(), {"r9"})
        self.assertEqual(plain, build_examples([self.item()], cf_data(), {"r9"}, augment=AugmentConfig()))
        mixed = build_examples([self.item()], cf_data(), {"r9"},
                               augment=AugmentConfig(desc_cf_prob=1.0, hist_search_prob=1.0))
        counts = {i: sum(e["id"] == i for e in mixed) for i in {e["id"] for e in mixed}}
        self.assertEqual(counts, {"r9": len(plain), "r9#desc_ask": 2, "r9#desc_act": 1, "r9#hist_search": 2})

    def test_history_search_step_0_thinks_with_its_own_rationale(self):
        out = build_examples([self.item()], cf_data(), {"r9"}, augment=AugmentConfig(hist_search_prob=1.0),
                             thinking=True, rationales={"r9#0": "Tìm Minh trong danh bạ."}, think_max_step=0)
        hist = [e for e in out if e["id"] == "r9#hist_search"]
        self.assertTrue(hist[0]["target"].startswith("Lịch sử") or "c_05" in hist[0]["target"].split("</think>")[0])
        self.assertNotIn("Tìm Minh trong danh bạ", hist[0]["target"])
        earlier = [m for m in hist[1]["messages"] if m["role"] == "assistant"][-1]
        self.assertNotIn("Tìm Minh trong danh bạ", earlier.get("reasoning_content") or "")
        self.assertIn("c_05", earlier.get("reasoning_content") or "")

    def test_cli_flags_reach_the_augment_config(self):
        from training.train_planner import _augment_config, _parser
        args = _parser().parse_args(["train", "--data-root", "d", "--split-file", "s", "--out", "o",
                                     "--uninstall-prob", "0.3", "--desc-cf-prob", "0.5", "--hist-search-prob", "0.4"])
        config = _augment_config(args)
        self.assertEqual((config.uninstall_prob, config.desc_cf_prob, config.hist_search_prob, config.ask_cf_prob),
                         (0.3, 0.5, 0.4, 0.0))
        defaults = _augment_config(_parser().parse_args(["train", "--data-root", "d", "--split-file", "s", "--out", "o"]))
        self.assertEqual(asdict(defaults), asdict(AugmentConfig()))  # train_planner imports `augment`, not `training.augment`



class RecordWeightTests(unittest.TestCase):  # #320 group C: repeat the records whose gold habits the fold lacks
    def item(self, rid="train_0950", calls=None, results=None):
        item = cf_record(calls, results)
        item["id"] = rid
        return item

    def test_weight_of_a_record(self):
        from training.augment import record_weight
        config = AugmentConfig(new_batch_weight=2.0, message_weight=3.0, profile_place_weight=5.0)
        self.assertEqual(record_weight(self.item("train_0899"), config), 1.0)
        self.assertEqual(record_weight(self.item("train_0900"), config), 2.0)  # the newer batch starts at 900
        self.assertEqual(record_weight(self.item("synth_0950"), config), 1.0)  # synthetic IDs are no batch
        sms = self.item("train_0100", [{"name": "sms.send", "arguments": {"contact_id": "c_05", "content": "x"}}],
                        [{"ok": True}])
        self.assertEqual(record_weight(sms, config), 3.0)
        sms["id"] = "train_1000"
        self.assertEqual(record_weight(sms, config), 6.0)  # both: the weights multiply
        self.assertEqual(record_weight(sms, AugmentConfig()), 1.0)

    def test_profile_places_are_weather_or_maps_arguments_from_the_user_profile(self):
        from training.augment import record_weight
        config = AugmentConfig(profile_place_weight=2.0)
        item = self.item("train_0010", [{"name": "weather.get_current", "arguments": {"location": "Demo work"}}], [{"ok": True}])
        self.assertEqual(record_weight(item, config), 2.0)  # record_fixture's work_address
        item["label"]["tool_calls"][0]["arguments"]["location"] = "Hà Nội"
        self.assertEqual(record_weight(item, config), 1.0)
        note = self.item("train_0010", [{"name": "notes.create", "arguments": {"content": "Demo work"}}], [{"ok": True}])
        self.assertEqual(record_weight(note, config), 1.0)

    def test_weighted_records_repeat_their_examples_without_more_counterfactuals(self):
        data = cf_data()
        old, new = self.item("train_0100"), self.item("train_0950")
        plain = build_examples([old, new], data, {"train_0100", "train_0950"})
        self.assertEqual(plain, build_examples([old, new], data, {"train_0100", "train_0950"},
                                               augment=AugmentConfig(new_batch_weight=1.0)))
        doubled = build_examples([old, new], data, {"train_0100", "train_0950"},
                                 augment=AugmentConfig(new_batch_weight=2.0, hist_search_prob=1.0))
        count = lambda rid: sum(e["id"] == rid for e in doubled)  # noqa: E731
        self.assertEqual(count("train_0950"), 2 * sum(e["id"] == "train_0950" for e in plain))
        self.assertEqual(count("train_0100"), sum(e["id"] == "train_0100" for e in plain))
        self.assertEqual(count("train_0950#hist_search"), count("train_0100#hist_search"))

    def test_a_fractional_weight_adds_a_copy_with_that_chance(self):
        from training.augment import copies
        config = AugmentConfig(new_batch_weight=1.5)
        rng = random.Random(0)
        counts = [copies(self.item(), config, rng) for _ in range(400)]
        self.assertEqual(set(counts), {1, 2})
        self.assertAlmostEqual(sum(counts) / len(counts), 1.5, delta=0.1)
        self.assertEqual(copies(self.item("train_0100"), config, rng), 1)

    def test_cli_weight_flags(self):
        from training.train_planner import _augment_config, _parser
        args = _parser().parse_args(["train", "--data-root", "d", "--split-file", "s", "--out", "o", "--new-batch-weight",
                                     "2", "--message-weight", "1.5", "--profile-place-weight", "3"])
        config = _augment_config(args)
        self.assertEqual((config.new_batch_weight, config.message_weight, config.profile_place_weight), (2.0, 1.5, 3.0))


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
