"""PR 401, discovery only. Requires a successful real pilot and the same 7244 weights."""

from __future__ import annotations

import argparse
from collections import Counter
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import time

import numpy as np
from lifemate.asr import OfflineTranscriber
from lifemate.data import Dataset
from lifemate.dev_split import profile_group
from lifemate.evaluate_asr import normalize
from training.asr_neuron_pilot import (
    BASE_REV,
    D_SHA,
    decode,
    discovery,
    first_divergence,
    investigate,
    sha_file,
)


def first_word_edit(reference, hypothesis):
    ref, hyp = normalize(reference), normalize(hypothesis)
    for tag, a, b, c, d in SequenceMatcher(None, ref, hyp, autojunk=False).get_opcodes():
        if tag != "equal":
            return ref[:a], ref[a:b], hyp[c:d], ref[b:]
    return None


def control_contrast(text, edit):
    _, good, bad, _ = edit
    tokens = normalize(text)
    for target, foil in ((good, bad), (bad, good)):
        if not target:
            continue
        for pos in range(len(tokens) - len(target) + 1):
            if tokens[pos : pos + len(target)] == target:
                alternative = tokens[:pos] + foil + tokens[pos + len(target) :]
                return " ".join(tokens), " ".join(alternative)
    return None


def candidate_order(scores, votes, limit):
    layer, unit = np.where((scores > 0) & (votes >= 2))
    keys = np.lexsort((unit, layer, -scores[layer, unit]))
    return [(int(layer[k]), int(unit[k])) for k in keys[:limit]]


def read_json(path):
    return json.loads(path.read_text(encoding="utf8"))


def write_json(path, value):
    with path.open("x", encoding="utf8") as out:
        json.dump(value, out, ensure_ascii=False, allow_nan=False)


def item_hash(text):
    return hashlib.sha256(("402:" + text).encode()).hexdigest()


def verify_pilot(pilot, checkpoint):
    if not read_json(pilot / "summary.json")["passed_technical_checks"]:
        raise ValueError("technical pilot failed")
    if not read_json(pilot / "llm_smoke.json")["pilot_explanation"].strip():
        raise ValueError("offline explainer smoke is missing")
    expected = read_json(pilot / "manifest.json")
    if expected["D_sha256"] != D_SHA or expected["weight_sha256"] != sha_file(
        checkpoint / "model.safetensors"
    ):
        raise ValueError("pilot and current model/split fingerprints differ")
    return expected


def build_cases(records, baseline, tok):
    errors, correct = {}, []
    for i, r in records.items():
        words = first_word_edit(r["audio_text"], baseline[i]["hyp"])
        if words:
            errors[i] = words
        else:
            correct.append(i)
    by_id = {}
    for i, edit in errors.items():
        if baseline[i]["chunks"] != 1:
            continue
        prefix, good, bad, suffix = edit
        gold_text = " ".join(prefix + good + suffix)
        bad_text = " ".join(prefix + bad + suffix)
        tokens = first_divergence(tok(gold_text).input_ids, tok(bad_text).input_ids)
        if tokens:
            by_id[i] = {"id": i, "case": "error", "contrast": tokens, "edit": edit}
    usage = Counter()
    matches = []
    for i, case in by_id.items():
        persona = profile_group(records[i]["context"])
        choices = []
        for j in correct:
            if baseline[j]["chunks"] != 1:
                continue
            alt = control_contrast(baseline[j]["hyp"], case["edit"])
            if not alt:
                continue
            contrast = first_divergence(tok(alt[0]).input_ids, tok(alt[1]).input_ids)
            if contrast:
                rank = (
                    profile_group(records[j]["context"]) != persona,
                    usage[j],
                    abs(len(normalize(alt[0])) - len(normalize(records[i]["audio_text"]))),
                    item_hash(j),
                )
                choices.append((rank, j, contrast))
        for _, j, contrast in sorted(choices)[:2]:
            usage[j] += 1
            matches.append({"id": j, "case": "control", "paired_to": i, "contrast": contrast})
    return list(by_id.values()), matches


def run(args):
    import torch

    t0 = time.monotonic()
    manifest = verify_pilot(args.pilot, args.checkpoint)
    dataset = Dataset(args.root, "train")
    records = discovery(dataset, args.split)
    paths = {i: dataset._audio(r["audio"]) for i, r in records.items()}
    args.out.mkdir(parents=True, exist_ok=False)
    asr = OfflineTranscriber(str(args.checkpoint), BASE_REV, num_beams=5, device="cuda")
    asr.load()
    model = asr._model
    model.requires_grad_(False)
    tok = asr._processor.tokenizer
    tok.set_prefix_tokens(language="vi", task="transcribe", predict_timestamps=False)
    baseline = {}
    with (args.out / "baseline.jsonl").open("x", encoding="utf8") as out:
        for i in sorted(paths):
            result = decode(asr, paths[i], 5)
            baseline[i] = {"hyp": result["hyp"], "chunks": len(result["tokens"])}
            out.write(json.dumps({"id": i, **baseline[i]}, ensure_ascii=False) + "\n")
            out.flush()
    cases, controls = build_cases(records, baseline, tok)
    persons = sorted({profile_group(r["context"]) for r in records.values()})
    case_persons = {profile_group(records[r["id"]]["context"]) for r in cases}
    header = {
        "phase": "D",
        "n": len(records),
        "aligned_natural_errors": len(cases),
        "error_personas": len(case_persons),
        "matched_control_pairs": len(controls),
        "pilot_hash": sha_file(args.pilot / "summary.json"),
        "D_sha256": D_SHA,
        "weight_sha256": manifest["weight_sha256"],
    }
    if len(cases) < 12 or len(case_persons) < 2 or not controls:
        write_json(
            args.out / "result.json",
            {**header, "pass": False, "reason": "insufficient natural cases/controls"},
        )
        return
    write_json(args.out / "cases.json", cases + controls)
    shape = (2, model.config.decoder_layers, model.config.decoder_ffn_dim)
    if shape != (2, 32, 5120) or model.config.encoder_ffn_dim != 5120:
        raise ValueError("unexpected channel layout")
    errors_sum = np.zeros((len(persons), *shape), dtype=np.float64)
    harm_sum = np.zeros_like(errors_sum)
    case_n, ctrl_n = np.zeros(len(persons)), np.zeros(len(persons))
    rms, active = np.zeros(shape), np.zeros(shape)
    side_index = {"encoder": 0, "decoder": 1}
    # A repeatedly matched correct clip has total weight one.
    visits = Counter(c["id"] for c in controls)
    weights = Counter()
    with (args.out / "margins.jsonl").open("x", encoding="utf8") as out:
        for case in cases + controls:
            i = case["id"]
            g = persons.index(profile_group(records[i]["context"]))
            is_error = case["case"] == "error"
            weight = 1 if is_error else 1 / visits[i]
            if is_error:
                case_n[g] += weight
            else:
                ctrl_n[g] += weight
            weights["rows"] += weight

            def observe(side, layer, delta, mean_sq, freq, _mean):
                key = (side_index[side], layer)
                dst = (g, *key)
                effect = delta.cpu().numpy()
                if is_error:
                    errors_sum[dst] += effect * weight
                else:
                    harm_sum[dst] += np.minimum(effect, 0) * weight
                rms[key] += mean_sq.cpu().numpy() * weight
                active[key] += freq.cpu().numpy() * weight

            diag = investigate(asr, paths[i], *case["contrast"], observer=observe)
            if not diag["lens_matches"]:
                raise ValueError("lens mismatch during discovery")
            out.write(json.dumps({"id": i, "case": case["case"], **diag}) + "\n")
            out.flush()
    scores = errors_sum.sum(axis=0) / case_n.sum() + harm_sum.sum(axis=0) / ctrl_n.sum()
    per = errors_sum / np.maximum(case_n, 1)[:, None, None, None]
    per += harm_sum / np.maximum(ctrl_n, 1)[:, None, None, None]
    votes = (per > 0).sum(axis=0)
    rms = np.sqrt(rms / weights["rows"])
    freq = active / weights["rows"]
    np.savez_compressed(
        args.out / "rank.npz",
        score=scores.astype("f4"),
        persona_votes=votes.astype("u1"),
        rms=rms.astype("f4"),
        frequency=freq.astype("f4"),
    )
    candidates = []
    for side, s in side_index.items():
        for layer, unit in candidate_order(scores[s], votes[s], 8):
            candidates.append(
                {
                    "side": side,
                    "layer": layer,
                    "channel": unit,
                    "score": float(scores[s, layer, unit]),
                    "votes": int(votes[s, layer, unit]),
                }
            )
    write_json(
        args.out / "result.json",
        {
            **header,
            "pass": bool(candidates),
            "candidates": candidates,
            "seconds": time.monotonic() - t0,
            "peak_bytes": torch.cuda.max_memory_allocated(),
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for param in ("root", "split", "checkpoint", "pilot", "out"):
        parser.add_argument("--" + param, required=True, type=Path)
    run(parser.parse_args())
