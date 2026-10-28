# Prompt resume — sau batch P00 → P29 (27/10/2026)

> **Lịch sử.** Trạng thái hiện hành: [docs/STATE.md](../STATE.md); việc đang làm: GitHub Issues.

> **Lỗi thời** — dùng [SESSION_HANDOFF_2026-10-28.md](SESSION_HANDOFF_2026-10-28.md).

Tracker/report là nguồn trạng thái hiện hành. Bản audit tạm: [final-handoff.md](../final-handoff.md). Lịch sử prompt cũ (P01.b blocked, batch đến P05) đã lỗi thời và nằm trong Git history.

```text
Tiếp tục LifeMate tại E:\LifeMate (repo private DungNguyen2203/lifemate-starter),
branch feat/p00-p05-preflight. Các commit của batch chỉ ở local, CHƯA push.
Đây là Python starter LifeMate, không phải CARLA.

ĐỌC TRƯỚC
AGENTS.md; docs/final-handoff.md; docs/handoff/AUTHORIZATION.md (mục 7–9),
PHASE_STATUS.md; report của phase định làm; .agents/skills/lifemate-project.
Trước mọi việc HPC: đọc đủ .agents/skills/run-uit-hpc/SKILL.md và
references/uit-policy.md (thiếu -> BLOCKED_POLICY_UNAVAILABLE).

ĐÃ XONG (không làm lại)
P00–P20 complete (P01.b theo operator waiver, P14 là proxy, P20 đo local),
P20.a skipped-with-reason, P22.a complete. Pipeline thật: PhoWhisper-medium
+ Qwen3-4B-Instruct-2507, `python -m lifemate infer`. Full suite 153 OK.
Run A/B tiny-set (train_0477, train_1168, train_0043) 3/3 ok, tái lập 3/3,
proxy 50.0 (N=3, thiên lệch vì P13 sửa contract dựa trên train_0477).

HPC (AUTHORIZATION §10, operator chọn "a") ĐÃ CHẠY THẬT
Key SSH qua Windows OpenSSH agent (/c/Windows/System32/OpenSSH/ssh.exe; Git-Bash ssh không
thấy agent). Datastore /datastore/<username>/lifemate: data/ (allow-list, manifest OK), venv/lm,
cache/, src/ (git archive HEAD), runs/, logs/. Scripts hpc/*.sbatch, luôn source hpc/env.sh.
P20.a: bf16 MIG 1g.18gb sinh 64 token 2.4–3.4s @4.7K–9.2K → ước tính ~8–11s/mẫu (không phải
A30/end-to-end). P21 complete: WER dev 27.84% -> 15.49% (job 6310); checkpoint local ở cache
ngoài repo, CHƯA thay ASR mặc định.

CÒN LẠI
- Quyết định dùng ASR P21 làm mặc định -> revalidation P19/P20 (local) rồi P25.
- P22.b: cần operator cho upload train_tools_catalog.json (ngoài allow-list (a)).
- P23: hướng dẫn Docker chính thức BTC -> P24 image -> P25 -> P26 public -> P27 freeze.
- P28: chờ private release. P29: hoàn tất audit khi các gate trên đạt.

HÀNG RÀO GIỮ NGUYÊN
Không đọc/copy *_environment/; một ToolEnv/mẫu/run, không reset/replay; gold train
không vào inference; không gán nhãn public/private; offline; <6B/LLM<5B/≤16,384;
dataset/weights/outputs/secrets không vào Git; không git add ./clean/force-push;
giữ untracked docs/LifeMate_Zalo_AI_Challenge_2026_Phan_tich_de_bai_va_hang_muc_code.md.
Local fp32/budget dài chỉ là lệch local, không chứng nhận 30s/A30.
```
