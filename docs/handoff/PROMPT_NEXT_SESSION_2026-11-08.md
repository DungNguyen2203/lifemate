# Prompt cho session tiếp theo (viết 08/11/2026 18:10)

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
3. Nếu không qua: hỏi người dùng hướng tiếp. Các lựa chọn: `opd3_resume.sh`, hoặc chuẩn bị Docker cuối từ `wise_9730`.

Commit kết thúc bằng `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Mô tả PR kết thúc bằng `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.
