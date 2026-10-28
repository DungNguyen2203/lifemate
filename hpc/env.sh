# Source inside every LifeMate job: keep all caches/temp on Datastore (Home locks at 15GB).
L=/datastore/$USER/lifemate
export PIP_CACHE_DIR=$L/cache/pip XDG_CACHE_HOME=$L/cache/xdg HF_HOME=$L/cache/huggingface \
       TORCH_HOME=$L/cache/torch TRITON_CACHE_DIR=$L/cache/triton TMPDIR=$L/tmp \
       PYTHONNOUSERSITE=1 PIP_NO_CACHE_DIR=1
mkdir -p "$PIP_CACHE_DIR" "$XDG_CACHE_HOME" "$HF_HOME" "$TORCH_HOME" "$TRITON_CACHE_DIR" "$TMPDIR"
if [[ -x $L/venv/lm/bin/python ]]; then source $L/venv/lm/bin/activate; fi
