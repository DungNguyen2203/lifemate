# Bài học từ các cuộc thi (ZAC 2018–2025, LifeMate 2026, VLSP/DSTC...)

> File riêng, không thuộc bản đồ quyết định. Thu ngày 03/11/2026 (issue #305). Mọi số trong file là **số tự báo của tác giả nguồn**, chưa đo lại trên LifeMate. Lý do có hai loại, luôn ghi nhãn: `[tác giả]` (nguồn nói) và `[dự đoán của Codex, không phải của tác giả]` (Codex suy ý đồ khi nguồn không nói).

## 0. Đọc nhanh

- **325 nguồn khác nhau** sau khi gộp bảng của 4 agent: ZAC 109, LifeMate 2026 34, cuộc thi khác 182. ZAC 2024 không có nguồn: 2026 là mùa thứ 8, tức năm 2024 không tổ chức (blog Zalo, Sol tìm).
- **Đội LifeMate khác (mục 1):** 26 repo công khai, 17 repo có nội dung LifeMate thật. Không repo nào báo điểm public. Điểm tự báo cao nhất 63.03 trên holdout 200 mẫu với transcript gold (repo 226), 55.21 khi qua ASR.
- **Cách các cuộc thi đo giờ** (mục 3): không ZAC nào nói có tính nạp model; không nguồn nào công bố ngưỡng "differs".
- **Bài học theo ô bản đồ** và **bài học chung** (mục 2): chọn bài nộp bằng phép đo ổn định chứ không bằng một điểm public; ensemble không mặc nhiên đáng nộp; chia tập theo đơn vị có nguy cơ rò.
- Nguồn đã kiểm link gốc (168 dòng quan trọng nhất: có giọng nói hoặc LifeMate): 96 đúng, 24 mẹo đã sửa, 18 sai nguồn (đã loại), 30 không mở được (phần lớn là repo GitHub có thật, người kiểm bị chặn mạng; repo LifeMate đã đọc README qua `gh`).

## Cách làm

1. Bốn agent tìm **độc lập**, cùng phạm vi, mỗi agent ≥ 100 nguồn có ích: Muse (113), Sol gpt-6.1-sol (110), CodeBuddy deepseek-v4.1-flash (110), agy gemini-3.8-flash có `/goal` (106, sau một lượt bổ sung). OpenCode bị bỏ vì hết hạn mức miễn phí của tài khoản.
2. Script mở thử từng link, bỏ trùng, ô trống, link chết; agent thiếu bị giao làm tiếp một lần. Lượt đầu của agy có 20 link 404 (repo bịa).
3. Gộp theo link: 261/325 nguồn chỉ một agent tìm thấy, 16 nguồn cả bốn cùng thấy.
4. Codex gpt-6-astra mở link gốc kiểm 168 dòng. Độ chính xác theo agent (đúng / mẹo sai / sai nguồn / không mở được):
   - muse: 39 / 6 / 3 / 18
   - sol: 42 / 0 / 0 / 1
   - codebuddy: 40 / 5 / 0 / 9
   - agy: 18 / 15 / 15 / 7
5. README của 27 repo LifeMate được tải bằng `gh api` (chỉ README và tên file gốc, không mở file dữ liệu, không clone). Codex tóm tắt (mục 1) và gắn bài học vào ô bản đồ (mục 2).

Quy ước: đọc repo đội khác để tham khảo là "mập mờ-tận dụng" (luật không cấm). Không chép code, không dùng trọng số hay dữ liệu của họ (luật mốc 26/10), không mở file dữ liệu hay nhãn test.

## 1. Các đội LifeMate 2026 khác (README công khai)

### Khảo sát README LifeMate 2026 — issue #305

Nguồn: chỉ `readme/<id>.md`, `readme/<id>.meta` và `l2codes.md` được cung cấp; không mở các liên kết, mã nguồn hay tài liệu mà README dẫn tới. Các nhận xét dưới đây phản ánh lời README, chưa xác minh triển khai hoặc điểm số độc lập.

Quy ước: **có** = README mô tả giải pháp, mô-đun hoặc công cụ cụ thể, kể cả mới kiểm tra CPU/chỉ có harness; **chỉ khung** = giới thiệu, tài liệu đề bài hoặc chỉ dẫn sang tài liệu khác mà chưa mô tả giải pháp đủ cụ thể; **trống** = không có README. Đây là phân loại bằng chứng trong README, không phải kết luận repo không có code. `—` là không có thông tin đủ căn cứ. Không suy ra model, phương pháp hay kết quả chỉ từ tên file trong `.meta`.

“Ô chưa làm” là ô không xuất hiện trong bảng **Việc đội mình đã làm**, kể cả trạng thái ✗, ◐, ⏳ vẫn được coi là đã chạm tới. Đó là khoảng trống **trong bảng được cung cấp**, không khẳng định nhóm chưa từng làm ngoài bảng. Mã ánh xạ do Codex đối chiếu mô tả với bản đồ; ô có hỗ trợ/workflow chưa đồng nghĩa đã chạy thành công. Không gán phương pháp chỉ vì README nhắc lại quy định cuộc thi. Với 105, 284–286, các ô chỉ là tương đồng ngoài bài thi và không được tính thành đội LifeMate áp dụng phương pháp.

| id | Repo | Có nội dung thật? (có / chỉ khung / trống) | ASR | LLM / planner (tên, cỡ) | Cách huấn luyện | Mẹo đáng chú ý (tối đa 3) | Lý do chọn ASR/LLM và mẹo | Điểm tự báo (nếu README có, ghi rõ public/dev) | Ô bản đồ chạm tới (mã, cách nhau bằng dấu phẩy) | Ô mà đội mình chưa làm (theo bảng "việc đội mình đã làm") |
|---|---|---|---|---|---|---|---|---|---|---|
| 97 | MrPickle200/zalo-ai-2026-lifemate | có — baseline | faster-whisper; không nêu checkpoint/cỡ | Qwen3-4B-Instruct-2507, bản Q4_K_M qua Ollama | Không nêu | (1) Chế độ retrieval-assisted; (2) so baseline với oracle-ASR trên validation cố định; (3) resume từ tiền tố đầu ra hợp lệ | Không nêu lý do chọn model hoặc retrieval. [tác giả] Resume dùng để tiếp tục khi lần chạy bị ngắt. Không nêu lý do riêng cho phép so oracle. [dự đoán của Codex, không phải của tác giả] faster-whisper có thể nhằm rút ngắn bước nhận dạng offline; Qwen3-4B-Instruct giữ LLM dưới 5B, còn Q4_K_M có thể giảm bộ nhớ để dành tài nguyên cho ASR. [dự đoán của Codex, không phải của tác giả] Retrieval có thể bổ sung ngữ cảnh liên quan cho planner; so oracle-ASR trên cùng validation giúp tách ảnh hưởng lỗi nghe khỏi lỗi gọi tool. | Không có điểm | L0.3-Chuỗi model, 2.1, 2.3, 8.1, 8.6 | 8.1, 8.6 |
| 98 | aihacker111/Zalo-AI-Challenges-LifeMate | có — pipeline, train và số đo ASR | **Mặc định cập nhật: gipformer1.5-68M**, fine-tune; Qwen3-ASR-0.6B là cấu hình/sơ đồ cũ, đã đo trước/sau fine-tune; hỗ trợ ChunkFormer | Qwen3.5-4B | LoRA r=64; SFT gold + transcript ASR; đổi tên app/tool/tham số; fine-tune ASR. Có recipe RFT giữ quỹ đạo điểm tuyệt đối, chưa báo điểm RFT | (1) Guard validate, chặn read lặp và ID chưa đọc, sửa kiểu/giờ; (2) TF-IDF truy hồi quỹ đạo train làm few-shot, loại ID val; (3) chung code dựng prompt cho SFT/inference, kiểm giống từng ký tự | [tác giả] Chọn gipformer vì WER tốt hơn Qwen3-ASR trên 878 câu val. Không nêu lý do riêng chọn Qwen3.5. [tác giả] LoRA/RFT vừa GPU 24 GB; trộn ASR để quen lỗi nhận dạng; đổi tên để học đọc schema. [tác giả] Guard tránh mất điểm vì mọi call đều bị tính; loại ID val khỏi few-shot để tránh điểm cao giả. Mẹo (3): README nhấn mạnh khớp dữ liệu train/inference nhưng không nêu thêm lý do. [dự đoán của Codex, không phải của tác giả] Qwen3.5-4B có thể được chọn để giữ dung lượng planner gần trần LLM dưới 5B, ghép với ASR nhỏ và chạy offline trên GPU 24 GB. [dự đoán của Codex, không phải của tác giả] TF-IDF có thể đưa quỹ đạo tương tự vào few-shot để gợi ý cách gọi tool; chung code dựng prompt có thể giảm lệch định dạng giữa lúc học và lúc chạy. | **Val ASR, 878 câu:** Qwen gốc 36,1% WER → FT 27,0%; gipformer gốc 16,1% (15,5% dạng văn nói) → FT **10,1%**. Train replay gold 99,99/100 là kiểm pipeline, không phải điểm agent. Không có điểm public | L0.1-h, L0.2-b, L0.3-Chuỗi model, L0.5-b, 2.2, 2.3, 3.1, 3.2b, 3.3, 3.7, 3.10, 3.12, 3.14, 4b.1, 4b.3, 4b.4, 4b.5, 5.1, 6.3, 7.1, 7.4, 12.7, 8.5b, 8.5c | L0.1-h, 2.2, 3.1, 3.3, 3.10, 4b.1, 4b.3, 4b.5, 6.3, 7.1, 8.5c |
| 99 | DrHieuALaska/LifeMate | có — benchmark/harness, chưa có model | Chỉ protocol ASR, không có model | Chỉ protocol agent và vòng next-action có giới hạn; không có LLM | README nói chưa có pipeline fine-tune | (1) Dev cố định 193 ID, kiểm manifest; (2) input agent tách nhãn evaluator và sao chép độc lập; (3) replay dự đoán và phân loại lỗi, không coi `ok=true` là hoàn thành | Không có model để giải thích lựa chọn. [tác giả] Tách input để agent không nhận nhãn; giao diện chung cho phép adapter model mới tái dùng metric. [tác giả] `ok=true` chỉ là chấp nhận call, không chứng minh hoàn thành yêu cầu. Không nêu lý do chọn đúng 193 ID. [dự đoán của Codex, không phải của tác giả] không đủ thông tin để đoán. [dự đoán của Codex, không phải của tác giả] Giữ cố định 193 ID và kiểm manifest có thể giúp so các lần chạy trên cùng dữ liệu; chưa đủ căn cứ đoán vì sao chọn chính xác số 193. | Không có điểm model; đầu ra toàn rỗng chỉ là smoke không model. Replay trạng thái là chẩn đoán, chưa xác nhận metric chính thức | L0.2-b, L0.5-b, 6.10, 4b.7 | 4b.7 |
| 100 | whoisLePhuc/lifemate-agent | có — text baseline và pilot QLoRA thật | Chưa triển khai | Transformers offline; không nêu checkpoint/cỡ. Có chế độ **Qwen native tool-calling**, chưa đủ xác định model nền | QLoRA, dữ liệu next-action với completion-only mask; pilot 100 bước; full epoch và outer-dev adapter còn chờ | (1) So custom JSON với Qwen native; (2) `grounded_v1` tùy chọn: kiểm reference/tiền/ngày, phản hồi clarification và chặn lặp; (3) kiểm trace bằng replay độc lập | Không nêu lý do chọn model. Không nêu động cơ ban đầu của (1)/(2), nhưng [tác giả] native và grounded chưa được nâng thành mặc định vì điểm chẩn đoán giảm; heuristic còn từ chối cả quỹ đạo gold hợp lệ. Không nêu lý do riêng cho (3). [dự đoán của Codex, không phải của tác giả] không đủ thông tin để đoán. [dự đoán của Codex, không phải của tác giả] So native/custom JSON có thể nhằm giảm lỗi định dạng; grounded_v1 có thể nhằm tránh tham số thiếu căn cứ và call lặp; replay độc lập có thể phát hiện trace hoặc trạng thái cuối không tái lập được. | **Dev 309, local không chứng nhận:** 0,1552; 109 hash chuẩn hóa, 82 raw-state, 30 exact-call khớp. **Inner-val 124:** 0,18737 → **0,32133**, ask recall 0/17. **Train diagnostic 16:** native 0,31875 → 0,21875; grounded 0,31875 → 0,28125. Không có public | 3.2b, 3.3, 5.4, 7.6 | 3.3, 5.4, 7.6 |
| 101 | leonalav/lifemate | có — pipeline kiểm CPU, model/GPU chưa chứng minh đầy đủ | gipformer1.5-68M-rnnt qua sherpa-onnx | Qwen3.5-4B; README đếm **4,66B** gồm vision tower không dùng; tổng ~4,73B | Có QLoRA, next-action dataset, merge adapter; chưa có kết quả train model trong README | (1) Runtime ASR ONNX; (2) chuẩn hóa số/ngày tiếng Việt; (3) ngân sách nội bộ 25 giây và context 16.384 | Không nêu lý do riêng chọn hai model hay (1)/(2). [tác giả] Tổng tham số và context nằm trong giới hạn; ngân sách nội bộ 25 giây đối chiếu giới hạn 30 giây. Đây là lập luận tuân thủ, không phải bằng chứng model tốt hơn. [dự đoán của Codex, không phải của tác giả] Gipformer 68M có thể tiết kiệm ngân sách tham số cho Qwen3.5-4B; Qwen có thể cung cấp planner offline gần trần 5B trong hệ tổng dưới 6B. [dự đoán của Codex, không phải của tác giả] ONNX có thể giảm chi phí chạy ASR để dành thời gian cho vòng tool; chuẩn hóa số/ngày tiếng Việt có thể giảm lỗi chuyển lời nói thành tham số. | **Train kiểm pipeline:** gold replay 100/100, toàn rỗng 7,18/100; không phải điểm model. Thời gian tham chiếu 10,91 giây nhưng README đồng thời nói mới xác minh pipeline CPU; không có điểm dev/public | 2.2, 2.3, 3.2b, 4b.6, 12.7, 12.9, 8.5c | 2.2, 4b.6, 8.5c |
| 102 | Nguyen-Le-Tuan/ZAIC_2026 | chỉ khung — chỉ dẫn sang nhật ký/tài liệu và PR pipeline | Không nêu | Không nêu | Chỉ nhắc module sinh SFT/train LoRA, chưa có chi tiết | Không đủ thông tin | Không nêu. [dự đoán của Codex, không phải của tác giả] không đủ thông tin để đoán. | Không có | — | — |
| 103 | bmhungqb/zaloai2026-lifemate | có — README rất ngắn nhưng nêu cấu hình baseline | Whisper, không nêu bản/cỡ | Qwen3-4B-Instruct, agent JSON-action | Không nêu | (1) JSON-action trên zaic_tools; (2) runner Kaggle ghép ASR + agent | Không nêu lý do chọn ASR, LLM hoặc hai mẹo. [dự đoán của Codex, không phải của tác giả] Whisper có thể cung cấp bản chép lời cho pipeline tiếng Việt; Qwen3-4B-Instruct có thể làm planner dưới trần 5B, nhưng chưa rõ cỡ Whisper để kiểm tổng dưới 6B. [dự đoán của Codex, không phải của tác giả] JSON-action có thể giúp chuyển đầu ra LLM thành lời gọi zaic_tools; runner Kaggle có thể giúp chạy liền ASR và agent trên cùng môi trường. | Không có | L0.3-Chuỗi model, 2.1, 2.3, 5.4 | 5.4 |
| 104 | ngodongnguyen/ZaloAIChallenge | có — workflow cụ thể, còn giả định định dạng dữ liệu | PhoWhisper-large ~1,5B | Qwen2.5-3B-Instruct, LoRA merged; tổng ~4,5B | LoRA SFT trên trajectories; tùy chọn dùng transcript ASR thật | (1) Train trên chữ ASR; (2) `env.validate` trước `env.call`; (3) holdout theo train ID để đánh giá mẫu chưa thấy | Không nêu lý do chất lượng của lựa chọn model; [tác giả] tổng ~4,5B dưới 6B. [tác giả] (1) giúp LLM chịu lỗi ASR; (2) để call sai schema không vào log; (3) đánh giá trên ID chưa thấy. [dự đoán của Codex, không phải của tác giả] PhoWhisper-large có thể được ưu tiên cho nhận dạng tiếng Việt; Qwen2.5-3B-Instruct chừa ngân sách cho ASR 1,5B và có thể học chuỗi tool qua LoRA trong cấu hình offline. | Không có điểm; scorer chỉ xấp xỉ, **không kiểm state_hash** | L0.3-Chuỗi model, 2.1, 2.3, 3.2b, 3.10, 7.1 | 3.10, 7.1 |
| 105 | dakiemdarktharr/NoSleepClub_zalo_hacks | có — **NORA desktop; chưa tích hợp adapter nộp LifeMate** | Whisper large-v3-turbo Q5_0, CPU; Silero VAD/resample | `gpt-6-luna`, `xhigh` qua Responses API; không nêu cỡ; không phải LLM offline của bài thi | Không nêu huấn luyện; kiểm thử tích hợp dùng assets có sẵn, chưa dùng dữ liệu thi | (1) VAD/resample trước ASR; (2) goal checkpoint/input journal/effect receipts qua restart; (3) native worker resident, một ASR/TTS worker mỗi lúc | Không nêu lý do chọn checkpoint ASR hoặc model API. [tác giả] (2) giữ mục tiêu/tham số qua gián đoạn, phục hồi an toàn. Không nêu lý do riêng cho (1)/(3); có báo ngân sách tài nguyên của hệ thống. [dự đoán của Codex, không phải của tác giả] Whisper turbo Q5_0 có thể giảm bộ nhớ và thời gian ASR trên CPU; dùng gpt-6-luna qua API có thể tránh phải chứa LLM trên máy trong ngân sách RAM của NORA, nhưng không phù hợp yêu cầu offline LifeMate. [dự đoán của Codex, không phải của tác giả] VAD/resample có thể giảm phần im lặng và đưa audio về đầu vào phù hợp; worker resident có thể tránh nạp lại model, còn chỉ một worker ASR/TTS mỗi lúc có thể hạn chế đỉnh bộ nhớ. | Không có điểm LifeMate/WER; chỉ tài nguyên và fixture synthetic 1,68 giây: final text ~16,2 giây, playback drain 25 giây | L0.3-Chuỗi model, 2.1, 4a.1, 8.6 (tương đồng ngoài bài thi) | 8.6 (ngoài bài thi) |
| 106 | AIVIETNAM-AIO-tlee/ZAIC2026-LifeMate | có — mô-đun ASR và adapter | Mặc định `openai/whisper-small`; README không nêu số tham số | Planner factory bên tích hợp cung cấp; không nêu model | Không nêu | (1) Tiền xử lý audio và chuẩn hóa transcript tiếng Việt; (2) thay planner qua factory; (3) bộ đánh giá ASR/runtime | Không nêu lý do chọn ASR hay từng mẹo; chưa có model planner để đối chiếu. [dự đoán của Codex, không phải của tác giả] Whisper-small có thể là baseline ASR gọn để dành tài nguyên và thời gian cho planner trong giới hạn 30 giây. [dự đoán của Codex, không phải của tác giả] Tiền xử lý/chuẩn hóa có thể giảm sai lệch đầu vào tiếng Việt; factory có thể cho phép đổi planner độc lập với ASR; đo ASR/runtime có thể kiểm cả chất lượng nghe và ngân sách thời gian. [dự đoán của Codex, không phải của tác giả] không đủ thông tin để đoán. | Không có | L0.3-Chuỗi model, 2.1 | — |
| 107 | TheTamT3/LifeMate | trống — tệp ghi “không có README” | Không rõ | Không rõ | Không rõ | — | Không có README để xác định. [dự đoán của Codex, không phải của tác giả] không đủ thông tin để đoán. | Không có | — | — |
| 108 | awun0105/JSON-lifemate | có — pipeline, workflow huấn luyện | Whisper-large-v3 qua faster-whisper | Qwen3-4B-Instruct-2507 | Fine-tune LLM bằng ms-swift, dữ liệu **70% chữ ASR**; chọn 2 checkpoint rồi chấm agent thật. Có module train ASR nhưng chưa báo thí nghiệm. README giải thích QLoRA, không đủ xác nhận cấu hình train cụ thể | (1) Bảng lịch trong prompt; (2) watchdog 29 giây ngắt bước đang chạy, giữ call đã làm; (3) template train/inference khớp từng token, chọn checkpoint bằng điểm agent | Không nêu lý do riêng chọn hai model. [tác giả] (1) để LLM không phải tự đếm ngày; (2) có đồng hồ riêng mỗi mẫu, giữ kết quả đã gọi khi hết giờ. Không nêu lý do riêng của kiểm template/chọn hai checkpoint. [tác giả] Guard chặn trước Env vì call sai vẫn bị tính điểm. [dự đoán của Codex, không phải của tác giả] Whisper-large-v3 có thể nhằm ưu tiên chất lượng bản chép lời, dùng faster-whisper để giảm thời gian ASR; Qwen3-4B-Instruct có thể đảm nhiệm gọi tool offline dưới trần LLM 5B. [dự đoán của Codex, không phải của tác giả] Kiểm template có thể giảm lệch phân bố token giữa train và inference; chấm hai checkpoint bằng agent thật có thể chọn bản làm đúng tác vụ với chi phí đánh giá có giới hạn. | Không có điểm agent dev/public; **100 điểm với model giả** chỉ kiểm pipeline | L0.2-b, L0.3-Chuỗi model, 2.1, 2.3, 3.10, 12.7, 12.8, 8.6, 8.9a, 8.9b | 3.10, 12.8, 8.6, 8.9b |
| 109 | nguyenanhnguyen/zaloAi_lifemate | có — inference và so ASR | PhoWhisper-large **1,543B** đang dùng; đã so EraX-WoW-Turbo-V1.1 và Whisper-large-v3-turbo, đều 809M | Qwen3-4B-Instruct-2507 **4,022B**; bf16 trên A30, 4-bit trên GPU <10 GiB | **Chưa fine-tune** ASR/LLM; chỉ pipeline suy luận | (1) Nén/định tuyến schema, prompt ~1.800 token; (2) GPU nhỏ: LLM 4-bit, ASR thành pha GPU riêng; (3) batch cả history ASR của một mẫu, tái dùng KV giữa lượt tool | [tác giả] Giữ PhoWhisper vì WER tốt hơn hai turbo khoảng 5 điểm trên 12 mẫu; tổng hai model 5,57B trong giới hạn, không có lý do chất lượng riêng cho Qwen. [tác giả] (1) giảm prefill trên GPU nhỏ; (2) tránh tràn VRAM, ASR GPU 3,1 giây/file thay vì CPU 24,5 giây. Không nêu lý do riêng cho (3). Nhận định “độ sâu decoder quyết định” là kết luận của tác giả từ phép so này, chưa được xác minh. [dự đoán của Codex, không phải của tác giả] Qwen3-4B-Instruct có thể dành phần lớn ngân sách tham số cho planner offline mà vẫn ghép được PhoWhisper dưới tổng 6B. [dự đoán của Codex, không phải của tác giả] Batch history ASR có thể tận dụng GPU tốt hơn; tái dùng KV có thể tránh tính lại ngữ cảnh giữa các lượt tool, hướng tới giới hạn 30 giây. | **Train n=12, WER:** PhoWhisper 23,59%, EraX 28,17%, Whisper turbo 28,87%. Không có điểm agent public/dev. RTX 2050 ~34 giây/mẫu, không đạt 30 giây; cấu hình này khác cấu hình A30 | L0.1-a, L0.1-h, L0.2-b, L0.3-Chuỗi model, 2.1, 2.3, 3.1, 4b.1, 4b.3, 4b.6, 6.10, 7.11, 8.1, 8.7, 8.8, 8.9a, 8.9b | L0.1-h, 3.1, 4b.1, 4b.3, 4b.6, 8.1, 8.7, 8.8, 8.9b |
| 110 | AIVIETNAM-AIO-Dewey/Zalo-AIC-2026-Lifemate | có — text baseline/kiểm CPU, chưa chạy model GPU | Chưa làm; dùng transcript gold | Qwen3-4B, no thinking | Baseline không fine-tune; LoRA là bước sau, chưa có kết quả | (1) Chọn một tool, kiểm schema rồi đưa observation lại model; (2) dùng history nhưng không chạy lại hành động cũ; (3) tách kiểm CPU khỏi chất lượng GPU | Không nêu lý do chọn Qwen/no thinking. [tác giả] Transcript gold phục vụ đánh giá text baseline, ASR/fine-tune để sau. Không nêu lý do riêng cho ba mẹo ngoài mô tả luồng và nguyên tắc đánh giá. [dự đoán của Codex, không phải của tác giả] Qwen3-4B có thể làm baseline planner dưới trần 5B; no thinking có thể giảm token sinh và thời gian suy luận trong ngân sách 30 giây. [dự đoán của Codex, không phải của tác giả] Kiểm schema rồi đưa observation lại model có thể giảm call sai và hỗ trợ bước phụ thuộc; không chạy lại history có thể tránh lặp tác động; tách kiểm CPU/GPU có thể tránh nhầm pipeline đúng với model làm tốt. | Không có điểm model; replay gold 1.545 mẫu khớp đích và 9 kiểm CPU bằng model giả | L0.2-b, L0.5-b, 2.3, 3.1, 7.2, 4b.7 | 3.1, 4b.7 |
| 111 | Quandinh030106/LifeMate-Voice2Action-Agent | có — có hai thế hệ pipeline, chưa có điểm chứng minh tuyên bố chất lượng | Baseline PhoWhisper-small **244M**; v2 NVIDIA Parakeet, **không nêu checkpoint/cỡ** | Qwen2.5-1.5B-Instruct baseline hoặc 3B; v2 Qwen2.5-3B-Instruct LoRA merged | LoRA SFT trên 1.545 mẫu đa lượt/quỹ đạo train; có baseline không fine-tune | (1) Lọc installed_apps và nén schema ~2K token; (2) ràng buộc thời gian tương đối; (3) parser nhận tag Qwen, codeblock và JSON thô | [tác giả] PhoWhisper-small chuyên tiếng Việt ba miền; hệ baseline ~1,7B trong ngân sách. Không nêu lý do riêng chọn Qwen hoặc Parakeet. [tác giả] Schema nén nằm dưới trần context. Không nêu lý do riêng cho ràng buộc thời gian/parser nhiều định dạng. [dự đoán của Codex, không phải của tác giả] Qwen2.5-1.5B/3B có thể chừa tài nguyên cho ASR và các lượt tool offline; Parakeet ở nhánh v2 có thể là thử nghiệm cải thiện bước nghe, nhưng thiếu checkpoint và WER để đoán ưu thế cụ thể. [dự đoán của Codex, không phải của tác giả] Lọc installed_apps có thể tránh chọn tool không sẵn có; ràng buộc thời gian có thể giảm sai ngày tương đối; parser nhiều định dạng có thể thu được call hợp lệ dù LLM thay cách bọc đầu ra. | Không có điểm public/dev. “100% valid schema”, “production-ready”, “top-tier” không phải điểm chất lượng agent | L0.2-b, L0.3-Chuỗi model, L0.5-b, 2.1, 2.3, 3.1, 3.2b, 3.3, 4b.1, 4b.3, 4b.6, 4b.7, 5.4, 12.7 | 3.1, 3.3, 4b.1, 4b.3, 4b.6, 4b.7, 5.4 |
| 112 | nambon2k3/lifemate-voice | chỉ khung — mô tả đề bài, năng lực “to build” | Không nêu | Không nêu | Không nêu | Chưa có mẹo triển khai riêng; read-before-write/ask/ngoài phạm vi chỉ là yêu cầu bài toán | Không có lựa chọn cụ thể để xác định lý do. [dự đoán của Codex, không phải của tác giả] không đủ thông tin để đoán. | Không có | — | — |
| 113 | vansonnguyentrong-gif/LifeMate-Turning-voice-into-action | chỉ khung — README gói dữ liệu/hướng dẫn BTC | Chỉ placeholder ASR | Chỉ placeholder LLM | Không nêu | Ví dụ ToolEnv và skeleton infer, không có phương pháp riêng của đội | Không nêu. [dự đoán của Codex, không phải của tác giả] không đủ thông tin để đoán. | Không có | — | — |
| 136 | Nguyen-Le-Tuan/ZAIC_2026 | chỉ khung — **trùng repo và README với 102** | Không nêu | Không nêu | Chỉ nhắc module SFT/LoRA | Không đủ thông tin | Không nêu. [dự đoán của Codex, không phải của tác giả] không đủ thông tin để đoán. | Không có | — | — |
| 137 | trtkiet/zalo-ai-challenge | có — toolkit train/infer, GPU còn cần xác minh | Mặc định Gipformer 1.5, Zipformer RNN-T; không nêu cỡ. PhoWhisper-medium là lựa chọn inference | Qwen SEA-LION v4 **4B VL**, dùng text-only | Hỗ trợ fine-tune Gipformer và LoRA/QLoRA LLM; chưa xác minh CUDA train, VRAM và exported-model inference trên GPU đích | (1) ASR cả yêu cầu cuối và history; (2) manifest train/val chia theo nhóm; (3) phân biệt teacher-forced next-step eval với điểm final-state | Không nêu lý do chọn Gipformer, SEA-LION hay từng mẹo. [tác giả] `eval-llm` chỉ đo bước tiếp theo có teacher forcing, không đo điểm thi cuối; kiểm submission cũng không xác minh trạng thái cuối độc lập. [dự đoán của Codex, không phải của tác giả] Gipformer có thể thuận tiện cho chu trình fine-tune/eval/export đã hỗ trợ; PhoWhisper-medium có thể làm phương án đối chiếu inference; SEA-LION 4B text-only có thể phục vụ planner dưới trần 5B qua LoRA/QLoRA offline, chưa đủ số đếm để xác nhận tổng dưới 6B. [dự đoán của Codex, không phải của tác giả] ASR history có thể giữ thông tin tham chiếu từ lượt trước; chia theo nhóm có thể hạn chế mẫu liên quan lọt sang validation; tách next-step khỏi final-state có thể tránh đánh giá quá cao khả năng hoàn thành chuỗi tool. | Không có điểm public/dev | L0.1-h, L0.2-b, L0.3-Chuỗi model, 2.1, 2.2, 2.3, 3.2b, 3.14 | L0.1-h, 2.2 |
| 225 | quyen244/zai2926 | có — harness đánh giá/EDA và benchmark ASR | Có benchmark, không nêu model | Không nêu | Không nêu | (1) CV5 phân tầng + leave-app-out; (2) taxonomy cấu trúc/ngôn ngữ; (3) listening sheet để nghe lại | Không nêu lý do chọn model hoặc ba mẹo. [dự đoán của Codex, không phải của tác giả] không đủ thông tin để đoán. [dự đoán của Codex, không phải của tác giả] CV5 phân tầng có thể giảm phụ thuộc một lần chia, leave-app-out có thể kiểm khả năng xử lý app mới; taxonomy có thể khoanh nhóm lỗi; listening sheet có thể giúp đối chiếu lỗi nghe với audio. | Không có; README chỉ dẫn sang report, không chứa kết quả | — (đánh giá/EDA, chưa đủ gán họ phương pháp) | — |
| 226 | minggu151623/zalo_ai_challenge | có — pipeline và kết quả holdout | PhoWhisper-large, LoRA fine-tune audio train | Qwen3-4B-Instruct-2507, vLLM | LoRA ASR; LoRA SFT LLM trên gold tool-call episodes + synthetic cho app không có trong train | (1) Synthetic cho app ngoài train; (2) đo riêng gold text/ASR text trên cùng holdout; (3) fine-tune ASR bằng LoRA | Không nêu lý do chọn hai model hay động cơ riêng từng mẹo. README cho phép quan sát mức cải thiện sau SFT/LoRA nhưng không trình bày đó là lý do lựa chọn ban đầu. [dự đoán của Codex, không phải của tác giả] PhoWhisper-large có thể được chọn cho nhận dạng tiếng Việt; Qwen3-4B-Instruct có thể học gọi tool qua SFT và chạy offline dưới trần LLM 5B. [dự đoán của Codex, không phải của tác giả] Synthetic cho app ngoài train có thể giúp tổng quát hóa schema; so gold/ASR trên cùng holdout có thể tách tổn thất do nhận dạng; LoRA ASR có thể thích nghi với audio của bài thi mà chỉ cập nhật một phần nhỏ trọng số. | **Dev/holdout 200 mẫu từ train:** base + gold 23,65; SFT + gold **63,03**; SFT + ASR đã FT **55,21**. WER holdout **27,3% → 8,4%**. Không có public | L0.3-Chuỗi model, 1.2, 2.1, 2.3, 3.2b, 3.14 | — |
| 227 | hoangducanh1865/ZaloAIChallenge | có — hướng audio-LM đầu-cuối, chưa có kết quả | Không dùng ASR riêng | Lệnh mẫu `gemma4_e4b` (Gemma 4; tên cấu hình E4B, chưa có số đếm tham số). Có adapter Qwen2.5-Omni, Granite Speech, Voxtral, Kimi Audio; không nêu bản/cỡ | Không mô tả training dù có tên train.py trong metadata | (1) Audio trực tiếp vào model cùng context/history/schema; (2) sinh danh sách tool_calls mỗi lượt; (3) trả observation lại model đến khi danh sách rỗng | Không nêu lý do chọn audio-LM, model cụ thể hay các mẹo; không có số đo để kết luận hướng này hơn cascade. [dự đoán của Codex, không phải của tác giả] Audio-LM trực tiếp có thể tránh mất thông tin qua bước chuyển thành transcript; Gemma 4 trong lệnh mẫu và các adapter có thể tạo điểm xuất phát để so các model nhận audio, chưa đủ căn cứ đoán ưu thế riêng hay khả năng đáp ứng giới hạn tham số/thời gian. [dự đoán của Codex, không phải của tác giả] Đưa context/history/schema cùng audio có thể hỗ trợ giải tham chiếu và chọn tool; danh sách tool_calls có thể gom nhiều call trong một lượt sinh; phản hồi observation có thể giúp quyết định bước tiếp theo và dừng khi xong. | Không có | L0.3-Một model đa phương thức, L0.2-b, L0.5-b, 2.5 (hướng kiến trúc, chưa xác minh ≤6B), 4b.1, 4b.7, 5.4 | L0.3-Một model đa phương thức, 2.5 (chưa xác minh giới hạn), 4b.1, 4b.7, 5.4 |
| 228 | lenamkhanhh/ZaloAIC | có — harness tích hợp model | Do bên tích hợp nạp, không nêu model | Do bên tích hợp nạp; một dict tool call mỗi bước; không nêu cỡ | Checkpoint fine-tune do bên tích hợp cung cấp, README không mô tả cách train | (1) G&G shadow-only; (2) grounding có thể sửa proposal nhưng mặc định tắt; (3) CPU self-check và smoke GPU so nối tiếp/gom nhóm | Không có model cụ thể để giải thích. [tác giả] Không tự bật các cờ khi đổi checkpoint; parser cũ không tự tương thích native tags/nhiều call của checkpoint mới, cần bridge. Không nêu lý do thuật toán riêng của (1)/(2)/(3). [dự đoán của Codex, không phải của tác giả] không đủ thông tin để đoán. [dự đoán của Codex, không phải của tác giả] G&G shadow-only có thể giúp quan sát quyết định trước khi cho phép chặn tool; grounding tùy chọn có thể kiểm tác động sửa proposal; self-check và so nối tiếp/gom nhóm có thể phát hiện lỗi tích hợp hoặc thay đổi hành vi khi gom nhóm. | **Smoke GPU 20 mẫu, model gốc: 0,05**, điểm chẩn đoán; không nêu đây là dev hay public, không chứng minh chất lượng checkpoint fine-tune | L0.2-b | — |
| 284 | vuhai2002/zalo-agent | có — **agent Zalo thật, không phải giải pháp LifeMate được mô tả** | Không nêu ASR | Provider tùy chọn OpenAI-compatible/Anthropic/Google; không chốt model/cỡ | Không nêu huấn luyện | (1) Loại tool kênh Bot không hỗ trợ khỏi schema; (2) rolling summary và ngân sách token, bỏ ảnh cũ trước; (3) streaming mọi lời gọi LLM | [tác giả] Provider-agnostic để không phụ thuộc nhà cung cấp. [tác giả] (1) API không có method, giảm token và tránh gọi tool không tồn tại; (2) giữ lại nội dung ngoài cửa sổ replay; (3) tránh Cloudflare cắt trước byte đầu, thử non-stream lỗi ở 125 giây còn stream hoàn thành 135 giây. [dự đoán của Codex, không phải của tác giả] không đủ thông tin để đoán. | Không có điểm LifeMate; 2.657 test và 17 case eval không phải điểm thi | L0.2-b, L0.5-b, 4b.4, 4b.6, 6.10, 8.9b (tương đồng ngoài bài thi) | 4b.6, 8.9b (ngoài bài thi) |
| 285 | PhucMPham/zalo-agent-cli | có — **CLI/MCP Zalo, không phải agent LifeMate** | Không có mô tả ASR | Không có planner riêng; Claude Code/Desktop/OpenClaw chỉ là client tích hợp, không phải tên checkpoint | Không nêu | (1) JSON output cho mọi lệnh; (2) chế độ interactive/non-interactive; (3) MCP 7 tool với reconnect/backoff, thread filter | Không có model để giải thích. [tác giả] (1) phục vụ scripting/AI agent; (2) phục vụ người dùng và AI/CI/CD. Không nêu lý do riêng cho (3). [dự đoán của Codex, không phải của tác giả] không đủ thông tin để đoán. [dự đoán của Codex, không phải của tác giả] MCP có thể giúp client AI gọi chức năng Zalo qua giao diện chung; reconnect/backoff có thể phục hồi kết nối mà tránh thử lại dồn dập; thread filter có thể giới hạn tin nhắn đưa vào agent. | Không có | — (JSON của CLI không đồng nghĩa decode JSON của planner) | — |
| 286 | aizaloapp/zalo-flow | có — **webhook/chatbot Zalo, không phải giải pháp LifeMate** | Không nêu ASR | Hỗ trợ Gemini 2.5 Flash/Pro, DeepSeek V3/R1 và provider OpenAI/Groq/Ollama/Z.AI; không có model offline cố định/cỡ | Không nêu fine-tune; có few-shot lấy từ hội thoại | (1) Fallback model/provider; (2) khóa và buffer từng thread; (3) human takeover hủy debounce/buffer, kiểm trước từng chunk | Không nêu lý do chọn model cụ thể. [tác giả] (1) xử lý quota 429, lỗi 500/502/503/mạng; (2) tránh race và gửi hai tin chồng chéo; (3) dừng bot khi admin can thiệp. [dự đoán của Codex, không phải của tác giả] Hỗ trợ Gemini/DeepSeek cùng nhiều provider có thể nhằm cho phép thay nguồn trả lời và chọn model dự phòng trong chatbot; README chưa đủ để suy ra lợi thế từng model hay cấu hình đáp ứng offline, dưới 6B và 30 giây của LifeMate. | Không có điểm LifeMate; 60/60 test suites không phải điểm agent | 9.7 (tương đồng fallback ngoài bài thi) | 9.7 (ngoài bài thi) |
| 291 | AIVIETNAM-AIO-lamnyan/zaic-lifemate | chỉ khung — tên và một câu mục tiêu | Không nêu | Không nêu | Không nêu | — | Không nêu. [dự đoán của Codex, không phải của tác giả] không đủ thông tin để đoán. | Không có | — | — |

#### Tổng hợp

##### 1. Số repo và model được mô tả

- Có **27 dòng đầu vào nhưng 26 repo duy nhất**: id **102 và 136 trùng nhau**. Theo README: **21 có nội dung thật, 5 chỉ khung, 1 trống**; bỏ trùng còn **21 có, 4 chỉ khung, 1 trống**.
- Trong 21 repo có nội dung, **17 repo có nội dung liên quan trực tiếp LifeMate** (kể cả harness/EDA/text baseline): 97, 98, 99, 100, 101, 103, 104, 106, 108, 109, 110, 111, 137, 225, 226, 227, 228. **Bốn repo 105, 284, 285, 286** có sản phẩm cụ thể nhưng README không mô tả bản thi LifeMate hoàn chỉnh; không đưa chúng vào thống kê model/phương pháp của đội thi. Không suy từ số repo ra số đội độc lập nếu không có bằng chứng; bên dưới dùng mỗi repo duy nhất làm đơn vị đếm.

Model được dùng hoặc hỗ trợ trong **17 repo liên quan**, đếm mỗi repo một lần trong mỗi hàng; các hàng không loại trừ nhau:

| ASR / họ ASR | Số repo | id | Phân biệt sử dụng với lựa chọn khác |
|---|---:|---|---|
| PhoWhisper | **5** | 104, 109, 111, 137, 226 | Large: 104, 109, 226; small: baseline 111; medium: lựa chọn inference 137. Nếu chỉ lấy cấu hình đang dùng/baseline được mô tả, bỏ lựa chọn phụ 137 còn **4** |
| Whisper không mang tên PhoWhisper | **5** | 97, 103, 106, 108, 109 | faster-whisper chưa rõ checkpoint 97; Whisper chưa rõ bản 103; small 106; large-v3 108; turbo chỉ là đối chứng đã bỏ ở 109. Bỏ đối chứng 109 còn **4** |
| Gipformer / Zipformer RNN-T | **3** | 98, 101, 137 | Mặc định cả ba; 98 báo WER trước/sau FT, 137 vẫn cần xác minh GPU |
| Qwen3-ASR-0.6B | **1** | 98 | Đã thử trước/sau FT; README cập nhật chuyển mặc định sang gipformer |
| ChunkFormer | **1** | 98 | Có tùy chọn engine; không có số đo riêng trong README |
| NVIDIA Parakeet | **1** | 111 | Hướng v2; không nêu checkpoint, cỡ hay WER |
| EraX-WoW-Turbo-V1.1 | **1** | 109 | Đối chứng đã đo, không giữ làm mặc định |

Không gộp EraX vào hàng Whisper vì README không xác định kiến trúc đó; không cộng tổng các hàng thành số đội. Repo 227 dùng audio-LM trực tiếp; 99, 100, 110, 225, 228 không chỉ định ASR đang chạy. Các con số ở bảng là số README đề cập cấu hình, không phải số đội đã nộp thành công.

| LLM / planner | Số repo | id | Ghi chú |
|---|---:|---|---|
| Qwen3-4B / Qwen3-4B-Instruct(-2507) | **6** | 97, 103, 108, 109, 110, 226 | 110 mới text baseline kiểm CPU; không tính Qwen3.5 vào hàng này |
| Qwen3.5-4B | **2** | 98, 101 | 101 báo số đếm thật 4,66B gồm vision tower |
| Qwen2.5-Instruct | **2** | 104, 111 | Bản 3B ở cả hai; 1.5B thêm ở baseline 111 |
| Qwen SEA-LION v4 4B VL | **1** | 137 | Text-only, LoRA/QLoRA được hỗ trợ |
| Gemma 4, cấu hình `gemma4_e4b` | **1** | 227 | Audio-LM trong lệnh chạy mẫu; chưa xác nhận tổng tham số |
| Qwen2.5-Omni, Granite Speech, Voxtral, Kimi Audio | **1 mỗi tên** | 227 | Các adapter được liệt kê; không có điểm so sánh/cỡ checkpoint |

Như vậy **11 repo** chỉ định một dòng Qwen văn bản làm planner (6 + 2 + 2 + 1); không tính adapter Omni của 227 hoặc “Qwen native” chưa rõ checkpoint của 100. Không thể chọn một LLM cụ thể cho 99, 100, 106, 225, 228 từ README. Model API của 105/284/286 và tên ứng dụng agent ở 285 không được nhập vào các số đếm trên.

##### 2. Ô nhiều repo khác chạm tới nhưng chưa có trong bảng việc đội mình

Chỉ tính 17 repo liên quan LifeMate, mỗi repo một lần/ô, tối thiểu **2 repo**; số đếm bao gồm workflow hoặc tính năng hỗ trợ đã mô tả, không khẳng định tất cả đã được thử nghiệm GPU. Không tính các mục chỉ là kế hoạch tương lai hay yêu cầu đề bài. `4b.5` của 98 là biến thể truy hồi TF-IDF quỹ đạo, không có bằng chứng chọn theo chữ ký cấu trúc gold.

| Ô chưa có trong bảng việc nhóm | Số repo | Repo id | Bằng chứng/phạm vi cần lưu ý |
|---|---:|---|---|
| 3.1 — chỉ prompt/few-shot, không fine-tune | **4** | 98, 109, 110, 111 | Nhánh baseline ở 98/111, inference chưa train ở 109, text baseline ở 110. Đây chỉ là thiếu dòng tương ứng trong bảng việc nhóm, không suy ra nhóm chưa từng chạy model gốc |
| 4b.1 — lọc tool theo installed_apps | **4** | 98, 109, 111, 227 | Prompt/catalog theo app được cài; có thể là yêu cầu hiển nhiên của bài toán, chính bản đồ cũng ghi còn mở |
| 4b.7 — đưa ngữ cảnh người dùng vào prompt/input | **4** | 99, 110, 111, 227 | 99 là giao diện harness, 110 mới kiểm CPU; không coi đây là lợi thế đã đo |
| 5.4 — định dạng JSON/tag/native của model | **4** | 100, 103, 111, 227 | 100 có so native/custom; 111 parser nhiều định dạng; 103/227 sinh JSON. Khác decode ràng buộc 5.1 mà nhóm đã xét |
| 2.2 — ASR CTC/transducer | **3** | 98, 101, 137 | Gipformer/Zipformer RNN-T; chỉ 98 có WER trong README |
| 3.10 — huấn luyện planner trên chữ ASR nhiễu | **3** | 98, 104, 108 | 104 là tùy chọn workflow; 108 nêu 70% chữ ASR |
| 3.3 — SFT đa lượt/trace hoặc completion mask | **3** | 98, 100, 111 | 98 dựng hội thoại SFT khớp runtime; 100 có next-action/completion-only mask; 111 SFT quỹ đạo đa lượt. Không khẳng định cả ba dùng cùng loại mask |
| 4b.3 — nén schema | **3** | 98, 109, 111 | Render schema gọn ở 98; nén/định tuyến ở 109; condensation ở 111 |
| 4b.6 — ngân sách token ngữ cảnh | **3** | 101, 109, 111 | 101 nêu trần context 16.384, chưa mô tả phân bổ động; 109 giới hạn prompt ~1.800; 111 schema ~2K |
| L0.1-h — ASR cả lịch sử | **3** | 98, 109, 137 | 109 batch history trong một lượt; không có bằng chứng ba repo dùng cùng cách chọn lượt |
| 7.1 — SDK validate trước call | **2** | 98, 104 | Có phát biểu trực tiếp về validate trước Env/call |
| 8.1 — lượng tử hóa LLM | **2** | 97, 109 | Q4_K_M ở 97; 4-bit là cấu hình GPU nhỏ ở 109, khác cấu hình A30 bf16 |
| 8.5c — runtime ONNX | **2** | 98, 101 | Export ONNX sau FT ở 98; sherpa-onnx ở 101 |
| 8.6 — runtime ASR tối ưu/nhẹ | **2** | 97, 108 | faster-whisper; không suy ra hai repo có chưng cất ASR |
| 8.9b — hạn thời gian theo đồng hồ | **2** | 108, 109 | 108 mô tả ngắt bước thật ở 29 giây; 109 có max-seconds và bị cắt ngang ở ngân sách 30 giây trên laptop |

Các ô chỉ thấy ở **một** repo trong phạm vi này, nên không gọi là “nhiều đội”: **4b.5, 6.3** (98), **7.6** (100), **12.8** (108), **8.7, 8.8** (109), **L0.3-Một model đa phương thức, 2.5** (227; chưa xác minh giới hạn tham số). Những cơ chế chỉ thấy ngoài bài thi ở 105/284/285/286 không cộng vào bảng trên. Đặc biệt, README 227 không đủ chứng minh audio-LM của họ nằm dưới ngân sách 6B.

##### 3. Mẹo chưa được ghi nhận đã thử, đáng đưa vào danh sách thử

Các mục dưới đây chỉ nhắc lại cơ chế README mô tả; “chưa thử” nghĩa là chưa tìm thấy cơ chế đó trong bảng việc đội mình. Không khẳng định hiệu quả trên hệ của nhóm, không đưa RFT, đổi tên schema, N-best hay bảng lịch vào danh sách mới vì nhóm đã chạm tới chúng.

1. **Gipformer1.5-68M, fine-tune audio train rồi export ONNX** — id **98**; ASR này được dùng mặc định và báo WER val 16,1% → 10,1%. Cùng hướng ASR/RNNT còn có **101, 137** (2.2, 8.5c).
2. **Trộn transcript gold và ASR khi SFT planner** — id **98, 104, 108**; **108** ghi tỷ lệ **70% chữ ASR**. Đây là huấn luyện planner trên đầu vào nhận dạng có lỗi, khác việc nhóm đã fine-tune ASR (3.10).
3. **TF-IDF truy hồi quỹ đạo train làm few-shot, loại trừ ID validation** — id **98**. README có baseline k=0/k=3 và cờ loại ID val (4b.5, biến thể truy hồi văn bản).
4. **Chặn read lặp trước khi vào Env** — id **98**. Bảng nhóm đã có chặn write lặp nhưng chưa ghi cơ chế này (6.3).
5. **Dùng `env.validate()` trước `env.call()`** — id **98, 104**; README nhấn mạnh validate không ghi call sai vào log (7.1). Nhóm đã xét rail schema 7.2, nhưng bảng chưa ghi kiểm bằng SDK 7.1.
6. **Nén/định tuyến schema và giới hạn prompt ~1.800 token** — id **109**; **111** cũng mô tả schema condensation ~2K token (4b.3, 4b.6, 8.8 ở 109).
7. **Watchdog thời gian thật 29 giây, ngắt bước đang chạy và giữ call đã làm** — id **108** (8.9b). Bảng nhóm có giới hạn bước/token và kết quả từng phần, chưa ghi watchdog đồng hồ thật.
8. **Batch ASR toàn bộ history của một mẫu trong một lượt** — id **109** (8.7).
9. **So giao thức Qwen native tool-calling với custom JSON** — id **100**; native giảm lỗi format/validation **7 → 1** trên 16 mẫu chẩn đoán nhưng **điểm giảm 0,31875 → 0,21875**, chưa được chọn làm mặc định (5.4).
10. **Kiểm template SFT và inference khớp chính xác** — id **98** kiểm từng ký tự bằng chung code dựng prompt; id **108** kiểm từng token với template ms-swift. Đây là kiểm tra quy trình, không ép gán một ô L2 riêng; chưa được ghi trong bảng việc nhóm.

##### 4. Điểm tự báo cao nhất và giới hạn so sánh

- **Không README nào cung cấp điểm leaderboard public có thể xác định rõ là điểm mô hình của đội.** Có lệnh tạo submission public không có nghĩa là đã có điểm public.
- Trong các điểm chất lượng agent được công bố trên tập giữ lại, cao nhất là **63,03 ở repo 226**, **holdout 200 mẫu từ train, SFT với transcript gold**. Khi dùng audio qua ASR fine-tune, cùng README báo **55,21**. Cả hai là **số tự báo**, chưa xác minh độc lập và không phải điểm public; 63,03 không phải kết quả voice-to-action đầy đủ.
- Repo **100** báo **0,32133 trên inner-validation 124 mẫu** sau pilot QLoRA; scorer local chưa được chứng nhận khớp BTC, không xếp trực tiếp cùng điểm 226. Repo **228** chỉ có **0,05 trên smoke GPU 20 mẫu**, không rõ dev/public.
- Các số **100/100, 1,000000, 99,99** của replay gold, **100 điểm model giả**, tỷ lệ schema hợp lệ và tỷ lệ test pass **không phải điểm agent dự đoán**. Không dùng chúng để tuyên bố đội nào đứng đầu.
- WER là metric riêng, càng thấp càng tốt: **8,4% ở 226** là WER holdout thấp nhất được nêu trong các README này; **10,1% ở 98** đo trên tập khác. Không so trực tiếp để kết luận ASR của đội nào tốt hơn.

## 2. Bài học từ ZAC và các cuộc thi khác

### Bài học từ các cuộc thi khác cho LifeMate — issue #305

Chỉ sử dụng 279 dòng nguồn trong `sources.md` và bản đồ, bảng việc trong `l2codes.md`; không mở web. Các đề xuất dưới đây là cách chuyển bài học sang LifeMate, không phải kết quả đã được kiểm chứng trên LifeMate. Mọi phương án suy luận phải chạy offline, tổng tham số dưới 6B và hoàn tất trong 30 giây/mẫu.

#### 1. Bài học theo ô bản đồ

Ưu tiên các ô chưa làm có nhiều nguồn gần bài toán; sau đó là các hướng kiến trúc và những ô đã thử để đối chiếu. “Chưa” nghĩa là chưa thấy ghi trong bảng việc, không khẳng định code không có. “Đang làm” bao gồm việc đã thử nhưng chưa xong; ô có nhiều trạng thái được ghi rõ theo nhánh.

“Số nguồn” đếm id khác nhau trong dòng, không đếm số đội hay thí nghiệm độc lập. Một số id là bài/repo hoặc phiên bản của cùng công trình, ví dụ 56/200, 57/201, 58/191/231/318, 59/189/232, 60/190, 68/238/298, 73/195, 80/320/321, 243/316. Độ tin **cao** chỉ có nghĩa dòng có nguồn `DUNG`; **vừa** chỉ gồm `KHONG_MO`/`chưa kiểm`. Với `SAI_MEO`, chỉ dùng nội dung đã sửa và ghép với nguồn `DUNG` hỗ trợ cùng ý; không tự đổi nhãn kiểm. Độ tin không bảo đảm mức tăng điểm hay tính độc lập của các nguồn.

| Ô (mã) | Bài học (1–2 câu, viết cho LifeMate) | Lý do đội gốc làm vậy | Nguồn (id, cách nhau dấu phẩy) | Số nguồn | Độ tin (cao: có nguồn DUNG; vừa: chỉ KHONG_MO/chưa kiểm) | Đội mình đã làm ô này? (đã dùng / đã bỏ / đang làm / chưa) |
|---|---|---|---|---|---|---|
| 3.10 | Huấn luyện planner trên transcript do ASR tạo và lỗi ASR mô phỏng, giữ nhãn hành động đúng; so với huấn luyện chỉ trên chữ sạch. Ưu tiên lỗi tên, số và bỏ từ thực sự xuất hiện ở PhoWhisper của đội. | [tác giả] Nguồn 55 mô phỏng lỗi từ âm vị đến câu; 56 tăng dữ liệu để chống nhiễu transcript; 61 ghi huấn luyện DST bằng ASR hypotheses tăng JGA; 234 đo lỗi trên dev rồi mô phỏng để đánh giá độ bền. | 55, 56, 57, 58, 61, 77, 78, 189, 190, 191, 200, 201, 231, 234, 251, 318 | 16 | cao | chưa |
| 1.9 | Đào các tool dễ nhầm bằng truy hồi hoặc lỗi trên tập phát triển để tạo ví dụ âm khó cho bộ chọn tool. Tách tập phát triển dùng đào lỗi khỏi tập chấm cuối; các nguồn retrieval hỗ trợ hard negatives, chưa chứng minh curriculum cho chuỗi call. | [dự đoán của Codex, không phải của tác giả] Các ứng viên gần đúng do BM25/model tìm ra có thể dạy bộ xếp hạng phân biệt tốt hơn so với âm ngẫu nhiên. | 16, 17, 41, 42, 124, 149, 152, 202, 209 | 9 | cao | chưa |
| 4b.2a | Thử truy hồi mô tả tool bằng sparse+dense rồi rerank trước khi nạp schema vào planner, đặc biệt với catalog app lạ. Đây là chuyển giao từ truy hồi tài liệu; cần đo recall tool cần thiết của cả chuỗi trước khi giảm top-k. | [dự đoán của Codex, không phải của tác giả] Lọc rộng rồi xếp hạng kỹ giúp dành phép tính đắt cho ứng viên liên quan; nguồn 36 ghi Recall@200 khoảng 0,95, nhưng không cung cấp ngưỡng phù hợp cho tool. | 16, 17, 19, 23, 36, 41, 124, 149, 151, 152, 274 | 11 | vừa | chưa |
| 12.3 | Khớp tên trong transcript với danh sách thực thể thực có bằng độ giống chuỗi/ontology để khôi phục tên riêng trước khi điền đối số. Đo ngưỡng riêng trên LifeMate, không chép ngưỡng 0,9 của nguồn 60 thành luật chung. | [tác giả] Nguồn 59/189/232 mô tả hậu xử lý khôi phục tên riêng; 71 cung cấp từ điển slot-value để sửa lỗi ASR; 60 dùng ontology để sửa entity. | 59, 60, 71, 189, 232 | 5 | cao | chưa |
| 4b.5 | Truy hồi ví dụ gần yêu cầu từ train để đưa vào prompt; với LifeMate cần kiểm cả cấu trúc call, không chỉ giống từ. Nguồn mới hỗ trợ few-shot động theo độ liên quan, chưa chứng minh truy hồi theo chữ ký gold. | [tác giả] Nguồn 27 truy xuất ví dụ chất lượng cao để tận dụng năng lực LLM tiếng Anh mà không fine-tune. [dự đoán của Codex, không phải của tác giả] Các nguồn còn lại dùng ví dụ gần đầu vào để cung cấp mẫu giải thích hợp. | 27, 29, 165, 176, 178, 198 | 6 | cao | chưa |
| 1.12 | Đa dạng hóa khuôn câu và thay slot-value cùng nhãn tương ứng để tăng phủ cách nói; tránh chỉ đổi bề mặt mà làm sai đối số. Dùng cho dữ liệu LifeMate hiện có, chưa coi đây là bằng chứng tổng hợp được quỹ đạo tool mới. | [tác giả] Nguồn 237 chuyển generator từ atomic template sang miền mới ít dữ liệu; 168 sinh thêm cách diễn đạt nhưng giữ ngữ nghĩa; 198 thay token và nhãn tương ứng cho track ít dữ liệu. | 59, 88, 168, 198, 237, 318 | 6 | cao | chưa |
| 2.11 | Thử encoder intent/slot nhỏ cho một tập lệnh đơn giản có phạm vi rõ, rồi ánh xạ khung sang call bằng code. Nguồn không chứng minh khái quát sang app lạ hay xử lý read→write, nên chưa đủ căn cứ thay toàn bộ planner. | [dự đoán của Codex, không phải của tác giả] Phân loại ý định và gán nhãn slot khai thác cấu trúc đầu ra để hạn chế phần phải sinh tự do. | 72, 235, 239, 295, 301, 302 | 6 | cao | chưa |
| L0.1-g | Dựng đối chứng audio→intent/slot với mô hình nhỏ trên các lệnh phù hợp, rồi đánh giá đầu-cuối qua SDK. Các kết quả SLU không tự chứng minh sinh đúng chuỗi call có observation. | [tác giả] Nguồn 62 pretrain theo tầng để giảm nhu cầu dữ liệu; 86 bỏ text trung gian để tận dụng thông tin âm học bị mất trong cascade và hướng tới thiết bị. | 62, 63, 64, 66, 67, 69, 86, 199, 306 | 9 | cao | chưa |
| 2.2 | So ASR CTC/transducer gọn với PhoWhisper ở cả lỗi đối số và thời gian toàn chuỗi; Zipformer 30M là một cấu hình nguồn nêu rõ kích thước. Chỉ chuyển nếu lợi ích trên LifeMate đủ bù thay đổi pipeline. | [tác giả] Nguồn 192 re-weight blank để giảm xóa từ; 140 ưu tiên OOV khi tăng dữ liệu. [dự đoán của Codex, không phải của tác giả] Các backbone này tạo đối chứng kiến trúc cho cân bằng chất lượng ASR và tài nguyên. | 76, 139, 140, 192, 193, 195, 248 | 7 | cao | chưa |
| 1.5 | Bổ sung câu ngập ngừng, tự sửa và chen Việt–Anh vào dữ liệu/đánh giá, giữ nhãn theo yêu cầu cuối của người nói. Các benchmark cho thấy đây là hiện tượng cần bao phủ, chưa xác nhận riêng augmentation này tăng điểm LifeMate. | [tác giả] Nguồn 240 thêm disfluency để đo tác động tới intent/slot; 252 nghiên cứu âm vị Việt–Anh cho code-switching; 320/321 thu và đánh giá hội thoại có ngập ngừng, đổi ý. | 80, 240, 252, 320, 321 | 5 | cao | chưa |
| L0.1-c | Thử biểu diễn âm vị cho những tên hoặc từ Việt–Anh mà ASR chữ hay sai, trước khi cân nhắc thay cả đầu vào planner. Đánh giá riêng khả năng khôi phục đúng giá trị đối số. | [tác giả] Nguồn 245 dùng mô hình âm vị để giảm lỗi OOV; 252 dùng bộ âm vị chung Việt–Anh cho nhận diện code-switching; 62 pretrain phoneme→word→intent để giảm nhu cầu dữ liệu. | 62, 245, 252 | 3 | cao | chưa |
| 12.4 | Thử truy hồi trực tiếp thực thể từ audio cho tên hiếm, dùng danh sách thực thể sẵn có trong ngữ cảnh hợp lệ của mẫu. Đo phần lỗi tên mà transcript 1-best không giữ được. | [tác giả] Nguồn 265 thêm retriever cho thực thể hiếm như tên nhà hàng, ga tàu. [dự đoán của Codex, không phải của tác giả] Speech2Entity ở 233 có thể giữ tín hiệu để tìm thực thể khi đường chữ mất thông tin. | 233, 265 | 2 | cao | chưa |
| L0.1-d | Có thể thử adapter ánh xạ đặc trưng speech sang không gian text, với backbone đáp ứng tổng ngân sách tham số. Đây là nhánh thử nghiệm có chi phí huấn luyện, không phải thay thế đã được xác nhận cho PhoWhisper→Qwen. | [tác giả] Nguồn 233 dùng CTC blank-filtering để giảm độ dài; 241 chuyển từ text sang speech nhờ không gian chung trong điều kiện ít speech có nhãn. | 233, 241 | 2 | cao | chưa |
| 12.14 | Tạo tập đo riêng cho đối số phải lấy từ nhiều lượt hoặc câu nói dở dang; chỉ thêm cơ chế đồng tham chiếu nếu lỗi tập trung ở nhóm này. DST hội thoại là bằng chứng gần, chưa tương đương trạng thái thực thi Env. | [tác giả] Nguồn 80 nghiên cứu cross-turn slot detection cho câu dở dang; 180 chia sẻ model giữa coreference, DST và generation. | 80, 180, 183, 321 | 4 | cao | chưa |
| 12.16 | Với phép tính số/đơn vị rõ ràng, để model nhận diện biểu thức rồi tính bằng code tất định thay vì tự sinh kết quả. Nguồn 47 hỗ trợ regex+numexpr cho toán cơ bản; việc mở rộng sang lịch/ngày của LifeMate cần kiểm riêng. | [dự đoán của Codex, không phải của tác giả] Tách phép tính cơ học khỏi sinh ngôn ngữ có thể giảm lỗi số; nguồn 164 cũng phân biệt tính ngày tất định và suy luận thời lượng dựa tri thức. | 47, 164 | 2 | vừa | chưa |
| 12.8 | Thử chuẩn hóa số/giờ theo ngữ cảnh bằng model nhỏ trên các trường hợp ITN bằng luật còn sai. So trực tiếp với vi_itn đang dùng và tính thêm độ trễ, không thay toàn bộ chuẩn hóa theo suy đoán. | [tác giả] Nguồn 264 dùng ngữ cảnh động để xử lý ITN ít tài nguyên/ít ngữ cảnh. [dự đoán của Codex, không phải của tác giả] Nguồn 170 tách chuẩn hóa câu và tính ngày để chuyên biệt hóa hai bước. | 170, 264 | 2 | cao | chưa |
| 4a.10 | Với tên/từ tiếng Anh đọc theo giọng Việt, thử bảng cách đọc để hỗ trợ đối chiếu thực thể. Không đổi transcript thành phiên âm trên toàn câu vì LifeMate còn cần chuỗi đối số gốc. | [dự đoán của Codex, không phải của tác giả] Trong lyric alignment, chuyển chữ tiếng Anh sang cách đọc có thể làm văn bản khớp tín hiệu âm thanh hơn. | 20 | 1 | cao | chưa |
| 4a.11 | So đầu ra ASR thô và đã chuẩn hóa trước planner bằng điểm call/đối số, áp dụng chuẩn hóa nhất quán giữa train và inference. Không lẫn chuẩn hóa đầu ra ASR với bias lúc giải mã. | [tác giả] Nguồn 83 chọn dạng chuẩn hóa gần transcript ASR sau khi có audio; 250 nhận diện vùng code-switch rồi sinh cụm đã chuẩn hóa; 58/231 chuẩn hóa trước DST. | 58, 83, 191, 231, 250, 318 | 6 | cao | chưa |
| 8.1 | Thử lượng tử hóa Qwen hiện tại nếu nút thắt là bộ nhớ/thời gian; đo lại điểm và thời gian tệ nhất toàn pipeline. Lượng tử hóa không làm model trên 6B trở thành hợp lệ theo giới hạn số tham số. | [tác giả] Nguồn 158 lượng tử hóa để giảm kích thước và thời gian suy luận; 169 dùng 4-bit và giữ nguyên số tham số. | 158, 169 | 2 | vừa | chưa |
| 8.5c | Thử ONNX/OpenVINO cho mô-đun nhỏ nếu profiling cho thấy nó chiếm thời gian đáng kể; kiểm tính tương đương đầu ra sau export. Nguồn chủ yếu là thị giác, chưa cho phép dự báo tốc độ Qwen/PhoWhisper. | [tác giả] Nguồn 224 chuyển Torch→ONNX→OpenVINO IR để inference nhanh; 43 và 273 cũng nêu tối ưu runtime. | 43, 51, 224, 273 | 4 | vừa | chưa |
| 1.11 | Nếu mở lại bổ sung audio công khai, ưu tiên dữ liệu hội thoại và quy trình làm sạch/cân bằng miền, kiểm dung lượng lưu trữ trước khi train. Giữ các tập test ngoài huấn luyện. | [tác giả] Nguồn 246 gom, làm sạch ASR mã nguồn mở và cân bằng domain; 249 chuẩn hóa audio hội thoại thành mono 16 kHz, đoạn 3–30 giây. [dự đoán của Codex, không phải của tác giả] Phân bố hội thoại gần đầu vào đích hơn một corpus chỉ chọn theo số giờ. | 20, 246, 247, 249 | 4 | cao | đang làm — FLEURS đã thử chưa xong vì đầy Datastore; Common Voice chưa làm |
| 1.4 | Nếu thử lại tăng cường audio, tách phép thử TTS khỏi trộn nhiễu/đa giọng và chấm trên lời nói người thật. Kết quả TTS hai giọng đã hòa không đủ để kết luận mọi kiểu augmentation đều vô ích. | [tác giả] Nguồn 89 thêm nhiễu môi trường để chống nhiễu tự nhiên; 61 kết luận TTS không thể thay lời nói người thật. [dự đoán của Codex, không phải của tác giả] Các nguồn 14, 46, 195 dùng augmentation để mở rộng biến thiên audio trong train. | 14, 46, 61, 89, 195, 243 | 6 | cao | đã bỏ — TTS hai giọng, #263 |
| 3.8 | Tiếp tục đánh giá chưng cất teacher→student trong ngân sách hiện có; kết quả on-device SLU là căn cứ cho hướng nén, không xác nhận teacher 27B sẽ tốt hơn teacher 9B trên LifeMate. Phân biệt học phân bố/biểu diễn với chỉ SFT trên lời giải teacher. | [tác giả] Nguồn 199 dùng sequential distillation cùng tensor decomposition để đạt ngân sách tham số. [dự đoán của Codex, không phải của tác giả] Token-level LM distillation ở 70 chuyển tín hiệu ngôn ngữ sang mô hình speech. | 70, 199 | 2 | cao | đang làm — KD 27B; đã bỏ teacher 9B và nhánh lý do v2 |
| 3.7 | Với vết teacher, chỉ giữ mẫu có đầu ra được kiểm đúng; đo đóng góp của lọc mẫu riêng với đóng góp của lời giải. Kiểm đúng đáp án trong QA là gợi ý cho kiểm call chain, chưa thay được replay Env. | [tác giả] Nguồn 157 sinh reasoning bằng teacher rồi lọc đáp án sai trước huấn luyện. | 157 | 1 | vừa | đang làm — RFT vết 27B; đã bỏ RFT chỉ đổi lý do, giữ hành động gold |
| 3.12 | Giữ augmentation đổi tên schema và thử xáo thứ tự mô tả trường để giảm phụ thuộc thứ tự khi gặp app lạ. D3ST là đối chứng gần ở slot mô tả bằng ngôn ngữ, không phải bằng chứng đã kiểm tool-call zero-shot. | [dự đoán của Codex, không phải của tác giả] Mô tả slot và thứ tự ngẫu nhiên có thể buộc model dựa vào ý nghĩa trường thay vì vị trí cố định. | 59, 189, 232 | 3 | cao | đã dùng — augfix; đang làm — Hammer masking chưa có kết quả cuối |
| 3.14 | Giữ fine-tune ASR theo miền làm đối chứng; nếu bổ sung corpus chung, thử lịch general-domain rồi in-domain và đo lỗi thực thể. Không suy ra checkpoint lớn hơn hay train nhiều hơn luôn tốt hơn bản 7244. | [dự đoán của Codex, không phải của tác giả] Fine-tune trên audio đích và học theo pha giúp mô hình thích nghi phân bố cuộc thi sau kiến thức ASR chung. | 21, 138, 141, 198, 243, 316 | 6 | cao | đã dùng — PhoWhisper-large 7244; ASR all không được chọn |
| 4b.4 | Có thể thử thay lịch sử xa bằng trạng thái hội thoại gọn, nhưng chỉ mở lại khi xác định lỗi/chi phí của lịch sử hiện tại. Giới hạn ba lượt của nguồn 60 là cấu hình cần đo lại, không phải ngưỡng chung. | [dự đoán của Codex, không phải của tác giả] Giữ lượt gần và thay lượt cũ bằng state có thể tiết kiệm ngữ cảnh mà vẫn giữ slot đã biết. | 60 | 1 | vừa | đã bỏ — prompt v5 không cộng dồn với think0 |
| L0.1-b | Phân biệt sửa transcript 1-best bằng mô hình với lấy thêm N-best: nếu mở lại, thử riêng sửa tên/giá trị trên 1-best. Nguồn không bác bỏ kết quả LifeMate chỉ có 3/600 clip đổi chữ khi lấy N-best. | [tác giả] Nguồn 59/189/232 dùng seq2seq sửa ASR hypothesis trước D3ST và hậu xử lý tên riêng. | 59, 189, 232 | 3 | cao | đã bỏ — nhánh N-best; chưa ghi thử nhánh sửa 1-best bằng model |
| 12.5 | Khi sai tên riêng, cân nhắc cơ chế chép span từ transcript/ngữ cảnh hợp lệ thay vì sinh lại tên. Đây là biến thể học được khác snap chuỗi hiện tại, chỉ đáng thử khi có lỗi đích. | [tác giả] Nguồn 60 dùng copy mechanism chống OOV; 190 nêu giảm lỗi tên riêng. | 60, 190 | 2 | cao | đã dùng — snap chuỗi/email; đã bỏ — snap query và rail chép cụm |
| 11.6 | Nếu mở lại cổng từ chối, hiệu chỉnh ngưỡng trên mẫu ngoài phạm vi/app lạ thay vì tăng ASK_BIAS chung. Rejection cho open-set intent không đồng nghĩa hỏi lại khi thiếu tham số, nên chấm hai quyết định riêng. | [tác giả] Nguồn 78 dùng confidence-based rejection cho open-set intent; 271 tối ưu confidence threshold theo F1. [dự đoán của Codex, không phải của tác giả] Hiệu chỉnh ngưỡng ở 166 nhằm điều chỉnh quyết định theo phân bố điểm thực tế. | 78, 166, 271 | 3 | cao | đã bỏ — ASK_BIAS làm giảm điểm |
| 11.10 | Nếu phân tích lỗi cho thấy mơ hồ thực thể còn lớn, thử tách nhận diện “có mơ hồ” khỏi chọn đối tượng rồi mới quyết định ask. Nguồn chỉ hỗ trợ nhận diện mơ hồ, chưa xác nhận chính sách hỏi phù hợp bộ chấm LifeMate. | [dự đoán của Codex, không phải của tác giả] Tách phát hiện mơ hồ và trích đối tượng có thể tránh ép chọn một đối tượng khi bằng chứng chưa đủ. | 180, 181 | 2 | vừa | đã bỏ — rail hỏi lại và ask_cf |
| 5.1 | Decode ràng buộc chỉ nên mở lại khi phát sinh lỗi cấu trúc trên app/schema mới; hiện ưu tiên lỗi ngữ nghĩa vì fold của đội có 0 lỗi định dạng/SDK reject. Không suy từ kiểm ngoặc AMR sang giải quyết phụ thuộc Env. | [dự đoán của Codex, không phải của tác giả] Kiểm ngoặc, biến và role trong semantic parsing nhằm loại biểu diễn không hợp lệ trước các bước sau. | 160 | 1 | vừa | đã bỏ — L10 xác định chưa cần |
| 9.3 | Giữ soup trọng số như đối chứng tiết kiệm lượt inference; xem SWA/merge LoRA là biến thể cần đo riêng, không coi mọi phép trộn đều cộng điểm. Nhánh soup ASR đã kém không được gộp với thành công soup planner. | [tác giả] Nguồn 192 dùng SWA để ổn định huấn luyện. [dự đoán của Codex, không phải của tác giả] Merge các LoRA chuyên tác vụ ở 155 có thể hợp nhất năng lực trước khi fine-tune tiếp. | 4, 155, 192, 193 | 4 | cao | đã dùng — soup planner 5 seed; đã bỏ — WiSE-FT và soup ASR |
| 9.1 | Ensemble là đối chứng có điều kiện: chỉ thử các đầu ra bổ sung nhau và chấm sau khi tính đủ chi phí trong 30 giây. Không tự mở lại vote@4 cùng cấu hình đã thua greedy chỉ vì nhiều cuộc thi dùng ensemble. | [tác giả] Nguồn 28 kết hợp model để giải toán chính xác hơn; 45 chọn một model vì ensemble quá chậm. [dự đoán của Codex, không phải của tác giả] Các nguồn 36, 57/201, 197 hợp nhất đầu ra để khai thác dự đoán khác nhau. | 7, 28, 36, 45, 57, 165, 169, 197, 201 | 9 | cao | đã bỏ — vote@4 62,87 thấp hơn greedy 64,03 |

Không ép nguồn vào các ô điều phối Env như 6.1–6.17, kiểm `x-ref`, `x-one-of`, bù write hoặc planner PDDL/SMT: các mô tả hiện có về DST, semantic parsing và QA nhiều bước không chứng minh các cơ chế đó. Tương tự, không coi self-training ASR là replay synthetic qua ToolEnv (1.6), không coi mọi luật chuẩn hóa là ITN bằng WFST (12.9), và không coi retriever thực thể là retriever tool đã được kiểm chứng.

#### 2. Bài học chung (không thuộc một ô)

- **Chia tập theo đơn vị có nguy cơ rò và dành phép đo cho app lạ.** Nguồn 3 chia theo album, 14 chia theo id, 85 đánh giá thích nghi từ sáu miền sang hai miền mới. Chuyển sang LifeMate: tách nhóm app/schema để đo khả năng tổng quát, đồng thời giữ các bản paraphrase/TTS của cùng mẫu gốc trong một phía; đây là đề xuất chia tập, không phải cách chia được các tác giả áp cho tool-call. Điểm public khoảng 63,8 chưa cho biết hiệu quả trên app private lạ. **Nguồn: 3, 14, 85.**

- **Chấm hành động đầu-cuối, dùng WER và lỗi thực thể để chẩn đoán.** SLURP dùng SLU-F1 cho nhãn thực thể; bản sửa nguồn 298 phân biệt metric này với Entity-WER. STOP đánh giá Exact Match/cấu trúc cây; nguồn 194 nhắc phân biệt lỗi âm tiết và WER. LifeMate nên giữ điểm bộ chấm SDK làm tiêu chí chọn, rồi phân rã lỗi ASR tên/số, chọn tool và chuỗi call; đội đã có entity-error, WER ngoài phân phối và đối chứng transcript gold để làm việc này. **Nguồn: 68, 85, 194, 238, 298, 311.**

- **Đo lời nói người thật và lệch nói–viết.** Nguồn 61 đã sửa kết luận: TTS không thay được lời nói người thật; 230 đặt vấn đề cả lỗi ASR lẫn khác biệt nói–viết, còn 139 ghi audio giàu cảm xúc có thể làm ASR bỏ từ. Vì vậy, đánh giá riêng giọng vùng, nhiễu, ngập ngừng và tên lạ; kết quả TTS hai giọng đã hòa của đội chưa đủ để kết luận độ bền trên các nhóm này. **Nguồn: 61, 139, 230, 240, 320.**

- **Chọn bài nộp bằng phép đo ổn định, không chỉ một điểm public.** Nguồn 168 theo dõi cả public/private; 152 có thứ hạng khác nhau giữa hai bảng; 204 nêu cross-validation để hạn chế overfit. Với LifeMate, giữ quy trình fold/gate và bootstrap ghép cặp đã có, chấm thêm nhóm app chưa thấy trước khi quyết định; không dùng private chưa biết để tinh chỉnh. Những nguồn này không chứng minh mọi chênh public/private đều do overfit. **Nguồn: 13, 152, 168, 204.**

- **Ensemble không mặc nhiên đáng nộp.** Nguồn 7 báo ensemble mười checkpoint không cải thiện public; 45 thử nhiều single model nhưng nộp một vì ensemble chậm; 1 vẫn top 3 private với single model. Trước khi trả chi phí nhiều lần suy luận, cần thấy sai khác hữu ích giữa các hệ và lợi ích đo được; kết quả vote@4 hiện tại của LifeMate là lý do cụ thể để ưu tiên đối chứng greedy/soup. **Nguồn: 1, 7, 45, 197.**

- **Đánh đổi chất lượng với tài nguyên phải đo trên bản đóng gói cuối.** Nguồn 22 giảm thời gian retrieval bằng DB local; 45 loại ensemble vì chậm; 135 đặt ngân sách 30 giây; 203 chọn đúng một ASR theo ngôn ngữ bằng held-out trong giới hạn offline/GPU. LifeMate nên đo toàn đường ASR→planner→SDK và thời gian lớn nhất, thay vì chỉ tốc độ model; bài học này đặc biệt liên quan prefix cache đã giảm p95 nhưng vẫn có mẫu 32,1 giây. Nguồn 203 không chứng minh router theo từng mẫu tiếng Việt sẽ tốt hơn một ASR cố định. **Nguồn: 22, 45, 135, 203.**

- **Làm sạch và đa dạng hóa trước khi tăng khối lượng.** Nguồn 122 bỏ bản ghi trùng; 90 chọn utterance theo metric chất lượng; 148 giới hạn dữ liệu mỗi speaker để tăng đa dạng thay vì học thuộc; 246 làm sạch và cân bằng miền. Với LifeMate, kiểm audio/nhãn và trùng mẫu trước khi thêm corpus hoặc synthetic; không sao chép ngưỡng loại 5% của bài TTS hay giới hạn phút/speaker sang ASR một cách máy móc. **Nguồn: 90, 122, 148, 246.**

- **Ablation phải tách từng thay đổi và chấm trên cấu hình cuối.** Nguồn 6 thử thêm tầng/loss nhưng không tăng; 194 thử tách từ trong nhãn mà không cải thiện; 154 thấy cải thiện khác nhau theo tác vụ. LifeMate đã có ví dụ prompt v5 không cộng dồn với think0 và các rail không kích hoạt; nên kiểm từng bổ sung trên bản B/soup hiện dùng thay vì cộng các mức tăng từ cấu hình khác. **Nguồn: 6, 154, 194, 208.**

- **Tách kết quả chính thức, hậu cuộc thi và tài liệu mô tả lại.** Nguồn 144 ghi riêng ensemble hậu cuộc thi, 15 là phân tích lại Wano, 134 là mô tả năm 2026 của track 2025; nhiều dòng chỉ là toolkit/benchmark hoặc chưa rõ hạng. Không dùng số id trùng bài, chữ “SOTA” hay thứ hạng chưa xác minh để tăng trọng lượng bằng chứng; với `SAI_MEO`, giữ đúng phần sửa, chẳng hạn 318 không xác nhận fine-tune Whisper và 232 không mô tả ensemble. **Nguồn: 15, 134, 144, 232, 307, 318.**

- **Đóng gói và quy định dữ liệu là một phần của thử nghiệm.** Nguồn 48/217 nộp qua Docker; 94/95 có ràng buộc dữ liệu riêng theo track. Với LifeMate, kiểm bản offline tải đủ tài nguyên cục bộ, tổng tham số và thời gian trên container cuối; không nhập nguyên luật dùng dữ liệu của cuộc thi khác. Đội đã có công việc Docker/đếm tham số và chặn rò dữ liệu để tiếp nối. **Nguồn: 48, 94, 95, 217.**

#### 3. Những gì không áp được

Không bê nguyên model vượt giới hạn vào suy luận: Zephyr/WizardLM/MetaMath/DeepSeek-Math 7B–13B (29, 47, 49, 218), Qwen3-8B/32B (156, 159), Vistral-7B (167), Qwen2-Audio 7B (324) và recipe SLAM-ASR dùng Vicuna-7B (325) đều không đáp ứng dưới 6B; lượng tử hóa không đổi số tham số. Teacher lớn có thể là ý tưởng cho giai đoạn chuẩn bị dữ liệu/chưng cất, nhưng không trở thành dịch vụ inference. Nhận dạng lại bằng Google ASR API ở test-time (60) không hợp offline; không dùng nhánh Gemini của 135 nếu phải gọi dịch vụ ngoài. Các kỹ thuật xuất hiện nhiều như YOLO/tiling/NMS/tracking/TTA hình ảnh (12, 25, 30–35, 123), GAN/diffusion/layout banner (4, 5, 129–132, 277), sinh nhạc và nối vòng audio (130, 276) không có đối tượng xử lý tương ứng trong speech→tool. Demucs và forced alignment lyric đã biết (20, 38–40, 128) không trực tiếp giải quyết nhận dạng câu lệnh hay tách người nói chính; dịch timestamp −120 ms hoặc ngưỡng IoU của lyric alignment không chuyển thành lợi ích tool-call. Chỉ giữ các nguyên tắc chung có căn cứ ở phần trên, không chuyển điểm số, ngưỡng hay tuyên bố thời gian chạy của các bài khác sang LifeMate.

## 3. Các cuộc thi đo thời gian chạy thế nào (thêm 03/11, #311)

Bốn ẩn số ở bản đồ mục 8b. Sol (33 nguồn) và Muse (44 nguồn) tìm độc lập; CodeBuddy hết giờ, không có kết quả. Các câu luật ZAC dưới đây đã được mở lại kiểm, trừ dòng ghi "chưa kiểm".

**Tiền lệ ZAC:**

| Năm, đề | Luật thời gian | Kiểm |
|---|---|---|
| 2025 RoadBuddy | "Inference time ≤ 30s/sample" ([dataset card OpenHay](https://huggingface.co/datasets/OpenHay/zalo-ai-2025-new-training-data-v2/blob/main/README.md)); README đội ghi "30-second inference budget" ([road-buddy](https://github.com/0Nguyen0Cong0Tuan0/road-buddy#overview)). Không nói đồng hồ bắt đầu ở đâu | đã kiểm |
| 2023 Background Music Generation | Sinh 10 giây nhạc trong tối đa 10 giây mỗi mẫu; quá giờ thì bị dừng, chỉ chấm phần đã sinh xong ([Scribd](https://www.scribd.com/document/693285008/zalo-challenge-ai-background-music-generation)) | một phần: chỉ thấy trong bản tóm tắt tự động của Scribd, chưa đọc được tài liệu gốc |
| 2023 Advertising Banner Generation | Tổng thời gian inference trên cả tập quá 2 giờ thì bài không được chấm (Muse, [Scribd](https://www.scribd.com/document/693285112/zalo-challenge-ai-advertising-banner-generation)) | chưa kiểm: Scribd không cho đọc phần đó |
| 2023 (chung) | BTC chạy lại mô hình của đội trên tập đánh giá; điểm cuối tính trên lần chạy đó ([VietNamNet](https://vietnamnet.vn/xay-dung-mo-hinh-ai-tu-giai-toan-thiet-ke-hinh-anh-va-sang-tac-nhac-2211908.html)) | theo Muse |
| 2022 E2E QA, Liveness | Thời gian trả lời từng truy vấn là một phần điểm; giải phụ cho đội xử lý nhanh nhất (bài báo [Zalo AI Summit 2022](http://ezing.me/Zalo-AI-Summit-2022--Trao-giai-cho-cac-doi-thi-AI-Challenge-xuat-sac-tin2836112.html)) | theo Muse |

Không nguồn ZAC nào nói thời gian nạp model hay khởi động container có được tính hay không.

**Theo từng ẩn số:**

- **Q1. 30 giây gồm những gì.** Các cuộc thi khác chia hai phe:
  - không tính phần chuẩn bị (nạp model, warm-up): 7 nguồn, ví dụ AI City Challenge ([FAQ 2025](https://www.aicitychallenge.org/2025-faqs/)) và MLPerf ([luật](https://github.com/mlcommons/inference_policies/blob/master/inference_rules.adoc));
  - tính hết từ đầu tới cuối: Kaggle ([code competition](https://www.kaggle.com/code-competition-debugging)) và 3 nguồn khác.

  Không có cách nào là phổ biến. Mức tin: thấp nếu đoán LifeMate theo phe nào.
- **Q2. Thời gian trung bình để phân hạng khi bằng điểm.** Không ZAC nào công bố công thức. Cách đo rõ nhất là của AI City: cộng thời gian xử lý của từng mẫu rồi chia cho số mẫu, không tính lúc nạp model. Không nguồn nào dùng "tổng thời gian container chia số mẫu". Mức tin: thấp khi áp sang LifeMate.
- **Q3. Mẫu quá giờ thì BTC làm gì.** Mỗi nơi một kiểu:
  - ZAC 2023 Music: dừng mẫu, chấm phần đã xong;
  - ZAC 2023 Banner: hủy cả bài (chưa kiểm);
  - NeurIPS: câu quá giờ được 0 ([2503.13507](https://arxiv.org/html/2503.13507v1)).

  Luật LifeMate đã nói mẫu quá giờ được 0, nên chỉ còn ẩn cách BTC ngắt mẫu.
- **Q4. Chạy lại.** Thường chạy lại trên toàn bộ tập (ZAC 2023, Kaggle, AIMO). **Không nguồn nào** công bố ngưỡng lệch bao nhiêu thì bị coi là "differs". Mức tin: vừa cho "chạy toàn bộ"; với ngưỡng thì không có dữ liệu.

**Chốt 03/11 (người dùng):** coi như BTC đo **từng mẫu, không tính nạp model** (giống AI City/MLPerf và giống cách đội đang đo). Không làm thêm việc đo giờ.

**Thiết kế an toàn khi chưa biết** (để tham khảo, không làm tiếp) `[suy luận của Claude, không phải luật]`: làm sao cho cách BTC đo không ảnh hưởng tới kết quả.

1. Mỗi mẫu, kể cả ASR lịch sử, phải xong dưới 30 giây ngay cả khi thời gian nạp model bị tính vào mẫu đầu. Hiện nạp model nằm ngoài đồng hồ, nên cần đo riêng thời gian nạp và cộng vào mẫu đầu để xem còn dư bao nhiêu.
2. Khi tự đo thì ghi cả tổng thời gian container, thời gian từng mẫu, mẫu chậm nhất và p95; không lấy số này thay cho số kia.
3. Giải mã tất định: chạy hai lần trên cùng máy, so tool call và state hash từng mẫu. Hai lần trùng nhau thì không phụ thuộc vào ngưỡng "differs".

Dữ liệu thô: `timing/sol/out.md`, `timing/muse/out.md` trong thư mục ghi chú của phiên (ngoài repo).

## 4. Giới hạn

- Số trong nguồn là tự báo; điểm local của đội khác không so được với điểm public của mình (khác tập đo, khác bộ chấm).
- Gắn ô bản đồ do Codex suy từ mô tả, có thể lệch. Dòng "dự đoán của Codex" là suy luận, không phải bằng chứng.
- 111 nguồn ZAC/ngoài ZAC không có giọng nói chưa được kiểm link gốc (chỉ kiểm link còn sống).
- Dữ liệu thô (bảng từng agent, kết quả kiểm, README đã tải) nằm ngoài repo, trong thư mục ghi chú của phiên.

## Phụ lục: danh sách nguồn

| id | Phần | Năm | Cuộc thi / track | Đội | Hạng | Kiểm | Agent tìm thấy | Link |
|---|---|---|---|---|---|---|---|---|
| 97 | LIFEMATE | 2026 | ZAC 2026 – LifeMate | MrPickle200 | chưa rõ | đúng | muse, sol, codebuddy, agy | https://github.com/MrPickle200/zalo-ai-2026-lifemate |
| 98 | LIFEMATE | 2026 | ZAC 2026 – LifeMate | aihacker111 | chưa rõ | mẹo đã sửa | muse, codebuddy | https://github.com/aihacker111/Zalo-AI-Challenges-LifeMate |
| 99 | LIFEMATE | 2026 | ZAC 2026 – LifeMate | DrHieuALaska (đội 5 người, không nêu tên đội) | chưa rõ | không mở được khi kiểm | muse, codebuddy, agy | https://github.com/DrHieuALaska/LifeMate |
| 100 | LIFEMATE | 2026 | ZAC 2026 – LifeMate | whoisLePhuc (Hephaestus) | chưa rõ | không mở được khi kiểm | muse, agy | https://github.com/whoisLePhuc/lifemate-agent |
| 101 | LIFEMATE | 2026 | ZAC 2026 – LifeMate | leonalav | chưa rõ | không mở được khi kiểm | muse | https://github.com/leonalav/lifemate |
| 102 | LIFEMATE | 2026 | ZAC 2026 – LifeMate | Nguyen-Le-Tuan | chưa rõ | đúng | muse, codebuddy, agy | https://github.com/Nguyen-Le-Tuan/ZAIC_2026 |
| 103 | LIFEMATE | 2026 | ZAC 2026 – LifeMate | bmhungqb | chưa rõ | không mở được khi kiểm | muse, codebuddy | https://github.com/bmhungqb/zaloai2026-lifemate |
| 104 | LIFEMATE | 2026 | ZAC 2026 – LifeMate | ngodongnguyen | chưa rõ | đúng | muse | https://github.com/ngodongnguyen/ZaloAIChallenge |
| 105 | LIFEMATE | 2026 | ZAC 2026 – LifeMate | dakiemdarktharr (NoSleepClub) | chưa rõ | đúng | muse, agy | https://github.com/dakiemdarktharr/NoSleepClub_zalo_hacks |
| 106 | LIFEMATE | 2026 | ZAC 2026 – LifeMate | AIVIETNAM-AIO-tlee | chưa rõ | đúng | muse | https://github.com/AIVIETNAM-AIO-tlee/ZAIC2026-LifeMate |
| 107 | LIFEMATE | 2026 | ZAC 2026 – LifeMate | TheTamT3 | chưa rõ | không mở được khi kiểm | muse | https://github.com/TheTamT3/LifeMate |
| 108 | LIFEMATE | 2026 | ZAC 2026 – LifeMate | awun0105 | chưa rõ | không mở được khi kiểm | muse | https://github.com/awun0105/JSON-lifemate |
| 109 | LIFEMATE | 2026 | ZAC 2026 – LifeMate | nguyenanhnguyen | chưa rõ | mẹo đã sửa | muse | https://github.com/nguyenanhnguyen/zaloAi_lifemate |
| 110 | LIFEMATE | 2026 | ZAC 2026 – LifeMate | team AIVIETNAM-AIO-Dewey | chưa rõ | đúng | muse, sol, codebuddy | https://github.com/AIVIETNAM-AIO-Dewey/Zalo-AIC-2026-Lifemate |
| 111 | LIFEMATE | 2026 | ZAC 2026 – LifeMate | Quandinh030106 | chưa rõ | không mở được khi kiểm | muse, codebuddy | https://github.com/Quandinh030106/LifeMate-Voice2Action-Agent |
| 112 | LIFEMATE | 2026 | ZAC 2026 – LifeMate | nambon2k3 | chưa rõ | không mở được khi kiểm | muse | https://github.com/nambon2k3/lifemate-voice |
| 113 | LIFEMATE | 2026 | ZAC 2026 – LifeMate | vansonnguyentrong-gif | chưa rõ | không mở được khi kiểm | muse | https://github.com/vansonnguyentrong-gif/LifeMate-Turning-voice-into-action |
| 136 | LIFEMATE | 2026 | LifeMate | Nguyen-Le-Tuan | chưa rõ; cuộc thi đang diễn ra | đúng | sol | https://github.com/Nguyen-Le-Tuan/ZAIC_2026/blob/main/docs/PIPELINE.md |
| 137 | LIFEMATE | 2026 | LifeMate | trtkiet | chưa rõ; cuộc thi đang diễn ra | đúng | sol, codebuddy | https://github.com/trtkiet/zalo-ai-challenge |
| 225 | LIFEMATE | 2026 | Zalo AI Challenge 2026 - LifeMate | quyen244 | chưa rõ | không mở được khi kiểm | codebuddy | https://github.com/quyen244/zai2926 |
| 226 | LIFEMATE | 2026 | Zalo AI Challenge 2026 - LifeMate | minggu151623 | chưa rõ | không mở được khi kiểm | codebuddy | https://github.com/minggu151623/zalo_ai_challenge |
| 227 | LIFEMATE | 2026 | Zalo AI Challenge 2026 - LifeMate | hoangducanh1865 | chưa rõ | không mở được khi kiểm | codebuddy | https://github.com/hoangducanh1865/ZaloAIChallenge |
| 228 | LIFEMATE | 2026 | Zalo AI Challenge 2026 - LifeMate | lenamkhanhh | chưa rõ | đúng | codebuddy | https://github.com/lenamkhanhh/ZaloAIC |
| 229 | LIFEMATE | 2026 | Zalo AI Challenge 2026 - LifeMate | Neeze | chưa rõ | không mở được khi kiểm | codebuddy | https://huggingface.co/Neeze/lifemate-zac2026 |
| 284 | LIFEMATE | 2026 | LifeMate - Voice Agent | Vũ Hải (vuhai2002) | chưa rõ | sai nguồn (loại) | agy | https://github.com/vuhai2002/zalo-agent |
| 285 | LIFEMATE | 2026 | LifeMate - Tool Calling CLI | Phúc Phạm (PhucMPham) | chưa rõ | sai nguồn (loại) | agy | https://github.com/PhucMPham/zalo-agent-cli |
| 286 | LIFEMATE | 2026 | LifeMate - Automation Flow | AI Zalo App Team | chưa rõ | sai nguồn (loại) | agy | https://github.com/aizaloapp/zalo-flow |
| 287 | LIFEMATE | 2026 | LifeMate - Challenge Brief | Zalo AI Ban Tổ Chức | BTC | không mở được khi kiểm | agy | https://zalo.ai/challenge |
| 288 | LIFEMATE | 2026 | LifeMate - Rules & Benchmark | VnExpress Tech Review | chưa rõ | không mở được khi kiểm | agy | https://vnexpress.net/zalo-ai-challenge-2026-tim-kiem-ai-tac-nhan-cho-cuoc-song-4809214.html |
| 289 | LIFEMATE | 2026 | LifeMate - Agent Voice-Action | Báo Tuổi Trẻ | chưa rõ | không mở được khi kiểm | agy | https://tuoitre.vn/zalo-ai-challenge-2026-thach-thuc-cong-nghe-agentic-ai-20261027150000.htm |
| 290 | LIFEMATE | 2026 | LifeMate - Technical Analysis | Tạp chí Khoa học & Công nghệ | chưa rõ | sai nguồn (loại) | agy | https://vjst.vn/zalo-ai-challenge-2026-dua-tac-nhan-ai-vao-giai-quyet-bai-toan-thuc-tien-103726.html |
| 291 | LIFEMATE | 2026 | LifeMate - AI Vietnam Solution | AIVietnam lamnyan | Tham gia | không mở được khi kiểm | agy | https://github.com/AIVIETNAM-AIO-lamnyan/zaic-lifemate |
| 292 | LIFEMATE | 2026 | LifeMate - Community Overview | VnExpress Tech | Tổng quan | sai nguồn (loại) | agy | https://vnexpress.net/hon-1-600-doi-dang-ky-thi-zalo-ai-challenge-2026-5138352.html |
| 293 | LIFEMATE | 2026 | LifeMate - Launch Briefing | Báo Tuổi Trẻ | Tổng quan | sai nguồn (loại) | agy | https://tuoitre.vn/khoi-tranh-cuoc-thi-giai-bai-toan-giong-noi-va-du-lieu-cho-nguoi-viet-100261026181940653.htm |
| 294 | NGOAI | 1990 | ACL - ATIS Benchmark Paper | Charles T. Hemphill et al. | Classic Benchmark | mẹo đã sửa | agy | https://aclanthology.org/H90-1021.pdf |
| 235 | NGOAI | 2016 | DSTC4 - SLU pilot | Franck Dernoncourt et al. | chưa rõ | đúng | codebuddy | https://arxiv.org/abs/1605.02129 |
| 236 | NGOAI | 2017 | DSTC2 - Hybrid DST | Miroslav Vodolán et al. | chưa rõ | đúng | codebuddy | https://arxiv.org/abs/1702.06336 |
| 71 | NGOAI | 2018 | NLPCC 2018 – Shared Task 4 SLU (overview) | Xuemin Zhao, Yunbo Cao (ban tổ chức) | — | không mở được khi kiểm | muse | http://tcci.ccf.org.cn/conference/2018/papers/EV33.pdf |
| 72 | NGOAI | 2018 | NLPCC 2018 – Shared Task 4 SLU | Sogou Inc. | chưa rõ | không mở được khi kiểm | muse | http://tcci.ccf.org.cn/conference/2018/papers/EV20.pdf |
| 258 | NGOAI | 2018 | VLSP 2018 NER | Pham Quang Nhat Minh | chưa rõ | chưa kiểm | codebuddy | https://arxiv.org/abs/1803.08463 |
| 295 | NGOAI | 2018 | Snips Voice Platform - Offline NLU | Snips Team | Engine | chưa kiểm | agy | https://github.com/snipsco/snips-nlu |
| 62 | NGOAI | 2019 | Interspeech 2019 – End-to-End SLU | Loren Lugosch và cộng sự, Mila/Fluent.ai | — | đúng | muse | https://arxiv.org/pdf/1904.03670 |
| 63 | NGOAI | 2019 | Interspeech 2019 – End-to-End SLU (repo) | Loren Lugosch | — | đúng | muse | https://github.com/lorenlugosch/pretrain_speech_model |
| 90 | NGOAI | 2019 | VLSP 2019 — TTS evaluation (found data) | Viet Lam Phung và cộng sự (Zalo Group, VNG) | hạng 1 (MOS tốt nhất trong các đội dự thi) | đúng | muse | https://ar5iv.labs.arxiv.org/html/2004.09607 |
| 196 | NGOAI | 2019 | VLSP ASR | VAIS | chưa rõ | đúng | sol, codebuddy | https://arxiv.org/abs/1910.05603 |
| 237 | NGOAI | 2019 | SLU data augmentation | Zijian Zhao et al. | chưa rõ | đúng | codebuddy | https://arxiv.org/abs/1908.10770 |
| 257 | NGOAI | 2019 | VLSP 2019 HSD | Xuan-Son Vu et al. | chưa rõ | chưa kiểm | codebuddy | https://arxiv.org/abs/2007.06493 |
| 64 | NGOAI | 2020 | E2E SLU không ASR, độ trễ thấp | Mohamed Mhiri và cộng sự, Fluent.ai | chưa rõ | đúng | muse | https://arxiv.org/pdf/2011.04884 |
| 68 | NGOAI | 2020 | EMNLP 2020 – SLURP benchmark | Emanuele Bastianelli và cộng sự, Heriot-Watt | — | đúng | muse | https://arxiv.org/pdf/2011.13205 |
| 92 | NGOAI | 2020 | DSTC8 Track 3 — Audio Visual Scene-Aware Dialog (AVSD) | Yun-Wei Chu và cộng sự (Academia Sinica / Cornell Tech / U. Colorado Boulder) | chưa rõ | đúng | muse | https://arxiv.org/pdf/2001.06206 |
| 93 | NGOAI | 2020 | MTOP benchmark (đa ngôn ngữ, Facebook) | Haoran Li và cộng sự (Facebook) | chưa rõ | chưa kiểm | muse | https://ar5iv.labs.arxiv.org/html/2008.09335 |
| 96 | NGOAI | 2020 | VLSP 2020 — Automatic Speech Recognition for Vietnamese | BTC VLSP 2020 | chưa rõ | sai nguồn (loại) | muse | https://vlsp.org.vn/vlsp2020/eval/asr |
| 238 | NGOAI | 2020 | SLURP | Emanuele Bastianelli et al. | chưa rõ | đúng | codebuddy, agy | https://arxiv.org/abs/2011.13205 |
| 256 | NGOAI | 2020 | VLSP 2020 ReINTEL | Kim Thi-Thanh Nguyen et al. | chưa rõ | chưa kiểm | codebuddy | https://arxiv.org/abs/2102.10794 |
| 259 | NGOAI | 2020 | VLSP 2020 Relation Extraction | Pham Quang Nhat Minh | chưa rõ | chưa kiểm | codebuddy | https://arxiv.org/abs/2012.10275 |
| 260 | NGOAI | 2020 | VLSP 2020 ReINTEL | Thanh Chinh Nguyen et al. | 2 | chưa kiểm | codebuddy | https://arxiv.org/abs/2101.12672 |
| 261 | NGOAI | 2020 | VLSP 2020 ReINTEL | Nguyen Manh Duc Tuan et al. | chưa rõ | chưa kiểm | codebuddy | https://arxiv.org/abs/2012.10267 |
| 296 | NGOAI | 2020 | VLSP ASR - VietAI Wav2vec2 | VietAI Speech Team | SOTA | mẹo đã sửa | agy | https://github.com/vietai/ASR |
| 297 | NGOAI | 2020 | VLSP ASR - UnderTheSea Toolkit | UnderTheSea NLP Team | chưa rõ | sai nguồn (loại) | agy | https://github.com/undertheseanlp/automatic_speech_recognition |
| 298 | NGOAI | 2020 | EMNLP - SLURP Benchmark | Pawel Swietojanski et al. (SLURP) | Benchmark | mẹo đã sửa | agy | https://github.com/pswietojanski/slurp |
| 299 | NGOAI | 2020 | VinAI - PhoBERT Language Model | VinAI Research (PhoBERT) | SOTA | chưa kiểm | agy | https://github.com/VinAIResearch/PhoBERT |
| 300 | NGOAI | 2020 | VLSP ASR - Lê Bình Wav2Vec2 | Nguyễn Vũ Lê Bình | SOTA | mẹo đã sửa | agy | https://github.com/nguyenvulebinh/vietnamese-wav2vec2 |
| 55 | NGOAI | 2021 | DSTC10 – Track 2 hội thoại theo nhiệm vụ trên giọng nói | Xin Tian và cộng sự, Baidu PaddlePaddle | Hạng 1 cả 2 task | đúng | muse | https://arxiv.org/pdf/2112.12441 |
| 56 | NGOAI | 2021 | DSTC10 – Track 2 Task 2 knowledge-grounded trên hội thoại nói | David Thulke và cộng sự, RWTH Aachen (HLTPR) | 1 (automatic) / 3 (human) | đúng | muse | https://arxiv.org/abs/2112.08844v1 |
| 73 | NGOAI | 2021 | VLSP 2021 – ASR Shared Task | Phạm Việt Thanh và cộng sự, HUST (SoICT) | Hạng 2 | không mở được khi kiểm | muse | https://timtailieu.net/upload/library/36735/preview/asr-vlsp-2021-semi-supervised-ensemble-model-for-vietnamese-automatic-speech-recognition-36735.pdf |
| 79 | NGOAI | 2021 | Speech-Language Pre-Training cho E2E SLU | Yao Qian và cộng sự, Microsoft | chưa rõ | không mở được khi kiểm | muse | https://ar5iv.labs.arxiv.org/html/2102.06283 |
| 87 | NGOAI | 2021 | DSTC9 Track 4 — SIMMC (Situated Interactive Multimodal Conversational AI) | Satwik Kottur và cộng sự (Facebook Research / AI, BTC) | chưa rõ | chưa kiểm | muse | https://aclanthology.org/2021.sigdial-1.15/ |
| 91 | NGOAI | 2021 | SUPERB benchmark (Interspeech 2021) | Shu-wen Yang và cộng sự | chưa rõ | mẹo đã sửa | muse | https://www.emergentmind.com/papers/2105.01051 |
| 192 | NGOAI | 2021 | VLSP ASR Task 2 | Tạ Bảo Thắng, Đặng Đình Sơn và cộng sự | 1 | đúng | sol | https://jcsce.vnu.edu.vn/index.php/jcsce/article/view/321 |
| 193 | NGOAI | 2021 | VLSP ASR Task 1 | Đặng Đình Sơn và cộng sự | 1 | đúng | sol | https://jcsce.vnu.edu.vn/index.php/jcsce/article/view/322 |
| 194 | NGOAI | 2021 | VLSP ASR Task 2 | Rikkeisoft / Trương Tiến Toàn | 2 private | đúng | sol | https://jcsce.vnu.edu.vn/index.php/jcsce/article/view/325 |
| 195 | NGOAI | 2021 | VLSP ASR Task 1 | Phạm Việt Thanh và cộng sự | 2 | đúng | sol | https://jcsce.vnu.edu.vn/index.php/jcsce/article/view/332 |
| 239 | NGOAI | 2021 | PhoATIS - Intent Detection and Slot Filling | Mai Hoang Dao et al. | chưa rõ | chưa kiểm | codebuddy | https://arxiv.org/abs/2104.02021 |
| 301 | NGOAI | 2021 | VLSP / Interspeech - JointIDSF | VinAI Research (JointIDSF) | SOTA | chưa kiểm | agy | https://github.com/VinAIResearch/JointIDSF |
| 302 | NGOAI | 2021 | Interspeech 2021 - JointIDSF Paper | Mai Hoang Dao et al. (VinAI) | Công bố | chưa kiểm | agy | https://arxiv.org/abs/2104.07221 |
| 303 | NGOAI | 2021 | VLSP ASR - NeMo Viet-ASR | Đặng Văn Sâm | chưa rõ | sai nguồn (loại) | agy | https://github.com/dangvansam/viet-asr |
| 304 | NGOAI | 2021 | VLSP NLP - BARTpho VinAI | VinAI Research (BARTpho) | SOTA | chưa kiểm | agy | https://github.com/VinAIResearch/BARTpho |
| 305 | NGOAI | 2021 | Interspeech / VLSP - BARTpho Paper | Nguyen Luong Tran et al. (VinAI) | Công bố | chưa kiểm | agy | https://arxiv.org/abs/2109.09701 |
| 306 | NGOAI | 2021 | SpeechBrain - SLU Recipes | SpeechBrain Team | Toolkit | mẹo đã sửa | agy | https://github.com/speechbrain/speechbrain |
| 307 | NGOAI | 2021 | PaddlePaddle - PaddleSpeech Pipeline | PaddlePaddle Team | Toolkit | mẹo đã sửa | agy | https://github.com/PaddlePaddle/PaddleSpeech |
| 308 | NGOAI | 2021 | Interspeech - End-to-End SLU Survey | Yao Qian et al. | Survey Paper | sai nguồn (loại) | agy | https://arxiv.org/abs/2103.04780 |
| 57 | NGOAI | 2022 | DSTC10 – Track 2 Task 2 knowledge-grounded trên hội thoại nói | Ruijie Yan và cộng sự | 3 (objective) / 2 (human) | đúng | muse | https://arxiv.org/pdf/2203.04045 |
| 61 | NGOAI | 2022 | DSTC11 – Track 3 Speech-Aware (overview) | Hagen Soltau và cộng sự, Google (ban tổ chức) | — | mẹo đã sửa | muse | https://arxiv.org/pdf/2212.08704 |
| 65 | NGOAI | 2022 | Nghiên cứu Conformer cho SLU | chưa rõ | chưa rõ | không mở được khi kiểm | muse | https://ar5iv.labs.arxiv.org/html/2204.03879 |
| 66 | NGOAI | 2022 | ICASSP 2022 – ESPnet-SLU | Siddhant Arora và cộng sự | — | đúng | muse | https://arxiv.org/abs/2111.14706?context=eess.AS |
| 67 | NGOAI | 2022 | ICASSP 2022 – ESPnet-SLU (repo) | espnet | — | đúng | muse, agy | https://github.com/espnet/espnet |
| 81 | NGOAI | 2022 | MMNLU-22 Workshop and Competition (EMNLP 2022) | Chris Hench và cộng sự (Amazon) | chưa rõ | chưa kiểm | muse | https://arxiv.org/pdf/2212.06346 |
| 83 | NGOAI | 2022 | STOP dataset (benchmark SLU end-to-end, Meta) | Paden Tomasello và cộng sự (Meta AI) | chưa rõ | mẹo đã sửa | muse | https://arxiv.org/pdf/2207.10643 |
| 88 | NGOAI | 2022 | DSTC10 Track 2 — Knowledge-grounded Task-oriented Dialogue Modeling on Spoken Conversations | Hayoung Lee và cộng sự (Hàn Quốc, IITP/NRF) | chưa rõ | không mở được khi kiểm | muse | https://www.sciencedirect.com/science/article/pii/S0885230822000833 |
| 200 | NGOAI | 2022 | DSTC10 Track 2 Task 2 | RWTH / David Thulke và cộng sự | 1 tự động, 3 human | đúng | sol | https://arxiv.org/abs/2112.08844 |
| 201 | NGOAI | 2022 | DSTC10 Track 2 | Ruijie Yan, Shuang Peng, Haitao Mi và cộng sự | 3 tự động, 2 human | đúng | sol, codebuddy | https://arxiv.org/abs/2203.04045 |
| 202 | NGOAI | 2022 | DSTC10 Track 2 Task 2 | Janghoon Han và cộng sự | 7/16 tự động, 6 human | đúng | sol | https://arxiv.org/abs/2209.02251 |
| 230 | NGOAI | 2022 | DSTC11 - Speech Aware DST | Hagen Soltau et al. | BTC | đúng | codebuddy, agy | https://arxiv.org/abs/2212.08704 |
| 240 | NGOAI | 2022 | PhoATIS - Disfluency | Mai Hoang Dao et al. | chưa rõ | chưa kiểm | codebuddy | https://arxiv.org/abs/2209.08359 |
| 254 | NGOAI | 2022 | VLSP 2021 ViMRC | Kiet Van Nguyen et al. | chưa rõ | chưa kiểm | codebuddy | https://arxiv.org/abs/2203.11400 |
| 263 | NGOAI | 2022 | Vietnamese Capitalization and Punctuation | Hoang Thi Thu Uyen et al. | chưa rõ | chưa kiểm | codebuddy | https://arxiv.org/abs/2207.01312 |
| 309 | NGOAI | 2022 | DSTC10 - Track 2 Spoken Conversations | Amazon Alexa Team | Baseline | mẹo đã sửa | agy | https://github.com/alexa/alexa-with-dstc10-track2-dataset |
| 310 | NGOAI | 2022 | DSTC10 - Knowledge Spoken TOD Paper | MERL & Amazon Science | Công bố | sai nguồn (loại) | agy | https://www.merl.com/publications/docs/TR2023-110.pdf |
| 311 | NGOAI | 2022 | ICASSP Grand Challenge - STOP | Meta AI Research (STOP) | Benchmark | mẹo đã sửa | agy | https://github.com/facebookresearch/spoken_task_oriented_parsing |
| 312 | NGOAI | 2022 | ICASSP Grand Challenge - STOP Paper | Pavan Kumar Reddy et al. (Meta) | Công bố | sai nguồn (loại) | agy | https://arxiv.org/abs/2207.10643 |
| 313 | NGOAI | 2022 | Amazon Science - MASSIVE Dataset | Amazon Science (MASSIVE) | Benchmark | chưa kiểm | agy | https://github.com/alexa/massive |
| 314 | NGOAI | 2022 | VLSP ASR - ViStreamASR | Nguyễn Vũ Lê Bình | SOTA | sai nguồn (loại) | agy | https://github.com/nguyenvulebinh/ViStreamASR |
| 315 | NGOAI | 2022 | Alibaba DAMO - ConvAI Dialog Models | Alibaba Research (DAMO Academy) | SOTA | mẹo đã sửa | agy | https://github.com/AlibabaResearch/DAMO-ConvAI |
| 58 | NGOAI | 2023 | DSTC11 – Track 3 Speech-Aware Dialogue State Tracking | Léo Jacqmin và cộng sự, LIA Avignon | Hạng 1 | đúng | muse | https://arxiv.org/pdf/2304.11073 |
| 59 | NGOAI | 2023 | DSTC11 – Track 3 Speech-Aware Dialogue State Tracking | Jaeseok Yoon và cộng sự, KAIST + ETRI | chưa rõ | đúng | muse | https://arxiv.org/html/2308.15053v3/ |
| 60 | NGOAI | 2023 | DSTC11 – Track 3 Speech-Aware Dialogue State Tracking | Cheon-Young Park và cộng sự, Korea Telecom (KT) | chưa rõ | không mở được khi kiểm | muse | https://pub-fad10fba280c45dba0823fd585acc08c.r2.dev/pdf/34279673cefc1d35b6beda188e04528c48295cc9.pdf?v=1789105144 |
| 69 | NGOAI | 2023 | Interspeech 2023 – Speech Intent Classification and Slot Filling | He Huang và cộng sự, NVIDIA | — | đúng | muse | http://arxiv.org/abs/2307.07057 |
| 70 | NGOAI | 2023 | ACL 2023 Findings – CIF-PT | Linhao Dong và cộng sự, ByteDance AI Lab | — | đúng | muse | https://arxiv.org/pdf/2305.17499 |
| 74 | NGOAI | 2023 | VLSP 2023 – ASR và nhận dạng cảm xúc giọng nói | Viettel AI | Hạng 1 (giải nhất) | sai nguồn (loại) | muse | https://viettelai.vn/tin-tuc/chu-dong-lam-chu-cong-nghe-viettel-ai-dan-dau-tai-vlsp-2023 |
| 80 | NGOAI | 2023 | SpokenWOZ benchmark (NeurIPS 2023) | Shuzheng Si và cộng sự (Alibaba DAMO) | chưa rõ | đúng | muse | https://arxiv.org/abs/2305.13040v6 |
| 84 | NGOAI | 2023 | ML-SUPERB Challenge 2023 (ASRU 2023) | Jiatong Shi và cộng sự (CMU / NTU / Meta) | chưa rõ | đúng | muse | https://arxiv.org/html/2310.05513v1 |
| 85 | NGOAI | 2023 | ICASSP 2023 Signal Processing Grand Challenge — Spoken Language Understanding | Akshat Shrivastava và cộng sự (Meta / TikTok, BTC) | chưa rõ | đúng | muse | https://akshatsh.github.io/papers/SLU_ICASSP_Challenge_Summary_upload.pdf |
| 86 | NGOAI | 2023 | ICASSP 2023 SLU Grand Challenge — Quality track | Samsung R&D Institute Jordan (SRJO) | hạng 2 (Quality track) | đúng | muse | https://research.samsung.com/news/Samsung-R-D-Institute-Jordan-SRJO-Ranks-Second-Place-in-the-Quality-Track-of-the-SLU-Grand-Challenge-Held-at-ICASSP-2023 |
| 94 | NGOAI | 2023 | MERLIon CCS Challenge (Interspeech 2023 special session) | Leibny Paola Garcia Perera và cộng sự (JHU / NTU / TU Delft, BTC) | chưa rõ | đúng | muse | https://arxiv.org/pdf/2305.19493 |
| 95 | NGOAI | 2023 | VLSP 2023 — Vietnamese Mispronunciation Detection | BTC VLSP 2023 (Nguyen Quang Minh, MachinaX; Nguyen Thi Thu Trang, SoICT-HUST) | chưa rõ | đúng | muse | https://vlsp.org.vn/vlsp2023/eval/vmd |
| 180 | NGOAI | 2023 | DSTC11 SIMMC 2.1 | SCUT / iFLYTEK | 1 ambiguous candidates, 2 ba subtasks còn lại | chưa kiểm | sol | https://aclanthology.org/2023.dstc-1.1.pdf |
| 181 | NGOAI | 2023 | DSTC11 SIMMC 2.1 | Daesik Jang, Hyewon Choi | 3 ambiguous candidates | chưa kiểm | sol | https://aclanthology.org/2023.dstc-1.2.pdf |
| 182 | NGOAI | 2023 | DSTC11 SIMMC 2.1 | Alibaba DAMO | 1 tổng bốn subtasks | chưa kiểm | sol | https://aclanthology.org/2023.dstc-1.3.pdf |
| 183 | NGOAI | 2023 | DSTC11 SIMMC 2.1 | SKKU / LG | 3 coreference, DST và generation | chưa kiểm | sol | https://aclanthology.org/2023.dstc-1.4.pdf |
| 184 | NGOAI | 2023 | DSTC11 Intent Induction | Caiyuan Chu / iFLYTEK và cộng sự | 1 cả hai subtasks | chưa kiểm | sol | https://aclanthology.org/2023.dstc-1.5.pdf |
| 185 | NGOAI | 2023 | DSTC11 Intent Induction | POSTECH / DORIC | 3 theo precision | chưa kiểm | sol | https://aclanthology.org/2023.dstc-1.6.pdf |
| 186 | NGOAI | 2023 | DSTC11 Intent Induction | Ant Group | 2 task 1 | chưa kiểm | sol | https://aclanthology.org/2023.dstc-1.7.pdf |
| 187 | NGOAI | 2023 | DSTC11 Intent Induction | Korea University / Naver / LLSOLLU | chưa rõ | chưa kiểm | sol | https://aclanthology.org/2023.dstc-1.8.pdf |
| 188 | NGOAI | 2023 | DSTC11 Intent Induction | SNU / Hanyang | chưa rõ | chưa kiểm | sol | https://aclanthology.org/2023.dstc-1.9.pdf |
| 189 | NGOAI | 2023 | DSTC11 Speech-Aware DST | KAIST / ETRI | chưa rõ | đúng | sol | https://aclanthology.org/2023.dstc-1.10.pdf |
| 190 | NGOAI | 2023 | DSTC11 Speech-Aware DST | KT / CopyT5 | chưa rõ | đúng | sol | https://aclanthology.org/2023.dstc-1.11.pdf |
| 191 | NGOAI | 2023 | DSTC11 Speech-Aware DST | Orange / LIS / LIA / OLISIA | 1 track 3 | không mở được khi kiểm | sol | https://aclanthology.org/2023.dstc-1.12.pdf |
| 197 | NGOAI | 2023 | ICASSP STOP Quality | Sony / CMU, Siddhant Arora và cộng sự | 1 | đúng | sol, codebuddy | https://arxiv.org/abs/2305.01620 |
| 198 | NGOAI | 2023 | ICASSP STOP Low-resource | Sony / CMU, Hayato Futami và cộng sự | 1 | đúng | sol | https://www.sony.com/en/SonyInfo/technology/publications/the-pipeline-system-of-asr-and-nlu-with-mlm-based-data-augmentation-toward-stop-low-resource-challenge/ |
| 199 | NGOAI | 2023 | ICASSP STOP On-device | Sony / CMU, Yosuke Kashiwagi và cộng sự | 2 theo bảng tổng kết STOP | đúng | sol | https://www.sony.com/ja/SonyInfo/technology/publications/e-branchformer-based-e2e-slu-toward-stop-on-device-challenge/ |
| 231 | NGOAI | 2023 | DSTC11 Track 3 - Spoken DST | Léo Jacqmin et al. | 1 | đúng | codebuddy | https://arxiv.org/abs/2304.11073 |
| 232 | NGOAI | 2023 | DSTC11 - Speech-aware DST | Jaeseok Yoon et al. | chưa rõ | mẹo đã sửa | codebuddy | https://arxiv.org/abs/2308.15053 |
| 233 | NGOAI | 2023 | DSTC11 - Speech MultiWOZ | Mingqiu Wang et al. | chưa rõ | đúng | codebuddy | https://arxiv.org/abs/2306.07944 |
| 241 | NGOAI | 2023 | Few-shot SLU | Chung-Ming Chien et al. | chưa rõ | đúng | codebuddy | https://arxiv.org/abs/2310.05919 |
| 253 | NGOAI | 2023 | VLSP 2022 AbMuSu | Mai-Vu Tran et al. | chưa rõ | chưa kiểm | codebuddy | https://arxiv.org/abs/2311.15525 |
| 255 | NGOAI | 2023 | VLSP 2023 ComOM | Hoang-Quynh Le et al. | chưa rõ | chưa kiểm | codebuddy | https://arxiv.org/abs/2402.13613 |
| 262 | NGOAI | 2023 | VLSP 2022 AbMuSu | Huu-Thin Nguyen et al. | chưa rõ | chưa kiểm | codebuddy | https://arxiv.org/abs/2306.14827 |
| 268 | NGOAI | 2023 | VLSP 2023 ComOM - Dual-stage | Dang Van Thin et al. | chưa rõ | chưa kiểm | codebuddy | https://arxiv.org/abs/2312.09000 |
| 316 | NGOAI | 2023 | VLSP ASR - VinAI PhoWhisper | VinAI Research (PhoWhisper) | SOTA | đúng | agy | https://github.com/VinAIResearch/PhoWhisper |
| 317 | NGOAI | 2023 | Interspeech 2023 - PhoWhisper Paper | Linh The Nguyen et al. (VinAI) | Công bố | sai nguồn (loại) | agy | https://arxiv.org/abs/2305.10986 |
| 318 | NGOAI | 2023 | DSTC11 - Speech-Aware Dialog OLISIA | Orange Open Source (OLISIA) | 1 | mẹo đã sửa | agy | https://github.com/Orange-OpenSource/olisia-dstc11 |
| 319 | NGOAI | 2023 | DSTC11 - Track 2 Intent Induction | Jeiyoon Team | Top solution | chưa kiểm | agy | https://github.com/Jeiyoon/dstc11-track2 |
| 320 | NGOAI | 2023 | Interspeech - SpokenWOZ Benchmark | SpokenWOZ Team | Benchmark | đúng | agy | https://spokenwoz.github.io |
| 321 | NGOAI | 2023 | Interspeech - SpokenWOZ Paper | Shuzheng Si et al. | Công bố | mẹo đã sửa | agy | https://arxiv.org/abs/2305.13040 |
| 322 | NGOAI | 2023 | Interspeech - VoiceMOS Challenge | VoiceMOS Organizers | Challenge | sai nguồn (loại) | agy | https://voicemos-challenge-2023.github.io |
| 323 | NGOAI | 2023 | Meta - Seamless Communication Speech System | Meta AI Research | SOTA | mẹo đã sửa | agy | https://github.com/facebookresearch/seamless_communication |
| 75 | NGOAI | 2024 | Interspeech 2024 – VLSP 2023 Mispronunciation Detection | Tuan Nguyen, Huy Dat Tran | Top-1 | đúng | muse | https://www.isca-archive.org/interspeech_2024/nguyen24b_interspeech.html |
| 82 | NGOAI | 2024 | Speech-MASSIVE (mở rộng giọng nói của MASSIVE) | Beomseok Lee và cộng sự (U. Trento / NAVER LABS Europe / FBK) | chưa rõ | mẹo đã sửa | muse | https://arxiv.org/html/2408.03900v1 |
| 89 | NGOAI | 2024 | ASR tiếng Việt (benchmark trên test VLSP 2020 Task-1/Task-2) | Thanh-Thien Le, Linh The Nguyen, Dat Quoc Nguyen (VinAI Research) | chưa rõ | không mở được khi kiểm | muse | https://ar5iv.labs.arxiv.org/html/2406.02555 |
| 234 | NGOAI | 2024 | DSTC11 - Spoken Dialogue | Seyed Mahed Mousavi et al. | chưa rõ | mẹo đã sửa | codebuddy | https://arxiv.org/abs/2401.02297 |
| 243 | NGOAI | 2024 | PhoWhisper | Thanh-Thien Le et al. | chưa rõ | đúng | codebuddy | https://arxiv.org/abs/2406.02555 |
| 247 | NGOAI | 2024 | VietMed | Khai Le-Duc | chưa rõ | đúng | codebuddy | https://arxiv.org/abs/2404.05659 |
| 265 | NGOAI | 2024 | Retrieval Augmented E2E Spoken Dialog | Mingqiu Wang et al. | chưa rõ | đúng | codebuddy | https://arxiv.org/abs/2402.01828 |
| 278 | NGOAI | 2024 | VMLU Benchmark | Zalo AI & JAIST | Benchmark | chưa kiểm | agy | https://github.com/ZaloAI-Jaist/VMLU |
| 279 | NGOAI | 2024 | VMLU Benchmark Paper | Cuc Thi Bui et al. (Zalo AI & JAIST) | Công bố | chưa kiểm | agy | https://aclanthology.org/2024.findings-acl.576 |
| 280 | NGOAI | 2024 | VMLU Leaderboard | Zalo AI | Leaderboard | chưa kiểm | agy | https://vmlu.ai |
| 324 | NGOAI | 2024 | Qwen Team - Qwen2-Audio Function Calling | QwenLM Team | SOTA | mẹo đã sửa | agy | https://github.com/QwenLM/Qwen2-Audio |
| 325 | NGOAI | 2024 | Tsinghua - SLAM-LLM Audio Agent | X-LANCE Lab | Framework | mẹo đã sửa | agy | https://github.com/X-LANCE/SLAM-LLM |
| 76 | NGOAI | 2025 | VLSP 2025 – ASR và SER benchmark | chưa rõ | chưa rõ | không mở được khi kiểm | muse | https://pub-fad10fba280c45dba0823fd585acc08c.r2.dev/pdf/75eaccbaf852bd4f93461a80ffa58dcf70d279da.pdf?v=1789073952 |
| 77 | NGOAI | 2025 | VarDial 2025 – NorSID slot và intent detection | MaiNLP, LMU Munich | chưa rõ | chưa kiểm | muse | https://ar5iv.labs.arxiv.org/html/2501.03870 |
| 138 | NGOAI | 2025 | VLSP 2025 ASR/SER | Viettel AI / Bùi Tiến Đạt, Nguyễn Duy Khánh | chưa rõ | đúng | sol | https://aclanthology.org/2025.vlsp-1.2.pdf |
| 139 | NGOAI | 2025 | VLSP 2025 ASR/SER | Twinkle-ASR | top 3 | đúng | sol | https://aclanthology.org/2025.vlsp-1.3.pdf |
| 140 | NGOAI | 2025 | VLSP 2025 ASR/SER | Hy Nguyen Thien | chưa rõ | đúng | sol | https://aclanthology.org/2025.vlsp-1.4.pdf |
| 141 | NGOAI | 2025 | VLSP 2025 ASR/SER | Cake / Nhật Minh Nguyễn, Ngoan Phạm Văn | 4 | đúng | sol | https://aclanthology.org/2025.vlsp-1.5.pdf |
| 142 | NGOAI | 2025 | VLSP 2025 ASR/SER | SIU / DFAT | chưa rõ | đúng | sol | https://aclanthology.org/2025.vlsp-1.6.pdf |
| 143 | NGOAI | 2025 | VLSP 2025 Speech Quality Assessment | Cake / Trần Hữu Thức | chưa rõ | đúng | sol | https://aclanthology.org/2025.vlsp-1.8.pdf |
| 144 | NGOAI | 2025 | VLSP 2025 Speech Quality Assessment | EM-VSQA / Đỗ Trí Dũng | 2 chính thức | đúng | sol | https://aclanthology.org/2025.vlsp-1.9.pdf |
| 145 | NGOAI | 2025 | VLSP 2025 Spoofing-Aware Speaker Verification | SVBK | 2 | đúng | sol | https://aclanthology.org/2025.vlsp-1.11.pdf |
| 146 | NGOAI | 2025 | VLSP 2025 Spoofing-Aware Speaker Verification | SV++ | 1 | đúng | sol | https://aclanthology.org/2025.vlsp-1.12.pdf |
| 147 | NGOAI | 2025 | VLSP 2025 Voice Conversion | ViettelRoar | 2 | đúng | sol | https://aclanthology.org/2025.vlsp-1.14.pdf |
| 148 | NGOAI | 2025 | VLSP 2025 Voice Conversion | Twinkle-VC | 1 | đúng | sol | https://aclanthology.org/2025.vlsp-1.15.pdf |
| 149 | NGOAI | 2025 | VLSP 2025 DRiLL | ViDRILL / IUH | top 5 | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.17.pdf |
| 150 | NGOAI | 2025 | VLSP 2025 DRiLL | FPT IS / Lê Bá Hoài và cộng sự | chưa rõ | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.18.pdf |
| 151 | NGOAI | 2025 | VLSP 2025 DRiLL | EDM / Elcom | cao nhất trên private theo báo cáo | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.19.pdf |
| 152 | NGOAI | 2025 | VLSP 2025 DRiLL | FPT.AI / Hiếu Xuân Dương, Đỗ Thành Đạt | 3 private, 2 public và post-challenge | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.20.pdf |
| 153 | NGOAI | 2025 | VLSP 2025 LegalSLM | Bosch@AI_Team | 1 trung bình ba tác vụ | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.22.pdf |
| 154 | NGOAI | 2025 | VLSP 2025 LegalSLM | URA / HCMUT | chưa rõ | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.23.pdf |
| 155 | NGOAI | 2025 | VLSP 2025 LegalSLM | MinLegal | 2 | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.24.pdf |
| 156 | NGOAI | 2025 | VLSP 2025 Numerical Reasoning QA | FPT Smart Cloud / Chu Đình Đức và cộng sự | 1 | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.26.pdf |
| 157 | NGOAI | 2025 | VLSP 2025 Numerical Reasoning QA | MoFin / MoMo | chưa rõ | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.27.pdf |
| 158 | NGOAI | 2025 | VLSP 2025 Numerical Reasoning QA | UIT / Đinh Nhật Trường và cộng sự | 4 constrained, 3 unconstrained | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.28.pdf |
| 159 | NGOAI | 2025 | VLSP 2025 Numerical Reasoning QA | VNPT AI | top 3 subtask 1; execution cao nhất subtask 2 | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.29.pdf |
| 160 | NGOAI | 2025 | VLSP 2025 Semantic Parsing | ViAMR / IUH | top 4 | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.31.pdf |
| 161 | NGOAI | 2025 | VLSP 2025 Semantic Parsing | UIT / Huỳnh Thị Hà Giang và cộng sự | chưa rõ | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.32.pdf |
| 162 | NGOAI | 2025 | VLSP 2025 Semantic Parsing | ViSemCrew | chưa rõ | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.33.pdf |
| 163 | NGOAI | 2025 | VLSP 2025 Semantic Parsing | UIT / Đinh Nhật Trường và cộng sự | nhóm dẫn đầu; số hạng chưa rõ | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.34.pdf |
| 164 | NGOAI | 2025 | VLSP 2025 Temporal QA | FPT Smart Cloud / Chu Đình Đức và cộng sự | chưa rõ | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.36.pdf |
| 165 | NGOAI | 2025 | VLSP 2025 DurationQA | Đào Nguyên Dương, Nguyễn Xuân Thành | chưa rõ trong paper đã đọc; hồ sơ tác giả nêu top 1 | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.37.pdf |
| 166 | NGOAI | 2025 | VLSP 2025 DurationQA | UET / Lê Tuấn Anh và cộng sự | chưa rõ | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.39.pdf |
| 167 | NGOAI | 2025 | VLSP 2025 Date Arithmetic | UET / Đỗ Tiến Dũng và cộng sự | 1 | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.40.pdf |
| 168 | NGOAI | 2025 | VLSP 2025 DurationQA | UIT / Đinh Nhật Trường và cộng sự | nhóm dẫn đầu; số hạng chưa rõ | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.41.pdf |
| 169 | NGOAI | 2025 | VLSP 2025 DurationQA | DP-Ens DurationQA | chưa rõ | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.42.pdf |
| 170 | NGOAI | 2025 | VLSP 2025 Date Arithmetic | UET / Quản Xuân Trường và cộng sự | chưa rõ | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.43.pdf |
| 171 | NGOAI | 2025 | VLSP 2025 Medical Machine Translation | NTQ / Đặng Sỹ Duy và cộng sự | chưa rõ | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.45.pdf |
| 172 | NGOAI | 2025 | VLSP 2025 Medical Machine Translation | ZERO | chưa rõ | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.46.pdf |
| 173 | NGOAI | 2025 | VLSP 2025 Medical Machine Translation | Bosch@AI_Team | 2 private | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.47.pdf |
| 174 | NGOAI | 2025 | VLSP 2025 MLQA-TSR | UIT/HCMUS / Huỳnh Minh Hiếu và cộng sự | chưa rõ | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.49.pdf |
| 175 | NGOAI | 2025 | VLSP 2025 MLQA-TSR | Metamorphic / SIGMA | top 5 subtask 2 | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.50.pdf |
| 176 | NGOAI | 2025 | VLSP 2025 MLQA-TSR | PTIT / Nguyễn Văn Tiến và cộng sự | 3 cả hai subtasks | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.51.pdf |
| 177 | NGOAI | 2025 | VLSP 2025 MLQA-TSR | LexiSignVQA | 1 retrieval; 7 QA | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.52.pdf |
| 178 | NGOAI | 2025 | VLSP 2025 MLQA-TSR | FPT IS / Vũ Đình Anh và cộng sự | 1 QA; top 5 retrieval theo báo cáo | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.53.pdf |
| 179 | NGOAI | 2025 | VLSP 2025 MLQA-TSR | VNPT AI / ZIQA | chưa rõ | chưa kiểm | sol | https://aclanthology.org/2025.vlsp-1.54.pdf |
| 203 | NGOAI | 2025 | Interspeech ML-SUPERB 2.0 | TalTech / Tanel Alumäe, Artem Fedorchenko | 1 tổng thể | đúng | sol | https://www.isca-archive.org/interspeech_2025/alumae25_interspeech.pdf |
| 242 | NGOAI | 2025 | VLSP 2025 MLQA-TSR | Son T. Luu et al. | chưa rõ | chưa kiểm | codebuddy | https://arxiv.org/abs/2510.20381 |
| 244 | NGOAI | 2025 | VietASR | Jianheng Zhuo et al. | chưa rõ | đúng | codebuddy | https://arxiv.org/abs/2505.21527 |
| 250 | NGOAI | 2025 | AdaCS | The Chuong Chu et al. | chưa rõ | mẹo đã sửa | codebuddy | https://arxiv.org/abs/2501.07102 |
| 252 | NGOAI | 2025 | Whisper cross-lingual phoneme | Nguyen Huu Nhat Minh et al. | chưa rõ | đúng | codebuddy | https://arxiv.org/abs/2508.19270 |
| 264 | NGOAI | 2025 | Streaming ITN | Luong Ho et al. | chưa rõ | đúng | codebuddy | https://arxiv.org/abs/2505.24229 |
| 266 | NGOAI | 2025 | Vietnamese Gender-Independent ASR | Sotheara Leang et al. | chưa rõ | đúng | codebuddy | https://arxiv.org/abs/2507.22964 |
| 267 | NGOAI | 2025 | SeaLLMs-Audio | Chaoqun Liu et al. | chưa rõ | đúng | codebuddy | https://arxiv.org/abs/2511.01670 |
| 78 | NGOAI | 2026 | NADI 2026 – Task 5 Spoken Language Understanding | Ban tổ chức NADI 2026 | — | đúng | muse | https://arxiv.org/html/2609.27086 |
| 245 | NGOAI | 2026 | ViSpeechFormer | Khoa Anh Nguyen et al. | chưa rõ | đúng | codebuddy | https://arxiv.org/abs/2602.10003 |
| 246 | NGOAI | 2026 | Vietnamese ASR Revisit | Thi Vu et al. | chưa rõ | đúng | codebuddy | https://arxiv.org/abs/2603.14779 |
| 248 | NGOAI | 2026 | ViP-VL | Khanh Le et al. | chưa rõ | đúng | codebuddy | https://arxiv.org/abs/2606.10360 |
| 249 | NGOAI | 2026 | VietSuperSpeech | Loan Do et al. | chưa rõ | đúng | codebuddy | https://arxiv.org/abs/2603.01894 |
| 251 | NGOAI | 2026 | PiDA | Giang Son Nguyen et al. | chưa rõ | đúng | codebuddy | https://arxiv.org/abs/2606.12911 |
| 1 | ZAC | 2018 | ZAC 2018 – Phân loại giai điệu | Toppan | 2 | đúng | muse, sol, codebuddy, agy | https://github.com/taprosoft/music-genre-classification |
| 2 | ZAC | 2018 | ZAC 2018 – Nhận dạng giọng nói | VietAI | 1 | sai nguồn (loại) | muse | https://vtv.vn/cong-nghe/zalo-ai-challenge-2018-ket-noi-cong-dong-ai-viet-20180918114839194.htm |
| 114 | ZAC | 2018 | Landmark Identification | TQT / qtuantruong | 1 final | chưa kiểm | sol, codebuddy, agy | https://github.com/qtuantruong/zalo-landmark |
| 115 | ZAC | 2018 | Voice Gender Classification | ZE / tiepvupsu | chưa rõ | đúng | sol, codebuddy, agy | https://github.com/tiepvupsu/zalo_voice |
| 116 | ZAC | 2018 | Voice Gender Classification | pbcquoc | top 10 public theo README | đúng | sol, codebuddy | https://github.com/pbcquoc/voice_zaloai |
| 117 | ZAC | 2018 | Voice Gender Classification | undertheseanlp | chưa rõ | đúng | sol | https://github.com/undertheseanlp/speech_classification |
| 205 | ZAC | 2018 | Landmark Identification | hainamnguyen | top 5 | chưa kiểm | codebuddy, agy | https://github.com/hainamnguyen/ZaloAiLandMark |
| 206 | ZAC | 2018 | Landmark Identification | ndcuong91 | 4 | chưa kiểm | codebuddy | https://github.com/ndcuong91/ZaloAIchallenge2018 |
| 207 | ZAC | 2018 | Landmark Identification | tiepvupsu | chưa rõ | chưa kiểm | codebuddy, agy | https://github.com/tiepvupsu/zalo_landmark |
| 269 | ZAC | 2018 | Landmark Identification | Team dukn | chưa rõ | chưa kiểm | agy | https://github.com/dukn/zaloai_landmark |
| 270 | ZAC | 2018 | Text Processing Toolkit | Trần C. Tân | chưa rõ | chưa kiểm | agy | https://github.com/tranctan/vietnamese-text-cleaning |
| 3 | ZAC | 2019 | ZAC 2019 – Hit Song Prediction | vuthede | 2 | chưa kiểm | muse, codebuddy, agy | https://github.com/vuthede/zalo-hit-song-prediction |
| 4 | ZAC | 2019 | ZAC 2019 – Motorbike Generator | chưa rõ | 4 | chưa kiểm | muse | https://atekco.io/1639389116662-trinh-tao-hinh-anh-xe-may-bang-bigan |
| 5 | ZAC | 2019 | ZAC 2019 – Motorbike Generator | Dark Knight (Sun* AI Research Team) | chưa rõ | chưa kiểm | muse | https://sun-ai.viblo.asia/p/ralsgan-cho-bai-toan-motorbike-generator-trong-cuoc-thi-zalo-challenge-maGK7ObaKj2 |
| 6 | ZAC | 2019 | ZAC 2019 – Vietnamese Wikipedia Question Answering | Nanibot Team | 11 (public) | chưa kiểm | muse, sol, agy | https://github.com/namnv1113/Nanibot_ZaloAIChallenge2019_VietnameseWikiQA |
| 7 | ZAC | 2019 | ZAC 2019 – Vietnamese Wikipedia Question Answering | trangtv57 | chưa rõ | chưa kiểm | muse | https://github.com/trangtv57/QAZalo |
| 8 | ZAC | 2019 | ZAC 2019 – Hit Song Prediction | anhtholee | chưa rõ | chưa kiểm | muse, sol, codebuddy, agy | https://github.com/anhtholee/zalo-hit-song |
| 45 | ZAC | 2019 | ZAC 2019 – Vietnamese Wikipedia Question Answering | ngoanpv | giải nhất (theo mô tả repo) | chưa kiểm | muse, sol, codebuddy, agy | https://github.com/ngoanpv/zaloqa2019 |
| 52 | ZAC | 2019 | ZAC 2019 – Motorbike Generator | vltanh | chưa rõ | chưa kiểm | muse | https://github.com/vltanh/motorbike-generator |
| 54 | ZAC | 2019 | ZAC 2019 – Vietnamese Wikipedia Question Answering | mailong25 | chưa rõ | chưa kiểm | muse | https://github.com/mailong25/bert-vietnamese-question-answering |
| 118 | ZAC | 2019 | Vietnamese Wikipedia Question Answering | hsthe29 | chưa rõ; đồ án tái hiện | chưa kiểm | sol, codebuddy, agy | https://github.com/hsthe29/QAZalo |
| 119 | ZAC | 2019 | Hit Song Prediction | Phạm Thị Hồng Anh / Sun* | chưa rõ; baseline | đúng | sol, codebuddy | https://viblo.asia/p/a-baseline-model-for-hit-song-prediction-of-zalo-ai-challenge-2019-m68Z0zpX5kG |
| 120 | ZAC | 2019 | Motorbike Generator | Dark Knight / trungson077 | chưa rõ | chưa kiểm | sol, codebuddy | https://viblo.asia/p/ralsgan-cho-bai-toan-motorbike-generator-trong-cuoc-thi-zalo-challenge-maGK7ObaKj2 |
| 271 | ZAC | 2019 | Vietnamese Wikipedia QA | Team Anh Tú | chưa rõ | chưa kiểm | agy | https://github.com/anhtu293/Vietnamese-Wikipedia-Question-Answering |
| 272 | ZAC | 2019 | Hit Song Prediction | Việt Hoàng | chưa rõ | chưa kiểm | agy | https://github.com/VietHoang1512/Zalo-AI-Challenge-2---Hit-Song-Prediction |
| 9 | ZAC | 2020 | ZAC 2020 – News Summarization | NKT | chưa rõ | chưa kiểm | muse | https://raw.githubusercontent.com/btcnhung1299/zaloai-2020-news-summarization/master/README.md |
| 10 | ZAC | 2020 | ZAC 2020 – Voice Verification | chưa rõ (GitHub: nghiapq77 – Nghia Pham) | 2 | đúng | muse, sol, codebuddy, agy | https://github.com/nghiapq77/voice-verification |
| 11 | ZAC | 2020 | ZAC 2020 – Traffic Sign Detection | chưa rõ (Nguyen Quoc Cuong – quoccuonglqd) | 17 (final leaderboard), Honorable Mention | chưa kiểm | muse | https://quoccuonglqd.github.io//quoccuonguit/about/ |
| 12 | ZAC | 2020 | ZAC 2020 – Traffic Sign Detection | nhóm tác giả paper: Xuan-Ha Nguyen, Thanh-Tung Ngo, Duy-Anh Nguyen (HUST) | chưa rõ (paper, không xác nhận là đội thi) | chưa kiểm | muse | https://jst.vn/index.php/ssad/article/download/134/98/221 |
| 46 | ZAC | 2020 | ZAC 2020 – Voice Verification | hiimmuc | chưa rõ | đúng | muse, agy | https://github.com/hiimmuc/Voice-verification-ZaloAI |
| 53 | ZAC | 2020 | ZAC 2020 – Traffic Sign Detection | buiduchanh | chưa rõ | chưa kiểm | muse, codebuddy, agy | https://github.com/buiduchanh/zalo_traffic_detection |
| 121 | ZAC | 2020 | News Summarization | NKT | á quân | chưa kiểm | sol, codebuddy, agy | https://github.com/btcnhung1299/zaloai-2020-news-summarization |
| 122 | ZAC | 2020 | Voice Verification | bml1g12 | chưa rõ | đúng | sol | https://github.com/bml1g12/zalo-2020-challenge-voice-verification |
| 123 | ZAC | 2020 | Traffic Sign Detection | ptran1203 | chưa rõ | chưa kiểm | sol, codebuddy, agy | https://github.com/ptran1203/traffic_sign_detection |
| 208 | ZAC | 2020 | Traffic Sign Detection | ngonhi | chưa rõ | chưa kiểm | codebuddy, agy | https://github.com/ngonhi/TrafficSignDetection |
| 224 | ZAC | 2020 | Traffic Sign Detection | hoanshiro | chưa rõ | chưa kiểm | codebuddy | https://github.com/hoanshiro/TrafficSignDetection |
| 273 | ZAC | 2020 | Traffic Sign Detection | Secret350 | chưa rõ | chưa kiểm | agy | https://github.com/Secret350/Real-time-Traffic-Signs-Detection |
| 13 | ZAC | 2021 | ZAC 2021 – 5K Compliance | NTBN (Nguyễn Nhật Hoàng) | 1 | chưa kiểm | muse | https://github.com/nhathoang0110/5K-Compliance |
| 14 | ZAC | 2021 | ZAC 2021 – Hum to Song | Wano (Võ Văn Phúc, Nguyễn Văn Thiều, Lâm Bá Thịnh) | 1 | đúng | muse, sol, codebuddy, agy | https://github.com/vovanphuc/hum2song |
| 15 | ZAC | 2021 | ZAC 2021 – Hum to Song | Bao Loc Pham et al. (FPT University) - phân tích lại giải pháp Wano | 1 - phân tích giải pháp quán quân Wano | đúng | muse | https://arxiv.org/html/2410.20352v1 |
| 16 | ZAC | 2021 | ZAC 2021 – Legal Text Retrieval | chưa rõ (contributors: Dzung Le, Hong Nguyen) | chưa rõ | chưa kiểm | muse, sol, codebuddy, agy | https://github.com/CuongNN218/zalo_ltr_2021 |
| 17 | ZAC | 2021 | ZAC 2021 – Legal Text Retrieval | chưa rõ | chưa rõ | chưa kiểm | muse, sol, codebuddy, agy | https://github.com/hieudx149/ZaloAI2021_LTR |
| 41 | ZAC | 2021 | ZAC 2021 – Legal Text Retrieval | nhonhoccode | chưa rõ | chưa kiểm | muse | https://github.com/nhonhoccode/vn-legal-rag-zalo-2021 |
| 42 | ZAC | 2021 | ZAC 2021 – Legal Text Retrieval | NickyMinhNhat | chưa rõ | chưa kiểm | muse | https://github.com/NickyMinhNhat/NLP_ViLeTeRetrieval |
| 124 | ZAC | 2021 | Legal Text Retrieval | phuongnm94 | chưa rõ | chưa kiểm | sol | https://github.com/phuongnm94/legal_text_retrieval |
| 125 | ZAC | 2021 | 5K Compliance | baontn | chưa rõ | chưa kiểm | sol | https://github.com/baontn/Zalo-AI-Challenge |
| 204 | ZAC | 2021 | 5K Compliance | NTBN / Nguyễn Nhật Hoàng | 1 | chưa kiểm | sol | https://vtv.vn/cong-nghe/vo-dich-dau-truong-zalo-ai-challenge-2021-voi-bai-toan-5k-phong-chong-covid-19-20211224191251028.htm |
| 209 | ZAC | 2021 | Legal Text Retrieval | anonymousz97 | chưa rõ | chưa kiểm | codebuddy, agy | https://github.com/anonymousz97/colbertZaloAI |
| 210 | ZAC | 2021 | Hum to Song | hungcn | chưa rõ | mẹo đã sửa | codebuddy, agy | https://github.com/hungcn/zalo_hum2song |
| 18 | ZAC | 2022 | ZAC 2022 – Lyric Alignment | Lightning (littlebeanhp) | chưa rõ | chưa kiểm | muse, codebuddy, agy | https://github.com/littlebeanhp/ZAC2022-LightningConformer |
| 19 | ZAC | 2022 | ZAC 2022 – E2E Question Answering | chưa rõ (anhtunguyen98) | chưa rõ | chưa kiểm | muse | https://github.com/anhtunguyen98/zac2022-e2e-qa |
| 20 | ZAC | 2022 | ZAC 2022 – Lyric Alignment | chưa rõ (nguyenvulebinh) | chưa rõ | đúng | muse, codebuddy, agy | https://github.com/nguyenvulebinh/lyric-alignment |
| 21 | ZAC | 2022 | ZAC 2022 – Lyric Alignment | Hung Ngoc Phat (hiraki) | Hạng 7 private leaderboard | đúng | muse, sol, codebuddy | http://blog.ngocphat.org/posts/202201-zaloai-lyrics-alignment/ |
| 22 | ZAC | 2022 | ZAC 2022 – E2E Question Answering | Nhat M. Hoang (nhathoang2002) | Top 10% trong 110 đội | chưa kiểm | muse | https://nhathoang2002.github.io/uploads/resume.pdf |
| 23 | ZAC | 2022 | ZAC 2022 – E2E Question Answering | Bùi Chi Minh (buiminhptit, Viettel) | Top 3/103 và giải Impressive Solution | chưa kiểm | muse | https://raw.githubusercontent.com/buiminhptit/buiminhptit.github.io/master/cv.pdf |
| 24 | ZAC | 2022 | ZAC 2022 – Liveness Detection | chưa rõ (tác giả bài báo: Thai, Bui, Vu, Nguyen, Huynh, Hoang) | Giải nhì trong 250+ đội | chưa kiểm | muse | https://dl.acm.org/doi/10.1145/3628797.3628948 |
| 25 | ZAC | 2022 | ZAC 2022 – Liveness Detection | VTCC-uTVM | chưa rõ | chưa kiểm | muse, sol, codebuddy, agy | https://github.com/VTCC-uTVM/Zalo-AI-Challenge-2022-Liveness-Detection |
| 36 | ZAC | 2022 | ZAC 2022 – E2E Question Answering | Telegram (Vũ Duy Khánh, Nguyễn Quán Anh Minh, Nguyễn Tuấn Khôi) | giải nhất | chưa kiểm | muse, sol, codebuddy, agy | https://github.com/Telegram-Zalo/zac2022-e2e-qa |
| 37 | ZAC | 2022 | ZAC 2022 – Liveness Detection | hungk64it1x (chưa xác minh là Cool Water) | giải nhất (theo mô tả repo, chưa xác minh đội) | chưa kiểm | muse, sol, codebuddy, agy | https://github.com/hungk64it1x/zac-2022 |
| 38 | ZAC | 2022 | ZAC 2022 – Lyric Alignment | Telegram-Zalo (org) | chưa rõ | đúng | muse, sol, codebuddy, agy | https://github.com/Telegram-Zalo/zac2022-lyric-alignment |
| 39 | ZAC | 2022 | ZAC 2022 – Lyric Alignment | VTS-HTML (theo README) | top 3 private test (theo README) | đúng | muse, sol, codebuddy, agy | https://github.com/vieduy/zac2022-lyrics-alignment |
| 40 | ZAC | 2022 | ZAC 2022 – Lyric Alignment | nhóm Võ Nguyên Khôi (vnk8071) | top 9 private test (theo README) | đúng | muse, sol, codebuddy, agy | https://github.com/vnk8071/ZAIC2022-Lyric-Alignment |
| 126 | ZAC | 2022 | Liveness Detection | hllj | 2 | chưa kiểm | sol, codebuddy, agy | https://github.com/hllj/ZaloAIChallenge-2022 |
| 127 | ZAC | 2022 | Liveness Detection | nhtlongcs | chưa rõ; baseline | chưa kiểm | sol | https://github.com/nhtlongcs/liveness-detection |
| 128 | ZAC | 2022 | Lyrics Alignment | Boonichi | chưa rõ | đúng | sol, agy | https://github.com/Boonichi/ZaloLyricAlignment |
| 211 | ZAC | 2022 | Liveness Detection | notnitsuj | chưa rõ | chưa kiểm | codebuddy | https://github.com/notnitsuj/LivenessDetectionBaseline |
| 212 | ZAC | 2022 | Liveness Detection | gallegi | chưa rõ | chưa kiểm | codebuddy | https://github.com/gallegi/Zalo22LivenessDetection |
| 213 | ZAC | 2022 | Liveness Detection | HaUI | chưa rõ | chưa kiểm | codebuddy | https://github.com/DoManhQuang/liveness-detection |
| 214 | ZAC | 2022 | Liveness Detection | chien1706 | chưa rõ | chưa kiểm | codebuddy | https://github.com/chien1706/Zalo_AI_face_liveness |
| 215 | ZAC | 2022 | Lyrics Alignment | TinTran2704 | chưa rõ | không mở được khi kiểm | codebuddy | https://github.com/TinTran2704/ZaloAI_LyricAlignment |
| 216 | ZAC | 2022 | Lyrics Alignment | gallegi | chưa rõ | không mở được khi kiểm | codebuddy | https://github.com/gallegi/Zalo22LyricAlignment |
| 217 | ZAC | 2022 | E2E Question Answering | duydvu | top 6 | chưa kiểm | codebuddy, agy | https://github.com/duydvu/zalo-ai-2022 |
| 274 | ZAC | 2022 | E2E Question Answering | PenguinsResearch | chưa rõ | chưa kiểm | agy | https://github.com/PenguinsResearch/zac2022-e2e-qa |
| 26 | ZAC | 2023 | ZAC 2023 – Elementary Maths Solving | NguyenLe | Quán quân (giải nhất) | chưa kiểm | muse | https://thuonghieuxanh.vn/van-de-hom-nay/du-hoc-sinh-nhat-chinh-phuc-ngoi-vi-cao-nhat-zalo-ai-challenge-2023.html |
| 27 | ZAC | 2023 | ZAC 2023 – Elementary Maths Solving | NguyenLe | Quán quân (giải nhất) | chưa kiểm | muse | https://www.springerprofessional.de/en/vietnamese-elementary-math-reasoning-using-large-language-model-/27144262 |
| 28 | ZAC | 2023 | ZAC 2023 – Elementary Maths Solving | 4F | Á quân (giải nhì) | chưa kiểm | muse | https://baomoi.com/zalo-ai-summit-2023-huong-di-cho-mo-hinh-ngon-ngu-lon-tieng-viet-c47825158.epi |
| 29 | ZAC | 2023 | ZAC 2023 – Elementary Maths Solving | GigaChat | chưa rõ | chưa kiểm | muse, sol, codebuddy, agy | https://github.com/Reasoning-Lab/Elementary-Math-Solving-Zalo-AI-2023 |
| 47 | ZAC | 2023 | ZAC 2023 – Elementary Maths Solving | duongkstn | top-5 private leaderboard (theo README) | chưa kiểm | muse, sol, codebuddy, agy | https://github.com/duongkstn/LLM-elementary-maths-solving-pipeline |
| 48 | ZAC | 2023 | ZAC 2023 – Advertising Banner Generation | T-sharp | giải nhất public và private (theo README) | chưa kiểm | muse, agy | https://github.com/thucth-qt/Viffusion-ZAC2023 |
| 49 | ZAC | 2023 | ZAC 2023 – Elementary Maths Solving | dinhquy-nguyen-1704 | chưa rõ (baseline) | chưa kiểm | muse, codebuddy, agy | https://github.com/dinhquy-nguyen-1704/ZaloAI2023-Elementary-Math-Solving |
| 129 | ZAC | 2023 | Background Music Generation | vtnhan1309 | chưa rõ | chưa kiểm | sol | https://github.com/vtnhan1309/background-music-generation |
| 130 | ZAC | 2023 | Background Music Generation | vnk8071 | chưa rõ | chưa kiểm | sol | https://github.com/vnk8071/background-music-generation |
| 131 | ZAC | 2023 | Advertising Banner Generation | T-Sharp | 1 | chưa kiểm | sol | https://tech.zingnews.vn/chan-dung-cac-nha-vo-dich-zalo-ai-challenge-2023-post1451161.html |
| 132 | ZAC | 2023 | Advertising Banner Generation | TrNgTinh | top 5 private theo README | chưa kiểm | sol, agy | https://github.com/TrNgTinh/ZaloAI_2023 |
| 218 | ZAC | 2023 | Elementary Math Solving | phitrann | chưa rõ | chưa kiểm | codebuddy | https://github.com/phitrann/zalo-elementary-maths-solving |
| 219 | ZAC | 2023 | Advertising Banner Generation | trinhxuankhai | chưa rõ | chưa kiểm | codebuddy, agy | https://github.com/trinhxuankhai/ZaloAI2023 |
| 275 | ZAC | 2023 | Elementary Maths Solving | Team NguyenLe (Lê Nguyên Khang) | 1 | chưa kiểm | agy | https://znews.vn/chan-dung-quan-quan-zalo-ai-challenge-2023-post1452814.html |
| 276 | ZAC | 2023 | Background Music Generation | Team Berlin | 1 | không mở được khi kiểm | agy | https://tinhte.vn/thread/zalo-ai-challenge-2023-vinh-danh-cac-quan-quan.3752109/ |
| 277 | ZAC | 2023 | Advertising Banner Generation | Team T-Sharp (Nguyễn Hữu Thắng, Trần Hậu Tuấn) | 1 | chưa kiểm | agy | https://cafef.vn/chan-dung-cac-nha-vo-dich-zalo-ai-challenge-2023-18824010413574316.chn |
| 30 | ZAC | 2025 | ZAC 2025 – AeroEyes | AIO_404 | Hạng 72/1600 (public) | chưa kiểm | muse | https://github.com/KangaOnGit/Real-Time-Small-Object-Detection-on-Moving-Drone-for-Search-and-Rescue |
| 31 | ZAC | 2025 | ZAC 2025 – AeroEyes | chưa rõ (DLUS) | chưa rõ | chưa kiểm | muse, codebuddy | https://github.com/PrORain-HCMUS/Zalo-AI-DLUS |
| 32 | ZAC | 2025 | ZAC 2025 – AeroEyes | chưa rõ (nanh2303) | chưa rõ | chưa kiểm | muse | https://github.com/nanh2303/zaic2025-namanh-aeroeyes |
| 33 | ZAC | 2025 | ZAC 2025 – AeroEyes | chưa rõ (hanguyenai) | chưa rõ | chưa kiểm | muse, codebuddy, agy | https://github.com/hanguyenai/aeroeyes-drones-zaloai |
| 34 | ZAC | 2025 | ZAC 2025 – RoadBuddy | chưa rõ (TruongDuy2607) | chưa rõ | chưa kiểm | muse, codebuddy | https://github.com/TruongDuy2607/Zalo-AI25 |
| 35 | ZAC | 2025 | ZAC 2025 – AeroEyes | chưa rõ (dinhgia2106) | chưa rõ | chưa kiểm | muse | https://github.com/dinhgia2106/AeroEyes |
| 43 | ZAC | 2025 | ZAC 2025 – AeroEyes | MinLee0210 | chưa rõ | chưa kiểm | muse | https://github.com/MinLee0210/ZAIC2025_AeroEyes |
| 44 | ZAC | 2025 | ZAC 2025 – AeroEyes | CVWeAre | chưa rõ | chưa kiểm | muse | https://github.com/TheMetaSetter/cvweare_zaic2025 |
| 50 | ZAC | 2025 | ZAC 2025 – RoadBuddy | HungNguyenDev1511 | chưa rõ | chưa kiểm | muse, codebuddy | https://github.com/HungNguyenDev1511/Zalo-AI-2025 |
| 51 | ZAC | 2025 | ZAC 2025 – RoadBuddy | nianverse | chưa rõ | chưa kiểm | muse | https://github.com/nianverse/zaic-2025 |
| 133 | ZAC | 2025 | AeroEyes | nambincoi | top 75 vòng qualification theo README | chưa kiểm | sol | https://github.com/nambincoi/ZaloAI |
| 134 | ZAC | 2025 | AeroEyes | ThunderRed1578 và cộng sự | chưa rõ; bản mô tả ngày 03/01/2026 | chưa kiểm | sol | https://github.com/ThunderRed1578/AEROEYES-FINDING-AND-RESCUING-WITH-AI-POWERED-DRONES |
| 135 | ZAC | 2025 | RoadBuddy | 0Nguyen0Cong0Tuan0 | chưa rõ | chưa kiểm | sol, codebuddy, agy | https://github.com/0Nguyen0Cong0Tuan0/road-buddy |
| 220 | ZAC | 2025 | AeroEyes - Drone Rescue | IOE Innovation Team | top 10 | chưa kiểm | codebuddy | https://github.com/khanhlinh1111/drone_rescue_ai |
| 221 | ZAC | 2025 | AeroEyes - Drone Rescue | QuocHuyy | chưa rõ | chưa kiểm | codebuddy | https://github.com/QuocHuyy/aeroeyes-zalo-ai-2025 |
| 222 | ZAC | 2025 | RoadBuddy | thainv299 | chưa rõ | chưa kiểm | codebuddy, agy | https://github.com/thainv299/Zalo-AI-Challenge-2025 |
| 223 | ZAC | 2025 | RoadBuddy | phamthaihoangtung | chưa rõ | chưa kiểm | codebuddy | https://github.com/phamthaihoangtung/RoadBuddyZaloAIChallenge2025 |
| 281 | ZAC | 2025 | RoadBuddy | Tharuka Sandaruwan | chưa rõ | sai nguồn (loại) | agy | https://github.com/Tharuka-Sandaruwan/RoadBuddy |
| 282 | ZAC | 2025 | AeroEyes | Team AIO_C3A (UIT & HCMUS) | 1 | chưa kiểm | agy | https://www.uit.edu.vn/bai-viet/sinh-vien-uit-vo-dich-zalo-ai-challenge-2025 |
| 283 | ZAC | 2025 | RoadBuddy | Team CtelAI (CMC Telecom) | 1 | chưa kiểm | agy | https://vietnamnet.vn/zalo-ai-challenge-2025-ky-su-tre-cmc-telecom-gianh-quan-quan-roadbuddy-2474907.html |
