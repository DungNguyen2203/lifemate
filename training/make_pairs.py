"""v2.1 #1: preference pairs for DPO/RPO from the planner's own mistakes plus code-made hard negatives.

Pairs come from teacher-forced steps (gold history and gold tool results, model writes the next step), so
no ToolEnv is ever opened. To get real mistakes the decoded records must be ones the model did NOT train on:
train on one persona half of the fold's train side and decode the other (`dev_split --halves`), then swap
(cross-fit; #25 got no signal because its model had trained on the same records).

    python training/train_planner.py eval --split-file <half_a/split.json> --adapter <half_a run> \
        --all --skip-base --out runs/pairs_a ...          # decodes half B
    python training/make_pairs.py --data-root ../data --split-file <half_a/split.json> \
        --per-example runs/pairs_a/per_example.jsonl --out runs/pairs_a/pairs.jsonl ...

Sources: `on_policy` (the model's wrong next step), `wrong_tool` (another tool of the same app),
`swap_id` (another ID seen in earlier results), `query_drift` (a search query that is not the user's words),
`over_ask` (asking for a required value instead of acting). The smoke gate is the on-policy error rate per
100 steps: too few real mistakes means the pairs are mostly synthetic.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from lifemate.decision_decoder import DecisionDecodeError, decode_decisions  # noqa: E402
from prepare_planner_data import _target  # noqa: E402

SYSTEM_TOOL = "sys.ask_missing_info"


def _properties(chat_tool: dict) -> dict:
    return ((chat_tool.get("function") or {}).get("parameters") or {}).get("properties") or {}


def seen_ids(messages: list[dict]) -> list[str]:
    """String values of id-like keys in earlier tool results (history and this sample), in order."""
    found: list[str] = []

    def walk(value, key=""):
        if isinstance(value, dict):
            for k, v in value.items():
                walk(v, k)
        elif isinstance(value, list):
            for v in value:
                walk(v, key)
        elif isinstance(value, str) and (key == "id" or key.endswith("_id")) and value not in found:
            found.append(value)

    for message in messages:
        if message.get("role") == "tool":
            try:
                walk(json.loads(message["content"]))
            except (TypeError, ValueError):
                continue
    return found


def hard_negatives(target: str, chat_tools: list[dict], messages: list[dict], target_format: str,
                   rng: random.Random) -> list[tuple[str, str]]:
    """(source, rejected text) variants of a gold call that are valid-looking but wrong."""
    try:
        calls = decode_decisions(target)
    except DecisionDecodeError:
        return []
    if len(calls) != 1 or calls[0].name == SYSTEM_TOOL:
        return []
    gold = {"name": calls[0].name, "arguments": dict(calls[0].arguments)}
    tools = {t["function"]["name"]: t for t in chat_tools if "function" in t}
    out = []
    app = gold["name"].split(".", 1)[0]
    siblings = [n for n in tools if n != gold["name"] and n.split(".", 1)[0] == app]
    if siblings:
        other = rng.choice(sorted(siblings))
        keep = {k: v for k, v in gold["arguments"].items() if k in _properties(tools[other])}
        out.append(("wrong_tool", _target({"name": other, "arguments": keep}, target_format)))
    props = _properties(tools.get(gold["name"], {}))
    ids = seen_ids(messages)
    for key, value in gold["arguments"].items():
        if isinstance(value, str) and isinstance(props.get(key), dict) and props[key].get("x-ref"):
            others = [i for i in ids if i != value]
            if others:
                out.append(("swap_id", _target({**gold, "arguments": {**gold["arguments"], key: rng.choice(others)}},
                                               target_format)))
                break
    query = gold["arguments"].get("query")
    if isinstance(query, str) and len(query.split()) >= 2:
        out.append(("query_drift", _target({**gold, "arguments": {**gold["arguments"], "query": " ".join(query.split()[:-1])}},
                                           target_format)))
    required = (((tools.get(gold["name"]) or {}).get("function") or {}).get("parameters") or {}).get("required") or []
    if required and SYSTEM_TOOL in tools:
        out.append(("over_ask", _target({"name": SYSTEM_TOOL, "arguments": {"tool_name": gold["name"], "params": [required[0]]}},
                                        target_format)))
    return out


def build_pairs(examples: list[dict], per_example: dict[tuple, dict] | None, target_format: str,
                rng: random.Random, max_negatives: int = 2) -> tuple[list[dict], dict]:
    """Pairs and counts. `per_example`: (id, step) -> eval row with `lora_text` and `lora.match`."""
    pairs, decoded, wrong = [], 0, 0
    for example in examples:
        base = {"id": example["id"], "step": example["step"], "messages": example["messages"],
                "tools": example["tools"], "chosen": example["target"]}
        row = (per_example or {}).get((example["id"], example["step"]))
        if row is not None:
            decoded += 1
            if not row["lora"]["match"] and row.get("lora_text", "").strip() != example["target"].strip():
                wrong += 1
                pairs.append({**base, "rejected": row["lora_text"], "source": "on_policy"})
        negatives = hard_negatives(example["target"], example["tools"], example["messages"], target_format, rng)
        rng.shuffle(negatives)
        pairs += [{**base, "rejected": text, "source": source} for source, text in negatives[:max_negatives]]
    counts = {"pairs": len(pairs), "decoded_steps": decoded, "on_policy_errors": wrong,
              "errors_per_100_steps": round(100 * wrong / decoded, 1) if decoded else None}
    for pair in pairs:
        counts[pair["source"]] = counts.get(pair["source"], 0) + 1
    return pairs, counts


def main(argv=None) -> int:
    from train_planner import STOP_TEXT, _load, build_examples  # noqa: F401  (heavy imports stay lazy)

    parser = argparse.ArgumentParser(prog="python training/make_pairs.py")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--split-file", type=Path, required=True, help="pairs are built on its DEV side (the decoded half)")
    parser.add_argument("--per-example", type=Path, help="train_planner eval --all --skip-base output; omit for negatives only")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--prompt-version", default="v3")
    parser.add_argument("--target-format", choices=("json", "xml"), default="xml")
    parser.add_argument("--normalize-digits", action="store_true")
    parser.add_argument("--max-negatives", type=int, default=2, help="code-made negatives per step")
    parser.add_argument("--min-errors-per-100", type=float, default=10.0, help="smoke gate on on-policy errors")
    parser.add_argument("--seed", type=int, default=20261031)
    args = parser.parse_args(argv)
    args.mode = "eval"  # `_load` never mixes synthetic records into a decoded split
    records, catalog, split = _load(args)
    examples = build_examples(records, catalog, set(split["dev"]), prompt_version=args.prompt_version,
                              normalize_digits=args.normalize_digits, target_format=args.target_format)
    per_example = None
    if args.per_example:
        rows = [json.loads(line) for line in args.per_example.read_text(encoding="utf-8").splitlines() if line.strip()]
        per_example = {(r["id"], r["step"]): r for r in rows if "lora" in r}
    pairs, counts = build_pairs(examples, per_example, args.target_format, random.Random(args.seed), args.max_negatives)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as sink:
        sink.writelines(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs)
    counts["smoke_gate"] = ("no decode" if counts["errors_per_100_steps"] is None else
                            "pass" if counts["errors_per_100_steps"] >= args.min_errors_per_100 else
                            "FAIL: few real mistakes, pairs are mostly code-made")
    print(json.dumps(counts, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
