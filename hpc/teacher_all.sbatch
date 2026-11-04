#!/bin/bash
# #249 OPD round 2 (user 04/11: "the student must absorb all of the teacher"): the Qwen3.8-27B teacher re-trained on
# ALL 1545 train records in bf16 on a large 3g.71gb slice (8656's recipe: 5.8h for 801 records), adapter only with
# adapter_epoch1 as a timeout hedge, then near-greedy episodes on the 100 nf4check ids (all trained on now) for the
# gate against the fold teacher there (runs/e2e_9318); the OPD dump falls back to 8656 when it fails. One allocation.
# Submit: sbatch --chdir=<tree> -p large --qos=mig3-71 --gres=gpu:3g.71gb:1 --cpus-per-task=16 --mem=112G \
#   --time=24:00:00 src/hpc/teacher_all.sbatch
#SBATCH --job-name=lifemate_teacher_all
#SBATCH --account=uit
#SBATCH --ntasks=1
#SBATCH --output=/datastore/%u/lifemate/logs/planner_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/planner_%j.err
set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" ]] || { echo 'BLOCKED: run inside Slurm' >&2; exit 2; }
J=$SLURM_JOB_ID CFG=configs/llm-qwen38-27b-think0-bf16.json
R=(--rationales ../runs/synth_7910/rationales.json --rationale-max-step 0 --think-max-step 0 --target-format xml
   --prompt-version v3 --epochs 2 --lr 2e-4 --noisy-fraction 0.7 --rename-prob 0.3 --shuffle-tools --drop-app-prob 0.3
   --recovery-prob 0.15 --transcripts ../data/crossfit_transcripts.json ../runs/asr_dev_v2/transcripts.json)
train() { SPLIT=../data/split_all.json RUN_ID=${J}_$1 bash src/hpc/planner_train.sbatch --config $CFG "${@:2}" "${R[@]}"; }
CAP=()  # as t4_large.sbatch: bf16 OOM on the longest chains -> drop chains > 8192 tokens
train probe1 --probe 4 || { CAP=(--max-chain-tokens 8192); train probe2 "${CAP[@]}" --probe 4; }
echo "teacher_all: ${CAP[*]:-no cap}"
train train ${CAP[@]+"${CAP[@]}"} --no-merge --save-every-epoch
env LIFEMATE_FLA=1 PROMPT=v3 ASR_RUN=runs/asr_ft_6462 LLM_BASE_CONFIG=src/$CFG BUDGET=300 LLM_RUN=runs/planner_${J}_train \
  RUN_ID=${J}_check TRACES=1 ORACLE=1 TRANSCRIPTS=../data/crossfit_transcripts.json SAMPLE_SEED=1 SAMPLE_TEMP=0.1 \
  IDS=runs/nf4check_ids.json bash src/hpc/e2e_dev.sbatch
