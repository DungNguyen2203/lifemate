#!/bin/bash
# Noisy-input dev eval of a planner adapter: P02 dev clips transcribed once by ASR v2 (trained without dev),
# then base vs LoRA next-call on the same 400 dev examples as the clean eval.
# Submit: ADAPTER=runs/planner_6430/adapter sbatch --chdir=/datastore/$USER/lifemate --export=ALL src/hpc/planner_eval.sbatch
#SBATCH --job-name=lifemate_planner_eval
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=08:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/planner_eval_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/planner_eval_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" && -d "${ADAPTER:-}" ]] || { echo 'BLOCKED: run inside Slurm with ADAPTER=<dir>' >&2; exit 2; }
source src/hpc/env.sh
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src
adapter=$(realpath "$ADAPTER")
dev=$PWD/runs/asr_dev_v2
cd src
if [[ ! -s $dev/transcripts.json ]]; then
  mkdir -p "$dev"
  python -c "import json; json.dump(json.load(open('../data/split.json'))['dev'], open('$dev/ids.json', 'w'))"
  python training/transcribe_clips.py transcribe --data-root ../data --ids "$dev/ids.json" \
    --asr-config ../runs/asr_ft_6462/asr-config.json --out "$dev/transcripts.part"
  mv "$dev/transcripts.part" "$dev/transcripts.json"
fi
python training/train_planner.py eval --data-root ../data --split-file ../data/split.json --adapter "$adapter" \
  --transcripts "$dev/transcripts.json" --out "$(dirname "$adapter")/dev_eval_noisy_$SLURM_JOB_ID" --limit "${EVAL_LIMIT:-400}"
