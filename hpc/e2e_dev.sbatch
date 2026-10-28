#!/bin/bash
# End-to-end dev run on GPU (AUTHORIZATION §14): ASR -> LLM -> official train SDK, then proxy score + error buckets.
# Submit: ASR_RUN=runs/asr_ft_6462 LLM_RUN=runs/planner_6619 IDS=data/dev30.json \
#         sbatch --chdir=/datastore/$USER/lifemate --export=ALL src/hpc/e2e_dev.sbatch
# Optional: BEAMS (ASR, default 5), BUDGET (s/sample, default 30). Timeouts are kept as partial rows.
#SBATCH --job-name=lifemate_e2e
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=08:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/e2e_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/e2e_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" && -f "${ASR_RUN:-}/asr-config.json" && -d "${LLM_RUN:-}/merged" && -f "${IDS:-}" ]] \
  || { echo 'BLOCKED: run inside Slurm with ASR_RUN, LLM_RUN (has merged/), IDS (JSON list)' >&2; exit 2; }
source src/hpc/env.sh
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src
out=$PWD/runs/e2e_$SLURM_JOB_ID
mkdir -p "$out"
python - "$(realpath "$ASR_RUN")" "$(realpath "$LLM_RUN")" "$out" "${BEAMS:-5}" <<'PY'
import json, sys
asr_run, llm_run, out, beams = sys.argv[1:]
a = json.load(open(asr_run + "/asr-config.json")); a["num_beams"] = int(beams)
json.dump(a, open(out + "/asr.json", "w"), indent=1)
l = json.load(open("src/configs/llm-model.example.json")); l.update(repo=llm_run + "/merged", prefix_cache=True)
json.dump(l, open(out + "/llm.json", "w"), indent=1)
PY
ids=$(python -c "import json,sys; print(','.join(json.load(open(sys.argv[1]))))" "$IDS")
cd src
set +e
python -m lifemate infer --data-root ../data --split train --ids "$ids" --asr-config "$out/asr.json" \
  --llm-config "$out/llm.json" --out "$out/run" --budget-seconds "${BUDGET:-30}" --partial-rows
echo "infer exit=$?"
set -e
python -m lifemate.evaluation --data-root ../data --predictions "$out/run/predictions.jsonl" --out "$out/eval.json"
python training/analyze_errors.py --data-root ../data --predictions "$out/run/predictions.jsonl" --out "$out/errors.json"
