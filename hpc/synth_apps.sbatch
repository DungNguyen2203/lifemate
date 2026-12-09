#!/bin/bash
# #325 (việc 4): train records on app variants, labels checked by the official train SDK, in ONE normal slot.
# Writer Qwen3.8-27B base (NF4) renames apps + rewrites descriptions/utterances (training/synth_apps.py) ->
# teacher 27B (LoRA 8656, NF4, think0) solves each record on its original SDK session through SynthEnv ->
# solved records (kept.jsonl) + step-0 rationales. Training data only; never a score or a submission.
# Submit: sbatch --chdir=<tree> -J <user>_325_synthapps src/hpc/synth_apps.sbatch
# Optional: COUNT (default 200), VARIANTS (default 2), PILOT=0 (all records; default 1 = records outside
# fold train that 8656 solved on the original, so a failure points at the variant, not the teacher).
# PILOT=0 solves with TRACES=1 SAMPLE_SEED (8656 trained on fold train; data, not a score) and needs
# --time ~14h for 1545 records. KEEP_WORDS=1 keeps the original utterances (9566: rewrites drifted).
#SBATCH --job-name=lifemate_synthapps
#SBATCH --account=uit
#SBATCH --partition=normal
#SBATCH --qos=mig2-35
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=10:00:00
#SBATCH --gres=gpu:2g.35gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/synthapps_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/synthapps_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" ]] || { echo 'BLOCKED: run inside Slurm' >&2; exit 2; }
export LIFEMATE_FLA=1  # before env.sh: it adds the fla kernels only when this is set
source src/hpc/env.sh
python -c "import bitsandbytes" 2>/dev/null || pip install -q --no-index --no-deps wheels/bitsandbytes-0.50.2-py3-none-manylinux_2_24_x86_64.whl
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src${PYTHONPATH:+:$PYTHONPATH}  # keep fla from env.sh
J=$SLURM_JOB_ID out=runs/synthapps_$SLURM_JOB_ID
writer=$HF_HOME/hub/models--Qwen--Qwen3.8-27B/snapshots/1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0
pilot=()
[[ ${PILOT:-1} == 1 ]] && pilot=(--split-file ../data/app_holdout10/split.json
  --runs ../runs/e2e_8656_s1p1 ../runs/e2e_8656_s1p2 ../runs/e2e_8656_s2p1 ../runs/e2e_8656_s2p2)
(cd src && python training/synth_apps.py --data-root ../data --teacher "$writer" --load-4bit --out "../$out" \
  --count "${COUNT:-200}" --variants "${VARIANTS:-2}" ${KEEP_WORDS:+--no-rewrite-utterances} "${pilot[@]}")
[[ ${PILOT:-1} == 1 ]] || export TRACES=1 SAMPLE_SEED=${SAMPLE_SEED:-20261104}
ORACLE=1 SYNTH=$out PROMPT=v3 ASR_RUN=runs/asr_ft_6462 LLM_BASE_CONFIG=src/configs/llm-qwen38-27b-think0.json \
  BUDGET=120 LLM_RUN=runs/planner_8656_train RUN_ID=${J}_solve IDS=$out/ids.json bash src/hpc/e2e_dev.sbatch
(cd src && python training/rft_rationales.py --data-root ../data --runs "../runs/e2e_${J}_solve" \
  --synthetic "../$out" --out "../$out/rationales.json")
