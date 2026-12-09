import importlib.util
import unittest

from training.generate_synth import Teacher


class FakeTokenizer:
    pad_token_id, eos_token_id, padding_side = 0, 9, "right"

    def __init__(self):
        self.template_kwargs = []

    def apply_chat_template(self, chat, **kwargs):
        self.template_kwargs.append(kwargs)
        return chat[0]["content"]

    def __call__(self, texts, return_tensors, padding):
        import torch

        assert self.padding_side == "left" and padding
        rows = [[ord(c) for c in t] for t in texts]
        width = max(map(len, rows))
        ids = torch.tensor([[0] * (width - len(r)) + r for r in rows])
        return {"input_ids": ids, "attention_mask": (ids != 0).long()}

    def batch_decode(self, ids, skip_special_tokens):
        return ["".join(chr(i) for i in row.tolist() if i > 9) for row in ids]


class FakeModel:
    device = "cpu"

    def __init__(self):
        self.batches = []

    def generate(self, input_ids, attention_mask, **kwargs):
        import torch

        self.batches.append(input_ids.shape[0])
        reply = torch.tensor([[ord("o"), ord("k"), 9]] * input_ids.shape[0])
        return torch.cat([input_ids, reply], dim=1)


@unittest.skipUnless(importlib.util.find_spec("torch"), "torch is an ML extra")
class TeacherBatchTests(unittest.TestCase):
    def test_transformers_path_batches_and_disables_thinking(self):
        teacher = Teacher.__new__(Teacher)
        teacher._vllm, teacher.temperature, teacher.max_new_tokens = None, 0.8, 8
        teacher._tokenizer, teacher._model = FakeTokenizer(), FakeModel()
        self.assertEqual(teacher(["a", "bcd", "ef"]), ["ok", "ok", "ok"])
        self.assertEqual(teacher._model.batches, [3])
        self.assertTrue(all(k["enable_thinking"] is False for k in teacher._tokenizer.template_kwargs))


class RationaleStageTests(unittest.TestCase):  # #148
    def test_every_step_gets_a_prompt_and_only_clean_rationales_are_kept(self):
        import argparse
        import json
        import tempfile
        from pathlib import Path

        from tests.helpers import catalog_fixture, record_fixture
        from training.generate_synth import make_rationales

        with tempfile.TemporaryDirectory() as tmp:
            root, out = Path(tmp) / "data", Path(tmp) / "out"
            (root / "train").mkdir(parents=True)
            out.mkdir()
            (root / "train" / "train_tools_catalog.json").write_text(json.dumps(catalog_fixture()), encoding="utf-8")
            (root / "train" / "train.jsonl").write_text(json.dumps(record_fixture()) + "\n", encoding="utf-8")
            replies = iter(['{"rationale": "Người dùng muốn bật đèn."}', '{"a": "x", "b": "y"}'])
            prompts = []
            teacher = lambda batch: (prompts.extend(batch), [next(replies) for _ in batch])[1]  # noqa: E731
            make_rationales(argparse.Namespace(data_root=root, out=out, batch=8), teacher)
            self.assertEqual(len(prompts), 2)  # one gold call + the stop step
            self.assertEqual(json.loads((out / "rationales.json").read_text(encoding="utf-8")),
                             {"invented_1#0": "Người dùng muốn bật đèn."})
            self.assertEqual(len((out / "rationale_rejected.jsonl").read_text(encoding="utf-8").splitlines()), 1)



class FreeRationaleStageTests(unittest.TestCase):  # #214 L3 R1: rationale without gold, kept only if it led to gold
    def test_first_clean_rationale_whose_decision_matches_gold_is_kept(self):
        import argparse
        import json
        import tempfile
        from pathlib import Path

        from tests.helpers import catalog_fixture, record_fixture
        from training.generate_synth import make_free_rationales

        with tempfile.TemporaryDirectory() as tmp:
            root, out = Path(tmp) / "data", Path(tmp) / "out"
            (root / "train").mkdir(parents=True)
            out.mkdir()
            (root / "train" / "train_tools_catalog.json").write_text(json.dumps(catalog_fixture()), encoding="utf-8")
            (root / "train" / "train.jsonl").write_text(json.dumps(record_fixture()) + "\n", encoding="utf-8")
            right = {"name": "lamp.hidden", "arguments": {}}
            replies = iter([json.dumps({"rationale": "Muốn đèn, gọi lamp.hidden.", "next": right}),  # names the tool
                            json.dumps({"rationale": "Cần xem danh sách đèn.", "next": {"name": "lamp.list", "arguments": {}}}),
                            "không phải JSON",
                            json.dumps({"rationale": "Người dùng muốn bật đèn ẩn.", "next": right})])
            prompts = []
            teacher = lambda batch: (prompts.extend(batch), [next(replies) for _ in batch])[1]  # noqa: E731
            make_free_rationales(argparse.Namespace(data_root=root, out=out, batch=8, samples=4, split_file=None), teacher)
            self.assertEqual(len(prompts), 4)
            self.assertNotIn("lamp.hidden", prompts[0].split("Người dùng nói")[0].split('"name": "lamp.list"')[0])
            self.assertNotIn("Bước tiếp theo đúng là", prompts[0])  # never shown the gold step
            self.assertEqual(json.loads((out / "rationales.json").read_text(encoding="utf-8")),
                             {"invented_1#0": "Người dùng muốn bật đèn ẩn."})


if __name__ == "__main__":
    unittest.main()
