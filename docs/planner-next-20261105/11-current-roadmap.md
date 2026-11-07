# 11 — Quyết định và bằng chứng hiện hành, 07/11/2026

**Checkpoint chất lượng mới18:12–18:17ICT:** xem [increment15](15-quality-increment-20261107.md).
R2/R3/FTD vẫn chưa final; đã thu baseline9121 và chuẩn bị paired subsets. Rehash incumbent9731
khớp SHA2d56c576…/634IDs/journal. Mapping actual job9911 cần owner xác minh do sacctCANCELLED
khác artifact hoàn chỉnh. FTD chưa chứng minh studentgain; t183c đã có exposure selectionrules1/rules3,
không gọi untouched. Chọn một đề xuất read-target loss×2 dựa trên train801, chưa submit/trainer.

**Ưu tiên operator cập nhật:** tăng chất lượng/điểm public hướng90; dừng đề xuất triển khai Docker/notebook như bước ưu tiên kế tiếp. Giữ evidence release và lịch16/11; [checkpoint chất lượng§10](#10-ưu-tiên-chất-lượng-theo-operator-0711-1737-ict) thay thứ tự công việc chủ động trước đó.

Task [#367](https://github.com/DungNguyen2203/lifemate/issues/367), branch duy nhất `codex/planner-improvements`, base `92b73041c3c7dd9fea75d2ef756b3072991c5c83`. Operator giao thực thi tuần tự: cập nhật plan → selection/queue → thu OPD → chọn/freeze → qualification/release. [05](05-phases.md) là thứ tự thực thi; [12](12-release-freeze.md) là hồ sơ freeze còn điều kiện. Không tạo branch con, không đổi main, không tiếp quản jobs của thành viên khác.

**Chọn hướng 2: OPD + soup. Incumbent vẫn OPD7 66.33, queue ON, ASR7244.** Hướng 3 không vào critical path final. Mục tiêu 90 chưa có bằng chứng đạt được: còn +23.67 điểm; không cộng headroom/gain từ các tập khác nhau thành dự báo. Có kết quả âm mới cho Compact/Program JSON; không chạy lại chúng chỉ vì plan cũ chưa biết kết quả.

**Quyết định07/11 sau score11118:** operator báo public **66.02**, [owner xác nhận](https://github.com/DungNguyen2203/lifemate/issues/359#issuecomment-6703868613). So incumbent66.33 là **−0.31 điểm quan sát**. Áp đúng stop/go§4: giữON, kết thúc nhánhOFF cho final, **C2/C3 SKIPPED_WITH_REASON**. Không bổ sungtrainprobe/publicrerun hoặc suy queueexposure từ18outputkhác nhau. Scheduler đã kiểm14:22:29:10747/48/49RUNNING,10516/17HELD;10750/51/10518/19dependency. Các checkpoint13giờ dưới là lịch sử.

**Checkpoint mới 07/11 13:40:34 ICT:**11118 completed13:24:23, exit0; artifact cuối đã thu/audit CPU.10747 running;10748/49 và10516/17 held;10750/51/10518/19 dependency. Chưa có score11118 khi đọc issue. [Đầu vào qualification và waiting register](13-qualification-inputs.md) ghi source bundle mới, wheel receipts và payload hash còn thiếu quyền/allocation. Không submit job mới.

Kiểm bàn giao **13:51:56 ICT**: các job trên không đổi,11118 vẫn chưa owner score; sharedqueue có10747 và11230running. #367 không sở hữu hoặc can thiệp11230. Waiting register tại13 là mốc mới nhất; không suy jobheld sẽ tựchạy.

**Acceptance D2 ngày07/11: APPROVED_CONDITIONAL.** [Operator đã duyệt](https://github.com/DungNguyen2203/lifemate/issues/348#issuecomment-6705163438) dùng bộ release mới được freeze và qualification riêng thay yêu cầu receipt9731 chưa phục hồi. Source8249bef + hai config overlays, weights/SDK/dependency identities phải được ghi đủ;66.33 vẫn thuộc9731. Giữ FREEZE_INCOMPLETE / RELEASE_NOT_READY tới khi đủ bằng chứng kỹ thuật; chi tiết13.

## 1. Phân biệt nguồn và thời điểm

- Claude: [PR366](https://github.com/DungNguyen2203/lifemate/pull/366), report `10-claude-verification.md` ở commit `e8955ff77ffdbb98b84216ac06c824964b4d195e`. PR chưa merge khi kiểm; không coi file đó đã có trên main, không sửa lời của reviewer. Kết luận của Claude: READY WITH CONDITIONS cho plan/OPD, NOT READY cho release; Claude không truy cập được HPC trong phiên review.
- Bàn giao trước: SSH read-only **07/11 11:48 ICT**. Phiên thực thi C1 kiểm scheduler lúc **12:39,12:53 và13:04:56 ICT**; không submit/cancel/hold/release job, không đọc `*_environment/`. Evidence mới ở `outputs/planner_next/execute-20261107/` (ignored).
- Thu bản sao config, submission, journal của 9731/9911/9361 về `outputs/planner_next/reconcile-20261107/` (ignored), tính SHA và thống kê CPU local. Chỉ kiểm cấu trúc/ID/trạng thái/thời gian được ghi; không chấm lại public, không suy hash SDK đúng bằng cách replay.
- Điểm public trong bảng do owner ghi tại [#249](https://github.com/DungNguyen2203/lifemate/issues/249); riêng11118 do operator báo và [#359](https://github.com/DungNguyen2203/lifemate/issues/359#issuecomment-6703868613) xác nhận. Không tái chấm public. Số chẩn đoán#361/#363 là báo cáo owner trên frame riêng.

## 2. Candidate matrix và quyết định

| Ứng viên | Public do đội báo | So đúng đối chứng | Kiểm lại artifact trong phiên này | Quyết định |
|---|---:|---|---|---|
| R1 OPD 7 seed, 9730 → 9731, ON | **66.33** | Incumbent | 634 unique; 627 ok, 7 step-limit; SHA khớp | Giữ bản chính; chuẩn bị freeze/rollback |
| R2 2 seed, 9908/9909 → 9910 → 9911 | 65.40 | +0.97 so R1 2 seed 64.43; −0.93 so incumbent | 634 unique; 627 ok, 7 step-limit | Đã được owner mở seed 3–7; thu pipeline đó, không tạo pipeline mới |
| R1 teacher bf16, 9360 → 9361, 2 seed | 65.37 | +0.94 so R1 NF4 2 seed 64.43; −0.96 so incumbent | 634 unique; 630 ok, 4 step-limit | Không thay incumbent; không mở thêm 5 seed theo mặc định |
| R2 7 seed, 10745–10749 → 10750 → 10751 | Chưa có | So với66.33 khi hoàn tất | 10745/46completed;10747/48/49running; soup/public dependency (14:22:29) | Chờ pipeline hiện hữu |
| R3, 10515 → 10516/17 → 10518/19 | Chưa có | Recipe 2-seed trước, final so incumbent sau | Dump10515 completed; train10516/17 held | Dump xong không phải model thắng; không tự release holds |
| Queue OFF, OPD7 theo config, 11118 | **66.02** | −0.31 so incumbent; không là effect queue thuần | Completed13:24:23;634unique,626ok/8step-limit,0lost/timeout; fingerprint khớp; fullweights hash còn thiếu | **GiữON; kết thúc nhánhOFF cho final, bỏC2/C3** |

Run ID9911 là namespace artifact; scheduler thay thế là10663 theo #249. Không vì khác job ID mà chạy lại inference.

Scheduler ghi9731 dùngsmall1g18,11118 dùngnormal2g35. Do khác allocation/source, timing của hai run này không phải paired A/B cho tác động queue.

Thời gian journal, percentile **nearest-rank**, tính lại trên cả634 mẫu gồm partial:

| Run | p50 / p95 / p99 (s) | max (s) | >25s / >30s | Timeout / mất mẫu |
|---|---|---:|---:|---:|
| 9731 | 10.925 / 21.146 / 25.045 | 28.598 | 7 / 0 | 0 / 0 |
| 9911 | 8.663 / 16.303 / 21.668 | 25.580 | 1 / 0 | 0 / 0 |
| 9361 | 11.120 / 21.284 / 25.926 | 29.308 | 8 / 0 | 0 / 0 |
| 11118 OFF | 8.839 / 16.601 / 20.176 | 24.945 | 0 / 0 | 0 / 0 |

Đây là các run lịch sử trên MIG, không phải timing A/B cùng allocation, cũng không là A30 qualification. Chênh thời gian không được gán riêng cho recipe. Cả ba có7/7/4 lỗi **step-limit**, không gọi chúng là timeout hay 634 mẫu hoàn tất.

Run mới11118 có8step-limit; predictions/submission byte-identical và calls/state_hash từngrow khớpjournal. SubmissionSHA `77970d1c3f6b42618f6b0b4e714c9ce344074e54563d98febd7087f25c4962d9`; fingerprint `849aecdd4438b22a074aae0b445f91d1d26fbf54f04ba6ccb72298d8d6c682f3`. Codepackage359 khác305 ởllm_backend.py/models.py/planner.py; không phải same-sourcepairedA/B. Không dùng outputdiff để suyqueueexposure. Usage1h39m33s thuộc#359; #367 vẫn0job/0slice-hour.

## 3. Quy tắc chọn ứng viên — khóa trước kết quả tiếp theo

1. **Sàng lọc tính hợp lệ trước khi xếp hạng:** input/output đúng contract, đủ unique IDs, không lost/fake rows, đúng source/config/weights, SDK đúng ranh giới, không train/tune test. Artifact bị lỗi nghiêm trọng không được promote vì điểm cao. Step-limit có partial SDK thật phải báo riêng, không tự loại vì thiếu “ok”.
2. **Bản chính:** giữ quyết định operator 04/11: public aggregate cao hơn incumbent thì chọn làm bản chính về chất lượng; bằng hoặc thấp hơn thì giữ incumbent. Không dựng lại gate +1.5/+2. Cải thiện nhỏ được gọi “điểm quan sát cao hơn”, không “thắng có ý nghĩa thống kê”. Không tính CI public khi không có nhãn và không gọi ±1.5 lịch sử là CI cho run mới.
3. **Release:** bản chính về chất lượng chỉ được đóng gói/nộp khi qua provenance, giới hạn model/context, offline/SDK và timing theo contract BTC. Thiếu A30/harness thì `NOT_VERIFIED`, không tự suy đạt từ MIG. Chưa đủ điều kiện trước cutoff thì chọn fallback đủ điều kiện; hiện chưa xác nhận fallback nào đã qua A30.
4. **Mở rộng recipe khác với chọn bản chính:** so cùng số seed và config để sàng lọc, sau đó xét chi phí/rank/lineage/tail và thời gian còn lại. Hai chênh +0.97 và +0.94 đều là cải thiện quan sát nhỏ so R1 2-seed; không gọi một bên “thắng rõ”, bên kia “hòa” bằng hai ngưỡng khác nhau. R2 đã được owner mở rộng nên thu kết quả trước; không nhân đôi ngân sách để mở cả bf16 chỉ vì điểm gần nhau. Một expansion mới phải ghi đối chứng, lợi ích kỳ vọng, ngân sách và điều kiện dừng **trước khi submit**.
5. **Public không thành tập thiết kế:** freeze candidate/config trước một xác nhận aggregate, không xem nhãn/per-case để sửa rules hoặc chọn output theo ID. Mỗi candidate một submission có provenance; chỉ chạy lại khi lỗi vận hành được ghi trước, không lặp để săn score. Queue và recipe là hai can thiệp; không giả định cộng dồn.

## 4. Queue OFF: phạm vi đã giao và việc còn thiếu

**Kết quả áp dụng:**66.02≤66.33 nên nhánhOFF đã dừng cho final. Các điều kiện bổ sung bên dưới là protocol đã khóa trước score, không là chỉ thị launch mới. Thiếu fullweights/mechanism evidence vẫn được ghi nhận; không cần bổ sung để loại candidate có điểm thấp hơn. Không khẳng địnhOFF kém có ý nghĩa thống kê. Issue359 còn selectorASR nên không đóng toàn issue.

Operator hiện đã giao chốt phạm vi và thực thi roadmap. Ghi nhận ở decision [#348](https://github.com/DungNguyen2203/lifemate/issues/348): tiếp nhận cờ đã merge PR360 và kết quả11118; **default/runtime bản chính vẫn ON** cho tới khi đủ bằng chứng. Không có quyền ngầm đổi prompt, decoder, snaps, deadlines, evaluator, `<plan>` hay trainer.

- Code tại92b7304 dùng `queue_turns` (models → planner), mặc địnhTrue; `QUEUE=0` là launcher switch. OFF giữ whole-turn validation/retry/rationale rồi `calls[:1]`. Không làm lại P1.1.
- SFT/OPD target một call mỗi bước + end token sau actual observations; OFF phù hợp cấu trúc đó hơn multi-call tail. **Độ khớp định dạng không chứng minh chất lượng, tần suất multi-call hoặc tail latency**. Chính sách ON/OFF vẫn có thể đi qua những trạng thái khác nhau vì lựa call khác nhau.
- Thu11118 trước: exit status,634unique/lost/partial, config diff, hashes, p50/p95/p99/max, >25/>30, aggregate score khi owner công bố. Không chạy public OFF thứ hai hoặc dev10759 với weights8005 đã mất.
- Trace9731/9911/9361 chỉ có decisions/step times; **chưa đủ đo exposure**. `benchmark.queued_calls` dùng ngưỡng thời gian<1s, không phải counter; không dùng nó để chốt F2. Số output khác nhau giữa11118 và9731 cũng không là số queue-hit (khác source/backend/run có thể ảnh hưởng).
- Chỉ bổ sung instrumentation trực tiếp nếu kết quả11118 còn tạo lý do giữ candidate: per-sample `generations`, `retries`, `multi_call_generations`, `queue_emits`, `discarded_tail_calls`; field version, reset mẫu, propagation qua worker, không vào prompt/SDK log. Tests fake backend phải chứng minh không đổi calls/hash. Không gắn metadata sau vào run đã chạy rồi nói run đó có counter.
- Phép đo train bổ sung phải pre-register IDs, source/config và chạy paired trong cùng allocation; stress32 tối đa rồi random≤120 khi có ích. Không tự tạo job lúc3 slot đang dùng. Tổng **GPU bổ sung do #367 launch ≤2 slice-giờ**, không cộng11118 của #359 vào rồi tuyên bố toàn chương trình ≤2h. Đếm usage của11118 riêng khi xong.
- **Bỏ gate cứng p95B≤p95A+0.5s trên32 mẫu.** Giữ max≤30s/no new timeout/contract regression; báo paired per-ID delta, quantiles và count>25s. Nếu nghi khác biệt do jitter, chỉ thêm A/A trên chính stress frame nếu còn budget; không có A/A thì báo uncertainty, không đặt ngưỡng significance mới sau xem số.
- Ít/không exposure trên train: dừng nghiên cứu cơ chế với kết luận “chưa có bằng chứng lợi ích trên frame này”; không chạy thêm để săn P≥0.8. Có exposure và gain thì dùng paired diagnostic+harms để hỗ trợ quyết định, không ngoại suy public. Không đủ source/timing/quality evidence tới10/11 12:00 ⇒ giữON cho final.

**Stop/go cho candidate OFF được khóa trước khi có score11118:** public≤66.33 hoặc chưa có score đến cutoff thì giữ ON, không mở train probe để cứu kết quả. Nếu public>66.33, chỉ giữ OFF trong danh sách cần qualification: phải xác minh source/config/weights, không có timeout/vi phạm mới và có paired train evidence về cơ chế/harms; ít nhất một ca sửa được phải có evidence thực, Δ diagnostic phải dương nếu chạy đủ mẫu đã đăng ký. Nếu trace không đủ, timing bất định hoặc không tìm thấy cơ chế trong budget thì ghi inconclusive và giữ ON. Điểm public cao không tự đóng các finding này. Đây là gate cho thay đổi policy queue; không khôi phục ngưỡng +2 để chọn weights OPD.

11118 đã đi trước trình tự cũ: ghi **protocol deviation**, không viết lại lịch sử thành stress/metadata đã pass. Không cần chạy lại đủ checklist cũ chỉ để che deviation; thiếu phép đo nào cản quyết định thì bổ sung đúng phép đó.

## 5. Xử lý từng finding Claude

| Finding | Quyết định | Sửa / căn cứ / còn thiếu |
|---|---|---|
| F1 queue scope và trình tự | Nhận | P1.1 done theoPR360;11118 experimental; cập nhật348, phase thu kết quả trước; chưa promote và chưa khẳng định đã qua C1/C2 |
| F2 train format | Nhận phần source, không nhận kết luận quá mạnh | Sửa03/04; OFF gần cấu trúc train, nhưng chưa đo multi-call. Bác việc dùng diff public hoặc <1s như queue frequency; không tự bỏ kiểm timing |
| F3 luật chọn | Nhận sự bất nhất, không nhận ngưỡng thay thế ví dụ | Giữ luật public cao nhất operator đã chốt; tách ranking/expansion/qualification, ghi cả65.40 và65.37 cùng cách diễn đạt |
| F4 hướng3 dùng GPU | Nhận cập nhật hiện trạng | #363/#364 được operator của workstream duyệt; budget0 GPU chỉ áp dụng nhánh kiến trúc trong plan này. Không kết luận vi phạm và không hủy jobs người khác |
| F5 audit khác protocol | Nhận có giới hạn | Tái sử dụng#357/#361, đóng phần thu thập hiện hữu; phần queue exposure/r_i chuẩn vẫnpartial. Không gọi3.3 của#357 là H_supported của04; không làm audit từ đầu |
| F6 p95+0.5 | Nhận | Loại gate nhiễu, dùng paired timing cùngjob; A/A có điều kiện khi quyết định phụ thuộc jitter, không bắt buộc một GPU job mới |
| F7 release/timing/CI | Nhận | Hồ sơ12 ghiNOT_READY; không coi model4B hoặc H200 là đủ; CI thiếutorch/numpy theoClaude làgap môi trường, không được báo full suite pass. Phiên docs này không cài ML hay đổi CI để lấy màu xanh |
| F8 bootstrapbaseID | Nhận | `compare_runs.py` chỉ paired row ID. Random originals duy nhất không cần công cụ mới; nếuvariants thì tiền xử lý base-level+tests trước bootstrap, chưa tuyên bố đã triển khai |
| F9 đếm trùng augfix | Nhận | Hai mô tả trong08 là một submission finalv4; giữ08 nguyên byte, ghi correction tại09. Kết luận453yếu vẫn có chứng cứ đảo chiềuA/B vàRFT độc lập |
| F10 staleness | Nhận | README/03–06/STATE cập nhật;01/07/09 giữ snapshot có nhãn lịch sử và link bản này, không để timeline cũ thành chỉ thị mới |

Các finding có disposition **không đồng nghĩa mọi finding runtime đã đóng**: queue exposure, timing chính thức và source lineage đầy đủ còn thiếu. Full current weight hashes đã thu trong D2; chưa kiểm packaged bytes hoặc khôi phục historical weight receipt.

## 6. Audit hiện hữu và workstream bên ngoài

- [#357](https://github.com/DungNguyen2203/lifemate/issues/357), [10-asr](10-asr-postopd-audit.md): +7.50 gold−ASR với planner8664 cũ, không phải phép đo OPD7; student R2 sampling T0.7 và cross-fit transcripts khác cấu hình deploy. Phần3.3 điểm loss chưa được review bằng prefix nên không phải gain có bằng chứng. Dự báo67–68 trong report là ý kiến tác giả, không phải cam kết plan.
- [#361](https://github.com/DungNguyen2203/lifemate/issues/361): J0 gồm120 random +40 targeted trên **fold801**, H_lower3.33/H_upper4.11 theo owner, chủ yếu dạng cộng hai khoản. Frame này khác original-train toàn1545; không gộp với#357 hoặc ngoại suy public. Đủ để đặt câu hỏi hẹp, chưa mở architecture.
- [#363](https://github.com/DungNguyen2203/lifemate/issues/363#issuecomment-6702080497): clean64 native OPD7 **76.3889**, Compact **50.9164**, Program JSON **35.7292**; job11124 completed23m01. Theo owner, tính cả run bị loại do leakage là0.5086 slice-giờ. Program dùng0/134 DSL expressions, nhiều lỗi parse STOP; chưa đủ để kết luận execution engine vô ích trong mọi thiết kế, nhưng **không có căn cứ đầu tư final vào protocol này**. Đây là64 mẫu train-seen chẩn đoán, không so với66.33 public. Run11120 bị loại hoàn toàn khỏi bằng chứng chất lượng.
- [#359: ASR11117 hoàn tất](https://github.com/DungNguyen2203/lifemate/issues/359#issuecomment-6702564623): beam5 WER8.81% / entity12.71%; beam10 WER8.75% / entity12.71%; vote entity13.40%. Không chạy lại probe hoặc tiếp quản selector của owner.
- [#363:11171 thất bại trước inference](https://github.com/DungNguyen2203/lifemate/issues/363#issuecomment-6702715053), không có score; owner thay bằng11187. Scheduler ghi11187COMPLETED lúc12:57:04, elapsed33m06s; chưa có quality result mới trong comment owner khi đọc. Không coi completed là qua quality gate hoặc tiếp quản hướng này.
- [#364 kết quả11173](https://github.com/DungNguyen2203/lifemate/issues/364#issuecomment-6702793580): **PASS_TECHNICAL_ONLY**, 651s; cùng11127 là2372s (39m32s). Owner báo ETA có đệm C4.35h/T4.49h mỗi seed, maxVRAM13.251GiB, **0 optimizer step**, hash LoRA không đổi; ASR cache tái dùng. 11127 trước đó NOT_READY vì ETA7.63–7.86h. Scheduler xác nhận hai job completed, không chứng nhận quality/gain. Issue364 đã đóng cho task probe; chưa có quyền train Bv2/pilot.
- Jobs10747/11118/11187 dùng3 slot lúc12:53; còn10747/11118 chạy lúc13:04. Slot trống không tự cấp quyền workload mới. Plan#367 ưu tiên **thu kết quả OPD → release evidence → đo queue còn thiếu**; không có quyền sắp lại ưu tiên toàn nhóm. Không thêm job; ngân sách bổ sung#367 đã dùng **0 slice-giờ**. Usage11118 thuộc#359, mới là elapsed1h20m07s tại snapshot, chưa phải tổng cuối.

## 7. Bằng chứng còn thiếu và cách lấy không trùng

| Thiếu | Lấy từ đâu trước | Chỉ làm thêm khi nào | Chặn kết luận nào |
|---|---|---|---|
| R2 bảy seed / R3 score | #249,10751/10519; config+journal+submission | Job lỗi thì owner quyết định recovery theo log; không submit song song | Thay66.33 |
| OFF aggregate — đã nhận | #359:66.02 gắnSHA77970d1c…; finalartifact/tail đã audit | Không còn phép đoOFF cần chạy cho final; bỏC2/C3 | GiữON theo stop/go, khôngpromoteOFF |
| Queue exposure | Raw generations nếu owner có; journal hiện không có | Instrumentation và train probe có điều kiện ở§4 | Claim về cơ chế/tần suất queue |
| Provenance bộ release mới và packaged identity | Acceptance#348 đã duyệt có điều kiện; source/SDK reconstruction và current weight hashes đã có; xem13 | Hoàn thiện binary lock, source/config/SDK manifest và kiểm bytes trong image; receipt9731 vẫn NOT_RECOVERED, không tự kế thừa score | Freeze đầy đủ/release |
| Hardware đích và thực thi guide BTC | [Rule/Guide đã kiểm](14-official-contract-20261107.md), release owner#211 | Chuẩn bị script/notebook/training bundle ngay; operator bỏ gate xác nhận A30/5090, phép đo ghi hardware thực tế | READY_FOR_SUBMISSION |
| Release environment/full suite | LocalCPU suite đã được review479tests:474pass/5skip; chưa chứng nhậnimage | Fullsuite/import/kernel trong môi trườngrelease khi được dựng; không skip vì thiếudependency | Chứng nhậnimage/GPUrelease |

**Đã bổ sung nguồn07/11:** [Rule API, Submission Guidance và Docker Guide](14-official-contract-20261107.md) đọc được, thay kết luận cũ chỉ dựa vào web tool không render portal. Guide đã nêu mount/entrypoint/timing/training reproduction/deadline. Còn hardware A30/RTX5090 khác nhau giữa hai nguồn; CUDA13.2 đáp ứng cả hai câu CUDA. Chưa có qualification thực.

## 8. Kiểm tra phiên bàn giao trước (11:48)

- `PYTHONPATH=src python -X utf8 -m unittest tests.test_planner tests.test_cli_infer tests.test_compare_runs tests.test_postopd_audit`: **33 tests OK** trên Python local. Đây là focused CPU tests cho các giả định source liên quan, không phải full suite hoặc phép đo model.
- Script audit local xác nhận các invariants của ba bộ634 mẫu và hashes ở12; không chạy SDK hoặc chấm public.
- Kiểm137 relative links trong thư mục: không có target file thiếu. Năm phase/11 task đủ dependency, AC, verification, checkpoint; `git diff --check` sạch ở phạm vi docs.
- Feedback08 SHA256 vẫn `7177c21a5e0c3a7e87a640a62a96b9ae89f9e93ed54013d1990d7a0fe49ff6b0`.
- Không thay runtime, không submit job, không build image. Full suite/CI và qualification vẫn là cổng riêng trong12; không nhận33 tests là bằng chứng release-ready.

## 9. Checkpoint trước lúc13:04 — C1 / chuẩn bị D2–E1

- C1 đã thu batch scheduler mới, đối chiếu comments#249/#359/#363/#364 và kiểm lại ba artifact cũ bằng `summarize.py`. **C1 chưa đóng**:10751/10519 chưa chạy,11118 chưa final và chưa có score owner. Không chép journal đang ghi thành kết quả cuối.
- Source9731 thực chạy từ cây `lifemate305`; source11118 từ `lifemate359`. Baseline review92b7304 không thay source lịch sử. Khôi phục inference bytes/SDK/config/runtime options tái tạo **đúng fingerprint9731**, chi tiết và giới hạn ở[12](12-release-freeze.md#6-bằng-chứng-thu-thêm-trong-phiên-thực-thi).
- D2 đã có tokenizer/config checksums và bản config release riêng đã kiểm constructor trên CPU. ASR checksum tái dùng audit7774 có matching path/metadata; chưa rehash weights hiện tại. LLM hash của audit7774 thuộc7274, **không dùng cho9730**.
- E1 đã kiểm `model_audit --help` và đọc contract hiện hành; trang BTC chưa trả nội dung thể lệ đọc được. Chưa có model loading/timing A30/image qualification. Full suite local và dependency receipt ghi ở12, không suy pass GPU từ tests CPU.
- Giữ ON trong lúc chờ. Nếu11118≤66.33 hoặc thiếu score tới10/11 12:00, kết thúc nhánh OFF cho final và bỏ C2/C3; không mở train probe để cứu candidate. Nếu cao hơn, chỉ bù evidence còn thiếu trong cap và quyền đã chốt.
- Phần “Dựa trên” cũ của#249 (gate453) và#211 (8005/lịch10/11) đã lỗi thời so với STATE/comments mới. Phiên này dùng OPD7/ON66.33, public-highest và Docker16/11; không phục hồi các giả định cũ.

## 10. Ưu tiên chất lượng theo operator, 07/11 17:37 ICT

Script/notebook phục vụ đóng gói/đo lường; bản thân chúng không tăng điểm public. Operator đã sửa ưu tiên: tăng chất lượng hướng90 trước, không làm packaging chủ động lúc này. Giữ OPD7/ON/ASR7244 public66.33; khoảng cách23.67 chưa có cách bù đã được chứng minh. Không cộng điểm từ khác split/model hoặc coi teacher diagnostic là student/public score.

| Workstream | Bằng chứng mới nhất | Việc quyết định chất lượng tiếp theo |
|---|---|---|
| R2/R3, owner#249 | Scheduler17:37:10747/48/49RUNNING;10750/51Dependency;10516chờslot,10517held;10518/19Dependency | Thu final stable outputs khi có; audit run→SHA→ownerpublicscore; cao hơn66.33 mới đổi quality incumbent |
| FTD, Duy#368, hướng riêng không takeover | Owner16:55 thay pilot513 bằng2518synthetictrainrecords,100%envtrain801;11309/11310→11311→11312 đang pending. Teacher88.66/t183c là diagnostic; chưa studentgain | Đọc kết quả pilot453 với đúng baseline9121=62.38 và ASR6462; theo protocol owner để quyết định mở rộng full training, sau đó mới xác nhận public. Không so trực tiếp với66.33/ASR7244 |
| ASRselector, owner#359 |11262chờslot; beam/voting trước không cải thiện; OFFpublic66.02 đãdừng | Chờ selector result trên train-heldout; không chạy lại probe cũ hoặc takeover selector; chỉ xét cấu hình kết hợp thực sự được đo |
| Hướng riêng#363/#364 |11242chờslot; J2 chỉPASS_TECHNICAL_ONLY,0optimizerstep | Không diễn giải khả năng chạy/nhãn teacher thành gain; không mở Bv2 hoặc direction3 tự động |

Pipeline#368 cũ11250–11253 đã bị owner hủy16:53:38; mốc “11250/11251 chạy” trong lịch mở10517 của#249 không còn xảy ra. Đã báo dependency cho owner; không tự thả hold, đổi priority hoặc can thiệp job. Cả3slot đang dùng nên không có cơ sở mở job trùng để tăng tiến độ.

Đầu ra quyết định gần nhất là **student gain trên tập chưa học**, không phải thêm source hash hoặc một Docker image. Nếu pilot không chứng minh learner gain thì phân tích lỗi trên train/heldout đúng lineage trước khi mở rộng; không tune bằng nhãn hoặc phân tích từng ca public. Mục tiêu90 vẫn là mục tiêu, không là dự báo hoặc cam kết.

Issue#368 ghi rd60/rd90 thuộc453 đã dùng rút luật teacher; t183c được owner báo chưa động tới. Vì vậy báo riêng các tập và lineage khi đọc11312, không gọi toàn453 là tập untouched cho mọi thành phần. Gain pilot/teacher và public phải giữ riêng.

Lượt kiểm này0job mới/0GPU slice-hour. Raw scheduler local: `outputs/planner_next/quality-focus-20261107/`. squeue/sacct lúc17:37:41 đọc được; scontrol đầu lỗi do stdinCRLF, query lại bằngLF lúc17:38:09 thành công và giữ cả hai receipts. Không inference/SDK/model mới; không có final10751/10519 để thu. Các snapshot trước trong13 giữ ngày giờ gốc.
