# Handoff session 27–28/10/2026

> **Lịch sử.** Trạng thái hiện hành: [docs/STATE.md](../STATE.md); việc đang làm: GitHub Issues.

Tài liệu này thay `PROMPT_NEXT_SESSION.md` (đã lỗi thời) để làm điểm bắt đầu cho session sau. Nguồn trạng thái hiện hành vẫn là `PHASE_STATUS.md` và các report. Tài liệu chỉ ghi số đếm, không có văn bản dataset.

## 1. Bối cảnh

- Repo `E:\LifeMate`, branch `feat/p00-p05-preflight`. Commit chỉ ở local, **chưa push**. Lịch sử branch có trích dẫn dataset cũ, nên phải đề nghị operator squash trước khi push.
- Quyền đang có: AUTHORIZATION §10–13.
  - §10: upload `train/audio`, `train.jsonl` và weights public lên Datastore; chạy Slurm.
  - §11: upload catalog; P23 làm "freestyle" theo hợp đồng giả định.
  - §12: được dùng partition large/normal, săn slot.
  - §13: operator giao toàn quyền kỹ thuật, các hàng rào giữ nguyên.
- Mục tiêu operator: vượt hạng 1 leaderboard (97.1). Điểm proxy cục bộ hiện tại là 64.44 trên dev30, nên **không thể so trực tiếp** với điểm leaderboard.

## 2. Pipeline hiện tại và các model

| Thành phần | Model | Số liệu | Vị trí |
|---|---|---|---|
| ASR | PhoWhisper-medium, fine-tune cả encoder (P21 v2, job 6462) | WER dev 10.66% (base 27.84%) | Datastore `runs/asr_ft_6462/checkpoint`; local `E:\AI-Cache\lifemate\asr_ft_6462\checkpoint` (sha256 `c130aca3…9299`) |
| LLM v1 | Qwen3-4B-Instruct-2507@cdbee75 + LoRA r16, 1 epoch (job 6430) | dev sạch/nhiễu 76.25 / 72.50% | Datastore `runs/planner_6430/{adapter,merged}`; local `E:\AI-Cache\lifemate\planner_6430\merged` |
| LLM v2 | như v1, 2 epoch (job 6522) | 79.25 / 75.50% | Datastore `runs/planner_6522/{adapter,merged}`, chưa tải về |
| LLM v3 | như v2, cộng 70% input là transcript ASR cross-fit (job 6619) | 79.75 / 75.50% | Datastore `runs/planner_6619/{adapter,merged}`, chưa tải về |

- Merged model có 4,022,468,096 tham số; tổng ASR + LLM khoảng 4.79B (giới hạn 6B, LLM < 5B).
- P20.a: tắt cuDNN SDPA và bật prefix KV cache. LLM/mẫu trên MIG 1g.18gb đạt p95 11.4s; chưa đo trên A30 và chưa đo end-to-end ở 30s.
- Image `lifemate:p24-asr2` vẫn chứa **LLM gốc**, cần build lại sau khi chọn LLM.

## 3. Kết quả trong session

- **dev30 end-to-end** (30 ID dev cố định, chạy CPU fp32 local, SDK thật, proxy theo luật công bố):
  - LLM gốc: 17.11, 3/30 khớp.
  - **LoRA v1: 64.44, 13/30 khớp.**
  - Lỗi còn lại: value 13, tool_set_differs 9, ask_missing 2, time 1, no_call 1, missing_args 1.
  - Đọc tay 17 mẫu sai: khoảng 10 mẫu do ASR nghe nhầm (tên riêng, động từ), phần còn lại gồm đổi giờ "kém 15", đọc số điện thoại bằng chữ, phút tính từ giờ hiện tại, gọi thừa tool, văn phong nội dung tự do.
- **ASR cross-fit** (jobs 6555/6556): mỗi nửa train P02 được chép lời bởi ASR train trên nửa kia.
  - Phủ 1254/1254 bản ghi, 4158 clip, 0 clip dev.
  - WER 13.08%.
  - File gộp `data/crossfit_transcripts.json` (sha256 `23a7cd0e…e600`); bản local ở `outputs/hpc/crossfit/merged.json`.
- **Eval nhiễu mới** (`hpc/planner_eval.sbatch`): cùng 400 ví dụ dev, câu người dùng là transcript ASR v2 của clip dev, lưu ở `runs/asr_dev_v2/transcripts.json`. Bảng đầy đủ ở [P22c](reports/P22c.md).
- **Kết luận:** noisy SFT (v3) **không** cải thiện eval nhiễu so với v2. Giả thuyết là lỗi ASR làm mất hẳn thông tin, nên LLM không khôi phục được.
- **Code:**
  - `training/transcribe_clips.py`, `training/analyze_errors.py`.
  - `train_planner.py`: `--transcripts`/`--noisy-fraction`, eval nhiễu, kiểm tra khóa transcript.
  - `hpc/asr_crossfit.sbatch`, `hpc/planner_eval.sbatch`.
  - Full suite **178 OK (4 skipped)**.

## 3b. Cập nhật chiều 28/10 (P22.d, xem [report](reports/P22d.md))

- Metric eval mới `match` (khớp call theo luật proxy, fuzzy cho free-text). Lỗi văn phong không làm mất điểm proxy.
- ASR beam 5: WER 10.66% → **10.34%** (job 6767). Đã áp dụng vào `configs/container/asr.json`.
- Đang chạy:
  - 6768: LoRA 3 epoch;
  - 6769: LoRA lr 2e-4;
  - 6771: ASR cuối trên toàn bộ train (`SPLIT=../data/split_all.json`).
- Chuẩn bị cho planner cuối: `data/all_transcripts.json` phủ 5036/5036 clip.
- Đang tải v3 merged về `E:\AI-Cache\lifemate\planner_6619\merged` để chạy dev30 với ASR beam 5.
- Repo đổi tên `lifemate-starter` → `lifemate` (README, pyproject, CONTRIBUTING).

## 4. Việc tiếp theo (theo thứ tự)

1. **Chọn LLM bằng dev30 end-to-end.**
   - Tải `runs/planner_6522/merged` hoặc `runs/planner_6619/merged` (~8GB mỗi bản) về `E:\AI-Cache\lifemate\`.
   - Tạo LLM config local theo mẫu `outputs/hpc/llm-lora1-local.json`.
   - Chạy `python -m lifemate infer` với cùng lệnh dev30 (mục 6), khoảng 1.8 giờ trên CPU.
   - Tắt Docker Desktop trước để tránh OOM.
   - Nhanh hơn: viết job Slurm chạy dev30 bf16 trên GPU. Cách này cần SDK/environment trên HPC, **nằm ngoài §10, phải hỏi operator**.
2. **Sửa các lỗi không do SFT** (chỉ khi được operator đồng ý hoặc thuộc §13; phải có TDD):
   - Chuẩn hóa xác định ở inference: giờ nói ("kém 15", "rưỡi", buổi tối) → ISO, chuỗi chữ số đọc bằng lời → số.
   - Hạn chế gọi thừa tool.
   - Kiểm tra lại trên dev30. Tuyệt đối không dùng gold.
3. **Cải thiện ASR cho tên riêng:** thử biasing/prompt bằng tên trong context hồ sơ người dùng (được phép vì context là input inference), hoặc thêm dữ liệu.
4. **Train bản cuối trên train + dev P02,** cùng công thức với bản thắng.
5. Build lại image (staging `asr/` = asr_ft_6462, `llm/` = merged đã chọn), rồi chạy P19/P25 → P26 public run. **Upload portal cần operator.**

## 5. HPC

- Account `uit`.
  - small: `--qos=mig1-18 --gres=gpu:1g.18gb:1`, ≤4 CPU/40G.
  - normal: `mig2-35`, `2g.35gb`, ≤8/64G.
  - large: `mig3-71`, `3g.71gb`, ≤16/≤112G.
  - Mỗi job ≤72h; tối đa 3 job chạy (GrpJobs).
  - Node small hay DOWN/DRAINED; normal trên `h200node02` thường còn slot.
- SSH: `/c/Windows/System32/OpenSSH/ssh.exe -o BatchMode=yes hangdv@hpc.uit.edu.vn`.
  - Key nằm trong Windows agent; Git-Bash ssh không thấy agent.
  - Cần VPN UIT; nếu bị timeout, nhờ operator nối lại VPN.
  - Lệnh Slurm chạy qua `bash -lc`.
- **Trước mỗi lần submit:** `python .agents/skills/run-uit-hpc/scripts/check_plan.py outputs/hpc/<plan>.json`. Plan có sẵn: `planner3-normal`, `planner3-large`, `planner-eval`, `planner-eval-normal`.
- Upload code: `git archive HEAD | ssh … 'cd /datastore/$USER/lifemate/src && tar -x'`.
- Ví dụ submit:
  - Train: `sbatch --chdir=/datastore/hangdv/lifemate -J <name> -p normal --qos=mig2-35 --gres=gpu:2g.35gb:1 --cpus-per-task=8 --mem=64G --time=24:00:00 src/hpc/planner_train.sbatch --epochs 2 [--transcripts ../data/crossfit_transcripts.json --noisy-fraction 0.7]`
  - Eval: `ADAPTER=runs/<run>/adapter sbatch --export=ALL … src/hpc/planner_eval.sbatch`
- Săn slot: nộp cùng job lên hai partition, job nào chạy trước thì `scancel` bản còn lại. Chỉ hủy job của mình.
- Script chờ `waitjob.sh`/`hunt.sh` nằm trong scratchpad, **có thể đã mất**; viết lại bằng vòng lặp `squeue`/`sacct`.
- Không còn job nào đang chạy (28/10 12:20).

## 6. Lệnh local

```bash
# dev30 end-to-end (Git Bash, E:\LifeMate)
IDS=$(.venv/Scripts/python -c "import json;print(','.join(json.load(open('outputs/dev_split/20261027/dev30.json'))))")
HF_HUB_OFFLINE=1 HF_HOME=E:/AI-Cache/huggingface PYTHONPATH=src .venv/Scripts/python -m lifemate infer \
  --data-root dataset/train+public_test --split train --ids "$IDS" \
  --asr-config outputs/hpc/asr-p21v2-local.json --llm-config <llm-config.json> \
  --out outputs/runs/<run> --llm-dtype float32 --llm-max-memory '{"cpu": "24GiB"}' --budget-seconds 3600
PYTHONPATH=src .venv/Scripts/python -m lifemate.evaluation --data-root dataset/train+public_test \
  --predictions outputs/runs/<run>/predictions.jsonl --out outputs/phase_reports/dev30/<run>_eval.json
.venv/Scripts/python training/analyze_errors.py --data-root dataset/train+public_test \
  --predictions outputs/runs/<run>/predictions.jsonl --out outputs/phase_reports/dev30/<run>_errors.json
```

- Đường dẫn Docker trong Git Bash cần `MSYS_NO_PATHCONV=1`.
- Script in tiếng Việt cần `PYTHONIOENCODING=utf-8`.

## 7. Hàng rào (không đổi)

- Không đọc/copy/parse/upload `*_environment/`. SDK/environment chưa được phép lên HPC.
- Mỗi mẫu/run dùng một ToolEnv; không reset, không replay. Gold train không vào inference. Không gán nhãn public/private test.
- Inference offline; tổng < 6B tham số, LLM < 5B; ≤16,384 token; ≤30s/mẫu.
- Không đưa dataset, audio, label, weights, outputs hay secret vào Git. Không `git add .`, clean, reset hay force-push.
- Giữ nguyên file untracked `docs/LifeMate_Zalo_AI_Challenge_2026_Phan_tich_de_bai_va_hang_muc_code.md`.
- Mọi việc tính toán HPC đi qua Slurm; login node chỉ dùng chuẩn bị nhẹ. Không sudo, không đổi MIG.
- **Nhắc operator đổi mật khẩu HPC**: mật khẩu từng xuất hiện trong chat; không được ghi lại ở đâu.
