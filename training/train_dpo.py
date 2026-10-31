"""v2.1 #1: DPO/RPO on top of the best SFT planner, from `make_pairs.py` pairs. Training only.

Prompts are rendered exactly like SFT/inference (`render_prompt`, same chat template kwargs), the chosen
answer is the gold step and the rejected one the model's mistake or a code-made negative. `--rpo-alpha`
adds the NLL of the chosen answer (RPO), which kept When2Call's 4B model from drifting. A new LoRA is
trained on the merged SFT model given by `--config` and merged back. No ToolEnv is opened.
Needs torch, transformers, peft, trl, datasets on a GPU (normal 2g.35gb, <= 32GB).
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

END = "<|im_end|>"


def dpo_rows(pairs: list[dict], render, *, max_prompt_tokens: int, sources: set[str] | None = None,
             seed: int = 20261031) -> tuple[list[dict], dict]:
    """`render(messages, tools) -> (text, token count)`; drops over-long prompts and unwanted sources."""
    rows, counts = [], {"skipped_long": 0, "skipped_source": 0}
    for pair in pairs:
        if sources and pair["source"] not in sources:
            counts["skipped_source"] += 1
            continue
        try:
            text, count = render(pair["messages"], pair["tools"])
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
    args = parser.parse_args(argv)

    import torch
    from datasets import Dataset
    from peft import LoraConfig
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from trl import DPOConfig, DPOTrainer

    from train_planner import LORA_TARGETS

    config = json.loads(args.config.read_text(encoding="utf-8"))
    kwargs = dict(revision=config["revision"], local_files_only=True)
    tokenizer = AutoTokenizer.from_pretrained(config["repo"], **kwargs)
    pairs = [json.loads(line) for path in args.pairs for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    render = lambda messages, tools: render_prompt(messages, tools, tokenizer, template_kwargs=config.get("chat_template_kwargs"))
    rows, counts = dpo_rows(pairs, render, max_prompt_tokens=args.max_prompt_tokens,
                            sources={s for s in args.sources.split(",") if s} or None, seed=args.seed)
    print(json.dumps(counts))
    model = AutoModelForCausalLM.from_pretrained(config["repo"], dtype=torch.bfloat16, **kwargs)
    torch.backends.cuda.enable_cudnn_sdp(False)  # same as inference (LocalLLM.load)
    training_args = DPOConfig(
        output_dir=str(args.out), learning_rate=args.lr, num_train_epochs=args.epochs, beta=args.beta,
        rpo_alpha=args.rpo_alpha or None, per_device_train_batch_size=1, gradient_accumulation_steps=args.grad_accum,
        gradient_checkpointing=True, bf16=True, logging_steps=10, save_strategy="no", seed=args.seed, report_to=[],
        max_length=args.max_prompt_tokens + 512)
    trainer = DPOTrainer(model=model, args=training_args, train_dataset=Dataset.from_list(rows),
                         processing_class=tokenizer,
                         peft_config=LoraConfig(r=args.rank, lora_alpha=2 * args.rank, lora_dropout=0.05,
                                                target_modules=LORA_TARGETS, task_type="CAUSAL_LM"))
    trainer.train()
    trainer.save_model(str(args.out / "adapter"))
    merged = trainer.model.merge_and_unload()
    merged.save_pretrained(args.out / "merged")
    tokenizer.save_pretrained(args.out / "merged")
    (args.out / "dpo.json").write_text(json.dumps({**counts, **{k: str(v) for k, v in vars(args).items()}}, indent=1),
                                       encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
