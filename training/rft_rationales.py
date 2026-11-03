"""v5 T3 (D1, #232): rationales of verified sampled episodes -> a `--rationales` file for SFT (RFT/STaR).

Inputs are e2e runs on train records the planner never trained on (cross-fit halves), with
`SAMPLE_SEED` and thinking on, so each journal trace carries `rationales` {step: text}. A record's
rationales come from the first run (in the order given) where it scored 1.0 under the proxy rule and
its planner decisions name the gold calls in gold order: the planner keys a rationale by observation
count, training by gold call index, so a vetoed/cached extra step or a reordered pair would misalign
them. Records without such an episode keep the base file's (teacher) rationales.

    python training/rft_rationales.py --data-root ../data --runs runs/e2e_A runs/e2e_B ... \
        --base runs/synth_7910/rationales.json --out R.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def collect(runs: list[tuple[dict, dict]], gold_names: dict) -> dict:
    """runs: [(scores {id: score}, traces {id: {"rationales": {step: text}, "names": [call names]}})],
    gold_names {id: [gold call names]} -> {"<id>#<step>": text}."""
    out, done = {}, set()
    for scores, traces in runs:
        for sample_id, score in scores.items():
            trace = traces.get(sample_id) or {}
            if (sample_id in done or score != 1.0 or not trace.get("rationales")
                    or trace.get("names") != gold_names.get(sample_id)):
                continue
            done.add(sample_id)
            out.update({f"{sample_id}#{step}": text for step, text in trace["rationales"].items()})
    return out


def load_run(run: Path) -> tuple[dict, dict]:
    scores = {s["id"]: s["score"] for s in json.loads((run / "eval.json").read_text(encoding="utf-8"))["per_sample"]}
    traces = {}
    for line in (run / "run" / "journal.jsonl").read_text(encoding="utf-8").splitlines():
        entry = json.loads(line) if line.strip() else {}
        if "trace" in entry:
            traces[entry["id"]] = {"rationales": entry["trace"].get("rationales", {}),
                                   "names": [d["name"] for d in entry["trace"]["decisions"] if d]}
    return scores, traces


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/rft_rationales.py")
    parser.add_argument("--data-root", type=Path, required=True, help="has train/train.jsonl (gold call order)")
    parser.add_argument("--runs", type=Path, nargs="+", required=True)
    parser.add_argument("--base", type=Path, help="teacher rationales, kept for records with no verified episode")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--synthetic", type=Path, help="#325: synth_apps.py output the runs solved; gold names are "
                        "its (renamed) labels, rationales are keyed by synthetic ID, solved records -> kept.jsonl")
    args = parser.parse_args(argv)
    with (args.data_root / "train" / "train.jsonl").open(encoding="utf-8") as stream:
        gold = {r["id"]: [c["name"] for c in r["label"]["tool_calls"]] for r in map(json.loads, stream)}
    synthetic = {}
    if args.synthetic:
        with (args.synthetic / "records.jsonl").open(encoding="utf-8") as stream:
            synthetic = {r["synth_of"]: r for r in map(json.loads, stream)}
        gold = {k: [c["name"] for c in r["label"]["tool_calls"]] for k, r in synthetic.items()}
    sampled = collect([load_run(r) for r in args.runs], gold)
    if args.synthetic:
        sampled = {f"{synthetic[k.rsplit('#', 1)[0]]['id']}#{k.rsplit('#', 1)[1]}": v for k, v in sampled.items()}
        solved = [r for r in synthetic.values() if f"{r['id']}#0" in sampled]
        with (args.synthetic / "kept.jsonl").open("w", encoding="utf-8") as sink:
            sink.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in solved)
        print(json.dumps({"synthetic": len(synthetic), "solved": len(solved)}))
    ids = {k.rsplit("#", 1)[0] for k in sampled}
    base = json.loads(args.base.read_text(encoding="utf-8")) if args.base else {}
    merged = {k: v for k, v in base.items() if k.rsplit("#", 1)[0] not in ids} | sampled
    args.out.write_text(json.dumps(merged, ensure_ascii=False, indent=0), encoding="utf-8")
    print(json.dumps({"records_from_sampling": len(ids), "rationales": len(merged)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
