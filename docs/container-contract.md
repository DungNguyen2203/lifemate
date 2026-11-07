# Container contract — snapshot P23 đã được thay bằng hướng dẫn chính thức

**Cập nhật07/11:** đọc [đối chiếu Rule/Docker Guide](planner-next-20261105/14-official-contract-20261107.md) và [checklist qualification](planner-next-20261105/13-qualification-inputs.md#5-checklist-qualification-bàn-giao211). Đã có guide chính thức: `/data/<split>`, `/code/predict.sh`, `/result`, notebook timing, training reproduction và MD5 export. Rule còn A30 nhưng guide ghi RTX5090/driver595.58.03; chưa đo trên hai máy. Base CUDA13.2 đáp ứng cả trang4 và7. Runtime chưa được sửa theo guide, vì vậy các giả định/lệnh bên dưới chỉ là **snapshot lịch sử27/10**, không dùng làm contract hiện hành hoặc lệnh release đã qualification.

## Snapshot P23 — giữ để giải thích implementation hiện tại

Status 27/10/2026: chưa có hướng dẫn Docker chính thức của BTC (portal render bằng JavaScript; API hướng dẫn trả `Invalid Request` khi không có phiên). Operator chỉ thị “freestyle” (AUTHORIZATION §11). Mọi mục **Giả định** dưới đây phải đối chiếu lại khi có hướng dẫn thật; mỗi mục có biến môi trường để đổi mà không build lại.

## Đã biết (nguồn: thể lệ + README dataset)

| Mục | Giá trị |
|---|---|
| Output | `result/submission.jsonl`, một dòng/mẫu `{id, tool_calls, state_hash}` |
| Input | BTC mount dữ liệu test vào `/data` |
| Offline | weights/dependencies trong gói, không mạng |
| Nộp | Google Drive link công khai + checksum; đóng băng trước private |
| Giới hạn | <6B tổng, LLM<5B, context ≤16,384, ≤30s/mẫu trên A30 |

## Giả định (có thể đổi)

| Mục | Giả định | Lý do | Đổi bằng |
|---|---|---|---|
| Layout `/data` | `/data/<split>/<split>.jsonl` + `zaic_tools/` + `<split>_environment/` | SDK `ToolEnv(split, id, root=…)` bắt buộc root chứa thư mục split | `LIFEMATE_DATA_ROOT`, `LIFEMATE_SPLIT` |
| Split | tự phát hiện duy nhất một split; nhiều split → lỗi rõ | không đoán | `LIFEMATE_SPLIT` |
| Output | `/app/result/submission.jsonl` (+ journal `/app/result/run/`) | `result/` tương đối WORKDIR `/app` | `LIFEMATE_RESULT_DIR` |
| Entry | `ENTRYPOINT python -m lifemate.container`, không tham số | chạy một lệnh | — |
| GPU | `docker run --gpus all`; torch 2.11.0+**cu126** mặc định (dải driver rộng hơn cu128, vốn cần ≥570) | Driver A30 của BTC chưa biết | `--build-arg TORCH_INDEX=…/whl/cu128` khi đã biết driver ≥570 (R7, #92, 2910) |
| Cache ghi được | `HF_HOME`, `TRITON_CACHE_DIR`, `TORCHINDUCTOR_CACHE_DIR`, `XDG_CACHE_HOME` đều ở `/tmp`; offline (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`) | chạy được kể cả khi image read-only + tmpfs | env khi `docker run` |
| Đếm tham số | lúc build chạy `python -m lifemate.model_audit` → `/app/model_audit.json` (tham số từ header safetensors, sha256 từng file); vượt <6B / LLM <5B thì build lỗi | checklist §8.7 | — |
| Base image | `python:3.12-slim` + wheels cu126 (CUDA runtime đi kèm wheel); `--build-arg EXTRA_PIP=...` để bake thêm wheel (ví dụ flash-linear-attention cho Qwen3.5) | nhỏ, không cần CUDA toolkit | — |
| Mẫu timeout/lỗi | vẫn có dòng: tool calls + hash **thật** mà môi trường SDK duy nhất của mẫu đã ghi (`--partial-rows`) | thiếu dòng có thể làm file bị loại; không bịa | bỏ cờ trong `container.py` |
| Mẫu mất (crash giữa mẫu) | chặn file cuối | không có hash thật | — |
| Warm-up | nạp model một lần trong worker trước mẫu đầu; deadline 30s tính từng mẫu | chưa biết BTC tính thế nào | — |
| Export | `docker save lifemate:<tag> \| gzip` + SHA-256 | phổ biến nhất | — |

## Lệnh

```text
docker build --build-context models=<dir có asr/ và llm/> -t lifemate:<tag> .
docker run --rm --gpus all --network none -v <data_root>:/data:ro -v <out>:/app/result lifemate:<tag>
```

`--network none` dùng để kiểm offline (P25). Weights không nằm trong repo: build context `models` chứa `asr/` (P21 fine-tune) và `llm/` (Qwen3-4B pin hoặc bản LoRA merge P22.b).
