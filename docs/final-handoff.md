# LifeMate — audit bàn giao (P29, TẠM THỜI)

> **Lịch sử.** Trạng thái hiện hành: [docs/STATE.md](STATE.md); việc đang làm: GitHub Issues.

**Cập nhật 28/10/2026, branch `feat/p00-p05-preflight`.** P29 **chưa complete**. Vẫn chờ ba việc bên ngoài: hướng dẫn Docker/hợp đồng chính thức của BTC (P23 đang dùng giả định), lượt chạy public cần operator upload (P26), và bản private release (P28).

Tài liệu phân biệt *implemented / tested / measured / submitted / verified*. Trạng thái chi tiết từng phase ở [PHASE_STATUS](handoff/PHASE_STATUS.md); handoff gần nhất ở [SESSION_HANDOFF_2026-10-28](handoff/SESSION_HANDOFF_2026-10-28.md).

## 1. Đã đo thật

| Hạng mục | Kết quả | Phase |
|---|---|---|
| Pipeline offline, một ToolEnv/mẫu, deadline cứng, journal/resume | run A/B tái lập 3/3 | P13–P19 |
| ASR WER dev (291 clip yêu cầu cuối) | 27.84% → 15.49% (v1) → 10.66% (v2, fine-tune toàn bộ) → **10.34%** (beam 5) | P07, P21, P22.d |
| PhoWhisper-large | 10.40%, không dùng (+0.78B tham số, +27% latency) | P21 |
| LLM/mẫu p95 (MIG 1g.18gb, bf16) | 93.5s → **11.4s** (tắt cuDNN SDPA, prefix KV cache) | P20.a |
| Next-call dev, 400 bước, input sạch, exact | Qwen gốc 48.8%, LoRA v1 76.3%, v2 79.3%, v3 79.8% | P22.b–c |
| Next-call dev, input ASR thật, khớp theo luật proxy | Qwen gốc 45.5%, LoRA v2 **78.5%**, v3 78.3% | P22.d |
| End-to-end dev30, proxy ×100 | Qwen gốc 17.11 → LoRA v1 **64.44** | P22.c |
| Container offline (`--network none`) | 3/3 ok, call + hash trùng native | P25 |

Model: ASR + LLM = 763,857,920 + 4,022,468,096 ≈ 4.79B tham số. Bộ test local: **179 OK, 4 skip opt-in**.

**Submitted:** chưa có. **Verified bởi BTC/độc lập:** chưa có, chỉ self-review.

## 2. Cấu hình hiện tại

- **ASR:** PhoWhisper-medium@55a7e3eb fine-tune (HPC job 6462, sha256 `c130aca3…9299`), fp16 GPU, beam 5, `vi`.
- **LLM:** Qwen3-4B-Instruct-2507@cdbee75 + LoRA đã merge, bf16, greedy, context 16,384, sinh 256 token, prefix cache. Bản đưa vào image chọn giữa v2/v3 hoặc kết quả P22.d.
- Image hiện có là `lifemate:p24-asr2` (ASR v2 + LLM gốc); cần build lại.
- Weights nằm ngoài repo (`E:\AI-Cache`, Datastore `runs/`).

## 3. Rủi ro chính

1. **Timing:** chưa đo end-to-end trên A30 với budget 30s. Ước tính trên MIG: LLM p95 11.4s, cộng ASR beam 5 khoảng 4s.
2. **ASR nghe nhầm tên riêng hay động từ** vẫn là nguồn mất điểm lớn nhất; SFT với input nhiễu không bù được (P22.c).
3. Suy luận giờ, phút và số đọc bằng chữ: hiếm, nhưng mất trọn điểm mẫu.
4. Evaluator là proxy của luật công bố, không phải scorer chính thức. dev30 chỉ có N=30.

## 4. Việc còn lại

- Chọn công thức LoRA (P22.d), train bản cuối trên toàn bộ train, build image, chạy lại P19/P25.
- P26 chạy public: operator upload lên portal.
- P27 freeze; P28 khi BTC phát hành private.
- Nhắc operator đổi mật khẩu HPC từng lộ trong chat 27/10. Agent dùng SSH key.
- Lịch sử branch có trích văn bản dataset cũ: **squash trước khi push**.

## 5. Evidence (local, ignored)

`outputs/dev_split/20261027/`, `outputs/runs/`, `outputs/phase_reports/`, `outputs/hpc/`; trên Datastore: `runs/`, `logs/`. Không có dataset, weights, outputs hay secrets trong Git.
