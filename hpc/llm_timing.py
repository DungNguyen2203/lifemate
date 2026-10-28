"""Component latency of the pinned planner LLM in bf16 on the allocated GPU (AUTHORIZATION §10).

Not end-to-end: no SDK/ToolEnv/catalog on HPC. Prompt content is train-side text cut to the
lengths P20 observed (tool schemas dominate there); latency depends on length, not content.
"""
import argparse
import json
import statistics
import sys
import time
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

parser = argparse.ArgumentParser()
parser.add_argument("--config", type=Path, default=Path("configs/llm-model.example.json"))
parser.add_argument("--text", type=Path, required=True, help="train.jsonl (only audio_text is used as filler)")
parser.add_argument("--lengths", default="1024,4700,7000,9200,16128")
parser.add_argument("--new-tokens", type=int, default=64)
parser.add_argument("--repeats", type=int, default=5)
args = parser.parse_args()

config = json.loads(args.config.read_text(encoding="utf-8"))
kwargs = dict(revision=config["revision"], local_files_only=True)
tokenizer = AutoTokenizer.from_pretrained(config["repo"], **kwargs)
start = time.perf_counter()
model = AutoModelForCausalLM.from_pretrained(config["repo"], dtype=torch.bfloat16, **kwargs).cuda().eval()
load_s = time.perf_counter() - start
with args.text.open(encoding="utf-8") as stream:
    filler = " ".join(json.loads(line)["audio_text"] for line in stream if line.strip())
pool = tokenizer(filler).input_ids
results = {"model": f"{config['repo']}@{config['revision']}", "dtype": "bfloat16", "load_s": round(load_s, 2),
           "gpu": torch.cuda.get_device_name(0), "torch": torch.__version__, "runs": []}
for length in map(int, args.lengths.split(",")):
    if length > len(pool):
        sys.exit(f"filler too short for {length}")
    ids = torch.tensor([pool[:length]], device="cuda")
    prefill, total = [], []
    for repeat in range(args.repeats + 1):  # first run is warm-up, dropped
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        with torch.inference_mode():
            model(ids, logits_to_keep=1)  # as generate() does; full logits at 16K would not fit
        torch.cuda.synchronize()
        t1 = time.perf_counter()
        with torch.inference_mode():
            model.generate(ids, attention_mask=torch.ones_like(ids), do_sample=False,
                           max_new_tokens=args.new_tokens, min_new_tokens=args.new_tokens)
        torch.cuda.synchronize()
        t2 = time.perf_counter()
        if repeat:
            prefill.append(t1 - t0)
            total.append(t2 - t1)
    results["runs"].append({"prompt_tokens": length, "new_tokens": args.new_tokens,
                            "prefill_s_median": round(statistics.median(prefill), 3),
                            "generate_s_median": round(statistics.median(total), 3),
                            "generate_s_max": round(max(total), 3)})
    print(json.dumps(results["runs"][-1]), flush=True)
results["max_vram_gb"] = round(torch.cuda.max_memory_allocated() / 2**30, 2)
print(json.dumps(results, indent=1))
