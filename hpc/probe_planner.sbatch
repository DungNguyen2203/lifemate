#!/bin/bash
# #104: raw planner output on N samples (training/probe_planner.py), with and without fla kernels.
# Submit: LLM_JSON=runs/e2e_7275/llm.json sbatch --chdir=/datastore/$USER/lifemate -J <user>_<issue>_probe src/hpc/probe_planner.sbatch
#SBATCH --job-name=lifemate_probe_planner
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=00:45:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/probe_planner_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/probe_planner_%j.err
set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" && -f "${LLM_JSON:-}" ]] || { echo 'BLOCKED: run inside Slurm with LLM_JSON' >&2; exit 2; }
cfg=$(realpath "$LLM_JSON")
for fla in 0 1; do
  echo "=== LIFEMATE_FLA=$fla"
  ( LIFEMATE_FLA=$fla; export LIFEMATE_FLA; source src/hpc/env.sh; export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src${PYTHONPATH:+:$PYTHONPATH}
    cd src && python training/probe_planner.py --data-root ../data --llm-config "$cfg" \
      --ids-file ../data/app_holdout10/split.json --n "${N:-4}" )
done
