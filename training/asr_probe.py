"""#357: ASR hypothesis headroom on dev final clips (diagnostic only, never inference or submissions).

`decode` writes, per clip, the hypotheses of several decoding configs (beam sizes, beam N-best, speed-perturbed
input, sampling); `score` reports each config's 1-best WER / entity-error, a majority vote across configs, and the
oracle over all hypotheses: the most a selector that only picks among them (e.g. LLM rescoring) could gain.
Resumable: decode skips (id, config) pairs already in the output.

    python -X utf8 training/asr_probe.py decode <data root> <split.json> <checkpoint dir> <out.jsonl> \
        [--order per_sample.json] [--limit N] [--configs b5,speed0.9_b5]
    python -X utf8 training/asr_probe.py score <data root> <out.jsonl>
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


def score(args):
    from lifemate.data import Dataset
    from lifemate.evaluation import fuzzy_fields

    records = _records(args.root)
    fuzzy = fuzzy_fields(Dataset(Path(args.root), "train").load_catalog())
    rows = list(map(json.loads, open(args.out, encoding="utf-8")))
    refs = {i: records[i]["audio_text"] for i in {r["id"] for r in rows}}

    def flag(i, hyp):
        rec = records[i]
        return entity_error(rec["audio_text"], hyp, rec["label"]["tool_calls"], fuzzy,
                            datetime.fromisoformat(rec["context"]["current_time"]))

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
    a = p.parse_args()
    decode(a) if a.cmd == "decode" else score(a)
