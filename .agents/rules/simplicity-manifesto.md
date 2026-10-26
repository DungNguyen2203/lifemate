---
name: simplicity-manifesto
mode: always_on
description: Keep LifeMate changes scoped, evidence-gated and aligned with the existing Python starter.
---

# Giữ giải pháp nhỏ

Đọc [root instructions](../../AGENTS.md). Ưu tiên sửa nhỏ có test, reuse API/công cụ phù hợp; không rewrite starter, thêm stack không liên quan hoặc tự spawn agent swarms.

Mỗi phase có một đầu ra/gate/report riêng. Batch được cấp quyền chỉ thay điểm dừng session, không xóa dependencies hoặc nghiệm thu từng phase. Không fake scores/hash/predictions hay đổi policy/limits để tests pass. Missing account/Slurm/quota cần giải quyết dependency, không bypass. Giữ một canonical policy/skill, không tạo bản mâu thuẫn.
