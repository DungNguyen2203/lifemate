"""Dev evaluator implementing the published scoring rule as a PROXY (no official scorer script found).

Reference hash: a separate evaluator process replays the train gold calls through the official SDK
on the original state, the method the SDK docstring says the scorer uses for submissions. It runs
only after predictions are frozen, never inside inference, and never reads environment files.
Token-F1 tokenization (NFC, lowercase, whitespace) is our assumption: label results "proxy".
"""
from __future__ import annotations

import argparse
import json
import unicodedata
from collections import Counter
from pathlib import Path

from .data import Dataset


def fuzzy_fields(catalog: dict) -> dict[str, set[str]]:
    return {tool["name"]: {k for k, v in tool["parameters"].get("properties", {}).items()
                           if v.get("x-match") == "fuzzy"}
            for app in catalog["apps"] for tool in app["tools"]}


def token_f1(gold, pred) -> float:
    tokens = [Counter(unicodedata.normalize("NFC", str(x)).lower().split()) for x in (gold, pred)]
    if not tokens[0] and not tokens[1]:
        return 1.0
    common = sum((tokens[0] & tokens[1]).values())
    if not common:
        return 0.0
    precision, recall = common / sum(tokens[1].values()), common / sum(tokens[0].values())
    return 2 * precision * recall / (precision + recall)


def _matches(gold: dict, pred: dict, fuzzy: dict[str, set[str]]) -> bool:
    if gold["name"] != pred["name"] or set(gold["arguments"]) != set(pred["arguments"]):
        return False
    loose = fuzzy.get(gold["name"], set())
    return all(token_f1(g, pred["arguments"][k]) > 0.6 if k in loose else g == pred["arguments"][k]
               for k, g in gold["arguments"].items())


def match_count(gold: list[dict], pred: list[dict], fuzzy: dict[str, set[str]]) -> int:
    """Maximum one-to-one matching (Kuhn's augmenting paths); order ignored."""
    edges = [[j for j, p in enumerate(pred) if _matches(g, p, fuzzy)] for g in gold]
    owner: dict[int, int] = {}

    def augment(i: int, seen: set[int]) -> bool:
        for j in edges[i]:
            if j not in seen:
                seen.add(j)
                if j not in owner or augment(owner[j], seen):
                    owner[j] = i
                    return True
        return False

    return sum(augment(i, set()) for i in range(len(gold)))


def score_sample(gold, pred, pred_hash, gold_hash, fuzzy) -> float:
    if not gold:
        return 1.0 if not pred else 0.0
    if gold_hash is None:
        raise ValueError("reference hash unknown; cannot score a non-empty gold sample")
    m = match_count(gold, pred, fuzzy)
    if pred_hash != gold_hash or m == 0:
        return 0.0
    precision, recall = m / len(pred), m / len(gold)
    return 2 * precision * recall / (precision + recall)


def gold_reference(root: Path, ids) -> dict[str, dict]:
    """Train gold calls + SDK replay hash. Call in an evaluator process, never during inference."""
    from .runtime import ToolEnvFactory

    wanted = set(ids)
    dataset = Dataset(root, "train")
    factory = ToolEnvFactory(dataset)
    reference = {}
    with dataset._input_file("train.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            item = json.loads(line) if line.strip() else None
            if not item or item["id"] not in wanted:
                continue
            calls = item["label"]["tool_calls"]
            env = factory(item["id"])
            replay_ok = all(env.call(c["name"], c["arguments"]).get("ok") is True for c in calls)
            reference[item["id"]] = {"calls": calls,
                                     "hash": env.get_state_hash() if replay_ok else None}
    if wanted - set(reference):
        raise ValueError("missing gold for some IDs")
    return reference


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m lifemate.evaluation")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True, help="frozen JSONL from a finished run")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    rows = [json.loads(line) for line in args.predictions.read_text(encoding="utf-8").splitlines() if line.strip()]
    fuzzy = fuzzy_fields(Dataset(args.data_root, "train").load_catalog())
    reference = gold_reference(args.data_root, [r["id"] for r in rows])
    per_sample = []
    for row in rows:
        ref = reference[row["id"]]
        entry = {"id": row["id"], "gold_calls": len(ref["calls"]), "pred_calls": len(row["tool_calls"]),
                 "matched": match_count(ref["calls"], row["tool_calls"], fuzzy),
                 "hash_match": row["state_hash"] == ref["hash"], "reference_hash_verified": ref["hash"] is not None}
        try:
            entry["score"] = score_sample(ref["calls"], row["tool_calls"], row["state_hash"], ref["hash"], fuzzy)
        except ValueError:
            entry["score"] = None
        per_sample.append(entry)
    scored = [e["score"] for e in per_sample if e["score"] is not None]
    summary = {"metric": "PROXY of published rule (not official scorer)", "samples": len(rows),
               "scored": len(scored), "mean_x100": round(100 * sum(scored) / len(scored), 2) if scored else None,
               "per_sample": per_sample}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(summary, stream, indent=1)
    print(json.dumps({k: v for k, v in summary.items() if k != "per_sample"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
