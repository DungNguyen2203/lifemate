"""Entirely invented fixtures, not copied from BTC data or SDK."""
import copy
import hashlib
import json
from pathlib import Path


def catalog_fixture():
    return {"schema_version": "demo-1", "apps": [
        {"id": "lamp", "tools": [
            {"name": "lamp.list", "kind": "read", "parameters": {"type": "object"}},
            {"name": "lamp.set", "kind": "write", "parameters": {
                "type": "object", "properties": {
                    "id": {"type": "string", "x-ref": "lamp.devices"},
                    "note": {"type": "string", "x-match": "fuzzy"}},
                "required": ["id"], "x-one-of": [["id"]]}},
            {"name": "lamp.hidden", "kind": "read", "parameters": {"type": "object"}}]},
        {"id": "sys", "tools": [{"name": "sys.ask_missing_info", "kind": "meta",
          "parameters": {"type": "object", "properties": {
              "tool_name": {"type": "string"}, "params": {"type": "array"}},
              "required": ["tool_name", "params"]}}]}]}


def record_fixture():
    return {"id": "invented_1", "audio": "audio/invented_1/latest.wav",
            "audio_text": "TRAIN TRANSCRIPT MUST NOT LEAK",
            "context": {"current_time": "2026-10-01T10:00:00+07:00",
                        "timezone": "Asia/Ho_Chi_Minh", "location": {"lat": 10, "lng": 106},
                        "user_profile": {"name": "Demo", "home_address": "Demo home",
                                         "work_address": "Demo work", "city": "Demo city"},
                        "installed_apps": {"lamp": {"tools": ["lamp.list", "lamp.set"]}}},
            "history": [
                {"role": "user", "audio": "audio/invented_1/earlier.wav", "audio_text": "SECRET"},
                {"role": "assistant", "text": "Earlier action already happened",
                 "tool_calls": [{"name": "lamp.set", "arguments": {"id": "old"}}],
                 "tool_results": [{"ok": True}]}],
            "label": {"tool_calls": [{"name": "lamp.hidden", "arguments": {}}],
                      "tool_results": [], "final_state": {"secret": True}}}


def make_dataset(root: Path, *, split="train", rows=None):
    rows = rows if rows is not None else [record_fixture()]
    folder = root / split
    folder.mkdir(parents=True, exist_ok=True)
    for item in rows:
        for rel in [item["audio"]] + [h["audio"] for h in item.get("history", []) if "audio" in h]:
            path = folder / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"fixture only - not a real WAV")
    (folder / f"{split}.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    (folder / f"{split}_tools_catalog.json").write_text(
        json.dumps(catalog_fixture()), encoding="utf-8")
    return folder


class MemoryEnvironment:
    """In-memory test double; not zaic_tools and not an official hash."""
    def __init__(self):
        self.calls = []
        self.power = False

    def validate(self, name, arguments):
        if name == "lamp.set" and not arguments.get("id"):
            return {"ok": False, "error": "missing id"}
        return {"ok": True, "error": None}

    def call(self, name, arguments):
        self.calls.append({"name": name, "arguments": copy.deepcopy(arguments)})
        if name == "lamp.list":
            return {"ok": True, "devices": [{"id": "invented_lamp"}]}
        if name == "lamp.set":
            if arguments["id"] != "invented_lamp":
                return {"ok": True, "done": False, "message": "not found"}
            self.power = True
        return {"ok": True}

    def get_tool_calls(self):
        return copy.deepcopy(self.calls)

    def get_state_hash(self):
        return hashlib.sha256(str(self.power).encode()).hexdigest()
