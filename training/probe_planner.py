"""#104 diagnostic: raw first-turn text of a planner on a few train/dev samples (gold transcript, no SDK).

Qwen3.5 e2e 7275 scored 0 (280/291 samples without any call). This prints what the model actually
generates, so a template/decoder/kernel problem can be told apart from a weak model.

    python training/probe_planner.py --data-root ../data --llm-config <llm.json> --ids-file <split.json> --n 5
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lifemate.catalog import tools_for_sample  # noqa: E402
from lifemate.context_builder import build_messages, render_prompt, to_chat_tools  # noqa: E402
from lifemate.contracts import Request  # noqa: E402
from lifemate.decision_decoder import decode_decisions  # noqa: E402
from lifemate.llm_backend import LocalLLM  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/probe_planner.py")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--llm-config", type=Path, required=True)
    parser.add_argument("--ids-file", type=Path, required=True)
    parser.add_argument("--n", type=int, default=5)
    args = parser.parse_args(argv)
    ids = json.loads(args.ids_file.read_text(encoding="utf-8"))["dev"][:args.n]
    folder = args.data_root / "train"
    catalog = json.loads((folder / "train_tools_catalog.json").read_text(encoding="utf-8"))
    records = {r["id"]: r for r in map(json.loads, (folder / "train.jsonl").read_text(encoding="utf-8").splitlines())}
    llm = LocalLLM.from_config(args.llm_config)
    llm.load()
    version = json.loads(args.llm_config.read_text(encoding="utf-8")).get("prompt_version", "v1")
    for sid in ids:
        item = records[sid]
        history = [{"role": "user", "text": t["audio_text"]} if t["role"] == "user" else
                   {k: t[k] for k in ("role", "text", "tool_calls", "tool_results") if k in t} for t in item["history"]]
        request = Request(sid, item["audio_text"], item["context"], history)
        tools = tools_for_sample(catalog, item["context"])
        messages, chat_tools = build_messages(request, [], version), to_chat_tools(tools, version)
        prompt, n_tokens = render_prompt(messages, chat_tools, llm.tokenizer, template_kwargs=llm.chat_template_kwargs)
        text = llm.generate(messages, chat_tools)
        try:
            decoded = [(c.name, c.arguments) for c in decode_decisions(text)]
        except Exception as exc:  # diagnostic output only
            decoded = f"{type(exc).__name__}: {exc}"
        print(json.dumps({"id": sid, "prompt_tokens": n_tokens, "prompt_tail": prompt[-300:], "raw": text[:600],
                          "decoded": decoded, "gold_first": item["label"]["tool_calls"][:1]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
