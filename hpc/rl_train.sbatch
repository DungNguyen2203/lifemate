#!/bin/bash
# Multi-step GRPO of the planner with the train SDK in the loop (decision #25), from a merged SFT run.
# Submit: BASE_RUN=runs/planner_6769 sbatch --chdir=/datastore/$USER/lifemate --export=ALL -J <user>_<issue>_rl \
#         src/hpc/rl_train.sbatch [train_rl.py args, e.g. --limit 300 --group 4]
# Output: runs/rl_<job>/{adapter,merged,train_log.jsonl}; measure with e2e_dev.sbatch LLM_RUN=runs/rl_<job>.
#SBATCH --job-name=lifemate_rl
#SBATCH --account=uit
#SBATCH --partition=normal
#SBATCH --qos=mig2-35
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=24:00:00
#SBATCH --gres=gpu:2g.35gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/rl_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/rl_%j.err

set -euo pipefail
echo 'RETIRED: multi-env RL breaks the one-ToolEnv-per-sample rule (2910 §8.9, #25); this job must not be submitted' >&2; exit 2
[[ -n "${SLURM_JOB_ID:-}" && -d "${BASE_RUN:-}/merged" ]] || { echo 'BLOCKED: run inside Slurm with BASE_RUN=<run with merged/>' >&2; exit 2; }
source src/hpc/env.sh
python -c "import peft" 2>/dev/null || pip install --no-index --no-deps wheels/peft-0.21.2-py3-none-any.whl
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src
out=$PWD/runs/rl_$SLURM_JOB_ID
cfg=$PWD/runs/rl_${SLURM_JOB_ID}.llm.json
python - "$(realpath "$BASE_RUN")/merged" "$cfg" <<'PY'
import json, os, sys
c = json.load(open(os.environ.get("LLM_BASE_CONFIG", "src/configs/container/llm.json"))); c["repo"] = sys.argv[1]
json.dump(c, open(sys.argv[2], "w"), indent=1)
PY
cd src
python training/train_rl.py --data-root ../data --split-file "${SPLIT:-../data/split.json}" --config "$cfg" --out "$out" \
  --transcripts ../data/crossfit_transcripts.json "$@"
