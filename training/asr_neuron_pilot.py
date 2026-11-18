"""Technical pilot on 12 discovery clips for #401. No validation/holdout scoring here."""

from __future__ import annotations

import argparse
from contextlib import contextmanager, ExitStack
from datetime import datetime
import hashlib
import json
from pathlib import Path
import platform
import time
import wave

from lifemate.asr import OfflineTranscriber, SAMPLE_RATE, _pcm, read_wav, split_frames
from lifemate.data import Dataset
from lifemate.dev_split import make_dev_split, profile_group
from lifemate.evaluate_asr import entity_error, load_train_records, normalize
from lifemate.evaluation import fuzzy_fields


BASE_REV = "b9136a44b5f2ca664bd0b8f74baecf1715f6eeeb"
SPLIT_SHA = "e0c40d1b27487f5a67bf473be1491c08fc97b4aae77a9034e730b49f740b52f3"
D_SHA = "0b28b4dfda22e5b69d4a80ac9433d57bfebea39f3776d559b635f9047c550d6d"


def first_divergence(gold, hyp):
    for pos, (g, w) in enumerate(zip(gold, hyp)):
        if g != w:
            if pos == 0:
                raise ValueError("inconsistent initial decoder token")
            return list(gold[:pos]), g, w
    if len(gold) != len(hyp):
        raise ValueError("token sequences require explicit EOS")
    return None


def paired_changes(before, after):
    if before.keys() != after.keys():
        raise ValueError("paired IDs differ")
    labels = {
        (True, False): "fixed",
        (False, True): "broken",
        (True, True): "still_wrong",
        (False, False): "still_right",
    }
    counts = dict.fromkeys(labels.values(), 0)
    for key in before:
        counts[labels[before[key], after[key]]] += 1
    return counts


@contextmanager
def inhibit_channel(layer, channel, dose):
    if not 0 <= dose <= 1 or channel < 0:
        raise ValueError("invalid channel or dose")
    stats = {"calls": 0}

    def hook(_module, arguments):
        stats["calls"] += 1
        activation = arguments[0]
        changed = activation.clone()
        changed[..., channel] *= 1 - dose
        return (changed, *arguments[1:])

    handle = layer.register_forward_pre_hook(hook)
    try:
        yield stats
    finally:
        handle.remove()


def sha_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def discovery(dataset, split):
    if sha_file(split) != SPLIT_SHA:
        raise ValueError("unexpected persona split hash")
    train = json.loads(split.read_text(encoding="utf8"))["train"]
    records = load_train_records(dataset.root, train)
    groups = {i: profile_group(r["context"]) for i, r in records.items()}
    ids = make_dev_split(train, groups, 20261118, 1 / 3)["train"]
    digest = hashlib.sha256(("\n".join(ids) + "\n").encode()).hexdigest()
    if digest != D_SHA:
        raise ValueError("unexpected discovery IDs")
    return {i: records[i] for i in ids}


def pilot_ids(records, dataset):
    """Deterministic persona coverage plus duration extremes, without looking at H or labels."""
    lengths = {}
    for sample_id, row in records.items():
        with wave.open(str(dataset._audio(row["audio"])), "rb") as wav:
            lengths[sample_id] = wav.getnframes()
    ordered = sorted(records, key=lambda i: hashlib.sha256(("402:" + i).encode()).hexdigest())
    ids = [min(ordered, key=lengths.get), max(ordered, key=lengths.get)]
    seen = {profile_group(records[i]["context"]) for i in ids}
    for i in ordered:
        group = profile_group(records[i]["context"])
        if group not in seen:
            seen.add(group)
            ids.append(i)
    for i in ordered:
        if len(ids) == 12:
            break
        if i not in ids:
            ids.append(i)
    if len(set(ids)) != 12:
        raise ValueError("pilot must contain 12 distinct clips")
    return ids


def decode(asr, path, beams):
    return decode_frames(asr, read_wav(path), beams)


def decode_frames(asr, frames, beams):
    import torch

    pieces = split_frames(frames)
    features = asr._processor(
        [_pcm(p) for p in pieces], sampling_rate=SAMPLE_RATE, return_tensors="pt"
    ).input_features.to(asr.device, dtype=asr._model.dtype)
    with torch.inference_mode():
        seq = asr._model.generate(
            features,
            language="vi",
            task="transcribe",
            do_sample=False,
            num_beams=beams,
            max_new_tokens=225,
            num_return_sequences=1,
        )
    text = " ".join(t.strip() for t in asr._processor.batch_decode(seq, skip_special_tokens=True)).strip()
    return {"hyp": text, "tokens": seq.tolist()}


def investigate(asr, path, prefix, good, wrong, observer=None):
    """One backward pass ranks all FFN coordinates. Read lens from raw decoder block outputs."""
    import torch

    m = asr._model
    if len(split_frames(read_wav(path))) != 1:
        raise ValueError("whole-utterance forced targets require single-chunk audio")
    features = asr._processor(
        _pcm(read_wav(path)), sampling_rate=SAMPLE_RATE, return_tensors="pt"
    ).input_features.to(m.device, dtype=m.dtype)
    features = features.detach().requires_grad_(True)
    decoder_ids = torch.tensor([prefix], device=m.device)
    ranked, lens = [], {}
    last_projection = []
    with ExitStack() as handles:
        for side, tower in (("encoder", m.model.encoder), ("decoder", m.model.decoder)):
            for idx, block in enumerate(tower.layers):

                def track(_module, args, side=side, idx=idx):
                    a = args[0]
                    activation = a.detach()

                    def on_grad(grad):
                        impact = (-grad.float() * activation.float()).sum(dim=(0, 1))
                        if not torch.isfinite(impact).all():
                            raise ValueError(f"nonfinite attribution at {side}/{idx}")
                        if observer is not None:
                            z = activation.float()
                            observer(
                                side,
                                idx,
                                impact,
                                z.square().mean(dim=(0, 1)),
                                (z > 0).float().mean(dim=(0, 1)),
                                z.mean(dim=(0, 1)),
                            )
                        value, channel = impact.max(dim=0)
                        ranked.append((float(value), side, idx, int(channel)))

                    a.register_hook(on_grad)

                handles.callback(block.fc2.register_forward_pre_hook(track).remove)
                if side == "decoder":

                    def read_lens(_module, _args, result, idx=idx):
                        raw = result[0] if isinstance(result, tuple) else result
                        with torch.no_grad():
                            projected = m.proj_out(m.model.decoder.layer_norm(raw[:, -1:]))[0, 0].float()
                            lens[idx] = float(projected[good] - projected[wrong])
                            if idx == len(m.model.decoder.layers) - 1:
                                last_projection.append(projected)

                    handles.callback(block.register_forward_hook(read_lens).remove)
        out = m(input_features=features, decoder_input_ids=decoder_ids, use_cache=False)
        logits = out.logits[0, -1].float()
        margin = logits[good] - logits[wrong]
        margin.backward()
    if len(ranked) != len(m.model.encoder.layers) + len(m.model.decoder.layers):
        raise ValueError("missing encoder/decoder FFN gradients")
    lens_matches = torch.allclose(last_projection[0], logits.detach(), atol=0.125, rtol=0.002)
    value, side, layer, channel = max(ranked)
    return {
        "side": side,
        "layer": layer,
        "channel": channel,
        "grad_score": value,
        "raw_margin": float(margin.detach()),
        "lens": lens,
        "lens_matches": bool(lens_matches),
        "lens_max_abs": float((last_projection[0] - logits.detach()).abs().max()),
    }


def forced_margin(asr, path, prefix, good, wrong, boost=0):
    """Positive control on actual forward logits. The hook never enters free decoding."""
    import torch

    m = asr._model
    features = asr._processor(
        _pcm(read_wav(path)), sampling_rate=SAMPLE_RATE, return_tensors="pt"
    ).input_features.to(m.device, dtype=m.dtype)

    def add_to_target(_module, _args, logits):
        result = logits.clone()
        result[:, -1, good] += boost
        return result

    with ExitStack() as handles, torch.inference_mode():
        if boost:
            handles.callback(m.proj_out.register_forward_hook(add_to_target).remove)
        out = m(
            input_features=features,
            decoder_input_ids=torch.tensor([prefix], device=m.device),
            use_cache=False,
        )
        logits = out.logits[0, -1].float()
        return float(logits[good] - logits[wrong])


def pilot(args):
    import torch
    import transformers

    if not torch.cuda.is_available() or torch.cuda.device_count() != 1:
        raise RuntimeError("pilot requires one allocated CUDA device")
    t0 = time.monotonic()
    args.out.mkdir(parents=True, exist_ok=False)
    dataset = Dataset(args.root, "train")
    records = discovery(dataset, args.split)
    ids = pilot_ids(records, dataset)
    paths = {i: dataset._audio(records[i]["audio"]) for i in ids}
    asr = OfflineTranscriber(str(args.checkpoint), BASE_REV, num_beams=5, device="cuda")
    asr.load()
    m = asr._model
    m.requires_grad_(False)
    if m.config.encoder_layers != 32 or m.config.decoder_layers != 32 or m.config.decoder_ffn_dim != 5120:
        raise ValueError("unexpected architecture for 7244")
    evidence = {
        "split_sha256": SPLIT_SHA,
        "D_sha256": D_SHA,
        "scope": "D technical pilot only",
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "arch": platform.machine(),
        "gpu": torch.cuda.get_device_name(),
        "weight_sha256": sha_file(args.checkpoint / "model.safetensors"),
        "checkpoint": str(args.checkpoint.resolve()),
        "ids": ids,
    }

    def save(name, data):
        (args.out / name).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf8")

    save("manifest.json", evidence)
    baseline = {i: decode(asr, paths[i], 5) for i in ids}
    long_frames = max((read_wav(p) for p in paths.values()), key=len)
    # A concatenation of the longest pilot clip exercises chunking when all natural D clips are short.
    multichunk = long_frames * (1 + (2 * 28 * SAMPLE_RATE) // len(long_frames))
    chunk_baseline = decode_frames(asr, multichunk, 5)["tokens"]
    greedy = {i: decode(asr, paths[i], 1)["tokens"] for i in ids}
    save("baseline.json", baseline)
    normal_entry_matches = all(asr.transcribe(paths[i]) == baseline[i]["hyp"] for i in ids)
    tok = asr._processor.tokenizer
    tok.set_prefix_tokens(language="vi", task="transcribe", predict_timestamps=False)
    contrasts = {}
    for i in ids:
        if len(baseline[i]["tokens"]) != 1:
            continue
        ref, hyp = records[i]["audio_text"], baseline[i]["hyp"]
        if normalize(ref) == normalize(hyp):
            continue
        # Tokenize both texts with the same Whisper forced prefix and EOS.
        contrast = first_divergence(tok(ref).input_ids, tok(hyp).input_ids)
        if contrast:
            contrasts[i] = contrast
    # Even a pilot with few natural errors can exercise the machinery. Mark the control as such.
    control_only = not contrasts
    if control_only:
        i = next(i for i in ids if len(baseline[i]["tokens"]) == 1)
        target = tok(baseline[i]["hyp"]).input_ids
        pos = len(tok.prefix_tokens)
        foil = next(v for v in tok(" khác", add_special_tokens=False).input_ids if v != target[pos])
        contrasts[i] = (target[:pos], target[pos], foil)
    diagnostics = {}
    for i, (prefix, good, wrong) in contrasts.items():
        diagnostics[i] = investigate(asr, paths[i], prefix, good, wrong)
    save("diagnostic.json", diagnostics)
    i = max(diagnostics, key=lambda key: diagnostics[key]["grad_score"])
    best = diagnostics[i]
    layer = getattr(m.model, best["side"]).layers[best["layer"]].fc2
    channel = best["channel"]
    contrast = contrasts[i]
    raw = forced_margin(asr, paths[i], *contrast)
    boosted = forced_margin(asr, paths[i], *contrast, boost=8)
    with inhibit_channel(layer, channel, 0) as zero_calls:
        same5 = all(decode(asr, paths[k], 5)["tokens"] == baseline[k]["tokens"] for k in ids)
        same1 = all(decode(asr, paths[k], 1)["tokens"] == greedy[k] for k in ids)
        same_chunks = decode_frames(asr, multichunk, 5)["tokens"] == chunk_baseline
    with inhibit_channel(layer, channel, 1) as active_calls:
        exact_delta = forced_margin(asr, paths[i], *contrast) - raw
        intervention = {k: decode(asr, paths[k], 5) for k in ids}
    save("intervention.json", intervention)
    restored = all(decode(asr, paths[k], 5)["tokens"] == baseline[k]["tokens"] for k in ids)
    fuzzy = fuzzy_fields(dataset.load_catalog())

    def errors(predictions, metric):
        result = {}
        for k, row in predictions.items():
            record, hyp = records[k], row["hyp"]
            ref = record["audio_text"]
            if metric == "exact":
                result[k] = normalize(ref) != normalize(hyp)
            else:
                result[k] = entity_error(
                    ref,
                    hyp,
                    record["label"]["tool_calls"],
                    fuzzy,
                    datetime.fromisoformat(record["context"]["current_time"]),
                )
        return result

    checks = {
        "normal_entry": normal_entry_matches,
        "identity_beam5": same5,
        "identity_beam1": same1,
        "forced_margin_control": abs(boosted - raw - 8) < 0.125,
        "identity_multichunk_technical_control": len(chunk_baseline) > 1 and same_chunks,
        "removed_beam5": restored,
        "lens": all(v["lens_matches"] for v in diagnostics.values()),
        "hooks_called": zero_calls["calls"] > 0 and active_calls["calls"] > 0,
    }
    summary = {
        "passed_technical_checks": all(checks.values()),
        "checks": checks,
        "n": len(ids),
        "natural_contrasts": 0 if control_only else len(contrasts),
        "control_only": control_only,
        "technical_probe_only": {k: best[k] for k in ("side", "layer", "channel")},
        "dose": 1,
        "gradient_estimate": best["grad_score"],
        "measured_delta_margin": exact_delta,
        "positive_control_delta": boosted - raw,
        "peak_allocated_bytes": torch.cuda.max_memory_allocated(),
        "seconds": time.monotonic() - t0,
        "entity": paired_changes(errors(baseline, "entity"), errors(intervention, "entity")),
        "exact": paired_changes(errors(baseline, "exact"), errors(intervention, "exact")),
    }
    save("summary.json", summary)
    print(json.dumps(summary), flush=True)
    if not summary["passed_technical_checks"]:
        raise RuntimeError("pilot checks failed; keep validation and holdout closed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for param in ("root", "split", "checkpoint", "out"):
        parser.add_argument("--" + param, required=True, type=Path)
    pilot(parser.parse_args())
