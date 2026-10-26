"""Pluggable synchronous agent. No model, hidden state access or gold replay."""
from __future__ import annotations

import copy
import math
import time
from typing import Callable

from .catalog import SYSTEM_TOOL, tools_for_sample
from .contracts import EnvironmentFactory, Observation, Planner, Request, Sample, ToolCall, Transcriber


def build_request(sample: Sample, transcriber: Transcriber) -> Request:
    history = []
    for turn in sample.history:
        if turn["role"] == "user":
            history.append({"role": "user", "text": transcriber.transcribe(turn["audio"])})
        else:
            history.append(copy.deepcopy(turn))
    text = transcriber.transcribe(sample.audio)
    return Request(sample.id, text, copy.deepcopy(sample.context), history)


def run_sample(sample: Sample, catalog: dict, transcriber: Transcriber, planner: Planner,
               env_factory: EnvironmentFactory, *, max_steps: int = 8,
               budget_seconds: float = 30.0, clock: Callable[[], float] = time.monotonic) -> dict:
    """One environment, ordered observations, SDK-owned output.

    Budget is cooperative: checks surround calls but cannot interrupt a hung model.
    Timeouts/step exhaustion raise; they are not converted to empty predictions.
    Plugin instances should be reset per sample if they carry conversation state.
    """
    if (not isinstance(max_steps, int) or isinstance(max_steps, bool) or max_steps <= 0
            or not math.isfinite(budget_seconds) or budget_seconds <= 0):
        raise ValueError("max_steps and budget_seconds must be positive and finite")
    deadline = clock() + budget_seconds

    def check_deadline():
        if clock() >= deadline:
            raise TimeoutError("sample exceeded cooperative time budget")

    check_deadline()
    tools = tools_for_sample(catalog, sample.context)
    allowed = {tool["name"] for tool in tools}
    request = build_request(sample, transcriber)
    check_deadline()
    env = env_factory(sample.id)
    observations: list[Observation] = []
    for _ in range(max_steps):
        check_deadline()
        decision = planner.next_call(copy.deepcopy(request), copy.deepcopy(tools),
                                     copy.deepcopy(observations))
        check_deadline()
        if decision is None:
            break
        if (not isinstance(decision, ToolCall) or decision.name not in allowed
                or not isinstance(decision.arguments, dict)):
            raise ValueError("planner must return an allowed ToolCall with object arguments")
        call = copy.deepcopy(decision)
        validation = env.validate(call.name, copy.deepcopy(call.arguments))
        check_deadline()
        if validation.get("ok") is not True:
            observations.append(Observation(call, copy.deepcopy(validation), False))
            continue
        result = env.call(call.name, copy.deepcopy(call.arguments))
        observations.append(Observation(call, copy.deepcopy(result), True))
        check_deadline()
        if call.name == SYSTEM_TOOL and result.get("ok") is True:
            break
    else:
        raise RuntimeError("planner step limit reached; sample not reported as complete")
    row = {"id": sample.id, "tool_calls": env.get_tool_calls(), "state_hash": env.get_state_hash()}
    check_deadline()
    return row
