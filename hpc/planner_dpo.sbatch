#!/bin/bash
# v2.1 #1 (#173): DPO/RPO LoRA on top of a merged SFT planner from dpo_pairs.sbatch pairs, merged back.
# trl + datasets are not in the shared venv: the first run installs them (official PyPI wheels, --no-deps,
# explicit dependency list) into pylib/trl, a separate target like pylib/fla, and records the versions in
# logs/dpo_<job>.freeze. Submit (normal 2g.35gb, --time as needed):
#   PAIRS="runs/pairs_7960a/pairs.jsonl runs/pairs_7960b/pairs.jsonl" BASE=runs/planner_7907/merged \
#   LIFEMATE_FLA=1 LIFEMATE_FLA_TRAIN=1 sbatch --chdir=/datastore/$USER/lifemate165 --export=ALL \
#   -J <user>_<issue>_dpo src/hpc/planner_dpo.sbatch [extra train_dpo args, e.g. --sources on_policy,swap_id]
# Output: runs/dpo_<job>/{adapter,merged,dpo.json}; use runs/dpo_<job> as LLM_RUN for e2e_dev.sbatch.
#SBATCH --job-name=lifemate_dpo
#SBATCH --account=uit
#SBATCH --partition=normal
#SBATCH --qos=mig2-35
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=08:00:00
#SBATCH --gres=gpu:2g.35gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/dpo_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/dpo_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" && -n "${PAIRS:-}" && -d "${BASE:-}" ]] \
  || { echo 'BLOCKED: run inside Slurm with PAIRS (pairs.jsonl files), BASE (merged SFT model dir)' >&2; exit 2; }
source src/hpc/env.sh
python -c "import peft" 2>/dev/null || pip install --no-index --no-deps wheels/peft-0.21.2-py3-none-any.whl
L=/datastore/$USER/lifemate
if [[ ! -d $L/pylib/trl/trl ]]; then  # datasets' and aiohttp's runtime deps that the venv lacks; the rest is in the venv
  # trl pinned (31/10 audit: rpo_alpha left DPOConfig in 1.x; train_dpo maps RPO to loss_type/loss_weights)
  pip install -q --no-deps --target "$L/pylib/trl" "trl==1.17.1" datasets pyarrow pandas python-dateutil pytz tzdata \
    six dill xxhash multiprocess aiohttp aiohappyeyeballs aiosignal attrs frozenlist multidict yarl propcache \
    requests urllib3 certifi charset-normalizer idna
  pip freeze --path "$L/pylib/trl" > "logs/dpo_${SLURM_JOB_ID}.freeze"
fi
export PYTHONPATH=$L/pylib/trl${PYTHONPATH:+:$PYTHONPATH}
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src${PYTHONPATH:+:$PYTHONPATH} PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
python -c "import trl, datasets, transformers; from trl import DPOConfig, DPOTrainer; print({'trl': trl.__version__, 'datasets': datasets.__version__, 'transformers': transformers.__version__})"
out=$PWD/runs/dpo_$SLURM_JOB_ID
base=$(realpath "$BASE")
mkdir -p "$out"
python - "${CONFIG:-src/configs/llm-qwen35-4b.json}" "$base" "$out/config.json" <<'PY'
import json, sys
config, base, out = sys.argv[1:]
c = json.load(open(config))
c["repo"] = base  # revision stays the pinned base revision (merged dirs carry no git revision)
json.dump(c, open(out, "w"), indent=1)
PY
pairs=()
for p in $PAIRS; do pairs+=("$(realpath "$p")"); done
cd src
python training/train_dpo.py --pairs "${pairs[@]}" --config "$out/config.json" --out "$out" "$@"
