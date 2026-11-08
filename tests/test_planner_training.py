import json
import unittest

from training.train_planner import (STOP_TEXT, build_examples, pack_examples, packed_loss, score_next_call,
                                    step_flags,
                                    transcript_hits)
from tests.helpers import catalog_fixture, record_fixture


def record(sample_id, calls):
    item = record_fixture()
    item["id"] = sample_id
    item["audio_text"] = "bật đèn"
    item["history"][0]["audio_text"] = "chào"
    item["label"] = {"tool_calls": calls, "tool_results": [{"ok": True}] * len(calls), "final_state": {}}
    return item


class PlannerTrainingTests(unittest.TestCase):
    def test_examples_carry_installed_tools_and_stop_text(self):
        rows = [record("a", [{"name": "lamp.set", "arguments": {"id": "k"}}])]
        examples = build_examples(rows, catalog_fixture(), {"a"})
        names = [t["function"]["name"] for t in examples[0]["tools"]]
        self.assertEqual(names, ["lamp.list", "lamp.set", "sys.ask_missing_info"])  # lamp.hidden not installed
        self.assertEqual(examples[0]["target"],
                         '<tool_call>\n{"name": "lamp.set", "arguments": {"id": "k"}}\n</tool_call>')
        self.assertEqual(examples[-1]["target"], STOP_TEXT)

    def test_noisy_fraction_picks_whole_records_deterministically(self):
        rows = [record(f"r{i}", []) for i in range(40)]
        for row in rows:
            row["audio_text"] = "clean"
        noisy = {row["audio"]: "noisy" for row in rows}
        pick = lambda: [e["messages"][-1]["content"] for e in
                        build_examples(rows, catalog_fixture(), {r["id"] for r in rows}, transcripts=noisy,
                                       noisy_fraction=0.5, seed=7)]
        first = pick()
        self.assertEqual(first, pick())
        self.assertTrue(5 < first.count("noisy") < 35)
        all_noisy = build_examples(rows, catalog_fixture(), {"r0"}, transcripts=noisy, noisy_fraction=1.0)
        self.assertEqual(all_noisy[0]["messages"][-1]["content"], "noisy")
        self.assertTrue(all_noisy[0]["noisy"])

    def test_noisy_eval_keeps_example_order(self):
        rows = [record(f"r{i}", [{"name": "lamp.list", "arguments": {}}]) for i in range(5)]
        ids = {r["id"] for r in rows}
        clean = build_examples(rows, catalog_fixture(), ids)
        noisy = build_examples(rows, catalog_fixture(), ids, transcripts={r["audio"]: "x" for r in rows},
                               noisy_fraction=1.0)
        self.assertEqual([(e["id"], e["step"]) for e in clean], [(e["id"], e["step"]) for e in noisy])
        self.assertFalse(any(e["noisy"] for e in clean))

    def test_load_transcripts_merges_files_and_rejects_overlap(self):
        import tempfile
        from pathlib import Path
        from training.train_planner import load_transcripts
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d, "a.json"), Path(d, "b.json")
            a.write_text(json.dumps({"x.wav": "1"}), encoding="utf-8")
            b.write_text(json.dumps({"y.wav": ["2", "3"]}), encoding="utf-8")
            self.assertEqual(load_transcripts([a, b]), {"x.wav": "1", "y.wav": ["2", "3"]})
            with self.assertRaises(ValueError):
                load_transcripts([a, a])

    def test_transcript_hits_rejects_mismatched_keys(self):
        rows = [record("a", [])]
        self.assertEqual(transcript_hits(rows, {"a"}, {rows[0]["audio"]: "x"}), 1)
        with self.assertRaises(ValueError):
            transcript_hits(rows, {"a"}, {"other/path.wav": "x"})

    def test_only_requested_ids(self):
        rows = [record("a", []), record("b", [])]
        self.assertEqual({e["id"] for e in build_examples(rows, catalog_fixture(), {"b"})}, {"b"})

    def test_label_state_never_in_inputs(self):
        rows = [record("a", [{"name": "lamp.list", "arguments": {}}])]
        rows[0]["label"]["final_state"] = {"secret": "FINAL_STATE_MARKER"}
        blob = json.dumps(build_examples(rows, catalog_fixture(), {"a"}), ensure_ascii=False)
        self.assertNotIn("FINAL_STATE_MARKER", blob)

    def test_score_next_call(self):
        gold = '<tool_call>\n{"name": "lamp.set", "arguments": {"id": "k"}}\n</tool_call>'
        self.assertEqual(score_next_call(gold, gold), {"valid": True, "name": True, "exact": True, "match": True})
        other = '<tool_call>\n{"name": "lamp.set", "arguments": {"id": "x"}}\n</tool_call>'
        self.assertEqual(score_next_call(other, gold), {"valid": True, "name": True, "exact": False, "match": False})
        self.assertEqual(score_next_call("Đã xong.", STOP_TEXT), {"valid": True, "name": True, "exact": True, "match": True})
        self.assertEqual(score_next_call("Đã xong.", gold), {"valid": True, "name": False, "exact": False, "match": False})
        self.assertEqual(score_next_call("<tool_call>{bad", gold),
                         {"valid": False, "name": False, "exact": False, "match": False})

    def test_match_uses_proxy_fuzzy_fields(self):
        call = lambda text: '<tool_call>\n{"name": "notes.create", "arguments": {"content": "%s"}}\n</tool_call>' % text
        fuzzy = {"notes.create": {"content"}}
        loose = score_next_call(call("Mua sữa tươi nhé"), call("mua sữa tươi"), fuzzy)
        self.assertEqual((loose["exact"], loose["match"]), (False, True))
        self.assertFalse(score_next_call(call("gọi mẹ"), call("mua sữa tươi"), fuzzy)["match"])

    def test_pack_chains_steps_whose_prompt_extends_the_previous_turn(self):
        data = [("a", [1, 2], [3, 9]), ("a", [1, 2, 3, 9, 4], [5, 9]),  # step 1 extends step 0 + target
                ("a", [1, 2, 7], [8, 9]),                                # recovery branch: new chain
                ("b", [1, 2, 3, 9, 4], [6, 9])]                          # other record never joins
        chains = pack_examples(data)
        self.assertEqual(chains, [([1, 2, 3, 9, 4, 5, 9], [(2, 2), (5, 2)]),
                                  ([1, 2, 7, 8, 9], [(3, 2)]), ([1, 2, 3, 9, 4, 6, 9], [(5, 2)])])
        for (sample, prompt, target) in data:  # every target keeps exactly its own context
            self.assertTrue(any(seq[:s] == prompt and seq[s:s + n] == target
                                for seq, spans in chains for s, n in spans))

    def test_step_flags_count_examples_not_chains(self):
        chains = [([0], [(0, 1)] * 3), ([0], [(0, 1)]), ([0], [(0, 1)] * 5), ([0], [(0, 1)])]
        self.assertEqual(step_flags(chains, 4), [False, True, True, True])

    def test_packed_loss_equals_unpacked_per_example_loss(self):
        try:
            import torch
            from transformers import Qwen3Config, Qwen3ForCausalLM
        except ImportError:
            self.skipTest("torch/transformers not installed")
        torch.manual_seed(0)
        model = Qwen3ForCausalLM(Qwen3Config(vocab_size=50, hidden_size=32, intermediate_size=64, num_hidden_layers=2,
                                             num_attention_heads=4, num_key_value_heads=2, head_dim=8)).eval()
        data = [("a", [1, 2, 3], [4, 5]), ("a", [1, 2, 3, 4, 5, 6, 7], [8, 9, 10]), ("a", [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11], [12])]
        (seq, spans), = pack_examples(data)
        with torch.no_grad():
            packed = packed_loss(model, seq, spans, device="cpu")
            unpacked = sum(torch.nn.functional.cross_entropy(model(input_ids=torch.tensor([p + t])).logits[0, len(p) - 1:-1],
                                                             torch.tensor(t)) for _, p, t in data)
        self.assertAlmostEqual(packed.item(), unpacked.item(), places=4)

    def test_kd_loss_is_cross_entropy_to_the_teacher_top_k(self):  # #219
        try:
            import torch
            from transformers import Qwen3Config, Qwen3ForCausalLM
        except ImportError:
            self.skipTest("torch/transformers not installed")
        from training.train_planner import kd_targets
        torch.manual_seed(0)
        make = lambda: Qwen3ForCausalLM(Qwen3Config(vocab_size=50, hidden_size=32, intermediate_size=64,  # noqa: E731
                                                     num_hidden_layers=2, num_attention_heads=4,
                                                     num_key_value_heads=2, head_dim=8)).eval()
        student, teacher = make(), make()
        (seq, spans), = pack_examples([("a", [1, 2, 3], [4, 5]), ("a", [1, 2, 3, 4, 5, 6], [7])])
        with torch.no_grad():
            kd = kd_targets(teacher, seq, spans, k=50, device="cpu")  # full vocab: exact soft labels
            positions = [2, 3, 6]
            p = torch.softmax(teacher(input_ids=torch.tensor([seq])).logits[0, positions], -1)
            logq = torch.log_softmax(student(input_ids=torch.tensor([seq])).logits[0, positions], -1)
            per = -(p * logq).sum(-1)
            expected = per[:2].mean() + per[2:].mean()
            got = packed_loss(student, seq, spans, device="cpu", kd=kd, kd_weight=1.0)
            self.assertAlmostEqual(got.item(), expected.item(), delta=0.02)  # teacher log-probs stored as fp16
            self.assertAlmostEqual(packed_loss(student, seq, spans, device="cpu", kd=kd, kd_weight=0.0).item(),
                                   packed_loss(student, seq, spans, device="cpu").item(), places=6)

    def test_rationale_weight_scales_only_the_leading_rationale_tokens(self):  # #214 R3
        try:
            import torch
            from transformers import Qwen3Config, Qwen3ForCausalLM
        except ImportError:
            self.skipTest("torch/transformers not installed")
        torch.manual_seed(0)
        model = Qwen3ForCausalLM(Qwen3Config(vocab_size=50, hidden_size=32, intermediate_size=64, num_hidden_layers=2,
                                             num_attention_heads=4, num_key_value_heads=2, head_dim=8)).eval()
        prompt, target = [1, 2, 3], [4, 5, 6, 7]  # first 2 target tokens are the rationale
        (seq, spans), = pack_examples([("a", prompt, target, 2)])
        self.assertEqual(spans, [(3, 4, 2)])
        with torch.no_grad():
            ce = torch.nn.functional.cross_entropy(model(input_ids=torch.tensor([prompt + target])).logits[0, 2:-1],
                                                   torch.tensor(target), reduction="none")
            for weight in (1.0, 0.2, 0.0):
                expected = (ce * torch.tensor([weight, weight, 1, 1])).sum() / 4
                got = packed_loss(model, seq, spans, device="cpu", rationale_weight=weight)
                self.assertAlmostEqual(got.item(), expected.item(), places=5)


class ThinkPackingTests(unittest.TestCase):  # #177: think only at steps <= N so the record packs again
    def test_think_max_step_thinks_only_early_and_keeps_the_rationale_in_history(self):
        from training.train_planner import THINK_END
        rows = [record("a", [{"name": "lamp.list", "arguments": {}}, {"name": "lamp.set", "arguments": {"id": "k"}}])]
        rationales = {"a#0": "Cần danh sách đèn.", "a#1": "không dùng"}
        new = build_examples(rows, catalog_fixture(), {"a"}, thinking=True, rationales=rationales, think_max_step=0)
        self.assertEqual([e["thinks"] for e in new], [True, False, False])
        self.assertTrue(new[0]["target"].startswith("Cần danh sách đèn." + THINK_END))
        self.assertNotIn("</think>", new[1]["target"])
        self.assertEqual(new[2]["target"], STOP_TEXT)
        turns = [m for m in new[2]["messages"] if m["role"] == "assistant"]
        self.assertEqual([t.get("reasoning_content") for t in turns[-2:]], ["Cần danh sách đèn.", None])
        old = build_examples(rows, catalog_fixture(), {"a"}, thinking=True, rationales=rationales)
        self.assertTrue(all(e["thinks"] and THINK_END in e["target"] for e in old))
        self.assertNotIn("reasoning_content", json.dumps(old[2]["messages"]))
        plain = build_examples(rows, catalog_fixture(), {"a"})
        self.assertFalse(any(e["thinks"] for e in plain))

    def test_chain_stats_and_rationale_trimming(self):
        import tempfile
        from pathlib import Path
        from training.train_planner import chain_stats, load_rationales
        self.assertEqual(chain_stats([([0] * 10, []), ([0] * 30, []), ([0] * 20, [])]), {"p50": 20, "p90": 30, "max": 30})
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, "r.json")
            path.write_text(json.dumps({"a#0": " x \n", "a#1": "y"}), encoding="utf-8")
            self.assertEqual(load_rationales(path, 0), {"a#0": "x"})
            self.assertEqual(load_rationales(path, None), {"a#0": "x", "a#1": "y"})


class EvalDecodeTests(unittest.TestCase):  # 31/10: the eval decode must stop at <|im_end|> like inference (#104)
    def test_generation_stops_at_the_turn_end(self):
        from training.train_planner import generation_kwargs

        class Tok:
            eos_token_id = 248044

            def convert_tokens_to_ids(self, token):
                return {"<|im_end|>": 248046}.get(token)

        class Model:
            generation_config = type("G", (), {"eos_token_id": 248044})()

        kw = generation_kwargs(Tok(), Model())
        self.assertEqual(kw["eos_token_id"], [248044, 248046])
        self.assertEqual((kw["do_sample"], kw["max_new_tokens"], kw["pad_token_id"]), (False, 256, 248044))


if __name__ == "__main__":
    unittest.main()


class FreeTextMaskTests(unittest.TestCase):  # #368: distil the teacher's decisions, not its free-text wording
    def _rows(self, synthetic):
        row = record("s", [{"name": "lamp.set", "arguments": {"id": "k", "note": "tắt hết đèn nhé"}}])
        if synthetic:
            row["synthetic"] = {"source": "frontier"}
        return row

    def test_synthetic_fuzzy_values_get_char_spans_in_the_target(self):
        examples = build_examples([self._rows(True)], catalog_fixture(), {"s"}, target_format="xml",
                                  mask_free_text=True)
        target, spans = examples[0]["target"], examples[0]["free_spans"]
        self.assertEqual([target[a:b] for a, b in spans], ["tắt hết đèn nhé"])
        self.assertEqual(examples[-1]["free_spans"], [])  # stop step: nothing to mask

    def test_gold_records_and_flag_off_keep_every_token(self):
        gold = build_examples([self._rows(False)], catalog_fixture(), {"s"}, target_format="xml", mask_free_text=True)
        off = build_examples([self._rows(True)], catalog_fixture(), {"s"}, target_format="xml")
        self.assertEqual([e.get("free_spans", []) for e in gold + off], [[]] * (len(gold) + len(off)))

    def test_token_mask_zeroes_tokens_overlapping_a_span(self):
        from training.train_planner import token_mask
        offsets = [(0, 3), (3, 7), (7, 12), (12, 15)]
        self.assertEqual(token_mask(offsets, [(4, 9)], extra=1), [1, 0, 0, 1, 1])  # +1 for <|im_end|>
        self.assertIsNone(token_mask(offsets, [], extra=1))

    def test_pack_keeps_the_mask_and_loss_skips_masked_tokens(self):
        chains = pack_examples([("a", [1, 2], [3, 4, 9], 0, [1, 0, 1])])
        self.assertEqual(chains, [([1, 2, 3, 4, 9], [(2, 3, 0, [1, 0, 1])])])
        try:
            import torch
        except ImportError:
            self.skipTest("torch not installed")
        from training.train_planner import packed_loss_from
        per_token = torch.tensor([1.0, 100.0, 3.0])
        self.assertAlmostEqual(packed_loss_from(per_token, [(2, 3, 0, [1, 0, 1])]).item(), 2.0)
