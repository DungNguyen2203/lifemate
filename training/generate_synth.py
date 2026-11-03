"""P34: run a local open-weights teacher to create synthetic apps and records (AUTHORIZATION §15b).

    python training/generate_synth.py taxonomy --teacher <local model dir> --out synth/
    python training/generate_synth.py apps --teacher <local model dir> --data-root <root> --out synth/
    python training/generate_synth.py verify --teacher <teacher B dir> --data-root <root> --out synth/
    python training/generate_synth.py reskin --teacher <dir> --data-root <root> --split-file <split> --out synth/ --count 2000
    python training/generate_synth.py rationales --teacher <dir> --data-root <root> --out synth/ --temperature 0.3
    python training/generate_synth.py records --teacher <local model dir> --data-root <root> --out synth/ --count 3000

`taxonomy` writes synth/taxonomy.json (D1; reviewed copy lives at training/synth_taxonomy.json);
`verify` (D3) writes synth/verified.jsonl: the records whose every step teacher B reproduces;
`reskin` (D2) writes synth/reskin_records.jsonl (+ an empty reskin_catalog.json for --extra-catalog):
train-split records only, each carrying its own renamed tools;
`apps` writes synth/catalog.json (+ rejected.jsonl); `records` writes synth/records.jsonl in the
train format. Use them with train_planner.py --extra-records synth/records.jsonl --extra-catalog
synth/catalog.json. Only train inputs are read (format exemplars and context templates).
Teacher sampling (temperature) is for data diversity in development; inference stays greedy.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lifemate.evaluation import _matches, fuzzy_fields  # noqa: E402

from synth_data import (RATIONALE_PROMPT_MAX_CHARS, STORE_CATEGORIES, SYSTEM_TOOL, TAXONOMY,  # noqa: E402
                        app_errors, app_prompt, assemble_record, extract_json, history_errors, load_domains,
                        free_rationale_prompt, parse_free_rationale, pick_scenario, parse_rationale, rationale_errors,
                        rationale_prompt, record_errors, record_prompt, taxonomy_prompt, verify_prompt)


class Teacher:
    """Chat generation with a local model: vLLM when installed (fast), else transformers."""

    def __init__(self, path: str, *, temperature: float, max_new_tokens: int, seed: int, load_4bit: bool = False):
        self.path, self.temperature, self.max_new_tokens, self.seed = path, temperature, max_new_tokens, seed
        try:
            if load_4bit:  # #325: NF4 27B on a 2g.35gb slice (the vLLM path would load bf16)
                raise ImportError
            import os
            os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")  # #108: fork after CUDA init fails
            os.environ.setdefault("VLLM_USE_FLASHINFER_SAMPLER", "0")  # its JIT needs nvcc, absent on HPC (7287)
            from vllm import LLM, SamplingParams
            # 7469 OOM at engine start: sampler warm-up over 16k tokens x 248k vocab needs ~10 GB on top of a 24.5 GB
            # teacher on a 32.5 GB slice. Prompts here stay well under 8k tokens.
            self._vllm = LLM(model=path, seed=seed, max_model_len=8192, max_num_seqs=16, max_num_batched_tokens=8192,
                             gpu_memory_utilization=0.92)
            self._params = SamplingParams(temperature=temperature, top_p=0.95, max_tokens=max_new_tokens)
        except ImportError:
            from transformers import AutoModelForCausalLM, AutoTokenizer

            from lifemate.llm_backend import load_kwargs
            self._vllm = None
            self._tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
            self._model = AutoModelForCausalLM.from_pretrained(path, device_map="auto", local_files_only=True,
                                                               **load_kwargs(load_4bit, "bfloat16")).eval()

    def __call__(self, prompts: list[str]) -> list[str]:
        chats = [[{"role": "user", "content": p}] for p in prompts]
        if self._vllm is not None:
            return [o.outputs[0].text for o in self._vllm.chat(chats, self._params, use_tqdm=False,
                                                               chat_template_kwargs={"enable_thinking": False})]
        import torch
        # One left-padded batch per call (the callers already chunk by --batch); hybrid-thinking
        # teachers (Qwen3-8B/14B) answer directly instead of spending the budget on <think>.
        texts = [self._tokenizer.apply_chat_template(chat, add_generation_prompt=True, tokenize=False,
                                                     enable_thinking=False) for chat in chats]
        self._tokenizer.padding_side = "left"
        batch = self._tokenizer(texts, return_tensors="pt", padding=True)
        batch = {k: v.to(self._model.device) for k, v in batch.items()}
        with torch.inference_mode():
            out = self._model.generate(**batch, do_sample=True, temperature=self.temperature, top_p=0.95,
                                       max_new_tokens=self.max_new_tokens,
                                       pad_token_id=self._tokenizer.pad_token_id or self._tokenizer.eos_token_id)
        return self._tokenizer.batch_decode(out[:, batch["input_ids"].shape[1]:], skip_special_tokens=True)


def _train(data_root: Path):
    folder = data_root / "train"
    catalog = json.loads((folder / "train_tools_catalog.json").read_text(encoding="utf-8"))
    with (folder / "train.jsonl").open(encoding="utf-8") as stream:
        records = [json.loads(line) for line in stream if line.strip()]
    return catalog, records


def make_taxonomy(args, teacher) -> None:
    """D1: app types per store category, lowercased and deduplicated in order, with provenance."""
    import datetime

    domains, rejected, seen = [], [], set()
    for category, reply in zip(STORE_CATEGORIES, teacher([taxonomy_prompt(c, args.per_category)
                                                          for c in STORE_CATEGORIES])):
        try:
            names = [str(n).strip().lower() for n in extract_json(reply)["domains"]]
        except (ValueError, KeyError, TypeError) as exc:
            rejected.append({"category": category, "error": str(exc)})
            continue
        for name in names:
            if name and name not in seen:
                seen.add(name)
                domains.append({"category": category, "name": name})
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "taxonomy.json").open("x", encoding="utf-8") as stream:
        json.dump({"kind": "synth_taxonomy", "model": str(args.teacher), "seed": args.seed,
                   "temperature": args.temperature, "date": datetime.date.today().isoformat(),
                   "prompt_template": taxonomy_prompt("{category}", args.per_category),
                   "categories": list(STORE_CATEGORIES), "domains": domains, "rejected": rejected},
                  stream, ensure_ascii=False, indent=1)
    print(json.dumps({"domains": len(domains), "rejected": len(rejected)}))


def make_apps(args, teacher) -> None:
    catalog, _ = _train(args.data_root)
    rng = random.Random(args.seed)
    taken = {t["name"] for a in catalog["apps"] for t in a["tools"]}
    app_ids = {a["id"] for a in catalog["apps"]}
    pool = [a for a in catalog["apps"] if a["id"] != "sys"]
    apps, rejected = [], []
    domains = list(load_domains(args.taxonomy)) * args.rounds
    for start in range(0, len(domains), args.batch):
        chunk = domains[start:start + args.batch]
        prompts = [app_prompt(d, args.apps_per_domain, rng.sample(pool, 2)) for d in chunk]
        for domain, reply in zip(chunk, teacher(prompts)):
            try:
                proposed = extract_json(reply)["apps"]
            except (ValueError, KeyError, TypeError) as exc:
                rejected.append({"domain": domain, "error": str(exc)})
                continue
            for app in proposed:
                errors = app_errors(app, taken)
                if not errors and app["id"] in app_ids:
                    errors = ["app id already exists"]
                if errors:
                    rejected.append({"domain": domain, "app": app.get("id") if isinstance(app, dict) else None,
                                     "errors": errors[:5]})
                    continue
                for tool in app["tools"]:
                    tool["app"] = app["id"]
                apps.append(app)
                app_ids.add(app["id"])
                taken |= {t["name"] for t in app["tools"]}
    sys_app = next(a for a in catalog["apps"] if a["id"] == "sys")
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "catalog.json").open("x", encoding="utf-8") as stream:
        json.dump({"schema_version": "synthetic", "apps": apps + [sys_app]}, stream, ensure_ascii=False, indent=1)
    with (args.out / "rejected_apps.jsonl").open("x", encoding="utf-8") as stream:
        stream.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rejected)
    print(json.dumps({"apps": len(apps), "tools": sum(len(a["tools"]) for a in apps), "rejected": len(rejected)}))


def make_records(args, teacher) -> None:
    train_catalog, train_records = _train(args.data_root)
    synth = json.loads((args.out / "catalog.json").read_text(encoding="utf-8"))
    rng = random.Random(args.seed)
    apps = [a for a in synth["apps"] if a["id"] != "sys"]
    sys_tool = next(t for a in synth["apps"] if a["id"] == "sys" for t in a["tools"] if t["name"] == SYSTEM_TOOL)
    common = [a for a in train_catalog["apps"] if a["id"] in args.mix_train_apps.split(",")]
    kept = rejected = 0
    with (args.out / "records.jsonl").open("x", encoding="utf-8") as sink, \
            (args.out / "rejected_records.jsonl").open("x", encoding="utf-8") as bad:
        while kept < args.count and kept + rejected < args.count * 4:
            jobs = []
            for _ in range(args.batch):
                chosen = rng.sample(apps, k=min(len(apps), rng.randint(1, 3))) + rng.sample(common, k=rng.randint(0, min(2, len(common))))
                installed = {a["id"]: {"tools": [t["name"] for t in a["tools"]]} for a in chosen}
                tools = {t["name"]: t for a in chosen for t in a["tools"]} | {SYSTEM_TOOL: sys_tool}
                context = rng.choice(train_records)["context"]
                scenario = pick_scenario(rng)
                turns = rng.choice((0, 0, 0, 1, 1, 2))
                jobs.append((installed, tools, context, scenario,
                             record_prompt([t for t in tools.values() if t["name"] != SYSTEM_TOOL], context, scenario, turns)))
            for (installed, tools, context, scenario, _), reply in zip(jobs, teacher([j[-1] for j in jobs])):
                try:
                    record = assemble_record(kept, extract_json(reply), context, installed)
                    errors = record_errors(record, tools) + history_errors(record, tools)
                    if scenario == "out_of_scope" and record["label"]["tool_calls"]:
                        errors.append("out_of_scope record calls tools")
                except (ValueError, KeyError, TypeError, AttributeError) as exc:
                    errors = [f"unparseable: {exc}"]
                if errors:
                    rejected += 1
                    bad.write(json.dumps({"scenario": scenario, "errors": errors[:5]}, ensure_ascii=False) + "\n")
                    continue
                record["scenario"] = scenario
                record["provenance"] = {"teacher": str(args.teacher), "seed": args.seed}
                sink.write(json.dumps(record, ensure_ascii=False) + "\n")
                kept += 1
                if kept >= args.count:
                    break
    print(json.dumps({"records": kept, "rejected": rejected}))


def agreement(reply: str, gold: dict | None, fuzzy: dict) -> tuple[bool, object]:
    """(teacher B agrees with gold, parsed answer). Any malformed reply (no JSON, a list, missing
    or non-string name, non-object arguments) is a disagreement, never a crash of the whole stage."""
    try:
        answer = extract_json(reply)
    except ValueError:
        return False, None
    if not isinstance(answer, dict):
        return False, answer
    if gold is None:
        return answer.get("done") is True, answer
    if not isinstance(answer.get("name"), str) or not isinstance(answer.get("arguments"), dict):
        return False, answer
    return _matches(gold, answer, fuzzy), answer


def verify_records(args, teacher) -> None:
    """D3: two-teacher agreement. Teacher B answers every step of each record teacher-forced on A's
    earlier calls/results; a record is kept only if B's call matches A's (`evaluation._matches`,
    fuzzy fields by token F1) at every step and B stops where A stops."""
    synth = json.loads((args.out / "catalog.json").read_text(encoding="utf-8"))
    train_catalog, _ = _train(args.data_root)  # records also install train apps (--mix-train-apps)
    catalog = {"apps": [a for a in train_catalog["apps"] if a["id"] != "sys"] + synth["apps"]}
    tools = {t["name"]: t for a in catalog["apps"] for t in a["tools"]}
    fuzzy = fuzzy_fields(catalog)
    with (args.out / "records.jsonl").open(encoding="utf-8") as stream:
        records = [json.loads(line) for line in stream if line.strip()]
    jobs = []
    for record in records:
        offered = [tools[n] for e in record["context"]["installed_apps"].values() for n in e["tools"]] + \
            [t for n, t in tools.items() if n.startswith("sys.")]
        jobs += [(record, step, verify_prompt(record, offered, step))
                 for step in range(len(record["label"]["tool_calls"]) + 1)]
    failed: dict[str, dict] = {}
    for start in range(0, len(jobs), args.batch):
        chunk = jobs[start:start + args.batch]
        for (record, step, _), reply in zip(chunk, teacher([j[-1] for j in chunk])):
            gold = record["label"]["tool_calls"][step] if step < len(record["label"]["tool_calls"]) else None
            ok, answer = agreement(reply, gold, fuzzy)
            if not ok and record["id"] not in failed:
                failed[record["id"]] = {"id": record["id"], "step": step, "gold": gold, "teacher_b": answer}
    with (args.out / "verified.jsonl").open("x", encoding="utf-8") as sink, \
            (args.out / "verify_rejected.jsonl").open("x", encoding="utf-8") as bad:
        for record in records:
            if record["id"] in failed:
                bad.write(json.dumps(failed[record["id"]], ensure_ascii=False) + "\n")
            else:
                sink.write(json.dumps({**record, "verified_by": {"teacher": str(args.teacher), "seed": args.seed}},
                                      ensure_ascii=False) + "\n")
    print(json.dumps({"verified": len(records) - len(failed), "rejected": len(failed), "of": len(records)}))


def make_rationales(args, teacher) -> None:
    """#148: one short rationale per step of every real train record, written by the teacher while it sees
    the gold next action (it explains, never decides; targets stay gold). Rejected ones train an empty think."""
    from lifemate.catalog import tools_for_sample

    catalog, records = _train(args.data_root)
    jobs = []
    for record in records:
        offered = tools_for_sample(catalog, record["context"])
        jobs += [(record, step, offered, rationale_prompt(record, offered, step))
                 for step in range(len(record["label"]["tool_calls"]) + 1)]
    kept = {}
    with (args.out / "rationale_rejected.jsonl").open("x", encoding="utf-8") as bad:
        long = [j for j in jobs if len(j[-1]) > RATIONALE_PROMPT_MAX_CHARS]  # left with an empty think
        for record, step, _, prompt in long:
            bad.write(json.dumps({"key": f"{record['id']}#{step}", "errors": [f"prompt {len(prompt)} chars"]}) + "\n")
        jobs = [j for j in jobs if len(j[-1]) <= RATIONALE_PROMPT_MAX_CHARS]
        for start in range(0, len(jobs), args.batch):
            chunk = jobs[start:start + args.batch]
            for (record, step, offered, _), reply in zip(chunk, teacher([j[-1] for j in chunk])):
                calls = record["label"]["tool_calls"]
                text = parse_rationale(reply)
                errors = rationale_errors(text, offered, calls[step] if step < len(calls) else None)
                if errors:
                    bad.write(json.dumps({"key": f"{record['id']}#{step}", "errors": errors, "reply": reply[:500]},
                                         ensure_ascii=False) + "\n")
                else:
                    kept[f"{record['id']}#{step}"] = " ".join(text.split())
    (args.out / "rationales.json").write_text(json.dumps(kept, ensure_ascii=False, indent=0), encoding="utf-8")
    print(json.dumps({"rationales": len(kept), "rejected": len(jobs) - len(kept), "too_long": len(long)}))


def make_free_rationales(args, teacher) -> None:
    """L3 R1 (#214): step-0 rationales written WITHOUT gold. Each record's prompt is sampled `--samples` times;
    the first rationale that passes rationale_errors and whose decision matches gold step 0 (`agreement`, fuzzy
    fields by token F1; gold without calls = done) is kept. Records with none train an empty think."""
    from lifemate.catalog import tools_for_sample

    catalog, records = _train(args.data_root)
    fuzzy = fuzzy_fields(catalog)
    if getattr(args, "records", None):  # #209: re-skinned records carry their own tools
        with args.records.open(encoding="utf-8") as stream:
            records = [json.loads(line) for line in stream if line.strip()]
    elif args.split_file:
        keep = set(json.loads(args.split_file.read_text(encoding="utf-8"))["train"])
        records = [r for r in records if r["id"] in keep]
    jobs = []
    for record in records:
        offered = record.get("tools") or tools_for_sample(catalog, record["context"])
        prompt = free_rationale_prompt(record, offered)
        if len(prompt) <= RATIONALE_PROMPT_MAX_CHARS:
            jobs += [(record, offered, prompt)] * args.samples
    kept, stats = {}, {"records": len(records), "prompts": len(jobs), "malformed": 0, "named": 0, "wrong": 0}
    for start in range(0, len(jobs), args.batch):
        chunk = jobs[start:start + args.batch]
        for (record, offered, _), reply in zip(chunk, teacher([j[-1] for j in chunk])):
            calls = record["label"]["tool_calls"]
            gold = calls[0] if calls else None
            text, decision = parse_free_rationale(reply)
            if text is None:
                stats["malformed"] += 1
            elif rationale_errors(text, offered, gold):
                stats["named"] += 1
            elif not agreement(decision, gold, fuzzy)[0]:
                stats["wrong"] += 1
            else:
                kept.setdefault(f"{record['id']}#0", " ".join(text.split()))
    (args.out / "rationales.json").write_text(json.dumps(kept, ensure_ascii=False, indent=0), encoding="utf-8")
    print(json.dumps({**stats, "kept": len(kept), "coverage": round(len(kept) / max(1, len(records)), 3)}))


def reskin_records(args, teacher) -> None:
    from lifemate.catalog import tools_for_sample
    from reskin import reskin_record

    catalog, records = _train(args.data_root)
    train_ids = set(json.loads(args.split_file.read_text(encoding="utf-8"))["train"])  # never a dev record
    rng = random.Random(args.seed)
    chosen = rng.sample([r for r in records if r["id"] in train_ids], min(args.count, len(train_ids)))
    domains = load_domains(args.taxonomy)
    kept, reasons = 0, Counter()
    with (args.out / "reskin_records.jsonl").open("x", encoding="utf-8") as sink:
        for start in range(0, len(chosen), args.batch):
            pairs = [(r, tools_for_sample(catalog, r["context"])) for r in chosen[start:start + args.batch]]
            for done in filter(None, reskin_record(pairs, rng.choice(domains), teacher, rng, reasons)):
                done[0]["provenance"] = {"teacher": str(args.teacher), "seed": args.seed}
                sink.write(json.dumps(done[0], ensure_ascii=False) + "\n")
                kept += 1
    (args.out / "reskin_catalog.json").write_text(json.dumps({"apps": []}), encoding="utf-8")
    print(json.dumps({"reskinned": kept, "rejected": len(chosen) - kept, "reasons": dict(reasons)}, ensure_ascii=False))


def vllm_python(script: Path) -> Path | None:
    """#108: <lifemate>/venv/vllm/bin/python (hpc/setup_vllm.sbatch) when this run is not already in it."""
    candidate = Path(script).resolve().parents[2] / "venv" / "vllm" / "bin" / "python"
    if not candidate.is_file() or Path(sys.prefix).resolve() == candidate.parents[1].resolve():
        return None
    return candidate


def main(argv=None) -> int:
    if argv is None and (python := vllm_python(Path(__file__))) is not None:  # vLLM teacher: 5-10x faster
        import os
        os.execv(str(python), [str(python), str(Path(__file__).resolve()), *sys.argv[1:]])
    parser = argparse.ArgumentParser(prog="python training/generate_synth.py")
    parser.add_argument("stage", choices=("taxonomy", "apps", "records", "verify", "reskin", "rationales",
                                          "rationales_free"))
    parser.add_argument("--teacher", required=True, help="local directory of the teacher model weights")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20261028)
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--max-new-tokens", type=int, default=4096)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--rounds", type=int, default=1, help="apps: passes over the domain list")
    parser.add_argument("--apps-per-domain", type=int, default=2)
    parser.add_argument("--taxonomy", type=Path, default=TAXONOMY, help="apps: domain list (D1)")
    parser.add_argument("--per-category", type=int, default=5, help="taxonomy: app types per store category")
    parser.add_argument("--split-file", type=Path, help="reskin: only this split's train IDs are re-skinned")
    parser.add_argument("--count", type=int, default=3000, help="records: number to keep")
    parser.add_argument("--samples", type=int, default=4, help="rationales_free: samples per record (K)")
    parser.add_argument("--records", type=Path, help="rationales_free: these records (e.g. reskin_records.jsonl)")
    parser.add_argument("--mix-train-apps", default="contacts,calendar,reminders,notes",
                        help="records: train apps that may be installed next to synthetic ones")
    args = parser.parse_args(argv)
    teacher = Teacher(args.teacher, temperature=args.temperature, max_new_tokens=args.max_new_tokens, seed=args.seed)
    {"taxonomy": make_taxonomy, "apps": make_apps, "records": make_records,
     "verify": verify_records, "reskin": reskin_records, "rationales": make_rationales,
     "rationales_free": make_free_rationales}[args.stage](args, teacher)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
