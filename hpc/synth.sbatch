#!/bin/bash
# P34/E3 (AUTHORIZATION §15b): synthetic apps + records from an open-weights teacher, for planner SFT only.
# The teacher is used during development only and never ships in the submission.
# Submit: sbatch --chdir=/datastore/$USER/lifemate -J <user>_<issue>_synth src/hpc/synth.sbatch
# Optional: COUNT (records to keep, default 3000), BATCH (default 8), ROUNDS (apps, default 2), STAGE=taxonomy (D1)
# or STAGE=verify SYNTH_DIR=runs/synth_<id> (D3), STAGE=rationales (#148), STAGE=rationales_free [SAMPLES TEMPERATURE SPLIT] (#214), STAGE=reskin SPLIT=../data/<split>.json (D2), TEACHER_REPO + TEACHER_REV (pinned HF revision).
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
repo=${TEACHER_REPO:-Qwen/Qwen3-8B} rev=${TEACHER_REV:-b968826d9c46dd6066d109eabc6255188de91218}  # default: Apache-2.0, 2025-04-27
teacher=$(python src/training/fetch_model.py "$repo" "$rev")  # checks file sizes against the Hub (#65, 7459)
export HF_HUB_OFFLINE=1
out=${SYNTH_DIR:+$PWD/$SYNTH_DIR}  # D3: an earlier synth run to verify
out=${out:-$PWD/runs/synth_$SLURM_JOB_ID}
cd src
args=(--teacher "$teacher" --data-root ../data --out "$out" --batch "${BATCH:-8}")
if [[ ${STAGE:-} == taxonomy ]]; then  # D1 (#65): only the domain taxonomy; review it, then copy to training/
  python training/generate_synth.py taxonomy "${args[@]}"
  exit 0
fi
if [[ ${STAGE:-} == verify ]]; then  # D3 (#65): teacher B (TEACHER_REPO/REV) re-solves SYNTH_DIR/records.jsonl
  python training/generate_synth.py verify "${args[@]}"
  exit 0
fi
if [[ ${STAGE:-} == rationales ]]; then  # #148: teacher explains each gold step of the real train records
  mkdir -p "$out"
  python training/generate_synth.py rationales "${args[@]}" --temperature 0.3 --max-new-tokens 256
  exit 0
fi
if [[ ${STAGE:-} == rationales_free ]]; then  # #214 L3 R1: step-0 rationales without gold, kept if they lead to gold
  mkdir -p "$out"
  python training/generate_synth.py rationales_free "${args[@]}" --temperature "${TEMPERATURE:-0.7}" --max-new-tokens 384 \
    --samples "${SAMPLES:-4}" ${SPLIT:+--split-file "$SPLIT"} ${RECORDS:+--records "$PWD/../$RECORDS"}
  exit 0
fi
if [[ ${STAGE:-} == reskin ]]; then  # D2 (#65): COUNT train records of SPLIT re-skinned
  mkdir -p "$out"
  python training/generate_synth.py reskin "${args[@]}" --split-file "${SPLIT:?SPLIT=../data/<split>.json}" --count "${COUNT:-2000}"
  exit 0
fi
python training/generate_synth.py apps "${args[@]}" --rounds "${ROUNDS:-2}"
python training/generate_synth.py records "${args[@]}" --count "${COUNT:-3000}"
