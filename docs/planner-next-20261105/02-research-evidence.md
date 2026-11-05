# 02 — Paper gốc và repo công khai

Đọc ngày05/11/2026. Không paper/repo nào dưới đây chứng minh một hệ LifeMate đạt90. Kết quả khác benchmark chỉ hỗ trợ **cơ chế**, không quy đổi thành điểm thi. Không import code, weights hay dataset bên ngoài trong phiên nghiên cứu.

**Sau feedback:** những ý tưởng evidence bên dưới là tài liệu cho nghiên cứu hoãn, không là lý do triển khai trước16/11. Bằng chứng public nội bộ OPD/soup được ưu tiên hơn sự phù hợp khái niệm của paper. Bổ sung Distilling step-by-step để kiểm tra phương án plan chỉ ở train; chưa chọn nó cho final.

## 1. Paper và đối chứng

### ReWOO — tách kế hoạch và bằng chứng, nhưng không lập kế hoạch kín từ đầu

[Paper gốc, Table2 và §4](https://arxiv.org/pdf/2305.18323): planner sinh kế hoạch với biến evidence, worker lấy kết quả, solver tổng hợp. Trên1000 HotpotQA, cùng tools/exemplars, ReAct dùng9795,1 token so ReWOO1986,2; semantic accuracy40,8→42,4 nhưng EM32,2→30,4. Không được kể thành “mọi metric tăng4 điểm”. Bản planner7B học4000 blueprint từ teacher; vượt giới hạn LLM của LifeMate.

**Áp dụng:** dùng tham chiếu evidence có cấu trúc và supervision kế hoạch. **Không áp dụng:** quyết định trước toàn bộ write khi chưa thấy kết quả. Chính paper nêu hạn chế observation-dependent planning. Với LifeMate, sau mỗi read/write phải cập nhật rồi quyết định tiếp. Không dùng dịch vụ web của triển khai paper trong inference offline. Chưa duyệt license model/data ReWOO để tái sử dụng; chỉ dùng ý tưởng.

### LLMCompiler — dependency và binding, không lấy song song làm mặc định

[Paper Table1](https://arxiv.org/html/2312.04511v3): DAG planner, task-fetching và executor. GPT HotpotQA: ReAct với prompt cải thiện62,47%,7,12s; LLMCompiler62,00%,3,95s. Đây là speedup1,80× với accuracy hơi giảm; tối đa3,7× của các benchmark khác không phải cam kết LifeMate.

[Code pin](https://github.com/SqueezeAILab/LLMCompiler/blob/a00c9d35507507da70e8c637eee64efc8c1857ae/src/llm_compiler/task_fetching_unit.py): `Task.dependencies`, thay `$i` bằng observation, `asyncio.create_task` khi dependencies hoàn tất. Code **MIT**. Lấy cơ chế dependency; tự viết binding typed thay string replacement. LifeMate thực thi SDK tuần tự, một env, không copy scheduler song song vì thứ tự write và ledger có ý nghĩa. Không dùng GPT/Llama70B inference; chi phí mới chủ yếu token kế hoạch.

### Hammer — học schema lạ, không phải phát hiện mới trong repo này

[Paper Table1/4 và ablation](https://arxiv.org/html/2410.04587v2): function masking + SFT làm Qwen1.5-4B-Chat Func+Args F1 trung bình42,25→Hammer4B71,35 trên API-Bank, ToolAlpaca, Seal, Nexus. Chênh này gộp nhiều thay đổi; không phải effect size riêng masking. Ablation mask ratio trên Qwen2-1.5B cho tradeoff in-domain/OOD.

[Code pin client](https://github.com/MadeAgents/Hammer/blob/ff415d9998180b5a68bbfdda3309ec04b472fb49/client/hammer.py), repo **Apache-2.0**; client chuyển schema rồi gọi endpoint, không tự chứng minh recipe train tái lập. LifeMate đã có rename/mask ở #174/#186, từng lỗi tên cũ trong x-ref/mô tả. Giữ augment đã sửa và kiểm consistency; không mở một nhánh “Hammer mới” hay thay Qwen bằng weights cũ khi chưa có A/B.

### ToolACE — kiểm chất lượng dữ liệu bằng hai tầng

[Paper §2.3, §3.3.1](https://arxiv.org/html/2409.00920v2): tổng hợp API/dialog và kiểm cấu trúc + kiểm ngữ nghĩa. Ablation cùng Llama3.1-8B LoRA trên dữ liệu không lọc, lọc rule, lọc kép; lọc kép tốt hơn về AST/overall. Không suy số gain từ hình nếu chưa trích số. 26.507 API/390 domain khác nhiều so với LifeMate.

**Áp dụng:** supervision evidence phải qua schema/path/type checks và kiểm có được suy từ prefix không. **Không áp dụng:** coi teacher nói “đúng” là thay SDK hash, hoặc nạp dữ liệu public/test vào generator. Model8B không đủ điều kiện inference. License paper không đồng nghĩa license dataset; không tải hay dùng ToolACE data trước khi kiểm riêng nguồn/giấy phép. Tốn teacher tokens ở training, không thêm verifier model lúc chấm.

### On-policy distillation / GKD — student states quan trọng

[ICLR2024 paper gốc](https://proceedings.iclr.cc/paper_files/paper/2024/file/5be69a584901a26c521c2b51e40a4c20-Paper-Conference.pdf): teacher hướng dẫn trên chuỗi student sinh giúp giảm lệch phân phối; thử T5 các cỡ trên XSum/WMT và reasoning, đối chiếu SFT/KD trên chuỗi có sẵn. Metric ROUGE/BLEU/reasoning khác state-hash score, không chuyển trực tiếp thành điểm.

LifeMate đã thực hiện OPD và có bằng chứng public nội bộ mạnh hơn việc suy từ paper. **Giữ OPD call-only làm đường chính**. Nếu nghiên cứu state có evidence plan sau này, teacher phải nhìn đúng prefix mới và chỉ thông tin student được phép thấy; không dùng gold/future result làm input. Logits teacher có điều kiện theo token prefix, không chuyển sang protocol mới chỉ bằng đổi nhãn file. Thu actual observations trong rollout; không import code/data paper trong đợt này.

### Distilling step-by-step — tác vụ phụ ở train, không buộc rationale ở inference

[Paper gốc Findings ACL2023, §3.2, Eq3–4](https://aclanthology.org/2023.findings-acl.507.pdf) dùng hai tác vụ label/rationale với task prefixes riêng; rationale không cần ở test time. Thử trên T5 với NLI, commonsense QA và arithmetic, không phải agent gọi tool nhiều bước. Đây là căn cứ cho **R-A** trong03: plan/evidence làm target phụ, trong khi tác vụ call-only OPD giữ nguyên prefix. Không thể suy rằng thêm `<plan>` trước call cũng bảo toàn KD; đó là thiết kế khác. Chưa có chứng cứ tác vụ phụ không gây forgetting OPD trên LifeMate. Cần matched OPD-only control, audit token/mask parity và timing của call-only output thực. Chỉ tham khảo phương pháp, không tải/copy artifact; không mở job mới vì paper này.

### τ-bench — đúng trạng thái và ổn định giữa nhiều lượt thử

[Paper gốc](https://arxiv.org/html/2406.12045v1): benchmark retail/airline với user simulator, policy và kiểm database cuối. GPT-4o chỉ khoảng61% retail và 35% airline ở pass1; tính ổn định giảm khi yêu cầu thành công qua nhiều trial. **pass^k** là thành công nhất quán qua k trial, khác **pass@k** là ít nhất một trial đúng.

Áp dụng kiểm repeatability, ask policy và final-state thay chỉ parse success. Không sao chép user simulator vào thi: LifeMate input đóng, ask là hành động kết thúc mẫu, không có người trả lời để agent tự đi tiếp. Không dùng nhiều trial một mẫu trong inference. Các run A/B chỉ là thí nghiệm độc lập, mỗi run đúng một env/mẫu. Chưa duyệt data/license để import; chỉ tham khảo phương pháp.

## 2. Repo đội khác: đọc README và đối chiếu code tại commit

Các số dưới đây **do tác giả tự báo**, tôi chưa chạy lại. Không thấy chứng cứ public leaderboard có thể đối chiếu độc lập trong các nguồn đã đọc. Đây là các repo công khai tự mô tả làm LifeMate, không xác thực danh tính đội thi.

### aihacker111/Zalo-AI-Challenges-LifeMate

Pin [`8692ce7090affe898f312a631480ef3f41fe7e54`](https://github.com/aihacker111/Zalo-AI-Challenges-LifeMate/tree/8692ce7090affe898f312a631480ef3f41fe7e54),27/10. [README](https://github.com/aihacker111/Zalo-AI-Challenges-LifeMate/blob/8692ce7090affe898f312a631480ef3f41fe7e54/README.md) dùng Qwen3.5-4B, noisy SFT/LoRA, leave-app-out, retrieval, guards; ASR Gipformer val878 WER16,1→10,1, không phải agent score. Không có đối chứng đủ để cho rằng hơn PhoWhisper7244 hoặc OPD7.

Đã đọc [fewshot.py](https://github.com/aihacker111/Zalo-AI-Challenges-LifeMate/blob/8692ce7090affe898f312a631480ef3f41fe7e54/src/lifemate/agent/fewshot.py): TF-IDF words/bigrams, render train gold trajectories; [guard.py](https://github.com/aihacker111/Zalo-AI-Challenges-LifeMate/blob/8692ce7090affe898f312a631480ef3f41fe7e54/src/lifemate/agent/guard.py): schema/seen-ID/duplicate. **Không chọn retrieval gold examples cho inference** theo biên dữ liệu user yêu cầu; tham khảo tổ chức train-only examples. [LICENSE](https://github.com/aihacker111/Zalo-AI-Challenges-LifeMate/blob/8692ce7090affe898f312a631480ef3f41fe7e54/LICENSE) là MIT, loại dữ liệu thi/SDK khỏi phạm vi cấp phép. Không import code.

### MrPickle200/zalo-ai-2026-lifemate

Pin [`71158113fdbbdbc59c39e5832b1ccdae7fbf3086`](https://github.com/MrPickle200/zalo-ai-2026-lifemate/tree/71158113fdbbdbc59c39e5832b1ccdae7fbf3086),05/11. README mới có TrackC Qwen3.5-4B Ollama Q4_K_M, thinking, JSON, English prompt/context8192; đã khác mô tả cũ trong survey của LifeMate.

Đọc [agent.py](https://github.com/MrPickle200/zalo-ai-2026-lifemate/blob/71158113fdbbdbc59c39e5832b1ccdae7fbf3086/src/lifemate/agent.py): hai backend Transformers/Ollama, context clamp, diagnostics protocol. Không có số README đủ để xác nhận lợi ích quantization/English prompt với public. Backend có timeout180s riêng nên không sao chép làm runtime30s. Chưa tìm thấy giấy phép ở inventory repo đọc được: chỉ tham khảo ý tưởng, không copy. Học cách log token/protocol; không đổi backend đang ổn chỉ theo README.

### whoisLePhuc/lifemate-agent — bằng chứng phản đối guard quá mạnh

Pin [`80b7a438cf2781a9904f45df2bd520341f1701cf`](https://github.com/whoisLePhuc/lifemate-agent/tree/80b7a438cf2781a9904f45df2bd520341f1701cf),05/11. [Grounded policy report](https://github.com/whoisLePhuc/lifemate-agent/blob/80b7a438cf2781a9904f45df2bd520341f1701cf/Docs/GROUNDED_POLICY.md): trên 16 train diagnostic, grounded giảm lỗi nghiệp vụ12→2, parse7→0, nhưng mean local score31,875→28,125 và hash11→9. Audit gold prefixes1236 train cho 149/2836 hành động bị guard chặn; tác giả không bật mặc định.

Đây là đối chứng nhỏ, không clean dev, nhưng trực tiếp bác bỏ suy luận “ít call lỗi hơn = điểm cao hơn”. Các check amount/ID/date/ambiguity có coverage hạn chế. Phải đo **false veto**, không chỉ schema validity. Chưa tìm thấy license trong inventory đọc được: không copy policy. Typed evidence chỉ còn là giả thuyết nghiên cứu; đợt final không thêm hard semantic guard.

Đối chiếu [policy.py tại cùng commit](https://github.com/whoisLePhuc/lifemate-agent/blob/80b7a438cf2781a9904f45df2bd520341f1701cf/src/lifemate/agent/policy.py): `money_values`, `time_anchors`, `GroundedPolicy` sử dụng parser hữu hạn và evidence theo domain. Report nêu trên là kết quả tác giả công bố; việc đọc code xác nhận cơ chế, không xác nhận tôi đã tái chạy kết quả.

### minggu151623/zalo_ai_challenge

Pin [`bb78d5274a3d56fd86aeb3efd1a509b8e9f138db`](https://github.com/minggu151623/zalo_ai_challenge/tree/bb78d5274a3d56fd86aeb3efd1a509b8e9f138db). [README](https://github.com/minggu151623/zalo_ai_challenge/blob/bb78d5274a3d56fd86aeb3efd1a509b8e9f138db/README.md): holdout200 base+gold23,65, SFT+gold63,03, SFT+ASR55,21; ASR WER27,3→8,4. Khác split/model/scorer nên không so63,03 với public 66,33.

Đọc [solution/agent.py](https://github.com/minggu151623/zalo_ai_challenge/blob/bb78d5274a3d56fd86aeb3efd1a509b8e9f138db/train%2Bpublic_test/solution/agent.py): calendar14 ngày, compact schema tùy chọn, history clipping, maxsteps8. LifeMate đã có calendarv6/#242; kết quả đó cần lấy từ issue trước khi thử lại. Code có fallback history result `ok:true` khi thiếu: **không áp dụng** vì có thể tạo bằng chứng không thật. Chưa thấy license: không copy code/data. Chỉ đọc source giải pháp, không đọc thư mục môi trường.

## 3. Hướng đáng thử và hướng loại

| Hướng | Quyết định | Lý do và thử nghiệm có thể đổi quyết định |
|---|---|---|
| OPD vòng2/3 + soup | **Đường chính** | Public LifeMate đã có lợi ích; dùng pipeline #249, không thay prefix |
| Replan sau observation bằng queue OFF | **P1–P2, có điều kiện** | Cùng OPD7, không train/protocol mới; phải đo chi phí generation/tail và ca hỏng |
| Evidence slots / plan auxiliary | **Hoãn nghiên cứu** | Audit post-OPD trước, bảo toàn OPD từ pilot đầu; không dùng CE control yếu để chọn deploy |
| Distill plan từ prefix student mới | **Hoãn, 0 GPU final** | KD cần prefix mới; không tái dùng logits call-only sai điều kiện |
| Chuẩn hóa số/ngày có typed provenance mới | **Hoãn** | Semantic parse có thể sai dù số học đúng; không thêm hard-veto cho final |
| Schema rename/description pairs | **Dùng lại #320/#325**, chỉ kết hợp sau đo riêng | Đã có công việc đang chạy; không tạo dữ liệu tương tự lần nữa |
| Full DAG executor song song | **Loại** | Không cần cho 1ToolEnv; tăng rủi ro ledger/state và write ordering |
| ReWOO open-loop | **Loại** | Đúng nhánh phụ thuộc observation; kế hoạch trước dễ đoán kết quả |
| Multi-agent verifier/tree search/vote inference | **Loại khỏi final** | Thêm pass/tokens, không được clone/reset env; vote cũ không thắng greedy |
| RL/GRPO mới từ đầu | **Không critical path** | Sparse hash reward, dữ liệu ít, chưa có ưu thế hơn OPD; ưu tiên đối chứng rẻ |
| Speech-to-tool model mới | **Không critical path** | Chưa có benchmark tiếng Việt/same-split đủ mạnh; tăng training/backend risk sát hạn |
| Thêm ASR model/nbest làm ensemble | **Không chọn** | Tham số còn dư chỉ184,6M; tăng latency, nbest/context từng không thắng. Chỉ mở khi oracle mới cho gain và đơn-model budget hợp lệ |

## 4. Luật, license và mức tin cậy nguồn

[Trang chính thức cuộc thi](https://challenge.zalo.ai/?toggle_off_permission=follow_oa) xác nhận timeline; [portal LifeMate](https://challenge.zalo.ai/portal/lifemate) không xuất đầy đủ nội dung qua trình đọc web phiên này. Kit local v3.2.0 README/VERSION xác nhận1545/634, history đã áp dụng, SDK log/hash. Các giới hạn A30/30s/context/params tiếp tục theo STATE/decision-map và phải đối chiếu tài liệu BTC đang hiệu lực ở release; không tuyên bố đã đọc được contract Docker đầy đủ từ portal. [Container contract nội bộ](../container-contract.md) tự ghi là ASSUMED.

[Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) ghi Apache-2.0; [PhoWhisper-large](https://huggingface.co/vinai/PhoWhisper-large) ghi BSD-3-Clause. License cần đóng trong manifest final cùng fine-tune provenance. Paper mở không cấp phép mọi artifact liên quan. Repo không license chỉ dùng để phân tích công khai, không chép implementation. Dữ liệu thi và policy nội bộ UIT không nằm trong nội dung được phép phân phối lại.
