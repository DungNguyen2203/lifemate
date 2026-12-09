"""#357: CPU audit after OPD (train gold only, no GPU).

`asr-gap`: the same planner on dev291 with ASR vs gold transcripts (e2e_dev, ORACLE=1 for gold): the ASR ceiling,
split by persona and by whether the ASR eval (`evaluate_asr --entity` per_sample.json) flags an entity error.
`rollouts`: sampled student episodes on train records (e2e_dev ORACLE=1 TRACES=1 TRANSCRIPTS=crossfit): failures by
what went wrong in the scorer's terms (state hash right or not, which write differs), and score by the ASR error type
in the transcript the student read. Rollouts are in-sample when the student trained on these records.

    python -X utf8 training/postopd_audit.py asr-gap <asr e2e run> <gold e2e run> <asr eval per_sample.json> <data root>
    python -X utf8 training/postopd_audit.py rollouts <data root> <crossfit.json> <e2e run> [<e2e run> ...]
"""
import collections
import json
import random
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from lifemate.data import Dataset  # noqa: E402
from lifemate.evaluate_asr import _spoken, _spoken_l1, _spoken_values, _verbs, edit_distance, normalize  # noqa: E402
from lifemate.evaluation import _matches, fuzzy_fields  # noqa: E402

ASK = "sys.ask_missing_info"


def failure_class(gold, pred, hash_match, kinds, fuzzy, props):
    """What the scorer saw go wrong: hash right means only call matching lost points (read-call conventions)."""
    if not gold:
        return "làm khi gold không làm gì"
    if hash_match:
        return "state đúng, chỉ lệch call đọc"
    if any(c["name"] == ASK for c in gold) != any(c["name"] == ASK for c in pred):
        return "hỏi lại hay làm luôn"
    gw = [c for c in gold if kinds.get(c["name"]) == "write"]
    pw = [c for c in pred if kinds.get(c["name"]) == "write"]
    lost_g = [c for c in gw if not any(_matches(c, d, fuzzy) for d in pw)]
    lost_p = [d for d in pw if not any(_matches(c, d, fuzzy) for c in gw)]
    if lost_p and not lost_g:
        return "write thừa"
    if lost_g and not lost_p:
        return "thiếu write"
    pairs = [(a, b) for a in lost_g for b in lost_p if a["name"] == b["name"]]
    if not pairs:
        return "sai tool write"
    a, b = pairs[0]
    keys = [k for k in a["arguments"] if a["arguments"][k] != b["arguments"].get(k)] + \
           [k for k in b["arguments"] if k not in a["arguments"]]
    key = keys[0] if keys else ""
    prop = props.get(a["name"], {}).get(key, {})
    if "x-ref" in prop or key.endswith("_id"):
        return "write sai đối tượng (id)"
    if key in fuzzy.get(a["name"], set()):
        return "write sai văn bản tự do"
    if any(s in key for s in ("time", "start", "end", "date")):
        return "write sai thời gian"
    return "write sai số/enum/khác"


def transcript_flags(record, hyp, fuzzy):
    """ASR error types in `hyp` against the record's gold final-turn text (evaluate_asr's entity rules)."""
    ref, calls = record["audio_text"], record["label"]["tool_calls"]
    now = datetime.fromisoformat(record["context"]["current_time"])
    ref_w, hyp_w = normalize(ref), normalize(hyp)
    flags = set()
    if any(not _spoken(hyp_w, v) for v in _spoken_values(ref_w, calls, fuzzy)):
        flags.add("slot")
    if _spoken_l1(ref, calls, now) - _spoken_l1(hyp, calls, now):
        flags.add("số/giờ")
    if _verbs(ref_w) != _verbs(hyp_w):
        flags.add("động từ")
    if edit_distance(ref_w, hyp_w) / max(1, len(ref_w)) > 0.3:
        flags.add("WER>30%")
    return flags


def _per_sample(run):
    return {r["id"]: r for r in json.load(open(Path(run) / "eval.json", encoding="utf-8"))["per_sample"]}


def _jsonl(path):
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]


def asr_gap(asr_run, gold_run, asr_eval, root):
    a, b = _per_sample(asr_run), _per_sample(gold_run)
    flagged = {r["id"]: r for r in json.load(open(asr_eval, encoding="utf-8"))}
    records = {r["id"]: r for r in _jsonl(Path(root) / "train/train.jsonl")}
    ids = sorted(a)
    d = [b[i]["score"] - a[i]["score"] for i in ids]
    rng = random.Random(20261106)
    boot = sorted(sum(d[rng.randrange(len(d))] for _ in d) / len(d) for _ in range(5000))
    print(f"gold - ASR: {100 * sum(d) / len(d):.2f} CI90 [{100 * boot[250]:.2f}, {100 * boot[4750]:.2f}], "
          f"W/L {sum(x > 0 for x in d)}/{sum(x < 0 for x in d)}, n {len(d)}")
    groups = collections.defaultdict(list)
    for i in ids:
        p = records[i]["context"]["user_profile"]
        groups[f"{p['name']}/{p['city']}"].append(i)
    groups["có lỗi thực thể ASR"] = [i for i in ids if flagged[i]["entity_error"]]
    groups["không lỗi thực thể"] = [i for i in ids if not flagged[i]["entity_error"]]
    for name, sub in groups.items():
        gap = sum(b[i]["score"] - a[i]["score"] for i in sub)
        wer = sum(flagged[i]["errors"] for i in sub) / max(1, sum(flagged[i]["ref_words"] for i in sub))
        print(f"  {name:24s} n {len(sub):3d}  WER {wer:.3f}  gap/mẫu {100 * gap / len(sub):6.2f}  "
              f"phần của tổng {gap / sum(d):5.0%}")


def rollouts(root, crossfit, runs):
    ds = Dataset(Path(root), "train")
    catalog = ds.load_catalog()
    fuzzy = fuzzy_fields(catalog)
    tools = [t for app in catalog["apps"] for t in app["tools"]]
    kinds = {t["name"]: t["kind"] for t in tools}
    props = {t["name"]: t["parameters"].get("properties", {}) for t in tools}
    records = {r["id"]: r for r in _jsonl(Path(root) / "train/train.jsonl")}
    heard = json.load(open(crossfit, encoding="utf-8"))
    eps = collections.defaultdict(list)
    for run in runs:
        ev = _per_sample(run)
        pred = {r["id"]: r for r in _jsonl(Path(run) / "run/predictions.jsonl")}
        trace = {r["id"]: r.get("trace") or {} for r in _jsonl(Path(run) / "run/journal.jsonl")
                 if r.get("event") not in (None, "started")}
        for i, e in ev.items():
            rec = records[i]
            text = trace.get(i, {}).get("request_text", "")
            flags = transcript_flags(rec, text, fuzzy) if rec["audio"] in heard else {"(transcript gold)"}
            eps[i].append({"score": e["score"], "flags": flags or {"sạch"},
                           "kind": None if e["score"] >= 1 else failure_class(
                               rec["label"]["tool_calls"], pred[i]["tool_calls"], e["hash_match"], kinds, fuzzy, props)})
    n = sum(len(v) for v in eps.values())
    print(f"episodes {n}, mean {100 * sum(x['score'] for v in eps.values() for x in v) / n:.2f}")
    by_flag = collections.defaultdict(list)
    for v in eps.values():
        for x in v:
            for f in x["flags"]:
                by_flag[f].append(x["score"])
    for f, s in sorted(by_flag.items(), key=lambda z: -len(z[1])):
        print(f"  transcript {f:18s} n {len(s):5d}  mean {100 * sum(s) / len(s):6.2f}")
    stable = {i for i, v in eps.items() if len(v) > 1 and all(x["score"] < 1 for x in v)}
    for name, keep in (("mọi lỗi", set(eps)), (f"lỗi ở mọi lần lấy mẫu ({len(stable)} bản ghi)", stable)):
        lost = collections.Counter()
        for i in keep:
            for x in eps[i]:
                if x["kind"]:
                    lost[x["kind"]] += 1 - x["score"]
        print(f"== {name}: mất {100 * sum(lost.values()) / n:.2f} điểm / 100 episode")
        for kind, v in lost.most_common():
            print(f"  {kind:32s} {100 * v / n:5.2f}  ({v / sum(lost.values()):.1%})")


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    asr_gap(*args) if cmd == "asr-gap" else rollouts(args[0], args[1], args[2:])
