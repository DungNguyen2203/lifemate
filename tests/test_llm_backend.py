import json
import os
import unittest
import unittest.mock
from pathlib import Path

from lifemate.llm_backend import LocalLLM, ThinkBudget, TokenRunGuard, reusable_prefix, stop_token_ids

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "llm-model.example.json"


def config(**changes):
    data = json.loads(CONFIG.read_text(encoding="utf-8"))
    data.update(changes)
    return data


class LocalLLMConfigTests(unittest.TestCase):
    def test_from_example_config_is_lazy(self):
        llm = LocalLLM.from_config(CONFIG)
        self.assertEqual((llm.max_context_tokens, llm.max_new_tokens), (16_384, 256))
        self.assertIsNone(llm._model)

    def test_rejects_unpinned_revision(self):
        for revision in ("main", "", None):
            with self.subTest(revision=revision), self.assertRaisesRegex(ValueError, "revision"):
                LocalLLM.from_mapping(config(revision=revision))

    def test_rejects_sampling_or_beams(self):
        for generation in ({"do_sample": True, "num_beams": 1, "seed": 1},
                           {"do_sample": False, "num_beams": 4, "seed": 1}):
            with self.subTest(generation=generation), self.assertRaisesRegex(ValueError, "greedy"):
                LocalLLM.from_mapping(config(generation=generation))

    def test_json_gpu_keys_become_device_indexes(self):
        llm = LocalLLM.from_config(CONFIG, max_memory={"0": "2GiB", "cpu": "20GiB"})
        self.assertEqual(llm.max_memory, {0: "2GiB", "cpu": "20GiB"})

    def test_local_dtype_override_keeps_artifact(self):
        llm = LocalLLM.from_config(CONFIG, dtype="float32", max_memory={"cpu": "24GiB"})
        self.assertEqual((llm.dtype, llm.revision), ("float32", config()["revision"]))
        with self.assertRaisesRegex(ValueError, "dtype"):
            LocalLLM.from_config(CONFIG, dtype="int8")

    def test_prefix_cache_is_opt_in_config(self):
        without = config(); without.pop("prefix_cache")
        self.assertFalse(LocalLLM.from_mapping(without).prefix_cache)
        self.assertTrue(LocalLLM.from_config(CONFIG).prefix_cache)  # P20.a: on in the shipped config

    def test_reusable_prefix_leaves_at_least_one_new_token(self):
        self.assertEqual(reusable_prefix([1, 2, 3, 9], [1, 2, 3, 4, 5], cached=4), 3)
        self.assertEqual(reusable_prefix([1, 2, 3], [1, 2, 3, 4], cached=4), 2)  # identical prompt: recompute last
        self.assertEqual(reusable_prefix([1, 2, 3, 4], [1, 2], cached=1), 1)   # never beyond what is cached
        self.assertEqual(reusable_prefix([7, 2], [1, 2], cached=2), 0)

    def test_dev_sampling_needs_the_dev_env_and_never_ships(self):  # v5 T0-a: pass@k on dev only
        sampled = config(dev_sampling={"temperature": 0.7, "seed": 11})
        with unittest.mock.patch.dict(os.environ, {"LIFEMATE_DEV_SAMPLING": ""}):
            with self.assertRaisesRegex(ValueError, "LIFEMATE_DEV_SAMPLING"):
                LocalLLM.from_mapping(sampled)
            self.assertEqual(LocalLLM.from_config(CONFIG).decoding(), {"do_sample": False, "temperature": None,
                                                                       "top_p": None, "top_k": None})
        with unittest.mock.patch.dict(os.environ, {"LIFEMATE_DEV_SAMPLING": "1"}):
            llm = LocalLLM.from_mapping(sampled)
            for bad in (0, -1, "0.7"):
                with self.subTest(temperature=bad), self.assertRaisesRegex(ValueError, "temperature"):
                    LocalLLM.from_mapping(config(dev_sampling={"temperature": bad, "seed": 1}))
        self.assertEqual(llm.seed, 11)
        self.assertEqual(llm.decoding(), {"do_sample": True, "temperature": 0.7, "top_p": 1.0, "top_k": 0})
        for shipped in (Path(__file__).resolve().parents[1] / "configs" / "container").glob("*.json"):
            self.assertNotIn("dev_sampling", json.loads(shipped.read_text(encoding="utf-8")), shipped.name)

    def test_dev_vote_needs_the_dev_env_keeps_greedy_and_never_ships(self):  # #368: step-level self-consistency
        voting = config(dev_vote={"k": 5, "temperature": 0.7, "seed": 3})
        with unittest.mock.patch.dict(os.environ, {"LIFEMATE_DEV_SAMPLING": ""}):
            with self.assertRaisesRegex(ValueError, "LIFEMATE_DEV_SAMPLING"):
                LocalLLM.from_mapping(voting)
        with unittest.mock.patch.dict(os.environ, {"LIFEMATE_DEV_SAMPLING": "1"}):
            llm = LocalLLM.from_mapping(voting)
            for bad in ({"k": 1, "temperature": 0.7, "seed": 1}, {"k": 3, "temperature": 0, "seed": 1}):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    LocalLLM.from_mapping(config(dev_vote=bad))
        self.assertEqual((llm.vote_k, llm.vote_temperature, llm.temperature), (5, 0.7, None))  # greedy stays greedy
        for shipped in (Path(__file__).resolve().parents[1] / "configs" / "container").glob("*.json"):
            self.assertNotIn("dev_vote", json.loads(shipped.read_text(encoding="utf-8")), shipped.name)

    def test_vote_picks_the_most_common_decision_ignoring_rationales_and_ties_go_to_greedy(self):
        from lifemate.llm_backend import vote
        a, b = "<tool_call>A</tool_call>", "<tool_call>B</tool_call>"
        self.assertEqual(vote([a, b, b, "x</think>\n" + b]), b)       # 3 of 4 say B, greedy said A
        self.assertEqual(vote(["r1</think>" + a, b, a]), "r1</think>" + a)  # greedy's own text wins its group
        self.assertEqual(vote([a, b]), a)                                # tie: greedy
        self.assertEqual(vote(["r</think>" + b, "s</think>" + b + " "]), "r</think>" + b)

    def test_four_bit_teacher_loads_nf4_with_its_adapter(self):  # T4: Qwen3.8-27B teacher on normal 2g.35gb
        from lifemate.llm_backend import load_kwargs
        llm = LocalLLM.from_mapping(config(load_4bit=True, adapter="/runs/planner_1/adapter"))
        self.assertEqual((llm.load_4bit, llm.adapter), (True, "/runs/planner_1/adapter"))
        q = load_kwargs(True, "bfloat16")["quantization_config"]
        self.assertEqual((q.load_in_4bit, q.bnb_4bit_quant_type, q.bnb_4bit_use_double_quant), (True, "nf4", True))
        self.assertNotIn("quantization_config", load_kwargs(False, "bfloat16"))
        self.assertFalse(LocalLLM.from_config(CONFIG).load_4bit)

    def test_rejects_context_over_limit(self):
        with self.assertRaisesRegex(ValueError, "16384"):
            LocalLLM.from_mapping(config(max_context_tokens=32_768))


@unittest.skipUnless(os.environ.get("LIFEMATE_LLM_SMOKE"), "opt-in real-model smoke")
class RealModelSmoke(unittest.TestCase):
    def test_generates_deterministically_offline(self):
        from lifemate.context_builder import to_chat_tools
        from lifemate.decision_decoder import decode_decision

        os.environ["HF_HUB_OFFLINE"] = "1"
        llm = LocalLLM.from_config(CONFIG, max_memory=json.loads(os.environ.get("LIFEMATE_LLM_MAX_MEMORY", "null")))
        tools = to_chat_tools([{"name": "alarm.create", "description": "Tạo báo thức",
                                "parameters": {"type": "object", "required": ["time"],
                                               "properties": {"time": {"type": "string"}}}}])
        messages = [{"role": "system", "content": "Mỗi lượt gọi tối đa một công cụ."},
                    {"role": "user", "content": "Đặt báo thức 6 giờ 30 sáng mai giúp tôi"}]
        first = llm.generate(messages, tools)
        self.assertEqual(first, llm.generate(messages, tools))
        decision = decode_decision(first)
        self.assertEqual(decision.name, "alarm.create")




class StopTokenTests(unittest.TestCase):  # #104: Qwen3.5 merged generation_config ends on <|endoftext|> only
    class Tok:
        eos_token_id = 248046

        def convert_tokens_to_ids(self, token):
            return {"<|im_end|>": 248046, "<|endoftext|>": 248044}.get(token)

    def test_turn_end_always_stops_generation(self):
        self.assertEqual(stop_token_ids(self.Tok(), 248044), [248044, 248046])
        self.assertEqual(stop_token_ids(self.Tok(), [248046, 248044]), [248044, 248046])
        self.assertEqual(stop_token_ids(self.Tok(), None), [248046])


class ThinkBudgetTests(unittest.TestCase):  # #148
    def test_close_think_is_forced_after_the_budget_only_while_still_thinking(self):
        try:
            import torch
        except ImportError:
            self.skipTest("torch not installed")
        guard = ThinkBudget(prompt_len=2, budget=3, close_id=9)
        scores = torch.zeros(1, 10)
        self.assertTrue(torch.all(guard(torch.tensor([[1, 1, 5, 5]]), scores.clone()) == 0))  # 2 thought tokens
        forced = guard(torch.tensor([[1, 1, 5, 5, 5]]), scores.clone())
        self.assertEqual(int(forced.argmax()), 9)
        self.assertEqual(float(forced[0, 0]), float("-inf"))
        done = guard(torch.tensor([[1, 1, 5, 9, 5, 5, 5]]), scores.clone())  # already closed: untouched
        self.assertTrue(torch.all(done == 0))


class TokenRunGuardTests(unittest.TestCase):
    def test_run_guard_bans_a_token_repeated_too_long_in_the_completion_only(self):
        try:
            import torch
        except ImportError:
            self.skipTest("torch not installed")
        guard = TokenRunGuard(prompt_len=4, max_run=3)
        scores = lambda: torch.zeros(1, 10)
        out = guard(torch.tensor([[0, 0, 0, 0, 5, 5]]), scores())  # prompt run ignored, completion run 2 < 3
        self.assertTrue(torch.isfinite(out).all())
        out = guard(torch.tensor([[1, 2, 3, 4, 5, 5, 5]]), scores())
        self.assertEqual(out[0, 5].item(), float("-inf"))
        self.assertTrue(torch.isfinite(out[0, :5]).all())

    def test_guards_act_on_every_row_of_a_batched_vote(self):  # #368: batched dev_vote samples
        try:
            import torch
        except ImportError:
            self.skipTest("torch not installed")
        out = TokenRunGuard(prompt_len=1, max_run=2)(torch.tensor([[0, 1, 2], [0, 7, 7]]), torch.zeros(2, 10))
        self.assertTrue(torch.isfinite(out[0]).all())
        self.assertEqual(out[1, 7].item(), float("-inf"))
        out = ThinkBudget(prompt_len=1, budget=2, close_id=9)(torch.tensor([[0, 9, 3], [0, 3, 4]]), torch.zeros(2, 10))
        self.assertTrue(torch.isfinite(out[0]).all())
        self.assertEqual(int(torch.isfinite(out[1]).sum()), 1)

    def test_dev_vote_batched_flag(self):
        with unittest.mock.patch.dict(os.environ, {"LIFEMATE_DEV_SAMPLING": "1"}):
            self.assertTrue(LocalLLM.from_mapping(
                config(dev_vote={"k": 3, "temperature": 0.7, "seed": 1, "batched": True})).vote_batched)
            self.assertFalse(LocalLLM.from_mapping(config(dev_vote={"k": 3, "temperature": 0.7, "seed": 1})).vote_batched)


class ThinkingSwitchTests(unittest.TestCase):  # #177
    def test_step_override_decides_whether_the_turn_thinks(self):
        from lifemate.llm_backend import template_kwargs_for, thinking_on
        base = {"enable_thinking": True}
        self.assertTrue(thinking_on(template_kwargs_for(base, None)))
        self.assertFalse(thinking_on(template_kwargs_for(base, {"enable_thinking": False})))
        self.assertEqual(template_kwargs_for({}, {"enable_thinking": False}), {"enable_thinking": False})
        self.assertEqual(template_kwargs_for(base, None), base)

    def test_think_budget_is_not_installed_on_a_turn_that_does_not_think(self):
        from lifemate.llm_backend import LocalLLM, ThinkBudget
        llm = LocalLLM.__new__(LocalLLM)
        llm.think_budget, llm.ask_bias = 64, 0.0
        llm._tokenizer = type("Tok", (), {"convert_tokens_to_ids": lambda self, t: 9})()
        self.assertTrue(any(isinstance(p, ThinkBudget) for p in llm._processors(5, thinking=True)))
        self.assertFalse(any(isinstance(p, ThinkBudget) for p in llm._processors(5, thinking=False)))


if __name__ == "__main__":
    unittest.main()


class AskBiasTests(unittest.TestCase):  # v2.1 #5
    class MergingTok:
        """Greedy longest-match 'BPE' that, like Qwen3.5, merges '=' with 'sys' but keeps '"' apart (#172)."""
        VOCAB = ["<tool_call>", "\n", "<", "function", "=sys", "=", '{"', "name", '":', ' "', '"', "sys",
                 ".ask_missing_info", " "]

        def __call__(self, text, add_special_tokens=False):
            ids, i = [], 0
            while i < len(text):
                piece = max((v for v in self.VOCAB if text.startswith(v, i)), key=len)
                ids.append(self.VOCAB.index(piece))
                i += len(piece)
            return type("Enc", (), {"input_ids": ids})()

        def decode(self, ids, skip_special_tokens=False):
            return "".join(self.VOCAB[i] for i in ids)

    def test_slots_follow_the_tokenizer_merges(self):
        from lifemate.llm_backend import ask_slots
        tok = self.MergingTok()
        slots = ask_slots(tok)
        self.assertEqual(slots, {'{"name": "': tok.VOCAB.index("sys"), '{"name":"': tok.VOCAB.index("sys"),
                                 "<function": tok.VOCAB.index("=sys")})  # not '<function=' + 'sys'

    def test_bias_only_at_the_name_slot(self):
        from lifemate.llm_backend import AskBias

        class Grid(dict):
            def __getitem__(self, key):
                return dict.get(self, key, 0.0)

        class Ids(list):
            def __getitem__(self, key):
                if isinstance(key, tuple):
                    return Ids(list.__getitem__(self, key[0])[key[1]])
                return list.__getitem__(self, key) if not isinstance(key, slice) else Ids(list.__getitem__(self, key))

        texts = {"slot": '{"name": "', "other": '"query": "'}
        for state, expected in (("slot", 2.5), ("other", 0.0)):
            scores = Grid()
            AskBias(1, 2.5, {'{"name": "': 7}, lambda ids: texts[state])(Ids([[0, 1, 2]]), scores)
            self.assertEqual(scores[0, 7], expected)


class KernelWarningTest(unittest.TestCase):
    def test_only_causal_conv1d_fallback_is_dropped(self):
        import logging
        import lifemate.llm_backend  # noqa: F401  (installs the filter)

        log = logging.getLogger("transformers.integrations.hub_kernels")
        msg = ("`{0}` is falling back to its reference PyTorch implementation because `{1}` is not installed. "
               "This is correct but much slower; install `{1}` for the optimized kernel.")
        with self.assertLogs(log, "WARNING") as seen:
            log.warning(msg.format("causal_conv1d_fn", "causal_conv1d"))
            log.warning(msg.format("chunk_gated_delta_rule", "flash-linear-attention"))
        self.assertEqual(len(seen.records), 1)
        self.assertIn("flash-linear-attention", seen.records[0].getMessage())
