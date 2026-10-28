"""Which stage costs ~20s the first time a prompt length is seen? Each variant gets fresh lengths."""
import json, sys, time
from pathlib import Path
import torch
root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "src")]
from lifemate.llm_backend import LocalLLM
from transformers import DynamicCache

llm = LocalLLM.from_config(root / "configs" / "llm-model.example.json"); llm.load()
m, tok = llm._model, llm.tokenizer
pool = tok(" ".join(json.loads(l)["audio_text"] for l in open(sys.argv[1], encoding="utf-8") if l.strip())).input_ids
length = iter(range(5000, 9000, 37))  # every measurement uses a never-seen length
def run(name, f):
    n = next(length); ids = torch.tensor([pool[:n]], device="cuda")
    torch.cuda.synchronize(); s = time.perf_counter()
    with torch.inference_mode(): f(ids)
    torch.cuda.synchronize(); print(json.dumps({"variant": name, "len": n, "s": round(time.perf_counter() - s, 3)}), flush=True)
kw = dict(do_sample=False, max_new_tokens=32, min_new_tokens=32, pad_token_id=tok.eos_token_id)
gen = lambda ids, **x: m.generate(ids, attention_mask=torch.ones_like(ids), **kw, **x)
print("sdp backends", torch.backends.cuda.cudnn_sdp_enabled(), torch.backends.cuda.flash_sdp_enabled(), torch.backends.cuda.mem_efficient_sdp_enabled(), flush=True)
for _ in range(2):
    run("forward_cache", lambda ids: m(ids, logits_to_keep=1))
    run("forward_nocache", lambda ids: m(ids, logits_to_keep=1, use_cache=False))
    run("generate_dynamic", lambda ids: gen(ids, past_key_values=DynamicCache(config=m.config)))
    run("generate_nocompile", lambda ids: gen(ids, past_key_values=DynamicCache(config=m.config), disable_compile=True))
torch.backends.cuda.enable_cudnn_sdp(False)
for _ in range(2):
    run("generate_dynamic_no_cudnn", lambda ids: gen(ids, past_key_values=DynamicCache(config=m.config)))
    run("forward_cache_no_cudnn", lambda ids: m(ids, logits_to_keep=1))
