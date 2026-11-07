# 07 — Sổ nguồn và phạm vi xác minh

> **Snapshot lịch sử05/11.** Hiện trạng07/11, disposition Claude và kết quảR2/bf16 ở[11](11-current-roadmap.md); hashes đã recheck ở[12](12-release-freeze.md). Những câu “chưa có kết quả/chưa triển khai” bên dưới chỉ mô tả thời điểm snapshot, không là chỉ thị hiện hành.

## Phạm vi phiên nghiên cứu gốc #345 (lịch sử)

- Main đã fast-forward trước nghiên cứu; mốc `d4361801c69b1b7ad02b6f1122e120972953d9df`. Branch nghiên cứu `docs/345-planner-next-research`.
- Rà soát inventory toàn bộ Markdown được Git theo dõi trong docs ở mốc này: đọc nội dung bằng script để lập chỉ mục headings/trạng thái/kết quả; đọc sâu phần hiện hành và phần lịch sử liên quan. **Không tuyên bố từng dòng của toàn bộ lịch sử đã được review chuyên môn.** Bảng dưới phân biệt độ sâu; trạng thái lịch sử không dùng thay STATE/issue mới nhất.
- Đọc toàn bộ22 issue mở trước #345 và lấy comments; đọc kỹ kết quả liên quan OPD, soup, metrics, ASR, taxonomy và các phương án thất bại. Related closed issues #313/#315/#317/#232 và mô tả PR gần đây được dùng bổ sung. Snapshot issue có thể thay đổi sau ngày05/11; job IDs trong tài liệu là lịch sử, không queue live.
- Không đọc code chưa merge của đồng đội để suy trạng thái công việc. Code main dùng truy vết runtime/training; repo bên ngoài chỉ source công khai và README/report, pin commit.
- Graphify snapshot metadata cùng commit d436180, generated05/11 06:43:48Z; scope code versioned +11 docs hiện hành, không phủ toàn bộ lịch sử. Query nhóm từ audio/transcribe/history/context/planner/tool/runtime/evaluation/submission/budget; dùng JSON graph để tìm node/neighbors do CLI không trên PATH. Kiểm lại source/dòng thật trong01; edge graph chỉ hỗ trợ tìm đường, không coi hướng edge là bằng chứng execution. Không sửa graphify-out của người dùng.
- Dataset local: xác minh top-level, README, VERSION v3.2.0. Không đọc/copy/parse file trong bất kỳ `*_environment/`; không đọc nhãn public/private; không tạo model score mới.
- Đã đọc đầy đủ routing HPC và policy local trước phần kế hoạch tài nguyên; không truy cập server, không công bố nội dung policy nội bộ. Không tạo goal/subagent. Mọi thay đổi phiên này chỉ là tài liệu folder này.

## Thứ tự thẩm quyền

User instruction hiện hành + AGENTS/AUTHORIZATION > luật BTC thực sự được xác minh > STATE quyết định mới theo ngày + issue/artifact đã kiểm > mô tả code/config tại commit > lịch sử kế hoạch. Code chỉ chứng minh implementation, không chứng minh model đã chạy đúng config. README đội khác/paper khác benchmark không chứng minh điểm LifeMate.

Với luật BTC chưa truy xuất đủ từ portal, ghi rõ chưa xác minh thay vì đẩy giả định nội bộ lên thành luật. Với số đo repo chưa có artifact local, ghi đã ghi nhận thay vì đã tái lập.

## Inventory docs tracked ở mốc nghiên cứu

Mức đọc: **hiện hành sâu** = đọc các phần chính/contract đầy đủ; **chọn phần liên quan** = deep-read các mục tác động nghiên cứu, scan phần còn lại; **lịch sử/index** = rà headings/status/result để xác định liên quan và thời hiệu. Không dùng index-only làm nguồn duy nhất của kết luận định lượng.

| File | Dòng | Mức đọc / vai trò |
|---|---:|---|
| [STATE.md](../STATE.md) | 139 | hiện hành sâu |
| [architecture/data-ledger.md](../architecture/data-ledger.md) | 50 | lịch sử/index |
| [architecture/v1_2810_training-architecture.md](../architecture/v1_2810_training-architecture.md) | 158 | lịch sử/index |
| [architecture/v2.1_3110_planner-tool-la-va-state-hash.md](../architecture/v2.1_3110_planner-tool-la-va-state-hash.md) | 392 | chọn phần liên quan |
| [architecture/v2_2910_baseline-v2.md](../architecture/v2_2910_baseline-v2.md) | 736 | chọn phần liên quan |
| [architecture/v4_0111_planner-research.md](../architecture/v4_0111_planner-research.md) | 924 | chọn phần liên quan |
| [architecture/v5_0111_plan.md](../architecture/v5_0111_plan.md) | 298 | hiện hành sâu |
| [competition-lessons.md](../competition-lessons.md) | 600 | chọn phần liên quan |
| [container-contract.md](../container-contract.md) | 39 | hiện hành sâu |
| [decision-map-l3.md](../decision-map-l3.md) | 2273 | chọn phần liên quan |
| [decision-map.md](../decision-map.md) | 1050 | chọn phần liên quan |
| [final-handoff.md](../final-handoff.md) | 50 | lịch sử/index |
| [handoff/AGENTS_ADAPTATION.md](../handoff/AGENTS_ADAPTATION.md) | 81 | lịch sử/index |
| [handoff/AUTHORIZATION.md](../handoff/AUTHORIZATION.md) | 201 | hiện hành sâu |
| [handoff/CONTEXT.md](../handoff/CONTEXT.md) | 158 | lịch sử/index |
| [handoff/FINAL_AUDIT.md](../handoff/FINAL_AUDIT.md) | 55 | lịch sử/index |
| [handoff/PHASE_STATUS.md](../handoff/PHASE_STATUS.md) | 80 | lịch sử/index |
| [handoff/PHASE_TEMPLATE.md](../handoff/PHASE_TEMPLATE.md) | 96 | lịch sử/index |
| [handoff/PROMPT_NEXT_SESSION.md](../handoff/PROMPT_NEXT_SESSION.md) | 47 | lịch sử/index |
| [handoff/SESSION_HANDOFF_2026-10-28.md](../handoff/SESSION_HANDOFF_2026-10-28.md) | 124 | lịch sử/index |
| [handoff/SESSION_HANDOFF_2026-10-29.md](../handoff/SESSION_HANDOFF_2026-10-29.md) | 118 | lịch sử/index |
| [handoff/SESSION_HANDOFF_2026-10-30.md](../handoff/SESSION_HANDOFF_2026-10-30.md) | 204 | lịch sử/index |
| [handoff/SESSION_HANDOFF_2026-11-03.md](../handoff/SESSION_HANDOFF_2026-11-03.md) | 185 | hiện hành sâu |
| [handoff/reports/P00.md](../handoff/reports/P00.md) | 94 | lịch sử/index |
| [handoff/reports/P01.a.md](../handoff/reports/P01.a.md) | 78 | lịch sử/index |
| [handoff/reports/P01.b.md](../handoff/reports/P01.b.md) | 101 | lịch sử/index |
| [handoff/reports/P01.md](../handoff/reports/P01.md) | 49 | lịch sử/index |
| [handoff/reports/P02.md](../handoff/reports/P02.md) | 22 | lịch sử/index |
| [handoff/reports/P03.md](../handoff/reports/P03.md) | 30 | lịch sử/index |
| [handoff/reports/P04.md](../handoff/reports/P04.md) | 26 | lịch sử/index |
| [handoff/reports/P05.md](../handoff/reports/P05.md) | 19 | lịch sử/index |
| [handoff/reports/P06.md](../handoff/reports/P06.md) | 18 | lịch sử/index |
| [handoff/reports/P07.md](../handoff/reports/P07.md) | 23 | lịch sử/index |
| [handoff/reports/P08.md](../handoff/reports/P08.md) | 21 | lịch sử/index |
| [handoff/reports/P09.md](../handoff/reports/P09.md) | 18 | lịch sử/index |
| [handoff/reports/P10.md](../handoff/reports/P10.md) | 21 | lịch sử/index |
| [handoff/reports/P11.md](../handoff/reports/P11.md) | 20 | lịch sử/index |
| [handoff/reports/P12.md](../handoff/reports/P12.md) | 21 | lịch sử/index |
| [handoff/reports/P13.md](../handoff/reports/P13.md) | 24 | lịch sử/index |
| [handoff/reports/P14.md](../handoff/reports/P14.md) | 22 | lịch sử/index |
| [handoff/reports/P15.md](../handoff/reports/P15.md) | 19 | lịch sử/index |
| [handoff/reports/P16.md](../handoff/reports/P16.md) | 21 | lịch sử/index |
| [handoff/reports/P17.md](../handoff/reports/P17.md) | 21 | lịch sử/index |
| [handoff/reports/P18.md](../handoff/reports/P18.md) | 18 | lịch sử/index |
| [handoff/reports/P19.md](../handoff/reports/P19.md) | 24 | lịch sử/index |
| [handoff/reports/P20.md](../handoff/reports/P20.md) | 28 | lịch sử/index |
| [handoff/reports/P20a.md](../handoff/reports/P20a.md) | 26 | lịch sử/index |
| [handoff/reports/P21.md](../handoff/reports/P21.md) | 44 | lịch sử/index |
| [handoff/reports/P22a.md](../handoff/reports/P22a.md) | 20 | lịch sử/index |
| [handoff/reports/P22b.md](../handoff/reports/P22b.md) | 21 | lịch sử/index |
| [handoff/reports/P22c.md](../handoff/reports/P22c.md) | 59 | lịch sử/index |
| [handoff/reports/P22d.md](../handoff/reports/P22d.md) | 64 | lịch sử/index |
| [handoff/reports/P23.md](../handoff/reports/P23.md) | 6 | lịch sử/index |
| [handoff/reports/P24-P27.md](../handoff/reports/P24-P27.md) | 17 | lịch sử/index |
| [handoff/reports/P28.md](../handoff/reports/P28.md) | 6 | lịch sử/index |
| [handoff/reports/P30.md](../handoff/reports/P30.md) | 79 | lịch sử/index |
| [hpc-execution.md](../hpc-execution.md) | 97 | lịch sử/index |
| [implementation-log.md](../implementation-log.md) | 16 | lịch sử/index |
| [local-data-setup.md](../local-data-setup.md) | 50 | lịch sử/index |
| [local-toolchain.md](../local-toolchain.md) | 60 | lịch sử/index |
| [roadmap.md](../roadmap.md) | 39 | lịch sử/index |
| [superpowers/plans/2026-10-26-lifemate-P00.md](../superpowers/plans/2026-10-26-lifemate-P00.md) | 60 | lịch sử/index |
| [superpowers/plans/2026-10-26-lifemate-P01.md](../superpowers/plans/2026-10-26-lifemate-P01.md) | 39 | lịch sử/index |
| [superpowers/plans/2026-10-26-lifemate-end-to-end-phases.md](../superpowers/plans/2026-10-26-lifemate-end-to-end-phases.md) | 390 | lịch sử/index |
| [superpowers/plans/2026-10-26-lifemate-starter.md](../superpowers/plans/2026-10-26-lifemate-starter.md) | 85 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P01.a.md](../superpowers/plans/2026-10-27-lifemate-P01.a.md) | 48 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P01.b.md](../superpowers/plans/2026-10-27-lifemate-P01.b.md) | 79 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P02.md](../superpowers/plans/2026-10-27-lifemate-P02.md) | 29 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P03.md](../superpowers/plans/2026-10-27-lifemate-P03.md) | 29 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P04.md](../superpowers/plans/2026-10-27-lifemate-P04.md) | 28 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P05.md](../superpowers/plans/2026-10-27-lifemate-P05.md) | 21 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P06.md](../superpowers/plans/2026-10-27-lifemate-P06.md) | 15 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P07.md](../superpowers/plans/2026-10-27-lifemate-P07.md) | 25 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P08.md](../superpowers/plans/2026-10-27-lifemate-P08.md) | 29 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P09.md](../superpowers/plans/2026-10-27-lifemate-P09.md) | 23 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P10.md](../superpowers/plans/2026-10-27-lifemate-P10.md) | 22 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P11.md](../superpowers/plans/2026-10-27-lifemate-P11.md) | 18 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P12.md](../superpowers/plans/2026-10-27-lifemate-P12.md) | 19 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P13.md](../superpowers/plans/2026-10-27-lifemate-P13.md) | 9 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P14.md](../superpowers/plans/2026-10-27-lifemate-P14.md) | 9 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P15.md](../superpowers/plans/2026-10-27-lifemate-P15.md) | 8 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P16.md](../superpowers/plans/2026-10-27-lifemate-P16.md) | 9 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P17.md](../superpowers/plans/2026-10-27-lifemate-P17.md) | 8 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P18.md](../superpowers/plans/2026-10-27-lifemate-P18.md) | 8 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P19.md](../superpowers/plans/2026-10-27-lifemate-P19.md) | 8 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P20.md](../superpowers/plans/2026-10-27-lifemate-P20.md) | 8 | lịch sử/index |
| [superpowers/plans/2026-10-27-lifemate-P22a.md](../superpowers/plans/2026-10-27-lifemate-P22a.md) | 9 | lịch sử/index |
| [superpowers/plans/2026-10-28-lifemate-P30-P37.md](../superpowers/plans/2026-10-28-lifemate-P30-P37.md) | 164 | lịch sử/index |
| [superpowers/specs/2026-10-26-lifemate-end-to-end-scope.md](../superpowers/specs/2026-10-26-lifemate-end-to-end-scope.md) | 74 | lịch sử/index |
| [superpowers/specs/2026-10-26-lifemate-starter-design.md](../superpowers/specs/2026-10-26-lifemate-starter-design.md) | 42 | lịch sử/index |
| [training-architecture.md](../training-architecture.md) | 158 | lịch sử/index |
| [training-plan.md](../training-plan.md) | 215 | lịch sử/index |

Tổng **92** Markdown tracked trước khi thêm folder nghiên cứu này. File untracked của người dùng và kế hoạch đang dở không bị ghi đè. Những file chưa đọc sâu không được dùng làm nguồn duy nhất để thay STATE.

## Nguồn issue/PR cho các kết luận chính

| Kết luận | Nguồn |
|---|---|
| OPD7 public 66,33, jobs/artifact/partial | [#249](https://github.com/DungNguyen2203/lifemate/issues/249), [PR344](https://github.com/DungNguyen2203/lifemate/pull/344) |
| Seed/public khác với fold, thay gate | [#208](https://github.com/DungNguyen2203/lifemate/issues/208), [#237](https://github.com/DungNguyen2203/lifemate/issues/237), STATE quyết định03–05/11 |
| Error taxonomy và teacher/student | [#313](https://github.com/DungNguyen2203/lifemate/issues/313), [#317](https://github.com/DungNguyen2203/lifemate/issues/317) |
| Semantic ambiguity, guard không đủ | [#315](https://github.com/DungNguyen2203/lifemate/issues/315), [#320](https://github.com/DungNguyen2203/lifemate/issues/320) |
| Oracle/passk, ASR headroom | [#235](https://github.com/DungNguyen2203/lifemate/issues/235), [#263](https://github.com/DungNguyen2203/lifemate/issues/263) |
| Synthetic apps, data-quality gate | [#325](https://github.com/DungNguyen2203/lifemate/issues/325), [PR337](https://github.com/DungNguyen2203/lifemate/pull/337) |
| Docker hiện tại không là A30 qualification | [#211](https://github.com/DungNguyen2203/lifemate/issues/211), [PR314](https://github.com/DungNguyen2203/lifemate/pull/314) |
| Survey nguồn cũ cần kiểm lại | [PR309](https://github.com/DungNguyen2203/lifemate/pull/309), competition-lessons |

## Các phần còn cần bằng chứng sau lần sửa #352

1. Rank16/alpha32 và config public9731 đã kiểm; full SHA submission do operator cung cấp. Còn thiếu tự kiểm toàn constituent hashes/trace coverage và phân rã lỗi post-OPD, không gọi dữ liệu full1545 là clean.
2. Đã đọc scheduler/log/config server read-only tối05/11. Queue sẽ thay đổi; trước launch cần evidence mới về slot/quota/profile/backend. Không có job research mới từ phiên sửa plan.
3. Queue OFF chưa triển khai/đo; plan-token overhead và false-veto của evidence chưa đo và đã hoãn khỏi final.
4. Gain kiến trúc sau đối chứng cùng teacher/data/seed; chưa có gain được đo.
5. Exact Docker contract BTC và A30 tail end-to-end cho artifact cuối; H200/CPU Docker smoke không thay thế.
6. License của repo/data ngoài chưa rõ: không copy/import trước khi được xác minh. Chỉ giữ model hiện có và implementation tự viết trong phạm vi được duyệt.

## Checklist bàn giao research

- [x] Ba hướng so sánh cùng tiêu chí; bản sửa chọn hướng2, hướng3 hoãn theo điều kiện.
- [x] Phân biệt public/proxy/oracle/target90; không hứa90 hoặc cộng gain giả định.
- [x] Flow source có file/dòng; taxonomy gắn điều kiện đo.
- [x] Paper có baseline/metric/giới hạn; repo pin commit và license status.
- [x] Thiết kế queue có ngữ nghĩa, config flag, metadata, scope; evidence là research chưa triển khai.
- [x] Phase/task S/M có dependencies, acceptance, verification, resources, artifacts, rollback.
- [x] Một ToolEnv, không history replay/hidden state; gold ngoài inference; public không tune.
- [x] Runtime30s/params/context/offline và deadline16/11 có gate riêng.
- [x] Chưa sửa pipeline, chưa train, chưa nộp bài; tài liệu sẵn để review decision.

Kiểm tra Markdown/link/scope và kết quả suite của phiên research được ghi trong PR/#345; đó là kiểm tra tài liệu và regression hiện hữu, không xác nhận planner mới đã được triển khai hay đạt điểm cao hơn.

### Kiểm tra thực tế cuối phiên gốc #345 — không phải kết quả kiểm bản sửa

- 8 file Markdown;20 task P0.1–P5.4; các link tương đối trong8 file đều resolve tới file có thật.
- Full suite tại source snapshot d436180, local Python3.13: **471 tests,3 errors,20 skipped**. Ba lỗi đều `ModuleNotFoundError: torch`: import `tests.test_generate_synth`, `tests.test_probe_fla`, và NF4 config trong `tests.test_llm_backend`. Không sửa test/code hoặc cài ML stack chỉ để làm báo cáo xanh; suite **chưa pass** ở môi trường này. Traceback worker `weights missing` là fixture negative test, không phải model thật của nghiên cứu bị hỏng.
- Refresh GitHub cuối phiên: main `66705642c8a233c63003c5fad5028ae6f012eaf3` (07:46UTC), PR346 sửa parser OPD extra-catalog, PR347 ghi dump10287 thay9907. Chỉ đọc mô tả PR đã merge; không thay snapshot source anchors hoặc gọi Graphify cũ là graph của main mới. Chưa có thay đổi baseline66,33 trong refresh này.
- [Decision348](https://github.com/DungNguyen2203/lifemate/issues/348) đã mở để review scope/gates; không có triển khai được duyệt từ việc tạo issue.

## Kiểm lại theo feedback08, issue352

- Main27aa9b5 sauPR351; feedback08 đã được track và sửa rank trong STATE. Bản feedback local trùng byte với bản origin, được bảo toàn; không sửa08.
- Đọc feedback đầy đủ, đối chiếu STATE/issue#249 và source main: planner queue/whole-turn validation, recorder, models options, teacher KD alignment/loss. Không xem code chưa merge để suy công việc đồng đội.
- Đã kiểm server read-only khoảng20:49–20:52ICT ngày05/11: scheduler/state, adapter config, public config, header/tail log cần thiết. Chỉ đưa kết luận phù hợp plan vào06/09; không đưa account/endpoint/raw infrastructure vào repo. Không chạy compute/test/install trên login, không submit/cancel/đổi dependency.
- Config/rank kiểm được không đồng nghĩa tự tái lập public66,33; full submission SHA và counts được dẫn rõ từ operator. Chưa làm post-OPD annotation hoặc chạy queue A/B.
- Đọc thêm paper Distilling step-by-step §3.2 và kiểm lại GKD; dùng để giới hạn phương án nghiên cứu, không để hứa gain. Repo ngoài giữ pin cũ, không tuyên bố đã refresh toàn bộ survey.
- Áp dụng receiving-code-review, planning-and-task-breakdown, documentation và routing UIT; không goal/subagent, không sửa STATE/pipeline/weights.
- Các file README/01–07 được sửa,09 mới;08 nguyên trạng. Chi tiết nhận/không nhận từng ý nằm ở09. Verification docs của bản sửa được ghi ở PR/#352 sau khi chạy thực tế; kiểm lịch sử bên trên không thay cho verification mới.

### Verification bản sửa

- Kiểm10 Markdown files: **115 link tương đối hợp lệ**, code fences cân bằng,15 task đúng thứ tựP0.1–P5.2 và6 checkpointC0–C5. `git diff --check -- docs/planner-next-20261105` pass.
- SHA256 feedback08 không đổi: `7177c21a5e0c3a7e87a640a62a96b9ae89f9e93ed54013d1990d7a0fe49ff6b0`.
- `python -X utf8 -m unittest tests.test_planner tests.test_cli_infer tests.test_inference_one tests.test_compare_runs`: **37 tests, OK**. Đây là kiểm hành vi hiện có phục vụ các nhận định source; không chứng minh queueOFF đã được viết hay thắng.
- Không chạy lại full suite cho docs-only diff; lỗi dependency của lần full-suite lịch sử đã ghi phía trên, không đổi thành tuyên bố full suite xanh.
- Refresh trạng thái server21:19ICT05/11 xác nhận kết luận vận hành trong06 vẫn giữ; không có score round2 mới được xác minh. Không có thao tác thay đổi job.
