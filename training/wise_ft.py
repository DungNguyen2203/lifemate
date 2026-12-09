"""P3 (#87): WiSE-FT and adapter averaging for the planner LoRA (Baseline v2 §6.4). Training side only.

    merged = base + alpha * mean_k(delta_k),  delta_k = (lora_alpha / r) * B_k @ A_k  per target module

alpha < 1 pulls the fine-tune back toward the base model (WiSE-FT); several adapters (e.g. the epoch
checkpoints of one run, `train_planner.py --save-every-epoch`) are averaged in weight space. The result is
a plain merged model, loaded like any `runs/planner_<job>/merged`:

    python training/wise_ft.py --config configs/llm-model.example.json --adapters A [B ...] --alpha 0.8 --out DIR
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

PREFIX = "base_model.model."


def _factors(adapter_dir: Path) -> tuple[float, dict]:
    """(scaling, {base weight key: (B, A)}) of one plain PEFT LoRA adapter; tensors stay small (rank r)."""
    from safetensors.torch import load_file

    config = json.loads((Path(adapter_dir) / "adapter_config.json").read_text(encoding="utf-8"))
    if config.get("use_rslora") or config.get("rank_pattern") or config.get("alpha_pattern")             or config.get("use_dora") or config.get("lora_bias"):
        raise ValueError(f"{adapter_dir}: only plain LoRA (one r, one alpha) is supported")
    tensors = load_file(str(Path(adapter_dir) / "adapter_model.safetensors"))
    factors = {}
    for key, a in tensors.items():
        if key.endswith(".lora_A.weight"):
            module = key[:-len(".lora_A.weight")]
            name = module[len(PREFIX):] if module.startswith(PREFIX) else module
            factors[name + ".weight"] = (tensors[module + ".lora_B.weight"], a)
    if not factors:
        raise ValueError(f"{adapter_dir}: no LoRA weights")
    return config["lora_alpha"] / config["r"], factors


def lora_deltas(adapter_dir: Path) -> dict:
    """{base weight key: delta_W (float32)} of one PEFT LoRA adapter (all in memory; tests and small models)."""
    scaling, factors = _factors(adapter_dir)
    return {k: scaling * (b.float() @ a.float()) for k, (b, a) in factors.items()}


def ties_delta(deltas: list, density: float):
    """TIES-Merging (arXiv 2306.01708): keep each delta's top `density` fraction by |value|, elect the
    sign of the summed kept deltas, average only the kept entries that agree with it (#385 P2)."""
    import torch
    stacked = torch.stack(deltas)
    n = stacked[0].numel()
    k = max(1, int(n * density))
    for i in range(len(deltas)):
        cut = stacked[i].abs().flatten().kthvalue(n - k + 1).values
        stacked[i][stacked[i].abs() < cut] = 0
    sign = torch.sign(stacked.sum(0))
    agree = (torch.sign(stacked) == sign) & (stacked != 0)
    return (stacked * agree).sum(0) / agree.sum(0).clamp(min=1)


def stream_merge(weights: dict, adapter_dirs: list[Path], alpha: float, ties: float | None = None) -> int:
    """weights[k] += alpha * mean_i(delta_i[k]) (or the TIES merge of them with density `ties`), one
    module at a time: peak extra memory is one module's deltas instead of every delta of every adapter
    (a 4B model's deltas are ~16 GB in fp32)."""
    loaded = [_factors(d) for d in adapter_dirs]
    keys = set(loaded[0][1])
    if any(set(f) != keys for _, f in loaded):
        raise ValueError("adapters target different modules")
    for key in sorted(keys):
        if ties is None:
            delta = sum(s * (f[key][0].float() @ f[key][1].float()) for s, f in loaded) / len(loaded)
        else:
            delta = ties_delta([s * (f[key][0].float() @ f[key][1].float()) for s, f in loaded], ties)
        merge_into(weights, {key: alpha * delta})
    return len(keys)


def combine(deltas: list[dict], alpha: float) -> dict:
    keys = set(deltas[0])
    if any(set(d) != keys for d in deltas):
        raise ValueError("adapters target different modules")
    return {k: alpha * sum(d[k] for d in deltas) / len(deltas) for k in keys}


def merge_into(weights: dict, delta: dict) -> None:
    """Add in float32 and store back in each weight's dtype (bf16 for the planner)."""
    for key, value in delta.items():
        weight = weights[key]
        weight.copy_((weight.float() + value).to(weight.dtype))


def parse_alphas(text: str) -> list[float]:
    alphas = [float(a) for a in str(text).split(",") if a.strip()]
    if not alphas or any(not 0 < a <= 2 for a in alphas):
        raise ValueError("alpha must be in (0, 2]")
    return alphas


def alpha_outputs(alphas: list[float], out: Path) -> list[tuple[float, Path]]:
    """A single alpha keeps the old layout (<out> itself); several go to <out>/alpha_<a>."""
    return [(alphas[0], out)] if len(alphas) == 1 else [(a, out / f"alpha_{a:g}") for a in alphas]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/wise_ft.py")
    parser.add_argument("--config", type=Path, required=True, help="base LLM config (repo + revision)")
    parser.add_argument("--adapters", type=Path, nargs="+", required=True)
    parser.add_argument("--alpha", type=parse_alphas, required=True,
                        help="one value, or a comma list (0.6,0.8,1.0): one merged model per alpha in <out>/alpha_<a>")
    parser.add_argument("--ties", type=float, help="TIES merge with this density (0, 1] instead of the plain mean")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--check-against", type=Path, help="a PEFT-merged model; prints the max abs weight difference")
    args = parser.parse_args(argv)
    if args.ties is not None and not 0 < args.ties <= 1:
        parser.error("--ties density must be in (0, 1]")

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    config = json.loads(args.config.read_text(encoding="utf-8"))
    kwargs = dict(revision=config["revision"], local_files_only=True)

    for alpha, out in alpha_outputs(args.alpha, args.out):
        model = AutoModelForCausalLM.from_pretrained(config["repo"], dtype=torch.bfloat16, **kwargs)  # fresh base
        with torch.no_grad():
            modules = stream_merge(dict(model.named_parameters()), args.adapters, alpha, args.ties)
        model.config.use_cache = True
        out.mkdir(parents=True, exist_ok=False)
        model.save_pretrained(out)
        AutoTokenizer.from_pretrained(config["repo"], **kwargs).save_pretrained(out)
        (out / "wise_ft.json").write_text(json.dumps({
            "base": f"{config['repo']}@{config['revision']}", "alpha": alpha, "ties": args.ties,
            "adapters": [str(a) for a in args.adapters], "modules": modules,
            "params": sum(p.numel() for p in model.parameters())}, indent=1), encoding="utf-8")
        print(json.dumps({"out": str(out), "alpha": alpha, "adapters": len(args.adapters)}))
    if args.check_against and len(args.alpha) == 1:  # alpha 1 with one adapter must reproduce merge_and_unload up to bf16 rounding
        ref = AutoModelForCausalLM.from_pretrained(args.check_against, dtype=torch.bfloat16, local_files_only=True)
        ref_params = dict(ref.named_parameters())
        diff = max((p.float() - ref_params[k].float()).abs().max().item() for k, p in model.named_parameters())
        print(json.dumps({"check_against": str(args.check_against), "max_abs_diff": diff}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
