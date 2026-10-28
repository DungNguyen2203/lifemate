"""P33: planner SFT augmentation for tools the model has never seen. Training only, never inference.

Public installs 11 apps / 34 tools that train never shows (65% of public samples). These
transforms keep a record's meaning but change the surface the model could memorise:
- consistent renaming of app ids, tool names and parameter names (schema, history calls, gold
  calls, `sys.ask_missing_info` arguments and tool descriptions all change together);
- shuffled tool order (`sys.ask_missing_info` stays last, as at inference);
- dropping installed apps that no history or gold call uses;
- recovery steps: a gold call shown first as rejected (a required argument missing, with the SDK's
  message format), then the gold call as target.
Gold values, results and `label.final_state` are never altered or added to prompts.
"""
from __future__ import annotations

import copy
import random
import re
from dataclasses import dataclass

SYSTEM_TOOL = "sys.ask_missing_info"
APP_WORDS = ("hub", "go", "plus", "box", "care", "link", "now", "pro", "easy", "home", "daily", "smart",
             "quick", "my", "one", "zen", "nova", "vina", "star", "lite")
VERB_SYNONYMS = {"list": ("show", "get_all", "browse"), "search": ("find", "lookup", "query"),
                 "create": ("add", "new", "make"), "delete": ("remove", "drop"), "set": ("update", "change"),
                 "send": ("post", "dispatch"), "get": ("fetch", "read"), "cancel": ("abort", "stop"),
                 "book": ("reserve", "order"), "pay": ("settle", "checkout"), "add": ("insert", "append"),
                 "update": ("modify", "edit"), "play": ("start", "open"), "remove": ("delete", "clear")}
PARAM_SYNONYMS = {"text": "message", "message": "text", "title": "name", "note": "memo", "amount": "value",
                  "time": "at", "date": "day", "query": "keyword", "id": "ref", "start": "begin", "end": "finish",
                  "location": "place", "address": "addr", "quantity": "qty", "duration": "length"}


@dataclass(frozen=True)
class AugmentConfig:
    rename_prob: float = 0.0
    shuffle_tools: bool = False
    drop_app_prob: float = 0.0
    recovery_prob: float = 0.0

    @property
    def active(self) -> bool:
        return bool(self.rename_prob or self.shuffle_tools or self.drop_app_prob)


def _app(name: str) -> str:
    return name.split(".", 1)[0]


def _used_apps(item: dict) -> set[str]:
    calls = list(item["label"]["tool_calls"])
    for turn in item["history"]:
        calls += turn.get("tool_calls") or []
    apps = {_app(c["name"]) for c in calls}
    apps |= {_app(c["arguments"]["tool_name"]) for c in calls
             if c["name"] == SYSTEM_TOOL and isinstance(c["arguments"].get("tool_name"), str)}
    return apps


def _rename_word(word: str, rng: random.Random) -> str:
    return rng.choice(VERB_SYNONYMS[word]) if word in VERB_SYNONYMS else word


def _name_maps(tools: list[dict], rng: random.Random) -> tuple[dict, dict]:
    apps = sorted({_app(t["name"]) for t in tools if t["name"] != SYSTEM_TOOL})
    taken: set[str] = set()
    app_map = {}
    for app in apps:
        for _ in range(20):
            new = f"{rng.choice(APP_WORDS)}_{app.split('_')[0][:4]}{rng.choice(APP_WORDS)}"
            if new not in taken and new not in apps:
                break
        taken.add(new)
        app_map[app] = new
    tool_map = {}
    for tool in tools:
        if tool["name"] == SYSTEM_TOOL:
            continue
        app, suffix = tool["name"].split(".", 1)
        new_suffix = "_".join(_rename_word(w, rng) for w in suffix.split("_"))
        new = f"{app_map[app]}.{new_suffix}"
        if new in tool_map.values():
            new = f"{app_map[app]}.{suffix}"
        tool_map[tool["name"]] = new
    return app_map, tool_map


def _param_map(tool: dict) -> dict:
    props = (tool.get("parameters") or {}).get("properties") or {}
    mapping = {}
    for name in props:
        parts = name.split("_")
        new = "_".join(PARAM_SYNONYMS.get(p, p) for p in parts)
        if new != name and new not in props and new not in mapping.values():
            mapping[name] = new
    return mapping


def _rename_schema(tool: dict, new_name: str, params: dict, tool_map: dict) -> dict:
    tool = copy.deepcopy(tool)
    tool["name"] = new_name
    tool["app"] = _app(new_name)
    renames = {**tool_map, **{k: v for k, v in params.items() if "_" in k}}  # one-word params stay in prose
    for old, new in sorted(renames.items(), key=lambda kv: -len(kv[0])):
        tool["description"] = re.sub(rf"(?<![\w.]){re.escape(old)}(?![\w])", new, tool.get("description", ""))
    spec = tool.get("parameters") or {}
    if spec.get("properties"):
        spec["properties"] = {params.get(k, k): v for k, v in spec["properties"].items()}
    if spec.get("required"):
        spec["required"] = [params.get(k, k) for k in spec["required"]]
    if spec.get("x-one-of"):
        spec["x-one-of"] = [[params.get(k, k) for k in group] for group in spec["x-one-of"]]
    return tool


def _rename_call(call: dict, tool_map: dict, param_maps: dict) -> dict:
    name, arguments = call["name"], call["arguments"]
    if name == SYSTEM_TOOL:
        target = arguments.get("tool_name")
        arguments = dict(arguments)
        if target in tool_map:
            arguments["tool_name"] = tool_map[target]
            if isinstance(arguments.get("params"), list):
                arguments["params"] = [param_maps[target].get(p, p) for p in arguments["params"]]
        return {**call, "arguments": arguments}
    if name not in tool_map:
        return call
    params = param_maps[name]
    return {**call, "name": tool_map[name], "arguments": {params.get(k, k): v for k, v in arguments.items()}}


def rename_record(item: dict, tools: list[dict], rng: random.Random) -> tuple[dict, list[dict]]:
    """Consistently renamed copy of (record, offered tools)."""
    app_map, tool_map = _name_maps(tools, rng)
    param_maps = {t["name"]: _param_map(t) for t in tools if t["name"] != SYSTEM_TOOL}
    new_tools = [t if t["name"] == SYSTEM_TOOL else _rename_schema(t, tool_map[t["name"]], param_maps[t["name"]], tool_map)
                 for t in tools]
    item = copy.deepcopy(item)
    item["context"]["installed_apps"] = {
        app_map.get(app, app): {**entry, "tools": [tool_map.get(n, n) for n in entry["tools"]]}
        for app, entry in item["context"]["installed_apps"].items()}
    for turn in item["history"]:
        if turn.get("tool_calls"):
            turn["tool_calls"] = [_rename_call(c, tool_map, param_maps) for c in turn["tool_calls"]]
    item["label"]["tool_calls"] = [_rename_call(c, tool_map, param_maps) for c in item["label"]["tool_calls"]]
    return item, new_tools


def drop_unused_apps(item: dict, tools: list[dict], rng: random.Random, prob: float) -> tuple[dict, list[dict]]:
    used = _used_apps(item)
    dropped = {app for app in item["context"]["installed_apps"] if app not in used and rng.random() < prob}
    if not dropped:
        return item, tools
    item = copy.deepcopy(item)
    item["context"]["installed_apps"] = {a: e for a, e in item["context"]["installed_apps"].items() if a not in dropped}
    return item, [t for t in tools if _app(t["name"]) not in dropped]


def augment_record(item: dict, tools: list[dict], rng: random.Random, config: AugmentConfig):
    """Apply the configured transforms; the original objects are never mutated."""
    if config.drop_app_prob:
        item, tools = drop_unused_apps(item, tools, rng, config.drop_app_prob)
    if config.rename_prob and rng.random() < config.rename_prob:
        item, tools = rename_record(item, tools, rng)
    if config.shuffle_tools:
        system = [t for t in tools if t["name"] == SYSTEM_TOOL]
        tools = [t for t in tools if t["name"] != SYSTEM_TOOL]
        rng.shuffle(tools)
        tools += system
    return item, tools


def rejected_variant(call: dict, tools: list[dict]) -> tuple[dict, dict] | None:
    """(bad call, SDK-style rejection) with the first required argument removed, or None."""
    tool = next((t for t in tools if t["name"] == call["name"]), None)
    required = [k for k in ((tool or {}).get("parameters") or {}).get("required", []) if k in call["arguments"]]
    if tool is None or call["name"] == SYSTEM_TOOL or not required:
        return None
    bad = {"name": call["name"], "arguments": {k: v for k, v in call["arguments"].items() if k != required[0]}}
    return bad, {"ok": False, "error": f"thiếu tham số bắt buộc: {required[0]}"}
