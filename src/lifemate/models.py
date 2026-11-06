"""Picklable model builder for the worker process, plus the run fingerprint."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .checkpoint import sdk_digest


def build_models(asr_config: str, llm_config: str, llm_dtype: str | None = None,
                 llm_max_memory: dict | None = None) -> dict:
    """Runs inside the worker: load both models once, reuse for every sample."""
    from .asr import transcriber_from_config
    from .llm_backend import LocalLLM
    from .planner import OfflinePlanner

    overrides = {"max_memory": llm_max_memory}
    if llm_dtype:
        overrides["dtype"] = llm_dtype
    transcriber = transcriber_from_config(Path(asr_config))
    llm = LocalLLM.from_config(Path(llm_config), **overrides)
    transcriber.load()
    llm.load()
    transcriber.warm_up()  # first CUDA generate is slow (P20: ~11s); pay it before any sample
    planner = OfflinePlanner(llm, **planner_options(json.loads(Path(llm_config).read_text(encoding="utf-8"))))
    return {"transcriber": transcriber, "planner": planner, "stats": ResourceStats()}


def planner_options(config: dict) -> dict:
    """P30 planner knobs from the LLM config; defaults keep LoRA v1-v3 behaviour (prompt v1)."""
    return {"prompt_version": config.get("prompt_version", "v1"),
            "max_retries": config.get("planner_retries", 1),
            "think_max_step": config.get("think_max_step"),  # #177: think only at steps <= N (None: every step)
            "queue_turns": config.get("queue_turns", True)}  # #359: false = one call per generation (queue OFF)


class ResourceStats:
    """Peak memory of the worker process (where the models live)."""

    def peak(self) -> dict:
        import psutil  # installed with accelerate
        import torch

        info = psutil.Process().memory_info()
        rss = getattr(info, "peak_wset", None) or info.rss  # Windows exposes a true peak
        return {"worker_peak_ram_gib": round(rss / 2**30, 2),
                "worker_peak_vram_gib": round(torch.cuda.max_memory_allocated() / 2**30, 2)
                if torch.cuda.is_available() else None}


def run_fingerprint(*, split_folder: Path, asr_config: Path, llm_config: Path,
                    llm_dtype: str | None, llm_max_memory: dict | None) -> dict:
    package = Path(__file__).parent
    code = hashlib.sha256(b"".join(p.read_bytes() for p in sorted(package.glob("*.py")))).hexdigest()
    return {"split": split_folder.name, "sdk": sdk_digest(split_folder / "zaic_tools"),
            "asr": json.loads(Path(asr_config).read_text(encoding="utf-8")),
            "llm": json.loads(Path(llm_config).read_text(encoding="utf-8")),
            "llm_dtype": llm_dtype, "llm_max_memory": llm_max_memory, "code": code}
