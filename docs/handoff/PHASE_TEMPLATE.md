# Template plan/report/handoff cho một phase

Tài liệu này là template, không phải phase đã hoàn thành. Giữ report/plan nhỏ theo đúng một đầu ra chính. Thông tin máy cá nhân/artifacts chứa dữ liệu hạn chế đặt trong ignored outputs, không tự đưa vào Git.

## A. Plan trước khi code

Tạo `docs/superpowers/plans/YYYY-MM-DD-lifemate-Pxx.md` theo skill writing-plans, gồm:

- **Phase:** Pxx, tên một đầu ra chính.
- **Status:** planned; cần user decision nào trước implementation.
- **Scope/spec:** phase trong roadmap + quyết định model/API đã được xác minh.
- **Không làm:** liệt kê các phase bên cạnh không được kéo vào.
- **Dependencies:** report/commit/artifact nào phải có thật, source nào phải đọc. Đọc root AGENTS.md/AUTHORIZATION.md; với HPC đọc full canonical skill/policy trước commands.
- **Files:** tên file tạo/sửa/test chính xác; một writer mỗi file/workspace.
- **Interfaces:** tên/signature/types đầu vào/đầu ra cho phase sau, giá trị config đã chốt.
- **Tests:** tên testcase và assertions cụ thể, kể cả failure/boundary cases; fixture tự tạo không chứa dữ liệu BTC.
- **Integration gate:** câu lệnh thực và output được coi đạt; phần nào cần GPU/SDK/model/Docker thật.
- **Evidence:** local artifacts ignored, không secrets/raw labels vào public logs. Tool installs phải ghi source/version/application/data/cache paths (local ưu tiên E); HPC cần actual Slurm/account/quota/storage evidence, metadata checker không thay thực tế.
- **TDD steps:** write failing test → run/confirm RED → minimal implementation → GREEN full suite → review/commit. Config/research phase dùng evidence thích hợp, không tạo test chỉ kiểm một câu văn có tồn tại.
- **Continuation boundary:** cuối phase tạo report/cập nhật tracker. Ngoài batch được operator giao thì tạo prompt phase kế rồi dừng. Trong batch P00–P05 hiện hành, sau gate đạt tự tiếp tục checkpoint kế tiếp, dừng sau P05 hoặc blocker/quyền cần phối hợp. Không gộp các plan/report thành một phase.

Nếu còn model/backend/entrypoint chưa rõ, chốt ở phase quyết định tương ứng; không để builder đoán interface rồi báo kế hoạch đã đủ để execute toàn dự án.

## B. Report sau phase

Có thể lưu `docs/handoff/reports/Pxx.md` với tóm tắt sạch, artifact chi tiết ở `outputs/phase_reports/Pxx/` ignored.

```markdown
# Pxx — <tên>

## Status
complete | in-progress | blocked | skipped-with-reason

## Deliverable và evidence
- Yêu cầu 1 → file/commit/test/artifact thực.
- Dependency còn thiếu → chưa được tuyên bố đạt.

## Trạng thái Git
- Branch/commit(s): ...
- Working tree còn thay đổi gì/thuộc ai: ...
- Push/PR: chưa làm | URL/SHA đã kiểm chứng.

## Kiểm thử
- Command: ...
- Result: ... tests pass/fail/skip, exit code.
- RED observed cho chức năng mới: ...
- Integration/model/GPU/container đã chạy thật: ...
- Chưa kiểm tra: ...

## Dữ liệu và tài nguyên
- Root/release đã quan sát (không đoán đã chuyển): ...
- Model/tokenizer/SDK/config revisions và fingerprints nếu liên quan: ...
- Tools đã cài/source/version và actual install/data/cache paths; reboot/UAC còn cần: ...
- Với HPC: full policy loaded, target/account scope, allocation/job ID, quota/queue/Datastore evidence; chưa biết thì blocked, không dùng synthetic IDs: ...
- Restricted outputs: đường dẫn local, không đính kèm payload vào Git.
- Xác nhận không có dataset/SDK/weights/secrets được tracked/staged.

## Quyết định và hạn chế
- Quyết định nào, vì sao, ảnh hưởng nếu sai: ...
- Blocker/external dependency: ...
- Không coi proxy metric, mock integration hoặc code tồn tại là evidence runtime thật.

## Next
- Phase kế tiếp: Pyy; điều kiện để bắt đầu: ...
- Trong batch đã được giao: tiếp tục | dừng tại checkpoint/blocker ...
- Batch còn lại nếu gián đoạn: ...; không lặp phase đã complete có evidence.
- Prompt bàn giao khi dừng: đường dẫn/copy block.
```

Chỉ ghi `complete` khi mỗi explicit requirement đã map được evidence và không còn required work. `skipped-with-reason` chỉ dùng phase optional theo quyết định được ghi rõ, không biến thành implemented.

## C. Prompt tiếp tục tối thiểu

```text
Tiếp tục LifeMate tại <workspace thực>. Đọc docs/handoff/CONTEXT.md,
PHASE_STATUS.md, scope/roadmap và report Pxx trước khi thao tác.
Session trước đã làm <deliverable>, commit <SHA>, tests <command/result>.
Chưa làm <limitations>; artifacts local ignored tại <paths>.

Session này CHỈ làm Pyy: <một đầu ra>.
Dependencies: <files/commits/model/config/source đã xác minh>.
Files/API/tests: <tham chiếu phase plan cụ thể>.
Không làm: <các phase khác>.
Luật dữ liệu/ToolEnv/offline/parameters/time vẫn giữ nguyên.
Xác minh Git/data root hiện tại, không reset dữ liệu/công việc người khác.

Thực hiện đúng phạm vi, TDD khi code; báo artifact/test thực, không bịa kết quả.
Nếu blocked, ghi dependency và hỏi đúng phần thiếu, không tự đi phase khác.
Cuối phase cập nhật report/tracker. Prompt này mặc định một phase rồi dừng;
nếu operator đã giao batch cụ thể thì dùng phạm vi/điểm dừng của batch,
giữ gate/report riêng từng phase. Batch hiện hành nằm ở PROMPT_NEXT_SESSION.md.
```

## D. Tracker

Cập nhật một hàng tương ứng trong [PHASE_STATUS.md](PHASE_STATUS.md), không chỉnh hàng khác thành complete và không xóa lịch sử report. Ghi baseline SHA trước phase + commit implementation sau phase; không cần tự chèn hash của chính commit docs hiện tại vào file đó.
