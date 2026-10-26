# LifeMate — phase status

## Điểm tiếp tục

- **Checkpoint đầu tiên: P00.** Session tiếp theo được giao batch **P00 → P01 → P01.a → P01.b → P02 → P03 → P04 → P05**; plan/tests/report/gate riêng, tiếp tục sau gate đạt, dừng sau P05 hoặc blocker thật. Chưa có phase nào trong roadmap end-to-end được thực hiện.
- Starter cũ đã có implementation và tests; không chạy lại starter plan như việc còn thiếu.
- Baseline trước handoff: `a6ae0748ecccf48143675e1b34a264a820a6d11f` (main, remote private). Handoff docs có thể nằm ở commit sau; kiểm Git hiện tại.
- Kiểm lại trong phiên handoff: **42/42 tests pass**, CLI help hoạt động; không model/code mới được thêm.
- Dataset: đã xuất hiện tại `E:\LifeMate\dataset\train+public_test` trong lúc bàn giao; root cũ không còn quan sát thấy. README/VERSION và inspect tại root mới đã xác minh release v3.2.0, train 1545/public 634. Trợ lý không move/copy/delete. Cần kiểm lại nếu path/version thay đổi; `.dockerignore`/`.env.example` còn thiếu nên P00 chưa hoàn tất.
- CI: lần quan sát trước bị account Billing chặn trước steps; chưa được coi đã sửa.
- Bổ sung quyền mới: được cài công cụ cần thiết; Docker application/data nặng ưu tiên E, xem [AUTHORIZATION.md](AUTHORIZATION.md). Docker chưa cài trong snapshot audit; WSL package 2.6.3.0 đã quan sát, nhưng daemon Docker/prerequisites đầy đủ chưa được kiểm chứng.
- `.agents` đã được adaptation cho LifeMate: `lifemate-project`, `run-uit-hpc`, rules/roles/workflows mới; policy/checker giữ nguyên. Xem [báo cáo](AGENTS_ADAPTATION.md). Không remote login/submit job, không thực hiện P00 chỉ bằng sửa hướng dẫn; cả 34 hàng vẫn pending.

## Quy ước

`pending`: chưa làm; `in-progress`: đang làm đúng một phase; `blocked`: cần input/external work; `complete`: có evidence đủ từng yêu cầu; `skipped-with-reason`: chỉ cho phase optional, có quyết định và lý do.

Không đổi `pending` thành `complete` chỉ vì có kế hoạch, stub, file code, unit mock pass hoặc hết thời gian session. Khi bắt đầu phase, điền report path/branch; khi xong, điền implementation commit và bằng chứng. Tên phase con trong roadmap là các lần thực hiện riêng, không gộp với phase cha.

| Phase | Status | Report / commit / evidence |
|---|---|---|
| P00 | pending | Root mới/inspect đã kiểm được; còn thiếu local setup/build guards và report phase. |
| P01 | pending | Chưa inventory GPU/RAM/disk đầy đủ cho ML. |
| P01.a | pending | Cài tools đã được cho phép; Docker chưa cài, application/data ưu tiên E. |
| P01.b | pending | Chưa xác nhận account/VPN/quota/live allocation server trường. |
| P02 | pending | Chưa có train/holdout split. |
| P03 | pending | Chưa chọn ASR. |
| P04 | pending | Chưa chọn LLM/backend; chưa model manifest. |
| P05 | pending | Chưa ASR thật. |
| P06 | pending | Hạ tầng history có sẵn; chưa tích hợp ASR thật. |
| P07 | pending | Chưa WER/dev ASR report. |
| P08 | pending | Chưa prompt/token budget builder thật. |
| P09 | pending | Chưa local LLM backend. |
| P10 | pending | Chưa model-output decoder. |
| P11 | pending | Chưa planner thật. |
| P12 | pending | Demo/tests hạ tầng không thay thế model policy evidence. |
| P13 | pending | Chưa end-to-end audio/model/SDK thật. |
| P14 | pending | Chưa scorer đầy đủ; cần nguồn/reference metric. |
| P15 | pending | Chỉ cooperative timeout đang có, chưa hard deadline. |
| P16 | pending | Chưa real batch runner. |
| P17 | pending | Chưa checkpoint/resume. |
| P18 | pending | CLI chưa có infer thật. |
| P19 | pending | Chưa deterministic model rerun. |
| P20 | pending | Chưa benchmark A30/end-to-end. |
| P20.a | pending | Optional, chỉ sau bottleneck evidence. |
| P21 | pending | Optional ASR fine-tune, chưa quyết định cần làm. |
| P22.a | pending | Optional planner SFT data, chưa quyết định cần làm. |
| P22.b | pending | Optional planner training, phụ thuộc P22.a. |
| P23 | pending | Cần hướng dẫn Docker riêng BTC. |
| P24 | pending | Chưa Docker image. |
| P25 | pending | Chưa offline container test. |
| P26 | pending | Chưa public inference artifact thật. |
| P27 | pending | Chưa frozen end-to-end solution. |
| P28 | pending | Chờ frozen solution và private release chính thức. |
| P29 | pending | Chưa end-to-end final audit. |

## Mẫu cập nhật một hàng

```text
Pxx | complete | report: docs/handoff/reports/Pxx.md; base: <sha>;
implementation: <sha>; tests: <command → count/result>;
integration artifact: <ignored path>; limitations: <explicit>.
```

Report giữ lại lần kiểm thật và phần chưa kiểm. Snapshot lịch sử không cần sửa thành câu khẳng định mới; append/update đúng phase có thay đổi. Trong batch P00–P05: sau mỗi phase cập nhật đúng hàng/report rồi tiếp tục phase kế tiếp đủ dependencies, không cần dừng session. Nếu bị gián đoạn, handoff liệt kê checkpoint đã có evidence và phần batch còn lại, không chạy lại phase complete. Sau P05 prompt chỉ giao P06; ngoài batch đã được cấp quyền, mặc định một phase/session.
