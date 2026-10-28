#!/bin/bash
# P20.a: prefix KV cache before/after on the planner LLM (bf16, MIG 1g.18gb).
# Submit: sbatch --chdir=/datastore/$USER/lifemate src/hpc/prefix_ab.sbatch [--config path]
#SBATCH --job-name=lifemate_prefix_ab
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/prefix_ab_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/prefix_ab_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" ]] || { echo 'BLOCKED: run inside Slurm' >&2; exit 2; }
source src/hpc/env.sh
export HF_HUB_OFFLINE=1
cd src
python hpc/prefix_cache_ab.py --data-root ../data --split-file ../data/split.json "$@" > ../runs/prefix_ab_$SLURM_JOB_ID.json
