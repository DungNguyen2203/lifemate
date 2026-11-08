"""P22.b: LoRA SFT of the pinned planner LLM on P02 train-side steps, and dev next-call evaluation.

Prompts are rendered exactly like inference (`build_messages` + catalog tool schemas + the model's
chat template, 16,384-token budget); loss is on the target turn only. Dev gold is used only to score.
Runs inside an authorized Slurm allocation (AUTHORIZATION §10–11).
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from lifemate.catalog import tools_for_sample  # noqa: E402
from lifemate.context_builder import PROMPT_VERSIONS, ContextBudgetError, attach_rationales, render_prompt, to_chat_tools  # noqa: E402
from lifemate.decision_decoder import DecisionDecodeError, decode_decisions  # noqa: E402
from lifemate.evaluation import _matches, fuzzy_fields  # noqa: E402
from lifemate.llm_backend import load_kwargs, stop_token_ids  # noqa: E402
from augment import (AugmentConfig, augment_record, empty_read_counterfactual,  # noqa: E402
                     two_candidates_counterfactual, uninstall_counterfactual)
from prepare_planner_data import examples_for_record  # noqa: E402

STOP_TEXT = "Đã xong."
# Qwen3: attention + MLP. Qwen3.5 (#33) adds its linear-attention projections; names absent from a
# model match nothing, so the Qwen3 adapter is unchanged.
LORA_TARGETS = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj",
                "in_proj_qkv", "in_proj_z", "out_proj"]

THINK_END = "\n</think>\n\n"  # Qwen3.5 template: <think>\n{rationale}\n</think>\n\n{call}


def build_examples(records, catalog: dict, ids: set, *, transcripts: dict | None = None,
                   noisy_fraction: float = 0.0, seed: int = 20261027, prompt_version: str = "v1",
                   normalize_digits: bool = False, augment: AugmentConfig | None = None,
                   target_format: str = "json", thinking: bool = False,
                   rationales: dict | None = None, think_max_step: int | None = None,
                   mask_free_text: bool = False) -> list[dict]:
    """`noisy_fraction` of records (chosen per record, deterministic by seed) use ASR transcripts.
    `augment` (P33, training only) transforms each record and its offered tools before rendering.
    `thinking` (#148): the prompt ends with <think>, so each target starts with the step's rationale
    (`rationales["<id>#<step>"]`, empty if none) and </think>.
    `think_max_step` (#177): only steps <= N think (`example["thinks"]`; later steps are rendered with
    enable_thinking off and a plain target) and the rationale of each earlier thinking step is kept as
    reasoning_content of its turn, so the chat template renders the history exactly as the earlier target
    was trained and `pack_examples` chains the record again (7911 without this: 3006 chains, 3x tokens).
    `mask_free_text` (#368): on records with a `synthetic` key (teacher-labelled), `example["free_spans"]` lists the
    character spans of x-match fuzzy values in the target, so their tokens carry no loss: the student learns the
    teacher's decisions but keeps the gold wording conventions of free text."""
    rng = random.Random(seed)
    augment = augment or AugmentConfig()
    examples = []
    for item in records:
        if item["id"] not in ids:
            continue
        raw_tools = item.get("tools") or tools_for_sample(catalog, item["context"])  # D2 re-skins carry their own
        noisy = transcripts if transcripts and rng.random() < noisy_fraction else None
        if augment.active:
            item, raw_tools = augment_record(item, raw_tools, rng, augment)
        variants = [(item, raw_tools)]
        for prob, make in ((augment.uninstall_prob, uninstall_counterfactual),  # D4: extra records
                           (augment.ask_cf_prob, lambda i, t: two_candidates_counterfactual(i, t, rng)),
                           (augment.empty_read_prob, lambda i, t: empty_read_counterfactual(i, t, rng))):
            if prob and rng.random() < prob:
                variants.append(make(item, raw_tools))
        for variant in filter(None, variants):
            tools = to_chat_tools(variant[1], prompt_version)
            for example in examples_for_record(variant[0], noisy, prompt_version=prompt_version,
                                               normalize_digits=normalize_digits, tools=variant[1],
                                               recovery_prob=augment.recovery_prob, rng=rng,
                                               target_format=target_format):
                target = example["target"] or STOP_TEXT
                spans = (free_text_spans(target, variant[1])
                         if mask_free_text and variant[0].get("synthetic") and example["target"] else [])
                thinks = thinking and (think_max_step is None or example["step"] <= think_max_step)
                if thinks:
                    head = (rationales or {}).get(f"{example['id']}#{example['step']}", "") + THINK_END
                    target, spans = head + target, [(a + len(head), b + len(head)) for a, b in spans]
                if thinking and think_max_step is not None:
                    source = variant[0].get("rationale_id", example["id"])  # ask_cf: the original's steps
                    earlier = [(rationales or {}).get(f"{source}#{k}") if k <= think_max_step else None
                               for k in range(example["step"])]
                    attach_rationales(example["messages"], earlier + ([None] if example.get("recovery") else []))
                examples.append({**example, "tools": tools, "target": target, "noisy": noisy is not None,
                                 "thinks": thinks, **({"free_spans": spans} if mask_free_text else {})})
    return examples


_FUNCTION = re.compile(r"<function=([^>\n]+)>\n(.*?)</function>", re.S)
_PARAMETER = re.compile(r"<parameter=([^>\n]+)>\n(.*?)\n</parameter>\n", re.S)


def free_text_spans(target: str, tools: list[dict]) -> list[tuple[int, int]]:
    """#368: (start, end) of every x-match fuzzy string value in an xml target, looked up in the offered tools."""
    schema = {t["name"]: ((t.get("parameters") or {}).get("properties") or {}) for t in tools}
    spans = []
    for function in _FUNCTION.finditer(target):
        properties = schema.get(function.group(1), {})
        for parameter in _PARAMETER.finditer(function.group(2)):
            spec = properties.get(parameter.group(1))
            if isinstance(spec, dict) and spec.get("x-match") == "fuzzy" and parameter.group(2):
                spans.append((function.start(2) + parameter.start(2), function.start(2) + parameter.end(2)))
    return spans


def token_mask(offsets, spans, extra: int = 0) -> list[int] | None:
    """#368: 0 for target tokens whose character offsets overlap a free-text span, 1 otherwise, plus `extra`
    trailing 1s (<|im_end|>); None when nothing is masked (the plain loss path)."""
    if not spans:
        return None
    mask = [0 if any(a < end and b > start for start, end in spans) else 1 for a, b in offsets]
    return mask + [1] * extra if 0 in mask else None


def opd_examples(records: list[dict], catalog: dict, transcripts: dict | None, *, seed: int, thinking: bool,
                 think_max_step: int | None, prompt_version: str, normalize_digits: bool, target_format: str) -> list[dict]:
    """#249 on-policy distillation: the student's episodes (training/opd_records.py) rendered as the rollout saw
    them: ASR text on every turn, no augmentation or tool shuffle, the student's own step-0 rationale. Their only
    training signal is the teacher's top-k (kd-dump on these chains), never the NLL of the student's own tokens."""
    rationales = {k: v.strip() for r in records for k, v in (r.get("rationales") or {}).items()}
    return build_examples(records, catalog, {r["id"] for r in records}, transcripts=transcripts,
                          noisy_fraction=1.0, seed=seed, prompt_version=prompt_version,
                          normalize_digits=normalize_digits, target_format=target_format, thinking=thinking,
                          rationales=rationales, think_max_step=think_max_step)


def pack_examples(data) -> list[tuple[list[int], list[tuple[int, int]]]]:
    """Training speed (#45): the steps of one record repeat the same long prompt. An example whose
    prompt tokens start with an open chain of its record (earlier prompt + target + later turns) is
    appended to that chain, so one forward pass trains several targets. Each target still sees exactly
    its own prompt (causal attention); any other example opens a new chain, e.g. a recovery branch or a
    chat template that re-renders earlier turns differently. Returns (token ids, [(target start, length)]).
    An item may carry a 4th value, the number of leading rationale tokens of its target (#214 R3); its span
    is then (start, length, rationale tokens)."""
    chains, open_by_record = [], {}
    for record, prompt, target, *think in data:
        span = (len(prompt), len(target), *think)
        for chain in open_by_record.setdefault(record, []):
            if prompt[:len(chain[0])] == chain[0]:
                chain[1].append(span)
                chain[0][:] = prompt + target
                break
        else:
            chain = (prompt + target, [span])
            open_by_record[record].append(chain)
            chains.append(chain)
    return chains


def kd_targets(model, seq: list[int], spans, k: int, device: str = "cuda"):
    """#219 KD dump: the teacher's top-k log-probabilities at the same target positions packed_loss scores."""
    import torch
    positions = [i for s, n, *_ in spans for i in range(s - 1, s + n - 1)]
    logits = model(input_ids=torch.tensor([seq], device=device),
                   logits_to_keep=torch.tensor(positions, device=device)).logits[0].float()
    top = torch.log_softmax(logits, -1).topk(k, dim=-1)
    return top.indices.int().cpu(), top.values.half().cpu()


def kd_loss(student_logits, spans, kd, device: str = "cuda"):
    """Per target: mean over its tokens of the cross-entropy between the teacher's renormalized top-k and the
    student's distribution on those k tokens; summed over targets like packed_loss."""
    import torch
    index, logp = (t.to(device) for t in kd)
    teacher = torch.softmax(logp.float(), -1)
    student = torch.log_softmax(student_logits, -1).gather(-1, index.long())
    per_token = -(teacher * student).sum(-1)
    return sum(part.mean() for part in per_token.split([span[1] for span in spans]))


def packed_loss(model, seq: list[int], spans, device: str = "cuda", rationale_weight: float = 1.0,
                kd=None, kd_weight: float = 0.0):
    """Sum over the chain's targets of each target's mean token cross-entropy, i.e. the loss the
    unpacked loop computed per example. Logits only at target positions (logit i predicts token i+1).
    #214 R3: with rationale_weight != 1, a target's leading rationale tokens (3rd span value) count with
    that weight (Execution-First 2607.29175: loss on post-hoc rationales hurts the answer).
    #219: with `kd` (kd_targets of a teacher for this chain), (1 - kd_weight) * CE + kd_weight * KD."""
    import torch
    positions = [i for s, n, *_ in spans for i in range(s - 1, s + n - 1)]
    labels = torch.tensor([seq[i + 1] for i in positions], device=device)
    logits = model(input_ids=torch.tensor([seq], device=device),
                   logits_to_keep=torch.tensor(positions, device=device)).logits[0].float()
    per_token = torch.nn.functional.cross_entropy(logits, labels, reduction="none")
    if kd is not None and kd_weight:
        ce = packed_loss_from(per_token, spans, rationale_weight)
        return (1 - kd_weight) * ce + kd_weight * kd_loss(logits, spans, kd, device)
    return packed_loss_from(per_token, spans, rationale_weight)


def packed_loss_from(per_token, spans, rationale_weight: float = 1.0):
    """A span's optional 4th value (#368) is a 0/1 token mask: masked tokens drop out of that target's mean."""
    import torch
    parts = per_token.split([span[1] for span in spans])
    masked = any(len(span) > 3 and span[3] is not None for span in spans)
    if rationale_weight == 1.0 and not masked:
        return sum(part.mean() for part in parts)
    total = 0
    for part, (_, n, *rest) in zip(parts, spans):
        weights = torch.ones(n, device=part.device)
        weights[:min(n, rest[0] if rest else 0)] = rationale_weight
        if len(rest) > 1 and rest[1] is not None:
            keep = torch.tensor(rest[1], dtype=weights.dtype, device=part.device)
            total = total + (part * weights * keep).sum() / keep.sum().clamp(min=1)
        else:
            total = total + (part * weights).sum() / n
    return total


def chain_stats(chains) -> dict:
    """Token length p50/p90/max of the packed chains: pick --ckpt-min-tokens from it (#177)."""
    lengths = sorted(len(ids) for ids, _ in chains)
    pick = lambda q: lengths[min(len(lengths) - 1, round(q * (len(lengths) - 1)))]
    return {"p50": pick(0.5), "p90": pick(0.9), "max": lengths[-1]}


def step_flags(chains, grad_accum: int) -> list[bool]:
    """Optimizer step after the chain that brings the pending example count to `grad_accum` (and after the last)."""
    flags, pending = [], 0
    for index, (_, spans) in enumerate(chains):
        pending += len(spans)
        flags.append(pending >= grad_accum or index + 1 == len(chains))
        pending = 0 if flags[-1] else pending
    return flags


def merge_catalogs(base: dict, extra: dict) -> dict:
    """Train catalog plus a synthetic one (P34); tool names must stay unique."""
    names = {t["name"] for a in base["apps"] for t in a["tools"]}
    added = [a for a in extra["apps"] if a["id"] != "sys"]
    clash = names & {t["name"] for a in added for t in a["tools"]}
    if clash:
        raise ValueError(f"synthetic catalog reuses tool names: {sorted(clash)[:5]}")
    return {**base, "apps": base["apps"] + added}


def transcript_hits(records, ids: set, transcripts: dict) -> int:
    """Records whose final clip has a transcript; 0 means the keys don't match and noise would silently be off."""
    hits = sum(item["audio"] in transcripts for item in records if item["id"] in ids)
    if not hits:
        raise ValueError("transcripts match no audio path of the selected records")
    return hits


def load_transcripts(paths) -> dict:
    """Merge transcript files (e.g. the two cross-fit halves); a clip in two files is an error."""
    merged: dict = {}
    for path in paths:
        part = json.loads(Path(path).read_text(encoding="utf-8"))
        if set(part) & set(merged):
            raise ValueError(f"{path}: clips already transcribed by another file")
        merged.update(part)
    return merged


def _transcripts(args, records, ids: set) -> dict | None:
    if not args.transcripts:
        return None
    transcripts = load_transcripts(args.transcripts)
    print(json.dumps({"transcript_records": transcript_hits(records, ids, transcripts), "of": len(ids)}))
    return transcripts


def score_next_call(predicted: str, target: str, fuzzy: dict | None = None) -> dict:
    """`match` = the proxy scorer's call match (token-F1 on `x-match: fuzzy` args), `exact` = identical."""
    try:
        calls = decode_decisions(predicted)
    except DecisionDecodeError:
        return {"valid": False, "name": False, "exact": False, "match": False}
    gold = decode_decisions(target)
    if not gold:
        return {"valid": True, "name": not calls, "exact": not calls, "match": not calls}
    first = calls[0] if calls else None
    name = first is not None and first.name == gold[0].name
    as_dict = lambda c: {"name": c.name, "arguments": c.arguments}
    return {"valid": True, "name": name, "exact": name and first.arguments == gold[0].arguments,
            "match": name and _matches(as_dict(gold[0]), as_dict(first), fuzzy or {})}


def _load(args):
    split = json.loads(args.split_file.read_text(encoding="utf-8"))
    folder = args.data_root / "train"
    with (folder / "train.jsonl").open(encoding="utf-8") as stream:
        records = [json.loads(line) for line in stream if line.strip()]
    catalog = json.loads((folder / "train_tools_catalog.json").read_text(encoding="utf-8"))
    if set(split["train"]) & set(split["dev"]):
        raise ValueError("train and dev IDs overlap")
    if args.mode not in ("train", "kd-dump"):  # synthetic data never enters eval
        return records, catalog, split
    if getattr(args, "extra_catalog", None):  # alone: OPD episodes on app variants (#249 x #325) need their apps
        catalog = merge_catalogs(catalog, json.loads(args.extra_catalog.read_text(encoding="utf-8")))
    if getattr(args, "extra_records", None):
        with args.extra_records.open(encoding="utf-8") as stream:
            extra = [json.loads(line) for line in stream if line.strip()]
        if {r["id"] for r in extra} & {r["id"] for r in records}:
            raise ValueError("synthetic record IDs collide with train IDs")
        records += extra
        split = {**split, "train": list(split["train"]) + [r["id"] for r in extra]}
        print(json.dumps({"synthetic_records": len(extra)}))
    return records, catalog, split


def _options(args) -> dict:
    return {"prompt_version": args.prompt_version, "normalize_digits": args.normalize_digits,
            "target_format": args.target_format}


def _thinking(config: dict) -> bool:
    return bool((config.get("chat_template_kwargs") or {}).get("enable_thinking"))


def load_rationales(path: Path, max_step: int | None) -> dict:
    """`{"<id>#<step>": text}` for steps <= max_step, whitespace-trimmed: the chat template trims
    reasoning_content, so a stray newline would break the packed chain of that record (#177)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return {k: v.strip() for k, v in data.items() if max_step is None or int(k.rsplit("#", 1)[1]) <= max_step}


def _rationales(args) -> dict | None:
    return load_rationales(args.rationales, args.rationale_max_step) if args.rationales else None


def _template_kwargs(config: dict, example: dict, think_max_step: int | None) -> dict | None:
    base = config.get("chat_template_kwargs")
    if think_max_step is None:
        return base
    return {**(base or {}), "enable_thinking": example["thinks"]}


def train(args) -> None:
    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer, get_linear_schedule_with_warmup

    records, catalog, split = _load(args)
    config = json.loads(args.config.read_text(encoding="utf-8"))
    kwargs = dict(revision=config["revision"], local_files_only=True)
    tokenizer = AutoTokenizer.from_pretrained(config["repo"], **kwargs)
    end = tokenizer.convert_tokens_to_ids("<|im_end|>")
    transcripts = _transcripts(args, records, set(split["train"]))
    data, skipped, noisy, masked = [], 0, 0, 0
    augment = AugmentConfig(rename_prob=args.rename_prob, shuffle_tools=args.shuffle_tools,
                            drop_app_prob=args.drop_app_prob, recovery_prob=args.recovery_prob,
                            uninstall_prob=args.uninstall_prob, ask_cf_prob=args.ask_cf_prob,
                            empty_read_prob=args.empty_read_prob, mask_prob=args.mask_prob)
    for example in build_examples(records, catalog, set(split["train"]), transcripts=transcripts,
                                  noisy_fraction=args.noisy_fraction, seed=args.seed, augment=augment,
                                  thinking=_thinking(config), rationales=_rationales(args),
                                  think_max_step=args.think_max_step,
                                  mask_free_text=getattr(args, "mask_free_text", False), **_options(args)):
        noisy += example["noisy"]
        try:
            text, _ = render_prompt(example["messages"], example["tools"], tokenizer,
                                    template_kwargs=_template_kwargs(config, example, args.think_max_step))
        except ContextBudgetError:
            skipped += 1
            continue
        target = tokenizer(example["target"], add_special_tokens=False).input_ids + [end]
        think = 0
        if args.rationale_weight != 1.0 and example.get("thinks") and THINK_END in example["target"]:
            head = example["target"][:example["target"].index(THINK_END) + len(THINK_END.rstrip())]
            think = len(tokenizer(head, add_special_tokens=False).input_ids)  # rationale + </think>
        mask = None
        if example.get("free_spans"):  # #368
            offsets = tokenizer(example["target"], add_special_tokens=False, return_offsets_mapping=True).offset_mapping
            mask = token_mask(offsets, example["free_spans"], extra=1)
            masked += mask is not None
        data.append((example["id"], tokenizer(text, add_special_tokens=False).input_ids, target, think, mask))
    print(json.dumps({"examples": len(data) + skipped, "noisy_examples": noisy, "skipped": skipped,
                      "free_text_masked_examples": masked}))
    opd_data = []
    if args.opd_records:  # #249: the student's own episodes, kd_only
        opd = [json.loads(line) for line in args.opd_records.read_text(encoding="utf-8").splitlines() if line.strip()]
        for example in opd_examples(opd, catalog, transcripts, seed=args.seed, thinking=_thinking(config),
                                    think_max_step=args.think_max_step, **_options(args)):
            try:
                text, _ = render_prompt(example["messages"], example["tools"], tokenizer,
                                        template_kwargs=_template_kwargs(config, example, args.think_max_step))
            except ContextBudgetError:
                continue
            target = tokenizer(example["target"], add_special_tokens=False).input_ids + [end]
            opd_data.append((example["id"], tokenizer(text, add_special_tokens=False).input_ids, target, 0))
        print(json.dumps({"opd_records": len(opd), "opd_examples": len(opd_data)}))
    data, opd_data = data[:args.limit], opd_data[:args.limit]  # smoke runs only
    chains, opd_chains = pack_examples(data), pack_examples(opd_data)
    if args.max_chain_tokens:  # T4: 27B NF4 OOMs on the 9.6k-token chain in a 32.5GB slice (8529); drop the few longest
        print(json.dumps({"dropped_long_chains": sum(len(ids) > args.max_chain_tokens for ids, _ in chains + opd_chains)}))
        chains = [c for c in chains if len(c[0]) <= args.max_chain_tokens]
        opd_chains = [c for c in opd_chains if len(c[0]) <= args.max_chain_tokens]
    print(json.dumps({"packed_sequences": len(chains), "tokens_before": sum(len(p) + len(t) for _, p, t, *_ in data),
                      "tokens_after": sum(len(ids) for ids, _ in chains), "chain_tokens": chain_stats(chains),
                      "opd_sequences": len(opd_chains)}))

    def chain_fingerprint(group):
        return {"chains": len(group), "tokens": sum(len(ids) for ids, _ in group),
                "targets": sum(n for _, spans in group for _, n, *_ in spans)}

    kd_chains = opd_chains if args.opd_records else chains  # what a kd-dump covers / a kd.pt was made on
    fingerprint = chain_fingerprint(kd_chains)
    if args.mode == "kd-dump":  # #219: teacher top-k on exactly these chains (same args as the student run)
        if args.kd_teacher_config:  # T4: NF4 base (e.g. Qwen3.8-27B) + the teacher's unmerged adapter dir
            from peft import PeftModel
            tconf = json.loads(args.kd_teacher_config.read_text(encoding="utf-8"))
            teacher = AutoModelForCausalLM.from_pretrained(
                tconf["repo"], revision=tconf["revision"], local_files_only=True, device_map={"": 0},
                **load_kwargs(bool(tconf.get("load_4bit")), "bfloat16"))
            teacher = PeftModel.from_pretrained(teacher, str(args.kd_teacher)).eval()
        else:
            teacher = AutoModelForCausalLM.from_pretrained(str(args.kd_teacher), dtype=torch.bfloat16,
                                                           local_files_only=True).cuda().eval()
        with torch.inference_mode():
            dump = [kd_targets(teacher, seq, spans, args.kd_topk) for seq, spans in kd_chains]
        args.out.mkdir(parents=True, exist_ok=True)
        torch.save({"fingerprint": fingerprint, "teacher": str(args.kd_teacher), "topk": dump}, args.out / "kd.pt")
        print(json.dumps({"kd_dump": str(args.out / "kd.pt"), **fingerprint}))
        return
    kd = None
    if args.kd_logits:
        saved = torch.load(args.kd_logits, weights_only=False)  # our own file
        if saved["fingerprint"] != fingerprint:
            raise ValueError(f"KD dump was made on other chains: {saved['fingerprint']} vs {fingerprint}")
        kd = {id(chain): saved["topk"][i] for i, chain in enumerate(kd_chains)}
    chains = chains + opd_chains  # #249: gold chains keep plain CE; OPD chains train on the teacher's top-k only
    args.out.mkdir(parents=True, exist_ok=False)
    random.seed(args.seed)
    torch.manual_seed(args.seed)
    four_bit = bool(config.get("load_4bit"))  # T4: NF4 teacher (Qwen3.8-27B) on a 2g.35gb slice; adapter only
    if four_bit:
        model = AutoModelForCausalLM.from_pretrained(config["repo"], device_map={"": 0}, **kwargs,
                                                     **load_kwargs(True, "bfloat16"))
    else:
        model = AutoModelForCausalLM.from_pretrained(config["repo"], dtype=torch.bfloat16, **kwargs).cuda()
    if args.probe:  # T4: the N longest chains, one optimizer step each: peak VRAM and s/step before a real run
        chains = sorted(chains, key=lambda c: len(c[0]))[-args.probe:]
        args.epochs, args.grad_accum = 1, 1
    checkpointing = None  # toggled per sequence, see --ckpt-min-tokens
    model.enable_input_require_grads()
    model.config.use_cache = False
    model = get_peft_model(model, LoraConfig(r=args.rank, lora_alpha=args.lora_alpha or 2 * args.rank,
                                             lora_dropout=0.05,
                                             target_modules=LORA_TARGETS, task_type="CAUSAL_LM"))
    params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(params, lr=args.lr, weight_decay=0.0)
    rng = random.Random(args.seed)
    orders = [rng.sample(chains, len(chains)) for _ in range(args.epochs)]
    total = sum(sum(step_flags(order, args.grad_accum)) for order in orders)
    scheduler = get_linear_schedule_with_warmup(optimizer, args.warmup_steps, total)
    log = (args.out / "train_log.jsonl").open("x", encoding="utf-8")
    log.write(json.dumps({"examples": len(data), "skipped_over_budget": skipped,
                          "trainable_params": sum(p.numel() for p in params),
                          "base": f"{config['repo']}@{config['revision']}",
                          **{k: str(v) for k, v in vars(args).items()}}) + "\n")
    model.train()
    step, running, counted, started = 0, 0.0, 0, time.time()
    for epoch, order in enumerate(orders):
        for chain, do_step in zip(order, step_flags(order, args.grad_accum)):
            seq, spans = chain
            wanted = len(seq) > args.ckpt_min_tokens
            if wanted != checkpointing:
                model.gradient_checkpointing_enable() if wanted else model.gradient_checkpointing_disable()
                checkpointing = wanted
            teacher = kd.get(id(chain)) if kd else None
            loss = packed_loss(model, seq, spans, rationale_weight=args.rationale_weight, kd=teacher,
                               kd_weight=1.0 if args.opd_records and teacher is not None else args.kd_weight)
            (loss / args.grad_accum).backward()
            running, counted = running + loss.item(), counted + len(spans)
            if do_step:
                torch.nn.utils.clip_grad_norm_(params, 1.0)
                optimizer.step()
                scheduler.step()
                optimizer.zero_grad(set_to_none=True)
                step += 1
                if step % 10 == 0 or args.probe:
                    log.write(json.dumps({"epoch": epoch, "step": step, "tokens": len(seq), "loss": round(running / counted, 4),
                                          "seconds": round(time.time() - started, 1),
                                          "max_vram_gb": round(torch.cuda.max_memory_allocated() / 2**30, 2),
                                          # 8656: 27B bf16 at ~34 s/step vs 12 in its probe; > 0 = allocator at the slice's limit
                                          "alloc_retries": torch.cuda.memory_stats().get("num_alloc_retries", 0)}) + "\n")
                    log.flush()
                    running, counted = 0.0, 0
        if args.save_every_epoch and epoch + 1 < len(orders):  # P3: epoch adapters to average (wise_ft.py)
            model.save_pretrained(args.out / f"adapter_epoch{epoch + 1}")
    if args.probe:
        log.write(json.dumps({"probe": args.probe, "longest_chain": max(len(c[0]) for c in chains), "steps": step,
                              "seconds_per_step": round((time.time() - started) / max(step, 1), 1),
                              "max_vram_gb": round(torch.cuda.max_memory_allocated() / 2**30, 2)}) + "\n")
        log.close()
        return
    model.save_pretrained(args.out / "adapter")
    if four_bit or args.no_merge:  # --no-merge: soup ingredients (wise_ft averages adapters); merging into NF4 is lossy and a bf16 merge is 55.6GB: inference loads base + adapter
        log.write(json.dumps({"done": True, "steps": step, "seconds": round(time.time() - started, 1),
                              "merged_params": None}) + "\n")
        log.close()
        return
    merged = model.merge_and_unload()
    merged.config.use_cache = True
    merged.save_pretrained(args.out / "merged")
    tokenizer.save_pretrained(args.out / "merged")
    log.write(json.dumps({"done": True, "steps": step, "seconds": round(time.time() - started, 1),
                          "merged_params": sum(p.numel() for p in merged.parameters())}) + "\n")
    log.close()


def generation_kwargs(tokenizer, model) -> dict:
    """Greedy next-call decode that stops at the turn end, like inference (#104, 31/10: Qwen3.5's
    generation_config only lists <|endoftext|>, so 7961's decode wrote the right call and then
    "user\nuser\n..." for 256 tokens; 1059/1072 steps counted as invalid and the DPO pairs were noise)."""
    return dict(do_sample=False, max_new_tokens=256, pad_token_id=tokenizer.eos_token_id,
                eos_token_id=stop_token_ids(tokenizer, model.generation_config.eos_token_id))


def evaluate(args) -> None:
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    records, catalog, split = _load(args)
    config = json.loads(args.config.read_text(encoding="utf-8"))
    kwargs = dict(revision=config["revision"], local_files_only=True)
    tokenizer = AutoTokenizer.from_pretrained(config["repo"], **kwargs)
    torch.backends.cuda.enable_cudnn_sdp(False)  # same as inference (LocalLLM.load)
    model = AutoModelForCausalLM.from_pretrained(config["repo"], dtype=torch.bfloat16, **kwargs).cuda()
    model = PeftModel.from_pretrained(model, str(args.adapter)).eval()
    transcripts = _transcripts(args, records, set(split["dev"]))  # ASR text of dev clips, all records
    limited = args.think_max_step is not None  # #177: without a limit, eval renders every step as before
    examples = build_examples(records, catalog, set(split["dev"]), transcripts=transcripts,
                              noisy_fraction=1.0 if transcripts else 0.0, thinking=limited and _thinking(config),
                              rationales=_rationales(args) if limited else None,
                              think_max_step=args.think_max_step, **_options(args))
    if not args.all:  # --all (v2.1 #1): every dev step, e.g. to collect the model's mistakes for DPO pairs
        examples = random.Random(args.seed).sample(examples, min(args.limit or 400, len(examples)))
    args.out.mkdir(parents=True, exist_ok=False)
    totals, fuzzy = {}, fuzzy_fields(catalog)
    with (args.out / "per_example.jsonl").open("x", encoding="utf-8") as sink:
        for example in examples:
            try:
                text, count = render_prompt(example["messages"], example["tools"], tokenizer,
                                            template_kwargs=_template_kwargs(config, example, args.think_max_step))
            except ContextBudgetError:
                continue
            ids = tokenizer(text, return_tensors="pt", add_special_tokens=False).to("cuda")
            row = {"id": example["id"], "step": example["step"], "prompt_tokens": count,
                   "kind": "stop" if example["target"] == STOP_TEXT else "call"}
            for variant in (("lora",) if args.skip_base else ("base", "lora")):
                kw = generation_kwargs(tokenizer, model)
                with torch.inference_mode():
                    if variant == "base":
                        with model.disable_adapter():
                            out = model.generate(**ids, **kw)
                    else:
                        out = model.generate(**ids, **kw)
                predicted = tokenizer.decode(out[0, ids["input_ids"].shape[1]:], skip_special_tokens=True).strip()
                row[variant] = score_next_call(predicted, example["target"], fuzzy)
                row[f"{variant}_text"] = predicted  # error analysis only; stays in ignored runs/
                for kind in ("all", row["kind"]):
                    bucket = totals.setdefault(f"{variant}/{kind}", {"n": 0, "valid": 0, "name": 0, "exact": 0, "match": 0})
                    bucket["n"] += 1
                    for key in ("valid", "name", "exact", "match"):
                        bucket[key] += row[variant][key]
            sink.write(json.dumps(row) + "\n")
            sink.flush()
    summary = {k: {**v, **{f"{m}_rate": round(v[m] / v["n"], 4) for m in ("valid", "name", "exact", "match")}}
               for k, v in sorted(totals.items())}
    (args.out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/train_planner.py")
    parser.add_argument("mode", choices=("train", "eval", "kd-dump"))
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--split-file", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=Path("configs/llm-model.example.json"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--adapter", type=Path, help="eval: LoRA adapter dir")
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--warmup-steps", type=int, default=20)
    parser.add_argument("--limit", type=int, help="train: first N examples (smoke); eval: dev sample size (400)")
    parser.add_argument("--seed", type=int, default=20261027)
    parser.add_argument("--transcripts", type=Path, nargs="+", help="JSON audio path -> ASR text; train: cross-fitted, eval: dev clips (all records)")
    parser.add_argument("--noisy-fraction", type=float, default=0.0, help="train: share of records using it")
    # P30-P34 (defaults reproduce LoRA v1-v3 data exactly)
    parser.add_argument("--mask-free-text", action="store_true",
                        help="#368: no loss on x-match fuzzy values of records with a `synthetic` key (teacher labels)")
    parser.add_argument("--rationale-weight", type=float, default=1.0,
                        help="#214 R3: loss weight of the rationale tokens of thinking targets (e.g. 0.2)")
    parser.add_argument("--prompt-version", choices=PROMPT_VERSIONS, default="v1",
                        help="must equal prompt_version of the LLM config the adapter is deployed with")
    parser.add_argument("--normalize-digits", action="store_true", help="same as the ASR config option")
    parser.add_argument("--target-format", choices=("json", "xml"), default="json",
                        help="tool-call text the model's chat template uses: json (Qwen3-2507), xml (Qwen3.5, #33)")
    parser.add_argument("--rename-prob", type=float, default=0.0, help="P33: share of records with renamed apps/tools/params")
    parser.add_argument("--all", action="store_true", help="eval: every dev step instead of a 400-step sample")
    parser.add_argument("--skip-base", action="store_true", help="eval: decode only the adapter (no base pass)")
    parser.add_argument("--mask-prob", type=float, default=0.0,
                        help="v2.1 #3 (Hammer): share of records whose app/tool/param names become random strings")
    parser.add_argument("--shuffle-tools", action="store_true", help="P33: shuffle offered tool order")
    parser.add_argument("--drop-app-prob", type=float, default=0.0, help="P33: drop each unused installed app")
    parser.add_argument("--recovery-prob", type=float, default=0.0, help="P33: add rejected-then-correct steps")
    parser.add_argument("--uninstall-prob", type=float, default=0.0, help="D4: + copy with the only used app removed")
    parser.add_argument("--ask-cf-prob", type=float, default=0.0,
                        help="D4/#238: + copy with a twin of the listed item the next write picks -> ask")
    parser.add_argument("--empty-read-prob", type=float, default=0.0, help="D4: + copy with empty search -> list")
    parser.add_argument("--rationale-max-step", type=int, help="#148: only steps <= N think (0: first step; time budget)")
    parser.add_argument("--rationales", type=Path, help="#148: JSON {\"<id>#<step>\": text}; config with enable_thinking")
    parser.add_argument("--think-max-step", type=int,
                        help="#177: think only at steps <= N (later steps: enable_thinking off, plain target), keep each "
                             "step's rationale in its turn; packs the record again (~3x fewer tokens than thinking everywhere)")
    parser.add_argument("--extra-records", type=Path, help="P34: synthetic records (train format), train mode only")
    parser.add_argument("--extra-catalog", type=Path, help="P34: catalog of the synthetic apps")
    parser.add_argument("--ckpt-min-tokens", type=int, default=0,
                        help="train: gradient checkpointing only for sequences longer than this (0 = always)")
    parser.add_argument("--max-chain-tokens", type=int, help="drop packed chains longer than this (T4: VRAM of the 27B teacher)")
    parser.add_argument("--lora-alpha", type=int, help="default 2 x rank")
    parser.add_argument("--kd-teacher", type=Path, help="kd-dump: merged teacher dir (#219); --out gets kd.pt")
    parser.add_argument("--kd-topk", type=int, default=20, help="kd-dump: teacher log-probs kept per position")
    parser.add_argument("--kd-logits", type=Path, help="train: kd.pt of a kd-dump run with the same data args")
    parser.add_argument("--kd-weight", type=float, default=0.0, help="train: KD share of the loss (#219)")
    parser.add_argument("--kd-teacher-config", type=Path, help="kd-dump: base config when --kd-teacher is an adapter dir (NF4 teacher)")
    parser.add_argument("--opd-records", type=Path,
                        help="#249: student episodes (opd_records.py), kd_only: kd-dump covers only their chains; "
                             "train needs that kd.pt as --kd-logits and trains them on pure KD")
    parser.add_argument("--no-merge", action="store_true", help="save the adapter only (soup ingredients; 8GB less each)")
    parser.add_argument("--probe", type=int, help="T4: train one step on each of the N longest chains, log VRAM/time, save nothing")
    parser.add_argument("--save-every-epoch", action="store_true", help="P3: also keep adapter_epoch<N> per epoch")
    args = parser.parse_args(argv)
    if args.extra_records and not args.extra_catalog:  # the catalog alone is fine: OPD on app variants (#325)
        parser.error("--extra-records needs --extra-catalog")
    if args.mode in ("train", "kd-dump") and _thinking(json.loads(args.config.read_text(encoding="utf-8"))) != bool(args.rationales):
        parser.error("--rationales goes with a config whose chat_template_kwargs has enable_thinking (#148)")
    if args.think_max_step is not None:
        if args.think_max_step < 0 or not args.rationales:
            parser.error("--think-max-step needs --rationales and a non-negative step (#177)")
        if args.rationale_max_step is not None and args.rationale_max_step > args.think_max_step:
            parser.error("--rationale-max-step above --think-max-step: those rationales would never be trained")
    if args.mode == "kd-dump" and not args.kd_teacher:
        parser.error("kd-dump needs --kd-teacher")
    if args.opd_records and (args.mode == "eval" or (args.mode == "train" and not args.kd_logits)):
        parser.error("--opd-records: kd-dump, or train with that dump as --kd-logits (no NLL on the student text)")
    (evaluate if args.mode == "eval" else train)(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
