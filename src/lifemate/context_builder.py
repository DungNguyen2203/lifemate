"""Chat messages for the P04 LLM contract, with a hard token budget (no silent truncation)."""
from __future__ import annotations

import json

from .contracts import Observation, Request

MAX_CONTEXT_TOKENS = 16_384  # competition ceiling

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


class ContextBudgetError(ValueError):
    """Prompt plus generation reserve exceeds the context limit."""


def _dumps(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def _call(name: str, arguments: dict) -> dict:
    return {"type": "function", "function": {"name": name, "arguments": arguments}}


def to_chat_tools(tools: list[dict]) -> list[dict]:
    """Catalog schemas -> chat-template tools. Parameters (incl. x-one-of/x-ref) pass through as-is."""
    chat = []
    for tool in tools:
        description = tool.get("description", "")
        if tool.get("returns"):
            description += f" (trả về: {tool['returns']})"
        chat.append({"type": "function", "function": {
            "name": tool["name"], "description": description, "parameters": tool["parameters"]}})
    return chat


def build_messages(request: Request, observations: list[Observation]) -> list[dict]:
    """Tools are not messages: pass `to_chat_tools(tools)` to `render_prompt`."""
    context = request.context
    profile, location = context["user_profile"], context["location"]
    system = SYSTEM.format(current_time=context["current_time"], timezone=context["timezone"],
                           lat=location["lat"], lng=location["lng"], **{
                               k: profile.get(k, "") for k in ("name", "city", "home_address", "work_address")})
    messages: list[dict] = [{"role": "system", "content": system}]
    for turn in request.history:
        if turn["role"] == "user":
            messages.append({"role": "user", "content": turn["text"]})
            continue
        message = {"role": "assistant", "content": turn["text"]}
        if turn.get("tool_calls"):
            message["tool_calls"] = [_call(c["name"], c["arguments"]) for c in turn["tool_calls"]]
        messages.append(message)
        messages += [{"role": "tool", "content": _dumps(r)} for r in turn.get("tool_results", [])]
    messages.append({"role": "user", "content": request.text})
    for observation in observations:
        messages.append({"role": "assistant", "content": "",
                         "tool_calls": [_call(observation.call.name, observation.call.arguments)]})
        result = observation.result if observation.executed else {"executed": False, **observation.result}
        messages.append({"role": "tool", "content": _dumps(result)})
    return messages


def render_prompt(messages: list[dict], chat_tools: list[dict], tokenizer, *,
                  max_context_tokens: int = MAX_CONTEXT_TOKENS, max_new_tokens: int = 256) -> tuple[str, int]:
    """Render with the model's own chat template and count real tokens; raise if over budget."""
    if not 0 < max_new_tokens < max_context_tokens <= MAX_CONTEXT_TOKENS:
        raise ValueError("need 0 < max_new_tokens < max_context_tokens <= 16384")
    text = tokenizer.apply_chat_template(messages, tools=chat_tools or None,
                                         add_generation_prompt=True, tokenize=False)
    count = len(tokenizer(text, add_special_tokens=False).input_ids)
    if count + max_new_tokens > max_context_tokens:
        raise ContextBudgetError(f"{count} prompt + {max_new_tokens} reserve > {max_context_tokens} tokens")
    return text, count
