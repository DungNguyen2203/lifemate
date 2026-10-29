"""Run many samples with the real pipeline; journaled, preflighted, fail-closed final output."""
from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .checkpoint import Journal, fingerprint
from .inference import InferenceConfig, infer_one
from .submission import write_submission


@dataclass
class Pipeline:
    transcriber: object
    planner: object
    factory: Callable
    set_deadline: Callable[[float | None], None] | None = None  # hard deadline (P15 worker)
    prepare: Callable[[], None] | None = None  # P30: load/reload models before the sample's clock starts


def run_batch(samples, catalog, pipeline: Pipeline, out_dir: Path, config: InferenceConfig, *,
              fingerprint_parts: dict, forbidden_root: Path | None = None, resume: bool = False,
              partial_rows: bool = False) -> dict:
    """Write out_dir/journal.jsonl per sample and out_dir/predictions.jsonl only if every sample
    is ok. Timeouts/errors keep their real partial SDK log in the journal; how such samples should
    appear in an official submission is not specified, so no complete file is invented.

    `partial_rows` (container assumption, AUTHORIZATION §11): a timed-out/failed sample is written
    with the real calls and hash its single SDK environment recorded. Lost samples still block."""
    out_dir = Path(out_dir)
    ids = [s.id for s in samples]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate sample IDs")
    predictions = out_dir / "predictions.jsonl"
    if predictions.exists():
        raise FileExistsError(f"{predictions} exists; this run is already final")
    journal = Journal(out_dir / "journal.jsonl", fingerprint({**fingerprint_parts, "config": vars(config)}),
                      resume=resume)  # preflight complete before any environment is created
    start = time.perf_counter()
    for sample in samples:
        if not journal.should_run(sample.id):
            continue
        if pipeline.prepare:
            pipeline.prepare()
        journal.start(sample.id)
        if pipeline.set_deadline:
            pipeline.set_deadline(time.monotonic() + config.budget_seconds)
        try:
            result = infer_one(sample, catalog, pipeline.transcriber, pipeline.planner, pipeline.factory, config)
        finally:
            if pipeline.set_deadline:
                pipeline.set_deadline(None)
        journal.finish(result)
    statuses = {sid: journal.done[sid]["status"] for sid in ids if sid in journal.done}
    lost = sorted(set(ids) & journal.lost)
    covered = not lost and len(statuses) == len(ids)
    partial = [sid for sid in ids if statuses.get(sid) != "ok"] if partial_rows and covered else []
    complete = covered and (partial_rows or all(s == "ok" for s in statuses.values()))
    if complete:
        def partial_log(sid):
            # Failed before its env existed (e.g. killed during ASR): its one env is created now, no calls.
            if journal.done[sid]["partial"] is None:
                env = pipeline.factory(sid)
                return {"tool_calls": env.get_tool_calls(), "state_hash": env.get_state_hash()}
            return journal.done[sid]["partial"]

        rows = [journal.done[sid]["row"] if sid not in partial else {"id": sid, **partial_log(sid)} for sid in ids]
        write_submission(predictions, rows, forbidden_root=forbidden_root)
    counts = {k: sum(v == k for v in statuses.values()) for k in ("ok", "timeout", "error")}
    soft_stops = sum("soft_stop" in journal.done[sid].get("trace", {}).get("events", []) for sid in statuses)
    return {"samples": len(ids), **counts, "lost": lost, "complete": complete, "partial_rows": partial,
            "soft_stops": soft_stops,
            "predictions": str(predictions) if complete else None,
            "seconds_this_invocation": round(time.perf_counter() - start, 3)}
