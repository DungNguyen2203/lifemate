"""#200: error taxonomy of one fold e2e run (train gold only), by the first call where gold and prediction differ.

    python -X utf8 training/fold_errors.py <e2e run dir: eval.json, predictions.jsonl, journal.jsonl> <train.jsonl> <split.json>
"""
import collections
import json
import sys
import unicodedata


def norm(s):
    return " ".join(unicodedata.normalize("NFC", str(s)).lower().split())


def wer(ref, hyp):
    r, h = norm(ref).split(), norm(hyp).split()
    d = list(range(len(h) + 1))
    for i, a in enumerate(r, 1):
        prev, d[0] = d[0], i
        for j, b in enumerate(h, 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (a != b))
    return d[len(h)] / max(1, len(r))


def classify(g, p, status):
    if status != "ok":
        return "lỗi/timeout"
    if not p:
        return "không gọi gì"
    for a, b in zip(g, p):
        if a["name"] != b["name"]:
            if "sys.ask_missing_info" in (a["name"], b["name"]):
                return "hỏi thừa" if b["name"] == "sys.ask_missing_info" else "lẽ ra phải hỏi"
            return "sai tool" + (" (gọi đúng tool nhưng sai thứ tự)" if b["name"] in {x["name"] for x in g} else "")
        if a["arguments"] != b["arguments"]:
            keys = sorted(set(a["arguments"]) ^ set(b["arguments"]))
            return "sai tên tham số" if keys else "sai giá trị tham số"
    return "thiếu call" if len(p) < len(g) else "thừa call"


def main(run, train_path, split_path):
    gold = {r["id"]: r for r in map(json.loads, open(train_path, encoding="utf-8"))}
    split = json.load(open(split_path, encoding="utf-8"))
    held = set(split["holdout_apps"])
    ev = {r["id"]: r for r in json.load(open(f"{run}/eval.json", encoding="utf-8"))["per_sample"]}
    pred = {r["id"]: r for r in map(json.loads, open(f"{run}/predictions.jsonl", encoding="utf-8"))}
    jour = {r["id"]: r for r in map(json.loads, open(f"{run}/journal.jsonl", encoding="utf-8"))
            if r.get("event") not in (None, "started")}

    rows = []
    for k, e in ev.items():
        if e["score"] >= 1:
            continue
        g, p = gold[k]["label"]["tool_calls"], pred[k]["tool_calls"]
        j = jour.get(k, {})
        asr = (j.get("trace") or {}).get("request_text", "")
        apps = {c["name"].split(".")[0] for c in g}
        rows.append({"id": k, "score": e["score"], "kind": classify(g, p, j.get("status", "ok")),
                     "held": bool(apps & held), "wer": wer(gold[k]["audio_text"], asr), "gold_n": len(g)})

    zero = [r for r in rows if r["score"] == 0]
    print(json.dumps({"samples": len(ev), "below_1": len(rows), "zero": len(zero),
                      "dev_held_out_app": sum(bool({c["name"].split(".")[0] for c in gold[k]["label"]["tool_calls"]} & held)
                                              for k in ev)}, ensure_ascii=False))
    for name, sub in (("điểm 0", zero), ("điểm từng phần", [r for r in rows if r["score"] > 0])):
        c = collections.Counter(r["kind"] for r in sub)
        lost = collections.Counter()
        for r in sub:
            lost[r["kind"]] += 1 - r["score"]
        print(f"== {name}: {len(sub)} mẫu, mất {sum(lost.values()):.1f} điểm-mẫu")
        for kind, n in c.most_common():
            s = [r for r in sub if r["kind"] == kind]
            print(f"  {kind:42s} {n:3d}  mất {lost[kind]:5.1f}  app giữ riêng {sum(r['held'] for r in s):3d}"
                  f"  ASR WER>0.15 {sum(r['wer'] > 0.15 for r in s):3d}  gold≥3 call {sum(r['gold_n'] >= 3 for r in s):3d}")
    total_lost = sum(1 - e["score"] for e in ev.values())
    asr_bad = [r for r in rows if r["wer"] > 0.15]
    print(json.dumps({"total_lost_points_x100": round(100 * total_lost / len(ev), 2),
                      "lost_on_held_out_app_x100": round(100 * sum(1 - r["score"] for r in rows if r["held"]) / len(ev), 2),
                      "lost_with_asr_wer_gt_0.15_x100": round(100 * sum(1 - r["score"] for r in asr_bad) / len(ev), 2)},
                     ensure_ascii=False))
    json.dump(rows, open(f"{run}/errors_taxonomy.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(*sys.argv[1:4])
