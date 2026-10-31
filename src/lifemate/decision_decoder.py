"""Model text -> tool calls or explicit stop (P04 contract: Qwen `<tool_call>` blocks; JSON body,
or the <function=...> body of Qwen3.5-family templates, #33).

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


_FUNCTION = re.compile(r"\s*<function=([^>\s]+)>(.*)</function>\s*", re.S)
_PARAMETER = re.compile(r"\s*<parameter=([^>\s]+)>\n?(.*?)\n?</parameter>", re.S)


def _parse_function(body: str) -> ToolCall:
    """Qwen3.5 / Qwen3-Coder native format (#33): <function=NAME> then <parameter=KEY>VALUE</parameter>
    blocks. Objects/arrays are JSON; scalars stay strings and are typed by the schema-driven
    `arg_normalizer`, as for JSON calls. Anything else inside the function block is an error."""
    match = _FUNCTION.fullmatch(body)
    if not match:
        raise DecisionDecodeError("malformed <function=...> block")
    name, inner = match.groups()
    arguments, end = {}, 0
    for param in _PARAMETER.finditer(inner):
        if inner[end:param.start()].strip():
            raise DecisionDecodeError("text between <parameter> blocks")
        key, value = param.groups()
        if key in arguments:
            raise DecisionDecodeError("duplicate parameter")
        if value.strip()[:1] in ("[", "{"):
            try:
                value = json.loads(value, object_pairs_hook=_no_duplicates, parse_constant=_no_constant)
            except json.JSONDecodeError as exc:
                raise DecisionDecodeError(f"invalid JSON parameter: {exc.msg}") from None
        arguments[key] = value
        end = param.end()
    if inner[end:].strip():
        raise DecisionDecodeError("text after <parameter> blocks")
    return ToolCall(name, arguments)


def _parse(body: str) -> ToolCall:
    if OPEN in body:
        raise DecisionDecodeError("nested <tool_call> tags")
    if body.lstrip().startswith("<function="):
        return _parse_function(body)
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


def _unclosed_tail(text: str) -> tuple[str, list[ToolCall]]:
    """P30: generation cut at max_new_tokens leaves the last block unclosed. Keep it if its JSON is
    complete; otherwise drop it when complete blocks precede it. Anything else stays an error."""
    if text.count(OPEN) != text.count(CLOSE) + 1 or text.rfind(OPEN) < text.rfind(CLOSE):
        raise DecisionDecodeError("unbalanced <tool_call> tags")
    head, tail = text[:text.rfind(OPEN)], text[text.rfind(OPEN) + len(OPEN):]
    try:
        return head, [_parse(tail)]
    except DecisionDecodeError:
        if OPEN not in head:
            raise DecisionDecodeError("unbalanced <tool_call> tags") from None
        return head, []

THINK_CLOSE = "</think>"


def split_thinking(text):
    """#177: (rationale, rest) of a turn generated after a <think> prompt: the text before the last </think>,
    whitespace-trimmed like the chat template renders it; (None, text) when the turn never closed a think."""
    if isinstance(text, str) and THINK_CLOSE in text:
        head, tail = text.rsplit(THINK_CLOSE, 1)
        return head.split("<think>")[-1].strip(), tail
    return None, text


def decode_decisions(text: str) -> list[ToolCall]:
    """Ordered calls of one model turn; [] means the model chose to stop. With thinking on (#148) the
    prompt ends with <think>, so the turn starts with a rationale; everything up to </think> is dropped."""
    text = split_thinking(text)[1]
    if not isinstance(text, str) or not text.strip():
        raise DecisionDecodeError("empty model response")
    if text.count(OPEN) != text.count(CLOSE):
        head, tail = _unclosed_tail(text)
        return decode_decisions(head) + tail if OPEN in head else _leading_text_only(head) + tail
    if OPEN not in text:
        return []
    first = text.index(OPEN)
    rest = text[first:]
    blocks = _BLOCK.findall(rest)
    if _BLOCK.sub("", rest).strip() or len(blocks) != text.count(OPEN) or CLOSE in text[:first]:
        raise DecisionDecodeError("only whitespace may follow or separate <tool_call> blocks")
    return [_parse(body) for body in blocks]


def _leading_text_only(head: str) -> list[ToolCall]:
    if CLOSE in head:
        raise DecisionDecodeError("unbalanced <tool_call> tags")
    return []


def decode_decision(text: str) -> ToolCall | None:
    """Single-call view: one block or stop; several blocks are an error here."""
    calls = decode_decisions(text)
    if len(calls) > 1:
        raise DecisionDecodeError("expected at most one <tool_call> block")
    return calls[0] if calls else None
