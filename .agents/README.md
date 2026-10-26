# Cấu hình agent cho LifeMate

Entry point: [AGENTS.md](../AGENTS.md). Bộ này hướng dẫn dự án Python audio/history → ASR → LLM tool-calling → SDK → submission/Docker. Không cài subagent hoặc tự cấp quyền delegation.

## Routing đang dùng

- [LifeMate project](skills/lifemate-project/SKILL.md): context, tracker và phạm vi session.
- [UIT HPC](skills/run-uit-hpc/SKILL.md): planning/commands/install/train trên server trường.
- Tám skill hỗ trợ: `agent-engineering`, `code-review-4eyes`, `consulting`, `debugging`, `docs-seeker`, `documentation`, `problem-solving`, `soft-skills`.
- [Roles](agents), [roster](docs/agent-team-roster.md), [rules](rules), [workflows](workflows). Tổng **10 skill**; Markdown roles không phải native tools.

Trước HPC phải đọc **toàn bộ** skill `run-uit-hpc` và file local `.agents/skills/run-uit-hpc/references/uit-policy.md`. Thiếu file → `BLOCKED_POLICY_UNAVAILABLE`. Slurm-only compute/install/tests/train, Datastore bulk storage, quotas/queue/resources thật và shared read-only vẫn bắt buộc. MIG không tự động chặn CUDA ML; cũng không chứng minh model fit hoặc có allocation.

## Git và nguồn nội bộ

Instruction/source/template đã review có thể được chia sẻ theo quyền repo. Thư mục `skills/run-uit-hpc/references/` chứa policy, transcript, metadata và ảnh nguồn của trường được giữ local, Git-ignore; **không tự push**, kể cả repository private. Clone khác phải nhận bản policy qua kênh nội bộ hợp lệ trước công việc HPC. Dataset/SDK/weights/secrets/outputs cũng không được track hoặc gửi kèm archive/build context.

Ledger project cũ, record consolidation và các log/helper verification phụ thuộc archive không có đã được đưa ra ngoài active root, giữ recoverable backup local. Xem [báo cáo adaptation](../docs/handoff/AGENTS_ADAPTATION.md); không có archive link giả hoặc claim kiểm chứng từ repository khác.

## Kiểm tra local

Từ root, không cần server:

```text
python -m unittest discover -s tests -t . -v
python .agents/skills/run-uit-hpc/scripts/check_plan.py .agents/skills/run-uit-hpc/assets/gpu-probe-plan.json
```

Checker cần các reference local đầy đủ. Nếu có pytest trong môi trường test:

```text
python -m pytest .agents/scripts/hpc_tests/test_hpc_policy.py -q
```

Metadata mẫu chỉ kiểm logic checker. Pass không chứng minh live HPC access, quota/allocation, discovery hoặc model compliance. Báo cáo nêu riêng link/frontmatter/hash checks, project tests và checker cases thực chạy; không gọi self-review là independent review.

Không suy rằng harness tự load mọi file `.agents/rules` hoặc role. Đọc root instructions và skill liên quan theo cơ chế runtime hiện có; nếu cần xác minh discovery phải kiểm riêng, không dựa trên log Pi/version của bundle cũ. Không thay global skills/trust settings chỉ để làm local checks pass.

## Handoff hiện tại

[PROMPT_NEXT_SESSION.md](../docs/handoff/PROMPT_NEXT_SESSION.md) giao batch **P00 → P01 → P01.a → P01.b → P02 → P03 → P04 → P05**. Mỗi phase vẫn có plan, test, report và gate riêng; tiếp tục khi gate đạt, dừng tại P05 hoặc blocker thật. Không chạy implementation P00–P05 chỉ vì đang sửa hướng dẫn.
