#!/bin/bash
# Organizer entry point (Docker guide: input /data, output /result/submission.jsonl, load/predict times on stdout).
# `lifemate.container` prints model_load_seconds and predict_seconds; hyperparameters are fixed in /app/configs/container.
cd /code || exit 1
exec python -m lifemate.container "$@"
