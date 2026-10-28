"""Text prompt for contextual ASR of the final request (P32). Inference inputs only.

Whisper conditions on a previous-text prompt. Useful context here: the user's own profile names
(`context.user_profile`: name, city), what the assistant said just before, and the entity names it
already showed (contacts, devices, places in `tool_results` of the last assistant turn). Never uses
transcripts or gold.
"""
from __future__ import annotations

NAME_KEYS = ("name", "title", "label", "display_name", "contact_name", "device_name")
MAX_CHARS = 400  # the transcriber also caps the tokenized prompt
PROFILE_KEYS = ("name", "city")


def _names(value, found: list[str]) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if key in NAME_KEYS and isinstance(item, str) and 0 < len(item) <= 40 and item not in found:
                found.append(item)
            else:
                _names(item, found)
    elif isinstance(value, list):
        for item in value:
            _names(item, found)


def build_prompt(history: list[dict], profile: dict | None = None) -> str | None:
    """Profile names, then the last assistant turn's text and the names in its tool results.
    None when there is nothing to say. The tail is kept when too long (the assistant turn matters most)."""
    known = [str(profile[k]).strip() for k in PROFILE_KEYS
             if isinstance(profile, dict) and isinstance(profile.get(k), str) and profile[k].strip()]
    last = next((turn for turn in reversed(history) if turn.get("role") == "assistant"), None)
    names: list[str] = []
    if last is not None:
        _names(last.get("tool_results", []), names)
    parts = [", ".join(known) + "." if known else "", (last or {}).get("text", "").strip(),
             ", ".join(n for n in names if n not in known)]
    prompt = " ".join(p for p in parts if p)
    return prompt[-MAX_CHARS:] or None
