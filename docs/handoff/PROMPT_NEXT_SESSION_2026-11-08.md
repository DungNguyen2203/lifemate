# Prompt cho session tiếp theo (viết 08/11/2026 18:10, thêm kế hoạch 09–16/11 lúc 23:50)

Dán khối dưới vào session mới.

---

Tiếp tục dự án LifeMate (Zalo AI Challenge 2026) ở `E:\LifeMate`. Trả lời tiếng Việt, ngắn, tiết kiệm token.

**Đọc trước, theo thứ tự:**
1. `AGENTS.md`
2. `docs/STATE.md`
3. `docs/handoff/SESSION_HANDOFF_2026-11-03.md`: mục 1, rồi các dòng nhật ký 06–08/11 ở cuối file.
4. README, mục "Tiến độ thí nghiệm".
5. Trước mọi thao tác HPC: `.agents/skills/run-uit-hpc/SKILL.md` + `references/uit-policy.md`.

**Trạng thái 08/11 18:00:**
- **Bản nộp chính: OPD vòng 1, 7 seed, public 66.33.**
  - Trọng số `runs/wise_9730/merged`, chỉ đọc. File `outputs/public/submission_v5_t4_opd7.jsonl`.
  - Docker build lại ngày cuối (16/11) từ bản chính lúc đó.
- **Gốc cho mọi thí nghiệm mới là opd14, không dùng opd7.** Người dùng chọn 08/11.
  - opd14 = soup 14 LoRA: 9334, 9335, 9725–9729 (vòng 1) và 9908, 9909, 10745–10749 (vòng 2).
  - Public 66.10. Trọng số `runs/wise_11353/merged`, chỉ đọc.
  - Bản chính chỉ đổi khi có bản public > 66.33.
- **Hướng đã đóng 08/11, đừng làm lại:**
  - OPD vòng 2 riêng: 7 seed được 65.25.
  - Vòng 3/4: đã huỷ. Dump vẫn giữ ở `runs/opd_opd3` và `runs/kd_opd3`. `outputs/hpc/scripts/opd3_resume.sh` chạy lại trong khoảng 13h, chỉ khi người dùng muốn.
  - Rescore N-best ASR bằng LM (#359, đã đóng): planner làm LM là in-sample, 37 → 36 lỗi; Qwen gốc vượt 6B.
  - Danh sách đầy đủ ở README và handoff §3.
- **Hàng chờ nộp: trống.** Tôi không có job nào trên server.
- **Job của Duy (#368, S4f):** đều nộp lúc 13:59 ngày 08/11.
  - Train 11880 và 11881 chạy từ 14:50, mất khoảng 9h.
  - Sau đó soup 11882, rồi e2e 11883 (tập 453) và 11884 (tập 291).
  - Dự kiến có điểm khoảng 01:00–02:00 ngày 09/11.
  - Mốc so sánh: 9121 = 62.38 trên 453, 9114 = 62.88 trên 291.
- **Lần trước S4** (11545–11559) không qua: +2.64 trên 453 nhưng −2.55 trên 291. Luật của labeler rút từ một phần tập 453, nên tập 291 đáng tin hơn.
- **Cổng cho S4f, tôi đã nói với người dùng:**
  - Chỉ dùng dữ liệu của Duy khi S4f tăng trên **cả hai** tập, nhất là tập 291.
  - Nếu qua, train thêm dữ liệu đã lọc của Duy **trên nền opd14**. Không dùng S5 công thức B, vì B 7 seed chỉ được 64.31 public.
  - Nếu tập 291 vẫn tụt, giữ 66.33.

**Lệnh hay dùng:**
- SSH: `timeout 90 /c/Windows/System32/OpenSSH/ssh.exe -o BatchMode=yes hangdv@hpc.uit.edu.vn 'bash -lc "squeue -u hangdv"'`.
  - Lệnh Slurm cần `bash -lc`.
  - scp hay lỗi; tải lên bằng `ssh 'cat > f' < local`.
- Datastore ở `/datastore/hangdv/lifemate`. `runs/wise_8576` đã bị rào bằng `chmod 000` (NFS treo), đừng du/find vào đó.
- Trình tự HPC: `python .agents/skills/run-uit-hpc/scripts/check_plan.py <plan.json>` → `sbatch --test-only` → submit.
  - Đặt tên job `DungNguyen2203_<issue>_<việc>`.
  - Tối đa 3 job cùng lúc, dùng chung với Duy và Dũng Trương.
  - Slurm xếp FIFO; dùng dependency, không dùng helper chạy nền ở máy local.
- Đóng gói public: `bash outputs/hpc/scripts/tools/package_public.sh <job> <tên> <predictions gốc để so>`.
  - Sau đó viết `.describe.md`.
  - Báo số lỗi step-cap, không gán lại nhãn lỗi.

**Luật thường trực của người dùng:**
- Tự làm, tự merge PR của mình sau khi test qua, rồi báo lại.
- Mỗi kết quả cập nhật README, handoff và issue trong cùng một PR. Sự thật đã chốt ghi vào STATE.
- Mỗi bài nộp chọn loại SLM, kèm `.describe.md`. Có file mới thì nhắc người dùng nộp.
- Job nặng chạy đôi: normal (NF4) và large (bf16).
- Bộ cuối chỉ gồm các thay đổi đã làm tăng public.
- Mục tiêu public ≥ 80 trước 16/11; mức thực tế là 68–70.

**Cấm:**
- Đọc `*_environment/`.
- Dùng nhãn hoặc input public để train hay tune.
- `git add .`, force-add, force-push, push nhánh backup.
- Huỷ job hoặc xoá thư mục của người khác: Duy, Dũng Trương, HongVinh.
- Xoá các mục sau:
  - Model đã chọn: `wise_9730`, `wise_11353`, `wise_9275`, `wise_9910`, `asr_ft_7244`.
  - Adapter trong soup.
  - Input OPD: `runs/opd_opd2`, `kd_opd2`, `opd_opd3`, `kd_opd3`.
- Đọc code của người khác (đọc issue thay vì đọc code).
- Tính toán trên login node.

**Việc tiếp theo:**
1. Kiểm tra S4f khi xong và đọc kết luận của Duy ở #368.
2. Nếu S4f qua cổng: lập plan train thêm trên nền opd14 với dữ liệu đã lọc của Duy.
   - Phải được Duy đồng ý cho dùng dữ liệu (hỏi qua issue).
   - Chạy 2 seed thử, rồi public.
3. Dù S4f qua hay không, làm tiếp **kế hoạch 09–16/11** ngay dưới đây, không cần hỏi lại người dùng. Người dùng đã duyệt ngày 08/11.

## Kế hoạch 09–16/11 (viết 08/11 tối)

### Trần điểm: đọc trước khi chọn hướng

Số đo trên dev291 và 453 có sẵn trong `docs/planner-next-20261105/10-asr-postopd-audit.md`. Đây là số proxy, không phải điểm public.

| Mốc | Điểm | Nghĩa |
|---|---|---|
| Bản chính hiện tại | public 66.33 | |
| Planner hiện tại đọc transcript đúng (oracle) | dev291 ~72.3 | ASR mất khoảng 7.5 điểm |
| Thầy Qwen3.8-27B | 453: 75.05 | Học sinh 4B cùng điều kiện: 62.38 |
| Đội top public | 96.51 | Có 3 đội > 90 |

**Kết luận:**
- Model học sinh chưng cất từ thầy 27B không vượt được thầy.
- Sửa ASR, snap và thêm vòng OPD chỉ có trần khoảng 70–72. Thực tế trong 8 ngày là 68–70.
- **Muốn tới 80 phải có nhãn hoặc thầy tốt hơn 27B.** Trong repo chỉ hướng labeler frontier của Duy (#368, S1 nhắm ≥ 90) có trần đó. Nó chỉ thành đường lên 80 nếu:
  - S4f/S5 thắng trên cả 453 và 291;
  - luật thi cho phép train trên dữ liệu do model API đóng (gpt-6.1-sol) gán nhãn. **Chưa kiểm.** Phải tìm câu luật trên portal/đặc tả trước khi đưa vào bộ cuối; không tìm thấy thì báo người dùng, không tự quyết.
- Nói thẳng với người dùng: 80 trước 16/11 khó. Mọi hướng dưới đây là đường lên 68–70.

### Luật so sánh A/B: tránh nhầm như 08/11

- **Thay đổi ASR, decode hay snap** thử trên planner opd14 (`runs/wise_11353/merged`) thì so với **66.10**, vì cùng planner.
- **Thay đổi train** đặt trên nền opd14.
- Chỉ thành **bản chính** khi public **> 66.33**.
- Hoà (< 2 điểm) thì không đổi bản chính.

### Thứ tự làm: rẻ trước

Giới hạn 3 job cùng lúc, dùng chung với Duy. Mỗi bước có cổng; không qua thì dừng nhánh đó.

| # | Hướng | Chi phí | Cổng trên dev291 (trước khi tốn lượt public) | Hạn chót bắt đầu |
|---|---|---|---|---|
| A1 | **Quét decode ASR**: beam 5 → 8/10, length penalty. Chỉ eval, không train | < 1h GPU | Lỗi thực thể và WER cùng giảm; max giây/mẫu e2e vẫn ≤ 28s (hiện 22.8s) | 09/11 |
| A2 | **Fine-tune ASR nhân mẫu giọng Trung/Nam**: công thức 7244, oversample nhóm Đà Nẵng/Huế | ~5h | WER từng giọng: Đà Nẵng giảm, Hà Nội không tăng; lỗi thực thể giảm | 10/11 |
| A3 | **Fine-tune từ Whisper-large-v3**: công thức 7244, cùng cỡ 1.55B. Sửa tên tiếng Anh (Priya Sharma → visa sama) | ~6h | Như A2. Kiểm trước là trọng số v3 đã có offline trên Datastore | 11/11, chỉ sau A1/A2 |
| A4 | **Dữ liệu lọc của Duy làm CE trên nền opd14**, 2 seed. Chỉ khi S4f thắng cả 453 và 291 | ~10h/seed | Thắng 453 **và** 291 | 11/11 |
| A5 | **Quy ước call đọc**: tham số tuỳ chọn, query, call đọc thừa/thiếu. Chiếm 34% lỗi trong audit vòng 2. Làm phân tích CPU trước | CPU | Ước trần **chỉ trên trace held-out** (wise_9730 in-sample với dev291), greedy, không dùng số 4.46/100 (in-sample, T 0.7). Không viết luật nếu trần < 1 điểm | 10/11 |

Lưu ý cho A5:
- S4 của Duy cho thấy học "bỏ tham số tuỳ chọn" làm tụt dev291.
- Luật hỏi lại (#238) cũng từng thua.
- Chỉ làm snap tất định khi ước trần held-out đủ lớn và tách theo từng tool.

Các ASR thắng (A1–A3) ghép với nhau rồi chạy **một** public trên opd14. Không tốn lượt nộp cho từng thay đổi nhỏ.

### Không làm trước 16/11

- OPD vòng 3+: vòng 2 đã thua ở 7 seed.
- Rescore N-best (#359).
- Đổi model nền hay kiến trúc (`<plan>`, router).
- Speech-LLM, ROVER hai ASR.
- Dữ liệu giọng ngoài: license NC/ND.

`outputs/hpc/scripts/opd3_resume.sh` chỉ chạy khi người dùng yêu cầu.

### Docker cuối: bắt buộc, đặt lịch cố định

- Image hiện có là `lifemate:soup5-6381` (63.81), **chưa** phải bản chính. Cách build: handoff 03/11 §5.
  - Build offline: `--build-context models=... wheels=...`.
  - Script `outputs/hpc/scripts/tools/docker_soup5.sh` và `docker_smoke.sh`.
- **14/11:** chốt bản chính (public cao nhất). Tải trọng số từ HPC về `E:\AI-Cache\lifemate-models\<tag>`.
  - Chép đúng đường dẫn cần dùng; không đụng `runs/wise_8576`.
  - Cấu hình inference lấy từ `outputs/public/<bản>/llm.json` và `asr.json`, gồm mọi snap/decode mới.
- **15/11:** build image, chạy `docker_smoke.sh` và `model_audit`. Kiểm tổng tham số < 6B, max giây/mẫu ≤ 30.
- **16/11:** nộp. Sau 14/11 không mở thí nghiệm mới.
- Máy local 32GB RAM: build Docker làm RAM tụt. Tắt các thứ khác và tắt Docker khi xong.

Commit kết thúc bằng `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Mô tả PR kết thúc bằng `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.
