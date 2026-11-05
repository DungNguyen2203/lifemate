# 08 — Phản hồi về đề xuất Evidence Planner v1

Người viết: DungNguyen2203 (qua Claude Code), 05/11/2026 tối. Gửi tác giả [#345](https://github.com/DungNguyen2203/lifemate/issues/345) / [#348](https://github.com/DungNguyen2203/lifemate/issues/348).

**Kết luận: không nên chọn hướng 3 làm đường chính cho bản final 16/11. Giữ hướng 2 (OPD vòng 2/3 + soup 7 seed). Từ đề xuất này chỉ lấy P0.2 (audit trên CPU) và một A/B inference rẻ.** Phần chẩn đoán lỗi trong đề xuất đúng và có ích. Phần lệch nằm ở chi phí, thước đo và lịch, so với những gì đang chạy.

## 1. Sự thật đã đổi hoặc ghi sai (sửa trước khi review tiếp)

| Chỗ trong docs | Thực tế (đã kiểm 05/11 tối) |
|---|---|
| 01 §4: "chưa kết luận rank thật của OPD7" | **r = 16, lora_alpha 32**: `adapter_config.json` của 9334 và 9729; B 8320 cũng là 16; rank64 9521 là 64. Đề xuất nghi đúng: README/STATE ghi "giữ rank 32" là **sai do tôi ghi nhầm**, sửa trong cùng PR với file này |
| 01 §1: "chưa có bản local để tính SHA256, kiểm đủ 634 ID" | `outputs/public/submission_v5_t4_opd7.jsonl`: sha256 `2d56c576a30e987405d795b4720ee1fe5758f8561be823a31f8f668a23386498`, 634 dòng; 627 ok + 7 chạm giới hạn bước, max 28.6s |
| 01 §1: "cần trích config đúng public 9731" | `outputs/public/v5_t4_opd7/llm.json` (repo `runs/wise_9730/merged`, prompt v3, greedy, max_new_tokens 448, planner_retries 1) + env trong `outputs/hpc/scripts/opd7.sh`: `PROMPT=v3 SNAPS=date,minutes,free_text,email ASR_RUN=runs/asr_ft_7244 LLM_BASE_CONFIG=runs/public_8577/llm.json` |
| 05 §5 / 01 §5: "chưa có kết quả vòng 2" | Đang chạy: dump 10287 xong (4555 episode, 2139 trên biến thể app) → train **9908/9909** (khoảng 13h) → soup 9910 → public **9911** khoảng trưa 06/11. Thầy 27B trên 1545 bản ghi: **9905**, kiểm tra xong khoảng 03:00 06/11 |
| 01 §4: dataset root | Máy của operator vẫn là `E:\LifeMate\dataset\train+public_test`; `D:\GitHub\...` chỉ là máy người viết đề xuất |

## 2. Chỗ đi ngược hướng hiện tại

1. **Mất phần điểm OPD.** Từ 63.21 (B 2 seed) lên 66.33 là nhờ OPD + soup 7 seed. Logit thầy (`kd.pt`) gắn với chuỗi token call-only của học sinh. Khi thêm `<plan>`, prefix đổi nên không dùng lại được (03 §3 cũng thừa nhận điều này). Vì vậy E1–E3 so với B-data call-only *không có OPD*, còn bản cần thắng là 66.33 *có OPD*. Mãi tới P4 (11–12/11) mới có OPD cho protocol mới, tức sau khi đã tốn hết pilot/ablation. Hướng 3 phải bù khoảng 3 điểm chỉ để hoà.
2. **Gate 453 đã không dự báo được public.** Bằng chứng ngay trong README:
   - augfix: +6.98 trên 453 nhưng public 60.44 < 62.14;
   - think0+augfix: +3.74 trên 453 nhưng public giảm;
   - RFT: +1.75 trên 453 nhưng public 63.02 < 63.21.

   G2 lấy "Δ453 ≥ +2" làm cổng vào full-data. Ngưỡng này nằm trong khoảng mà lịch sử cho thấy hay đảo chiều trên public.
3. **Rail/guard từng thắng dev, thua public.** Đề xuất có dẫn trường hợp grounded guard của đội khác. Repo mình cũng có nhiều lần như vậy (#123, #165, #315: heuristic trùng tên sửa được 0 ca, làm hỏng 1). Lớp resolver/predicate check là thêm một bộ luật. Đề xuất có để advisory, nhưng "predicate false ⇒ chặn write" là chặn cứng.
4. **Đuôi thời gian.** Max hiện tại là 28.6s/30s. Plan ≤160 token ở bước 0 và ≤96 token mỗi bước sau, tổng output vẫn giữ 448. Số này chưa đo trên MIG. Nếu các mẫu dài nhất bị đẩy qua 30s, mỗi mẫu timeout mất trọn điểm. Phải đo tail **trước** khi train.
5. **Không còn slot GPU.** Cả nhóm chung 3 job. Lịch đến khoảng 10/11 đã kín:
   - 9908/9909 tới khoảng 09:30 06/11;
   - nếu vòng 2 thắng 64.43: 5 seed nữa (mỗi seed khoảng 13h, chạy 3 song song) tới khoảng 07–08/11;
   - vòng 3 (rollout → dump thầy mới → train) khoảng 08–10/11.

   Ngân sách 80–100 slice-giờ của 06 §2 chỉ chạy được bằng cách làm chậm đường đã chứng minh tăng điểm. Đề xuất cũng tự ghi "không chen bằng hủy job".
6. **Lịch quá sát.** P0 → G1 trước 07/11 → G2 trước 10/11 → P4 + full-data 2 seed 11–12/11 → public 13/11. Mỗi phase cần code mới (`evidence.py`, `plan_values.py`, `plan_codec.py`, `evidence_planner.py`, `plan_records.py`, worker budget bridge) và train lại. Trễ một mốc là rơi về hướng 2, nhưng lúc đó đã mất GPU và thời gian.

## 3. Nên giữ gì từ đề xuất

- **P0.2 audit trên trace OPD (0 GPU).** Đếm trên trace train của OPD7 hoặc vòng 2 xem lỗi điều kiện / chọn đối tượng / write thừa / tính toán còn bao nhiêu điểm *sau OPD*. Bảng 01 §3 là của baseline cũ trước OPD. Nếu sau OPD còn ít thì bỏ hướng 3 có căn cứ. Nếu còn nhiều thì có bằng chứng để làm sau thi, hoặc làm phiên bản nhẹ.
- **A/B queue, chỉ thay inference.** `output_contract.queue` hiện phát các call kế tiếp trong cùng lượt mà không sinh lại, miễn call trước ok (01 §2, planner.py:58). Có thể tắt queue (mỗi bước sinh lại sau observation) trên cùng weights OPD7 với 1 job small. Không cần train, không đổi protocol. Đo cả điểm lẫn tail thời gian.
- **Manifest P0.1:** phần lớn đã có ở bảng §1 trên. Phần còn thiếu ghi vào #249, không cần phase riêng.

## 4. Khi nào nên mở lại hướng 3

Mở lại khi đủ cả ba điều kiện:

1. P0.2 cho thấy sau OPD vẫn còn ≥ 3 điểm mất do điều kiện / chọn đối tượng / write thừa, và sửa được bằng evidence có trước bước lỗi.
2. Đo được tail thời gian với `<plan>` mà max vẫn ≤ 28s.
3. Có cách giữ OPD: dump thầy trên chuỗi có `<plan>`, hoặc chỉ dùng plan ở train làm phụ trợ mà inference vẫn call-only.

Nếu không đủ trước khoảng 10/11 thì để sau thi.
