#!/bin/bash
# R7 (#92): parameter count from safetensors headers + sha256 of every file of the models that ship.
# Submit: LLM_DIR=runs/planner_<id>/merged ASR_DIR=runs/asr_ft_<id>/checkpoint \
#         sbatch --chdir=/datastore/$USER/lifemate --export=ALL -J <user>_<issue>_audit src/hpc/model_audit.sbatch
#SBATCH --job-name=lifemate_audit
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/audit_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/audit_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" && -d "${LLM_DIR:-}" && -d "${ASR_DIR:-}" ]] || { echo 'BLOCKED: run inside Slurm with LLM_DIR, ASR_DIR' >&2; exit 2; }
source src/hpc/env.sh
export PYTHONPATH=$PWD/src/src
mkdir -p runs/audit_$SLURM_JOB_ID
python -m lifemate.model_audit --component "llm=$PWD/$LLM_DIR" --component "asr=$PWD/$ASR_DIR" \
  --out runs/audit_$SLURM_JOB_ID/audit.json
