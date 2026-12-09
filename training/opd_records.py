"""#249 on-policy distillation (GKD, Agarwal et al. ICLR 2024; Qwen3 strong-to-weak): the student's own sampled
episodes on TRAIN records -> records in train.jsonl format whose steps are what the student did, marked `kd_only`.
`train_planner.py --opd-records` renders them exactly like the rollout saw them; the teacher's top-k on those chains
(kd-dump) is the only training signal on them (no NLL on the student's own tokens).

An episode is kept only when its planner steps map one-to-one to the SDK's calls (no rejected, vetoed or cached step,
no soft stop): then the results are recovered by replaying the logged calls in a fresh train ToolEnv, and the
replayed state hash must equal the rollout's. Train records
only; nothing here touches inference.

`--synthetic-runs` are rollouts on app variants (e2e_dev SYNTH=, #325): the journal keys them by the original id
and SynthEnv logs original names, so each becomes a record of its variant (renamed context and history) whose
calls are the SDK log renamed back to what the student wrote; replay stays on the original calls.

    python training/opd_records.py --data-root ../data --runs ../runs/e2e_A ../runs/e2e_B --out R.jsonl \
        [--synthetic ../runs/synthapps_X --synthetic-runs ../runs/e2e_C ...]
"""
from __future__ import annotations

import argparse
import copy
import importlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from augment import SYSTEM_TOOL, _rename_call  # noqa: E402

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


def to_variant(calls: list, variant: dict) -> list:
    """SDK-logged calls of a SynthEnv episode (original names) in the variant's names, as its prompts showed them."""
    return [_rename_call(c, variant["tool_map"], variant["param_maps"]) for c in calls]


def used_original_names(steps: list, variant: dict) -> bool:
    """A decision naming an original tool or parameter: SynthEnv passes unknown names through to the SDK, so the
    renamed log would not be what the student wrote."""
    tools = {new: old for old, new in variant["tool_map"].items()}

    def old_params(tool: str | None) -> set:
        params = variant["param_maps"].get(tools.get(tool), {})
        return {old for old, new in params.items() if new != old} - set(params.values())

    for step in steps:
        arguments = step.get("arguments") or {}
        if step["name"] == SYSTEM_TOOL:
            target = arguments.get("tool_name")
            if target in variant["tool_map"] or old_params(target) & set(arguments.get("params") or ()):
                return True
        elif old_params(step["name"]) & set(arguments):
            return True
    return False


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
    parser.add_argument("--synthetic", type=Path, help="synth_apps.py output the --synthetic-runs ran on")
    parser.add_argument("--synthetic-runs", type=Path, nargs="+", default=[], help="e2e runs on its app variants")
    args = parser.parse_args(argv)
    sys.path.insert(0, str(args.data_root / "train"))
    env_cls = importlib.import_module("zaic_tools").ToolEnv
    with (args.data_root / "train" / "train.jsonl").open(encoding="utf-8") as stream:
        records = {r["id"]: r for r in map(json.loads, stream) if r}
    synth, variants = {}, []
    if args.synthetic_runs:
        with (args.synthetic / "records.jsonl").open(encoding="utf-8") as stream:
            synth = {r["synth_of"]: r for r in map(json.loads, stream) if r}
        variants = json.loads((args.synthetic / "variants.json").read_text(encoding="utf-8"))
    kept, counts = [], {}
    for run, on_variant in [(r, False) for r in args.runs] + [(r, True) for r in args.synthetic_runs]:
        tag = run.name.split("_")[-1]
        for line in (run / "run" / "journal.jsonl").read_text(encoding="utf-8").splitlines():
            entry = json.loads(line) if line.strip() else {}
            if "trace" not in entry or "row" not in entry:
                continue
            record, row = records[entry["id"]], entry["row"]
            if on_variant:
                record = synth[entry["id"]]
                variant = variants[record["variant"]]
                row = {**row, "tool_calls": to_variant(row["tool_calls"], variant)}
            ok, why = usable(entry["trace"], row, entry.get("status", "ok"))
            if ok and on_variant and used_original_names([d for d in entry["trace"]["decisions"] if d], variant):
                ok, why = False, "original_names"
            counts[why] = counts.get(why, 0) + 1
            if ok:
                results, state = replay(env_cls, args.data_root, entry["id"], entry["row"]["tool_calls"])
                if state != entry["row"].get("state_hash"):  # replay must reproduce the rollout exactly
                    counts["replay_mismatch"] = counts.get("replay_mismatch", 0) + 1
                    continue
                kept.append(episode_record(record, entry["trace"], row, results, tag))
                counts["variant_episodes"] = counts.get("variant_episodes", 0) + on_variant
    args.out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept), encoding="utf-8")
    print(json.dumps({"episodes": len(kept), **counts}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
