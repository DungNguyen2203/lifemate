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


def asr_pairs(records, train_ids: set, dev_ids: set, repeat_city: dict | None = None) -> list[tuple[str, str]]:
    """`repeat_city` (#359): {user_profile city: n} repeats those speakers' clips n times per epoch."""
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
                city = item.get("context", {}).get("user_profile", {}).get("city")
                pairs += [(path, text.strip())] * (repeat_city or {}).get(city, 1)
    return pairs


def load_extra_pairs(path: Path) -> list[tuple[str, str]]:
    """A2: external corpus pairs (training/external_asr_data.py); audio paths are relative to the jsonl."""
    with path.open(encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream if line.strip()]
    return [(str(path.parent.resolve() / row["audio"]), row["text"].strip()) for row in rows]  # absolute: never under train/


def epoch_pairs(own: list, extra: list, max_share: float, rng: random.Random) -> list:
    """All competition pairs plus a fresh random draw of extra pairs, at most `max_share` of the epoch."""
    cap = int(max_share * len(own) / (1 - max_share) + 1e-9)
    return own + rng.sample(extra, min(cap, len(extra)))


def prefetched(items, make, ahead: int):
    """`make(item)` for each item in order, computed up to `ahead` items early on threads. Audio reading,
    speed perturbation, log-mel features and tokenizing (numpy/Rust, mostly GIL-free) then overlap the
    GPU step instead of leaving the GPU idle."""
    from collections import deque
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=ahead) as pool:
        pending = deque()
        for item in items:
            pending.append(pool.submit(make, item))
            if len(pending) > ahead:
                yield pending.popleft().result()
        while pending:
            yield pending.popleft().result()


def speed_perturb(samples, factor: float):
    """Resample a float waveform to `factor` x speed (pitch shifts too, as in Kaldi speed perturbation)."""
    import numpy as np

    length = max(1, int(round(len(samples) / factor)))
    return np.interp(np.linspace(0, len(samples) - 1, length), np.arange(len(samples)), samples).astype(np.float32)


def make_optimizer(params, name: str, lr: float):
    """AdamW, or bitsandbytes' 8-bit AdamW (imported only when asked; not a core dependency)."""
    if name == "adamw8bit":
        import bitsandbytes as bnb
        return bnb.optim.AdamW8bit(params, lr=lr, weight_decay=0.0)
    import torch
    return torch.optim.AdamW(params, lr=lr, weight_decay=0.0)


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
    parser.add_argument("--repeat-city", default="", help="#359: e.g. 'Đà Nẵng=2,Huế=2' repeats those speakers' clips")
    parser.add_argument("--spec-augment", action="store_true",
                        help="P32: Whisper SpecAugment during training (time/feature masks 0.05)")
    parser.add_argument("--speed-perturb", default="",
                        help="P32: comma list of speed factors, e.g. 0.9,1.1; each clip uses one at random half the time")
    parser.add_argument("--extra-pairs", type=Path, nargs="+", action="extend",
                        help="A2: external corpus pairs.jsonl (A1); T5-c: also TTS pairs (repeatable, pooled)")
    parser.add_argument("--extra-max-share", type=float, default=0.4, help="A2: cap of extra pairs per epoch")
    parser.add_argument("--save-every-epoch", action="store_true", help="A2: fp16 checkpoint_epoch<N> after each epoch")
    parser.add_argument("--save-from-epoch", type=int, default=3,
                        help="with --save-every-epoch: skip earlier epochs (never selected; large = 3 GB each, Datastore quota)")
    parser.add_argument("--prefetch", type=int, default=3, help="batches prepared ahead on CPU threads")
    parser.add_argument("--optim", choices=("adamw", "adamw8bit"), default="adamw",
                        help="2910 §6.7: adamw8bit (bitsandbytes) cuts optimizer memory ~4x for PhoWhisper-large on 32GB")
    parser.add_argument("--bf16-weights", action="store_true",
                        help="2910 §6.7: keep weights in bf16 instead of fp32 (halves weight + gradient memory)")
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
    repeat = {k: int(v) for k, v in (x.split("=") for x in args.repeat_city.split(",") if x)}
    pairs = asr_pairs(records, set(split["train"]), set(split["dev"]), repeat)[:args.limit]
    extra = [pair for path in args.extra_pairs or [] for pair in load_extra_pairs(path)]
    config = json.loads(args.config.read_text(encoding="utf-8"))

    args.out.mkdir(parents=True, exist_ok=False)
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    processor = WhisperProcessor.from_pretrained(config["repo"], revision=config["revision"], local_files_only=True)
    processor.tokenizer.set_prefix_tokens(language=config["language"], task=config["task"])
    model = WhisperForConditionalGeneration.from_pretrained(
        config["repo"], revision=config["revision"], local_files_only=True,
        dtype=torch.bfloat16 if args.bf16_weights else torch.float32).cuda()
    model.config.use_cache = False
    if args.spec_augment:  # applied by Whisper only in train mode
        model.config.update({"apply_spec_augment": True, "mask_time_prob": 0.05, "mask_time_length": 10,
                             "mask_feature_prob": 0.05, "mask_feature_length": 10})
    model.gradient_checkpointing_enable()
    if not args.train_encoder:
        model.model.encoder.requires_grad_(False)
    start_id = model.config.decoder_start_token_id

    def batch(job):  # CPU only, runs on a prefetch thread; its own RNG keeps runs deterministic
        epoch, index, chunk = job
        local = random.Random(f"{args.seed}-{epoch}-{index}")
        audio = [np.frombuffer(read_wav(folder / p), dtype="<i2").astype(np.float32) / 32768.0 for p, _ in chunk]
        if factors:
            audio = [speed_perturb(a, local.choice(factors)) if local.random() < 0.5 else a for a in audio]
        features = processor.feature_extractor(audio, sampling_rate=SAMPLE_RATE, return_tensors="pt").input_features
        ids = [processor.tokenizer(t).input_ids for _, t in chunk]
        ids = [x[1:] if x[0] == start_id else x for x in ids]  # the model prepends decoder_start itself
        width = max(map(len, ids))
        labels = torch.tensor([x + [-100] * (width - len(x)) for x in ids])
        return features.pin_memory(), labels.pin_memory()

    params = [p for p in model.parameters() if p.requires_grad]
    optimizer = make_optimizer(params, args.optim, args.lr)
    rng = random.Random(args.seed)
    epoch_size = len(epoch_pairs(pairs, extra, args.extra_max_share, random.Random(0)))
    per_epoch = -(-epoch_size // (args.batch_size * args.grad_accum))
    scheduler = get_linear_schedule_with_warmup(optimizer, args.warmup_steps, per_epoch * args.epochs)
    log = (args.out / "train_log.jsonl").open("x", encoding="utf-8")

    def save(path: Path):  # fp16 copy; training weights stay fp32 and inference flags never leak into training
        model.config.use_cache, model.config.apply_spec_augment = True, False
        model.save_pretrained(path, state_dict={k: v.half() for k, v in model.state_dict().items()})
        processor.save_pretrained(path)
        model.config.use_cache, model.config.apply_spec_augment = False, args.spec_augment

    meta = {"pairs": len(pairs), "extra_pairs": len(extra), "epoch_pairs": epoch_size,
            "trainable_params": sum(p.numel() for p in params),
            "base": f"{config['repo']}@{config['revision']}", **{k: str(v) for k, v in vars(args).items()}}
    log.write(json.dumps(meta) + "\n")
    model.train()
    step, started = 0, time.time()
    for epoch in range(args.epochs):
        order = epoch_pairs(pairs, extra, args.extra_max_share, rng)
        rng.shuffle(order)
        chunks = [order[i:i + args.batch_size] for i in range(0, len(order), args.batch_size)]
        jobs = [(epoch, index, chunk) for index, chunk in enumerate(chunks)]
        for index, (features, labels) in enumerate(prefetched(jobs, batch, args.prefetch)):
            features, labels = features.cuda(non_blocking=True), labels.cuda(non_blocking=True)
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
        if args.save_every_epoch and args.save_from_epoch <= epoch + 1 < args.epochs:
            save(args.out / f"checkpoint_epoch{epoch + 1}")
    save(args.out / "checkpoint")  # the final epoch
    log.write(json.dumps({"done": True, "steps": step, "seconds": round(time.time() - started, 1)}) + "\n")
    log.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
