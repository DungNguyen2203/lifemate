# Session handoff 30/10/2026 (tối): Qwen3.5 + prompt v3, distillation, dọn Datastore

> Viết cuối session của DungNguyen2203. Session sau đọc theo thứ tự:
> 1. `AGENTS.md`;
> 2. `docs/STATE.md`;
> 3. file này;
> 4. issue [#123](https://github.com/DungNguyen2203/lifemate/issues/123) (sổ quy luật L1–L10).
>
> Không cần đọc handoff 29/10 trừ khi cần lịch sử.

## 1. Kết quả chính

**Điểm public (portal BTC):**

| Bản nộp | Điểm |
|---|---|
| B0 | 49.22 |
| 6769 | 48.44 |
| A1 | 48.55 |
| B0 + ASR medium 7121 | 49.11 |
| B0 + ASR large 7244 | 50.93 |
| **final v1**: Qwen3 + prompt v3 + augmentation, train toàn bộ dữ liệu, ASR large | **53.66** |

**Fold lớn `data/app_holdout10/split.json`** (thước đo chọn model, #64/#128; mốc P0-b = 47.43):

| Thí nghiệm | Fold lớn | Δ so P0-b | P(Δ>0) | Kết luận |
|---|---|---|---|---|
| lr 1e-4 | 44.17 | −3.26 | 0.04 | Bỏ |
| P2a (D4 0.5) | 48.71 | +1.28 | — | Chưa qua gate |
| **D4 0.15** | 51.25 | **+3.82** | 0.97 | Qua gate |
| **prompt v3** | **52.32** | **+4.89** | 0.99 | Qua gate |
| prompt v4 | 51.57 | −0.75 so với v3 | — | Bỏ |
| **Qwen3.5-4B** (prompt v1) | **55.79** | **+8.36** | 0.9997 | Chọn |

Qwen3.5 + ASR large trên dev291: p50/p95/max **9.3 / 18.6 / 23.5s**, 0 timeout.

**ASR:**
- 7244 (large, A2) là ASR đang chọn: WER 8.80%, entity-error 12.71%.
- Beam lớn hơn và trung bình checkpoint đều không giúp (L8).
- WER FLEURS (ngoài phân phối): 6462 11.33%, 7121 13.43%, 7244 11.76%.

**Quy tắc chọn (#128):**
- Mạnh hơn trên fold lớn (P ≥ 0.8) thì đổi ngay.
- ASR chọn theo entity-error rồi WER.
- dev291 chỉ để tham khảo.
- Thời gian ≤ 30s; lề an toàn max ≤ 25s đo trên MIG.

## 2. Job HPC (cập nhật 30/10 22:20) và việc phải làm khi từng job xong

**31/10 03:00:** 7729/7731 bị TIMEOUT (TimeLimit 4.5h tôi hạ xuống ở 30/10 cho dễ xếp lịch, train cần ~5.2h); 7727 sẽ TIMEOUT lúc ~06:11 (limit 8h, cần ~9.6h; operator chưa cho scancel). Đã nộp lại **có fla** (nhanh ~1.57×, PR #149): 7907 (v3), 7908 (v3 + D4), 7898 (final v2). **7896/7897 nộp thiếu SPLIT (train split persona, rò dev fold) → 7897 đang hold, 7896 vẫn chạy: không dùng kết quả của chúng.** 7896 FAILED 06:32 ở bước dev eval (không SPLIT → nạp base Qwen3-4B, lệch shape; job có SPLIT không chạm bước này); đã xoá trọng số. 7897 đã hủy (operator). **06:14 đã làm** `planner_7727` → symlink `planner_7898` (bản dở: `planner_7727_timeout`). 7911 TimeLimit nâng lên 1 ngày (07:20). **07:20 hold 7730 7732 7783 7785** để 7910 → 7911 (đường dài nhất) lấy slot trước (cùng priority thì Slurm xếp theo job ID). **Khi 7911 RUNNING: `scontrol release 7730 7732 7783 7785`.** `runs/planner_7729` → symlink `planner_7907`, `planner_7731` → `planner_7908` (bản timeout: `*_timeout`); dependency của 7730/7783/7785 → 7907, 7732 → 7908, 7728 → `afterany:7727,afterok:7898`. **Khi 7727 dừng:** `mv runs/planner_7727 runs/planner_7727_timeout && ln -s planner_7898 runs/planner_7727` (7728 đọc `runs/planner_7727/merged`). Nhóm tối đa 3 job cùng lúc. Lưu ý: so 7730 với 7463 giờ có thêm biến fla (7274 train fallback).

| Job | Việc | Khi xong thì làm |
|---|---|---|
| ~~8454–8457~~ (7972 xong 22:51: vote@4 57.59, **oracle@4 70.45**, pass@4 60.71% → T3 như đã xếp, không K=8, bỏ T1-d) / **8459–8462** (8000a) | v5 T0-a #235: e2e 453 lấy mẫu T 0.7, seed 1–4, cây `lifemate235`, config = `runs/e2e_8264|8265/llm.json` + `dev_sampling` | `python -X utf8 training/ensemble_runs.py runs/e2e_8454 … 8457` (chỉ 4 run lấy mẫu, **không** gộp 8264) → pass@4, oracle@4, vote@4; vote@4 so greedy 8264/8265. oracle@4(7972) ≥ 75 → T3 mạnh (thêm seed 5–8 cho 8469–8476); < 68 → chỉ RFT rẻ, dồn T6/T5. vote@4 > greedy → mở T1-d |
| ~~8458~~ (453: +1.12, P 0.92) / ~~8463~~ (291: +3.28; **66 mẫu chưa nghe +13.46** → T5 ưu tiên 2; đo với 6462, bản nộp dùng 7244) | v5 T0-b #235: ORACLE=1, 7972, 453 / fold 291 | so 8264 (453) và 8131 (291) bằng `compare_runs.py`; đọc Δ trên mẫu ASR 6462 **chưa nghe** (66 mẫu sạch của 291 + phần 453 chưa nghe, đếm trước). Δ ≥ 4 → T5 ưu tiên 2; ≤ 2 → T5 chỉ rail tên |
| **8571 + 8572 → 8573 → 8574; 8575 (+ adapter 8320) → 8576 → 8577** | v5 T2-a #237 bản final soup trên 1545 (cây `lifemate256`, `--no-merge`): A augfix 2 seed, B think0+augfix 2 seed → wise_ft α 1 → public small (ASR 7244, SNAPS 4 loại) | `runs/public_<job>/submission.jsonl` → validate, timing (max ≤ 25s), `outputs/public/submission_final_v5_soup_{augfix,t0aug}.jsonl` + `.describe.md` → giao operator. 8512, 8518, 8520 đang hold để A/B lên slot; vòng nền release khi 8571/8572/8575 chạy (nếu session chết: release tay) |
| ~~8464 → 8465~~ (453 **64.00** = seed tốt, +7.68 so seed xấu: soup thắng) | v5 T2-a #237: soup 8000a + 8267 (`wise_ft.py --adapters A B --alpha 1`) → e2e 453 config 8265 | thắng khi ≥ 64.03 (seed tốt); thua → xoá `runs/wise_8464/merged`; thắng → soup thêm 8326 + 8424 sau 8426 |
| ~~8466/8467, 8469–8478~~ (huỷ 21:58, thiếu fla) → **8506 (a), 8512 (b) → smoke 8468 → lấy mẫu 8507–8510 / 8513–8516, greedy 8511 / 8517 (HOLD)** | v5 T3 #239: think0 + augfix (recipe 8326) trên `app_holdout10_train_half_{a,b}` (log phải `transcript_records 399`); smoke 8468 (7972, 10 mẫu 453); lấy mẫu ORACLE + `TRANSCRIPTS=../data/crossfit_transcripts.json` T 0.8, THINK_STEPS 7, budget 128, BUDGET 90, seed 1–4, cây `lifemate239` | **Smoke 8468 đạt (02/11 00:20) → đã release 8507–8511, 8513–8517.** Đọc journal smoke 8468: (a) `trace.rationales` có khoá ngoài "0" ở mẫu nhiều bước; (b) rationale bước ≥ 1 không rỗng, không lặp vô nghĩa (LoRA think0 chưa từng học nghĩ sau bước 0); (c) 0 timeout với BUDGET 90; (d) `request_text` là text cross-fit, không phải gold. Đạt → `scontrol release 8507,8508,8509,8510,8511,8513,8514,8515,8516,8517`; (b) hỏng → scancel và nộp lại `THINK_STEPS=0`. Xong: `python training/rft_rationales.py --data-root ../data --runs runs/e2e_8507 … 8510 runs/e2e_8513 … 8516 --base runs/synth_7910/rationales.json --out runs/rft_v1/rationales.json` (chỉ giữ episode có tên call đúng thứ tự gold) → SFT 2 seed: **nhánh 1 chỉ bước 0** (rationale ≤ 64 token cho khớp think_budget 64 lúc chạy, hoặc tăng budget và đo max trên small), nhánh nghĩ mọi bước tách riêng (đổi timing; 8008 max 29.3s), recipe 8326, SPLIT fold → e2e 453; xoá `merged/` 8466/8467 sau khi lấy mẫu |
| **8511, 8517** | v5 T3 #239: greedy model nửa a/b (8506/8512) trên nửa chưa thấy, ORACLE + transcript cross-fit, think0 như 8264 | (1) mẫu khó cho SFT RFT = greedy < 1 mà có seed lấy mẫu đạt 1.0; (2) **dữ liệu thiết kế T1-b/T1-c** (#238): lỗi hỏi lại / giá trị tự do của model trên record train chưa thấy; mô phỏng rule trên đây rồi mới e2e 453 |
| ~~8480–8483~~ (huỷ, thiếu fla) → **8518 → 8519, 8520 → 8521** | v5 T6-a #242: prompt v6 (v3 + lịch 14 ngày), recipe 8326, seed 20261027 / 20261028, cây `lifemate242` | log `transcript_records 801`; so từng seed và TB với 8328 (61.30) / 8426 bằng `compare_runs.py`; thắng (Δ TB ≥ +3, mọi seed ≥ seed tốt mốc − 1) → STATE §4 sang v6 + final; thua → xoá merged/ 8518, 8520 |
| **03/11 11:15 — thầy chuyển sang normal (NF4):** cả 2 slice 3g.71gb bị nhóm khác giữ (AllocTRES 2/2) → huỷ 8709–8712 và 9302–9306. Cây `lifemate305` (PR #306: `opd_dump.sbatch` `TEACHER_CONFIG`, `hpc/gate_teacher_nf4.sh`). 9318: thầy NF4 (`configs/llm-qwen38-27b-think0.json` + adapter bf16 của 8656) e2e 100 mẫu đầu của 453 (`runs/nf4check_ids.json`, ASR 6462, BUDGET 300); mỗi job dump chạy cổng NF4 ≥ bf16 − 2 trước. KD: dump 9319/9320 (chuỗi RFT s1/s2) → 9321/9322 (RFT + KD 0.5) → soup 9323 → public 9324. OPD: rollout 9331/9332 (9300/9301 chết vì thiếu `ASR_RUN`) → dump 9333 → 9334/9335 → soup 9336 → public 9337. Seed 9291 (đang chạy) → 9292 (nice 100: nhường job thầy) → soup7 9293 → public 9294. RFT fold f291 8697: 61.92 (ASR 7244; mốc cùng cấu hình đã huỷ). | | |
| **03/11 12:00 — thầy 27B 75.05 trên 453, chưng cất là hướng chính:** 8656 xong (gate `runs/e2e_8656_gate` 75.05; vết `e2e_8656_s{1,2}p{1,2}`). So 9121 (học sinh): thầy lấy lại 45% điểm mất. Đang chạy: RFT 1545 8700/8701 → soup 8702 → public 8703; **KD 8709 (large 72h) chờ slice 3g.71gb** (cả 2 slice đang bị nhóm khác dùng; giữ ≤ 2 job thường để 8709 vào ngay khi có slice: làn A 8701 → 8703 → OPD, làn B 8700 → seed 9291 → 9292 → soup7 9293 → public 9294). **On-policy (PR #303, cây `lifemate300`)**: rollout soup5 (`wise_9275`, merge lại soup5 cho Docker) 9300/9301 (801 fold-train, T 0.7) → `opd_dump.sbatch` 9302 (large) → 9303/9304 (B + `--opd-records`, KD thuần) → soup 9305 → public 9306. Huỷ 8704/8713 (public ASR all), 9115/9124/9125 (ask_cf). Soup5 public **63.81** = bản nộp chính. | | |
| **03/11 01:00 — qua đêm, tự chạy trên HPC (máy operator tắt):** **ask_cf (#238, PR #293, cây `lifemate293`)**: fold 9108/9109 (công thức 8326/8504 + `--ask-cf-prob 0.25`, chỉ adapter) → soup 9111 → e2e 453 9112 / f291 9113; mốc cùng cây code: soup 8326+8504 9110 → 453 9121 / f291 9114 (không so với 8621: cây 235 khác inference code); decode bám gold seed 1 9115 (f291 + r453: đếm hỏi đúng ở bước gold hỏi trên tool lạ, so 8842 = 7/21). **Final có cổng**: 9122/9123 (1545, công thức 8320/8575 + ask_cf 0.25) chạy `gate_askcf.sh` trước khi train: chỉ train nếu Δ453 (9112 vs 9121) > 0 **và** Δf291 (9113 vs 9114) > 0, không thì exit 1 → soup 9124 → public 9125 (cấu hình B, ASR 7244) không chạy (huỷ tay các job DependencyNeverSatisfied). **Soup5 B**: 8716/8717 (seed 3/4) → 8718 → public 8719 (dependency `after:9109`); 8720 (ASR all) huỷ vì **B + ASR all public 63.09** (hoà, nghiêng xấu lần 2). Soup3 (`outputs/public/submission_v5_t2_soup3B.jsonl`) chưa nộp (hết lượt 02/11). Datastore: xoá `wise_8714/merged`, `tts_8916`; vòng dọn local đã dừng → sáng 03/11 dọn tay merged của 8718 (sau 8719), 9110/9111 (sau e2e), 8743… Docker: trọng số B ở `E:\AI-Cache\lifemate-models\B` đã khớp sha256 HPC (llm 2766eb6e…, asr 3f991b5a…); build lại từ worktree `E:\LifeMate-docker` (nhánh `feat/211-docker-pins`; lỗi 02/11: đổi nhánh trong lúc build làm lần thử lại đọc Dockerfile cũ). | | |
| **02/11 21:30 — DPO r2 public 62.25** (`outputs/public/submission_v5_t3_dpo.jsonl`, SHA256 `99ccdaac…`) < B 63.21 → giữ B; xoá `dpo_8843/merged` (adapter giữ). Đã thử xong: DPO on-policy cross-fit (r2), ASR TTS/FLEURS, soup ASR, ASR all. Còn chạy: soup3 B public 8715, B + ASR all public 8680, seed 3/4 → soup5 (8716–8720), thầy 27B 8656 → hấp thụ. | | |
| **02/11 20:40 — T5-c hoà, DPO train xong, B merged hỏng 1 MB trên NFS:** ASR 8917 (7244 + FLEURS + TTS) dev291 WER 8.95% / thực thể 13.40% (7244 8.80% / 12.71%), e2e 8918 65.20 vs 8665 64.80 (Δ +0.4, P 0.58) → giữ 7244, xoá `asr_ft_8917/checkpoint`, `wise_8912/merged`; giữ `tts_8916` (1.3G). DPO 8843 xong (1022 dòng, 1 epoch, 1h52): loss 0.52, rewards/accuracies 0.887, margin 2.03, rewards/chosen −0.37 → public 8844 đang chạy. **`runs/wise_8576/merged/model.safetensors` (B) có 1 MiB (offset MiB 4667) đọc từ login node là treo** (scp/dd đều kẹt đúng chỗ đó; node tính toán vẫn đọc được: 8843 nạp B lúc 16:56) → 8969 merge lại B từ adapter 8320 + 8575 (ALPHA 1) để tải về build Docker. Docker local: layer pip đã cache (`lifemate-warm:pip`), mạng UIT làm hỏng phiên TLS tới PyPI → Dockerfile tách mỗi pip install 1 layer (nhánh `feat/211-docker-pins`). | | |
| **02/11 17:40 — DPO r2 cặp xong, T5-c nộp lại:** cặp on-policy ha 194 / hb 271 / f291 242 / r453 341 → 8843 train **1022 dòng** (26 prompt > 8192 bị bỏ, không cắt); kiểm trước khi release 8843: bước 0 `enable_thinking` true + lý do gold chung, bước > 0 false (khớp SFT và `planner.think_max_step`), TRL 1.17.1 chỉ thêm `<|im_end|>` khi chưa có (END đã có). Lỗi kiểu xml của `scorer_wrong` ("50000" vs 50000) sửa ở PR #285: 186 bước sai giả đã tự bị loại, 5 cặp hb lệch nhẹ (free text F1 > 0.6) giữ nguyên. 8844 xong: kiểm `public_8844/llm.json` repo = `runs/dpo_8843/merged` và số dòng khác B. **T5-c:** 8725 treo vì QOS mig1-18 thật giới hạn **4 CPU/job** (bảng policy ghi 12) → PR #286; 8907 lỗi tên giọng (`list_preset_voices()` trả (nhãn, id)) → PR #287; chuỗi mới (cây `lifemate287`, `outputs/hpc/scripts/t5c_asr2.sh`): smoke 8911 → TTS full 8913 → ASR 8914 → e2e dev291 8915 (planner 8664 merge lại từ adapter ở 8912 vì `planner_8664/merged` đã bị vòng dọn xoá). Docker: `configs/container/llm.json` đã trùng `runs/public_8577/llm.json` (B) trừ `repo`; đang tải B + ASR 7244 về `E:\AI-Cache\lifemate-models\B` để build. | | |
| **02/11 15:20 — soup ASR xong (#263):** 8735 (7244 seed 2) WER 9.39% / thực thể 15.46%, soup 8736 9.12% / 14.09% vs 7244 8.80% / 12.71% (dev291, greedy) → giữ 7244, huỷ 8737 (e2e) để 8842 lấy slot. Nhiễu seed ASR ≈ 0.6 WER / 2.8 thực thể: T5-c chỉ nhận nếu hơn 7244 rõ hơn khoảng đó. Xoá checkpoint 8735/8736 (giữ `dev_eval/`). Dữ liệu giọng địa phương ngoài: ViMD (CC BY-NC-ND), Bud500 (thẻ CC BY-NC-SA, "research only"), VietSpeech (gated, nguồn mạng xã hội, không nhãn vùng) đều không qua data ledger → giọng Trung chỉ còn preset TTS. Phân tích 8666 (transcript gold, 72.3): mất 27.7, lớn nhất ghi sai giá trị 7.2 (≈ 60% là văn bản tự do diễn đạt khác gold, token-F1 ≤ 0.6) → DPO r2 có cặp đúng loại này (scorer_wrong dùng fuzzy). ASR làm mất thêm 7.5 rải đều: ghi sai giá trị +3.1, đọc thừa +1.2, ghi thừa +1.2, thiếu ghi +1.2. | | |
| **02/11 14:00 — DPO r2 (#239, PR #281, cây `lifemate281`):** smoke 8840 (TRL 1.17.1, 3 bước trên cặp cũ `pairs_7958a_badstop`; merged bị vòng dọn xoá) · decode cross-fit mọi bước + `make_pairs` 8841 (8506 → nửa b, 8512 → nửa a) / 8842 (8326 → 291 + 453) → DPO/RPO trên soup B 8843 (`--sources on_policy --lr 2e-5 --beta 0.1 --rpo-alpha 1.0`) → public 8844 (ASR 7244, cấu hình `runs/public_8577/llm.json`). Đọc: `runs/pairs_<job>_<set>/counts.json` (errors_per_100_steps, unparsed_errors) và 3 dòng mẫu trong log 8843 (bước 0: rejected bắt đầu bằng đúng lý do gold). Nhận nếu public ≥ B + 2, hoà thì giữ B. Giữ `runs/dpo_8843/merged` tới khi có điểm (không merge lại được bằng wise_ft). **ASR all public 60.94** (8663, −1.2 so 62.14 cùng planner) → giữ ASR 7244; huỷ 8738–8740 (soup ASR all) và 8515–8517 (T3 b3/b4/greedy-b, thêm ít cho RFT; `planner_8512/merged` được vòng dọn xoá). Hold 8680, 8741, 8742 để decode DPO lấy slot trước, release dần: 8707/8714 (ngắn) → 8680 → 8741/8742 → 8716/8717 (vòng release nền b1fn0gju6 đã dừng; session chết thì release tay). Docker: HPC có `enroot` (không có apptainer); máy local Docker 29.9 + RTX 3050 4GB → build image ở local, smoke CPU vài mẫu, thời gian đo trên HPC qua public run. **Soup ASR (#263, PR #279, cây `lifemate279`):** 8735 (7244 seed 2, split.json) → 8736 (soup + dev291 entity/WER, so `asr_ft_7244/dev_eval`) → 8737 (e2e dev291 planner 8664, so 8665); 8738 (8662 seed 2, split_all) → 8739 → public 8740 (soup B). **v6 (#242):** 8518–8521 huỷ (cây `lifemate242` chưa bật fla mặc định → sẽ timeout) → 8741, 8742 → soup 8743 → 453 8744 / f291 8745; quyết bằng số mẫu `time_value` + không thua tổng. Giữ `planner_8664/merged` (planner thước đo ASR). Merged của soup ứng viên nộp (8714, 8718, 8702, 8709_*) bị vòng dọn xoá sau public: nếu thắng thì merge lại từ adapter (1 phút). Bỏ: T6-b sys.calc, rail hỏi lại (ask bias đã thua #172), T3 riêng (chỉ đổi lời lý do, hành động vẫn là gold), chặn lặp (2/634 dòng). Chờ lúc chấm gate 27B: nếu vết seed 2 còn > 8h thì huỷ 8656 sau vết seed 1 để hấp thụ chạy sớm. **T5-c TTS (#263, PR #277):** smoke 8725 (VieNeu-TTS v3 Turbo, `hpc/tts_synth.sbatch --limit 16`, cây `lifemate277`) → nếu ổn: synth đủ (2 giọng/câu) → ASR recipe 7244 + `--extra-pairs ../runs/tts_<job>/pairs_split.jsonl` trên split.json → dev291 (so 7244, planner 8664) và bản split_all → public. Hold tạm 8680, 8707, 8714, 8716, 8717 tới khi 8725 chạy, rồi 8515–8517 tới khi 8716/8717 chạy (vòng nền tự release; session chết thì release tay). **Datastore 02/11 11:30:** 252G cả tài khoản (lifemate ≈ 147G: cache 67G gồm 27B 55.6G, runs 58G, venv 16G; còn lại ~101G là thư mục khác của tài khoản, không đụng). Lỗi của mình 10:10: `planner_7727`/`planner_7729` là symlink tới 7898/7907 nên `rm …/merged` đã xoá **merged của 7898 và 7907** (adapter còn; dựng lại: `ADAPTERS=runs/planner_7898/adapter ALPHA=1 wise_ft.sbatch`). Vòng dọn `outputs/hpc/scripts/cleanup_loop.sh` (chạy trên máy operator) xoá merged/ khi mọi job đọc nó đã xong: 8512 (sau 8515–8517), 8664 (sau 8665/8666), wise 8707, 8695, 8709_fold*, 8714, 8702, 8709_all*, 8718; log `logs/cleanup.log`. **Soup B thêm seed (#237):** soup3 8005 + 8320 + 8575 → 8714 → public 8715 (ASR 7244); seed 3/4 lệnh 8575 → 8716, 8717 → soup5 8718 → public 8719 (ASR 7244) / 8720 (ASR all). Quy tắc chọn: public chênh < 2 điểm = hoà (SE cặp ~1.2–1.7); hoà ASR → dùng ASR all; rft vs rft+KD → nộp rft+KD trừ khi fold kém rõ (Δ ≲ −3). **8656 (large 72h, bf16: probe 63.5GB 18.3 s/bước ✔ → train → gate 453 → vết) → đồ thị `hpc/t4_absorb_submit.sh` (8668, 8681, 8688 huỷ): gom 8691 (small, vết thầy + T3 8507–8517) · **large 8709** (tự gom `rationales_kd.json` → KD dump 27B → học sinh KD 2 seed 1545 + fold → soup; 8692 huỷ vì chờ job small khi giữ large) · rft fold 8693, 8694 → soup 8695 → 453 8696 / f291 8697; KD fold soup → 8710 / 8711 · rft 1545 8700, 8701 → soup 8702 → public 8703 (ASR 7244) / 8704 (ASR all); KD 1545 soup → 8712 / 8713 · mốc soup B fold 8707 → f291 8708. Dọn sau eval: `wise_8695`, `wise_8692_foldrftkdsoup`, `wise_8707` merged, `planner_8664/merged` sau 8665/8666** · **8680**: public soup B + ASR all 8662 (8657–8661 huỷ; cây `lifemate261`/`lifemate264`). **T5 #263:** ASR all 8662 → public 8663 (planner 8005); dev291 8664 → 8665 (ASR 7244), 8666 (gold). Hold: 8515–8517 (T3 b), 8518/8520 (v6, cổng 453 không dự đoán public). Datastore 02/11 10:10: xoá merged 7727, 7729, 8491, 8504, 8506, wise 7150/8464/8573 (307G → 252G) ~~| 8623 (probe) → 8624 (train) → 8625 (gate 453); 8624 → 8626–8629 (vết) → 8630 → 8631→8632, 8633→8634 (học sinh)** (cây `lifemate259`, `--max-chain-tokens 8192`; 8529 OOM ở chuỗi 9,589 token / 32.5GB, 8530–8540 huỷ; 8518, 8520 hold tới khi 8623 xong, vòng nền tự release) ~~| 8524 → 8529 (probe) → 8530 (train 27B think0) → 8531 (gate 453); 8530 → 8532–8535 (vết 1545) → 8536 (gom) → 8537→8538, 8539→8540 (học sinh 2 seed)** (8526–8528 huỷ, đổi sang think0; cây `lifemate252`) | v5 T4 #249 (operator 01/11 22:30): tải Qwen3.8-27B full (rev `1d4bf0f2`, 55.6G) → probe NF4 4 chuỗi dài nhất → LoRA fold recipe 8330 (NF4, chỉ adapter) → e2e 453 (BUDGET 120), cây `lifemate249` | probe: đọc `max_vram_gb`, `seconds_per_step` trong `runs/planner_8526/train_log.jsonl`; OOM → thử `--ckpt-min-tokens 0` / giảm rank. 8528 > 65.73 (9B) → kd-dump `MODE=kd-dump --kd-teacher runs/planner_8527/adapter --kd-teacher-config configs/llm-qwen38-27b.json` (cùng args học sinh 8491) → học sinh KD 2 seed → e2e 453; cũng dùng 27B sinh vết cho mẫu khó T3. **Lúc 22:35 đã hold tạm 13 job pending của mình để 8524 lấy slot; vòng nền tự `scontrol release` khi 8524 RUNNING** — nếu session chết, release tay: 8459–8464, 8468, 8491, 8504, 8506, 8512, 8518, 8520 |
| (offline) | v5 T1-a #238: 0/3,250 quyết định sai schema | **không làm T1-a**; sang T1-b (quy tắc hỏi lại từ gold train) và T1-c |
| ~~7898 → 7728~~ xong 31/10 09:08 | **Final v2**: Qwen3.5-4B + v3 + augmentation, toàn bộ 1545 (fla), ASR large 7244 | 634 dòng → `outputs/public/submission_final_v2.jsonl`, validate OK. Thời gian (MIG 2g): p50/p95/max **9.6 / 19.7 / 25.6s**, 0 timeout, 0 > 30s; 1 sample > 25s (public_0340), 1 lỗi hết bước (public_0547, vẫn ghi các call đã chạy). **Public 61.89** (+8.23 so final v1 53.66): bản nộp chính |
| ~~7907 → 7730~~ xong 09:03 | Fold lớn: Qwen3.5 + v3 (fla) | **55.29** vs 7463 (v1) 55.79: Δ −0.49, CI90 [−4.16, 3.11], P 0.41, W/L/T 40/36/215 → v3 trung tính trên Qwen3.5 (có thêm biến fla). 7730 là mốc cho 7732/7784/7786/7912 |
| ~~7908 → 7732~~ xong 09:36 | Fold lớn: Qwen3.5 + v3 + D4 0.15 (fla) | **54.18** vs 7730 55.29: Δ −1.11, CI90 [−4.58, 2.38], P 0.30, W/L/T 37/42/212 → **D4 thua, không làm final v3** |
| 7774 | ~~Audit~~ **xong**: 5.815B (LLM 4.206B + ASR 1.610B) < 6B | Đã ghi STATE/README |
| 7775 | ~~Kiểm tất định~~ **xong**: 291/291 dòng giống từng byte với 7464 | Đã ghi #55, README |
| ~~7776 → 7928~~ xong 09:58 | ASR large 7244 + context prompt (prompt5, whole-sample), nộp lại trên normal | entity-error **15.12%** / WER **17.2%** vs beam5 12.71% / 8.80% → **không bật** `context_prompt` (#120). Có thể do whole-sample (không cắt clip), chưa tách |
| 7777 | Public: Qwen3.5 bản fold lớn (7274, chỉ train 801) + ASR large | Không phải bản nộp chính; dùng để kiểm tham khảo Qwen3.5 trên public nếu operator muốn |
| 7098, 7234 | A/B phụ: chặn token lặp (#53), NO_RAILS (#56) | **Đang hold** (31/10 00:45) cùng 7777 để nhường slot; release (`scontrol release 7098 7234 7777`) khi hàng đợi rảnh. Xong thì ghi kết quả vào issue |
| ~~7733 → 7734~~ xong 31/10 03:27 | D5 pilot: Qwen3.5-35B-A3B sinh 200 → Gemma verify 109 (54.5%) | **G0 KHÔNG ĐẠT** (#65): 36/109 lặp câu hiện tại vào history, 5/15 audio_text giọng trợ lý. **Operator chọn bỏ D5 (31/10 07:20)**, dồn sức cho hướng 3 và WiSE-FT. Đã xoá Gemma khỏi HF cache (22GB; blobs chung không còn mồ côi) |
| ~~7783 → 7784, 7785 → 7786~~ xong 10:08 | WiSE-FT α 0.6 / 0.8 trên adapter 7729 (#87) | α 0.6 **54.87** (Δ −0.43, P 0.40, W/L 29/29); α 0.8 **54.42** (Δ −0.87, P 0.24, W/L 16/19) vs 7730 55.29 → **WiSE-FT thua** |
| ~~7910 → 7911 → 7912~~ xong 15:02 | Hướng 3 (#148): lý do teacher (7910: 5054/5086) → train fold think (7911, 752 bước, 5.7h) → e2e fold small | **60.63 vs 7730 55.29: Δ +5.33, CI90 [+1.54, +9.04], P 0.99, W/L/T 54/34/203 → THẮNG.** Timing small 1g.18gb p50/p95/max 9.9 / 16.7 / **21.4s**, 0 timeout, 2 lỗi hết bước. → **8007** (chạy từ ~20:15 31/10, ước xong ~06:00 1/11 theo tỷ lệ token 25.4M/15.1M so với 7911) train final think trên 1545 (recipe 7898 + `--config llm-qwen35-4b-think.json --rationales ../runs/synth_7910/rationales.json --rationale-max-step 0`, fla, 24h; ước ~10h vì không pack) → **8008** public (small, ASR 7244, `LLM_BASE_CONFIG=src/configs/llm-qwen35-4b-think.json`). Khi xong: 634 dòng → `outputs/public/submission_final_v3_think.jsonl`, validate, benchmark (max ≤ 25s; final v2 đã 25.6s, think thêm ~1s → có thể 26–27s: vẫn < 30s), báo operator nộp, so 61.89 |
| ~~7942~~ xong 10:57 | Đo code main 3969a56 (#165 + #168 mặc định) trên cây riêng `/datastore/hangdv/lifemate165` | **55.29 = 7730**: 291/291 hoà, chỉ 1 dòng khác (train_1378: thêm 1 call bị từ chối, cùng state_hash). Timing p50/p95/max 8.7 / 15.9 / 20.1s. → **trung tính, không cần final v2b**. Sau 7912 đồng bộ `lifemate/src` cho Docker |
| ~~7989~~ xong 22:00 | Đối chứng lát GPU (#181): 7942 chạy lại trên normal 2g | **54.96 vs 7942 55.29: Δ −0.33, CI90 [−1.19, +0.47], W/L/T 1/2/288 → lát khác cho kết quả khác.** Timing p50/p95/max 6.6 / 12.4 / 15.4s. Mốc cho mọi e2e normal (7987, 7988, 8004, 8009…) là **7989** |
| ~~7972 → 7973~~ (DungTruong1610) xong | think0 fold (#177, normal) | 59.92 vs 7989: Δ +4.96, CI90 [+1.48, +8.47], P 0.99; vs 7912 (small, khác lát) Δ −0.71, P 0.36 → ngang hướng 3, train nhanh hơn ~3×. Timing max 18.3s. Final think0: 8005 (đang chạy) → 8006 public |
| ~~7986 → 7987~~ xong 01:28 | Prompt v5 (#181): recipe 7907 chỉ đổi `--prompt-version v5`, cây `lifemate165`, e2e normal | **58.95 vs 7989 54.96: Δ +3.99, CI90 [+0.73, +7.22], P 0.98, W/L/T 39/28/224 → THẮNG.** Timing p50/p95/max 6.6 / 12.8 / 22.9s, 0 > 30s |
| ~~8219 → 8231~~ xong 10:33 | **= 8131 (291 hoà), chỉ train_1141 đổi: hết lỗi, call vẫn sai → trung tính, đã merge (#201)**. #200: e2e fold model 7972 (think0) + retry nêu tool được phép, cây `lifemate200` (main + PR #201), normal | so `runs/e2e_8131`: mẫu khác phải giống hệt, train_1141 phải có call. Đạt → chạy lại public think0 (planner_8005 + snaps, small) |
| ~~8012~~ (DungTruong1610) xong 07:59 | Public planner_8007 + value snaps, small 1g | 634 → `outputs/public/submission_final_v3_think_snaps.jsonl`, validate OK. p50/p95/max 11.0 / 21.4 / **30.3s**: public_0055 timeout (8008 cùng mẫu 12.3s), ngược lại public_0086 27.4s ở 8008 → 13.2s. **Thời gian trên MIG 1g dao động tới ~2.5× giữa hai lần chạy cùng mẫu** → lề 30s của các bản nghĩ rất mỏng. 4/634 dòng khác 8008: 0251, 0253 do snaps; 0055, 0086 do thời gian |
| ~~8007 → 8008~~ xong 07:54 | **Final v3 think**: planner_8007 (think mọi bước, v3, 1545; 5379 ví dụ, 1254/1545 transcript như 7898, 9h30) + ASR 7244, small 1g, **không snaps** | 634 dòng → `outputs/public/submission_final_v3_think.jsonl` (+ `final_v3_think/journal.jsonl`), validate OK. Timing p50/p95/max **11.0 / 21.5 / 29.3s** (public_0510), 9 mẫu > 25s, 0 > 30s, **0 lỗi**. 298/634 dòng khác bản think0. 8012 (DungTruong1610) = cùng model + snaps |
| ~~8005 → 8011~~ (DungTruong1610) xong 03:34 | **Final v3 think0**: planner_8005 (think0, v3, 1545) + value snaps (date, minutes, free_text, email) + rail fix, ASR 7244, small 1g, cây `lifemate188` | 634 dòng → `outputs/public/submission_final_v3_think0.jsonl` (+ `final_v3_think0/journal.jsonl`), validate OK. Timing p50/p95/max **10.9 / 20.8 / 29.1s** (final v2 cùng lát: 9.6 / 19.7 / 25.6), 5 mẫu > 25s (public_0360 29.1s), 0 > 30s; 3 lỗi (2 chọn tool không có trong mẫu: 0141, 0511; 1 hết bước: 0388). Bằng chứng fold: think0 7973 +4.96 vs 7989; snaps+rail 8009 +3.30 vs 7989. **Public 62.14 → bản nộp chính** (think 8008: 61.46). **Rủi ro: max sát 30s** → nếu BTC chấm quá giờ thì quay về final v2 hoặc bật snapshot (#183, 8079) |
| ~~8130 → 8132, 8131~~ xong 07:08 | **8131 = 7973 (291/291)**; 8132 think0 + v5 **59.02 vs 59.92: Δ −0.90, CI90 [−3.85, +2.04], P 0.32 → v5 không cộng dồn, bản nghĩ giữ v3.** Timing 8132 max 18.7s |
| (cũ) 8130 → 8132, 8131 | Ghép think0 + v5 (#181), cây `lifemate193` = main eece0c2 (có rail fix c431d14, SNAPS tắt): 8130 train recipe 7972 + `--prompt-version v5`; 8132 e2e `PROMPT=v5`; **8131** đối chứng = model 7972 (think0 v3) e2e trên cùng cây | `compare_runs.py --a runs/e2e_8131/eval.json --b runs/e2e_8132/eval.json`; thắng (P ≥ 0.8) → train final think0 + v5 trên 1545 (recipe 8005 + v5), đổi STATE §4 sang v5; thua/hoà → giữ v3 cho bản nghĩ |
| ~~8262 → 8266; 8263, 8264, 8265~~ xong 12:41 → 453: think0 +0.51, v5 +1.47, augfix +6.98 (vs 7907); 744 không qua kiểm ngược, 453 qua | **M2 (#208)**: e2e trên 453 mẫu \"bị loại\" (`data/app_holdout10_rest453`, SHA `61874492`) cho 7907 (v3), 7972 (think0), 8000a (augfix), 7986 (v5; merged lại bằng wise_ft α=1 → `runs/wise_8262`), cây `lifemate208` = main 88540d8 | Kiểm ngược: Δ744(think0 − 7907) trong +0.25 ± 1.5 **và** Δ744(v5 − 7907) ≤ +1.5 → gate #208 áp dụng. **Sau 8266: xoá `runs/wise_8262/merged`** (8GB) trước khi 8267 ghi model |
| ~~8267 → 8268, 8269~~ xong 15:55 | **M1 (#208)**: recipe 8000a seed 20261028 | 453 **56.32** vs 8265 64.03 (Δ −7.71, W/L 44/89); fold 61.80 vs 8001 58.48 → **nhiễu seed ~7.7 điểm trên 453**; đã xoá merged/ 8267 |
| 8270, 8271 | L1 (#204): model 7972 trên 453, SNAPS 4 loại vs + clock (cây `lifemate204`); kèm lọc nửa B từ 8244/8245 | clock chỉ được bật nếu thắng trên 453 + nửa B (M-c) |
| ~~8320 → 8321~~ xong 18:38 | #218 **final think0 + augfix** trên 1545 → public small, SNAPS 4 loại | 634 dòng → `outputs/public/submission_final_v4_think0aug.jsonl` (+ `.describe.md`, `final_v4_think0aug/`), validate OK, max 26.6s; 453: +3.74 vs think0; **public 60.44 < 62.14 → không dùng** |
| ~~8333~~ → ~~8425 → 8427~~ (huỷ 01/11 21:40: sẽ timeout, không fla) → ~~8491 → 8492~~ (453 **60.89** = TB seed, < 62 → **dừng KD 9B**) | #219 KD: kd-dump teacher 9B (12MB, 987 chuỗi) → học sinh recipe 8000a + KD 0.5, **SPLIT=../data/app_holdout10/split.json** (8334 KeyError → #227; 8422 dừng vì thiếu SPLIT, fingerprint 1496 ≠ 987), cây `lifemate227` → e2e 453 | so TB 2 seed 8000a (64.03 / 56.32 = 60.18): ≥ 64 → seed 2 KD (plan v5 T4); < 62 → dừng KD từ 9B |
| ~~8324 → 8325~~ xong 16:07 | #214 R3: think0 + augfix + rationale-weight 0.2 (L3 R1 độ phủ 40% → bỏ lý do mới) | 453 **57.57** vs 8264 57.56 → trung tính; đã xoá merged/ 8324 |
| ~~8270, 8271~~ xong | #204 clock trên 453: 0 lần bắn, 453 hoà → không bật, #204 đóng | — |
| ~~8326 → 8327, 8328~~ xong 19:31; ~~8424 → 8426~~ (huỷ: không fla, 29 s/bước, sẽ timeout) → ~~8504 → 8505~~ (453 **59.27**; TB 2 seed 60.29 > 58.56 → giữ; soup fold **8620 → 8621**) | #218 think0 + augfix fold: 291 59.79 (= 7972), 453 61.30 vs 57.56 (+3.74); seed 2 (20261028, SPLIT fold, cây `lifemate227`; 8418 huỷ vì thiếu SPLIT) | TB(8328, 8505) ≤ 58.56 → augfix không giúp think0, bỏ; không thì 8326 + 8504 là soup T2-a. **8621 so 8465 (64.00)**: thua rõ → nộp A (8574) trước; ≥ → nộp B (8577) trước. **B đã nộp: public 63.21 = bản nộp chính mới**; **A đã nộp: public 61.87** (< 62.14 v3 think0, bản chính giữ nguyên; `outputs/public/submission_final_v5_soup_augfix.jsonl`) |
| ~~8329 → 8330 → 8331, 8332~~ xong 19:31 | #219 teacher Qwen3.5-9B: 453 **65.73** (vs 8000a 64.03 / 56.32), fold 61.46 | chỉ nhỉnh hơn seed tốt của 4B; 27B-FP8 tuỳ KD (8423) |
| ~~8274, 8278~~ xong | L3 R1 độ phủ 320/801 = 40% < 85% → chỉ R3; L4 pilot 124/200, soát tay lệch nghĩa → **G0 không đạt, dừng L4** | — |
| ~~8234 → 8235~~ xong 10:46 | causal_conv1d (#190): probe 1.06×, gradient trong ngưỡng; e2e 55.42 vs 54.96 (P 0.79), 15 dòng khác, p50 −2%, max +1.5s → **không bật** |
| (cũ) 8074 → 8075 | causal_conv1d (#190): build vào `pylib/causal_conv1d` + probe gradient/tốc độ → e2e fold như 7989 + PYTHONPATH conv1d | so `runs/e2e_7989`; nhanh rõ + không giảm điểm → bật trong env.sh và Docker |
| ~~8079~~ xong 04:22 | Snapshot e2e (#183): như 7989 + `SNAPSHOT=1`, cây `lifemate183` | 54.98 vs 54.96; p50 5.8s (−13%) nhưng **train_1722 bước 3 11.7s → timeout 32.1s**; 14/291 dòng khác → **không bật**, PR #185 giữ draft |; thắng (P ≥ 0.8) thì đổi STATE §4 sang v5 qua #181 và train final với v5 |
| 7385 | Synth 8K bằng Qwen3.6-35B-A3B-FP8 trên large | **Đã hủy** (operator, 31/10) |

**Lệnh bản gộp cuối** (chạy từ `/datastore/hangdv/lifemate`, chỉ sbatch nên chạy trên login được):

```
ISSUE=126 PROMPT=v3 BASE=src/configs/llm-qwen35-4b.json XML=1   RECIPE="--prompt-version v3 --epochs 2 --lr 2e-4 --noisy-fraction 0.7 --rename-prob 0.3 --shuffle-tools --drop-app-prob 0.3 --recovery-prob 0.15 --transcripts ../data/crossfit_transcripts.json"   bash src/hpc/submit_final.sh
```

**Chọn partition:** agent tự quyết (memory `hpc-normal-minimum`).
- **small:** e2e, eval, public, audit, probe, LoRA Qwen3.
- **normal:** train Qwen3.5, PhoWhisper-large, teacher ~24GB.
- **large:** job cần hơn 32GB.
- Trước khi nộp: `sbatch --test-only` để so giờ bắt đầu, đặt TimeLimit sát thực tế, chạy `check_plan.py` **trước** `sbatch`.
- Ước tính của `--test-only` có thể rất bi quan: ngày 30/10 nó báo 13/11 nhưng job chạy ngay trong đêm.

**Theo dõi:** watcher mẫu ở handoff 29/10 §4. Mỗi lần có job xong in `sacct`, kèm `du -sh runs cache`.

## 3. Datastore: bắt buộc theo dõi

- Quota khoảng **300GB cho cả tài khoản `hangdv`**. Không có lệnh quota, phải đo bằng `du`.
- **01/11 09:47 tràn quota lần 2** (lifemate 223GB + người khác ~100GB ≈ 325GB): 8219 (`Disk quota exceeded`) và 8074 chết. Đã xoá wise_7783/7785, rl_6984/6990, `merged/` của planner 7908 / 7986 / 8130 / 8007 (giữ `adapter/`, merge lại được) → lifemate ~175GB. Nộp lại: 8219 → **8231**, 8074/8075 → **8232 → 8233** (probe giữ lỗi nvcc trong log). Mỗi planner `merged/` 8GB: sau khi đo xong thì xoá `merged/`, giữ adapter.
- **01/11 22:10:** xoá `runs/planner_8330/merged` (teacher 9B, 17G; adapter giữ) → 232G. Các job đêm 01→02/11 ghi thêm ~56G merged (8424, 8425, 8464, 8466, 8467, 8480, 8482): sau mỗi phép đo xoá ngay merged/ thua, xoá 8506/8512 merged sau khi lấy mẫu + greedy xong. **Datastore 177G (01/11 21:55)** sau khi xoá 35B; 22:30 xoá thêm cache Qwen3.5-9B (19G, KD dump 9B đã có; adapter 8330 giữ) cho 27B (55.6G).
- Ngày 30/10 sau khi dọn: tổng 201.6GB, trong đó lifemate khoảng 105GB. Các thư mục `envs`, `models`, `nam_sva`, `freevvt`, `vinh_floweeg` là của người khác, **không đụng vào**.
- Tràn quota đã làm chết khoảng 15 job. Dấu hiệu: `Disk quota exceeded`, file bị cắt còn 0 byte, `.pyc` hỏng (`marshal data too short`), shard safetensors 0 byte.
- Operator cho phép tự xoá thứ tạo lại được hoặc thí nghiệm đã đo xong (memory `datastore-cleanup-allowed`). **Không** xoá:
  - planner 6619, 6769, 7449 (final v1), 7274 (Qwen3.5), 7300b;
  - ASR 7244 / 6462 / 7121;
  - cache của Qwen3.5-4B, PhoWhisper-large (Qwen3.5-9B: giữ tới khi xong KD 9B).
- **01/11 23:00, operator yêu cầu:** đã xoá Qwen3.5-35B-A3B-GPTQ-Int4 khỏi HF cache (27 blob riêng, 23G; không còn symlink hỏng ở 4B/9B/PhoWhisper) để nhường chỗ cho Qwen3.8-27B. `runs/synth_7910/rationales.json` (lý do teacher 35B) vẫn còn; muốn sinh lý do mới bằng 35B thì phải tải lại.
- **Qwen3.8-27B (T4):** vocab 248320 = học sinh (KD logit được), 64 layer, hidden 5120. Chỉ có slot normal 2g.35gb: bản FP8 (30.9GB trọng số) không train được trên normal; bản full bf16 (55.6GB) không vừa normal → tải **full** rồi nạp NF4 bằng bitsandbytes (QLoRA, ~17–18GB) sau job probe 1 bước backward; venv chưa có bitsandbytes (cần wheel). Chỉ tải khi KD 9B (8427) ≥ 64 và Datastore đủ chỗ (55.6G).
- Xoá model trong HF cache thì phải dọn cả `blobs/` mồ côi.
- Tải teacher bằng `training/fetch_model.py`, script này kiểm kích thước từng file so với Hub.

## 4. Đã sửa trong session (đều đã merge)

- Prompt v3 (#105) và v4 (#124).
- Qwen3.5 dừng ở `<|im_end|>` (#136, L9).
- `ASR_CACHE` cho e2e.
- `planner_pair.sbatch`: 2 lần train trên 1 GPU, thông lượng thật chỉ khoảng 1.25×.
- vLLM teacher:
  - chạy trong venv riêng `venv/vllm`;
  - spawn;
  - tắt flashinfer sampler;
  - giảm `max_model_len` và `max_num_seqs`.
- fla train với Triton 3.7.1 (`LIFEMATE_FLA_TRAIN=1`).
- `compare_asr.py`, `ood_wer.py`, `average_asr.py`.
- `model_audit`, `check_leak`, `diagnose_outputs`.
- WiSE-FT (kiểm α=1 khớp PEFT 0.0); merge từng module (#146).
- Hướng 3 nghĩ trước khi gọi tool (#148, PR #149): decoder bỏ lý do, `ThinkBudget`, `--rationales`, stage `rationales`.
- `planner_train.sbatch` không còn ghi đè PYTHONPATH (#149): trước đó fla chưa từng tới bước train. Từ nay `submit_final.sh` (có BASE) train Qwen3.5 bằng fla, khác 7727/7729/7731 (fallback torch) → final v3 có thêm biến này.
- Ép khuôn khi sinh: bỏ, vì 99/291 lỗi Qwen3.5 fold đều là call hợp lệ nhưng sai nghĩa (L10, #123).
- Sửa chuỗi `\n` thừa trong `e2e_dev.sbatch` (#95).

### Việc của DungTruong1610 (v2.1, đọc 31/10 14:00)

- #171 snap query (7950): 291/291 giống 7942, 0 lần kích hoạt → bỏ.
- #172 ask bias: bias cũ không kích hoạt ở XML (sửa PR #179); +1 (7978) nửa A 43.98 vs 45.65 (P 0.12) → bỏ đề xuất 5; 7979/7980 đã hủy. **Lưu ý:** 7978 chạy normal 2g còn mốc 7942 chạy small 1g → so lại 7978 với 7989 (cùng lát) lọc nửa A khi 7989 xong; kết luận chỉ đổi nếu Δ cùng lát > 0 với P ≥ 0.8 (ask: hỏi 10, đúng 4, thừa 6 nên khó đảo chiều).
- #173 DPO cross-fit: 7958 xong → 7961 dpo-pairs đang chạy → planner_dpo → e2e.
- #174 Hammer mask 0.3/0.5: 7960 đang train → e2e 7962/7963.
- #177 think0 (PR #178, `think_max_step`, pack lại ~3×): 7972 → 7973 sau 7912; script `lifemate177/submit_think0_final.sh` chạy khi 7912 thắng 7730.
- Lát 1g.18gb của small từng kẹt (12:18, `Nodes required ... reserved`). 7912 vẫn ở small để timing so được với 7730/7728; nếu kẹt > 15 phút sau khi 7911 xong thì chuyển normal và ghi rằng timing 2g không so được.

## 5. Việc còn lại

1. ~~Nộp final v2~~ xong: public **61.89** (bản nộp chính). D4 thua trên Qwen3.5 (7732) → không có final v3 từ D4. #165 đã đo bằng 7942 (= 7730, 291/291) → trung tính, **không cần** public_run lại adapter 7898. Code HPC `lifemate/src` (không phải git) vẫn chưa đồng bộ main: giữ nguyên tới khi 7912 xong để phép so không lẫn biến, rồi đồng bộ (cho Docker).
2. WiSE-FT thua (7784/7786); **hướng 3 thắng (7912)** → D5 vẫn đóng. Distillation D5 đã bỏ (31/10). Tập trung hướng 3 (#148: 7910 → 7911 → 7912) và WiSE-FT (#87: 7783–7786). **Operator: chỉ mở lại D5 khi cả hai đều thua 7730** → khi đó pilot lại 200 bằng prompt đã sửa (#154/#155), tải lại Gemma verify (revision cũ), qua G0 mới re-skin.
3. Bản Docker #1 (hạn 11/11 theo 2910):
   - build image với Qwen3.5 + ASR large;
   - chạy offline đủ 634 mẫu;
   - `model_audit` (< 6B);
   - đo thời gian trên A30. Operator tạm hoãn phần đo A30; Docker local chưa bật.
4. Cập nhật README "Tiến độ thí nghiệm" mỗi khi có kết quả; ghi job ID và kết quả vào issue.
5. **Mỗi bản submission giao cho operator phải kèm "Des## 6. Prompt cho session sau

```
Dự án LifeMate Zalo AI Challenge (giọng nói tiếng Việt → tool call). Trả lời tiếng Việt, ngắn.
Đầu session: git switch main && git pull --ff-only; đọc AGENTS.md, docs/STATE.md, file này (mục 2 = bảng job, cột cuối = việc khi job xong), rồi docs/architecture/v5_0111_plan.md (plan v5 bản 2: §3 thước đo, §4 hạng mục T0–T7, §5 lịch, §6 mốc, §7 duyệt).
Đọc đủ .agents/skills/run-uit-hpc/SKILL.md và references/uit-policy.md trước mọi thao tác HPC.
SSH: /c/Windows/System32/OpenSSH/ssh.exe -o BatchMode=yes hangdv@hpc.uit.edu.vn 'bash -lc "..."'. Watcher: bash outputs/watch/watch.sh (chạy nền, thoát khi có job đổi trạng thái; bật lại sau mỗi lần).

Sự thật đã chốt:
- Bản nộp chính: final v3 think0 public 62.14 (outputs/public/submission_final_v3_think0.jsonl + .describe.md; planner_8005, ASR 7244). Final v4 think0+augfix public 60.44 → không dùng.
- Gate: e2e trên 453 (data/app_holdout10_rest453/split.json, ASR_RUN=runs/asr_ft_6462, IDS=data/app_holdout10_rest453/split.json). Nhiễu seed ~7.7 → thay đổi có train lại cần ≥ 2 seed mỗi phía; thay đổi chỉ ở bước chạy đo 1 lần trên model 7972, so 8264 (57.56).
- Train fold PHẢI export SPLIT=../data/app_holdout10/split.json (thiếu là train trên split.json mặc định chứa 453 → rò). Kiểm log: transcript_records 801.
- Cây code mới nhất: /datastore/hangdv/lifemate227 (main 6947485); tạo cây mới bằng git archive HEAD | ssh tar -x vào lifemateNNN/src + symlink cache data logs models pylib runs tmp venv wheels → /datastore/hangdv/lifemate/.
- Plan file cho check_plan ở outputs/hpc/*.json; chạy python .agents/skills/run-uit-hpc/scripts/check_plan.py <plan> rồi sbatch --test-only trước sbatch.

Job đang chạy lúc bàn giao (01/11 21:40): 8424 → 8426 (think0+augfix seed 2, 453), 8491 → 8492 (KD học sinh có fla, 453; 8425 đã huỷ), T0 8454–8463, soup 8464 → 8465, T3 8506/8512 → smoke 8468 → 8507–8517 (hold), v6 8518 → 8519 / 8520 → 8521, think0aug seed 2 8504 → 8505 (xem mục 2). Mọi train Qwen3.5 phải có LIFEMATE_FLA=1 LIFEMATE_FLA_TRAIN=1 (planner_train.sbatch tự bật từ PR fla-default). Khi xong: so bằng python -X utf8 training/compare_runs.py --a <eval.json> --b <eval.json>, phân tích bằng training/fold_errors.py, rồi làm theo cột cuối mục 2 và plan v5.
Việc tiếp theo: làm theo docs/architecture/v5_0111_plan.md (bản 2, mục tiêu 90; §4 T0–T7, §5 lịch, §6 mốc A 04/11 / B 07/11 / C 12/11). Operator đã duyệt D1–D4 (#232): RFT/RL on-policy trên mẫu train cross-fit, bảng lịch 14 ngày trong prompt, tool tính toán ảo sys.calc (không gửi SDK, không ghi vào bài nộp), tăng giọng ASR bằng TTS.
Thứ tự ngày 02/11:
Đã làm 01/11 tối (code merged #236, #240): T0-a/T0-b/T2-a/T3 bước 1–2 đã submit (mục 2); T1-a đo offline = 0 vi phạm → bỏ.
1. Khi job xong: làm theo cột cuối mục 2 (T0-a quyết định T3; T0-b quyết định T5; soup; smoke T3).
2. T1-b: quy tắc hỏi lại, thống kê trên gold train 801 (tool nào hỏi, thiếu tham số bắt buộc nào); rail một chiều write → ask khi giá trị bắt buộc không có trong transcript/history/kết quả tool. Đo precision trên gold train trước khi e2e 453 (small, trần 18s).
3. T1-c: chép cụm từ cho trường tự do + rail tên thực thể, ngưỡng từ gold train.
4. T3 bước 3: SFT lại với rationale RFT (2 seed) khi 8469–8476 xong.
Số nền: oracle 7 run 4B trên 453 = 81.69, vote 63.99, pass@7 72.19%, all_zero 56 (training/ensemble_runs.py trên runs/e2e_8263 8264 8265 8266 8269 8325 8328). 291 bị nhiễm cho rail T1/T6 (đã đọc tay 34 mẫu đuôi) → quy ước phải xác nhận bằng gold train, gate 453.

Luật thường trực: tự merge PR khi test qua (.venv/Scripts/python.exe -X utf8 -m unittest discover -s tests); mỗi kết quả cập nhật README "Tiến độ thí nghiệm" + file handoff này (+ STATE khi sự thật đổi) trong cùng PR; tự chọn small/normal/large; theo dõi và dọn Datastore (~300GB cả tài khoản; giữ adapter/, giữ 8005, 7898, 7907, 7972, 8000a, 8320 merged và ASR 7244/6462/7121); mỗi bản nộp giao cho operator kèm outputs/public/<tên>.describe.md; báo khi có kết quả.
Cấm: đọc *_environment/; dùng nhãn/đầu vào public để train hay chỉnh; điểm giả; git add .; force-push; push backup/full-history-20261028; huỷ job của người khác (đưa lệnh cho operator). Giữ nguyên file chưa track docs/LifeMate_Zalo_AI_Challenge_2026_Phan_tich_de_bai_va_hang_muc_code.md và docs/v4_0111_planner-research.md.
```
