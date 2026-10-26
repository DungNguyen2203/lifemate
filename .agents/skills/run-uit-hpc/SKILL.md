---
name: run-uit-hpc
description: Use when planning, installing, probing, training, benchmarking or diagnosing LifeMate ASR/LLM workloads on UIT HPC, H200 or Slurm.
---

# LifeMate on UIT HPC — policy-first gate

Before **any** runnable HPC advice, remote access or operation, read this skill and the entire local `references/uit-policy.md`. Both are mandatory for every role. Resolve paths relative to this skill directory. If either is missing: `BLOCKED_POLICY_UNAVAILABLE`; request the authorized internal policy copy, not an invented replacement. Internal references are not automatically distributed with Git.

## Permission and live evidence

Confirm the issued account, authorized UIT network/VPN, actual target, allowed data transfer and the particular LifeMate workload. Never ask for passwords, tokens or private keys in chat. General package-install permission is not a verified account or approval for an unspecified remote job.

The institutional reference retains its original source and a historical simulator-specific engineering section. Apply all site requirements to LifeMate; its graphics-renderer restriction is **not** a universal CUDA ASR/LLM prohibition. Conversely, MIG/CUDA availability does not prove model fit, backend compatibility, allocation or permission. Do not edit `policy.json` or assert a full-GPU flag to manufacture a pass.

## Mandatory site boundaries

- Use Slurm for all compute, installs, builds, processing, tests, training and benchmarks. Login allows only light preparation and permitted account/quota/scheduler checks; no direct GPU-node workload, background/nohup workaround or login pip install.
- Confirm current partition/account/GRES/CPU/RAM, own queue, time and storage quotas. Documented ceilings: small `gpu:1g.18gb:1`, 12 CPU/40GB; normal `gpu:2g.35gb:1`, 16 CPU/72GB; large `gpu:3g.71gb:1`, 24 CPU/112GB; account `uit`, <=72h/job, <=50 queued/submitted jobs. These are not live allocations/default requests. Choose the smallest sufficient profile.
- Put code, Linux venv, models, dataset, cache/temp, checkpoints and logs under `/datastore/<username>`. Verify free space, quota and resolved paths/symlinks. Shared mounts are read-only. Home source conflicts at 10/15GB: use 10GB conservatively and seek administrator confirmation; unknown usage/quota/Datastore allocation blocks workload readiness.
- No sudo, MIG/partition/driver changes, unrelated job cancellation or destructive cleanup. Confirm site container policy; local Docker permission does not authorize a Docker daemon on HPC. Do not copy a Windows venv to Linux.

## LifeMate workload readiness

Inside an authorized allocation verify architecture/OS, assigned GPU/MIG and driver/CUDA/backend versions, visible devices and VRAM for the chosen model. Pin source/license/model/tokenizer/backend revisions, seeds and output namespace. Keep competition data private and approved; do not upload to shared/public or external inference services. Training must use authorized train-only data, never labeled public/private tests.

Use the read-only local checker before submission:

```text
python .agents/skills/run-uit-hpc/scripts/check_plan.py path/to/plan.json
```

Run from repository root. `assets/gpu-probe-plan.json` is synthetic metadata, **not a real account/job approval**; `assets/gpu-probe.sbatch` is an unsubmitted inventory template, not training. Fill and verify actual values only after authorization; prepare Datastore log directories before submission.

Exit 0 checks declared metadata only; it does not contact the server, authenticate, check real quota/mounts, measure model fit or authorize arbitrary shell commands. Preserve raw failures, job logs, exact configs and provenance. Keep one owned writer; do not retry/reset competition samples to explore alternative tool trajectories.

## Required pre-execution report

State policy loaded; authorized account/target/workload and data scope; live Slurm resource/queue evidence; Datastore/quota; model/backend/architecture compatibility; owned output namespace; then `READY` or `BLOCKED` with missing evidence. Never report a synthetic checker success as an HPC run or training result.
