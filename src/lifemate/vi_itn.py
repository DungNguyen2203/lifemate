"""Baseline v2 L1 step 1 (R5, #82): deterministic Vietnamese spoken numbers and times.

Amounts are said in words and times are relative ("tám giờ tối mai"); a 4B planner computes these
worse than a parser. Pure functions of the text and `now` (context.current_time), never gold.
Anything ambiguous returns None so callers keep the original value.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta

DIGITS = {"không": 0, "một": 1, "mốt": 1, "hai": 2, "ba": 3, "bốn": 4, "tư": 4, "năm": 5, "lăm": 5,
          "sáu": 6, "bảy": 7, "bẩy": 7, "tám": 8, "chín": 9}
SCALES = {"nghìn": 1000, "ngàn": 1000, "ngìn": 1000, "k": 1000, "triệu": 10**6, "tr": 10**6, "tỷ": 10**9, "tỉ": 10**9}
NUMBER_WORDS = set(DIGITS) | set(SCALES) | {"mươi", "mười", "trăm", "linh", "lẻ", "rưỡi", "chục"}
_NUMERAL = re.compile(r"^\d{1,3}(\.\d{3})+$|^\d+$")
_TOKEN = re.compile(r"\d+(?:[.:h]\d+)*|\w+|[^\w\s]", re.UNICODE)


def _tokens(text: str) -> list[tuple[str, str]]:
    """(lowercase, original) tokens; punctuation stays as its own token and breaks spans."""
    return [(t.lower(), t) for t in _TOKEN.findall(text)]


def _numeral(token: str) -> int | None:
    return int(token.replace(".", "")) if _NUMERAL.match(token) else None


CURRENCY = {"đồng", "vnd", "vnđ", "đ"}


def parse_vi_number(text: str):
    """Whole text as one number ("hai trăm năm mươi nghìn đồng" -> 250000), else None.

    Only for argument values (arg_normalizer): a trailing currency word is dropped and a leading
    "trăm"/scale means one of it ("trăm nghìn" = 100000, "triệu rưỡi" = 1500000). The prompt-hint
    finders (`find_vi_numbers`) are unchanged, so adapters trained on v3 hints see the same hints."""
    words = [t for t, _ in _tokens(text)]
    while words and words[-1] in CURRENCY:
        words.pop()
    if len(words) >= 2 and words[0] in ("trăm",) + tuple(s for s in SCALES if s not in ("k", "tr")):
        words.insert(0, "một")
    return _parse(words) if words else None


def _parse(words: list[str]):
    total, group, pending, prev, linh = 0, 0, None, None, False
    for word in words:
        value = DIGITS.get(word, _numeral(word))
        if value is not None:
            if pending is not None:
                return None  # "hai chín": two digits in a row is not one number
            pending = value
        elif word == "mươi":
            if pending is None or pending < 2:
                return None
            group, pending = group + pending * 10, None
        elif word == "mười":
            if pending is not None:
                return None
            group += 10
        elif word in ("linh", "lẻ"):
            if pending is not None or prev not in ("trăm",) + tuple(SCALES):
                return None
            linh = True
        elif word == "trăm":
            if pending is None:
                return None
            group, pending = group + pending * 100, None
        elif word == "chục":
            if pending is None:
                return None
            group, pending = group + pending * 10, None
        elif word in SCALES:
            unit = group + (pending or 0)
            if not unit:
                return None
            total, group, pending = total + unit * SCALES[word], 0, None
        elif word == "rưỡi":
            if pending is not None or prev not in ("trăm",) + tuple(SCALES):
                return None
            if prev == "trăm":
                group += 50
            else:
                total += SCALES[prev] // 2
        else:
            return None
        prev = word
    if pending is not None:
        if not linh and len(words) >= 2 and words[-1] in DIGITS and words[-2] in ("trăm",) + tuple(SCALES):
            pending *= (100 if words[-2] == "trăm" else SCALES[words[-2]]) // 10  # "ba trăm hai" = 320
        group += pending
    return total + group


def _is_name(index: int, original: str) -> bool:
    return index > 0 and original[:1].isupper()


def _spans(tokens, allowed) -> list[tuple[int, int]]:
    """Maximal runs [start, end) of tokens in `allowed` (or numerals), names excluded."""
    spans, start = [], None
    for i, (word, original) in enumerate(tokens + [("", "")]):
        ok = (word in allowed or _numeral(word) is not None) and not _is_name(i, original)
        if ok and start is None:
            start = i
        elif not ok and start is not None:
            spans.append((start, i))
            start = None
    return spans


def _longest_numbers(words: list[str]) -> list:
    """Greedy left-to-right longest parses of a run that is not one number as a whole."""
    found, i = [], 0
    while i < len(words):
        for j in range(len(words), i, -1):
            value = _parse(words[i:j])
            if value is not None:
                found.append(value)
                i = j
                break
        else:
            i += 1
    return found


def find_vi_numbers(text: str) -> list:
    tokens = _tokens(text)
    return [v for s, e in _spans(tokens, NUMBER_WORDS) for v in _longest_numbers([w for w, _ in tokens[s:e]])]


# ---- times -------------------------------------------------------------------------------------
WEEKDAYS = {"hai": 0, "ba": 1, "tư": 2, "bốn": 2, "năm": 3, "sáu": 4, "bảy": 5}
PERIODS = ("sáng", "trưa", "chiều", "tối", "đêm")
UNITS = {"phút": timedelta(minutes=1), "tiếng": timedelta(hours=1), "giờ": timedelta(hours=1),
         "ngày": timedelta(days=1), "tuần": timedelta(weeks=1)}
_CLOCK = re.compile(r"^(\d{1,2})[:h](\d{2})$|^(\d{1,2})h$")


def _number_before(tokens, end: int, limit: int = 4):
    """Value of the number words that end right before `end`, and where they start."""
    for start in range(max(0, end - limit), end):
        words = [w for w, _ in tokens[start:end]]
        if all(w in NUMBER_WORDS or _numeral(w) is not None for w in words):
            value = _parse(words)
            if value is not None:
                return value, start
    return None, end


def _number_after(tokens, start: int, limit: int = 4):
    for end in range(min(len(tokens), start + limit), start, -1):
        words = [w for w, _ in tokens[start:end]]
        if all(w in NUMBER_WORDS or _numeral(w) is not None for w in words):
            value = _parse(words)
            if value is not None:
                return value, end
    return None, start


def _days(tokens, now: datetime) -> list[tuple[int, datetime]]:
    """(token index, date at 00:00) for every day expression."""
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    found = []
    words = [w for w, _ in tokens]
    for i, (word, original) in enumerate(tokens):
        nxt = words[i + 1] if i + 1 < len(words) else ""
        if word == "nay" and (i == 0 or words[i - 1] in ("hôm", "tối", "sáng", "chiều", "trưa", "đêm", "ngày")):
            found.append((i, today))
        elif word == "mai" and not _is_name(i, original):
            found.append((i, today + timedelta(days=1)))
        elif word == "mốt" and (i == 0 or words[i - 1] not in ("mươi",)):
            found.append((i, today + timedelta(days=2)))
        elif word == "kia" and i > 0 and words[i - 1] == "ngày":
            found.append((i, today + timedelta(days=2)))
        elif word == "qua" and i > 0 and words[i - 1] == "hôm":
            found.append((i, today - timedelta(days=1)))
        elif (word == "thứ" and nxt in WEEKDAYS) or (word == "chủ" and nxt == "nhật"):
            weekday = WEEKDAYS[nxt] if word == "thứ" else 6
            after = words[i + 2:i + 4]
            monday = today - timedelta(days=today.weekday())
            if after[:2] in (["tuần", "sau"], ["tuần", "tới"]):
                day = monday + timedelta(weeks=1, days=weekday)
            elif after[:2] == ["tuần", "này"] or after[:1] == ["này"]:
                day = monday + timedelta(days=weekday)
            else:  # next occurrence, today included
                day = today + timedelta(days=(weekday - today.weekday()) % 7)
            found.append((i, day))
        elif word in ("hôm", "ngày") and nxt not in ("nay", "mai", "qua", "kia", "mốt"):
            day_value, end = _day_number(tokens, i + 1)
            if day_value:
                month = now.month
                if end + 1 < len(tokens) and words[end] == "tháng":
                    month_value, _ = _number_after(tokens, end + 1, 2)
                    month = month_value if month_value and 1 <= month_value <= 12 else month
                try:
                    day = today.replace(month=month, day=day_value)
                except ValueError:
                    continue
                if month == now.month and day < today:
                    continue  # ponytail: a passed day without a month is left to the planner
                found.append((i, day))
    return found


def _day_number(tokens, start: int):
    """Day of month: a normal number, or two digit words ("hai chín" = 29)."""
    value, end = _number_after(tokens, start, 3)
    if value is not None and 1 <= value <= 31:
        return value, end
    words = [w for w, _ in tokens[start:start + 2]]
    if len(words) == 2 and all(w in DIGITS for w in words) and DIGITS[words[0]] in (1, 2, 3):
        value = DIGITS[words[0]] * 10 + DIGITS[words[1]]
        return (value, start + 2) if 1 <= value <= 31 else (None, start)
    return None, start


def _hour24(hour: int, period: str | None) -> int | None:
    if period is None:
        return hour if 13 <= hour <= 24 or hour == 0 else None  # 1-12 without a period: morning or evening?
    if period == "sáng":
        return hour % 12 if hour <= 12 else None
    if period == "trưa":
        return hour if hour in (11, 12) else hour + 12 if 1 <= hour <= 3 else None
    if period == "chiều":
        return hour + 12 if 1 <= hour <= 7 else hour if 13 <= hour <= 19 else None
    if period == "tối":
        return hour + 12 if 5 <= hour <= 11 else hour if 17 <= hour <= 23 else None
    return hour + 12 if 8 <= hour <= 11 else 0 if hour == 12 else hour if hour <= 4 else None  # đêm


def _period(words: list[str], start: int, end: int) -> str | None:
    after = [w for w in words[end:end + 3] if w in PERIODS]
    before = [w for w in words[max(0, start - 4):start] if w in PERIODS]  # "chiều chủ nhật này bốn giờ"
    return after[0] if after else before[-1] if before else None


def find_vi_times(text: str, now: datetime) -> list[datetime]:
    """Every clock time (with its day) and every "X nữa" in the text, in order."""
    tokens = _tokens(text)
    words = [w for w, _ in tokens]
    days = _days(tokens, now)
    found = []
    for i, word in enumerate(words):
        clock = _CLOCK.match(word)
        if word == "nữa" and i >= 2 and words[i - 1] in UNITS:  # "X phút nữa", "nửa tiếng nữa"
            count, _ = _number_before(tokens, i - 1)
            if count is None and words[i - 2] == "nửa":
                count = 0.5
            if count is not None:
                found.append((i, now + UNITS[words[i - 1]] * count, True))
            continue
        if word == "giờ" and (i + 1 >= len(words) or words[i + 1] != "nữa"):
            hour, start = _number_before(tokens, i, 3)
            if hour is None or hour > 24:
                continue
            minute, end = 0, i + 1
            if end < len(words) and words[end] == "rưỡi":
                minute, end = 30, end + 1
            elif end < len(words) and words[end] == "kém":
                less, end = _number_after(tokens, end + 1, 3)
                if less is None or not 0 < less < 60:
                    continue
                hour, minute = hour - 1, 60 - less
                end += words[end:end + 1] == ["phút"]
            else:
                value, after = _number_after(tokens, end, 3)
                if value is not None and value < 60:
                    minute, end = value, after + (words[after:after + 1] == ["phút"])
        elif word == "rưỡi" and i and (words[i - 1] in DIGITS or words[i - 1] == "mười") and _period(words, i, i + 1) and (
                i < 2 or words[i - 2] not in ("trăm", "mươi") + tuple(SCALES)):  # "sáu rưỡi sáng", not "trăm rưỡi"
            hour, start = _number_before(tokens, i, 3)
            if hour is None or hour > 12:
                continue
            minute, end = 30, i + 1
        elif clock:
            hour, minute = (int(clock.group(1)), int(clock.group(2))) if clock.group(1) else (int(clock.group(3)), 0)
            start, end = i, i + 1
        else:
            continue
        hour = _hour24(hour, _period(words, start, end))
        if hour is None or minute >= 60:
            found.append((i, None, False))
            continue
        near = [d for j, d in days if abs(j - i) <= 6]
        day = near[0] if near else (days[0][1] if len({d for _, d in days}) == 1 else None)
        if day is None and days:
            found.append((i, None, False))
            continue
        base = day or now.replace(hour=0, minute=0, second=0, microsecond=0)
        found.append((i, base.replace(hour=hour % 24, minute=minute), False))
    times = [t for _, t, _ in found]
    if not found and len({d for _, d in days}) == 1:
        return [days[0][1]]
    return times


_SINCE = re.compile(r"(?<!\w)từ\s+(.+?)\s+(?:đến|tới)\s+(?:bây\s+)?(?:giờ|nay)(?!\w)", re.IGNORECASE)


def _clock_of(words: list[str]):
    """(hour, minute) of a short clock phrase without its day: "bốn rưỡi", "3 giờ 15", "8 giờ kém 10"."""
    words = [w for w in words if w not in PERIODS and w != "phút"]
    if len(words) == 2 and words[1] == "h" and _numeral(words[0]) is not None:  # "9h" tokenizes as 9, h
        return _numeral(words[0]), 0
    for word in words:
        clock = _CLOCK.match(word)
        if clock:
            return (int(clock.group(1)), int(clock.group(2))) if clock.group(1) else (int(clock.group(3)), 0)
    if "rưỡi" in words:
        hour = _parse([w for w in words[:words.index("rưỡi")] if w != "giờ"])
        return (hour, 30) if hour is not None else None
    if "kém" in words:
        cut = words.index("kém")
        hour, less = _parse([w for w in words[:cut] if w != "giờ"]), _parse(words[cut + 1:])
        return (hour - 1, 60 - less) if hour and less and 0 < less < 60 else None
    if "giờ" in words:
        cut = words.index("giờ")
        hour = _parse(words[:cut])
        minute = _parse(words[cut + 1:]) if words[cut + 1:] else 0
        return (hour, minute) if hour is not None and minute is not None and minute < 60 else None
    return None


def elapsed_minutes(text: str, now: datetime) -> int | None:
    """Minutes from "từ X đến giờ" until now ("từ bốn rưỡi đến giờ" at 17:05 -> 35). Without a
    part of day the latest past occurrence of X today is used. None when absent or not in the past."""
    match = _SINCE.search(text)
    if not match:
        return None
    words = [w for w, _ in _tokens(match.group(1))]
    clock = _clock_of(words)
    if clock is None or not 0 <= clock[0] <= 24 or not 0 <= clock[1] < 60:
        return None
    hour, minute = clock
    period = next((w for w in words if w in PERIODS), None)
    today = now.replace(second=0, microsecond=0)
    if period:
        hour24 = _hour24(hour, period)
        candidates = [hour24] if hour24 is not None else []
    else:
        candidates = [hour % 24, (hour + 12) % 24] if 1 <= hour <= 12 else [hour % 24]
    starts = [today.replace(hour=h, minute=minute) for h in candidates]
    past = [s for s in starts if s <= now]
    return int((now - max(past)).total_seconds() // 60) if past else None


def resolve_vi_time(text: str, now: datetime) -> datetime | None:
    """The one time the text names, or None when there is none, several, or it is ambiguous."""
    times = find_vi_times(text, now)
    return times[0] if len(times) == 1 and times[0] is not None else None


# R1 value snaps (31/10 audit). Strict helpers for arg_normalizer.snap_values only: the prompt hints
# (find_vi_times/value_hints, locked v3) are untouched, so adapters keep seeing the hints they trained on.

def _bare_dates(tokens, now: datetime) -> list:
    """Dates said as "N tháng M" (no hôm/ngày prefix) or "mùng/mồng N [tháng M]"."""
    words = [w for w, _ in tokens]
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    found = []
    for i, word in enumerate(words):
        day, end = None, i
        if word in ("mùng", "mồng"):
            day, end = _day_number(tokens, i + 1)
        elif word in ("hôm", "ngày") and len(words) > i + 2 and all(w in DIGITS for w in words[i + 1:i + 3])                 and DIGITS[words[i + 1]] in (1, 2, 3):  # "hôm hai tư" = 24 (_days reads "hai" = 2; v3 hints keep that)
            day, end = DIGITS[words[i + 1]] * 10 + DIGITS[words[i + 2]], i + 3
            if not 1 <= day <= 31:
                continue
        elif word == "tháng" and i:
            day = next((v for v in (_parse(words[s:i]) for s in range(max(0, i - 3), i)) if v and 1 <= v <= 31), None)
            if day is None and i >= 2 and all(w in DIGITS for w in words[i - 2:i]):
                day, _ = _day_number(tokens, i - 2)
        if not day:
            continue
        named_month = end < len(words) and words[end] == "tháng"
        month = _number_after(tokens, end + 1, 2)[0] if named_month else now.month
        if not month or not 1 <= month <= 12:
            continue
        if word in ("hôm", "ngày") and not named_month and day < now.day:
            continue  # a passed day without a month: same rule as _days
        try:
            date = today.replace(month=month, day=day)
            if named_month and date < today - timedelta(days=180):
                date = date.replace(year=date.year + 1)
            elif not named_month and date < today:  # "mùng bảy" with the 7th passed: next month
                date = date.replace(year=date.year + (date.month == 12), month=date.month % 12 + 1)
        except ValueError:
            continue
        found.append(date.date())
    return found


def explicit_days(text: str, now: datetime) -> set:
    """Every calendar day the text names explicitly (hôm nay/mai/mốt, weekdays, hôm N, N tháng M, mùng N)."""
    tokens = _tokens(text)
    return {d.date() for _, d in _days(tokens, now)} | set(_bare_dates(tokens, now))


_INTERVAL_STOP = {",", ".", ";", "!", "?", "rồi", "xong", "thì", "em", "anh", "chị", "cô", "con", "ghi", "nhé", "nha"}


def interval_minutes(text: str) -> int | None:
    """Length of the one "từ X đến/tới Y" clock interval ("từ bảy rưỡi tới tám giờ mười" -> 40), else None.
    Parts of day are ignored (the difference is taken modulo 12 hours); "từ giờ tới ..." and places don't parse."""
    words = [w for w, _ in _tokens(text)]
    spans = []
    for i, word in enumerate(words):
        if word != "từ":
            continue
        cut = next((j for j in range(i + 2, min(len(words), i + 8)) if words[j] in ("đến", "tới")), None)
        if cut is None:
            continue
        start = _clock_of(words[i + 1:cut])
        tail = []
        for w in words[cut + 1:cut + 7]:
            if w in _INTERVAL_STOP:
                break
            tail.append(w)
        end = next((_clock_of(tail[:k]) for k in range(len(tail), 0, -1) if _clock_of(tail[:k])), None)
        if start and end and words[i + 1] != "giờ":
            spans.append((start, end))
    if len(spans) != 1:
        return None
    (h1, m1), (h2, m2) = spans[0]
    minutes = ((h2 * 60 + m2) - (h1 * 60 + m1)) % 720
    return minutes if 0 < minutes <= 360 else None


_AT = ("a còng", "acòng", "a cong", "a-còng")
_EMAIL_LEAD = {"gửi", "cho", "là", "thành", "chỉ", "tới", "đến", "mail", "email", "thư", "địa"}


def _ascii_word(word: str) -> bool:
    return bool(re.fullmatch(r"[a-z0-9]+", word))


def find_spoken_emails(text: str) -> list[str]:
    """Emails spelled out loud: "team chấm data a còng example chấm test" -> team.data@example.test.
    Local part: ASCII words / spoken numbers right before "a còng", glued, "chấm" = "."; it stops at a
    lead word (gửi, cho, ...) or any accented word. Domain: words joined by "chấm"."""
    lowered = text.lower()
    for variant in _AT:
        lowered = lowered.replace(variant, " @ ")
    words = [w for w, _ in _tokens(lowered)]
    emails = []
    for i, word in enumerate(words):
        if word != "@":
            continue
        local, j = [], i - 1
        while j >= 0 and words[j] not in _EMAIL_LEAD:
            w = words[j]
            if w == "chấm":
                local.insert(0, ".")
            elif _ascii_word(w):
                local.insert(0, w)
            elif w in DIGITS or w in ("mươi", "mười"):
                k = j
                while k - 1 >= 0 and (words[k - 1] in DIGITS or words[k - 1] in ("mươi", "mười")):
                    k -= 1
                value = _parse(words[k:j + 1])
                if value is None:
                    break
                local.insert(0, str(value))
                j = k
            else:
                break
            j -= 1
        domain, k = [], i + 1
        while k < len(words) and _ascii_word(words[k]):
            domain.append(words[k])
            if k + 1 < len(words) and words[k + 1] == "chấm" and k + 2 < len(words) and _ascii_word(words[k + 2]):
                domain.append(".")
                k += 2
            else:
                break
        address = "".join(local).strip(".") + "@" + "".join(domain)
        if local and "." in domain and re.fullmatch(r"[a-z0-9][a-z0-9.]*@[a-z0-9]+(\.[a-z0-9]+)+", address):
            emails.append(address)
    return emails
