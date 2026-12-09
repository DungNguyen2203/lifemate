# LifeMate — Zalo AI Challenge 2026 (Agentic AI): ý tưởng, training, inference

Đội: UIT_4M1Z (4 thành viên). Toàn bộ mã nằm trong image này: `/code/training_code/` (huấn luyện, chuẩn bị dữ liệu, script Slurm đã chạy trên cụm UIT) và `/app/src/lifemate` (inference).

## 1. Inference (offline, trong image)

Hai bước, một GPU, không mạng, ≤ 30 s/mẫu.

| Thành phần | Model | Tham số | Ghi chú |
|---|---|---|---|
| ASR | PhoWhisper-large (`vinai/PhoWhisper-large`, BSD-3), fine-tune trên audio train của BTC | 1,609,692,160 | `/models/asr` |
| LLM planner | Qwen3.5-4B (`Qwen/Qwen3.5-4B`, Apache-2.0, revision `851bf6e8…`) + weight soup của 19 LoRA, đã gộp vào bf16 | 4,205,751,296 | `/models/llm`, context ≤ 16,384 token |
| Tổng | | 5,815,443,456 (< 6B; LLM < 5B) | `python -m lifemate.model_audit`, kết quả ở `/app/model_audit.json` |

Vòng lặp agent (`src/lifemate/inference.py`): ASR đọc audio của yêu cầu cuối và các lượt user trong history, planner nhận transcript, history, ngữ cảnh và danh sách tool đã cài qua chat template (prompt `v3`), sinh từng tool call (định dạng XML) tới khi xong hoặc hết 8 bước. Mỗi mẫu đúng một `ToolEnv` của SDK split, mọi call (kể cả bị từ chối) do SDK ghi. Chỉ nghĩ ngắn ở bước đầu (≤ 64 token). Giải mã greedy, seed cố định, cuBLAS xác định. Hậu xử lý tất định: chuẩn hoá ngày, phút, văn bản tự do, email; tool không có sẵn thì thử lại 1 lần kèm danh sách tool hợp lệ. Hạn 30 s/mẫu do tiến trình model riêng, bị kill khi quá hạn (mẫu đó vẫn ghi calls và hash thật).

Chạy: `bash /code/predict.sh` (đọc `/data/<split>/`, ghi `/result/submission.jsonl` kèm `time` ms, in `model_load_seconds` và `predict_seconds`) hoặc `/code/predict_notebook.ipynb` (ghi `/result/jupyter_submission.jsonl`).

## 2. Training

1. **ASR**: fine-tune PhoWhisper-large trên audio train (`hpc/asr_train.sbatch`, `training/` ), model cuối là trung bình trọng số nhiều lần chạy (`training/average_asr.py`).
2. **Planner, chưng cất on-policy (OPD)**: model 4B tự giải các mẫu train, một model thầy lớn hơn (Qwen3.8-27B open-weights, fine-tune, 4-bit) chấm phân bố token trên chính các lần giải đó, 4B học theo (`training/opd_records.py`, `hpc/opd_dump.sbatch`, `hpc/planner_train.sbatch`). 7 seed × 2 vòng = 14 LoRA, train trên toàn bộ 1,545 mẫu train với tăng cường: đổi tên app/liên hệ, bỏ bớt app, thêm bước phục hồi lỗi.
3. **Dữ liệu tổng hợp (S7b)**: dữ liệu tổng hợp nhắm các tình huống khó (nên hỏi lại hay gọi tool) do GPT 6.1 Sol viết và gán nhãn, kiểm bằng SDK (`training/generate_synth.py`, `training/synth_apps.py`), train thêm 5 LoRA (5 seed) trên một phần mẫu train. Lý do mẫu cho bước nghĩ đầu do Qwen3.5-35B-A3B sinh (`training/rft_rationales.py`).
4. **Gộp**: trung bình trọng số 19 LoRA rồi merge vào bf16 (`training/wise_ft.py`, `hpc/wise_ft.sbatch`), alpha = 1. Điểm public của bản này: 67.58.
5. **Seed**: mọi lần train và suy luận set seed cố định; các seed dùng được ghi trong tên job/`runs/*/config.json`. Model phụ (thầy Qwen3.8-27B, GPT 6.1 Sol sinh dữ liệu tổng hợp, Qwen3.5-35B-A3B sinh lý do mẫu) chỉ dùng lúc train, không nằm trong image.

## 3. Dữ liệu và model tải về để tái lập

- Dữ liệu train/public test: gói của BTC (`train/`, `public_test/`).
- Model nền: `Qwen/Qwen3.5-4B@851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a`, `vinai/PhoWhisper-large` (HuggingFace). Không đóng trong image.
- **Dữ liệu tổng hợp, adapter và lý do mẫu** (Google Drive, file zip 2.3 GB, không thay đổi sau deadline nộp Docker): https://drive.google.com/file/d/1ncB0YX_vFy1dKW1dsfLv6lAeiLZz1Mpd/view?usp=sharing
  - `synthetic_data/` (`records_s7.jsonl` 2,862 mẫu, `syn_s7_transcripts.json`, `empty_catalog.json`), `rationales/rationales.json`, `adapters/planner_<job>/` (19 LoRA tạo nên model trong image), `README.md` mô tả từng phần.
  - Dữ liệu tổng hợp sinh từ các mẫu train của BTC nên dùng lại ngữ cảnh người dùng của BTC; không đăng công khai.
- Model thầy (Qwen3.8-27B), model sinh dữ liệu tổng hợp (GPT 6.1 Sol) và model sinh lý do mẫu (Qwen3.5-35B-A3B) chỉ dùng lúc train; chỉ ghi nhận tên, không đóng vào image.

## 4. Bố cục thư mục

`training_code/` có `training/` (script train và chuẩn bị dữ liệu), `hpc/` (script Slurm; trên cụm UIT nằm ở `src/hpc/`), `configs/` (cấu hình model dùng khi train, các script gọi `configs/*.json`), `src/lifemate/` (thư viện dùng chung, cần `PYTHONPATH=src`) và `pyproject.toml`. Lệnh train mẫu là `hpc/planner_train.sbatch` (planner), `hpc/asr_train.sbatch` (ASR), `hpc/wise_ft.sbatch` (gộp LoRA).
