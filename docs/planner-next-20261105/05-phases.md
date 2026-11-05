# 05 — Phase và task thực thi sau feedback

**15 task S/M, sáu phase; không triển khai code trong phiên sửa plan.** Theo skill planning-and-task-breakdown: mỗi task một lát kiểm được, ≤5 file, ≤3 tiêu chí nghiệm thu, dependency và checkpoint rõ. Thời lượng dưới đây là ước tính công việc chủ động, không gồm chờ HPC.

GitHub Issues là nguồn trạng thái. Task research này là [#352](https://github.com/DungNguyen2203/lifemate/issues/352); OPD đang ở [#249](https://github.com/DungNguyen2203/lifemate/issues/249), release ở [#211](https://github.com/DungNguyen2203/lifemate/issues/211). Khi bắt đầu task mới mới tạo issue template task, copy scope/AC/verification/dependencies dưới đây và gắn job ID. Chưa tạo15 issue “đang làm” từ backlog chưa được duyệt.

## 1. Đồ thị phụ thuộc và nhánh có thể bỏ

```text
#249 OPD2 đang chạy -> kết quả2 seed -> [thắng?] 7 seed / OPD3 -> P3 -> P4 final
                              ^                                ^
P0 post-OPD audit -> P1 queue implementation -> P2 A/B -> [candidate?]
                           không được làm chậm đường OPD

P2 fail / thiếu slot / tới10-11 chưa đủ -> queue ON -> P3/P4 vẫn đi tiếp
P4 -> P5 lưu kết quả / research tương lai, không thay artifact thi đã freeze
```

Thực thi từng task theo dependency; nhóm OPD hiện hữu tiếp tục ở issue riêng. CPU audit có thể diễn ra khi GPU đang chạy, không đòi thêm worker/job. User đã yêu cầu không tự spawn agent; reviewer ở checkpoint là người/phiên review do operator chỉ định.

Các lệnh dưới đây hoặc đã tồn tại, hoặc ghi rõ **CLI dự kiến sau khi triển khai**. Không chạy lệnh training/Slurm từ plan này khi chưa kiểm policy/quyền/queue. Artifact chẩn đoán dưới `outputs/` là local/ignored, chỉ đưa summary đã lọc vào docs/issue.

## 2. P0 — Dữ kiện sau OPD, 0 GPU

### P0.1 — Audit inventory và mẫu post-OPD

**Mục đích:** trên trace đã có, biết model nào tạo dữ liệu, frame nào có thể audit; khóa sample trước khi phân loại lỗi. Manifest chỉ bổ sung trường thiếu vào#249, không tách phase mới.

- **Scope:** S,1–2h; phụ thuộc artifact OPD7/rollout sẵn có, không chờ train round2 nếu chưa xong. Owner: người nhận task audit.
- **Files:** `outputs/planner_next/post_opd/inventory.json`, `outputs/planner_next/post_opd/sample_ids.json` (local); không sửa source.
- **Nghiệm thu:** (1) checkpoint/config/sampling frame và thiếu dữ kiện được ghi; (2) ≤120 original base IDs ngẫu nhiên +≤40 targeted riêng, seed/hash cố định; (3) original/synth/teacher-solved và coverage được tách.
- **Kiểm tra:** đối chiếu config thực với01/08; local SHA256; count unique base ID; xác nhận không có public/private IDs/nhãn trong tập annotation. Không gọi frame teacher-solved là toàn1545.
- **Đầu ra:** inventory và sampling manifest; issue ghi thiếu trace nào, không upload raw hạ tầng.
- **Dừng:** không xác định được checkpoint/frame ⇒ chỉ báo thiếu bằng chứng; không lấy taxonomy trước OPD lấp vào.

### P0.2 — Phân rã loss và evidence trước lỗi

**Mục đích:** tạo report loss post-OPD theo04; định lượng phần có cơ sở nghiên cứu và queue exposure có xác minh.

- **Scope:** M,1–2h cho lát đầu; phụ thuộc P0.1. Nếu annotation chưa đủ trong phiên thì ghi partial, không tuyên bố đủ120.
- **Files:** `training/audit_post_opd.py` (mới dự kiến), `tests/test_audit_post_opd.py`, local `annotations.jsonl`, local `report.json`; tối đa4.
- **Nghiệm thu:** (1) mỗi base ID chỉ tính một loss budget, có first-error + prefix evidence; (2) confirmed/unknown queue và supported/uncertain loss tách riêng; (3) ≥20 ca được review lại hoặc report ghi chưa qua review, không tự coi đã độc lập kiểm.
- **Kiểm tra:** TDD fixture chống double-count, thiếu score, duplicate variants, future evidence; rồi `python -X utf8 -m unittest tests.test_audit_post_opd` (**sau khi có test**). Dùng CLI mới chỉ sau khi `--help` và schema input đã được kiểm.
- **Đầu ra:** report có N/frame/coverage/H_supported/uncertainty, links prefix cục bộ, không raw labels lên Git.
- **Dừng:** headroom thấp/không xác minh cơ chế ⇒ không evidence pilot; queue probe chỉ tiếp nếu vẫn có giả thuyết hợp lý và budget.

**Checkpoint C0 sau2 task:** reviewer đọc report, quyết định có đáng làm queue A/B; cập nhật phạm vi decision348. Không đổi prompt, metric hoặc config đã chọn. Hướng3 vẫn hoãn.

## 3. P1 — Một thay đổi inference có thể rollback, CPU tests

### P1.1 — Flag queue OFF và unit tests

**Mục đích:** thêm flag default ON theo03; OFF chỉ bỏ unexecuted tail và sinh lại ở bước sau.

- **Scope:** M,1–2h; phụ thuộc C0 và decision cho phạm vi inference. Owner: người nhận task planner.
- **Files:** `src/lifemate/planner.py`, `src/lifemate/models.py`, `tests/test_planner.py`, `tests/test_cli_infer.py`; kiểm inventory test trước khi tạo file.
- **Nghiệm thu:** (1) thiếu flag tương đương baseline; (2) OFF nhận observation mới và không execute tail; (3) whole-turn validation/retry, rationale, sample reset và ask/finish không đổi.
- **Kiểm tra:** red→green fake-LLM tests; `python -X utf8 -m unittest tests.test_planner tests.test_cli_infer`; review config diff đúng một option.
- **Đầu ra:** commit có thể revert, config mặc định vẫn ON.
- **Rollback:** bỏ flag experimental; không đổi weights hay protocol.

### P1.2 — Metadata queue không ảnh hưởng hành vi

**Mục đích:** phân biệt generated/queued/discarded và generation/retry count để giải thích A/B.

- **Scope:** M,1–2h; phụ thuộc P1.1.
- **Files:** `src/lifemate/planner.py`, `src/lifemate/worker.py`, `src/lifemate/inference.py`, `tests/test_worker_deadline.py`, `tests/test_inference_one.py`; nếu propagation rộng hơn5 file, tách thêm task trước khi sửa.
- **Nghiệm thu:** (1) counters có source generation/queue và không dùng thời gian làm proxy; (2) logging toggle không đổi ToolCall/SDK log/hash trên fixture; (3) timeout/partial/worker reset không mất hoặc trộn counters giữa mẫu.
- **Kiểm tra:** focused tests worker/inference bằng fake backend, kiểm serialization metadata không vào prompt. Không dump hidden state hoặc thêm model call.
- **Đầu ra:** schema trace diagnostic có version, ghi unavailable cho counter backend không có.
- **Rollback:** tắt metadata, vẫn giữ được A baseline.

### P1.3 — Runner A/B và comparison an toàn

**Mục đích:** đóng config, danh sách mẫu và report so sánh trước khi xin slot; reuse runner hiện có.

- **Scope:** M,1–2h; phụ thuộc P1.2.
- **Files:** `configs/experiments/opd7_queue_off.json`, `training/compare_queue.py`, `tests/test_compare_queue.py`, một wrapper local trong `outputs/planner_next/queue/`; tối đa4.
- **Nghiệm thu:** (1) A/B khác đúng flag, hash pinned, IDs/stress đã đăng ký; (2) thiếu ID/score, trộn checkpoint/hardware/config bị từ chối so sánh; (3) report đủ quality +tail +timeouts +calls/generations và không chọn output tốt theo từng mẫu.
- **Kiểm tra:** fixture paired/timing/duplicates; `python -X utf8 -m unittest tests.test_compare_queue` sau khi triển khai; `python -X utf8 -m unittest discover -s tests` cho toàn bộ behavior diff. Môi trường thiếu dependency phải sửa đúng project env/CI, không bỏ test để báo pass.
- **Đầu ra:** experiment manifest và command từ `--help` của runner đã kiểm; chưa submit job.
- **Rollback:** flag ON, không thay config main/container.

**Checkpoint C1 sau3 task:** review diff và tests, scope/policy được duyệt, one-change manifest đủ. Chỉ pass focused tests không thay full-suite requirement cho behavior PR. Nếu không hoàn thành kịp slot/lịch, dừng branch experimental.

## 4. P2 — Timing trước quality, tối đa2 slice-giờ tổng

### P2.1 — Xác nhận slot và chạy stress32

**Mục đích:** loại queue OFF sớm nếu thêm generation làm hỏng tail.

- **Scope:** S; phụ thuộc C1 + allocation thật + các gate UIT. Owner: người có quyền HPC của task, không tự đổi queue của nhóm.
- **Files:** local launch manifest và stress report (2); job/log ở Datastore theo policy.
- **Nghiệm thu:** (1) không trì hoãn OPD/release, shared running jobs≤3; (2)32 stress được paired A/B cùng điều kiện hoặc report incomplete; (3) không timeout mới/contract regression, maxB<30s và p95B≤p95A+0,5s.
- **Kiểm tra:** scheduler/quota/profile trước submit; named job+ID trong issue; đếm IDs và end-to-end timings sau run. Parent deadline giữ nguyên.
- **Đầu ra:** pass/fail/inconclusive, throughput và remaining budget thực.
- **Dừng:** bất kỳ guard fail hoặc thiếu slot tới hạn ⇒ giữON. Không ép thêm job để hoàn tất.

### P2.2 — Diagnostic paired120 nếu còn thời gian

**Mục đích:** đo effect queue trên train đã thấy, tách ca sửa và ca hỏng.

- **Scope:** S; phụ thuộc stress pass; tiếp trong cùng job nếu wrapper hỗ trợ, tổngP2≤2 slice-giờ.
- **Files:** local A/B eval JSON và summary (3).
- **Nghiệm thu:** (1) đúng sample manifest, mỗi arm một env/sample/run; (2) Δ/wins/losses/CI/P và taxonomy báo đủ, không gọi holdout; (3) full requested sample hoặc inconclusive rõ, không promote dựa subset tình cờ xong.
- **Kiểm tra:** `python training/compare_runs.py --a <A-eval.json> --b <B-eval.json>` là CLI có sẵn; placeholders phải thay bằng artifact thật. Compare quality sau predictions freeze, kiểm trace ít nhất các ca thắng/thua.
- **Đầu ra:** paired report và config hashes; không mặc định gain cộng với OPD2/3.
- **Dừng:** Δ≤0/không đủ bằng chứng/tail xấu ⇒ bỏOFF; 453 chỉ tùy chọn nếu còn đúng tổngbudget.

### P2.3 — Chốt hoặc bỏ ứng viên queue

**Mục đích:** quyết định một lần trước10/11 12:00, không lặp tuning.

- **Scope:** S,≤1h; phụ thuộc P2.1/P2.2 hoặc ghi rõ chúng bị bỏ.
- **Files:** một summary docs khi có dữ kiện thật; issue kết quả là nguồn trạng thái.
- **Nghiệm thu:** (1) đạt đủ gate04 mới đề nghị candidate; (2) thất bại/thiếu bằng chứng giữON và lưu negative result; (3) nếu qua, freeze source/config/hash, không thay bản nộp trước public/qualification.
- **Kiểm tra:** reviewer đọc wins và harms, timing rows, budget, code diff; loại mọi thay đổi khác queue.
- **Đầu ra:** candidate manifest hoặc quyết định dừng; không phát sinh train job.
- **Rollback:** toàn run vềON.

**Checkpoint C2 sau3 task:** hết ngân sách/hạn là dừng; không chuyển sang evidence architecture để cứu giả thuyết. P3/P4 vẫn tiếp tục nếu toàn bộP1/P2 bị bỏ.

## 5. P3 — Nhận kết quả OPD và chọn recipe cùng điều kiện

### P3.1 — Thu kết quả round2/3 từ #249

**Mục đích:** dùng pipeline hiện hữu; phân biệt hoàn tất job với cải thiện chất lượng.

- **Scope:** S,≤1h; phụ thuộc kết quả OPD thật, **không phụ thuộc queue thắng**.
- **Files:** một comparison note/manifest local; cập nhật#249.
- **Nghiệm thu:** (1) đúng teacher/dump/seed/config/score provenance; (2) so2seed với64,43 ở2seed và ghi incumbent66,33 ở7seed riêng; (3) ETA/job completed không được gán thành score.
- **Kiểm tra:** artifact/hash, output completeness và kết quả public được owner xác nhận; không đọc nhãn test.
- **Đầu ra:** recommend expand/hold theo quyết định STATE; nếu chưa xong báo đang chờ.
- **Dừng:** result thiếu hoặc recipe thua ⇒ giữ đường đã thắng.

### P3.2 — Mở rộng recipe thắng theo ngân sách #249

**Mục đích:** thêm seed/soup hoặc round3 chỉ khi kết quả và quyền hiện hành cho phép.

- **Scope:** S cho mỗi quyết định/launch batch, không phải một task “train mọi thứ”; phụ thuộc P3.1.
- **Files:** local recipe manifest và launch record (2); reuse trainer/soup hiện có.
- **Nghiệm thu:** (1) không duplicate jobs/dump; (2) cùng base/rank/protocol, constituents/hash/seeds rõ; (3) từng batch có job IDs/quota và đủ thời gian release.
- **Kiểm tra:** issue owner + scheduler + config diff; logs loss/exit/outputs; nếu không đủ thời gian thì không mở batch tiếp.
- **Đầu ra:**7-seed candidate hoặc giữ recipe trước; không coi đủ7seed là chắc tăng điểm.
- **Rollback:** giữ OPD7 incumbent. Thay trainer/data formula phải thành task/decision riêng, không lồng vào đây.

### P3.3 — Freeze finalist và xác nhận aggregate

**Mục đích:** chọn một artifact phù hợp STATE, không gộp nhiều giả thuyết chưa đo.

- **Scope:** S,≤1h chuẩn bị; phụ thuộc candidate P3.2 hoặc incumbent; P2.3 chỉ liên quan nếu queueOFF được đề nghị.
- **Files:** candidate manifest, config selected, mô tả submission (3).
- **Nghiệm thu:** (1) recipe/queue/ASR cố định trước xác nhận; (2) không label/tune per-public-case, nộp chỉ theo quyền/quota; (3) chưa thắng/thiếu kết quả thì không thay incumbent66,33.
- **Kiểm tra:** so hash/source/config với run đã đo; OPD2/3+OFF cần kiểm interaction riêng, thiếu thời gian chọnON.
- **Đầu ra:** finalist và fallback; cập nhật STATE trong PR chỉ khi sự thật/quyết định thay đổi.
- **Dừng:** sau13/11 chưa có candidate đáng tin thì dùng incumbent, không làm release phụ thuộc thử nghiệm.

**Checkpoint C3 sau3 task:** release owner nhận artifact frozen và giới hạn bằng chứng; không đưa task research chưa đạt vào critical path.

## 6. P4 — Qualification và release

### P4.1 — Khóa provenance và kiểm điều kiện thi

**Mục đích:** nối artifact đã thắng với source, license, params, runtime; không gọi H200 pass là A30 pass.

- **Scope:** M,1–2h chuẩn bị; phụ thuộc C3.
- **Files:** manifest final, param report, timing report, release checklist (4); paths theo#211.
- **Nghiệm thu:** (1) model/tokenizer/config/source/dependencies hash đủ, <6B tổng/<5B LLM; (2) context≤16384, offline, SDK boundary đúng; (3) timing hardware/harness BTC được xác minh hoặc blocker ghi rõ.
- **Kiểm tra:** công cụ audit hiện hữu sau đọc `--help`; cùng config đã freeze; kiểm p95/p99/max/partial và không tăng deadline.
- **Đầu ra:** readiness checklist trước15/11 trưa, fallback bảo toàn.
- **Dừng:** qualification thiếu ⇒ báo owner sớm, không giả kết quả hay hạ gate.

### P4.2 — Build16/11 và bàn giao bản nộp

**Mục đích:** đóng gói đúng ngày đã được operator chỉ định.

- **Scope:** M; phụ thuộc P4.1 và contract/permission release thực tế.
- **Files:** tối đa5 file release/config/checklist theo issue#211; nếu phải đổi code ngoài packaging thì mở task riêng.
- **Nghiệm thu:** (1) image network-disabled chạy đúng input/output contract; (2) đủ outputs/IDs, hash/log thật, thời gian đúng harness; (3) checksum/mô tả SLM/fallback/lệnh tái lập lưu trước upload.
- **Kiểm tra:** Docker smoke + test contract, kiểm source/weights thực trong image; không coi CPU smoke dài là30spass.
- **Đầu ra:** artifact sẵn nộp; upload theo quyền hiện hành, ghi kết quả thật.
- **Rollback:** image/config/weights từ incumbent tương thích, chọn từ đầu run.

**Checkpoint C4 sau2 task:** mục tiêu nội bộ16/11 18:00; deadline BTC cần kiểm lại. Không đưa thêm feature vào image vì “còn vài giờ”.

## 7. P5 — Lưu kết luận và nghiên cứu tới90

### P5.1 — Tổng kết gain và loss còn lại

- **Scope:** S,≤1h; phụ thuộc kết quả cuối P2/P3/P4, có thể ghi provisional khi chưa có official score.
- **Files:** report tổng kết và STATE nếu có sự thật mới (≤2).
- **Nghiệm thu:** (1) tách measured/public/proxy/target; (2) giữ cả kết quả âm và missing coverage; (3) không cộng gain queue/OPD/seed/ASR thành90.
- **Kiểm tra:** truy từng số tới artifact/issue, không để plan cũ “chọn3” còn là chỉ thị hiện hành.
- **Đầu ra:** checkpoint hiện tại, residual loss và câu hỏi nghiên cứu có thể kiểm.
- **Rollback:** không thay artifact thi đã freeze.

### P5.2 — Decision có mở lại evidence research không

- **Scope:** S,≤1h cho decision; phụ thuộc P5.1 và ba gate03/04; chưa gồm implementation.
- **Files:** một ADR/research brief; issue decision riêng, không tái dùng348 như phê duyệt ngầm.
- **Nghiệm thu:** (1) headroom có evidence/coverage; (2) kế hoạch giữ OPD từ pilot đầu và latency phù hợp; (3) nguồn lực độc lập, ưu tiên R-A train-only trước R-B protocol mới nếu khả thi.
- **Kiểm tra:** reviewer kiểm counterfactual/false-veto/lineage và matched OPD control; không viện paper khác benchmark làm bằng chứng90.
- **Đầu ra:** defer hoặc scope nghiên cứu mới có task breakdown riêng; không submit training trong task này.
- **Dừng:** thiếu bất kỳ gate thì lưu backlog sau thi, không coi thất bại triển khai final.

**Checkpoint C5 sau2 task:** công bố điều đã học và điều chưa biết; đóng issue hoàn tất sau comment kết quả, giữ issue còn dở đúng trạng thái.

## 8. Xử lý task cũ

| Nhóm trong bản trước | Bản sửa |
|---|---|
| P0.1 manifest độc lập | Thu gọn vào P0.1 inventory/#249 |
| P0.2 evidence audit | Giữ, đổi sang **post-OPD** và thêm sampling frame/unknown |
| P1 evidence/store/resolver/codec | Hoãn; P1 mới chỉ queue flag/metadata/runner |
| P2 plan supervision/worker budget bridge/CE pilot | Bỏ khỏi final; không trì hoãn bảo toàn OPD tớiP4 |
| P3 ablation + gate453≥+2 | Thay bằng queue timing-first + diagnostic có giới hạn; P3 mới theo OPD hiện hữu |
| P4 distill protocol mới/full-data retrain | Hoãn; không có ngân sách80–100sliceh |
| P5 release | Giữ nội dung release tại P4; P5 mới là kết luận/research sau final |

Plan này hoàn tất ở mức **đặc tả để review**. Thực thi15 task là công việc tương lai; chưa có task nào được đánh dấu đã triển khai chỉ vì tài liệu đã viết.
