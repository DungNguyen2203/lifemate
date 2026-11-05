# 06 — Tài nguyên, lịch và chọn bản nộp

Đã đọc đầy đủ skill `run-uit-hpc` và policy nội bộ trước khi lập phần này. **Không SSH, không kiểm GPU/queue live, không cài đặt, không submit job trong phiên research.** Hồ sơ dưới đây là đề xuất có điều kiện; không phải chứng nhận slot/quota sẵn dùng. Không đưa policy gốc/credentials vào repository.

## 1. Quy trình trước mỗi job

1. Đọc issue mở liên quan và AUTHORIZATION hiện hành. Kiểm queue thực tế + quyền + quota/disk; cả nhóm tối đa3 job running. Job tên `<github-user>_<issue>_<work>`, ghi jobID thật vào issue ngay sau submit.
2. Chọn intersection nhỏ nhất giữa policy, account allocation và nhu cầu đo. Tất cả code/data/venv/cache lớn ở Datastore được cấp; shared read-only. Cài/build/test/train chỉ trong allocation Slurm. Không sudo, không đổi MIG/partition, không hủy job người khác.
3. CPU/VRAM/cuda/backend warm-up và measured memory trong allocation trước run dài. Lỗi/OOM thì lưu evidence, giảm batch/context hợp lệ hoặc xin profile phù hợp; không sửa checker limit hay giả full-GPU.
4. Lập run manifest/dependencies, dự toán disk, chỉ một phase active của nhánh nghiên cứu này. Dùng một slot ban đầu; chỉ mượn slot thứ2 sau phối hợp rõ với issue đang chạy. Không giả định cả3slot trống.

Nguồn quyền: [AUTHORIZATION](../handoff/AUTHORIZATION.md), [AGENTS](../../AGENTS.md). Các profile historical được phép dùng làm **mức khởi đầu để kiểm lại**, không suy live availability:

| Công việc | Profile khởi đầu | Cap đề xuất cho job | Điều kiện |
|---|---|---|---|
| Eval4B + ASR bf16 | small,1g.18 GB,4 CPU,40 GBRAM | 1–2h cho pilot/fullfold; đo rồi sửa estimate | Artifact baseline đã vừa trước đây; planner mới còn phải thử |
| Student LoRA/OPD | normal,2g.35 GB,8 CPU,64 GBRAM | Pilot2h; fullfold6h/run khởi đầu | Dùng rank/sequence từ manifest; hiệu chỉnh sau 200 steps |
| Teacher27B bf16 annotation | large,3g.71 GB,16 CPU,112 GBRAM | Pilot2h, mở rộng tối đa8h/lượt sau gate | Reuse teacher/dump hợp lệ; không retrain teacher từ đầu nếu không cần |
| Teacher NF4 | normal chỉ sau quality+VRAM gate | Pilot≤2h | Không coi logits NF4 tương đương bf16; context phải đo thật |
| CPU audit/tests | Local venv hoặc SlurmCPU | 0,5–2h | Local không model load; server không chạy tests trên login |

Đây là các mức bảo thủ theo quyền đã ghi, không danh mục partition đầy đủ. Lịch sử teacher8656 train thực khoảng5,8h/681 steps, còn pipeline tổng lâu hơn; không tái dùng ước tính33h cũ làm số đo. VRAM/latency H200 MIG không quy đổi tuyến tính sang A30.

## 2. Ngân sách dừng lỗ

Đơn vị “GPU-slice-hour” là1 job chạy1MIGslice trong1giờ; không cộng như full-H200 hour. Queue wait không tính compute nhưng tính deadline. Số dưới đây là **ước tính để giới hạn**, không số đã đo.

| Gói | Ngân sách ban đầu | Mở rộng khi nào |
|---|---:|---|
| P0 CPU audit | 0GPU;4–6h người/agent | Thiếu artifact thì lấy đúng manifest qua quyền sẵn có; không dựng số |
| P1–P2 pilot | ≤8 slice-h: annotation2, train 2×2, eval2 | Chỉ G0qua; quá48h chưa có kết quả usable thì fallback |
| P3 hai seed và ablation | ≤40 slice-h | Chỉ G1qua; ưu tiên pairedfold, tối đa1 seed bổ sung |
| P4 OPD evidence + integration | ≤24 slice-h | Chỉ G2qua; thiếu thời gian thì bỏ, không bắt buộc mọi phase train |
| Full-data finalist | 2 seed trước, ước12–24 slice-h | Tăng đến7 seed chỉ khi 2 seed thắng và còn thời gian để release |
| Final eval/timing | 4–8 slice-h + máyA30 nếu có | Có weights/config đóng băng |

Không mặc định chi hết ngân sách. Nếu jobs #249/#325 chiếm tài nguyên thì nghiên cứu nhánh này không chen bằng hủy job. Giá trị của thông tin pilot cao hơn thêm5 seed cho một recipe chưa thắng. Disk gate phải đủ peak checkpoint+merged+teacher dump, không chỉ file cuối; không xóa baseline best/dump OPD dùng chung để nhường chỗ.

## 3. Lịch tuần tự đến hạn (ICT)

| Ngày | Milestone | Điều kiện cắt nhánh |
|---|---|---|
| 05/11 | Review research/decision; P0manifest và evidence audit | Không đủ provenance: chỉ diagnosis, chưa train |
| 06–07/11 | P1 lát dọc + P2 pilot G1 | Hết07/11 chưa qua: hướng2 là final path |
| 08–10/11 | P3 ablation +2 seed G2 | Hết10/11 chưa thắng matchedcontrols: dừng architecture cho đợt thi |
| 11–12/11 | P4 OPD evidence nếu cần; chốt recipe, full-data2 seed | Không chồng đổi ASR nếu chưa có ablation riêng |
| 13/11 | So public ứng viên đóng băng theo quyền; chọn recipe | Thua thì rollback; không sửa per-public-case |
| 14–15/11 | Hoàn tất seeds cần thiết, weights/manifest/source freeze, timing chuẩn bị | **15/11 trưa** ngừng thay kiến trúc; giữ thời gian sửa packaging |
| **16/11** | **Build Docker lần cuối**, offline check, audit, nộp trước 23:59 | Mục tiêu nội bộ hoàn tất18:00; lỗi chỉ sửa packaging có kiểm chứng |
| 20/11 11:00 | Nhận private theo timeline BTC | Không train/tune private |
| 23/11 23:59 | Nộp output private theo contract thực tế | Chạy artifact frozen, giữ logs và hash |

Deadline theo [trang cuộc thi](https://challenge.zalo.ai/?toggle_off_permission=follow_oa) và STATE; release owner kiểm lại portal trước upload. Chỉ build16/11 theo quyết định mới nhất của người dùng. Trước16/11 được chuẩn bị source, checksum, wheels/manifests và kiểm native runtime; không lén build image “để thử”. Nếu A30 hoặc contract BTC chưa có, ghi blocker và báo sớm, không gọi H200 pass là A30 pass.

## 4. Checklist chọn finalist

- Chất lượng: cùng dataset/code/ASR/budget cho đối chứng;2 seed có gain nhất quán; các lát khó không có regression bị che; kết quả kết hợp đo thật. Public cao hơn bản tốt nhất hiện tại mới thay bản chính theo STATE; không hạ ngưỡng66,33 vì offline đẹp.
- Artifact: checkpoint thực, model/tokenizer/config hashes, sourceSHA, dependencyversions; count safetensors total<6B và LLM<5B; không tính quantization là giảm số tham số; không còn teacher/retriever chứa gold trong inference.
- Context: tokenizer thật đo prompt+reserved generation≤16384 cho mọi bước; không cắt history/schema quan trọng âm thầm. Tối đa448output trong thiết kế ban đầu; đổi cần chạy lại timing/ablation.
- Runtime: trên **A30 theo contractBTC**, từng mẫu≤30s gồm phần được BTC tính; báo p95/p99/max và timeout/partial. Mục tiêu nội bộ max≤28s để có lề; nếu chỉ có H200 thì trạng thái `A30_NOT_VERIFIED`. Baseline max28,6 trênMIG cũng chưa đáp ứng lề nội bộ25s cũ; không nói đã đạt.
- SDK: mộtenv/mẫu/run, log đầy đủ cả rejected calls; hash từSDK; history không replay; failure partial không ghi completed. Rerun là run độc lập được phép cho kiểm chứng, không oracle lựa chọn từngsample.
- Offline Docker16/11: network-disabled, artifact path có đủweights; mount test đúng hợp đồngBTC, count/ID/schema outputs đầy đủ; model reload/worker restart timing theo harness; tuyệt đối không dùng CPU budget3600s làm30spass.
- Release: đóng manifest và SHA256 image/submission, kiểm command tái lập; chuẩn bị fallback weights OPD7. Nếu upload tối đa2 lần/last-counted vẫn áp dụng, ghi mỗi lần và chỉ gửi bản đã kiểm.

## 5. Rollback

Rollback là chọn lại **source+config+weights đã freeze từ đầu run**, không chuyển sang model khác sau một write trong sample. Giữ OPD7 và submission66,33 read-only. Không soup weights khác rank/base/protocol khi chưa kiểm tương thích. Evidence model và call-only model là hai recipe khác; không trộn chỉ vì cùngQwen.

Nếu kiến trúc mới thua, giữ các công cụ audit/manifest hữu ích nhưng flagoff, không để prompt experimental vào configcontainer chính. Ghi kết quả âm vào issue và đóng task hoàn tất; decision bị từ chối/dừng ghi lý do. Nếu chưa xong, ghi rõ đang dở và để issue mở. Chỉ cập nhật STATE khi có quyết định/measurement thực sự mới, quaPR.
