---
name: scout-config
mode: model_decision
description: Inspect actual LifeMate Python sources, phase state and allowed dataset metadata.
---

# Khảo sát đúng repository

Đọc [root instructions](../../AGENTS.md), README, handoff tracker/roadmap, rồi `src/lifemate`, `tests`, config/docs đúng phase. Kiểm Git status/log trước sửa, giữ công việc người khác.

Không dựa vào project ledger hoặc folder `experiments/` của repository khác. Không recursive search/archive toàn dataset/models/outputs; chỉ đọc inputs được phép và không mở `*_environment/`. Dataset root phải chứa splits đúng release thực, không ép snapshot cũ. HPC scouting cần canonical skill/full policy trước diagnostics.
