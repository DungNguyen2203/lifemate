# Roadmap sau starter

> **Lịch sử.** Trạng thái hiện hành: [docs/STATE.md](STATE.md); việc đang làm: GitHub Issues.

Đây là tổng quan các mảng công việc tiếp theo, **chưa triển khai**. Khi thực hiện, dùng [roadmap chia phase nhỏ](superpowers/plans/2026-10-26-lifemate-end-to-end-phases.md), [phase status](handoff/PHASE_STATUS.md) và [prompt bàn giao](handoff/PROMPT_NEXT_SESSION.md). Yêu cầu mới cho session tiếp theo là batch P00–P05 gồm P01.a/P01.b, giữ gate/tests/report riêng từng phase; tự tiếp tục sau gate đạt, dừng tại P05 hoặc blocker thật. Ngoài batch được giao, mặc định một phase/session; các nhóm bên dưới không phải chỉ dẫn gộp nhiều subsystem thành một phase.

## ASR và history

- [ ] Chọn ASR offline, license/ngày phát hành phù hợp, tổng ngân sách tham số.
- [ ] Implement `Transcriber.transcribe(Path) -> str`.
- [ ] Train holdout riêng, WER cho số tiền/giờ/tên riêng/địa chỉ.
- [ ] Nhận dạng cả user history; không dựa vào audio_text khi inference.
- [ ] Benchmark cả sample nhiều audio, không chỉ audio cuối.

## Planner

- [ ] Chọn LLM <5B, ngân sách toàn hệ <6B; context ≤16K.
- [ ] Implement `Planner.next_call(Request, tools, observations)`.
- [ ] Prompt/structured output theo catalog động, unknown apps và installed tools.
- [ ] Hiểu x-ref/x-one-of/fuzzy; thiếu thông tin/ngoài phạm vi.
- [ ] Đọc kết quả thật theo từng bước; không coi done:false là thành công.
- [ ] Kiểm token budget và deterministic decoding.

## Dữ liệu và tool runtime

- [ ] Tăng cường kiểm tra input/schema và quyền gọi tool theo từng mẫu.
- [ ] Kiểm thử tích hợp SDK đúng split; không đọc trực tiếp file môi trường.
- [ ] Batch runner preflight output/IDs và một ToolEnv/mẫu/run.
- [ ] Quản lý lỗi/checkpoint hợp lệ, không reset mẫu để thử lại.

## Đánh giá và triển khai

- [ ] Hard timeout/cancellation phối hợp với batch runner và model plugins.
- [ ] Evaluator dev đầy đủ theo implementation BTC; format checker không phải scorer.
- [ ] Đo RAM/VRAM/latency trên phần cứng mục tiêu, cả ASR history và LLM.
- [ ] Docker hợp đồng mount/entrypoint/output sau khi có hướng dẫn riêng BTC.
- [ ] Nộp public qua portal, đóng băng lời giải trước private theo lịch BTC.

Không dùng scripts sinh nhãn public/private hoặc baseline trả [] cho mọi mẫu rồi gọi là agent hiểu tiếng nói.
