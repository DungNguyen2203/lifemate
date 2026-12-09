# Session handoff 03/11/2026 (tối): soup5 63.81, chưng cất thầy 27B, biến thể công thức, Docker soup5

> Viết cuối session của DungNguyen2203 (Claude). Session sau đọc theo thứ tự: `AGENTS.md` → `docs/STATE.md` → file này →
> README mục "Tiến độ thí nghiệm" (bảng "Đang chạy") → khi cần: `docs/decision-map.md` mục 8d, `docs/competition-lessons.md`.
> Handoff cũ `SESSION_HANDOFF_2026-10-30.md` chỉ còn là lịch sử.

## 1. Trạng thái chốt

- **Bản nộp chính (05/11): OPD 7 seed, public 66.33** (SLM). File `outputs/public/submission_v5_t4_opd7.jsonl` + `.describe.md`; trọng số `runs/wise_9730/merged` (chỉ đọc, không xoá). **Gốc cho thí nghiệm từ 08/11: opd14** (soup 14 LoRA, public 66.10, `runs/wise_11353/merged`, chỉ đọc, không xoá). Docker hiện có: soup5 63.81.
  Công thức: Qwen3.5-4B + soup 5 LoRA think0 + augfix (8005, 8320, 8575, 8716, 8717; merge lại ở `runs/wise_9275/merged`),
  prompt v3, think0 (≤ 64 token ở bước 0), value snaps date/minutes/free_text/email, ASR PhoWhisper-large 7244 beam 5.
  Cấu hình inference = `runs/public_8577/llm.json` (= `configs/container/llm.json` trừ `repo`).
- **Mọi bài nộp phải chọn loại SLM** trên portal (chỉ SLM được xếp hạng; bản đồ 8d).
- Luật chọn: public chênh < 2 điểm = hoà; hoà thì giữ bản trung bình nhiều seed hơn (ổn định cho private, app lạ).
- Top 1 public 96.51 (SLM), 3 đội > 90; không rõ có hợp lệ ở vòng private (BTC kiểm lại bằng Docker).

## 2. Điểm public đã có (đủ, theo thời gian)

49.22 B0 · 50.93 +ASR large · 53.66 final v1 · 61.89 Qwen3.5 · 62.14 think0 · 61.46 think mọi bước · 60.44 v4 · 61.87 v5 A ·
63.21 v5 B (2 seed) · 60.94 think0 + ASR all · 62.25 DPO r2 · 63.09 B + ASR all · 63.69 soup3 · **63.81 soup5** · 63.02 RFT 1545 · 04/11: **64.43 OPD** · 64.31 soup7 · 64.27 soupmix7 · 63.25 RFT+KD (đều hoà, giữ soup5) · 62.99 B 3 epoch · 05/11: 62.35 rank64 · **66.33 OPD 7 seed**.

## 3. Đã kết luận (đừng làm lại)

| Hướng | Kết quả | Issue |
|---|---|---|
| DPO r2 on-policy | 62.25 < 63.21 | #239 |
| RFT vết 27B (1545, 2 seed) | 63.02 (= B); fold 453 +1.75 không sang public | #249 |
| ASR all / soup ASR / ASR + TTS + FLEURS | 63.09 hoà / kém 7244 / dev291 hoà | #263 |
| Luật hỏi lại, chép văn bản tự do (T1-b/T1-c), ask_cf | mô phỏng thua / hoà, cổng chặn | #238 (đóng) |
| N-best ASR | đã thử #24 (3/600 clip khác chữ); huỷ 9537 | #24 |
| G13 chuẩn hoá Unicode/dấu | 0/369 lệch tham số do dấu | STATE §5 |
| Thêm seed cùng công thức | 2→63.21, 3→63.69, 5→63.81; khớp trần ~64.2 (DiWA 1/M). Dừng ở 7 seed trừ khi soup7 ≥ 64.8 | #237 |

Chẩn đoán: thầy Qwen3.8-27B (LoRA fold, bf16) **75.05** trên 453 vs học sinh 62.38 → lấy lại 45% điểm mất; oracle 79.36.
ASR làm mất 7.5 điểm (dev291 gold 72.3 vs 64.8). Seed lệch tới 7.7 điểm trên 453.

## 4. Job đang chạy / chờ (03/11 18:30; giờ là ước tính, mỗi lúc 3 job)

| Hướng | Job | File nộp khoảng | So với |
|---|---|---|---|
| Soup 7 seed (thêm seed 5, 6: 9291 ✔, 9292 ✔) | 9293 → 9294 | 03/11 ~21:40 | soup5 63.81 |
| RFT + KD 27B NF4 (dump 9319/9320 ✔, train 9321 ✔) | 9322 → 9323 → 9324 | 03/11 ~22:00 | RFT 63.02 |
| Soup trộn: soup5 + RFT 8700/8701 (7 adapter) | 9518 → 9519 | 03/11 ~22:30 | soup5 |
| On-policy (GKD): rollout 9331/9332 → dump NF4 9333 → 9334/9335 → soup 9336 | 9337 | 04/11 ~09:00 | B 63.21 |
| V1 rank 64 | 9521, 9522 → 9523 → 9524 | 04/11 ~05:00 | B 63.21 |
| V2 3 epoch | 9525, 9526 → 9527 → 9528 | 04/11 ~12:00 | B 63.21 |
| V3 che tên tool 0.4 | 9529, 9530 → 9531 → 9532 | 04/11 ~15:30 | B 63.21 |
| V4 prompt v6 (inference v6) | 9533, 9534 → 9535 → 9536 | 04/11 ~18:30 | B 63.21 |
| Large, thầy bf16 (chờ slice 3g.71gb, nhóm khác giữ) | absorb 9353 → 9354/9355/public 9356; OPD bf16 9357 → 9358/9359 → 9360 → 9361 | chưa xác định | NF4 bản cùng loại |

Cây code HPC: `lifemate275` (seed, soup), `lifemate305` (KD/OPD NF4, biến thể), `lifemate300` (OPD bf16), `lifemate315` (main mới nhất).
Mỗi `public_<job>` xong: đóng gói bằng `bash outputs/hpc/scripts/tools/package_public.sh <job> <tên> [predictions mốc]`
(tải về `outputs/public/<tên>/`, validate, thời gian, số dòng khác), viết `.describe.md` (mẫu: các file `outputs/public/*.describe.md`),
giao người dùng nộp (nhắc chọn **SLM**), rồi ghi điểm vào README + STATE + issue; xoá `runs/wise_<soup>/merged` khi không chọn.

**Bước sau khi có điểm:**
1. Soup trộn (9519) hơn soup5 → trộn thêm adapter KD / on-policy / V1–V4 tốt vào một soup lớn (wise_ft, tree lifemate275) → public.
2. (Người dùng 04/11, thay luật cũ ≥ 65.81) Bản public nào **cao nhất** → bản chính. Docker chỉ build lại **ngày cuối** cho bản chính lúc đó.
3. Không có bản nào hơn → chốt soup5 (hoặc soup7/soupmix nếu cao hơn và nhiều seed hơn), dồn sức Docker.

## 5. Docker

- Image `lifemate:soup5-6381` (local, Docker Desktop ở `E:\Tools\Docker`, dữ liệu `E:\DockerData`): soup5 + ASR 7244; model_audit
  5,815,443,456 tham số; sha256 LLM `630e3382…`, ASR `3f991b5a…` khớp HPC. Smoke offline CPU 2 mẫu OK (ASR trùng HPC; CPU không chạy fla).
- Build offline (PR #314): `docker build --build-context models=E:/AI-Cache/lifemate-models/soup5 --build-context wheels=E:/AI-Cache/lifemate-wheels -t lifemate:<tag> .`
  (`hpc/docker_wheels.sh` tạo wheel trên HPC; mạng UIT hỏng TLS tới PyPI). Script: `outputs/hpc/scripts/tools/docker_soup5.sh`, `docker_smoke.sh`.
- Tải trọng số về máy: `outputs/hpc/scripts/tools/fetch_chunks.sh <remote> <local>` (khúc 256 MiB, đọc 1 MiB/lần; chỉ chạy **một** tiến trình,
  nhiều tiến trình cùng đọc NFS làm treo).
- Đã dọn 03/11: build cache 20.9GB, image tạm. **Chưa thu nhỏ** `E:\DockerData\wsl\disk\docker_data.vhdx` (104GB, cần Admin):
  người dùng chạy diskpart `compact vdisk` (lệnh trong câu trả lời cuối session). Docker Desktop đang tắt.
- Còn thiếu: đo thời gian trên GPU ≥ 16 GB (chưa có máy); `E:\AI-Cache\lifemate-models\B` (11GB, bản cũ) có thể xoá nếu người dùng đồng ý.
- Máy local 32GB RAM: build/chạy Docker làm RAM tụt < 2GB; bật monitor tự `drop_caches` của WSL (xem lịch sử) hoặc tắt Docker khi xong.

## 6. Quy tắc làm việc (nhắc lại)

- Người dùng cho toàn quyền: tự merge PR khi test qua (`.venv/Scripts/python.exe -X utf8 -m unittest discover -s tests`, hiện 464 OK),
  mỗi kết quả cập nhật README "Tiến độ thí nghiệm" + STATE (khi đổi sự thật) + issue; đóng issue khi xong (AGENTS.md mới).
- HPC: đọc `.agents/skills/run-uit-hpc/SKILL.md` + `references/uit-policy.md`; `check_plan.py` → `sbatch --test-only` → nộp.
  **QOS thật: small 4 CPU/job, normal 8, large 16** (bảng policy ghi 12 cho small là sai). Nhóm 3 job chạy cùng lúc, ≤ 50 job xếp hàng.
  SSH `/c/Windows/System32/OpenSSH/ssh.exe -o BatchMode=yes hangdv@hpc.uit.edu.vn 'bash -lc "..."'`; script dài: `'bash -l -s' < file`.
  Watcher: `bash outputs/watch/watch.sh` chạy nền (run_in_background), bật lại sau mỗi lần nó thoát.
- Cấm: đọc `*_environment/`, dùng nhãn/đầu vào public để train hay chỉnh, gold train lúc inference, `git add .`, force-push, đẩy nhánh
  backup, huỷ job người khác, xoá thư mục nhóm khác (`models/hf`, `envs/`, …). Datastore ~260G cả tài khoản: dọn `merged/` không dùng.
- Trả lời người dùng bằng tiếng Việt, ngắn.

## 7. Kiểm thước đo (việc 1, xong 03/11 tối; script `outputs/hpc/scripts/tools/proxy_audit.py`)

Ghép 39 lần chạy offline với 8 công thức có điểm public (lần ngược run → soup → adapter → tham số train):

| Thay đổi | f291 (fold, ASR 6462) | 453 | dev291 | Public |
|---|---|---|---|---|
| Qwen3 → Qwen3.5 | +3.0 (52.32 → 55.29) | — | — | **+8.2** (53.66 → 61.89) |
| + think0 | **+4.6** (59.92) | +0.5 (57.56) | — | +0.25 (62.14) |
| think mọi bước | **+5.3** (60.63) | — | — | −0.4 (61.46) |
| + augfix (1 seed) | −0.1 (59.79) | **+3.7** (61.30; seed 2 59.27) | — | **−1.7** (60.44) |
| LLM 6769 | — | — | **+5.7** (63.52) | −0.8 (48.44) |
| RFT 27B (soup 2) | 61.92 | **+1.75** (64.13) | — | −0.2 (63.02) |

**Kết luận:** không thước đo offline nào đoán được thay đổi < ~4 điểm. f291 thổi phồng mọi thay đổi về "nghĩ"; 453 thổi phồng
thay đổi dính seed (augfix); dev291 không dự đoán gì. Chỉ thay đổi rất lớn (đổi model nền) cùng chiều trên mọi thước đo.
**Luật chọn mới:** offline chỉ để lọc (bỏ hướng thua rõ trên cả 453 và f291, đo trên soup 2 seed); chọn bản nộp chỉ bằng public,
chênh < 2 coi là hoà; thay đổi lớn phải đo trần trước (≥ 3 điểm mới làm).

## 8. Việc 4 (người dùng đồng ý 03/11): dữ liệu app tổng hợp có thầy 27B gán nhãn — ĐANG CHẠY (#325)

**Đã làm (04/11 00:45):** `training/synth_apps.py` + `hpc/synth_apps.sbatch` (PR #326, #330). Thu hẹp so với thiết kế dưới: chỉ đổi tên
app/tool/tham số + viết lại mô tả (không đổi kiểu id, gộp/tách hay thêm tham số, vì phải sửa state/kết quả SDK, AGENTS.md cấm). `SynthEnv`
ánh xạ ngược lời gọi về tool gốc → nhãn kiểm bằng SDK train thật. Pilot **9566**: thầy giải đúng 155/200 = 77.5% (gate 80% trượt); lời nói
viết lại lệch nghĩa và trên fold train thầy có thể nhớ gold nên bộ lọc không chặn → chạy đủ **9666** (`KEEP_WORDS=1 PILOT=0`, cây
`lifemate330`, 14h) với lời nói gốc. V2–V4 (#237) giữ hold tới khi 9666 chạy (`outputs/watch/release_v.sh`). Tiếp: train B + `kept.jsonl`
(`--extra-records runs/synthapps_9666/kept.jsonl --extra-catalog runs/synthapps_9666/catalog.json`, rationales gộp), 2 seed → soup → public.

Thiết kế gốc:

Mục tiêu: 65% mẫu public dùng app không có trong train; học sinh yếu nhất ở tool lạ (fold 291: ở bước gold hỏi lại, ghi luôn 12/21).
Thiết kế đề xuất (4–5 ngày; đọc trước #209 L4 pilot 62% qua kiểm, `training/synth_data.py`, `generate_synth.py`, `reskin.py`, `augment.py`):
1. **App mới từ app train, biến đổi sâu** (không dùng catalog public — quy định nhóm cấm): đổi tên app/tool/tham số (đã có `rename_record`),
   **viết lại mô tả** bằng thầy, gộp/tách tham số, đổi kiểu id (`x-ref`), thêm tham số tuỳ chọn mới. State (`state.json`) đổi theo cùng ánh xạ
   → SDK train vẫn chạy được qua lớp ánh xạ ngược (gọi tool gốc), nên **nhãn kiểm bằng SDK thật**, không phải code tự viết như L4.
2. Câu nói: giữ transcript train (đổi tên thực thể theo ánh xạ) + thầy viết thêm biến thể; thầy 27B (bf16, `planner_8656_train`) giải trên
   app đã biến đổi, chỉ giữ episode có state hash bằng hash của chuỗi gold đã ánh xạ (kiểm chặt như RFT).
3. Train: công thức B + các record tổng hợp (`--extra-records/--extra-catalog` đã có), 2 seed → soup → public (so B 63.21 / soup5).
Cổng trước khi train đủ: pilot 200 record, tỉ lệ episode qua kiểm ≥ 80%, đo trần bằng thầy trên f291 (app lạ thật).

## 9. Hạn mức

Session 03/11 dừng ở ~98% hạn mức tuần của người dùng. Session sau: tiết kiệm token (đọc file theo đoạn, lệnh gọn).

## 10. 04/11 trưa: bản final OPD 7 seed

- Public 04/11 (mục 2): OPD 64.43, soup7 64.31, soupmix7 64.27, RFT+KD 63.25, tất cả hoà với soup5 (< 2) nên giữ soup5.
- **Final** (người dùng: "tăng OPD lên 7 seed, gom thử nghiệm có lợi"): chỉ OPD và soup có bằng chứng public, nên final là seed 3–7 của
  đúng công thức 9334/9335 (`outputs/hpc/scripts/opd7.sh`, cây `lifemate305`, 10h) **9725–9729** → soup 7 **9730** → public **9731**.
  Dump `kd_9333` không phụ thuộc seed (cả hai seed 1623 chuỗi OPD, fingerprint khớp). V3/V4 hold, `outputs/watch/release_v.sh` thả khi
  9725–9729 đã chạy. Rank-64 không soup chung được với rank 16.
- **Chẩn đoán** (comment #249 04/11): 34.7/37.6 điểm mất ở đợt mới (id ≥ 900). OPD hiện tại chỉ phủ 172 record đợt mới; thầy giải đúng
  thêm 419 record ngoài fold-train (285 đợt mới) → **OPD mở rộng độ phủ** là đòn bẩy tiếp theo, rồi thầy bf16 (large), nhóm C qua #320.
- **Sự cố 04/11:** 9523 (soup rank64) lỗi Datastore quota → nộp lại 9719/9720. Lượt dọn đầu liệt kê nhầm `wise_9275/merged`
  (**soup5, bản chính**); `rm` treo IO trên NFS và bị dừng trước khi tới nó, file nguyên vẹn (bản sao local `E:\AI-Cache\lifemate-models\soup5`).
  Dọn lại bằng nohup trên login node (`logs/cleanup_0411.log`), loại `wise_9275`. Tiến trình nền "killed" vẫn có thể còn chạy:
  kiểm `ps` trước khi bật vòng mới.
- **Người dùng quyết (04/11):** bản public cao nhất là bản chính (OPD 64.43 ngay bây giờ); Docker build lại ngày cuối. `wise_9336/merged`
  (OPD 2 seed) nằm trong lượt dọn: tạo lại bằng `wise_ft.sbatch` ADAPTERS 9334/9335 khi cần Docker (~1 phút).

## 11. 04/11 11:00: thầy 27B trên đủ 1545 (NF4, normal) + OPD vòng 2

- Đính chính: 8656 chỉ **train 5.8h** trên large (681 bước). Job 21h là cả pipeline. Ước "33h" là sai.
- bf16 27B không vừa normal (~54GB > 32GB). **9757** train NF4 QLoRA trên normal (60h limit, `adapter_epoch1` phòng hết giờ),
  ước 22–34h, **chưa từng đo**. Vào giờ đầu: xem probe (giờ/bước, VRAM), `dropped_long_chains`; ước > 55h thì huỷ, chạy 1 epoch.
- OPD vòng 2: 9758/9759 (rollout soup OPD-7 trên 1545) → 9760 (dump, cổng `gate_teacher_nf4.sh runs/e2e_9757_check runs/e2e_9318 5`)
  → 9761/9762 (14h) → 9763 → 9764. Script `outputs/hpc/scripts/teacher_all.sh`; OPD mở rộng `opdext.sh` (9733–9739).
- Huỷ 9353–9356 (KD offline bf16, không lợi trên public) và V3/V4 9529–9536 (nộp lại được bằng `variants.sh`).
- Dọn Datastore xong ~87GB (`logs/cleanup_0411b.log`). Riêng `wise_8576/merged/model.safetensors` còn kẹt `rm` (PID 244404, trạng thái D).
  `wise_9275/merged` (soup5) đặt **chỉ đọc**: `chmod u+w` trước khi muốn xoá.

## 12. 04/11 tối: ep3, synthfull, OPD + biến thể app

- **B 3 epoch** (9525/9526 → 9527 → 9528, `submission_v5_t2_ep3.jsonl`): public **62.99** vs B 2 epoch 63.21 → không lợi, giữ 2 epoch.
- **synthfull 9666** (10h46): 1544 biến thể app (giữ lời nói gốc), thầy 8656 NF4 giải 1086 → `runs/synthapps_9666/kept.jsonl`.
  Nộp **9841/9842** (công thức OPD 9334/9335 + `--extra-records kept.jsonl --extra-catalog catalog.json`, 14h) → 9843 → 9844
  (`outputs/hpc/scripts/synthopd.sh`), A/B ghép cặp với OPD 64.43.
- 9359 (OPD-bf16 seed 2) **hold** để job ngắn và OPD seed 4–7 chạy trước; thả khi 9729 đã chạy.

## 13. 04/11 22:00: OPD vòng 2 "hấp thụ toàn bộ thầy"

- Lý do OPD vòng 1 chỉ lấy ~1/10 khoảng cách thầy–trò: tín hiệu mới chỉ ở bước học sinh đi sai, thầy chỉ chấm trên record nó đã học
  (801 fold-train, 172 record đợt mới), học sinh 4B/LoRA r16, 1 vòng rollout từ soup5.
- **Vòng 2** (`outputs/hpc/scripts/opdmax.sh`, cây `lifemate337` = main e20b48f + teacher_all.sbatch): rollout wise_9730 (OPD-7) trên
  `runs/opd2_ids.json` (1220 = fold-train 801 ∪ opdext_ids 419) **9885/9886** + trên 1086 biến thể app thầy giải (`runs/opdsynth_ids.json`,
  `SYNTH=runs/synthapps_9666`, TRANSCRIPTS crossfit vì 9666 giữ lời nói gốc) **9887/9888** → dump 8656 NF4 trên normal **9889** (cổng
  9318 vs 8656_gate) → B + `--extra-catalog` + KD **9890/9891** (20h) → **9892** → public **9893**.
- PR #337: `opd_records.py --synthetic/--synthetic-runs` (journal theo id gốc, SynthEnv ghi tên gốc → đổi về tên biến thể, replay lời gọi
  gốc). Kiểm trên journal 9666: giữ 1535/1539, 0 lệch replay, prompt không còn tên tool gốc. `--extra-catalog` dùng được một mình.
- Thầy 1545 bf16 trên large: **9884** (`hpc/teacher_all.sbatch`, PR #338), large kín tới ~07/11 theo `--test-only` → vòng 3.
- Hold: 9841/9842 (synthopd) và 9359 (OPD bf16 s2) để vòng 2 lên trước; thả khi 9890/9891 đã chạy.
- rank64 (`submission_v5_t2_rank64.jsonl`): public **62.35** (05/11) → giữ rank 16.

## 14. 05/11: bản cuối = gom cải tiến đã tăng điểm

- Tăng điểm public: thêm seed vào soup (2→7: 63.21→64.31), OPD (64.43). Hoà/thua (loại): rank64, 3 epoch, RFT, KD offline, DPO, ASR all, soup trộn công thức.
- Bản cuối hiện tại: OPD 7 seed (9729 → 9730 → 9731) → `outputs/public/submission_v5_t4_opd7.jsonl` (sha 2d56c576…, 627 ok + 7 giới hạn bước, max 28.6s): **public 66.33** = bản chính. Vòng 2 (9911, cùng seed 9334/9335 nên so thẳng với 64.43) hoặc vòng 3 thắng thì thêm seed 3–7 của công thức đó (dump `runs/opd_opd2` + `runs/kd_opd2` không phụ thuộc seed, đừng xoá) → soup 7 → public.
- **Cặp job normal/large** (người dùng 04/11 22:10, PR #340, `outputs/hpc/scripts/opdtwin.sh`): job nặng nộp cả hai; bản large khi bắt đầu
  huỷ bản normal theo tên, bản normal xong thì huỷ bản large còn chờ. Thầy 1545: bf16 **9904** / NF4 **9905** → `runs/planner_teacherall1545_train`
  (`teacher_config.txt` ghi config). Dump vòng 2: bf16 **9906** / NF4 **9907** → `runs/{opd,kd}_opd2` → train **9908/9909**
  (`afterok:9907?afterok:9906`) → **9910** → public **9911**. 9884, 9889–9893 đã huỷ.
- **05/11 14:38:** dump NF4 9907 chết ở kiểm tra CLI (`--extra-catalog` đi một mình; #337 sửa `_load` nhưng sót parser) → PR #346 sửa, chép vào cây 337. Cổng NF4 đã qua (81.76 vs bf16 83.76, 94/100 cùng điểm), opd_records giữ 4555 episode (2139 biến thể). Nộp lại **10287** (`outputs/hpc/scripts/opd2_redump.sh`, cùng tên để 9906 vẫn huỷ được), 9908/9909 → `afterok:10287?afterok:9906`.
- **05/11 23:30:** thầy 1545 NF4 **9905** xong (19h; `runs/planner_teacherall1545_train`, config NF4; kiểm in-sample 87.77 trên 100 nf4check, không phải gate). bf16 9904 tự huỷ. Vòng 3 (`outputs/hpc/scripts/opd3.sh`): rollout soup 9910 trên 1545 (`runs/opd3_ids.json`) + biến thể **10511–10514** → dump NF4 thầy mới **10515** (không twin large: adapter học trên nền NF4) → train **10516/10517** → **10518** → public **10519**. 9841/9842 hold lại để vòng 3 lên trước (FIFO); thả khi 10516/10517 chạy. Vòng 2 thua 64.43 thì nộp lại vòng 3 với `STUDENT=9730`.
- **06/11:** h200node01 (small/large) draining từ 02:56 → soup vòng 2 chạy trên normal (10662, RUN_ID 9910) → public 10663 (RUN_ID 9911) → **v5_t4_opd2r public 65.40** (+0.97 so OPD 2 seed 64.43) → seed 3–7 vòng 2 10745–10749 → soup 10750 → public 10751 (`outputs/hpc/scripts/opd2x7.sh`); train vòng 3 10516/10517 hold, thả khi seed 3–5 chạy. Audit CPU #357 (`docs/planner-next-20261105/10-asr-postopd-audit.md`): trần ASR 7244 trên dev291 **+7.50**; hướng 3 vẫn gác; ứng viên ASR (quét decode, fine-tune nhân giọng Trung/Nam, Whisper-large-v3) chỉ chạy khi có slot thừa.
- **07/11:** public **v5_t4_opdbf16 65.37** (OPD vòng 1 thầy bf16, 2 seed; NF4 cùng 2 seed 64.43 → +0.94, hoà) → giữ thầy NF4. Main vẫn OPD 7 seed 66.33. #359: ASR repeat-city 10760 thua 7244 (WER 9.24/8.80%, thực thể 14.78/12.71%), bỏ; probe 11117 + public queue OFF 11118 (main wise_9730) đã nộp lại (`outputs/hpc/scripts/exp359b.sh`).
- **07/11 chiều:** public **v5_t4_opd7_queueoff 66.02** (main + QUEUE=0, 18/634 dòng khác; −0.31 so 66.33, hoà) → giữ queue ON, #348 không cần duyệt phần queue. Probe ASR 11117 (291 clip): không cấu hình giải mã nào hơn b5; oracle mọi giả thuyết lỗi thực thể 12.71% → 7.22%, vote 13.40% (#359). Sửa ghi chép 65.40 thành "hoà" (PR #366 F3).
- **07/11 16:36:** dọn Datastore ~24GB (`logs/cleanup_0711.log`): xoá `wise_9360/merged` (OPD bf16, hoà), `planner_7898/merged` (final v2 cũ, còn adapter), `checkpoint/` của ASR thua 10760/8662/7121 (giữ config/eval/log), 34 cây code cũ của mình (giữ 337/359 đang dùng và cây của Dũng Trương/Duy). Giữ nguyên HF cache 68GB (4B, thầy 27B, PhoWhisper, TTS của Duy), venv, `planner_9568`/`wise_9573` (của Duy, #320). `wise_9275`/`9910`/`9730` khoá ghi. Giết ~50 `du` treo do watcher (đã bỏ `du` khỏi `outputs/watch/watch.sh`). **`wise_8576/merged` là đường NFS treo** (rm PID 244404 kẹt trạng thái D từ 04/11): mọi lệnh duyệt cả `runs/` (du/find/tar/rsync) sẽ treo; build Docker 16/11 phải chép theo đường dẫn cụ thể. **18:15 đã rào lại:** rm kẹt ở `vfs_unlink` chờ khoá inode của `model.safetensors` (NFS client login01 lỗi, nhiều user khác cũng có tiến trình D); `chmod 000 runs/wise_8576` → du/find báo Permission denied rồi đi tiếp, không treo (du cả tài khoản 201.6GB, `runs` 55GB, 2.5 phút; `logs/fix8576_0711.log`). Giết các du/ls treo (killable). rm 244404 và sftp-server 2771760 không giết được (D không killable): chỉ admin gỡ hẳn. Nếu rm tự chạy tiếp, `wise_9275/merged` (có trong danh sách rm) đã khoá ghi nên an toàn.
- **08/11 05:00:** OPD vòng 2 đủ 7 seed (10745–10749 ✔, mỗi seed ~13h) → soup 10750 → public 10751 ✔: 631 ok + 3 lỗi (step-cap), p50/p95/max 8.6/16.2/25.8s, 231/634 dòng khác main → `outputs/public/submission_v5_t4_opd2x7.jsonl` (SHA256 `70be42c7…`), chờ điểm. Soup 14 adapter 11353 ✔ → public 11354 chạy. Rescore ASR 11262 chết (`Qwen/Qwen3.5-4B` offline không có refs/main → truyền đường dẫn snapshot) → nộp lại 11662. Vòng 3 10516/10517 chờ #368 (Duy nối dependency); vòng 4 11362–11370 xếp sau soup vòng 3 10518, huỷ nếu 10519 ≤ 65.40.
- **08/11 06:20:** public **v5_t4_opd2x7 65.25** (−1.08 so main 66.33, hoà; vòng 2: 2 seed +0.97 → 7 seed −1.08) → theo cây quyết định #249 huỷ vòng 3 (10516–10519) và vòng 4 (11362–11370). Rollout + dump vòng 3 (10511–10515, `runs/opd_opd3`, `runs/kd_opd3`) vẫn giữ: `outputs/hpc/scripts/opd3_resume.sh` chạy lại chỉ train → soup → public (~13h). Bộ cuối không lấy vòng 2. Còn chờ: soup 14 adapter 11354, rescore ASR 11662.
- **08/11 07:30:** public 11354 ✔ (soup 14 LoRA vòng 1 + vòng 2, `runs/wise_11353/merged`): 632 ok + 2 lỗi (1 step-cap public_0643, 1 PlannerError ask_missing_info sai tham số public_0194), p50/p95/max 8.8/15.7/22.8s, 155/634 dòng khác OPD7 → `outputs/public/submission_v5_t4_opd14.jsonl` (SHA256 `906291ad…`), chờ điểm. Rescore ASR 11662 ✔ (291 clip dev, chia đôi fit/test): so 1-best đang chạy, planner làm LM 37 → 36 lỗi tên riêng/số, WER −0.3 điểm, nhưng planner đã học chính các transcript này (in-sample); Qwen gốc (sạch) lệch hai chiều (19 → 20, 18 → 16) và thêm 4B tham số → **không dùng** (#359).
- **08/11:** public **v5_t4_opd14 66.10** (−0.23 so main 66.33, hoà; +0.85 so vòng 2 riêng 65.25: thêm LoRA vòng 1 kéo vòng 2 lên nhưng không vượt vòng 1) → main giữ `runs/wise_9730/merged`.
- **08/11:** người dùng chọn opd14 làm gốc cho thí nghiệm sau (thay opd7) → `runs/wise_11353/merged` đặt chỉ đọc. Bản chính và Docker cuối vẫn 66.33.
- **09/11 07:00:** T1 nộp (`outputs/hpc/scripts/opdbf16x7.sh`, cây 305): seed 3–7 bf16 OPD (công thức 9358/9359, `opd_9357`/`kd_9357`) **11999 → 12000 → 12001 → 12002 → 12003** nối `afterany` (1 slot: Duy giữ 3 lúc nộp, 2 sau 11985), seed đầu chờ 11985 của Duy → soup C1 21 LoRA (opd14 + 9358/9359 + 5 seed mới) **12004** → public **12005** (normal). Có slot thừa thì nới: `scontrol update jobid=<id> dependency=`. T2 (`outputs/hpc/scripts/opdft.sh`, cây 337) nộp nối sau C1 (`LANES=1 DEP=afterany:12005`): rollout **12008** → dump NF4 **12009** → train **12010–12016** → C2 **12017/12018**, C3 **12019/12020**; cắt 13/11 06:00 (seed chưa xong thì huỷ, nộp lại soup với seed đã xong). Scheduler ước tính 11999 chạy 18:57 09/11 (node bị giữ, large tới 12/11). S4f của Duy (#368): 453 11985 **64.35** (9121 62.38 → +1.97), dev291 11986 **60.42** (9114 62.88 → −2.46) → không qua cổng §D (phải thắng cả hai). Đánh giá 08:00: **80 không đạt trước 16/11, mục tiêu 67–69**; kế hoạch điều chỉnh ở `PROMPT_NEXT_SESSION_2026-11-09.md` §3 (bỏ A3, A2 chỉ khi ≥ 2 slot, thêm C1b = opd7 + 7 bf16, Docker an toàn từ 11/11 nếu người dùng duyệt).
- **11/11:** người dùng cho S7b của Duy đi trước (12002/12012/12016 chờ eval S7b). Duy (#368): S7b soup2 453 63.76 / dev291 63.91; soup5 (S6 ×2 + S7b ×3) 453 **67.16** (+3.41 so S6, CI90 [+1.08, +5.83]), dev291 63.31, public 64.31; **public opd14 + S7b ×3 = 66.91** (12572 → 12573) → bản chính mới. T1 đủ 7/7 (12003 xong 21:42). T2 xong 6/7 (12010–12015).
- **11/11 21:55:** các job #249 bị JobHeldUser (không phải mình hold). Người dùng duyệt: huỷ 12016 (T2 s7) và C2/C3 cũ 12017–12020, release C1 12004/12005; nộp lại C2 (12785 → 12786) và C3 (12787 → 12788) với 6 seed T2 (`outputs/hpc/scripts/opdft_c23.sh`), nối sau C1. Gate: > 66.91; không thì C4 = opd14 + S7b ×3 + T1/T2.
- **11/11 23:43:** public **opd19 = opd14 + S7b ×3 + S6 ×2 = 66.15** (soup 12650 → public 12651, sha `ddcb679c…`; 626 ok + 8 step-cap, p50/p95/max 8.6/15.5/24.2s; 139/634 dòng khác opd14). Duy và người dùng cùng nộp file này (trùng sha), cùng ra 66.15. Đóng gói ở `outputs/public/submission_v5_t4_opd14s7bs6.jsonl` + `.describe.md` (chỗ `[MODEL]` để Duy điền).
- **12/11 15:45:** C3 soup 12787 chết vì hết quota đĩa → người dùng xoá ~25GB (wise_10750, wise_9275, wise_9910, planner_9521/9522; adapter còn đủ để gộp lại) → nộp lại C3 13207 → 13208 (`outputs/hpc/scripts/opdft_c23.sh`). Đóng gói C1 (12892, sha 6ce0aa9a…, 632 ok + 2 step-cap, max 21.8s) và C2 (12786, sha 9adb6148…, 631 ok + 3 step-cap, max 25.0s).
- **12/11:** public **C1 66.11, C2 66.13** (hoà opd14 66.10). Duy: opd14 + S7F s27 66.18, opd14 + S7b ×3 + S7F ×2 66.39, S7b ×2 trọng số 66.50. Main giữ **66.91**. Bỏ C4.
- **13/11:** #385 P1 alpha 1.15 trên bản chính (soup 16236, run 16237, file `submission_v5_t4_opd14s7bs3_expo115.jsonl`) public **66.35** < main 66.91. Gate 453 proxy (soup5 fold): base 65.53, alpha 1.15 66.99 (Δ +1.47, P 0.95), alpha 1.3 66.30; TIES 0.2 53.90. Code TIES: PR #390. 2 seed S7b mới (13345/13346) đang chạy, chưa có kết quả.
- **14/11:** public **opd14 + S7b ×5 = 67.58** (soup 25410, run 25411) → bản chính mới. Docker build từ `runs/wise_25410/merged` nếu 3 seed mới (30524–30526) không hơn. Thứ tự: 3 seed → 66.91, 5 seed → 67.58.
- **15/11:** opd14 + S7b ×8 (soup 34279, run 34280) = **66.73** < 67.58 → main giữ wise_25410; Docker build từ đó. Seed: 3 → 66.91, 5 → 67.58, 8 → 66.73 (bão hòa/nhiễu).
- **15/11 (Docker):** `lifemate:p67-58` build từ wise_25410 (model sha `e51c0edf…`); cache build đã prune. Còn: smoke `docker run --gpus all --network none`, `docker save | gzip` + SHA-256, điền `[MODEL]` (Duy).
