#!/bin/bash
# v2.1 #1 (#173): DPO pairs from cross-fit planners. For each half (a, b): decode EVERY step of the half the
# adapter did not train on (teacher-forced, gold history; no ToolEnv), then make_pairs.py adds code-made
# hard negatives and prints the smoke gate (on-policy errors per 100 steps).
# Inputs: PAIR=<planner_pair job id> (runs/planner_<PAIR>a trained on half_a's train side, ...b on half_b's),
# HALVES=data/app_holdout10_train (prefix of the dev_split --halves --side train outputs).
# Submit: PAIR=7960 HALVES=data/app_holdout10_train LIFEMATE_FLA=1 \
#         sbatch --chdir=/datastore/$USER/lifemate165 --export=ALL -J <user>_<issue>_dpo-pairs src/hpc/dpo_pairs.sbatch
# Decoding uses clean transcripts (no ASR) because make_pairs.py rebuilds the same clean prompts.
# Outputs: runs/pairs_<PAIR><half>/{per_example.jsonl,pairs.jsonl,counts.json}
#SBATCH --job-name=lifemate_dpo_pairs
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=06:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/dpo_pairs_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/dpo_pairs_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" && -n "${PAIR:-}" && -n "${HALVES:-}" ]] \
  || { echo 'BLOCKED: run inside Slurm with PAIR, HALVES' >&2; exit 2; }
source src/hpc/env.sh
python -c "import peft" 2>/dev/null || pip install --no-index --no-deps wheels/peft-0.21.2-py3-none-any.whl
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src${PYTHONPATH:+:$PYTHONPATH}  # keep fla from env.sh
root=$PWD
cd src
for half in a b; do
  split=$root/${HALVES}_half_$half/split.json
  adapter=$root/runs/planner_${PAIR}${half}/adapter
  out=$root/runs/pairs_${PAIR}${half}
  [[ -f $split && -d $adapter ]] || { echo "BLOCKED: missing $split or $adapter" >&2; exit 2; }
  python training/train_planner.py eval --data-root ../data --split-file "$split" --adapter "$adapter" \
    --config "${CONFIG:-configs/llm-qwen35-4b.json}" --prompt-version "${PROMPT:-v3}" --target-format xml \
    --all --skip-base --out "$out/decode"
  python training/make_pairs.py --data-root ../data --split-file "$split" --per-example "$out/decode/per_example.jsonl" \
    --prompt-version "${PROMPT:-v3}" --target-format xml --out "$out/pairs.jsonl" | tee "$out/counts.json"
done
