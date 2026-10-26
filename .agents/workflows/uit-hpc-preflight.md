# LifeMate UIT HPC preflight

1. Đọc [AGENTS.md](../../AGENTS.md), toàn bộ [HPC skill](../skills/run-uit-hpc/SKILL.md) và file local `.agents/skills/run-uit-hpc/references/uit-policy.md`. Thiếu → `BLOCKED_POLICY_UNAVAILABLE`.
2. Xác nhận issued account/VPN/target và operator-authorized workload/data transfer, quota/Datastore/own queue/resources hiện tại; không xin secret trong chat.
3. Lập metadata cho workload ML thật, chạy local checker; pass chỉ là declared metadata, không phải server evidence. Không sửa policy limits để pass.
4. Chỉ với authorization/allocation đúng mới probe trong Slurm; xác minh architecture/CUDA/backend/VRAM cho model, cache/venv/logs trên Datastore. Không install/test/train trên login hoặc SSH trực tiếp GPU node.
5. Giữ raw logs/job/config revisions/owned outputs. Thiếu account/quota/resource/model evidence thì blocked; không tự coi MIG là graphics requirement của LifeMate hoặc đảm bảo chạy được mọi ML model.
