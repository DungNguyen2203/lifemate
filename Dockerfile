# syntax=docker/dockerfile:1
# LifeMate inference image (P24, R7 #92). Container contract is an ASSUMPTION (docs/container-contract.md).
# Build: docker build --build-context models=<dir with asr/ and llm/> -t lifemate:<tag> .
# TORCH_INDEX picks the CUDA build of the torch wheel: cu128 needs NVIDIA driver >= 570; use
# --build-arg TORCH_INDEX=https://download.pytorch.org/whl/cu126 if the BTC A30 driver is older.
FROM python:3.12-slim
ARG TORCH_INDEX=https://download.pytorch.org/whl/cu128
# Offline at run time; every cache a library may write to points at a writable path, so the image also
# works when started read-only with a tmpfs /tmp or as a non-root user.
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 \
    HF_HOME=/tmp/hf TRITON_CACHE_DIR=/tmp/triton TORCHINDUCTOR_CACHE_DIR=/tmp/inductor XDG_CACHE_HOME=/tmp/cache \
    MPLCONFIGDIR=/tmp/mpl PYTHONPATH=/app/src
RUN pip install torch==2.11.0 --index-url "$TORCH_INDEX" \
 && pip install transformers==5.21.0 accelerate==1.15.0 numpy==2.5.4 huggingface_hub==2.3.0
COPY --from=models asr /models/asr
COPY --from=models llm /models/llm
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src/ src/
COPY configs/container/ configs/container/
RUN mkdir -p /app/result && chmod 1777 /tmp /app/result \
 && python -m lifemate.model_audit --component llm=/models/llm --component asr=/models/asr --out /app/model_audit.json
ENTRYPOINT ["python", "-m", "lifemate.container"]
