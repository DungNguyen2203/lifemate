# LifeMate — phase status

## Điểm tiếp tục

- **Hiện hành 28/10 (batch P30–P37, [plan](../superpowers/plans/2026-10-28-lifemate-P30-P37.md)):**
  - P30 (code) complete trên nhánh `feat/p30-system-improvements`: 246 tests OK (5 skip).
  - P31–P37 (đo/huấn luyện trên GPU) giao cho thành viên có GPU theo [kế hoạch huấn luyện](../training-plan.md).
  - Chưa có điểm public nào.

- **Hiện hành 27/10 (sau HPC (a), AUTHORIZATION §10):** 25 complete (P01.b waiver, P14 proxy, P20 local, P21 HPC), P20.a complete (HPC A/B), 5 blocked (P22.b, P24–P27), 1 blocked-external (P23), 1 pending-external (P28), P29 blocked (audit tạm [final-handoff](../final-handoff.md)). Commit local, chưa push. Lịch sử cũ bên dưới: **Cập nhật 27/10: P01.b COMPLETE theo operator waiver; batch mở rộng P02 → P10.** Lịch sử bên dưới: **P00/P01/P01.a COMPLETE; P01.b BLOCKED_HPC_USER_QUOTA.** P00 acceptance `535faf1`, P01 acceptance `2a46da3`. Operator duyệt Docker All-users E/UAC/terms/installer side effects (AUTHORIZATION mục6), không hỏi lại. Desktop4.97.0/build244584 đã cài trên E qua elevation hợp lệ, checksum/signature/version/install exit0; actual boot/data/swap VHDX E, client/server29.9.2 và official tiny offline smoke pass. Đây chỉ local toolchain READY, không solution/model/A30 validation. Xem [P00](reports/P00.md)/[P01](reports/P01.md)/[P01.a](reports/P01.a.md). P01.b đã nhận operator metadata03:00:01Z: private owned/writable Datastore resolve đúng, empty displayed own queue, accountuit/QoS visibility. Quota client thiếu(exit127); 84T là shared pool free, không user quota. Resource outputs mới: client25.05.8; QoS mig1-18 job4CPU/56G/MIG1/72h, aggregate12CPU/168G/3MIG, running3/submitted50; associationGrpJobs3. Giao với policy giữ4CPU/40G/MIG1, không sửa limits. Cần actual Home/Datastore usage/quota rồi bounded allocation (stricter parent limits/fresh queue vẫn áp dụng), không login install/scan/job để né unknown. Agent SSH đã hoạt động 04:51Z (mật khẩu operator cung cấp, một kết nối); server không có quota viewer cho NFS4 — vẫn cần BQT; không hỏi lại account/target/approval. Xem [report P01.b](reports/P01.b.md). Batch còn lại **resume P01.b → P02 → P03 → P04 → P05**.
- Starter cũ đã có implementation và tests; không chạy lại starter plan như việc còn thiếu.
- Baseline trước handoff: `a6ae0748ecccf48143675e1b34a264a820a6d11f` (main, remote private). Handoff docs có thể nằm ở commit sau; kiểm Git hiện tại.
- Kiểm lại trong phiên handoff: **42/42 tests pass**, CLI help hoạt động; không model/code mới được thêm.
- Dataset: P00 xác minh lại `E:\LifeMate\dataset\train+public_test`, release v3.2.0, train 1545/public 634, schema 2.7.0. Không move/copy/delete hoặc mở environment. `.dockerignore`/guide/placeholder đã có và nghiệm thu, không actual Docker/package build ở P00.
- CI: lần quan sát trước bị account Billing chặn trước steps; chưa được coi đã sửa.
- Tools cần thiết được phép cài theo phase, Docker application/data nặng trên E theo [AUTHORIZATION.md](AUTHORIZATION.md). P01.a quan sát WSL/VirtualMachinePlatform enabled, HypervisorPresent=true, LanmanServer Running/Auto; không suy WMI firmware/SLAT=false là BIOS disabled khi hypervisor hiện diện. P01.a đã actual installer/client/server/container smoke và E bulk paths verified; không đổi driver/BIOS/reboot.
- `.agents` đã được adaptation cho LifeMate: `lifemate-project`, `run-uit-hpc`, rules/roles/workflows mới; policy/checker giữ nguyên. Xem [báo cáo](AGENTS_ADAPTATION.md). Agent chưa authenticated remote command/submit job; operator đã login trong phiên riêng. Hiện **3 complete + 1 blocked + 30 pending**.

## Quy ước

`pending`: chưa làm; `in-progress`: đang làm đúng một phase; `blocked`: cần input/external work; `complete`: có evidence đủ từng yêu cầu; `skipped-with-reason`: chỉ cho phase optional, có quyết định và lý do.

Không đổi `pending` thành `complete` chỉ vì có kế hoạch, stub, file code, unit mock pass hoặc hết thời gian session. Khi bắt đầu phase, điền report path/branch; khi xong, điền implementation commit và bằng chứng. Tên phase con trong roadmap là các lần thực hiện riêng, không gộp với phase cha.

| Phase | Status | Report / commit / evidence |
|---|---|---|
| P00 | complete | [report P00](reports/P00.md), [plan](../superpowers/plans/2026-10-26-lifemate-P00.md); base `1af302f`, resume `4756775`, acceptance `535faf1`, branch `feat/p00-p05-preflight`; operator-created placeholder verified; fresh 42/42 tests + help/inspect/25 ignore probes pass; evidence `outputs/phase_reports/P00/20261026_2356/audit.json`; Docker/package review static, actual context deferred P24. |
| P01 | complete | [report P01](reports/P01.md), [plan](../superpowers/plans/2026-10-26-lifemate-P01.md); base `535faf1`, acceptance `2a46da3`; `outputs/environment/20261027_0001.json`; bounded inventory đủ categories, WSL distro command nonzero/Docker missing được ghi rõ; 42/42 tests pass. Chưa model/backend readiness/A30 benchmark. |
| P01.a | complete | [report P01.a](reports/P01.a.md), [plan](../superpowers/plans/2026-10-27-lifemate-P01.a.md), [guide](../local-toolchain.md); resume `6664bfa`, acceptance `6cb6918`, AUTHORIZATION mục6; `outputs/phase_reports/P01.a/20261027_0021/`: official SHA/signature/version, elevated install exit0, actual application/boot/data/swap E, client/server29.9.2, real offline hello-world + owned empty-volume probe, 42/42 tests pass. Toolchain only, no solution build/model/A30 claim. |
| P01.b | complete (operator waiver) | Đóng 27/10 theo [AUTHORIZATION mục7](AUTHORIZATION.md): Home15GB theo operator, Datastore quota unknown/rủi ro chấp nhận; **HPC workload NOT READY**, mọi job cần fresh queue/explicit binding/checker/allocation thật. [report](reports/P01.b.md), [plan](../superpowers/plans/2026-10-27-lifemate-P01.b.md), [guide](../hpc-execution.md); resume `ebf2af4`; agent SSH (operator-supplied password, một kết nối, exit0) quota discovery `outputs/phase_reports/P01.b/20261027_1151/`: chỉ xfs_quota (không dùng cho NFS4), không quota viewer, queue chưa refresh (squeue127 non-login); cần BQT quota/usage. Trước đó resume `5c8a6a4`; `outputs/phase_reports/P01.b/20261027_1105/resource-limits.json`: operator resource output client25.05.8, job4CPU/56G/MIG1/72h, QoS3running/50submitted and associationGrpJobs3; conservative4CPU/40G/MIG1. Prior storage receipt1006 quota exit127/unverified; packet2 outputs received, no rerun requested. BLOCKED_HPC_USER_QUOTA; local42/42 pass1.965s, no allocation/submit/install/GPU/training. |
| P02 | complete | [report](reports/P02.md), [plan](../superpowers/plans/2026-10-27-lifemate-P02.md); `src/lifemate/dev_split.py`, group=persona name, seed20261027 → train1254/dev291 (0.1883), 15/3 personas, overlap0; split `outputs/dev_split/20261027/split.json` SHA `e0c40d1b…`; 49/49 tests. |
| P03 | complete | [report](reports/P03.md), [plan](../superpowers/plans/2026-10-27-lifemate-P03.md); `vinai/PhoWhisper-medium@55a7e3eb`, BSD-3, commit 2024-11-12, 763,857,920 params đo thật, offline load OK; torch2.11.0+cu128/transformers5.21.0 trong `.venv`, caches E. Timing A30 chưa đo. |
| P04 | complete | [report](reports/P04.md), [plan](../superpowers/plans/2026-10-27-lifemate-P04.md); `Qwen/Qwen3-4B-Instruct-2507@cdbee75f`, Apache-2.0, 4,022,468,096 params; transformers bf16 greedy, context16,384/gen256; contract `<tool_call>` một call/lượt; tổng 4,786,326,016 <6B; timing A30 chưa đo. |
| P05 | complete | [report](reports/P05.md), [plan](../superpowers/plans/2026-10-27-lifemate-P05.md); `src/lifemate/asr.py` OfflineTranscriber; real smoke train_0001 GPU fp16 offline, deterministic, 1.7–2.5s/câu local; extra `ml` optional, suite pass cả không torch. |
| P06 | complete | [report](reports/P06.md), [plan](../superpowers/plans/2026-10-27-lifemate-P06.md); `build_request` có sẵn đủ, thêm characterization tests; real smoke train_1633 24 lượt → 13 audio 9.45s local GPU, đúng thứ tự. |
| P07 | complete | [report](reports/P07.md), [plan](../superpowers/plans/2026-10-27-lifemate-P07.md); `evaluate_asr.py`; dev final-turn 291/291 **WER 27.88%** (không chữ số 26.9%); latency local p50 2.02s/p95 4.63s; lỗi chính tên riêng/phương ngữ/tiểu từ. |
| P08 | complete | [report](reports/P08.md), [plan](../superpowers/plans/2026-10-27-lifemate-P08.md); `context_builder.py`, đếm bằng tokenizer Qwen thật, vượt → ContextBudgetError; prompt ban đầu max train 9,208/public 8,758 tokens, còn 6,920 cho observations. |
| P09 | complete | [report](reports/P09.md), [plan](../superpowers/plans/2026-10-27-lifemate-P09.md); `llm_backend.py` LocalLLM greedy bf16 offline; real smoke cùng artifact CPU-offload trên 3050: 2 lần giống hệt, ~60s/lượt, gọi đúng `alarm.create`. Không phải số A30. |
| P10 | complete | [report](reports/P10.md), [plan](../superpowers/plans/2026-10-27-lifemate-P10.md); `decision_decoder.py`, 1 call hoặc stop, 16 ca lỗi có kiểu; decode output thật P09. |
| P11 | complete | [report](reports/P11.md), [plan](../superpowers/plans/2026-10-27-lifemate-P11.md); `planner.py` OfflinePlanner; LocalLLM override float32 (bf16 CPU chậm ~970×, đo thật); real next_call dev train_0001 6,237 tokens → `weather.get_forecast` 179.6s fp32 CPU. |
| P12 | complete | [report](reports/P12.md), [plan](../superpowers/plans/2026-10-27-lifemate-P12.md); prompt 3 kết cục + guard ask_missing_info (gold 217/217); dev thật: OOS train_0043 → dừng, ask train_1168 → weather trước. Prompt đóng băng. |
| P13 | complete | [report](reports/P13.md), [plan](../superpowers/plans/2026-10-27-lifemate-P13.md); `inference.infer_one`; run1 lỗi 2 block/lượt (log SDK thật giữ) → revision contract: nhiều block/lượt + queue có guard; run2 train_0477 ok 211.8s, 2 calls, hash trùng gold. |
| P14 | complete (proxy) | [report](reports/P14.md), [plan](../superpowers/plans/2026-10-27-lifemate-P14.md); `evaluation.py` theo luật công bố, hash tham chiếu = evaluator riêng phát lại gold qua SDK; P13 run2 proxy 0.5. Không phải scorer chính thức. |
| P15 | complete | [report](reports/P15.md), [plan](../superpowers/plans/2026-10-27-lifemate-P15.md); `worker.py` model ở tiến trình con, quá hạn kill con, cha giữ log SDK; stub treo bị kill ~1s. Output timeout fail-closed. |
| P16 | complete | [report](reports/P16.md), [plan](../superpowers/plans/2026-10-27-lifemate-P16.md); `batch.py`; run A tiny-set 3/3 ok 874s, worker RAM 19.0/VRAM 1.6 GiB; proxy 50.0 (N=3, thiên lệch). |
| P17 | complete | [report](reports/P17.md), [plan](../superpowers/plans/2026-10-27-lifemate-P17.md); `checkpoint.py` journal fsync, started-không-kết-thúc = lost không retry, fingerprint lệch bị từ chối. |
| P18 | complete | [report](reports/P18.md), [plan](../superpowers/plans/2026-10-27-lifemate-P18.md); `lifemate infer` + `models.py`; preflight trước model/env, exit 0/2/1; dùng thật ở run A/B. |
| P19 | complete | [report](reports/P19.md), [plan](../superpowers/plans/2026-10-27-lifemate-P19.md); `repro_check.py`; run A vs B: cùng fingerprint, 3/3 giống hệt (stack local fp32 CPU). |
| P20 | complete (local) | [report](reports/P20.md), [plan](../superpowers/plans/2026-10-27-lifemate-P20.md); `benchmark.py`; mẫu p50 239s/max 453s local, LLM gen p50 133s, RAM 19.2/VRAM 1.6 GiB; bottleneck prefill; **30s A30 chưa xác nhận**. |
| P20.a | complete | [report](reports/P20a.md): cuDNN SDPA re-plan theo từng token là nút thắt thật (11.9s→1.8s/32 tok); tắt + prefix KV cache: LLM/mẫu p95 93.5s → 11.4s trên MIG 1g.18gb, next-call bằng nhau (50/101). Không phải A30/end-to-end. |
| P21 | complete | [report](reports/P21.md): v2 fine-tune cả encoder (job 6462) WER dev **27.84% → 10.66%** (v1 encoder đóng băng 15.49%); v2 vào image, cần revalidation P19/P20 local. |
| P22.a | complete | [report](reports/P22a.md), [plan](../superpowers/plans/2026-10-27-lifemate-P22a.md); `training/prepare_planner_data.py`; 4,153 ví dụ từ 1,254 mẫu train, 0 dev, test chống rò kết quả tương lai. |
| P22.b | complete | [report](reports/P22b.md): LoRA (job 6430) next-call khớp hoàn toàn trên dev 48.8% → **76.3%** (bước gọi tool 29.0% → 67.8%); 4.02B tham số; được chọn làm LLM. |
| P22.c | complete | [report](reports/P22c.md): dev30 end-to-end proxy 17.11 → **64.44** (LoRA v1, 13/30). Dev 400 sạch/nhiễu: v1 76.3/72.5, v2 (2 epoch) 79.3/75.5, v3 (+70% input ASR cross-fit) 79.8/75.5 — noisy SFT không thêm gì; chọn v2 hay v3 bằng dev30. |
| P22.d | in-progress | [report](reports/P22d.md): metric `match` theo luật proxy; ASR beam 5 WER 10.66% → 10.34% (áp dụng); LoRA 3 epoch (6768) / lr 2e-4 (6769); ASR cuối trên toàn bộ train (6771). |
| P23 | complete (giả định) | [report](reports/P23.md), [contract](../container-contract.md): operator “freestyle” (§11); layout/output/entry/partial-rows là giả định có override, chưa phải hợp đồng BTC. |
| P24 | complete | [report](reports/P24-P27.md): image `lifemate:p24-asr2` (ASR P21 v2 + LLM gốc); build lại nếu LoRA P22.b thắng. |
| P25 | complete (local fp32) | [report](reports/P24-P27.md): entrypoint thật trong container `--network none`, 3/3 ok, calls+hash trùng native 3/3; bf16 GPU/30s chưa kiểm. |
| P26 | blocked | Phụ thuộc P25; ~40h local; upload cần người dùng duyệt. |
| P27 | blocked | Phụ thuộc P24–P26. |
| P28 | pending-external | [report](reports/P28.md): chưa có private release. |
| P29 | blocked | Audit tạm [final-handoff](../final-handoff.md); chưa complete vì P23–P28 chưa đạt. |
| P30 | complete (code) | [report](reports/P30.md), [plan](../superpowers/plans/2026-10-28-lifemate-P30-P37.md).<br>• Runtime: warm-up ngoài deadline, dừng mềm, retry lượt lỗi, cache read lặp, chuẩn hóa đối số (hash 0/40 → 40/40 trên mẫu train có ngày giờ viết tắt), prompt v2 tùy chọn.<br>• ASR: chép lời theo batch, prompt ngữ cảnh, chuyển số đọc bằng chữ.<br>• Split dev-unseen; augmentation, dữ liệu tổng hợp, GRPO.<br>• 246 tests OK. Chưa đo trên GPU. |
| P31 | pending (thành viên GPU) | E0 [training-plan](../training-plan.md): baseline end-to-end dev291/dev-unseen với code P30, public lần đầu. |
| P32 | pending (thành viên GPU) | E1/E5: tùy chọn ASR (context prompt, chuyển số), A/B Qwen3-ASR / Parakeet-vi. |
| P33 | pending (thành viên GPU) | E2: LoRA prompt v2 + augmentation, gate trên dev-unseen. |
| P34 | pending (thành viên GPU) | E3: dữ liệu tổng hợp bằng teacher mở (AUTHORIZATION §14b). |
| P35 | pending, tùy chọn | E4: GRPO với reward next-call. |
| P36 | pending, tùy chọn | E5: A/B Qwen3.5-4B (kiểm số tham số trước). |
| P37 | pending | E6: bản cuối train trên toàn bộ train, build image, public, freeze trước 16/11. |

## Mẫu cập nhật một hàng

```text
Pxx | complete | report: docs/handoff/reports/Pxx.md; base: <sha>;
implementation: <sha>; tests: <command → count/result>;
integration artifact: <ignored path>; limitations: <explicit>.
```

Report giữ lại lần kiểm thật và phần chưa kiểm. Snapshot lịch sử không cần sửa thành câu khẳng định mới; append/update đúng phase có thay đổi. Trong batch P00–P05: sau mỗi phase cập nhật đúng hàng/report rồi tiếp tục phase kế tiếp đủ dependencies, không cần dừng session. Nếu bị gián đoạn, handoff liệt kê checkpoint đã có evidence và phần batch còn lại, không chạy lại phase complete. Sau P05 prompt chỉ giao P06; ngoài batch đã được cấp quyền, mặc định một phase/session.
