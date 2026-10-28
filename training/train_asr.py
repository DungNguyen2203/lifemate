"""P21: fine-tune PhoWhisper on P02 train-side clips (final + history user turns). Not used at inference.

Every clip referenced by a dev record is excluded, including its history turns, so the P07-style dev
WER stays a holdout. Runs only inside an authorized Slurm allocation (AUTHORIZATION §10).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


def _clips(item: dict):
    yield item["audio"], item["audio_text"]
    for turn in item["history"]:
        if turn["role"] == "user":
            yield turn["audio"], turn["audio_text"]


def asr_pairs(records, train_ids: set, dev_ids: set) -> list[tuple[str, str]]:
    if train_ids & dev_ids:
        raise ValueError("train and dev IDs overlap")
    banned = {path for item in records if item["id"] in dev_ids for path, _ in _clips(item)}
    pairs, seen = [], set()
    for item in records:
        if item["id"] not in train_ids:
            continue
        for path, text in _clips(item):
            if not text or not text.strip():
                raise ValueError(f"{item['id']}: empty transcript for {path}")
            if path not in banned and path not in seen:
                seen.add(path)
                pairs.append((path, text.strip()))
    return pairs


def speed_perturb(samples, factor: float):
    """Resample a float waveform to `factor` x speed (pitch shifts too, as in Kaldi speed perturbation)."""
    import numpy as np

    length = max(1, int(round(len(samples) / factor)))
    return np.interp(np.linspace(0, len(samples) - 1, length), np.arange(len(samples)), samples).astype(np.float32)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/train_asr.py")
    parser.add_argument("--data-root", type=Path, required=True, help="folder holding train/train.jsonl + train/audio")
    parser.add_argument("--split-file", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=Path("configs/asr-model.example.json"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--lr", type=float, default=1e-5)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--grad-accum", type=int, default=2)
    parser.add_argument("--warmup-steps", type=int, default=50)
    parser.add_argument("--seed", type=int, default=20261027)
    parser.add_argument("--train-encoder", action="store_true", help="default: encoder frozen")
    parser.add_argument("--limit", type=int, help="smoke runs only: first N pairs")
    parser.add_argument("--spec-augment", action="store_true",
                        help="P32: Whisper SpecAugment during training (time/feature masks 0.05)")
    parser.add_argument("--speed-perturb", default="",
                        help="P32: comma list of speed factors, e.g. 0.9,1.1; each clip uses one at random half the time")
    args = parser.parse_args(argv)
    factors = [float(f) for f in args.speed_perturb.split(",") if f]

    import numpy as np
    import torch
    from transformers import WhisperForConditionalGeneration, WhisperProcessor, get_linear_schedule_with_warmup

    from lifemate.asr import SAMPLE_RATE, read_wav

    split = json.loads(args.split_file.read_text(encoding="utf-8"))
    folder = args.data_root / "train"
    with (folder / "train.jsonl").open(encoding="utf-8") as stream:
        records = [json.loads(line) for line in stream if line.strip()]
    pairs = asr_pairs(records, set(split["train"]), set(split["dev"]))[:args.limit]
    config = json.loads(args.config.read_text(encoding="utf-8"))

    args.out.mkdir(parents=True, exist_ok=False)
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    processor = WhisperProcessor.from_pretrained(config["repo"], revision=config["revision"], local_files_only=True)
    processor.tokenizer.set_prefix_tokens(language=config["language"], task=config["task"])
    model = WhisperForConditionalGeneration.from_pretrained(
        config["repo"], revision=config["revision"], local_files_only=True, dtype=torch.float32).cuda()
    model.config.use_cache = False
    if args.spec_augment:  # applied by Whisper only in train mode
        model.config.update({"apply_spec_augment": True, "mask_time_prob": 0.05, "mask_time_length": 10,
                             "mask_feature_prob": 0.05, "mask_feature_length": 10})
    model.gradient_checkpointing_enable()
    if not args.train_encoder:
        model.model.encoder.requires_grad_(False)
    start_id = model.config.decoder_start_token_id

    def batch(chunk):
        audio = [np.frombuffer(read_wav(folder / p), dtype="<i2").astype(np.float32) / 32768.0 for p, _ in chunk]
        if factors:
            audio = [speed_perturb(a, rng.choice(factors)) if rng.random() < 0.5 else a for a in audio]
        features = processor.feature_extractor(audio, sampling_rate=SAMPLE_RATE, return_tensors="pt").input_features
        ids = [processor.tokenizer(t).input_ids for _, t in chunk]
        ids = [x[1:] if x[0] == start_id else x for x in ids]  # the model prepends decoder_start itself
        width = max(map(len, ids))
        labels = torch.tensor([x + [-100] * (width - len(x)) for x in ids])
        return features.cuda(), labels.cuda()

    params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(params, lr=args.lr, weight_decay=0.0)
    per_epoch = -(-len(pairs) // (args.batch_size * args.grad_accum))
    scheduler = get_linear_schedule_with_warmup(optimizer, args.warmup_steps, per_epoch * args.epochs)
    rng = random.Random(args.seed)
    log = (args.out / "train_log.jsonl").open("x", encoding="utf-8")
    meta = {"pairs": len(pairs), "trainable_params": sum(p.numel() for p in params),
            "base": f"{config['repo']}@{config['revision']}", **{k: str(v) for k, v in vars(args).items()}}
    log.write(json.dumps(meta) + "\n")
    model.train()
    step, started = 0, time.time()
    for epoch in range(args.epochs):
        order = pairs[:]
        rng.shuffle(order)
        chunks = [order[i:i + args.batch_size] for i in range(0, len(order), args.batch_size)]
        for index, chunk in enumerate(chunks):
            features, labels = batch(chunk)
            with torch.autocast("cuda", dtype=torch.bfloat16):
                loss = model(input_features=features, labels=labels).loss / args.grad_accum
            loss.backward()
            if (index + 1) % args.grad_accum == 0 or index + 1 == len(chunks):
                torch.nn.utils.clip_grad_norm_(params, 1.0)
                optimizer.step()
                scheduler.step()
                optimizer.zero_grad(set_to_none=True)
                step += 1
                if step % 10 == 0:
                    log.write(json.dumps({"epoch": epoch, "step": step, "loss": round(loss.item() * args.grad_accum, 4),
                                          "seconds": round(time.time() - started, 1),
                                          "max_vram_gb": round(torch.cuda.max_memory_allocated() / 2**30, 2)}) + "\n")
                    log.flush()
    model.config.use_cache = True
    model.config.apply_spec_augment = False  # inference config stays as the base model's
    model.half().save_pretrained(args.out / "checkpoint")  # retention 1: final weights only
    processor.save_pretrained(args.out / "checkpoint")
    log.write(json.dumps({"done": True, "steps": step, "seconds": round(time.time() - started, 1)}) + "\n")
    log.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
