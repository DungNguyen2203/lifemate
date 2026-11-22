# LifeMate

Agent offline cho **LifeMate — Agentic AI That Turns Your Voice Into Action** (Zalo AI Challenge 2026). Pipeline đi từ giọng nói đến hành động: ASR tiếng Việt chép lời yêu cầu và lịch sử hội thoại, LLM chọn tool theo từng bước, mọi lệnh gọi đều thực thi qua SDK chính thức của đề.

> **Trạng thái 22/11/2026:** đã nộp xong, không còn thí nghiệm hay job HPC nào đang chạy.
> - **Bản nộp cuối: opd14 + S7b ×5 (19 LoRA, alpha 1) + ASR 7244, public 67.58** (SLM; `runs/wise_25410/merged`). **Điểm private do BTC chấm: 54.01** (−13.57 so public). Chạy lại public bằng cùng cấu hình khớp 634/634 dòng và lỗi chạy 4/625 (private) so 4/634 (public), nên chênh lệch đến từ dữ liệu private (29 app không có trong train/public), không đến từ cấu hình ([#405](https://github.com/DungNguyen2203/lifemate/issues/405)).
> - **Docker nộp 16/11:** nền `nvidia/cuda:13.2.0-devel-ubuntu22.04` theo hướng dẫn BTC, model 5,815,443,456 tham số; file export MD5 `0498d3033b368ef5bb6dc9c55f1dfa96`, đã tải lên Drive (mục 5).
> - **Server HPC đã dọn sạch 22/11** ([#408](https://github.com/DungNguyen2203/lifemate/issues/408)): trọng số, adapter, log và script lưu ở `build/keep` (ngoài Git, mục 4). Muốn chạy lại phải dựng lại venv và dữ liệu.
> - Leaderboard **chỉ xếp hạng bài gắn loại SLM** khi nộp trên portal; bài gắn "APIs/Others" không được xếp hạng (bản đồ quyết định, mục 8d).
> - Mọi số dev bên dưới là **proxy** tự chấm trên train, không phải scorer BTC. Điểm public/private lấy từ portal BTC.
> - Trạng thái chi tiết: [docs/STATE.md](docs/STATE.md). Bản đồ quyết định: [docs/decision-map.md](docs/decision-map.md). Bài học từ các cuộc thi: [docs/competition-lessons.md](docs/competition-lessons.md). Việc đang làm: [GitHub Issues](https://github.com/DungNguyen2203/lifemate/issues).

## Mục lục

- [Pipeline và kết quả](#pipeline-và-kết-quả)
- [Tiến độ thí nghiệm](#tiến-độ-thí-nghiệm)
- [1. Cài đặt và chạy thử](#1-cài-đặt-và-chạy-thử)
- [2. Chuẩn bị dữ liệu](#2-chuẩn-bị-dữ-liệu)
- [3. Các lệnh CLI](#3-các-lệnh-cli)
- [4. Huấn luyện (UIT HPC)](#4-huấn-luyện-uit-hpc)
- [5. Container](#5-container)
- [6. Cấu trúc dự án](#6-cấu-trúc-dự-án)
- [7. Phát triển và cộng tác](#7-phát-triển-và-cộng-tác)
- [8. Giới hạn và quy tắc cuộc thi](#8-giới-hạn-và-quy-tắc-cuộc-thi)

## Pipeline và kết quả

| Thành phần | Model | Ghi chú |
|---|---|---|
| ASR | `vinai/PhoWhisper-large` (BSD-3), fine-tune toàn bộ 6 epoch + SpecAugment + speed perturb (job 7244) | fp16 GPU, beam 5; WER dev291 8.80%, lỗi thực thể 12.71% |
| Planner | `Qwen/Qwen3.5-4B` (Apache-2.0) + **trung bình trọng số 19 LoRA** (14 OPD: 7 seed × 2 vòng; 5 S7b), alpha 1, merge bf16 (`wise_25410`) | prompt v3, nghĩ ngắn ở bước 0 (≤ 64 token), greedy, context ≤ 16,384, value snaps (ngày, phút, văn bản, email) |
| Tổng | 1,609,692,160 + 4,205,751,296 = **5,815,443,456** tham số (model_audit trong image) | dưới 6B; LLM dưới 5B |

**Điểm public (portal BTC, 634 mẫu)**, theo thời gian. Loại = loại bài khi nộp (chỉ SLM được xếp hạng):

| Bản nộp | Cấu hình | Loại | Điểm |
|---|---|---|---|
| B0 (29/10) | Qwen3 LoRA v3 + ASR 6462 beam 5 | APIs/Others | 49.22 |
| B0 + ASR large 7244 (29/10) | chỉ đổi ASR | APIs/Others | 50.93 |
| Final v1 (30/10) | Qwen3 + v3 + augmentation, 1545 mẫu | APIs/Others | 53.66 |
| Final v2 (31/10) | **Qwen3.5-4B** + v3 | APIs/Others | 61.89 |
| Final v3 think0 (01/11) | nghĩ ngắn ở bước 0 (lý do teacher) | APIs/Others | 62.14 |
| Final v5 B (02/11) | soup 2 seed think0 + augfix | APIs/Others | 63.21 |
| DPO r2 trên B (02/11) | DPO on-policy cross-fit | SLM | 62.25 |
| B + ASR all (02/11) | ASR train trên đủ 1545 | SLM | 63.09 |
| Soup 3 seed B (03/11) | + 8005 | APIs/Others | 63.69 |
| Soup 5 seed B (03/11) | + seed 3, 4 | **SLM** | 63.81 (Docker hiện có) |
| RFT 1545 (03/11) | vết thầy 27B + mẫu tự giải đã kiểm, 2 seed | ? | 63.02 |
| RFT + KD logit (04/11) | thầy 27B NF4, 2 seed | SLM | 63.25 |
| Soup trộn 7 (04/11) | soup5 + RFT 2 seed | SLM | 64.27 |
| Soup 7 seed B (04/11) | + seed 5, 6 | SLM | 64.31 |
| B 3 epoch (04/11) | soup 2 seed, 3 epoch | SLM | 62.99 |
| OPD 2 seed (04/11) | chưng cất on-policy thầy 27B NF4 | SLM | 64.43 |
| v5_t2_rank64 (05/11) | LoRA rank 64 | SLM | 62.35 |
| **OPD 7 seed (05/11)** | OPD + soup 7 seed | **SLM** | **66.33** (bản nộp chính) |
| v5_t4_opd2r (06/11) | OPD vòng 2, 2 seed | SLM | **65.40** (+0.97 so OPD vòng 1 2 seed 64.43, hoà < 2; theo hướng tốt) |
| v5_t4_opdbf16 (07/11) | OPD vòng 1, thầy bf16 thay NF4, 2 seed | SLM | 65.37 (+0.94 so thầy NF4 64.43, hoà < 2) |
| v5_t4_opd7_queueoff (07/11) | main OPD 7 seed, tắt queue (mỗi lần sinh chỉ chạy call đầu) | SLM | 66.02 (−0.31 so main 66.33, hoà; 18/634 dòng khác) → giữ queue ON |
| v5_t4_opd2x7 (08/11) | OPD vòng 2, 7 seed (soup 10750 → public 10751) | SLM | 65.25 (−1.08 so main 66.33, hoà; vòng 2 không hơn vòng 1 ở 7 seed) → huỷ vòng 3/4 |
| v5_t4_opd14 (08/11) | soup 14 LoRA: 7 seed OPD vòng 1 + 7 seed vòng 2 (soup 11353 → public 11354) | SLM | 66.10 (−0.23 so main 66.33, hoà; +0.85 so vòng 2 riêng 65.25) → main giữ OPD vòng 1 |
| **v5_t4_opd14s7b (11/11, Duy #368)** | soup 17 LoRA: opd14 + S7b ×3 (dữ liệu tổng hợp S7, train fold 801; soup 12572 → public 12573) | **SLM** | **66.91** (+0.58 so 66.33, hoà nhưng cao nhất → **bản nộp chính**) |
| v5_t4_soup5fold (11/11, Duy) | S6 ×2 + S7b ×3, không OPD (12567 → 12605) | SLM | 64.31 (453: 67.16, dev291: 63.31) |
| v5_t4_opd14s7bs6 (11/11, Duy) | soup 19 LoRA: opd14 + S7b ×3 + S6 ×2 (soup 12650 → public 12651, sha `ddcb679c…`) | SLM | 66.15 (−0.76 so 66.91, hoà) → không thêm S6 |
| v5_t4_c1_opd14bf16x7 (12/11) | C1: opd14 + T1 OPD thầy bf16 ×7 (21 LoRA, soup 12004 → public 12892) | SLM | 66.11 (+0.01 so opd14 66.10, hoà; < main 66.91) |
| v5_t4_c2_opd14opdftx6 (12/11) | C2: opd14 + T2 OPD thầy 1545 ×6 (20 LoRA, soup 12785 → public 12786) | SLM | 66.13 (+0.03 so opd14, hoà; < main 66.91) → thêm seed OPD vào opd14 không tăng nữa |
| v5_t4_opd14s7bs3_expo115 (13/11) | #385 P1: bản chính 17 LoRA, ngoại suy alpha 1.15 (soup 16236 → public 16237) | SLM | 66.35 (−0.56 so main 66.91, trong nhiễu ±1.4) → alpha > 1 không thắng; gate 453 proxy (+1.47) không chuyển sang public. P2 TIES 0.2 chỉ 53.90 trên 453 (loại) |
| v5_t4_opd14s7bs5 (14/11) | opd14 + S7b ×5 (19 LoRA, alpha 1; soup 25410 → public 25411; 2 seed mới 13345/13346) | SLM | **67.58** (+0.67 so main cũ 66.91) → **bản chính mới**; thêm seed S7b vẫn tăng (3 → 66.91, 5 → 67.58) |
| v5_t4_opd14s7bs8 (15/11) | opd14 + S7b ×8 (22 LoRA, alpha 1; soup 34279 → public 34280; 3 seed mới 30524–30526) | SLM | 66.73 (−0.85 so 67.58, trong nhiễu ±1.4) → **giữ main 67.58**; 5 → 8 seed không tăng nữa, dừng thêm seed |
| **private_test (20/11, #405)** | đúng bản 67.58 (wise_25410 + ASR 7244, config trùng 25411) trên 625 mẫu private (job 76121); public chạy lại khớp 634/634 | SLM | **54.01 private** (−13.57 so public 67.58); private có 29 app không có trong train/public, lỗi chạy 4/625 |
| opd14 + S7F / S7b ×2 trọng số (12/11, Duy) | 12884 / 13030 / 13100 | SLM | 66.18 / 66.39 / 66.50 (đều < 66.91) → trục trộn soup dừng ở 66.91 |

Đã thử và không hơn (chi tiết ở bảng "Đã có kết quả" bên dưới và bản đồ quyết định mục 8d): DPO, RFT, ask_cf, luật hỏi lại / chép văn bản, ASR all, soup ASR, ASR + TTS/FLEURS, prompt v4/v5, ask bias, bỏ phiếu nhiều lần sinh, N-best ASR.

**Số đo chẩn đoán chính** (proxy, cùng bộ khớp theo đặc tả):

| Đo | Giá trị | Ý nghĩa |
|---|---|---|
| 453 mẫu fold (app chưa thấy cài nhưng không gọi): soup B-fold | 62.38 | mốc fold của công thức bản nộp |
| 453: thầy Qwen3.8-27B (LoRA fold, bf16) | **75.05** | lấy lại 45% điểm học sinh mất; oracle max(học sinh, thầy) 79.36 |
| dev291: transcript gold vs ASR 7244 (cùng planner) | 72.3 vs 64.8 | ASR làm mất 7.5 điểm |
| Trần nếu viết văn bản tự do đúng kiểu gold | +3.5 đến +4.1 | luật lúc chạy chỉ lấy được < 0.4 |
| Seed lệch trên 453 (cùng công thức) | tới 7.7 điểm | soup nhiều seed để khỏi xổ số seed |

## Tiến độ thí nghiệm

> Cập nhật mỗi khi có kết quả mới (theo yêu cầu operator). Lần cập nhật: **22/11/2026** (bảng bên dưới là lịch sử thí nghiệm tới 05/11; bản cuối và điểm private ở bảng điểm public phía trên). Chi tiết và job ID: xem issue ở cột cuối. Số dev là proxy; điểm public lấy từ portal BTC.

**Đã có kết quả**

| Thí nghiệm | Đo trên | Kết quả | So với mốc | Issue |
|---|---|---|---|---|
| **Audit CPU sau OPD** (`training/postopd_audit.py`): trần ASR 8665 vs 8666 + rollout học sinh vòng 2 (10511/10512, in-sample, T 0.7) | dev291 / train 1545 | **gold − ASR 7244 = +7.50** (CI90 [4.43, 10.76]): 45% ở 37 clip lỗi thực thể, 55% ở lỗi từ khác; giọng Đà Nẵng WER 17.7% (mất 13.5/mẫu) vs Hà Nội 8–9%. Học sinh: lỗi ổn định 12.93/100, 34% là lệch call đọc khi state đúng (nhiễu quy ước gold) | không đổi ước tính 67–68; ASR ghép với OPD không cần train lại planner → quét decode / fine-tune ASR khi có slot, chọn bằng dev291 rồi 1 lần public; hướng 3 vẫn gác ([10-asr-postopd-audit](docs/planner-next-20261105/10-asr-postopd-audit.md)) | [#357](https://github.com/DungNguyen2203/lifemate/issues/357) |
| Chưng cất on-policy (GKD): soup5 tự giải 801 record fold-train, thầy 27B NF4 chấm top-k, B + KD, 2 seed (9334/9335 → 9336 → 9337) | public 634 | **64.43** | +1.22 so B 2 seed 63.21, +0.62 so soup5 → **hoà** (< 2) | [#249](https://github.com/DungNguyen2203/lifemate/issues/249) |
| **Bản cuối: OPD 7 seed** (9334/9335 + 9725–9729 → soup 9730 → public 9731), ASR 7244 | public 634 | validate OK, 627 ok + 7 lỗi (giới hạn bước); p50/p95/max 11.0 / 21.1 / 28.6s (0 > 30s); 231/634 dòng khác soup5, rỗng 38 (soup5 46); `submission_v5_t4_opd7.jsonl` | **66.33** (cao nhất tới nay) | +1.90 so OPD 2 seed 64.43, +2.52 so soup5 → **bản nộp chính mới**: seed và OPD cộng dồn | [#249](https://github.com/DungNguyen2203/lifemate/issues/249) |
| LoRA rank 64 thay 16, 2 seed (9521/9522 → 9719 → 9720) | public 634 | **62.35** | −0.86 so B 2 seed 63.21 → hoà, không lợi; giữ rank 16 (alpha 32) | [#237](https://github.com/DungNguyen2203/lifemate/issues/237) |
| B 3 epoch thay 2, 2 seed (9525/9526 → 9527 → 9528) | public 634 | **62.99** | −0.22 so B 2 epoch 63.21 → hoà, không lợi; 1 timeout (`public_0031` lặp `flights.search` theo ngày) | [#237](https://github.com/DungNguyen2203/lifemate/issues/237) |
| Soup 7 seed công thức B (9293 → 9294) | public 634 | **64.31** | +0.50 so soup5 → hoà; đường seed 2→63.21, 3→63.69, 5→63.81, 7→64.31 (< 64.8 → dừng thêm seed) | [#237](https://github.com/DungNguyen2203/lifemate/issues/237) |
| Soup trộn công thức (soup5 + RFT 8700/8701, 9518 → 9519) | public 634 | **64.27** | +0.46 so soup5 → hoà | [#237](https://github.com/DungNguyen2203/lifemate/issues/237) |
| RFT + KD logit 0.5 (thầy 27B NF4), 2 seed (9321/9322 → 9323 → 9324) | public 634 | **63.25** | +0.23 so RFT 63.02, +0.04 so B → hoà; KD offline không thêm gì | [#249](https://github.com/DungNguyen2203/lifemate/issues/249) |
| Việc 4 pilot: app biến thể (đổi tên app/tool/tham số + thầy viết lại mô tả và lời nói), thầy 27B giải qua SDK train (9566) | 200 record ngoài fold train | sinh 200/200; thầy giải đúng **155/200 = 77.5%** (gốc 88.8%) | **trượt gate 80%**: lời nói viết lại lệch nghĩa (thư → lịch hẹn, bỏ hẹn giờ → đặt lịch) → chạy đủ 1545 với **lời nói gốc** (9666) | [#325](https://github.com/DungNguyen2203/lifemate/issues/325) |
| v5 T4 RFT 1545 (vết 27B + mẫu T3 đã kiểm, 2 seed 8700/8701 → soup 8702 → public 8703), ASR 7244 | public 634 | validate OK, 632 ok + 2 lỗi; max 29.5s; 248/634 dòng khác soup5, rỗng 33 (soup5 46) | **public 63.02** vs B (2 seed) 63.21, soup5 63.81 → hoà, giữ soup5; fold 453 +1.75 không chuyển sang public | [#249](https://github.com/DungNguyen2203/lifemate/issues/249) |
| v5 T4 thầy 27B (8656, LoRA fold 801, bf16, think0) vs học sinh soup B-fold (9121), cùng ASR 6462 / cấu hình | 453 | thầy **75.05** (286 mẫu trọn) vs 62.38 (232): lấy lại 45% điểm mất (ghi thừa 81%, ghi sai 45%, bỏ hỏi 33%, F1 đọc 34%), làm hỏng 4.3 điểm ở chỗ học sinh đúng; oracle max(học sinh, thầy) 79.36. RFT (chỉ thay lý do bước 0) mới lấy +1.75 | thầy hơn hẳn → dồn sức chưng cất: KD logit (8709) + on-policy (#249, PR #303) | [#249](https://github.com/DungNguyen2203/lifemate/issues/249) |
| v5 T1-b' ask_cf mọi danh sách (p 0.25, fold 2 seed 9108/9109 → soup 9111) | 453 / f291 | 453 **62.53** vs mốc cùng cây 9121 62.38 (Δ +0.15, P 0.54); f291 **62.38** vs 9114 62.88 (Δ −0.50, P 0.40) | hoà → cổng tự động chặn final (9122/9123 exit 1), huỷ 9124/9125/9115 | [#238](https://github.com/DungNguyen2203/lifemate/issues/238) |
| v5 T4/T3 RFT: soup fold 8693 + 8694 (vết thầy 27B + mẫu T3 đã kiểm) → 8696 | 453 | **64.13** vs soup B-fold 62.38 (Δ +1.75, CI90 [−0.76, 4.34], P 0.87) | tốt nhất trên 453 tới nay; f291 8697 đang chạy; bản 1545 8700/8701 → soup 8702 → public 8703 đang train | [#249](https://github.com/DungNguyen2203/lifemate/issues/249) |
| v5 T2 soup 5 seed B (8005 + 8320 + 8575 + 8716 + 8717 → 8718 → 8719), ASR 7244 | public 634 | validate OK, 631 ok + 3 lỗi; p50/p95/max 10.9 / 20.8 / 26.6s; 193/634 dòng khác B | **public 63.81** > B 63.21 (+0.60), soup3 **63.69** → **bản nộp chính mới** (tăng đều theo số seed) | [#237](https://github.com/DungNguyen2203/lifemate/issues/237) |
| v5 T5: B + ASR all 8662 (8680) | public 634 | validate OK, 631 ok + 3 lỗi; p50/p95/max 10.9 / 20.7 / 27.7s; 214/634 dòng khác B | **public 63.09** vs B 63.21 (Δ −0.12, hoà); cùng chiều với 8005 (−1.20) → **giữ ASR 7244** (cũng là bản trong Docker) | [#263](https://github.com/DungNguyen2203/lifemate/issues/263) |
| v5 T1-b luật hỏi lại + T1-c văn bản tự do (mô phỏng, thiết kế trên decode cross-fit fold-train 801) | fold-train 801 / fold 291 | hỏi lại: giá trị không có nguồn 1 đúng / 26 hại; id khớp không duy nhất 6 / 156 (tool lạ 4 / 50); danh bạ trùng tên khớp quy ước gold 64/65 nhưng model đã tự làm đúng; bỏ phiếu mẫu +0.08. Văn bản tự do: kiểu viết đã giống gold, chép cụm lời người dùng +4/−2 trường trên 306, MBR 5 mẫu +0.37 | **không bật luật nào**: lỗi hỏi lại là ngữ nghĩa, tập trung ở tool lạ (fold 291: ghi luôn 12 / hỏi đúng 7) | [#238](https://github.com/DungNguyen2203/lifemate/issues/238) |
| **v5 T3 DPO r2 trên soup B** (cặp on-policy cross-fit 8841/8842 → DPO/RPO 8843, 1022 dòng, lr 2e-5, β 0.1, rpo 1.0, 1 epoch → public 8844), ASR 7244 | public 634 | validate OK, 631 ok + 3 lỗi (1 giới hạn bước, 2 tool không có); p50/p95/max 10.5 / 20.9 / 28.6s (7 > 25s, 0 > 30s); 263/634 dòng khác B, rỗng 49 (B 44); train: rewards/accuracies 0.887, margin 2.03 | **public 62.25** < B 63.21 (Δ −0.96: hoà theo luật, nghiêng xấu) → **giữ B**; xoá `dpo_8843/merged` (giữ adapter) | [#239](https://github.com/DungNguyen2203/lifemate/issues/239) |
| v5 T5-c: ASR recipe 7244 + FLEURS + TTS VieNeu (9914 clip, 10.6h, câu miền Trung lấy giọng Trung; 8916 → 8917) + planner 8664 (8918) | dev291 | ASR WER **8.95%** / thực thể **13.40%** (7244: 8.80% / 12.71%); e2e **65.20** vs 8665 64.80 (Δ +0.40, CI90 [−2.42, 3.30], P 0.58, thắng/thua 20/22) | hoà, trong nhiễu seed ASR → **giữ ASR 7244**, dừng hướng TTS; xoá checkpoint 8917 | [#263](https://github.com/DungNguyen2203/lifemate/issues/263) |
| v5 T5 soup ASR: 7244 seed 2 trên split.json (8735) + soup với 7244 (8736) | dev291 (ASR, greedy) | seed 2: WER 9.39%, lỗi thực thể 15.46%; soup: WER 9.12%, thực thể 14.09% | 7244: 8.80% / 12.71% → soup **kém** 7244 → **giữ 7244**, huỷ e2e 8737. Nhiễu seed ASR ≈ 0.6 WER / 2.8 thực thể: T5-c phải hơn 7244 quá khoảng này mới tính. Dữ liệu giọng địa phương ngoài không dùng được: ViMD CC BY-NC-ND, Bud500 thẻ CC BY-NC-SA ("research only"), VietSpeech gated, nguồn mạng xã hội, không nhãn vùng → giọng Trung chỉ còn preset TTS (T5-c) | [#263](https://github.com/DungNguyen2203/lifemate/issues/263) |
| **v5 T5: ASR all 8662 + planner v3 think0 8005** (8663) | public 634 | validate OK, 633 ok + 1 partial (giới hạn bước); p50/p95/max 10.8 / 20.6 / 26.3s (3 > 25s); 220/634 dòng khác v3 think0 (ASR 7244) | **public 60.94** < v3 think0 62.14 (Δ −1.20: hoà theo luật nhưng nghiêng xấu) → **giữ ASR 7244**; chọn ASR bằng soup trên dev291 chưa nghe (8735 → 8737); huỷ soup ASR all 8738–8740 | [#263](https://github.com/DungNguyen2203/lifemate/issues/263) |
| v5 T5: thước đo dev291 giọng chưa nghe: planner 8664 (recipe 8005 trên split.json) + ASR 7244 (8665) | dev291 | **64.80**; mất 35.2: ghi sai giá trị 10.2 (văn bản tự do lệch kiểu gold; tên/số do ASR), làm thừa / không hỏi lại 11.7, đọc lệch 7.5, thiếu call ghi 5.0 | mốc cho transcript gold (8666) và soup ASR (8737) | [#263](https://github.com/DungNguyen2203/lifemate/issues/263) |
| Phân tích điểm mất: B-fold 8621 (453) + 8665 (dev291) | 453 / dev291 | 453 mất 37.6: làm thừa / không hỏi lại ≈ 17, call đọc lệch dù hash đúng ≈ 13, văn bản tự do ≈ 6. Trường fuzzy **không vào state hash** (19/19 và 16/16 mẫu chỉ lệch trường fuzzy vẫn khớp hash) nên chỉ mất phần F1; 9/19 lệch có token-F1 0.5–0.6 | → DPO r2 (#239) nhắm làm thừa / không hỏi lại / văn bản tự do; đổi model nền không còn đường (không LLM < 5B nào hơn Qwen3.5-4B tới 02/11) | [#239](https://github.com/DungNguyen2203/lifemate/issues/239) |
| Soup fold think0+augfix 8326 + 8504 (8620 → 8621) | 453 | **62.38** vs soup augfix 64.00 (Δ −1.62, P 0.18), seed 1 61.30 (+1.08), seed 2 59.27 (+3.11, P 0.98) | soup lại thắng TB seed; vẫn < soup augfix trên 453, nhưng 453 không dự đoán public → chọn A/B bằng điểm public | [#237](https://github.com/DungNguyen2203/lifemate/issues/237) |
| **Final v5 B: soup think0+augfix** (8320 + 8575 → 8576 → 8577), ASR 7244 | public 634 | validate OK, 632 ok + 2 partial; p50/p95/max 10.8 / 20.8 / 26.6s (5 > 25s, 0 > 30s); 281/634 dòng khác v3 think0, 287 khác A | **public 63.21** > v3 think0 62.14 (+1.07) → **bản nộp chính mới**; seed 8320 riêng chỉ 60.44 → soup gỡ seed xấu | [#237](https://github.com/DungNguyen2203/lifemate/issues/237) |
| **Final v5 A: soup augfix 2 seed trên 1545** (8571 + 8572 → 8573 → 8574), ASR 7244, SNAPS 4 loại, small 1g | public 634 | validate OK, 632 ok + 2 dòng partial (lặp tới giới hạn bước); p50/p95/max 9.6 / 19.6 / 25.3s (4 > 25s, 0 > 30s); 297/634 dòng khác v3 think0 | **public 61.87** < v3 think0 62.14 (−0.27) → **không thay bản nộp chính**; soup +7.68 so seed xấu trên 453 không chuyển thành điểm public | [#237](https://github.com/DungNguyen2203/lifemate/issues/237) |
| KD học sinh 4B từ thầy 9B (recipe 8000a + KD 0.5, 8491 → 8492) | 453 | **60.89** vs 8000a 64.03 (Δ −3.14, P 0.03), 8267 56.32 (+4.57), soup 64.00 (−3.12, P 0.03) | = TB 2 seed (60.18), < ngưỡng 62 → **dừng KD từ 9B**; thầy 27B (T4) đi đường vết SFT, không KD logits | [#219](https://github.com/DungNguyen2203/lifemate/issues/219) |
| think0 + augfix seed 2 (8504 → 8505) vs seed 1 (8328) | 453 | **59.27** vs 61.30 (Δ −2.02, P 0.13); TB 2 seed **60.29** ≈ augfix không nghĩ 60.18; max 15.3s | think0 không hơn augfix thường khi tính 2 seed; TB > 58.56 nên vẫn giữ bản B → đo soup fold 8326 + 8504 (8620 → 8621) để chọn A/B bằng dev | [#218](https://github.com/DungNguyen2203/lifemate/issues/218) |
| **v5 T2-a: soup trọng số** 8000a + 8267 (2 seed augfix, wise_ft α 1; 8464 → 8465) | 453 | **64.00** vs seed tốt 64.03 (Δ −0.03, P 0.50) và seed xấu 56.32 (Δ **+7.68**, P 1.00); max 23.4s (normal) | **soup = seed tốt → hết xổ số seed; đạt mốc A (≥ 64)** → bản final soup trên 1545: augfix (8571 + 8572 → 8573 → public 8574), think0+augfix (8575 + 8320 → 8576 → public 8577) | [#237](https://github.com/DungNguyen2203/lifemate/issues/237) |
| v5 T0-a: pass@k của 8000a (8459–8462) | 453 | TB 60.75 (greedy 64.03); vote@4 62.87; oracle@4 69.69; ghép 8 run 2 model: oracle **79.45** | trần lấy mẫu 1 model ~70; 2 model khác nhau ~79 → đa dạng model (soup, seed, thầy) có giá trị hơn lấy mẫu | [#235](https://github.com/DungNguyen2203/lifemate/issues/235) |
| **v5 T0-a: pass@k của 7972** (think0), K=4 lấy mẫu T 0.7 (8454–8457) | 453 | từng run TB 56.48 (greedy 57.56); **vote@4 57.59, oracle@4 70.45, pass@4 60.71%**; 184 mẫu cả 4 đồng ý, 104 cả 4 điểm 0 | oracle@4 giữa 68 và 75 → T3 RFT như đã xếp, không K=8; vote = greedy → bỏ T1-d | [#235](https://github.com/DungNguyen2203/lifemate/issues/235) |
| v5 T0-b: transcript gold, 7972 (8458) vs ASR 6462 (8264) | 453 | 58.68 vs 57.56, Δ +1.12, CI90 [−0.20, +2.46], P 0.92 | ASR đã nghe phần lớn 453 → chờ fold 291 (8463) để quyết T5 | [#235](https://github.com/DungNguyen2203/lifemate/issues/235) |
| **v5 T0-b: transcript gold, fold 291** (8463 vs 8131) | fold 291 | 63.20 vs 59.92, Δ +3.28, P 0.995; **66 mẫu ASR chưa nghe: 53.27 → 66.73 (+13.46)**, 225 mẫu đã nghe +0.29 | ASR trên giọng mới mất nhiều → **T5 ưu tiên 2** (đo bằng ASR 6462; bản nộp dùng 7244 tốt hơn nên khoảng cách thật nhỏ hơn) | [#235](https://github.com/DungNguyen2203/lifemate/issues/235) |
| v5 T1-a: kiểm call theo schema (tham số lạ, thiếu required, sai enum) trên quyết định thô của planner | 453 (8264, 8265, 8269) + fold 291 (8131) | 3,250 quyết định: **0** vi phạm schema | **T1-a không có trần → không làm**; `extra_args`/`missing_args` (26/23 trên 8264) là tham số tùy chọn hợp lệ nhưng khác gold | [#238](https://github.com/DungNguyen2203/lifemate/issues/238) |
| **think0 + augfix** (8326 → 8327, 8328) vs think0 7972 (8131, 8264), cùng seed | 453 + fold 291 | 453: **61.30 vs 57.56**, Δ +3.74, CI90 [+1.28, +6.23], P 0.99, W/L 59/30; fold 59.79 vs 59.92 (hoà) | thắng trên 453 nhưng < nhiễu seed M1 → seed 2 (8418 → 8419) đang chạy; **final v4** (8320 → 8321) đã có | [#218](https://github.com/DungNguyen2203/lifemate/issues/218) |
| **Final v4 think0 + augfix** (8320 → 8321), ASR 7244, SNAPS 4 loại, small 1g | public 634 | validate OK, 634/634 ok; p50/p95/max 10.6 / 21.0 / **26.6s** (4 > 25s, 0 > 30s); 280/634 dòng khác v3 think0; tool_calls rỗng 53 (v3: 40) | **public 60.44** < final v3 think0 62.14 (−1.70) → **không thay bản nộp chính**; 453 (+3.74) không khớp public | [#218](https://github.com/DungNguyen2203/lifemate/issues/218) |
| Teacher Qwen3.5-9B LoRA recipe 8000a (8330 → 8331, 8332) | 453 + fold 291 | 453: **65.73** vs 8000a 64.03 / 56.32 (2 seed, TB 60.18): +1.70 / +9.41; fold 61.46 vs 58.48 / 61.80 | cổng +5: đạt so TB 2 seed (+5.55), **không** so seed tốt (+1.70) → teacher chỉ nhỉnh hơn; KD học sinh 8422 → 8423 | [#219](https://github.com/DungNguyen2203/lifemate/issues/219) |
| **M1: độ nhiễu seed** recipe 8000a seed 20261028 (8267 → 8268, 8269) vs seed 20261027 (8001, 8265) | 453 + fold 291 | 453: **56.32 vs 64.03**, Δ −7.71, CI90 [−10.87, −4.58], W/L 44/89; fold: 61.80 vs 58.48 (+3.32); seed 2 vs 7907 (453): −0.73, P 0.36 | **seed lệch ~7.7 điểm trên 453** → +6.98 của augfix (M2) phần lớn là may seed; mọi so sánh retrain cần Δ > nhiễu này hoặc ≥ 2 seed | [#208](https://github.com/DungNguyen2203/lifemate/issues/208) |
| R3: think0 + augfix + rationale-weight 0.2 (8324 → 8325) vs think0 (8264) | 453 | 57.57 vs 57.56, Δ +0.01, P 0.51, W/L 58/62 | **trung tính** → không đưa vào final v4 | [#214](https://github.com/DungNguyen2203/lifemate/issues/214) |
| L4 pilot reskin (8278) | 200 mẫu | 124/200 qua lọc (62%); soát tay 15: lệch nghĩa mô tả/lời nói/nhãn, ~½ lời nói không đổi | **G0 không đạt** → dừng L4 cho final v4 | [#209](https://github.com/DungNguyen2203/lifemate/issues/209) |
| **Hướng 3: nghĩ ngắn trước tool call** (lý do teacher, 7911 → 7912) vs 7730 | fold dev291 | **60.63** vs 55.29, Δ **+5.33**, CI90 [+1.54, +9.04], P 0.99; max 21.4s | **thắng** → final think (8007 → 8008) | [#148](https://github.com/DungNguyen2203/lifemate/issues/148) |
| Ghép think0 + v5 (8130 → 8132) vs think0 + v3 (8131 = model 7972 trên main eece0c2, = 7973 291/291) | fold dev291 | 59.02 vs 59.92, Δ −0.90, CI90 [−3.85, +2.04], P 0.32, W/L/T 27/25/239 | **không cộng dồn** → bản nghĩ giữ v3; §4 không đổi | [#181](https://github.com/DungNguyen2203/lifemate/issues/181) |
| Snapshot prefix cache (#183) e2e, model 7729 (8079 vs 7989) | fold dev291 | 54.98 vs 54.96, p50 6.6 → 5.8s nhưng **max 32.1s (1 timeout)**, 14/291 dòng khác | **không bật** | [#183](https://github.com/DungNguyen2203/lifemate/issues/183) |
| Value snaps R1 (PR #188) + rail fix (c431d14), model 7907 (8009, DungTruong1610) vs 7989 | fold dev291 | 58.26 vs 54.96, Δ +3.30, CI90 [+1.72, +5.03], P 1.00, W/L/T 11/0/280 | **thắng** → có trong bản final v3 think0 | [#188](https://github.com/DungNguyen2203/lifemate/pull/188) |
| Snap giờ (#204) trên 453 (8270 vs 8271) | 453 | 57.56 = 57.56, 0 lần bắn; snaps cũ cũng 0 thay đổi trên 453 | **không bật** | [#204](https://github.com/DungNguyen2203/lifemate/issues/204) |
| **M2: 453 mẫu fold bỏ ra** (#208, 8263–8266, vs 7907 v3) | 453 | think0 **+0.51** (P 0.60); v5 +1.47 (P 0.78); **augfix 8000a +6.98** (P 1.00, W/L 74/31). Trên 744: +2.25 / +2.45 / +5.63 | 453 khớp public (think0 +0.25), 744 không → đề xuất gate = 453; augfix → #218 | [#208](https://github.com/DungNguyen2203/lifemate/issues/208) |
| causal_conv1d e2e (#190, 8235 vs 7989, model 7729) | fold dev291 | 55.42 vs 54.96, Δ +0.46, P 0.79; 15/291 dòng khác (số học kernel); p50 6.61 → 6.49s, p95 12.4 → 11.9s, max 15.4 → 16.9s; probe train 1.06× | **không bật** (lợi latency ~2%, đổi output) | [#190](https://github.com/DungNguyen2203/lifemate/issues/190) |
| Phân tích lỗi fold think0 (8131, `training/fold_errors.py`) | fold dev291 | mất 40.1 điểm: sai giá trị tham số 13.4 (văn bản tự do, giờ "10 giờ tối"), sai tool 8.4, tham số tùy chọn 6.2, hỏi 5.5; **ASR chỉ 4.3** | hướng tiếp: snaps giờ trong ngày, giữ lời người dùng cho title/query | [#200](https://github.com/DungNguyen2203/lifemate/issues/200) |
| Retry nêu tool được phép sau lỗi tool không có (#200, 8231 vs 8131) | fold dev291 | 59.92 = 59.92; chỉ train_1141 đổi: hết lỗi nhưng call vẫn sai | trung tính, giữ trong main (0 lỗi) | [#200](https://github.com/DungNguyen2203/lifemate/issues/200) |
| **Final v3 think + snaps** (8007 → 8012, DungTruong1610) | public 634 | không nộp (4 dòng khác bản think); p50/p95/max 11.0 / 21.4 / **30.3s, 1 timeout** (public_0055: 12.3s ở 8008); chỉ 4/634 dòng khác 8008 (2 do snaps, 2 do dao động thời gian) | `outputs/public/submission_final_v3_think_snaps.jsonl` | [#148](https://github.com/DungNguyen2203/lifemate/issues/148) |
| **Final v3 think** (8007 → 8008): think (mọi bước) + v3, không snaps, 1545, ASR large | public 634 | **61.46** (< final v2 61.89); small 1g p50/p95/max 11.0 / 21.5 / **29.3s** (9 mẫu > 25s, 0 > 30s), **0 lỗi**; 298/634 dòng khác bản think0 | `outputs/public/submission_final_v3_think.jsonl` (phương án 2) | [#148](https://github.com/DungNguyen2203/lifemate/issues/148) |
| **Final v3 think0** (8005 → 8011, DungTruong1610): think0 + v3 + snaps, 1545, ASR large | public 634 | **62.14 — cao nhất, bản nộp chính** (+0.25 so final v2); small 1g p50/p95/max 10.9 / 20.8 / **29.1s** (5 mẫu > 25s, 0 > 30s), 3 lỗi | file `outputs/public/submission_final_v3_think0.jsonl` → operator nộp | [#177](https://github.com/DungNguyen2203/lifemate/issues/177) |
| **Prompt v5** (#181) vs v3, Qwen3.5 không nghĩ (7986 → 7987 vs 7989, cùng lát normal) | fold dev291 | **58.95** vs 54.96, Δ **+3.99**, CI90 [+0.73, +7.22], P 0.98, W/L/T 39/28/224; max 22.9s | **thắng** → thử ghép với think0 (8130 → 8132, đối chứng 8131) trước khi làm final | [#181](https://github.com/DungNguyen2203/lifemate/issues/181) |
| Đối chứng lát GPU: model 7729 chạy lại trên normal 2g (7989) vs small 1g (7942) | fold dev291 | 54.96 vs 55.29, Δ −0.33, CI90 [−1.19, +0.47], 1/2/288 | **lát GPU đổi kết quả** (3 mẫu) → mốc cho job normal là **7989**, không phải 7942 | [#181](https://github.com/DungNguyen2203/lifemate/issues/181) |
| Code main mới (#165 rail/parser + #168 mặc định), model 7729 (7942) vs 7730 | fold dev291 | 55.29 = 55.29, 291 hoà (1 dòng khác, cùng hash) | trung tính → không chạy lại public | [#165](https://github.com/DungNguyen2203/lifemate/pull/165) |
| WiSE-FT α 0.6 / 0.8 trên adapter 7729 (7784 / 7786) vs α 1 (7730) | fold dev291 | 54.87 / 54.42 vs 55.29; P 0.40 / 0.24 | **WiSE-FT thua** | [#87](https://github.com/DungNguyen2203/lifemate/issues/87) |
| ASR large + context prompt (7928) | ASR dev291 | entity-error 15.12%, WER 17.2% | kém beam5 (12.71% / 8.80%) → không bật | [#120](https://github.com/DungNguyen2203/lifemate/issues/120) |
| Qwen3.5 + v3 + D4 0.15 vs Qwen3.5 + v3 (7732 vs 7730, fold lớn) | fold dev291 | 54.18 vs 55.29, Δ −1.11, CI90 [−4.58, 2.38], P 0.30 | **D4 thua** → không làm final v3 | [#104](https://github.com/DungNguyen2203/lifemate/issues/104) |
| Qwen3.5 + v3 vs Qwen3.5 + v1 (7730 vs 7463, fold lớn, fla) | fold dev291 | 55.29 vs 55.79, Δ −0.49, CI90 [−4.16, 3.11], P 0.41 | v3 không thêm điểm trên Qwen3.5 (nhiễu) | [#104](https://github.com/DungNguyen2203/lifemate/issues/104) |
| D5 pilot: Qwen3.5-35B sinh 200 → Gemma verify (7733/7734) | đọc tay | **G0 không đạt**: 36/109 lặp câu hiện tại vào history, 5/15 audio_text giọng trợ lý → **bỏ D5** (31/10) | — | [#65](https://github.com/DungNguyen2203/lifemate/issues/65) |
| Tất định Qwen3.5 + ASR large: dev291 thứ tự ngược (7775) vs xuôi (7464) | dev291 | **291/291 giống từng byte** | R1/R2 đạt | [#55](https://github.com/DungNguyen2203/lifemate/issues/55) |
| Audit tham số Qwen3.5 (7274) + ASR large 7244 (job 7774) | safetensors | **5.815B** (LLM 4.206B + ASR 1.610B) | dưới giới hạn <6B, LLM <5B | [#92](https://github.com/DungNguyen2203/lifemate/issues/92) |
| B0: v3 + ASR beam 5 | public | **49.22** | điểm public đầu tiên | [#16](https://github.com/DungNguyen2203/lifemate/issues/16) |
| LLM 6769 | public | 48.44 | −0.78 so với B0 (trong mức nhiễu): dev291 tăng không chuyển sang public | [#16](https://github.com/DungNguyen2203/lifemate/issues/16) |
| B0 | dev291 | 57.86 | mốc cũ | [#13](https://github.com/DungNguyen2203/lifemate/issues/13) |
| ASR gợi ý tên (`ASR_PROMPT`) | dev291 | 57.48 | không giúp → tắt | [#13](https://github.com/DungNguyen2203/lifemate/issues/13) |
| P1: prompt v2 + digits + augmentation | dev291 | 55.60 | kém v3 | [#13](https://github.com/DungNguyen2203/lifemate/issues/13) |
| **LLM 6769 (lr 2e-4)** | dev291 | **63.52** | +5.66 trên dev291, nhưng public không tăng | [#2](https://github.com/DungNguyen2203/lifemate/issues/2) |
| H0: prompt v2, không augmentation, split app-holdout | dev-unseen | 41.70 | đối chứng cho H1 | [#9](https://github.com/DungNguyen2203/lifemate/issues/9) |
| **H1: prompt v2 + augmentation** | dev-unseen | **45.82** | **+4.12 so với H0**: augmentation giúp với tool lạ | [#9](https://github.com/DungNguyen2203/lifemate/issues/9) |
| HB: công thức B0 (prompt v1, không augmentation), split app-holdout | dev-unseen | 42.23 (49/154) | mốc để so H2 (6769) / H3 (A1) | [#45](https://github.com/DungNguyen2203/lifemate/issues/45) |
| H2: công thức 6769 (lr 2e-4), split app-holdout | dev-unseen | 38.58 (48/154) | −3.65 so với HB, CI90 [−8.2, 0.7], P(Δ>0) 0.08; lệch R5, chờ 7133 để so sạch | [#45](https://github.com/DungNguyen2203/lifemate/issues/45) |
| **H3: 6769 + augmentation A1**, split app-holdout | dev-unseen | **42.30** (48/154) | **+3.72 so với H2** (cùng code), CI90 [−1.3, 8.8], P(Δ>0) 0.89: augmentation giúp tool lạ | [#45](https://github.com/DungNguyen2203/lifemate/issues/45) |
| A1: 6769 + augmentation, persona split (code R1–R6 + R5) | dev291 | 57.27 (146/291) | −6.25 so với 6769 (6852, code P30): khác code, chờ mốc 7101 | [#9](https://github.com/DungNguyen2203/lifemate/issues/9) |
| A1 public (7039) | public | **48.55** | B0 49.22, 6769 48.44: cả ba trong ~0.8 điểm; augmentation (+3.7 dev-unseen) không chuyển sang public | [#16](https://github.com/DungNguyen2203/lifemate/issues/16) |
| Mốc mới: 6769 trên code R1–R6 + R5 | dev291 | **63.95** (163/291) | +0.43 so với code cũ (6852): runtime mới không gây tụt; A1 kém 6769 −6.68 cùng code | [#55](https://github.com/DungNguyen2203/lifemate/issues/55) |
| **Tất định** (6769, 2 thứ tự chạy) | dev291 | 291/291 giống từng byte | gate G0 đạt | [#55](https://github.com/DungNguyen2203/lifemate/issues/55) |
| **P0-b**: 6769 + augmentation A1 train trên fold lớn | fold lớn (291) | **47.43** (113/291) | mốc cho mọi gate trên fold lớn | [#70](https://github.com/DungNguyen2203/lifemate/issues/70) |
| Oracle fold lớn (transcript gold, P0-b) | fold lớn | **50.98** | +3.55 so với ASR thật: trần planner với tool lạ ≈ 51 → planner là nút thắt chính; trên 66 clip ASR chưa nghe Δ +14.4 | [#70](https://github.com/DungNguyen2203/lifemate/issues/70) |
| P2a: P0-b + phản ví dụ D4 (gỡ app / 2 ứng viên → ask / read rỗng → list) | fold lớn | 48.71 (116/291) | +1.28 so P0-b, CI90 [−2.6, 5.3], P 0.71: chưa qua gate; ask 10.3% → 4.8% (gold 7.9%) | [#80](https://github.com/DungNguyen2203/lifemate/issues/80) |
| P0-b với lr 1e-4 (thay 2e-4) | fold lớn | 44.17 (103/291) | **−3.26** so P0-b, CI90 [−6.2, −0.2], P 0.04: có augmentation thì giữ lr 2e-4 | [#70](https://github.com/DungNguyen2203/lifemate/issues/70) |
| **P2d: P0-b + prompt v3** (khối gợi ý số/giờ từ vi_itn) | fold lớn | **52.32** (121/291) | **+4.89** so P0-b, CI90 [1.6, 8.3], P 0.99: **qua gate**, cao nhất fold lớn | [#105](https://github.com/DungNguyen2203/lifemate/issues/105) |
| **Qwen3.5-4B** (sửa token dừng, công thức P0-b) | fold lớn | **55.79** (131/291) | **+8.36** so Qwen3, P 0.9997: **đổi base sang Qwen3.5** | [#104](https://github.com/DungNguyen2203/lifemate/issues/104) |
| D4 tỉ lệ 0.15 | fold lớn | 51.25 | +3.82, P 0.97: qua gate | [#80](https://github.com/DungNguyen2203/lifemate/issues/80) |
| Prompt v4 (v3 + tìm kiếm nguyên văn) | fold lớn | 51.57 | −0.75 so v3: không thêm gì | [#124](https://github.com/DungNguyen2203/lifemate/issues/124) |
| Bản gộp v1: Qwen3 + v3, toàn bộ dữ liệu, ASR large | public | **53.66** | +2.73 so B0 + ASR large; max 18.1s, 0 timeout | [#126](https://github.com/DungNguyen2203/lifemate/issues/126) |
| **ASR A2 medium** (6 epoch, SpecAugment, speed perturb, dữ liệu thi) | dev291 WER / entity-error | **9.15% / 14.78%** | so 6462 10.34% / 17.53%: **qua gate A2**; chờ e2e | [#73](https://github.com/DungNguyen2203/lifemate/issues/73) |
| **ASR A2 large** (cùng công thức) | dev291 WER / entity-error | **8.80% / 12.71%** | tốt nhất (6462: 10.34% / 17.53%); tổng tham số ≈ 5.57B; e2e 7313 đang chờ | [#73](https://github.com/DungNguyen2203/lifemate/issues/73) |
| **e2e ASR A2 medium (7121) + LLM 6769** | dev291 | **66.33** (172/291) | **+2.38** so 6462 (7101), CI90 [−0.2, 5.0], P 0.93: **qua gate** | [#73](https://github.com/DungNguyen2203/lifemate/issues/73) |
| e2e ASR A2 **large** (7244) + LLM 6769 | dev291 | 63.59 (161/291) | −2.74 so medium (P 0.05), ≈ 6462; chậm hơn (max 15.2s): WER tốt hơn nhưng e2e không tốt hơn → giữ medium | [#73](https://github.com/DungNguyen2203/lifemate/issues/73) |
| Đếm tham số từ safetensors | — | 4,786,326,016 | < 6B, LLM 4.02B < 5B | [#92](https://github.com/DungNguyen2203/lifemate/issues/92) |
| Chẩn đoán public A1 không nhãn | public | ask 9.5% so với train 14.1% | model hỏi lại ít hơn train | [#92](https://github.com/DungNguyen2203/lifemate/issues/92) |
| ASR Qwen3-ASR-0.6B zero-shot | WER dev | 32.92% (beam 5: 31.21%) | kém PhoWhisper fine-tune (10.34%) → **bỏ**, không fine-tune | [#28](https://github.com/DungNguyen2203/lifemate/issues/28) |
| RL (GRPO, SDK train, từ 6769) | dev291 | 63.84 | +0.32 so với 6769 (cùng 143 khớp): không tăng, dừng hướng này | [#25](https://github.com/DungNguyen2203/lifemate/issues/25) |
| Trần ASR: transcript gold thay ASR (LLM 6769, chẩn đoán) | dev291 | 71.56 (161 khớp) | ASR hoàn hảo chỉ +8.0; 28 điểm còn lại là lỗi planner | [#48](https://github.com/DungNguyen2203/lifemate/issues/48) |
| Tăng tốc train (ghép chuỗi) | smoke 400 ví dụ | 11.7 s/bước so với 29.4 (2.7×), token 3.9× ít hơn | áp cho mọi bản train mới | [#45](https://github.com/DungNguyen2203/lifemate/issues/45) |
| E1: fold lớn hold-out 10 app | — | train 801 / dev 291 (`data/app_holdout10/split.json`) | thay dev-unseen 154 mẫu làm thước đo chính | [#64](https://github.com/DungNguyen2203/lifemate/issues/64) |
| A3: entity-error ASR 6462 beam 5 (mẫu sai token quyết định: giá trị chuỗi không fuzzy hoặc động từ) | dev291 | **17.53%** (51/291; tính cả số/giờ qua R5), CER 5.92%, WER 10.34% | mốc cho A2: cần ≤ 14.9% (−15% tương đối) | [#71](https://github.com/DungNguyen2203/lifemate/issues/71) |

**Thước đo chọn model: fold lớn + public** ([#45](https://github.com/DungNguyen2203/lifemate/issues/45), [#64](https://github.com/DungNguyen2203/lifemate/issues/64)), vì dev291 không dự đoán public.

**Baseline v2 Phase 0** ([v2_2910_baseline-v2.md](docs/architecture/v2_2910_baseline-v2.md)) — đã code và merge, đang đo trên HPC:

| Mục | Thay đổi | Issue / PR | Đo |
|---|---|---|---|
| R1–R3 | Reset KV cache mỗi mẫu, cờ tất định trong worker, soft reserve 3s + đếm soft_stop | [#55](https://github.com/DungNguyen2203/lifemate/issues/55) / #60 | 7101 + 7102: dev291 hai thứ tự, phải giống từng byte |
| R6 | Rail nguồn x-ref + chặn lặp write `done:false`, veto trước SDK (validate không bị log, đã kiểm trên SDK train) | [#56](https://github.com/DungNguyen2203/lifemate/issues/56) / #61 | 7101 (bật) so với 7105 (tắt) |
| R4 | Clip > 30s chia đoạn ở khoảng lặng | [#58](https://github.com/DungNguyen2203/lifemate/issues/58) / #62 | test |
| E2 | `training/compare_runs.py` bootstrap ghép cặp | [#57](https://github.com/DungNguyen2203/lifemate/issues/57) / #59 | B0→6769 +5.67 [2.0, 9.3]; 6769→RL +0.32; 6769→oracle +8.04 |
| — | Chặn lặp token vô hạn khi decode | [#53](https://github.com/DungNguyen2203/lifemate/issues/53) / #54 | 7098 |

Operator 29/10: **hủy P2** (synth theo `DOMAINS` cũ, vùng xám, [#65](https://github.com/DungNguyen2203/lifemate/issues/65)), **dừng Q1**. Tiếp theo: fold lớn E1 ([#64](https://github.com/DungNguyen2203/lifemate/issues/64)), track A ([#66](https://github.com/DungNguyen2203/lifemate/issues/66)), track D ([#65](https://github.com/DungNguyen2203/lifemate/issues/65)). Handoff: [SESSION_HANDOFF_2026-10-29](docs/handoff/SESSION_HANDOFF_2026-10-29.md).

**Đang chạy / chờ GPU** (cập nhật 22/11): không còn job nào. Các hướng C1/C2/C3 (opd14 + thêm seed OPD) đã đo xong và không vượt 67.58 (bảng điểm public); Datastore đã xóa ([#408](https://github.com/DungNguyen2203/lifemate/issues/408)).

## 1. Cài đặt và chạy thử

Yêu cầu Python **3.10 trở lên** và Git. Core chỉ dùng thư viện chuẩn, nên demo/tests không cần GPU, dataset hay mạng.

```bash
git clone https://github.com/DungNguyen2203/lifemate.git
cd lifemate
```

**Windows PowerShell:**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
.\.venv\Scripts\python.exe -m lifemate demo --output result/demo.jsonl
```

**Linux/macOS:**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m unittest discover -s tests -t . -v
.venv/bin/python -m lifemate demo --output result/demo.jsonl
```

Muốn chạy inference thật thì cài thêm `pip install -e .[ml]`, với torch CUDA lấy từ `https://download.pytorch.org/whl/cu128`. Writer không ghi đè output cũ, nên mỗi lần chạy cần một tên file mới.

## 2. Chuẩn bị dữ liệu

Tải dữ liệu theo hướng dẫn của BTC và giữ **ngoài Git**: đặt bên ngoài repo hoặc trong `dataset/` (đã nằm trong `.gitignore`). **Data root là thư mục chứa trực tiếp `train/`, `public_test/` hoặc `private_test/`.**

```text
<data-root>/
├── train/        train.jsonl, train_tools_catalog.json, audio/, train_environment/ (chỉ SDK nạp), zaic_tools/
└── public_test/  public_test.jsonl, public_test_tools_catalog.json, audio/, public_test_environment/, zaic_tools/
```

Gói v3.2.0 (catalog schema 2.7.0) có 1,545 mẫu train và 634 mẫu public test. Luôn lấy ID từ manifest, không hard-code.

**Bảo vệ dữ liệu:** không commit hay push dataset, manifest/catalog, SDK `zaic_tools`, audio, nhãn, transcript, outputs, weights hoặc secrets, kể cả khi repo private. Không trích văn bản dataset vào tài liệu tracked. Luôn review `git diff --cached` trước khi commit.

## 3. Các lệnh CLI

| Lệnh | Mục đích |
|---|---|
| `demo` | Ba kịch bản tự tạo; giả lập, không dùng để nộp. |
| `inspect` | Kiểm tra metadata manifest/catalog và đường dẫn audio. |
| `validate` | Kiểm tra cấu trúc JSONL nộp bài và ID coverage. Không replay môi trường, không phải scorer. |
| `infer` | ASR + LLM thật với SDK của split: journal fsync, deadline cứng mỗi mẫu (kill tiến trình con), resume. |

```powershell
$env:HF_HOME = '<HF_HOME>'; $env:HF_HUB_OFFLINE = '1'
.\.venv\Scripts\python.exe -m lifemate infer --data-root dataset/train+public_test --split train `
  --ids train_0477,train_1168 --asr-config <asr.json> --llm-config <llm.json> --out outputs/runs/<run-id>
```

- Cấu hình chính thức: LLM bf16 trên GPU, `--budget-seconds 30`. Trên máy ít VRAM có thể dùng `--llm-dtype float32 --llm-max-memory '{"cpu": "24GiB"}' --budget-seconds 3600`, nhưng chỉ để kiểm thử.
- Exit code: 0 khi mọi mẫu ok; 2 khi có mẫu timeout/lỗi (journal giữ log SDK thật); 1 khi lỗi trước lúc chạy. `--partial-rows` vẫn ghi các mẫu timeout/lỗi bằng log SDK thật.
- Model được nạp trước, ngoài deadline của mẫu.
  - `--soft-reserve-seconds` (mặc định 5): khi còn ít hơn số giây này thì dừng gọi LLM, thay vì để tiến trình bị kill.
  - `--ids-file <split.json>` chạy key `dev` (đổi bằng `--ids-key`).
  - `trace.events` trong journal ghi các lần chuẩn hóa đối số, dùng lại kết quả read cũ và dừng sớm.
- Đánh giá trên dev (chỉ train gold):
  - chấm proxy: `python -m lifemate.evaluation --data-root … --predictions … --out …`;
  - phân loại lỗi: `python training/analyze_errors.py …`.

## 4. Huấn luyện (UIT HPC)

Mọi bước huấn luyện chạy trên UIT HPC qua Slurm. Trước khi làm, phải đọc `.agents/skills/run-uit-hpc/SKILL.md`, policy, và [hướng dẫn HPC](docs/hpc-execution.md). Chạy checker cho từng plan trước khi submit. Data, code, venv và cache nằm trên Datastore.

> **22/11:** toàn bộ `lifemate*` trên Datastore đã bị xóa ([#408](https://github.com/DungNguyen2203/lifemate/issues/408)). Bản lưu ở `build/keep` (ngoài Git, ~14 GB): `runs/wise_25410/merged` (model nộp, sha256 `e51c0edf…b5d2bc`), `runs/asr_ft_7244/checkpoint`, 22 adapter `planner_*/adapter`, `runs/` nhỏ (file nộp public/private, config, train_log), `server_20261122/x` (logs, script `.sh`, split JSON). Dữ liệu BTC (train, public, private) không lưu ở đó; lấy lại từ thư mục `dataset/`.

| Script | Việc |
|---|---|
| `training/train_asr.py`, `hpc/asr_train.sbatch` | Fine-tune PhoWhisper trên clip train (loại mọi clip của dev), rồi chấm WER dev |
| `hpc/asr_eval.sbatch` | WER dev với tùy chọn decode (beam search) |
| `training/transcribe_clips.py`, `hpc/asr_crossfit.sbatch` | Transcript ASR cross-fit (train trên một nửa, chép lời nửa kia) để SFT với input nhiễu |
| `training/prepare_planner_data.py`, `training/train_planner.py`, `hpc/planner_train.sbatch` | SFT LoRA cho planner, prompt render y hệt lúc inference, rồi eval next-call sạch + nhiễu |
| `hpc/planner_eval.sbatch` | Eval next-call với input là ASR thật của clip dev |
| `training/augment.py` + cờ của `train_planner.py` | P33: prompt v2, đổi tên app/tool/tham số, xáo thứ tự tool, ví dụ phục hồi |
| `training/generate_synth.py`, `training/synth_data.py` | P34: sinh app và hội thoại tổng hợp bằng teacher open-weights local, có bộ lọc |
| `training/train_grpo.py`, `training/rewards.py` | P35: GRPO với reward next-call bám luật chấm |

Kế hoạch huấn luyện, đổi model và thứ tự thí nghiệm P31–P37: [docs/training-plan.md](docs/training-plan.md). Split dev-unseen (hold-out theo app): `python -m lifemate.dev_split --holdout-apps`.

Model cuối train trên toàn bộ train bằng `SPLIT=../data/split_all.json`. Khi đó dev rỗng và bước eval được bỏ qua.

## 5. Container

```bash
# wheels/: mọi gói Python trừ torch, ghim theo venv HPC đã chấm điểm (tạo trên HPC: bash src/hpc/docker_wheels.sh)
docker build --build-context models=<dir có asr/ và llm/> --build-context wheels=<dir wheels> -t lifemate:<tag> .
docker run --rm --gpus all --network none -v <data>:/data:ro -v <result>:/result lifemate:<tag>
```

- Image nộp (16/11): bản public 67.58 + ASR 7244, nền `nvidia/cuda:13.2.0-devel-ubuntu22.04` (BTC yêu cầu CUDA 13.2), Python 3.12 từ deadsnakes trong venv, có gcc cho Triton JIT, torch 2.11.0 cu128, `/code/predict.sh`, notebook, `requirements.txt` do `pip freeze`. model_audit: 5,815,443,456 tham số, sha256 `model.safetensors` khớp bản lưu `build/keep/runs/wise_25410/merged`. File export MD5 `0498d3033b368ef5bb6dc9c55f1dfa96`. Cache Docker đã dọn (16/11) để giải phóng ổ E; muốn build lại, đặt trọng số từ `build/keep` vào build context `models`.
- Smoke 03/11 (`--network none`, CPU, 2 mẫu public): nạp model từ `/models`, SDK, journal và `submission.jsonl` đều chạy; ASR trùng từng chữ với HPC. Chưa đo thời gian trên GPU ≥ 16 GB (máy local chỉ có RTX 3050 4 GB).
- Mạng UIT làm hỏng TLS tới PyPI nên build không cài gì từ PyPI: torch lấy từ index PyTorch, còn lại từ `wheels/` (`--no-index`, kiểm SHA256SUMS).

- Entry point là `CMD bash /code/predict.sh` → `python -m lifemate.container`; cấu hình ở `configs/container/`.
- Layout mount (`/data/<split>/`, `/result/submission.jsonl` kèm `time`) theo hướng dẫn Docker của BTC (15/11). Override bằng biến `LIFEMATE_*`; xem [container contract](docs/container-contract.md).

## 6. Cấu trúc dự án

```text
src/lifemate/
├── data.py, catalog.py, contracts.py   # input sạch (không nhãn), tool theo quyền, giao diện chung
├── asr.py, evaluate_asr.py             # ASR offline và WER dev
├── context_builder.py, llm_backend.py  # prompt ≤16,384 token, LLM greedy + prefix KV cache
├── decision_decoder.py, planner.py     # decode <tool_call>, planner
├── asr_context.py, text_normalize.py   # prompt ngữ cảnh ASR, số đọc bằng chữ -> chữ số (tùy chọn)
├── arg_normalizer.py                   # chuẩn hóa đối số theo schema trước validate (ISO, số, enum)
├── agent.py, inference.py, runtime.py  # vòng lặp agent, một ToolEnv SDK mỗi mẫu
├── worker.py, batch.py, checkpoint.py  # deadline cứng, batch, journal/resume
├── cli.py, container.py, models.py     # demo / inspect / validate / infer; entry container
├── evaluation.py, repro_check.py, benchmark.py, dev_split.py
└── submission.py, demo.py
training/   # SFT, ASR fine-tune, cross-fit, phân tích lỗi (chỉ chạy trên dev, không dùng khi inference)
hpc/        # Slurm job scripts + env.sh (cache trên Datastore)
configs/    # model config pin revision; configs/container/ cho image
tests/      # fixtures tự tạo, không cần dữ liệu BTC (246 tests)
docs/       # roadmap, handoff, reports theo phase, hướng dẫn HPC/container
```

## 7. Phát triển và cộng tác

- Trạng thái đã chốt của dự án nằm ở [docs/STATE.md](docs/STATE.md); việc đang làm nằm trên [GitHub Issues](https://github.com/DungNguyen2203/lifemate/issues). Quy trình mỗi session cho người và AI: mục "Cách làm việc nhóm" trong [AGENTS.md](AGENTS.md).
- Mỗi việc một issue, một nhánh `<loại>/<số-issue>-<mô-tả>`, có test (TDD cho thay đổi hành vi) và PR vào `main`; không push thẳng vào `main`. Đổi thứ đã chốt (dev split, prompt, `contracts.py`, evaluator) phải mở issue `decision` trước.
- Không dùng `git add .`; chỉ add đúng file và review `git diff --cached`. Xem [CONTRIBUTING.md](CONTRIBUTING.md).
- Các skill agent nằm trong [.agents](.agents/README.md) (`lifemate-project`, `run-uit-hpc`). Thư mục `references/` của skill HPC là nguồn nội bộ, chỉ giữ local.
- Workflow [GitHub Actions](https://github.com/DungNguyen2203/lifemate/actions) chạy tests trên Python 3.10/3.12, Linux và Windows.

## 8. Giới hạn và quy tắc cuộc thi

- Toàn hệ thống **dưới 6B** tham số, LLM **dưới 5B**, context tối đa **16,384** token.
- Inference offline, tối đa **30 giây/mẫu** trên A30/16-core CPU/64 GB RAM.
- Không gán nhãn public/private test để train/tune. Transcript và gold của train không được vào input inference.
- Chỉ SDK được đọc dữ liệu môi trường. Mỗi mẫu một `ToolEnv`, không reset, không replay history; giữ đủ log mọi call, kể cả call bị từ chối. Hash lấy từ SDK.
- Tài nguyên công khai phải thỏa điều kiện về ngày phát hành và giấy phép.

Luật và cập nhật chính thức xem ở [portal LifeMate](https://challenge.zalo.ai/portal/lifemate). Đây là dự án độc lập của đội thi, không phải starter chính thức của BTC.
