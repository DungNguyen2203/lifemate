#!/bin/bash
# T4 #249 (operator 02/11): absorb the 27B teacher into the 4B student in ONE large allocation that queues right
# behind t4_large.sbatch (afterany), so the slice is taken back at once. Steps: gather the verified teacher
# step-0 rationales of every finished trace run -> per student seed: 27B top-k KD dump on that student's exact
# chains -> students with teacher rationales, and with rationales + KD 0.5 -> e2e 453 (ASR 6462, as the old gates)
# and fold 291 with ASR 7244 (its 66 clips the ASR never heard ~ public), plus the 7972 baseline on the same.
# Submit: T=<t4_large job> sbatch -d afterany:$T --chdir=<tree> -p large --qos=mig3-71 --gres=gpu:3g.71gb:1 \
#         --cpus-per-task=16 --mem=112G --time=72:00:00 src/hpc/t4_absorb.sbatch
#SBATCH --job-name=lifemate_t4_absorb
#SBATCH --account=uit
#SBATCH --ntasks=1
#SBATCH --output=/datastore/%u/lifemate/logs/t4_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/t4_%j.err
set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" && -d runs/planner_${T:-}_train/adapter ]] \
  || { echo 'BLOCKED: run inside Slurm with T=<t4_large job> (needs runs/planner_<T>_train/adapter)' >&2; exit 2; }
J=$SLURM_JOB_ID RAT=runs/rft27b_$T/rationales.json
runs=(); for d in runs/e2e_${T}_s*; do [[ -s $d/eval.json ]] && runs+=("../$d"); done
(( ${#runs[@]} )) || { echo "no finished teacher trace run in runs/e2e_${T}_s*" >&2; exit 2; }
mkdir -p "$(dirname "$RAT")"
(source src/hpc/env.sh && cd src && python training/rft_rationales.py --data-root ../data --runs "${runs[@]}" \
  --base ../runs/synth_7910/rationales.json --out "../$RAT")
R4=(--config configs/llm-qwen35-4b-think0.json --rationales "../$RAT" --rationale-max-step 0 --think-max-step 0
    --target-format xml --prompt-version v3 --epochs 2 --lr 2e-4 --noisy-fraction 0.7 --rename-prob 0.3 --shuffle-tools
    --drop-app-prob 0.3 --recovery-prob 0.15 --transcripts ../data/crossfit_transcripts.json ../runs/asr_dev_v2/transcripts.json)
tr() { SPLIT=../data/app_holdout10/split.json RUN_ID=${J}_$1 bash src/hpc/planner_train.sbatch "${@:2}" "${R4[@]}"; }
ev() { env LIFEMATE_FLA=1 PROMPT=v3 LLM_BASE_CONFIG=runs/e2e_8264/llm.json RUN_ID=${J}_$1 LLM_RUN=$2 ASR_RUN=runs/asr_ft_$3 IDS=$4 \
  bash src/hpc/e2e_dev.sbatch; }
for seed in 20261027 20261028; do
  MODE=kd-dump tr kd$seed --seed $seed --kd-teacher ../runs/planner_${T}_train/adapter \
    --kd-teacher-config configs/llm-qwen38-27b-think0-bf16.json
  tr rft$seed --seed $seed
  tr rftkd$seed --seed $seed --kd-logits ../runs/kd_${J}_kd$seed/kd.pt --kd-weight 0.5
done
for s in rft20261027 rftkd20261027 rft20261028 rftkd20261028; do
  ev ${s}_453 runs/planner_${J}_$s 6462 data/app_holdout10_rest453/split.json
  ev ${s}_f291 runs/planner_${J}_$s 7244 data/app_holdout10/split.json
  rm -rf runs/planner_${J}_$s/merged  # Datastore (~300GB): adapter/ stays, re-merge the winner
done
ev 7972_f291 runs/planner_7972 7244 data/app_holdout10/split.json
