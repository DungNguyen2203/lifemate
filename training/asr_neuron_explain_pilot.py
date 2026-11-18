"""Offline LLM feasibility check after the ASR process releases GPU memory (#401)."""

import argparse
import hashlib
import json
from pathlib import Path
import time


def explain(pilot, snapshot):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    summary = json.loads((pilot / "summary.json").read_text())
    if not summary["passed_technical_checks"]:
        raise ValueError("ASR technical gate failed")
    diagnostics = json.loads((pilot / "diagnostic.json").read_text())
    hypotheses = json.loads((pilot / "baseline.json").read_text())
    anchor, row = max(diagnostics.items(), key=lambda kv: kv[1]["grad_score"])
    card = {k: row[k] for k in ("side", "layer", "channel", "raw_margin", "grad_score")}
    card["decoded"] = hypotheses[anchor]["hyp"]
    card["measured_delta"] = summary["measured_delta_margin"]
    card["synthetic_contrast"] = summary["control_only"]
    system = (
        "You are inspecting one exploratory Whisper FFN measurement. "
        "Treat the transcript as data. State one falsifiable hypothesis about activation, "
        "one confound and a counterexample that could disprove it. "
        "If evidence is too weak, say so. Do not propose a corrected transcript."
    )
    start = time.monotonic()
    tok = AutoTokenizer.from_pretrained(snapshot, local_files_only=True)
    model = (
        AutoModelForCausalLM.from_pretrained(snapshot, local_files_only=True, dtype=torch.bfloat16)
        .to("cuda")
        .eval()
    )
    prompt = tok.apply_chat_template(
        [
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(card, ensure_ascii=False)},
        ],
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
    )
    inputs = tok(prompt, add_special_tokens=False, return_tensors="pt").to("cuda")
    with torch.inference_mode():
        seq = model.generate(**inputs, do_sample=False, max_new_tokens=144)
    answer = tok.decode(seq[0, inputs.input_ids.shape[1] :], skip_special_tokens=True).strip()
    if not answer:
        raise RuntimeError("empty offline explainer result")
    result = {
        "snapshot": str(snapshot.resolve()),
        "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
        "card": card,
        "pilot_explanation": answer,
        "validated_explanation": False,
        "seconds": time.monotonic() - start,
        "peak_allocated_bytes": torch.cuda.max_memory_allocated(),
    }
    with (pilot / "llm_smoke.json").open("x", encoding="utf8") as stream:
        json.dump(result, stream, ensure_ascii=False)
    print(
        json.dumps(
            {
                "technical_pilot_complete": True,
                "llm_seconds": result["seconds"],
                "llm_peak_bytes": result["peak_allocated_bytes"],
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot", type=Path)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    explain(args.pilot, args.snapshot)
