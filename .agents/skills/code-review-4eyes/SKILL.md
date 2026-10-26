---
name: code-review-4eyes
description: Use when reviewing LifeMate Python changes, model integration, inference integrity or UIT HPC launch plans.
---

# LifeMate review

Read root `AGENTS.md` and the selected phase's scope, interfaces and tests. Review the real diff and evidence, not completion prose.

Check train-label leakage, history replay, installed-tool permissions, schema extensions, ordered SDK logs/hash, one ToolEnv per sample/run and failure/timeout behavior. Check model parameter totals, offline loading, deterministic settings and token budgets when relevant.

For HPC, read `run-uit-hpc` and full UIT policy before advice. Verify account/allocation/quota/Datastore evidence and smallest sufficient resource profile; metadata pass is not a real job.

Report file/line, severity, evidence and minimal correction. Distinguish self-review from an authorized independent reviewer; never claim the latter from role files or two model opinions. Preserve user changes and completed outputs. Do not merge, publish restricted data or force-push as a review shortcut.
