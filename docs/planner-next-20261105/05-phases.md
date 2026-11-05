# 05 — Kế hoạch thực thi tuần tự

Áp dụng skill `agent-skills:planning-and-task-breakdown`: task S/M, ≤5 file/task, nghiệm thu≤3 điều kiện, dependencies và verification cụ thể; checkpoint sau 2–3 task. Theo yêu cầu người dùng, plan nằm trong folder docs này, không ghi đè plan cũ ở `tasks/` hay architecture. **Đây là đặc tả các task tương lai, chưa phải checklist công việc đang chạy.**

Tracker vận hành: GitHub Issues. Research đang ở [#345](https://github.com/DungNguyen2203/lifemate/issues/345). Sau khi decision được duyệt, tạo **một issue task cho mỗi task được kích hoạt**, chép description/AC/verification/files/dependencies dưới đây và thêm link issue tiền nhiệm; ghi ID vào bảng chỉ mục này. Không mở hàng loạt issue đang làm cho phase chưa qua gate, không sửa/đóng issue người khác. Mọi task branch `<loại>/<issue>-<mô-tả>`; không push main. Một người có thể thực hiện cả chuỗi tuần tự; không giả định có subagent hay thêm slot HPC.

Decision hiện tại: [#348](https://github.com/DungNguyen2203/lifemate/issues/348), **chờ operator review**. Duyệt research không tự động duyệt mọi resource request hoặc đổi bản nộp chính.

## 1. Đồ thị và quy ước

```mermaid
flowchart TD
  P0[P0 Manifest + headroom + decision] --> P1[P1 Evidence / arithmetic / codec]
  P1 --> P2[P2 Closed-loop slice + data + pilot]
  P2 --> G1{G1 trong48h}
  G1 -- đạt --> P3[P3 Fold đối chứng + ablation2 seed]
  G1 -- trượt hoặc hết hạn --> B[Hướng2: OPD hiện có]
  P3 --> G2{G2 trước10/11}
  G2 -- đạt --> P4[P4 OPD integration + full-data2 seed]
  G2 -- không đạt --> B
  P4 --> P5[P5 Final selection + runtime + release]
  B --> P5
```

`S`:1–2 file, khoảng0,5–1h thao tác tập trung. `M`:3–5 file hoặc một lát logic, khoảng1–2h thao tác; thời gian chờ job ghi riêng ở 06. Nếu task vượt2h implementation hoặc cần thêm subsystem, tách issue con trước khi tiếp tục. Các tên test/module **mới** dưới đây là deliverable cần tạo, chưa là code có sẵn. Lệnh `python` dùng venv dự án; Windows hiện tại dùng `.venv/Scripts/python.exe -X utf8`. Trên HPC, mọi lệnh test/train/eval nằm trong allocation.

**Verification chung V:** TDD red→green cho behavior mới; focused tests trước; khi tập thay đổi hoàn chỉnh chạy `python -X utf8 -m unittest discover -s tests -t .`, `git diff --check`, review scope và dữ liệu. Không test vào file môi trường thật; fixtures tự tạo cho unit/integration. Không tạo fake success/SDK hash. Mỗi checkpoint báo tests, artifact, gate, runtime status và issue; human review tại gate đổi hướng/cấu hình, không hỏi lại quyền cho từng việc thường lệ trong phase đã duyệt.

## 2. P0 — Khóa bằng chứng trước đầu tư (05/11)

### P0.1 — Manifest baseline và lineage

**Mô tả:** nối STATE/#249 với exact config 9731, adapter/soup metadata, ASR manifest, teacher/KD/synth ancestry. Xác minh rank thực tế; đánh dấu dữ liệu nào từng được model thấy. Không cần inference mới. Owner đề xuất: người phụ trách experiment/evaluation, phối hợp #249.

**Nghiệm thu:** (1) source/config/model/split hashes và param-count nguồn rõ; thiếu trường ghi unknown; (2) phân biệt B-public full 1545 và B-fold train 801, đủ manifest để chọn/tạo đối chứng; (3) bảng mâu thuẫn rank/config/ASR masks được giải quyết bằng artifact hoặc giữ blocker.

**Verification:** đọc exact run config/train_log/wise_ft metadata; chạy `training/check_eval_ids.py` theo04 trên artifact fold và kiểm riêng ancestry teacher/ASR; full 1545 phải bị báo overlap nếu thử gate dev. Không load weights để “đoán” rank từ tên.

**Phụ thuộc:** không. **File:** báo cáo `docs/planner-next-20261105/results/P0-manifest.md` + manifest ignored dưới `outputs/planner_next/`; S, 1h. **Output:** `baseline_manifest.json`, `lineage.json`, SHA. **Stop/rollback:** thiếu artifact thì chưa train; OPD7 vẫn bản chính.

### P0.2 — Audit evidence sufficiency trên trace train

**Mô tả:** hiện thực audit đọc trace đã có, sampler120 ngẫu nhiên + tối đa40 targeted, tính optimistic recoverable loss và false-veto trên prefix. Không dispatch SDK. Phân loại taxonomy bằng protocol04.

**Nghiệm thu:** (1) sampler/hash IDs tái lập, random/targeted tách riêng; (2) mọi annotation có source step/path hoặc unknown, không dùng future result; (3) báo G0 đạt/trượt, prevalence và uncertainty, không gọi recoverable ceiling là gain.

**Verification:** TDD `python -m unittest tests.test_audit_plan`; test future refs, missing observation, selectionbias; V. Manual review20 annotations gồm success / false condition / ambiguity.

**Phụ thuộc:** P0.1. **File:** mới `training/audit_plan.py`, `tests/test_audit_plan.py`, reportP0; M, 2h. **Output:** annotation schema, aggregate, local evidence ledger. **Stop:** G0 không qua ⇒ bỏ P1–P4, đi P5 với hướng 2.

### P0.3 — Chốt decision và protocol thử nghiệm

**Mô tả:** trình decision cụ thể cho prompt experimental, plan protocol, gate G0–G2 và lineage; giữ contracts/evaluator/splits. Ghi mapping task→issue khi kích hoạt. Không tự coi user đã duyệt chỉ vì yêu cầu nghiên cứu.

**Nghiệm thu:** (1) decision có lựa chọn3 + fallback2, scope rõ; (2) người dùng duyệt trước thay locked settings; (3) sau duyệt cập nhật STATE bằngPR, thông báo issue bị ảnh hưởng theoAGENTS.

**Verification:** đối chiếu decision body với thiết kế03 và gate04; check không claim performance mới. Không cần unit test docs.

**Phụ thuộc:** P0.1–2. **File:** `docs/STATE.md` chỉ sau duyệt; reportP0; S, 0,5h. **Output:** approved decision và execution issue P1.1. **Stop:** chưa duyệt thì giữ ở đề xuất, không train/code pipeline.

**Checkpoint P0:** manifest không rò dữ liệu; G0 qua; decision được duyệt. Chi phíGPU0. Giải quyết điều kiện này trước các phase sau.

## 3. P1 — Thành phần xác định được bằng CPU (06/11)

### P1.1 — EvidenceStore có nguồn và kiểu

**Mô tả:** trích permitted literals/history/current observations thành refs, lưu domain/path/type; reject future/missing ref; không suy ngữ nghĩa đối tượng.

**Nghiệm thu:** (1) cùng literal ở 2 domain không bị lẫn; (2) history user ID hợp lệ không bị bắt lookup vô ích; (3) executed:false / done:false không thành fact hoàn tất, không có gold path.

**Verification:** red/green `python -m unittest tests.test_evidence`; fixtures duplicateID/domain, source mới/cũ, null/empty, malformedpointer; V ở checkpoint.

**Phụ thuộc:** P0.3. **File:** mới `src/lifemate/evidence.py`, `tests/test_evidence.py`; S, 1h. **Output:** source refs API. **Rollback:** chưa nối runtime; baseline không đổi.

### P1.2 — Resolver số và thời gian

**Mô tả:** allowlist biểu thức typed, Decimal/timezone và provenance operands; unknown thay vì đoán.

**Nghiệm thu:** (1) arithmetic chính xác trên supportedcases; (2) không eval/codeexecution/toolcall; (3) thiếu operand/unit/timezone hoặc quá giới hạn trả lỗi có reason, không0default.

**Verification:** `python -m unittest tests.test_plan_values`; property cases cộng/trừ ngược, mốc qua ngày, tiền thập phân, invalidtimezone, operand future; V.

**Phụ thuộc:** P1.1. **File:** mới `src/lifemate/plan_values.py`, `tests/test_plan_values.py`; S, 1h. **Output:** resolver thuần có typed errors. **Rollback:** tắt resolver, không sửa arg_normalizer baseline.

### P1.3 — PlanPatch codec với budget

**Mô tả:** parse `<plan>` riêng khỏi native tool call, resolve namespace, không để object ref vào SDK; validate capacity và state transitions.

**Nghiệm thu:** (1) round trip hợp lệ, truncated/malformed không dispatch; (2) model không tự tạo journal/satisfied; (3) quácapacity bị ghi failure, không silently drop goal.

**Verification:** `python -m unittest tests.test_plan_codec`; hostile strings, extra keys, nestedrefs, duplicatepatch, boundedsize; V. Token length bằng tokenizer thật chuyểnP2 pilot.

**Phụ thuộc:** P1.1–2. **File:** mới `src/lifemate/plan_codec.py`, `tests/test_plan_codec.py`; S, 1h. **Output:** protocolv1 fixtures. **Rollback:** chưa bậtproduction.

**Checkpoint P1:** V pass; ví dụ03 và nhánh âm có typed outputs đúng; không SDK access trong3 module. Không đạt thì sửa nguyên nhân, không train để bù codec lỗi.

## 4. P2 — Một lát end-to-end và pilot (06–07/11)

### P2.1 — Planner một action sau mỗi observation

**Mô tả:** triển khai EvidencePlanner sử dụng3 module trên, prompt experimental, goal reconcile; dùng fake LLM + fake Env fixture để chạy conditional workflow đầy đủ. Giữ v3 và OfflinePlanner nguyên.

**Nghiệm thu:** (1) đúng nhánh true/false, missing info, cancel và many record; (2) goal chỉ satisfied từ actual success; (3) finish còn pending trảpartial/error đúng, một generation không dispatch queued dependent write.

**Verification:** `python -m unittest tests.test_evidence_planner tests.test_planner tests.test_agent`; so baselineflag off behavior; V.

**Phụ thuộc:** P1.3. **File:** mới `evidence_planner.py`, sửa `context_builder.py`, mới `tests/test_evidence_planner.py`, experimentalconfig; M, 2h. **Output:** lát giả lập qua giao diện Planner. **Rollback:** chọn OfflinePlanner từ đầurun.

### P2.2 — Budget qua worker và chọn planner từ config

**Mô tả:** thêm flag off mặc định trong factory thực tế; truyền remaining budget từ parent vào worker qua metadata private, không thêm field user context/contracts. Worker hard deadline vẫn authority. Native path không cóbudget callback thì dùng parent soft stop hiện có, không tự lấy30s từ lúc planner bắt đầu.

**Nghiệm thu:** (1) budget gồm ASR đã tiêu, không được khởi động lại clock; (2) timeout/repair không tạo envlần2, log/hash parent giữ nguyên; (3) off mode bằng baseline và no cross-sample state.

**Verification:** `python -m unittest tests.test_worker_deadline tests.test_runtime tests.test_evidence_planner`; fake clock cho gần deadline, worker restart, ASR long; V. Đọc factory caller bằng `rg -n 'def build_models|OfflinePlanner' src/lifemate` trước sửa.

**Phụ thuộc:** P2.1. **File:** `worker.py`, file chứa `build_models`, `tests/test_worker_deadline.py`, `tests/test_evidence_planner.py`; M, 2h. **Output:** runtime flag/budget bridge. **Rollback:** flag off; không sửahard deadline30s.

**Checkpoint P2a:** full suite pass, không env reset, replay hoặc future evidence; scripted fixture end-to-end. Đây là kiểm code, chưa có gain chất lượng.

### P2.3 — Supervision plan chỉ từ prefix

**Mô tả:** builder train 801, paired plan+call và call-only cùng mẫu; teacher chỉ nhìn authorized prefix. Gold next call dùng làm target/check sau teacher proposal, không lộ vào prefix để lý luận. Dùng quan sát đã thu thật; không chạy alternative actions lấy nhãn.

**Nghiệm thu:** (1) refs≤current step, không label/future input; (2) kiểm schema+ngữ nghĩa, audit 20 random và 20 hard, đạt≥95% nhãn hợp lệ; (3) data hash/teacher hash/split và loss masks giống serializer inference.

**Verification:** `python -m unittest tests.test_plan_records tests.test_planner_training_data`; test poison future/gold fields bị loại; compare paired example count; V.

**Phụ thuộc:** P2a. **File:** mới `training/plan_records.py`, `tests/test_plan_records.py`, experimental manifest; M, 2h. **Output:** ignored training JSONL + quality report. **Stop:** không thể annotate bằng prefix ⇒ quay P0, không fabricated plan.

### P2.4 — Pilot G1 có control

**Mô tả:** CE≤200 steps cho 2 arms cùng data/seed/updates; train chỉ sau Slurm preflight. Closed-loop 60 train diagnostic, một env/mẫu/run; chấm proxy sau freeze.

**Nghiệm thu:** (1) G1 bảng 04 được tính đủ success regression và false veto; (2) token 448/context 16384 và timing không giấu partial; (3) có quyết định go/kill trước hết 07/11 hoặc 48h compute available.

**Verification:** V; `training/compare_runs.py` cho 2 runs diagnostic (ghi rõ train); inspection `journal` actual calls; model tokenizer-length audit. Các train flags lấy từ approved recipe, log command thật vào issue.

**Phụ thuộc:** P2.3. **File:** config pilot, reportG1; nếu loss path cần thay, `train_planner.py`+`tests/test_planner_training.py` trong cùng scope; M, 2h, job wait tách. **Output:** 2 pilot adapters / scorecard. **Rollback:** G1 fail dừng P3/P4, giữ hướng 2.

**Checkpoint P2b/G1:** chỉ khi bằng chứng đạt gate mới tạo issue P3. Không lấy parse accuracy hoặc training loss làm lý do vượt gate.

## 5. P3 — Xác nhận kiến trúc trên fold (08–10/11)

### P3.1 — Đối chứng fold có lineage sạch

**Mô tả:** tái dùng nếu hợp lệ hoặc train B-fold/B-data và C ở 2 paired seeds; teacher/ASR masks explicit. Ưu tiên reuse #249 có đủ 801 lineage.

**Nghiệm thu:** (1) tất cả arms cùng base/data/steps/ASR/hardware; (2) zero held-out in planner/teacher training manifest; (3) không dùng full OPD7 initialization cho clean claim.

**Verification:** check_eval_ids + lineage audit, train logs/config checksum; V khi recipe code đổi. Eval 453/291 theo code harness hiện có, ghi exact command/job thật.

**Phụ thuộc:** G1. **File:** fold recipe + reportE0/E1; S, 1h điều phối, compute budget ở 06. **Output:** matched fold runs. **Stop:** không dựng được control trước 10/11 ⇒ chưa chứng minh architecture, fallback.

### P3.2 — Ablation và G2

**Mô tả:** E2/E3 so advisory/typed, plan/call-only; ghép 2 seed và strata, không gộp overlapping IDs thành sample độc lập.

**Nghiệm thu:** (1) bảngG2 đủ Δ/CI/WLT/seed và hard strata; (2) false veto/forged source/partial counters có denominator; (3) kiểm config khác biệt đúng intervention, tối đa 1 seed bổ sung khi kết quả bất đồng.

**Verification:** mới `python -m unittest tests.test_compare_plan`; baseline compare tương đương `compare_runs.py`; synthetic aggregate fixture sai ID phải fail; V.

**Phụ thuộc:** P3.1. **File:** mới `training/compare_plan.py`, `tests/test_compare_plan.py`, reportG2; M, 2h. **Output:** ablation matrix và quyết định 10/11. **Rollback:** G2 fail hoặc harm app OOD ⇒ baseline path.

### P3.3 — Đo lỗi dư và ASR oracle

**Mô tả:** chạy E6 có nhãn diagnosis, không đưa transcript chuẩn vào submission. Phân nhóm residual theo01, so nguồn được phép; chỉ mở ASR task nếu≥3đheadroom ở mask sạch và còn deadline.

**Nghiệm thu:** (1) oracle/ASR cặp đúng IDs/model budget; (2) không cộng chồng planner/ASR loss; (3) kết luận rõ 90 còn thiếu gì, không tự mở thêm nhánh ASR khi thiếu giờ.

**Verification:** compare_runs + audit mask, kiểm 20 residual cases; V chỉ khi đổi code. Run oracle riêng dùng harness chẩn đoán hiện có, không sửa default inference.

**Phụ thuộc:** P3.2. **File:** report residual, manifestE6; S, 1h +eval wait. **Output:** residual budget. **Rollback:** giữ ASR 7244 nếu chưa có candidate thật thắng.

**Checkpoint P3/G2:** evidence architecture thắng, seed không chọn lọc, tail đo; không qua thì P5 hướng 2. Review quyết định trước chi full-data budget.

## 6. P4 — Cải tiến có điều kiện rồi freeze recipe (11–13/11)

### P4.1 — OPD trên trạng thái evidence

**Mô tả:** chỉ nếu G2 qua, dùng student prefix thực để teacher hướng dẫn plan/call; log results ngay, không replay history hay giả call. E4 so CE control cùng budget.

**Nghiệm thu:** (1) teacher không thấy future/gold input; (2) CE/KD token alignment đúng protocol mới; (3) E4 quality/tail thắng hoặc loại OPD component.

**Verification:** `python -m unittest tests.test_opd_records tests.test_plan_records tests.test_planner_training`; V; paired E4 scores. Không tái dùng KD cache call-only nếu fingerprint khác.

**Phụ thuộc:** G2. **File:** `opd_records.py`, `plan_records.py`, `tests/test_opd_records.py`, E4 recipe; M, 2h +jobs. **Output:** evidence KD cache/model. **Rollback:** CE evidence hoặc hướng 2 tùy best measured.

### P4.2 — Kết hợp augmentation đã chứng minh

**Mô tả:** phối hợp #320/#325; chỉ lấy component đã có kết quả, ghi license/data ancestry; E5 ablation riêng. Không đọc patch chưa merge để làm thay đồng đội.

**Nghiệm thu:** (1) gain riêng và gain combined được đo, không cộng số; (2) rename mọi ref/description và plan bindings nhất quán; (3) semantic utterance không bị rewrite làm đổi nhãn.

**Verification:** `python -m unittest tests.test_augment tests.test_plan_records`; V nếu code đổi; E5 paired report.

**Phụ thuộc:** P4.1 (hoặc G2 nếu bỏ E4), kết quả #320/#325. **File:** recipe combine, `plan_records.py` nếu cần, test tương ứng, reportE5; M, 2h. **Output:** recipe đóng băng. **Rollback:** không combine khi hòa/thua/chưa có kết quả.

**Checkpoint P4a:** protocol/recipe/ASR chốt, không tune thêm từ outer dev; review trước chuyển sang full-data.

### P4.3 — Full-data 2 seed và xác nhận public

**Mô tả:** train recipe chốt trên 1545, teacher/full-data manifest riêng; soup 2 nếu tương thích; public inference là bản đã freeze, upload theo quyền hiện hành. Nếu cần phê duyệt upload theo contract mới thì chuẩn bị artifact trước khi xin.

**Nghiệm thu:** (1) tách final train khỏi dev control, không gọi train-dev scores là clean; (2) param/context/SDK/timing đạt; (3) chỉ thay bản chính khi public cao hơn best 66,33 hoặc best mới của #249, theo STATE.

**Verification:** model audit, submission validation, full scorecard, exact config/artifact hash; không per-case tune public. V cho mọi code được đóng gói.

**Phụ thuộc:** P4a; có thể đi thẳng hướng 2 với recipe #249 thắng. **File:** recipe final, report selection; S, 1h +jobs. **Output:** finalist 2 seed + public record. **Rollback:** giữ OPD7 nếu chưa thắng.

## 7. P5 — Bản nộp có thể tái lập (14–16/11)

### P5.1 — Seed expansion có giới hạn

**Mô tả:** chỉ mở seed 3–7 khi 2 seed recipe thắng và còn slot/thời gian. Soup cùng base/rank/module/protocol; giữ all adapters manifest.

**Nghiệm thu:** (1) không mix recipe khác thông số; (2) soup 2/expanded eval độc lập, không nhiều model inference; (3) weights freeze trước 15/11 trưa nếu không có lý do block được báo.

**Verification:** `training/wise_ft.py --help` để chốt CLI đang có, compare model config/param audit, output hash; không copy command cũ có path đã xóa.

**Phụ thuộc:** P4.3 thắng hoặc #249 recipe thắng. **File:** seeds manifest, report final weights; S, 1h +jobs. **Output:** final weights. **Rollback:** soup 2 hoặc OPD7 đã verified, không đợi 7 seed quá hạn.

### P5.2 — A30 và đuôi latency

**Mô tả:** đo hardware official khi có quyền/truy cập; stress samples audio/history dài, nhiều app/nhiều call. Ghi hard timeout và soft partial riêng. Trước 16/11 kiểm native; Docker parity ở task tiếp.

**Nghiệm thu:** (1)≤30s/sample theo contract BTC trên A30; (2) context≤16384, param<6B/<5B, SDK ledger đúng; (3) rerun deterministic hoặc giải thích GPU-dependent diff, không giấu bằng cache cross-sample.

**Verification:** tests worker/runtime/model audit + timing harness theo CLI hiện hành; ghi hardware/driver/library/warmup/clock scope. Không có A30 ⇒ `A30_NOT_VERIFIED`, không đánh pass.

**Phụ thuộc:** P5.1 (hoặc weights best frozen). **File:** timing manifest, report P5, timing fixture nếu cần phát hiện bug; M, 2h điều phối. **Output:** timing tail report. **Rollback:** recipe ít generation hơn đã đo, không quantize vội khi chưa có A/B.

**Checkpoint P5a:** weights/source/manifests frozen; đủ A30 evidence hoặc blocker được báo rõ; chuẩn bị Docker release 16/11.

### P5.3 — Docker offline và artifact cuối

**Mô tả:** chỉ build 16/11; đồng bộ config từ final manifest, tận dụng packaging #211, chạy offline contract BTC thật, đóng SHA image/submission.

**Nghiệm thu:** (1) network disabled và output IDs/schema đầy đủ, partial không giả complete; (2) actual weights/provenance/timing khớp manifest; (3) có command rerun/rollback và upload record trước hạn.

**Verification:** `python -m unittest tests.test_container tests.test_model_audit tests.test_worker_deadline`; V; Docker command theo contract đã verify ngày release. Không dựng Docker CLI giả định khi container-contract vẫn ASSUMED.

**Phụ thuộc:** P5a, ngày 16/11, phối hợp #211. **File:** container LLM config, ASR config nếu đổi, Dockerfile chỉ nếu cần, release manifest/report; M, 2h thao tác +build/eval wait. **Output:** immutable image/submission. **Rollback:** build best baseline frozen, không copy image cũ soup5 rồi gọi OPD7.

### P5.4 — Đóng sự thật và bàn giao private

**Mô tả:** ghi số đo/chọn model mới vào STATE, comment affected issues, close completed tasks qua PR; ghi private entrypoint và deadline20/23Nov.

**Nghiệm thu:** (1) STATE không mâu thuẫn current best/config; (2) issue có metric/artifact/rerun/ảnh hưởng; (3) task done đóng, task dở ghi rõ blocker, không tự đóng issue đồng đội.

**Verification:** diff/links/hash đối chiếu release manifest; reviewer kiểm không nhầm public/proxy/private; không test ML mới.

**Phụ thuộc:** P5.3. **File:** `docs/STATE.md`, report release; S, 0,5h. **Output:** bàn giao có thể chạy lại. **Rollback:** chưa đủ bằng chứng thì ghi unknown, không claim hoàn thành.

**Checkpoint final:** toàn bộ gates 04/06, artifact thật, user review quyết định, không claim 90 nếu chưa có điểm 90. Phase không qua được đóng bằng kết quả âm; bài nộp tốt nhất hợp lệ vẫn phải được bảo toàn.

## 8. Việc có thể làm song song bởi nhóm sau khi thống nhất

Lộ trình trên là tuần tự về quyết định. Nếu 4 thành viên có thời gian: người A giữ planner, B data/eval, C theo dõi #249/#325, D timing/release #211. Chỉ tách song song sau khi protocol/manifest đóng; không cùng sửa một module/recipe, không tự tăng số job. Phiên research này không gọi subagent theo yêu cầu operator.
