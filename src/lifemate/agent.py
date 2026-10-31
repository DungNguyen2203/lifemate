"""Pluggable synchronous agent. No model, hidden state access or gold replay."""
from __future__ import annotations

import copy
import json
import re
import math
import time
from typing import Callable

from .arg_normalizer import normalize_arguments, snap_query, snap_values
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


def _id_sources(request: Request, observations: list[Observation]) -> str:
    """Text an x-ref value may come from: executed results of this sample and the history's
    assistant calls/results (never rejected observations, whose text the rails write themselves)."""
    seen = [o.result for o in observations if o.executed]
    seen += [part for turn in request.history if turn.get("role") == "assistant"
             for part in (turn.get("tool_calls", []), turn.get("tool_results", []))]
    return json.dumps(seen, ensure_ascii=False)


def _rail_veto(call: ToolCall, tool: dict, key: tuple, request: Request, observations: list[Observation],
               done_false: set) -> str | None:
    """Baseline v2 R6: invariant checks before the SDK. Train gold takes 1277/1278 x-ref IDs from a
    tool result; a write the SDK answered with done=false is never repeated identically."""
    if key in done_false:
        return "Lệnh trước giống hệt đã không thực hiện được (done=false); kiểm tra lại ID hoặc dùng công cụ khác"
    properties = tool.get("parameters", {}).get("properties", {})
    sources = None
    for name, value in call.arguments.items():
        spec = properties.get(name, {})
        items = spec.get("items") if isinstance(spec.get("items"), dict) else {}
        if "x-ref" not in spec and "x-ref" not in items:
            continue
        for item in (value if isinstance(value, list) else [value]):
            if isinstance(item, dict):  # e.g. [{"id": ..., "quantity": ...}]: check the id-like strings
                item = item.get("id")
            if isinstance(item, bool) or not isinstance(item, (str, int)):
                continue
            sources = _id_sources(request, observations) if sources is None else sources
            if not _appears(item, sources):
                return f"ID {item} chưa xuất hiện trong kết quả nào; hãy tra cứu bằng công cụ đọc phù hợp"
    return None


def _appears(value, sources: str) -> bool:
    """A string ID appears quoted; an integer ID appears as a whole JSON number (12 is not in 123)."""
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False) in sources
    return re.search(rf"(?<![\w.]){value}(?![\w.])", sources) is not None


def _key(call: ToolCall) -> tuple:
    return call.name, json.dumps(call.arguments, sort_keys=True, ensure_ascii=False)


def run_sample(sample: Sample, catalog: dict, transcriber: Transcriber, planner: Planner,
               env_factory: EnvironmentFactory, *, max_steps: int = 8,
               budget_seconds: float = 30.0, clock: Callable[[], float] = time.monotonic,
               soft_reserve_seconds: float = 0.0, normalize_args: bool = True, rails: bool = False,
               snap_queries: bool = False, value_snaps=(),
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
    - `rails` (Baseline v2 R6): an x-ref ID with no source, or a repeat of a write answered
      done=false, becomes a rejected observation without any SDK call; the planner chooses again.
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
    vetoed: set[tuple] = set()  # rail vetoes: a repeat goes to validate instead of stopping
    done_false: set[tuple] = set()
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
            if snap_queries:  # v2.1 #4
                snapped = snap_query(allowed[call.name], arguments, request.text)
                if snapped != arguments:
                    events.append("query_snapped")
                    arguments = snapped
            if value_snaps:  # R1 (31/10 audit): dates, interval minutes, folded free text, spoken emails
                arguments, fired = snap_values(
                    allowed[call.name], arguments, utterance=request.text,
                    texts=[t["text"] for t in reversed(request.history) if t.get("role") == "user" and t.get("text")],
                    sources=_id_sources(request, observations), current_time=sample.context.get("current_time"),
                    enabled=value_snaps)
                events.extend(fired)
            if arguments != call.arguments:
                events.append("normalized")
                call = ToolCall(call.name, arguments)
        key = _key(call)
        if key in rejected:
            events.append("repeated_rejection_stop")
            break
        # the model insisted after the rail's feedback: let the SDK decide, unless the SDK already answered done=false
        overridden = key in vetoed and key not in done_false
        if key in reads:
            events.append("cached_read")
            observations.append(Observation(call, copy.deepcopy(reads[key]), True))
            wasted += 1
            if wasted >= 2:
                events.append("wasted_steps_stop")
                break
            continue
        veto = rails and not overridden and _rail_veto(call, allowed[call.name], key, request, observations, done_false)
        if overridden:
            events.append("rail_override")
        if veto:
            events.append("rail_veto")
            (rejected if key in done_false else vetoed).add(key)  # a done=false repeat never goes through
            observations.append(Observation(call, {"ok": False, "error": veto}, False))
            continue
        validation = env.validate(call.name, copy.deepcopy(call.arguments))
        check_deadline()
        if validation.get("ok") is not True:
            events.append("validate_rejected")
            rejected.add(key)
            observations.append(Observation(call, copy.deepcopy(validation), False))
            continue
        result = env.call(call.name, copy.deepcopy(call.arguments))
        observations.append(Observation(call, copy.deepcopy(result), True))
        if allowed[call.name].get("kind") == "read":
            reads[key] = copy.deepcopy(result)
        else:
            reads.clear()
            if result.get("done") is False:
                events.append("done_false")
                done_false.add(key)
        check_deadline()
        if call.name == SYSTEM_TOOL and result.get("ok") is True:
            break
    else:
        raise RuntimeError("planner step limit reached; sample not reported as complete")
    row = {"id": sample.id, "tool_calls": env.get_tool_calls(), "state_hash": env.get_state_hash()}
    check_deadline()
    return row
