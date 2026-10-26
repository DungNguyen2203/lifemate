---
name: pr-requirements
mode: model_decision
description: Evidence-backed LifeMate code review and delivery gates.
---

# Review và bàn giao

Đọc [root instructions](../../AGENTS.md). Map từng requirement sang diff/test/report/artifact thật. Kiểm data leakage, installed tools, một ToolEnv/mẫu/run, SDK log/hash và restricted files trong Git/build/package contexts.

Báo rõ model/GPU/HPC/container/scorer chưa test; unit mock pass không phải integration thật, billing-blocked CI không phải code test fail. Full suite phải chạy khi đổi behavior. HPC plan cần skill/policy và live permission/resources evidence. Không claim independent review từ self-review, hoặc PR/push/submission đã xong nếu chưa có artifact đã kiểm.
