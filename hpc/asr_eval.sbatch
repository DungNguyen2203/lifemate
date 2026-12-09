#!/bin/bash
# Dev WER of an ASR run with decoding overrides (e.g. beam search). Final-turn clips of P02 dev only.
# Base model instead of a run: CONFIG=configs/asr-qwen3-0.6b.json (pinned repo is downloaded first).
# NBEST=3: hypotheses carry the beam alternatives (decision #24 format) for an oracle check (#263).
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
[[ -n "${SLURM_JOB_ID:-}" && ( -f "${RUN:-}/asr-config.json" || -f "src/${CONFIG:-}" ) ]] \
  || { echo 'BLOCKED: run inside Slurm with RUN=<asr run dir> or CONFIG=<repo config path>' >&2; exit 2; }
source src/hpc/env.sh
export PYTHONPATH=$PWD/src/src
if [[ -n ${CONFIG:-} ]]; then
  src_cfg=$PWD/src/$CONFIG; out=$PWD/runs/asr_eval_${SLURM_JOB_ID}
  python -c "import json,sys; from huggingface_hub import snapshot_download as d; c=json.load(open(sys.argv[1])); print(d(c['repo'], revision=c['revision']))" "$src_cfg"
else
  src_cfg=$(realpath "$RUN")/asr-config.json; out=$(realpath "$RUN")/dev_eval_beam${BEAMS:-1}_$SLURM_JOB_ID
fi
export HF_HUB_OFFLINE=1
mkdir -p "$out"
python - "$src_cfg" "$out/asr-config.json" "${BEAMS:-1}" "${NBEST:-1}" <<'PY'
import json, sys
c = json.load(open(sys.argv[1])); c["num_beams"] = int(sys.argv[3]); c["nbest"] = int(sys.argv[4])  # NBEST: oracle headroom (#263)
json.dump(c, open(sys.argv[2], "w"), indent=1)
PY
cd src
python -m lifemate.evaluate_asr --data-root ../data --split-file ../data/split.json --config "$out/asr-config.json" --out "$out/eval"
