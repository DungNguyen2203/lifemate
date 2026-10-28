#!/bin/bash
# P21: fine-tune PhoWhisper-medium on train-side clips, then dev WER with the P07 evaluator.
# Submit: sbatch --chdir=/datastore/$USER/lifemate src/hpc/asr_train.sbatch [extra train_asr.py args]
# Final model: SPLIT=../data/split_all.json (dev empty) trains on all clips and skips the dev eval.
#SBATCH --job-name=lifemate_asr_ft
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=12:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/asr_ft_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/asr_ft_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" ]] || { echo 'BLOCKED: run inside Slurm' >&2; exit 2; }
source src/hpc/env.sh
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src
out=$PWD/runs/asr_ft_$SLURM_JOB_ID
cfg=${ASR_CONFIG:-configs/asr-model.example.json}
cd src
HF_HUB_OFFLINE=0 python - "$cfg" <<'PY'
import json, sys
from huggingface_hub import snapshot_download
c = json.load(open(sys.argv[1])); print(snapshot_download(c["repo"], revision=c["revision"]))
PY
python training/train_asr.py --data-root ../data --split-file "${SPLIT:-../data/split.json}" --config "$cfg" --out "$out" "$@"
python - "$out" "$cfg" <<'EOF'
import json, sys
base = json.load(open(sys.argv[2]))
base.update(repo=sys.argv[1] + "/checkpoint", note="fine-tuned from base revision; local dir")
json.dump(base, open(sys.argv[1] + "/asr-config.json", "w"), indent=1)
EOF
[[ -z ${SPLIT:-} ]] || exit 0
python -m lifemate.evaluate_asr --data-root ../data --split-file ../data/split.json \
  --config "$out/asr-config.json" --out "$out/dev_eval"
