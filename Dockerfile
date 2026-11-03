# syntax=docker/dockerfile:1
# LifeMate inference image (P24, R7 #92). Container contract is an ASSUMPTION (docs/container-contract.md).
# Build: docker build --build-context models=<dir with asr/ and llm/> --build-context wheels=<dir> -t lifemate:<tag> .
# wheels=<dir>: every Python package except torch, as wheels pinned to the HPC venv that scored the public runs
# (requirements.txt + SHA256SUMS; made on HPC with `pip download --no-deps --only-binary=:all: --python-version 3.12
# --platform manylinux...` of that venv's dependency closure), so the build needs no PyPI: the UIT network breaks TLS
# to pypi.org / files.pythonhosted.org (SSL INVALID_SESSION_ID, 02-03/11) while download.pytorch.org still works.
# TORCH_INDEX picks the CUDA build of the torch wheel. Default cu126 (2910 R7): the BTC A30 driver is
# unknown and cu126 runs on a wider driver range than cu128 (which needs >= 570); pass
# --build-arg TORCH_INDEX=https://download.pytorch.org/whl/cu128 only once the driver is confirmed.
# The wheels include the Gated DeltaNet kernels the Qwen3.5 planner needs to stay under 30 s (fla-core and
# flash-linear-attention 0.6.0, #33; HPC runs load the same wheels via LIFEMATE_FLA=1). EXTRA_PIP is no longer used
# but stays declared: it is part of the cached torch layer's key.
FROM python:3.12-slim
ARG TORCH_INDEX=https://download.pytorch.org/whl/cu126
ARG EXTRA_PIP="einops==0.8.2 fla-core==0.6.0 flash-linear-attention==0.6.0"
# Offline at run time; every cache a library may write to points at a writable path, so the image also
# works when started read-only with a tmpfs /tmp or as a non-root user.
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 \
    HF_HOME=/tmp/hf TRITON_CACHE_DIR=/tmp/triton TORCHINDUCTOR_CACHE_DIR=/tmp/inductor XDG_CACHE_HOME=/tmp/cache \
    MPLCONFIGDIR=/tmp/mpl PYTHONPATH=/app/src
RUN pip install torch==2.11.0 --index-url "$TORCH_INDEX"
RUN --mount=type=bind,from=wheels,target=/wheels \
    cd /wheels && sha256sum -c SHA256SUMS >/dev/null \
 && pip install --no-index --find-links /wheels -r /wheels/requirements.txt
COPY --from=models asr /models/asr
COPY --from=models llm /models/llm
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src/ src/
COPY configs/container/ configs/container/
RUN mkdir -p /app/result && chmod 1777 /tmp /app/result \
 && python -m lifemate.model_audit --component llm=/models/llm --component asr=/models/asr --out /app/model_audit.json
ENTRYPOINT ["python", "-m", "lifemate.container"]
