"""Opt-in gold read-call supervision (#367); no inference or SDK access."""
from __future__ import annotations

if __package__:
    from .prepare_planner_data import _target
else:  # train_planner.py is also run directly as a script
    from prepare_planner_data import _target


def read_call_spans(target: str, calls: list[dict], tools: list[dict], *,
                    prefix: str = "", target_format: str = "json") -> list[tuple[int, int]]:
    """Character spans of complete read blocks, using the actual post-augmentation catalog.

    Validate against canonical serialization rather than searching tags in arbitrary arguments
    or rationale text. Multiple calls are separated by one newline; separators are unweighted.
    The caller handles stop targets separately (no call spans).
    """
    kinds = {t["name"]: t.get("kind") for t in tools}
    if len(kinds) != len(tools):
        raise ValueError("duplicate catalog tool names")
    blocks, spans, cursor = [], [], len(prefix)
    for call in calls:
        kind = kinds.get(call["name"])
        if kind not in ("read", "write", "meta"):
            raise ValueError(f"missing/unknown catalog kind for {call['name']}")
        block = _target(call, target_format)
        if kind == "read":
            spans.append((cursor, cursor + len(block)))
        blocks.append(block)
        cursor += len(block) + 1
    if target != prefix + "\n".join(blocks):
        raise ValueError("target does not match structured supervised calls")
    return spans


def tokenize_read_target(tokenizer, text: str, spans: list[tuple[int, int]], end: int):
    """Map full-target offsets to a bool mask; never retokenize or truncate fragments.

    A token crossing a read/non-read boundary cannot be faithfully weighted: fail, do not
    silently drop it or weight adjacent rationale/write text. Turn-end is always unweighted.
    Overlapping offsets from Unicode byte tokens are allowed; missing text/offsets are not.
    """
    if not getattr(tokenizer, "is_fast", False):
        raise ValueError("read loss requires a fast tokenizer with character offsets")
    previous_end = 0
    for start, stop in spans:
        if not 0 <= previous_end <= start < stop <= len(text):
            raise ValueError("invalid or overlapping read spans")
        previous_end = stop
    encoded = tokenizer(text, add_special_tokens=False, truncation=False, return_offsets_mapping=True)
    ids, offsets = encoded["input_ids"], encoded.get("offset_mapping")
    if not offsets or len(ids) != len(offsets):
        raise ValueError("missing target token offsets")
    mask, covered = [], 0
    for start, stop in offsets:
        if not 0 <= start < stop <= len(text) or start > covered or stop < covered:
            raise ValueError("incomplete or invalid target offsets (possible truncation)")
        overlaps = [(a, b) for a, b in spans if start < b and stop > a]
        if overlaps and not any(a <= start and stop <= b for a, b in overlaps):
            raise ValueError("token crosses read/non-read boundary")
        mask.append(bool(overlaps))
        covered = stop
    if covered != len(text):
        raise ValueError("truncated target offsets")
    return ids + [end], mask + [False]
