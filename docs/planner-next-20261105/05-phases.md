# 05 — Lộ trình thực thi tuần tự theo hiện trạng 07/11

Bản này thay backlog 05/11: **5 phase, 11 task S/M**, theo skill `agent-skills:planning-and-task-breakdown`. Mỗi task có đầu vào, đầu ra, tối đa ba tiêu chí nghiệm thu và checkpoint. Kế hoạch nằm trong thư mục docs hiện hữu theo yêu cầu operator; **GitHub Issues là tracker**, không tạo thêm tasks/todo hoặc nhiều branch.

Task điều phối [#367](https://github.com/DungNguyen2203/lifemate/issues/367); toàn bộ thay đổi của phiên này trên **`codex/planner-improvements`**. Jobs #249/#359/#363/#364 vẫn do owner của chúng quản lý. Không sửa branch/main hoặc code chưa merge của người khác. Không spawn subagent. Chi tiết quyết định: [11](11-current-roadmap.md); hồ sơ release: [12](12-release-freeze.md).

```text
A. Hiện trạng + findings → B. Selection + queue scope
                               ↓
                     C. Thu kết quả đã có
                               ↓
              [chỉ bù phép đo thực sự còn thiếu]
                               ↓
                     D. Chọn + freeze
                               ↓
                     E. Qualification + release

Jobs hiện hữu tiếp tục trong lúc làm A/B; không chờ queue thắng để thu OPD.
Queue không đủ bằng chứng tới 10/11 12:00 → ON; vẫn đi D/E với incumbent.
```

Thời lượng dưới đây là công việc chủ động, không gồm queue/training. Không có lệnh Slurm tự dựng trong plan. Trước thao tác HPC đọc đầy đủ skill UIT/policy, kiểm quyền, quota, allocation và ≤3 jobs chung. Snapshot không thay preflight live.

## Phase A — Đồng bộ plan và xử lý Claude

### A1 — Đóng inventory hiện trạng

- **Owner / tracker:** Codex #367, tham chiếu #249/#359; S, 30–60 phút. Dependency: main đã đọc và quyền read-only; không cần GPU.
- **Files:** `11-current-roadmap.md`, local `outputs/planner_next/reconcile-20261107/summary.json`.
- **Việc:** đọc issue/metadata hiện hành; đối chiếu run ID với scheduler replacement; phân biệt completed/running/pending/held và official score. Thu config/submission/journal nhỏ về local, không đọc môi trường hoặc tải weights lớn chỉ để kiểm hash.
- **Nghiệm thu:** (1) candidate matrix có timestamp/nguồn; (2) hash, unique IDs, partial/lost và timing kiểm trên artifact đã có; (3) không chạy inference trùng.
- **Verification:** local script `python outputs/planner_next/reconcile-20261107/summarize.py`; kiểm 634 unique IDs và journal/submission trùng calls/hash; đối chiếu score với #249. Script là artifact local của phiên, không CLI mặc định trong clone khác.
- **Đã làm:** thu 9731/9911/9361, hash OPD7 khớp, kiểm scheduler 07/11 11:48. Score 66.33/65.40/65.37 là owner báo, không tái chấm.

### A2 — Reconcile findings, không làm lại audit đã có

- **Owner / tracker:** Codex #367, #365/#348; M, 1–2 giờ. Dependency: A1 và report Claude PR366.
- **Files:** README, `03-planner-design.md`, `09-feedback-response.md`, `11-current-roadmap.md`, `docs/STATE.md` (≤5 file trong lát này).
- **Việc:** ghi disposition F1–F10; cập nhật cờ thật `queue_turns`; giữ nguyên feedback08 và report Claude. Tái dùng audit #357/#361 có nhãn khác frame, không tính 3.3 sampled loss thành H_supported. Sửa sự thật hiện hành trong STATE, giữ lịch sử có ngày.
- **Nghiệm thu:** (1) từng finding có nhận/nhận phần/bác và lý do; (2) không biến format parity thành quality proof; (3) không còn chỉ thị xây lại flag đã merge hoặc chạy lại Compact/Program đã thua.
- **Verification:** truy code main92b7304 và issue cited; SHA08 không đổi; kiểm relative links và `git diff --check`.
- **Đầu ra:** plan sửa có provenance. Findings runtime chưa có bằng chứng vẫn mở, dù disposition đã viết.

**Checkpoint A:** reviewer của phiên tự đối chiếu nguồn, không tuyên bố independent review. #367 ghi cái đã xác minh/còn thiếu; không chờ hoặc tạo agent review ngoài quyền operator.

## Phase B — Khóa luật chọn và phạm vi queue

### B1 — Quy tắc chọn trước khi có score mới

- **Owner / tracker:** Codex #367, decision #348; S, ≤1 giờ. Dependency: A2.
- **Files:** `04-evaluation.md`, `11-current-roadmap.md`; cập nhật issue348.
- **Việc:** tách recipe screening, public ranking và qualification. Giữ public cao nhất hợp lệ theo quyết định04/11, không thêm +1.5/+2. Điểm bằng/thấp giữ incumbent; điểm cao nhỏ ghi uncertainty. R2 mở rộng đã duyệt không kéo theo mở rộng bf16 tự động.
- **Nghiệm thu:** (1) 65.40 và65.37 được mô tả bằng cùng luật; (2) không dùng train453 thay public selection; (3) quyền thực thi roadmap không bị diễn giải thành promoteOFF hoặc train kiến trúc mới.
- **Verification:** kiểm STATE§4/§5 và11§3 nhất quán; decision ghi chỉ thị operator hiện tại, không ghi operator đã chọn một ngưỡng số mới.
- **Rollback:** giữ OPD7/ON; không thay source/config runtime trong task docs.

### B2 — Đăng ký queue experiment theo công việc thực tế

- **Owner / tracker:** Codex #367 phối hợp #359; S, ≤1 giờ. Dependency: B1.
- **Files:** `03-planner-design.md`, `04-evaluation.md`, `06-hpc-release.md`.
- **Việc:** đánh dấu P1.1 cũ đã có PR360; tiếp nhận11118 thay vì submit bản sao. Ghi protocol deviation vì chưa stress/metadata. Giới hạn bổ sung của #367 tối đa2 slice-giờ; runtime của11118 tính riêng theo owner, không che ngân sách bằng tên phase.
- **Nghiệm thu:** (1) OFF chỉ đổi queue, whole-turn validation/retry/SDK giữ nguyên; (2) bỏ p95+0.5s gate trên32 nhưng giữ kiểm deadline/harms; (3) hạn10/11 12:00 và fallbackON rõ.
- **Verification:** so config actual11118 với9731 và diff source khi thu đủ; khác mỗi flag trong JSON chưa chứng minh toàn runtime giống nhau.
- **Dừng:** thiếu exact weights/config hoặc không còn slot/thời gian ⇒ chưa launch bổ sung; không tự hủy11118 đang chạy.

**Checkpoint B:** selection và scope được ghi trước score tiếp theo; #348 cập nhật để các owner thấy. Chưa promote candidate. Approval để triển khai roadmap từ operator hiện tại; các đổi locked contract ngoài phạm vi vẫn cần decision riêng.

## Phase C — Thu OPD và bù phép đo thiếu, tránh trùng

### C1 — Nhận pipeline hiện hữu theo event

**Cập nhật07/11:** phần kết quả queue đã nhận public11118 **66.02**, gắn đúng submissionSHA trong11/12; giữON66.33. C1 còn mở cho R2/R3; D2 đã có full current weight hashes, còn source/environment/package qualification. Các snapshot giờ cũ dưới đây là lịch sử.

- **Owner / tracker:** #249 quản lý OPD, #359 quản lý queue/ASR; Codex tổng hợp #367. S, 30–60 phút mỗi batch kết quả. Dependency: B; không phụ thuộc OFF thắng.
- **Files:** `11-current-roadmap.md`, local comparison summary (≤2).
- **Việc:** thu10751 (R2×7),10519 (R3×2) khi có;11118 queueOFF khi có. Chỉ lấy logs/config/artifact của đúng namespace;10745done hay10515dumpdone chưa phải quality result. #363/#364 chỉ nhận kết quả do owner công bố, không tiếp quản training.
- **Nghiệm thu:** (1) score có submissionSHA+source/config lineage; (2) đủ unique IDs, status/timing/partial; (3) candidate matrix không ghi score đoán và không có duplicate inference.
- **Verification:** lặp phép kiểm artifact A1 cho run mới; list jobs/issue trước khi xem có cần recovery. So R2/R3 hai seed với64.43 riêng, bản final với66.33 riêng.
- **Trạng thái07/11 13:40:**11118completed13:24:23, đã thu/audit final634unique,626ok/8step-limit,0lost/timeout, p95/max16.601/24.945s; chưa owner score.10747running,10748/49 và10516/17held;10751/10519dependency. C1 còn mở; không tựthảhold hoặcduplicatejob. D2/E1 tiếp tục trênincumbent.

### C2 — Đo queue exposure trực tiếp nếu còn cần

**SKIPPED_WITH_REASON — 07/11:**11118 public66.02≤66.33; áp stop/go11§4, không triển khai instrumentation để cứuOFF. Phạm vi bên dưới giữ làm bản đăng ký lịch sử, không là việc cần chạy cho final.

- **Owner / tracker:** #367, ghi scope cụ thể trước khi sửa code; M, 1–2 giờ cho một lát. Dependency: kết quả11118 đủ để thấy candidate còn đáng giữ; chưa có counter đáng tin từ owner.
- **Files:** `planner.py`, `worker.py`, `inference.py`, `tests/test_planner.py`, `tests/test_inference_one.py` (dự kiến≤5). Nếu propagation cần thêm file thì tách task kế tiếp trong cùng branch, không vượt scope lặng lẽ.
- **Việc:** per-sample generation/retry/multi-call/queue-emits/discarded-tail counters, trace version; reset ở boundary mẫu; không raw state/prompt mới. Chỉ dùng trace counters để đo exposure, không dùng benchmark <1s hoặc public output diff.
- **Nghiệm thu:** (1) fake backend xác nhận counter đúng và không đổi calls/SDK log; (2) timeout/partial/worker reset không trộn mẫu; (3) metadata không vào prompt và không tạo model call.
- **Verification:** TDD red→green; focused planner/inference/worker tests và full suite đúng project env. Thiếu torch/numpy phải ghi blocker môi trường hoặc sửa đúng scope, không skip để đạt pass.
- **Đầu ra:** code instrumentation + config/source pinned; chưa có GPU job trong task này. Không sửa CI/trainer tiện tay.
- **Có thể bỏ:** nếu11118 không giúp hoặc trễ cutoff thì giữON, không cần thêm instrumentation cho final.

### C3 — Một paired train probe có điều kiện

**SKIPPED_WITH_REASON — 07/11:**OFF không vượt incumbent; không launch pairedprobe hoặc publicrerun. Ngân sách bổ sung#367 đã dùng0slice-hour. Protocol bên dưới chưa được thực thi và không được ghi làpass.

- **Owner / tracker:** #367, coordination #249/#359; S để chuẩn bị và đọc kết quả; tổng GPU bổ sung≤2 slice-giờ. Dependency: C2pass, policy/quota/slot thật, candidate còn đáng đo.
- **Files:** local experiment manifest, A/B report và config diff (≤3).
- **Việc:** reuse runner hiện hữu; khóa tối đa32stress IDs train theo baseline trước B, rồi≤120randomoriginal IDs nếu exposure đủ. Một ToolEnv mỗi arm/sample/run; không clone/reset/replay để lựa call. A/B cùngallocation/backend, xen kẽ thứ tự; ghi overlap, source, hashes trước chạy.
- **Nghiệm thu:** (1) không timeout/contract regression mới, không mẫu>30s; (2) timing paired + counts>25s, partial, quality/harms được báo, thiếu coverage phải ghi incomplete; (3) không vượt cap hoặc chọn subset thuận lợi để promote.
- **Verification:** prediction freeze rồi train scoring; `training/compare_runs.py` dùng được khi mỗi base có một row. Nếu variants cần group base preprocessing+tests trước; không coi công cụ hiện có đã bootstrapgroup. A/A chỉ khi jitter ảnh hưởng kết luận và còn budget; không A/A thì báo uncertainty.
- **Dừng:** ít exposure, Δ≤0, harms/tail fail, thiếu quota/slot, hếtcap hoặc10/11 12:00 ⇒ ON. Không train để cứu OFF, không mở public rerun nhằm săn score.

**Checkpoint C:** một bảng candidate đủ cả gain/harms/uncertainty; mọi job mới nếu có phải có tên/ID trên issue và không duplicate. Bỏ C2/C3 với lý do là kết quả hợp lệ, không là giấy phép promoteOFF thiếu evidence.

## Phase D — So sánh, chọn và đóng băng

### D1 — Chọn finalist về chất lượng

- **Owner / tracker:** Codex #367 cùng owner#249; S, ≤1 giờ. Dependency: C1 hoặc cutoff13/11; C2/C3 chỉ liên quan nếu muốn OFF.
- **Files:** `11-current-roadmap.md`, `docs/STATE.md` (≤2).
- **Việc:** áp dụng B1, không đổi tiêu chí sau score. Nếu chưa có ứng viên hợp lệ cao hơn, giữ66.33. Không ghépR2/R3+OFF khi chỉ có bằng chứng cho từng thay đổi riêng; chọn một config đã xác nhận aggregate.
- **Nghiệm thu:** (1) selected/fallback rõ và không lẫn train/proxy/public; (2) config freeze trước xác nhậnpublic, không label/tune percase; (3) chưa có score không ghi thắng.
- **Verification:** truy score→submissionSHA→runmanifest; kiểm quota/quyền nếu cần submission mới. Thời gian khác run không là bằng chứng speedup recipe.
- **Đã chốt hiện tại:** OPD7/ON vẫn incumbent; đây chưa là quyết định cuối sau các jobs pending.

### D2 — Freeze có thể tái lập

- **Owner / tracker:** #367/#211; M, 1–2 giờ chuẩn bị, hashbulk phụ thuộc nơi tính hợp lệ. Dependency: D1; chuẩn bị ngay bộ incumbent để không chờ candidate.
- **Files:** `12-release-freeze.md`, local source/config/weights manifest, local checksum report (≤3).
- **Việc:** ghi receipt source/dirty lịch sử nếu owner còn; theo acceptance#348 đã duyệt07/11, hoàn thiện provenance bộ release mới pin source8249bef + hai config overlays, SDK đúng split, dependency binary lock và toàn bộ weights/tokenizer/config hashes, giữ constituent lineage. Receipt9731 chưa phục hồi vẫn ghi rõ; không phải điều kiện phải tìm được trước khi đi theo tuyến release mới đã duyệt. Tái dùng manifest có sẵn nếu khớp; không hash8GB trên login. Bản release config được copy/sửa path/note rồi hash riêng, giữ nguyên config lịch sử.
- **Nghiệm thu:** (1) phân biệt source run9731 và source release mới đã pin; (2) toàn bộ hashes weights/tokenizer/dependencies thật, không placeholder; (3) candidate và fallback không ghi đè nhau, score chỉ gắn đúng artifact có bằng chứng; (4) bộ release mới phải qualification riêng theo13, không gọi là historical reproduction hoặc tự kế thừa66.33.
- **Verification:** `model_audit --help`, tool audit hiện hữu trên artifact cuối trong môi trường được phép; so checksum manifest khi đóng gói. Filemode read-only/size không thay checksum.
- **Trạng thái:** [12](12-release-freeze.md#6-bằng-chứng-thu-thêm-trong-phiên-thực-thi) có code/SDK digest tái tạo fingerprint9731, tokenizer hashes và ASR checksum lịch sử audit7774; config release đã kiểm CPU loader options. [13](13-qualification-inputs.md) bổ sung sourcebundle mới pin8249bef+overlay,32wheelhashes/58versionpins và payloadhash cụ thể. Đã hoàn tất CPU audit local theo quyền tải/xóa operator cấp: full wise9730 hash, current ASR hash khớp audit7774, 11 metadata hashes và actual parameter counts; receipt trong13. Đã xóa đúng hai weights local sau kiểm receipt. Không cần CPU allocation cho phép đo đã làm này; 0 job HPC. Acceptance#348 đã được operator duyệt có điều kiện: receipt lịch sử còn thiếu được ghi thành khoảng trống bằng chứng, thay bằng provenance và qualification của bộ release mới. Complete binary lock, packaged audit và qualification vẫn còn thiếu; giữ FREEZE_INCOMPLETE.

**Checkpoint D — 15/11 12:00:** release owner nhận đủ manifest hoặc danh sách blocker cụ thể; thiếu proof không gọifrozen. Không đợi research tới giờ build. Trễ13/11 chọn incumbent đểqualification.

## Phase E — Kiểm điều kiện thi, đóng gói, rollback

### E1 — Qualification trước build

- **Owner / tracker:** #211, Codex chuẩn bị#367; M, 1–2 giờ hồ sơ. Dependency: D2 cho chứng nhận cuối; có thể chuẩn bị checklist từD1.
- **Files:** `12-release-freeze.md`, local param/timing/contract report (≤4).
- **Việc:** xác nhận contract BTC hiện hành, hardware/driver, entrypoint/mount, cách tính load/warmup; kiểmLLM<5B/tổng<6B/context≤16384/offline/SDK; dùng artifact thực đúng manifest.
- **Nghiệm thu:** (1) params/license/context có bằng chứngartifact; (2) timing≤30s/mẫu theo harness/hardwareBTC hoặcA30_NOT_VERIFIED; (3) full suite/môi trường và data boundary không bị lờ đi đểrelease.
- **Verification:** audit existingtool, timing quantiles/max/partial và [nguồn BTC đã kiểm](14-official-contract-20261107.md). Entrypoint/mount/notebook/timing/training reproduction đã rõ; chuẩn bị packaging được tiếp tục. Operator đã yêu cầu bỏ gate xác nhận A30/RTX5090; ghi hardware thực tế khi đo, cả hai hiện chưa qualification. Base CUDA13.2 đáp ứng cả trang4 và7; CPU smoke không chứng nhận GPU.
- **Dừng:** không có qualification cho cảcandidate/fallback ⇒ NOT_READY và báo đúng blocker, không bịa số hoặc hạ gate.

### E2 — Build16/11 và rollback whole-run

- **Owner / tracker:** #211; M, buildtime theo môi trường. Dependency: E1, quyền release/contract thực tế.
- **Files:** ≤5 file release/config/checklist trong scope#211; thay behavior phải thànhtask riêng cùng branch.
- **Việc:** chỉ build **16/11** theo operator; source/weights/config thực trong imagekhớpmanifest. Chạyoffline contract smoke và GPU timing đúng harness; lưu SHAimage/export/mô tả SLM. Khôngupload ngầm.
- **Nghiệm thu:** (1) image chứađúng model, không download runtime; (2) outputđủ IDs/log/hashthật, timingđúng contract; (3) fallback đã qualification và lệnh whole-run rollback rõ, artifactkhông ghi đè.
- **Verification:** Docker network none, model audit trong image, tests release, checksum; chỉupload theo quyền/quota vàghi kết quảthật.
- **Rollback:** chọnOPD7/ON từ đầu run nếucandidatefail; imagesoup5cũ làphươngánkhác cần qualification, không gắn nhãn66.33. Khôngđổiweights/theo ID hoặcresetmẫu sau write.

**Checkpoint E:** mục tiêu nội bộ16/11 18:00; hạnBTC phải kiểmportal. Chỉđóngissue đã hoàn thành, đểmởviệccòn chờ; lưunegative/missing results. Saufinal mớiquaylạiresearch 90 bằngdecisionmới, không train/tuneprivate.

## Mapping backlog cũ để tránh thực thi trùng

| Task cũ | Xử lý hiện tại |
|---|---|
| P0.1/P0.2 | Tái dùng#357/#361; A1/A2ghi coverage/khácprotocol; không viết auditmới từ đầu |
| P1.1 | ĐãmergePR360; không làm lại |
| P1.2/P1.3 | C2/C3 đã bỏ có lý do:11118 public66.02≤66.33; giữON |
| P2.1–P2.3 | B2/C1/C3, bỏ p95+0.5, ghi deviation11118; cutoffgiữ nguyên |
| P3.1/P3.2 | C1 nhậnpipeline#249đangchạy; không tự launch thêm seed |
| P3.3/P4.1/P4.2 | D1/D2/E1/E2 với freeze incomplete và qualification thật |
| P5 | Lưu kết luận tại11; nghiên cứu 90 ngoài critical path final |
