import json
import random
import unittest

from lifemate.context_builder import ContextBudgetError
from training.make_pairs import THINK_END, build_pairs, hard_negatives, rejected_text, scorer_wrong, seen_ids
from training.prepare_planner_data import _target
from training.rewards import exact_reward, group_variance_share
from training.train_dpo import dpo_dataset, dpo_loss_kwargs, dpo_rows


def chat_tool(name, props, required=(), kind_xref=None):
    properties = {p: {"type": "string", **({"x-ref": kind_xref} if p == "pet_id" and kind_xref else {})} for p in props}
    return {"type": "function", "function": {"name": name, "description": name,
                                             "parameters": {"type": "object", "properties": properties,
                                                            "required": list(required)}}}


TOOLS = [chat_tool("pet.list", []), chat_tool("pet.search", ["query"]),
         chat_tool("pet.book", ["pet_id", "time"], ["pet_id", "time"], kind_xref="pet.pets"),
         chat_tool("sys.ask_missing_info", ["tool_name", "params"], ["tool_name", "params"])]
MESSAGES = [{"role": "user", "content": "đặt lịch tắm cho bé Mực"},
            {"role": "tool", "content": json.dumps({"ok": True, "pets": [{"id": "p1", "name": "Mực"}, {"id": "p2"}]})}]
BOOK = {"name": "pet.book", "arguments": {"pet_id": "p1", "time": "2026-11-01T17:00:00+07:00"}}


class PairTests(unittest.TestCase):  # v2.1 #1
    def test_seen_ids_from_tool_results_only(self):
        self.assertEqual(seen_ids(MESSAGES + [{"role": "user", "content": '{"id": "x9"}'}]), ["p1", "p2"])

    def test_hard_negatives_are_wrong_in_one_way_each(self):
        target = _target(BOOK, "xml")
        negatives = dict(hard_negatives(target, TOOLS, MESSAGES, "xml", random.Random(0)))
        self.assertEqual(set(negatives), {"wrong_tool", "swap_id", "over_ask"})
        self.assertIn("p2", negatives["swap_id"])
        self.assertIn("sys.ask_missing_info", negatives["over_ask"])
        self.assertNotIn("<function=pet.book>", negatives["wrong_tool"])
        query = _target({"name": "pet.search", "arguments": {"query": "bé Mực nhà"}}, "json")
        drift = dict(hard_negatives(query, TOOLS, MESSAGES, "json", random.Random(0)))["query_drift"]
        self.assertIn('"query": "bé Mực"', drift)
        self.assertEqual(hard_negatives("Đã xong.", TOOLS, MESSAGES, "xml", random.Random(0)), [])

    def test_on_policy_pairs_and_error_rate(self):
        target = _target(BOOK, "xml")
        examples = [{"id": "a", "step": 0, "messages": MESSAGES, "tools": TOOLS, "target": target},
                    {"id": "b", "step": 1, "messages": MESSAGES, "tools": TOOLS, "target": target}]
        per_example = {("a", 0): {"lora": {"match": False}, "lora_text": "Đã xong."},
                       ("b", 1): {"lora": {"match": True}, "lora_text": target}}
        pairs, counts = build_pairs(examples, per_example, "xml", random.Random(0), max_negatives=1)
        self.assertEqual(counts["on_policy_errors"], 1)
        self.assertEqual(counts["errors_per_100_steps"], 50.0)
        self.assertEqual(sum(p["source"] == "on_policy" for p in pairs), 1)
        self.assertTrue(all(p["chosen"] == target and p["rejected"] != target for p in pairs))

    def test_scorer_wrong_is_order_free_and_fuzzy(self):  # #239
        search = {"name": "pet.search", "arguments": {"query": "bé Mực"}}
        remaining = [search, BOOK]
        self.assertFalse(scorer_wrong(_target(BOOK, "xml"), remaining, {}))  # gold's later call first: not a mistake
        self.assertTrue(scorer_wrong(_target({"name": "pet.list", "arguments": {}}, "xml"), remaining, {}))
        self.assertTrue(scorer_wrong("Đã xong.", remaining, {}))  # stops with calls left
        self.assertFalse(scorer_wrong("Đã xong.", [], {}))
        self.assertTrue(scorer_wrong(_target(BOOK, "xml"), [], {}))  # acts after gold is done
        self.assertTrue(scorer_wrong("<tool_call>broken", remaining, {}))
        near = _target({"name": "pet.search", "arguments": {"query": "tìm bé Mực"}}, "xml")
        self.assertTrue(scorer_wrong(near, remaining, {}))
        self.assertFalse(scorer_wrong(near, remaining, {"pet.search": {"query"}}))  # token-F1 0.8 > 0.6

    def test_scorer_wrong_types_xml_values_like_the_runtime(self):  # #239: xml scalars decode as strings
        topup = {"name": "pet.tip", "arguments": {"amount": 50000}}
        tools = {"pet.tip": {"parameters": {"type": "object", "properties": {"amount": {"type": "integer"}}}}}
        self.assertTrue(scorer_wrong(_target(topup, "xml"), [topup], {}))  # "50000" != 50000 without the schema
        self.assertFalse(scorer_wrong(_target(topup, "xml"), [topup], {}, tools))

    def test_thinking_step_pairs_share_the_gold_rationale(self):  # #239: think0 decodes
        call = _target(BOOK, "xml")
        chosen = "Bé Mực đã có trong kết quả." + THINK_END + call
        wrong = _target({"name": "pet.list", "arguments": {}}, "xml")
        self.assertEqual(rejected_text("Mình liệt kê trước.\n</think>\n\n" + wrong, chosen, True),
                         "Bé Mực đã có trong kết quả." + THINK_END + wrong)
        self.assertEqual(rejected_text("Mình liệt kê trước. " + wrong, chosen, True),  # </think> lost in decoding
                         "Bé Mực đã có trong kết quả." + THINK_END + wrong)
        self.assertIsNone(rejected_text("Mình nghĩ mãi", chosen, True))
        self.assertEqual(rejected_text(" " + wrong + "\n", call, False), wrong)
        examples = [{"id": "a", "step": 0, "messages": MESSAGES, "tools": TOOLS, "target": chosen, "thinks": True}]
        per_example = {("a", 0): {"lora": {"match": False}, "lora_text": "Mình liệt kê trước.\n</think>\n\n" + wrong}}
        pairs, counts = build_pairs(examples, per_example, "xml", random.Random(0), max_negatives=3,
                                    gold={"a": [BOOK]}, fuzzy={}, negative_sources={"wrong_tool", "swap_id"})
        self.assertEqual({p["source"] for p in pairs}, {"on_policy", "wrong_tool", "swap_id"})  # no over_ask
        self.assertTrue(all(p["rejected"].startswith("Bé Mực đã có trong kết quả." + THINK_END) and p["thinks"]
                            for p in pairs))
        per_example[("a", 0)]["lora_text"] = "Đặt luôn.\n</think>\n\n" + call  # right call, own rationale
        pairs, counts = build_pairs(examples, per_example, "xml", random.Random(0), max_negatives=0,
                                    gold={"a": [BOOK]}, fuzzy={})
        self.assertEqual((pairs, counts["on_policy_errors"]), ([], 0))


class DpoRowTests(unittest.TestCase):
    def test_rows_render_filter_and_end_token(self):
        pairs = [{"messages": [], "tools": [], "chosen": "c", "rejected": "r", "source": s}
                 for s in ("on_policy", "swap_id", "long", "budget")]

        def render(pair, state={"n": 0}):
            state["n"] += 1
            if state["n"] == 4:
                raise ContextBudgetError("too long")
            return "PROMPT", 9999 if state["n"] == 3 else 10

        rows, counts = dpo_rows(pairs, render, max_prompt_tokens=100)
        self.assertEqual(counts, {"skipped_long": 2, "skipped_source": 0, "rows": 2})
        self.assertTrue(all(r["chosen"].endswith("<|im_end|>") for r in rows))
        rows, counts = dpo_rows(pairs[:2], lambda p: ("P", 1), max_prompt_tokens=100, sources={"swap_id"})
        self.assertEqual([r["source"] for r in rows], ["swap_id"])


class GrpoRewardTests(unittest.TestCase):  # v2.1 #2
    def test_exact_reward_is_binary(self):
        target = _target(BOOK, "xml")
        self.assertEqual(exact_reward(target, target, {}), 1.0)
        near = _target({**BOOK, "arguments": {**BOOK["arguments"], "pet_id": "p2"}}, "xml")
        self.assertEqual(exact_reward(near, target, {}), 0.0)
        self.assertEqual(exact_reward("Đã xong.", "Đã xong.", {}), 1.0)

    def test_group_variance_share(self):
        self.assertEqual(group_variance_share([1, 1, 0, 1, 0, 0, 0, 0], 4), 0.5)
        self.assertEqual(group_variance_share([], 4), 0.0)


class DpoLossKwargsTests(unittest.TestCase):  # 31/10 audit: rpo_alpha is not a DPOConfig field in TRL 1.x
    def test_rpo_maps_to_the_fields_the_installed_trl_has(self):
        new = {"loss_type", "loss_weights", "beta"}
        self.assertEqual(dpo_loss_kwargs(new, 1.0), {"loss_type": ["sigmoid", "sft"], "loss_weights": [1.0, 1.0]})
        self.assertEqual(dpo_loss_kwargs(new, 0.0), {"loss_type": ["sigmoid"]})
        self.assertEqual(dpo_loss_kwargs({"rpo_alpha", "beta"}, 0.5), {"rpo_alpha": 0.5})
        self.assertEqual(dpo_loss_kwargs({"rpo_alpha", "beta"}, 0.0), {"rpo_alpha": None})
        with self.assertRaises(ValueError):
            dpo_loss_kwargs({"beta"}, 1.0)


class DpoDatasetTests(unittest.TestCase):  # 8003: datasets 5.1 + pyarrow 26 cannot dill-pickle a table to fingerprint it
    def test_dataset_gets_a_content_fingerprint_instead_of_hashing_the_table(self):
        seen = {}

        class FakeDataset:
            def __init__(self, table, fingerprint=None):
                seen["table"], seen["fingerprint"] = table, fingerprint

        rows = [{"prompt": "P", "chosen": "a", "rejected": "b", "source": "on_policy"}]
        dpo_dataset(rows, FakeDataset, lambda r: ("table", r))
        first = seen["fingerprint"]
        self.assertEqual(seen["table"], ("table", rows))
        self.assertRegex(first, r"^dpo-[0-9a-f]{16}$")
        dpo_dataset(rows, FakeDataset, lambda r: r)
        self.assertEqual(seen["fingerprint"], first)
        dpo_dataset([{**rows[0], "chosen": "c"}], FakeDataset, lambda r: r)
        self.assertNotEqual(seen["fingerprint"], first)


if __name__ == "__main__":
    unittest.main()
