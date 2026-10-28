"""Text prompt for contextual ASR of the final request (P32). Inference inputs only.

Whisper conditions on a previous-text prompt; the most useful context here is what the assistant
said just before and the entity names it already showed (contacts, devices, places in
`tool_results` of the last assistant turn). Never uses transcripts or gold.
"""
from __future__ import annotations

NAME_KEYS = ("name", "title", "label", "display_name", "contact_name", "device_name")
MAX_CHARS = 400  # the transcriber also caps the tokenized prompt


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


def build_prompt(history: list[dict]) -> str | None:
    """Last assistant turn's text plus names from its tool results, or None without history."""
    last = next((turn for turn in reversed(history) if turn.get("role") == "assistant"), None)
    if last is None:
        return None
    names: list[str] = []
    _names(last.get("tool_results", []), names)
    parts = [last.get("text", "").strip(), ", ".join(names)]
    prompt = " ".join(p for p in parts if p)
    return prompt[-MAX_CHARS:] or None
