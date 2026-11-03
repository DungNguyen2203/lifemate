"""Việc 4 (#325): train records on app variants, labels checked by the official train SDK. Training only.

A catalog variant renames every train app, tool and parameter (augment's synonyms, the x-ref app part too)
and a writer model rewrites each tool and parameter description in other words, the original given as anchor
(not a new domain: that made #209 L4 descriptions disagree with the utterances). A record moved onto a variant
keeps its gold calls and results through the renaming; its user turns are rewritten with slot values kept as
⟦value⟧ (reskin's checks), or stay as they were when the rewrite fails a check.

The SDK state is never read or changed (AGENTS.md): `SynthEnv` maps each call back to the original names
before the official SDK validates or runs it, and results come back unchanged, so a teacher episode on the
variant is scored against the original gold. Only records the teacher solves (score 1.0, gold call order;
`rft_rationales.py --synthetic`) are kept for SFT. Id formats, merged/split parameters and new parameters
would need values in results rewritten, so they are not made here.

    python training/synth_apps.py --data-root ../data --teacher <27B dir> --out runs/synthapps_X \
        --split-file ../data/app_holdout10/split.json --runs runs/e2e_8656_s1p1 ... --count 200
"""
from __future__ import annotations

import argparse
import copy
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from augment import SYSTEM_TOOL, _name_maps, _param_map, _rename_call, _rename_schema  # noqa: E402
from reskin import _l1_values, _same_shape_and_marks, _slot_values, prose_errors, unwrap, wrap  # noqa: E402
from synth_data import extract_json, record_errors  # noqa: E402


def catalog_variant(catalog: dict, rng: random.Random, taken: set, tries: int = 50) -> dict:
    """Renamed copy of every non-system app. App ids avoid `taken`: all variants share one catalog."""
    tools = [t for a in catalog["apps"] for t in a["tools"] if t["name"] != SYSTEM_TOOL]
    for _ in range(tries):
        app_map, tool_map = _name_maps(tools, rng)
        if not taken & set(app_map.values()):
            break
    else:
        raise ValueError("no free app names")
    taken.update(app_map.values())
    params = {t["name"]: _param_map(t) for t in tools}
    apps = [{**{k: v for k, v in a.items() if k != "tools"}, "id": app_map[a["id"]],
             "tools": [_rename_schema(t, tool_map[t["name"]], params[t["name"]], tool_map, app_map) for t in a["tools"]]}
            for a in catalog["apps"] if a["id"] in app_map]
    return {"apps": apps, "app_map": app_map, "tool_map": tool_map, "param_maps": params}


def record_variant(item: dict, variant: dict, index: int) -> dict:
    tool_map, params = variant["tool_map"], variant["param_maps"]
    new = copy.deepcopy(item)
    new["id"], new["synth_of"], new["variant"] = f"{item['id']}#app{index}", item["id"], index
    new["context"]["installed_apps"] = {
        variant["app_map"].get(app, app): {**entry, "tools": [tool_map.get(n, n) for n in entry["tools"]]}
        for app, entry in item["context"]["installed_apps"].items()}
    for turn in new["history"]:
        if turn.get("tool_calls"):
            turn["tool_calls"] = [_rename_call(c, tool_map, params) for c in turn["tool_calls"]]
    new["label"]["tool_calls"] = [_rename_call(c, tool_map, params) for c in new["label"]["tool_calls"]]
    return new


class SynthEnv:
    """The official SDK session behind a variant: each call goes back to the original names; results,
    the SDK call log and the state hash come back unchanged (original names, as the gold is)."""

    def __init__(self, env, variant: dict):
        self._env = env
        self._tools = {new: old for old, new in variant["tool_map"].items()}
        self._params = {variant["tool_map"][t]: {new: old for old, new in m.items()}
                        for t, m in variant["param_maps"].items()}

    def original(self, name: str, arguments: dict) -> tuple[str, dict]:
        if name == SYSTEM_TOOL:
            target = arguments.get("tool_name")
            if target not in self._tools:
                return name, arguments
            arguments = {**arguments, "tool_name": self._tools[target]}
            if isinstance(arguments.get("params"), list):
                arguments["params"] = [self._params[target].get(p, p) for p in arguments["params"]]
            return name, arguments
        if name not in self._tools:
            return name, arguments
        back = self._params[name]
        return self._tools[name], {back.get(k, k): v for k, v in arguments.items()}

    def validate(self, name: str, arguments: dict) -> dict:
        return self._env.validate(*self.original(name, arguments))

    def call(self, name: str, arguments: dict) -> dict:
        return self._env.call(*self.original(name, arguments))

    def get_tool_calls(self) -> list[dict]:
        return self._env.get_tool_calls()

    def get_state_hash(self) -> str:
        return self._env.get_state_hash()


def anchors(text: str) -> set:
    """Words a rewritten description must keep: tool/parameter names, ISO examples, numbers."""
    words = (w.strip(".:+-") for w in re.findall(r"[\w.:+-]+", text))
    return {w for w in words if re.search(r"[\d_]|\w\.\w", w)}


def _props(tool: dict) -> dict:
    return (tool.get("parameters") or {}).get("properties") or {}


def description_prompt(app: dict, payload: dict) -> str:
    return (f"Ứng dụng \"{app.get('name_vi', app['id'])}\" ({app.get('description', '')}). Viết lại mọi mô tả trong JSON "
            "sau bằng cách diễn đạt khác, cùng nghĩa và cùng mức chi tiết, như của một ứng dụng khác cùng chức năng. "
            "Giữ nguyên mọi khóa JSON, mọi tên công cụ và tham số, định dạng, ví dụ và giá trị cho phép nêu trong mô tả. "
            f"Trả về đúng một JSON cùng cấu trúc, không giải thích thêm.\n{json.dumps(payload, ensure_ascii=False)}")


def rewrite_descriptions(variant: dict, writer, reasons: Counter) -> None:
    """In place: a description is replaced only when the writer kept the JSON shape and its anchors."""
    apps = variant["apps"]
    payloads = [{t["name"]: {"description": t.get("description", ""),
                             "params": {k: v.get("description", "") for k, v in _props(t).items()}}
                 for t in a["tools"]} for a in apps]
    for app, payload, reply in zip(apps, payloads, writer([description_prompt(a, p) for a, p in zip(apps, payloads)])):
        try:
            text = extract_json(reply)
        except ValueError:
            reasons["descriptions: no json"] += 1
            continue
        if not _same_shape_and_marks(payload, text):
            reasons["descriptions: shape changed"] += 1
            continue
        for tool in app["tools"]:
            specs = [(tool, text[tool["name"]]["description"])] + \
                [(spec, text[tool["name"]]["params"][k]) for k, spec in _props(tool).items()]
            for spec, new in specs:
                old = spec.get("description", "")
                if anchors(old) <= anchors(new) and len(new) <= 2 * len(old) + 40:
                    spec["description"] = new
                    reasons["descriptions: rewritten"] += 1
                else:
                    reasons["descriptions: anchor lost"] += 1


def _user_turns(item: dict) -> list[dict]:
    return [t for t in item["history"] if t["role"] == "user"]


def utterance_prompt(payload: dict) -> str:
    return ("Viết lại các câu nói của người dùng trong JSON sau bằng cách nói khác (tiếng Việt, văn nói tự nhiên), "
            "giữ nguyên ý định, giữ nguyên từng cụm ⟦…⟧ (cả dấu ⟦ ⟧), các con số, giờ và ngày. Giữ nguyên mọi khóa JSON. "
            f"Trả về đúng một JSON cùng cấu trúc, không giải thích thêm.\n{json.dumps(payload, ensure_ascii=False)}")


def _utterance_payload(item: dict) -> dict:
    values = _slot_values(item)
    return {"audio_text": wrap(item["audio_text"], values),
            "history": [wrap(t["audio_text"], values) for t in _user_turns(item)]}


def rewrite_utterance(item: dict, reply: str, reasons: Counter) -> dict:
    """The record with rewritten user turns (fresh audio paths: no ASR transcript of the old words is
    swapped back in by --noisy-fraction), or unchanged when the rewrite fails a reskin check."""
    payload = _utterance_payload(item)
    try:
        text = extract_json(reply)
    except ValueError:
        reasons["utterance: no json"] += 1
        return item
    if not _same_shape_and_marks(payload, text):
        reasons["utterance: shape or ⟦⟧ changed"] += 1
        return item
    new = copy.deepcopy(item)
    new["audio_text"], new["audio"] = unwrap(text["audio_text"]), f"synthetic/{new['id']}.wav"
    for n, (turn, said) in enumerate(zip(_user_turns(new), text["history"])):
        turn["audio_text"], turn["audio"] = unwrap(said), f"synthetic/{new['id']}_u{n}.wav"
    errors = (["number/time lost"] if _l1_values(item) - _l1_values(new) else []) + prose_errors(item, new)
    if errors:
        reasons.update(f"utterance: {e}" for e in errors)
        return item
    reasons["utterance: rewritten"] += 1
    return new


def solve_inputs(records: list[dict], originals: dict) -> tuple[list[dict], dict]:
    """Synthetic records as SDK samples of their original (id, audio paths) + {audio path: text}."""
    items, texts = [], {}
    for r in records:
        o = originals[r["synth_of"]]
        users = iter(t["audio"] for t in _user_turns(o))
        item = {**r, "id": o["id"], "audio": o["audio"],
                "history": [{**t, "audio": next(users)} if t["role"] == "user" else t for t in r["history"]]}
        texts[o["audio"]] = r["audio_text"]
        texts.update((t["audio"], s["audio_text"]) for t, s in zip(_user_turns(item), _user_turns(r)))
        items.append(item)
    return items, texts


def batched(writer, prompts: list[str], size: int) -> list[str]:
    return [reply for start in range(0, len(prompts), size) for reply in writer(prompts[start:start + size])]


def make(args, writer) -> dict:
    from lifemate.catalog import tools_for_sample
    from rft_rationales import collect, load_run

    folder = args.data_root / "train"
    catalog = json.loads((folder / "train_tools_catalog.json").read_text(encoding="utf-8"))
    with (folder / "train.jsonl").open(encoding="utf-8") as stream:
        records = [json.loads(line) for line in stream if line.strip()]
    pool = records
    if args.split_file:  # pilot: records the teacher never trained on
        trained = set(json.loads(args.split_file.read_text(encoding="utf-8"))["train"])
        pool = [r for r in pool if r["id"] not in trained]
    if args.runs:  # pilot: ... and solved on the original, so a failure points at the variant, not the teacher
        gold = {r["id"]: [c["name"] for c in r["label"]["tool_calls"]] for r in records}
        solved = {k.rsplit("#", 1)[0] for k in collect([load_run(r) for r in args.runs], gold)}
        pool = [r for r in pool if r["id"] in solved]
    rng = random.Random(args.seed)
    chosen = rng.sample(pool, min(args.count, len(pool))) if args.count else pool
    reasons, taken = Counter(), {a["id"] for a in catalog["apps"]}
    variants = [catalog_variant(catalog, rng, taken) for _ in range(args.variants)]
    for variant in variants:
        rewrite_descriptions(variant, lambda p: batched(writer, p, args.batch), reasons)
    out = [record_variant(r, variants[i % len(variants)], i % len(variants)) for i, r in enumerate(chosen)]
    if args.rewrite_utterances:
        replies = batched(writer, [utterance_prompt(_utterance_payload(r)) for r in out], args.batch)
        out = [rewrite_utterance(r, reply, reasons) for r, reply in zip(out, replies)]
    system = [a for a in catalog["apps"] if any(t["name"] == SYSTEM_TOOL for t in a["tools"])]
    synth_catalog = {"apps": [a for v in variants for a in v["apps"]] + system}
    kept = [r for r in out if not record_errors(r, {t["name"]: t for t in tools_for_sample(synth_catalog, r["context"])})]
    reasons["schema/x-ref"] += len(out) - len(kept)
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "records.jsonl").open("x", encoding="utf-8") as sink:
        sink.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in kept)
    (args.out / "catalog.json").write_text(json.dumps(synth_catalog, ensure_ascii=False), encoding="utf-8")
    (args.out / "variants.json").write_text(json.dumps([{k: v[k] for k in ("app_map", "tool_map", "param_maps")}
                                                        for v in variants], ensure_ascii=False), encoding="utf-8")
    (args.out / "ids.json").write_text(json.dumps([r["synth_of"] for r in kept]), encoding="utf-8")
    report = {"pool": len(pool), "chosen": len(chosen), "kept": len(kept), "reasons": dict(reasons)}
    (args.out / "make_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


def main(argv=None) -> int:
    from generate_synth import Teacher

    parser = argparse.ArgumentParser(prog="python training/synth_apps.py")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--teacher", required=True, help="writer model directory (base model, no planner adapter)")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--split-file", type=Path, help="skip this split's train IDs (pilot: what the teacher trained on)")
    parser.add_argument("--runs", type=Path, nargs="*", default=[], help="teacher e2e runs on the originals (pilot filter)")
    parser.add_argument("--count", type=int, default=0, help="records to sample (0: all)")
    parser.add_argument("--variants", type=int, default=2)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--seed", type=int, default=20261103)
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--load-4bit", action="store_true")
    parser.add_argument("--no-rewrite-utterances", dest="rewrite_utterances", action="store_false",
                        help="keep the original words: pilot 9566 rewrites drifted in meaning (#325)")
    args = parser.parse_args(argv)
    writer = Teacher(args.teacher, temperature=args.temperature, max_new_tokens=2048, seed=args.seed,
                     load_4bit=args.load_4bit)
    print(json.dumps(make(args, writer), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
