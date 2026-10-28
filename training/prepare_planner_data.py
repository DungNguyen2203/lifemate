"""P22.a: planner SFT examples from the P02 train side only. Not used at inference time.

Each gold trajectory becomes one example per step: context = system + history + request (gold
transcripts, allowed for training) + earlier gold calls/results; target = the next gold call in
the P04 `<tool_call>` format, or None (= stop) after the last call. Results of the target call and
later calls never enter its context; `label.final_state` is never used.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lifemate.context_builder import build_messages  # noqa: E402
from lifemate.contracts import Observation, Request, ToolCall  # noqa: E402
from lifemate.data import Dataset  # noqa: E402


def _target(call: dict) -> str:
    return "<tool_call>\n" + json.dumps({"name": call["name"], "arguments": call["arguments"]},
                                         ensure_ascii=False) + "\n</tool_call>"


def examples_for_record(item: dict, transcripts: dict | None = None) -> list[dict]:
    """`transcripts` (audio path -> ASR text) swaps gold user text for ASR text where available, so the
    planner trains on the same kind of input it sees at inference; targets stay gold."""
    text = lambda path, gold: (transcripts or {}).get(path, gold)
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
    examples = []
    for step in range(len(calls) + 1):
        observations = [Observation(ToolCall(c["name"], c["arguments"]), r, True)
                        for c, r in zip(calls[:step], results[:step])]
        examples.append({"id": item["id"], "step": step, "messages": build_messages(request, observations),
                         "target": _target(calls[step]) if step < len(calls) else None})
    return examples


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/prepare_planner_data.py")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--split-file", type=Path, required=True, help="P02 split.json; only its train IDs are used")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    train_ids = set(json.loads(args.split_file.read_text(encoding="utf-8"))["train"])
    path = Dataset(args.data_root, "train")._input_file("train.jsonl")
    count = 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with path.open(encoding="utf-8") as source, args.out.open("x", encoding="utf-8") as sink:
        for line in source:
            item = json.loads(line) if line.strip() else None
            if item and item["id"] in train_ids:
                for example in examples_for_record(item):
                    sink.write(json.dumps(example, ensure_ascii=False) + "\n")
                    count += 1
    print(json.dumps({"examples": count, "out": str(args.out)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
