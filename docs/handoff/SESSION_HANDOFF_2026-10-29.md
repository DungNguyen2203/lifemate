# Session handoff 29/10/2026 (chiều): Baseline v2, track A + track D + E1

> Viết cuối session của DungNguyen2203, `main` = commit merge của PR handoff này.
> Session sau đọc theo thứ tự:
> 1. `AGENTS.md`;
> 2. `docs/STATE.md`;
> 3. file này;
> 4. [`docs/architecture/v2_2910_baseline-v2.md`](../architecture/v2_2910_baseline-v2.md): kế hoạch gốc. Mục 6, 8.3, 8.4 là phần cần làm.
>
> Không cần đọc các handoff cũ.

## 1. Việc operator giao cho session sau

Quyết định của operator ngày 29/10:
- **Hủy P2:** đã hủy 7051 và 6975.
- **Dừng Q1:** đã hủy 7010 và 7011.
- **Mở decision E1 và làm luôn:** issue [#64](https://github.com/DungNguyen2203/lifemate/issues/64), đã đồng ý.
- **Làm track A và track D:** đã đồng ý. Decision [#65](https://github.com/DungNguyen2203/lifemate/issues/65) (taxonomy D1) và [#66](https://github.com/DungNguyen2203/lifemate/issues/66) (corpus ASR ngoài A1).

Thứ tự đề xuất:

| # | Việc | Track | Ghi chú |
|---|---|---|---|
| 1 | **E1**: tạo `data/app_holdout10/split.json`, cập nhật STATE §4 | E | Số đã tính local: hold-out 10 app trên **toàn bộ 1545** cho **train 801 / dev 291**; trên persona train 1254 cho 651 / 291. Đề xuất base = 1545, vì dev và train rời nhau theo cách dựng. `dev_split.py` hiện ghi cứng `app_holdout/split.json`, nên phải thêm `--name`/`--out` để không ghi đè split 5 app. Thêm test cho danh sách 10 app. |
| 2 | **P0-b**: mốc trên fold lớn (công thức 6769 + augmentation A1), rồi e2e và oracle trên fold lớn | P | **Không** chép lệnh trong 2910 §8.3 nguyên văn. Lệnh đó có `--rank 32 --ckpt-min-tokens 2048`, tức hai biến chưa thử; smoke 7052 OOM ở `--ckpt-min-tokens 6000`. Giữ rank 16, checkpoint luôn bật (mặc định). |
| 3 | **A3 entity-WER**: cờ `--entity` trong `evaluate_asr.py` | A | Cần có trước A2 để chọn ASR. |
| 4 | **A1**: `training/external_asr_data.py` + `docs/architecture/data-ledger.md` | A | Common Voice vi (CC0), FLEURS vi (CC-BY 4.0). Kiểm license, ngày phát hành (trước 26/10/2026) và số giờ khi tải. Tải về Datastore qua job Slurm hoặc theo AUTHORIZATION; **không** chạy trên login node. |
| 5 | **A2**: cờ train ASR (`--extra-pairs`, `--extra-max-share 0.4`, `--optim adamw8bit`, `--save-every-epoch`, SpecAugment/speed-perturb), rồi medium vs large × (thi / thi + ngoài) | A | Gate: entity-WER giảm ≥ 15% tương đối và WER không tăng. Stop-loss large 6/11. Kiểm `bitsandbytes` có wheel cho venv HPC. |
| 6 | **D1** taxonomy, **D4** phản ví dụ (code thuần, không cần teacher) | D | D4: `uninstall_counterfactual`, `two_candidates_counterfactual`, `empty_read_recovery` trong `training/augment.py` + cờ train. Test trước (TDD). |
| 7 | **D5** pilot teacher (200 bản ghi, đo tỉ lệ lọc qua), **D2** re-skin, **D3** verify hai teacher | D | Teacher chỉ dùng model mở; xem 2910 §6.7. Gate G0: lọc qua ≥ 60%, đọc tay ≥ 27/30 bản ghi. |

Mỗi việc phải có issue `task` riêng (hoặc gom theo cụm), branch `<loại>/<issue>-…`, viết test trước, PR, rồi **tự merge** khi toàn bộ test qua. Cập nhật README mục "Tiến độ thí nghiệm" mỗi khi có kết quả.

## 2. Trạng thái HPC lúc bàn giao (29/10 khoảng 13:00)

| Job | Việc | Trạng thái | Khi xong |
|---|---|---|---|
| 7007 | A1 train (6769 + augmentation, persona split, code cũ) | chạy, epoch 1 | e2e-a1 **7008** (dev291) và public-a1 **7039** tự chạy. File public: `runs/public_7039/submission.jsonl`, tải về `outputs/public/submission_A1.jsonl` rồi đưa operator nộp. |
| 7041 | HB: công thức B0 trên fold 5 app (#45) | chạy | e2e **7042** |
| 7043, 7045 | H2 (6769), H3 (A1) trên fold 5 app | chờ slot | e2e **7044**, **7046**. So HB/H2/H3 bằng `compare_runs.py`. |
| 7098 | Kiểm TokenRunGuard trên train_1117 (ORACLE) | chờ | #53 |
| 7101, 7102 | Kiểm tất định: dev291 hai thứ tự (6769, R1–R3 + R6) | chờ | Sắp theo ID rồi so từng byte `predictions.jsonl` (#55). 7101 cũng là mốc dev291 mới. |
| 7105 | A/B rails: dev291 `NO_RAILS=1` | chờ | So với 7101 (#56) |
| 7009 | F1 (6769 trên toàn bộ dữ liệu) | **đã hủy** (operator đồng ý 29/10) | Train cuối là P4/A4 của Baseline v2 |

Cả nhóm chỉ được chạy **3 job cùng lúc** (AssocGrpJobsLimit). Không chen job ngoài plan.

## 3. Những gì đã xong hôm nay

**Kết quả đo:**

| Kết quả | Số | Nguồn |
|---|---|---|
| Public 6769 | **48.44** (B0 49.22): dev291 không dự đoán public | #16, STATE rủi ro 7 |
| Thước đo chọn model đổi sang dev-unseen + public | — | #45, STATE §4 |
| RL GRPO | dev291 63.84 so với 63.52, Δ +0.32, CI [−0.23, 1.03] → **dừng** | #25 |
| Oracle ASR (transcript gold) | dev291 **71.56**, Δ +8.04, CI [4.83, 11.27], sửa 38 mẫu / hỏng 9 | #48 |

**Code đã merge** (toàn bộ test qua, 290 OK):

| Thay đổi | Chi tiết | Issue / PR |
|---|---|---|
| Packing khi train | Gộp các bước cùng bản ghi: 11.7 s/bước thay vì 29.4 (2.7×), token ít hơn 3.9×. `--ckpt-min-tokens` có, nhưng **OOM** nếu tắt checkpoint, nên để 0. | #45 / #47 |
| `ORACLE=1` trong `e2e_dev.sbatch` | Dùng `training/oracle_e2e.py`: transcript gold, chỉ để chẩn đoán | #48 / #49 |
| `TokenRunGuard` | Cấm token lặp 32 lần liên tiếp khi decode | #53 / #54 |
| E2 `training/compare_runs.py` | Bootstrap ghép cặp | #57 / #59 |
| R1 | `LocalLLM.reset_cache()`; planner reset khi đổi sample | #55 / #60 |
| R2 | `worker.deterministic_runtime()`: CUBLAS, tắt TF32, deterministic algorithms | #55 / #60 |
| R3 | Soft reserve 3s; report có `soft_stops` | #55 / #60 |
| R6 | Rails: nguồn x-ref + chặn lặp write `done:false`, veto trước SDK. `lifemate infer` bật mặc định, tắt bằng `--no-rails` / `NO_RAILS=1`. Đã kiểm runtime: SDK train `validate()` không vào `get_tool_calls()`. | #56 / #61 |
| R4 | `split_frames`: clip > 30s cắt ở chỗ lặng ±2s quanh mỗi 28s. Clip cuối bị chia thì không dùng N-best. | #58 / #62 |
| Sửa provenance | `configs/llm-qwen35-4b.json` `revision_committed` = 2026-03-02 | #62 |

**Chưa làm trong Baseline v2:**
- R5 (parser số/giờ tiếng Việt, L1 bước 1).
- R7 (Docker).
- Prompt v3 với khối gợi ý: cần decision.
- P1–P4, WiSE-FT.

## 4. Cách làm việc với HPC (đã kiểm, dùng lại)

- **SSH:** `/c/Windows/System32/OpenSSH/ssh.exe -o BatchMode=yes hangdv@hpc.uit.edu.vn`. Lệnh chạy qua `bash -lc "…"`, gói trong `timeout 60–120`. GitHub và mạng đôi khi treo nên luôn bọc `timeout`.
- **Datastore:** `/datastore/hangdv/lifemate/`, gồm `data/` (split.json, app_holdout/, crossfit_transcripts.json, train/, public_test/ quyền 700), `src/`, `runs/`, `logs/`, `wheels/`, `venv/lm`.
- **Upload code:** sau mỗi lần merge chạy `git archive main | ssh … 'cd /datastore/$USER/lifemate/src && tar -x'`.
- **Kiểm plan trước mỗi lần submit:** `python .agents/skills/run-uit-hpc/scripts/check_plan.py outputs/hpc/<plan>.json`. Plan có sẵn: `planner-normal-plan.json` (train), `e2e-small-plan.json` (e2e/public).
- **Partition:**
  - Train: normal `-p normal --qos=mig2-35 --gres=gpu:2g.35gb:1 --cpus-per-task=8 --mem=64G`.
  - Eval: small (mặc định trong sbatch).
  - Không dùng large (3g.71gb).
- **Tên job:** `DungNguyen2203_<issue>_<việc>`. Ghi job ID vào issue.
- **Lệnh mẫu:**
  - Train: `SPLIT=../data/<split>.json sbatch --parsable --chdir=$PWD --export=ALL -J … <normal> src/hpc/planner_train.sbatch --epochs 2 --lr 2e-4 --transcripts ../data/crossfit_transcripts.json --noisy-fraction 0.7 [--rename-prob 0.3 --shuffle-tools --drop-app-prob 0.3 --recovery-prob 0.15]`
  - e2e: `ASR_RUN=runs/asr_ft_6462 LLM_RUN=runs/planner_<id> IDS=data/<split>.json sbatch … --dependency=afterok:<train> src/hpc/e2e_dev.sbatch`
  - public: `ASR_RUN=… LLM_RUN=… sbatch … src/hpc/public_run.sbatch`
- **Bài học về job:**
  - Không `requeue` job train: thư mục out đã tồn tại thì job lỗi. Muốn chạy lại: `scancel`, `rm -rf runs/planner_<id>`, rồi nộp lại.
  - Muốn chen job lên trước: `scontrol hold` các job khác rồi `release` sau. `scontrol top` không có quyền.
- **Theo dõi job:** script watcher tạo trong thư mục scratchpad của session. Mẫu: lặp `squeue -h -u $USER -o %i` mỗi 180 giây; khi một ID biến mất thì in `sacct`. Chạy với `run_in_background`.

## 5. Ràng buộc không được vi phạm

- Không đọc, copy hay parse `*_environment/`. Mỗi mẫu một ToolEnv; RL đã dừng.
- Không dùng public hoặc private test để train, tune hay gán nhãn. Không mở catalog public khi làm taxonomy (D1).
- Không dùng `runs/synth_6845` để train (#65).
- Không đưa gold hay transcript train vào inference. `ORACLE=1` chỉ để chẩn đoán.
- Không commit dataset, audio, weights hay outputs. Không `git add .`. Giữ nguyên file chưa track `docs/LifeMate_Zalo_AI_Challenge_2026_Phan_tich_de_bai_va_hang_muc_code.md`.
- **Không push** branch local `backup/full-history-20261028`.
- Inference: tổng < 6B, LLM < 5B, ≤ 16,384 token, ≤ 30 giây/mẫu, offline. Teacher chỉ dùng model mở, không API trả phí, không TTS.
- Đổi thứ đã chốt (STATE §4) phải có decision issue và operator đồng ý.

## 6. Prompt cho session sau

```
Đọc AGENTS.md, docs/STATE.md, docs/handoff/SESSION_HANDOFF_2026-10-29.md, rồi docs/architecture/v2_2910_baseline-v2.md (mục 6, 8.3, 8.4).
Tiếp tục theo mục 1 của handoff: E1 (#64) → P0-b → track A (#66: A3, A1, A2) và track D (#65: D1, D4, D5, D2, D3).
Theo dõi các job HPC ở mục 2. Khi A1 public (7039) xong thì tải file về cho tôi nộp.
Trả lời tiếng Việt, ngắn. Tự merge PR khi test qua. Cập nhật README "Tiến độ thí nghiệm" mỗi khi có kết quả.
```
