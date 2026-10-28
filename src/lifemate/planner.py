"""`Planner` protocol backed by the local LLM: P08 messages -> P09 generate -> P10 decode."""
from __future__ import annotations

from .catalog import SYSTEM_TOOL
from .context_builder import build_messages, to_chat_tools
from .contracts import Observation, Request, ToolCall
from .decision_decoder import DecisionDecodeError, decode_decisions


class PlannerError(ValueError):
    """Model chose a tool that is not offered for this sample, or an invalid ask."""


class OfflinePlanner:
    """No state across samples; within a sample, the rest of one model turn may be queued.

    A turn with several `<tool_call>` blocks (P13 run 1) is validated as a whole, then replayed
    one call per `next_call` without another generation. The queue is used only while the
    observations are exactly the calls we returned and each one succeeded (ok and not done=false);
    otherwise it is dropped and the model is asked again with the real results.
    No decode repair: a contract violation raises with the raw text for the journal.
    """

    def __init__(self, llm):
        self.llm = llm
        self.generations = 0
        self._queue: list[ToolCall] = []
        self._key: tuple | None = None  # (sample_id, len(observations) expected next, last call)

    def next_call(self, request: Request, tools: list[dict],
                  observations: list[Observation]) -> ToolCall | None:
        if (self._queue and observations and _succeeded(observations[-1])
                and self._key == (request.sample_id, len(observations), observations[-1].call)):
            return self._emit(request, observations)
        self._queue = []
        text = self.llm.generate(build_messages(request, observations), to_chat_tools(tools))
        self.generations += 1
        try:
            calls = decode_decisions(text)
        except DecisionDecodeError as exc:
            raise DecisionDecodeError(f"{exc}; model text: {text[:400]!r}") from None
        offered = {tool["name"]: tool for tool in tools}
        for decision in calls:  # whole turn checked before the first call has side effects
            if decision.name not in offered:
                raise PlannerError(f"model chose {decision.name!r}, not available for this sample")
            if decision.name == SYSTEM_TOOL:
                _check_ask(decision.arguments, offered)
        self._queue = calls
        return self._emit(request, observations) if calls else None

    def _emit(self, request: Request, observations: list[Observation]) -> ToolCall:
        decision = self._queue.pop(0)
        self._key = (request.sample_id, len(observations) + 1, decision)
        return decision


def _succeeded(observation: Observation) -> bool:
    result = observation.result
    return observation.executed and result.get("ok") is True and result.get("done") is not False


def _check_ask(arguments: dict, offered: dict) -> None:
    """Train gold (217/217): asks name an offered tool and only its real parameter names."""
    target, params = arguments.get("tool_name"), arguments.get("params")
    if target == SYSTEM_TOOL or target not in offered:
        raise PlannerError(f"sys.ask_missing_info about unavailable tool {target!r}")
    known = offered[target]["parameters"].get("properties", {})
    if not isinstance(params, list) or not params or not all(p in known for p in params):
        raise PlannerError(f"sys.ask_missing_info params must be real parameters of {target}")
