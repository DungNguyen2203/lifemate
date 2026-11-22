# 10 — Kiểm chứng độc lập plan planner-next (Claude)

## Lần kiểm 1 — 07/11/2026 ~10:57–12:30 ICT

- **Người kiểm:** Claude Code (Opus 5.5) cho DungTruong1610, issue [#365](https://github.com/DungNguyen2203/lifemate/issues/365), branch `docs/365-plan-verification`.
- **Source SHA được kiểm:** main `92b73041c3c7dd9fea75d2ef756b3072991c5c83` (sau [PR362](https://github.com/DungNguyen2203/lifemate/pull/362)). Plan được merge ở [PR353](https://github.com/DungNguyen2203/lifemate/pull/353), merge commit `cae91a508edd74eb731b416bb9335b2acf426201` (xác nhận qua `gh pr view 353`, merged 05/11 15:25Z).
- **Phạm vi:** README và 01–09 của thư mục này; code main ở SHA trên; issue/PR công khai; artifact có sẵn trên máy kiểm. **Không** sửa plan, pipeline, STATE, CI, weights; không train, không submit/hủy/hold job.
- **Giới hạn lớn nhất:** truy cập HPC read-only **bị chặn bởi permission của phiên** (SSH bị từ chối trước khi kết nối). Mọi trạng thái job dưới đây lấy từ issue/README, **chưa xác minh live**. Không vòng qua lệnh chặn.

Nhãn: **VERIFIED** = tự kiểm trên source/artifact/issue; **CONTRADICTED** = nguồn hiện hành nói khác; **STALE** = đúng lúc viết, nay đã đổi; **UNVERIFIED** = chưa tự kiểm được (ghi lý do).

---

## 1. Kết luận

| Mặt | Verdict | Lý do ngắn |
|---|---|---|
| Tài liệu (lập luận, ràng buộc, cấm đoán) | **READY WITH CONDITIONS** | Lập luận chọn hướng 2 có căn cứ; các ràng buộc dữ liệu/SDK/timeout đúng với code. Nhưng P0–P2 đã bị thực tế vượt qua (F1, F4) và thiếu một luật chọn public nhất quán (F3). Cần một addendum, không cần viết lại |
| Workstream OPD vòng 2/3 + soup (P3) | **READY WITH CONDITIONS** | Vòng 2 đạt 65.40 (2 seed) và đang chạy seed 3–7; điều kiện: ghi luật chọn cuối cùng trước khi có điểm 7 seed (F3) |
| Audit post-OPD (P0) | **Đã chạy một phần, khác protocol 04** | #357 và #361 đã làm; cần đóng P0 bằng ghi chú lệch protocol (F5) |
| Queue OFF (P1–P2) | **NOT READY theo plan; thực tế đã chạy public** | Cờ đã merge (#360), job public 11118 nộp mà chưa qua metadata/stress/review/decision (F1). Giả định "OFF đổi phân phối trạng thái" ngược với cách train (F2) |
| Hướng 3 | **Hoãn khỏi final: giữ** | Điều kiện 2 và 3 trong 08 §4 chưa có; điều kiện 1 sát ngưỡng (#361). Nhưng đã có GPU chạy cho các probe kiểu hướng 3 ngoài plan (F4) |
| Release 16/11 | **NOT READY (đúng như dự kiến lúc này)** | Docker còn image soup5; A30 chưa đo; tail OPD-family 25.6–29.3s trên MIG, vượt lề nội bộ 25s; CI main đỏ mọi lần chạy (F7) |

**Đề xuất:** tiếp tục hướng 2. Không có bằng chứng mới đủ để đổi hướng.

---

## 2. Snapshot hiện tại và thay đổi từ 05/11

| Mục | 05/11 21:19 (handover) | 07/11 (nguồn) | Trạng thái |
|---|---|---|---|
| main | `cae91a5` (PR353) | `92b7304`; 9 commit mới (PR354–362) | VERIFIED (`git log`) |
| Bản chính | OPD7 66.33 | Vẫn OPD7 66.33 (#249 07/11 03:05Z) | VERIFIED theo issue |
| OPD vòng 2 (2 seed) | train đang chạy | public **65.40**, +0.97 so 64.43; 627 ok + 7 lỗi bước; p50/p95/max 8.7/16.3/25.6s; 240/634 dòng khác OPD7 | VERIFIED theo #249/README:55, :194 |
| Thầy bf16 (2 seed) | — | public **65.37**, +0.94 so 64.43, ghi "hoà <2", giữ NF4; 630 ok/4 lỗi; max 29.3s | VERIFIED theo #249/README:56, :197 |
| Seed 3–7 vòng 2 | — | 10745 xong, 10746 chạy, 10747–10749 hold tự thả → soup 10750 → public 10751 | Theo #249/#359, **live UNVERIFIED** |
| Vòng 3 | — | rollout 10511–10514, dump 10515 (chạy lúc 06/11 18:06), train 10516/10517 hold | Theo #249, live UNVERIFIED |
| Queue OFF | "chưa có flag" | **Đã có** `queue_turns` (PR360); public **11118** (OPD7 + `QUEUE=0`) đã nộp, chưa có điểm | VERIFIED code; job theo #359 |
| Audit post-OPD | chưa làm | #357 (`10-asr-postopd-audit.md`, `training/postopd_audit.py`) và #361 J0 (Duy) đã chạy | VERIFIED theo file/issue |
| Probe kiểu hướng 3 | 0 GPU | #363 (11120 bị dừng vì lộ gold-prefix, thay bằng 11124), #364 (11125 J2 probe) | Theo issue, live UNVERIFIED |
| Decision #348 | chờ duyệt | **vẫn OPEN, chưa có comment duyệt** | VERIFIED (`gh issue view 348`) |
| STATE | header 05/11 | header vẫn 05/11; chỉ thêm rủi ro ASR +7.50; không ghi 65.40/65.37 hay quyết định mở 7 seed vòng 2 | VERIFIED (`git diff cae91a5 92b7304 -- docs/STATE.md`) |
| CI main | lỗi torch/numpy ở PR353 | **vẫn đỏ** ở cả 5 lần chạy gần nhất; 477 tests, 5 errors (thiếu torch/numpy) | VERIFIED (`gh run list/view`) |

Các mốc baseline (Qwen3.5-4B, PhoWhisper-large 7244, r16/alpha32, v3, think bước 0 budget 64, greedy, 448, retries 1, snaps 4 loại) **không đổi** trong source/STATE. Hạn 16/11 23:59 Docker, Docker chỉ build ngày cuối: không đổi (STATE:10, :83).

---

## 3. Coverage matrix

### 3.1 Theo file

| File | Đã đọc | Kết quả tổng | Ghi chú chính |
|---|---|---|---|
| README | toàn bộ | Phần lớn VERIFIED; mốc main và trạng thái STALE | README:5 vẫn ghi mốc `27aa9b5`; README:20 "chỉ triển khai sau khi phạm vi được duyệt" bị thực tế vượt (F1) |
| 01 | toàn bộ | VERIFIED (code anchors, KD, recorder); trạng thái job STALE | 01:101 "chưa có public round2" → nay 65.40 |
| 02 | toàn bộ | Không tái kiểm paper (xem §8.3); không ảnh hưởng quyết định | Quyết định dựa trên bằng chứng nội bộ, đúng như 02:5 tự nói |
| 03 | toàn bộ | Ngữ nghĩa OFF VERIFIED theo code mới; tên cờ CONTRADICTED; giả định phân phối trạng thái cần sửa (F2) | 03:21 `planner_queue_enabled` → thực tế `queue_turns` |
| 04 | toàn bộ | Thiết kế chống chọn mẫu tốt; guard timing khó đo (F6); bootstrap theo base ID chưa có công cụ (F8) | |
| 05 | toàn bộ | 15 task/6 checkpoint đếm đúng; P0/P1/P2 bị thực tế đi khác (F1, F5) | |
| 06 | toàn bộ | Ưu tiên đúng; "0 GPU hướng 3" CONTRADICTED bởi #363/#364 (F4); trạng thái job STALE | |
| 07 | toàn bộ | Verification lịch sử khớp; link nay 117/117 hợp lệ (gồm file 10 của #357) | |
| 08 | toàn bộ | Phần lớn đúng; một dẫn chứng 453 dùng trùng một bài public (F9) | Không sửa file |
| 09 | toàn bộ | Phản hồi phần lớn đúng; bỏ sót F2, F9 | |

### 3.2 Claim quan trọng cho quyết định

| Claim | Vị trí | Nguồn kiểm | Kết quả | Tác động |
|---|---|---|---|---|
| Queue dùng khi call trước `executed`, `ok`, `done≠false` và key khớp | 03:19, 01:116 | [planner.py:64-66, :122-124](https://github.com/DungNguyen2203/lifemate/blob/92b73041c3c7dd9fea75d2ef756b3072991c5c83/src/lifemate/planner.py#L64-L66) | VERIFIED | — |
| `output_contract.queue` chỉ là mô tả; cần cờ thật | 03:21 | [models.py:35](https://github.com/DungNguyen2203/lifemate/blob/92b73041c3c7dd9fea75d2ef756b3072991c5c83/src/lifemate/models.py#L35) | **STALE**: cờ `queue_turns` đã có (default True), `QUEUE=0` trong `hpc/public_run.sbatch:42-43`, `hpc/e2e_dev.sbatch:51-52` | P1.1 thực chất đã làm |
| OFF vẫn validate cả generation, chỉ bỏ tail | 03:25-26 | [planner.py:81-101](https://github.com/DungNguyen2203/lifemate/blob/92b73041c3c7dd9fea75d2ef756b3072991c5c83/src/lifemate/planner.py#L81-L101): `_checked` cả turn rồi `calls[:1]` | VERIFIED; retry, rationale bước 0, reset cache theo sample giữ nguyên | — |
| Tail bị bỏ không vào history/SDK log | 03:26 | tail chỉ nằm trong `self._queue`, bị ghi đè; agent chỉ execute call được trả về | VERIFIED bằng đọc code; test [test_planner.py:142-148](https://github.com/DungNguyen2203/lifemate/blob/92b73041c3c7dd9fea75d2ef756b3072991c5c83/tests/test_planner.py#L142-L148) chỉ phủ ca 2 call thành công | Thiếu test ca tail không hợp lệ, ask ở call đầu |
| OFF có thể đổi phân phối trạng thái theo hướng xấu | README:27, 09:46 | [prepare_planner_data.py:68-75](https://github.com/DungNguyen2203/lifemate/blob/92b73041c3c7dd9fea75d2ef756b3072991c5c83/training/prepare_planner_data.py#L68-L75), [train_planner.py:303, :321, :338](https://github.com/DungNguyen2203/lifemate/blob/92b73041c3c7dd9fea75d2ef756b3072991c5c83/training/train_planner.py#L321) | **CONTRADICTED về hướng**: SFT và OPD đều train đúng một call + `<|im_end|>` mỗi bước, sau observation thật. OFF khớp train; tail của ON mới là hành vi chưa được train (F2) | Đổi kỳ vọng và cách đo |
| Recorder không đủ để biết queue-hit; không suy từ thời gian | 01:117, 03:49 | [inference.py:37-70, :102-104](https://github.com/DungNguyen2203/lifemate/blob/92b73041c3c7dd9fea75d2ef756b3072991c5c83/src/lifemate/inference.py#L102-L104): chỉ ghi decisions + llm_step_seconds; `planner.generations` có nhưng không vào trace | VERIFIED. Thêm: `benchmark.py:12, :27-29` **đang** suy queued call từ thời gian < 1s | Đúng điều plan cảnh báo; đừng dùng số `queued_calls` của benchmark làm bằng chứng |
| `chain_fingerprint` chỉ đếm | 01:118, 04:96 | [train_planner.py:351-353, :377-378](https://github.com/DungNguyen2203/lifemate/blob/92b73041c3c7dd9fea75d2ef756b3072991c5c83/training/train_planner.py#L351-L353) | VERIFIED: chains/tokens/targets; không hash token IDs/masks | Rủi ro cho mọi dump KD mới, kể cả vòng 3 |
| Header `kd_weight: 0.0` không phản ánh loss OPD | 01:119, 04:96 | [train_planner.py:406-409, :420-421](https://github.com/DungNguyen2203/lifemate/blob/92b73041c3c7dd9fea75d2ef756b3072991c5c83/training/train_planner.py#L420-L421): header ghi `vars(args)`, loss dùng 1.0 cho chain OPD có teacher; chain gold vẫn CE | VERIFIED | — |
| Timeout không mặc nhiên 0 điểm | README:29, 09:28 | `public_run.sbatch:49 --partial-rows`; [batch.py:59-69](https://github.com/DungNguyen2203/lifemate/blob/92b73041c3c7dd9fea75d2ef756b3072991c5c83/src/lifemate/batch.py#L59-L69); [inference.py:98-100](https://github.com/DungNguyen2203/lifemate/blob/92b73041c3c7dd9fea75d2ef756b3072991c5c83/src/lifemate/inference.py#L98-L100) | VERIFIED: dòng partial mang SDK log/hash thật, scorer chấm theo state thật | 09 đúng khi không nhận "mỗi timeout mất trọn điểm" |
| Lỗi bước ("step-limit") giữ partial | 01:78 | [agent.py:200](https://github.com/DungNguyen2203/lifemate/blob/92b73041c3c7dd9fea75d2ef756b3072991c5c83/src/lifemate/agent.py#L200) | VERIFIED; `max_steps` đếm call, nên OFF không làm tăng số dòng lỗi bước | — |
| OPD7: r16/alpha32 | 01:13 | STATE:81 (PR351) | VERIFIED theo STATE; adapter_config **UNVERIFIED** (trên server) | — |
| SHA submission OPD7 `2d56c576…` | 01:10 | file không có trên máy kiểm (`outputs/public/` chỉ có final_v2) | **UNVERIFIED** (thiếu artifact cục bộ ≠ không tồn tại) | Release cần rehash |
| 66.33−63.21 = OPD + seed; OPD 2 seed +1.22; 7 vs 2 seed +1.90 | README:26, 01:121 | STATE:5, :80, :84 | VERIFIED số học và nguồn | — |
| Vòng 2/3 chỉ thay khi thắng theo STATE | README:15, 04:91 | STATE:80 "thắng 64.43 ở 2 seed thì làm 7 seed"; README:55-56 | VERIFIED; nhưng luật "thắng" áp dụng không nhất quán (F3) | |
| 453 không dự báo public | 08:20-25, 04:83 | STATE:88, :92, :93 | VERIFIED về kết luận; dẫn chứng đếm trùng một bài public (F9) | — |
| Max OPD7 28.6s | 01:10 | operator/#249 | VERIFIED theo nguồn; nay có thêm 25.6s (vòng 2), 29.3s (bf16) | Tail sát 30s (F7) |
| 32×2 + 120×2 lượt ≤ 2.53h nếu 30s/lượt | 06:22 | số học: 304×30s = 2.53h | VERIFIED; ở p50 ~9–11s thì ~0.8–0.95h + load/scoring | Khả thi trong 2 slice-giờ |
| Link tương đối hợp lệ | 07:175 | script kiểm link (§8) | VERIFIED: 117/117 (11 file, sau khi có file 10 của #357) | — |
| 37 focused tests pass | 07:177 | chạy lại 5 module | VERIFIED tương đương: 40 tests OK (thêm `test_postopd_audit`) | Không chứng minh queue OFF thắng |

---

## 4. Findings

Không có P0: không thấy vi phạm dữ liệu/SDK trong code main hoặc rủi ro làm hỏng bản bảo đảm OPD7 ngay lập tức.

### P1

**F1 — Queue OFF đã đi thẳng lên public, bỏ qua P1.2–P2.3 và decision.**
- Vị trí: 05:51-121 (P1–P2, C1/C2), 04:52-79, README:20; thực tế ở [#359](https://github.com/DungNguyen2203/lifemate/issues/359), [PR360](https://github.com/DungNguyen2203/lifemate/pull/360).
- Bằng chứng: cờ `queue_turns` merge 06/11 (PR360, "Refs #359", không nhắc #348). Job dev291 10759 chết vì base `planner_8005/merged` đã bị dọn; thay bằng **11118 = public queue OFF trên `wise_9730`**. Chưa có metadata generation (P1.2), stress32, paired120, review C1/C2. #348 vẫn mở, chưa có duyệt. STATE:70 chốt "output contract của planner (P12, P13)", và queue là hành vi P13.
- Tác động: điểm 11118 chỉ là một phép đo public tổng, cùng mức nhiễu ±1.5 (STATE:139). Theo luật "bản public cao hơn làm bản chính" (STATE:83), một điểm cao do nhiễu có thể đổi một mục đã chốt mà không qua decision. Không có số timing paired để biết OFF có đẩy tail không.
- Sửa tối thiểu: owner #359 ghi rõ trong #348/#359 rằng 11118 là **xác nhận tổng, không phải promote**. Muốn đưa OFF vào final thì: (a) decision #348 được duyệt cho mục §4, (b) kiểm tail của chính run 11118 (p95/max, số mẫu > 25s) so với 9731, (c) đếm số mẫu có decisions khác 9731 (CPU, không cần nhãn).
- Kiểm để đóng: điểm và timing 11118; comment duyệt hoặc từ chối trên #348.

**F2 — Giả định rủi ro của queue OFF ngược với cách model được train; kỳ vọng ảnh hưởng nhỏ.**
- Vị trí: README:27, 03:16, 04:62-65, 09:46.
- Bằng chứng: mỗi example train là một bước, observation của các call trước là kết quả thật, target là đúng **một** `<tool_call>` + `<|im_end|>` ([prepare_planner_data.py:68-75](https://github.com/DungNguyen2203/lifemate/blob/92b73041c3c7dd9fea75d2ef756b3072991c5c83/training/prepare_planner_data.py#L68-L75), [train_planner.py:321, :338](https://github.com/DungNguyen2203/lifemate/blob/92b73041c3c7dd9fea75d2ef756b3072991c5c83/training/train_planner.py#L321)). OPD dùng cùng `build_examples` (train_planner.py:86-94). Messages lúc inference render mỗi observation thành một lượt assistant một call ([context_builder.py:195-199](https://github.com/DungNguyen2203/lifemate/blob/92b73041c3c7dd9fea75d2ef756b3072991c5c83/src/lifemate/context_builder.py#L195-L199)), giống train.
- Suy luận (chưa đo): model đã được dạy dừng sau một call, nên turn nhiều call hiếm. OFF chỉ đổi những mẫu đó, và ở đó OFF đưa model về đúng trạng thái đã train. Rủi ro "thêm generation làm tail xấu" chỉ lớn nếu turn nhiều call phổ biến. Paired120 trên train in-sample nhiều khả năng ra Δ ≈ 0 với rất ít mẫu đổi, nên P(Δ>0) ≥ 0.8 sẽ không có nghĩa.
- Sửa tối thiểu: trước khi chi GPU cho P2, đo **tần suất turn nhiều call**. Cách rẻ nhất: ghi `planner.generations` (hoặc số call mỗi generation) vào trace, đúng P1.2; hoặc đếm mẫu có decisions khác nhau giữa 11118 và 9731. Sửa 03/09 để nói OFF khớp phân phối train.
- Kiểm để đóng: số mẫu có ≥ 2 call trong một generation trên một run OPD7.

**F3 — Luật "thắng/hoà" trên public không nhất quán, và nằm trong mức nhiễu.**
- Vị trí: 04:89-94, 05:131-133; README:55-56, :194, :197; STATE:80, :139.
- Bằng chứng: vòng 2 **+0.97** được ghi "vòng 2 thắng" và mở 5 seed (mỗi seed ~13h); thầy bf16 **+0.94** cùng bảng được ghi "hoà < 2". STATE:139 ghi public dao động ±1.5. Lý do giữ NF4 còn có chi phí (README:197), nhưng luật không được viết ra.
- Tác động: lựa chọn vòng 2 dựa trên Δ nằm trong nhiễu. Bước P3.3 (7 seed vòng 2 so 66.33) sẽ gặp lại vấn đề: Δ < 1.5 thì chọn theo nhiễu. Nhiều bài public nối tiếp (vòng 2, bf16, queue OFF, ASR, vòng 3) làm tăng xác suất chọn bản cao do may.
- Sửa tối thiểu: viết một luật duy nhất **trước** khi có điểm 10751/10519, ví dụ: Δ ≥ ngưỡng nhiễu thì đổi; Δ trong nhiễu thì giữ incumbent hoặc chọn bản có nhiều seed/ít thay đổi hơn; ghi kèm số dòng khác nhau. Ghi luật vào STATE qua PR của owner #249.
- Kiểm để đóng: STATE §5 có luật và ghi 65.40/65.37.

**F4 — Công việc kiểu hướng 3 đang dùng GPU ngoài plan.**
- Vị trí: 06:20 ("0 GPU trước final"), 03:95-102, 05:197-204; thực tế [#361](https://github.com/DungNguyen2203/lifemate/issues/361), [#363](https://github.com/DungNguyen2203/lifemate/issues/363), [#364](https://github.com/DungNguyen2203/lifemate/issues/364).
- Bằng chứng: J0 (11100, ~0.66 slice-giờ) cho **H_lower 3.33 / H_upper 4.11 trên 120 mẫu ngẫu nhiên fold801**, review không nhãn rồi mới đối chiếu, tập trung vào một dạng lỗi (tổng hai khoản). #363 dùng tới 2 slice-giờ cho arm "chương trình JSON có nguồn + executor"; #364 thêm 1 giờ probe Bv2. Các issue ghi người dùng cho phép.
- Tác động: điều kiện 1 của 08 §4 nay **sát ngưỡng** trên một frame khác #357 (3.3/100, in-sample T0.7, chưa kiểm sửa được). Plan và #348 không phản ánh các job này, nên thứ tự slot giữa OPD seed 3–7, vòng 3, ASR (#359) và probe của Duy không được ghi ở đâu.
- Sửa tối thiểu: addendum cho 06/#348 liệt kê các workstream đang dùng GPU và thứ tự ưu tiên khi tranh slot. Không cần đổi hướng: điều kiện 2 (tail có `<plan>`) và 3 (giữ OPD) vẫn chưa có.
- Kiểm để đóng: squeue live (chưa xác minh được trong lần kiểm này) và comment phân xử slot trong #249/#348.

### P2

**F5 — P0 đã chạy nhưng không theo protocol 04.** #357 dùng rollout lấy mẫu T 0.7 trên 1545 × 2, transcript cross-fit (WER 13.3%, không phải ASR đang nộp), không có cột queue, không có r_i đã review; con số 3.3/100 (10-asr:119) không phải `H_supported` của 04:44. #361 gần protocol 04 hơn (120 + 40, review không nhãn) nhưng trên fold801. Sửa: đóng P0.1/P0.2 trong #348 bằng ghi chú "đạt một phần", nêu từng lệch; không viết thêm audit.

**F6 — Guard timing `p95B ≤ p95A + 0.5s` trên n=32 không đo được ổn định.** 04:64, 05:94. Với n=32, p95 gần như là giá trị lớn thứ hai. STATE:100 ghi thời gian MIG dao động ~2.5× giữa các lần chạy. Ngưỡng 0.5s nhỏ hơn nhiễu nên pass/fail gần như ngẫu nhiên. Sửa: so thời gian **ghép cặp theo ID** trong cùng job, xen kẽ A/B, báo số mẫu > 25s và max; đo A-vs-A một lần để biết nhiễu trước khi đặt ngưỡng. Nếu F2 cho thấy turn nhiều call hiếm thì có thể bỏ stress32.

**F7 — Release: tail sát 30s, A30 chưa đo, CI đỏ.** Max OPD-family trên MIG 25.6–29.3s (bf16 29.3s, README:197), vượt lề nội bộ "max ≤ 25s trên MIG 1g" ở STATE:65. Docker còn image soup5 63.81 (STATE:5). CI main fail ở mọi lần chạy gần nhất: 477 tests, 5 errors do thiếu torch/numpy trong môi trường CI. Plan 06:56 đã có `A30_NOT_VERIFIED`; cần thêm: (a) chọn final có xét max/p95 chứ không chỉ điểm, (b) sửa môi trường CI hoặc ghi rõ CI không là bằng chứng full suite.

**F8 — Bootstrap theo base ID chưa có công cụ.** 04:71 yêu cầu gộp theo base ID; [compare_runs.py:22-36](https://github.com/DungNguyen2203/lifemate/blob/92b73041c3c7dd9fea75d2ef756b3072991c5c83/training/compare_runs.py#L22-L36) bootstrap theo từng ID và từ chối ID lệch hoặc chưa chấm (tốt: chặn chọn subset). Gộp theo base cần code mới hoặc tiền xử lý; ghi là proposed.

**F9 — Feedback 08 dùng trùng một bài public làm hai dẫn chứng.** 08:21-22: "augfix +6.98 → public 60.44" và "think0+augfix +3.74 → public giảm" là cùng một bài nộp final v4 (STATE:93-95); augfix 8000a không được nộp riêng. Kết luận "453 không dự báo public" vẫn đứng nhờ RFT (STATE:88) và đảo chiều A/B (STATE:92). 09 nhận mà không phát hiện. Không cần sửa quyết định.

**F10 — Sự thật cũ trong plan và STATE.** README:5 và 07 mốc `27aa9b5`; 01:101, 06:7, 09:14, 09:92 "chưa có public round2" (nay 65.40); 03:21 tên cờ; file dự kiến `configs/experiments/opd7_queue_off.json`, `training/audit_post_opd.py`, `training/compare_queue.py` chưa tồn tại (đúng là được ghi "dự kiến"; script audit thực tế là `training/postopd_audit.py`). STATE header vẫn 05/11, §4:68 vẫn gọi 453 là "gate chính" trong khi thực tế chọn bằng public (STATE:83, :85).

---

## 5. Feedback 08: đánh giá lại và 09 có đúng không

| Ý trong 08 | Kết luận của tôi | 09 xử lý | 09 đúng? |
|---|---|---|---|
| §1 rank r16/alpha32 | Nhận (theo STATE/PR351; adapter_config chưa tự kiểm) | Nhận | Đúng |
| §1 SHA/634 dòng/627 ok/max 28.6s | Nhận có điều kiện: artifact không có trên máy kiểm | Nhận có nhãn provenance | Đúng |
| §1 config 9731 | Nhận có điều kiện (server chưa kiểm được lần này) | Nhận, kiểm config | Đúng |
| §1 trạng thái/ETA vòng 2 | Nay STALE; vòng 2 đã có 65.40 | Không nhận ETA làm sự thật | Đúng |
| §1 dataset root | Nhận | Nhận | Đúng |
| §2.1 mất OPD khi đổi prefix | Nhận; KD gắn token chain (VERIFIED) | Nhận, tách 3.12 | Đúng |
| §2.2 453 không dự báo public | Nhận; dẫn chứng đếm trùng (F9) | Nhận | Đúng, bỏ sót F9 |
| §2.3 rail/guard thua public | Nhận | Nhận, bỏ hard veto | Đúng |
| §2.4 tail | Nhận; thêm bf16 29.3s | Nhận, timing-first | Đúng hướng; guard đo không ổn (F6) |
| "Mỗi timeout mất trọn điểm" | Bác như quy luật tuyệt đối (VERIFIED partial rows) | Không nhận | Đúng |
| §2.5 không còn slot | Nhận có điều kiện: slot sau đó vẫn có chỗ cho ASR/probe (#359, #361–#364) | Nhận ưu tiên, không suy lịch | Đúng |
| §2.6 lịch quá sát | Nhận | Viết lại phase | Đúng |
| §3 giữ P0.2 | Nhận; đã chạy (#357, #361) | Nhận, thêm frame | Đúng; thực thi lệch protocol (F5) |
| §3 A/B queue rẻ | Nhận có điều kiện: rẻ nhưng ít thông tin (F2) | Nhận có điều kiện, nhấn mạnh rủi ro phân phối | **Một phần**: rủi ro đặt sai hướng |
| §4 ba điều kiện mở lại hướng 3 | Nhận; điều kiện 1 nay sát ngưỡng (#361) | Nhận, thêm giới hạn | Đúng |

---

## 6. Jobs và mức khớp với plan

Nguồn: comment issue tới 07/11 03:45Z. **Không có trạng thái live** (SSH bị chặn). Không đưa account, endpoint hay log hạ tầng vào đây.

| Issue / người | Job | Việc | Trạng thái theo issue | Kết quả đã xác minh | Phase | Đề xuất (cho owner) |
|---|---|---|---|---|---|---|
| #249 DungNguyen2203 | 9905 | Thầy 27B NF4 trên 1545 | xong 05/11 | in-sample 87.77 (100 mẫu) theo issue | P3 | — |
| #249 | 9908/9909 → 10662 → 10663 | OPD vòng 2, 2 seed | xong | public 65.40 | P3.1 | Ghi vào STATE (F3, F10) |
| #249 | 9910/9911 | soup/public gốc | thay bằng 10662/10663 (node draining) | — | — | Xác nhận đã hủy, không chạy trùng |
| #249 | 9358–9361 | OPD thầy bf16 | xong | public 65.37, giữ NF4 | P3 | Ghi luật (F3) |
| #249 | 10745–10749 → 10750 → 10751 | seed 3–7 vòng 2 | 10745 xong, 10746 chạy, còn lại hold tự thả | chưa | P3.2 | Khớp plan; chốt luật chọn trước khi có 10751 |
| #249 | 10511–10514 → 10515 → 10516/10517 → 10518 → 10519 | OPD vòng 3 | dump chạy (06/11), train hold | chưa | P3.2 | Khớp plan; chú ý fingerprint chỉ đếm |
| #359 DungNguyen2203 | 10759 | e2e dev291 queue OFF | chết lúc load (base bị dọn) | — | P2 | — |
| #359 | **11118** | public queue OFF trên OPD7 | đã nộp | chưa có điểm | P2 (lệch) | Xem F1 |
| #359 | 10760 | ASR repeat-city | xong | thua 7244 (WER 9.24% vs 8.80%) | ngoài plan | Đã bỏ |
| #359 | 10764 → 11117 | probe giải mã ASR | 10764 chết, 11117 nộp lại | chưa | ngoài plan | Cần owner cân slot với P3 |
| #361 duytran2525 | 11099 → 11100 | J0 audit OPD7 | xong | H_lower 3.33 / H_upper 4.11 (in-sample) | ~P0 | Dùng làm một phần P0 (F5) |
| #363 duytran2525 | 11120 | probe64 | dừng sau 450s vì prefix lấy từ nhãn train | không dùng làm bằng chứng | ngoài plan | Tự phát hiện và dừng đúng luật |
| #363 | 11124 | clean64, 3 arm e2e | đã nộp | chưa | ngoài plan (kiểu hướng 3) | F4 |
| #364 duytran2525 | 11125 | J2 probe Bv2, phụ thuộc 11124 | đã nộp | chưa | ngoài plan | F4 |

Số job "đang chạy" mà các issue cùng nêu có thể vượt 3 tùy thời điểm; không kiểm được live nên **không kết luận** có vượt giới hạn 3 job chung hay không.

---

## 7. Đánh giá từng phase/task

| Task | Đề xuất | Lý do / điều chỉnh |
|---|---|---|
| P0.1 inventory + mẫu | **Sửa**: đóng một phần | #357 và #361 đã có frame và mẫu; ghi lệch protocol (F5) |
| P0.2 phân rã loss | **Sửa**: đóng một phần | Dùng H của #361 làm cận dưới có review; không làm thêm trước 16/11 |
| C0 | **Sửa** | Chưa có review chính thức; ghi kết luận vào #348 |
| P1.1 cờ queue | **Đã làm ngoài thứ tự** (#360) | Thêm test: tail không hợp lệ vẫn retry khi OFF; ask là call đầu; bước > 0 không nghĩ |
| P1.2 metadata | **Giữ, ưu tiên trước mọi GPU cho queue** | Là cách rẻ nhất để biết queue có đáng đo (F2) |
| P1.3 runner/compare | **Hoãn** | Chỉ cần nếu P1.2 cho thấy turn nhiều call đủ nhiều |
| P2.1 stress32 | **Sửa hoặc bỏ** | Guard ghép cặp theo ID (F6); bỏ nếu turn nhiều call hiếm |
| P2.2 paired120 | **Hoãn/bỏ** | Train in-sample, ít mẫu đổi; P ≥ 0.8 không có nghĩa khi Δ tập trung vài mẫu |
| P2.3 chốt queue (10/11 12:00) | **Giữ** | Quyết bằng 11118 + tần suất nhiều call + decision #348 |
| P3.1 thu kết quả OPD | **Giữ** (đã có 65.40, 65.37) | Ghi STATE |
| P3.2 mở rộng recipe | **Giữ** (đang chạy) | Không mở thêm vòng/seed khi chưa có luật chọn |
| P3.3 freeze finalist | **Sửa** | Thêm luật F3 và xét tail (F7) |
| P4.1 provenance/điều kiện | **Giữ**, thêm | Rehash submission/weights; ghi CI thiếu torch |
| P4.2 build 16/11 | **Giữ** | Không đổi |
| P5.1, P5.2 | **Giữ/hoãn** | Sau final |

Ngân sách: 2 slice-giờ cho queue vẫn hợp lý về số học (§3.2), nhưng nên chi trước tiên cho một lần đo tần suất (gần 0 GPU nếu đếm từ 11118 vs 9731).

---

## 8. Đã kiểm, chưa kiểm được, tham chiếu

### 8.1 Lệnh đã chạy (07/11, máy local, Python 3.13.7, `PYTHONUTF8=1`)

| Kiểm tra | Kết quả |
|---|---|
| `git fetch`; `git pull --ff-only` trên main (không đụng file local chưa commit) | main `cae91a5` → `92b7304` |
| `git diff cae91a5 92b7304 -- src/ hpc/ docs/STATE.md …` | thay đổi: `queue_turns` (planner/models/tests/sbatch), audit/probe ASR, STATE rủi ro 2, README plan thêm file 10 |
| `python -m unittest tests.test_planner tests.test_cli_infer tests.test_inference_one tests.test_compare_runs tests.test_postopd_audit` | 40 tests OK |
| `python -m unittest discover -s tests -t .` | 479 tests, **1 error** (`test_llm_backend` cần torch), 16 skipped: **chưa xanh** ở máy này |
| `gh run list/view` main | 5 lần gần nhất fail: 477 tests, 5 errors (thiếu torch/numpy) |
| Script kiểm link tương đối 11 file plan | 117 link, 0 hỏng |
| `gh issue/pr view` #249, #345, #348, #352, #357, #359, #361, #363, #364, PR353, PR360, PR362 | dùng cho §2, §6 |

### 8.2 Chưa kiểm được

- **Toàn bộ trạng thái HPC live** (squeue/sacct, log, adapter/config trên Datastore): SSH bị permission của phiên chặn. Cần operator cho phép hoặc tự chạy lệnh read-only.
- SHA submission OPD7 và constituent hashes: artifact không có trên máy kiểm.
- Điểm 11118, 10751, 10519, 11124: chưa có.
- Tần suất turn nhiều call (F2): chưa có dữ liệu trong trace.
- Hợp đồng Docker BTC, timing A30: như 06:56.

### 8.3 Nghiên cứu bổ sung

Không tải thêm paper. Câu hỏi bất định quan trọng nhất (queue OFF có đổi phân phối không) được trả lời bằng source nội bộ (F2), không cần nguồn ngoài. Các số paper ở 02 (ReWOO, LLMCompiler, Hammer, GKD, Distilling step-by-step, τ-bench) **không được tái kiểm** lần này; chúng không quyết định việc chọn hướng 2, vì 02:5 và 09:71 đã đặt quyết định trên bằng chứng public nội bộ.

### 8.4 Câu hỏi còn mở (cho operator/owner)

1. 11118 là phép xác nhận tổng hay ứng viên promote? Nếu promote, ai duyệt #348 cho mục chốt §4?
2. Luật chọn khi Δ public < 1.5 cho bản 7 seed vòng 2 so 66.33 là gì?
3. Thứ tự slot khi OPD seed/vòng 3, ASR (#359) và probe (#363/#364) cùng chờ?

---

## 9. Khuyến nghị cuối

- **Tiếp tục hướng 2.** Bằng chứng mới (65.40 vòng 2, 65.37 bf16) cùng chiều với OPD nhưng nằm trong nhiễu public; không có bằng chứng nào cho hướng khác mạnh hơn.
- **Bắt đầu được ngay:** ghi luật chọn public và cập nhật STATE (F3, F10); đo tần suất turn nhiều call từ trace/diff có sẵn (F2); ghi chú đóng P0 (F5); cập nhật 06/#348 về các job GPU ngoài plan (F4).
- **Chưa đủ căn cứ:** promote queue OFF chỉ từ 11118; chi GPU cho stress32/paired120 khi chưa biết tần suất; mở hướng 3 vào final; mọi lộ trình "tới 90" dựa trên cộng gain (ASR +7.50, H 3.33, step-limit ≤ 1.10 đo ở frame khác nhau, không cộng được).
- Report này không sửa plan; các chỉnh sửa trên là đề xuất cho owner.
