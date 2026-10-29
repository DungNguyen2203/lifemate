#!/bin/bash
# #120: WER of several ASR runs on FLEURS vi test (out of distribution; none of RUNS may train on FLEURS).
# Submit: RUNS="runs/asr_ft_6462 runs/asr_ft_7121 runs/asr_ft_7244" \
#         sbatch --chdir=/datastore/$USER/lifemate --export=ALL -J <user>_<issue>_ood-wer src/hpc/ood_wer.sbatch
#SBATCH --job-name=lifemate_ood_wer
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/ood_wer_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/ood_wer_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" && -n "${RUNS:-}" ]] || { echo 'BLOCKED: run inside Slurm with RUNS' >&2; exit 2; }
source src/hpc/env.sh
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src
out=$PWD/runs/ood_wer_$SLURM_JOB_ID
mkdir -p "$out"
pairs=$PWD/data/external/fleurs_vi/pairs.jsonl
for run in $RUNS; do
  name=$(basename "$run")
  python - "$PWD/$run/asr-config.json" "$out/$name.json" "${BEAMS:-5}" <<'PY'
import json, sys
c = json.load(open(sys.argv[1])); c["num_beams"] = int(sys.argv[3]); json.dump(c, open(sys.argv[2], "w"), indent=1)
PY
  (cd src && python training/ood_wer.py --config "$out/$name.json" --pairs "$pairs" --limit "${LIMIT:-400}" --out "$out/$name")
done
