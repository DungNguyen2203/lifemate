#!/bin/bash
# #249 OPD round 3 teacher (user 04/11: "the student must absorb all of the teacher"): the Qwen3.8-27B teacher
# re-trained on ALL 1545 train records (8656's recipe: 5.8h for 801 records on large bf16), adapter only with
# adapter_epoch1 as a timeout hedge, then near-greedy episodes on the 100 nf4check ids (all trained on now) for a gate.
# Twins (user 04/11 22:10: heavy jobs go to both partitions, NF4 on normal, full model on large): CFG picks bf16 (large)
# or NF4 (normal, chains capped at 8192: 8529 OOM at 9,589); both write runs/planner_${TAG}_train. TWIN_START_CANCEL
# names the job to cancel when this one starts (large -> its normal twin), TWIN_DONE_CANCEL the one to cancel if still
# pending when this one is done (normal -> its large twin).
# Submit: TAG=x CFG=configs/llm-qwen38-27b-think0-bf16.json sbatch --chdir=<tree> -p large --qos=mig3-71 \
#   --gres=gpu:3g.71gb:1 --cpus-per-task=16 --mem=112G --time=24:00:00 src/hpc/teacher_all.sbatch
#SBATCH --job-name=lifemate_teacher_all
#SBATCH --account=uit
#SBATCH --ntasks=1
#SBATCH --output=/datastore/%u/lifemate/logs/planner_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/planner_%j.err
set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" ]] || { echo 'BLOCKED: run inside Slurm' >&2; exit 2; }
[[ -z ${TWIN_START_CANCEL:-} ]] || scancel -u "$USER" -n "$TWIN_START_CANCEL" || true
TAG=${TAG:-$SLURM_JOB_ID} CFG=${CFG:-configs/llm-qwen38-27b-think0-bf16.json}
R=(--rationales ../runs/synth_7910/rationales.json --rationale-max-step 0 --think-max-step 0 --target-format xml
   --prompt-version v3 --epochs 2 --lr 2e-4 --noisy-fraction 0.7 --rename-prob 0.3 --shuffle-tools --drop-app-prob 0.3
   --recovery-prob 0.15 --transcripts ../data/crossfit_transcripts.json ../runs/asr_dev_v2/transcripts.json)
train() { SPLIT=../data/split_all.json RUN_ID=${TAG}_$1 bash src/hpc/planner_train.sbatch --config $CFG "${@:2}" "${R[@]}"; }
CAP=()  # as t4_large.sbatch: OOM on the longest chains -> drop chains > 8192 tokens (always for NF4 on normal)
[[ $CFG == *bf16* ]] || CAP=(--max-chain-tokens 8192)
train probe1 ${CAP[@]+"${CAP[@]}"} --probe 4 || { CAP=(--max-chain-tokens 8192); train probe2 "${CAP[@]}" --probe 4; }
echo "teacher_all $TAG: $CFG ${CAP[*]:-no cap}"
train train ${CAP[@]+"${CAP[@]}"} --no-merge --save-every-epoch
echo "$CFG" > runs/planner_${TAG}_train/teacher_config.txt
env LIFEMATE_FLA=1 PROMPT=v3 ASR_RUN=runs/asr_ft_6462 LLM_BASE_CONFIG=src/$CFG BUDGET=300 LLM_RUN=runs/planner_${TAG}_train \
  RUN_ID=${TAG}_check TRACES=1 ORACLE=1 TRANSCRIPTS=../data/crossfit_transcripts.json SAMPLE_SEED=1 SAMPLE_TEMP=0.1 \
  IDS=runs/nf4check_ids.json bash src/hpc/e2e_dev.sbatch
[[ -z ${TWIN_DONE_CANCEL:-} ]] || scancel -u "$USER" -t PENDING -n "$TWIN_DONE_CANCEL" || true
