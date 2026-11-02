#!/bin/bash
# DPO pairs from cross-fit planners (#173; #239 think0). Each set NAME=RUN:SPLIT decodes EVERY dev step of SPLIT
# with RUN's adapter (teacher-forced: gold history and gold tool results, no ToolEnv; RUN must not have trained
# on SPLIT's dev side), then make_pairs.py rebuilds the same prompts, keeps the steps the proxy scorer calls wrong
# (order-free, fuzzy args by token-F1) as on-policy pairs and adds code-made negatives.
# Decode flags follow the SFT recipe: CONFIG, PROMPT, TRANSCRIPTS (ASR text for every dev clip, like inference)
# and THINK=1 (think0: --rationales $RATIONALES --rationale-max-step 0 --think-max-step 0).
# Submit (#239, small 1g.18gb, ~3h per 800 records):
#   SETS="ha=runs/planner_8506:data/app_holdout10_train_half_a/split.json hb=runs/planner_8512:data/app_holdout10_train_half_b/split.json" \
#   CONFIG=configs/llm-qwen35-4b-think0.json THINK=1 TRANSCRIPTS="../data/crossfit_transcripts.json ../runs/asr_dev_v2/transcripts.json" \
#   LIFEMATE_FLA=1 sbatch --chdir=/datastore/$USER/lifemateNNN --export=ALL -J <user>_<issue>_dpo-pairs src/hpc/dpo_pairs.sbatch
# Outputs: runs/pairs_<job>_<NAME>/{decode/per_example.jsonl,pairs.jsonl,counts.json}
#SBATCH --job-name=lifemate_dpo_pairs
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=04:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/dpo_pairs_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/dpo_pairs_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" && -n "${SETS:-}" ]] || { echo 'BLOCKED: run inside Slurm with SETS' >&2; exit 2; }
source src/hpc/env.sh
python -c "import peft" 2>/dev/null || pip install --no-index --no-deps wheels/peft-0.21.2-py3-none-any.whl
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src${PYTHONPATH:+:$PYTHONPATH}  # keep fla from env.sh
root=$PWD
flags=(--config "${CONFIG:-configs/llm-qwen35-4b.json}" --prompt-version "${PROMPT:-v3}" --target-format xml)
[[ -n "${TRANSCRIPTS:-}" ]] && flags+=(--transcripts $TRANSCRIPTS)
[[ "${THINK:-0}" == 1 ]] && flags+=(--rationales "${RATIONALES:-../runs/synth_7910/rationales.json}" \
  --rationale-max-step 0 --think-max-step 0)
cd src
for set in $SETS; do
  name=${set%%=*} run=${set#*=}; split=$root/${run#*:} adapter=$root/${run%%:*}/adapter
  out=$root/runs/pairs_${SLURM_JOB_ID}_$name
  [[ -f $split && -d $adapter ]] || { echo "BLOCKED: missing $split or $adapter" >&2; exit 2; }
  python training/train_planner.py eval --data-root ../data --split-file "$split" --adapter "$adapter" \
    "${flags[@]}" --all --skip-base --out "$out/decode"
  python training/make_pairs.py --data-root ../data --split-file "$split" --per-example "$out/decode/per_example.jsonl" \
    "${flags[@]}" --max-negatives 1 --out "$out/pairs.jsonl" | tee "$out/counts.json"
done
