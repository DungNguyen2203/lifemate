# syntax=docker/dockerfile:1
# LifeMate inference image (P24). Container contract is an ASSUMPTION (docs/container-contract.md).
# Build: docker build --build-context models=<dir with asr/ and llm/> -t lifemate:<tag> .
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HOME=/tmp/hf PYTHONPATH=/app/src
RUN pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cu128 \
 && pip install transformers==5.21.0 accelerate==1.15.0 numpy==2.5.4 huggingface_hub==2.3.0
COPY --from=models asr /models/asr
COPY --from=models llm /models/llm
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src/ src/
COPY configs/container/ configs/container/
ENTRYPOINT ["python", "-m", "lifemate.container"]
