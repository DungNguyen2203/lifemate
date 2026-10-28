"""Deterministic ASR text post-processing (P30/P32). Off by default; enable per ASR config.

Spoken digit strings ("không chín tám bảy ...") become numerals, the form gold arguments use
(phone numbers are bare digits). Only runs of >= 4 single-digit words are touched, so ordinary
phrases ("hai ba người", "thứ tư") stay as they are. A leading "năm" stays a word because it
usually means "year" ("năm hai không hai sáu"). Train text has 19 such runs (28/10/2026 count).
"""
from __future__ import annotations

import re

DIGIT_WORDS = {"không": "0", "một": "1", "hai": "2", "ba": "3", "bốn": "4", "năm": "5",
               "sáu": "6", "bảy": "7", "bẩy": "7", "tám": "8", "chín": "9"}
MIN_RUN = 4
_WORD = "|".join(sorted(DIGIT_WORDS, key=len, reverse=True))
_RUN = re.compile(rf"(?<!\w)(?:{_WORD})(?:[\s,.\-]+(?:{_WORD})){{{MIN_RUN - 1},}}(?!\w)", re.IGNORECASE)


def _numerals(match: re.Match) -> str:
    words = re.split(r"[\s,.\-]+", match.group(0))
    prefix = ""
    if words[0].lower() == "năm" and len(words) > MIN_RUN:
        prefix, words = words[0] + " ", words[1:]
    return prefix + "".join(DIGIT_WORDS[w.lower()] for w in words)


def spoken_digits_to_numerals(text: str) -> str:
    return _RUN.sub(_numerals, text)
