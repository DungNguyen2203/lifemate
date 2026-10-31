# Kiến trúc huấn luyện hiện tại

> Cập nhật 28/10/2026, theo `main` `7bcce9e`. Cấu hình đang chọn và số đo mới nhất: [STATE.md](../STATE.md). Kế hoạch các thí nghiệm tiếp theo: [training-plan.md](../training-plan.md). File này mô tả **cách train đang chạy**, không ghi trạng thái job.

## 1. Tổng quan

Bài nộp có hai model, và cả hai được fine-tune riêng:

```text
audio (yêu cầu + lịch sử) ──► ASR: PhoWhisper-medium (fine-tune toàn bộ)
                                   │ văn bản
                                   ▼
            context + tools ──► Planner: Qwen3-4B-Instruct-2507 + LoRA (đã merge)
                                   │ <tool_call> từng bước
                                   ▼
                              SDK chính thức (một ToolEnv mỗi mẫu) ──► log + state hash
```

| Thành phần | Model gốc (license) | Cách train | Tham số |
|---|---|---|---|
| ASR | `vinai/PhoWhisper-medium@55a7e3e` (BSD-3) | Full fine-tune cả encoder và decoder | 763,857,920 |
| Planner | `Qwen/Qwen3-4B-Instruct-2507@cdbee75` (Apache-2.0) | LoRA SFT, merge vào base | 4,022,468,096 |
| **Tổng** | | | **≈ 4.79B**, dưới giới hạn 6B (LLM dưới 5B) |

Mọi bước train chạy trên **UIT HPC qua Slurm**. Data, code, venv và cache nằm trên Datastore `/datastore/<user>/lifemate/`. Không có bước train nào nằm trong inference: bài nộp chỉ chứa weights đã train, chạy offline, greedy.

## 2. Dữ liệu và split

| Split | File | Train / dev | Dùng để |
|---|---|---|---|
| Persona (P02, đã chốt) | `outputs/dev_split/20261027/split.json` | 1254 / **291** ID | Chọn model; dev291 là thước đo chính |
| App-holdout (P30) | `outputs/dev_split/app_holdout/split.json` | 896 / **154** ID | Đo khả năng xử lý **tool lạ**: train không cài 5 app hold-out (learning, video_meeting, bike_rental, loyalty, library) |
| Toàn bộ (bản cuối) | `data/split_all.json` | 1545 / 0 | Train model nộp; không còn dev để đo |

Luật dữ liệu:
- Dev không bao giờ vào train. ASR loại mọi clip của bản ghi dev, kể cả clip lịch sử.
- **Không dùng public/private test để train hay tune.**
- Không đọc `*_environment/`; chỉ SDK được nạp file này.
- Gold và transcript của train chỉ dùng lúc train và lúc chấm dev; không bao giờ đưa vào inference.

## 3. ASR

Script `training/train_asr.py`, job `hpc/asr_train.sbatch`.

- **Dữ liệu:** cặp (audio, text gold) từ clip yêu cầu cuối và các clip người dùng trong lịch sử của bản ghi train. Loại trùng theo đường dẫn audio.
- **Cấu hình (v2, job 6462):**

| Tham số | Giá trị |
|---|---|
| Phần được train | encoder + decoder (`--train-encoder`) |
| Optimizer | AdamW, lr 1e-5, weight decay 0, warmup 50 bước, lịch tuyến tính |
| Batch | 8 × grad-accum 2 = 16 clip/bước |
| Epoch | 3 |
| Lưu | checkpoint fp16 |
| Tùy chọn (mặc định tắt) | `--spec-augment`, `--speed-perturb 0.9,1.1` |

- **Decode khi inference:** beam 5 cho clip cuối, greedy cho clip lịch sử; tiếng Việt, `max_new_tokens` 225. `context_prompt` (gợi ý tên) và `normalize_digits` có code nhưng đang **tắt**.
- **Đo:** `python -m lifemate.evaluate_asr` cho WER trên 291 clip dev (NFC, chữ thường, bỏ dấu câu). Job `hpc/asr_eval.sbatch` thử các cách decode.
- **Kết quả:** WER 27.84% (gốc) → 15.49% (đóng băng encoder) → 10.66% (v2) → **10.34%** (v2 + beam 5).

### Transcript cross-fit (cho planner học trên input ASR thật)

Script `training/transcribe_clips.py`, job `hpc/asr_crossfit.sbatch`:
1. Chia train P02 thành hai nửa theo nhóm persona.
2. Mỗi nửa được chép lời bởi một ASR train trên nửa còn lại, nên transcript mang lỗi giống lúc inference (WER 13.1%).
3. File gộp ở `data/crossfit_transcripts.json`; bản có thêm phần dev (do ASR v2 chép) ở `data/all_transcripts.json`.

Kết quả: cho planner học trên transcript nhiễu (v3) **không** giúp hơn so với học trên văn bản gold (v2).

## 4. Planner (LLM)

Script `training/train_planner.py` (mode `train` / `eval`), job `hpc/planner_train.sbatch`.

### 4.1. Ví dụ SFT

`training/prepare_planner_data.py` biến mỗi bản ghi có N gold call thành **N + 1 ví dụ next-call**:

- Ví dụ thứ *k*:
  - input = system prompt + schema của các tool được cài + lịch sử hội thoại + yêu cầu + kết quả của *k* call gold trước đó;
  - target = call thứ *k* dưới dạng `<tool_call>{json}</tool_call>`.
- Ví dụ cuối có target là câu dừng `Đã xong.`
- **Prompt render y hệt lúc inference** (`context_builder.render_prompt` qua chat template của Qwen), ≤ 16,384 token. Loss chỉ tính trên lượt target (cộng `<|im_end|>`).
- `label.final_state` không bao giờ vào prompt.
- **Prompt version:**
  - `v1`: prompt P12/P13, dùng cho LoRA v1–v3.
  - `v2` (P30): thêm thứ trong tuần, ngày tương đối, nhãn `[đọc]/[ghi]`, quy tắc nhiều call và quy tắc khoảng thời gian.
  - Adapter phải chạy với đúng prompt mà nó được train.

### 4.2. Huấn luyện LoRA

| Tham số | Giá trị |
|---|---|
| Base | Qwen3-4B-Instruct-2507, bf16, gradient checkpointing |
| LoRA | r 16, α 32, dropout 0.05, trên `q,k,v,o,gate,up,down` (33.0M tham số train) |
| Optimizer | AdamW, lr 1e-4 (thử 2e-4), weight decay 0, warmup 20, lịch tuyến tính, clip grad 1.0 |
| Batch | 1 ví dụ × grad-accum 8 |
| Epoch | 2 (v1 dùng 1) |
| Đầu ra | `adapter/` và `merged/` (LoRA gộp vào base, số tham số không đổi) |
| Thời gian | khoảng 8h cho 2 epoch × 4153 ví dụ trên MIG 2g.35gb |

### 4.3. Biến thể dữ liệu (cờ của `train_planner.py`)

| Cờ | Tác dụng | Trạng thái |
|---|---|---|
| `--transcripts`, `--noisy-fraction` | Thay text gold bằng transcript cross-fit cho một phần bản ghi | v3 dùng 0.7; không giúp |
| `--prompt-version v2` | Prompt mới | dùng cho H0/H1/P1/P2 |
| `--normalize-digits` | Chuẩn hóa chuỗi số đọc bằng lời trong input (đi cùng `normalize_digits` của ASR) | P1/P2 |
| `--rename-prob`, `--shuffle-tools`, `--drop-app-prob`, `--recovery-prob` | Augmentation cho tool lạ (`training/augment.py`): đổi tên app/tool/tham số nhất quán, xáo thứ tự tool, bỏ app không dùng, thêm bước "call bị từ chối rồi sửa" | H1/P1/P2 |
| `--extra-records`, `--extra-catalog` | Trộn dữ liệu tổng hợp | P2 |

### 4.4. Dữ liệu tổng hợp (E3)

Script `training/generate_synth.py` + `training/synth_data.py`, job `hpc/synth.sbatch`:
- **Teacher:** `Qwen/Qwen3-8B@b968826` (Apache-2.0), sinh theo batch, tắt thinking. Teacher chỉ dùng lúc phát triển (AUTHORIZATION §15b), không nằm trong bài nộp.
- **Bước `apps`:** sinh app/tool mới theo domain. Lần chạy đầu: 56 app, 295 tool.
- **Bước `records`:** sinh bản ghi đúng format train. Bộ lọc loại bản ghi sai schema, ID bịa (ID phải lấy từ kết quả trước đó), giờ viết tắt, `ask_missing` sai hoặc không nằm cuối.

### 4.5. GRPO (E4, có code, chưa chạy)

`training/train_grpo.py`, `training/rewards.py`: TRL `GRPOTrainer` + LoRA trên model SFT tốt nhất. Reward bám luật chấm: đúng tên tool, đúng tập tham số, đúng giá trị (fuzzy cho văn bản tự do), phạt call thừa. Mặc định 8 generation/prompt, lr 5e-6, β 0.04.

## 5. Đánh giá

| Thước đo | Cách đo | Job | Dùng để |
|---|---|---|---|
| Next-call teacher-forced | 400 bước dev, lịch sử gold; `exact` và `match` (khớp theo luật proxy, fuzzy cho free-text); bản `sạch` (text gold) và `nhiễu` (ASR v2 chép clip dev) | trong `planner_train.sbatch`, `planner_eval.sbatch` | Lọc nhanh (20 phút) |
| **End-to-end dev** | ASR → planner → SDK thật, GPU bf16, budget 30s/mẫu, cấu hình container; chấm proxy (`lifemate.evaluation`) + phân loại lỗi (`training/analyze_errors.py`) | `hpc/e2e_dev.sbatch` (`IDS=data/split.json` cho dev291, `app_holdout/split.json` cho dev-unseen) | **Chọn model** |
| Public | 634 mẫu, không gold; điểm chỉ đến từ portal | `hpc/public_run.sbatch` | Điểm thật |

Proxy (`src/lifemate/evaluation.py`) là bản cài theo luật công bố, **không phải scorer của BTC**:
- Mẫu được 0 nếu state hash lệch hoặc không call nào khớp.
- Còn lại tính F1 trên call, với so khớp cặp tối đa và token-F1 > 0.6 cho các tham số `x-match: fuzzy`.

## 6. Quy trình train một bản mới

1. Mở issue (template `task`). Chạy checker HPC trên plan: `python .agents/skills/run-uit-hpc/scripts/check_plan.py outputs/hpc/<plan>.json`.
2. Đưa code lên Datastore: `git archive main | ssh … 'cd /datastore/$USER/lifemate/src && tar -x'`.
3. Nộp job train trên **normal** (hoặc large), đặt tên `<github-user>_<issue>_<việc>`:
   ```bash
   SPLIT=../data/split.json sbatch --chdir=/datastore/$USER/lifemate --export=ALL -J <user>_<issue>_<việc> \
     -p normal --qos=mig2-35 --gres=gpu:2g.35gb:1 --cpus-per-task=8 --mem=64G --time=24:00:00 \
     src/hpc/planner_train.sbatch --epochs 2 --prompt-version v2 [cờ ở mục 4.3]
   ```
   Khi có `SPLIT=`, job train xong là thoát, không chạy eval. Lý do: eval trong job chưa truyền `--prompt-version`.
4. Đo end-to-end; có thể xếp sẵn bằng `--dependency=afterok:<job train>`:
   ```bash
   ASR_RUN=runs/asr_ft_6462 LLM_RUN=runs/planner_<job> IDS=data/split.json PROMPT=v2 [DIGITS=1] \
     sbatch --chdir=/datastore/$USER/lifemate --export=ALL -J <user>_<issue>_e2e src/hpc/e2e_dev.sbatch
   ```
5. So với baseline dev291 trong STATE.md. Mỗi thí nghiệm chỉ đổi một biến. Bản thắng thì cập nhật STATE.md qua PR.
6. **Bản cuối:** train lại công thức thắng với `SPLIT=../data/split_all.json`, cho cả ASR (job 6771 đã xong) và planner. Sau đó build image bằng `docker build --build-context models=<dir có asr/ và llm/>`.

## 7. Giới hạn đã biết

- Train trên MIG H200 (1g/2g/3g), không phải A30. Thời gian inference đo trên MIG.
- Mỗi lần chỉ chạy được 3 job cho cả nhóm, nên một vòng train + đo mất khoảng nửa ngày.
- Dev-unseen hơi lạc quan với ASR 6462, vì ASR này đã nghe phần lớn clip của các mẫu đó.
- Noisy SFT và gợi ý tên cho ASR đều đã thử, không giúp. Đòn bẩy còn lại nằm ở dữ liệu (hỏi lại khi thiếu thông tin, tra `contacts.search`, tool lạ) và ở ASR tốt hơn.
