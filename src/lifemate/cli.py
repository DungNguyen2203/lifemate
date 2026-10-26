"""Starter CLI. Real competition inference is intentionally not faked."""
import argparse
import json
import sys
from pathlib import Path

from .catalog import tools_for_sample
from .data import SPLITS, Dataset
from .submission import validate_submission, write_submission


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="LifeMate infrastructure starter (no real ASR/LLM yet)")
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="run invented, fully simulated scenarios")
    demo.add_argument("--output", type=Path, default=Path("result/demo.jsonl"))
    inspect = commands.add_parser("inspect", help="inspect allowed manifest/catalog metadata only")
    validate = commands.add_parser("validate", help="check JSONL structure and ID coverage only, NOT score")
    for command in (inspect, validate):
        command.add_argument("--data-root", type=Path, required=True, help="parent folder containing splits")
        command.add_argument("--split", choices=SPLITS, required=True)
    validate.add_argument("--submission", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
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
