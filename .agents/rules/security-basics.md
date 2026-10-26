---
name: security-basics
mode: always_on
description: LifeMate credential, competition-data, process ownership and HPC safety boundaries.
---

# Biên an toàn

Đọc [root instructions](../../AGENTS.md). Không secrets trong chat/log/code/commit. Dataset/SDK/weights/internal source chỉ local authorized storage, không stage/push/archive/build context vô ý; repository private không mở quyền phân phối.

Validate paths và process/job ownership; không dừng job/process người khác. Không download/execute tùy ý, không bypass UAC/Slurm/site policy. Cài tools đúng phase từ nguồn/license hợp lệ, caches nặng trên E khi hỗ trợ; UAC/reboot/cost/destructive changes vẫn cần phối hợp.

HPC cần full skill/policy, account/scope/quota/allocation thực; shared read-only, không sudo hoặc MIG/partition changes. CUDA ML không cần tự đặt graphics-allocation gate của workload khác, nhưng vẫn phải chứng minh compatibility/resources.
