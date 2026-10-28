#!/bin/bash
# LifeMate HPC probe (AUTHORIZATION §10): inventory + network + upload integrity. No training.
# Submit from login: sbatch --chdir=/datastore/$USER/lifemate src/hpc/probe.sbatch
#SBATCH --job-name=lifemate_probe
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:30:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/probe_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/probe_%j.err

set -uo pipefail
[[ -n "${SLURM_JOB_ID:-}" ]] || { echo 'BLOCKED: run inside Slurm' >&2; exit 2; }
case "$(pwd -P)" in /datastore/"$USER"/lifemate*) ;; *) echo 'BLOCKED: chdir must be Datastore' >&2; exit 2 ;; esac
run() { printf '\n$ %s\n' "$*"; "$@"; printf '[exit=%s]\n' "$?"; }

echo "job=$SLURM_JOB_ID node=$SLURM_JOB_NODELIST cuda_visible=${CUDA_VISIBLE_DEVICES:-unset}"
run uname -m
run grep '^PRETTY_NAME=' /etc/os-release
run timeout 15s nvidia-smi -L
run timeout 15s nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
run timeout 15s nvidia-smi
run nproc
run free -g
run bash -c 'ls /usr/bin/python3* 2>/dev/null; python3 --version; which conda module 2>/dev/null'
run bash -lc 'module avail 2>&1 | head -40'
run timeout 20s curl -sS -o /dev/null -w '%{http_code}\n' https://pypi.org/simple/pip/
run timeout 20s curl -sS -o /dev/null -w '%{http_code}\n' https://huggingface.co/api/models/vinai/PhoWhisper-medium
run timeout 20s curl -sS -o /dev/null -w '%{http_code}\n' https://download.pytorch.org/whl/cu128/
run df -hPT .
if [[ -f data/upload-manifest.sha256 ]]; then
  run bash -c 'cd data && sha256sum --quiet -c upload-manifest.sha256 && echo MANIFEST_OK'
fi
run bash -c 'f=runs/.probe_write_$SLURM_JOB_ID; mkdir -p runs && echo ok > "$f" && cat "$f" && rm "$f"'
