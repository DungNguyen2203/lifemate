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
# Organizer Docker guide (15/11): base image must carry CUDA 13.2 (driver 595.58.03, RTX 5090); their example tag.
FROM nvidia/cuda:13.2.0-devel-ubuntu22.04
# Ubuntu 22.04 ships Python 3.10; the pinned wheels are cp312, so Python 3.12 comes from deadsnakes into a venv.
# gcc + Python headers: Triton JIT-compiles its CUDA launcher at run time (Test Solution 15/11: no compiler -> fla on
# CPU -> "all 5 result lines have an empty tool_calls list").
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends software-properties-common gpg-agent \
 && add-apt-repository -y ppa:deadsnakes/ppa && apt-get update \
 && apt-get install -y --no-install-recommends python3.12 python3.12-dev python3.12-venv gcc libc6-dev \
 && rm -rf /var/lib/apt/lists/* && python3.12 -m venv /opt/venv && /opt/venv/bin/pip install -q --upgrade pip
ENV PATH=/opt/venv/bin:$PATH
ARG TORCH_INDEX=https://download.pytorch.org/whl/cu128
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
# The organizer times inference by running /code/predict_notebook.ipynb in JupyterLab (Docker guide, 15/11).
RUN pip install jupyterlab==4.6.6
COPY --from=models asr /models/asr
COPY --from=models llm /models/llm
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src/ src/
COPY configs/container/ configs/container/
COPY training/ /code/training_code/training/
COPY hpc/ /code/training_code/hpc/
COPY configs/*.json /code/training_code/configs/
COPY configs/pinned/ /code/training_code/configs/pinned/
COPY src/ /code/training_code/src/
COPY pyproject.toml /code/training_code/
# Organizer contract (Docker guide, 15/11): /code/predict.sh (input /data, output /result/submission.jsonl),
# /code/start_jupyter.sh, /code/predict_notebook.ipynb, /code/training_code/README.md; started through CMD.
RUN mkdir -p /code /result && chmod 1777 /tmp /result \
 && for f in predict.sh start_jupyter.sh; do sed 's/\r$//' /app/configs/container/$f > /code/$f && chmod 0755 /code/$f; done \
 && cp /app/configs/container/predict_notebook.ipynb /code/ && pip freeze > /code/requirements.txt \
 && cp /app/configs/container/training_code/README.md /code/training_code/README.md \
 && python -m lifemate.model_audit --component llm=/models/llm --component asr=/models/asr --out /app/model_audit.json
WORKDIR /code
CMD ["bash", "/code/predict.sh"]
