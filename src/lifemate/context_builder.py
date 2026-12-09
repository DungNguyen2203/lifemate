"""Chat messages for the P04 LLM contract, with a hard token budget (no silent truncation)."""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta

from .contracts import Observation, Request
from .vi_itn import NUMBER_WORDS, elapsed_minutes, find_vi_numbers, find_vi_times

MAX_CONTEXT_TOKENS = 16_384  # competition ceiling
# v1: prompt of LoRA v1-v3 (P22), kept byte-identical so those adapters see their training prompt.
# v2 (P30): calendar facts, read/write tags, explicit multi-call and no-redundant-read rules.
# v3 (L1 step 2, decision #105): v1 byte-identical + a value hint ("[gợi ý: số …; giờ …]") computed by
# vi_itn after every user turn, so spoken numbers/relative times reach the model already resolved.
# Training data must be rendered with the same version the deployed adapter uses.
# v4 (decision #124): v3 + one rule in the v1 system prompt: search with the user's exact words, list without
# arguments when there is nothing to filter (264/279 train gold queries are verbatim, 60% of reads take none).
# v5 (v2.1 #8, needs a decision issue before a submission uses it): v3 + description-first tool rendering
# ("[GHI]"/"[ĐỌC]" tags, "<param>: ID lấy từ kết quả <x-ref>" notes) + an elapsed-minutes hint ("từ X đến giờ").
# v6 (v5 plan T6-a, D2 #232): v3 + a 14-day weekday calendar line in the system context (from current_time).
PROMPT_VERSIONS = ("v1", "v2", "v3", "v4", "v5", "v6")
KIND_TAGS_V5 = {"read": "[ĐỌC] ", "write": "[GHI] ", "meta": ""}
WEEKDAYS = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật")
KIND_TAGS = {"read": "[đọc] ", "write": "[ghi] ", "meta": ""}

SYSTEM = """Bạn là trợ lý LifeMate trên điện thoại, thực hiện yêu cầu bằng các công cụ được cung cấp.
Mỗi lượt chỉ gọi tối đa một công cụ. Khi đã xong hoặc không cần làm gì thêm, trả lời ngắn bằng văn bản, không gọi công cụ.
Chỉ dùng ID lấy từ kết quả công cụ (x-ref), không tự bịa; cần ID thì gọi công cụ tìm/liệt kê trước. Với x-one-of, cung cấp ít nhất một nhóm tham số.
Ba trường hợp:
1. Đủ thông tin và có công cụ phù hợp: gọi lần lượt các công cụ cần thiết. Câu hỏi chỉ đọc (thời tiết, số dư, lịch...) vẫn phải gọi công cụ đọc.
2. Thiếu thông tin bắt buộc mà không tra được bằng công cụ: làm trước phần đã đủ thông tin (một phần), rồi gọi sys.ask_missing_info với tool_name là công cụ định dùng và params là tên các tham số còn thiếu; không đoán giá trị.
3. Yêu cầu ngoài phạm vi (không công cụ nào được cung cấp làm được): không gọi công cụ nào, chỉ trả lời bằng văn bản.
Kết quả {{"ok": true, "done": false}} nghĩa là chưa làm được gì, không phải đã xong.

Ngữ cảnh:
- Thời gian hiện tại: {current_time} ({timezone})
- Vị trí hiện tại: lat {lat}, lng {lng}
- Người dùng: {name}, thành phố {city}
- Địa chỉ nhà: {home_address}
- Địa chỉ cơ quan: {work_address}"""

V4_RULE = ("Khi tìm kiếm theo tên hoặc từ khoá, dùng đúng nguyên văn cụm từ người dùng nói (giữ cả danh xưng như "
           "\"Sếp\", \"cô giáo\"); không có gì để lọc thì gọi công cụ liệt kê không tham số.")
SYSTEM_V4 = SYSTEM.replace("Ba trường hợp:", V4_RULE + "\nBa trường hợp:", 1)

SYSTEM_V2 = """Bạn là trợ lý LifeMate trên điện thoại, thực hiện yêu cầu cuối của người dùng bằng các công cụ được cung cấp.
Mỗi lượt gọi một công cụ; chỉ gọi nhiều công cụ trong cùng một lượt khi chúng độc lập, không cần kết quả của nhau. Khi đã xong hoặc không cần làm gì thêm, trả lời ngắn bằng văn bản, không gọi công cụ.
Chỉ dùng ID lấy từ kết quả công cụ (x-ref), không tự bịa; cần ID thì gọi công cụ tìm/liệt kê trước. Với x-one-of, cung cấp ít nhất một nhóm tham số.
Chỉ gọi công cụ thật sự cần cho yêu cầu cuối: không gọi lại công cụ đọc đã có kết quả, không thêm tham số tùy chọn mà người dùng không nói. Công cụ [đọc] chỉ xem dữ liệu, [ghi] thay đổi dữ liệu.
Thời điểm ghi theo ISO-8601 đầy đủ giây và múi giờ, ví dụ {example_time}; ngày ghi YYYY-MM-DD; số điện thoại chỉ gồm chữ số.
Khoảng thời gian "từ X đến giờ/đến bây giờ" = thời gian hiện tại trừ X (ví dụ hiện tại 17:05, "từ bốn rưỡi" là 35 phút); "X nữa" = thời gian hiện tại cộng X; "kém 15" là trừ 15 phút của giờ đó.
Ba trường hợp:
1. Đủ thông tin và có công cụ phù hợp: gọi lần lượt các công cụ cần thiết. Câu hỏi chỉ đọc (thời tiết, số dư, lịch...) vẫn phải gọi công cụ đọc.
2. Thiếu thông tin bắt buộc mà không tra được bằng công cụ: làm trước phần đã đủ thông tin (một phần), rồi gọi sys.ask_missing_info với tool_name là công cụ định dùng và params là tên các tham số còn thiếu; không đoán giá trị.
3. Yêu cầu ngoài phạm vi (không công cụ nào được cung cấp làm được): không gọi công cụ nào, chỉ trả lời bằng văn bản.
Kết quả {{"ok": true, "done": false}} nghĩa là chưa làm được gì, không phải đã xong.

Ngữ cảnh:
- Thời gian hiện tại: {current_time} ({timezone}), {today}
- {relative_days}
- Tuần này: {this_week}
- Tuần sau: {next_week}
- Vị trí hiện tại: lat {lat}, lng {lng}
- Người dùng: {name}, thành phố {city}
- Địa chỉ nhà: {home_address}
- Địa chỉ cơ quan: {work_address}"""


class ContextBudgetError(ValueError):
    """Prompt plus generation reserve exceeds the context limit."""


def _dumps(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def _call(name: str, arguments: dict) -> dict:
    return {"type": "function", "function": {"name": name, "arguments": arguments}}


def _check_version(prompt_version: str) -> None:
    if prompt_version not in PROMPT_VERSIONS:
        raise ValueError(f"prompt_version must be one of {PROMPT_VERSIONS}")


def calendar_facts(current_time: str) -> dict:
    """Weekday and nearby dates computed from the sample's own current_time (an inference input)."""
    try:
        moment = datetime.fromisoformat(current_time)
    except (TypeError, ValueError):
        return {"today": "", "relative_days": "", "this_week": "", "next_week": "", "example_time": current_time}
    today = moment.date()
    label = lambda d: f"{WEEKDAYS[d.weekday()]} {d.isoformat()}"
    monday = today - timedelta(days=today.weekday())
    week = lambda start: ", ".join(label(start + timedelta(days=i)) for i in range(7))
    example = (moment.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)).isoformat(timespec="seconds")
    return {"today": label(today),
            "relative_days": "; ".join(f"{name}: {label(today + timedelta(days=n))}" for name, n in
                                       (("Hôm qua", -1), ("Ngày mai", 1), ("Ngày kia", 2))),
            "this_week": week(monday), "next_week": week(monday + timedelta(days=7)), "example_time": example}


def calendar_line(current_time: str) -> str:
    """v6: the 14 days from today with their weekdays, so "thứ ba tuần sau" is a lookup, not arithmetic."""
    try:
        today = datetime.fromisoformat(current_time).date()
    except (TypeError, ValueError):
        return ""
    days = [today + timedelta(days=n) for n in range(14)]
    return "- Lịch 14 ngày: " + ", ".join(f"{WEEKDAYS[d.weekday()]} {d.isoformat()}" + (" (hôm nay)" if d == today else "")
                                         for d in days)


def value_hints(text: str, current_time: str, elapsed: bool = False) -> str:
    """v3: numbers said in words and every resolvable time in `text`; "" when there is nothing to add.
    A number already written as digits adds nothing; an ambiguous clock ("tám giờ") is left out.
    Numbers inside time phrases ("tám giờ", "kém mười lăm", "hôm hai chín") belong to the time hint."""
    words = "|".join(sorted(NUMBER_WORDS, key=len, reverse=True))
    number = rf"(?:(?:{words}|\d+)\s*)+"
    plain = re.sub(rf"(?i)\b{number}(?=giờ|phút|tiếng|rưỡi\s+(?:sáng|trưa|chiều|tối|đêm)\b)"
                   rf"|\b(?:kém|hôm|ngày|tháng|thứ)\s+{number}", " ", text)
    # Below 10 a single word is rarely a slot value ("không" = not, "một việc", "tầng hai"); amounts are >= 10.
    numbers = [n for n in find_vi_numbers(plain) if n >= 10 and str(n) not in re.findall(r"\d+", text)]
    try:
        now = datetime.fromisoformat(current_time)
    except (TypeError, ValueError):
        now = None
    # A day without a clock ("mai", "tối nay") comes back at 00:00 and matched 8/304 train gold values: left out
    # (ponytail: so is a real "12 giờ đêm").
    times = [t for t in (find_vi_times(text, now) if now else []) if t is not None and (t.hour, t.minute) != (0, 0)]
    parts = [f"số {n}" for n in dict.fromkeys(numbers)]
    parts += [f"giờ {t.isoformat(timespec='seconds')}" for t in dict.fromkeys(times)]
    if elapsed and now is not None:  # v5: "từ X đến giờ" as minutes (v3/v4 hints stay byte-identical)
        minutes = elapsed_minutes(text, now)
        if minutes is not None:
            parts.append(f"đã {minutes} phút")
    return f"[gợi ý: {'; '.join(parts)}]" if parts else ""


def _user(text: str, current_time: str, prompt_version: str) -> str:
    hint = value_hints(text, current_time, elapsed=prompt_version == "v5") if prompt_version in ("v3", "v4", "v5", "v6") else ""
    return f"{text}\n{hint}" if hint else text


def to_chat_tools(tools: list[dict], prompt_version: str = "v1") -> list[dict]:
    """Catalog schemas -> chat-template tools. Parameters (incl. x-one-of/x-ref) pass through as-is."""
    _check_version(prompt_version)
    chat = []
    for tool in tools:
        description = tool.get("description", "")
        if prompt_version == "v2":
            description = KIND_TAGS.get(tool.get("kind"), "") + description
        elif prompt_version == "v5":
            description = KIND_TAGS_V5.get(tool.get("kind"), "") + description
            refs = [f"{name}: ID lấy từ kết quả {spec['x-ref']}"
                    for name, spec in ((tool.get("parameters") or {}).get("properties") or {}).items()
                    if isinstance(spec, dict) and spec.get("x-ref")]
            if refs:
                description += " (" + "; ".join(refs) + ")"
        if tool.get("returns"):
            description += f" (trả về: {tool['returns']})"
        chat.append({"type": "function", "function": {
            "name": tool["name"], "description": description, "parameters": tool["parameters"]}})
    return chat


def build_messages(request: Request, observations: list[Observation], prompt_version: str = "v1") -> list[dict]:
    """Tools are not messages: pass `to_chat_tools(tools, prompt_version)` to `render_prompt`."""
    _check_version(prompt_version)
    context = request.context
    profile, location = context["user_profile"], context["location"]
    fields = dict(current_time=context["current_time"], timezone=context["timezone"],
                  lat=location["lat"], lng=location["lng"],
                  **{k: profile.get(k, "") for k in ("name", "city", "home_address", "work_address")})
    if prompt_version == "v2":
        system = SYSTEM_V2.format(**fields, **calendar_facts(context["current_time"]))
    elif prompt_version == "v4":
        system = SYSTEM_V4.format(**fields)
    else:
        system = SYSTEM.format(**fields)
    if prompt_version == "v6" and (line := calendar_line(context["current_time"])):
        system = system.replace("\n- Vị trí", f"\n{line}\n- Vị trí", 1)
    messages: list[dict] = [{"role": "system", "content": system}]
    for turn in request.history:
        if turn["role"] == "user":
            messages.append({"role": "user", "content": _user(turn["text"], context["current_time"], prompt_version)})
            continue
        message = {"role": "assistant", "content": turn["text"]}
        if turn.get("tool_calls"):
            message["tool_calls"] = [_call(c["name"], c["arguments"]) for c in turn["tool_calls"]]
        messages.append(message)
        messages += [{"role": "tool", "content": _dumps(r)} for r in turn.get("tool_results", [])]
    messages.append({"role": "user", "content": _user(request.text, context["current_time"], prompt_version)})
    for observation in observations:
        messages.append({"role": "assistant", "content": "",
                         "tool_calls": [_call(observation.call.name, observation.call.arguments)]})
        result = observation.result if observation.executed else {"executed": False, **observation.result}
        messages.append({"role": "tool", "content": _dumps(result)})
    return messages


def attach_rationales(messages: list[dict], rationales: list) -> list[dict]:
    """#177: `rationales[k]` becomes `reasoning_content` of the k-th assistant turn of this sample (the turns
    after the last user message), so the chat template renders that step's <think> block exactly as it was
    generated or trained and the record's steps share one prefix again. None leaves the turn without one
    (the template renders an empty block). Earlier-turn (history) assistant messages are never touched."""
    last_user = max(i for i, m in enumerate(messages) if m["role"] == "user")
    turns = [m for m in messages[last_user + 1:] if m["role"] == "assistant"]
    if len(rationales) > len(turns):
        raise ValueError(f"{len(rationales)} rationales for {len(turns)} assistant turns of this sample")
    for turn, text in zip(turns, rationales):
        if text:
            turn["reasoning_content"] = text.strip()  # the template applies |trim; keep the target identical
    return messages


def render_prompt(messages: list[dict], chat_tools: list[dict], tokenizer, *,
                  max_context_tokens: int = MAX_CONTEXT_TOKENS, max_new_tokens: int = 256,
                  template_kwargs: dict | None = None) -> tuple[str, int]:
    """Render with the model's own chat template and count real tokens; raise if over budget.

    `template_kwargs` reach the chat template, e.g. {"enable_thinking": false} for hybrid models."""
    if not 0 < max_new_tokens < max_context_tokens <= MAX_CONTEXT_TOKENS:
        raise ValueError("need 0 < max_new_tokens < max_context_tokens <= 16384")
    text = tokenizer.apply_chat_template(messages, tools=chat_tools or None,
                                         add_generation_prompt=True, tokenize=False, **(template_kwargs or {}))
    count = len(tokenizer(text, add_special_tokens=False).input_ids)
    if count + max_new_tokens > max_context_tokens:
        raise ContextBudgetError(f"{count} prompt + {max_new_tokens} reserve > {max_context_tokens} tokens")
    return text, count
