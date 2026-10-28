#!/bin/bash
# LifeMate env setup inside Slurm (AUTHORIZATION §10): Linux venv + pinned weights on Datastore.
# Submit: sbatch --chdir=/datastore/$USER/lifemate src/hpc/setup.sbatch
#SBATCH --job-name=lifemate_setup
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/setup_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/setup_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" ]] || { echo 'BLOCKED: run inside Slurm' >&2; exit 2; }
source src/hpc/env.sh
[[ -d venv/lm ]] || python3 -m venv venv/lm
source venv/lm/bin/activate
pip install --upgrade pip
pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cu128
pip install transformers==5.21.0 accelerate==1.15.0 numpy==2.5.4 huggingface_hub==2.3.0
pip freeze > logs/setup_${SLURM_JOB_ID}.freeze
python - <<'EOF'
import json, torch
from huggingface_hub import snapshot_download
for name in ("asr", "llm"):
    c = json.load(open(f"src/configs/{name}-model.example.json"))
    print(name, snapshot_download(c["repo"], revision=c["revision"]))
print("cuda", torch.cuda.is_available(), torch.version.cuda, torch.cuda.get_device_name(0))
x = torch.ones(1024, 1024, device="cuda", dtype=torch.bfloat16); print("bf16_matmul", float((x @ x)[0, 0]))
EOF
