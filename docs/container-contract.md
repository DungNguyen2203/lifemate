# Container contract (P23) — theo hướng dẫn Docker của BTC (15/11/2026)

Nguồn: `Docker_Guide_ZAC2026_LifeMate.md` do BTC phát (bản đầu 27/10 là giả định, đã thay). Portal "Test Solution" kiểm image trước khi nộp (mỗi đội 1 lượt/ngày, hạn 23:59 15/11); lần thử đầu báo `/code/predict.sh not found in the image (current CMD: None)`.

## Quy định của BTC

| Mục | Giá trị |
|---|---|
| Máy chấm | 1 × RTX 5090 32 GB (Blackwell, sm_120), 16 CPU Xeon Gold 6459C, RAM 64 GB, driver 595.58.03, CUDA 13.2; image dùng CUDA 12.x hoặc 13.x ≤ 13.2; khi chấm không có mạng |
| Input | `/data/<split>/` (mount read-only): `<split>.jsonl`, `<split>_tools_catalog.json`, `audio/`, `zaic_tools/` (dùng bản trong `/data`, không dùng bản trong image), `<split>_environment/` (chỉ qua SDK) |
| Output | `/result/submission.jsonl`, mỗi dòng `{id, tool_calls, state_hash, time}`; `time` = mili giây cả mẫu (bắt đầu trước khi đọc audio) |
| Lệnh chạy | `bash /code/predict.sh`; script ghi thời gian nạp model và dự đoán ra stdout |
| Notebook | `/code/predict_notebook.ipynb` (≥ 3 ô: seed, nạp model, đọc test case, dự đoán) ghi `/result/jupyter_submission.jsonl`; điểm phải bằng `submission.jsonl`, BTC dùng `time` của file này; image phải có jupyterlab; `/code/start_jupyter.sh` (port 9777, token `zac2026`) |
| Training | `/code/training_code/` có README ý tưởng + code + URL tải data/model (HuggingFace), seed cố định; model nền không đóng vào image |
| Nộp | `docker save … | gzip` → `.tar.gz`, MD5 của file, Google Drive "Anyone with the link" |
| Giới hạn | <6B tổng, LLM <5B, context ≤16,384, ≤30 s/mẫu |

## Cách image LifeMate đáp ứng

| Mục | Cách làm |
|---|---|
| Base | `python:3.12-slim` + torch 2.11.0 **cu128** (có sm_120; cu126 không chạy trên RTX 5090). CUDA runtime đi kèm wheel (12.8 ≤ 13.2). `--build-arg TORCH_INDEX=…/whl/cu130` nếu cần |
| Entry | `CMD ["bash", "/code/predict.sh"]` → `python -m lifemate.container` (WORKDIR `/code`) |
| Layout | `LIFEMATE_DATA_ROOT` (mặc định `/data`), tự phát hiện một split; nhiều split → `LIFEMATE_SPLIT` |
| Output | `LIFEMATE_RESULT_DIR` (mặc định `/result`); journal ở `/result/run/`; ghi cả `time` |
| Mẫu timeout/lỗi | vẫn có dòng: tool calls + hash **thật** từ SDK (`--partial-rows`), `time` thật của mẫu |
| Notebook | cùng pipeline với `predict.sh` (`container.load_worker()` rồi `container.main(worker=…, prefix="jupyter_")`), nên điểm bằng nhau |
| Cache ghi được | `HF_HOME`, `TRITON_CACHE_DIR`, … ở `/tmp`; offline (`HF_HUB_OFFLINE=1`) |
| Đếm tham số | lúc build `python -m lifemate.model_audit` → `/app/model_audit.json`; vượt <6B / LLM <5B thì build lỗi |

## Lệnh

```text
docker build --build-context models=<dir có asr/ và llm/> --build-context wheels=<dir> -t lifemate:<tag> .
docker run --rm --gpus all --network none -v <data_root>:/data:ro -v <out>:/result lifemate:<tag>
```

`<data_root>` chứa thư mục split (`<data_root>/private_test/…`). `--network none` kiểm offline.
