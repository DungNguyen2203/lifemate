#!/bin/bash
# Probe Qwen3.5-4B and Qwen3-ASR-0.6B on a GPU (issue #33): download pinned revisions, print facts.
# Submit: sbatch --chdir=/datastore/$USER/lifemate -J <user>_33_probe src/hpc/probe_models.sbatch
#SBATCH --job-name=lifemate_probe
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=01:30:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/probe_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/probe_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" ]] || { echo 'BLOCKED: run inside Slurm' >&2; exit 2; }
source src/hpc/env.sh
export PYTHONPATH=$PWD/src/src
python - <<'PY'
from huggingface_hub import snapshot_download as d
for repo, rev in (("Qwen/Qwen3.5-4B", "851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a"),
                  ("Qwen/Qwen3-ASR-0.6B-hf", "7f1569a48a89f3e3f4dc3a5c9d28bddd903bc76c")):
    print(d(repo, revision=rev))
PY
export HF_HUB_OFFLINE=1
cd src
python training/probe_models.py --data-root ../data --split-file ../data/split.json --whisper-config ../runs/asr_ft_6462/asr-config.json
