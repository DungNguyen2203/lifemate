# 03 — Evidence Planner v1

**Trạng thái: thiết kế đề xuất, chưa triển khai.** Chọn hướng3, nhưng giới hạn phiên bản đầu vào xử lý dependency, evidence binding và goal coverage. Không xây general-purpose agent framework. Hợp đồng bên ngoài vẫn `next_call(Request, tools, observations) -> ToolCall | None`; thêm cấu trúc nội bộ không cần sửa `contracts.py`.

## 1. Hợp đồng từng bước

| Bước | Input được phép | Output | Chủ thể |
|---|---|---|---|
| Nhận yêu cầu | Transcript ASR hiện tại/history, context, history calls/results, schemas app được cài | `Request` như baseline | Code hiện có |
| Lập danh mục evidence | Request + **observations thật** có executed flag | EvidenceStore có source/path/type/domain, không có gold | Python |
| Diễn giải ý định | Request, catalog, evidence, ledger mục tiêu | Một `PlanPatch` ngắn + action candidate hoặc finish | Cùng Qwen3.5-4B |
| Resolve | Candidate dùng reference/expression, evidence store | `ToolCall` args cụ thể; hoặc lỗi nội bộ có lý do | Python thuần, không SDK call |
| Kiểm | Schema, nguồn ID, phép tính, dependency, duplicate status | Dispatch / một feedback sửa / partial failure | Python + decision model ở lần sửa nếu còn budget |
| Execute | Một ToolCall đã resolve | SDK result/log; append Observation | `agent.run_sample` + SDK duy nhất |
| Update | Observation mới, kế hoạch đang có | Xác nhận tiến độ, invalidation facts cần thiết | Python; model chọn bước tiếp |
| End | Mọi goal có kết cục có căn cứ, hoặc ask/OOS/timeout | None khi finish hợp lệ; lỗi/partial khi chưa xong | Planner + worker hiện có |

Không nhận sample label, gold transcript, reference hash, future tool result, embedding lookup theo sample ID, hay trường từ `*_environment/`. Sample ID chỉ dùng phân biệt session/log, không là feature quyết định.

## 2. State nhỏ, phân biệt dự kiến với đã xảy ra

```text
PlanState(version=1)
  goals: Goal[id, user_span, intent, dependencies, predicate?, status]
  bindings: slot -> EvidenceRef | LiteralRef | DerivedExpr
  proposed_next: candidate hoặc finish_reason
  observation_cursor: số observation đã xử lý

Goal.status: pending | ready | satisfied | skipped_false | blocked_missing
EvidenceRef: source, turn_or_step, json_pointer, expected_type, domain?
LiteralRef: source=current_user|history_user, start, end, normalized_type?
DerivedExpr: op, operands[refs], unit?, timezone?
ExecutionJournal: tool, args, executed, ok, done, result_ref  (chỉ từ runtime)
```

`PlanPatch` chỉ đề xuất goal/intent/binding. Model **không có quyền tự ghi satisfied, tạo observation hay sửa ExecutionJournal**. `satisfied` chỉ được xác nhận sau hành động thành công gắn với goal; read goal sau result hợp lệ; false branch chỉ khi predicate có bằng chứng false. `done:false` không xác nhận hoàn tất dù `ok:true`. `executed:false` có thể là local feedback/cache; phải đọc lý do và nguồn, không biến nó thành SDK result mới.

Phạm vi phiên bản đầu: số goal tối đa8, tối đa16 binding tham chiếu cần dùng, không nhét toàn bộ result vào state; giữ full result thật ngoài ledger. Trần này là **guard chống output phình**, không cắt âm thầm yêu cầu nhiều ý: vượt trần ghi `plan_capacity` và đánh dấu thử nghiệm thất bại/partial. Nếu P0 cho thấy nhiều gold hợp lệ vượt trần, đổi trước pilot theo số đo. Không chạy adaptive inference bằng nhãn/số thứ tự mẫu.

## 3. Giao thức sinh và training parity

Một generation sinh:

```text
<plan>{"v":1,"goal":"g1","bind":{"target":{"obs":0,"path":"/items/1/id"}},"pending":["g2"]}</plan>
<tool_call>{"name":"catalog_tool_name","arguments":{"target_id":{"$ref":"target"}}}</tool_call>
```

Đây là **giao thức nội bộ đề xuất**, không phải format gửi SDK. `plan_codec` parse và loại `<plan>`, `plan_values` resolve `$ref`; chỉ ToolCall chứa JSON giá trị thật mới qua boundary runtime. Tool metadata chính thức không bị thay bằng tool ảo `planner.plan` hay `calculator`. Tránh để decoder native hiểu object `$ref` là tham số thực.

Trong ablation **advisory**, vẫn bắt buộc parse, resolve ref tồn tại và kiểm schema để tạo được ToolCall thật; không bao giờ “advisory” đối với future ref hoặc dữ liệu bịa. E2 chỉ bật thêm kiểm dependency/predicate/commit so với cấu hình tối thiểu đó. E3 so toàn kiến trúc với call-only mới đo hiệu quả chung của protocol/binding; không tuyên bố E2 tách được riêng lợi ích resolver.

Lần đầu có goal summary; bước sau chỉ delta, không in lại toàn bộ kế hoạch. **Giữ tổng max_new_tokens448** trong pilot: mục tiêu `<plan>` ≤160 token bước0 và ≤96 token bước sau, phần còn lại cho tool call. Đây là budget thiết kế cần tokenize đo, chưa phải throughput. Không đồng thời sinh free-form CoT dài và plan. So với think0 baseline, token overhead và số lần sinh phải báo riêng. Nếu schema/args cần hơn budget, tính là failure có thể quan sát, không cắt JSON rồi cố dispatch.

Tạo prompt experimental `evidence_v1`, không sửa bytes của v3. Training dùng đúng serializer/tokenizer/prompt version inference. Tham số LoRA lấy từ manifest baseline P0, chưa tự chọn rank32/16 giữa tài liệu mâu thuẫn. Loss ban đầu CE trên assistant plan+action hợp lệ, mask user/observation. Tách loss plan/action để kiểm plan chiếm gradient. KD trên student states chỉ thêm sau khi CE slice thắng; không mặc định dùng logits call-only cho protocol mới có token prefix khác.

**Đối chứng quan trọng:** teacher/data giống nhau, một model học plan+call, một model học call-only; cùng tổng updates và số mẫu thật. Nếu chỉ model nhận nhiều dữ liệu hơn thắng, chưa chứng minh kiến trúc có giá trị.

## 4. Provenance, số học và sự mơ hồ

### ID và entity

EvidenceStore lưu ID cùng record/domain/json-pointer, kể cả ID từ history có thật. Resolver xác minh path tồn tại, type đúng và nguồn có trước bước hiện tại. Nguồn user cung cấp trực tiếp được giữ riêng; không bắt mọi ID phải có read nếu schema và ngữ cảnh cho phép user/history cung cấp. `x-ref`/description hỗ trợ xác định domain; khi schema thiếu hoặc mơ hồ, đánh dấu unknown, không tự đoán hardcoded “mọi field program là ID”.

Model vẫn phải chọn record đúng theo nghĩa. Có evidence chỉ chứng minh giá trị tồn tại, **không chứng minh người dùng muốn chọn nó**. Vì vậy evidence-valid rate chỉ là metric phụ. Mẫu nhiều record dùng positive/negative description pairs; không dùng luật N>1⇒ask, không lấy record đầu làm default.

### Phép tính

Allowlist phiên bản đầu: `add`, `subtract`, `min`, `max`, `compare`, `and`, `or`, `not`, datetime+/-duration; Decimal cho tiền, timezone-aware datetime từ `context.current_time`. Mỗi operand là ref/literal có nguồn. Không `eval`, không code do model sinh, không gọi tool để “thử”. Parsing “nửa triệu”, “trước 15phút” phải trả cả span và đơn vị; trường hợp không hỗ trợ trả unknown, không biến thành0.

Một biểu thức đúng số học nhưng lấy sai operand vẫn sai: cần ablation **oracle expression diagnosis**, sau đó đo end-to-end. Không thay lời gọi tool mà người dùng yêu cầu trực tiếp bằng phép tính nội bộ; không tạo giả tool log cho phép tính. Các lựa chọn arg optional/free-text giữ semantics và chỉ thêm field được yêu cầu/required; giữ snaps baseline ở đối chứng và đo interaction riêng trước khi bỏ chúng.

### Hỏi thiếu / lookup / không hành động

Model chọn giữa read, write, ask và finish từ schema + mô tả tình huống. Lookup chỉ khi có khả năng lấy dữ liệu cần thiết từ nguồn được cài và chưa có nguồn hợp lệ. Không dùng “lookup trước mọi ask” như luật cứng. Hỏi đúng tool đích và tên field; ask thành công là kết thúc sample theo contract, không giả lập câu trả lời user.

Goal phụ độc lập đủ thông tin có thể xử lý trước ask nếu ý định/thứ tự cho phép; phải học từ train và kiểm trọn ledger, không tối đa số action. Với hủy lệnh, cảm ơn, app không cài, điều kiện false, không cố gọi tool để tăng coverage.

## 5. Những check nào được chặn cứng

| Check | Hành vi ban đầu | Rủi ro và cách kiểm |
|---|---|---|
| JSON/schema/path/type không hợp lệ | Không dispatch, tối đa1 lần sửa có budget | Parse/range failure có counter; thiếu source không được bịa |
| Ref trỏ future/nonexistent observation | Không dispatch | Đây là vi phạm chứng cứ xác định được |
| Predicate explicit đã tính false | Không dispatch write phụ thuộc predicate | Predicate phải có nguồn user và operands hợp lệ; parse semantic sai vẫn có thể false-veto |
| Duplicate write cùng goal đã done | Feedback; hard-block chỉ trường hợp đã chứng minh cùng mục đích | Người dùng có thể yêu cầu2write giống nhau; không chỉ so JSON |
| “Có vẻ thiếu goal”, ambiguity, diễn giải amount/date | **Advisory** trước khi có validation | Cần dữ liệu và false-veto audit; tránh lặp thất bại grounded guard của đội khác |
| Finish còn pending | Một lần yêu cầu giải thích/hoàn tất nếu còn budget | Nếu không giải được, trả partial error có lý do, không gọi None rồi báo completed |

Không nới guard nhiều lần vô hạn. Trong pilot ghi cả accepted, proposed-but-blocked và reason; chỉ actual calls của SDK vào submission. Đo các case gold-valid bị block trên **train prefixes**, và kiểm false-veto thật trong closed-loop eval; train prefix pass không đủ kết luận an toàn.

## 6. Vòng lặp (pseudocode, không phải lệnh có sẵn)

```python
# Model/planner bên worker; agent và SDK vẫn ở parent.
# begin_sample được gọi một lần; không reset SDK khi lỗi.
def next_call(request, tools, observations):
    assert_same_sample_or_start_fresh_planner_state(request.sample_id)
    store.ingest_permitted_request(request)             # no labels
    journal.ingest_new_actual_observations(observations)
    store.update_from_observations(observations)        # done/ok/executed riêng
    state.reconcile(journal)                           # model không tự xác nhận write

    if deadline_cannot_fit_next_generation():
        raise PlannerBudgetError("pending", state.pending_ids())

    for attempt in range(2):                           # 1 generation + tối đa1 repair
        output = model.generate(
            serialize(request, tools, observations, state, store, feedback),
            max_new_tokens=448)
        patch, proposal = decode_envelope(output)
        validate_patch_sources_and_capacity(patch)
        state.apply_proposal(patch)

        if proposal.is_finish:
            if justified_finish(state, journal, proposal.reason):
                return None
            feedback = "pending goals require a supported disposition"
        else:
            call = resolve_refs_and_allowlisted_exprs(proposal, store)
            verdict = check_schema_provenance_dependencies(call, state, tools)
            if verdict.dispatch:
                record_proposal(call, state.goal_id)   # no fake observation
                return call                          # exactly one call
            feedback = verdict.reason
        if attempt == 1 or not enough_time_for_repair():
            raise PlannerDecisionError(feedback)       # parent retains SDK log/hash

# Existing parent loop: validate -> env.call -> Observation -> next_call.
# SDK calls are sequential; successful ask stops; timeout leaves genuine partial.
```

Không còn queue mù qua bước có dependency: phiên bản đầu trả một call/generation. Nếu chi phí tail quá cao, fallback về baseline cho **toàn run sau khi đánh giá**, không tự chuyển checkpoint giữa sample đã có write. Tối ưu batch các read độc lập chỉ là thí nghiệm về sau, không thuộc critical path.

**Budget bridge cần triển khai, chưa có sẵn:** `ModelWorker.call` hiện biết deadline ở parent, nhưng `_serve` chưa truyền remaining time vào planner. P2.2 thêm metadata private cho RPC, từ đó cài callback budget trước `next_call`; trừ cả thời gian transport/generation trong worker. Không sửa `Request.context` hoặc `contracts.py`, không tính lại30s từ lúc planner bắt đầu vì ASR đã dùng một phần thời gian. Parent hard timeout vẫn là nguồn quyết định cuối cùng. Các hàm budget trong pseudocode chỉ tồn tại sau task này; trước đó chỉ có parent timeout/soft reserve hiện hữu.

## 7. Ví dụ giả lập nhiều bước

Đây là **fixture minh họa**, tên tool/schema/result do tài liệu đặt, không tuyên bố là catalog BTC hay dữ liệu thật.

User: “Tìm cuốn *Dế Mèn* ở thư viện. Nếu còn bản mượn thì giữ cho tôi và nhắc 15 phút trước giờ thư viện đóng cửa hôm nay. Nếu hết thì thôi, đừng giữ và đừng nhắc.” Context có ngày/timezone. Tool giả lập: `library.search(title)`, `library.reserve(book_id)`, `library.hours(date)`, `reminder.create(time,text)`.

| Bước | Evidence có sẵn | Quyết định | Ledger sau kết quả |
|---|---|---|---|
| 0 | User span tên sách + điều kiện còn bản | Goal g1 search; g2 reserve phụ thuộc available>0; g3 reminder phụ thuộc g2 thành công và hours | Chưa mark goal nào hoàn tất |
| 1 | Search trả book `b7`, available2 | Bind id từ `/items/0/id`; predicate2>0 true; gọi reserve(b7) | Search satisfied; reserve pending đến khi result về |
| 2 | Reserve trả ok:true,done:true | Mark g2 satisfied; gọi hours(today) vì giờ đóng chưa có nguồn | Chưa đoán giờ18:00 |
| 3 | Hours trả closes_at17:30+07 | Tính17:30−15min=17:15, lưu refs nguồn; gọi reminder17:15 | Sau resultdone:true mới mark g3 |
| 4 | Journal đủ goal | finish | SDK chỉ ghi4 call thực (search,reserve,hours,reminder) |

Fixture đối xứng bắt buộc: available0 ⇒ dừng sau search;2 record đều phù hợp ⇒ hỏi đúng field nếu không phân biệt; reserve `done:false` ⇒ không tự nhắc rằng đã giữ; giờ đóng đã có history hợp lệ ⇒ không read lại chỉ để “cho chắc”; user sửa “thôi đừng nhắc” ⇒ cập nhật goal bằng span mới. Cùng một fixture run không thử nhánh còn lại bằng reset môi trường.

## 8. Module và biên thay đổi

| File dự kiến | Vai trò / có mới không |
|---|---|
| `src/lifemate/evidence.py` | Mới: evidence refs, paths, typed store từ allowed input |
| `src/lifemate/plan_values.py` | Mới: resolver, phép tính giới hạn; không SDK access |
| `src/lifemate/plan_codec.py` | Mới: parse envelope/patch, giới hạn kích thước |
| `src/lifemate/evidence_planner.py` | Mới: triển khai Planner, state transition, một call/bước |
| `src/lifemate/context_builder.py` | Thêm version experimental; giữ v3 nguyên |
| Module factory đang tạo OfflinePlanner | Thêm feature flag mặc địnhoff; xác định caller bằng rg trước sửa |
| `src/lifemate/worker.py` | Metadata remaining-budget private, giữ parent hard deadline; tests fake clock và worker restart |
| `training/plan_records.py` | Mới: prefix-only annotation builder và lọc provenance |
| `training/train_planner.py`, `training/opd_records.py` | Tái sử dụng sau parity audit; không sửa semantics KD âm thầm |
| `training/audit_plan.py`, `training/compare_plan.py` | Mới: CPU diagnosis/ablation aggregates, tách khỏi evaluator |
| `tests/test_evidence*.py`, `tests/test_plan*.py` | TDD từng lát, false-veto/partial/no replay/no reset |
| `configs/experiments/evidence_v1.json` | Mới: experiment-only, không đổi config chọn chính |

`contracts.py`, `evaluation.py`, SDK adapter, submission format giữ nguyên trong scope thiết kế này. Nếu integration buộc đổi một trong các hợp đồng đó, mở rộng decision/issue trước. Từng task trong [05](05-phases.md) chỉ chạm2–5 file; không giao cả bảng này cho một task lớn.
