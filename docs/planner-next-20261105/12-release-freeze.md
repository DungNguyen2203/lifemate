# 12 — Hồ sơ ứng viên và release có điều kiện

**Status: CANDIDATE_SELECTED / FREEZE_INCOMPLETE / RELEASE_NOT_READY.** Ngày 07/11/2026, [#367](https://github.com/DungNguyen2203/lifemate/issues/367). Ứng viên hiện tại là OPD7/public66.33, queue ON, ASR7244. Đây là hồ sơ đã điền bằng chứng, không phải một tuyên bố weights/source đã đóng băng đầy đủ. Thay candidate chỉ theo [11 §3](11-current-roadmap.md#3-quy-tắc-chọn-ứng-viên--khóa-trước-kết-quả-tiếp-theo).

## 1. Cấu hình đã đối chiếu artifact

| Trường | Giá trị / bằng chứng |
|---|---|
| Model | Qwen/Qwen3.5-4B, base revision `851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a` |
| Weights | `runs/wise_9730/merged`; thư mục trên server chỉ đọc; `model.safetensors` 8,411,558,400 bytes; **chưa rehash weights** |
| Soup | wise_ft.json ghi adapters 9334, 9335, 9725, 9726, 9727, 9728, 9729; soup alpha 1.0 (khác LoRA alpha 32); 200 modules; báo cáo 4,205,751,296 tham số |
| LoRA | rank 16 / alpha 32 theo STATE và audit trước; không retrain hoặc chọn lại rank |
| ASR | PhoWhisper-large 7244/checkpoint; base revision `b9136a44b5f2ca664bd0b8f74baecf1715f6eeeb`; model.safetensors 3,219,534,264 bytes; **chưa rehash weights** |
| ASR decode | beam 5 / history beam 1, vi/transcribe, fp16 CUDA, nbest 1, normalize_digits và context_prompt false |
| Planner decode | bf16, greedy, seed 20261027, v3, max new tokens 448, context 16384, retry 1 |
| Think/snaps | think_max_step 0 / budget 64, snaps date/minutes/free_text/email, prefix_cache false |
| Queue | Config public9731 không có flag, hành vi baseline ON. Candidate11118 có false; chưa là config được chọn |
| Source | Main đã review `92b73041c3c7dd9fea75d2ef756b3072991c5c83`; **không dùng SHA này thay cho source thực của9731**. Exact source, dirty patch và dependency/SDK của9731 chưa thu đủ |
| Params/license | STATE báo cáo LLM 4,205,751,296 + ASR 1,609,692,160 = 5,815,443,456; config ghi Apache-2.0 / BSD-3-Clause. Cần audit lại artifact đóng gói và kèm license; đây chưa là phép đếm mới trên weights cuối |

`weights_note` trong llm.json vẫn nhắc8005; `asr.json` ghi weights bin dù artifact thực có safetensors. Giữ nguyên bytes config lịch sử để đối chiếu. Packaging phải sửa note/path cho đúng **bản sao release**, hash bản mới và kiểm loader. Không sửa config run đã đo hoặc lấy note làm nguồn xác định weights.

## 2. SHA256 đã tính lại trên bản sao local

Các config/journal/submission được copy read-only ngày07/11, không đưa raw public records vào Git. Script local: `outputs/planner_next/reconcile-20261107/summarize.py`; output `summary.json`. Đã kiểm634 ID duy nhất, started/terminal/submission có cùng tập IDs, mọi calls/hash khớp row/partial trong journal. Đây không là phép chấm official hoặc xác minh state hash qua SDK.

| Artifact | SHA256 |
|---|---|
| OPD7/public9731 submission | `2d56c576a30e987405d795b4720ee1fe5758f8561be823a31f8f668a23386498` |
| public9731 llm.json | `3f5c786a27c0392bffd0c06b6a801365e8da1c1598842c22cc4579be12a53ddc` |
| public9731 asr.json (cả3rungiốngnhau) | `690008d642eefed3ad0966d3f568440643c27b7c1b4d4e4309fd8f3e2accf463` |
| public9731 journal.jsonl | `4dbba7bb959845f6198a91fcaa8fc393e482f861ce9864927a03ace6f28b554f` |
| R2/public9911 submission | `1b2f22f244c49e8fe0d97e319758f22fabbdf17c3bfc1201f87290e773415d10` |
| bf16/public9361 submission | `8f194ea877af14675155f79f3af4e7657482cfee770b5d0f0326ce441293908f` |
| wise9730 wise_ft.json | `6162303881d63fb4c40ed5376ee933211c4574ae4ab4e1a1b6339c0b3150400a` |
| wise9730 config.json | `918889eb3f3ef06b7531335cd1d77c3a5faf0b06e7ac4889ab5d0a6d67798741` |
| wise9730 chat_template.jinja | `a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715` |
| wise9730 tokenizer_config.json | `54c84a6b3f5b751ce34e760fcc75521f2f5092904fbc4380d54aa8910b416fbb` |
| wise9730 generation_config.json | `f9987fecf17a37df7966581385e1641bc876e7a072276b27540e940ce52b24f8` |

**Còn thiếu:** checksum đầy đủ của weights LLM/ASR, tokenizer.json, exact inference source/dirty diff của9731, dependency lock và official SDK digest. File mode, kích thước và soup metadata không thay thế các checksum đó. Hash weights trong allocation hợp lệ hoặc trên bản copy local đã có; không hash bulk trên login node. Tái dùng model_audit.json nếu owner đã làm và provenance khớp.

## 3. Các cổng release và người nhận việc

| Cổng | Tình trạng hiện tại | Điều kiện đóng / issue |
|---|---|---|
| Candidate ranking | OPD7 giữ66.33 | Thu10751/10519/11118; áp dụng11§3; #249/#359 |
| Freeze tái lập | Thiếu các trường ở trên | Source SHA + dirty patch, full file hashes, config/tokenizer/SDK/dependencies; #367/#211 |
| Model limits | Audit lịch sử đạt, artifact cuối chưa audit | Chạy tool hiện hữu `python -m lifemate.model_audit --component llm=<LLM_DIR> --component asr=<ASR_DIR> --out <REPORT>` trên hệ được phép; so đúng manifest. Đây là placeholders, không là lệnh submit HPC |
| Data/SDK | Invariants giữ trong code, image chưa kiểm | Không gold/teacher/test tuning; một env/mẫu; log mọi executed/rejected call; không replay/reset; SDK đúng split |
| Context/offline | Config16384; image chưa đo | Actual token budget≤16384, network disabled, không download runtime; weights/deps nằm trong image |
| Timing | MIG9731 max28.598s; **A30_NOT_VERIFIED** | Xác nhận hardware/harness, cách tính warm-up/load; p95/p99/max/partial; ≤30s/mẫu, không tăng deadline |
| Tests/CI | Claude báo thiếu ML deps; chưa có kết luận full suite đạt | Môi trường đúng dependency, focused + full suite cho thay đổi behavior/release; không skip để pass |
| Contract BTC | `docs/container-contract.md` còn ASSUMED | Release owner đối chiếu portal/thông báo chính thức; lưu version, ngày, entrypoint, mount, driver và hạn |
| Docker | Image hiện có soup5 B63.81 theo STATE | Build **16/11** đúng chỉ thị; đối chiếu weights/source/config thực trong image; offline contract smoke, GPU timing, SHA image/export |
| Upload | Chưa làm | Xác nhận quyền/quota, mô tả SLM, checksum; không mặc định upload vì build xong |

## 4. Rollback không lẫn artifact

1. **Fallback chất lượng:** OPD7/ON/ASR7244 với bộ hash ở§2; giữ artifact chỉ đọc. Khi chọn R2/R3/OFF mới, không ghi đè incumbent; freeze hai bộ riêng.
2. **Image cũ:** soup5 B63.81 là artifact Docker khác; không gọi image đó OPD7 hoặc gắn66.33 cho image chưa build. Muốn dùng fallback image phải kiểm contract/timing như candidate; chưa chứng nhận A30.
3. Trigger: candidate thiếu quality/provenance/qualification trước cutoff, hoặc image khác manifest. Rollback chọn **toàn run từ đầu**, không chọn weights/queue theo ID, không trộn calls giữa hai env, không retry mẫu đã write bằng reset.
4. Ngày13/11 khóa ứng viên để còn qualification;15/11 trưa chốt hồ sơ;16/11 build, mục tiêu18:00 sẵn sàng. Hạn BTC23:59 là mốc STATE, cần kiểm portal trước upload. Nếu không candidate/fallback nào qua hardware gate thì báo `NOT_READY`; không hạ tiêu chí để giữ lịch.

## 5. Kết thúc task nào trước

Phiên07/11 có thể hoàn tất cập nhật plan, tiêu chí, kiểm artifact cũ và hồ sơ còn điều kiện. **Không đánh dấu hoàn tất selection cuối/freeze/release** khi jobs còn chạy và hardware/contract chưa có. Theo dõi các đầu ra này trên #367/#249/#359/#211; không tạo15 issue cho các việc chưa bắt đầu.
