#!/bin/bash
# Cross-fitted ASR transcripts for planner SFT: train ASR (v2 recipe) on half $HALF, transcribe the other half.
# Optional NBEST (default 3): final-clip N-best as in decision #24.
# Submit: HALF=a sbatch --chdir=/datastore/$USER/lifemate --export=ALL src/hpc/asr_crossfit.sbatch
#SBATCH --job-name=lifemate_asr_cf
#SBATCH --account=uit
#SBATCH --partition=normal
#SBATCH --qos=mig2-35
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=06:00:00
#SBATCH --gres=gpu:2g.35gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/asr_cf_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/asr_cf_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" && "${HALF:-}" =~ ^[ab]$ ]] || { echo 'BLOCKED: run inside Slurm with HALF=a|b' >&2; exit 2; }
source src/hpc/env.sh
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src
out=$PWD/runs/asr_cf_${HALF}_$SLURM_JOB_ID
mkdir -p "$out"
cd src
python training/transcribe_clips.py split --data-root ../data --split-file ../data/split.json --keep "$HALF" --out "$out/split.json"
python training/train_asr.py --data-root ../data --split-file "$out/split.json" --out "$out/asr" --train-encoder
python - "$out" "${NBEST:-3}" <<'PY'
import json, sys
o = sys.argv[1]
c = json.load(open("configs/asr-model.example.json"))
c.update(repo=o + "/asr/checkpoint", num_beams=5, history_num_beams=1, nbest=int(sys.argv[2]))  # as the container (#24)
json.dump(c, open(o + "/asr-config.json", "w"), indent=1)
json.dump(json.load(open(o + "/split.json"))["held_out"], open(o + "/held_out.json", "w"))
PY
python training/transcribe_clips.py transcribe --data-root ../data --ids "$out/held_out.json" --asr-config "$out/asr-config.json" --out "$out/transcripts.json"
rm -rf "$out/asr/checkpoint"  # only the transcripts are needed; keep Datastore small
