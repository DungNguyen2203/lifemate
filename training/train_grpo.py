"""P35: GRPO on top of the best SFT planner (merged), with the verifiable next-call reward.

Prompts are the SFT steps rendered exactly like inference (same `build_examples`, prompt version
and chat template); the reward is `rewards.next_call_reward` against the gold step. No SDK or
environment is needed: every prompt is a teacher-forced gold prefix of a train record.
Sampling (temperature) is used for exploration during training only; inference stays greedy.
Needs: torch, transformers, peft, trl (GRPOTrainer), datasets. Run on a GPU machine.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from lifemate.context_builder import ContextBudgetError, render_prompt  # noqa: E402
from lifemate.evaluation import fuzzy_fields  # noqa: E402
from rewards import batch_rewards  # noqa: E402
from train_planner import LORA_TARGETS, STOP_TEXT, _load, build_examples  # noqa: E402


def select_prompts(examples: list[dict], *, stop_share: float, limit: int | None, seed: int) -> list[dict]:
    """Calls are the hard part; keep only `stop_share` of stop steps (all of them by default)."""
    rng = random.Random(seed)
    kept = [e for e in examples if e["target"] != STOP_TEXT or rng.random() < stop_share]
    rng.shuffle(kept)
    return kept[:limit] if limit else kept


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/train_grpo.py")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--split-file", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True, help="LLM config whose repo is the merged SFT model")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--prompt-version", choices=("v1", "v2"), default="v1")
    parser.add_argument("--normalize-digits", action="store_true")
    parser.add_argument("--extra-records", type=Path)
    parser.add_argument("--extra-catalog", type=Path)
    parser.add_argument("--max-prompt-tokens", type=int, default=8192, help="skip longer prompts (memory)")
    parser.add_argument("--stop-share", type=float, default=0.3)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--num-generations", type=int, default=8)
    parser.add_argument("--temperature", type=float, default=1.0)
    parser.add_argument("--lr", type=float, default=5e-6)
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--epochs", type=float, default=1.0)
    parser.add_argument("--beta", type=float, default=0.04, help="KL to the SFT model")
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--seed", type=int, default=20261027)
    args = parser.parse_args(argv)
    args.mode = "train"  # `_load` adds synthetic records only in train mode

    import torch
    from datasets import Dataset
    from peft import LoraConfig
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from trl import GRPOConfig, GRPOTrainer

    records, catalog, split = _load(args)
    config = json.loads(args.config.read_text(encoding="utf-8"))
    kwargs = dict(revision=config["revision"], local_files_only=True)
    tokenizer = AutoTokenizer.from_pretrained(config["repo"], **kwargs)
    rows, skipped = [], 0
    examples = build_examples(records, catalog, set(split["train"]), seed=args.seed,
                              prompt_version=args.prompt_version, normalize_digits=args.normalize_digits)
    for example in select_prompts(examples, stop_share=args.stop_share, limit=args.limit, seed=args.seed):
        try:
            text, count = render_prompt(example["messages"], example["tools"], tokenizer,
                                        template_kwargs=config.get("chat_template_kwargs"))
        except ContextBudgetError:
            skipped += 1
            continue
        if count > args.max_prompt_tokens:
            skipped += 1
            continue
        rows.append({"prompt": text, "target": example["target"]})
    print(json.dumps({"prompts": len(rows), "skipped": skipped}))
    fuzzy = fuzzy_fields(catalog)

    def reward(completions, target, **_):
        return batch_rewards(completions, target, fuzzy)

    model = AutoModelForCausalLM.from_pretrained(config["repo"], dtype=torch.bfloat16, **kwargs)
    torch.backends.cuda.enable_cudnn_sdp(False)  # same as inference (LocalLLM.load)
    training_args = GRPOConfig(
        output_dir=str(args.out), learning_rate=args.lr, num_train_epochs=args.epochs, beta=args.beta,
        num_generations=args.num_generations, temperature=args.temperature,
        max_completion_length=256, per_device_train_batch_size=args.num_generations,
        gradient_accumulation_steps=args.grad_accum, gradient_checkpointing=True, bf16=True,
        logging_steps=5, save_steps=200, seed=args.seed, report_to=[])
    trainer = GRPOTrainer(model=model, reward_funcs=[reward], args=training_args,
                          train_dataset=Dataset.from_list(rows), processing_class=tokenizer,
                          peft_config=LoraConfig(r=args.rank, lora_alpha=2 * args.rank, lora_dropout=0.05,
                                                 target_modules=LORA_TARGETS, task_type="CAUSAL_LM"))
    trainer.train()
    trainer.save_model(str(args.out / "adapter"))
    merged = trainer.model.merge_and_unload()
    merged.save_pretrained(args.out / "merged")
    tokenizer.save_pretrained(args.out / "merged")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
