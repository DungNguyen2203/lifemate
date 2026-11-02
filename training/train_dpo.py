"""v2.1 #1: DPO/RPO on top of the best SFT planner, from `make_pairs.py` pairs. Training only.

Prompts are rendered exactly like SFT/inference (`render_prompt`, same chat template kwargs), the chosen
answer is the gold step and the rejected one the model's mistake or a code-made negative. `--rpo-alpha`
adds the NLL of the chosen answer (RPO), which kept When2Call's 4B model from drifting. A new LoRA is
trained on the merged SFT model given by `--config` and merged back. No ToolEnv is opened.
Needs torch, transformers, peft, trl, datasets on a GPU (normal 2g.35gb, <= 32GB).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from lifemate.context_builder import ContextBudgetError, render_prompt  # noqa: E402

END = "<|im_end|>"


def dpo_rows(pairs: list[dict], render, *, max_prompt_tokens: int, sources: set[str] | None = None,
             seed: int = 20261031) -> tuple[list[dict], dict]:
    """`render(pair) -> (text, token count)`; drops over-long prompts and unwanted sources."""
    rows, counts = [], {"skipped_long": 0, "skipped_source": 0}
    for pair in pairs:
        if sources and pair["source"] not in sources:
            counts["skipped_source"] += 1
            continue
        try:
            text, count = render(pair)
        except ContextBudgetError:
            counts["skipped_long"] += 1
            continue
        if count > max_prompt_tokens:
            counts["skipped_long"] += 1
            continue
        rows.append({"prompt": text, "chosen": pair["chosen"] + END, "rejected": pair["rejected"] + END,
                     "source": pair["source"]})
    random.Random(seed).shuffle(rows)
    counts["rows"] = len(rows)
    return rows, counts


def dpo_dataset(rows: list[dict], dataset_cls, to_table):
    """`Dataset(table, fingerprint=...)` from the rows. Job 8003: `Dataset.from_list` fingerprints the in-memory
    table by dill-pickling it, which fails on datasets 5.1 + pyarrow 26 + dill 0.4.1 (MonthDayNano); a
    fingerprint taken from the rows' own JSON skips that and stays deterministic for caching."""
    digest = hashlib.sha256(json.dumps(rows, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    return dataset_cls(to_table(rows), fingerprint=f"dpo-{digest[:16]}")


def dpo_loss_kwargs(fields: set[str], rpo_alpha: float) -> dict:
    """DPO + `rpo_alpha` x chosen NLL (RPO) in the installed TRL's terms (31/10 audit): TRL 0.x had
    DPOConfig.rpo_alpha; 1.x dropped it for loss_type=[...] + loss_weights=[...] where 'sft' is the masked
    mean NLL of the chosen completion, i.e. the same objective."""
    if "rpo_alpha" in fields:
        return {"rpo_alpha": rpo_alpha or None}
    if "loss_weights" in fields:
        return ({"loss_type": ["sigmoid", "sft"], "loss_weights": [1.0, float(rpo_alpha)]} if rpo_alpha
                else {"loss_type": ["sigmoid"]})
    raise ValueError("this TRL's DPOConfig has neither rpo_alpha nor loss_weights")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/train_dpo.py")
    parser.add_argument("--pairs", type=Path, nargs="+", required=True, help="make_pairs.py outputs (both cross-fit halves)")
    parser.add_argument("--config", type=Path, required=True, help="LLM config whose repo is the merged SFT model")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sources", default="", help="comma list to keep (default all), e.g. on_policy,swap_id")
    parser.add_argument("--beta", type=float, default=0.1)
    parser.add_argument("--rpo-alpha", type=float, default=1.0, help="weight of the chosen NLL term (0 = plain DPO)")
    parser.add_argument("--lr", type=float, default=5e-6)
    parser.add_argument("--epochs", type=float, default=1.0)
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--max-prompt-tokens", type=int, default=8192)
    parser.add_argument("--seed", type=int, default=20261031)
    parser.add_argument("--max-steps", type=int, default=-1, help="smoke: stop after N optimizer steps")
    args = parser.parse_args(argv)

    import dataclasses

    import torch
    import trl
    from datasets import Dataset
    from peft import LoraConfig
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from trl import DPOConfig, DPOTrainer

    loss_kwargs = dpo_loss_kwargs({f.name for f in dataclasses.fields(DPOConfig)}, args.rpo_alpha)  # fail before loading

    from train_planner import LORA_TARGETS, _template_kwargs

    config = json.loads(args.config.read_text(encoding="utf-8"))
    kwargs = dict(revision=config["revision"], local_files_only=True)
    tokenizer = AutoTokenizer.from_pretrained(config["repo"], **kwargs)
    pairs = [json.loads(line) for path in args.pairs for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    # #239: a pair from a think0 decode says whether its step thinks; render it like SFT did (enable_thinking per step)
    render = lambda pair: render_prompt(pair["messages"], pair["tools"], tokenizer,
                                        template_kwargs=_template_kwargs(config, pair, 0 if "thinks" in pair else None))
    rows, counts = dpo_rows(pairs, render, max_prompt_tokens=args.max_prompt_tokens,
                            sources={s for s in args.sources.split(",") if s} or None, seed=args.seed)
    print(json.dumps({**counts, "trl": trl.__version__, "loss": loss_kwargs}))
    for row in rows[:3]:  # #239: eyeball that prompt end, chosen and rejected render like SFT/inference
        print(json.dumps({"prompt_end": row["prompt"][-300:], "chosen": row["chosen"][:500],
                          "rejected": row["rejected"][:500], "source": row["source"]}, ensure_ascii=False))
    if not rows or not rows[0]["prompt"].startswith("<|im_start|>system"):  # system prompt + tools must lead the row
        raise ValueError("no DPO rows, or a prompt that does not start with the system turn")
    model = AutoModelForCausalLM.from_pretrained(config["repo"], dtype=torch.bfloat16, **kwargs)
    torch.backends.cuda.enable_cudnn_sdp(False)  # same as inference (LocalLLM.load)
    training_args = DPOConfig(
        output_dir=str(args.out), learning_rate=args.lr, num_train_epochs=args.epochs, beta=args.beta,
        **loss_kwargs, per_device_train_batch_size=1, gradient_accumulation_steps=args.grad_accum,
        gradient_checkpointing=True, bf16=True, logging_steps=10, save_strategy="no", max_steps=args.max_steps,
        seed=args.seed, report_to=[],
        max_length=args.max_prompt_tokens + 512)
    import pyarrow as pa

    trainer = DPOTrainer(model=model, args=training_args, train_dataset=dpo_dataset(rows, Dataset, pa.Table.from_pylist),
                         processing_class=tokenizer,
                         peft_config=LoraConfig(r=args.rank, lora_alpha=2 * args.rank, lora_dropout=0.05,
                                                target_modules=LORA_TARGETS, task_type="CAUSAL_LM"))
    trainer.train()
    trainer.save_model(str(args.out / "adapter"))
    merged = trainer.model.merge_and_unload()
    merged.save_pretrained(args.out / "merged")
    tokenizer.save_pretrained(args.out / "merged")
    # sft_base: check_eval_ids follows it to the SFT run's split (a DPO run has no train_log.jsonl of its own)
    (args.out / "dpo.json").write_text(json.dumps({**counts, **{k: str(v) for k, v in vars(args).items()},
                                                   "sft_base": config["repo"], "trl": trl.__version__,
                                                   "loss": loss_kwargs}, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
