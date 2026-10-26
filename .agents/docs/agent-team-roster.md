# LifeMate — role routing

Mọi role đọc [AGENTS.md](../../AGENTS.md) trước. [Role definitions](../agents) là tài liệu, không phải subagents được cài hay quyền delegation; số role không phải số thành viên nhóm.

| Role | Skills chính |
|---|---|
| Instruction/agent architect | agent-engineering, consulting |
| Runtime/platform engineer | run-uit-hpc, debugging |
| Code reviewer / QA | code-review-4eyes, debugging |
| Documentation manager | documentation, docs-seeker |
| Security reviewer | code-review-4eyes, run-uit-hpc |
| Solution architect | consulting, problem-solving |

Tất cả dùng [lifemate-project](../skills/lifemate-project/SKILL.md) khi kiểm context/phase/handoff. Trước server/H200/Slurm, bất kể role, đọc full [HPC skill](../skills/run-uit-hpc/SKILL.md) và file local `.agents/skills/run-uit-hpc/references/uit-policy.md`. Thiếu policy, quyền hoặc resources thật thì block; không dùng log từ bundle import làm evidence LifeMate.
