#!/bin/bash
# #108: vLLM 0.31.0 (Apache-2.0, 2026-10-05) for the synthetic-data teacher only, in its OWN venv
# ($L/venv/vllm, it pins torch 2.13) so the planner/ASR venv (torch 2.11) is untouched. Never in the image.
# training/generate_synth.py re-executes itself in this venv when it exists.
# Submit: sbatch --chdir=/datastore/$USER/lifemate -J <user>_<issue>_vllm src/hpc/setup_vllm.sbatch
#SBATCH --job-name=lifemate_vllm_setup
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/vllm_setup_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/vllm_setup_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" ]] || { echo 'BLOCKED: run inside Slurm' >&2; exit 2; }
source src/hpc/env.sh
deactivate 2>/dev/null || true
L=/datastore/$USER/lifemate
V=$L/venv/vllm.tmp
rm -rf "$V"
python3 -m venv "$V"
"$V/bin/pip" install --cache-dir "$PIP_CACHE_DIR" "vllm==0.31.0"
"$V/bin/pip" freeze > "$L/logs/vllm_setup_${SLURM_JOB_ID}.freeze"
# Smoke on this MIG slice with a model already on Datastore: load + greedy generate.
HF_HUB_OFFLINE=1 "$V/bin/python" - <<'PY'
from huggingface_hub import snapshot_download
from vllm import LLM, SamplingParams
path = snapshot_download("Qwen/Qwen3-4B-Instruct-2507", revision="cdbee75f17c01a7cc42f958dc650907174af0554")
llm = LLM(model=path, max_model_len=4096, gpu_memory_utilization=0.85, seed=0)
out = llm.chat([[{"role": "user", "content": "Trả lời đúng một từ: thủ đô Việt Nam?"}]],
               SamplingParams(temperature=0, max_tokens=8), use_tqdm=False)
print("smoke:", out[0].outputs[0].text.strip())
PY
rm -rf "$L/venv/vllm"; mv "$V" "$L/venv/vllm"  # only a venv that passed the smoke becomes visible to generate_synth.py
echo "vllm ready: $L/venv/vllm"
