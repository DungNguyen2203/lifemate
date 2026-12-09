#!/bin/bash
# #211: the `wheels` build context of the Dockerfile, made on HPC (PyPI reachable there; from the UIT office network
# pypi.org / files.pythonhosted.org fail with SSL INVALID_SESSION_ID). Pins = the dependency closure, from installed
# metadata, of the venv that scored the public runs, minus torch and its CUDA wheels (the image takes torch from the
# PyTorch index in an earlier layer). Download only, nothing is installed. Copy the folder to the build machine and
#   docker build --build-context models=<asr/ + llm/> --build-context wheels=<this folder> -t lifemate:<tag> .
# Usage on the login node: bash src/hpc/docker_wheels.sh [out dir, default /datastore/$USER/lifemate/docker_wheels]
set -euo pipefail
L=/datastore/$USER/lifemate
W=${1:-$L/docker_wheels}
mkdir -p "$W"
PYTHONPATH=$L/pylib/fla $L/venv/lm/bin/python - > "$W/requirements.txt" <<'PY'
import importlib.metadata as md, re
from packaging.markers import default_environment
from packaging.requirements import Requirement
env = {**default_environment(), "extra": ""}
skip = re.compile(r"^(torch|triton|nvidia-.*|cuda-.*|setuptools|pip|wheel)$")
seen, todo = {}, ["transformers", "accelerate", "numpy", "huggingface_hub", "safetensors", "tokenizers",
                  "einops", "fla-core", "flash-linear-attention"]
while todo:
    key = re.sub(r"[-_.]+", "-", todo.pop()).lower()
    if key in seen or skip.match(key):
        continue
    dist = md.distribution(key)
    seen[key] = dist.version
    todo += [r.name for r in map(Requirement, dist.requires or []) if r.marker is None or r.marker.evaluate(env)]
print("\n".join(f"{k}=={v}" for k, v in sorted(seen.items())))
PY
"$L/venv/lm/bin/python" -m pip download --no-deps --only-binary=:all: --python-version 3.12 --implementation cp \
  --platform manylinux_2_28_x86_64 --platform manylinux_2_17_x86_64 --platform manylinux2014_x86_64 \
  --platform manylinux_2_5_x86_64 -q -d "$W" -r "$W/requirements.txt"
(cd "$W" && sha256sum ./*.whl > SHA256SUMS)
echo "$(wc -l < "$W/requirements.txt") pins, $(wc -l < "$W/SHA256SUMS") wheels in $W"
