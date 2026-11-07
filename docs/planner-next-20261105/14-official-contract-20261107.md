# 14 — Đối chiếu đề bài và Docker Guide, 07/11/2026

**Đã có hướng dẫn chính thức.** Nhận định trước đây “chưa có contract BTC” quá rộng và đã lỗi thời. Đọc từ tài liệu phân tích operator để trong `docs/`, lần theo nguồn chính thức và kiểm toàn bộ PDF 19 trang. Không thay runtime hoặc chứng nhận release trong bước đối chiếu này.

## 1. Nguồn và phiên bản đã kiểm

| Nguồn BTC | Phiên bản quan sát ngày07/11 | Vai trò |
|---|---|---|
| [Rule API](https://api-challenge.zalo.ai/fe/api/config-detail?name=rule&title=1&utm_source=default&utm_medium=default&utm_campaign=default) | `updated_time=1793671790`, 03/11 09:09:50 ICT | Giới hạn model, dữ liệu, SDK, thời gian và A30 |
| [Submission Guidance API](https://api-challenge.zalo.ai/fe/api/config-detail?name=submissionGuidance&title=1&utm_source=default&utm_medium=default&utm_campaign=default) | `updated_time=1793852657`, 05/11 11:24:17 ICT | Liên kết PDF, mốc nộp, quota |
| [Docker Guide BTC](https://dl-challenge.zalo.ai/2026/lifemate_argfzdgert/Docker_Guide_ZAC2026_LifeMate.pdf) | 19 trang; PDF metadata tạo/sửa04/11 15:42:13 ICT | Hướng dẫn đóng gói, hardware, notebook và tái lập training |

[Receipt nguồn](release-evidence/official-contract-20261107.json) lưu URL, bytes, SHA256, thời điểm lập receipt và mốc cập nhật nguồn. Raw JSON/PDF và ảnh trang giữ trong ignored `outputs/planner_next/rules-audit-20261107/`; không chép toàn bộ đề bài vào Git. API công khai trả HTTP200/Success khi dùng Origin/Referer của portal; web tool không render được không có nghĩa tài liệu không tồn tại. Không dùng credential hay dữ liệu thi để lấy các tài liệu này.

## 2. Yêu cầu đã rõ và phần thực hiện còn thiếu

| Nội dung | Nguồn chính thức | Trạng thái / việc còn làm |
|---|---|---|
| Tổng tham số<6B, LLM<5B, context≤16384, offline, ≤30s/mẫu | Rule | Current weights: tổng5,815,443,456; LLM4,205,751,296 đã kiểm. Packaged bytes, actual context và runtime cần qualification riêng |
| Không train/tune bằng nhãn public/private; không đọc/copy/parse environment; một ToolEnv/mẫu; đủ mọi SDK calls | Rule; Guide tr.6 | Giữ nguyên ranh giới hiện tại. Không thêm labels hoặc replay để đáp ứng notebook |
| Input `/data/<split>/`; SDK lấy từ split được mount | Guide tr.6 | Layout đã rõ. Public SDK receipt chỉ là bằng chứng lịch sử, không bake thay private SDK |
| `/code/predict.sh`; output `/result/submission.jsonl`; in thời gian load/predict | Guide tr.4,10–11 | Source8249bef hiện dùng Python entrypoint và `/app/result`; chưa có wrapper đúng guide trong source bundle |
| JupyterLab, `start_jupyter.sh`, `predict_notebook.ipynb`; output `/result/jupyter_submission.jsonl`, trường `time` đơn vị ms | Guide tr.9,11–12,15–18 | Chưa có các file này trong source bundle. BTC cần score notebook khớp script trước khi dùng timing notebook |
| Model/resource load tách thành cell; clock từng mẫu bắt đầu trước audio/ToolEnv và kết thúc sau calls/hash | Guide tr.6–7,15–17 | Mẫu guide để model load ngoài clock từng mẫu; vẫn phải báo load riêng. Không tự loại JIT hoặc công việc diễn ra trong mẫu khỏi clock. Chi tiết warm-up thêm không được guide cấp miễn trừ |
| Training code/data, README, seeds và tái lập model training nhất quán với inference | Guide tr.14–15 | #249/#211 cần bộ recipe/data/base-model revisions/seeds/soup mapping thực. Có thể dùng URL dữ liệu/base model bất biến; không tự upload dữ liệu chưa có quyền |
| Chỉ inference weights nằm trong image; base model training ở nguồn ngoài | Guide tr.15 | LLM soup triển khai là một bộ weights; các checkpoint nguồn để tái lập training không trở thành model inference chỉ vì được dẫn trong tài liệu |
| Archive `.tar.gz`, kiểm load lại, MD5 của archive nộp | Guide tr.14,18–19 | Giữ SHA256 nội bộ và bổ sung MD5 theo guide khi export; chưa build/export/upload trong bước này |
| Docker deadline16/11 23:59 GMT+7, tối đa2 lần, lấy lần cuối; private mở20/11 09:00 và hạn23/11 23:59 | Submission Guidance | Lịch build operator16/11 không đổi. Quyền upload vẫn chưa được cấp; kiểm lại thông báo/quota trước nộp |

Tài liệu phân tích của operator được giữ nguyên bytes; nó có các quy tắc nền và link nguồn, nhưng phần Docker chưa thể phản ánh bản guide cập nhật sau ngày phân tích.

## 3. Hardware có mâu thuẫn; CUDA có cách đáp ứng cả hai câu

**Chỉ thị operator sau đối chiếu07/11:** bỏ qua việc xác nhận A30/RTX5090. Không chờ câu trả lời BTC hoặc hỏi lại operator để tiếp tục roadmap. Các mô tả nguồn dưới đây được giữ làm bằng chứng; khi đo ghi hardware thực tế, không biến tình trạng chưa đo thành claim đã đạt. Tiếp tục adapter/notebook, dependency lock và training manifest ngay.

- Rule còn ghi **A30 / Xeon Gold6442Y 16 core / RAM64GB**. Guide tr.4 ghi **RTX5090 32GB / Xeon Gold6459C 16 core / RAM64GB**, driver **595.58.03**, CUDA **13.2.0**. Đây là hai mô tả chính thức khác nhau; mốc cập nhật mới hơn là bằng chứng hướng dẫn đóng gói mới, chưa phải thông báo rõ Rule cũ đã bị thay. Theo chỉ thị operator, không yêu cầu giải quyết khác biệt này để tiếp tục. Giữ `A30_NOT_VERIFIED`; RTX5090 cũng chưa đo. Không gọi timing MIG là qualification cho một trong hai máy.
- Guide tr.4 cho base CUDA≤13.2; tr.7 yêu cầu base CUDA13.2. **Chọn base CUDA13.2 đáp ứng cả hai**, nên khác biệt độ chặt này không phải lý do dừng mọi chuẩn bị hoặc đợi thêm một approval BTC. Khi triển khai, pin digest/base/Python và chứng minh package/backend chạy thực; không đồng nhất base CUDA với build CUDA của Torch. Profile cu128 hiện có mới là candidate, Docker default cu126 chưa đổi.
- Các phiên bản trên là thông tin BTC công bố, không phải kết quả kiểm GPU/driver hoặc xác nhận image tag đã pull được. Tiếp tục adapter/notebook/training manifest; kết luận timing luôn ghi đúng hardware thực tế đã đo.

## 4. Acceptance nội bộ và BTC reproduction là hai việc riêng

[Acceptance#348](https://github.com/DungNguyen2203/lifemate/issues/348#issuecomment-6705163438) đã cho phép bộ release mới có provenance và qualification riêng thay gate receipt source/dirty/dependency nguyên gốc9731. Các receipt này là cách đội tự kiểm toán; Rule/Guide đã đọc không quy định phải có đúng dạng Git receipt đó. Không yêu cầu operator duyệt lại.

Guide tr.15 **có yêu cầu BTC tái lập training**. Acceptance nội bộ không thể miễn yêu cầu đó. Cần ghi đủ ASR7244 và OPD7/wise9730: nguồn hợp lệ, recipes, seeds, checkpoint/merge/soup và code/data bất biến để BTC tái lập. Đây không phải yêu cầu tự train lại ngay trong phiên này, không phải quyền mở job mới và không cho phép thêm teacher/gold vào inference. Thiếu training provenance phải báo đúng phần thiếu, không biến thành lý do săn receipt lịch sử vô hạn.

Việc tải tạm weights để hash rồi xóa không thêm mô hình vào hệ inference và không tăng tổng tham số. Current parameter count đã đạt giới hạn; chưa có cơ sở từ audit này để kết luận vi phạm BTC. Việc chưa hoàn tất package/qualification là công việc còn lại, không phải bằng chứng gian lận.

## 5. Điểm tiếp tục cụ thể

1. #211 chuẩn bị adapter `/code/predict.sh`, `/result`, notebook dùng cùng inference path, seed/load/timing đúng guide, Jupyter startup và training README/data manifest; ghi phạm vi trước sửa code, TDD và full suite cho behavior changes. Source archive8249bef giữ nguyên như một đầu vào đã hash, **chưa đáp ứng đủ guide**; bản packaging mới phải có pin/manifest riêng.
2. Dùng base CUDA13.2 theo cách đáp ứng cả hai câu, hoàn thiện binary closure và kiểm backend trong môi trường được phép. Không chờ xác nhận A30/RTX5090; ghi thông tin môi trường thực khi kiểm.
3. Build16/11 theo lịch; kiểm đúng packaged bytes, offline/context/SDK, notebook/script và timing theo harness, ghi hardware thực tế; MD5+SHA256 export. Chưa cấp quyền upload hoặc merge.

Trạng thái giữ **CANDIDATE_SELECTED / FREEZE_INCOMPLETE / RELEASE_NOT_READY**; OPD7/ON/ASR7244 public66.33. Phiên đối chiếu này0job,0GPU slice-hour, không truy cập HPC hoặc chạy model. Đây là cập nhật nguồn và checklist, không thay năm phase hoặc mở hướng training mới.

Verification local: 3 source receipts khớp raw bytes và manifest; PDF19 trang, metadata ngày và các trang quan trọng đã đối chiếu ảnh. 167 liên kết trong planner docs +18 liên kết STATE/container hợp lệ; source archive36file,32wheelhashes,58pins và weight/cleanup receipts vẫn khớp. Acceptance/hash của candidate không đổi; protected08/CLAUDE/skill, tài liệu phân tích và graph giữ nguyên bytes. Không đổi behavior nên không chạy lại full suite; kiểm `git diff --check` cho bản cập nhật này. Helpers/evidence nằm trong ignored namespace nguồn ở§1.
