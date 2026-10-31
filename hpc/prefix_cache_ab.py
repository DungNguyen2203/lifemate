"""P20.a before/after: planner generations with the prefix KV cache off vs on, same prompts, same GPU.

Prompts are inference-identical (system + catalog tools + history + observations) for each step of
P02 dev records, in turn order, so later turns extend earlier ones as in a real sample. Gold calls
only shape the observations; nothing is scored. Outputs of the two modes must match exactly.
"""
import argparse
import json
import random
import statistics
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "src"), str(root / "training"), str(root)]

from lifemate.llm_backend import LocalLLM  # noqa: E402
from training.train_planner import build_examples, score_next_call  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--data-root", type=Path, required=True)
parser.add_argument("--split-file", type=Path, required=True)
parser.add_argument("--config", type=Path, default=root / "configs" / "llm-model.example.json")
parser.add_argument("--samples", type=int, default=30)
parser.add_argument("--seed", type=int, default=20261027)
parser.add_argument("--modes", default="off,cache", help="#183: off, cache (KV crop) or snapshot (hybrid models)")
parser.add_argument("--prompt-version", default="v1")
parser.add_argument("--target-format", default="json")
args = parser.parse_args()

folder = args.data_root / "train"
records = [json.loads(line) for line in (folder / "train.jsonl").open(encoding="utf-8") if line.strip()]
catalog = json.loads((folder / "train_tools_catalog.json").read_text(encoding="utf-8"))
dev = json.loads(args.split_file.read_text(encoding="utf-8"))["dev"]
chosen = set(random.Random(args.seed).sample(sorted(dev), args.samples))
examples = build_examples(records, catalog, chosen, prompt_version=args.prompt_version,
                          target_format=args.target_format)

llm = LocalLLM.from_config(args.config)
llm.load()
llm.generate(examples[0]["messages"], examples[0]["tools"])  # warm-up, not timed
result = {"gpu": __import__("torch").cuda.get_device_name(0), "samples": len(chosen),
          "generations": len(examples), "modes": {}}
outputs = {}
modes = args.modes.split(",")
for mode in modes:
    llm.prefix_cache, llm.prefix_snapshot = mode == "cache", mode == "snapshot"
    llm.reset_cache()
    per_sample, per_call, texts, out_tokens = {}, [], [], []
    for index, example in enumerate(examples):
        if index and example["id"] != examples[index - 1]["id"]:
            llm.reset_cache()  # as the agent does per sample (R1)
        start = time.perf_counter()
        texts.append(llm.generate(example["messages"], example["tools"]))
        seconds = time.perf_counter() - start
        out_tokens.append(len(llm.tokenizer(texts[-1], add_special_tokens=False).input_ids))
        per_call.append(seconds)
        per_sample[example["id"]] = per_sample.get(example["id"], 0.0) + seconds
    outputs[mode] = texts
    totals = sorted(per_sample.values())
    result["modes"][mode] = {
        "call_s_p50": round(statistics.median(per_call), 3), "call_s_max": round(max(per_call), 3),
        "sample_llm_s_p50": round(statistics.median(totals), 3),
        "sample_llm_s_p95": round(totals[min(len(totals) - 1, int(0.95 * len(totals)))], 3),
        "sample_llm_s_max": round(totals[-1], 3), "total_s": round(sum(per_call), 2),
        "out_tokens_p50": statistics.median(out_tokens), "out_tokens_max": max(out_tokens),
        "stop_turn_s_p50": round(statistics.median([t for t, x in zip(per_call, texts) if "<tool_call>" not in x] or [0]), 3)}
    print(json.dumps(result["modes"]), flush=True)
same = [a == b for a, b in zip(outputs[modes[0]], outputs[modes[-1]])]
result["identical_outputs"] = f"{sum(same)}/{len(same)}"
result["first_mismatch"] = next((i for i, ok in enumerate(same) if not ok), None)
for mode in modes:  # dev gold only scores the two modes against each other
    scores = [score_next_call(t, e["target"]) for t, e in zip(outputs[mode], examples)]
    result["modes"][mode]["next_call_exact"] = sum(x["exact"] for x in scores)
print(json.dumps(result, indent=1))
