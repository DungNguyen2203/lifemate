"""P22.a: planner SFT examples from the P02 train side only. Not used at inference time.

Each gold trajectory becomes one example per step: context = system + history + request (gold
transcripts, allowed for training) + earlier gold calls/results; target = the next gold call in
the P04 `<tool_call>` format, or None (= stop) after the last call. Results of the target call and
later calls never enter its context; `label.final_state` is never used.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lifemate.context_builder import PROMPT_VERSIONS, build_messages  # noqa: E402
from lifemate.contracts import Observation, Request, ToolCall  # noqa: E402
from lifemate.data import Dataset  # noqa: E402
from lifemate.text_normalize import format_nbest, spoken_digits_to_numerals  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from augment import rejected_variant  # noqa: E402


def _target(call: dict, target_format: str = "json") -> str:
    """`json`: the Qwen3-2507 template's tool-call format. `xml` (#33): the <function=...> format the
    Qwen3.5 template renders and emits (strings raw, other values as JSON)."""
    if target_format == "json":
        return "<tool_call>\n" + json.dumps({"name": call["name"], "arguments": call["arguments"]},
                                             ensure_ascii=False) + "\n</tool_call>"
    if target_format != "xml":
        raise ValueError("target_format must be json or xml")
    value = lambda v: v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    params = "".join(f"<parameter={k}>\n{value(v)}\n</parameter>\n" for k, v in call["arguments"].items())
    return f"<tool_call>\n<function={call['name']}>\n{params}</function>\n</tool_call>"


def examples_for_record(item: dict, transcripts: dict | None = None, *, prompt_version: str = "v1",
                        normalize_digits: bool = False, tools: list[dict] | None = None,
                        recovery_prob: float = 0.0, rng: random.Random | None = None,
                        target_format: str = "json") -> list[dict]:
    """`transcripts` (audio path -> ASR text) swaps gold user text for ASR text where available, so the
    planner trains on the same kind of input it sees at inference; targets stay gold.

    P30/P33: `prompt_version` must match the deployed config; `normalize_digits` mirrors the ASR
    option of the same name; `recovery_prob` adds, per gold call with a required argument, an
    example whose context shows that call rejected (argument missing) before the gold target."""
    def text(path, gold):
        value = (transcripts or {}).get(path, gold)
        norm = (lambda t: spoken_digits_to_numerals(t)) if normalize_digits else (lambda t: t)
        if isinstance(value, list):  # N-best of the final clip (decision #24), same text as inference
            return format_nbest([norm(t) for t in value])
        return norm(value)

    history = []
    for turn in item["history"]:
        if turn["role"] == "user":
            history.append({"role": "user", "text": text(turn["audio"], turn["audio_text"])})
        else:
            history.append({k: turn[k] for k in ("role", "text", "tool_calls", "tool_results") if k in turn})
    request = Request(item["id"], text(item["audio"], item["audio_text"]), item["context"], history)
    calls, results = item["label"]["tool_calls"], item["label"]["tool_results"]
    if len(calls) != len(results):
        raise ValueError(f"{item['id']}: calls/results length mismatch")
    examples, shown_only = [], set(item.get("no_target_steps", ()))  # D4: context, never a target
    for step in range(len(calls) + 1):
        if step in shown_only:
            continue
        observations = [Observation(ToolCall(c["name"], c["arguments"]), r, True)
                        for c, r in zip(calls[:step], results[:step])]
        examples.append({"id": item["id"], "step": step,
                         "messages": build_messages(request, observations, prompt_version),
                         "target": _target(calls[step], target_format) if step < len(calls) else None})
        if step < len(calls) and recovery_prob and tools and (rng or random).random() < recovery_prob:
            variant = rejected_variant(calls[step], tools)
            if variant:
                bad, rejection = variant
                shown = observations + [Observation(ToolCall(bad["name"], bad["arguments"]), rejection, False)]
                examples.append({"id": item["id"], "step": step, "recovery": True,
                                 "messages": build_messages(request, shown, prompt_version),
                                 "target": _target(calls[step], target_format)})
    return examples


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/prepare_planner_data.py")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--split-file", type=Path, required=True, help="P02 split.json; only its train IDs are used")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--prompt-version", choices=PROMPT_VERSIONS, default="v1")
    parser.add_argument("--normalize-digits", action="store_true")
    args = parser.parse_args(argv)
    train_ids = set(json.loads(args.split_file.read_text(encoding="utf-8"))["train"])
    path = Dataset(args.data_root, "train")._input_file("train.jsonl")
    count = 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with path.open(encoding="utf-8") as source, args.out.open("x", encoding="utf-8") as sink:
        for line in source:
            item = json.loads(line) if line.strip() else None
            if item and item["id"] in train_ids:
                for example in examples_for_record(item, prompt_version=args.prompt_version,
                                                   normalize_digits=args.normalize_digits):
                    sink.write(json.dumps(example, ensure_ascii=False) + "\n")
                    count += 1
    print(json.dumps({"examples": count, "out": str(args.out)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
