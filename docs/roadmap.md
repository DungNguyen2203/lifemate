# Roadmap sau starter

Đây là backlog tiếp theo, **chưa triển khai**.

## Người A — ASR và history

- [ ] Chọn ASR offline, license/ngày phát hành phù hợp, tổng ngân sách tham số.
- [ ] Implement `Transcriber.transcribe(Path) -> str`.
- [ ] Train holdout riêng, WER cho số tiền/giờ/tên riêng/địa chỉ.
- [ ] Nhận dạng cả user history; không dựa vào audio_text khi inference.
- [ ] Benchmark cả sample nhiều audio, không chỉ audio cuối.

## Người B — Planner

- [ ] Chọn LLM <5B, ngân sách toàn hệ <6B; context ≤16K.
- [ ] Implement `Planner.next_call(Request, tools, observations)`.
- [ ] Prompt/structured output theo catalog động, unknown apps và installed tools.
- [ ] Hiểu x-ref/x-one-of/fuzzy; thiếu thông tin/ngoài phạm vi.
- [ ] Đọc kết quả thật theo từng bước; không coi done:false là thành công.
- [ ] Kiểm token budget và deterministic decoding.

## Hai người cùng tích hợp

- [ ] Batch runner preflight output/IDs và một ToolEnv/mẫu/run.
- [ ] Hard timeout/cancellation và failure policy/checkpoint không reset mẫu.
- [ ] Evaluator dev đầy đủ theo implementation BTC; format checker không phải scorer.
- [ ] Đo RAM/VRAM/latency trên phần cứng mục tiêu, cả ASR history và LLM.
- [ ] Docker hợp đồng mount/entrypoint/output sau khi có hướng dẫn riêng BTC.
- [ ] Nộp public qua portal, đóng băng lời giải trước private theo lịch BTC.

Không dùng scripts sinh nhãn public/private hoặc baseline trả [] cho mọi mẫu rồi gọi là agent hiểu tiếng nói.
