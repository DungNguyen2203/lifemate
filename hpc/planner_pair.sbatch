#!/bin/bash
# #108: two planner LoRA trainings in ONE job on one 2g.35gb slice (each peaks ~12.6 GB of 35 GB), so the
# team's 3-job limit runs twice as many experiments. Outputs runs/planner_<job>a and runs/planner_<job>b
# (use them as LLM_RUN for e2e_dev.sbatch with --dependency=afterok:<job>).
# Submit: SPLIT=../data/app_holdout10/split.json ARGS_A="--lr 1e-4 ..." ARGS_B="--prompt-version v3 ..." \
#         sbatch --chdir=/datastore/$USER/lifemate --export=ALL -J <user>_<issue>_pair src/hpc/planner_pair.sbatch
# The job fails if either run fails; the other run's output is kept.
# Cross-fit (#173): a later --split-file inside ARGS_A/ARGS_B overrides SPLIT for that run (argparse keeps the last).
#SBATCH --job-name=lifemate_planner_pair
#SBATCH --account=uit
#SBATCH --partition=normal
#SBATCH --qos=mig2-35
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=24:00:00
#SBATCH --gres=gpu:2g.35gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/planner_pair_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/planner_pair_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" && -n "${ARGS_A:-}" && -n "${ARGS_B:-}" && -n "${SPLIT:-}" ]] \
  || { echo 'BLOCKED: run inside Slurm with SPLIT, ARGS_A, ARGS_B' >&2; exit 2; }
source src/hpc/env.sh
python -c "import peft" 2>/dev/null || pip install --no-index --no-deps wheels/peft-0.21.2-py3-none-any.whl
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src${PYTHONPATH:+:$PYTHONPATH} PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True  # keep fla/Triton from env.sh (LIFEMATE_FLA_TRAIN)
cd src
run() {  # $1 = a|b, rest = train args
  local tag=$1; shift
  python training/train_planner.py train --data-root ../data --split-file "$SPLIT" \
    --out "$PWD/../runs/planner_${SLURM_JOB_ID}${tag}" "$@" > "../logs/planner_pair_${SLURM_JOB_ID}${tag}.log" 2>&1
}
# shellcheck disable=SC2086  # ARGS_* are word lists of flags
run a $ARGS_A & pa=$!
sleep 120  # stagger model loading so both CPU->GPU copies do not peak together
# shellcheck disable=SC2086
run b $ARGS_B & pb=$!
status=0
wait $pa || { echo "run a failed" >&2; status=1; }
wait $pb || { echo "run b failed" >&2; status=1; }
exit $status
