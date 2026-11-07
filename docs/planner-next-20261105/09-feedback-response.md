# 09 — Xử lý feedback: sửa gì, không nhận gì và vì sao

> **Snapshot lịch sử05/11.** Hiện trạng07/11, disposition Claude và kết quảR2/bf16 ở[11](11-current-roadmap.md); hashes đã recheck ở[12](12-release-freeze.md). Những câu “chưa có kết quả/chưa triển khai” bên dưới chỉ mô tả thời điểm snapshot, không là chỉ thị hiện hành.

> **Hiệu chỉnh F2/F9:** cờ `queue_turns` đã merge PR360. OFF gần cấu trúc train một-call sau observation; chưa chứng minh tốt hơn và chưa đo exposure. Hai dẫn chứng augfix+6.98 vàthink0+augfix+3.74 trong08 cùng dẫn tới một submission finalv4, không phải hai public độc lập; kết luận453yếu còn được hỗ trợ bởi đảo chiềuA/B vàRFT. Giữ08nguyênbyte; không nhận ngưỡng public mới trái quyết định04/11.

**05/11/2026 tối, issue [#352](https://github.com/DungNguyen2203/lifemate/issues/352).** Đọc toàn bộ[08-feedback](08-feedback.md), kiểm main27aa9b5/STATE/issue OPD, đọc config và log server bằng thao tác read-only, kiểm lại paper về distillation. File08 giữ nguyên.

**Kết luận đổi:** hướng2 — OPD vòng2/3 + soup — là đường chính tới16/11. Evidence Planner hướng3 không còn trên lịch final. Audit post-OPD và một queue-OFF ablation có điều kiện là hai phần giữ lại. Đây là quyết định của bản kế hoạch, chưa phải phê duyệt thực thi hay thay bản nộp trong STATE.

## 1. Các sự thật cần sửa

| Ý trong08 | Xử lý | Bằng chứng và thay đổi |
|---|---|---|
| OPD7 r16/alpha32, không phải rank32 | **Nhận, đã sửa** | Đọc adapter config9334/9729 và B8320; PR351 cũng sửa STATE. 01/03/04 không còn rank unknown hoặc đề nghị chọn lại rank |
| Submission đã có full SHA/634 dòng/627ok/7step-limit/max28,6s | **Nhận với nhãn provenance** | Ghi đủ SHA và số liệu operator báo trong01/04. Chưa tự rehash file trên máy viết plan nên không nhận là “tôi đã tái lập”. 634 dòng không chứng minh634unique IDs/hoàn tất nếu chưa kiểm riêng |
| Config đúng public9731 và script đã có | **Nhận, kiểm độc lập phần config** | Đọc artifact config9731: soup9730,v3,greedy,448,retry1,think0=64,snaps4,prefix-cacheoff. Script/env là nguồn operator ở08. Note weights8005 vẫn stale nên không dùng note thay weights thực |
| Round2 dump xong, train→soup→public; teacher còn chạy | **Nhận trạng thái có timestamp, không nhận ETA như sự thật** | Live kiểm tối05/11 khớp dump đã hoàn tất và train/teacher đang chạy. Chưa có public round2; 06 đổi lịch sang event-driven. “Trưa06/11” là dự báo, không kết quả |
| Dataset root operator vẫn ởE: | **Nhận, sửa phân biệt host** | 01 tách root operator với root máy viết plan. Không chuyển/migrate/copy dữ liệu và không đọc môi trường |

Full SHA operator cung cấp: `2d56c576a30e987405d795b4720ee1fe5758f8561be823a31f8f668a23386498`. Không dùng hash này để suy rằng runtime/config mọi lần chạy đều giống nhau.

## 2. Sáu phản biện chính

| Phản biện | Quyết định | Sửa cụ thể / phần không nhận nguyên văn |
|---|---|---|
| Thêm `<plan>` mất tương thích KD, OPD bị đẩy quá muộn | **Nhận hoàn toàn về thiết kế đối chứng** | Bỏ CE-first architecture khỏi final; nghiên cứu tương lai phải giữ OPD từ pilot đầu. R-A dùng task phụ train-only, R-B dump teacher đúng prefix mới. Không dùng counts fingerprint làm bằng chứng token parity |
| “Phải bù khoảng3 điểm mới hòa” | **Không dùng như effect size OPD thuần** | 66,33−63,21=3,12 gồm OPD và seed2→7. Cùng2seed OPD64,43−B63,21=1,22; OPD7−OPD2=1,90. Căn cứ vẫn đủ để giữ incumbent mạnh nhất, nhưng không thể gán cả3,12 cho một can thiệp |
| Gate453+2 không dự báo public | **Nhận, bỏ gate cũ** | 04 không còn dùng453 để cấp ngân sách full-data. OPD7 full1545 khiến453 là train diagnostic. Bootstrap chỉ mô tả paired sample, không bảo đảm public. Candidate phải freeze trước xác nhận aggregate theo quyền/STATE |
| Predicate false hard-veto mâu thuẫn advisory | **Nhận, loại khỏi final** | 03 bỏ hard semantic veto và không viết resolver mới. Numeric check đúng không cứu predicate diễn giải sai; future design shadow trước, đo false-veto. Giữ schema/SDK checks hiện hữu |
| Tail28,6/30s, token160/96 chưa đo | **Nhận, đưa timing lên trước quality/training** | Bỏ token cap tự đặt khỏi candidate; queue stress32 trước paired120. Hướng3 protocol mới phải có latency evidence trước long train; untrained/forced-token probe không chứng minh planner hợp lệ |
| “Mỗi timeout mất trọn điểm” | **Không nhận như quy luật tuyệt đối** | Runtime giữ partial SDK log/hash. Tùy final state/calls, scorer có thể0 hoặc còn điểm; timeout vẫn là regression cần chặn. Không đánh tráo “đủ dòng” với “hoàn tất” |
| Không còn slot,80–100sliceh làm chậm OPD | **Nhận về ưu tiên; giới hạn khẳng định thời gian** | Live snapshot có đủ3job chạy. Bỏ ngân sách architecture; queue≤2sliceh chỉ khi slot không trì hoãnOPD/release. Không suy snapshot hiện tại chứng minh kín chắc chắn tới10/11 |
| Sáu module + nhiều train phases quá sát hạn | **Nhận, viết lại toàn bộ phase** | P0 audit;P1 queue flag/metadata;P2 probe;P3 nhận OPD;P4 release;P5 lưu nghiên cứu. No queue evidence/slot ⇒ bỏ nhánh, không cản OPD. Giữ mục tiêu freeze15/11, Docker16/11 |

Hai hàng hiệu chỉnh định lượng làm bảng có hơn sáu dòng; chúng tách rõ ý chính hợp lý khỏi kết luận quá mạnh, không phủ nhận rủi ro tác giả nêu.

## 3. Ba phần giữ lại, nhưng làm rõ cách thực hiện

### CPU audit post-OPD

Nhận đề xuất và thay toàn bộ entry gate. Bổ sung sampling frame: rollout round2 là OPD7 trên teacher-solved records +synthetic, không phải kết quả model round2 đã train xong. Mẫu ngẫu nhiên ≤120 originals tách khỏi≤40 targeted; variants collapse theo base ID. Đếm loss một lần ở lỗi đầu tiên, chỉ nhận evidence có trước lỗi; nếu ASR đã mất thông tin thì không coi evidence resolver chắc sửa được.

Không đủ raw generation để xác định queue-hit thì ghi unknown. Không dùng llm_time nhỏ để suy queue. Chưa chạy audit này trong phiên sửa docs nên **chưa có số post-OPD headroom mới**.

### Queue OFF, cùng weights

Nhận làm thử nghiệm inference duy nhất, không thêm protocol/train. Đã đọc code: `output_contract.queue` là mô tả; phải thêm flag thực và tests. OFF vẫn validate cả generation như ON, trả call đầu, bỏ tail chưa execute, generate lại khi có observation thật. Retry/decoder/snaps/prompt/budget giữ nguyên.

Không nhận giả định “rẻ nên chắc nên bật”: thêm generation có thể tăng tail và làm state distribution xấu hơn. Thứ tự là tests → stress → diagnostic → candidate freeze → xác nhận theo quyền. Cap2sliceh bao cả probe; không đủ dữ liệu là inconclusive. Không lấy GPU của OPD để chạy cho hết bảng.

### Manifest

Nhận việc thu gọn: dùng các facts đã có, chỉ bổ sung thiếu trong#249. Không mất một phase để “khám phá lại” rank/SHA/config. Vẫn cần source/hash/frame provenance cho từng A/B; đó là kiểm reproducibility tối thiểu, không yêu cầu tái train cleanfold trước final.

## 4. Ba điều kiện mở lại hướng3

| Điều kiện trong08 | Giữ thế nào | Giới hạn bổ sung |
|---|---|---|
| Sau OPD còn≥3 điểm sửa được bằng evidence trước lỗi | Giữ làm threshold sàng lọc research | Đây là headroom trên frame audit, không gain chắc đạt/public. Teacher-solved frame cần báo bias và missing coverage |
| `<plan>` tail max≤28s | Giữ cho nhánh có plan ở inference | Phải đo protocol hoạt động thực, không chỉ token giả; H200 không chứng nhận A30. Nhánh train-only không có plan tokens ở test nhưng vẫn cần timing call mới |
| Giữ OPD bằng dump mới hoặc plan train-only | Giữ, đưa lên đầu pilot | Prefix/token-mask parity phải kiểm thật; aggregate fingerprint hiện tại chưa đủ. Task phụ vẫn có thể gây forgetting, cần OPD-only control |

**Hạn10/11 là điểm đóng nhánh cho kỳ thi, không là lệnh cố làm architecture cho kịp.** Đủ ba gate vẫn cần tài nguyên riêng/decision và review trước khi nghiên cứu; không tự lấy lại80–100sliceh. Hướng3 được lưu như giả thuyết, chưa bị kết luận vô dụng.

## 5. Research và kiểm source bổ sung

- [GKD, ICLR2024](https://proceedings.iclr.cc/paper_files/paper/2024/file/5be69a584901a26c521c2b51e40a4c20-Paper-Conference.pdf): hỗ trợ lý do học trên student states; code local xác nhận KD gắn chuỗi token. Paper không chứng minh gain cho protocol LifeMate mới.
- [Distilling step-by-step, Findings ACL2023 §3.2](https://aclanthology.org/2023.findings-acl.507.pdf): rationale như tác vụ phụ riêng, không cần rationale ở test. Bổ sung R-A để tránh mặc định trả chi phí plan tokens. Benchmark T5/NLP khác tool agent; không đưa thêm train vào final vì paper.
- [planner.py](https://github.com/DungNguyen2203/lifemate/blob/27aa9b5/src/lifemate/planner.py): xác nhận queue/success checks, whole-turn validation, retries và need for real flag.
- [inference.py](https://github.com/DungNguyen2203/lifemate/blob/27aa9b5/src/lifemate/inference.py): xác nhận giới hạn recorder và partial log/hash.
- [train_planner.py](https://github.com/DungNguyen2203/lifemate/blob/27aa9b5/training/train_planner.py): fingerprint chỉ đếm totals; log header `kd_weight=0` không đồng nghĩa OPD loss bỏ KD. Không sửa trainer trong task này.
- Nghiên cứu repo đội khác giữ nguyên commit/nguồn trong02; không có bằng chứng mới họ vượt66,33 cùng điều kiện. Không chạy lại/đọc code branch chưa merge của đồng đội.

Các nguồn paper hỗ trợ lựa chọn cơ chế; quyết định ưu tiênOPD dựa chủ yếu trên bằng chứng LifeMate và chi phí cơ hội hiện tại.

## 6. File đã đổi và điều giữ nguyên

| File | Thay đổi |
|---|---|
| README | Hướng2 chính; hướng3 hoãn; mô tả90 không thành cam kết |
| 01 | Rank/config/SHA/host facts, OPD thành đường chính, bổ sung KD/queue/frame caveats |
| 02 | Phân loại research hoãn, thêm paper train-only auxiliary, không gán paper gain choLifeMate |
| 03 | Thiết kế queue cụ thể; bỏ hard semantic veto; hai nhánh evidence tương lai |
| 04 | Audit post-OPD, timing-first, paired diagnostic, same-seed OPD, không gate453+2 |
| 05 | Sáu phase/15 task S/M có AC/dependencies/verification/checkpoint/rollback |
| 06 |0GPU architecture,≤2sliceh queue có điều kiện, ưu tiênOPD và release |
| 07 | Tách audit lịch sử khỏi kiểm mới, cập nhật known/unknown và verification |
| 08 | **Giữ nguyên từng byte**, không sửa lời feedback |
| 09 | Bảng giải trình này |

Giữ nguyên source pipeline, weights, dữ liệu, STATE hiện hành, job đang chạy và file ngoài scope. Không xác nhận90, không tự bậtqueueOFF, không coi research plan là quyền submit/cancel job.

## 7. Điều vẫn chưa có câu trả lời

Post-OPD còn bao nhiêu loss do queue/condition; OFF có thắng và đủ nhanh không; round2/3 có hơn64,43 cùng2seed không; artifact cuối đạt timing A30/harness BTC không. Các câu này cần task thực thi tương ứng, không thể giải bằng chỉnh Markdown. Plan mới đặt đúng thứ tự để biết sớm, dừng rẻ, và không đánh đổi đường OPD đang có bằng chứng.
