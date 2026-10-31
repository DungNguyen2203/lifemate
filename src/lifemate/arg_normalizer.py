"""Deterministic, schema-driven cleanup of planner arguments before `env.validate` (P30).

Uses only inference inputs: the offered tool schema and `context.current_time`. Never gold.
Train gold (28/10/2026 count): every date-time is `YYYY-MM-DDTHH:MM:SS+07:00`, dates are
`YYYY-MM-DD`, `format: time` is `HH:MM`, phone numbers are bare digits. The SDK hash does not
canonicalize these strings, so a short form (`15:00`, no offset) loses both the match and the hash.
The SDK validator does not reject unknown or empty keys either; they are logged and break the
call's key set, so they are dropped here.
R5 (#82): numbers and times said in words go through `vi_itn` (L1 step 1); ambiguous ones stay.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta, timezone

from .vi_itn import parse_vi_number, resolve_vi_time

EMPTY = (None, "", [], {})
_DATETIME = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})[T ](\d{1,2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?\s*"
                       r"(Z|[+-]\d{2}:?\d{2})?$")
_DATE = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$")
_TIME = re.compile(r"^(\d{1,2})[:h](\d{2})(?::(\d{2}))?$")
_PHONE_SEPARATORS = re.compile(r"[\s.\-()]")
_INTEGER = re.compile(r"^[+-]?\d+$")
_NUMBER = re.compile(r"^[+-]?(\d+([.,]\d+)?|[.,]\d+)$")


def context_timezone(current_time: str | None):
    """The sample's UTC offset from `context.current_time`, or None if it carries none."""
    try:
        return datetime.fromisoformat(current_time).tzinfo
    except (TypeError, ValueError):
        return None


def _offset(text: str):
    if text == "Z":
        return timezone.utc
    sign = 1 if text[0] == "+" else -1
    digits = text[1:].replace(":", "")
    return timezone(sign * timedelta(hours=int(digits[:2]), minutes=int(digits[2:])))


def _datetime(value: str, tz):
    match = _DATETIME.match(value.strip())
    if not match:
        return None
    year, month, day, hour, minute, second, offset = match.groups()
    try:
        moment = datetime(int(year), int(month), int(day), int(hour), int(minute), int(second or 0))
    except ValueError:
        return None
    if offset:
        moment = moment.replace(tzinfo=_offset(offset))
        if tz is not None:
            moment = moment.astimezone(tz)
    elif tz is not None:
        moment = moment.replace(tzinfo=tz)
    return moment


def _string(value: str, spec: dict, tz, now: datetime | None = None) -> str:
    fmt = spec.get("format")
    stripped = value.strip()
    moment = _datetime(stripped, tz)
    if moment is None and now is not None and fmt in ("date-time", "date", "time"):
        moment = resolve_vi_time(stripped, now)  # R5: "tám giờ tối mai"
    if fmt == "date":
        if moment is not None:
            return moment.date().isoformat()
        match = _DATE.match(stripped)
        if match:
            try:
                return date(*map(int, match.groups())).isoformat()
            except ValueError:
                return stripped
        return stripped
    if fmt == "time":
        if moment is not None:
            return moment.strftime("%H:%M")
        match = _TIME.match(stripped)
        if match and int(match.group(1)) < 24 and int(match.group(2)) < 60 and match.group(3) in (None, "00"):
            return f"{int(match.group(1)):02d}:{match.group(2)}"
        return stripped
    if moment is not None and (fmt == "date-time" or tz is not None):
        return moment.isoformat(timespec="seconds")
    match = _DATE.match(stripped)
    if match:
        try:
            return date(*map(int, match.groups())).isoformat()
        except ValueError:
            return stripped
    return stripped


def _phone(name: str, value: str) -> str:
    if "phone" not in name.lower():
        return value
    compact = _PHONE_SEPARATORS.sub("", value)
    return compact if re.fullmatch(r"\+?\d{3,}", compact) else value


def _value(name: str, value, spec: dict, tz, now=None):
    kind = spec.get("type")
    if isinstance(value, str):
        if kind == "integer" and _INTEGER.match(value.strip()):
            return int(value.strip())
        if kind == "number" and _NUMBER.match(value.strip()):
            number = float(value.strip().replace(",", "."))
            return int(number) if number.is_integer() else number
        if kind in ("integer", "number"):
            spoken = parse_vi_number(value)
            if spoken is not None:
                return spoken
        if kind == "boolean" and value.strip().lower() in ("true", "false"):
            return value.strip().lower() == "true"
        if kind == "array":
            return [_value(name, value, spec.get("items") or {}, tz, now)]
        if spec.get("x-match") != "fuzzy":
            value = _phone(name, _string(value, spec, tz, now))
        enum = spec.get("enum")
        if enum and value not in enum:
            folded = [item for item in enum if isinstance(item, str) and item.casefold() == value.strip().casefold()]
            if len(folded) == 1:
                return folded[0]
        return value
    if kind == "integer" and isinstance(value, float) and value.is_integer():
        return int(value)
    if kind == "array" and isinstance(value, list):
        items = spec.get("items") or {}
        return [_value(name, item, items, tz, now) for item in value]
    return value


SNAP_MIN_F1 = 0.8


def _words(text: str) -> list[str]:
    return re.findall(r"\w+", text)


def _f1(a: list[str], b: list[str]) -> float:
    common = sum(min(a.count(w), b.count(w)) for w in set(a))
    if not common:
        return 0.0
    precision, recall = common / len(b), common / len(a)
    return 2 * precision * recall / (precision + recall)


def snap_query(tool: dict, arguments: dict, utterance: str) -> dict:
    """v2.1 #4 (L4): gold search queries are the user's own words (256/279 train reads), and `query`
    is not fuzzy in either catalog, so one changed word loses the call. A read tool's `query` that is
    not already a span of the utterance is replaced by the utterance span with the highest token F1,
    when that F1 is >= 0.8. On train gold this changes 7/279 queries (2.5%). Never raises."""
    if tool.get("kind") != "read" or not isinstance(arguments, dict) or not utterance:
        return arguments
    query = arguments.get("query")
    spec = ((tool.get("parameters") or {}).get("properties") or {}).get("query", {})
    if not isinstance(query, str) or not query.strip() or spec.get("x-match") or spec.get("enum") or spec.get("format"):
        return arguments
    target = [w.lower() for w in _words(query)]
    original = _words(utterance)
    lowered = [w.lower() for w in original]
    if not target or f" {' '.join(target)} " in f" {' '.join(lowered)} ":
        return arguments  # already the user's words; case is left alone (case-sensitive snapping would
        # change 38/279 train gold queries, whose casing often differs from the transcript)
    best, span = 0.0, None
    for i in range(len(lowered)):
        for j in range(i + 1, min(len(lowered), i + len(target) + 3) + 1):
            score = _f1(target, lowered[i:j])
            if score > best:
                best, span = score, (i, j)
    if span is None or best < SNAP_MIN_F1:
        return arguments
    return {**arguments, "query": " ".join(original[span[0]:span[1]])}


def normalize_arguments(tool: dict, arguments: dict, current_time: str | None = None) -> dict:
    """Return a cleaned copy; never raises (anything unrecognized is passed through unchanged)."""
    if not isinstance(arguments, dict):
        return arguments
    properties = (tool.get("parameters") or {}).get("properties") or {}
    tz = context_timezone(current_time)
    try:
        now = datetime.fromisoformat(current_time) if tz is not None else None
    except (TypeError, ValueError):
        now = None
    cleaned = {}
    for name, value in arguments.items():
        if name not in properties or value in EMPTY:
            continue  # unknown keys and empty values are never in gold; validate would log them
        cleaned[name] = _value(name, value, properties[name], tz, now)
    return cleaned
