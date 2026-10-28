import json
import tempfile
import unittest
from pathlib import Path

from training.prepare_planner_data import examples_for_record, main
from tests.helpers import make_dataset, record_fixture


def record():
    item = record_fixture()
    item["audio_text"] = "bật đèn bếp"
    item["history"][0]["audio_text"] = "chào"
    item["label"] = {"tool_calls": [{"name": "lamp.list", "arguments": {}},
                                    {"name": "lamp.set", "arguments": {"id": "k"}}],
                     "tool_results": [{"ok": True, "lamps": ["FUTURE_RESULT_ONE"]},
                                      {"ok": True, "note": "FUTURE_RESULT_TWO"}],
                     "final_state": {"lamp": {"secret": "STATE"}}}
    return item


class PlannerSftDataTests(unittest.TestCase):
    def test_one_example_per_step_plus_stop(self):
        examples = examples_for_record(record())
        self.assertEqual([e["target"] for e in examples],
                         ['<tool_call>\n{"name": "lamp.list", "arguments": {}}\n</tool_call>',
                          '<tool_call>\n{"name": "lamp.set", "arguments": {"id": "k"}}\n</tool_call>',
                          None])
        self.assertEqual([e["step"] for e in examples], [0, 1, 2])

    def test_no_future_result_leaks_into_context(self):
        examples = examples_for_record(record())
        for step, example in enumerate(examples):
            context = json.dumps(example["messages"], ensure_ascii=False)
            self.assertEqual("FUTURE_RESULT_ONE" in context, step >= 1, step)
            self.assertEqual("FUTURE_RESULT_TWO" in context, step >= 2, step)
            self.assertNotIn("STATE", context)

    def test_uses_gold_transcripts_and_history(self):
        messages = examples_for_record(record())[0]["messages"]
        self.assertEqual([m["role"] for m in messages], ["system", "user", "assistant", "tool", "user"])
        self.assertEqual(messages[1]["content"], "chào")
        self.assertEqual(messages[-1]["content"], "bật đèn bếp")

    def test_asr_transcripts_replace_gold_text_when_given(self):
        item = record()
        noisy = {item["audio"]: "bat den bep (asr)", item["history"][0]["audio"]: "chao (asr)"}
        messages = examples_for_record(item, transcripts=noisy)[0]["messages"]
        self.assertEqual(messages[1]["content"], "chao (asr)")
        self.assertEqual(messages[-1]["content"], "bat den bep (asr)")
        partial = examples_for_record(item, transcripts={item["audio"]: "x"})[0]["messages"]
        self.assertEqual(partial[1]["content"], "chào")  # missing clip falls back to gold

    def test_nbest_transcripts_render_like_inference(self):
        from lifemate.text_normalize import format_nbest
        item = record()
        hyps = ["mo cho lan", "goi cho lan", "mo cho lan"]
        messages = examples_for_record(item, transcripts={item["audio"]: hyps})[0]["messages"]
        self.assertEqual(messages[-1]["content"], format_nbest(hyps))
        self.assertIn("goi cho lan", messages[-1]["content"])

    def test_empty_label_gives_single_stop_example(self):
        item = record()
        item["label"] = {"tool_calls": [], "tool_results": [], "final_state": {}}
        self.assertEqual([e["target"] for e in examples_for_record(item)], [None])

    def test_main_uses_only_train_side_of_split_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows = []
            for sid in ("a", "b"):
                item = record()
                item["id"] = sid
                rows.append(item)
            make_dataset(root, rows=rows)
            split = root / "split.json"
            split.write_text(json.dumps({"train": ["a"], "dev": ["b"]}), encoding="utf-8")
            out = root / "sft.jsonl"
            main(["--data-root", str(root), "--split-file", str(split), "--out", str(out)])
            ids = {json.loads(x)["id"] for x in out.read_text(encoding="utf-8").splitlines()}
            self.assertEqual(ids, {"a"})
            with self.assertRaises(FileExistsError):
                main(["--data-root", str(root), "--split-file", str(split), "--out", str(out)])


if __name__ == "__main__":
    unittest.main()
