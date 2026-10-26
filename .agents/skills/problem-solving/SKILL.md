---
name: problem-solving
description: Use when a LifeMate feasibility, architecture, quality or performance problem needs decomposition into testable causes.
---

# LifeMate problem solving

Read root `AGENTS.md`. Separate the observed defect from hypotheses. Decompose by data/audio, history/context, model output, tool schema/results, lifecycle, metrics and packaging. Choose one bounded experiment that distinguishes causes.

Use train/dev evidence legitimately; never infer test gold, fabricate scores or improve a benchmark by hiding ASR/history cost. Parameter count, VRAM fit, model quality and end-to-end latency are different questions.

For HPC problems first load `run-uit-hpc` and full policy. Missing account, quota or allocation is a dependency to resolve, not a code bug to bypass. Preserve previous outputs, config fingerprints and actual failures.

If a phase is too broad, split it before coding. Preserve separate gates even when the operator authorizes a consecutive phase batch. Report facts, uncertainties, decisions and the next permitted action explicitly.
