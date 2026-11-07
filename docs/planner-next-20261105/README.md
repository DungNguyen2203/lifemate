# Planner kế tiếp: lộ trình từ public 66,33 sau phản biện

**Cập nhật 07/11/2026: chọn hướng 2 — OPD vòng 2/3 + soup.** Incumbent vẫn OPD7 66.33, queue ON. Đã có R2 hai seed 65.40 và teacher bf16 65.37; pipeline R2 bảy seed đang chạy. Cờ queue OFF đã merge PR360;11118 completed và đã thu artifact, chưa có score để chọn. Hướng 3 tiếp tục nằm ngoài critical path final.

**Đọc [11 — Quyết định/bằng chứng hiện hành](11-current-roadmap.md), [05 — Năm phase thực thi](05-phases.md) và [12 — Hồ sơ freeze/release](12-release-freeze.md) trước.** Task hiện tại [#367](https://github.com/DungNguyen2203/lifemate/issues/367), một branch `codex/planner-improvements`. C1 kiểm live07/11 13:40 ICT:11118 completed13:24:23,634unique/8step-limit/0timeout, p95/max16.601/24.945s;10747running,10748/49 và10516/17held,10751/10519dependency. Không submit job mới. [D2/E1inputs](13-qualification-inputs.md) bổ sung sourcebundle pin8249bef+overlay,32wheelhashes và payloadhash chưa chạy; vẫn thiếu fullLLMchecksum, originalsource/dependencyreceipt, completebinarylock và qualificationBTC. Không đổi runtime hoặc buildimage.

Lịch sử bản sửa05/11: [#352](https://github.com/DungNguyen2203/lifemate/issues/352). Mốc kiểm lại: main `27aa9b5`, sau [PR351](https://github.com/DungNguyen2203/lifemate/pull/351). Nghiên cứu ban đầu ở [#345](https://github.com/DungNguyen2203/lifemate/issues/345), decision cần cập nhật phạm vi ở [#348](https://github.com/DungNguyen2203/lifemate/issues/348). Source anchors lịch sử trong01/02 vẫn pin commit đã đọc; bằng chứng mới được tách rõ.

## Quyết định và phạm vi

| Hướng | Quyết định hiện tại | Căn cứ |
|---|---|---|
| 1. Thay baseline/pipeline | Không chọn | Chưa có hệ thay thế vượt OPD7 cùng điều kiện; phải kiểm lại model, speech, runtime và giới hạn thi |
| **2. OPD + soup trên hệ hiện có** | **Đường chính tới 16/11** | OPD 2 seed64,43; OPD 7 seed66,33. Pipeline vòng2 đang chạy, giữ protocol và đầu tư dữ liệu đã có |
| 3. Planner mục tiêu/evidence/protocol mới | Hoãn khỏi final; lưu giả thuyết nghiên cứu | Chưa chứng minh gain sau OPD; prefix mới cần KD tương thích, tail chưa đo, nhiều module và cạnh tranh GPU |

Giữ PhoWhisper-large7244, Qwen3.5-4B, rank16/alpha32, promptv3, think bước0 budget64, greedy, max_new_tokens448, retries1 và snaps hiện hành trong đối chứng. Bản OPD7 66,33 là mốc bảo đảm; vòng2/3 chỉ thay khi có kết quả đáp ứng quyết định hiện hành của STATE. “Soup7” là đích mở rộng **sau khi recipe thắng ở so sánh cùng số seed**, không phải tự động train thêm.

Hai phần bổ sung được tiếp nhận theo hiện trạng:

1. **Audit CPU trên trace sau OPD**: xác định lỗi đầu tiên, bằng chứng đã có trước lỗi, queue có thực sự liên quan không, và loss còn có thể sửa. Dùng artifact đã có; thiếu trace ghi unknown.
2. **Một ứng viên queue OFF trên đúng weights OPD7**, không retrain, không thêm `<plan>`, không thay prompt/decoder/snaps. Tiếp nhận PR360/run11118 đã có; chỉ bổ sung phép đo còn thiếu theo11§4. Ngân sách GPU bổ sung của#367 tối đa2 slice-giờ khi có slot phù hợp; usage11118 của#359 báo riêng, không ghi toàn chương trình là≤2h. Không đủ thời gian/tài nguyên thì bỏ ứng viên, đường OPD vẫn tiếp tục.

**Lý do đổi quyết định:** bản cũ đặt lợi ích kiến trúc chưa đo lên trước bằng chứng public của OPD, dùng gate453 quá mạnh và dời việc bảo toàn OPD tới cuối. Timebox48h không hoàn lại GPU/thời gian đã lấy khỏi đường chính. Sửa cả đối chứng, lịch, ngân sách và tiêu chí dừng; không chỉ đổi tên hướng.

## Những điểm feedback được giữ có điều kiện

- Prefix đổi làm logits KD cũ không còn đúng điều kiện. Tuy nhiên “mất khoảng3 điểm” không phải effect size OPD thuần: 66,33−63,21=3,12 còn gộp tăng số seed; đối chứng2 seed ghi nhận +1,22. Không cộng các hiệu ứng thành dự báo.
- Queue OFF khớp cấu trúc train một call sau observation hơn multi-call tail. Đây chưa là bằng chứng tăng điểm: tần suất multi-call chưa đo, generation và trạng thái visited có thể đổi; timing vẫn phải kiểm.
- Snapshot server cho thấy tài nguyên đang kín, không chứng minh lịch kín chắc chắn tới10/11. Lịch mới dựa vào kết quả/slot thực, không ETA cố định.
- Timeout có thể làm mất điểm nhưng không mặc nhiên0 mọi mẫu: runtime giữ partial SDK log/hash. Phải báo score thực và trạng thái hoàn tất riêng.
- Bằng chứng về semantic guard đủ để bỏ hard veto khỏi đợt này; chưa đủ để kết luận mọi thiết kế evidence tương lai đều vô ích.

Đối chiếu từng ý, phần nhận/không nhận và lý do nằm ở [09 — Phản hồi sau chỉnh sửa](09-feedback-response.md).

## 90 điểm vẫn là mục tiêu, chưa phải dự báo

Public66,33 là số repo/operator ghi nhận, không phải lần chạy mới của phiên này. Tới90 cần +23,67 điểm, tức giảm70,30% loss hiện tại. Bảy dòng step-limit chỉ cho trần1,10 điểm nếu mỗi dòng từ0 lên1; sửa queue cũng không thể mặc định thu toàn bộ trần này.

Trước16/11: tối đa hóa cơ hội tăng điểm bằng OPD/soup đã có bằng chứng, giữ release an toàn. Sau đó: dùng audit post-OPD để quyết định có mở hướng3 hay cần dữ liệu/ASR khác. Các mốc70/80/90 phải là **kết quả quan sát độc lập**, không được điền bằng tổng gain dự kiến. Nếu không có dữ liệu chứng minh còn ≥23,67 điểm có thể sửa trong điều kiện đánh giá phù hợp, kết luận đúng là chưa có lộ trình được xác thực tới90.

## Thứ tự đọc và thực thi

| Tài liệu | Nội dung |
|---|---|
| [01 — Audit](01-audit-baseline.md) | Baseline đã sửa, flow code, taxonomy lịch sử và bằng chứng mới |
| [02 — Research](02-research-evidence.md) | Paper/repo đối chứng; bổ sung train-only auxiliary rationale |
| [03 — Thiết kế](03-planner-design.md) | Queue OFF cụ thể; hai lựa chọn evidence để nghiên cứu về sau |
| [04 — Đánh giá](04-evaluation.md) | Sampling post-OPD, đối chứng, timing-first, stop/go và giới hạn suy luận |
| [05 — Phase/task](05-phases.md) | Năm phase, 11 task S/M cập nhật theo việc đã làm, dependencies, nghiệm thu, kiểm tra và rollback |
| [06 — HPC/release](06-hpc-release.md) | Ưu tiên OPD, ngân sách nhỏ có điều kiện, lịch và đóng gói16/11 |
| [07 — Sổ nguồn](07-source-audit.md) | Phạm vi nghiên cứu gốc và lần kiểm lại |
| [08 — Feedback gốc](08-feedback.md) | Giữ nguyên nội dung người dùng |
| [09 — Xử lý feedback](09-feedback-response.md) | Mỗi ý sửa/không sửa, căn cứ, file chịu tác động |
| [10 — Audit CPU sau OPD](10-asr-postopd-audit.md) | Trần ASR +7.50 trên dev291, lỗi học sinh vòng 2, đối chiếu điều kiện mở lại hướng 3 |

Tiếp tục theo05: đồng bộ findings → khóa selection/queue → thu jobs hiện hữu → bù đúng phép đo thiếu → chọn/freeze → qualification/release. Tái dùng audit#357/#361, không chạy lại P0 hoặc cờPR360. **GitHub Issues là nơi theo dõi thực thi**; #367 ghi phần đã làm/còn chờ. Operator đã giao thực thi roadmap; điều đó không tự chứng nhận candidate hoặc cấp quyền đổi contract/train kiến trúc mới.

| Tài liệu cập nhật | Nội dung |
|---|---|
| [11 — Hiện trạng và findings](11-current-roadmap.md) | Candidate matrix, selection, queue scope, F1–F10 và phép đo còn thiếu |
| [12 — Freeze/release](12-release-freeze.md) | Hashes đã kiểm, trường còn thiếu, qualification và rollback |
| [13 — Đầu vào qualification](13-qualification-inputs.md) | Source/environment candidate, wheel receipts, payload hash và waiting register |
