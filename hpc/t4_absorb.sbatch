#!/bin/bash
# T4 #249: the 27B part of absorbing the teacher, in ONE large allocation queued right behind t4_large.sbatch
# (afterany) so the slice is taken back at once. The 4B-only work (students with teacher rationales, soups, evals,
# publics) runs in parallel as normal/small jobs: hpc/t4_absorb_submit.sh submits the whole graph.
# Here: gather the verified rationales -> 27B top-k KD dumps on each student's exact chains (1545
# seeds first, then fold seeds) -> KD students (rationales + KD 0.5, adapter only) -> 2-seed soups (final v5 B recipe).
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
J=$SLURM_JOB_ID RAT=runs/rft27b_$T/rationales_kd.json
# Gather here too (same runs, same order as the small gather job -> same content; cmp afterwards): never wait on a
# small slot while holding large. Teacher episodes first, then the 4B T3 samples (T3_RUNS), first verified wins.
runs=(); for d in runs/e2e_${T}_s* ${T3_RUNS:-}; do [[ -s $d/eval.json ]] && runs+=("../$d"); done
(( ${#runs[@]} )) || { echo "no finished trace run" >&2; exit 2; }
mkdir -p "$(dirname "$RAT")"
(source src/hpc/env.sh && cd src && python training/rft_rationales.py --data-root ../data --runs "${runs[@]}"   --base ../runs/synth_7910/rationales.json --out "../$RAT")
R4=(--config configs/llm-qwen35-4b-think0.json --rationales "../$RAT" --rationale-max-step 0 --think-max-step 0
    --target-format xml --prompt-version v3 --epochs 2 --lr 2e-4 --noisy-fraction 0.7 --rename-prob 0.3 --shuffle-tools
    --drop-app-prob 0.3 --recovery-prob 0.15 --transcripts ../data/crossfit_transcripts.json ../runs/asr_dev_v2/transcripts.json)
run() { SPLIT=$1 RUN_ID=${J}_$2 bash src/hpc/planner_train.sbatch "${@:3}" "${R4[@]}" --no-merge; }
SETS=(all:../data/split_all.json fold:../data/app_holdout10/split.json)
for s in "${SETS[@]}"; do for seed in 20261027 20261028; do
  MODE=kd-dump run "${s#*:}" ${s%%:*}kd$seed --seed $seed --kd-teacher ../runs/planner_${T}_train/adapter \
    --kd-teacher-config configs/llm-qwen38-27b-think0-bf16.json
done; done
for s in "${SETS[@]}"; do
  for seed in 20261027 20261028; do
    run "${s#*:}" ${s%%:*}rftkd$seed --seed $seed --kd-logits ../runs/kd_${J}_${s%%:*}kd$seed/kd.pt --kd-weight 0.5
  done
  ADAPTERS="runs/planner_${J}_${s%%:*}rftkd20261027/adapter runs/planner_${J}_${s%%:*}rftkd20261028/adapter" ALPHA=1 \
    LLM_BASE_CONFIG=configs/llm-qwen35-4b.json RUN_ID=${J}_${s%%:*}rftkdsoup bash src/hpc/wise_ft.sbatch
done
