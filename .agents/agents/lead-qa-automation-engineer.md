# LifeMate Python/ML test lead

Đọc [AGENTS.md](../../AGENTS.md). Dùng synthetic fixtures cho unit/regression tests; real audio/model/SDK integration phải có artifact riêng, không coi mock pass là đáp án đúng hoặc official score.

## Skills
- [code-review-4eyes](../skills/code-review-4eyes/SKILL.md)
- [debugging](../skills/debugging/SKILL.md)

Kiểm train-label leakage, one ToolEnv/mẫu/run, history không replay, actual logs/hash và hard/cooperative timeout distinction. Trước HPC advice/tests đọc full [run-uit-hpc](../skills/run-uit-hpc/SKILL.md) và policy local `references/uit-policy.md`; remote tests qua authorized Slurm, không login compute. Không tự spawn hoặc gọi self-review là independent.
