# LifeMate — project instructions

## Project and phase boundary

This repository is the LifeMate Zalo AI Challenge project, **not CARLA**. Continue the existing Python starter; do not replace it with another project or follow CARLA runtime/version/frozen-experiment instructions for ASR/LLM work.

Read `docs/handoff/CONTEXT.md`, `PHASE_STATUS.md`, `AUTHORIZATION.md`, and the selected phase in `docs/superpowers/plans/2026-10-26-lifemate-end-to-end-phases.md` before changes. Default is one phase per session, currently P00 until evidence-backed completion. Report results, update tracker, produce the next phase prompt, then stop. Do not silently execute the entire roadmap.

The team has four members. General documentation should be portable and team-size neutral. Preserve other contributors' files and branch state. Do not create goals or spawn subagents unless the operator requests it; Markdown role definitions are not native tool installations or delegation authority.

## Installation permission and storage

The operator authorized legitimate tools needed for this project, including Docker when needed. Install dependencies only for the selected phase, from official sources with appropriate licenses; use a project environment and record versions.

For the current Windows machine, put new Docker application files on E where supported, and explicitly put large Docker/WSL disks/images/volumes and ML caches on E. Proposed paths: `E:\Tools\Docker`, `E:\DockerData\wsl`, `E:\AI-Cache`. Do not silently use C defaults if the installer cannot satisfy the E requirement. Some Windows/WSL system integration may necessarily remain on C: disclose that, do not promise zero C usage. Do not migrate existing tools or user directories without approval.

UAC, reboot/BIOS/driver changes, costs/license decisions and destructive cleanup still require coordination. Never reboot, bypass elevation, change Billing, open Docker TCP access or broaden privileged groups as a hidden installation step. Docker has not yet been installed in the audit snapshot; do not claim otherwise.

## Competition data and inference

- Dataset may live in local ignored `dataset/`; it must never be tracked/pushed. Root observed: `E:\LifeMate\dataset\train+public_test`, verify again before use.
- Do not read, copy or parse files under `*_environment/`. Only the official split-specific SDK loads state. No full-state shortcut into the planner.
- One ToolEnv per sample/run; no resets/clones to try alternate actions. Do not replay history actions. Include every executed call, including rejected calls, using SDK log/hash.
- Never label public/private tests to train/tune. Keep train gold/transcripts out of inference inputs.
- Inference offline; total parameters <6B, LLM <5B, context <=16,384 tokens and <=30 seconds/sample under the official hardware/timing contract.
- No fake scores, hashes, empty predictions or validation claims to hide failures. Format validation and toy demo are not official scoring or real speech inference.

## Required UIT HPC routing

Before **any** HPC planning, runnable server commands, installs, remote access, GPU probes or Slurm/training operation, read in full these user-supplied local files:

1. `.agents/skills/run-carla-uit-hpc/SKILL.md`
2. `.agents/skills/run-carla-uit-hpc/references/uit-policy.md`

If unavailable: STOP `BLOCKED_POLICY_UNAVAILABLE`. The imported `.agents` bundle is not automatically published with this repository; do not assume another clone has it. Do not upload internal policy evidence or credentials without distribution authority.

Apply the shared UIT rules to LifeMate: issued account and authorized UIT network/VPN, Slurm-only compute, smallest sufficient documented profile, Datastore for bulk data/code/venvs/cache, actual quota/queue/resource evidence, shared read-only, no sudo/MIG/partition changes or unrelated job cancellation. No installs/build/tests/train on the login node. Do not guess account/endpoint/quotas or reuse synthetic example job IDs.

The imported `BLOCKED_MIG_RENDERER` finding concerns CARLA/Unreal graphics. It does **not** by itself block CUDA ML training, and it does not approve any ML job either. Use the checker for the actual ML operation and verify the live allocation separately; never edit policy limits or fake full-GPU flags to get a pass. Architecture/model/VRAM compatibility must be checked under an authorized allocation. Follow site container policy, not local Docker administrator assumptions.

A general permission to install project tools is not proof of HPC credentials, a permitted data transfer, or approval of an unspecified training job. See `docs/handoff/AUTHORIZATION.md` for the precise gates.

## Local skills and review

Relevant user-supplied skills live under `.agents/skills/`, including documentation, consulting, debugging, agent-engineering and code-review-4eyes. Load applicable instructions explicitly when needed. Their CARLA-specific references and old archive paths are historical; do not apply unrelated simulator requirements to LifeMate. Never claim actual harness discovery, model compliance, independent review or server execution just because Markdown/checker files exist.

Use TDD for behavior changes and the full test suite. Preserve untracked `.agents/` files and the user's analysis document; no blanket `git add .`, `git clean`, force-add of data or force-push. Commit/push only reviewed source/docs within granted scope. Do not alter imported school policy/checker limits to manufacture successful tests.
