import json
import random
import unittest

from training.reskin import reskin_record, unwrap, wrap
from tests.helpers import record_fixture
from training.train_planner import build_examples


def tools():
    return [{"name": "contacts.search", "kind": "read", "description": "Tìm liên hệ theo tên",
             "parameters": {"type": "object", "properties": {"query": {"type": "string", "description": "Tên"}}}},
            {"name": "phone.call", "kind": "write", "description": "Gọi điện",
             "parameters": {"type": "object", "properties": {
                 "contact_id": {"type": "string", "description": "ID liên hệ", "x-ref": "contacts.contacts"}},
                 "required": ["contact_id"]}},
            {"name": "sys.ask_missing_info", "kind": "meta", "description": "Hỏi lại",
             "parameters": {"type": "object", "properties": {"tool_name": {"type": "string"},
                                                             "params": {"type": "array"}}}}]


def item():
    return {"id": "train_0007", "audio": "audio/x.wav", "audio_text": "Gọi cho Minh nhé",
            "context": {"current_time": "2026-11-01T09:00:00+07:00", "timezone": "Asia/Ho_Chi_Minh",
                        "location": {"lat": 10, "lng": 106}, "user_profile": record_fixture()["context"]["user_profile"],
                        "installed_apps": {"contacts": {"tools": ["contacts.search"]}, "phone": {"tools": ["phone.call"]}}},
            "history": [{"role": "user", "audio": "audio/h.wav", "audio_text": "Chào em"},
                        {"role": "assistant", "text": "Dạ em đây"}],
            "label": {"tool_calls": [{"name": "contacts.search", "arguments": {"query": "Minh"}},
                                     {"name": "phone.call", "arguments": {"contact_id": "c_05"}}],
                      "tool_results": [{"ok": True, "contacts": [{"id": "c_05", "name": "Minh"}]}, {"ok": True}],
                      "final_state": {"secret": 1}}}


class Rewriter:
    """Fake teacher: rewrites every text in the payload, keeping markers unless told to drop one."""
    def __init__(self, drop=False):
        self.drop, self.prompts = drop, []

    def __call__(self, prompts):
        self.prompts += prompts
        out = []
        for p in prompts:
            payload = json.loads(p[p.index("{"):p.rindex("}") + 1])
            rewrite = (lambda t: t.replace("⟦Minh⟧", "Minh") if self.drop else f"[spa] {t}")
            out.append(json.dumps(_map(payload, rewrite), ensure_ascii=False))
        return out


def _map(value, fn):
    if isinstance(value, dict):
        return {k: _map(v, fn) for k, v in value.items()}
    if isinstance(value, list):
        return [_map(v, fn) for v in value]
    return fn(value)


class ReskinTests(unittest.TestCase):  # D2 (#65)
    def test_wrap_marks_slot_values_once_and_unwrap_restores(self):
        self.assertEqual(wrap("Gọi Minh, Minh ơi", ["Minh"]), "Gọi ⟦Minh⟧, ⟦Minh⟧ ơi")
        self.assertEqual(wrap("Gọi Minhh", ["Minh"]), "Gọi Minhh")  # whole words only
        self.assertEqual(unwrap("Gọi ⟦Minh⟧"), "Gọi Minh")

    def test_label_is_the_original_through_the_renaming_and_texts_are_rewritten(self):
        teacher = Rewriter()
        (new, new_tools), = reskin_record([(item(), tools())], "chăm sóc sắc đẹp", teacher, random.Random(1))
        self.assertIn("chăm sóc sắc đẹp", teacher.prompts[0])
        self.assertNotIn("secret", teacher.prompts[0])
        self.assertEqual(new["id"], "train_0007#reskin")
        self.assertEqual(new["audio_text"], "[spa] Gọi cho Minh nhé")
        self.assertEqual(new["history"][0]["audio_text"], "[spa] Chào em")
        self.assertEqual(new["history"][1]["text"], "[spa] Dạ em đây")
        names = [c["name"] for c in new["label"]["tool_calls"]]
        self.assertNotIn("phone.call", names)
        self.assertEqual(list(new["label"]["tool_calls"][0]["arguments"].values()), ["Minh"])
        self.assertEqual(new["label"]["tool_results"], item()["label"]["tool_results"])
        self.assertEqual(new["tools"], new_tools)
        self.assertTrue(all(t["description"].startswith("[spa]") for t in new_tools if not t["name"].startswith("sys.")))
        self.assertEqual(new_tools[-1], tools()[-1])
        # Audio paths change: --noisy-fraction looks transcripts up by audio path and would otherwise put the
        # ORIGINAL utterance's ASR text back over the rewritten one.
        transcripts = {item()["audio"]: "asr gốc", item()["history"][0]["audio"]: "asr gốc"}
        self.assertNotIn(new["audio"], transcripts)
        self.assertNotIn(new["history"][0]["audio"], transcripts)
        self.assertTrue(new["audio"].startswith("synthetic/"))

    def test_unchanged_texts_always_pass(self):  # empty descriptions in the catalog stay empty
        echo = lambda ps: [p_[p_.index("\n{") + 1:] for p_ in ps]  # noqa: E731
        bare = tools()
        bare[0]["parameters"]["properties"]["query"]["description"] = ""
        self.assertIsNotNone(reskin_record([(item(), bare)], "spa", echo, random.Random(1))[0])

    def test_record_rejected_when_a_marker_is_lost_or_reply_unparseable(self):
        self.assertEqual(reskin_record([(item(), tools())], "spa", Rewriter(drop=True), random.Random(1)), [None])
        self.assertEqual(reskin_record([(item(), tools())], "spa", lambda ps: ["không phải JSON"] * len(ps),
                                       random.Random(1)), [None])

    def test_spoken_numbers_and_times_must_survive_the_rewrite(self):  # L1 check
        spoken = item()
        spoken["audio_text"] = "Gọi cho Minh lúc tám giờ tối mai, nhắc hai trăm nghìn"
        keep = Rewriter()
        self.assertIsNotNone(reskin_record([(spoken, tools())], "spa", keep, random.Random(1))[0])
        changed = lambda ps: [p_.replace("tám giờ", "chín giờ") for p_ in keep(ps)]  # noqa: E731
        self.assertEqual(reskin_record([(spoken, tools())], "spa", changed, random.Random(1)), [None])

    def test_d5_failure_modes_reject_with_a_reason(self):  # #209: history copy, assistant voice, length
        from collections import Counter
        long = item()
        long["audio_text"] = "Gọi cho Minh giúp anh nhé em ơi ngay bây giờ"
        long["history"][0]["audio_text"] = "Chào em, hôm nay trời đẹp quá"
        cases = {"final utterance repeated in history":
                     lambda t: "Hôm nay giúp anh nhé em ơi ngay nha" if t.startswith("Chào") else t,
                 "assistant voice in a user turn": lambda t: "Em đã đặt lịch cho anh rồi" if t.startswith("Chào") else t,
                 "utterance too long": lambda t: t + " à" * 40 if "⟦Minh⟧" in t and t.startswith("Gọi") else t}
        for reason, fn in cases.items():
            teacher = lambda ps, fn=fn: [json.dumps(_map(json.loads(p_[p_.index("\n{") + 1:]), fn), ensure_ascii=False)
                                         for p_ in ps]
            counts = Counter()
            with self.subTest(reason=reason):
                self.assertEqual(reskin_record([(long, tools())], "spa", teacher, random.Random(1), counts), [None])
                self.assertIn(reason, counts)

    def test_schema_and_xref_errors_reject(self):
        broken = item()
        broken["label"]["tool_calls"][1]["arguments"]["contact_id"] = "c_99"  # never returned by a read
        self.assertEqual(reskin_record([(broken, tools())], "spa", Rewriter(), random.Random(1)), [None])

    def test_build_examples_uses_record_tools(self):
        (new, _), = reskin_record([(item(), tools())], "spa", Rewriter(), random.Random(1))
        examples = build_examples([new], {"apps": []}, {new["id"]})
        self.assertEqual(len(examples), 3)
        offered = {t["function"]["name"] if "function" in t else t["name"] for t in examples[0]["tools"]}
        self.assertIn(new["label"]["tool_calls"][1]["name"], offered)


class ReskinStageTests(unittest.TestCase):
    def test_only_train_ids_of_the_split_are_reskinned(self):
        import argparse
        import tempfile
        from pathlib import Path

        from tests.helpers import make_dataset
        from training.generate_synth import reskin_records

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            label = {"tool_calls": [{"name": "lamp.list", "arguments": {}}], "tool_results": [{"ok": True}]}
            rows = [dict(record_fixture(), id=f"invented_{i}", label=label) for i in range(3)]
            make_dataset(root / "data", rows=rows)
            (root / "split.json").write_text(json.dumps({"train": ["invented_0", "invented_2"], "dev": ["invented_1"]}),
                                             encoding="utf-8")
            (root / "tax.json").write_text(json.dumps({"domains": [{"name": "spa"}]}), encoding="utf-8")
            args = argparse.Namespace(data_root=root / "data", split_file=root / "split.json", out=root,
                                      taxonomy=root / "tax.json", teacher="/m/a", seed=1, count=10, batch=2)
            reskin_records(args, Rewriter())
            ids = [json.loads(x)["id"] for x in (root / "reskin_records.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual(sorted(ids), ["invented_0#reskin", "invented_2#reskin"])


if __name__ == "__main__":
    unittest.main()
