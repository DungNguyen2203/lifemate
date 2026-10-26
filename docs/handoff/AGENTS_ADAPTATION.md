# Adaptation `.agents` cho LifeMate và handoff P00–P05

**Ngày:** 26/10/2026. Baseline: `bd4f0774dd5cdd213d834130a8ead9b039e4d0a3`.

## Phạm vi

Theo yêu cầu người dùng: sửa trực tiếp các đường dẫn/hướng dẫn project cũ trong `.agents`, và đổi prompt session mới từ chỉ P00 thành batch P00–P05. Đây là việc chuẩn bị hướng dẫn, **không thực hiện P00–P05**, không cài Docker/model hoặc truy cập HPC.

Chọn rename canonical skill và sửa tất cả active references thay vì giữ alias mâu thuẫn; không viết lại institutional policy/checker để “hợp ML”. Phần ledger chuyên project cũ và helper/log phụ thuộc archive thiếu được retire recoverable, không giữ trong active discovery hoặc tạo archive giả.

## Checklist thực hiện

- [x] Kiểm Git, read root/handoff và nội dung import liên quan.
- [x] Backup **60 file** của `.agents`, SHA-256 từng file khớp bản gốc trước sửa, gồm cả hai bytecode cache local đã có.
- [x] Baseline structural audit quan sát **32 finding**: canonical routes mới thiếu, routing project cũ còn active và **5 broken archive links**.
- [x] Rename/sửa routing, skills, rules, roles và workflows cho LifeMate.
- [x] Đồng bộ prompt/context/authorization/tracker/template/README/scope/roadmap về batch mới; tất cả 34 phase/subphase vẫn pending.
- [x] Verification sau thay đổi: project tests, metadata checker, links/frontmatter/routing, policy/provenance hashes và data guards.
- [x] Self-review final diff/staging: **48 named source/docs/template files**, không raw references/data/artifacts hoặc file phân tích của người dùng. Không gọi self-review là independent review.

## Thay đổi chính

| Trước | Hiện tại |
|---|---|
| `run-carla-uit-hpc` | `run-uit-hpc`: canonical gate cho LifeMate ASR/LLM trên UIT HPC. |
| `crfp-project` + ledger CLI | `lifemate-project`: đọc root/context/phase reports, không chạy ledger project khác. Ledger cũ giữ trong backup local ngoài `.agents`. |
| `carla-hpc-required.md` | `uit-hpc-required.md`. |
| `carla-hpc-preflight.md` | `uit-hpc-preflight.md`. |
| Support skills/roles thiên simulator | Tám support skills, bảy roles, rules và review workflow theo data/audio/model/tool/SDK/deployment. Tổng 10 active skills. |
| README import claim Pi discovery/ignore/archive | README LifeMate, không kế thừa claim kiểm chứng từ repository khác; links archive thiếu đã bỏ khỏi active root. |
| Prompt mặc định chỉ P00 | **P00 → P01 → P01.a → P01.b → P02 → P03 → P04 → P05**; gates/reports riêng, tự tiếp tục sau gate đạt, dừng ở P05/handoff P06 hoặc blocker thật. |

P01.a/P01.b là hai checkpoint con đã có trong roadmap, không đổi numbering. P05 vẫn chỉ ASR adapter thật cho một WAV, không phải hoàn thành toàn bộ solution. UAC/reboot/license/cost, HPC account/quota/allocation/data permission vẫn cần điều kiện thật.

## Giữ nguyên policy và dữ liệu

- `run-uit-hpc/references/` cùng checker được chuyển nguyên nội dung; ceilings, fail-closed logic và institutional source không bị sửa. Chỉ skill hướng dẫn, comments template và path test được adaptation.
- Policy còn section renderer/source path lịch sử để bảo toàn provenance. Đây **không phải routing active hoặc runtime dependency LifeMate**; không dùng nó tự chặn mọi CUDA ML. Negative checker tests vẫn giữ tên/operation renderer để bảo đảm không mất guard cũ.
- `.gitignore` bổ sung đúng thư mục references nội bộ. Chỉ source/instructions/templates đã review được chia sẻ; không stage raw policy/transcript/images, dataset/SDK/models/secrets.
- Tài liệu phân tích untracked của người dùng giữ nguyên; không sửa source/tests core, không đọc/copy/parse dataset environment, không login/train/server execution.

## Backup và khôi phục local

Backup local, **ignored và không đi kèm Git**:

```text
outputs/agents-adaptation-20261026_230206/
  original-agents/         # toàn bộ 60 file trước sửa
  checksums-before.json    # SHA-256 originals
  baseline-red.json        # findings trước adaptation
  retired/                # ledger, consolidation record, old verification/logs
```

Chỉ khôi phục file cần thiết sau khi kiểm diff/hash. Không copy nguyên backup trở lại `.agents` đang active hoặc archive/push toàn repo. Một clone mới không được giả là có backup/archive này hoặc reference policy nội bộ; cấp policy qua kênh được phép, thiếu thì `BLOCKED_POLICY_UNAVAILABLE`.

## Verification

| Kiểm tra đã chạy mới | Kết quả |
|---|---|
| `python -m unittest discover -s tests -t . -v` | **42/42 pass**, exit 0, 2.328s; log `project-tests.txt`. |
| Local `verify_adaptation.py` trong backup directory | **Pass**, exit 0; `audit-after.json`, không SSH/GPU/network. |
| `py -3.10 -m pytest .agents/scripts/hpc_tests/test_hpc_policy.py -q` | **36/36 pass**, exit 0, 0.58s; dùng Python 3.10.11/pytest đã có, không cài mới. Temp/cache được chỉ định dưới ignored backup trên E; log `hpc-pytest-python310.txt`. |
| Checker metadata/CLI | **26 case pass** (một số case nhóm nhiều assertions): ML được phép theo metadata, renderer trên cả 3 MIG bị chặn, login/no allocation/resource/quota/queue/shared/typed-input/invalid JSON bị chặn. Missing private policy/malformed policy fail-closed; queue 50th boundary hợp lệ. |
| Structural docs audit | **10 skill**, 31 active Markdown + 12 shared docs; **113 local links/anchors**, không link hỏng; frontmatter/name/description/fences/Python snippets hợp lệ; không legacy routing trong active `.agents` Markdown. |
| Integrity | **60 backup files** khớp SHA-256; **10 institutional reference files + checker** giữ nguyên nội dung; **7 portable source hashes** khớp metadata. Không tái đọc original DOCX. |
| Phase/scope | Roadmap headings/map/tracker khớp **34 pending**, batch P00–P05 gồm 8 checkpoints được đồng bộ; P05 cần model smoke thật, sau đó dừng/handoff P06. |
| Git/data boundary | References/outputs/dataset được ignore; không restricted path tracked; core source/tests/pyproject/workflow không đổi; `git diff --check` pass. |

Các artifacts/script audit trong backup directory là local-only. Virtualenv dự án Python 3.12 chưa có pytest; full HPC pytest suite được chạy bằng Python 3.10/pytest **đã tồn tại** trên máy, không thay/cài package global. Project unittest vẫn dùng `.venv`. 26 cases stdlib riêng không bị tính thành 26 pytest tests. Không cài mới Docker, model hoặc test dependency trong adaptation.

Static link/frontmatter/routing checks không thay thế fresh-agent pressure tests, runtime discovery hoặc hành vi model. Không có delegation được cấp nên không spawn subagents/independent reviewers. Không claim model compliance hoặc HPC readiness từ Markdown và metadata fixtures.

## Review và publication

Self-review đối chiếu hai yêu cầu: active routing đã chuyển sang LifeMate, prompt bao phủ đủ tám checkpoint P00–P05 và điểm dừng P06 rõ. Không còn archive dependency giả, không sửa checker/site limits, không đánh dấu phase implementation complete. Limitation được giữ rõ: chưa chứng minh harness discovery/model obedience và chưa có live HPC account/allocation.

Chỉ commit/push 48 file đã review vào repository hiện có theo quyền được cấp; Git log/remote receipt là evidence SHA, không tự chèn hash của chính commit docs vào file này. Raw references, backup và user analysis document không nằm trong danh sách stage. CI billing blocker lịch sử chưa được coi là đã sửa.

## Bàn giao

Copy [PROMPT_NEXT_SESSION.md](PROMPT_NEXT_SESSION.md) vào session mới. Bắt đầu P00 sau khi xác minh trạng thái thật, nghiệm thu từng checkpoint rồi tiếp tục trong batch, không dừng tự động sau P00. Không có phase nào được đánh dấu complete chỉ vì adaptation này.
