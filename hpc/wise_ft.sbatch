#!/bin/bash
# P3 (#87): WiSE-FT / adapter averaging -> runs/wise_<job>/merged, usable as LLM_RUN for e2e_dev.sbatch.
# Submit: ADAPTERS="runs/planner_<id>/adapter_epoch1 runs/planner_<id>/adapter" ALPHA=0.8 \
#         sbatch --chdir=/datastore/$USER/lifemate --export=ALL -J <user>_<issue>_wise src/hpc/wise_ft.sbatch
# Optional: CHECK=runs/planner_<id>/merged (with ALPHA=1 and one adapter: must match PEFT's merge).
#SBATCH --job-name=lifemate_wise
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=01:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/wise_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/wise_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" && -n "${ADAPTERS:-}" && -n "${ALPHA:-}" ]] || { echo 'BLOCKED: run inside Slurm with ADAPTERS, ALPHA' >&2; exit 2; }
source src/hpc/env.sh
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src
out=$PWD/runs/wise_${RUN_ID:-$SLURM_JOB_ID}  # RUN_ID: see planner_train.sbatch
adapters=()
for a in $ADAPTERS; do adapters+=("$PWD/$a"); done
cd src
python training/wise_ft.py --config "${LLM_BASE_CONFIG:-configs/llm-model.example.json}" --adapters "${adapters[@]}" \
  --alpha "$ALPHA" ${TIES:+--ties "$TIES"} --out "$out/merged" ${CHECK:+--check-against "$PWD/../$CHECK"}
