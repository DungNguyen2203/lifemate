import json
import random
import unittest
from collections import Counter

from tests.test_reskin import Rewriter, item, tools
from training.synth_apps import (SynthEnv, anchors, catalog_variant, record_variant, rewrite_descriptions,
                                 rewrite_utterance, solve_inputs, utterance_prompt, _utterance_payload)


def catalog():
    by_app = {}
    for tool in tools():
        by_app.setdefault(tool["name"].split(".")[0], []).append(tool)
    return {"apps": [{"id": a, "name_vi": a, "description": "", "tools": t} for a, t in by_app.items()]}


class Spy:
    def __init__(self):
        self.calls = []

    def validate(self, name, arguments):
        self.calls.append(("validate", name, arguments))
        return {"ok": True}

    def call(self, name, arguments):
        self.calls.append(("call", name, arguments))
        return {"ok": True, "contacts": [{"id": "c_05"}]}


class SynthAppsTests(unittest.TestCase):  # #325
    def setUp(self):
        self.variant = catalog_variant(catalog(), random.Random(3), {"contacts", "phone", "sys"})
        self.record = item()
        self.record["label"]["tool_calls"].append(
            {"name": "sys.ask_missing_info", "arguments": {"tool_name": "phone.call", "params": ["contact_id"]}})
        self.record["label"]["tool_results"].append({"ok": True})

    def test_sdk_receives_exactly_the_gold_call_and_results_pass_through(self):
        new = record_variant(self.record, self.variant, 0)
        self.assertNotIn("contacts", new["context"]["installed_apps"])
        spy = SynthEnv(Spy(), self.variant)
        spy._env.calls.clear()
        for call in new["label"]["tool_calls"]:
            self.assertEqual(spy.call(call["name"], call["arguments"]), {"ok": True, "contacts": [{"id": "c_05"}]})
        self.assertEqual([(n, a) for _, n, a in spy._env.calls],
                         [(c["name"], c["arguments"]) for c in self.record["label"]["tool_calls"]])

    def test_variants_never_reuse_an_app_id(self):
        taken = {"contacts", "phone", "sys"}
        ids = [a["id"] for _ in range(5) for a in catalog_variant(catalog(), random.Random(1), taken)["apps"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertNotIn("sys", [a["id"] for a in self.variant["apps"]])

    def test_descriptions_keep_anchors_or_stay(self):
        self.assertEqual(anchors("ID lấy từ contacts.search, ví dụ 2026-11-11T05:30:00+07:00."),
                         {"contacts.search", "2026-11-11T05:30:00+07:00"})
        reasons = Counter()
        rewrite_descriptions(self.variant, Rewriter(), reasons)
        call = next(t for a in self.variant["apps"] for t in a["tools"] if t["description"].endswith("Gọi điện"))
        self.assertTrue(call["description"].startswith("[spa] "))
        self.assertGreater(reasons["descriptions: rewritten"], 0)
        variant = catalog_variant(catalog(), random.Random(4), {"contacts", "phone", "sys"})
        variant["apps"][0]["tools"][0]["description"] = "Xem contacts.search"
        rewrite_descriptions(variant, lambda ps: [p[p.index("{"):p.rindex("}") + 1].replace("contacts.search", "x")
                                                 for p in ps], reasons)
        self.assertEqual(variant["apps"][0]["tools"][0]["description"], "Xem contacts.search")
        self.assertGreater(reasons["descriptions: anchor lost"], 0)

    def test_utterance_rewrite_keeps_slot_values_else_record_unchanged(self):
        new = record_variant(self.record, self.variant, 0)
        reply = Rewriter()([utterance_prompt(_utterance_payload(new))])[0]
        done = rewrite_utterance(new, reply, Counter())
        self.assertEqual(done["audio_text"], "[spa] Gọi cho Minh nhé")
        self.assertTrue(done["audio"].startswith("synthetic/"))
        lost = rewrite_utterance(new, Rewriter(drop=True)([utterance_prompt(_utterance_payload(new))])[0], Counter())
        self.assertIs(lost, new)

    def test_solve_inputs_put_new_text_on_original_audio(self):
        new = record_variant(self.record, self.variant, 0)
        done = rewrite_utterance(new, Rewriter()([utterance_prompt(_utterance_payload(new))])[0], Counter())
        items, texts = solve_inputs([done], {"train_0007": self.record})
        self.assertEqual(items[0]["id"], "train_0007")
        self.assertEqual(texts, {"audio/x.wav": "[spa] Gọi cho Minh nhé", "audio/h.wav": "[spa] Chào em"})
        self.assertEqual(items[0]["context"], done["context"])
        json.dumps(items)


if __name__ == "__main__":
    unittest.main()
