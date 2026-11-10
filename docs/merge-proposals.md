# Đề xuất: cải thiện bản nộp chỉ bằng cách gộp lại adapter đã có (không train thêm)

> Issue: #385. Người đề xuất: Trần Hoàng Đức. Ngày 10/11/2026. Dựa trên `main` tại `11bb844` (STATE 08/11, kế hoạch 09/11).
> Phần đề xuất chỉ cần trọng số đã có trên Datastore và một vài lượt e2e/public. **Không cần slot train.**

## Tóm tắt

| # | Đề xuất | Chi phí | Kỳ vọng | Ưu tiên |
|---|---|---|---|---|
| P1 | **Ngoại suy soup: `alpha` > 1** (1.1 / 1.2 / 1.3) cho bản chính `wise_9730` | gộp bằng `wise_ft.py` có sẵn (đã nhận list alpha, cho phép tới 2) + e2e 453 cho mỗi alpha + 1 public | nhỏ, chưa biết dấu; rẻ nhất trong các hướng còn lại | **1** |
| P2 | **Gộp TIES** (cắt delta nhỏ, chọn dấu theo đa số) thay trung bình đều, trên cùng 7 hoặc 14 adapter | sửa ~20 dòng `stream_merge` + e2e 453 + 1 public | nhỏ; bài gốc lợi chủ yếu khi gộp nhiều tác vụ | 2 |
| — | Greedy soup | — | không làm được: adapter train trên đủ 1545 mẫu, không còn tập giữ lại sạch ngoài public | loại |

Cả hai giữ nguyên số tham số, thời gian chạy và Docker (chỉ đổi giá trị trọng số), nên nếu thắng thì đưa vào bản cuối được ngay.

## Vì sao P1 đáng thử

1. **Nhóm đã có điểm theo hướng ngược lại.** WiSE-FT (`alpha` 0.6/0.8, kéo trọng số về phía Qwen gốc) đều thua `alpha` 1 (#87, STATE mục 8d bản đồ). Tức là đi xa khỏi model gốc theo hướng fine-tune đang có lợi; điểm `alpha` 1 chưa chắc là đỉnh. Chưa ai đo phía `alpha` > 1 (đã tìm trên mọi branch: không có).
2. **Lấy trung bình nhiều seed làm co delta.** `wise_ft.py` tính `base + alpha * mean_k(ΔW_k)`. Phần chung giữa các seed giữ nguyên, phần riêng từng seed (gồm cả tín hiệu thật lẫn nhiễu) bị chia nhỏ theo số seed. Điểm public tăng chậm dần theo số seed: 2 → 63.21, 3 → 63.69, 5 → 63.81, 7 → 64.31 (soup B). `alpha` > 1 bù lại độ lớn đã co mà vẫn giữ hướng chung.
3. **Có tiền lệ trong tài liệu.** ExPO (Zheng và cộng sự, [arXiv 2404.16792](https://arxiv.org/abs/2404.16792)) ngoại suy θ = θ₁ + α(θ₁ − θ₀) từ checkpoint SFT sang checkpoint DPO/RLHF, báo tăng tới 6.8% trên AlpacaEval 2.0, ổn định từ 7B tới 70B; α là siêu tham số lúc giải mã, chọn trên dev, không train thêm.
   - Khác biệt cần nói rõ: ExPO ngoại suy giữa hai checkpoint căn chỉnh, còn ở đây là ngoại suy toàn bộ delta fine-tune so với Qwen gốc. Bằng chứng là gián tiếp; đây là giả thuyết cần đo, không phải dự báo điểm.

**Rủi ro:** `alpha` quá lớn làm model lệch xa phân phối gốc và có thể kém hơn trên tool lạ (public ~28% tool chưa thấy). Vì vậy quét bước nhỏ và dừng sớm.

### Cách chạy (cho người có HPC)

```bash
# một job, ba bản gộp; adapter đúng như soup 9730 (9334 9335 9725–9729)
python training/wise_ft.py --config <config Qwen3.5 của 9730> \
  --adapters runs/planner_9334/adapter runs/planner_9335/adapter runs/planner_9725/adapter ... runs/planner_9729/adapter \
  --alpha 1.1,1.2,1.3 --out runs/expo_9730
```

Cần Trung Dũng xác nhận đúng danh sách adapter và config của 9730. Nếu adapter OPD được train tiếp từ bản B đã merge (không phải từ Qwen gốc) thì phải gộp lên đúng base đó.

**Đo và dừng** (theo luật thay đổi chỉ ở inference trong STATE §4):
1. e2e 453 cho `alpha` 1.1 trước, so với 9730 cùng lát GPU, bootstrap ghép cặp. Δ ≤ 0 thì dừng, không chạy 1.2/1.3.
2. Δ > 0 với P(Δ>0) ≥ 0.8 thì chạy tiếp alpha kế, chọn alpha tốt nhất trên 453.
3. Một lượt public cho alpha đó. Theo luật hiện hành: public > 66.33 thì thành bản chính; chênh < 2.5 là nhiễu, cần nói rõ khi chọn.
4. Kiểm thời gian như mọi bản: max ≤ 25s trên MIG 1g.

Kiểm nhanh trước khi tốn GPU (tuỳ chọn, CPU, vài phút): tỉ lệ co delta của soup 7 seed. Nếu tỉ lệ gần 1 (các seed gần như trùng nhau) thì P1 ít khả năng có tác dụng.

```python
# tỉ lệ ||mean_k ΔW_k|| / mean_k ||ΔW_k|| theo từng module; dùng lại wise_ft._factors
import sys, torch; sys.path.insert(0, "training"); from wise_ft import _factors
loaded = [_factors(d) for d in sys.argv[1:]]
ratios = []
for key in loaded[0][1]:
    deltas = [s * (f[key][0].float() @ f[key][1].float()) for s, f in loaded]
    ratios.append((torch.stack(deltas).mean(0).norm() / torch.stack([d.norm() for d in deltas]).mean()).item())
print(f"modules {len(ratios)}  median ratio {sorted(ratios)[len(ratios)//2]:.3f}  min {min(ratios):.3f}")
```

## P2: gộp TIES thay trung bình đều

TIES-Merging (Yadav và cộng sự, NeurIPS 2023, [arXiv 2306.01708](https://arxiv.org/abs/2306.01708)): với mỗi tham số, (1) bỏ phần delta nhỏ của từng model (giữ top-k% theo độ lớn), (2) chọn dấu theo tổng độ lớn, (3) chỉ trung bình những model cùng dấu đó. Bài báo hơn baseline mạnh nhất 2.3 điểm (NLP) và 1.7 điểm (thị giác), lợi tăng theo số tác vụ gộp.

Vì sao chỉ ưu tiên 2: lợi của TIES đến từ xung đột giữa các tác vụ khác nhau; ở đây các adapter cùng một tác vụ, khác seed, nên xung đột dấu chủ yếu là nhiễu. Lần bàn TIES/DARE ngày 01/11 (`docs/architecture/v4_0111_planner-research.md`, B9) là cho adapter bên ngoài và đã loại vì không có bài tool-calling; gộp giữa các seed của chính nhóm chưa được xét.

Kiểm trên dữ liệu giả (CPU, 10/11): 7 "seed" = một hướng chung + nhiễu Gauss gấp đôi. Trung bình đều khôi phục hướng chung tốt hơn TIES density 0.2 (cos 0.80 so với 0.64), và tỉ lệ co delta là 0.57. Nghĩa là nếu khác biệt giữa các seed thật chỉ là nhiễu thì TIES có thể **kém hơn**; TIES chỉ đáng thử nếu các seed học những phần khác nhau thật sự. Đây là thêm một lý do để làm P1 trước.

Phác thảo sửa `stream_merge` (đã chạy trên dữ liệu giả, chưa chạy trên adapter thật; `density` là tỉ lệ giữ, bài gốc thường 0.2):

```python
def ties_delta(deltas: list, density: float = 0.2):
    stacked = torch.stack(deltas)                                  # [K, out, in]
    k = max(1, int(stacked[0].numel() * density))
    for i in range(len(deltas)):                                   # 1) trim từng model
        cut = stacked[i].abs().flatten().kthvalue(stacked[i].numel() - k + 1).values
        stacked[i][stacked[i].abs() < cut] = 0
    sign = torch.sign(stacked.sum(0))                              # 2) chọn dấu theo tổng
    agree = (torch.sign(stacked) == sign) & (stacked != 0)
    return (stacked * agree).sum(0) / agree.sum(0).clamp(min=1)    # 3) trung bình phần cùng dấu
```

Lưu ý bộ nhớ: delta mỗi module của 7 adapter ở fp32 vẫn nhỏ (gộp từng module như `stream_merge` đang làm). TIES thường dùng kèm hệ số tỉ lệ λ (tương tự `alpha`), nên P1 và P2 nối tiếp nhau tự nhiên: làm P1 trước, P2 dùng alpha tốt nhất của P1.

Đo và dừng: như P1, so với bản trung bình đều cùng adapter.

## Những gì đã kiểm và loại (để không ai làm lại)

| Ý tưởng | Kiểm thế nào | Kết luận |
|---|---|---|
| Ép hỏi lại khi model phân vân (khoảng cách logit < τ) | Suy ra từ code `AskBias` | Trùng toán học với `ASK_BIAS` cố định bằng τ (đã thua −1.67, #172) |
| Lọc tool theo từ vựng trước khi đưa vào prompt | 1374 mẫu train có gold app; xếp app theo độ trùng từ giữa lời người dùng và mô tả tool | Mỗi mẫu 33 tool / 10 app, gold dùng 1.7 app; nhưng giữ 8/10 app vẫn rơi app gold ở 12.2% mẫu. Cần model truy hồi; chỉ còn 0.18B tham số |
| Chuẩn hoá tham số tuỳ chọn theo đợt dữ liệu | Tần suất có mặt theo đợt (ID < 900 / ≥ 900) | Có lệch thật (`calendar.create_event.end` 96% → 8%, `ride_hailing.book.schedule_time` 89% → 33%) nhưng chỉ 5 tham số đủ mẫu, và không biết public theo đợt nào: lợi quá nhỏ |

## Nguồn

- Zheng, Wang, Ji, Huang, Peng. *Weak-to-Strong Extrapolation Expedites Alignment* (ExPO). [arXiv 2404.16792](https://arxiv.org/abs/2404.16792)
- Yadav, Tam, Choshen, Raffel, Bansal. *TIES-Merging: Resolving Interference When Merging Models*. NeurIPS 2023. [arXiv 2306.01708](https://arxiv.org/abs/2306.01708)
- Wortsman và cộng sự. *Model soups*. ICML 2022. [arXiv 2203.05482](https://arxiv.org/abs/2203.05482)
- Trong repo: `training/wise_ft.py`, `docs/STATE.md` §4–5, `docs/handoff/PROMPT_NEXT_SESSION_2026-11-09.md` §2–3, `docs/decision-map.md` mục 8d.
