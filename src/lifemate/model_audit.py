"""R7 / final-image checklist (#92): parameter counts from safetensors headers and sha256 of every file.

Counts come from tensor shapes in the headers (no weights loaded, no torch), so they cover exactly what
ships in the image. Limits: total < 6B, LLM < 5B (strict).

    python -m lifemate.model_audit --component llm=/models/llm --component asr=/models/asr [--out audit.json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
from pathlib import Path

TOTAL_LIMIT, LLM_LIMIT = 6_000_000_000, 5_000_000_000


def safetensors_parameters(path: Path) -> int:
    with Path(path).open("rb") as stream:
        size = struct.unpack("<Q", stream.read(8))[0]
        header = json.loads(stream.read(size))
    return sum(math.prod(t["shape"]) for name, t in header.items() if name != "__metadata__")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def audit(components: dict[str, Path], llm_limit: int = LLM_LIMIT, total_limit: int = TOTAL_LIMIT) -> dict:
    report = {}
    for name, folder in components.items():
        shards = sorted(Path(folder).rglob("*.safetensors"))
        if not shards:
            raise ValueError(f"{name}: no .safetensors under {folder} (a .bin model cannot be counted from headers)")
        files = {str(p.relative_to(folder)).replace("\\", "/"): {"bytes": p.stat().st_size, "sha256": _sha256(p)}
                 for p in sorted(Path(folder).rglob("*")) if p.is_file()}
        report[name] = {"folder": str(folder), "parameters": sum(safetensors_parameters(p) for p in shards),
                        "files": files}
    total = sum(c["parameters"] for c in report.values())
    llm = report.get("llm", {}).get("parameters", 0)
    return {"components": report, "total_parameters": total, "llm_parameters": llm,
            "limits": {"total_lt": total_limit, "llm_lt": llm_limit},
            "within_limits": total < total_limit and llm < llm_limit}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m lifemate.model_audit")
    parser.add_argument("--component", action="append", required=True, help="name=folder, e.g. llm=/models/llm")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    report = audit({k: Path(v) for k, v in (c.split("=", 1) for c in args.component)})
    text = json.dumps(report, indent=1)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    summary = {k: report[k] for k in ("total_parameters", "llm_parameters", "within_limits")}
    print(json.dumps({**summary, "components": {k: v["parameters"] for k, v in report["components"].items()}}))
    return 0 if report["within_limits"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
