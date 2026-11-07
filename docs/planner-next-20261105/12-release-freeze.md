# 12 — Hồ sơ ứng viên và release có điều kiện

**Status: CANDIDATE_SELECTED / FREEZE_INCOMPLETE / RELEASE_NOT_READY.** Ngày 07/11/2026, [#367](https://github.com/DungNguyen2203/lifemate/issues/367). Ứng viên hiện tại là OPD7/public66.33, queue ON, ASR7244. Đây là hồ sơ đã điền bằng chứng, không phải một tuyên bố weights/source đã đóng băng đầy đủ. Thay candidate chỉ theo [11 §3](11-current-roadmap.md#3-quy-tắc-chọn-ứng-viên--khóa-trước-kết-quả-tiếp-theo).

**Queue đã chốt07/11:**11118 public **66.02**, operator báo/[owner xác nhận](https://github.com/DungNguyen2203/lifemate/issues/359#issuecomment-6703868613), submissionSHA ở§2. Thấp hơn66.33 là0.31 điểm nên giữON và bỏC2/C3. Kết quả này không đóng các gatefullweights/source/environment/A30.

**Bổ sung D2/C1:** [13 — Đầu vào qualification](13-qualification-inputs.md) và [manifest](release-evidence/release-inputs.json) pin source release mới, environment candidate,32wheelhashes đã kiểm, full current weight receipt đã kiểm local (§7) và waiting register có timestamp riêng. [Acceptance #348 đã duyệt có điều kiện](https://github.com/DungNguyen2203/lifemate/issues/348#issuecomment-6705163438): dùng provenance và qualification riêng của bộ release mới thay yêu cầu receipt lịch sử chưa phục hồi. Các đầu vào hiện tại vẫn chưa đủ để đóng freeze/qualification.

## 1. Cấu hình đã đối chiếu artifact

| Trường | Giá trị / bằng chứng |
|---|---|
| Model | Qwen/Qwen3.5-4B, base revision `851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a` |
| Weights | `runs/wise_9730/merged`; thư mục trên server chỉ đọc; `model.safetensors` 8,411,558,400 bytes; **đã hash bản sao local (§7)**, SHA256 `56dfc0b05420a16c0ccc11e8eb6a48ff4c906c12622db290dae725bff603e8c1` |
| Soup | wise_ft.json ghi adapters 9334, 9335, 9725, 9726, 9727, 9728, 9729; soup alpha 1.0 (khác LoRA alpha 32); 200 modules; báo cáo 4,205,751,296 tham số |
| LoRA | rank 16 / alpha 32 theo STATE và audit trước; không retrain hoặc chọn lại rank |
| ASR | PhoWhisper-large 7244/checkpoint; base revision `b9136a44b5f2ca664bd0b8f74baecf1715f6eeeb`; model.safetensors 3,219,534,264 bytes; đã thu checksum lịch sử audit7774 đúng path, **current copy hash đã khớp audit7774 (§7)**; chưa kiểm packaged bytes |
| ASR decode | beam 5 / history beam 1, vi/transcribe, fp16 CUDA, nbest 1, normalize_digits và context_prompt false |
| Planner decode | bf16, greedy, seed 20261027, v3, max new tokens 448, context 16384, retry 1 |
| Think/snaps | think_max_step 0 / budget 64, snaps date/minutes/free_text/email, prefix_cache false |
| Queue | Configpublic9731 mặc địnhON.11118 cófalse, public66.02: không chọn, nhánhOFF đã kết thúc cho final |
| Source | Scheduler9731 chỉ ra cây `lifemate305`;31file inference và45file SDK vừa thu tái tạo đúng fingerprint journal (xem§6). Không dùng main review `92b73041c3c7dd9fea75d2ef756b3072991c5c83` thay source9731; original repoSHA/whole-tree dirty receipt và dependency lock vẫn thiếu |
| Params/license | STATE báo cáo LLM 4,205,751,296 + ASR 1,609,692,160 = 5,815,443,456; config ghi Apache-2.0 / BSD-3-Clause. Đã đếm lại đúng hai artifact hiện tại trên CPU local (§7), khớp các số này; vẫn cần audit artifact đóng gói và kèm license |

`weights_note` trong llm.json lịch sử vẫn nhắc8005; `asr.json` ghi weights bin dù artifact thực có safetensors. Đã giữ nguyên bytes lịch sử và chuẩn bị **bản sao release** [llm.json](release-config/llm.json), [asr.json](release-config/asr.json): sửa path/note, hash riêng và kiểm constructor options trên CPU (§6). Đây chưa là config đã load model hoặc đã đóng gói. Không lấy note làm nguồn xác định weights.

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
| OFF/public11118 submission, thu sau completed13:24:23 | `77970d1c3f6b42618f6b0b4e714c9ce344074e54563d98febd7087f25c4962d9` |
| OFF/public11118 journal | `250b3560bb70b466bc544444bcf8b8f53363bc4197bcafb306796cf7586f0205` |
| OFF/public11118 llm.json | `bc02bec4bede549cd410bde4dc389c8bb8d0221b068ea2e2cd7590ee17ee0a96` |
| wise9730 wise_ft.json | `6162303881d63fb4c40ed5376ee933211c4574ae4ab4e1a1b6339c0b3150400a` |
| wise9730 config.json | `918889eb3f3ef06b7531335cd1d77c3a5faf0b06e7ac4889ab5d0a6d67798741` |
| wise9730 chat_template.jinja | `a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715` |
| wise9730 tokenizer_config.json | `54c84a6b3f5b751ce34e760fcc75521f2f5092904fbc4380d54aa8910b416fbb` |
| wise9730 generation_config.json | `f9987fecf17a37df7966581385e1641bc876e7a072276b27540e940ce52b24f8` |

**Cập nhật sau audit local (§7):** đã có full checksum wise9730, current ASR khớp checksum lịch sử, tokenizer hashes và code/SDK digest khớp fingerprint. Vẫn thiếu original source receipt/whole-tree dirty patch, dependency lock của9731 và đối chiếu weights đóng gói. File mode, kích thước và soup metadata không thay checksum. Hash bulk chỉ trong allocation hợp lệ hoặc trên bản copy local đã có; không hash trên login.

## 3. Các cổng release và người nhận việc

| Cổng | Tình trạng hiện tại | Điều kiện đóng / issue |
|---|---|---|
| Candidate ranking | OPD7 giữ66.33; OFF11118=66.02 không thay | Còn thu10751/10519 theo11§3; #249. PhầnOFF của#359 đã có kết luận |
| Freeze bộ release mới | Acceptance#348 đã duyệt; source/SDK reconstruction và current hashes đã có, full freeze còn thiếu | Source/config/SDK mới pin rõ, complete dependency binary lock, kiểm packaged LLM/ASR và qualification riêng; giữ receipt9731 NOT_RECOVERED; #367/#211 |
| Model limits | Current weights đếm thực đạt (§7); bytes trong image chưa audit | Chạy tool hiện hữu `python -m lifemate.model_audit --component llm=<LLM_DIR> --component asr=<ASR_DIR> --out <REPORT>` trên hệ được phép; so đúng manifest. Đây là placeholders, không là lệnh submit HPC |
| Data/SDK | Invariants giữ trong code, image chưa kiểm | Không gold/teacher/test tuning; một env/mẫu; log mọi executed/rejected call; không replay/reset; SDK đúng split |
| Context/offline | Config16384; image chưa đo | Actual token budget≤16384, network disabled, không download runtime; weights/deps nằm trong image |
| Timing | MIG9731 max28.598s; **A30_NOT_VERIFIED**, RTX5090 chưa đo | Guide đã nêu clock mẫu trước audio/ToolEnv, load model riêng; operator bỏ gate xác nhận A30/5090; thực hiện notebook/script parity và đo≤30s/mẫu, ghi hardware thực tế |
| Tests/CI | Xem receipt phiên thực thi ở§6; CPU tests không chứng nhận image/GPU | Môi trường đúng dependency, focused + full suite cho thay đổi behavior/release; không skip để pass |
| Contract BTC | [Nguồn chính thức đã đọc](14-official-contract-20261107.md); A30/RTX5090 khác nhau | Hoàn thiện script/notebook/training reproduction, kiểm backend trong môi trường được phép, không chờ xác nhận A30/5090; CUDA13.2 đáp ứng cả hai câu; không chờ lại mount/entrypoint/driver guide |
| Docker | Image hiện có soup5 B63.81 theo STATE | Build **16/11** đúng chỉ thị; đối chiếu weights/source/config thực trong image; offline contract smoke, GPU timing, SHA image/export |
| Upload | Chưa làm | Xác nhận quyền/quota, mô tả SLM, checksum; không mặc định upload vì build xong |

## 4. Rollback không lẫn artifact

1. **Fallback chất lượng:** OPD7/ON/ASR7244 với bộ hash ở§2; giữ artifact chỉ đọc. Khi chọn R2/R3/OFF mới, không ghi đè incumbent; freeze hai bộ riêng.
2. **Image cũ:** soup5 B63.81 là artifact Docker khác; không gọi image đó OPD7 hoặc gắn66.33 cho image chưa build. Muốn dùng fallback image phải kiểm contract/timing như candidate; chưa chứng nhận A30.
3. Trigger: candidate thiếu quality/provenance/qualification trước cutoff, hoặc image khác manifest. Rollback chọn **toàn run từ đầu**, không chọn weights/queue theo ID, không trộn calls giữa hai env, không retry mẫu đã write bằng reset.
4. Ngày13/11 khóa ứng viên để còn qualification;15/11 trưa chốt hồ sơ;16/11 build, mục tiêu18:00 sẵn sàng. Hạn BTC23:59 là mốc STATE, cần kiểm portal trước upload. Nếu không candidate/fallback nào qua hardware gate thì báo `NOT_READY`; không hạ tiêu chí để giữ lịch.

## 5. Kết thúc task nào trước

Phiên07/11 có thể hoàn tất cập nhật plan, tiêu chí, kiểm artifact cũ và hồ sơ còn điều kiện. **Không đánh dấu hoàn tất selection cuối/freeze/release** khi jobs còn chạy, packaging chưa đáp ứng guide và hardware chưa qualification. Theo dõi các đầu ra này trên #367/#249/#359/#211; không tạo15 issue cho các việc chưa bắt đầu.

## 6. Bằng chứng thu thêm trong phiên thực thi

CPU audit tại `outputs/planner_next/execute-20261107/` (ignored). Không tải weights lớn, không hash trên login, không chạy SDK hoặc dùng public labels. Có thể tái kiểm local bằng `python outputs/planner_next/execute-20261107/audit_provenance.py`; script cần các bản sao đã thu trong workspace này.

**Source và SDK:** `sacct` ghi9731 chạy từ `lifemate305`, small1g18,4CPU40G,05/11 10:06–12:11:05 ICT, exit0. Cây source không có `.git`. Digest31file `src/lifemate/*.py`,45file SDK `.py`, hai config lịch sử, split, dtype/memory overrides và `InferenceConfig` tái tạo **chính xác** fingerprint `3c43d5f9695de7c357d2e1b00de7db828c3d8eaf98315563cd5327b351bf8c8e` trong journal9731.

| Bằng chứng | SHA256 / trạng thái |
|---|---|
| Inference package digest (thuật toán runtime) | `022b979c2e348e9d53fb7b47bd64f90db58ecdf993fa834eb13c70247c34ac2c` |
| SDK digest (relative filename + NUL + bytes,45file Python) | `dcb41a0c1cc94bbbff9bc56eb875c4464df235e6109d991f1dd80502837998d5` |
| OPD7 tokenizer.json, mới hash local | `a5cd9732badce41de57e6efce8302930ded1c1188c5f81feb2bd6c24c4a1941f` |
| ASR7244 model.safetensors, **audit7774 lịch sử** | `3f991b5a16ee241bc94d7a0ce91ea4d7e82c6d945d35dd63c76ab62ba0b40447` |
| ASR7244 tokenizer.json, mới hash local | `ef1cbdefa54ee88b08dccac83fc994fa69e45988abf0f46fecfeb2e08ac9e306` |
| audit7774.json, bản thu mới | `e39a7176a320e2e8c39fb2a033d2627878eb82a9b2e01087ffa9464b88e33ecf` |
| Release llm.json (LF) | `a409296f50cd944b76a031b2c06859901327a11fa4f05574b4bcd7925deffa82` |
| Release asr.json (LF) | `ed1adc6aac21768f9b05b12a85710214474b449907e59f8d16e323d29e2f6500` |
| Patch tái dựng inference9731 (LF) | `03b6d710dd5f538b52502d9ebea5d7995dd1b5bba5474e5fb3713fd494a18684` |

Git package comparison tìm thấy reference gần nhất `36b06a691d2d4d077d6313f62399921ce0fc849f`, khác một file `llm_backend.py` ở vị trí import/comment của logging filter. [Patch tái dựng](release-config/source9731-inference.patch) được giữ cùng hồ sơ; per-file SHA ở local `provenance.json`. **Đây là reference tái dựng, không phải original commit được ghi khi chạy**; patch chỉ cover31file inference, không thay whole-tree dirty patch. Fingerprint không bao gồm dependency binaries, weights, launcher hoặc toàn bộ Git tree. Chính các giới hạn này giữ trạng thái FREEZE_INCOMPLETE.

Đã áp patch bằng `git apply --unidiff-zero` trên bản sao reference trong `outputs/` và kiểm cả31file byte-identical với source thu về; không apply vào checkout. Patch không có context, chỉ dùng với reference ghi trên. Hai config release và patch dùng LF để SHA trong hồ sơ khớp bytes Git, theo `.gitattributes`.

**Weights:** cả5file JSON hiện tại của ASR7244 khớp audit7774; tokenizer/config OPD7 khớp các metadata tương ứng. ASR checksum có thể tái dùng làm giá trị tham chiếu khi đóng gói, nhưng chưa chứng nhận file weights hiện tại không đổi. LLM weights trong audit7774 là **planner7274**, không phải wise9730; tuyệt đối không gán hash đó cho OPD7. Chưa tìm thấy audit fullweights9730 trong các thư mục run đã kiểm.

**Dependencies:** đã lưu danh mục `.dist-info` hiện có của shared venv và inspect launcher/env.sh, không chạy pip trên login. Quan sát hiện tại gồm torch2.11.0+cu128, transformers5.21.0, accelerate1.15.0, numpy2.5.4, safetensors0.8.0; overlay FLA0.6.0 và triton3.7.1 tồn tại. Đây **không là dependency lock của9731** và không chứng minh overlay nào đã bật trong job. Cần receipt nguyên gốc hoặc khóa môi trường release rồi qualification riêng.

**Config release:** chỉ đổi `repo` sang `/models/llm` / `/models/asr`, sửa stale notes và tên weights ASR trong bản sao; runtime `configs/container/` không đổi. `LocalLLM.from_config`, `OfflineTranscriber.from_config`, `planner_options` cho cùng semantic options ngoài repo; queueTrue, chưa gọi `.load()`. `weights` ASR là metadata, loader lấy model từrepo; sửa tên file không thay decoder. Toàn bộ config/journal/submission lịch sử vẫn đúng checksum trước khi tạo bản sao.

**Verification local:** trong `.venv` hiện có, Python3.13.7, torch2.11.0+cpu, transformers5.21.0, accelerate1.15.0, numpy2.5.4, safetensors0.8.0, bitsandbytes0.50.2. Dependencies bổ sung từ index chính thức PyTorch/PyPI, `--no-cache-dir`, temp đặt trong ignoredoutputs trên D; không đổi sharedHPC venv hoặcCI. Lượt đầu thiếuTorch báo3errors/20skips được giữ nguyên log. Sau cài đủ: `pip check` sạch; full suite **479 tests,474pass/5skip,0error**,91.596s. Năm skip là4opt-in real model/tokenizer và1symlink do quyền Windows; **không còn skip vì thiếu dependency**. Không nâng quyền Windows để vượt test symlink.

Lệnh đã chạy: `PYTHONPATH=src .venv/Scripts/python.exe -X utf8 -m unittest discover -s tests -t . -v` (trên PowerShell đặt `$env:PYTHONPATH='src'` riêng). Receipt: `full-suite-final.log`, `local-test-dependencies.txt` trong namespace local trên. Focused33tests cũng pass;141relative links hợp lệ; feedback08 và hai file user sửa (`CLAUDE.md`, skilllifemate-project) giữ nguyênSHA. Đây là verificationCPU của source hiện tại, **không phải** suite trong image, run9731 historical dependency lock, model inference hoặc A30 qualification.

**Qualification còn mở, cập nhật07/11:** `model_audit --help` đã kiểm local; [Rule/Guide chính thức](14-official-contract-20261107.md) đã được thu và đọc, thay kết luận trước do web tool không render portal. Current full weights hash đã xong (§7), acceptance provenance đã duyệt. Còn complete binary lock, script/notebook/training reproduction và packaged/hardware qualification. Chưa build; chỉ build16/11.

## 7. Audit weights hiện tại bằng CPU local, 07/11/2026

Operator đã cho phép tải tạm hai weights về D và xóa sau khi lưu/kiểm receipt. [Receipt máy đọc](release-evidence/weight-audit-20261107.json) và [manifest](release-evidence/release-inputs.json) ghi identity, kích thước, timestamps, công cụ, file hashes, counts và cleanup. Audit hoàn tất `2026-11-07T08:22:25.091372+00:00`, category `operator-local-Windows-CPU`; không load model/SDK, không inference, 0 HPC job và 0 GPU slice-hour.

| Artifact hiện tại | Bytes | SHA256 | Tham số từ safetensors headers |
|---|---:|---|---:|
| wise9730/merged/model.safetensors | 8,411,558,400 | `56dfc0b05420a16c0ccc11e8eb6a48ff4c906c12622db290dae725bff603e8c1` | 4,205,751,296 |
| ASR7244/checkpoint/model.safetensors | 3,219,534,264 | `3f991b5a16ee241bc94d7a0ce91ea4d7e82c6d945d35dd63c76ab62ba0b40447` | 1,609,692,160 |

Tổng **5,815,443,456 < 6B**, LLM **4,205,751,296 < 5B**. ASR full hash khớp audit7774; 11 metadata/config/tokenizer files khớp các receipt trước. Tool `model_audit.py` có SHA256 `ed45fa506f5eb6e15e128dec05cb0cb00dbc41cf40784c36d2e06ba1ae731ed4`, cùng bytes trong source bundle đã pin. Remote size/inode/mtime/ctime và directory listing trước/sau không đổi; local inventory trước/sau audit không đổi. File transfer qua SSH thành công; không hash trên login.

Đã kiểm receipt rồi xóa **chỉ hai weights mới tải**, tổng **11,631,092,664 bytes** (11.63 GB / 10.83 GiB); metadata và receipt nhỏ giữ trong ignored `outputs/planner_next/weight-audit-20261107/`. Không xóa weights HPC hoặc dữ liệu khác. Các mục§6 ghi lịch sử trước audit này.

Hash mới xác lập bytes đang quan sát, **không phải receipt nguyên gốc của run9731**, cũng không chứng nhận image/A30. Acceptance alternative#348 đã được operator duyệt có điều kiện ngày07/11. Original source/dependency receipt vẫn chưa phục hồi; bộ release mới phải có provenance đầy đủ, complete binary closure, packaged audit và official hardware/harness qualification trước khi đóng gate. Không đổi runtime, score, queue ON, lịch build16/11 hoặc ba trạng thái ở đầu hồ sơ.
