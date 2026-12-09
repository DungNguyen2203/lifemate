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

from lifemate.decision_decoder import OPEN, DecisionDecodeError, decode_decisions, split_thinking  # noqa: E402
from lifemate.arg_normalizer import normalize_arguments  # noqa: E402
from lifemate.evaluation import _matches  # noqa: E402
from prepare_planner_data import _target  # noqa: E402

SYSTEM_TOOL = "sys.ask_missing_info"
THINK_END = "\n</think>\n\n"  # = train_planner.THINK_END (kept here: train_planner's imports are heavy)


def scorer_wrong(predicted: str, remaining: list[dict], fuzzy: dict, tools: dict | None = None,
                 current_time: str | None = None) -> bool:
    """#239: a decoded step as the proxy scorer sees it. Right when it stops with no gold call left, or when its
    first call matches ANY gold call still to come (calls are matched order-free, fuzzy args by token-F1), so a
    harmless reordering is never a rejected answer. `tools` (name -> schema with `parameters`): arguments are
    typed like the runtime does before execution (xml scalars decode as strings: "50000" vs gold 50000)."""
    try:
        calls = decode_decisions(predicted)
    except DecisionDecodeError:
        return True
    if not calls:
        return bool(remaining)
    name, arguments = calls[0].name, dict(calls[0].arguments)
    if tools and name in tools:
        arguments = normalize_arguments(tools[name], arguments, current_time)
    first = {"name": name, "arguments": arguments}
    return not any(_matches(gold, first, fuzzy) for gold in remaining)


def rejected_text(predicted: str, chosen: str, thinks: bool) -> str | None:
    """#239: on a thinking step (think0 = step 0) the model's own rationale differs from the gold one in almost
    every token, so DPO would score the pair on free text; the rejected side keeps the chosen rationale and only
    the decision differs (a shared prefix cancels in the DPO margin). None when the decision cannot be cut out."""
    if not thinks:
        return predicted.strip()
    rationale, rest = split_thinking(predicted)
    if rationale is None:
        rest = predicted[predicted.index(OPEN):] if OPEN in predicted else ""
    head = chosen.split(THINK_END, 1)[0] + THINK_END
    return head + rest.strip() if rest.strip() else None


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
                rng: random.Random, max_negatives: int = 2, *, gold: dict[str, list] | None = None,
                fuzzy: dict | None = None, negative_sources: set[str] | None = None,
                now: dict[str, str] | None = None) -> tuple[list[dict], dict]:
    """Pairs and counts. `per_example`: (id, step) -> eval row with `lora_text` and `lora.match`.
    `gold` (#239, id -> gold calls): a step is wrong by `scorer_wrong` against the calls from that step on,
    instead of `lora.match` (first call vs this step's call). `negative_sources`: code-made sources to keep.
    `now` (id -> context current_time): relative dates are normalized against it, as at inference."""
    pairs, decoded, wrong, unparsed = [], 0, 0, 0
    for example in examples:
        thinks = bool(example.get("thinks"))
        base = {"id": example["id"], "step": example["step"], "messages": example["messages"],
                "tools": example["tools"], "chosen": example["target"], "thinks": thinks}
        row = (per_example or {}).get((example["id"], example["step"]))
        if row is not None:
            decoded += 1
            text = row.get("lora_text", "")
            if gold is not None:
                schemas = {t["function"]["name"]: t["function"] for t in example["tools"] if "function" in t}
                is_wrong = scorer_wrong(text, gold[example["id"]][example["step"]:], fuzzy or {}, schemas,
                                        (now or {}).get(example["id"]))
            else:
                is_wrong = not row["lora"]["match"] and text.strip() != example["target"].strip()
            if is_wrong:
                wrong += 1
                rejected = rejected_text(text, example["target"], thinks)
                if rejected is None or rejected.strip() == example["target"].strip():
                    unparsed += 1
                else:
                    pairs.append({**base, "rejected": rejected, "source": "on_policy"})
        head = example["target"].split(THINK_END, 1)[0] + THINK_END if thinks else ""
        negatives = hard_negatives(example["target"], example["tools"], example["messages"], target_format, rng)
        negatives = [(s, t) for s, t in negatives if negative_sources is None or s in negative_sources]
        rng.shuffle(negatives)
        pairs += [{**base, "rejected": head + text, "source": source} for source, text in negatives[:max_negatives]]
    counts = {"pairs": len(pairs), "decoded_steps": decoded, "on_policy_errors": wrong, "unparsed_errors": unparsed,
              "errors_per_100_steps": round(100 * wrong / decoded, 1) if decoded else None}
    for pair in pairs:
        counts[pair["source"]] = counts.get(pair["source"], 0) + 1
    return pairs, counts


def main(argv=None) -> int:
    from lifemate.evaluation import fuzzy_fields
    from train_planner import _load, _options, _rationales, _thinking, build_examples, load_transcripts

    parser = argparse.ArgumentParser(prog="python training/make_pairs.py")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--split-file", type=Path, required=True, help="pairs are built on its DEV side (the decoded half)")
    parser.add_argument("--per-example", type=Path, help="train_planner eval --all --skip-base output; omit for negatives only")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--prompt-version", default="v3")
    parser.add_argument("--target-format", choices=("json", "xml"), default="xml")
    parser.add_argument("--normalize-digits", action="store_true")
    parser.add_argument("--max-negatives", type=int, default=2, help="code-made negatives per step")
    parser.add_argument("--negative-sources", default="wrong_tool,swap_id",
                        help="#239: code-made sources kept ('' = all). over_ask teaches 'never ask' while the "
                             "planner under-asks ~4x more than it over-asks; query_drift contradicts gold queries")
    parser.add_argument("--min-errors-per-100", type=float, default=10.0, help="smoke gate on on-policy errors")
    parser.add_argument("--seed", type=int, default=20261031)
    # #239: rebuild the decode's exact prompts (same flags as the `train_planner.py eval` that made --per-example)
    parser.add_argument("--config", type=Path, help="decode's LLM config (its chat_template_kwargs say if it thinks)")
    parser.add_argument("--transcripts", type=Path, nargs="+", help="decode's ASR transcripts (all dev steps noisy)")
    parser.add_argument("--rationales", type=Path)
    parser.add_argument("--rationale-max-step", type=int)
    parser.add_argument("--think-max-step", type=int)
    args = parser.parse_args(argv)
    args.mode = "eval"  # `_load` never mixes synthetic records into a decoded split
    records, catalog, split = _load(args)
    config = json.loads(args.config.read_text(encoding="utf-8")) if args.config else {}
    transcripts = load_transcripts(args.transcripts) if args.transcripts else None
    limited = args.think_max_step is not None
    examples = build_examples(records, catalog, set(split["dev"]), transcripts=transcripts,  # = train_planner.evaluate
                              noisy_fraction=1.0 if transcripts else 0.0, thinking=limited and _thinking(config),
                              rationales=_rationales(args) if limited else None,
                              think_max_step=args.think_max_step, **_options(args))
    per_example = None
    if args.per_example:
        rows = [json.loads(line) for line in args.per_example.read_text(encoding="utf-8").splitlines() if line.strip()]
        per_example = {(r["id"], r["step"]): r for r in rows if "lora" in r}
    gold = {r["id"]: r["label"]["tool_calls"] for r in records}
    pairs, counts = build_pairs(examples, per_example, args.target_format, random.Random(args.seed), args.max_negatives,
                                gold=gold, fuzzy=fuzzy_fields(catalog),
                                now={r["id"]: r["context"].get("current_time") for r in records},
                                negative_sources={s for s in args.negative_sources.split(",") if s} or None)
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
