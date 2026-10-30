# Session handoff 30/10/2026 (tối): Qwen3.5 + prompt v3, distillation, dọn Datastore

> Viết cuối session của DungNguyen2203. Session sau đọc theo thứ tự:
> 1. `AGENTS.md`;
> 2. `docs/STATE.md`;
> 3. file này;
> 4. issue [#123](https://github.com/DungNguyen2203/lifemate/issues/123) (sổ quy luật L1–L9).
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

## 2. Job HPC đang chờ (30/10 22:00; vẫn `Priority`, chưa job nào chạy)

Node ở trạng thái `MIXED+PLANNED`: Slurm giữ chỗ cho job ưu tiên cao hơn ở partition khác dù còn lát GPU trống. Đã hạ TimeLimit để được backfill:

| Job | TimeLimit mới |
|---|---|
| 7727 | 8h |
| 7729, 7731 | 4h30 |
| 7733 | 3h |
| e2e | 1h30 |
| 7728 | 2h30 |

Nếu vẫn kẹt lâu: kiểm `scontrol show node`, `squeue --start`.

**Cập nhật 22:15:** 7727, 7729, 7731 đã chạy trên normal từ 22:11. Đã nộp thêm job nhẹ trên small:

| Job | Việc |
|---|---|
| 7774 | Đếm tham số Qwen3.5 + ASR large |
| 7775 | Kiểm tất định Qwen3.5: dev291 thứ tự ngược, so với 7464 |
| 7776 | ASR large + context prompt |
| 7777 | Public Qwen3.5 bản fold lớn (7274) |
| 7098, 7234 | Đã release |

**Chọn partition (operator 30/10):** agent tự xếp job lớn/nhỏ.
- **small:** e2e/eval/public, ASR eval, audit, probe, LoRA Qwen3-4B.
- **normal:** train Qwen3.5, train PhoWhisper-large, teacher vLLM ~24GB.
- **large:** chỉ job cần hơn 32GB.
- Trước khi nộp: dùng `sbatch --test-only` để chọn nơi chạy sớm hơn, đặt TimeLimit sát thực tế, và chạy `check_plan.py` trước `sbatch`.

| Job | Việc | Khi xong |
|---|---|---|
| **7727 → 7728** | **Final v2**: Qwen3.5 + v3 + augmentation, toàn bộ dữ liệu (fla + Triton 3.7.1) → public ASR large | Tải `runs/public_7728/submission.jsonl` → `outputs/public/submission_final_v2.jsonl`, validate, đưa operator nộp |
| 7729 → 7730 | Fold lớn: Qwen3.5 + v3 | So với 7463 (55.79) và 7302 bằng `compare_runs.py` |
| 7731 → 7732 | Fold lớn: Qwen3.5 + v3 + D4 0.15 | Nếu thắng 7730 thì làm final v3 = v2 + `--uninstall-prob 0.15 --ask-cf-prob 0.15 --empty-read-prob 0.15` |
| 7733 → 7734 | D5 pilot distillation: teacher A Qwen3.5-35B-A3B-GPTQ-Int4 sinh 200 bản ghi → teacher B Gemma-4-31B-w4a16 kiểm chéo | Gate G0: tỉ lệ qua lọc ≥ 60%, đọc tay ≥ 27/30. Đạt thì nộp re-skin 2K bằng cùng teacher A rồi P2b (xem #65). Gemma dùng xong thì xoá khỏi cache |
| 7385 | Synth 8K bằng Qwen3.6-35B-A3B-FP8 trên **large** | **Hold theo operator** (dung lượng); chỉ release khi operator cho phép |
| 7098, 7234 | A/B phụ (kiểm chặn token lặp, NO_RAILS) | Hold; thả khi có slot trống |

Lệnh làm bản gộp cuối:

```
ISSUE=126 PROMPT=v3 BASE=src/configs/llm-qwen35-4b.json XML=1 \
  RECIPE="--prompt-version v3 --epochs 2 --lr 2e-4 --noisy-fraction 0.7 --rename-prob 0.3 --shuffle-tools --drop-app-prob 0.3 --recovery-prob 0.15 --transcripts ../data/crossfit_transcripts.json" \
  bash src/hpc/submit_final.sh
```

(chạy từ `/datastore/hangdv/lifemate`)

## 3. Datastore: bắt buộc theo dõi

- Quota khoảng **300GB cho cả tài khoản `hangdv`**. Không có lệnh quota, phải đo bằng `du`.
- Ngày 30/10 sau khi dọn: tổng 201.6GB, trong đó lifemate khoảng 105GB. Các thư mục `envs`, `models`, `nam_sva`, `freevvt`, `vinh_floweeg` là của người khác, **không đụng vào**.
- Tràn quota đã làm chết khoảng 15 job. Dấu hiệu: `Disk quota exceeded`, file bị cắt còn 0 byte, `.pyc` hỏng (`marshal data too short`), shard safetensors 0 byte.
- Operator cho phép tự xoá thứ tạo lại được hoặc thí nghiệm đã đo xong (memory `datastore-cleanup-allowed`). **Không** xoá:
  - planner 6619, 6769, 7449 (final v1), 7274 (Qwen3.5), 7300b;
  - ASR 7244 / 6462 / 7121;
  - cache của Qwen3-4B, Qwen3.5-4B, PhoWhisper-large, Qwen3.5-35B-A3B-GPTQ.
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
- WiSE-FT (kiểm α=1 khớp PEFT 0.0).
- Sửa chuỗi `\n` thừa trong `e2e_dev.sbatch` (#95).

## 5. Việc còn lại

1. Nộp final v2 (Qwen3.5), rồi v3 nếu D4 thắng trên Qwen3.5.
2. Distillation: pilot D5 → re-skin 2K → P2b. Lô synth lớn trên large (7385) chờ operator.
3. Bản Docker #1 (hạn 11/11 theo 2910):
   - build image với Qwen3.5 + ASR large;
   - chạy offline đủ 634 mẫu;
   - `model_audit` (< 6B);
   - đo thời gian trên A30. Operator tạm hoãn phần đo A30; Docker local chưa bật.
4. Cập nhật README "Tiến độ thí nghiệm" mỗi khi có kết quả; ghi job ID và kết quả vào issue.

## 6. Prompt cho session sau

```
Đọc AGENTS.md, docs/STATE.md, docs/handoff/SESSION_HANDOFF_2026-10-30.md, rồi issue #123 (sổ quy luật).
Theo dõi các job ở mục 2. Khi final v2 (7728) xong thì tải file về cho tôi nộp. Theo dõi Datastore liên tục và dọn theo mục 3.
Tiếp tục distillation (pilot D5 → re-skin → P2b) và chọn model theo quy tắc #128.
Trả lời tiếng Việt, ngắn. Tự merge PR khi test qua. Cập nhật README "Tiến độ thí nghiệm" mỗi khi có kết quả.
```
