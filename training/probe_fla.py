"""#108: may Qwen3.5 planner training use the fla kernels with Triton 3.7.1 instead of the slow torch fallback?

fla refuses Triton < 3.7.1 on Hopper (wrong gradients), so training has used the fallback (~30 s/step).
Run once WITH fla + Triton 3.7.1 on PYTHONPATH and once WITHOUT, on the same tiny Qwen3.5 (pinned config,
first layers only, fixed seed and input), then compare: every gradient must match within bf16 noise.

    python training/probe_fla.py run --out a.pt          # (twice, different PYTHONPATH)
    python training/probe_fla.py compare a.pt b.pt
"""
from __future__ import annotations

import argparse
import json
import sys
import time

REPO, REVISION = "Qwen/Qwen3.5-4B", "851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a"


def run(out: str, layers: int, tokens: int) -> None:
    import torch
    import triton
    from transformers import AutoConfig, AutoModelForCausalLM

    config = AutoConfig.from_pretrained(REPO, revision=REVISION, local_files_only=True)
    text = getattr(config, "text_config", config)
    text.num_hidden_layers = layers
    if getattr(text, "layer_types", None):
        text.layer_types = text.layer_types[:layers]
    torch.manual_seed(0)
    model = AutoModelForCausalLM.from_config(text, dtype=torch.bfloat16).cuda()
    ids = torch.randint(0, text.vocab_size, (1, tokens), generator=torch.Generator().manual_seed(1)).cuda()
    times = []
    for _ in range(3):  # first step compiles Triton kernels
        model.zero_grad(set_to_none=True)
        torch.cuda.synchronize()
        start = time.perf_counter()
        model(input_ids=ids, labels=ids).loss.backward()
        torch.cuda.synchronize()
        times.append(time.perf_counter() - start)
    grads = {k: p.grad.float().cpu() for k, p in model.named_parameters() if p.grad is not None}
    meta = {"fla": "fla" in sys.modules, "causal_conv1d": "causal_conv1d" in sys.modules, "triton": triton.__version__, "torch": str(torch.__version__),
            "layer_types": getattr(text, "layer_types", None), "step_seconds": times}
    torch.save({"grads": grads, "meta": meta}, out)
    print(json.dumps(meta))


def compare(a: str, b: str, tolerance: float) -> int:
    import torch

    x, y = torch.load(a, weights_only=False), torch.load(b, weights_only=False)  # our own files (meta has TorchVersion)
    if x["grads"].keys() != y["grads"].keys():
        raise SystemExit("different parameter sets")
    rel = {k: ((x["grads"][k] - y["grads"][k]).norm() / (y["grads"][k].norm() + 1e-12)).item() for k in x["grads"]}
    worst = sorted(rel.items(), key=lambda kv: -kv[1])[:5]
    kernels = lambda m: (m["fla"], m.get("causal_conv1d", False))  # #190: which optional kernels ran
    ok = all(v <= tolerance for v in rel.values()) and kernels(x["meta"]) != kernels(y["meta"])
    print(json.dumps({"a": x["meta"], "b": y["meta"], "worst_relative_diff": worst, "tolerance": tolerance,
                      "speedup": y["meta"]["step_seconds"][-1] / x["meta"]["step_seconds"][-1], "pass": ok}))
    return 0 if ok else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/probe_fla.py")
    parser.add_argument("mode", choices=("run", "compare"))
    parser.add_argument("files", nargs="*")
    parser.add_argument("--out")
    parser.add_argument("--layers", type=int, default=4)
    parser.add_argument("--tokens", type=int, default=1024)  # 4096 x 248k-vocab logits OOM on 1g.18gb (7297)
    parser.add_argument("--tolerance", type=float, default=0.05, help="relative L2 per gradient (bf16)")
    args = parser.parse_args(argv)
    if args.mode == "run":
        run(args.out, args.layers, args.tokens)
        return 0
    return compare(*args.files, args.tolerance)


if __name__ == "__main__":
    raise SystemExit(main())
