# Source inside every LifeMate job: keep all caches/temp on Datastore (Home locks at 15GB).
L=/datastore/$USER/lifemate
export PIP_CACHE_DIR=$L/cache/pip XDG_CACHE_HOME=$L/cache/xdg HF_HOME=$L/cache/huggingface \
       TORCH_HOME=$L/cache/torch TRITON_CACHE_DIR=$L/cache/triton TMPDIR=$L/tmp \
       PYTHONNOUSERSITE=1 PIP_NO_CACHE_DIR=1
mkdir -p "$PIP_CACHE_DIR" "$XDG_CACHE_HOME" "$HF_HOME" "$TORCH_HOME" "$TRITON_CACHE_DIR" "$TMPDIR"
if [[ -x $L/venv/lm/bin/python ]]; then source $L/venv/lm/bin/activate; fi
# Qwen3.5 linear-attention kernels (#33; MIT, offline wheels on Datastore). Only inside a Slurm job.
if [[ -n ${SLURM_JOB_ID:-} ]] && ! python -c "import fla" 2>/dev/null; then
  pip install -q --no-index --no-deps $L/wheels/einops-0.8.2-py3-none-any.whl \
    $L/wheels/fla_core-0.6.0-py3-none-any.whl $L/wheels/flash_linear_attention-0.6.0-py3-none-any.whl || true
fi
