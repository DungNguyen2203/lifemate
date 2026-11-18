#!/bin/bash
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --cpus-per-task=4
#SBATCH --ntasks=1
#SBATCH --mem=24G
#SBATCH --time=00:45:00
#SBATCH --job-name=duytran2525_402_pilot
#SBATCH --output=/datastore/%u/lifemate/logs/asr_neuron_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/asr_neuron_%j.err

set -euo pipefail
umask 077
: "${SLURM_JOB_ID:?Slurm allocation required}"
L="/datastore/$USER/lifemate"
code=$(pwd -P)
[[ $code == "$L"/experiments/402/* ]]
run="$L/runs/neuron402_${SLURM_JOB_ID}"
mkdir "$run"
mkdir "$run/tmp" "$run/cache"
export TMPDIR="$run/tmp" XDG_CACHE_HOME="$run/cache" TORCH_HOME="$run/cache"
export HF_HOME="$L/cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export PYTHONPATH="$code/src" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=4 CUBLAS_WORKSPACE_CONFIG=:4096:8
scontrol show job -o "$SLURM_JOB_ID" > "$run/allocation.txt"
nvidia-smi --query-gpu=name,driver_version --format=csv
uname -sm
"$L/venv/lm/bin/python" -u "$code/training/asr_neuron_pilot.py" \
    --root "$L/data" --split "$L/data/split.json" --checkpoint "$L/runs/asr_ft_7244/checkpoint" \
    --out "$run/pilot"
snapshot="$HF_HOME/hub/models--Qwen--Qwen3.5-4B/snapshots/851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a"
exec "$L/venv/lm/bin/python" -u "$code/training/asr_neuron_explain_pilot.py" "$run/pilot" "$snapshot"
