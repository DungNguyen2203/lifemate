"""Diagnostic only (operator approved 29/10): end-to-end dev run with GOLD transcripts in place of
ASR, to measure how many points a perfect ASR could add (ceiling of ASR work). Train split only;
never used for a submission. Same planner, SDK, batch runner and scoring as `lifemate infer`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from lifemate.batch import Pipeline, run_batch  # noqa: E402
from lifemate.data import Dataset  # noqa: E402
from lifemate.inference import InferenceConfig  # noqa: E402
from lifemate.runtime import ToolEnvFactory  # noqa: E402
from rl_rollout import TextTranscriber  # noqa: E402
from train_asr import _clips  # noqa: E402


def gold_texts(records) -> dict:
    return {path: text for r in records for path, text in _clips(r)}


def main(argv=None) -> int:
    from lifemate.llm_backend import LocalLLM
    from lifemate.models import planner_options
    from lifemate.planner import OfflinePlanner

    parser = argparse.ArgumentParser(prog="python training/oracle_e2e.py")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--ids-file", type=Path, required=True)
    parser.add_argument("--ids-key", default="dev")
    parser.add_argument("--llm-config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--budget-seconds", type=float, default=30.0)
    parser.add_argument("--transcripts", type=Path, nargs="*", default=[],
                        help="v5 T3: ASR text files {audio path: text} (e.g. cross-fit) used before gold")
    parser.add_argument("--synthetic", type=Path, help="#325: synth_apps.py output; its records on app variants, "
                        "run on their original's SDK session through SynthEnv")
    args = parser.parse_args(argv)
    dataset = Dataset(args.data_root, "train")  # gold exists only for train
    listed = json.loads(args.ids_file.read_text(encoding="utf-8"))
    wanted = listed if isinstance(listed, list) else listed[args.ids_key]
    with dataset._input_file("train.jsonl").open(encoding="utf-8") as stream:
        records = [json.loads(line) for line in stream if line.strip()]
    index = {s.id: s for s in dataset.load_samples()}
    samples = [index[i] for i in wanted]
    texts = {k: v for path in args.transcripts for k, v in json.loads(path.read_text(encoding="utf-8")).items()}
    fallback = gold_texts(r for r in records if r["id"] in set(wanted))
    catalog, factory = dataset.load_catalog(), ToolEnvFactory(dataset)
    if args.synthetic:
        from synth_apps import SynthEnv, solve_inputs
        with (args.synthetic / "records.jsonl").open(encoding="utf-8") as stream:
            synthetic = [r for r in map(json.loads, stream) if r["synth_of"] in set(wanted)]
        items, fallback = solve_inputs(synthetic, {r["id"]: r for r in records})
        samples = [dataset._sample(item) for item in items]
        catalog = json.loads((args.synthetic / "catalog.json").read_text(encoding="utf-8"))
        variants = json.loads((args.synthetic / "variants.json").read_text(encoding="utf-8"))
        of = {r["synth_of"]: variants[r["variant"]] for r in synthetic}
        sdk = factory
        factory = lambda sample_id: SynthEnv(sdk(sample_id), of[sample_id])  # noqa: E731
    transcriber = TextTranscriber(texts, dataset.folder, fallback=fallback)
    llm = LocalLLM.from_config(args.llm_config)
    llm.load()
    planner = OfflinePlanner(llm, **planner_options(json.loads(args.llm_config.read_text(encoding="utf-8"))))
    report = run_batch(samples, catalog, Pipeline(transcriber, planner, factory),
                       args.out, InferenceConfig(max_steps=8, budget_seconds=args.budget_seconds,
                                         soft_reserve_seconds=min(3.0, args.budget_seconds / 2), rails=True,
                                         snap_queries=bool(json.loads(args.llm_config.read_text(encoding="utf-8"))
                                                           .get("snap_queries", False))),
                       fingerprint_parts={"oracle": "gold transcripts", "transcripts": [str(p) for p in args.transcripts], "llm_config": str(args.llm_config),
                                          **({"synthetic": str(args.synthetic)} if args.synthetic else {})},
                       forbidden_root=dataset.root, partial_rows=True)
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
