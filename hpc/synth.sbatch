#!/bin/bash
# P34/E3 (AUTHORIZATION §15b): synthetic apps + records from an open-weights teacher, for planner SFT only.
# The teacher is used during development only and never ships in the submission.
# Submit: sbatch --chdir=/datastore/$USER/lifemate -J <user>_<issue>_synth src/hpc/synth.sbatch
# Optional: COUNT (records to keep, default 3000), BATCH (default 8), STAGE=taxonomy (D1 only).
#SBATCH --job-name=lifemate_synth
#SBATCH --account=uit
#SBATCH --partition=normal
#SBATCH --qos=mig2-35
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=36:00:00
#SBATCH --gres=gpu:2g.35gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/synth_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/synth_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" ]] || { echo 'BLOCKED: run inside Slurm' >&2; exit 2; }
source src/hpc/env.sh
export PYTHONPATH=$PWD/src/src
repo=Qwen/Qwen3-8B rev=b968826d9c46dd6066d109eabc6255188de91218  # Apache-2.0, 2025-04-27
teacher=$(python -c "from huggingface_hub import snapshot_download as d; print(d('$repo', revision='$rev'))")
export HF_HUB_OFFLINE=1
out=$PWD/runs/synth_$SLURM_JOB_ID
cd src
args=(--teacher "$teacher" --data-root ../data --out "$out" --batch "${BATCH:-8}")
if [[ ${STAGE:-} == taxonomy ]]; then  # D1 (#65): only the domain taxonomy; review it, then copy to training/
  python training/generate_synth.py taxonomy "${args[@]}"
  exit 0
fi
python training/generate_synth.py apps "${args[@]}" --rounds 2
python training/generate_synth.py records "${args[@]}" --count "${COUNT:-3000}"
