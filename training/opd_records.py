"""#249 on-policy distillation (GKD, Agarwal et al. ICLR 2024; Qwen3 strong-to-weak): the student's own sampled
episodes on TRAIN records -> records in train.jsonl format whose steps are what the student did, marked `kd_only`.
`train_planner.py --opd-records` renders them exactly like the rollout saw them; the teacher's top-k on those chains
(kd-dump) is the only training signal on them (no NLL on the student's own tokens).

An episode is kept only when its planner steps map one-to-one to the SDK's calls (no rejected, vetoed or cached step,
no soft stop): then the results are recovered by replaying the logged calls in a fresh train ToolEnv, and the
replayed state hash must equal the rollout's. Train records
only; nothing here touches inference.

    python training/opd_records.py --data-root ../data --runs ../runs/e2e_A ../runs/e2e_B --out R.jsonl
"""
from __future__ import annotations

import argparse
import copy
import importlib
import json
import sys
from pathlib import Path

SKIP_EVENTS = {"rail_veto", "rail_override", "validate_rejected", "cached_read", "repeated_rejection_stop",
               "wasted_steps_stop", "soft_stop", "done_false"}


def usable(trace: dict, row: dict, status: str) -> tuple[bool, str]:
    if status != "ok":
        return False, "status"
    if SKIP_EVENTS & set(trace.get("events") or ()):
        return False, "events"
    steps = [d for d in trace.get("decisions") or () if d]
    if [d["name"] for d in steps] != [c["name"] for c in row.get("tool_calls") or ()]:
        return False, "steps"
    return True, "ok"


def episode_record(record: dict, trace: dict, row: dict, results: list, tag: str) -> dict:
    """Calls as the SDK logged them (after argument cleanup: what later prompts showed), results replayed."""
    new = copy.deepcopy(record)
    new["id"] = f"{record['id']}#opd{tag}"
    new["label"] = {"tool_calls": copy.deepcopy(row["tool_calls"]), "tool_results": results}
    new["audio_text"] = trace.get("request_text") or record["audio_text"]  # the final-turn text the student read
    new["kd_only"] = True
    new["rationales"] = {f"{new['id']}#{step}": text for step, text in (trace.get("rationales") or {}).items()}
    return new


def replay(env_cls, root: Path, sample_id: str, calls: list) -> tuple[list, str]:
    """(results, final state hash) of the logged calls in a fresh train session (data generation only)."""
    env = env_cls("train", sample_id, root=str(root))
    results = [env.call(c["name"], copy.deepcopy(c["arguments"])) for c in calls]
    return results, env.get_state_hash()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/opd_records.py")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--runs", type=Path, nargs="+", required=True, help="e2e run dirs (run/journal.jsonl)")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    sys.path.insert(0, str(args.data_root / "train"))
    env_cls = importlib.import_module("zaic_tools").ToolEnv
    with (args.data_root / "train" / "train.jsonl").open(encoding="utf-8") as stream:
        records = {r["id"]: r for r in map(json.loads, stream) if r}
    kept, counts = [], {}
    for run in args.runs:
        tag = run.name.split("_")[-1]
        for line in (run / "run" / "journal.jsonl").read_text(encoding="utf-8").splitlines():
            entry = json.loads(line) if line.strip() else {}
            if "trace" not in entry or "row" not in entry:
                continue
            ok, why = usable(entry["trace"], entry["row"], entry.get("status", "ok"))
            counts[why] = counts.get(why, 0) + 1
            if ok:
                results, state = replay(env_cls, args.data_root, entry["id"], entry["row"]["tool_calls"])
                if state != entry["row"].get("state_hash"):  # replay must reproduce the rollout exactly
                    counts["replay_mismatch"] = counts.get("replay_mismatch", 0) + 1
                    continue
                kept.append(episode_record(records[entry["id"]], entry["trace"], entry["row"], results, tag))
    args.out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept), encoding="utf-8")
    print(json.dumps({"episodes": len(kept), **counts}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
