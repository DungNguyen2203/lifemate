"""Refuse an evaluation whose IDs were in the planner's training split.

31/10: fold-large jobs 7896/7897 were resubmitted without SPLIT and trained on the persona split, which
contains the fold's dev records; their e2e would have scored a leaked model. The split a planner trained on
is the `split_file` of its train_log.jsonl (WiSE-FT runs: of each adapter's run; DPO runs: of the SFT run in
dpo.json's `sft_base`), relative to src/.

    python training/check_eval_ids.py --llm-run runs/planner_7907 --ids data/app_holdout10/split.json [--key dev]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def train_logs(llm_run: Path) -> list[Path]:
    dpo = llm_run / "dpo.json"
    if dpo.is_file():  # train_dpo.py: the pairs come from the SFT run's train halves, so its split decides
        base = Path(json.loads(dpo.read_text(encoding="utf-8"))["sft_base"])
        return train_logs(base.parent if base.name == "merged" else base)
    for manifest in (llm_run / "merged" / "wise_ft.json", llm_run / "wise_ft.json"):  # wise_ft.sbatch: merged/
        if manifest.is_file():
            return [Path(a).parent / "train_log.jsonl"
                    for a in json.loads(manifest.read_text(encoding="utf-8"))["adapters"]]
    return [llm_run / "train_log.jsonl"]


def leaked(llm_run: Path, ids_file: Path, key: str, src: Path) -> set[str]:
    data = json.loads(ids_file.read_text(encoding="utf-8"))
    ids = set(data if isinstance(data, list) else data[key])
    found = set()
    for log in train_logs(llm_run):
        if not log.is_file():
            raise FileNotFoundError(f"{log}: cannot tell which split the planner trained on")
        split = json.loads(log.read_text(encoding="utf-8").splitlines()[0])["split_file"]
        found |= ids & set(json.loads((src / split).read_text(encoding="utf-8"))["train"])
    return found


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/check_eval_ids.py")
    parser.add_argument("--llm-run", type=Path, required=True)
    parser.add_argument("--ids", type=Path, required=True)
    parser.add_argument("--key", default="dev")
    parser.add_argument("--src", type=Path, default=Path("src"), help="directory train_planner ran from")
    args = parser.parse_args(argv)
    found = leaked(args.llm_run, args.ids, args.key, args.src)
    if found:
        print(f"BLOCKED: {len(found)} evaluation IDs were training data of {args.llm_run}, e.g. {sorted(found)[:3]}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
