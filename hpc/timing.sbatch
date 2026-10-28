#!/bin/bash
# P20.a evidence: bf16 LLM component latency + fp16 ASR baseline dev WER/latency on the MIG slice.
# Submit: sbatch --chdir=/datastore/$USER/lifemate src/hpc/timing.sbatch
#SBATCH --job-name=lifemate_timing
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/timing_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/timing_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" ]] || { echo 'BLOCKED: run inside Slurm' >&2; exit 2; }
source src/hpc/env.sh
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
cd src
python hpc/llm_timing.py --text ../data/train/train.jsonl > ../runs/llm_timing_$SLURM_JOB_ID.json
python -m lifemate.evaluate_asr --data-root ../data --split-file ../data/split.json \
  --out ../runs/asr_baseline_$SLURM_JOB_ID
