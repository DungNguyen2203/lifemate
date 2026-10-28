"""Model text -> tool calls or explicit stop (P04 contract: Qwen `<tool_call>` blocks).

Revision 27/10/2026 (P13 run 1): Qwen's built-in tool header says "you may call one or more
functions", and on a two-action request it emitted two well-formed blocks in one turn. A turn may
now hold several blocks, executed in order by the planner; everything else stays an error.
"""
from __future__ import annotations

import json
import re

from .contracts import ToolCall

OPEN, CLOSE = "<tool_call>", "</tool_call>"
_BLOCK = re.compile(re.escape(OPEN) + r"(.*?)" + re.escape(CLOSE), re.S)


class DecisionDecodeError(ValueError):
    """Model output violates the contract. Never treated as a stop."""


def _no_duplicates(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise DecisionDecodeError("duplicate JSON keys")
    return dict(pairs)


def _no_constant(name):
    raise DecisionDecodeError(f"non-finite number {name}")


def _parse(body: str) -> ToolCall:
    if OPEN in body:
        raise DecisionDecodeError("nested <tool_call> tags")
    try:
        call = json.loads(body, object_pairs_hook=_no_duplicates, parse_constant=_no_constant)
    except json.JSONDecodeError as exc:
        raise DecisionDecodeError(f"invalid JSON: {exc.msg}") from None
    if not isinstance(call, dict) or set(call) != {"name", "arguments"}:
        raise DecisionDecodeError("call must be an object with exactly name and arguments")
    if not isinstance(call["name"], str) or not call["name"]:
        raise DecisionDecodeError("name must be a non-empty string")
    if not isinstance(call["arguments"], dict):
        raise DecisionDecodeError("arguments must be an object")
    return ToolCall(call["name"], call["arguments"])


def decode_decisions(text: str) -> list[ToolCall]:
    """Ordered calls of one model turn; [] means the model chose to stop."""
    if not isinstance(text, str) or not text.strip():
        raise DecisionDecodeError("empty model response")
    if text.count(OPEN) != text.count(CLOSE):
        raise DecisionDecodeError("unbalanced <tool_call> tags")
    if OPEN not in text:
        return []
    first = text.index(OPEN)
    rest = text[first:]
    blocks = _BLOCK.findall(rest)
    if _BLOCK.sub("", rest).strip() or len(blocks) != text.count(OPEN) or CLOSE in text[:first]:
        raise DecisionDecodeError("only whitespace may follow or separate <tool_call> blocks")
    return [_parse(body) for body in blocks]


def decode_decision(text: str) -> ToolCall | None:
    """Single-call view: one block or stop; several blocks are an error here."""
    calls = decode_decisions(text)
    if len(calls) > 1:
        raise DecisionDecodeError("expected at most one <tool_call> block")
    return calls[0] if calls else None
