#!/bin/bash
# P4 (2910 §8.5): one combined final model. Submits (login node: sbatch only, no compute):
#   1. planner_train.sbatch on ALL 1545 train records (data/split_all.json) with the winning RECIPE flags;
#   2. public_run.sbatch with ASR (default runs/asr_ft_7244) + that planner, afterok.
# Usage (from /datastore/$USER/lifemate):
#   ISSUE=126 RECIPE="--epochs 2 --lr 1e-4 ... --prompt-version v4" PROMPT=v4 \
#   [BASE=src/configs/llm-qwen35-4b.json XML=1] [ASR_RUN=runs/asr_ft_7244] bash src/hpc/submit_final.sh
set -euo pipefail
[[ -n "${RECIPE:-}" && -n "${ISSUE:-}" ]] || { echo 'need ISSUE and RECIPE' >&2; exit 2; }
asr=${ASR_RUN:-runs/asr_ft_7244}
[[ -f $asr/asr-config.json && -f data/split_all.json ]] || { echo "missing $asr or data/split_all.json" >&2; exit 2; }
trained=$(grep -oP -- '--prompt-version \K\S+' <<< "$RECIPE" || echo v1)
[[ $trained == "${PROMPT:-v1}" ]] || { echo "PROMPT=${PROMPT:-v1} but RECIPE trains $trained" >&2; exit 2; }
extra=()
[[ -n ${BASE:-} ]] && extra+=(--config "${BASE#src/}")
[[ ${XML:-0} == 1 ]] && extra+=(--target-format xml)
# shellcheck disable=SC2086  # RECIPE is a flag list
T=$(env ${BASE:+LIFEMATE_FLA=1 LIFEMATE_FLA_TRAIN=1} SPLIT=../data/split_all.json sbatch --parsable --chdir="$PWD" --export=ALL -J "DungNguyen2203_${ISSUE}_final-train" \
  -p normal --qos=mig2-35 --gres=gpu:2g.35gb:1 --cpus-per-task=8 --mem=64G --time=24:00:00 \
  src/hpc/planner_train.sbatch $RECIPE "${extra[@]}")
envs=(PROMPT="${PROMPT:-v1}" ASR_RUN="$asr" LLM_RUN="runs/planner_$T")
[[ -n ${BASE:-} ]] && envs+=(LLM_BASE_CONFIG="$BASE" LIFEMATE_FLA=1)  # expanded words are not assignments: use env
P=$(env "${envs[@]}" sbatch --parsable --chdir="$PWD" --export=ALL -J "DungNguyen2203_${ISSUE}_final-public" --dependency=afterok:"$T" \
  src/hpc/public_run.sbatch)
echo "final train=$T public=$P (file: runs/public_$P/submission.jsonl)"
