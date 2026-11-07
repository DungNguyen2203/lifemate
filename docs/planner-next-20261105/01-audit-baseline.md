# 01 — Baseline, đường đi dữ liệu và chẩn đoán

> **Snapshot lịch sử05/11.** Hiện trạng07/11, disposition Claude và kết quảR2/bf16 ở[11](11-current-roadmap.md); hashes đã recheck ở[12](12-release-freeze.md). Những câu “chưa có kết quả/chưa triển khai” bên dưới chỉ mô tả thời điểm snapshot, không là chỉ thị hiện hành.

Nhãn: **[đã ghi nhận]** = số trong repo/issue/operator, chưa tái chạy; **[đọc code]** = hành vi ở snapshot được dẫn; **[đã kiểm artifact]** = đọc đúng config/log, không đồng nghĩa tái lập score; **[chưa đo]** = chưa có kết quả. Bản sửa05/11 tối kiểm lại main27aa9b5 và server read-only; source anchors flow lịch sử vẫn pin d436180.

## 1. Baseline dùng làm mốc

| Thành phần | Cấu hình / bằng chứng | Phần chưa xác minh |
|---|---|---|
| Public được chọn | **66,33**, OPD 7-seed; train 9334/9335/9725–9729 → soup9730 → public 9731; `runs/wise_9730/merged` | Portal có JS, chưa tự xác nhận bảng điểm bằng tài khoản |
| Submission | Operator đã kiểm `outputs/public/submission_v5_t4_opd7.jsonl`: SHA256 `2d56c576a30e987405d795b4720ee1fe5758f8561be823a31f8f668a23386498`,634 dòng,627ok +7step-limit,max28,6s | Người sửa plan chưa tự tính lại toàn SHA/unique-ID/histogram từ file; không phủ nhận artifact operator đã cung cấp |
| ASR | PhoWhisper-large, job 7244, 6 epoch SpecAug + speed perturb; cuối beam5, history beam1 | Manifest audio train thực tế của đúng checkpoint cần đối chiếu |
| LLM | **Đã đọc config public9731**: soup9730, Qwen3.5-4B bf16,greedy,context16384,v3,think bước0 budget64,max_new_tokens448,retries1,prefix cache off | `weights_note` còn nhắc8005: dùng repo/weights thật, không dùng mô tả note làm lineage |
| Adapter/augmentation | **Đã đọc adapter config9334/9729 và B8320: r16,alpha32**. Recipe nền noisy0.7,rename0.3,shuffle,dropapp0.3,recovery0.15; OPD trên trạng thái student | Không đọc2 adapter rồi tuyên bố đã hash đủ7 constituent; đối chiếu manifest toàn soup khi release |
| Value snaps | date/minutes/free_text/email; config9731 và script operator trong08 thống nhất | A/B giữ nguyên cả bốn, không trộn ablation snaps với queue |
| Tham số | Audit7774: LLM4.205.751.296 + ASR1.609.692.160 = **5.815.443.456** | Audit lại artifact cuối; không suy từ tên “4B” |
| Dữ liệu | Kit v3.2.0, 1545 train, 634public; inference audio/context/history/catalog | Public không có nhãn; không suy nhãn từ môi trường |

Nguồn: [STATE](../STATE.md), [#249](https://github.com/DungNguyen2203/lifemate/issues/249), [PR344](https://github.com/DungNguyen2203/lifemate/pull/344), [08-feedback](08-feedback.md), [PR351 sửa rank](https://github.com/DungNguyen2203/lifemate/pull/351). Model gốc pin Qwen `851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a`, PhoWhisper `b9136a44b5f2ca664bd0b8f74baecf1715f6eeeb`; revision gốc không thay hash fine-tune. Phần manifest còn thiếu bổ sung vào#249, không dựng phase blocking riêng.

## 2. Flow thực tế và điểm can thiệp

```mermaid
flowchart LR
  A[Audio hiện tại + audio history] --> B[ASR final beam5 / history beam1]
  B --> C[Request: transcript + context + history]
  D[Catalog: tool app được cài] --> E[Messages + native tool schemas]
  C --> E
  E --> F[Qwen planner]
  F --> G[Decode / normalize / rails]
  G --> H[SDK validate rồi call tuần tự]
  H --> I[Observation có executed flag]
  I --> E
  H --> J[SDK call log + state hash]
  J --> K[Submission JSONL]
  J --> L[Proxy evaluator sau khi freeze predictions]
```

| Chặng | File/dòng cố định | Phát hiện và tác động |
|---|---|---|
| ASR | [asr.py:157](https://github.com/DungNguyen2203/lifemate/blob/d4361801c69b1b7ad02b6f1122e120972953d9df/src/lifemate/asr.py#L157), `split_frames`:32 | History được batch; audio dài chia đoạn, không bỏ đuôi. ASR sai tên/số đi thẳng vào planner; không có gold ở đây |
| Request | [agent.py:16](https://github.com/DungNguyen2203/lifemate/blob/d4361801c69b1b7ad02b6f1122e120972953d9df/src/lifemate/agent.py#L16) | Giữ history assistant/calls/results; **không chạy lại history** |
| Schema/context | [context_builder.py:146](https://github.com/DungNguyen2203/lifemate/blob/d4361801c69b1b7ad02b6f1122e120972953d9df/src/lifemate/context_builder.py#L146), :168, :218 | Native tools, v3 ITN hints; tokenizer kiểm budget thật, không cắt âm thầm |
| Planner | [planner.py:58](https://github.com/DungNguyen2203/lifemate/blob/d4361801c69b1b7ad02b6f1122e120972953d9df/src/lifemate/planner.py#L58) | Đã nhận observations. Queue nhiều call chỉ kiểm call trước thành công + key; chưa kiểm phụ thuộc ngữ nghĩa vào kết quả vừa có. Tần suất gây lỗi **chưa đo** |
| Rails | [agent.py:38](https://github.com/DungNguyen2203/lifemate/blob/d4361801c69b1b7ad02b6f1122e120972953d9df/src/lifemate/agent.py#L38), :47 | ID hiện kiểm sự xuất hiện trong chuỗi JSON nguồn, chưa phải binding có domain/path/type; không chứng minh đúng đối tượng mong muốn |
| Agent loop | [agent.py:82](https://github.com/DungNguyen2203/lifemate/blob/d4361801c69b1b7ad02b6f1122e120972953d9df/src/lifemate/agent.py#L82) | maxsteps8, budget30; cache read, invalidation sau write, validate/call, ask thành công thì dừng; không có goal coverage rõ ràng |
| SDK boundary | [runtime.py:33](https://github.com/DungNguyen2203/lifemate/blob/d4361801c69b1b7ad02b6f1122e120972953d9df/src/lifemate/runtime.py#L33) | Factory từ chối tạo lần2 cho sample; view chỉ validate/call/log/hash; không mở full state |
| Timeout | [worker.py:109](https://github.com/DungNguyen2203/lifemate/blob/d4361801c69b1b7ad02b6f1122e120972953d9df/src/lifemate/worker.py#L109), [inference.py:72](https://github.com/DungNguyen2203/lifemate/blob/d4361801c69b1b7ad02b6f1122e120972953d9df/src/lifemate/inference.py#L72) | Worker model có thể bị kill; parent giữ env và lấy partial log/hash thật. Không đồng nhất “đủ 634 dòng” với hoàn tất634 yêu cầu |
| Scorer | [evaluation.py:61](https://github.com/DungNguyen2203/lifemate/blob/d4361801c69b1b7ad02b6f1122e120972953d9df/src/lifemate/evaluation.py#L61) | Gold không rỗng: hash khác hoặc không match call →0; còn lại F1 call match. Gold rỗng: chỉ pred rỗng mới1. Token-F1 fuzzy dùng ngưỡng >0,6; đây là **proxy** |

Evaluator chạy riêng sau prediction freeze, sử dụng SDK cho gold reference train; đó không phải nhánh tìm kiếm trong inference. Kế hoạch không thay evaluator, `contracts.py` hay đường SDK. Mọi gold-derived annotation nằm bên training/evaluation; inference không nhận label, reference hash hoặc transcript chuẩn.

## 3. Bảng lỗi có số đo, tránh trộn điều kiện

Phân rã [#313](https://github.com/DungNguyen2203/lifemate/issues/313) trên **453, ASR6462, planner train 801**. Đơn vị là **điểm proxy bị mất**, không phải tỷ lệ lỗi public. Các cột A–E loại trừ nhau theo taxonomy của audit, cộng thành phần mất điểm.

| Run | Điểm | A write/hash | B ask/action | C args, hash đúng | D read-set, hash đúng | E empty/no-action |
|---|---:|---:|---:|---:|---:|---:|
| 8263 no-think | 57,05 | 16,34 | 7,73 | 7,05 | 6,33 | 5,52 |
| 8264 think0 | 57,56 | 13,02 | 10,60 | 7,70 | 6,04 | 5,08 |
| 8621 soup2 B | 62,38 | 11,48 | 9,27 | 7,16 | 5,52 | 4,19 |
| 8696 RFT | 64,13 | 11,04 | 6,62 | 7,71 | 5,64 | 4,86 |
| 8656 teacher27B | 75,05 | 5,52 | 5,96 | 7,35 | 3,91 | 2,21 |

**Không dùng bảng này làm “OPD7 đang mất bao nhiêu”.** OPD7 đã học full1545; phân rã clean cùng recipe còn thiếu. Chênh teacher–student 12,67 trên bảng là gợi ý headroom ở điều kiện cũ, không phải lợi ích distillation đảm bảo.

| Nút thắt | Bằng chứng cụ thể | Cơ chế / phần điểm | Phép đo tách nguyên nhân |
|---|---|---|---|
| Nghe sai thực thể/số | ASR7244 dev 291 WER8,80%, entity-error12,71%; oracle Qwen3.5 persona dev 64,8→72,3; 66 clean của thí nghiệm khác53,27→66,73 | ASR có headroom nhưng chồng lỗi planner; chưa có oracleOPD7 clean | Cùng planner/cùng ID: ASR hiện tại vs gold transcript **chẩn đoán riêng**, báo mask ASR-seen |
| Điều kiện trên kết quả | 8/33 teacher-correct/student-wrong hash; [#317](https://github.com/DungNguyen2203/lifemate/issues/317) | Nhầm nhánh, xử lý “nếu”, phủ định; write sai làm mất cả mẫu | Trace predicate→observation path→write; đổi giá trị điều kiện trong fixture đối xứng |
| Chọn đối tượng | 5/33 cùng audit | Chọn ID có thật nhưng sai đối tượng; substring rail không đủ | Kiểm provenance đúng record + tiêu chí so sánh; nhóm nhiều kết quả |
| Hành động thừa | 6/33 cùng audit | Đúng lookup nhưng tự thêm write/không tôn trọng “đừng” | Tách write được yêu cầu / suy đoán; số regression ở nhóm không hành động |
| Tính toán | 6/33 cùng audit | Ngày/giờ/tiền từ kết quả; diễn giải mơ hồ khác sai số học | Oracle parse vs evaluator phép tính, nguồn đơn vị/timezone |
| Thiếu ý / dừng sớm | 4/33; nhóm E có 6 premature stop =1,32đ | Không theo dõi pending goals | Goal coverage dự đoán so annotation train; end-to-end mới là metric quyết định |
| Hỏi thiếu sai | B9,27đ ở 8621; [#315](https://github.com/DungNguyen2203/lifemate/issues/315) duplicate-name heuristic0fix/1harm | Mơ hồ nằm trong **mô tả**, không chỉ trùng literal; không mặc định N>1 thì hỏi | Positive/negative ambiguity pairs; exact ask tool+params, FP/FN riêng |
| Tham số văn bản | C7,16đ; teacher7,35đ; SMS/chat exact clause khó | Gold style và ý định, không giải bằng model lớn đơn thuần | So nội dung được yêu cầu/derived; không tự bỏ lời chào đồng loạt |
| Thiếu/thừa read | D:22extra read2,00đ;14missing1,26;8ask/action1,22;7wrong1,03 | Đọc “cho chắc” giảm precision; thiếu read mất evidence | Lookup necessity + reuse history; không thêm read nếu nguồn đúng còn hợp lệ |
| Không hành động | E19 mẫu4,19đ:9OOS1,99;6stop1,32;4false-condition0,88 | Phân biệt finished/false branch/OOS | Tập âm bao gồm cancel, cảm ơn, app không cài, predicatefalse |
| Step-limit/time | OPD7 7partial, max28,6s; không phải 7timeout | Trần7partial≤1,10đ; tail sát30s | Histogram ASR/prefill/decode/tool; số bước/token; stress audio+history dài |

Nguồn ASR/oracle: [#235](https://github.com/DungNguyen2203/lifemate/issues/235), [handoff03/11](../handoff/SESSION_HANDOFF_2026-11-03.md), [#263](https://github.com/DungNguyen2203/lifemate/issues/263). Chưa có chạy mới trong research này.

## 4. Các mâu thuẫn phải giải quyết trước thí nghiệm

| Mâu thuẫn | Cách xử lý |
|---|---|
| STATE header05/11 chọn66,33 nhưng §2/§3 còn các “cao nhất” cũ | Header + quyết định theo ngày + #249/PR344 là mốc nghiên cứu; P0 lấy artifact thực. Không sửa STATE bằng suy đoán |
| STATE cũ “giữ rank32” | **Đã giải quyết**: r16/alpha32; adapter configs kiểm trực tiếp, STATE sửa ởPR351. Không nhầm alpha với rank |
| Config container còn weights_note8005 / image soup5 | Không coi config tracked là exact public 9731; cuối cùng phải sinh manifest từ artifact chọn |
| Gate453 từng dự báo public nhưng sau đó đảo chiều | Bỏ gate +2 để mở full-data architecture; OPD7 đã train1545 nên453 chỉ diagnostic/regression, không clean holdout. Theo04 và quyết định STATE mới nhất |
| Fold dev 291 và persona dev 291 cùng tên “291” | Ghi split SHA, tập ID, ASR mask; hai tập khác nhau |
| Kế hoạch v4/v5 cũ có lịch Docker sớm | Theo chỉ thị mới nhất: **chỉ build Docker ngày16/11**; chuẩn bị source/manifest trước |
| Dataset root khác máy | **Operator:** `E:\LifeMate\dataset\train+public_test` theo08. **Máy viết plan:** từng thấy root dưới checkout D:. Không thay root operator bằng root người viết; xác minh đúng host trước dùng, không vào `*_environment/` |
| Oracle@7~81,7 được gọi “trần” trong plan cũ | Là oracle của tập7 run cụ thể, không trần tất cả kiến trúc; không khả dụng khi inference |

## 5. Kết nối với công việc nhóm

Bảng dưới giữ liên hệ công việc từ snapshot nghiên cứu ban đầu (22 issue trước#345); không coi tất cả còn mở hay job còn chạy. Đã kiểm live lại05/11 tối, kết luận tác động kế hoạch ở06; issue là nơi theo dõi tiến độ hiện hành.

| Issue | Ý nghĩa với kế hoạch |
|---|---|
| [#249 OPD](https://github.com/DungNguyen2203/lifemate/issues/249) | **Đường chính** vòng2/3+soup; dump10287 đã xong, train9908/9909 và teacher9905 còn chạy lúc kiểm; soup/public phụ thuộc. Chưa có public round2 được xác nhận, không submit pipeline trùng |
| [PR346](https://github.com/DungNguyen2203/lifemate/pull/346), [PR347](https://github.com/DungNguyen2203/lifemate/pull/347) — refresh cuối phiên | Main mới6670564 sửa kiểm CLI `--extra-catalog` dùng độc lập; dump9907 được thay bằng10287. Chưa có kết quả public vòng2 mới trong nguồn refresh; không coi chuỗi job cũ là trạng thái live |
| [#325 synth apps](https://github.com/DungNguyen2203/lifemate/issues/325) | Có1086 teacher-solved; pilot rewrite utterance155/200 không đạt80%. Ưu tiên dùng nguồn đã kiểm thay sinh lại |
| [#320 ambiguity](https://github.com/DungNguyen2203/lifemate/issues/320), [PR322](https://github.com/DungNguyen2203/lifemate/pull/322) | Có B/D/E augmentation đang làm; chưa merge tại mốc audit. Đọc issue/PR description, không lấy code chưa merge của đồng đội làm baseline |
| #242 calendar, #239 RFT/DPO, #237 soup, #174 Hammer | Xin kết quả qua issue, không chạy lại hướng cũ chưa đọc kết luận |
| #263 ASR, #120 beam/context, #73 ASRtrain | TTS+FLEURS không thắng; beam8/10 và context prompting không có lý do làm đường chính |
| #235 passk, #208 metric, #123 rules | Headroom và lỗi gate lịch sử; guard/nghĩ nhiều không mặc định tăng điểm |
| #183 cache, #108 speed, #56 rails, #53 tokenloop, #5 timing | Prefix cache có e2e lệch/tail>30s; giữ cấu hình baseline tới khi có A/B đầy đủ |
| #211 Docker, #92 audit | Nối manifest/param/timing với release16/11 |
| #209 decision synth, #1 workflow | Không tự đóng việc người khác; theo quy trình decision và task |

Khi quyết định được duyệt, comment phạm vi giao nhau vào #249/#320/#325/#208/#211 và cập nhật STATE trong PR có thay đổi sự thật. Research này không nhận sở hữu, hủy hoặc thay dependency job của người khác.

## 6. Phát hiện mới ảnh hưởng trực tiếp thiết kế

- [planner.py:58](https://github.com/DungNguyen2203/lifemate/blob/27aa9b5/src/lifemate/planner.py#L58): queue dùng điều kiện thành công của call trước, không đọc semantics của kết quả trước khi emit tail. Nhưng `output_contract.queue` chỉ là mô tả; phải có flag code và test mới có ablation thật. Chi tiết03.
- [inference.py:37](https://github.com/DungNguyen2203/lifemate/blob/27aa9b5/src/lifemate/inference.py#L37): recorder chưa có đủ raw chunks/queue-hit để phân loại mọi trace cũ; audit phải chấp nhận unknown.
- [train_planner.py:351](https://github.com/DungNguyen2203/lifemate/blob/27aa9b5/training/train_planner.py#L351): `chain_fingerprint` là tổng counts, không hash token IDs/masks. Thêm `<plan>` đổi điều kiện teacher; không tái dùng KD cũ dựa vào counts bằng nhau.
- Cùng trainer, loss OPD dùng weight1 khi có `opd_records` và teacher, dù header cấu hình in `kd_weight:0.0`. Log header không đủ kết luận KD tắt; phải truy nhánh code thực.
- Rollout round2 lấy student OPD7 trên teacher-solved originals +synthetic. Nhiều episode không phải nhiều ID độc lập; audit phải báo sampling frame và không gọi train trace là clean generalization. Cách làm ở04/P0.
- 66,33−63,21=3,12 là OPD **và** tăng seed; cùng2seed OPD tăng1,22, từOPD2seed lên7seed tăng1,90. Các chênh quan sát này không chứng minh hiệu ứng cộng được ở round khác.

Không có score mới nào được tạo trong phiên phản biện. Live log chứng minh công việc đang tiến triển, chưa chứng minh recipe mới thắng.
