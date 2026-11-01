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

import json
import re
from datetime import date, datetime, timedelta, timezone

from .vi_itn import explicit_days, find_spoken_emails, find_vi_times, interval_minutes, parse_vi_number, resolve_vi_time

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


VALUE_SNAPS = frozenset({"date", "minutes", "free_text", "email", "clock"})
# "sáu giờ chiều hôm trước": the clock belongs to a day counted from another day, not from today
_RELATIVE_DAY = re.compile(r"(?<!\w)(?:hôm|ngày|bữa)\s+(?:trước|sau|đó|ấy|nớ)(?!\w)|(?<!\w)trước\s+đó(?!\w)", re.IGNORECASE)
_EMAIL_PARAMS = ("to", "cc", "bcc", "email")


def _snap_dates(tool: dict, args: dict, utterance: str, current_time: str | None, events: list) -> dict:
    """A write's ISO datetime whose clock equals a time the utterance names but whose day differs is moved
    to that day (the v3 hint already says it; the planner still writes 7/10 for "thứ ba tuần sau" on 1/10).
    Other datetimes of the call on the same wrong day (e.g. `end`) move with it. Only when the utterance
    names exactly one calendar day ("mai với thứ bảy" or "chủ nhật, mười một tháng mười" -> 2 days: skip)."""
    tz = context_timezone(current_time)
    if tool.get("kind") != "write" or tz is None:
        return args
    now = datetime.fromisoformat(current_time)
    if len(explicit_days(utterance, now)) != 1 or _RELATIVE_DAY.search(utterance):
        return args
    said = [t for t in find_vi_times(utterance, now) if t is not None]
    moments = {k: _datetime(v, tz) for k, v in args.items() if isinstance(v, str)}
    shift = None
    for key, moment in moments.items():
        if moment is None:
            continue
        same_clock = {t for t in said if (t.hour, t.minute) == (moment.hour, moment.minute)}
        if len(same_clock) == 1:
            target = same_clock.pop()
            if target.date() != moment.date():
                shift = (moment.date(), target.date() - moment.date())
                break
    if shift is None:
        return args
    wrong_day, delta = shift
    out = dict(args)
    for key, moment in moments.items():
        if moment is not None and moment.date() == wrong_day:
            out[key] = (moment + delta).isoformat(timespec="seconds")
    events.append("date_snapped")
    return out


_CLOCK_VALUE = re.compile(r"^(?:\d{4}-\d\d-\d\dT)?(\d\d):(\d\d)(?::\d\d)?(?:Z|[+-]\d\d:\d\d)?$")
# words that make a written clock a computed one ("lùi một tiếng", "trước 30 phút", "8 giờ kém 10")
_CLOCK_OFFSET = re.compile(r"(?<!\w)(?:trước|sau|sớm|muộn|tiếng|lùi|dời|nữa|cách|kém|phút)(?!\w)", re.IGNORECASE)


def _snap_clock(tool: dict, args: dict, texts: list[str], current_time: str | None, events: list) -> dict:
    """#204: a write's clock (HH:MM or the time of an ISO datetime) that the user did not say becomes the one
    clock they did say, when the minutes agree ("mười giờ rưỡi tối" written 20:30, fold train_0781). `texts` are
    all the user's turns. Never with an offset word or an unresolved clock in them, and never on `end*`
    (start + duration). Train gold replay: 0/412 clock values changed."""
    if tool.get("kind") != "write" or not current_time or any(_CLOCK_OFFSET.search(t) for t in texts):
        return args
    now = datetime.fromisoformat(current_time)
    said = set()
    for text in texts:
        times = find_vi_times(text, now)
        if None in times:
            return args
        said |= {(t.hour, t.minute) for t in times if (t.hour, t.minute) != (0, 0)}  # (0, 0): a day, no clock
    if len(said) != 1:
        return args
    (hour, minute), = said
    out = dict(args)
    for key, value in args.items():
        match = _CLOCK_VALUE.match(value) if isinstance(value, str) and not key.startswith("end") else None
        if match and int(match.group(2)) == minute and int(match.group(1)) != hour:
            out[key] = f"{value[:match.start(1)]}{hour:02d}{value[match.end(1):]}"
    if out != args:
        events.append("clock_snapped")
    return out


def _snap_minutes(tool: dict, args: dict, utterance: str, events: list) -> dict:
    """A write's integer minutes-param becomes the length of the one "từ X đến Y" interval, unless the user
    also said a number of minutes outright."""
    props = (tool.get("parameters") or {}).get("properties") or {}
    keys = [k for k, spec in props.items() if "minute" in k.lower() and spec.get("type") == "integer" and k in args]
    if tool.get("kind") != "write" or len(keys) != 1 or re.search(r"\bphút\b", utterance, re.IGNORECASE):
        return args
    minutes = interval_minutes(utterance)
    if minutes is None or args[keys[0]] == minutes:
        return args
    events.append("minutes_snapped")
    return {**args, keys[0]: minutes}


def _fold(text: str) -> str:
    return re.sub(r"\s+", "", text).casefold()


def _snap_free_text(tool: dict, args: dict, texts: list[str], sources: str, events: list) -> dict:
    """A non-fuzzy free-text value that is not the user's words but equals exactly one span of them once
    whitespace is removed ("Cine Việt" -> "CineViệt") takes that span. Never on case-only differences,
    values already said or seen in a result, or date/number-like values. Diacritics stay strict."""
    props = (tool.get("parameters") or {}).get("properties") or {}
    out = dict(args)
    for key, value in args.items():
        spec = props.get(key) or {}
        if (not isinstance(value, str) or spec.get("x-match") or spec.get("enum") or spec.get("format")
                or spec.get("type") not in (None, "string") or re.search(r"\d", value) or " " not in value.strip()):
            continue
        if any(value in t for t in texts) or json.dumps(value, ensure_ascii=False) in sources:
            continue
        target, spans = _fold(value), set()
        for text in texts:
            words = _words(text)
            for i in range(len(words)):
                for j in range(i + 1, min(len(words), i + 5) + 1):
                    if _fold(" ".join(words[i:j])) == target:
                        spans.add(" ".join(words[i:j]))
        if len(spans) == 1:
            span = spans.pop()
            if span.casefold() != value.casefold():
                out[key] = span
    if out != args:
        events.append("text_snapped")
    return out


def _snap_email(tool: dict, args: dict, utterance: str, sources: str, events: list) -> dict:
    """The one email the user spelled out replaces an address the planner made up (seen in no result)."""
    emails = find_spoken_emails(utterance)
    if len(emails) != 1:
        return args
    for key in _EMAIL_PARAMS:
        value = args.get(key)
        items = value if isinstance(value, list) else [value] if isinstance(value, str) else []
        unsourced = [i for i, v in enumerate(items)
                     if isinstance(v, str) and v != emails[0] and json.dumps(v, ensure_ascii=False) not in sources]
        if emails[0] in items or len(unsourced) != 1:
            continue
        items = list(items)
        items[unsourced[0]] = emails[0]
        events.append("email_snapped")
        return {**args, key: items if isinstance(value, list) else items[0]}
    return args


def snap_values(tool: dict, arguments: dict, *, utterance: str, texts: list[str], sources: str,
                current_time: str | None, enabled=VALUE_SNAPS) -> tuple[dict, list[str]]:
    """R1 (31/10 audit): deterministic repairs of argument values from the user's words only (never gold).
    `texts` = the user's turns (latest first) for free-text spans, `sources` = JSON of executed results and
    history calls/results (agent._id_sources). Each snap is enabled by name; events name what fired."""
    events: list[str] = []
    if not isinstance(arguments, dict) or not utterance:
        return arguments, events
    args = arguments
    if "date" in enabled:
        args = _snap_dates(tool, args, utterance, current_time, events)
    if "clock" in enabled:
        args = _snap_clock(tool, args, [utterance, *texts], current_time, events)
    if "minutes" in enabled:
        args = _snap_minutes(tool, args, utterance, events)
    if "free_text" in enabled:
        args = _snap_free_text(tool, args, [utterance, *texts], sources, events)
    if "email" in enabled:
        args = _snap_email(tool, args, utterance, sources, events)
    return args, events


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
