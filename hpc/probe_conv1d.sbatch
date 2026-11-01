#!/bin/bash
# #190: build causal-conv1d (Dao-AILab, BSD-3, PyPI) into its own target dir ($L/pylib/causal_conv1d, never the
# shared venv) and check with training/probe_fla.py that Qwen3.5 gradients match the torch conv fallback and
# how much faster a step is. Both runs use fla + Triton 3.7.1 as Qwen3.5 training does (LIFEMATE_FLA_TRAIN=1).
# Submit: sbatch --chdir=/datastore/$USER/<tree> -J <user>_190_conv1d-probe src/hpc/probe_conv1d.sbatch
#SBATCH --job-name=lifemate_conv1d_probe
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=01:30:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/conv1d_probe_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/conv1d_probe_%j.err

set -eo pipefail
[[ -n "${SLURM_JOB_ID:-}" ]] || { echo 'BLOCKED: run inside Slurm' >&2; exit 2; }
source src/hpc/env.sh
L=/datastore/$USER/lifemate
T=$L/pylib/triton371 F=$L/pylib/fla C=$L/pylib/causal_conv1d B=$L/pylib/buildtools
out=$L/runs/conv1d_probe_$SLURM_JOB_ID
mkdir -p "$out"
if [[ ! -d $C/causal_conv1d ]]; then
  export CUDA_HOME=/cm/shared/apps/cuda12.9/toolkit/12.9.1  # nvcc for the source build (torch is cu128: same major)
  [[ -x $B/bin/ninja ]] || pip install -q --target "$B" ninja
  # A30 (sm_80) for the container, H200 (sm_90) here; uses the prebuilt wheel when one matches torch.
  PATH=$B/bin:$CUDA_HOME/bin:$PATH PYTHONPATH=$B TORCH_CUDA_ARCH_LIST="8.0;9.0" MAX_JOBS=4 \
    pip install -v --no-build-isolation --no-deps --target "$C" causal-conv1d 2>&1 | grep -iE "error|nvcc fatal|quota|warning: .*arch" | head -60
fi
PYTHONPATH=$C python -c "import causal_conv1d, causal_conv1d_cuda; print(causal_conv1d.__version__)" | tee "$out/version.txt"
pip download -q --no-deps --no-binary :all: -d "$out" causal-conv1d==$(cat "$out/version.txt") 2>/dev/null || true  # sdist for the container
export HF_HUB_OFFLINE=1
cd src
PYTHONPATH=$T:$F:$PWD/src python training/probe_fla.py run --tokens 2048 --out "$out/base.pt"
PYTHONPATH=$C:$T:$F:$PWD/src python training/probe_fla.py run --tokens 2048 --out "$out/conv1d.pt"
PYTHONPATH=$PWD/src python training/probe_fla.py compare "$out/conv1d.pt" "$out/base.pt" | tee "$out/compare.json"
