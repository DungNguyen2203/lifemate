"""#120: average the weights of several ASR checkpoints of one run (e.g. epochs 5 and 6 of job 7244).

Checkpoint averaging usually lowers WER a little for free: no training, same architecture and size, so
the parameter count and inference time do not change. Floating tensors are averaged in fp32 and stored
in their own dtype; config, tokenizer and processor files come from the last checkpoint.

    python training/average_asr.py --checkpoints runs/asr_ft_7244/checkpoint_epoch5 runs/asr_ft_7244/checkpoint \
        --out runs/asr_ft_7244/checkpoint_avg56
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def average_checkpoints(folders: list[Path], out: Path) -> Path:
    from safetensors.torch import load_file, save_file

    shards = [load_file(str(Path(f) / "model.safetensors")) for f in folders]
    if any(s.keys() != shards[0].keys() for s in shards):
        raise ValueError("checkpoints have different tensors")
    averaged = {}
    for key, first in shards[0].items():
        if first.is_floating_point():
            averaged[key] = (sum(s[key].float() for s in shards) / len(shards)).to(first.dtype)
        else:
            averaged[key] = shards[-1][key]
    Path(out).mkdir(parents=True, exist_ok=False)
    for item in Path(folders[-1]).iterdir():
        if item.is_file() and item.name != "model.safetensors":
            shutil.copy2(item, Path(out) / item.name)
    save_file(averaged, str(Path(out) / "model.safetensors"), metadata={"format": "pt"})
    return Path(out)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/average_asr.py")
    parser.add_argument("--checkpoints", type=Path, nargs="+", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    print(average_checkpoints(args.checkpoints, args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
