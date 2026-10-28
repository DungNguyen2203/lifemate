"""P35: verifiable next-call reward for GRPO, ToolRL-style (arXiv 2504.13958). Training only.

The reward mirrors the scorer: a call counts when the name is right, the argument key set is the
gold one, non-fuzzy values are identical and fuzzy (`x-match: fuzzy`) values have token-F1 > 0.6
(`lifemate.evaluation._matches`). Partial credit gives GRPO a gradient before calls are exact:

    invalid output                         0.0
    stop when gold stops / exact gold call  1.0
    otherwise 0.1 (valid format) + 0.2 (tool name) + 0.2 (key-set Jaccard) + 0.5 (share of gold
    values matched), minus 0.1 per extra call in the same turn (extra calls cost precision).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lifemate.decision_decoder import DecisionDecodeError, decode_decisions  # noqa: E402
from lifemate.evaluation import _matches, token_f1  # noqa: E402


def _value_ok(key: str, gold, pred, loose: set[str]) -> bool:
    return token_f1(gold, pred) > 0.6 if key in loose else gold == pred


def next_call_reward(completion: str, target: str, fuzzy: dict[str, set[str]]) -> float:
    """`target` is the SFT target text (`<tool_call>` block, or plain text for stop)."""
    try:
        calls = decode_decisions(completion)
    except DecisionDecodeError:
        return 0.0
    gold = decode_decisions(target)
    if not gold:
        return 1.0 if not calls else 0.0
    if not calls:
        return 0.1
    first, expected = calls[0], gold[0]
    penalty = 0.1 * (len(calls) - 1)
    as_dict = lambda c: {"name": c.name, "arguments": c.arguments}
    if _matches(as_dict(expected), as_dict(first), fuzzy):
        return max(0.0, 1.0 - penalty)
    if first.name != expected.name:
        return max(0.0, 0.1 - penalty)
    gold_keys, pred_keys = set(expected.arguments), set(first.arguments)
    union = gold_keys | pred_keys
    jaccard = len(gold_keys & pred_keys) / len(union) if union else 1.0
    loose = fuzzy.get(expected.name, set())
    values = (sum(k in first.arguments and _value_ok(k, v, first.arguments[k], loose)
                  for k, v in expected.arguments.items()) / len(expected.arguments)) if expected.arguments else 1.0
    return max(0.0, 0.1 + 0.2 + 0.2 * jaccard + 0.5 * values - 0.1 - penalty)  # -0.1: not exact


def batch_rewards(completions: list, target: list[str], fuzzy: dict[str, set[str]]) -> list[float]:
    """TRL reward-function shape: completions are strings or chat message lists."""
    texts = [c if isinstance(c, str) else c[-1]["content"] for c in completions]
    return [next_call_reward(text, gold, fuzzy) for text, gold in zip(texts, target)]
