#!/bin/bash
# v5 T5-c (D4, #263): train transcripts read by VieNeu-TTS v3 Turbo preset voices -> runs/tts_<job>/pairs*.jsonl
# for asr_train.sbatch (TTS_PAIRS=...). SDK + transformers 4.57.6 go to their own target dir (pylib/vieneu), never
# into the shared venv; torch comes from the venv. Smoke: append --limit 16.
# Submit: sbatch --chdir=/datastore/$USER/lifemate --export=ALL -J <user>_263_tts src/hpc/tts_synth.sbatch [args]
# small: live QOS mig1-18 caps a job at 4 CPU (sacctmgr 02/11; the policy table says 12): 8 pends forever.
#SBATCH --job-name=lifemate_tts
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=03:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/tts_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/tts_%j.err
set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" ]] || { echo 'BLOCKED: run inside Slurm' >&2; exit 2; }
source src/hpc/env.sh
T=$PWD/pylib/vieneu
( flock 9
  if [[ ! -f $T/.ok ]]; then
    pip install -q --target "$T" "vieneu==3.8.3" "transformers==4.57.6" safetensors
    rm -rf "$T"/numpy "$T"/numpy-* "$T"/numpy.libs "$T"/torch "$T"/torch-*  # keep the venv's builds
    pip freeze --path "$T" > "logs/tts_${SLURM_JOB_ID}.freeze"; touch "$T/.ok"
  fi ) 9>"$PWD/pylib/.vieneu.lock"
export PYTHONPATH=$T:$PWD/src/src HF_HUB_OFFLINE=0
python -c "import torch, transformers, vieneu; print(torch.__version__, transformers.__version__, torch.cuda.is_available())"
out=$PWD/runs/tts_$SLURM_JOB_ID
cd src
python training/tts_synth.py --data-root ../data --split-file ../data/split_all.json \
  --keep-split split=../data/split.json --keep-split fold=../data/app_holdout10/split.json --out "$out" "$@"
du -sh "$out"; ls "$HF_HOME/hub" | grep -i -E "vieneu|moss" || true
