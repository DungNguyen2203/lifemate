#!/bin/bash
# #249 on-policy distillation, teacher part (large slice, bf16 27B as in its 453 gate 75.05): student episodes
# (e2e_dev.sbatch ORACLE=1 TRACES=1 SAMPLE_SEED runs on TRAIN records) -> runs/opd_<job>/records.jsonl
# (training/opd_records.py: kept only when the replayed state hash equals the rollout's) -> the teacher's top-k on
# exactly those chains -> runs/kd_<job>/kd.pt. Pass the student run's data args so the chains match its training.
# TEACHER_CONFIG=configs/llm-qwen38-27b-think0.json loads the 27B in NF4 (fits a normal 2g.35gb slice, forward only;
# the adapter was trained on bf16, so gate it first: hpc/gate_teacher_nf4.sh).
# Submit: RUNS="runs/e2e_A runs/e2e_B" TEACHER=runs/planner_8656_train/adapter sbatch --chdir=<tree> -p large \
#   --qos=mig3-71 --gres=gpu:3g.71gb:1 --cpus-per-task=16 --mem=112G --time=08:00:00 src/hpc/opd_dump.sbatch <args>
#SBATCH --job-name=lifemate_opd_dump
#SBATCH --account=uit
#SBATCH --ntasks=1
#SBATCH --output=/datastore/%u/lifemate/logs/opd_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/opd_%j.err
# Twins (normal NF4 + large bf16, as teacher_all.sbatch): TAG names the output dirs both write (runs/{opd,kd}_$TAG);
# TWIN_START_CANCEL / TWIN_DONE_CANCEL as there.
set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" && -n "${RUNS:-}" && -d "${TEACHER:-}" ]] \
  || { echo 'BLOCKED: run inside Slurm with RUNS (e2e trace runs) and TEACHER (adapter dir)' >&2; exit 2; }
[[ -z ${TWIN_START_CANCEL:-} ]] || scancel -u "$USER" -n "$TWIN_START_CANCEL" || true
tag=${TAG:-$SLURM_JOB_ID}
out=runs/opd_$tag
mkdir -p "$out"
runs=(); for r in $RUNS; do runs+=("../$r"); done
synth=()  # #325: SYNTH_RUNS are rollouts on the app variants of SYNTH (pass --extra-catalog <SYNTH>/catalog.json too)
if [[ -n ${SYNTH_RUNS:-} ]]; then synth=(--synthetic "../$SYNTH" --synthetic-runs); for r in $SYNTH_RUNS; do synth+=("../$r"); done; fi
(source src/hpc/env.sh && cd src && python training/opd_records.py --data-root ../data --runs "${runs[@]}" \
  ${synth[@]+"${synth[@]}"} --out "../$out/records.jsonl")
MODE=kd-dump RUN_ID=$tag SPLIT=${SPLIT:-../data/split_all.json} bash src/hpc/planner_train.sbatch "$@" \
  --opd-records "../$out/records.jsonl" --kd-teacher "../$TEACHER" \
  --kd-teacher-config "${TEACHER_CONFIG:-configs/llm-qwen38-27b-think0-bf16.json}"
[[ -z ${TWIN_DONE_CANCEL:-} ]] || scancel -u "$USER" -t PENDING -n "$TWIN_DONE_CANCEL" || true
