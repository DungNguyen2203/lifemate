"""Invented demo ONLY: no WAV decoding, LLM, BTC data, SDK or official hashes."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

from .agent import run_sample
from .contracts import Sample, ToolCall


def _catalog() -> dict:
    return {"apps": [
        {"id": "lamp", "tools": [
            {"name": "lamp.list", "kind": "read", "parameters": {"type": "object"}},
            {"name": "lamp.set", "kind": "write", "parameters": {
                "type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}}]},
        {"id": "sys", "tools": [{"name": "sys.ask_missing_info", "kind": "meta",
                                  "parameters": {"type": "object"}}]}]}


class DemoTranscriber:
    """Returns scripted text for invented paths; never opens or decodes audio."""
    def transcribe(self, audio: Path) -> str:
        return {"demo_action.wav": "demo: turn on lamp", "demo_missing.wav": "demo: missing lamp",
                "demo_no_action.wav": "demo: no action"}[audio.name]


class DemoPlanner:
    """Fixed three scenarios, not Vietnamese intent understanding."""
    def next_call(self, request, tools, observations):
        if request.text == "demo: turn on lamp":
            if not observations:
                return ToolCall("lamp.list", {})
            if len(observations) == 1:
                return ToolCall("lamp.set", {"id": observations[0].result["devices"][0]["id"]})
        elif request.text == "demo: missing lamp" and not observations:
            return ToolCall("sys.ask_missing_info", {"tool_name": "lamp.set", "params": ["id"]})
        return None


class DemoEnvironment:
    """Toy in-memory environment; its hash must NEVER be used for BTC data."""
    def __init__(self):
        self._calls = []
        self._power = False

    def validate(self, name, arguments):
        if name == "lamp.set" and not isinstance(arguments.get("id"), str):
            return {"ok": False, "error": "demo: missing string id"}
        return {"ok": True, "error": None}

    def call(self, name, arguments):
        self._calls.append({"name": name, "arguments": copy.deepcopy(arguments)})
        if name == "lamp.list":
            return {"ok": True, "devices": [{"id": "demo_lamp"}]}
        if name == "lamp.set":
            if arguments["id"] != "demo_lamp":
                return {"ok": True, "done": False, "message": "demo: unknown lamp"}
            self._power = True
        return {"ok": True}

    def get_tool_calls(self):
        return copy.deepcopy(self._calls)

    def get_state_hash(self):
        toy_state = json.dumps({"SIMULATED_DEMO_ONLY": True, "power": self._power}, sort_keys=True)
        return hashlib.sha256(toy_state.encode()).hexdigest()


def run_demo() -> list[dict]:
    rows = []
    for sample_id in ("demo_action", "demo_missing", "demo_no_action"):
        context = {"installed_apps": {"lamp": {"tools": ["lamp.list", "lamp.set"]}}}
        sample = Sample(sample_id, Path(sample_id + ".wav"), context, [])
        rows.append(run_sample(sample, _catalog(), DemoTranscriber(), DemoPlanner(),
                               lambda _: DemoEnvironment()))
    return rows
