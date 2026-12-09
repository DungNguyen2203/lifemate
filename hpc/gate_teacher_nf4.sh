#!/bin/bash
# #249: the 27B teacher in NF4 (normal slice) must stay close to its bf16 gate before NF4 KD dumps are trusted.
# Usage (inside a job, from a tree root): bash src/hpc/gate_teacher_nf4.sh <nf4 e2e run> <bf16 e2e run> [max drop]
# Compares the mean proxy score on the NF4 run's samples; exit 1 when NF4 is more than <max drop> (default 2) lower.
set -euo pipefail
source src/hpc/env.sh
python - "$1" "$2" "${3:-2}" <<'PY'
import json, sys
nf4, bf16, drop = sys.argv[1], sys.argv[2], float(sys.argv[3])
a = {s["id"]: s["score"] for s in json.load(open(nf4 + "/eval.json"))["per_sample"]}
b = {s["id"]: s["score"] for s in json.load(open(bf16 + "/eval.json"))["per_sample"]}
ids = sorted(set(a) & set(b))
ma, mb = 100 * sum(a[i] for i in ids) / len(ids), 100 * sum(b[i] for i in ids) / len(ids)
same = sum(a[i] == b[i] for i in ids)
print(json.dumps({"samples": len(ids), "nf4": round(ma, 2), "bf16": round(mb, 2), "same_score": same}))
sys.exit(0 if ma >= mb - drop else 1)
PY
