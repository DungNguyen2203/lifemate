# 04 — Đánh giá sau OPD, thời gian trước chất lượng

Bản này thay toàn bộ gate G0/G1/G2 cũ. **Không còn “Δ453≥+2 ⇒ full-data Evidence Planner”.** Phân biệt ba câu hỏi: lỗi nào còn tồn tại sau OPD; queue OFF có đáng làm một candidate; candidate đóng băng có đủ bằng chứng thay bản chính không. Trả lời câu trước không tự trả lời câu sau.

> **Cập nhật 07/11:** [11](11-current-roadmap.md) là quyết định selection/queue hiện hành. Tái dùng #357/#361 và11118 trước, không lặp audit/flag/job để khớp checklist 05/11. Các mục sampling dưới đây áp dụng cho phép đo bổ sung nếu thực sự cần.

## 1. Manifest đủ dùng, không thành phase riêng

Bổ sung vào [#249](https://github.com/DungNguyen2203/lifemate/issues/249) khi bắt đầu audit, tham chiếu [01](01-audit-baseline.md) và [08](08-feedback.md):

- Code SHA, weights/soup constituents + hash, base revision, tokenizer/config hash; r16/alpha32; ASR7244 và mask dữ liệu ASR đã thấy nếu tính generalization.
- Config đúng public9731: v3/greedy/448/retry1/think0=64/snaps bốn loại; các flags/cache/steps/budget khác lấy từ artifact, không defaults.
- Submission OPD7 đã được phiên07/11 copy và rehash, khớp SHA operator;634uniqueIDs,627ok/7step-limit,max28.598s. Xem12 để lấy hashes config/submission đã kiểm. Full weight/source freeze vẫn chưa đủ;634dòng không là634mẫu hoàn tất.
- Trace nguồn của từng episode: rollout checkpoint, round, base sample ID, original/synthetic app, prompt/config, teacher provenance. Dump10287 gồm4555episode,2139 trên biến thể theo feedback; không đồng nhất4555 với4555 mẫu độc lập.

Không yêu cầu retrain clean-fold hay rebuild manifest mọi job từ đầu để bắt đầu CPU audit. Thiếu trường nào cản kết luận nào thì ghi đúng trường đó; thiếu exact weights/config thì chưa chạy A/B.

## 2. CPU audit trên trace sau OPD

### 2.1 Sampling frame và chống chọn mẫu thuận lợi

1. Inventory trace OPD7 và OPD2 đã có, không đọc `*_environment/`. OPD2 rollout dùng OPD7 trên1220 record teacher-solved +1086 biến thể theo STATE: đây là tập có chọn lọc. OPD2 checkpoint đang train chưa có trace đánh giá thì không gọi dữ liệu rollout là “kết quả student vòng2”.
2. Tách **original-train** và synthetic; collapse nhiều episode về base ID trước khi lấy mẫu. Công bố số unique IDs có trace đầy đủ, thiếu trace, teacher-solved/unsolved và có/không raw queue metadata.
3. Khóa một mẫu tối đa120 base IDs lấy ngẫu nhiên từ original-train có trace, seed20261105, **trước khi xem loại lỗi/score**. Lưu IDs/hash/sampling procedure cục bộ. Nếu frame <120 thì dùng toàn bộ và báo n.
4. Thêm tối đa40 ca mục tiêu để tìm cơ chế (điều kiện, nhiều kết quả, write thừa, tính toán); báo riêng, không trộn chúng vào mean/headroom ngẫu nhiên. Biến thể cùng base ID không tạo “n” độc lập.
5. Model full1545 đã thấy train: mọi score ở đây là **diagnostic trên train**, không clean holdout. Ngay cả bootstrap đẹp cũng không thành bằng chứng generalization/public.

### 2.2 Bảng annotation mỗi mẫu

| Nhóm trường | Bắt buộc |
|---|---|
| Provenance | base ID, trace/run/checkpoint/config hash, original/synthetic, sampling stratum |
| Kết quả | proxy score đã có, actual SDK calls/hash, completed/step-limit/timeout/rejected riêng |
| Lỗi đầu tiên | step, loại lỗi chính; downstream errors phụ, không tính loss nhiều lần |
| Evidence tại prefix | user/history/observation index + JSON path/span; chỉ nguồn đã có trước quyết định |
| Có thể sửa không | supported / unsupported / uncertain, lý do và dữ kiện thiếu |
| Queue | confirmed hit / confirmed no-hit / unknown; chỉ kết luận hit nếu trace có nguồn đáng tin |
| Counterfactual giới hạn | call/branch đúng có thể xác định từ prefix hay phải đọc thêm; không execute nhánh thử trong cùng env |

Gold train chỉ để chấm và annotation ngoại tuyến sau khi predictions đã đóng băng. Không đưa gold/ref hash/expected call vào inference hay teacher input dưới nhãn “evidence”. Một sample nhiều lỗi chỉ có **một loss budget**. Nếu ASR làm mất thông tin cần thiết, không tính lỗi đó là evidence-planner sửa được mà không có nguồn khác.

### 2.3 Headroom, không bịa gain

Với N mẫu ngẫu nhiên có score (s_i), loss (l_i=1-s_i). Đặt (r_i=1) khi reviewer chỉ ra đầy đủ evidence trước lỗi và một sửa đổi khả thi, nếu không (r_i=0). Báo:

`H_supported = 100 × sum(l_i × r_i) / N`

Đây là **trần loss có cơ sở để nghiên cứu trên frame đó**, không gain đã đạt. Báo thêm loss uncertain riêng; ca thiếu score không âm thầm gán0 hay bỏ khỏi denominator: ghi số missing và khoảng nhạy cảm từ best/worst-case. Reviewer thứ hai kiểm tối thiểu20 ca bằng evidence, ghi disagreements trước khi chốt r_i. Không tự tạo subagent để thay review người vận hành.

Nếu H_supported<3 hoặc phần lớn lỗi cần thông tin chưa có: không mở evidence architecture. Nếu ≥3 nhưng frame biased: đủ để ưu tiên nghiên cứu, chưa chứng minh ≥3 public. Trước pilot rộng phải có frame bao phủ phù hợp hơn. Báo queue-attributable loss riêng, tránh lấy mọi lỗi điều kiện làm lỗi queue.

## 3. Một phép thử queue OFF được đăng ký trước

### 3.1 Khóa điều kiện

A=queue ON, B=OFF, cùng OPD7/config/ASR/code ngoài flag. Chỉ thử **một** B; không quét token cap/snaps/prompt cùng lúc. Code default ON phải pass focused tests và full suite khi triển khai. Hash config/diff/source được lưu trước khi chạy.

Mỗi arm/sample/run có ToolEnv riêng đúng SDK. Không reset/clone để lựa call tốt; không nhặt prediction tốt hơn giữa A và B để làm submission. Độc lập giữa run không cho phép replay history actions hay đọc state trực tiếp.

### 3.2 Timing-first trong một allocation có điều kiện

- Khóa32 stress IDs từ train bằng đặc tính đã biết trước B: audio/history dài, nhiều tool schema, baseline nhiều bước và ca có queue xác nhận. Không chọn theo lỗi B. Nêu overlap với120 ngẫu nhiên; stress không dùng làm ước lượng mean chất lượng.
- Chạy A và B cùng allocation/profile/backend, warm-up theo contract; cân bằng thứ tự A/B giữa ID nếu runner cho phép an toàn. Nếu chỉ chạy theo block, ghi rõ thứ tự và nhiễu thời gian; không so B mới với max28,6 lịch sử khác tải.
- Đo end-to-end từ phần input mà harness tính, gồm ASR/tool/transport; ghi p50/p95/p99/max, timeout, step-limit, generation/retry count. Token time riêng chỉ để giải thích.
- **Dừng B** nếu xuất hiện timeout mới, lỗi schema/SDK/contract mới, hoặc mẫu vượt30s. Nếu A cũng vượt thì allocation chưa đủ chứng minh tính khả dụng: sửa/kiểm lại điều kiện bằng quyền riêng, không tăng deadline.
- Guard: không mẫu B vượt30s, không timeout/contract regression mới. **Bỏ ngưỡng p95B≤p95A+0,5s trên32 mẫu** vì không ổn định. Báo paired per-ID time delta, p50/p95/p99/max và số>25s; n=32 không đủ ước lượng tail chắc chắn. A/A chỉ bổ sung nếu jitter quyết định pass/fail và còn budget; chưa đo A/A thì báo uncertainty, không đặt ngưỡng sau xem kết quả. Cùng job cũng không thay qualification BTC.
- Chưa qua stress thì không chạy phần chất lượng lớn hơn. Không thêm train để cứu ứng viên queue.

### 3.3 Paired diagnostic nếu còn ngân sách

Sau stress mới chạy A/B trên cùng tối đa120 original-train IDs đã khóa. Dùng lại kết quả stress cho IDs trùng **chỉ nếu điều kiện/run manifest đúng và cả hai arm đầy đủ**, không chọn kết quả tốt nhất từ nhiều lần. Prediction freeze trước scoring; dùng evaluator hiện hành.

Báo mean Δ, wins/losses/ties, CI90/bootstrap và P(Δ>0) bằng `training/compare_runs.py` khi mỗi row là một original base ID. Công cụ hiện tại bootstrap rowID; **chưa có groupbase bootstrap**. Nếu nhiều variants/base cần tiền xử lý aggregate+tests trước; không tuyên bố công cụ tự hỗ trợ. Báo sửa/hỏng theo loại lỗi, nhất là empty/ask/condition-false, và loss phát sinh do generation/tail tăng.

**Đủ để cân nhắc candidate**, chưa đổi bản chính, khi đồng thời:

1. Không phát sinh vi phạm contract/timeout; stress và diagnostic qua guard timing; report đủ các lỗi B làm hỏng.
2. Nếu có exposure đủ để paired diagnostic hữu ích: báo Δ/P/CI/harms và ít nhất một cơ chế sửa được xác minh. P≥0,8 cũ chỉ là thống kê hỗ trợ, không là bằng chứng generalization. Exposure quá ít thì dừng với kết luận thiếu bằng chứng; không chạy thêm để săn P. Không dùng outputdiff public hoặc timing<1s làm queue exposure.
3. Có thể hoàn tất đánh giá/release đúng lịch mà không chiếm chỗ OPD; owner duyệt candidate freeze.

Ngưỡng này là **đề xuất sàng lọc nghiên cứu**, không thay STATE §4 và không dự báo public. Nếu Δ≤0, guard fail hoặc hết2 slice-giờ: default ON, đóng thí nghiệm với kết quả âm/thiếu bằng chứng. Không tăng ngân sách để săn significance.

### 3.4 453 và public dùng thế nào

453 chỉ là regression screen tùy chọn nếu **còn trong tổng2 slice-giờ**, không là phase bổ sung bắt buộc. Với OPD7 full1545,453 đã nằm trong dữ liệu train; không gọi holdout. Không tái train801 chỉ để dựng gate cũ trong lịch final.

Chỉ sau khi candidate đã freeze trên train mới cân nhắc một lần xác nhận aggregate public theo quyền/quota/STATE hiện hành. Không xem nhãn public, không phân tích per-case để sửa rules, không biến public thành vòng tối ưu flag/prompt. Nếu chưa được phép nộp, chuẩn bị artifact và để owner thực hiện; thiếu điểm xác nhận thì chưa promote. Public tăng vẫn không chứng minh private; công bố giới hạn.

## 4. OPD vòng2/3 vẫn là đường chính

**Luật hiện hành:** giữ quyết định operator 04/11 — public cao hơn incumbent thì chọn về chất lượng, bằng/thấp giữ incumbent; không khôi phục gate+1.5/+2. Tách điều đó khỏi qualification để release và quyết định chi thêm GPU. R2+0.97 và bf16+0.94 đều là tăng quan sát nhỏ ở2seed; R2 đã được owner mở rộng, không có nghĩa phải mở rộng bf16. Chi tiết11§3 được khóa trước kết quả7seed tiếp theo.

| So sánh | Mục đích | Quy tắc |
|---|---|---|
| R2/R3 2-seed vs R1 OPD2-seed64,43 | Có đáng mở rộng recipe | Cùng2 seed/ASR/config; lấy kết quả đã có ở #249, không so2seed mới chỉ với7seed rồi kết luận recipe thua |
| 7-seed recipe thắng vs incumbent66,33 | Chọn bản chính | Chỉ nhận theo quyết định public hiện hành; aggregate xác nhận, không sửa theo từng public sample |
| Queue OFF trên OPD7 | Tách effect inference | Giữ weights cố định; không gộp với R2/R3 ngay |
| Queue OFF trên recipe mới | Interaction | Chỉ nếu OFF đã đủ bằng chứng và còn ngân sách/lịch; cần paired check lại, không giả gain cộng dồn |

Không hiểu `kd_weight:0.0` trong log header là “OPD không dùng KD”: code `train_planner.py` ép weight1 khi `opd_records` và teacher có mặt. `chain_fingerprint` hiện chỉ tổng số chain/token/target; bằng nhau **không chứng minh** prefix giống byte/token. Những giới hạn này phải được lưu trong provenance, không sửa trainer trong task docs.

## 5. Khi nghiên cứu hướng3 về sau

Pilot chất lượng đầu tiên phải gồm OPD-only và ứng viên giữ OPD; cùng base/ASR/data/seed budget, báo riêng tổng tokens/updates và compute. Nếu thêm tác vụ phụ thì có control dùng compute thêm cho OPD-only để tách effect tài nguyên. CE-only dùng kiểm codec, không là đối chứng deploy.

Giữ phân chia lineage cho app/audio chưa thấy trong nghiên cứu mới; teacher selection, synth descendants và ASR-seen mask phải thuộc train tương ứng. Không gọi kết quả full1545 là clean bằng cách đổi tên split. Chỉ xây lại clean study khi có tài nguyên riêng sau final.

Phiên07/11 đã kiểm lại artifact integrity/timing lịch sử, chưa đo gain queue/evidence/90 mới. [09](09-feedback-response.md) giải thích các kết luận định lượng không nhận nguyên văn từ feedback.
