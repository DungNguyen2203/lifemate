"""Strict JSONL format/coverage validation, NOT official scoring or replay."""
from __future__ import annotations

import json
import re
from pathlib import Path

from .data import require_safe_path

_HASH = re.compile(r"[0-9a-f]{64}\Z")


def _check_json_types(value) -> None:
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise ValueError("JSON object keys must be strings")
        for item in value.values():
            _check_json_types(item)
    elif isinstance(value, list):
        for item in value:
            _check_json_types(item)
    elif value is not None and not isinstance(value, (str, int, float, bool)):
        raise ValueError("value is not a JSON type")


def _check_row(row: dict) -> None:
    if not isinstance(row, dict) or set(row) - {"time"} != {"id", "tool_calls", "state_hash"}:
        raise ValueError("each row must contain exactly id, tool_calls, state_hash (and optionally time)")
    if "time" in row and (isinstance(row["time"], bool) or not isinstance(row["time"], int) or row["time"] < 0):
        raise ValueError("time must be a non-negative integer (milliseconds)")
    if not isinstance(row["id"], str) or not row["id"].strip():
        raise ValueError("id must be a nonempty string")
    if not isinstance(row["state_hash"], str) or not _HASH.fullmatch(row["state_hash"]):
        raise ValueError("state_hash must be a lowercase 64-character SHA-256 hex string")
    if not isinstance(row["tool_calls"], list):
        raise ValueError("tool_calls must be an array")
    for call in row["tool_calls"]:
        if (not isinstance(call, dict) or set(call) != {"name", "arguments"}
                or not isinstance(call["name"], str) or not call["name"].strip()
                or not isinstance(call["arguments"], dict)):
            raise ValueError("each tool call needs a nonempty name and object arguments")
    try:
        json.dumps(row, ensure_ascii=False, allow_nan=False)
        _check_json_types(row)
    except (ValueError, TypeError, RecursionError):
        raise ValueError("row contains non-JSON or nonfinite values") from None


def _check_rows(rows: list[dict]) -> None:
    seen = set()
    for row in rows:
        _check_row(row)
        if row["id"] in seen:
            raise ValueError("duplicate submission ID")
        seen.add(row["id"])


def write_submission(path: Path, rows: list[dict], *, forbidden_root: Path | None = None) -> None:
    """Validate before writing; never overwrite a file or write into dataset root.

    Pass forbidden_root=dataset.root for every output derived from real data.
    Outputs should remain in ignored result/ or outputs/ folders.
    """
    path = require_safe_path(Path(path))
    if path.suffix != ".jsonl":
        raise ValueError("output must use .jsonl extension")
    if forbidden_root is not None and path.is_relative_to(Path(forbidden_root).resolve()):
        raise ValueError("output must stay outside the dataset root")
    _check_rows(rows)
    payload = "".join(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n" for row in rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation prevents accidental overwrites (including reruns).
    stream = path.open("x", encoding="utf-8", newline="\n")
    try:
        with stream:
            stream.write(payload)
    except BaseException:
        path.unlink(missing_ok=True)  # only the file this function created
        raise


def _unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("duplicate JSON object key")
        value[key] = item
    return value


def _reject_constant(value):
    raise ValueError("nonfinite JSON constant")


def validate_submission(path: Path, expected_ids: list[str]) -> list[dict]:
    """Only JSON structure and exact ID coverage; does not run SDK/tools or score."""
    path = require_safe_path(Path(path))
    if len(expected_ids) != len(set(expected_ids)):
        raise ValueError("expected IDs contain duplicates")
    rows = []
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            try:
                row = json.loads(line, object_pairs_hook=_unique_object, parse_constant=_reject_constant)
                _check_row(row)
            except (ValueError, TypeError):
                raise ValueError(f"invalid submission at line {number}") from None
            rows.append(row)
    _check_rows(rows)
    if {row["id"] for row in rows} != set(expected_ids):
        raise ValueError("submission ID coverage does not match the manifest")
    return rows
