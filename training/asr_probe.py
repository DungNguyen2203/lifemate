"""#357: ASR hypothesis headroom on dev final clips (diagnostic only, never inference or submissions).

`decode` writes, per clip, the hypotheses of several decoding configs (beam sizes, beam N-best, speed-perturbed
input, sampling); `score` reports each config's 1-best WER / entity-error, a majority vote across configs, and the
oracle over all hypotheses: the most a selector that only picks among them (e.g. LLM rescoring) could gain.
Resumable: decode skips (id, config) pairs already in the output.

    python -X utf8 training/asr_probe.py decode <data root> <split.json> <checkpoint dir> <out.jsonl> \
        [--order per_sample.json] [--limit N] [--configs b5,speed0.9_b5]
    python -X utf8 training/asr_probe.py score <data root> <out.jsonl>
    python -X utf8 training/asr_probe.py rescore <data root> <out.jsonl> <checkpoint> <base LM> <planner> <scores.jsonl>
    python -X utf8 training/asr_probe.py select <data root> <scores.jsonl>
"""
import argparse
import collections
import json
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lifemate.asr import SAMPLE_RATE, _pcm, read_wav  # noqa: E402
from lifemate.evaluate_asr import edit_distance, entity_error, normalize  # noqa: E402

CONFIGS = {  # name: (speed factor, generate kwargs); "b5" is the deployed decode, its 1-best first
    "b5": (1.0, dict(num_beams=5, num_return_sequences=5)),
    "b10": (1.0, dict(num_beams=10)),
    "speed0.9_b5": (0.9, dict(num_beams=5)),
    "speed1.1_b5": (1.1, dict(num_beams=5)),
    "sample_t0.5_x4": (1.0, dict(do_sample=True, temperature=0.5, num_return_sequences=4)),
}


def _records(root):
    return {r["id"]: r for r in map(json.loads, open(Path(root) / "train/train.jsonl", encoding="utf-8"))}


def decode(args):
    import torch
    from transformers import WhisperForConditionalGeneration, WhisperProcessor
    from train_asr import speed_perturb

    records = _records(args.root)
    ids = json.load(open(args.split, encoding="utf-8"))["dev"]
    if args.order:  # e.g. the entity-error clips first, so a partial run already answers the question
        rows = json.load(open(args.order, encoding="utf-8"))
        rank = {r["id"]: (not r["entity_error"], -r["errors"]) for r in rows}
        ids = sorted(ids, key=lambda i: rank.get(i, (True, 0)))
    ids = ids[:args.limit] if args.limit else ids
    configs = args.configs.split(",") if args.configs else list(CONFIGS)
    out = Path(args.out)
    done = {(r["id"], r["config"]) for r in map(json.loads, open(out, encoding="utf-8"))} if out.exists() else set()
    device = "cuda" if torch.cuda.is_available() and args.cuda else "cpu"
    processor = WhisperProcessor.from_pretrained(args.checkpoint, local_files_only=True)
    model = WhisperForConditionalGeneration.from_pretrained(args.checkpoint, local_files_only=True,
                                                            dtype=torch.float16 if device == "cuda" else torch.float32)
    model = model.to(device).eval()
    torch.manual_seed(20261106)
    with out.open("a", encoding="utf-8") as stream:
        for n, i in enumerate(ids, 1):
            samples = _pcm(read_wav(Path(args.root) / "train" / records[i]["audio"]))
            for name in configs:
                if (i, name) in done:
                    continue
                speed, kwargs = CONFIGS[name]
                x = samples if speed == 1.0 else speed_perturb(samples, speed)
                feats = processor([x], sampling_rate=SAMPLE_RATE, return_tensors="pt").input_features
                start = time.perf_counter()
                with torch.inference_mode():
                    tokens = model.generate(feats.to(device, dtype=model.dtype), language="vi", task="transcribe",
                                            max_new_tokens=225, **kwargs)
                hyps = [t.strip() for t in processor.batch_decode(tokens, skip_special_tokens=True)]
                stream.write(json.dumps({"id": i, "config": name, "hyps": hyps,
                                         "seconds": round(time.perf_counter() - start, 3)}, ensure_ascii=False) + "\n")
                stream.flush()
            print(f"{n}/{len(ids)} {i}", flush=True)


def summarize(rows, refs, flag):
    """rows: [{id, config, hyps}] for clips decoded by every config; flag(id, hyp) -> entity error."""
    by = collections.defaultdict(dict)
    for r in rows:
        by[r["id"]][r["config"]] = r["hyps"]
    configs = sorted({r["config"] for r in rows})
    ids = sorted(i for i, c in by.items() if len(c) == len(configs))
    words = sum(len(normalize(refs[i])) for i in ids)
    err = lambda i, h: edit_distance(normalize(refs[i]), normalize(h))
    report: dict = {"clips": len(ids)}
    for c in configs:
        report[c] = {"wer": round(sum(err(i, by[i][c][0]) for i in ids) / words, 4),
                     "entity_error": round(sum(flag(i, by[i][c][0]) for i in ids) / len(ids), 4)}
    vote = {}
    for i in ids:  # most frequent 1-best across configs (normalized), ties to the first config in order
        tops = [by[i][c][0] for c in configs]
        counts = collections.Counter(" ".join(normalize(h)) for h in tops)
        vote[i] = max(tops, key=lambda h: counts[" ".join(normalize(h))])
    report["vote"] = {"wer": round(sum(err(i, vote[i]) for i in ids) / words, 4),
                      "entity_error": round(sum(flag(i, vote[i]) for i in ids) / len(ids), 4)}
    pool = {i: [h for c in configs for h in by[i][c]] for i in ids}
    report["oracle_all"] = {"wer": round(sum(min(err(i, h) for h in pool[i]) for i in ids) / words, 4),
                            "entity_error": round(sum(all(flag(i, h) for h in pool[i]) for i in ids) / len(ids), 4),
                            "clips_with_a_different_hypothesis": sum(
                                len({" ".join(normalize(h)) for h in pool[i]}) > 1 for i in ids)}
    return report


def _flagger(root):
    from lifemate.data import Dataset
    from lifemate.evaluation import fuzzy_fields

    records = _records(root)
    fuzzy = fuzzy_fields(Dataset(Path(root), "train").load_catalog())

    def flag(i, hyp):
        rec = records[i]
        return entity_error(rec["audio_text"], hyp, rec["label"]["tool_calls"], fuzzy,
                            datetime.fromisoformat(rec["context"]["current_time"]))
    return records, flag


def candidates(rows):
    """Distinct hypotheses per clip (normalized), b5 1-best first, with how many configs' 1-best agree."""
    by = collections.defaultdict(dict)
    for r in rows:
        by[r["id"]][r["config"]] = r["hyps"]
    out = {}
    for i, c in by.items():
        order = ["b5"] + sorted(k for k in c if k != "b5")
        seen = {}
        for k in order:
            for h in c.get(k, []):
                seen.setdefault(" ".join(normalize(h)), {"hyp": h, "vote": 0})
            if c.get(k):
                seen[" ".join(normalize(c[k][0]))]["vote"] += 1
        out[i] = list(seen.values())
    return out


def rescore(args):
    """GPU: per distinct hypothesis, Whisper log-prob on the original audio and LM log-probs (base Qwen, planner)."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, WhisperForConditionalGeneration, WhisperProcessor

    records = _records(args.root)
    cands = candidates(list(map(json.loads, open(args.probe, encoding="utf-8"))))
    dev = "cuda"
    proc = WhisperProcessor.from_pretrained(args.checkpoint, local_files_only=True)
    tok = proc.tokenizer
    tok.set_prefix_tokens(language="vi", task="transcribe", predict_timestamps=False)
    prefix = len(tok("").input_ids) - 1  # <|startoftranscript|><|vi|><|transcribe|><|notimestamps|>, then <|endoftext|>
    w = WhisperForConditionalGeneration.from_pretrained(args.checkpoint, local_files_only=True, dtype=torch.float16).to(dev).eval()
    for i, cs in cands.items():
        x = _pcm(read_wav(Path(args.root) / "train" / records[i]["audio"]))
        feats = proc([x], sampling_rate=SAMPLE_RATE, return_tensors="pt").input_features.to(dev, torch.float16)
        ids = [tok(c["hyp"]).input_ids for c in cs]
        n = max(map(len, ids))
        batch = torch.tensor([s + [tok.eos_token_id] * (n - len(s)) for s in ids], device=dev)
        with torch.inference_mode():
            enc = w.model.encoder(feats).last_hidden_state.expand(len(ids), -1, -1)
            logp = w(encoder_outputs=(enc,), decoder_input_ids=batch[:, :-1]).logits.float().log_softmax(-1)
        got = logp.gather(-1, batch[:, 1:, None])[..., 0]
        for c, s, g in zip(cs, ids, got):
            c["w"], c["wn"] = g[prefix - 1:len(s) - 1].sum().item(), len(s) - prefix
    del w
    torch.cuda.empty_cache()
    for key, repo in (("q", args.lm), ("p", args.planner)):
        if repo == "-":  # skip this LM
            continue
        lt = AutoTokenizer.from_pretrained(repo, local_files_only=True)
        lm = AutoModelForCausalLM.from_pretrained(repo, local_files_only=True, dtype=torch.bfloat16).to(dev).eval()
        head = lt("Người dùng nói với trợ lý ảo:").input_ids
        for cs in cands.values():
            ids = [head + lt(" " + c["hyp"]).input_ids for c in cs]
            n = max(map(len, ids))
            batch = torch.tensor([s + [lt.pad_token_id or 0] * (n - len(s)) for s in ids], device=dev)
            with torch.inference_mode():
                logp = lm(batch).logits.float().log_softmax(-1)
            got = logp[:, :-1].gather(-1, batch[:, 1:, None])[..., 0]
            for c, s, g in zip(cs, ids, got):
                c[key], c[key + "n"] = g[len(head) - 1:len(s) - 1].sum().item(), len(s) - len(head)
        del lm
        torch.cuda.empty_cache()
    with open(args.out, "w", encoding="utf-8") as f:
        for i, cs in cands.items():
            f.write(json.dumps({"id": i, "cands": cs}, ensure_ascii=False) + "\n")


def pick(cs, lam, mu, lm="q"):
    """Hypothesis maximizing Whisper log-prob + lam * LM log-prob + mu * vote; ties to the first (b5 1-best)."""
    return max(cs, key=lambda c: c["w"] + lam * c.get(lm, 0) + mu * c["vote"])["hyp"]


def select(args):
    """Fit (lam, mu) on one half of the clips, report on the other half (both ways); entity error first, then WER."""
    import hashlib
    records, flag = _flagger(args.root)
    rows = [json.loads(line) for line in open(args.scores, encoding="utf-8")]
    err = lambda i, h: edit_distance(normalize(records[i]["audio_text"]), normalize(h))
    half = lambda i: int(hashlib.sha1(i.encode()).hexdigest(), 16) % 2

    def cost(sub, lam, mu, lm):
        hs = [(r["id"], pick(r["cands"], lam, mu, lm)) for r in sub]
        return sum(flag(i, h) for i, h in hs), sum(err(i, h) for i, h in hs)
    grid = [(lam, mu) for lam in (0, .05, .1, .2, .3, .5, .75, 1) for mu in (0, .5, 1, 2, 4)]
    words = lambda sub: sum(len(normalize(records[r["id"]]["audio_text"])) for r in sub)
    for lm in ("q", "p"):
        for h in (0, 1):
            fit = [r for r in rows if half(r["id"]) == h]
            test = [r for r in rows if half(r["id"]) != h]
            lam, mu = min(grid, key=lambda g: cost(fit, *g, lm))
            base, new = cost(test, 0, 0, lm), cost(test, lam, mu, lm)
            print(f"LM {lm} fit half {h}: lam {lam} mu {mu} | test n {len(test)} entity errors {base[0]} -> {new[0]}, "
                  f"WER {base[1] / words(test):.4f} -> {new[1] / words(test):.4f}")


def score(args):
    records, flag = _flagger(args.root)
    rows = list(map(json.loads, open(args.out, encoding="utf-8")))
    refs = {i: records[i]["audio_text"] for i in {r["id"] for r in rows}}
    print(json.dumps(summarize(rows, refs, flag), indent=1))
    secs = collections.defaultdict(list)
    for r in rows:
        secs[r["config"]].append(r["seconds"])
    print({c: round(sum(s) / len(s), 2) for c, s in secs.items()}, "mean seconds per clip (this machine)")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("decode")
    for a in ("root", "split", "checkpoint", "out"):
        d.add_argument(a)
    d.add_argument("--order")
    d.add_argument("--limit", type=int)
    d.add_argument("--configs")
    d.add_argument("--cuda", action="store_true")
    s = sub.add_parser("score")
    s.add_argument("root")
    s.add_argument("out")
    r = sub.add_parser("rescore")
    for name in ("root", "probe", "checkpoint", "lm", "planner", "out"):
        r.add_argument(name)
    c = sub.add_parser("select")
    c.add_argument("root")
    c.add_argument("scores")
    a = p.parse_args()
    {"decode": decode, "score": score, "rescore": rescore, "select": select}[a.cmd](a)
