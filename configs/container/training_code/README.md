# LifeMate — Zalo AI Challenge 2026 (Agentic AI): ý tưởng, training, inference

Đội: DungNguyen2203 (4 thành viên). Mã nguồn: `training/` (huấn luyện, chuẩn bị dữ liệu), `hpc/` (script Slurm đã chạy trên cụm UIT), `/app/src/lifemate` (inference, đóng trong image).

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
3. **Dữ liệu tổng hợp (S7b)**: dữ liệu tổng hợp nhắm các tình huống khó (nên hỏi lại hay gọi tool) do model ngôn ngữ lớn viết và gán nhãn (`training/generate_synth.py`, `training/synth_apps.py`), train thêm 5 LoRA (5 seed) trên một phần mẫu train. Lý do mẫu cho bước nghĩ đầu do Qwen3.5-35B-A3B sinh (`training/rft_rationales.py`).
4. **Gộp**: trung bình trọng số 19 LoRA rồi merge vào bf16 (`training/wise_ft.py`, `hpc/wise_ft.sbatch`), alpha = 1. Điểm public của bản này: 67.58.
5. **Seed**: mọi lần train và suy luận set seed cố định; các seed dùng được ghi trong tên job/`runs/*/config.json`. Model phụ (thầy 27B, sinh dữ liệu 35B) chỉ dùng lúc train, không nằm trong image.

## 3. Dữ liệu và model tải về để tái lập

- Dữ liệu train/public test: gói của BTC (`train/`, `public_test/`).
- Model nền: `Qwen/Qwen3.5-4B@851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a`, `vinai/PhoWhisper-large` (HuggingFace). Không đóng trong image.
- Dữ liệu tổng hợp, model thầy, adapter (22 LoRA) và trọng số cuối: URL tải xuống (HuggingFace) — **điền sau khi upload, không đổi sau deadline nộp Docker**.
