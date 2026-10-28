"""Multi-step RL rollouts for the planner (decision #25). Training only, never inference.

One rollout = the real inference path (`infer_one`: ASR text -> planner turns -> official SDK) on one
train record, with a sampling LLM instead of the greedy one. Each rollout gets a fresh ToolEnv of
the train split (allowed for training by decision #25; inference keeps one env per sample). The
reward is the published scoring rule as implemented by the proxy evaluator (`score_sample`): state
hash must match, then F1 over matched calls. Gold calls/hash are used only to score.
"""
from __future__ import annotations

import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lifemate.context_builder import render_prompt  # noqa: E402
from lifemate.evaluation import _matches, fuzzy_fields, score_sample  # noqa: E402
from lifemate.inference import InferenceConfig, infer_one  # noqa: E402
from lifemate.planner import OfflinePlanner  # noqa: E402
from lifemate.text_normalize import format_nbest  # noqa: E402

# No wall-clock limit while training (sampling is slower than greedy); same step cap as inference.
ROLLOUT_CONFIG = InferenceConfig(max_steps=8, budget_seconds=600.0)


class TextTranscriber:
    """ASR text from a transcript file (cross-fitted, like inference noise), gold text as fallback."""

    def __init__(self, texts: dict, folder: Path, *, fallback: dict):
        self.texts, self.folder, self.fallback = texts, Path(folder), fallback

    def transcribe(self, audio: Path) -> str:
        key = Path(audio).relative_to(self.folder).as_posix()
        return format_nbest(self.texts[key]) if key in self.texts else self.fallback[key]  # N-best list too (#24)


class SamplingLLM:
    """`LocalLLM.generate` with sampling; renders the prompt exactly like inference and records
    (prompt token ids, completion token ids incl. the end token) for the policy-gradient step."""

    def __init__(self, model, tokenizer, *, temperature: float, max_new_tokens: int = 384,
                 max_context_tokens: int = 16384, template_kwargs: dict | None = None):
        self.model, self.tokenizer = model, tokenizer
        self.temperature, self.max_new_tokens, self.max_context_tokens = temperature, max_new_tokens, max_context_tokens
        self.template_kwargs = template_kwargs
        self.end_ids = {tokenizer.convert_tokens_to_ids("<|im_end|>"), tokenizer.eos_token_id}
        self.turns: list[tuple[list[int], list[int]]] = []

    def generate(self, messages: list[dict], chat_tools: list[dict]) -> str:
        import torch

        text, _ = render_prompt(messages, chat_tools, self.tokenizer, max_context_tokens=self.max_context_tokens,
                                max_new_tokens=self.max_new_tokens, template_kwargs=self.template_kwargs)
        ids = self.tokenizer(text, return_tensors="pt", add_special_tokens=False).input_ids.to(self.model.device)
        with torch.inference_mode():
            out = self.model.generate(input_ids=ids, attention_mask=torch.ones_like(ids), do_sample=True,
                                      temperature=self.temperature, top_p=1.0, top_k=0,
                                      max_new_tokens=self.max_new_tokens,
                                      pad_token_id=self.tokenizer.eos_token_id)
        completion = out[0, ids.shape[1]:].tolist()
        for i, token in enumerate(completion):
            if token in self.end_ids:
                completion = completion[:i + 1]
                break
        self.turns.append((ids[0].tolist(), completion))
        return self.tokenizer.decode(completion, skip_special_tokens=True).strip()


def prefix_progress(gold_calls: list[dict], pred_calls: list[dict], fuzzy: dict) -> float:
    """Share of gold calls matched in order before the first divergence (proxy matching rules).
    A dense signal for groups whose rollouts all score 0 on the all-or-nothing hash."""
    if not gold_calls:
        return 0.0 if pred_calls else 1.0
    done = 0
    for gold, pred in zip(gold_calls, pred_calls):
        if not _matches(gold, pred, fuzzy):
            break
        done += 1
    return done / len(gold_calls)


def rollout(sample, catalog: dict, llm, transcriber, factory, gold_calls: list[dict], gold_hash: str,
            *, prompt_version: str = "v1", max_retries: int = 1) -> tuple[float, float]:
    """Run one sampled trajectory; return (proxy score in [0, 1], prefix progress in [0, 1]).
    Failed samples are scored on the SDK log they leave behind, as `--partial-rows` would submit them."""
    planner = OfflinePlanner(llm, prompt_version=prompt_version, max_retries=max_retries)
    result = infer_one(sample, catalog, transcriber, planner, factory, ROLLOUT_CONFIG)
    row = result.get("row") or result.get("partial")
    if row is None:
        return 0.0, 0.0
    fuzzy = fuzzy_fields(catalog)
    return (score_sample(gold_calls, row["tool_calls"], row["state_hash"], gold_hash, fuzzy),
            prefix_progress(gold_calls, row["tool_calls"], fuzzy))


def group_advantages(rewards: list[float], eps: float = 1e-6) -> list[float]:
    """GRPO advantages: reward minus the group mean, over the group std; all-equal groups give 0."""
    mean = statistics.fmean(rewards)
    std = statistics.pstdev(rewards)
    if std < eps:
        return [0.0] * len(rewards)
    return [(r - mean) / std for r in rewards]
