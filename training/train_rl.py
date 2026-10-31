"""Multi-step GRPO for the planner with the official train SDK in the loop (decision #25).

For each train record: `--group` sampled rollouts on the real inference path (`rl_rollout.rollout`,
a fresh ToolEnv each), reward = proxy score of the published rule + `--progress-weight` x prefix
progress (a dense signal when every rollout of a hard record scores 0 on the hash), advantage =
group-normalised reward. One on-policy update per group, so the policy-gradient term needs no
ratio/clipping: -advantage x log-prob of every token the model generated (prompts are not trained),
plus `--beta` x the k3 KL estimate to the SFT model (same weights, LoRA disabled). Adapters are
checkpointed every `--save-every` updates.
Starts from a merged SFT planner (e.g. runs/planner_6769/merged) and trains a fresh LoRA on it.
Inference is unchanged and stays greedy; sampling exists only here.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from lifemate.data import Dataset  # noqa: E402
from lifemate.evaluation import gold_reference  # noqa: E402
from lifemate.runtime import ToolEnvFactory  # noqa: E402
from rl_rollout import SamplingLLM, TextTranscriber, group_advantages, rollout  # noqa: E402
from train_asr import _clips  # noqa: E402
from train_planner import LORA_TARGETS, load_transcripts  # noqa: E402


RETIRED = ("train_rl.py is retired (2910 §2.5/§8.9, #25): it opens a fresh ToolEnv for every rollout, i.e. "
           "several environments for one train sample, which the 'one ToolEnv per sample' rule forbids; it also "
           "did not improve (dev291 63.84 vs 63.52). Kept only so the history and rollout tests stay readable.")


def main(argv=None) -> int:
    raise SystemExit(RETIRED)
    parser = argparse.ArgumentParser(prog="python training/train_rl.py")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--split-file", type=Path, required=True, help="only its train IDs are used")
    parser.add_argument("--config", type=Path, required=True, help="LLM config whose repo is the merged SFT model")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--transcripts", type=Path, nargs="+", help="cross-fitted ASR text (gold text otherwise)")
    parser.add_argument("--prompt-version", choices=("v1", "v2"), default="v1")
    parser.add_argument("--group", type=int, default=4, help="rollouts per record")
    parser.add_argument("--temperature", type=float, default=1.0)
    parser.add_argument("--lr", type=float, default=2e-6)
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--groups-per-step", type=int, default=4, help="records per optimizer step")
    parser.add_argument("--limit", type=int, default=300, help="train records to use")
    parser.add_argument("--min-calls", type=int, default=1, help="skip records with fewer gold calls")
    parser.add_argument("--beta", type=float, default=0.02, help="KL weight to the SFT model; 0 disables")
    parser.add_argument("--progress-weight", type=float, default=0.2, help="reward share of prefix progress")
    parser.add_argument("--save-every", type=int, default=25, help="adapter checkpoint every N updates")
    parser.add_argument("--seed", type=int, default=20261029)
    args = parser.parse_args(argv)

    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer

    split = json.loads(args.split_file.read_text(encoding="utf-8"))
    dataset = Dataset(args.data_root, "train")
    catalog = dataset.load_catalog()
    samples = {s.id: s for s in dataset.load_samples()}
    with (dataset.folder / "train.jsonl").open(encoding="utf-8") as stream:
        records = {r["id"]: r for r in map(json.loads, stream)}
    ids = sorted(i for i in split["train"] if len(records[i]["label"]["tool_calls"]) >= args.min_calls)
    random.Random(args.seed).shuffle(ids)
    ids = ids[:args.limit]
    reference = {k: v for k, v in gold_reference(args.data_root, ids).items() if v["hash"]}
    ids = [i for i in ids if i in reference]
    fallback = {path: text for r in records.values() for path, text in _clips(r)}
    transcriber = TextTranscriber(load_transcripts(args.transcripts) if args.transcripts else {},
                                  dataset.folder, fallback=fallback)

    config = json.loads(args.config.read_text(encoding="utf-8"))
    kwargs = dict(revision=config["revision"], local_files_only=True)
    tokenizer = AutoTokenizer.from_pretrained(config["repo"], **kwargs)
    torch.backends.cuda.enable_cudnn_sdp(False)  # same as inference (LocalLLM.load)
    model = AutoModelForCausalLM.from_pretrained(config["repo"], dtype=torch.bfloat16, **kwargs).cuda()
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    model = get_peft_model(model, LoraConfig(r=args.rank, lora_alpha=2 * args.rank, lora_dropout=0.0,
                                             target_modules=LORA_TARGETS, task_type="CAUSAL_LM"))
    params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(params, lr=args.lr, weight_decay=0.0)
    sampler = SamplingLLM(model, tokenizer, temperature=args.temperature,
                          max_new_tokens=config["max_new_tokens"], max_context_tokens=config["max_context_tokens"],
                          template_kwargs=config.get("chat_template_kwargs"))

    def fresh_env(sample_id):  # decision #25: a new env per rollout, training only
        return ToolEnvFactory(dataset)(sample_id)

    args.out.mkdir(parents=True, exist_ok=False)
    log = (args.out / "train_log.jsonl").open("x", encoding="utf-8")
    log.write(json.dumps({"records": len(ids), "base": f"{config['repo']}@{config['revision']}",
                          **{k: str(v) for k, v in vars(args).items()}}) + "\n")
    started, updates, pending = time.time(), 0, 0
    for index, sample_id in enumerate(ids):
        scores, progress, trajectories = [], [], []
        model.eval()
        for _ in range(args.group):
            sampler.turns = []
            score, done = rollout(samples[sample_id], catalog, sampler, transcriber, fresh_env,
                                  reference[sample_id]["calls"], reference[sample_id]["hash"],
                                  prompt_version=args.prompt_version)
            scores.append(score)
            progress.append(done)
            trajectories.append(sampler.turns)
        rewards = [s + args.progress_weight * d for s, d in zip(scores, progress)]
        advantages = group_advantages(rewards)
        kl_total = 0.0
        model.train()
        tokens = sum(len(c) for turns, a in zip(trajectories, advantages) if a for _, c in turns) or 1
        for turns, advantage in zip(trajectories, advantages):
            if not advantage:
                continue
            for prompt, completion in turns:
                if not completion:
                    continue
                ids_t = torch.tensor([prompt + completion], device="cuda")
                target = torch.tensor(completion, device="cuda").unsqueeze(1)
                logits = model(input_ids=ids_t, logits_to_keep=len(completion) + 1).logits[0, :-1].float()
                logp = torch.log_softmax(logits, -1).gather(1, target).squeeze(1)
                loss = -advantage * logp.sum()
                if args.beta:
                    with torch.no_grad(), model.disable_adapter():
                        ref = model(input_ids=ids_t, logits_to_keep=len(completion) + 1).logits[0, :-1].float()
                        ref = torch.log_softmax(ref, -1).gather(1, target).squeeze(1)
                    diff = ref - logp
                    kl = torch.exp(diff) - diff - 1  # k3 estimator, >= 0, per generated token
                    loss = loss + args.beta * kl.sum()
                    kl_total += kl.sum().item()
                (loss / tokens / args.groups_per_step).backward()
        pending += any(advantages)
        if pending == args.groups_per_step or (index + 1 == len(ids) and pending):
            torch.nn.utils.clip_grad_norm_(params, 1.0)
            optimizer.step()
            optimizer.zero_grad(set_to_none=True)
            updates, pending = updates + 1, 0
            if updates % args.save_every == 0:
                model.save_pretrained(args.out / f"adapter_u{updates}")
        log.write(json.dumps({"i": index, "id": sample_id, "scores": [round(r, 3) for r in scores],
                              "progress": [round(d, 3) for d in progress], "kl_per_token": round(kl_total / tokens, 5),
                              "updates": updates, "seconds": round(time.time() - started, 1),
                              "max_vram_gb": round(torch.cuda.max_memory_allocated() / 2**30, 2)}) + "\n")
        log.flush()
    model.save_pretrained(args.out / "adapter")
    merged = model.merge_and_unload()
    merged.config.use_cache = True
    merged.save_pretrained(args.out / "merged")
    tokenizer.save_pretrained(args.out / "merged")
    log.write(json.dumps({"done": True, "updates": updates, "seconds": round(time.time() - started, 1),
                          "merged_params": sum(p.numel() for p in merged.parameters())}) + "\n")
    log.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
