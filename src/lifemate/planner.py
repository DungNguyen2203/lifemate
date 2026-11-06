"""`Planner` protocol backed by the local LLM: P08 messages -> P09 generate -> P10 decode."""
from __future__ import annotations

from .catalog import SYSTEM_TOOL
from .context_builder import attach_rationales, build_messages, to_chat_tools
from .contracts import Observation, Request, ToolCall
from .decision_decoder import DecisionDecodeError, decode_decisions, split_thinking


class PlannerError(ValueError):
    """Model chose a tool that is not offered for this sample, or an invalid ask."""


# P30: an invalid turn is shown back to the model once more instead of failing the sample. Nothing
# reaches the SDK log (validate is not logged, and invalid turns never get to validate).
RETRY_NOTE = ("Lượt trước không hợp lệ: {error}. Hãy trả lời lại: gọi công cụ có trong danh sách "
              "bằng khối <tool_call> với JSON hợp lệ, hoặc trả lời ngắn bằng văn bản nếu đã xong.")
# #200: a thinking planner sometimes recalls a tool from training that this sample does not offer (fold
# train_1141, public think0 2/634), and the generic note let it pick the same one again: name what exists.
OFFERED_NOTE = " Chỉ được gọi các công cụ: {names}."


class UnavailableTool(PlannerError):
    """The model chose a tool name that is not offered for this sample."""


class OfflinePlanner:
    """No state across samples; within a sample, the rest of one model turn may be queued.

    A turn with several `<tool_call>` blocks (P13 run 1) is validated as a whole, then replayed
    one call per `next_call` without another generation. The queue is used only while the
    observations are exactly the calls we returned and each one succeeded (ok and not done=false);
    otherwise it is dropped and the model is asked again with the real results.
    A contract violation is retried `max_retries` times with the error as feedback (P30), then
    raises with the raw text for the journal. No silent decode repair.
    `queue_turns=False` (#359, queue OFF A/B) keeps only the first call of a turn, so every later call is
    generated after the model has seen the earlier results.
    """

    def __init__(self, llm, *, prompt_version: str = "v1", max_retries: int = 0, think_max_step: int | None = None,
                 queue_turns: bool = True):
        if not isinstance(max_retries, int) or max_retries < 0:
            raise ValueError("max_retries must be a non-negative integer")
        if think_max_step is not None and (not isinstance(think_max_step, int) or think_max_step < 0):
            raise ValueError("think_max_step must be None or a non-negative integer")
        # #177: with a limit, only steps <= think_max_step are rendered with enable_thinking and each step's
        # rationale is kept as reasoning_content of its turn, so later prompts equal what training packed.
        # None keeps the config's template kwargs for every step and drops rationales (as before).
        self.think_max_step = think_max_step
        self._rationales: dict[tuple, str] = {}
        self.llm = llm
        self.prompt_version, self.max_retries = prompt_version, max_retries
        self.queue_turns = queue_turns
        self.generations = 0
        self.retries = 0
        self._queue: list[ToolCall] = []
        # (sample_id, len(observations) expected next, last tool name). The name, not the whole call:
        # the agent may normalize arguments (P30 arg_normalizer) before executing our decision.
        self._key: tuple | None = None
        self._sample: str | None = None  # Baseline v2 R1: KV prefix cache never crosses samples

    def next_call(self, request: Request, tools: list[dict],
                  observations: list[Observation]) -> ToolCall | None:
        if (self._queue and observations and _succeeded(observations[-1])
                and self._key == (request.sample_id, len(observations), observations[-1].call.name)):
            return self._emit(request, observations)
        self._queue = []
        if request.sample_id != self._sample:
            self._sample = request.sample_id
            self._rationales = {}
            reset = getattr(self.llm, "reset_cache", None)
            if reset:
                reset()
        messages = build_messages(request, observations, self.prompt_version)
        chat_tools = to_chat_tools(tools, self.prompt_version)
        offered = {tool["name"]: tool for tool in tools}
        step, generate_kwargs = len(observations), {}
        if self.think_max_step is not None:
            attach_rationales(messages, [self._rationales.get((request.sample_id, i)) for i in range(step)])
            generate_kwargs["template_kwargs"] = {"enable_thinking": step <= self.think_max_step}
        for attempt in range(self.max_retries + 1):
            text = self.llm.generate(messages, chat_tools, **generate_kwargs)
            self.generations += 1
            try:
                calls = _checked(decode_decisions(text), offered)
                break
            except (DecisionDecodeError, PlannerError) as exc:
                if attempt == self.max_retries:
                    if isinstance(exc, DecisionDecodeError):
                        raise DecisionDecodeError(f"{exc}; model text: {text[:400]!r}") from None
                    raise
                self.retries += 1
                note = RETRY_NOTE.format(error=exc)
                if isinstance(exc, UnavailableTool):
                    note += OFFERED_NOTE.format(names=", ".join(offered))
                messages = messages + [{"role": "assistant", "content": text}, {"role": "user", "content": note}]
        rationale = split_thinking(text)[0]
        if self.think_max_step is not None and rationale:
            self._rationales[(request.sample_id, step)] = rationale
        self._queue = calls if self.queue_turns else calls[:1]
        return self._emit(request, observations) if calls else None

    def rationales(self, sample_id: str) -> dict[int, str]:
        """{step: rationale} kept for this sample (only with think_max_step); v5 T3 turns verified ones into SFT data."""
        return {step: text for (sid, step), text in self._rationales.items() if sid == sample_id}

    def _emit(self, request: Request, observations: list[Observation]) -> ToolCall:
        decision = self._queue.pop(0)
        self._key = (request.sample_id, len(observations) + 1, decision.name)
        return decision


def _checked(calls: list[ToolCall], offered: dict) -> list[ToolCall]:
    for decision in calls:  # whole turn checked before the first call has side effects
        if decision.name not in offered:
            raise UnavailableTool(f"model chose {decision.name!r}, not available for this sample")
        if decision.name == SYSTEM_TOOL:
            _check_ask(decision.arguments, offered)
    return calls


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
