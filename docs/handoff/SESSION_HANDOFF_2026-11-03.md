# Session handoff 03/11/2026 (tối): soup5 63.81, chưng cất thầy 27B, biến thể công thức, Docker soup5

> Viết cuối session của DungNguyen2203 (Claude). Session sau đọc theo thứ tự: `AGENTS.md` → `docs/STATE.md` → file này →
> README mục "Tiến độ thí nghiệm" (bảng "Đang chạy") → khi cần: `docs/decision-map.md` mục 8d, `docs/competition-lessons.md`.
> Handoff cũ `SESSION_HANDOFF_2026-10-30.md` chỉ còn là lịch sử.

## 1. Trạng thái chốt

- **Bản nộp chính: soup 5 seed B, public 63.81** (SLM). File `outputs/public/submission_v5_t2_soup5B.jsonl` + `.describe.md`.
  Công thức: Qwen3.5-4B + soup 5 LoRA think0 + augfix (8005, 8320, 8575, 8716, 8717; merge lại ở `runs/wise_9275/merged`),
  prompt v3, think0 (≤ 64 token ở bước 0), value snaps date/minutes/free_text/email, ASR PhoWhisper-large 7244 beam 5.
  Cấu hình inference = `runs/public_8577/llm.json` (= `configs/container/llm.json` trừ `repo`).
- **Mọi bài nộp phải chọn loại SLM** trên portal (chỉ SLM được xếp hạng; bản đồ 8d).
- Luật chọn: public chênh < 2 điểm = hoà; hoà thì giữ bản trung bình nhiều seed hơn (ổn định cho private, app lạ).
- Top 1 public 96.51 (SLM), 3 đội > 90; không rõ có hợp lệ ở vòng private (BTC kiểm lại bằng Docker).

## 2. Điểm public đã có (đủ, theo thời gian)

49.22 B0 · 50.93 +ASR large · 53.66 final v1 · 61.89 Qwen3.5 · 62.14 think0 · 61.46 think mọi bước · 60.44 v4 · 61.87 v5 A ·
63.21 v5 B (2 seed) · 60.94 think0 + ASR all · 62.25 DPO r2 · 63.09 B + ASR all · 63.69 soup3 · **63.81 soup5** · 63.02 RFT 1545.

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
2. Bản nào ≥ 65.81 (soup5 + 2) → bản chính mới → build lại Docker (mục 5).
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
