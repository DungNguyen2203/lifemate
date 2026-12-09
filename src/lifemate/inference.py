"""One sample end-to-end via `run_sample`, keeping the real SDK log/hash even when it fails."""
from __future__ import annotations

import math
import time
from dataclasses import dataclass

from .agent import run_sample

OFFICIAL_BUDGET_SECONDS = 30.0


@dataclass(frozen=True)
class InferenceConfig:
    max_steps: int = 8
    # Official limit is 30s on the organizers' A30. Local CPU runs pass a longer budget and
    # must report it as a local-only deviation.
    budget_seconds: float = OFFICIAL_BUDGET_SECONDS
    # P30: stop planning (keep what the SDK logged) when less than this is left, rather than being
    # killed at the hard deadline; 0 disables. One LLM turn measured p50 1.5s / max 5.3s (P20.a).
    soft_reserve_seconds: float = 0.0
    # Baseline v2 R6: x-ref source and done=false rails (agent.run_sample); `lifemate infer` turns them on.
    rails: bool = False
    # v2.1 #4: snap a read tool's `query` to the user's own words (llm config key `snap_queries`)
    snap_queries: bool = False
    # R1 (31/10 audit): arg_normalizer.snap_values names to enable (llm config key `value_snaps`, a list)
    value_snaps: tuple = ()  # sorted names; a tuple so the run fingerprint stays JSON

    def __post_init__(self):
        if (not isinstance(self.max_steps, int) or isinstance(self.max_steps, bool) or self.max_steps <= 0
                or not math.isfinite(self.budget_seconds) or self.budget_seconds <= 0):
            raise ValueError("max_steps and budget_seconds must be positive and finite")
        if not math.isfinite(self.soft_reserve_seconds) or not 0 <= self.soft_reserve_seconds < self.budget_seconds:
            raise ValueError("soft_reserve_seconds must be in [0, budget_seconds)")


class _Recorder:
    """Pass-through wrappers that keep an audit trace and time spent per component."""

    def __init__(self, transcriber, planner):
        self.transcriber, self.planner = transcriber, planner
        self.decisions, self.asr_seconds, self.llm_seconds = [], 0.0, []
        self.request_text = None
        if hasattr(transcriber, "transcribe_sample"):
            self.transcribe_sample = self._transcribe_sample

    def _transcribe_sample(self, audio, history_audio, history, profile=None):
        start = time.perf_counter()
        try:
            return self.transcriber.transcribe_sample(audio, history_audio, history, profile)
        finally:
            self.asr_seconds += time.perf_counter() - start

    def transcribe(self, audio):
        start = time.perf_counter()
        try:
            return self.transcriber.transcribe(audio)
        finally:
            self.asr_seconds += time.perf_counter() - start

    def next_call(self, request, tools, observations):
        self.request_text = request.text
        start = time.perf_counter()
        try:
            decision = self.planner.next_call(request, tools, observations)
        finally:
            self.llm_seconds.append(round(time.perf_counter() - start, 3))
        self.decisions.append(None if decision is None else {"name": decision.name, "arguments": decision.arguments})
        return decision


def infer_one(sample, catalog, transcriber, planner, factory, config: InferenceConfig) -> dict:
    """Return {"status": ok|timeout|error, "row"? , "partial", "error"?, "trace", "seconds"}.

    Exactly one environment is created (by `run_sample`); on failure its real calls/hash are kept
    under "partial" and are NOT presented as a prediction row.
    """
    envs = []

    def holding_factory(sample_id):
        envs.append(factory(sample_id))
        return envs[-1]

    recorder = _Recorder(transcriber, planner)
    events: list[str] = []
    start = time.perf_counter()
    result: dict = {"id": sample.id}
    try:
        result["row"] = run_sample(sample, catalog, recorder, recorder, holding_factory,
                                   max_steps=config.max_steps, budget_seconds=config.budget_seconds,
                                   soft_reserve_seconds=config.soft_reserve_seconds, rails=config.rails, snap_queries=config.snap_queries, value_snaps=config.value_snaps,
                                   events=events)
        result["status"] = "ok"
    except TimeoutError as exc:
        result.update(status="timeout", error=str(exc))
    except Exception as exc:  # recorded per sample; the batch decides what to do next
        result.update(status="error", error=f"{type(exc).__name__}: {exc}")
    if result["status"] != "ok":
        result["partial"] = ({"tool_calls": envs[0].get_tool_calls(), "state_hash": envs[0].get_state_hash()}
                             if envs else None)
    result["seconds"] = round(time.perf_counter() - start, 3)
    result["trace"] = {"request_text": recorder.request_text, "decisions": recorder.decisions,
                       "asr_seconds": round(recorder.asr_seconds, 3), "llm_step_seconds": recorder.llm_seconds,
                       "events": events}
    rationales = getattr(planner, "rationales", None)
    if rationales and (kept := rationales(sample.id)):
        result["trace"]["rationales"] = {str(step): text for step, text in sorted(kept.items())}
    return result
