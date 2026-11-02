#!/bin/bash
# v5 T5 (#263): weight soup of ASR fine-tunes of one recipe (different seeds; as the planner soup of final v5 B)
# -> runs/asrsoup_<job>/{checkpoint, asr-config.json}, usable as ASR_RUN. EVAL=1: dev291 WER + entity-error of the
# soup (final clips, as asr_train.sbatch), only for runs trained on split.json (dev291 unheard).
# Submit: RUNS="runs/asr_ft_7244 runs/asr_ft_<id>" EVAL=1 sbatch --chdir=<tree> --export=ALL src/hpc/asr_soup.sbatch
#SBATCH --job-name=lifemate_asr_soup
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=01:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/asr_soup_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/asr_soup_%j.err
set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" && -n "${RUNS:-}" ]] || { echo 'BLOCKED: run inside Slurm with RUNS' >&2; exit 2; }
source src/hpc/env.sh
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src
out=$PWD/runs/asrsoup_$SLURM_JOB_ID
ckpts=(); for r in $RUNS; do ckpts+=("$(realpath "$r")/checkpoint"); done
first=$(realpath "${RUNS%% *}")
cd src
python training/average_asr.py --checkpoints "${ckpts[@]}" --out "$out/checkpoint"
python - "$first/asr-config.json" "$out" "$RUNS" <<'PY'
import json, sys
c = json.load(open(sys.argv[1])); c.update(repo=sys.argv[2] + "/checkpoint", note="weight soup of " + sys.argv[3])
json.dump(c, open(sys.argv[2] + "/asr-config.json", "w"), indent=1)
PY
[[ ${EVAL:-0} == 1 ]] || exit 0
python -m lifemate.evaluate_asr --data-root ../data --split-file ../data/split.json --config "$out/asr-config.json" \
  --out "$out/dev_eval" --entity
