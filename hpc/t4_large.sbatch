#!/bin/bash
# T4 #249 (operator 02/11): the whole Qwen3.8-27B teacher pipeline in ONE large 3g.71gb allocation (up to 72h),
# so the slice stays ours between steps: probe -> LoRA train (adapter only) -> e2e 453 gate -> sampled traces on
# the 1545 train records (seed 1 both halves first, then seed 2). bf16 first; if the probe OOMs, bf16 without
# chains > 8192 tokens, then NF4. Runs land in runs/{planner,e2e}_<job>_<step>; gather with rft_rationales.py.
# Submit: sbatch --chdir=<tree> -p large --qos=mig3-71 --gres=gpu:3g.71gb:1 --cpus-per-task=16 --mem=112G --time=72:00:00 src/hpc/t4_large.sbatch
#SBATCH --job-name=lifemate_t4_large
#SBATCH --account=uit
#SBATCH --ntasks=1
#SBATCH --output=/datastore/%u/lifemate/logs/t4_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/t4_%j.err
set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" ]] || { echo 'BLOCKED: run inside Slurm' >&2; exit 2; }
J=$SLURM_JOB_ID
R=(--rationales ../runs/synth_7910/rationales.json --rationale-max-step 0 --think-max-step 0 --target-format xml
   --prompt-version v3 --epochs 2 --lr 2e-4 --noisy-fraction 0.7 --rename-prob 0.3 --shuffle-tools --drop-app-prob 0.3
   --recovery-prob 0.15 --transcripts ../data/crossfit_transcripts.json ../runs/asr_dev_v2/transcripts.json)
train() { SPLIT=../data/app_holdout10/split.json RUN_ID=${J}_$1 bash src/hpc/planner_train.sbatch "${@:2}" "${R[@]}"; }
CFG=configs/llm-qwen38-27b-think0-bf16.json CAP=()
if train probe1 --config $CFG --probe 4; then :
elif CAP=(--max-chain-tokens 8192) && train probe2 --config $CFG "${CAP[@]}" --probe 4; then :
else CFG=configs/llm-qwen38-27b-think0.json CAP=(); train probe3 --config $CFG --probe 4; fi
echo "t4: using $CFG ${CAP[*]}"
train train --config $CFG "${CAP[@]}" --no-merge
E=(LIFEMATE_FLA=1 PROMPT=v3 ASR_RUN=runs/asr_ft_6462 LLM_BASE_CONFIG=src/$CFG BUDGET=120 LLM_RUN=runs/planner_${J}_train)
env "${E[@]}" RUN_ID=${J}_gate IDS=data/app_holdout10_rest453/split.json bash src/hpc/e2e_dev.sbatch
for seed in 1 2; do for part in 1 2; do
  env "${E[@]}" RUN_ID=${J}_s${seed}p$part TRACES=1 ORACLE=1 TRANSCRIPTS=../data/crossfit_transcripts.json \
    SAMPLE_SEED=$seed SAMPLE_TEMP=0.8 IDS=runs/t4_ids_$part.json bash src/hpc/e2e_dev.sbatch
done; done
