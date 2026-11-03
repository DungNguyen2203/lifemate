import json
import unittest

from training.opd_records import episode_record, usable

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


if __name__ == "__main__":
    unittest.main()
