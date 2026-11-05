# Planner kế tiếp: quyết định và lộ trình từ public 66,33

Ngày nghiên cứu: **05/11/2026 (ICT)**. Issue: [#345](https://github.com/DungNguyen2203/lifemate/issues/345). Mốc code: [`d4361801c69b1b7ad02b6f1122e120972953d9df`](https://github.com/DungNguyen2203/lifemate/commit/d4361801c69b1b7ad02b6f1122e120972953d9df). Đây là **đề xuất để review**, chưa thay cấu hình được chọn, chưa chạy thí nghiệm mới, chưa phê duyệt job.

Decision để review: [#348](https://github.com/DungNguyen2203/lifemate/issues/348). Refresh cuối phiên: main đã tới `66705642c8a233c63003c5fad5028ae6f012eaf3` qua PR346–347 (sửa CLI OPD dump, đổi job 9907 thành10287); baseline/khuyến nghị không đổi. Source links và Graphify trong báo cáo vẫn pin snapshot đã audit d436180.

## Quyết định

**Chọn hướng 3: thay đổi lớn kiến trúc planner trên nền LifeMate hiện tại.** Planner mới dùng một biểu diễn nhỏ về **mục tiêu, điều kiện và nguồn bằng chứng**, rồi chọn **một hành động tiếp theo sau mỗi kết quả tool**. Một Qwen3.5-4B thực hiện cả diễn giải ý định lẫn chọn bước; bộ thực thi Python ràng buộc ID, phép tính và tiến độ với dữ liệu đã quan sát. Tạm gọi thiết kế là **Evidence Planner v1**; tên này chỉ là tên nội bộ của đề xuất.

Giữ PhoWhisper-large 7244, model nền Qwen3.5-4B, SDK, worker timeout và giao diện `Planner.next_call`. Thay cách planner biểu diễn trạng thái công việc, dữ liệu supervision và giao thức đầu ra nội bộ. Không thêm model verifier ở inference. Không chuyển sang agent framework khác. [Thiết kế chi tiết](03-planner-design.md).

**Dự phòng: hướng 2**, tiếp tục OPD vòng 2/3 và soup đã có ở [#249](https://github.com/DungNguyen2203/lifemate/issues/249), chỉ nhận cấu hình thắng kiểm chứng. OPD 7-seed 66,33 giữ nguyên làm bản bảo đảm. Không mở lại RFT/DPO, thêm epoch, rank64, think mọi bước hoặc vote nhiều lượt chỉ vì paper có kết quả tốt ở nơi khác.

**Bằng chứng mạnh nhất có thể bác bỏ lựa chọn:** với cùng teacher, tập dữ liệu, số updates và hai seed, model call-only bằng hoặc hơn model có plan/evidence, hoặc typed checks làm tăng false-veto/tail khiến điểm tổng giảm. Khi đó lợi ích đến từ dữ liệu OPD, không từ kiến trúc mới; dừng hướng3 cho final và chọn hướng2. Audit CPU và pilot48h được đặt trước để không mất cả tuần mới biết điều này.

## Vì sao chọn hướng này

1. **Lỗi ngữ nghĩa còn lớn sau khi cú pháp đã ổn.** Audit Qwen3.5 trước đây có 0 lỗi format/SDK reject/rail veto nhưng 99/291 hash sai; trên 453, soup2 B mất 11,48 điểm do write sai và 9,27 do ask/action. Kiểm tra JSON không giải quyết được phần này. Đây là số của baseline cũ, chưa phải phân rã OPD7. [#123](https://github.com/DungNguyen2203/lifemate/issues/123), [#313](https://github.com/DungNguyen2203/lifemate/issues/313).
2. **Có năng lực planner cần học rõ hơn:** trong 33 mẫu teacher đúng hash/student sai, audit ghi 8 lỗi điều kiện, 6 tính toán, 6 write thừa, 5 chọn đối tượng, 4 bỏ ý. Teacher lớn vẫn mất điểm ở tham số và read, nên chỉ tăng teacher hoặc soup chưa đủ. [#317](https://github.com/DungNguyen2203/lifemate/issues/317).
3. **Có điểm tích hợp nhỏ, đo được.** `OfflinePlanner` đã nhận observations nhưng chưa có sổ mục tiêu và liên kết bằng chứng có kiểu; queue có thể phát call tiếp chỉ dựa vào call trước thành công. Có thể thêm planner sau feature flag, giữ runtime và rollback. [Audit code](01-audit-baseline.md).
4. **Bằng chứng phản đối được đưa vào gate:** một đội công khai thử grounded guard làm giảm local score dù giảm lỗi nghiệp vụ; LifeMate cũng đã có nhiều rail/augmentation thắng dev nhưng thua public. Vì vậy không triển khai một bộ luật tiếng Việt lớn rồi mặc định bật. [Nghiên cứu đối chứng](02-research-evidence.md).

## So sánh ba hướng

| Tiêu chí | 1. Baseline mới | 2. Cải thiện dần | 3. Planner mới trên nền cũ — chọn |
|---|---|---|---|
| Thay đổi | ASR/LLM/backend hoặc pipeline mới | OPD, soup, augmentation, vài sửa inference | Mục tiêu + evidence + quyết định sau observation; SFT/OPD tương ứng |
| Lỗi nhắm tới | Có thể cả speech và reasoning, chưa biết | Giảm dao động và lệch phân phối bước | Điều kiện, chọn đối tượng, nhiều ý, hỏi thiếu, tham số có nguồn |
| Bằng chứng LifeMate | Chưa có hệ thay thế vượt OPD7 cùng điều kiện | Mạnh nhất về public: OPD2 64,43; OPD7 66,33 | Cơ chế phù hợp audit; **chưa có bằng chứng tăng điểm** |
| Inference | Rủi ro lại toàn bộ 6B/30s/offline | Thấp, soup một model | Không thêm tham số; tăng token/bước cần đo |
| Công sức trước 16/11 | Quá lớn để chọn làm đường chính | Nhỏ–vừa; đang có người làm | Vừa–lớn, cắt thành lát dọc; pilot trong 48h |
| Khả năng nhắm +23,67 | Không có căn cứ | Dữ liệu hiện tại không chứng minh đủ | Có giả thuyết sửa lớp lỗi khác, vẫn chưa chứng minh đủ |
| Rollback | Khó nếu thay hệ thống rộng | Dễ | Dễ bằng chọn planner/checkpoint từ đầu run |
| Kết luận | Loại khỏi critical path | Dự phòng và đối chứng bắt buộc | Chọn có điều kiện; dừng sớm nếu pilot không thắng |

## 90 điểm: mục tiêu, không phải dự báo

66,33 là **public do repo/issue ghi nhận**, không phải số tôi vừa chạy hay tự xem được trên portal. Mốc này được xác nhận bởi STATE, #249 và PR #344; chưa có raw artifact OPD7 đầy đủ trên máy hiện tại để kiểm lại SHA/timing. **66,33 dev 291 của ASR medium ở lịch sử là một thí nghiệm khác.**

Từ 66,33 đến 90 cần +23,67 điểm, tức loại bỏ **70,30% phần mất điểm hiện tại**. Bảy dòng step-limit chỉ có trần đóng góp 7/634 × 100 = **1,10 điểm**, kể cả giả sử tất cả từ 0 lên 1. Không thể đạt 90 bằng sửa timeout hoặc thêm vài guard. Oracle transcript cũ +7,5 trên persona dev và oracle nhiều model ~81,7 trên 453 cũng không phải dự báo public hay trần của kiến trúc mới. [Nguồn và giới hạn](01-audit-baseline.md).

**Chưa có bằng chứng đủ để cam kết 90 trước 16/11.** Phép đo có thể thay đổi kết luận: planner mới tăng rõ trên đối chứng cùng lineage, đặc biệt app lạ và giọng chưa học; lỗi dư của cả ASR + planner giảm tới khoảng 10 điểm trên các lát kiểm tra độc lập; một ứng viên đóng băng xác nhận được cải thiện public mà không tune theo từng mẫu. Các mốc 70/80/90 là mức cần quan sát, không cộng các “ước tính tăng điểm” để tạo đường thẳng tới 90.

## Thứ tự đọc và thực thi

| Tài liệu | Nội dung |
|---|---|
| [01 — Audit](01-audit-baseline.md) | Baseline, flow code, lỗi, sai lệch tài liệu, issue đang làm |
| [02 — Research](02-research-evidence.md) | Paper gốc, code pin, repo đội khác, license và kết luận áp dụng |
| [03 — Thiết kế](03-planner-design.md) | I/O, state, schema, pseudocode, ví dụ, integration |
| [04 — Đánh giá](04-evaluation.md) | Lineage, đối chứng, ablation, ngưỡng stop/go, đường tới 90 |
| [05 — Phase/task](05-phases.md) | Các task S/M, phụ thuộc, nghiệm thu, lệnh kiểm tra, checkpoint |
| [06 — HPC và final](06-hpc-release.md) | Ngân sách, slot chung, lịch đến hạn, chọn bản nộp/rollback |
| [07 — Sổ nguồn](07-source-audit.md) | Phạm vi audit, inventory docs, giới hạn xác minh và checklist bàn giao |

**Việc đầu tiên sau review:** P0.1 đóng manifest baseline và lineage; P0.2 kiểm tra trên trace train xem evidence có đủ để sửa lớp lỗi mục tiêu hay không. Không train lớn trước khi biết có thể tạo supervision đúng và không rò gold.

Các thay đổi prompt, giao thức nội bộ và gate thử nghiệm cần decision trước thực thi theo AGENTS/STATE. Việc viết đề xuất này không đồng nghĩa đã đổi STATE. Task vận hành sẽ theo GitHub Issues; các task trong tài liệu là đặc tả backlog chưa kích hoạt, không phải trạng thái công việc song song với issue.
