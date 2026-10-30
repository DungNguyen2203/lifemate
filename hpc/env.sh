# Source inside every LifeMate job: keep all caches/temp on Datastore (Home locks at 15GB).
L=/datastore/$USER/lifemate
export PIP_CACHE_DIR=$L/cache/pip XDG_CACHE_HOME=$L/cache/xdg HF_HOME=$L/cache/huggingface \
       TORCH_HOME=$L/cache/torch TRITON_CACHE_DIR=$L/cache/triton TMPDIR=$L/tmp \
       PYTHONNOUSERSITE=1 PIP_NO_CACHE_DIR=1
mkdir -p "$PIP_CACHE_DIR" "$XDG_CACHE_HOME" "$HF_HOME" "$TORCH_HOME" "$TRITON_CACHE_DIR" "$TMPDIR"
if [[ -x $L/venv/lm/bin/python ]]; then source $L/venv/lm/bin/activate; fi
# Qwen3.5 linear-attention kernels (#33; MIT, offline wheels). Inference jobs only (LIFEMATE_FLA=1):
# fla's backward refuses Triton < 3.7.1 on Hopper (wrong gradients), so training uses the torch
# fallback. Installed into a separate target dir, never into the shared venv.
if [[ -n ${SLURM_JOB_ID:-} ]] && python -c "import fla" 2>/dev/null && [[ -z ${PYTHONPATH_FLA_SET:-} ]]; then
  pip uninstall -q -y flash-linear-attention fla-core einops || true  # one-time cleanup of the venv install
fi
if [[ -n ${SLURM_JOB_ID:-} && ${LIFEMATE_FLA:-0} == 1 ]]; then
  [[ -d $L/pylib/fla/fla ]] || pip install -q --no-index --no-deps --target $L/pylib/fla $L/wheels/einops-0.8.2-py3-none-any.whl     $L/wheels/fla_core-0.6.0-py3-none-any.whl $L/wheels/flash_linear_attention-0.6.0-py3-none-any.whl
  export PYTHONPATH=$L/pylib/fla${PYTHONPATH:+:$PYTHONPATH} PYTHONPATH_FLA_SET=1
  # #104/#108: probe 7465 (Triton 3.7.1 + fla vs torch fallback) passed: gradients within 4.6% (bf16),
  # 1.57x faster per step. LIFEMATE_FLA_TRAIN=1 adds that Triton so Qwen3.5 training can use the kernels.
  if [[ ${LIFEMATE_FLA_TRAIN:-0} == 1 ]]; then
    [[ -d $L/pylib/triton371/triton ]] || pip install -q --no-deps --target $L/pylib/triton371 "triton==3.7.1"
    export PYTHONPATH=$L/pylib/triton371:$PYTHONPATH
  fi
fi
