"""Lock a single V winner, then decode all H arms from audio before scoring any H gold."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from contextlib import nullcontext
from datetime import datetime
from pathlib import Path

import numpy as np

from lifemate.asr import OfflineTranscriber, read_wav
from lifemate.data import Dataset
from lifemate.dev_split import make_dev_split, profile_group
from lifemate.evaluate_asr import (
    edit_distance,
    entity_error,
    load_train_records,
    normalize,
)
from lifemate.evaluation import fuzzy_fields
from training.asr_neuron_discovery import (
    first_word_edit,
    item_hash,
    read_json,
    write_json,
)
from training.asr_neuron_pilot import (
    BASE_REV,
    SPLIT_SHA,
    decode,
    first_divergence,
    inhibit_channel,
    paired_changes,
    sha_file,
)
from training.asr_neuron_refine import batch_deltas, code, inputs
from training.asr_neuron_selection import choose_on_v, exact_mcnemar


def ids_for(dataset, split, arm):
    import hashlib

    if sha_file(split) != SPLIT_SHA:
        raise ValueError("unexpected split")
    base = read_json(split)
    if arm == "H":
        ids = base["dev"]
        expected = "4b5f605a90d9d4df5c43f16cd0fef452f8f981b14583caadc0658590b56deec6"
    else:
        records = load_train_records(dataset.root, base["train"])
        groups = {i: profile_group(r["context"]) for i, r in records.items()}
        ids = make_dev_split(base["train"], groups, 20261118, 1 / 3)["dev"]
        expected = "6aeb7fec35e516d09d35f39d2680d45f24b8437101633d5af75a3c8f98859b0a"
    digest = hashlib.sha256(("\n".join(sorted(ids)) + "\n").encode()).hexdigest()
    if digest != expected:
        raise ValueError("unexpected " + arm + " IDs")
    return ids


def predictions(asr, samples, cfg, path):
    manager = nullcontext()
    if cfg is not None:
        layer = getattr(asr._model.model, cfg["side"]).layers[cfg["layer"]].fc2
        manager = inhibit_channel(layer, cfg["channel"], cfg["dose"])
    out = {}
    with manager, path.open("x", encoding="utf8") as stream:
        for s in samples:
            row = decode(asr, s.audio, 5)
            out[s.id] = row
            stream.write(json.dumps({"id": s.id, **row}, ensure_ascii=False) + "\n")
            stream.flush()
    return out


def metrics(rows, records, fuzzy):
    if rows.keys() != records.keys():
        raise ValueError("incomplete pairing")
    out = {}
    for i, r in records.items():
        ref, hyp = r["audio_text"], rows[i]["hyp"]
        words = normalize(ref)
        err = edit_distance(words, normalize(hyp))
        out[i] = {
            "entity": entity_error(
                ref,
                hyp,
                r["label"]["tool_calls"],
                fuzzy,
                datetime.fromisoformat(r["context"]["current_time"]),
            ),
            "exact": bool(err),
            "edits": err,
            "words": len(words),
            "chars": len(" ".join(words)),
            "char_edits": edit_distance(list(" ".join(words)), list(" ".join(normalize(hyp)))),
            "persona": item_hash(profile_group(r["context"])),
        }
    return out


def compare(before, after):
    rows = {}
    for metric in ("entity", "exact"):
        rows[metric] = paired_changes(
            {i: r[metric] for i, r in before.items()}, {i: r[metric] for i, r in after.items()}
        )
    nwords = sum(r["words"] for r in before.values())
    w0, w1 = [100 * sum(r["edits"] for r in state.values()) / nwords for state in (before, after)]
    total_chars = sum(r["chars"] for r in before.values())
    c0, c1 = [100 * sum(r["char_edits"] for r in state.values()) / total_chars for state in (before, after)]
    return {**rows, "baseline_wer": w0, "hook_wer": w1, "wer_pp": w1 - w0, "baseline_cer": c0, "hook_cer": c1}


def transcript_changes(baseline, variant, records):
    counts = {
        "raw_changed": 0,
        "normalized_changed": 0,
        "both_wrong_fewer_edits": 0,
        "both_wrong_same_edits_changed": 0,
        "both_wrong_more_edits": 0,
    }
    for sample_id, record in records.items():
        original = baseline[sample_id]["hyp"]
        edited = variant[sample_id]["hyp"]
        if original == edited:
            continue
        counts["raw_changed"] += 1
        original_words, edited_words = normalize(original), normalize(edited)
        if original_words == edited_words:
            continue
        counts["normalized_changed"] += 1
        ref = normalize(record["audio_text"])
        if ref == original_words or ref == edited_words:
            continue
        d = edit_distance(ref, edited_words) - edit_distance(ref, original_words)
        if d < 0:
            counts["both_wrong_fewer_edits"] += 1
        elif d > 0:
            counts["both_wrong_more_edits"] += 1
        else:
            counts["both_wrong_same_edits_changed"] += 1
    return counts


def persona_sensitivity(before, after):
    groups = defaultdict(set)
    for sample_id, row in before.items():
        groups[row["persona"]].add(sample_id)
    by_persona, leave_one_out = {}, {}
    for persona, members in groups.items():
        for subset, dest in ((members, by_persona), (before.keys() - members, leave_one_out)):
            if subset:
                dest[persona] = {
                    "n": len(subset),
                    **compare({i: before[i] for i in subset}, {i: after[i] for i in subset}),
                }
    macro = np.mean([(r["entity"]["fixed"] - r["entity"]["broken"]) / r["n"] for r in by_persona.values()])
    return {
        "by_persona": by_persona,
        "leave_one_out": leave_one_out,
        "macro_entity_benefit_pp": float(100 * macro),
    }


def evaluation_fingerprint(checkpoint):
    from importlib.metadata import version

    from lifemate import asr, evaluate_asr, vi_itn
    from training import asr_neuron_pilot, asr_neuron_selection

    files = [
        Path(__file__),
        *(
            Path(module.__file__)
            for module in (asr, evaluate_asr, vi_itn, asr_neuron_pilot, asr_neuron_selection)
        ),
    ]
    config_names = (
        "config.json",
        "generation_config.json",
        "preprocessor_config.json",
        "tokenizer.json",
        "tokenizer_config.json",
        "added_tokens.json",
        "special_tokens_map.json",
        "normalizer.json",
        "vocab.json",
        "merges.txt",
    )
    return {
        "code": {p.name: sha_file(p) for p in files},
        "processor_and_config": {
            name: sha_file(checkpoint / name) for name in config_names if (checkpoint / name).is_file()
        },
        "backend": {name: version(name) for name in ("torch", "transformers", "tokenizers")},
    }


def validation_margins(asr, dataset, records, baseline, cfgs):
    tok = asr._processor.tokenizer
    tok.set_prefix_tokens(language="vi", task="transcribe", predict_timestamps=False)
    all_deltas = []
    for i, r in records.items():
        edit = first_word_edit(r["audio_text"], baseline[i]["hyp"])
        if not edit or len(baseline[i]["tokens"]) != 1:
            continue
        pre, g, b, post = edit
        gtext, btext = " ".join(pre + g + post), " ".join(pre + b + post)
        contrast = first_divergence(tok(gtext).input_ids, tok(btext).input_ids)
        if contrast:
            inp = inputs(asr, read_wav(dataset._audio(r["audio"])), contrast[0])
            all_deltas.append(batch_deltas(asr, inp, contrast[1:], cfgs, 2))
    if not all_deltas:
        return [0.0] * len(cfgs)
    return np.mean(all_deltas, axis=0).tolist()


def bootstrap(before, after):
    ids = sorted(before)
    d = np.array([after[i]["edits"] - before[i]["edits"] for i in ids])
    e = np.array([int(before[i]["entity"]) - int(after[i]["entity"]) for i in ids])
    words = np.array([before[i]["words"] for i in ids])
    rng = np.random.default_rng(20261118)
    take = rng.integers(len(ids), size=(10000, len(ids)))
    return {
        "wer_pp": np.percentile(100 * d[take].sum(axis=1) / words[take].sum(axis=1), [2.5, 97.5]).tolist(),
        "entity_benefit_pp": np.percentile(100 * e[take].mean(axis=1), [2.5, 97.5]).tolist(),
    }


def evaluate(args):
    dataset = Dataset(args.root, "train")
    arm = args.arm
    ids = set(ids_for(dataset, args.split, arm))
    # Dataset strips labels and audio_text before creating a Sample. H gold is joined below only after all decodes.
    samples = sorted((s for s in dataset.load_samples() if s.id in ids), key=lambda s: s.id)
    if len(samples) != len(ids):
        raise ValueError("missing input samples")
    weights = sha_file(args.checkpoint / "model.safetensors")
    if arm == "V":
        shortlist = read_json(args.shortlist)
        if shortlist["refined_sha256"] != sha_file(args.refine / "refined.json"):
            raise ValueError("explainer and numerical shortlist came from different runs")
        unique = {code(c): c for c in shortlist["numeric"] + shortlist["llm"]}
        if (
            not unique
            or len(unique) > 4
            or read_json(args.refine / "refined.json")["weight_sha256"] != weights
        ):
            raise ValueError("invalid V shortlist")
        cfgs = [
            {k: c[k] for k in ("side", "layer", "channel")} | {"dose": dose}
            for c in unique.values()
            for dose in (0.25, 0.5, 1.0)
        ]
    else:
        if not args.lock or not args.lock_sha or sha_file(args.lock) != args.lock_sha:
            raise ValueError("H requires the externally recorded SHA256 of the locked V decision")
        lock = read_json(args.lock)
        if lock["weight_sha256"] != weights or lock["split_sha256"] != SPLIT_SHA or not lock["winner"]:
            raise ValueError("model/split/selection gate failed")
        if sha_file(args.lock.parent / "result.json") != lock["V_result_sha256"]:
            raise ValueError("V scores changed since locking")
        if lock["evaluator"] != evaluation_fingerprint(args.checkpoint):
            raise ValueError("H decoder, metric or backend changed since locking")
        cfgs = [lock["winner"], lock["control"]]
    args.out.mkdir(parents=True, exist_ok=False)
    asr = OfflineTranscriber(str(args.checkpoint), BASE_REV, num_beams=5, device="cuda")
    asr.load()
    if arm == "H":
        write_json(
            args.lock.with_name("H-opening.json"),
            {
                "out": str(args.out.resolve()),
                "lock_sha256": args.lock_sha,
                "model_sha256": weights,
                "split_sha256": SPLIT_SHA,
            },
        )
    baseline = predictions(asr, samples, None, args.out / "baseline.jsonl")
    variants = [predictions(asr, samples, c, args.out / f"arm{n:02}.jsonl") for n, c in enumerate(cfgs)]
    fingerprints = {p.name: sha_file(p) for p in sorted(args.out.glob("*.jsonl"))}
    write_json(args.out / "prediction_hashes.json", fingerprints)
    records = load_train_records(dataset.root, ids)
    fuzzy = fuzzy_fields(dataset.load_catalog())
    before = metrics(baseline, records, fuzzy)
    after = [metrics(v, records, fuzzy) for v in variants]
    comparisons = [
        {**compare(before, scored), "transcript_changes": transcript_changes(baseline, decoded, records)}
        for decoded, scored in zip(variants, after, strict=True)
    ]
    if arm == "V":
        delta = validation_margins(asr, dataset, records, baseline, cfgs)
        rows = [
            {**cfg, **m["entity"], "wer_pp": m["wer_pp"], "delta_margin": d}
            for cfg, m, d in zip(cfgs, comparisons, delta)
        ]
        winner = choose_on_v(rows)
        result = {
            "phase": "V",
            "pass": bool(winner),
            "n": len(ids),
            "rows": rows,
            "comparisons": comparisons,
            "shortlist_sha256": sha_file(args.shortlist),
        }
        write_json(args.out / "result.json", result)
        if winner:
            chosen = {k: winner[k] for k in ("side", "layer", "channel", "dose")}
            ctl = read_json(args.refine / "random_controls.json")[code(chosen)][0]
            write_json(
                args.out / "lock.json",
                {
                    "winner": chosen,
                    "control": {**ctl, "dose": chosen["dose"]},
                    "weight_sha256": weights,
                    "split_sha256": SPLIT_SHA,
                    "V_result_sha256": sha_file(args.out / "result.json"),
                    "evaluator": evaluation_fingerprint(args.checkpoint),
                    "decision_protocol": "#401 at 10198e2; one opening of H",
                },
            )
    else:
        F, B = comparisons[0]["entity"]["fixed"], comparisons[0]["entity"]["broken"]
        cf, cb = comparisons[1]["entity"]["fixed"], comparisons[1]["entity"]["broken"]
        p = exact_mcnemar(F, B)
        output = {
            "phase": "H",
            "n": len(ids),
            "lock_sha256": args.lock_sha,
            "winner": cfgs[0],
            "control": cfgs[1],
            "hook": comparisons[0],
            "random_control": comparisons[1],
            "hook_vs_control": compare(after[1], after[0]),
            "hook_vs_control_ci95": bootstrap(after[1], after[0]),
            "bootstrap_ci95": bootstrap(before, after[0]),
            **persona_sensitivity(before, after[0]),
            "mcnemar_two_sided": p,
            "entity_gate": bool(F - B >= 6 and p < 0.05 and F - B > cf - cb),
        }
        write_json(args.out / "result.json", output)
        write_json(
            args.out / "per_id.json",
            {i: {"before": before[i], "hook": after[0][i], "control": after[1][i]} for i in ids},
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for param in ("root", "split", "checkpoint", "out"):
        parser.add_argument("--" + param, type=Path, required=True)
    parser.add_argument("--arm", choices=("V", "H"), required=True)
    parser.add_argument("--shortlist", type=Path)
    parser.add_argument("--refine", type=Path)
    parser.add_argument("--lock", type=Path)
    parser.add_argument("--lock-sha")
    evaluate(parser.parse_args())
