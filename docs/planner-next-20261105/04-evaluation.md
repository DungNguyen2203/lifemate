# 04 — Kiểm chứng giả thuyết và chọn ứng viên

Mọi ngưỡng trong tài liệu này là **gate đầu tư nghiên cứu đề xuất**, cần decision khi áp dụng; không tự thay luật chọn bản nộp trong STATE. Không có điểm mới được tạo ở phiên lập kế hoạch.

## 1. Lineage trước metric

**OPD7 public train full1545 không còn clean dev trong1545.** Đo lại nó trên 453/291 chỉ là chẩn đoán in-sample, không chứng minh tổng quát hóa. Không fine-tune planner mới từ full1545 OPD7 rồi gọi453 là held-out. Cả teacher, ASR, augmentation và KD dump đều phải có manifest train IDs.

| Tập | Vai trò được phép | Cách báo |
|---|---|---|
| Fold train 801, app_holdout10 | Annotation, pilot, train planner/teacher của đối chứng | Không báo train score là validation |
| Rest453, SHA prefix61874492 | Gate chính **sàng lọc**, model train 801 | Đã được nghiên cứu nhiều lần; không gọi pristine test |
| App-heldout291, SHA prefix03ac855e | App lạ, kiểm regression | Không gộp với persona dev 291 khi chưa de-duplicate |
| Persona dev 291, SHA prefixe0c40d1b | Giọng/persona theo manifest ASR | 150ID có trong foldtrain801; chỉ141 ngoài foldtrain dùng kiểm planner-generalization |
| Giao66 | Cả planner và ASR6462 chưa học ở thí nghiệm cũ | **Tính lại giao cho từng checkpoint**, không tái dùng nhãn clean66 cho mọi model |
| Full1545 | Train bản final sau recipe freeze | Từ thời điểm này không chọn recipe bằng train/dev ấy |
| Public634 | Inference + xác nhận ứng viên đã freeze theo quyền đang có | Không nhãn hóa, không phân tích lỗi bằng state ẩn, không train/tune sample-level |

Giữ split hiện có để không tiêu tốn thêm vòng thiết kế. Không đề xuất split mới trong critical path. P0 ghi mức đã tiếp xúc gold của từng tập; đây là hạn chế thực nghiệm không thể “rửa sạch” bằng đổi tên folder. Nếu muốn holdout mới/cross-fit lớn, cần decision riêng và thời gian đủ.

`check_eval_ids.py` hiện kiểm train logs/soup membership nhưng không bao hết teacher/synthetic ancestry. Task P0.1 phải bổ sung **manifest kiểm bằng báo cáo**, P2 builder từ chối teacher/full-data dump có liên hệ tới dev target. Một model teacher học heldout rồi annotate train cũng làm yếu chứng cứ generalization; dùng teacher train 801 cho thí nghiệm khoa học, full teacher chỉ dùng giai đoạn final sau freeze và ghi khác biệt.

## 2. Baseline đối chứng

- **B-public:** exact OPD7/9731, chỉ bảo đảm artifact/release và chẩn đoán; không là baseline clean dev.
- **B-fold:** Qwen3.5 cùng base, recipe B+OPD đã khóa, **chỉ801** trong toàn lineage, teacher chỉ801, cùng ASR và serializer. Tái dùng artifact hợp lệ nếu #249 có đủ chứng cứ; thiếu thì phải train, không gắn nhãn clean cho artifact không rõ.
- **C-fold:** giống B-fold ở data, updates, seed, ASR, budget; khác duy nhất intervention cần đo. Hai seed cố định20261105/20261106 cho xác nhận; nếu tái dùng seed cũ thì ghi cặp và dùng đúng seed đó cho C.
- **B-data:** call-only được train trên cùng examples/teacher như C có plan. Đây là đối chứng để phân biệt lợi ích dữ liệu với architecture.

Không dùng B62,38 hoặc teacher75,05 từ lịch sử làm đối chứng trực tiếp khi đổi ASR/recipe/hardware. Báo các con số đó ở cột historical reference thôi.

## 3. Phép thử rẻ nhất có thể bác bỏ hướng chính

### G0 — CPU evidence sufficiency, trước GPU

Đọc trace train 801 đã có, cùng code/checkpoint với nguồn công bố; không chạy SDK và không sửa predictions. Lấy120 mẫu bằng quy tắc hash ID seed 20261105 đã công bố trước xem lỗi; báo thống kê phân bố. Bổ sung tối đa40 failure mục tiêu có điều kiện/đa ý để phát triển, **không trộn** vào ước lượng prevalence. 20 mẫu đúng từ 120 để kiểm tránh phá hành vi tốt.

Đối với từng failure, reviewer ghi: điểm mất; input/observation nào thực sự có trước bước lỗi; source nào có thể bind; có cần nghe lại/oracle/future state hay không; sửa lỗi có cứu cả mẫu hay còn lỗi khác. Gold chỉ để chấm chẩn đoán sau predictions. Artifact chỉ lưu local/Datastore ignored; báo tổng hợp trong issue.

**Go** khi ≥90% annotation mục tiêu có evidence hợp lệ, và optimistic recoverable loss từ 120 ngẫu nhiên ≥3 điểm (tính100×tổng phần mất có thể sửa/120). Đây là **ước lượng trần lạc quan**, không expected gain. Có ≥10case mục tiêu khác nhau và mẫu âm/đúng để kiểm false-veto. **Stop** nếu cần hidden/future evidence, coverage quá ít, hoặc lỗi chính đã được OPD giải hết. Khi ít trace hợp lệ, trạng thái là “thiếu evidence”, không kết luận kiến trúc thua.

### G1 — Lát dọc có model, timebox48h sau bắt đầu P0

Thử60 train diagnostic (tối đa40 failure mục tiêu +20success), mộtenv/mẫu/run. Trước tiên chạy resolver/ledger trên **recorded prefix** không dispatch để xác định false-veto; sau đó pilot CE ngắn (tối đa200 optimizer steps, một seed, normal allocation) rồi **closed-loop** cùng60. So C với B-data cùng số updates/examples; không dùng teacher-forced accuracy thay closed-loop.

**Go** nếu C cứu thêm ≥6/40 failure, phá ≤1/20 success, không có forged evidence/call/hash, plan parse≥99% proposals, false-veto ở audit≤1%, và đủ dự toán context/latency. Đây là gate feasibility trên train, không chứng cứ final gain. Nếu không qua trong48h compute khả dụng hoặc trước hết 07/11, giữ hướng2 cho final; nghiên cứu dài hạn có thể tiếp tục sau thi.

## 4. Ma trận ablation tối thiểu

Thứ tự tuần tự; không chạy mọi tổ hợp. Chỉ mở dòng sau nếu gate trước qua.

| ID | So sánh | Tách điều gì | Tập / seed | Gate |
|---|---|---|---|---|
| E0 | B-fold exact reconstruction | Đúng config và lineage | 453+291;2 seed nếu phải retrain | Manifest đầy đủ,0overlap trái phép; số cũ chỉ tham khảo |
| E1 | B-data vs plan-token model, **checks advisory** | Học plan có ích hơn cùng dữ liệu call-only? | Train pilot60;1 seed | G1 |
| E2 | Plan model với parse/resolve/schema bắt buộc vs cùng model thêm dependency/predicate/commit checks | Giá trị riêng của các check bổ sung; resolver có ở cả hai arm | 453+291; cùng checkpoint/seed | Δ453>0;0forged sources; không tăng false-veto ngoài gate |
| E3 | E2 vs call-only B-data | Gain tổng của architecture | 453+291;2pairedseeds | G2 bên dưới |
| E4 | E3 CE vs CE+OPD evidence prefixes | On-policy giúp state mới không? | Cùng data budget;2 seed chỉ nếu E3qua | Không chọn qua training loss; Δpaired và tail |
| E5 | E4 vs E4+#320/#325 component đã thắng | Interaction augmentation, tránh cộng gain trùng | 453+291; ít nhất 1pairedseed, xác nhận2 nếu gain nhỏ | Không tụt ở cả tổng và lát khó |
| E6 | ASR vs gold transcript, cùng planner | Headroom speech còn bao nhiêu | Chỉ eval train-heldout, tách ASR-unseen | Diagnosis, không submission |
| E7 | ASR candidate thật vs7244 | Có đáng đổi ASR? | Chỉ khi E6 gain≥3 trên mask sạch và ứng viên có provenance | E2E gain, entity-error,tail; nếu không đủ giờ thì bỏ |

“Gold transcript” chỉ là run chẩn đoán có nhãn rõ, không đầu vào hệ dự thi. Không dùng result E6 làm predicted final score. Các oracle intervention/recorded-prefix không chạy nhánh thay thế của SDK. Closed-loop A/B là các run riêng đầy đủ, không lựa chọn đáp án tốt nhất từng mẫu để tạo submission.

### G2 — Xác nhận trước full-data

Ba điều kiện cùng đạt:

1. Trung bình hai seed Δ453≥+2 điểm so matched B-data, **cả hai seed Δ>0**; paired bootstrap mẫu P(Δ>0)≥0,90 cho mỗi cặp; app-heldout291 không tụt quá1đ trung bình. Đây là screening bar, không khoảng tin cậy bao được mọi training randomness.
2. Lát conditional/multi-intent/ambiguity có xu hướng đúng cơ chế; false-veto≤1% trên mẫu được audit,0future/gold leakage,0fabricated log/hash. Empty/OOS và nhóm originally-correct không có regression lớn bị che bởi macroaverage. Mỗi lát n<20 chỉ báo count, không kết luận thống kê mạnh.
3. Tất cả model/context/time gates hợp lệ; MIG không tăng tail quá2s so matched baseline; chưa có A30 thì chỉ “research candidate”, không “final qualified”.

Nếu một seed thắng một seed thua, tối đa chạy **seed 3 theo kế hoạch định trước**, không tiếp tục đến khi p đẹp. Nếu meanΔ<2, ưu tiên hướng2 trừ khi sửa được vi phạm runtime quan trọng mà không giảm chất lượng. Nếu p đẹp nhưng lineage sai, **loại kết quả**, không nới tiêu chuẩn.

## 5. Scorecard mỗi run

Lưu `manifest.json`, `eval.json`, `predictions.jsonl`, `journal.jsonl`, `timing.json`, `errors_taxonomy.json`, `lineage.json`, `source_audit.json`, `comparison.json` dưới run directory ignored. Chỉ summary/command/hash đi vào issue/repo.

| Nhóm | Chỉ số bắt buộc |
|---|---|
| Chất lượng chính | Mean proxy×100, hash accuracy, exact ask+args, matched-call precision/recall; CI90, wins/losses/ties |
| Lát khó | App-heldout, persona/ASR-unseen, ≥3goldcalls (eval-only), multi-intent, conditional, ambiguous, empty/OOS, long audio/history |
| Cơ chế | Evidence path valid, future-ref count, unresolved goal, false-veto, correct→wrong, read thừa/thiếu, wrongwrite |
| Tốc độ | ASR/prefill/decode/tool riêng; p50/p95/p99/max per-sample; generation count, tokens, step-limit/timeout riêng |
| Hợp lệ | SDK actual-call equality, rejected-call retention, hash provenance, no environment reads, offline, totalparams/context |
| Tái lập | SourceSHA, configSHA, modelSHA, tokenizer, dataset/split hash, runseed, GPU/MIG, libraries, jobID |

Nếu `journal` thiếu evidence để phân loại, ghi unknown, không đoán từ gold. Lỗi nhiều nguyên nhân được gắn tags nhưng chỉ một bucket chính để tổng điểm không cộng trùng. Báo overlap ASR/planner bằng paired intervention, không cộng cả WER-loss và args-loss.

## 6. Mốc chất lượng đến90

| Quan sát sau freeze | Kết luận được phép |
|---|---|
| Pilot thắng, G2 chưa có | Có khả năng triển khai, chưa chứng minh hơn baseline |
| G2 thắng, full-data/public chưa xác nhận | Có research candidate; offline không dự báo chắc mức tăng public |
| Public cao hơn 66,33 với artifact hợp lệ | Theo luật hiện tại, ứng viên public tốt hơn; private vẫn chưa biết |
| Public khoảng70, residual còn20–30đ ở hard slices | Giữ mục tiêu90 nhưng không tuyên bố có đường đã kiểm chứng |
| Cả app lạ, giọng mới và tổng chất lượng tiến gần90, residual≤10 ở kiểm chứng độc lập | Có thêm bằng chứng mục tiêu90 khả thi; vẫn không bảo đảm final |

Không đặt các đích “OPD+3, ledger+8, ASR+6, synth+7 =90”. Đo cấu hình kết hợp; khi cùng cứu một sample, lợi ích chỉ tính một lần. Không dựng xác suất đạt90 khi chưa có mô hình dự báo được hiệu chuẩn.

## 7. Lệnh kiểm chứng

Lệnh hiện có (chạy trong môi trường dự án; HPC chỉ trong Slurm allocation, không login node):

```text
python -X utf8 -m unittest discover -s tests -t .
python -X utf8 training/check_eval_ids.py --llm-run <fold_run> --ids data/app_holdout10_rest453/split.json --src <checkout>
python -X utf8 training/compare_runs.py --a <baseline>/eval.json --b <candidate>/eval.json --samples 10000 --seed 20261029
```

Các lệnh có `<...>` là **template**, phải thay bằng đường đã kiểm. `check_eval_ids` không thay thế audit ASR/teacher/synth ancestry. CLI mới `training/audit_plan.py` và `training/compare_plan.py` phải được triển khai/test ở P0/P3 trước khi có lệnh chạy; không tuyên bố chúng đã tồn tại. Lệnh submit cụ thể được ghi trong issue phase sau live preflight, không đoán endpoint/account/jobID ở tài liệu này.
