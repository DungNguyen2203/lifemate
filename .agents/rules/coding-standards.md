---
name: coding-standards
mode: always_on
description: LifeMate Python interfaces, test discipline and inference-integrity boundaries.
---

# LifeMate Python standards

Đọc [root instructions](../../AGENTS.md). Tiếp tục code `src/lifemate` và `tests`, giữ Protocols/data contracts hoặc đổi có plan/tests. Dùng TDD cho behavior changes; explicit units/types, bounded lifecycle, lỗi không biến thành prediction thành công rỗng.

Không đọc/copy/parse `*_environment/`, không đưa train gold vào inference, không replay history, không reset/clone ToolEnv thử trajectory khác. Dùng SDK log/hash cho mọi executed call. Model offline, parameter/context/time budgets theo luật BTC. HPC cần canonical skill/policy trước commands. Không áp đặt stack frontend/npm hoặc viết lại starter.
