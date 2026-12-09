"""Offline deterministic LLM backend (P04 contract). torch/transformers imported on first use."""
from __future__ import annotations

import json
import logging
import os
import re
from pathlib import Path

from .context_builder import MAX_CONTEXT_TOKENS, render_prompt

# causal_conv1d stays off on purpose (#190: 15/291 rows changed, p50 only -2%), so drop transformers'
# per-run reminder about it; the fla fallback warning stays, it means LIFEMATE_FLA was forgotten.
logging.getLogger("transformers.integrations.hub_kernels").addFilter(
    lambda record: "`causal_conv1d` is not installed" not in record.getMessage())


def reusable_prefix(new_ids: list[int], old_ids: list[int], *, cached: int) -> int:
    """Tokens of the KV cache still valid for `new_ids`; always leaves one token to feed."""
    common = 0
    for a, b in zip(new_ids, old_ids):
        if a != b:
            break
        common += 1
    return max(0, min(common, cached, len(new_ids) - 1))


def snapshot_plan(ids: list[int], prefix_ids: list[int], *, snap_ids: list[int]) -> tuple[int, int]:
    """#183 (hybrid models, whose recurrent state cannot be cropped): (b, start) where b is where the
    snapshot of this turn ends (the rendered messages without the generation prompt, only when they are
    exactly a token prefix of the prompt) and start is how much of it the previous snapshot already holds.
    (0, 0) means no snapshot this turn."""
    b = len(prefix_ids)
    if not 0 < b < len(ids) or ids[:b] != prefix_ids:
        return 0, 0
    start = len(snap_ids)
    return b, start if 0 < start <= b and ids[:start] == snap_ids else 0



class TokenRunGuard:
    """Greedy decoding can loop on one token (job 7082, train_1117: a number of endless zeros until
    max_new_tokens, then an undecodable turn). Once the completion has repeated the same token
    `max_run` times in a row, that token is banned for the next step; normal output is unchanged."""

    def __init__(self, prompt_len: int, max_run: int = 32):
        self.prompt_len, self.max_run = prompt_len, max_run

    def __call__(self, input_ids, scores):
        tail = input_ids[0, self.prompt_len:][-self.max_run:]
        if len(tail) == self.max_run and bool((tail == tail[-1]).all()):
            scores[0, tail[-1]] = float("-inf")
        return scores

class ThinkBudget:
    """#148: with thinking on, force </think> once `budget` tokens were generated without it, so a long
    rationale cannot eat the 30 s per-sample limit; after </think> the output is untouched."""

    def __init__(self, prompt_len: int, budget: int, close_id: int):
        self.prompt_len, self.budget, self.close_id = prompt_len, budget, close_id

    def __call__(self, input_ids, scores):
        generated = input_ids[0, self.prompt_len:]
        if len(generated) >= self.budget and not bool((generated == self.close_id).any()):
            forced = scores[0, self.close_id].clone()
            scores[0, :] = float("-inf")
            scores[0, self.close_id] = forced if forced.isfinite() else 0.0
        return scores


def template_kwargs_for(base: dict, override) -> dict:
    """#177: the config's chat template kwargs, with a per-turn override (e.g. think only at step 0)."""
    return {**(base or {}), **(override or {})}


def thinking_on(kwargs: dict) -> bool:
    """Qwen3.5's template thinks unless enable_thinking is false."""
    return kwargs.get("enable_thinking") is not False


ASK_TOOL = "sys.ask_missing_info"
CALL_LEAD = "<tool_call>\n"
NAME_PREFIXES = ('{"name": "', '{"name":"', "<function=")  # JSON target format and Qwen3.5 XML


def ask_slots(tokenizer) -> dict[str, int]:
    """v2.1 #5: {end of the generated text -> token id that starts the ask tool's name there}. Found with the
    real tokenizer because BPE merges differ per slot: Qwen3.5 encodes `<function=sys.ask...` as `<`,
    `function`, `=sys`, so the slot is `<function` and the token `=sys` (#172: with the literal `<function=`
    slot and the bare `sys` token the bias never fired, 7951/7952 were byte-identical to the baseline)."""
    slots = {}
    for prefix in NAME_PREFIXES:
        lead = tokenizer(CALL_LEAD + prefix, add_special_tokens=False).input_ids
        full = tokenizer(CALL_LEAD + prefix + ASK_TOOL, add_special_tokens=False).input_ids
        k = next((i for i, (a, b) in enumerate(zip(lead, full)) if a != b), len(lead))
        slot = tokenizer.decode(full[:k], skip_special_tokens=False)[len(CALL_LEAD):]
        slots[slot] = full[k]
    return slots


class AskBias:
    """v2.1 #5: add `bias` to the logit of the token that starts `sys.ask_missing_info`, exactly where a
    tool name starts (`ask_slots`). bias > 0 asks more, < 0 asks less. On the large fold Qwen3.5 under-asks
    (half A: gold 11 asks, model 5; #172). Deterministic; bias 0 is never installed."""

    def __init__(self, prompt_len: int, bias: float, slots: dict[str, int], decode, window: int = 8):
        self.prompt_len, self.bias, self.slots, self.decode, self.window = prompt_len, bias, slots, decode, window

    def __call__(self, input_ids, scores):
        generated = input_ids[0, self.prompt_len:]
        if len(generated):
            text = self.decode(generated[-self.window:])
            for slot, token_id in self.slots.items():
                if text.endswith(slot):
                    scores[0, token_id] = scores[0, token_id] + self.bias
                    break
        return scores


def stop_token_ids(tokenizer, configured) -> list[int]:
    """Generation must stop at the chat turn end. Qwen3.5's saved generation_config lists only <|endoftext|>,
    so the model wrote a correct call, then <|im_end|>, then invented further turns (#104, e2e 7275 = 0)."""
    ids = set(configured if isinstance(configured, list) else [configured] if configured is not None else [])
    for token in ("<|im_end|>",):
        token_id = tokenizer.convert_tokens_to_ids(token)
        if isinstance(token_id, int) and token_id >= 0:
            ids.add(token_id)
    if tokenizer.eos_token_id is not None:
        ids.add(tokenizer.eos_token_id)
    return sorted(ids)


def load_kwargs(load_4bit: bool, dtype: str) -> dict:
    """from_pretrained kwargs: bf16 as scored, or NF4 for a teacher too big for a 2g.35gb slice (T4: Qwen3.8-27B
    is 55.6GB in bf16 and 30.9GB in FP8; never the submitted planner, which must stay < 5B)."""
    import torch

    if not load_4bit:
        return {"dtype": getattr(torch, dtype)}
    from transformers import BitsAndBytesConfig
    return {"dtype": torch.bfloat16, "quantization_config": BitsAndBytesConfig(
        load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True)}


class LocalLLM:
    def __init__(self, repo: str, revision: str, *, max_context_tokens: int, max_new_tokens: int,
                 seed: int, dtype: str = "bfloat16", max_memory: dict | None = None,
                 prefix_cache: bool = False, chat_template_kwargs: dict | None = None,
                 think_budget: int | None = None, ask_bias: float = 0.0, temperature: float | None = None,
                 load_4bit: bool = False, adapter: str | None = None, prefix_snapshot: bool = False):
        if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
            raise ValueError("revision must be a pinned 40-hex commit")
        if not 0 < max_new_tokens < max_context_tokens <= MAX_CONTEXT_TOKENS:
            raise ValueError("need 0 < max_new_tokens < max_context_tokens <= 16384")
        # Compute dtype only; never quantization. bf16 is the official config, float32 exists for
        # CPUs without bf16 instructions (bf16 matmul ~1000x slower there; measured 27/10/2026).
        if dtype not in ("bfloat16", "float32"):
            raise ValueError("dtype must be bfloat16 or float32")
        self.repo, self.revision, self.dtype, self.seed = repo, revision, dtype, seed
        self.max_context_tokens, self.max_new_tokens = max_context_tokens, max_new_tokens
        # e.g. {0: "3GiB", "cpu": "24GiB"} for small local GPUs; JSON gives GPU keys as strings
        self.max_memory = {int(k) if str(k).isdigit() else k: v for k, v in max_memory.items()} if max_memory else None
        # P20.a: keep the KV cache of the previous turn and reuse the shared token prefix
        # (system + tools + earlier turns) instead of re-prefilling it on every generation.
        self.prefix_cache = prefix_cache
        # #183: Qwen3.5 instead keeps a copy of the cache at the end of the last message and extends it
        # with only the new turns on the next step (the prefill continues the recurrent state).
        self.prefix_snapshot = prefix_snapshot
        self._snap, self._snap_ids = None, []
        # e.g. {"enable_thinking": false} for hybrid-thinking models (Qwen3.5); None for Qwen3-2507
        self.chat_template_kwargs = dict(chat_template_kwargs or {})
        self.think_budget = think_budget  # #148: max rationale tokens when enable_thinking is on
        self.ask_bias = float(ask_bias or 0.0)  # v2.1 #5: logit bias on starting an ask
        self.temperature = temperature  # v5 T0-a: dev-only sampling (pass@k); None = greedy, the scored config
        self.load_4bit, self.adapter = bool(load_4bit), adapter  # T4 teacher: NF4 base + unmerged LoRA
        self._cache = None
        self._cached_ids: list[int] = []
        self._model = None
        self._tokenizer = None

    @classmethod
    def from_mapping(cls, config: dict, **overrides) -> "LocalLLM":
        config = {**config, **{k: overrides.pop(k) for k in ("dtype",) if k in overrides}}
        generation = config["generation"]
        if generation.get("do_sample") is not False or generation.get("num_beams") != 1:
            raise ValueError("decoding must be greedy: do_sample=false, num_beams=1")
        seed, temperature = generation["seed"], None
        if "dev_sampling" in config:  # v5 T0-a: K sampled dev runs for pass@k; e2e_dev.sbatch sets the env, the image never does
            if os.environ.get("LIFEMATE_DEV_SAMPLING") != "1":
                raise ValueError("dev_sampling is dev-only: needs LIFEMATE_DEV_SAMPLING=1 (submissions are greedy)")
            temperature, seed = config["dev_sampling"]["temperature"], int(config["dev_sampling"]["seed"])
            if not isinstance(temperature, (int, float)) or temperature <= 0:
                raise ValueError("dev_sampling temperature must be a number > 0")
        return cls(config["repo"], config["revision"], max_context_tokens=config["max_context_tokens"],
                   max_new_tokens=config["max_new_tokens"], seed=seed, temperature=temperature,
                   dtype=config["dtype"], prefix_cache=config.get("prefix_cache", False),
                   chat_template_kwargs=config.get("chat_template_kwargs"),
                   think_budget=config.get("think_budget"), ask_bias=config.get("ask_bias", 0.0),
                   load_4bit=config.get("load_4bit", False), adapter=config.get("adapter"),
                   prefix_snapshot=config.get("prefix_snapshot", False), **overrides)

    @classmethod
    def from_config(cls, path: Path, **overrides) -> "LocalLLM":
        return cls.from_mapping(json.loads(Path(path).read_text(encoding="utf-8")), **overrides)

    @property
    def tokenizer(self):
        if self._tokenizer is None:
            from transformers import AutoTokenizer
            self._tokenizer = AutoTokenizer.from_pretrained(self.repo, revision=self.revision,
                                                            local_files_only=True)
        return self._tokenizer

    def load(self) -> None:
        if self._model is not None:
            return
        import torch
        from transformers import AutoModelForCausalLM

        kwargs = dict(revision=self.revision, local_files_only=True, **load_kwargs(self.load_4bit, self.dtype))
        if self.max_memory:  # same artifact, CPU offload; slow but real
            kwargs.update(device_map="auto", max_memory=self.max_memory)
        else:
            kwargs.update(device_map="cuda" if torch.cuda.is_available() else "cpu")
        self._model = AutoModelForCausalLM.from_pretrained(self.repo, **kwargs).eval()
        if self.adapter:
            from peft import PeftModel
            self._model = PeftModel.from_pretrained(self._model, self.adapter).eval()
        # cuDNN SDPA builds a new plan for every KV length, i.e. every decoded token (measured on
        # MIG 1g.18gb: 32 tokens @5.3K prompt 11.9s with it, 1.8s without). Flash/mem-efficient stay on.
        torch.backends.cuda.enable_cudnn_sdp(False)

    def reset_cache(self) -> None:
        """Baseline v2 R1: drop the prefix KV cache so a sample's output never depends on the one
        before it (a cache kept across samples gave 83/101 turns equal to no-cache). Within a sample
        the cache is still reused between steps."""
        self._cache, self._cached_ids = None, []
        self._snap, self._snap_ids = None, []

    def _snapshot_cache(self, ids: list[int], messages: list[dict], chat_tools: list[dict], kwargs: dict):
        """#183: cache holding ids[:b] for this turn's generate (None: no snapshot), and a copy kept for the next."""
        import copy
        import torch
        from transformers import DynamicCache

        prefix = self.tokenizer.apply_chat_template(messages, tools=chat_tools or None, add_generation_prompt=False,
                                                    tokenize=False, **kwargs)
        prefix_ids = self.tokenizer(prefix, add_special_tokens=False).input_ids
        b, start = snapshot_plan(ids, prefix_ids, snap_ids=self._snap_ids)
        if not b:
            self._snap, self._snap_ids = None, []
            return None
        cache = self._snap if start else DynamicCache(config=self._model.config)
        with torch.inference_mode():
            if b > start:
                self._model(input_ids=torch.tensor([ids[start:b]], device=self._model.device),
                            past_key_values=cache, use_cache=True, logits_to_keep=1)
            if cache.get_seq_length() != b:
                raise RuntimeError(f"snapshot cache holds {cache.get_seq_length()} tokens, expected {b}")
            self._snap, self._snap_ids = copy.deepcopy(cache), ids[:b]
        return cache

    def _processors(self, prompt_len: int, thinking: bool = True) -> list:
        processors = [TokenRunGuard(prompt_len)]
        if self.think_budget and thinking:  # on a turn that does not think, </think> is already in the prompt
            processors.append(ThinkBudget(prompt_len, self.think_budget,
                                          self.tokenizer.convert_tokens_to_ids("</think>")))
        if self.ask_bias:
            processors.append(AskBias(prompt_len, self.ask_bias, ask_slots(self.tokenizer),
                                      lambda ids: self.tokenizer.decode(ids, skip_special_tokens=False)))
        return processors

    def decoding(self) -> dict:
        """Greedy unless dev sampling is on; sampling is plain temperature (no top-p/top-k truncation)."""
        if self.temperature is None:
            return {"do_sample": False, "temperature": None, "top_p": None, "top_k": None}
        return {"do_sample": True, "temperature": float(self.temperature), "top_p": 1.0, "top_k": 0}

    def generate(self, messages: list[dict], chat_tools: list[dict], template_kwargs: dict | None = None) -> str:
        """Greedy completion of one assistant turn; raises ContextBudgetError instead of truncating.
        `template_kwargs` (#177) override the config's for this turn, e.g. {"enable_thinking": False}."""
        kwargs = template_kwargs_for(self.chat_template_kwargs, template_kwargs)
        text, _ = render_prompt(messages, chat_tools, self.tokenizer,
                                max_context_tokens=self.max_context_tokens, max_new_tokens=self.max_new_tokens,
                                template_kwargs=kwargs)
        self.load()
        import torch
        from transformers import LogitsProcessorList

        inputs = self.tokenizer(text, return_tensors="pt", add_special_tokens=False).to(self._model.device)
        torch.manual_seed(self.seed)
        extra = {}
        if self.prefix_cache:
            from transformers import DynamicCache

            ids = inputs["input_ids"][0].tolist()
            cached = self._cache.get_seq_length() if self._cache is not None else 0
            keep = reusable_prefix(ids, self._cached_ids, cached=cached)
            if keep:
                if keep < cached:
                    self._cache.crop(keep - cached)  # transformers 5 crop takes "drop N" as -N
            else:
                self._cache = DynamicCache(config=self._model.config)
            extra["past_key_values"] = self._cache
        elif self.prefix_snapshot:
            cache = self._snapshot_cache(inputs["input_ids"][0].tolist(), messages, chat_tools, kwargs)
            if cache is not None:
                extra["past_key_values"] = cache
        with torch.inference_mode():
            output = self._model.generate(**inputs, num_beams=1, max_new_tokens=self.max_new_tokens,
                                          **self.decoding(),
                                          pad_token_id=self.tokenizer.eos_token_id,
                                          eos_token_id=stop_token_ids(self.tokenizer,
                                                                      self._model.generation_config.eos_token_id),
                                          logits_processor=LogitsProcessorList(
                                              self._processors(inputs["input_ids"].shape[1], thinking_on(kwargs))),
                                          **extra)
        if self.prefix_cache:
            self._cached_ids = output[0].tolist()
        new_tokens = output[0, inputs["input_ids"].shape[1]:]
        return self.tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
