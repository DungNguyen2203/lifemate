# Kế hoạch huấn luyện và đổi model (P31–P37)

Tài liệu cho các thành viên có GPU NVIDIA, phụ trách huấn luyện và đo. Phần code đã có sẵn trên nhánh `feat/p30-system-improvements` ([report P30](handoff/reports/P30.md)). Tài liệu chỉ ghi **làm gì, dùng model nào, đo gì, khi nào đổi**. Lệnh chạy để ở dạng tham khảo. Plan tổng thể nằm ở [P30–P37](superpowers/plans/2026-10-28-lifemate-P30-P37.md).

Hạn nộp solution là **16/11/2026 23:59**. Mỗi ngày được nộp public **5 lần**. Thời gian còn lại có hạn, nên mỗi thí nghiệm chỉ đổi **một biến** và luôn so với cùng baseline.

---

## 0. Luật bắt buộc khi chọn model

| Điều kiện | Giá trị |
|---|---|
| Tổng tham số ASR + LLM + thành phần khác | **< 6B** (hiện tại 4.79B, còn khoảng 1.2B) |
| LLM | **< 5B** |
| Context | ≤ 16,384 token |
| Thời gian | ≤ 30s/mẫu trên 1 A30 24GB, CPU 16 nhân, RAM 64GB |
| Mạng | inference offline |
| Model và dữ liệu công khai | phát hành **trước 26/10/2026**, license cho phép |

Quantization không làm giảm số tham số được tính.

Không bao giờ được:
- gán nhãn public/private hoặc dùng chúng để train/tune;
- đọc file trong `*_environment/` ngoài SDK;
- commit dataset, weights hoặc outputs.

---

## 1. Kết luận về tổ hợp hiện tại

**Tổ hợp PhoWhisper-medium (fine-tune) + Qwen3-4B-Instruct-2507 + LoRA v3 chưa tối ưu.**

- **LoRA v3 không tốt hơn v2.** Noisy SFT không thêm gì: next-call nhiễu của v2 là 78.50 và của v3 là 78.25, nằm trong mức nhiễu. Dùng **v2** làm baseline, vì công thức đơn giản hơn.
- **Chưa từng đo trên tool lạ.** Có 65% mẫu public (410/634) dùng 11 app / 34 tool mà train không có. Dev hiện tại không có tool lạ nào, nên số dev đang lạc quan.
- **ASR vẫn là nguồn mất điểm lớn nhất**, khoảng một nửa số mẫu sai trên dev30. Còn khoảng 1.2B tham số chưa dùng.
- **Chưa có điểm public nào.** Mọi số liệu đến nay đều là proxy.

Code mới (P30) đã sửa các lỗi hạ tầng có thể làm 0 điểm hàng loạt:
- nạp model nằm trong 30s của mẫu;
- ngày giờ thiếu giây hoặc múi giờ làm sai hash: thử trên 40 mẫu train qua SDK thật, hash khớp tăng từ 0/40 lên 40/40;
- lỗi decode làm chết cả mẫu.

**Vì vậy việc đầu tiên là đo lại baseline với code mới**, chưa train gì.

---

## 2. Model đề xuất

### 2.1. Planner (LLM)

| Ưu tiên | Model | Lý do | Rủi ro, việc cần kiểm |
|---|---|---|---|
| **Giữ** | `Qwen/Qwen3-4B-Instruct-2507` (Apache-2.0, 08/2025) | Đã fine-tune và đã đo tốc độ (p95 11.4s/mẫu). | Cải thiện bằng dữ liệu (mục 4), chưa cần đổi model. |
| A/B | `Qwen/Qwen3.5-4B` (Apache-2.0, 02–03/2026) | Điểm agent/tool-use công bố cao hơn Qwen3-4B. | Có vision encoder: tổng khoảng 5B. Phải đếm **tham số phần LLM < 5B** và **ASR + LLM < 6B**. Mặc định bật thinking: phải tắt (`"chat_template_kwargs": {"enable_thinking": false}` trong LLM config). Kiến trúc có thể không nạp được bằng `AutoModelForCausalLM`; nếu lỗi, báo nhóm code. |
| Loại | xLAM-2-3B, ToolACE-2-8B, Gemma 4 E4B | xLAM-2 có license NC; ToolACE-2 quá 5B; Gemma 4 E4B có tổng tham số không rõ, có thể khoảng 8B. | — |

### 2.2. ASR

| Ưu tiên | Model | Lý do | Rủi ro, việc cần kiểm |
|---|---|---|---|
| **Giữ làm baseline** | PhoWhisper-medium đã fine-tune (job 6462, beam 5) | WER dev 10.34%. | — |
| **A/B số 1** | `Qwen/Qwen3-ASR-1.7B` hoặc `-0.6B` (Apache-2.0, 01/2026) | Có tiếng Việt; nhận ngữ cảnh/hotword qua prompt, đánh đúng lỗi tên riêng. 1.7B + 4.02B = 5.72B < 6B. | Chưa có WER tiếng Việt công bố. Đo zero-shot trước, rồi fine-tune. Code inference cần backend mới: **báo nhóm code khi WER thắng**. |
| A/B số 2 | `nvidia/parakeet-ctc-0.6b-Vietnamese` (khoảng 0.6B, CTC) | Rất nhanh, có kèm KenLM; train trên vài nghìn giờ tiếng Việt. | License NVIDIA: đọc kỹ điều khoản trước khi dùng. Cần NeMo. |
| Loại | PhoWhisper-large, ChunkFormer, VieGem | PhoWhisper-large đã thử ở P21: chỉ hơn 0.26 điểm WER, +0.78B tham số. ChunkFormer và VieGem có license NC. | — |

### 2.3. Teacher sinh dữ liệu (chỉ dùng khi phát triển, không nằm trong bài nộp)

| GPU | Teacher |
|---|---|
| ≥ 80GB | `Qwen/Qwen3-30B-A3B-Instruct-2507` bf16 (Apache-2.0) |
| 40–48GB | Qwen3-30B-A3B-Instruct-2507 bản AWQ/GPTQ 4-bit chính thức, hoặc `Qwen/Qwen3-14B` bf16 |
| 24GB | `Qwen/Qwen3-14B` bản AWQ, hoặc `Qwen/Qwen3-8B` bf16 |

Nên dùng vLLM nếu cài được; script tự dùng vLLM khi có. Ghi lại model, revision và license của teacher trong report.

---

## 3. Chuẩn bị chung

1. **Nhánh code:** checkout `feat/p30-system-improvements`, rồi `pip install -e .[ml]`.
   - Thêm `peft`, `trl`, `datasets` cho training; `vllm` nếu sinh dữ liệu.
   - Ghi lại version vào report.
2. **Dataset:** đặt ở `train+public_test/` tại gốc repo. Thư mục này đã nằm trong `.gitignore`.
3. **Split** (tất định, tạo lại được ở mọi máy):
   - Persona split cũ (seed 20261027): `python -m lifemate.dev_split --data-root train+public_test --out outputs/dev_split`
   - **dev-unseen** (hold-out 5 app chỉ có trong train: learning, video_meeting, bike_rental, loyalty, library): `python -m lifemate.dev_split --data-root train+public_test --out outputs/dev_split --holdout-apps --base-split outputs/dev_split/20261027/split.json`
   - dev-unseen đo **khả năng tổng quát sang tool lạ**, giống public. Train của split này không bao giờ cài các app hold-out.
4. **Weights hiện có**, tải từ Datastore về `E:\AI-Cache` hoặc ổ của bạn:
   - ASR `runs/asr_ft_6462/checkpoint`;
   - LLM v2 `runs/planner_6522/merged`;
   - v3 `runs/planner_6619/merged`;
   - kết quả jobs 6768 (3 epoch), 6769 (lr 2e-4), 6771 (ASR train toàn bộ).
5. **Config:**
   - Copy `configs/container/{asr,llm}.json`, sửa `repo` thành đường dẫn local. `prompt_version` phải **khớp với dữ liệu adapter đã train**: v1 cho LoRA v1–v3, v2 cho adapter train mới.
   - Không đổi `do_sample` và `num_beams` của LLM; greedy là bắt buộc.

---

## 4. Thứ tự thí nghiệm

Mỗi bước có **gate**. Không đạt gate thì giữ phương án cũ và ghi lý do.

### E0 — Baseline thật với code mới (P31, làm ngay, khoảng 1–2 ngày)

1. **End-to-end dev**, GPU bf16, budget 30s, mặc định `--soft-reserve-seconds 5`:
   - `python -m lifemate infer --data-root train+public_test --split train --ids-file <split.json> --asr-config <asr.json> --llm-config <llm.json> --out outputs/runs/<tên-run> --partial-rows`
   - `--ids-file` lấy key `dev` của file split. Danh sách ID dạng JSON cũng dùng được.
   - Chấm: `python -m lifemate.evaluation --data-root train+public_test --predictions outputs/runs/<tên-run>/predictions.jsonl --out outputs/eval/<tên-run>.json`
   - Phân loại lỗi: `python training/analyze_errors.py ...`
   - Chạy cho **dev291 và dev-unseen**, với **v2, v3, 6768, 6769** (LLM) cùng một ASR.
   - Lưu ý: model đánh giá trên dev-unseen phải là model **chưa thấy** các app hold-out. Các LoRA cũ đã thấy chúng, nên với chúng chỉ dùng dev291. Xem E2.
2. **Thời gian:** lấy `seconds` và `trace` trong `journal.jsonl` để tính p50/p95/max mỗi mẫu. `trace.events` cho biết số lần `soft_stop`, `cached_read`, `normalized`, `repeated_rejection_stop`.
   - GPU của bạn không phải A30. Ghi rõ loại GPU. Nếu max vượt khoảng 25s, báo nhóm code.
3. **Public lần đầu:** chạy toàn bộ 634 mẫu với model tốt nhất (`--split public_test --partial-rows`).
   - Người có quyền upload file `predictions.jsonl` lên portal. Ghi **điểm thật** vào PHASE_STATUS.

**Gate:** có điểm public; chọn được một LLM baseline (v2 nếu hòa).

### E1 — ASR không cần train (P32a, khoảng 0.5 ngày)

- Đo WER trên 291 clip dev bằng đường inference:
  - `python -m lifemate.evaluate_asr --data-root train+public_test --split-file <split.json> --config <asr.json> --out outputs/asr/<tên> --whole-sample`
- Các biến thể so với baseline (beam 5):
  - (a) `context_prompt: true`;
  - (b) `normalize_digits: true`;
  - (c) cả hai.
- Báo WER, số clip tốt hơn / kém hơn, và thời gian ASR mỗi mẫu.

**Gate:**
- Bật `context_prompt` nếu WER giảm và số clip tốt hơn nhiều hơn rõ so với số clip kém hơn (z ≥ 2).
- Chỉ bật `normalize_digits` nếu end-to-end dev không giảm. Khi bật, **planner phải được train với `--normalize-digits`**.

### E2 — Planner tổng quát sang tool lạ (P33, khoảng 2–3 ngày)

Train **hai** LoRA trên phần train của split app-holdout. Mọi thứ khác giống v2: 2 epoch, lr 1e-4, r16.

| Run | Cờ thêm | Ý nghĩa |
|---|---|---|
| H0 | `--prompt-version v2` | baseline mới, không augment |
| H1 | `--prompt-version v2 --rename-prob 0.3 --shuffle-tools --drop-app-prob 0.3 --recovery-prob 0.15` | augmentation cho tool lạ |

- Lệnh: `python training/train_planner.py train --data-root train+public_test --split-file <app_holdout/split.json> --config <llm-base.json> --out runs/<tên> --epochs 2 <cờ>`
- Đo next-call: `train_planner.py eval ... --prompt-version v2`, trên dev-unseen.
- Đo end-to-end trên dev-unseen, với LLM config `"prompt_version": "v2"`.

**Gate:**
- H1 > H0 trên dev-unseen thì giữ augmentation.
- Sau đó train lại cùng công thức trên persona split để so trên dev291. **Không được kém v2.**

### E3 — Dữ liệu tổng hợp (P34, khoảng 3–4 ngày, chạy song song E2 nếu có 2 GPU)

1. **Sinh app:** `python training/generate_synth.py apps --teacher <thư mục teacher> --data-root train+public_test --out synth/ --rounds 2`
   - Đọc `rejected_apps.jsonl`. Cần khoảng 60–150 app hợp lệ.
2. **Sinh bản ghi:** `python training/generate_synth.py records --teacher <...> --data-root train+public_test --out synth/ --count 3000`
   - Script tự loại bản ghi sai schema, bịa ID, hoặc ask sai tham số.
   - Đọc tay khoảng 30 bản ghi xem tiếng Việt có tự nhiên không.
3. **Train H2:** công thức H1, thêm `--extra-records synth/records.jsonl --extra-catalog synth/catalog.json`.
   - Dữ liệu tổng hợp nên chiếm khoảng 30–40% số ví dụ. Giảm `--count` nếu quá nhiều.

**Gate:** H2 > H1 trên dev-unseen, và dev291 không giảm.

### E4 — GRPO sau SFT (P35, khoảng 2–3 ngày, bỏ nếu thiếu thời gian hoặc VRAM)

- Lệnh: `python training/train_grpo.py --data-root train+public_test --split-file <split> --config <config trỏ tới merged của model SFT tốt nhất> --out runs/<tên> --prompt-version v2 [--extra-records ... --extra-catalog ...]`
- Mặc định 8 generation/prompt, lr 5e-6, beta 0.04, prompt tối đa 8192 token.
  - Với GPU 24GB: `--num-generations 4 --max-prompt-tokens 4096`.
  - Với GPU 40GB+: giữ mặc định.
- Reward bám theo luật chấm: đúng tên tool, đúng tập tham số, đúng giá trị (fuzzy cho văn bản tự do), có phạt khi gọi thừa.

**Gate:** dev291 và dev-unseen end-to-end đều tăng.

### E5 — A/B model mới (P32b / P36, chỉ khi E0–E2 đã xong)

- **Qwen3-ASR:** đo WER zero-shot trên 291 clip dev bằng toolkit chính thức của Qwen, cùng chuẩn hóa văn bản như `evaluate_asr`.
  - Nếu gần bằng hoặc tốt hơn 10.34%, fine-tune trên clip train.
  - Thắng (z ≥ 2, latency không tăng) thì báo nhóm code để thêm backend.
- **Parakeet-vi:** làm tương tự, có và không có KenLM.
- **Qwen3.5-4B:** đếm tham số trước. Sau đó chạy next-call zero-shot trên dev-unseen, so với Qwen3-4B gốc (48.75% trên dev cũ).
  - Chỉ chuyển nếu hơn ≥ 5 điểm, rồi làm lại E2/E3 trên model này.

### E6 — Bản cuối (P37, xong trước 14/11)

1. Train lại ASR và planner thắng trên **toàn bộ train** (+ dữ liệu tổng hợp), cùng công thức, split `split_all`. Gộp LoRA (merged).
2. Gửi nhóm code:
   - đường dẫn weights;
   - sha256;
   - số tham số;
   - config (`prompt_version`, `context_prompt`, `normalize_digits`).

   Nhóm code build image và chạy kiểm offline.
3. Chạy public bằng image cuối; người có quyền nộp.
4. Freeze, rồi nộp solution (tối đa 2 lần; BTC chỉ xét lần cuối).

---

## 5. Báo cáo sau mỗi thí nghiệm

Ghi vào `docs/handoff/reports/P3x.md`. Chỉ ghi số đếm, không trích văn bản dataset.

- Model, revision, license, số tham số.
- Lệnh và cờ đã chạy, GPU, thời gian train.
- dev291 proxy, dev-unseen proxy, next-call match, WER (nếu là ASR), p50/p95/max thời gian mỗi mẫu.
- Quyết định giữ hay bỏ, kèm lý do.
- Điểm public nếu có nộp; mỗi lần nộp chỉ đổi một biến.

## 6. Lịch gợi ý

| Ngày | Việc |
|---|---|
| 29–30/10 | E0 baseline, nộp public lần đầu; E1 ASR |
| 31/10–03/11 | E2 (H0/H1); bắt đầu sinh dữ liệu E3 |
| 04–07/11 | E3 (H2); E5 A/B nếu còn GPU |
| 08–10/11 | E4 GRPO (tùy chọn) |
| 11–14/11 | E6 bản cuối, build image, chạy public, freeze |
| 15–16/11 | Dự phòng; nộp solution |
