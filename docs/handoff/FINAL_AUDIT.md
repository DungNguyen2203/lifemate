# Audit cuối — quyền công cụ, Docker và routing `.agents`

**Audit lịch sử, trước adaptation `.agents` và yêu cầu batch P00–P05.** Nội dung dưới giữ snapshot cũ, không phải routing/điểm dừng hiện tại. Xem [AGENTS_ADAPTATION.md](AGENTS_ADAPTATION.md) và [prompt hiện hành](PROMPT_NEXT_SESSION.md).

**Ngày:** 26/10/2026. Baseline trước thay đổi: `30bf860707056365d0f288c3eb3e203e3239985c`.

## Kết luận có giới hạn

**Bộ handoff đã bổ sung quyền cài tools và routing server trường; chưa phải môi trường Docker/HPC READY.** Tiếp tục đúng P00, không gộp cài tool/train vào cùng phase. Local tools và server preflight có phase riêng P01.a/P01.b.

### Đã sửa ở tầng hướng dẫn

- Có `AGENTS.md` root để các rule/role local không trỏ tới entry point thiếu.
- Có [AUTHORIZATION.md](AUTHORIZATION.md): cài dependency cần thiết được phép; Docker application/data nặng trên E theo hỗ trợ installer, giữ điều kiện UAC/reboot/license/chi phí/quota.
- Prompt/context/tracker/scope/roadmap đồng bộ quyền mới; **34 phase/subphase** riêng, tất cả vẫn pending.
- Phân biệt ML trên MIG với CARLA renderer blocker. Không sửa `policy.json`, checker hoặc source `.agents` để bypass.
- Không tự publish bundle policy nội bộ, dataset hoặc file untracked của người dùng.

## Các phép kiểm đã chạy

| Kiểm tra | Evidence / kết quả |
|---|---|
| Project tests | `python -m unittest discover -s tests -t .`: **42/42 pass** trong virtualenv local. |
| Metadata policy checker | **17 case local pass**: ML metadata hợp lệ, CARLA renderer trên cả 3 MIG profile bị chặn, login compute/no allocation/oversized resource/quota/queue/shared storage/fake GPU mode bị chặn, CLI denial exit2. |
| Imported source integrity | **58 file** trong `.agents` được hash và không đổi trong read-only audit; local hashes ở ignored outputs. |
| Required policy paths | Canonical skill, policy, transcript, policy.json, checker có thật; root AGENTS nay có. |
| Docs/phase consistency | Links của docs mới, fences/Python snippets và phase headings/map/tracker được kiểm. |
| Data boundary | `dataset/` được ignore, không có file dataset hoặc `.agents` import được Git theo dõi; source/tests/pyproject/workflow không thay đổi. |
| Docker detection | Không có CLI trên PATH; không thấy Desktop tại per-user LocalAppData, mặc định Program Files và các vị trí E đã kiểm. Không cài trong phiên này. |
| WSL | `wsl --version`: **2.6.3.0**, kernel **6.6.87.2-1**; status default2. Shell không elevated. Không chứng minh Docker daemon, virtualization và data-root trên E. |

Audit JSON và bundle hashes: `outputs/final-handoff-audit/` (ignored, không commit raw bundle). Đã đối chiếu **7 SHA-256 portable files** (source transcript và sáu ảnh), khớp source metadata; original DOCX ngoài repo không được tái đọc hoặc tuyên bố xác minh lại. Kiểm integrity không thay thế việc quản trị trường xác nhận policy hiện hành.

**Metadata checker cases là fixtures tự tạo**, không phải job ID/account/quota/VRAM live. Không có SSH, VPN login, Slurm submission, GPU compute, installer, model download, training hoặc Docker build/run trong audit này. Không có fresh-agent pressure test hoặc xác nhận harness auto-discovery/independent review.

## Cảnh báo còn lại ở bundle được copy

Có **5 relative links archive cũ không tồn tại** trong checkout:

- 4 links trong `.agents/README.md` tới `docs/agent-archive/20261005_214213/...`.
- 1 link trong `.agents/docs/agent-team-roster.md` tới `docs/agent-archive`.

Các lời mô tả Pi cũ, `*.md` ignore và archive migration trong README import là lịch sử project CARLA, không phải trạng thái LifeMate. Không tạo archive giả, không xóa/sửa import của người dùng để làm audit xanh. Canonical HPC skill/policy/checker hiện có, nhưng nếu cần phục hồi archive hoặc kiểm loader thật, phải có nguồn/quyền phù hợp và một phase riêng.

`.agents/` và tài liệu phân tích đề bài do người dùng thêm vẫn được giữ local/untracked. Root routing yêu cầu clone thiếu policy phải dừng HPC, không tự bỏ qua vì không có file. Chỉ phân phối source material của trường qua kênh được phép.

## Việc còn cần trước thực thi thật

1. **P00:** `.dockerignore`/`.env.example` và local data/build guard còn phải làm; dataset ở root mới không tự làm phase này complete.
2. **P01/P01.a:** Inventory/prerequisites, chọn đúng Docker installer/mode hỗ trợ E; phối hợp UAC/reboot nếu cần; xác minh data-root/daemon/container smoke thật sau cài. Không mặc định máy đã READY chỉ vì WSL version đủ.
3. **P01.b:** Xác nhận issued account, đúng target/VPN, quyền dữ liệu, quota/queue/Datastore và workload/Slurm allocation trước install/test/train trên trường. Không cần gửi passwords vào chat.
4. **GitHub CI:** Billing blocker quan sát ở lần trước chưa được xử lý trong phiên này; local tests pass không phải hosted CI pass.
5. **ML/scorer/Docker submission:** Model/backend, evaluator chuẩn và contract nộp BTC vẫn là gates riêng. Không tự mở thêm quyền paid service, root/sudo, public upload, reset data hoặc force-push.

Xem [prompt tiếp tục](PROMPT_NEXT_SESSION.md), [tracker](PHASE_STATUS.md) và [roadmap](../superpowers/plans/2026-10-26-lifemate-end-to-end-phases.md).
