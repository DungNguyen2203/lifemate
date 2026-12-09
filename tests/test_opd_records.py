import json
import unittest

from training.opd_records import episode_record, to_variant, usable, used_original_names

RECORD = {"id": "train_0001", "audio": "audio/train_0001/train_0001.wav", "audio_text": "gọi Minh",
          "context": {"current_time": "2026-11-03T09:00:00+07:00", "timezone": "Asia/Ho_Chi_Minh",
                      "location": {"lat": 21.0, "lng": 105.8}, "user_profile": {"name": "An"}}, "history": [],
          "label": {"tool_calls": [{"name": "contacts.search", "arguments": {"query": "Minh"}}],
                    "tool_results": [{"ok": True}], "final_state": {}}}
SEARCH = {"name": "contacts.search", "arguments": {"query": "Minh"}}
CALL = {"name": "phone.call", "arguments": {"contact_id": "c_05"}}


def trace(events=(), decisions=(SEARCH, CALL, None)):
    return {"request_text": "gọi Min", "decisions": list(decisions), "events": list(events),
            "rationales": {"0": "Tìm Minh trong danh bạ."}}


class OpdRecordTests(unittest.TestCase):  # #249 on-policy distillation
    def test_clean_episode_becomes_a_kd_only_record_of_what_the_student_did(self):
        row = {"id": "train_0001", "tool_calls": [SEARCH, CALL]}
        results = [{"ok": True, "contacts": [{"id": "c_05"}]}, {"ok": True}]
        new = episode_record(RECORD, trace(), row, results, "s1")
        self.assertEqual(new["id"], "train_0001#opds1")
        self.assertTrue(new["kd_only"])
        self.assertEqual(new["label"]["tool_calls"], [SEARCH, CALL])
        self.assertEqual(new["label"]["tool_results"], results)
        self.assertNotIn("final_state", new["label"])  # belongs to the gold world
        self.assertEqual(new["rationales"], {"train_0001#opds1#0": "Tìm Minh trong danh bạ."})
        self.assertEqual(new["audio"], RECORD["audio"])  # the same ASR text is looked up as in the rollout
        self.assertEqual(new["audio_text"], "gọi Min")  # ...and falls back to what the student read
        self.assertEqual(RECORD["label"]["tool_calls"], [SEARCH])  # source untouched

    def test_only_episodes_whose_steps_map_one_to_one_to_sdk_calls(self):
        row = {"id": "train_0001", "tool_calls": [SEARCH, CALL]}
        self.assertEqual(usable(trace(), row, "ok"), (True, "ok"))
        for event in ("rail_veto", "validate_rejected", "cached_read", "soft_stop", "repeated_rejection_stop"):
            self.assertFalse(usable(trace([event]), row, "ok")[0], event)
        self.assertTrue(usable(trace(["normalized", "date_snapped"]), row, "ok")[0])  # value repairs keep the steps
        self.assertFalse(usable(trace(), row, "error")[0])
        self.assertFalse(usable(trace(decisions=(SEARCH, None)), row, "ok")[0])  # a step the SDK never saw
        other = {"id": "train_0001", "tool_calls": [SEARCH, {"name": "sms.send", "arguments": {}}]}
        self.assertFalse(usable(trace(), other, "ok")[0])


VARIANT = {"app_map": {"contacts": "nova_people", "phone": "ring_up"},
           "tool_map": {"contacts.search": "nova_people.find", "phone.call": "ring_up.dial"},
           "param_maps": {"contacts.search": {"query": "keyword"}, "phone.call": {"contact_id": "contact_id"}}}
V_SEARCH = {"name": "nova_people.find", "arguments": {"keyword": "Minh"}}
V_CALL = {"name": "ring_up.dial", "arguments": {"contact_id": "c_05"}}


class OpdVariantTests(unittest.TestCase):  # #249 x #325: student episodes on app variants (SynthEnv)
    def test_sdk_log_in_original_names_is_relabelled_as_the_student_saw_it(self):
        row = {"id": "train_0001", "tool_calls": [SEARCH, CALL]}  # SynthEnv: the SDK logs original names
        renamed = {**row, "tool_calls": to_variant(row["tool_calls"], VARIANT)}
        self.assertEqual(renamed["tool_calls"], [V_SEARCH, V_CALL])
        self.assertEqual(usable(trace(), row, "ok")[0], True)  # sanity: original decisions
        steps = trace(decisions=(V_SEARCH, V_CALL, None))
        self.assertFalse(usable(steps, row, "ok")[0])  # without relabelling every variant episode is lost
        self.assertEqual(usable(steps, renamed, "ok"), (True, "ok"))
        variant_record = {**RECORD, "id": "train_0001#app0", "synth_of": "train_0001", "variant": 0}
        new = episode_record(variant_record, steps, renamed, [{"ok": True}, {"ok": True}], "9850")
        self.assertEqual(new["id"], "train_0001#app0#opd9850")
        self.assertEqual(new["label"]["tool_calls"], [V_SEARCH, V_CALL])
        self.assertEqual(new["rationales"], {"train_0001#app0#opd9850#0": "Tìm Minh trong danh bạ."})

    def test_original_tool_or_parameter_names_in_a_decision_are_flagged(self):
        self.assertFalse(used_original_names([V_SEARCH, V_CALL], VARIANT))
        # SynthEnv passes an unknown name through, so the renamed log would not be what the student wrote
        self.assertTrue(used_original_names([{"name": "nova_people.find", "arguments": {"query": "Minh"}}], VARIANT))
        ask = {"name": "sys.ask_missing_info", "arguments": {"tool_name": "phone.call", "params": ["contact_id"]}}
        self.assertTrue(used_original_names([ask], VARIANT))
        ask_old_param = {"name": "sys.ask_missing_info", "arguments": {"tool_name": "nova_people.find",
                                                                      "params": ["query"]}}
        self.assertTrue(used_original_names([ask_old_param], VARIANT))
        ask_ok = {"name": "sys.ask_missing_info", "arguments": {"tool_name": "nova_people.find",
                                                               "params": ["keyword"]}}
        self.assertFalse(used_original_names([ask_ok], VARIANT))
        swapped = {"tool_map": {"t.a": "u.a"}, "param_maps": {"t.a": {"x": "y", "y": "z"}}}
        self.assertFalse(used_original_names([{"name": "u.a", "arguments": {"y": 1, "z": 2}}], swapped))


CATALOG = {"apps": [
    {"id": "contacts", "tools": [{"name": "contacts.search", "kind": "read", "description": "tìm",
                                  "parameters": {"type": "object", "properties": {"query": {"type": "string"}}}}]},
    {"id": "phone", "tools": [{"name": "phone.call", "kind": "write", "description": "gọi",
                               "parameters": {"type": "object", "properties": {"contact_id": {"type": "string"}}}}]},
    {"id": "sys", "tools": [{"name": "sys.ask_missing_info", "kind": "meta", "description": "hỏi",
                             "parameters": {"type": "object", "properties": {"tool_name": {"type": "string"}}}}]}]}


class OpdExampleTests(unittest.TestCase):
    def test_opd_examples_are_the_student_steps_as_seen_unaugmented(self):
        from training.prepare_planner_data import _target
        from training.train_planner import STOP_TEXT, THINK_END, opd_examples

        record = {**RECORD, "context": {**RECORD["context"], "installed_apps": {
            "contacts": {"tools": ["contacts.search"]}, "phone": {"tools": ["phone.call"]}}}}
        new = episode_record(record, trace(), {"id": "train_0001", "tool_calls": [SEARCH, CALL]},
                             [{"ok": True}, {"ok": True}], "s1")
        out = opd_examples([new], CATALOG, {"audio/train_0001/train_0001.wav": "gọi Min (asr)"}, seed=1,
                           thinking=True, think_max_step=0, prompt_version="v3", normalize_digits=False,
                           target_format="xml")
        self.assertEqual([e["step"] for e in out], [0, 1, 2])
        self.assertEqual(out[0]["target"], "Tìm Minh trong danh bạ." + THINK_END + _target(SEARCH, "xml"))
        self.assertEqual(out[1]["target"], _target(CALL, "xml"))
        self.assertEqual(out[2]["target"], STOP_TEXT)
        self.assertTrue(all(e["noisy"] for e in out))
        self.assertIn("gọi Min (asr)", json.dumps(out[0]["messages"], ensure_ascii=False))
        self.assertEqual([t["function"]["name"] for t in out[0]["tools"]][:2], ["contacts.search", "phone.call"])

    def test_extra_catalog_alone_adds_the_variant_apps_but_no_records(self):
        import tempfile
        from pathlib import Path
        from types import SimpleNamespace

        from training.train_planner import _load

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "train").mkdir()
            (root / "train" / "train.jsonl").write_text(json.dumps(RECORD) + "\n", encoding="utf-8")
            (root / "train" / "train_tools_catalog.json").write_text(json.dumps(CATALOG), encoding="utf-8")
            (root / "split.json").write_text(json.dumps({"train": ["train_0001"], "dev": []}), encoding="utf-8")
            extra = {"apps": [{"id": "nova_people", "tools": [{**CATALOG["apps"][0]["tools"][0],
                                                               "name": "nova_people.find"}]}]}
            (root / "extra.json").write_text(json.dumps(extra), encoding="utf-8")
            args = SimpleNamespace(split_file=root / "split.json", data_root=root, mode="kd-dump",
                                   extra_records=None, extra_catalog=root / "extra.json")
            records, catalog, split = _load(args)
            self.assertEqual([r["id"] for r in records], ["train_0001"])
            self.assertEqual(split["train"], ["train_0001"])
            self.assertIn("nova_people", [a["id"] for a in catalog["apps"]])
            args.mode = "eval"  # synthetic data never enters eval
            self.assertNotIn("nova_people", [a["id"] for a in _load(args)[1]["apps"]])

    def test_cli_takes_extra_catalog_alone_but_not_extra_records_alone(self):  # 9907 died on the old check
        from unittest import mock

        from training import train_planner

        base = ["kd-dump", "--data-root", "d", "--split-file", "s", "--out", "o", "--kd-teacher", "t",
                "--config", "configs/llm-qwen35-4b-think0.json", "--rationales", "r.json"]
        with mock.patch.object(train_planner, "train") as train:
            train_planner.main(base + ["--extra-catalog", "c.json"])
        train.assert_called_once()
        with self.assertRaises(SystemExit), mock.patch("sys.stderr"):
            train_planner.main(base + ["--extra-records", "x.jsonl"])


if __name__ == "__main__":
    unittest.main()
