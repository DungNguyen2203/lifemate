"""P34: synthetic apps and trajectories for unseen-tool generalisation. Training only.

A teacher LLM (open weights, run locally; AUTHORIZATION §15b) invents apps in the catalog format
and then records in the `train.jsonl` format. Nothing here reads public/private data or the SDK:
the format exemplars are train catalog entries. Every teacher output is checked before use:
- apps: catalog shape, snake_case names, valid parameter schemas, no clash with existing names;
- records: offered tools only, schema-valid arguments in the gold forms (ISO date-time with
  offset, `HH:MM`), `ask_missing_info` naming real parameters and ending the turn, every `x-ref`
  value already present in an earlier tool result (IDs are looked up, never invented), and one
  successful result per call.
Synthetic records have no audio; training uses their `audio_text` like gold transcripts.
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

SYSTEM_TOOL = "sys.ask_missing_info"
NAME = re.compile(r"^[a-z][a-z0-9_]*$")
TYPES = {"string", "integer", "number", "boolean", "array", "object"}
FORMATS = {"date": re.compile(r"^\d{4}-\d{2}-\d{2}$"),
           "date-time": re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$"),
           "time": re.compile(r"^\d{2}:\d{2}$")}
# D1 (#65): domains come from a teacher-made taxonomy of common Vietnamese app types, listed per
# app-store category (the old hand list mirrored public-only apps). Nobody reads the public catalog here.
TAXONOMY = Path(__file__).resolve().parent / "synth_taxonomy.json"
STORE_CATEGORIES = ("Tài chính", "Mua sắm", "Du lịch và địa phương", "Sức khỏe và thể hình", "Y tế", "Giáo dục",
                    "Đồ ăn và thức uống", "Nhà ở và gia đình", "Giải trí", "Âm nhạc và âm thanh", "Tin tức và tạp chí",
                    "Thể thao", "Phong cách sống", "Bản đồ và dẫn đường", "Năng suất", "Công cụ", "Giao tiếp",
                    "Mạng xã hội", "Ô tô và xe cộ", "Kinh doanh", "Nuôi dạy con", "Làm đẹp", "Sự kiện", "Thời tiết",
                    "Sách và tài liệu tham khảo", "Nhiếp ảnh", "Video", "Hẹn hò", "Nhà đất", "Nghệ thuật và thiết kế")


def taxonomy_prompt(category: str, count: int) -> str:
    return (f"Liệt kê {count} loại ứng dụng điện thoại phổ biến ở Việt Nam thuộc danh mục \"{category}\" của cửa hàng "
            "ứng dụng. Mỗi loại là một cụm từ tiếng Việt ngắn mô tả chức năng chung, không dùng tên thương hiệu. "
            "Trả về đúng một JSON {\"domains\": [...]}. Không giải thích thêm.")


def load_domains(path: Path = TAXONOMY) -> tuple[str, ...]:
    domains = tuple(d["name"] for d in json.loads(Path(path).read_text(encoding="utf-8"))["domains"])
    if not domains:
        raise ValueError(f"{path}: empty taxonomy")
    return domains


SCENARIOS = {
    "act": "Người dùng yêu cầu một việc làm được ngay; thường phải tra cứu (công cụ đọc) để lấy ID rồi mới gọi công cụ ghi.",
    "multi": "Người dùng yêu cầu hai việc liên quan trong một câu; cần 3-5 lời gọi công cụ.",
    "read_only": "Người dùng chỉ hỏi thông tin; chỉ gọi công cụ đọc phù hợp.",
    "ask_missing": "Thiếu một tham số bắt buộc không tra được bằng công cụ (ví dụ giờ, số tiền, nội dung); làm phần đã đủ "
                   "thông tin rồi gọi sys.ask_missing_info với tool_name và params là tên tham số còn thiếu.",
    "out_of_scope": "Yêu cầu mà không công cụ nào được cài làm được; tool_calls và tool_results đều rỗng.",
}
SCENARIO_WEIGHTS = {"act": 0.4, "multi": 0.2, "read_only": 0.15, "ask_missing": 0.15, "out_of_scope": 0.1}


def extract_json(text: str):
    """First JSON object in a teacher reply (code fences and prose around it are ignored)."""
    decoder = json.JSONDecoder()
    for start in [m.start() for m in re.finditer(r"\{", text)]:
        try:
            value, _ = decoder.raw_decode(text[start:])
            return value
        except json.JSONDecodeError:
            continue
    raise ValueError("no JSON object in teacher output")


def _schema_errors(name: str, spec: dict) -> list[str]:
    errors = []
    if spec.get("type") not in TYPES:
        errors.append(f"{name}: bad type {spec.get('type')!r}")
    if "enum" in spec and (not isinstance(spec["enum"], list) or not spec["enum"]):
        errors.append(f"{name}: enum must be a non-empty list")
    if spec.get("format") and spec["format"] not in FORMATS:
        errors.append(f"{name}: unknown format")
    if spec.get("x-match") and (spec["x-match"] != "fuzzy" or spec.get("type") != "string"):
        errors.append(f"{name}: x-match fuzzy only on strings")
    if "x-ref" in spec and not isinstance(spec["x-ref"], str):
        errors.append(f"{name}: x-ref must be a string")
    return errors


def app_errors(app: dict, taken: set[str]) -> list[str]:
    """Problems with one invented app; `taken` = tool names that already exist (train catalog)."""
    if not isinstance(app, dict) or not NAME.match(str(app.get("id", ""))) or app.get("id") == "sys":
        return ["app id must be snake_case and not 'sys'"]
    errors = []
    tools = app.get("tools")
    if not isinstance(tools, list) or not tools:
        return [f"{app['id']}: no tools"]
    for tool in tools:
        name = tool.get("name", "") if isinstance(tool, dict) else ""
        if not name.startswith(app["id"] + ".") or not NAME.match(name.split(".", 1)[1]):
            errors.append(f"bad tool name {name!r}")
            continue
        if name in taken:
            errors.append(f"{name}: already exists")
        if tool.get("kind") not in ("read", "write") or not isinstance(tool.get("description"), str):
            errors.append(f"{name}: kind read/write and a description are required")
        spec = tool.get("parameters")
        if not isinstance(spec, dict) or spec.get("type") != "object":
            errors.append(f"{name}: parameters must be an object schema")
            continue
        props = spec.get("properties") or {}
        for key, value in props.items():
            errors += _schema_errors(f"{name}.{key}", value) if isinstance(value, dict) else [f"{name}.{key}: not a schema"]
        if not set(spec.get("required", [])) <= set(props):
            errors.append(f"{name}: required names unknown parameters")
        if any(not set(group) <= set(props) for group in spec.get("x-one-of", [])):
            errors.append(f"{name}: x-one-of names unknown parameters")
    return errors


def _value_errors(key: str, value, spec: dict) -> list[str]:
    kind = spec.get("type")
    checks = {"string": lambda v: isinstance(v, str), "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
              "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
              "boolean": lambda v: isinstance(v, bool), "array": lambda v: isinstance(v, list),
              "object": lambda v: isinstance(v, dict)}
    if kind in checks and not checks[kind](value):
        return [f"{key}: expected {kind}"]
    if spec.get("enum") and value not in spec["enum"]:
        return [f"{key}: not in enum"]
    if spec.get("format") in FORMATS and not FORMATS[spec["format"]].match(str(value)):
        return [f"{key}: not {spec['format']} in the gold form"]
    return []


def call_errors(call: dict, tool: dict) -> list[str]:
    spec = tool.get("parameters") or {}
    props = spec.get("properties") or {}
    arguments = call.get("arguments")
    if not isinstance(arguments, dict):
        return ["arguments must be an object"]
    errors = [f"unknown parameter {k}" for k in arguments if k not in props]
    errors += [f"missing {k}" for k in spec.get("required", []) if arguments.get(k) in (None, "", [], {})]
    groups = spec.get("x-one-of") or []
    if groups and not any(all(arguments.get(k) not in (None, "", [], {}) for k in g) for g in groups):
        errors.append("no x-one-of group given")
    for key, value in arguments.items():
        if key in props:
            errors += _value_errors(key, value, props[key])
    return errors


def record_errors(record: dict, tools: dict[str, dict]) -> list[str]:
    """`tools`: offered tool name -> schema (installed tools plus sys.ask_missing_info)."""
    errors = []
    if not isinstance(record.get("audio_text"), str) or not record["audio_text"].strip():
        errors.append("audio_text missing")
    label = record.get("label") or {}
    calls, results = label.get("tool_calls"), label.get("tool_results")
    if not isinstance(calls, list) or not isinstance(results, list) or len(calls) != len(results):
        return errors + ["tool_calls and tool_results must be lists of equal length"]
    seen = json.dumps([t.get("tool_results", []) for t in record.get("history", [])], ensure_ascii=False)
    for index, (call, result) in enumerate(zip(calls, results)):
        name = call.get("name") if isinstance(call, dict) else None
        if name not in tools:
            errors.append(f"call {index}: tool {name!r} not offered")
            continue
        errors += [f"call {index}: {e}" for e in call_errors(call, tools[name])]
        if not isinstance(result, dict) or result.get("ok") is not True:
            errors.append(f"call {index}: gold result must be ok")
        if name == SYSTEM_TOOL:
            target = tools.get(call["arguments"].get("tool_name"))
            params = call["arguments"].get("params")
            if target is None or target["name"] == SYSTEM_TOOL or not isinstance(params, list) or not params \
                    or not set(params) <= set((target.get("parameters") or {}).get("properties", {})):
                errors.append(f"call {index}: ask must name an offered tool and its real parameters")
            if index != len(calls) - 1:
                errors.append(f"call {index}: ask must be the last call")
        for key, value in call["arguments"].items():
            spec = ((tools[name].get("parameters") or {}).get("properties") or {}).get(key, {})
            if "x-ref" in spec and json.dumps(value, ensure_ascii=False) not in seen:
                errors.append(f"call {index}: {key}={value!r} was not returned by an earlier tool")
        seen += json.dumps(result, ensure_ascii=False)
    return errors


def app_prompt(domain: str, count: int, exemplars: list[dict]) -> str:
    return (f"Thiết kế {count} ứng dụng điện thoại MỚI cho trợ lý giọng nói tiếng Việt, lĩnh vực: {domain}.\n"
            "Trả về đúng một JSON {\"apps\": [...]} theo định dạng catalog giống hệt ví dụ sau "
            "(id, name_vi, group, description, tools[name, kind, description, parameters, returns, app]):\n"
            f"{json.dumps({'apps': exemplars}, ensure_ascii=False)}\n"
            "Quy tắc: id snake_case tiếng Anh; tên tool là <id>.<động_từ>; mỗi app 3-6 tool gồm cả read và write; "
            "parameters là JSON Schema (type, description, enum, format date-time/date/time, minimum); dùng "
            "required, x-one-of khi có nhiều cách định danh, x-ref cho ID lấy từ dữ liệu app (ví dụ \"<id>.items\"), "
            "x-match: fuzzy cho văn bản tự do; mô tả tiếng Việt ngắn gọn. Không giải thích thêm.")


def record_prompt(tools: list[dict], context: dict, scenario: str, history_turns: int) -> str:
    shown = {k: context[k] for k in ("current_time", "timezone", "location", "user_profile")}
    return ("Tạo một mẫu hội thoại huấn luyện cho trợ lý giọng nói tiếng Việt dùng công cụ.\n"
            f"Ngữ cảnh người dùng: {json.dumps(shown, ensure_ascii=False)}\n"
            f"Công cụ được cài: {json.dumps(tools, ensure_ascii=False)}\n"
            f"Tình huống: {SCENARIOS[scenario]}\n"
            f"Số lượt hội thoại trước đó: {history_turns} (mỗi lượt gồm user rồi assistant; assistant có thể đã gọi công cụ). "
            "history chỉ gồm các lượt ĐÃ XONG trước câu nói cuối; không chép câu nói cuối vào history. "
            "audio_text là lời NGƯỜI DÙNG nói với trợ lý (yêu cầu, hỏi, trả lời câu hỏi của trợ lý), không bao giờ "
            "là lời trợ lý báo kết quả hay hỏi lại người dùng.\n"
            "Trả về đúng một JSON: {\"history\": [{\"role\": \"user\", \"audio_text\": ...}, {\"role\": \"assistant\", "
            "\"text\": ..., \"tool_calls\": [...], \"tool_results\": [...]}], \"audio_text\": <câu nói cuối của người "
            "dùng, văn nói tự nhiên>, \"tool_calls\": [{\"name\", \"arguments\"}], \"tool_results\": [{\"ok\": true, ...}]}.\n"
            "Quy tắc: chỉ dùng công cụ được cài và sys.ask_missing_info; tham số đúng schema, chỉ thêm tham số tùy chọn "
            "khi người dùng nói; thời điểm dạng 2026-11-16T17:00:00+07:00 tính từ thời gian hiện tại; mọi ID (x-ref) "
            "phải xuất hiện trong một tool_results trước đó; kết quả công cụ thực tế, nhất quán; không giải thích thêm.")


def verify_prompt(record: dict, tools: list[dict], step: int) -> str:
    """D3: teacher B sees what an inference planner would: request, context, offered tools and the
    calls/results already made (teacher A's first `step` ones); it answers the next call or done."""
    shown = {k: record["context"][k] for k in ("current_time", "timezone", "location", "user_profile")}
    done = [{"call": c, "result": r} for c, r in zip(record["label"]["tool_calls"][:step],
                                                     record["label"]["tool_results"][:step])]
    return ("Bạn là trợ lý giọng nói tiếng Việt điều khiển ứng dụng bằng công cụ.\n"
            f"Ngữ cảnh: {json.dumps(shown, ensure_ascii=False)}\n"
            f"Công cụ: {json.dumps(tools, ensure_ascii=False)}\n"
            f"Hội thoại trước: {json.dumps(record['history'], ensure_ascii=False)}\n"
            f"Người dùng nói: {record['audio_text']}\n"
            f"Các lời gọi đã thực hiện và kết quả: {json.dumps(done, ensure_ascii=False)}\n"
            "Trả về đúng một JSON cho lời gọi tiếp theo {\"name\": ..., \"arguments\": {...}}, hoặc {\"done\": true} "
            "nếu không cần gọi thêm. Chỉ dùng công cụ được cung cấp; ID phải lấy từ kết quả trước đó; thiếu thông tin "
            "bắt buộc thì gọi sys.ask_missing_info. Không giải thích thêm.")


def rationale_prompt(record: dict, tools: list[dict], step: int) -> str:
    """#148: the teacher sees what verify_prompt shows plus the gold next action, and only explains it."""
    calls = record["label"]["tool_calls"]
    gold = json.dumps(calls[step], ensure_ascii=False) if step < len(calls) else "dừng, không gọi thêm công cụ"
    # 7792: full schemas of every installed tool overflow the teacher's 8192-token window; tools the record
    # never calls only need their name and description for the explanation
    used = {c["name"] for c in calls} | {c["name"] for t in record["history"] for c in t.get("tool_calls") or []}
    tools = [t if t["name"] in used else {"name": t["name"], "description": t.get("description", "")} for t in tools]
    head =verify_prompt(record, tools, step).rsplit("\nTrả về đúng một JSON", 1)[0]
    return (f"{head}\nBước tiếp theo đúng là: {gold}\n"
            "Viết 1-2 câu tiếng Việt ngắn (tối đa 25 từ) giải thích vì sao bước tiếp theo là như vậy: người dùng "
            "muốn gì, thông tin nào đã có hoặc còn thiếu, giá trị lấy từ đâu. Không nêu tên công cụ, không nêu tên "
            "tham số, không viết JSON lời gọi. Trả về đúng JSON {\"rationale\": \"...\"}.")


def free_rationale_prompt(record: dict, tools: list[dict]) -> str:
    """L3 R1 (#214, plan v4 §4.1): the teacher sees only what the planner sees at step 0 (no gold) and reasons
    BEFORE it decides; the rationale is kept only if the decision it led to equals gold (code check), so it is
    not an answer-conditioned rationalization (2607.14552). Every tool is shown the same compact way (name,
    description, parameter names), so which tools get full schemas cannot leak the gold call."""
    compact = [{"name": t["name"], "description": t.get("description", ""),
                "params": sorted(((t.get("parameters") or {}).get("properties") or {})),
                "required": (t.get("parameters") or {}).get("required", [])} for t in tools]
    head = verify_prompt(record, compact, 0).rsplit("\nTrả về đúng một JSON", 1)[0]
    return (f"{head}\nTrước hết tự suy luận 1-2 câu tiếng Việt ngắn (tối đa 25 từ): người dùng muốn gì, thông tin "
            "nào đã có hoặc còn thiếu, giá trị lấy từ đâu. Không nêu tên công cụ, không nêu tên tham số. Sau đó mới "
            "quyết định bước tiếp theo. Trả về đúng một JSON {\"rationale\": \"...\", \"next\": {\"name\": ..., "
            "\"arguments\": {...}}}, hoặc {\"rationale\": \"...\", \"next\": {\"done\": true}} nếu không cần gọi "
            "công cụ. Chỉ dùng công cụ được cung cấp; thiếu thông tin bắt buộc thì gọi sys.ask_missing_info.")


def parse_free_rationale(reply: str):
    """(rationale, next decision as JSON text) of a free_rationale_prompt reply; (None, None) if malformed."""
    try:
        data = extract_json(reply)
    except ValueError:
        return None, None
    if not isinstance(data, dict) or not isinstance(data.get("rationale"), str) or not isinstance(data.get("next"), dict):
        return None, None
    return data["rationale"], json.dumps(data["next"], ensure_ascii=False)


def parse_rationale(reply: str):
    """7895: the teacher answered plain text, {"rationale": ...} or {"ration": ...} (3472/5086 lost to the
    strict key). Any one string value of a JSON object, or a reply without braces, is the rationale."""
    try:
        data = extract_json(reply)
    except ValueError:
        return None if "{" in reply else reply.strip()
    values = [v for v in data.values() if isinstance(v, str)] if isinstance(data, dict) else []
    return values[0] if len(values) == 1 else None


RATIONALE_PROMPT_MAX_CHARS = 20000  # ~7k tokens: room for the reply inside the teacher's 8192 window


def rationale_errors(text, tools: list[dict], gold: dict | None) -> list[str]:
    """Rationales must survive augmentation renames (P33): no tool or snake_case parameter names."""
    if not isinstance(text, str) or not text.strip():
        return ["empty"]
    errors = []
    if len(text.split()) > 35:
        errors.append("longer than 35 words")
    if any(c in text for c in "<>{}"):
        errors.append("markup or JSON")
    lowered = text.lower()
    names = {t["name"] for t in tools} | ({gold["name"]} if isinstance((gold or {}).get("name"), str) else set())
    errors += [f"names tool {name}" for name in sorted(names) if name.lower() in lowered]
    errors += [f"names parameter {k}" for k in (gold or {}).get("arguments", {})
               if "_" in k and re.search(rf"\b{re.escape(k.lower())}\b", lowered)]
    return errors


def assemble_record(index: int, reply: dict, context: dict, installed: dict) -> dict:
    """Teacher reply -> one record in the train.jsonl format (no audio files exist)."""
    sid = f"synth_{index:05d}"
    history, users = [], 0
    for turn in reply.get("history") or []:
        if turn.get("role") == "user":
            users += 1
            history.append({"role": "user", "audio": f"synthetic/{sid}_u{users}.wav", "audio_text": turn.get("audio_text", "")})
        elif turn.get("role") == "assistant":
            history.append({k: turn[k] for k in ("role", "text", "tool_calls", "tool_results") if k in turn})
    return {"id": sid, "audio": f"synthetic/{sid}.wav", "audio_text": reply.get("audio_text", ""),
            "context": {**{k: context[k] for k in ("current_time", "timezone", "location", "user_profile")},
                        "installed_apps": installed},
            "history": history,
            "label": {"tool_calls": reply.get("tool_calls") or [], "tool_results": reply.get("tool_results") or [],
                      "final_state": {}},
            "synthetic": True}


def history_errors(record: dict, tools: dict[str, dict]) -> list[str]:
    errors = []
    for turn in record["history"]:
        if turn["role"] == "user" and not str(turn.get("audio_text", "")).strip():
            errors.append("history user turn without text")
        elif turn["role"] == "user" and " ".join(turn["audio_text"].split()) == " ".join(record["audio_text"].split()):
            errors.append("history already contains the current request")  # pilot 7733: 63/200 records
        for call in turn.get("tool_calls") or []:
            if call.get("name") not in tools:
                errors.append(f"history call {call.get('name')!r} not offered")
    return errors


def pick_scenario(rng: random.Random) -> str:
    return rng.choices(list(SCENARIO_WEIGHTS), weights=list(SCENARIO_WEIGHTS.values()))[0]
