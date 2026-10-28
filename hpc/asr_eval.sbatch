#!/bin/bash
# Dev WER of an ASR run with decoding overrides (e.g. beam search). Final-turn clips of P02 dev only.
# Submit: RUN=runs/asr_ft_6462 BEAMS=5 sbatch --chdir=/datastore/$USER/lifemate --export=ALL src/hpc/asr_eval.sbatch
#SBATCH --job-name=lifemate_asr_eval
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=02:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/asr_eval_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/asr_eval_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" && -f "${RUN:-}/asr-config.json" ]] || { echo 'BLOCKED: run inside Slurm with RUN=<asr run dir>' >&2; exit 2; }
source src/hpc/env.sh
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src
run=$(realpath "$RUN"); out=$run/dev_eval_beam${BEAMS:-1}_$SLURM_JOB_ID
mkdir -p "$out"
python - "$run/asr-config.json" "$out/asr-config.json" "${BEAMS:-1}" <<'PY'
import json, sys
c = json.load(open(sys.argv[1])); c["num_beams"] = int(sys.argv[3])
json.dump(c, open(sys.argv[2], "w"), indent=1)
PY
cd src
python -m lifemate.evaluate_asr --data-root ../data --split-file ../data/split.json --config "$out/asr-config.json" --out "$out/eval"
