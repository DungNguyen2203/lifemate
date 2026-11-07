# 06 — Tài nguyên và lịch: bảo vệ OPD, cắt nhánh nghiên cứu sớm

## 1. Dữ kiện vận hành được dùng

**Cập nhật live07/11 11:48 ICT:**10746/11117/11118 đang chạy đủ3slot;10745done,10747pending,10748/49held;10750/51dependency;10515done,10516/17held.11124 và11127completed;11171/11173pending. R2hai seedđãcó65.40, bf16đãcó65.37. Xem[11](11-current-roadmap.md) để phân biệt kết quảowner và artifact đã kiểm. Không submit/cancel job trong#367.

Đoạn dưới là **snapshot lịch sử05/11**, không dùng để suy trạng thái hiện tại:

Đã kiểm scheduler, trạng thái job và đọc log/config liên quan **read-only ngày05/11 tối ICT**, sau khi đọc đầy đủ skill UIT và policy local. Không submit, cancel, hold/release, đổi dependency hay chạy training/test trên login. Báo cáo công khai này chỉ giữ kết luận phục vụ kế hoạch; thông tin tài khoản, endpoint, đường dẫn hạ tầng và raw queue không đưa vào Git.

Các job đã được công bố trong [08](08-feedback.md)/[#249](https://github.com/DungNguyen2203/lifemate/issues/249): dump10287; train9908/9909; soup9910; public9911; teacher9905. **Tại lần kiểm, ba slot chạy đều đã có việc; dump hoàn tất, train round2 và teacher còn đang chạy, chưa có kết quả public round2.** Điều này phù hợp hướng2, chưa cung cấp dữ liệu quality để chọn round2 làm bản chính. ETA trong feedback là ước tính; không dùng để chứng nhận hoàn tất.

Các nhánh synth/teacher khác và công việc #320 phải đọc kết quả/owner trên issue trước khi tạo run tương tự. Pending không đồng nghĩa được quyền hủy; job completed không đồng nghĩa ứng viên thắng. Kiểm lại queue ngay trước bất kỳ yêu cầu allocation nào vì snapshot này sẽ cũ.

## 2. Thứ tự ưu tiên và ngân sách mới

| Ưu tiên | Việc | Ngân sách trong plan này | Điều kiện |
|---|---|---|---|
| 1 | Hoàn tất OPD2 hiện hữu, nhận kết quả cùng2 seed | Theo task #249 đã được duyệt | Không tạo duplicate pipeline |
| 2 | Mở rộng7 seed recipe thắng / OPD3 được duyệt | Do owner #249 cân theo kết quả và quota | Không suy lịch train chỉ từ ETA |
| 3 | Artifact final, timing/qualification, đóng gói | Theo #211 và contract release | Giữ đủ thời gian cho bản bảo đảm |
| 4 | Audit post-OPD trên CPU local | 0 GPU, tối đa một phiên audit ban đầu | Artifact được phép đọc, không môi trường/nhãn test |
| 5 | Queue OFF: thu11118 trước, bổ sung train probe nếu còn cần | **Tối đa2 slice-giờ bổ sung do#367 launch**; usage11118 do#359 quản lý/báo riêng | Slot thật, không trì hoãnOPD/release; bỏ nhánh nếu không đủ evidence |
| Hoãn | Evidence IR/codec, KD protocol mới, clean-fold retrain | **0 GPU do nhánh#367 launch** trước final | #363/#364 là workstream được operator riêng duyệt, không phải vi phạm budget này; không tự hủy/tiếp quản |

Bỏ toàn bộ ngân sách80–100 slice-giờ của đề xuất cũ. “Một job small” là thiết kế tiết kiệm, **không bảo đảm** đủ cho mọi mẫu/lần chạy. 32stress×2 +120diagnostic×2 có trần thời gian tính mẫu khoảng2,53h nếu mỗi lượt đều30s, chưa tính load/warm-up/scoring. Vì vậy cap2h là **điểm dừng**, không là cam kết hoàn tất304 lượt: đo tốc độ stress rồi dự tính số mẫu còn chạy được; không nới budget âm thầm. Thiếu số mẫu đã đăng ký ⇒ inconclusive, không chọn subset hoàn tất thuận lợi để promote.

Nếu muốn full453×2, chỉ chạy khi dự báo bằng throughput thực còn đủ budget; thông thường phải bỏ phần tùy chọn này. Không nối job thứ2 vượt cap chỉ để xong bảng. OPD kết quả mới xuất hiện giữa lúc chờ slot thì ưu tiên đọc kết quả và điều phối với owner trước.

## 3. Giao thức cấp tài nguyên khi thực thi

- Trước mỗi thao tác HPC: đọc lại đầy đủ `.agents/skills/run-uit-hpc/SKILL.md` và policy liên quan; thiếu file thì `BLOCKED_POLICY_UNAVAILABLE`.
- Đọc các issue mở, ghi owner/job name theo quy tắc nhóm, kiểm số job đang chạy và dependency/pending liên quan; tối đa3 job chung. Không launch job chỉ vì scheduler có thể queue nó.
- Chọn profile nhỏ nhất **đã chứng minh đủ** từ logs/manifest thực; kiểm quota/storage/VRAM/backend trong allocation. H200 MIG không là bằng chứng A30.
- CPU audit chạy local; nếu cần CPU-only Slurm thì đi đúng gate riêng trong policy. Không chạy script tính toán, cài đặt, build hay test trên login.
- Bulk artifacts/code/venv/cache ở Datastore; không ghi shared read-only, không xóa checkpoint/dump của nhóm. Công bố summary đã lọc trong issue, giữ raw hạ tầng local/private.
- Plan không chứa lệnh `sbatch` dựng sẵn từ profile đoán. Task P2.1 lập launch manifest và lệnh đúng entrypoint hiện hành sau khi có allocation evidence và quyền tương ứng.

## 4. Lịch dựa vào sự kiện, với hạn cứng ICT

| Khoảng | Việc theo thứ tự | Nếu điều kiện không đạt |
|---|---|---|
| 07/11 | PhaseA/B: tiếp nhận#357/#361/PR360, sửafindings/selection; thuartifact cũ | Không audit lại/viết lạiflag; ghi phầnthiếu |
| 07–09/11 | PhaseC: thu10751/10519/11118 khi có; chỉbù phépđoqueue cònthiếu | Khôngslot/khôngđủevidence thìON, khôngduplicate |
| **10/11 12:00** | Chốt queue candidate hoặc đóng nhánh cho final; rà điều kiện mở lại hướng3 | Không đủ bằng chứng ⇒ giữ ON; hướng3 tiếp tục hoãn |
| Khi OPD2/3 có kết quả | P3 so cùng số seed, quyết định mở rộng recipe theo #249 | Không thắng thì giữ recipe cũ; không tự chạy5 seed theo lịch dự đoán |
| **13/11** | Hạn nội bộ có candidate đã freeze để xác nhận public theo quyền | Chưa sẵn sàng thì final dùng incumbent, không thêm kiến trúc |
| **15/11 12:00** | Source/config/weights freeze; chốt manifests, fallback và tình trạng timing | Thiếu qualification báo release owner; không ghi pass giả |
| **16/11** | Chỉ ngày này build Docker theo chỉ thị hiện hành; mục tiêu nội bộ sẵn sàng18:00, nộp trước hạn BTC | Sửa packaging có kiểm chứng; fallback whole-run nếu candidate không đạt |
| Sau final | P5 lưu negative results/headroom, quyết định nghiên cứu tới90 | Không train/tune private; nghiên cứu tương lai không làm thay artifact frozen |

Timeline thi từng được đối chiếu [trang cuộc thi](https://challenge.zalo.ai/?toggle_off_permission=follow_oa); release owner phải kiểm thông báo/portal hiện hành trước upload. Không coi hạn nội bộ ở bảng là thông báo mới của BTC. Lịch private theo contract BTC thực tế, không tự suy từ lịch cũ.

## 5. Gate release không bị hạ để giữ ứng viên mới

- Chất lượng: incumbent66,33 hoặc bản đã thắng theo STATE; config/weights/prompt/ASR/queue mode nhất quán với bản xác nhận. Queue chưa chứng minh thì ON.
- Tham số thực: LLM<5B, tổng<6B; merged soup là một model; kiểm safetensors artifact cuối, không suy từ “4B” hoặc quantization.
- Context token thật≤16.384, inference offline; không gold, teacher weights, dữ liệu test dùng train hoặc retriever gold trong inference.
- SDK: một env/sample/run, log tất cả executed/rejected calls theo SDK, hash thật, không replay history; complete/partial tách riêng.
- Runtime:≤30s/mẫu theo **hardware/harness BTC thực**. Báo p95/p99/max/timeout/partial. Max28,6s trên MIG không chứng nhận A30; chưa có A30 ghi `A30_NOT_VERIFIED`. Mục tiêu28s cho protocol mới là lề nghiên cứu, không tự áp làm baseline “đã fail thi”.
- Docker chỉ build16/11; kiểm network-disabled, mounted inputs/outputs, command, restart/load timing đúng contract. CPU smoke có budget dài không được gắn nhãn30spass.
- Hash/source/dependency/model license/outputs đủ, mô tả bản nộp gắn loại SLM theo yêu cầu hiện hành. Quyền/quota upload theo portal đã kiểm, không tự thử nhiều lần.

## 6. Rollback và kết quả âm

Giữ source+config+weights+submission OPD7 đã biết, tránh ghi đè. Chọn lại cả run từ đầu nếu B/round mới không đủ bằng chứng; không đổi weights/queue theo sample ID hoặc sau khi đã write. Không soup khác rank/base/protocol tùy tiện.

Đóng task thí nghiệm thất bại sau khi ghi delta, tail, artifact và lý do; dở thì để mở. Chỉ cập nhật STATE khi có measurement/decision được duyệt, không đưa giả thuyết của plan thành sự thật.
