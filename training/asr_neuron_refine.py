"""Exact interventions and real activation cards on D, before any V or H access."""

from __future__ import annotations

import argparse
from collections import defaultdict
from contextlib import ExitStack
import json
from pathlib import Path

import numpy as np
import torch

from lifemate.asr import OfflineTranscriber, SAMPLE_RATE, _pcm, read_wav, split_frames
from lifemate.data import Dataset
from lifemate.dev_split import profile_group
from lifemate.evaluate_asr import normalize
from training.asr_neuron_pilot import BASE_REV, decode_frames, discovery, sha_file
from training.asr_neuron_discovery import item_hash, read_json, write_json
from training.asr_neuron_selection import effect_score, matched_controls


def code(c):
    return f"{c['side']}:{c['layer']}:{c['channel']}"


def inputs(asr, pcm, prefix):
    feat = asr._processor(_pcm(pcm), sampling_rate=SAMPLE_RATE, return_tensors="pt").input_features
    return (feat.to(asr.device, dtype=asr._model.dtype), torch.tensor([prefix], device=asr.device))


def score_batch(asr, feat, ids, good, wrong, entries):
    """Each row is one independent single-channel intervention on the same audio/prefix."""
    m = asr._model
    by_layer = defaultdict(list)
    for n, config in enumerate(entries):
        if config:
            by_layer[(config["side"], config["layer"])].append((n, config["channel"], config["dose"]))
    with ExitStack() as handles, torch.inference_mode():
        for (side, layer), edits in by_layer.items():

            def change(_mod, arguments, edits=edits):
                a = arguments[0].clone()
                for row, unit, dose in edits:
                    a[row, :, unit] *= 1 - dose
                return (a, *arguments[1:])

            fc2 = getattr(m.model, side).layers[layer].fc2
            handles.callback(fc2.register_forward_pre_hook(change).remove)
        logits = (
            m(
                input_features=feat.expand(len(entries), -1, -1).contiguous(),
                decoder_input_ids=ids.expand(len(entries), -1).contiguous(),
                use_cache=False,
            )
            .logits[:, -1]
            .float()
        )
        return (logits[:, good] - logits[:, wrong]).tolist()


def batch_deltas(asr, inp, targets, entries, batch_size=4):
    """Match numeric paths by including an identity row in each fixed-size batch."""
    result = []
    for first in range(0, len(entries), batch_size - 1):
        group = entries[first : first + batch_size - 1]
        padded = [None, *group] + [None] * (batch_size - 1 - len(group))
        scores = score_batch(asr, *inp, *targets, padded)
        result.extend(float(v - scores[0]) for v in scores[1 : 1 + len(group)])
    return result


def exact_panel(cases, limit=24):
    """A bounded, prespecified D panel. Give every error persona a turn before repeating."""
    by_group = defaultdict(list)
    for row in cases:
        if row["case"] == "error":
            by_group[row["persona"]].append(row)
    for group in by_group.values():
        group.sort(key=lambda r: item_hash(r["id"]))
    ordered = []
    while any(by_group.values()) and len(ordered) < limit:
        for g in sorted(by_group):
            if by_group[g] and len(ordered) < limit:
                ordered.append(by_group[g].pop(0))
    keys = {r["id"] for r in ordered}
    controls = [r for r in cases if r["case"] == "control" and r["paired_to"] in keys]
    return ordered + controls


def collect_cards(asr, feat, prefix, candidates, true_frames):
    m = asr._model
    grouped = defaultdict(list)
    for c in candidates:
        grouped[(c["side"], c["layer"])].append(c)
    cards = {}
    with torch.inference_mode(), ExitStack() as handles:
        for (side, layer), configs in grouped.items():

            def collect(_mod, args, side=side, configs=configs):
                activ = args[0][0].float()
                window = activ[:true_frames] if side == "encoder" else activ[-3:]
                units = [c["channel"] for c in configs]
                values, times = window[:, units].max(dim=0)
                for c, value, pos in zip(configs, values.tolist(), times.tolist()):
                    cards[code(c)] = [value, pos + (len(activ) - len(window) if side == "decoder" else 0)]

            handles.callback(
                getattr(m.model, side).layers[layer].fc2.register_forward_pre_hook(collect).remove
            )
        m(input_features=feat, decoder_input_ids=prefix, use_cache=False)
    return cards


def integrated_dose(asr, inp, targets, candidate, steps):
    """Integrate d(correct-minus-foil margin)/d(dose), along actual single-channel suppression."""
    m = asr._model
    fc2 = getattr(m.model, candidate["side"]).layers[candidate["layer"]].fc2
    good, wrong = targets
    feat, prefix = inp
    gradients, values = [], []
    for n in range(steps + 1):
        dose = torch.tensor(n / steps, device=feat.device, requires_grad=True)

        def modify(_module, arguments):
            a = arguments[0]
            changed = a.clone()
            j = candidate["channel"]
            changed[..., j] = (a[..., j].float() * (1 - dose)).to(a.dtype)
            return (changed, *arguments[1:])

        handle = fc2.register_forward_pre_hook(modify)
        try:
            logits = m(input_features=feat, decoder_input_ids=prefix, use_cache=False).logits[0, -1].float()
            margin = logits[good] - logits[wrong]
            gradients.append(float(torch.autograd.grad(margin, dose)[0]))
            values.append(float(margin.detach()))
        finally:
            handle.remove()
    integrated = (sum(gradients) - (gradients[0] + gradients[-1]) / 2) / steps
    delta = values[-1] - values[0]
    return {"steps": steps, "integrated": integrated, "measured": delta, "residual": abs(delta - integrated)}


def encoder_lens(asr, inp, targets):
    """Read intermediate encoder blocks through the full decoder with a fixed prefix."""
    m = asr._model
    feat, prefix = inp
    good, wrong = targets
    every_four = {}
    with torch.inference_mode(), ExitStack() as hooks:
        for k in range(3, len(m.model.encoder.layers), 4):

            def keep(_module, _args, result, k=k):
                raw = result[0] if isinstance(result, tuple) else result
                every_four[k] = m.model.encoder.layer_norm(raw)

            hooks.callback(m.model.encoder.layers[k].register_forward_hook(keep).remove)
        m.model.encoder(feat)
        result = {}
        for k, hidden in every_four.items():
            z = m(encoder_outputs=(hidden,), decoder_input_ids=prefix, use_cache=False).logits[0, -1].float()
            result[k] = float(z[good] - z[wrong])
    return result


def transfer_one_channel(asr, source_pcm, dest_pcm, contrast, candidate, *, shift):
    """Natural same-utterance speed pair. Warp only valid encoder frames; keep padding intact."""
    m = asr._model
    side, channel = candidate["side"], candidate["channel"]
    fc2 = getattr(m.model, side).layers[candidate["layer"]].fc2
    prefix, good, wrong = contrast
    source_feat, ids = inputs(asr, source_pcm, prefix)
    dest_feat, _ = inputs(asr, dest_pcm, prefix)
    saved = []

    def record(_module, args):
        saved.append(args[0][0, :, channel].clone())

    def patch(_module, args):
        a = args[0].clone()
        values = saved[0]
        if side == "encoder":
            src_n = min(len(values), (len(source_pcm) // 2 + 319) // 320)
            dst_n = min(a.shape[1], (len(dest_pcm) // 2 + 319) // 320)
            values = torch.nn.functional.interpolate(
                values[:src_n].float()[None, None, :], size=dst_n, mode="linear", align_corners=False
            )[0, 0].to(a.dtype)
        if shift:
            values = values.roll(max(1, len(values) // 2))
        a[0, : len(values), channel] = values
        return (a, *args[1:])

    with torch.inference_mode():
        handle = fc2.register_forward_pre_hook(record)
        try:
            m(input_features=source_feat, decoder_input_ids=ids, use_cache=False)
        finally:
            handle.remove()
        baseline = score_batch(asr, dest_feat, ids, good, wrong, [None])[0]
        handle = fc2.register_forward_pre_hook(patch)
        try:
            return score_batch(asr, dest_feat, ids, good, wrong, [None])[0] - baseline
        finally:
            handle.remove()


def refine(args):
    stage = read_json(args.discovery / "result.json")
    if not stage["pass"] or sha_file(args.checkpoint / "model.safetensors") != stage["weight_sha256"]:
        raise ValueError("invalid discovery gate or checkpoint")
    dataset = Dataset(args.root, "train")
    records = discovery(dataset, args.split)
    candidates = stage["candidates"]
    asr = OfflineTranscriber(str(args.checkpoint), BASE_REV, num_beams=5, device="cuda")
    asr.load()
    asr._model.requires_grad_(False)
    args.out.mkdir(parents=True, exist_ok=False)
    baseline = {
        r["id"]: r
        for r in map(json.loads, (args.discovery / "baseline.jsonl").read_text(encoding="utf8").splitlines())
    }
    cases = read_json(args.discovery / "cases.json")
    for row in cases:
        row["persona"] = item_hash(profile_group(records[row["id"]]["context"]))
    panel = exact_panel(cases)
    write_json(args.out / "exact_panel.json", panel)
    rank = np.load(args.discovery / "rank.npz")
    refs = {}
    for c in candidates:
        side = 0 if c["side"] == "encoder" else 1
        layer = c["layer"]
        excluded = {x["channel"] for x in candidates if x["side"] == c["side"] and x["layer"] == layer}
        seed = 20261118 + int(item_hash(code(c))[:7], 16)
        controls = matched_controls(
            rank["rms"][side, layer], rank["frequency"][side, layer], c["channel"], excluded, seed
        )
        refs[code(c)] = [dict(side=c["side"], layer=layer, channel=int(u)) for u in controls]
    write_json(args.out / "random_controls.json", refs)
    # Numerical shortlist uses exact full inhibition. Matched random comparisons use the same D clips.
    entries = {code(c): c for c in candidates}
    for matched in refs.values():
        entries.update({code(c): c for c in matched})
    configs = [dict(c, dose=1.0) for c in entries.values()]
    rows = []
    with (args.out / "exact.jsonl").open("x", encoding="utf8") as out:
        for r in panel:
            ip = inputs(asr, read_wav(dataset._audio(records[r["id"]]["audio"])), r["contrast"][0])
            values = batch_deltas(asr, ip, r["contrast"][1:], configs, args.batch_size)
            row = {**r, "delta": dict(zip(entries, values))}
            rows.append(row)
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            out.flush()
    valid = []
    for c in candidates:

        def score(key):
            errs = [r["delta"][key] for r in rows if r["case"] == "error"]
            controls = defaultdict(list)
            for r in rows:
                if r["case"] == "control":
                    controls[r["id"]].append(r["delta"][key])
            return effect_score(errs, [np.mean(v) for v in controls.values()])

        key = code(c)
        measured = score(key)
        mean_by_group = defaultdict(list)
        for r in rows:
            if r["case"] == "error":
                mean_by_group[r["persona"]].append(r["delta"][key])
        positive_groups = sum(np.mean(v) > 0 for v in mean_by_group.values())
        null95 = float(np.percentile([score(code(ref)) for ref in refs[key]], 95))
        valid.append(
            {
                **c,
                "measured": measured,
                "positive_personas": positive_groups,
                "null95": null95,
                "mechanistic_at_full_dose": bool(measured > max(0.0, null95) and positive_groups >= 2),
            }
        )
    valid.sort(key=lambda c: (-c["measured"], code(c)))
    # Select discordant cases by their measured sign; these diagnostics never enter H selection.
    with (args.out / "integrals_lens.jsonl").open("x", encoding="utf8") as out:
        for c in valid:
            errors = [r for r in rows if r["case"] == "error"]
            err = min(errors, key=lambda r: (r["delta"][code(c)], item_hash(r["id"])))
            ip = inputs(asr, read_wav(dataset._audio(records[err["id"]]["audio"])), err["contrast"][0])
            row = {
                "id": err["id"],
                "candidate": code(c),
                "choice": "least favorable exact D margin",
                "encoder_lens": encoder_lens(asr, ip, err["contrast"][1:]),
                "integrals": [integrated_dose(asr, ip, err["contrast"][1:], c, n) for n in (8, 32)],
            }
            out.write(json.dumps(row) + "\n")
            out.flush()
    # A negative null comparison is reported separately from a positive mean effect.
    eligible = [c for c in valid if c["measured"] > 0 and c["positive_personas"] >= 2]
    write_json(
        args.out / "refined.json",
        {
            "candidates": valid,
            "numeric": eligible[:2],
            "pass": bool(eligible),
            "weight_sha256": stage["weight_sha256"],
        },
    )
    if not eligible:
        write_json(
            args.out / "complete.json", {"pass": False, "reason": "no neuron survived measured ablation"}
        )
        return
    from training.train_asr import speed_perturb

    with (args.out / "paired_audio.jsonl").open("x", encoding="utf8") as out:
        for err in (r for r in panel if r["case"] == "error"):
            i = err["id"]
            original = read_wav(dataset._audio(records[i]["audio"]))
            for factor in (0.9, 1.1):
                pcm = (
                    np.clip(np.rint(speed_perturb(_pcm(original), factor) * 32768), -32768, 32767)
                    .astype("<i2")
                    .tobytes()
                )
                hyp = decode_frames(asr, pcm, 5)["hyp"]
                recovered = normalize(hyp) == normalize(records[i]["audio_text"])
                effects = {}
                if recovered and len(split_frames(pcm)) == 1:
                    for c in eligible[:2]:
                        effects[code(c)] = {
                            "clean_to_error": transfer_one_channel(
                                asr, pcm, original, err["contrast"], c, shift=False
                            ),
                            "error_to_clean": transfer_one_channel(
                                asr, original, pcm, err["contrast"], c, shift=False
                            ),
                            "shifted": transfer_one_channel(
                                asr, pcm, original, err["contrast"], c, shift=True
                            ),
                        }
                out.write(
                    json.dumps(
                        {"id": i, "speed": factor, "hyp": hyp, "recovered": recovered, "effects": effects},
                        ensure_ascii=False,
                    )
                    + "\n"
                )
    tok = asr._processor.tokenizer
    tok.set_prefix_tokens(language="vi", task="transcribe", predict_timestamps=False)
    personas = sorted({profile_group(r["context"]) for r in records.values()}, key=item_hash)
    explain_personas = set(personas[: (len(personas) + 1) // 2])
    # Use free-decoded text and D-only inputs to collect real activations on correct and wrong contexts.
    with (args.out / "cards.jsonl").open("x", encoding="utf8") as out:
        for i in sorted(records, key=item_hash):
            pcm = read_wav(dataset._audio(records[i]["audio"]))
            if len(split_frames(pcm)) != 1:
                continue
            text = baseline[i]["hyp"]
            seq = tok(text).input_ids[:-1]
            if len(seq) <= len(tok.prefix_tokens):
                continue
            stop = (
                len(tok.prefix_tokens) + 1 + int(item_hash(i)[:8], 16) % (len(seq) - len(tok.prefix_tokens))
            )
            prefix = seq[:stop]
            ip = inputs(asr, pcm, prefix)
            # Whisper encoder stride is 320 samples per frame (16 kHz; two 10-ms feature frames).
            vals = collect_cards(asr, *ip, eligible, max(1, (len(pcm) // 2 + 319) // 320))
            row = {
                "id": i,
                "text": tok.decode(prefix, skip_special_tokens=True),
                "hyp": text,
                "activations": vals,
                "split": "explain"
                if profile_group(records[i]["context"]) in explain_personas
                else "simulate",
                "baseline_wrong": normalize(text) != normalize(records[i]["audio_text"]),
            }
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
    write_json(
        args.out / "complete.json",
        {
            "pass": True,
            "cards_sha256": sha_file(args.out / "cards.jsonl"),
            "refined_sha256": sha_file(args.out / "refined.json"),
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for param in ("root", "split", "checkpoint", "discovery", "out"):
        parser.add_argument("--" + param, type=Path, required=True)
    parser.add_argument("--batch-size", type=int, choices=(2, 3, 4), default=3)
    refine(parser.parse_args())
