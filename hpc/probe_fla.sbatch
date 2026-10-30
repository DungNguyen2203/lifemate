#!/bin/bash
# #108: install Triton 3.7.1 (MIT) into its own target dir ($L/pylib/triton371, never the shared venv) and
# check that fla kernels give the same Qwen3.5 gradients as the torch fallback (training/probe_fla.py).
# If it passes, env.sh adds the dir for LIFEMATE_FLA=1 jobs, so Qwen3.5 training can use fla.
# Submit: sbatch --chdir=/datastore/$USER/lifemate -J <user>_<issue>_fla-probe src/hpc/probe_fla.sbatch
#SBATCH --job-name=lifemate_fla_probe
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/fla_probe_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/fla_probe_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" ]] || { echo 'BLOCKED: run inside Slurm' >&2; exit 2; }
source src/hpc/env.sh
L=/datastore/$USER/lifemate
T=$L/pylib/triton371
[[ -d $T/triton ]] || pip install -q --no-deps --target "$T" "triton==3.7.1"
export HF_HUB_OFFLINE=1
out=$L/runs/fla_probe_$SLURM_JOB_ID
mkdir -p "$out"
cd src
if [[ -n ${REUSE:-} ]]; then  # only redo the comparison of an earlier probe's saved gradients
  PYTHONPATH=$PWD/src python training/probe_fla.py compare "$L/$REUSE/fla.pt" "$L/$REUSE/fallback.pt" | tee "$out/compare.json"
  exit 0
fi
# fallback: shared venv only (Triton 3.6.0, no fla)
PYTHONPATH=$PWD/src python training/probe_fla.py run --out "$out/fallback.pt"
# fla kernels with Triton 3.7.1 (same layout env.sh uses for LIFEMATE_FLA=1)
[[ -d $L/pylib/fla/fla ]] || pip install -q --no-index --no-deps --target $L/pylib/fla $L/wheels/einops-0.8.2-py3-none-any.whl \
  $L/wheels/fla_core-0.6.0-py3-none-any.whl $L/wheels/flash_linear_attention-0.6.0-py3-none-any.whl
PYTHONPATH=$T:$L/pylib/fla:$PWD/src python training/probe_fla.py run --out "$out/fla.pt"
PYTHONPATH=$PWD/src python training/probe_fla.py compare "$out/fla.pt" "$out/fallback.pt" | tee "$out/compare.json"
