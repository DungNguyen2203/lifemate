"""D2 (#65): structure-preserving re-skin of train records. Training only, never inference.

Code renames apps/tools/parameters (`augment.rename_record`); the teacher only rewrites prose (tool and
parameter descriptions, user utterances, assistant text) towards a new domain. Slot values said in the
utterances are wrapped as ⟦value⟧ and must come back unchanged, so the gold label is the original one
through the renaming and does not depend on teacher quality. Tool results are kept as they are
(free text there is matched by the gold calls, e.g. event titles, so rewriting it could break labels).
Kept records also pass `synth_data.record_errors` (schema, offered tools, x-ref from earlier results)
and L1: every number and time `vi_itn` finds in the original utterances is still found after the rewrite
(numbers/times are said in words, so they cannot be wrapped).
"""
from __future__ import annotations

import copy
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from augment import SYSTEM_TOOL, rename_record  # noqa: E402
from lifemate.vi_itn import find_vi_numbers, find_vi_times  # noqa: E402
from synth_data import extract_json, record_errors  # noqa: E402

MARK = re.compile(r"⟦([^⟧]*)⟧")


def wrap(text: str, values) -> str:
    for value in sorted(set(values), key=len, reverse=True):
        text = re.sub(rf"(?<![\w⟦]){re.escape(value)}(?![\w⟧])", f"⟦{value}⟧", text)
    return text


def unwrap(text: str) -> str:
    return MARK.sub(r"\1", text)


def _slot_values(item: dict) -> list[str]:
    calls = item["label"]["tool_calls"] + [c for t in item["history"] for c in t.get("tool_calls") or []]
    values = [v for c in calls for v in c["arguments"].values()]
    flat = [x for v in values for x in (v if isinstance(v, list) else [v])]
    return [str(x) for x in flat if isinstance(x, (str, int, float)) and not isinstance(x, bool) and len(str(x)) > 1]


def _payload(item: dict, tools: list[dict]) -> dict:
    values = _slot_values(item)
    return {"tools": {t["name"]: {"description": t.get("description", ""),
                                  "params": {k: v.get("description", "")
                                             for k, v in ((t.get("parameters") or {}).get("properties") or {}).items()}}
                      for t in tools if t["name"] != SYSTEM_TOOL},
            "audio_text": wrap(item["audio_text"], values),
            "history": [wrap(t["audio_text"] if t["role"] == "user" else t.get("text", ""), values)
                        for t in item["history"]]}


def _leaves(value, path=()):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from _leaves(v, path + (k,))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from _leaves(v, path + (i,))
    else:
        yield path, value


def _same_shape_and_marks(before: dict, after) -> bool:
    old, new = dict(_leaves(before)), dict(_leaves(after))
    return old.keys() == new.keys() and all(isinstance(new[k], str) and (new[k].strip() or not v.strip())
                                            and Counter(MARK.findall(new[k])) == Counter(MARK.findall(v))
                                            for k, v in old.items())


def _l1_values(item: dict) -> Counter:
    texts = [item["audio_text"]] + [t["audio_text"] for t in item["history"] if t["role"] == "user"]
    now = datetime.fromisoformat(item["context"]["current_time"])
    return Counter([("n", n) for t in texts for n in find_vi_numbers(t)] +
                   [("t", x.isoformat()) for t in texts for x in find_vi_times(t, now) if x is not None])


# #209 (plan v4 §4.3, the D5 failure modes): a rewritten user turn must not carry the final utterance into the
# history, must not speak as the assistant, and must stay about as long as the original.
_ASSISTANT_VOICE = re.compile(
    r"(?<!\w)(?:mình|em|tôi)\s+(?:đã|vừa)\s+\w+(?:\s+\w+){0,4}\s+cho\s+(?:anh|chị|bạn|quý khách)(?!\w)"
    r"|(?<!\w)(?:bạn|anh|chị)\s+(?:có\s+)?muốn\s+(?:mình|em|tôi)(?!\w)|(?<!\w)dạ\s+(?:mình|em)\s+đã(?!\w)",
    re.IGNORECASE)


def _grams(text: str, n: int = 5) -> set:
    words = re.findall(r"\w+", text.lower())
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def _user_turns(item: dict) -> list[str]:
    return [t["audio_text"] for t in item["history"] if t["role"] == "user"]


def prose_errors(original: dict, item: dict) -> list[str]:
    """New problems the rewrite introduced (each compared with the original, which may legitimately repeat
    itself): the final utterance copied into a history turn (shared 5-gram), assistant voice in a user turn,
    an utterance more than twice as long (+10 words) as before."""
    errors = []
    final, before = _grams(item["audio_text"]), _grams(original["audio_text"])
    for new, old in zip(_user_turns(item), _user_turns(original)):
        if (final & _grams(new)) - (before & _grams(old)):
            errors.append("final utterance repeated in history")
        if _ASSISTANT_VOICE.search(new) and not _ASSISTANT_VOICE.search(old):
            errors.append("assistant voice in a user turn")
    if _ASSISTANT_VOICE.search(item["audio_text"]) and not _ASSISTANT_VOICE.search(original["audio_text"]):
        errors.append("assistant voice in the final utterance")
    for new, old in zip([item["audio_text"], *_user_turns(item)], [original["audio_text"], *_user_turns(original)]):
        if len(new.split()) > 2 * len(old.split()) + 10:
            errors.append("utterance too long")
    return sorted(set(errors))


def reskin_prompt(payload: dict, domain: str) -> str:
    return ("Viết lại toàn bộ văn bản trong JSON sau cho phù hợp một ứng dụng thuộc lĩnh vực: "
            f"{domain}. Giữ nguyên mọi khóa JSON, giữ nguyên từng cụm ⟦…⟧ (cả dấu ⟦ ⟧), giữ nguyên các con số, "
            "giờ, ngày và ý định của người dùng; câu nói của người dùng là văn nói tự nhiên. Trả về đúng một JSON "
            f"cùng cấu trúc, không giải thích thêm.\n{json.dumps(payload, ensure_ascii=False)}")


def reskin_record(pairs, domain: str, teacher, rng, reasons: Counter | None = None) -> list:
    """[(record, offered tools)] -> [(reskinned record carrying its own `tools`, tools) or None].
    `reasons` counts why records were rejected (#209 pilot G0)."""
    reasons = Counter() if reasons is None else reasons
    renamed = [rename_record(item, tools, rng) for item, tools in pairs]
    payloads = [_payload(item, tools) for item, tools in renamed]
    out = []
    for (item, tools), payload, reply in zip(renamed, payloads, teacher([reskin_prompt(p, domain) for p in payloads])):
        try:
            text = extract_json(reply)
        except ValueError:
            reasons["no json"] += 1
            out.append(None)
            continue
        if not _same_shape_and_marks(payload, text):
            reasons["shape or ⟦⟧ marks changed"] += 1
            out.append(None)
            continue
        original, tools = item, copy.deepcopy(tools)
        for tool in tools:
            if tool["name"] in text["tools"]:
                tool["description"] = unwrap(text["tools"][tool["name"]]["description"])
                for name, spec in ((tool.get("parameters") or {}).get("properties") or {}).items():
                    spec["description"] = unwrap(text["tools"][tool["name"]]["params"][name])
        item = copy.deepcopy(item)
        item["id"] = f"{item['id']}#reskin"
        # No audio of the rewritten text exists; fresh paths keep --noisy-fraction from swapping the
        # ORIGINAL utterance's ASR transcript back in (transcripts are looked up by audio path).
        item["audio"] = f"synthetic/{item['id']}.wav"
        for n, turn in enumerate(t for t in item["history"] if t["role"] == "user"):
            turn["audio"] = f"synthetic/{item['id']}_u{n}.wav"
        item["audio_text"] = unwrap(text["audio_text"])
        for turn, new in zip(item["history"], text["history"]):
            turn["audio_text" if turn["role"] == "user" else "text"] = unwrap(new)
        item["tools"], item["reskin_domain"] = tools, domain
        errors = (["schema/x-ref"] if record_errors(item, {t["name"]: t for t in tools}) else []) + \
            (["number/time lost"] if _l1_values(original) - _l1_values(item) else []) + prose_errors(original, item)
        if errors:
            reasons.update(errors)
            out.append(None)
            continue
        out.append((item, tools))
    return out
