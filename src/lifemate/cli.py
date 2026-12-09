"""LifeMate CLI: demo/inspect/validate plus real offline `infer` (no simulated components)."""
import argparse
import json
import sys
from pathlib import Path

from .catalog import tools_for_sample
from .data import SPLITS, Dataset
from .submission import validate_submission, write_submission


def main(argv: list[str] | None = None, *, worker=None) -> int:
    """`worker`: an already started ModelWorker (the notebook loads models in its own cell); not closed here."""
    parser = argparse.ArgumentParser(description="LifeMate offline agent")
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="run invented, fully simulated scenarios")
    demo.add_argument("--output", type=Path, default=Path("result/demo.jsonl"))
    inspect = commands.add_parser("inspect", help="inspect allowed manifest/catalog metadata only")
    validate = commands.add_parser("validate", help="check JSONL structure and ID coverage only, NOT score")
    for command in (inspect, validate):
        command.add_argument("--data-root", type=Path, required=True, help="parent folder containing splits")
        command.add_argument("--split", choices=SPLITS, required=True)
    validate.add_argument("--submission", type=Path, required=True)
    infer = commands.add_parser("infer", help="real ASR+LLM inference with the official split SDK")
    infer.add_argument("--data-root", type=Path, required=True)
    infer.add_argument("--split", choices=SPLITS, required=True)
    infer.add_argument("--asr-config", type=Path, default=Path("configs/asr-model.example.json"))
    infer.add_argument("--llm-config", type=Path, default=Path("configs/llm-model.example.json"))
    infer.add_argument("--llm-dtype", choices=("bfloat16", "float32"), help="local compute override")
    infer.add_argument("--llm-max-memory", type=json.loads, help='JSON, e.g. {"cpu": "24GiB"}')
    infer.add_argument("--ids", help="comma-separated subset of sample IDs (default: whole split)")
    infer.add_argument("--ids-file", type=Path, help="JSON list of IDs, or a split.json (uses --ids-key)")
    infer.add_argument("--ids-key", default="dev", help="key of --ids-file when it is an object (default dev)")
    infer.add_argument("--out", type=Path, required=True, help="run directory (journal + predictions)")
    infer.add_argument("--max-steps", type=int, default=8)
    infer.add_argument("--budget-seconds", type=float, default=30.0,
                       help="per-sample hard deadline; official limit is 30 on the BTC A30")
    infer.add_argument("--soft-reserve-seconds", type=float, default=3.0,  # Baseline v2 R3: safety net only
                       help="stop planning when less than this is left (0 disables); avoids hard kills")
    infer.add_argument("--no-rails", action="store_true", help="turn off the x-ref/done=false rails (A/B only)")
    infer.add_argument("--resume", action="store_true")
    infer.add_argument("--partial-rows", action="store_true",
                       help="container mode: write timed-out/failed samples with their real partial SDK log")
    args = parser.parse_args(argv)
    try:
        if args.command == "infer":
            report = _infer(args, worker)
            print(json.dumps(report, ensure_ascii=True))
            return 0 if report["complete"] else 2
        if args.command == "demo":
            from .demo import run_demo
            rows = run_demo()
            write_submission(args.output, rows)
            report = {"mode": "simulated-demo", "samples": len(rows), "output": str(args.output),
                      "warning": "No real ASR/LLM, BTC SDK or official state hash. Do not submit this file."}
        else:
            dataset = Dataset(args.data_root, args.split)
            samples = dataset.load_samples()
            if args.command == "inspect":
                catalog = dataset.load_catalog()
                for sample in samples:
                    tools_for_sample(catalog, sample.context)
                report = {"split": args.split, "samples": len(samples),
                          "samples_with_history": sum(bool(s.history) for s in samples),
                          "catalog_apps": len(catalog["apps"]),
                          "catalog_tools": sum(len(a["tools"]) for a in catalog["apps"]),
                          "schema_version": catalog.get("schema_version"),
                          "environment_opened": False}
            else:
                rows = validate_submission(args.submission, [s.id for s in samples])
                report = {"validation": "format-and-id-coverage-only", "samples": len(rows),
                          "warning": "No schema execution/replay, hash correctness or official score checked."}
        print(json.dumps(report, ensure_ascii=True))
        return 0
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def _infer(args, worker=None) -> dict:
    """Validate everything cheap before the worker loads models or any ToolEnv is created."""
    from functools import partial

    from .batch import Pipeline, run_batch
    from .arg_normalizer import VALUE_SNAPS
    from .inference import InferenceConfig
    from .models import build_models, run_fingerprint
    from .runtime import ToolEnvFactory
    from .worker import ModelWorker, RemotePlanner, RemoteTranscriber

    soft = min(args.soft_reserve_seconds, args.budget_seconds / 2)
    llm = json.loads(Path(args.llm_config).read_text(encoding="utf-8"))
    snaps = frozenset(llm.get("value_snaps") or ())
    unknown = snaps - VALUE_SNAPS
    if unknown:
        raise ValueError(f"unknown value_snaps {sorted(unknown)}; known: {sorted(VALUE_SNAPS)}")
    config = InferenceConfig(max_steps=args.max_steps, budget_seconds=args.budget_seconds,
                             snap_queries=bool(llm.get("snap_queries", False)), value_snaps=tuple(sorted(snaps)),
                             soft_reserve_seconds=soft, rails=not args.no_rails)
    for path in (args.asr_config, args.llm_config):
        json.loads(Path(path).read_text(encoding="utf-8"))
    dataset = Dataset(args.data_root, args.split)
    samples, catalog = dataset.load_samples(), dataset.load_catalog()
    if args.ids and args.ids_file:
        raise ValueError("use --ids or --ids-file, not both")
    if args.ids_file:
        listed = json.loads(args.ids_file.read_text(encoding="utf-8"))
        args.ids = ",".join(listed if isinstance(listed, list) else listed[args.ids_key])
    if args.ids:
        wanted = args.ids.split(",")
        index = {s.id: s for s in samples}
        missing = [i for i in wanted if i not in index]
        if missing:
            raise ValueError(f"IDs not in split: {missing}")
        samples = [index[i] for i in wanted]
    for sample in samples:
        tools_for_sample(catalog, sample.context)
    if not (dataset.folder / "zaic_tools" / "__init__.py").is_file():
        raise ValueError("split SDK is missing")
    owned = worker is None
    if owned:
        worker = ModelWorker(partial(build_models, str(args.asr_config), str(args.llm_config),
                                     args.llm_dtype, args.llm_max_memory))

    def set_deadline(deadline):
        worker.deadline = deadline

    resources = None
    try:
        report = run_batch(samples, catalog, Pipeline(RemoteTranscriber(worker), RemotePlanner(worker),
                                                      ToolEnvFactory(dataset), set_deadline, worker.warm),
                           args.out, config, forbidden_root=dataset.root, resume=args.resume,
                           partial_rows=args.partial_rows,
                           fingerprint_parts=run_fingerprint(
                               split_folder=dataset.folder, asr_config=args.asr_config, llm_config=args.llm_config,
                               llm_dtype=args.llm_dtype, llm_max_memory=args.llm_max_memory))
        if worker.alive:  # a killed worker would reload models just to report memory
            resources = worker.call("stats", "peak")
    finally:
        if owned:
            worker.close()
    report["model_worker_starts"] = worker.starts
    report["resources"] = resources
    if args.budget_seconds != 30.0:
        report["budget_note"] = f"local deviation: {args.budget_seconds}s per sample, official limit 30s"
    return report
