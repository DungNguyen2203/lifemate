"""Deterministic group-aware train/dev split, built from the train split only."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path


def profile_group(context: dict) -> str:
    """Group key: persona name (an inference input, not gold). Train personas reuse a
    name with several address variants, so the full profile would split a persona."""
    return context["user_profile"]["name"]


def make_dev_split(train_ids, groups: dict[str, str], seed: int,
                   dev_fraction: float = 0.2) -> dict[str, list[str]]:
    ids = list(train_ids)
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate sample IDs")
    if not 0 < dev_fraction < 1:
        raise ValueError("dev_fraction must be in (0, 1)")
    members: dict[str, list[str]] = {}
    for sample_id in ids:
        if sample_id not in groups:
            raise ValueError(f"missing group for {sample_id}")
        members.setdefault(groups[sample_id], []).append(sample_id)
    order = sorted(members)  # sorted first: set/dict order must not leak into the shuffle
    random.Random(seed).shuffle(order)
    target = dev_fraction * len(ids)
    dev: list[str] = []
    for group in order:
        if len(dev) + len(members[group]) <= target:
            dev += members[group]
    if not dev:
        raise ValueError("no group fits within dev_fraction")
    dev_set = set(dev)
    return {"train": sorted(i for i in ids if i not in dev_set), "dev": sorted(dev)}


# P31: 65% of public samples install apps that train never shows. These train-only apps are held
# out entirely to measure that generalisation on train data (they do not exist in public either).
DEFAULT_HOLDOUT_APPS = ("learning", "video_meeting", "bike_rental", "loyalty", "library")
# E1 (#64): the large fold, 10 train-only apps, for ~300 dev samples (out/app_holdout10).
HOLDOUT10_APPS = DEFAULT_HOLDOUT_APPS + ("podcast_radio", "home_energy", "package_tracking",
                                         "household_chores", "subscriptions")


def app_holdout_split(records: list[dict], train_ids, holdout_apps) -> dict[str, list[str]]:
    """train: given train IDs that do not even install a held-out app (its schemas never reach a
    training prompt); dev: every record whose gold calls use a held-out app. Disjoint by construction."""
    holdout = set(holdout_apps)
    if not holdout:
        raise ValueError("no held-out apps")
    train_ids = set(train_ids)
    train = sorted(r["id"] for r in records
                   if r["id"] in train_ids and not set(r["context"]["installed_apps"]) & holdout)
    dev = sorted(r["id"] for r in records
                 if {c["name"].split(".")[0] for c in r["label"]["tool_calls"]} & holdout)
    if not dev:
        raise ValueError("held-out apps are never used by gold calls")
    return {"train": train, "dev": dev}


def holdout_rest(records: list[dict], fold: dict) -> dict[str, list[str]]:
    """#208 (plan v4 M-a): the records an app hold-out fold uses for neither side (they install a held-out
    app that gold never calls). dev = those, train = the fold's train, so the fold's planners can be scored
    on them (check_eval_ids) and fold-744 = fold dev + rest."""
    train, dev = set(fold["train"]), set(fold["dev"])
    if train & dev:
        raise ValueError("fold train and dev overlap")
    return {"train": sorted(train), "dev": sorted(r["id"] for r in records if r["id"] not in train | dev)}


def persona_halves(ids, groups: dict[str, str], seed: int) -> tuple[list[str], list[str]]:
    """v2.1: split `ids` into two persona-disjoint halves (cross-fit for DPO pairs, #1; tune/gate halves
    of the fold dev for the ask bias, #5). Same greedy group packing as `make_dev_split`."""
    split = make_dev_split(ids, {i: groups[i] for i in ids}, seed, 0.5)
    return split["dev"], split["train"]


def _halves_main(args) -> int:
    from .data import Dataset

    base = json.loads(args.halves.read_text(encoding="utf-8"))
    groups = {s.id: profile_group(s.context) for s in Dataset(args.data_root, "train").load_samples()}
    a, b = persona_halves(base[args.side], groups, args.seed)
    written = []
    for name, (train, dev) in (("half_a", (a, b)), ("half_b", (b, a))):
        path = args.out / f"{args.name}_{args.side}_{name}" / "split.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as stream:  # never overwrite a locked split
            json.dump({"kind": "persona_halves", "base_split": str(args.halves), "side": args.side, "seed": args.seed,
                       "counts": {"train": len(train), "dev": len(dev)}, "train": sorted(train), "dev": sorted(dev)},
                      stream, indent=1)
        written.append(str(path))
    print(json.dumps({"written": written, "halves": [len(a), len(b)]}))
    return 0


def _holdout_main(args) -> int:
    from .data import Dataset

    with Dataset(args.data_root, "train")._input_file("train.jsonl").open(encoding="utf-8") as stream:
        records = [json.loads(line) for line in stream if line.strip()]
    base = json.loads(args.base_split.read_text(encoding="utf-8")) if args.base_split else None
    train_ids = base["train"] if base else [r["id"] for r in records]
    apps = list(HOLDOUT10_APPS) if args.holdout_apps == "holdout10" else [a for a in args.holdout_apps.split(",") if a]
    split = app_holdout_split(records, train_ids, apps)
    kind = "app_holdout"
    if args.holdout_rest:
        split, kind = holdout_rest(records, split), "app_holdout_rest"
    path = args.out / args.name / "split.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:  # never overwrite a locked split
        json.dump({"kind": kind, "holdout_apps": sorted(apps),
                   "base_split": str(args.base_split) if args.base_split else None,
                   "counts": {k: len(v) for k, v in split.items()}, **split}, stream, indent=1)
    print(json.dumps({"path": str(path), "counts": {k: len(v) for k, v in split.items()},
                      "train_before": len(train_ids)}))
    return 0


def main(argv=None) -> int:
    from .data import Dataset

    parser = argparse.ArgumentParser(prog="python -m lifemate.dev_split")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20261027)
    parser.add_argument("--dev-fraction", type=float, default=0.2)
    parser.add_argument("--holdout-apps", nargs="?", const=",".join(DEFAULT_HOLDOUT_APPS),
                        help="P31 app hold-out split instead of the persona split (default 5-app list if no value; "
                             "'holdout10' = the 10-app large fold of #70)")
    parser.add_argument("--base-split", type=Path, help="with --holdout-apps: keep only this split's train IDs")
    parser.add_argument("--name", default="app_holdout", help="with --holdout-apps: output folder under --out")
    parser.add_argument("--holdout-rest", action="store_true",
                        help="with --holdout-apps: write the records the fold leaves out as dev (#208, fold-744)")
    parser.add_argument("--halves", type=Path,
                        help="v2.1: split this split.json's --side into two persona-disjoint halves (half_a/half_b)")
    parser.add_argument("--side", choices=("train", "dev"), default="train", help="with --halves")
    args = parser.parse_args(argv)
    if args.halves:
        return _halves_main(args)
    if args.holdout_apps:
        return _holdout_main(args)
    samples = Dataset(args.data_root, "train").load_samples()
    groups = {s.id: profile_group(s.context) for s in samples}
    split = make_dev_split(groups, groups, args.seed, args.dev_fraction)
    digest = {g: hashlib.sha256(g.encode()).hexdigest()[:12] for g in set(groups.values())}
    path = args.out / str(args.seed) / "split.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:  # never overwrite a locked split
        json.dump({
            "seed": args.seed, "dev_fraction": args.dev_fraction, "group_key": "context.user_profile.name",
            "counts": {k: len(v) for k, v in split.items()},
            "groups": {k: sorted({digest[groups[i]] for i in v}) for k, v in split.items()},
            **split}, stream, indent=1)
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
