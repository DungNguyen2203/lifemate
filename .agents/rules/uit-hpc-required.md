---
name: uit-hpc-required
mode: always_on
description: Mandatory policy-first routing for all LifeMate UIT HPC, H200 and Slurm advice or operations.
---

# Bắt buộc đọc policy HPC

Áp dụng mọi role, kể cả consultant/reviewer. Đọc [root instructions](../../AGENTS.md), toàn bộ [HPC skill](../skills/run-uit-hpc/SKILL.md) và file local `.agents/skills/run-uit-hpc/references/uit-policy.md` trước planning/commands/install/probe/train/diagnosis trên trường. Thiếu → `BLOCKED_POLICY_UNAVAILABLE`.

Chỉ compute/install/tests/train qua Slurm được phép; không login compute/direct GPU SSH. Kiểm resources, quota, queue, Datastore và account/VPN/scope thật. Shared read-only, không sudo/MIG/partition changes, không secret trong chat. MIG không tự chặn ASR/LLM CUDA hoặc chứng minh model fit. Metadata-checker pass không phải live evidence hay authorization. Đọc full policy; rule tóm tắt không thay thế được nguồn.
