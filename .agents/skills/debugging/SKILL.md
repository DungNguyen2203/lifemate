---
name: debugging
description: Use when LifeMate Python tests, audio/model loading, tool execution, worker lifecycle or Slurm jobs fail unexpectedly.
---

# LifeMate systematic debugging

Read root `AGENTS.md`. Reproduce the smallest safe failure and collect exact exceptions, inputs, versions and artifact hashes before changing code. Separate ASR, context, model decoding, tool schema, SDK execution, output and deployment boundaries.

Do not turn parse errors, timeouts or model failures into empty successful predictions. Preserve actual SDK calls/results and failed-run evidence; never reset a sample to explore alternate actions or use gold labels as a runtime fix.

For remote failures, load `run-uit-hpc` and full UIT policy before commands. Use bounded diagnostics in the authorized allocation; no login compute, direct GPU-node bypass, sudo or changes to other users' jobs.

Test one hypothesis at a time. Add a regression test for the observed defect, implement the minimal correction and run the full relevant suite. A different GPU does not by itself prove model correctness or resolve a CI billing blocker.
