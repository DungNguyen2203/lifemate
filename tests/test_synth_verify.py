import argparse
import json
import tempfile
import unittest
from pathlib import Path

from training.generate_synth import agreement, verify_records
from training.synth_data import verify_prompt


def record(sid, calls, results, text="gọi Minh"):
    return {"id": sid, "audio": f"synthetic/{sid}.wav", "audio_text": text, "history": [],
            "context": {"current_time": "2026-11-01T09:00:00+07:00", "timezone": "Asia/Ho_Chi_Minh",
                        "location": {}, "user_profile": {"name": "Demo"},
                        "installed_apps": {"fone": {"tools": ["fone.find", "fone.dial"]}}},
            "label": {"tool_calls": calls, "tool_results": results, "final_state": {}}, "synthetic": True}


CATALOG = {"apps": [
    {"id": "fone", "tools": [
        {"name": "fone.find", "kind": "read", "parameters": {"type": "object", "properties": {"q": {"type": "string"}}}},
        {"name": "fone.dial", "kind": "write", "parameters": {"type": "object", "properties": {
            "id": {"type": "string", "x-ref": "fone.items"}, "note": {"type": "string", "x-match": "fuzzy"}}}}]},
    {"id": "sys", "tools": [{"name": "sys.ask_missing_info", "kind": "meta", "parameters": {"type": "object"}}]}]}
FIND = {"name": "fone.find", "arguments": {"q": "Minh"}}
DIAL = {"name": "fone.dial", "arguments": {"id": "f_1", "note": "nhắn là tới trễ"}}
GOOD = record("synth_00000", [FIND, DIAL], [{"ok": True, "items": [{"id": "f_1"}]}, {"ok": True}])
BAD = record("synth_00001", [FIND], [{"ok": True, "items": []}], text="tìm Minh")


class FakeB:
    """Answers from the prompt: knows step k by the number of results shown."""
    def __init__(self):
        self.prompts = []

    def __call__(self, prompts):
        self.prompts += prompts
        out = []
        for p in prompts:
            done = p.count('"ok": true')
            if "tìm Minh" in p:
                out.append(json.dumps({"name": "fone.find", "arguments": {"q": "Minh Anh"}}) if done == 0
                           else json.dumps({"done": True}))
            else:
                out.append([json.dumps(FIND),
                            json.dumps({"name": "fone.dial", "arguments": {"id": "f_1", "note": "nhắn tới trễ"}}),
                            "Xong rồi {\"done\": true}"][done])
        return out


class VerifyTests(unittest.TestCase):  # D3 (#65)
    def test_prompt_shows_request_tools_and_earlier_results_only(self):
        tools = [t for a in CATALOG["apps"] for t in a["tools"]]
        first, second = verify_prompt(GOOD, tools, 0), verify_prompt(GOOD, tools, 1)
        self.assertIn("gọi Minh", first)
        self.assertIn("fone.dial", first)
        self.assertNotIn("f_1", first)
        self.assertIn("f_1", second)  # result of step 0 is visible at step 1
        self.assertNotIn("nhắn là tới trễ", second)  # never the gold call being asked for

    def test_keeps_records_whose_every_step_b_matches(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "catalog.json").write_text(json.dumps(CATALOG), encoding="utf-8")
            (out / "records.jsonl").write_text("".join(json.dumps(r) + "\n" for r in (GOOD, BAD)), encoding="utf-8")
            from tests.helpers import make_dataset
            make_dataset(out / "data")  # train catalog: records may also install train apps (lamp)
            good = json.loads(json.dumps(GOOD))
            good["context"]["installed_apps"]["lamp"] = {"tools": ["lamp.list"]}
            (out / "records.jsonl").write_text("".join(json.dumps(r) + "\n" for r in (good, BAD)), encoding="utf-8")
            args = argparse.Namespace(out=out, teacher="/models/b", seed=3, batch=4, data_root=out / "data")
            teacher = FakeB()
            verify_records(args, teacher)
            self.assertEqual(len(teacher.prompts), 3 + 2)
            kept = [json.loads(x) for x in (out / "verified.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual([r["id"] for r in kept], ["synth_00000"])  # fuzzy note matched by token F1
            self.assertEqual(kept[0]["verified_by"], {"teacher": "/models/b", "seed": 3})
            bad = [json.loads(x) for x in (out / "verify_rejected.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual([(b["id"], b["step"]) for b in bad], [("synth_00001", 0)])
            with self.assertRaises(FileExistsError):
                verify_records(args, FakeB())


class AgreementTests(unittest.TestCase):  # 2910 audit: a malformed teacher-B reply must not crash D3
    GOLD = {"name": "pet.book", "arguments": {"pet_id": "p1"}}

    def test_match_and_stop(self):
        self.assertTrue(agreement('{"name": "pet.book", "arguments": {"pet_id": "p1"}}', self.GOLD, {})[0])
        self.assertTrue(agreement('{"done": true}', None, {})[0])
        self.assertFalse(agreement('{"name": "pet.book", "arguments": {}}', None, {})[0])

    def test_malformed_replies_are_disagreements(self):
        for reply in ('{"arguments": {"pet_id": "p1"}}', '{"name": 3, "arguments": {}}', '{"name": "pet.book", "arguments": []}',
                      "không có json", '["pet.book"]'):
            with self.subTest(reply=reply):
                self.assertFalse(agreement(reply, self.GOLD, {})[0])


class VllmVenvTests(unittest.TestCase):  # #108
    def test_teacher_reexecs_only_into_an_existing_vllm_venv(self):
        from training.generate_synth import vllm_python
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "src" / "training" / "generate_synth.py"
            script.parent.mkdir(parents=True)
            script.write_text("")
            self.assertIsNone(vllm_python(script))
            python = Path(tmp) / "venv" / "vllm" / "bin" / "python"
            python.parent.mkdir(parents=True)
            python.write_text("")
            self.assertEqual(vllm_python(script), python.resolve())


if __name__ == "__main__":
    unittest.main()
