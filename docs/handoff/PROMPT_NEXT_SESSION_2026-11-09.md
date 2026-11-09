# Prompt cho session tiếp theo (09/11/2026 00:20, thay bản 08/11)

Dán khối dưới vào session mới. Bản `PROMPT_NEXT_SESSION_2026-11-08.md` đã cũ, đừng làm theo nó.

---

Tiếp tục dự án LifeMate (Zalo AI Challenge 2026) ở `E:\LifeMate`. Trả lời tiếng Việt, ngắn, tiết kiệm token.

**Đọc trước, theo thứ tự:**
1. `AGENTS.md`
2. `docs/STATE.md`
3. File này, đọc hết.
4. `docs/handoff/SESSION_HANDOFF_2026-11-03.md`: mục 1, rồi các dòng nhật ký 06–08/11 ở cuối.
5. Trước mọi thao tác HPC: `.agents/skills/run-uit-hpc/SKILL.md` + `references/uit-policy.md`.

## 1. Trạng thái 09/11 00:00

- **Bản nộp chính: OPD vòng 1, 7 seed, public 66.33.** Trọng số `runs/wise_9730/merged`, chỉ đọc.
- **Gốc cho thí nghiệm mới: opd14**, người dùng chọn 08/11.
  - Trọng số `runs/wise_11353/merged`, chỉ đọc, public 66.10.
  - Soup 14 adapter: 9334, 9335, 9725–9729 (vòng 1) và 9908, 9909, 10745–10749 (vòng 2).
- **Luật so sánh:**
  - Thay đổi đặt trên opd14 thì so với 66.10.
  - Chỉ thành bản chính khi public > 66.33.
  - Người dùng giữ luật "public cao nhất là bản chính".
- **Server:** tôi không có job nào. Hàng chờ nộp trống.
- **S4f của Duy (#368):**
  - Train 11880 và 11881 xong lúc 00:00.
  - Soup 11882 đang chờ vì node partition small "DOWN/DRAINED". Sau đó mới chạy e2e 11883 (453) và 11884 (291).
- **Partition small bị drain** thì chạy soup/public trên normal, như đã làm ngày 06/11.

## 2. Kết luận nghiên cứu 09/11: đọc trước khi chọn hướng

**80 điểm không đạt được trước 16/11. Mục tiêu thực tế là 67–70.** Căn cứ ở dưới.

Số liệu và script nằm ở `outputs/analysis/20261109/`, local và không đưa lên git:
- Các file `partial.py`, `hashmis.py`, `conv.py`, `extrawrite.py`, `argdiff_examples.py`.
- Thư mục `fold/` chứa eval, predictions và journal của 9121, 8656_gate, 11548 trên tập 453.

### 2.1. Điểm mất trên tập 453

Tập 453 là fold app hold-out. Model học sinh B-fold được 62.38 trên tập này và 63.21 trên public, nên tập 453 gần với public.

| Nhóm lỗi | Học sinh 9121 (62.38) | Thầy 27B 8656 (75.05) |
|---|---|---|
| Sai state (hash lệch): tổng | 20.75 điểm (98 mẫu) | 11.48 (54 mẫu) |
| … gold không ghi (gold hỏi lại) mà model vẫn ghi | 34 mẫu | 23 mẫu, **22/23 là gold hỏi** |
| … gold ghi mà model hỏi hoặc dừng | 20 | 8 |
| … ghi sai tham số, sai tool, thiếu hoặc thừa write | 44 | 23 |
| Đúng state nhưng F1 < 1 (lệch call đọc, văn bản tự do) | 12.67 điểm (108 mẫu) | **11.26** (105 mẫu) |
| Gold rỗng mà model làm / model rỗng mà gold có | 2.87 + 1.32 | 1.77 + 0.44 |

### 2.2. Vì sao không có đường lên 80

- **Hỏi lại hay làm luôn:** mất khoảng 9 điểm. Đây là quyết định ngữ nghĩa, và thầy 27B cũng sai.
  - Luật hỏi lại đã thử ở #238: luật dựa trên id/giá trị có trong lời nói thì TP 6, làm hại 156.
- **Nhóm "đúng state, lệch call":** thầy cũng mất 11.3 điểm.
  - Phần lớn là quy ước gold không nhất quán. Tham số tuỳ chọn có mặt khoảng 50%, ví dụ `phone.call` contact_id 47% / phone_number 53%, `maps.get_route.mode` 38%, `calendar.create_event.end` 69%.
  - Chuẩn hoá văn bản tự do (bỏ "X ơi,", cắt ở dấu ":") chỉ được +0.1–0.15. Trần nếu mọi trường fuzzy khớp là +4 (#238).
- **Thầy 27B chỉ được 75.05 trên 453.** Học sinh chưng cất khó vượt thầy.
  - Ước tính thầy được khoảng 75 trên public.
  - Đây chỉ là ước tính: so hai model train trên tập khác nhau, và public có khoảng 28% tool chưa thấy ở train nên khó hơn.
- **ASR mất khoảng 7.5 điểm trên dev291.**
  - Probe 11117 đã thử b10, đổi tốc độ, lấy mẫu: **không cấu hình giải mã nào hơn b5**.
  - Rescore bằng LM thua (#359). ASR all, soup ASR, FLEURS+TTS đều không hơn 7244.
- **Nhiễu public:** sai số ghép cặp khoảng 1.4 điểm, nên Δ < 2.5 điểm là nhiễu.
  - Bản 2 seed không phát hiện được mức +0.5–1 (vòng 2: 2 seed +0.97 → 7 seed −1.08).
  - Thay đổi train phải chạy thẳng **7 seed**, hoặc không chạy.
- **Luật thi đã rõ:** R1 cho phép dữ liệu tổng hợp sinh bằng dịch vụ/model khác trong lúc phát triển. Hướng FTD của Duy hợp lệ theo luật thi; kiểm ToS của nhà cung cấp là việc của Duy.
- **Phát hiện mới:**
  - OPD vòng 1 và 2 đều do **thầy fold 8656** chấm. Thầy này chỉ học 801 mẫu, nên trên 744 mẫu còn lại nó ở mức "chưa thấy".
  - Thầy học đủ 1545 mẫu (`runs/planner_teacherall1545_train/adapter`, job 9905, 87.77 trên mẫu đã học) **chưa từng được dùng trong một lần train hoàn chỉnh**.
  - Vòng 3 bị huỷ có dùng thầy này, nhưng trên học sinh vòng 2 kèm 1086 biến thể app (13h/seed).
  - Rủi ro: thầy in-sample nên phân phối gần gold, mức tăng có thể nhỏ. Đây là cược chưa thử, không phải đòn bẩy chính.

### 2.3. Thay đổi so với kế hoạch 08/11 (PR #381)

- **Bỏ A1** (quét decode ASR): probe 11117 đã đo, không hơn b5.
- **Bỏ A5** (luật call đọc): đo được chỉ +0.1, tham số lệch kiểu ~50%.
- Câu hỏi luật thi đã đóng (R1).
- **Thêm hai cược train T1 và T2.** T2 **không phải** "OPD vòng 3+": khác thầy, khác học sinh, không có biến thể.

## 3. Kế hoạch 09–16/11

> **Điều chỉnh 09/11 08:00. Đọc khối này trước bảng bên dưới; chỗ nào mâu thuẫn thì theo khối này.**
>
> **Mục tiêu: 67–69. Không có đường lên 80 trước 16/11.**
> - Cần thêm +13.7 điểm.
> - Thầy 27B chỉ được 75.05 trên 453. Oracle 7 run trên 453 là 81.7.
> - Public đứng yên 4 ngày.
> - Mỗi cược còn lại ≤ +1 điểm, dưới ngưỡng nhiễu 2.5.
>
> **Job đã nộp, nối nhau trong 1 slot:**
> - T1: train 11999 → 12003 → soup C1 12004 → public 12005.
> - T2 (`LANES=1 DEP=afterany:12005`): rollout 12008 → dump 12009 → train 12010–12016 → C2 12017/12018, C3 12019/12020.
> - Scheduler ước tính 11999 chạy lúc **18:57 09/11** (node đang bị giữ, Duy chạy 2 job). Large phải tới 12/11.
> - Thời lượng đã đo: rollout 1545 ~2h (10511), dump NF4 ~2–2.5h, train ~7h/seed.
>
> **Cắt T2 lúc 13/11 06:00.**
> - Seed chưa xong thì `scancel`, rồi nộp lại soup C2/C3 chỉ với các seed đã xong.
> - Đây là nguyên liệu soup, không phải phép kiểm công thức 7 seed.
> - Với 1 slot thì kịp khoảng 5 seed.
>
> **Có thêm slot** (Duy nhường sau khi S6 có kết quả, khoảng 19:00 09/11):
> - Dùng `scontrol update jobid=<id> dependency=…` để T1 chạy 2 luồng và rollout T2 chạy ngay.
> - Thêm **C1b** = opd7 + 7 bf16 (14 LoRA, chỉ vòng 1, đúng luật bộ cuối) → public.
> - Thêm A2.
>
> **A2:** chỉ chạy khi có ≥ 2 slot.
> - Trần nhỏ: giọng vùng miền chỉ chiếm ~23% phần điểm ASR làm mất.
> - Cross-fit có giọng Huế/Đà Nẵng/TP.HCM nên nhân mẫu được.
>
> **Bỏ A3.**
>
> **D loại.** S4f không thắng cả hai tập:
> - 453: 64.35 (+1.97 so 9121).
> - dev291: 60.42 (−2.46 so 9114).
> - Chỉ xem lại nếu S6 (11989–11993) thắng cả 453 và 291.
>
> **Docker (người dùng đã duyệt 09/11):** build và nộp lần 1 bản an toàn 66.33 (`wise_9730`) **từ 11/11**.
> - Build ở local, không tốn slot.
> - Lần 2 dành cho bản public cao nhất nếu vượt 66.33.
>
> Người dùng cũng đã duyệt xin Duy slot (comment #368, 09/11).

Giới hạn 3 job cùng lúc, chung với Duy; job MIG small cũng tính. Mỗi lần nộp ghi job ID vào issue.

| # | Việc | Slot-giờ | Cổng | Bắt đầu trước |
|---|---|---|---|---|
| **T1** | **bf16 OPD vòng 1 lên 7 seed.** Xem chi tiết dưới bảng | ~35 | public C1 so 66.10; > 66.33 thì thành bản chính | **09/11** |
| **T2** | **OPD với thầy học đủ 1545, trên học sinh opd14.** Xem chi tiết dưới bảng | ~58 | public C2 và C3 | rollout 09–10/11, train ≤ **11/11** |
| A2 | **Fine-tune ASR nhân mẫu giọng Trung/Nam**: công thức 7244, không dùng dev291 | ~5 | Trên dev291: WER Đà Nẵng giảm, Hà Nội không tăng, lỗi thực thể giảm. Qua thì chạy một public trên planner tốt nhất, so với public của chính planner đó | 10/11, chỉ khi còn slot |
| A3 | **Whisper-large-v3 fine-tune** (MIT, 2023, 1.55B). Kiểm trọng số tải offline được trước | ~6 | Như A2 | 11/11, chỉ khi còn slot |
| D | **Dữ liệu S4f của Duy** | — | Chỉ khi S4f thắng **cả** 453 và 291 | Hỏi Duy trên #368 |

**Chi tiết T1:**
- Chép `outputs/hpc/scripts/opd7.sh` thành `opdbf16x7.sh`.
- Đổi dump: `kd_9333` → `kd_9357`, `opd_9333` → `opd_9357`.
- Seed 20261029–20261102, chạy trên normal, `--time 10h`; mỗi seed mất ~7h.
- Gộp với 9358 và 9359 đã có, được 7 adapter bf16.
- **C1** = soup opd14 (14 adapter) + 7 bf16, tổng 21 adapter.

**Chi tiết T2:**
- Chép `opd3.sh` thành `opdft.sh`. Bỏ SYNTH/biến thể.
- Rollout opd14 (`wise_11353`) trên 1545 mẫu train, **1 rollout/mẫu**. Khoảng 1600 record nên train ~7h/seed; 2 rollout/mẫu sẽ thành ~13h.
- Dump NF4 với `TEACHER=runs/planner_teacherall1545_train/adapter`, `TEACHER_CONFIG=configs/llm-qwen38-27b-think0.json`.
- B + KD (cờ `B` của opd7.sh), 7 seed.
- **C2** = opd14 + 7 T2. **C3** = opd14 + T1 + T2, tổng 28 adapter.

**Nếu S4f qua (mục D):** chỉ trộn dữ liệu Duy vào T2 dưới dạng CE khi T2 chưa bắt đầu train và Duy đồng ý. Không mở nhánh 7 seed riêng.

**Ngân sách slot:** tổng khoảng 100–110 slot-giờ, cộng các lần public mỗi lần ~2h.
- Có 3 slot thì làm hết.
- Có 2 slot thì làm T1 + T2, bỏ A3, A2 làm nếu kịp.
- **Có 1 slot (Duy giữ 2) thì chỉ làm T1.**

**Thứ tự nộp public** (5 lượt/ngày):
- C1 khi T1 xong (khoảng 10/11).
- C2 và C3 khi T2 xong (khoảng 12/11).
- Bản ASR thắng ghép với planner tốt nhất (12–13/11).

**Chọn bản cuối:**
- Bản có public cao nhất trong {66.33, C1, C2, C3, biến thể ASR}.
- Nhắc người dùng rằng chênh < 2.5 điểm là nhiễu.

**Không làm:**
- OPD trên học sinh vòng 2 (`opd3_resume.sh`): đã có T2 thay. Chỉ chạy nếu người dùng yêu cầu.
- Sinh dữ liệu từ catalog hoặc input public: AGENTS.md cấm.
- Luật call đọc, luật hỏi lại hay kiểm grounding, chuẩn hoá văn bản tự do: đã đo, thua hoặc ≈ 0.
- Quét decode ASR (đã đo ở 11117), rescore N-best (#359).
- Đổi model nền: không có model < 5B mới hơn Qwen3.5-4B phát hành trước 26/10.
- Đổi kiến trúc, speech-LLM, dữ liệu giọng ngoài có license NC/ND.
- Chạy public 2 seed để sàng lọc thay đổi train.
- Chạy thầy 27B trên public để chẩn đoán: không cần, và bài nộp không phải SLM thì trái luật "mọi bài nộp là SLM".

**Docker:** BTC cho nộp 2 lần, chỉ xét lần cuối.
- **12/11:** đề nghị người dùng nộp sớm một bản an toàn từ bản chính hiện tại. Người dùng quyết định.
- **13/11:** chốt bản chính. Tải trọng số (~8GB qua `ssh 'cat …'`, chép đúng đường dẫn, không đụng `runs/wise_8576`) về `E:\AI-Cache\lifemate-models\<tag>`. Cấu hình lấy từ `outputs/public/<bản>/llm.json` và `asr.json`.
- **14/11:** build image theo handoff 03/11 §5 (`docker_soup5.sh` để tham khảo), rồi chạy `docker_smoke.sh` và `model_audit`. Kiểm tổng tham số < 6B, LLM < 5B, ≤ 30s/mẫu.
- **15/11:** dự phòng sửa lỗi. **16/11:** nộp trước 23:59.
- **Sau 13/11 12:00 không mở thí nghiệm mới.**
- Máy local 32GB RAM: tắt các thứ khác khi build, tắt Docker khi xong.

## 4. Việc đầu tiên khi mở session

> **Từ 09/11 08:00:** T1 và T2 đã nộp (xem khối điều chỉnh ở §3), nên bỏ qua bước 3 và 4 bên dưới. Đầu session làm 3 việc:
> - Chạy `squeue`/`sacct` để xem tiến độ chuỗi 11999 → 12020.
> - Hỏi người dùng Duy có nhường slot không.
> - Kiểm mốc cắt T2.

1. `squeue`, `sacct` 11882–11884. Đọc kết luận S4f của Duy ở #368. Đếm slot còn trống. Kiểm small có bị drain không.
2. Mở issue task mới cho T1/T2 (hoặc ghi vào #249) và cho A2/A3 (issue ASR mới, vì #359 đã đóng).
3. Làm T1 ngay: viết `opdbf16x7.sh` → plan.json → `check_plan.py` → `sbatch --test-only` → submit.
4. Viết `opdft.sh` (T2) và nộp rollout khi có slot.
5. Mỗi kết quả cập nhật README, handoff, STATE và issue qua PR tự merge.

## 5. Lệnh hay dùng

- SSH: `timeout 90 /c/Windows/System32/OpenSSH/ssh.exe -o BatchMode=yes hangdv@hpc.uit.edu.vn 'bash -lc "squeue -u hangdv"'`.
  - Lệnh Slurm cần `bash -lc`.
  - Không lồng `"` trong `bash -lc "…"`; tách thành nhiều lệnh ssh.
  - scp hay lỗi; tải lên bằng `ssh 'cat > f' < local`.
- Datastore ở `/datastore/hangdv/lifemate`. Cây code có job chạy: `lifemate305`, `lifemate337`.
- Trình tự HPC: `check_plan.py` → `--test-only` → submit. Tên job `DungNguyen2203_<issue>_<việc>`. Dùng dependency Slurm, không dùng helper chạy nền ở local.
- Đóng gói public: `bash outputs/hpc/scripts/tools/package_public.sh <job> <tên> <predictions gốc>`. Sau đó viết `.describe.md`, báo số lỗi step-cap, không gán lại nhãn lỗi.

## 6. Luật thường trực

- Tự làm, tự merge PR sau khi test qua, rồi báo lại.
- Mỗi kết quả cập nhật README, handoff và issue. Sự thật đã chốt ghi vào STATE.
- Mọi bài nộp chọn loại SLM, kèm `.describe.md`, rồi nhắc người dùng nộp.
- Job nặng chạy đôi: normal (NF4) và large (bf16).
- Bộ cuối chỉ gồm những thay đổi đã làm tăng public.

**Cấm:**
- Đọc `*_environment/`.
- Dùng nhãn hoặc input public để train hay tune.
- `git add .`, force-add, force-push, push nhánh backup.
- Huỷ job hoặc xoá thư mục của người khác: Duy, Dũng Trương, HongVinh.
- Xoá các mục sau:
  - Model đã chọn: `wise_9730`, `wise_11353`, `wise_9275`, `wise_9910`, `asr_ft_7244`.
  - Adapter trong soup và các adapter 9358/9359.
  - Input OPD: `opd_9333`, `kd_9333`, `opd_9357`, `kd_9357`, `opd_opd2`, `kd_opd2`, `opd_opd3`, `kd_opd3`, `planner_teacherall1545_train`.
- Đọc code của người khác.
- Tính toán trên login node.

Commit kết thúc bằng `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Mô tả PR kết thúc bằng `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.
