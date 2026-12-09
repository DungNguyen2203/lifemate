#!/bin/bash
# P22.b: LoRA SFT of the planner LLM, then dev next-call eval (base vs LoRA) in the same job.
# Submit: sbatch --chdir=/datastore/$USER/lifemate src/hpc/planner_train.sbatch [extra train args]
# MODE=kd-dump --kd-teacher <merged dir> [same train args]: teacher top-k for KD (#219).
# Final model: SPLIT=../data/split_all.json (train = every train ID, dev empty) trains on all and skips dev evals.
#SBATCH --job-name=lifemate_planner_lora
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=24:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/planner_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/planner_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" ]] || { echo 'BLOCKED: run inside Slurm' >&2; exit 2; }
# 01/11: Qwen3.5 runs submitted without these fell back to torch kernels (29 vs 11 s/step: 8424/8425 would time out).
# Default them on for Qwen3.5 configs; LIFEMATE_FLA=0 still opts out.
if [[ " $* " == *qwen35* || " $* " == *qwen38* ]]; then export LIFEMATE_FLA=${LIFEMATE_FLA:-1} LIFEMATE_FLA_TRAIN=${LIFEMATE_FLA_TRAIN:-1}; fi
if [[ " $* " == *qwen38* ]]; then export PYTORCH_CUDA_ALLOC_CONF=${PYTORCH_CUDA_ALLOC_CONF:-expandable_segments:True}; fi  # 8529 OOM: 3GB reserved but unallocated
source src/hpc/env.sh
python -c "import bitsandbytes" 2>/dev/null || pip install -q --no-index --no-deps wheels/bitsandbytes-0.50.2-py3-none-manylinux_2_24_x86_64.whl  # T4 NF4 teacher
python -c "import peft" 2>/dev/null || { pip install --no-index --no-deps wheels/peft-0.21.2-py3-none-any.whl && pip freeze > logs/planner_${SLURM_JOB_ID}.freeze; }
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src${PYTHONPATH:+:$PYTHONPATH}  # keep fla/Triton from env.sh (LIFEMATE_FLA_TRAIN)
out=$PWD/runs/planner_${RUN_ID:-$SLURM_JOB_ID}  # RUN_ID: several runs in one allocation (t4_large.sbatch)
eval_limit=${EVAL_LIMIT:-400}
cd src
args=(--data-root ../data --split-file "${SPLIT:-../data/split.json}")
if [[ ${MODE:-train} == kd-dump ]]; then  # #219: teacher top-k on the student's chains -> runs/kd_<job>/kd.pt
  python training/train_planner.py kd-dump "${args[@]}" --out "$PWD/../runs/kd_${RUN_ID:-$SLURM_JOB_ID}" "$@"
  exit 0
fi
python training/train_planner.py train "${args[@]}" --out "$out" "$@"
[[ -z ${SPLIT:-} ]] || exit 0
python training/train_planner.py eval "${args[@]}" --adapter "$out/adapter" --out "$out/dev_eval" --limit "$eval_limit"
noisy=../runs/asr_dev_v2/transcripts.json  # made by planner_eval.sbatch
if [[ -s $noisy ]]; then
  python training/train_planner.py eval "${args[@]}" --adapter "$out/adapter" --transcripts "$noisy" \
    --out "$out/dev_eval_noisy" --limit "$eval_limit"
fi
