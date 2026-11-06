# Planner kế tiếp: lộ trình từ public 66,33 sau phản biện

**Bản sửa 05/11/2026 tối (ICT), theo [08-feedback](08-feedback.md). Chọn hướng 2: tiếp tục OPD vòng 2/3 + soup.** Hướng 3 — Evidence Planner — chuyển khỏi đường triển khai trước 16/11 sang nghiên cứu có điều kiện. Đây là sửa kế hoạch, chưa bật queue OFF, chưa train hay thay bản nộp.

Issue sửa plan: [#352](https://github.com/DungNguyen2203/lifemate/issues/352). Mốc kiểm lại: main `27aa9b5`, sau [PR351](https://github.com/DungNguyen2203/lifemate/pull/351). Nghiên cứu ban đầu ở [#345](https://github.com/DungNguyen2203/lifemate/issues/345), decision cần cập nhật phạm vi ở [#348](https://github.com/DungNguyen2203/lifemate/issues/348). Source anchors lịch sử trong01/02 vẫn pin commit đã đọc; bằng chứng mới được tách rõ.

## Quyết định và phạm vi

| Hướng | Quyết định hiện tại | Căn cứ |
|---|---|---|
| 1. Thay baseline/pipeline | Không chọn | Chưa có hệ thay thế vượt OPD7 cùng điều kiện; phải kiểm lại model, speech, runtime và giới hạn thi |
| **2. OPD + soup trên hệ hiện có** | **Đường chính tới 16/11** | OPD 2 seed64,43; OPD 7 seed66,33. Pipeline vòng2 đang chạy, giữ protocol và đầu tư dữ liệu đã có |
| 3. Planner mục tiêu/evidence/protocol mới | Hoãn khỏi final; lưu giả thuyết nghiên cứu | Chưa chứng minh gain sau OPD; prefix mới cần KD tương thích, tail chưa đo, nhiều module và cạnh tranh GPU |

Giữ PhoWhisper-large7244, Qwen3.5-4B, rank16/alpha32, promptv3, think bước0 budget64, greedy, max_new_tokens448, retries1 và snaps hiện hành trong đối chứng. Bản OPD7 66,33 là mốc bảo đảm; vòng2/3 chỉ thay khi có kết quả đáp ứng quyết định hiện hành của STATE. “Soup7” là đích mở rộng **sau khi recipe thắng ở so sánh cùng số seed**, không phải tự động train thêm.

Chỉ lấy hai phần mới vào đợt này:

1. **Audit CPU trên trace sau OPD**: xác định lỗi đầu tiên, bằng chứng đã có trước lỗi, queue có thực sự liên quan không, và loss còn có thể sửa. Dùng artifact đã có; thiếu trace ghi unknown.
2. **Một ứng viên queue OFF trên đúng weights OPD7**, không retrain, không thêm `<plan>`, không thay prompt/decoder/snaps. Chỉ triển khai và đo sau khi phạm vi inference được duyệt; tổng ngân sách thăm dò tối đa2 slice-giờ khi có slot phù hợp. Không đủ thời gian/tài nguyên thì bỏ ứng viên, đường OPD vẫn tiếp tục.

**Lý do đổi quyết định:** bản cũ đặt lợi ích kiến trúc chưa đo lên trước bằng chứng public của OPD, dùng gate453 quá mạnh và dời việc bảo toàn OPD tới cuối. Timebox48h không hoàn lại GPU/thời gian đã lấy khỏi đường chính. Sửa cả đối chứng, lịch, ngân sách và tiêu chí dừng; không chỉ đổi tên hướng.

## Những điểm feedback được giữ có điều kiện

- Prefix đổi làm logits KD cũ không còn đúng điều kiện. Tuy nhiên “mất khoảng3 điểm” không phải effect size OPD thuần: 66,33−63,21=3,12 còn gộp tăng số seed; đối chứng2 seed ghi nhận +1,22. Không cộng các hiệu ứng thành dự báo.
- Queue OFF là thử nghiệm rẻ **tương đối**: không train nhưng có thể thêm nhiều generation, đổi phân phối trạng thái và gây timeout.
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
| [05 — Phase/task](05-phases.md) | Sáu phase, 15 task S/M, phụ thuộc, nghiệm thu, kiểm tra và rollback |
| [06 — HPC/release](06-hpc-release.md) | Ưu tiên OPD, ngân sách nhỏ có điều kiện, lịch và đóng gói16/11 |
| [07 — Sổ nguồn](07-source-audit.md) | Phạm vi nghiên cứu gốc và lần kiểm lại |
| [08 — Feedback gốc](08-feedback.md) | Giữ nguyên nội dung người dùng |
| [09 — Xử lý feedback](09-feedback-response.md) | Mỗi ý sửa/không sửa, căn cứ, file chịu tác động |
| [10 — Audit CPU sau OPD](10-asr-postopd-audit.md) | Trần ASR +7.50 trên dev291, lỗi học sinh vòng 2, đối chiếu điều kiện mở lại hướng 3 |

Bắt đầu ở P0: đọc kết quả #249 mới nhất, bổ sung phần thiếu của manifest ngay trong issue, rồi audit post-OPD. Không dựng phase manifest riêng, không mở hàng loạt task chưa bắt đầu. **GitHub Issues là nơi theo dõi thực thi**;05 là đặc tả backlog theo skill planning-and-task-breakdown, chưa phải danh sách công việc đã được phê duyệt/chạy. Không sửa STATE hay quyết định đã chốt chỉ vì plan được commit.
