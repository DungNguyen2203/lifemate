"""v5 T0: oracle / majority vote / pass@k over several e2e runs on the same IDs (diagnostic, never a submission).

    python -X utf8 training/ensemble_runs.py <e2e run dir: eval.json + run/predictions.jsonl> [...]

Vote: most frequent exact tool_calls list per sample; ties go to the first run given.
"""
import collections
import json
import statistics
import sys
from pathlib import Path


def load(run: Path):
    scores = {e["id"]: e["score"] for e in json.loads((run / "eval.json").read_text(encoding="utf-8"))["per_sample"]}
    preds = run / "run" / "predictions.jsonl"
    if not preds.exists():
        preds = run / "predictions.jsonl"
    calls = {}
    for line in preds.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            calls[row["id"]] = json.dumps(row["tool_calls"], sort_keys=True, ensure_ascii=False)
    return scores, calls


def summary(runs):
    ids = list(runs[0][0])
    mean = lambda f: round(100 * statistics.mean(f(i) for i in ids), 2)

    def vote(i):
        counts = collections.Counter(c[i] for _, c in runs)
        top = max(counts.values())
        return next(s[i] for s, c in runs if counts[c[i]] == top)

    return {"samples": len(ids), "runs": len(runs),
            "single_mean": round(statistics.mean(mean(lambda i, s=s: s[i]) for s, _ in runs), 2),
            "vote": mean(vote), "oracle": mean(lambda i: max(s[i] for s, _ in runs)),
            "pass_at_k": round(100 * sum(any(s[i] == 1 for s, _ in runs) for i in ids) / len(ids), 2),
            "all_agree": sum(len({c[i] for _, c in runs}) == 1 for i in ids),
            "all_zero": sum(max(s[i] for s, _ in runs) == 0 for i in ids)}


if __name__ == "__main__":
    print(json.dumps(summary([load(Path(p)) for p in sys.argv[1:]])))
