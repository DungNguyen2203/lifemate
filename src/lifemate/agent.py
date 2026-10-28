"""Pluggable synchronous agent. No model, hidden state access or gold replay."""
from __future__ import annotations

import copy
import json
import math
import time
from typing import Callable

from .arg_normalizer import normalize_arguments
from .catalog import SYSTEM_TOOL, tools_for_sample
from .contracts import EnvironmentFactory, Observation, Planner, Request, Sample, ToolCall, Transcriber


def build_request(sample: Sample, transcriber: Transcriber) -> Request:
    whole = getattr(transcriber, "transcribe_sample", None)
    if whole is not None:  # P30: one batched call per sample (OfflineTranscriber.transcribe_sample)
        user_audio = [turn["audio"] for turn in sample.history if turn["role"] == "user"]
        context = [copy.deepcopy(turn) for turn in sample.history if turn["role"] != "user"]
        earlier, text = whole(sample.audio, user_audio, context, copy.deepcopy(sample.context.get("user_profile")))
        if len(earlier) != len(user_audio):
            raise ValueError("transcriber returned the wrong number of history transcripts")
        texts = iter(earlier)
        history = [{"role": "user", "text": next(texts)} if turn["role"] == "user" else copy.deepcopy(turn)
                   for turn in sample.history]
        return Request(sample.id, text, copy.deepcopy(sample.context), history)
    history = []
    for turn in sample.history:
        if turn["role"] == "user":
            history.append({"role": "user", "text": transcriber.transcribe(turn["audio"])})
        else:
            history.append(copy.deepcopy(turn))
    text = transcriber.transcribe(sample.audio)
    return Request(sample.id, text, copy.deepcopy(sample.context), history)


def _key(call: ToolCall) -> tuple:
    return call.name, json.dumps(call.arguments, sort_keys=True, ensure_ascii=False)


def run_sample(sample: Sample, catalog: dict, transcriber: Transcriber, planner: Planner,
               env_factory: EnvironmentFactory, *, max_steps: int = 8,
               budget_seconds: float = 30.0, clock: Callable[[], float] = time.monotonic,
               soft_reserve_seconds: float = 0.0, normalize_args: bool = True,
               events: list | None = None) -> dict:
    """One environment, ordered observations, SDK-owned output.

    Budget is cooperative: checks surround calls but cannot interrupt a hung model.
    Timeouts/step exhaustion raise; they are not converted to empty predictions.
    Plugin instances should be reset per sample if they carry conversation state.

    P30 guards (each recorded in `events`), all decided from inference inputs only:
    - `soft_reserve_seconds`: no new planner step when less than this is left; the sample stops
      with what the SDK has logged instead of being killed (a kill forces a model reload).
    - `normalize_args`: schema-driven argument cleanup before validate (`arg_normalizer`).
    - a read call identical to an earlier one, with no write executed since, is answered from the
      earlier observation and not sent to the SDK again (it would only lower precision).
    - an identical call rejected twice, or two wasted steps, stops the sample.
    """
    if (not isinstance(max_steps, int) or isinstance(max_steps, bool) or max_steps <= 0
            or not math.isfinite(budget_seconds) or budget_seconds <= 0
            or not math.isfinite(soft_reserve_seconds) or not 0 <= soft_reserve_seconds < budget_seconds):
        raise ValueError("max_steps and budget_seconds must be positive and finite, soft reserve below budget")
    events = [] if events is None else events
    deadline = clock() + budget_seconds

    def check_deadline():
        if clock() >= deadline:
            raise TimeoutError("sample exceeded cooperative time budget")

    check_deadline()
    tools = tools_for_sample(catalog, sample.context)
    allowed = {tool["name"]: tool for tool in tools}
    request = build_request(sample, transcriber)
    check_deadline()
    env = env_factory(sample.id)
    observations: list[Observation] = []
    reads: dict[tuple, dict] = {}  # identical read -> earlier result, until a write executes
    rejected: set[tuple] = set()
    wasted = 0
    for _ in range(max_steps):
        check_deadline()
        if soft_reserve_seconds and deadline - clock() < soft_reserve_seconds:
            events.append("soft_stop")
            break
        decision = planner.next_call(copy.deepcopy(request), copy.deepcopy(tools),
                                     copy.deepcopy(observations))
        check_deadline()
        if decision is None:
            break
        if (not isinstance(decision, ToolCall) or decision.name not in allowed
                or not isinstance(decision.arguments, dict)):
            raise ValueError("planner must return an allowed ToolCall with object arguments")
        call = copy.deepcopy(decision)
        if normalize_args:
            arguments = normalize_arguments(allowed[call.name], call.arguments, sample.context.get("current_time"))
            if arguments != call.arguments:
                events.append("normalized")
                call = ToolCall(call.name, arguments)
        key = _key(call)
        if key in rejected:
            events.append("repeated_rejection_stop")
            break
        if key in reads:
            events.append("cached_read")
            observations.append(Observation(call, copy.deepcopy(reads[key]), True))
            wasted += 1
            if wasted >= 2:
                events.append("wasted_steps_stop")
                break
            continue
        validation = env.validate(call.name, copy.deepcopy(call.arguments))
        check_deadline()
        if validation.get("ok") is not True:
            rejected.add(key)
            observations.append(Observation(call, copy.deepcopy(validation), False))
            continue
        result = env.call(call.name, copy.deepcopy(call.arguments))
        observations.append(Observation(call, copy.deepcopy(result), True))
        if allowed[call.name].get("kind") == "read":
            reads[key] = copy.deepcopy(result)
        else:
            reads.clear()
        check_deadline()
        if call.name == SYSTEM_TOOL and result.get("ok") is True:
            break
    else:
        raise RuntimeError("planner step limit reached; sample not reported as complete")
    row = {"id": sample.id, "tool_calls": env.get_tool_calls(), "state_hash": env.get_state_hash()}
    check_deadline()
    return row
