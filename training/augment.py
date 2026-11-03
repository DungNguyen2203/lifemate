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

D4 (#65) counterfactual records are extra copies whose world differs by one fact, with the label the
dataset's rules give for that world (Baseline v2 §6.4): the only app used is uninstalled -> no call;
the one found item gets a twin -> ask for its ID and stop; the search comes back empty (misheard
name) -> list everything and pick. Steps in `no_target_steps` are shown as context, never trained.
#320 adds two from the gold rules of #315/#317: the picked item and a look-alike both carry the user's words
plus a suffix -> ask; only the look-alike does -> the exact name is picked as before; the contact search
happened in an earlier turn -> its ID is used without searching again. Its group C weights repeat records
whose gold habits the app hold-out fold barely trains (the newer batch, messages, places from the user profile).
"""
from __future__ import annotations

import copy
import json
import random
import re
import unicodedata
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
    uninstall_prob: float = 0.0
    ask_cf_prob: float = 0.0
    empty_read_prob: float = 0.0
    desc_cf_prob: float = 0.0  # #320 group B
    hist_search_prob: float = 0.0  # #320 group D
    new_batch_weight: float = 1.0  # #320 group C: record weights, see `record_weight`
    message_weight: float = 1.0
    profile_place_weight: float = 1.0
    mask_prob: float = 0.0  # v2.1 #3 (Hammer): names become meaningless strings, only descriptions carry meaning

    @property
    def active(self) -> bool:
        return bool(self.rename_prob or self.shuffle_tools or self.drop_app_prob or self.mask_prob)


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


# #320 group C (#317): gold habits change around train ID 900 (inferred from the data, not stated by the
# organisers): message wording, room filters, contact names... and the app hold-out fold puts most newer
# records of several tools in its dev side.
NEW_BATCH_FROM = 900
MESSAGE_TOOLS = ("sms.send", "chat_ott.send_message", "email.send", "email.reply", "email.create_draft")
PLACE_APPS = ("weather", "maps")
PROFILE_PLACES = ("home_address", "work_address", "city")


def record_weight(item: dict, config: AugmentConfig) -> float:
    """Product of the group C weights that apply: newer batch (numeric ID >= 900), a message call, or a weather/maps
    argument taken from `context.user_profile` ("gần nhà" -> home_address, "vựa" -> work_address, "chỗ anh" -> city)."""
    weight = 1.0
    number = re.fullmatch(r"train_(\d+)", item["id"])
    if number and int(number.group(1)) >= NEW_BATCH_FROM:
        weight *= config.new_batch_weight
    calls = item["label"]["tool_calls"]
    if any(c["name"] in MESSAGE_TOOLS for c in calls):
        weight *= config.message_weight
    profile = (item.get("context") or {}).get("user_profile") or {}
    places = {profile[k] for k in PROFILE_PLACES if isinstance(profile.get(k), str) and profile[k]}
    if any(_app(c["name"]) in PLACE_APPS and v in places for c in calls for v in c["arguments"].values()
           if isinstance(v, str)):
        weight *= config.profile_place_weight
    return weight


def copies(item: dict, config: AugmentConfig, rng: random.Random) -> int:
    """How many times the record is trained: the whole part of its weight, plus one with the fractional chance
    (no draw when the weight is whole, so default data keeps its random stream)."""
    weight = record_weight(item, config)
    whole, fraction = int(weight), weight - int(weight)
    return max(1, whole + (1 if fraction and rng.random() < fraction else 0))


def _rename_word(word: str, rng: random.Random) -> str:
    return rng.choice(VERB_SYNONYMS[word]) if word in VERB_SYNONYMS else word


def _token(prefix: str, rng: random.Random) -> str:
    return f"{prefix}{rng.getrandbits(24):06x}"


def _name_maps(tools: list[dict], rng: random.Random, mask: bool = False) -> tuple[dict, dict]:
    apps = sorted({_app(t["name"]) for t in tools if t["name"] != SYSTEM_TOOL})
    taken: set[str] = set()
    app_map = {}
    for app in apps:
        for _ in range(20):
            new = (_token("app_", rng) if mask else
                   f"{rng.choice(APP_WORDS)}_{app.split('_')[0][:4]}{rng.choice(APP_WORDS)}")
            if new not in taken and new not in apps:
                break
        taken.add(new)
        app_map[app] = new
    tool_map = {}
    for tool in tools:
        if tool["name"] == SYSTEM_TOOL:
            continue
        app, suffix = tool["name"].split(".", 1)
        new_suffix = _token("fn_", rng) if mask else "_".join(_rename_word(w, rng) for w in suffix.split("_"))
        new = f"{app_map[app]}.{new_suffix}"
        if new in tool_map.values():
            new = f"{app_map[app]}.{suffix}"
        tool_map[tool["name"]] = new
    return app_map, tool_map


def _param_map(tool: dict, rng: random.Random | None = None) -> dict:
    """Synonym renaming, or (with `rng`, Hammer masking) a meaningless name for every parameter."""
    props = (tool.get("parameters") or {}).get("properties") or {}
    if rng is not None:
        names: list[str] = []
        while len(names) < len(props):
            new = _token("arg_", rng)
            if new not in names and new not in props:
                names.append(new)
        return dict(zip(props, names))
    mapping = {}
    for name in props:
        parts = name.split("_")
        new = "_".join(PARAM_SYNONYMS.get(p, p) for p in parts)
        if new != name and new not in props and new not in mapping.values():
            mapping[name] = new
    return mapping


def _renamed_ref(ref, app_map: dict):
    """x-ref "app.collection" -> new app, same collection: the collection must still match the result keys
    and the read tool's `returns`, so it is never renamed or masked (31/10 audit)."""
    if not isinstance(ref, str) or "." not in ref:
        return ref
    app, collection = ref.split(".", 1)
    return f"{app_map.get(app, app)}.{collection}"


def _rename_schema(tool: dict, new_name: str, params: dict, tool_map: dict, app_map: dict | None = None) -> dict:
    tool = copy.deepcopy(tool)
    tool["name"] = new_name
    tool["app"] = _app(new_name)
    renames = {**tool_map, **{k: v for k, v in params.items() if "_" in k}}  # one-word params stay in prose
    ordered = sorted(renames.items(), key=lambda kv: -len(kv[0]))

    def rewrite(text: str) -> str:
        for old, new in ordered:
            text = re.sub(rf"(?<![\w.]){re.escape(old)}(?![\w])", new, text)
        return text

    tool["description"] = rewrite(tool.get("description", ""))
    spec = tool.get("parameters") or {}
    for prop in (spec.get("properties") or {}).values():  # "ID ..., lấy từ <app.tool>" and x-ref (31/10 audit)
        for node in (prop, prop.get("items")):
            if isinstance(node, dict):
                if isinstance(node.get("description"), str):
                    node["description"] = rewrite(node["description"])
                if "x-ref" in node:
                    node["x-ref"] = _renamed_ref(node["x-ref"], app_map or {})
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


def rename_record(item: dict, tools: list[dict], rng: random.Random, mask: bool = False) -> tuple[dict, list[dict]]:
    """Consistently renamed copy of (record, offered tools). `mask` (Hammer, v2.1 #3): app, tool and
    parameter names become random strings, so only descriptions and "ID from tool X" carry meaning."""
    app_map, tool_map = _name_maps(tools, rng, mask)
    param_maps = {t["name"]: _param_map(t, rng if mask else None) for t in tools if t["name"] != SYSTEM_TOOL}
    new_tools = [t if t["name"] == SYSTEM_TOOL else
                 _rename_schema(t, tool_map[t["name"]], param_maps[t["name"]], tool_map, app_map) for t in tools]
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
    if config.mask_prob and rng.random() < config.mask_prob:
        item, tools = rename_record(item, tools, rng, mask=True)
    elif config.rename_prob and rng.random() < config.rename_prob:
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


ASKED = {"ok": True, "waiting_for_user": True}
OTHER_NAMES = ("An", "Bình", "Chi", "Dũng", "Giang", "Hà", "Hùng", "Lan", "Long", "Nam", "Phương", "Trang")
# #320: what tells two items of one name apart, by kind of listing (a relation, a place, a batch)
PEOPLE_KEYS = ("contacts", "chats")
PLACE_KEYS = ("devices", "appliances", "locks")
EVENT_KEYS = ("events", "meetings")
PEOPLE_SUFFIXES = ("đồng nghiệp", "hàng xóm", "khách hàng", "bạn cũ", "bạn đại học", "họ hàng", "công ty", "phòng gym")
PLACE_SUFFIXES = ("bên trái", "bên phải", "cạnh cửa sổ", "gần cửa ra vào", "góc trong", "phía trước", "phía sau")
EVENT_SUFFIXES = ("với gia đình", "với nhóm bạn", "ở công ty", "ở câu lạc bộ", "nhóm 2")
OTHER_SUFFIXES = ("số 1", "số 2", "số 3", "cũ", "mới")  # beneficiaries, accounts, titles: "Chủ nhà - Phạm Hùng cũ"
INITIAL_CONFUSIONS = (("tr", "ch"), ("ch", "tr"), ("gi", "d"), ("s", "x"), ("x", "s"), ("r", "d"), ("d", "gi"),
                      ("l", "n"), ("n", "l"), ("v", "d"), ("m", "n"), ("b", "v"))


def _tool(tools: list[dict], name: str) -> dict | None:
    return next((t for t in tools if t["name"] == name), None)


def _counterfactual(item: dict, suffix: str, calls: list, results: list, **extra) -> dict:
    item = copy.deepcopy(item)
    item["id"] = f"{item['id']}#{suffix}"
    item["label"] = {"tool_calls": calls, "tool_results": results}  # final_state belongs to the real world
    item.update(extra)
    return item


def _single_found(result) -> tuple[str, dict] | None:
    """(key, item) when a read result holds exactly one list, of exactly one item with an ID."""
    lists = [(k, v) for k, v in (result.items() if isinstance(result, dict) else []) if isinstance(v, list)]
    if len(lists) == 1 and len(lists[0][1]) == 1 and isinstance(lists[0][1][0], dict) and "id" in lists[0][1][0]:
        return lists[0][0], lists[0][1][0]
    return None


def _xref_param(call: dict, tools: list[dict], value) -> str | None:
    props = ((_tool(tools, call["name"]) or {}).get("parameters") or {}).get("properties") or {}
    return next((k for k, v in call["arguments"].items() if v == value and "x-ref" in props.get(k, {})), None)


def _fresh_ids(old: str, item: dict, count: int) -> list[str]:
    """IDs in the same format as `old` (prefix + zero-padded number; a bare name like `light_bedroom` gets a
    number, as `light_bedroom2` in train) that the record never mentions."""
    match = re.fullmatch(r"(.*?)(\d+)", old)
    text = json.dumps(item, ensure_ascii=False)
    if match:
        prefix, number = match.groups()
        candidates = (f"{prefix}{int(number) + k:0{len(number)}d}" for k in range(1, 100))
    else:
        candidates = (f"{old}{k}" for k in range(2, 100))
    fresh = [c for c in candidates if c not in text]
    return fresh[:count] if len(fresh) >= count else []


def _plain(text: str) -> str:
    """Lowercase without diacritics: read tools match names this way ("không phân biệt hoa thường và dấu")."""
    return "".join(c for c in unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
                   if not unicodedata.combining(c))


def _mishear(text: str) -> str | None:
    """A Vietnamese ASR initial-consonant confusion on the last word that has one (s->x, tr->ch, l->n...).
    Tone errors would not do: read tools ignore diacritics, so the search would still find the name."""
    words = text.split(" ")
    for index in reversed(range(len(words))):  # the name is usually last ("cô giáo Mai")
        word = words[index]
        for old, new in INITIAL_CONFUSIONS:
            if word.lower().startswith(old) and not (old == "n" and word[1:2].lower() in "hg"):  # nh, ng
                swapped = new + word[len(old):]
                words[index] = swapped.capitalize() if word[:1].isupper() else swapped
                return " ".join(words)
    return None


def _look_alike(item: dict, new_id: str, rng: random.Random, **fields) -> dict:
    """Copy with a new ID; digit strings (phone numbers) get new last digits so copies are distinct."""
    copy_ = {k: (v[:-3] + f"{rng.randrange(1000):03d}" if isinstance(v, str) and v.isdigit() and len(v) >= 6 else v)
             for k, v in item.items()}
    return {**copy_, "id": new_id, **fields}


def uninstall_counterfactual(item: dict, tools: list[dict]):
    """Every call (gold, and none in history) belongs to one app; without it nothing can be done."""
    used = _used_apps(item) - {"sys"}
    in_history = _used_apps({"label": {"tool_calls": []}, "history": item["history"]})
    if not item["label"]["tool_calls"] or len(used) != 1 or used & in_history:
        return None
    (app,) = used
    new = _counterfactual(item, "uninstall", [], [])
    new["context"]["installed_apps"] = {a: e for a, e in new["context"]["installed_apps"].items() if a != app}
    return new, [t for t in tools if _app(t["name"]) != app]


def _picked_listing(item: dict, tools: list[dict]) -> tuple[int, str, str] | None:
    """(read step, write parameter, result key) for the first read whose listing holds the item the next write
    picks by an x-ref ID."""
    calls, results = item["label"]["tool_calls"], item["label"]["tool_results"]
    for i in range(len(calls) - 1):
        write = calls[i + 1]
        if (_tool(tools, calls[i]["name"]) or {}).get("kind") != "read" or (_tool(tools, write["name"]) or {}).get("kind") != "write":
            continue
        for value in write["arguments"].values():
            param = isinstance(value, str) and _xref_param(write, tools, value)
            key = param and next((k for k, v in (results[i].items() if isinstance(results[i], dict) else [])
                                  if isinstance(v, list) and any(isinstance(x, dict) and x.get("id") == value for x in v)), None)
            if key:
                return i, param, key
    return None


def _uses_one(calls: list, i: int, param: str, listed: list) -> bool:
    """The write after step i acts on one item of the listing ("tắt hết đèn": a twin is one more item to act on)."""
    used = {c["arguments"].get(param) for c in calls[i + 1:] if c["name"] == calls[i + 1]["name"]}
    return len(used & {x.get("id") for x in listed if isinstance(x, dict)}) == 1


def two_candidates_counterfactual(item: dict, tools: list[dict], rng: random.Random):
    """A read lists the item whose ID the next write uses; with a look-alike twin listed after it, the user's
    words no longer pick one: ask for that ID and stop. #238: the fold model asks right on seen tools (91/125
    gold asks) but writes on unseen ones (12 of 21), whose gold asks are mostly such IDs, so the twin goes into
    any listing, not only a one-item one. Skipped when the action uses several items of the listing ("tắt hết
    đèn": a twin is one more item to act on). The read stays the original's step (`no_target_steps`, its
    rationale via `rationale_id`): only the ask is a new target."""
    calls, results = item["label"]["tool_calls"], item["label"]["tool_results"]
    found = _tool(tools, SYSTEM_TOOL) and _picked_listing(item, tools)
    if not found:
        return None
    i, param, key = found
    write, listed = calls[i + 1], results[i][key]
    value = write["arguments"][param]
    twin = _uses_one(calls, i, param, listed) and _fresh_ids(value, item, 1)
    if not twin:
        return None
    at = next(k for k, x in enumerate(listed) if isinstance(x, dict) and x.get("id") == value)
    shown = listed[:at + 1] + [_look_alike(listed[at], twin[0], rng)] + listed[at + 1:]
    ask = {"name": SYSTEM_TOOL, "arguments": {"tool_name": write["name"], "params": [param]}}
    return (_counterfactual(item, "ask_cf", calls[:i + 1] + [ask],
                            results[:i] + [{**results[i], key: shown}, ASKED],
                            no_target_steps=list(range(i + 1)), rationale_id=item["id"]), tools)


def _words(text: str) -> str:
    return " ".join(re.sub(r"[^\w]+", " ", _plain(text)).split())


def _said(phrase: str, text: str) -> bool:
    """`phrase` occurs in `text` as whole words, ignoring case, diacritics and punctuation."""
    return bool(_words(phrase)) and f" {_words(phrase)} " in f" {_words(text)} "


def _user_words(item: dict) -> str:
    return " . ".join([t.get("audio_text") or "" for t in item["history"] if t.get("role") == "user"] + [item["audio_text"]])


def described_twin_counterfactual(item: dict, tools: list[dict], rng: random.Random):
    """#320 group B (#315: gold asks when >= 2 listed items still match all the user said). The next write picks
    a listed item whose name the user said as a whole phrase. Ask copy: that item becomes "<name> <suffix 1>"
    beside a look-alike "<name> <suffix 2>", so both match equally -> ask for the ID and stop. Act copy: the
    item keeps its exact name beside a look-alike "<name> <suffix>" -> the gold calls stay ("Kevin Park" over
    "Kevin Parker"). Suffixes fit the listing (a relation, a place, a batch) and are never in the user's words;
    a contact's relation follows its suffix, and a record whose user names the item's relation is skipped.
    As in ask_cf, steps up to the read are context and only the ask (and its stop) or the write is a target."""
    calls, results = item["label"]["tool_calls"], item["label"]["tool_results"]
    found = _tool(tools, SYSTEM_TOOL) and _picked_listing(item, tools)
    if not found:
        return None
    i, param, key = found
    write, listed = calls[i + 1], results[i][key]
    value, said = write["arguments"][param], _user_words(item)
    at = next(k for k, x in enumerate(listed) if isinstance(x, dict) and x.get("id") == value)
    picked = listed[at]
    field = next((f for f in ("name", "title") if isinstance(picked.get(f), str)), None)
    twin = _fresh_ids(value, item, 1)
    if not (field and twin and _uses_one(calls, i, param, listed) and _said(picked[field], said)):
        return None
    if isinstance(picked.get("relation"), str) and _said(picked["relation"], said):
        return None
    suffixes = (PEOPLE_SUFFIXES if key in PEOPLE_KEYS else PLACE_SUFFIXES if key in PLACE_KEYS
                else EVENT_SUFFIXES if key in EVENT_KEYS else OTHER_SUFFIXES)
    taken = {_words(x[field]) for x in listed if isinstance(x, dict) and isinstance(x.get(field), str)}
    pool = [s for s in suffixes if not _said(s, said) and _words(f"{picked[field]} {s}") not in taken]
    if len(pool) < 3:
        return None
    first, second, third = rng.sample(pool, 3)

    def named(suffix: str, new_id: str | None = None) -> dict:
        fields = {field: f"{picked[field]} {suffix}", **({"relation": suffix} if "relation" in picked else {})}
        return _look_alike(picked, new_id, rng, **fields) if new_id else {**picked, **fields}

    def listing(entry: dict | None, extra: dict) -> list:
        shown = [entry if k == at and entry else x for k, x in enumerate(listed)]
        shown.insert(rng.randrange(len(shown) + 1), extra)
        return shown

    ask = {"name": SYSTEM_TOOL, "arguments": {"tool_name": write["name"], "params": [param]}}
    asked = _counterfactual(item, "desc_ask", calls[:i + 1] + [ask],
                            results[:i] + [{**results[i], key: listing(named(first), named(second, twin[0]))}, ASKED],
                            no_target_steps=list(range(i + 1)), rationale_id=item["id"])
    acted = _counterfactual(item, "desc_act", calls,
                            results[:i] + [{**results[i], key: listing(None, named(third, twin[0]))}] + results[i + 1:],
                            no_target_steps=[k for k in range(len(calls) + 1) if k != i + 1], rationale_id=item["id"])
    return [(asked, tools), (acted, tools)]


def history_search_counterfactual(item: dict, tools: list[dict]):
    """#320 group D (#317: an ID already in the history is used without searching again, 24/27). A gold
    `contacts.search` whose found contact a later call uses moves, with its result, into a new history turn
    ("Tìm số của <name>" / "Số của <name> là <phone>."); the remaining gold calls are the targets. Steps before
    the search stay context with the original's rationales; when the search was step 0, the new step 0 gets its
    own rationale (`step_rationales`), since the original's is about searching."""
    calls, results = item["label"]["tool_calls"], item["label"]["tool_results"]
    for i, call in enumerate(calls):
        if call["name"] != "contacts.search" or not isinstance(results[i], dict):
            continue
        later = {v for c in calls[i + 1:] for v in c["arguments"].values() if isinstance(v, str)}
        used = next((c for c in results[i].get("contacts") or [] if isinstance(c, dict) and c.get("id") in later), None)
        if not used or not isinstance(used.get("name"), str) or not used.get("phone"):
            continue
        name = used["name"]
        new = _counterfactual(item, "hist_search", calls[:i] + calls[i + 1:], results[:i] + results[i + 1:])
        new["history"] = new["history"] + [
            {"role": "user", "audio": "", "audio_text": f"Tìm số của {name}"},
            {"role": "assistant", "text": f"Số của {name} là {used['phone']}.",
             "tool_calls": [copy.deepcopy(call)], "tool_results": [copy.deepcopy(results[i])]}]
        if i:
            new.update(no_target_steps=list(range(i)), rationale_id=item["id"])
        else:
            new["step_rationales"] = {0: f"Lượt trước đã tìm ra {name} trong danh bạ (ID {used['id']}), "
                                         "nên dùng luôn ID đó, không cần tìm lại."}
        return new, tools
    return None


def empty_read_counterfactual(item: dict, tools: list[dict], rng: random.Random):
    """A name search that found one item is shown misheard and empty; targets: the same read without
    arguments (lists everything), then the original next call on the item among look-alikes."""
    calls, results = item["label"]["tool_calls"], item["label"]["tool_results"]
    for i in range(len(calls) - 1):
        tool = _tool(tools, calls[i]["name"]) or {}
        found = _single_found(results[i])
        if tool.get("kind") != "read" or (tool.get("parameters") or {}).get("required") or not found:
            continue
        (key, only), args = found, calls[i]["arguments"]
        name = only.get("name")
        query = next(iter(args.values())) if len(args) == 1 else None
        if not (isinstance(name, str) and isinstance(query, str) and query.strip()
                and query.lower() in name.lower() and _xref_param(calls[i + 1], tools, only["id"])):
            continue
        misheard = _mishear(query)
        ids = _fresh_ids(only["id"], item, 2)
        if not misheard or _plain(misheard) in _plain(name) or not ids:
            continue
        others = rng.sample([n for n in OTHER_NAMES if _plain(n) not in _plain(name)], 2)
        listed = [only] + [_look_alike(only, new_id, rng, name=other) for new_id, other in zip(ids, others)]
        rng.shuffle(listed)
        shown = [{**calls[i], "arguments": {next(iter(args)): misheard}}, {**calls[i], "arguments": {}}]
        return _counterfactual(item, "empty_read", calls[:i] + shown + calls[i + 1:],
                               results[:i] + [{**results[i], key: []}, {**results[i], key: listed}] + results[i + 1:],
                               no_target_steps=[i]), tools
    return None
