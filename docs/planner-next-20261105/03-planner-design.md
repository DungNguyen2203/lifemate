# 03 — Thiết kế ưu tiên: OPD giữ nguyên, queue OFF là một ablation

Bản sửa theo [08](08-feedback.md), thay thiết kế Evidence Planner trên đường final. **Cập nhật 07/11: cờ queue OFF đã có trên main qua PR360; không triển khai lại.** Run11118 đang được #359 đo; chưa promote. Phạm vi hiện hành ở [11§4](11-current-roadmap.md#4-queue-off-phạm-vi-đã-giao-và-việc-còn-thiếu). Interface bên ngoài vẫn `Planner.next_call(Request, tools, observations) -> ToolCall | None`; SDK, `contracts.py`, evaluator và format submission không đổi.

Trong bộ tài liệu này, “call-only” nghĩa là protocol hiện hành không có structured `<plan>`; vẫn giữ think bước0 budget64 của baseline, không đồng nghĩa tắt reasoning hiện có.

## 1. Cấu hình A/B và điều gì được giữ cố định

| Thành phần | A — đối chứng | B — ứng viên duy nhất |
|---|---|---|
| Weights | OPD7 soup9730, cùng hash | Chính xác cùng weights |
| ASR | PhoWhisper-large7244; beam cuối5/history1 | Như A |
| Prompt/template/output | v3, think bước0 budget64; XML tool-call hiện có | Như A, không có `<plan>` |
| Decode | bf16, greedy, max_new_tokens448, retries1 | Như A |
| Snaps/rails/cache/budget | Config public9731 đã kiểm, timeout hiện hành | Như A |
| Nhiều tool call trong một generation | Queue tuần tự khi điều kiện hiện hành cho phép | Trả call đầu; bỏ các call chưa thực thi, sinh lại sau observation |
| Train/KD | Không chạy lại | Không chạy lại |

Đọc code main27aa9b5: [planner.py](https://github.com/DungNguyen2203/lifemate/blob/27aa9b5/src/lifemate/planner.py#L58) dùng queue khi call trước `executed=true`, `ok=true`, `done` không false và key khớp sample/số observation/tên tool. Nó chưa kiểm call sau có phụ thuộc giá trị observation mới hay không. **Đây là cơ chế có khả năng gây lỗi, chưa phải bằng chứng queue đang làm giảm điểm.**

`output_contract.queue` trong config public là **chuỗi mô tả**, không phải công tắc thực thi. Không thể sửa chuỗi đó rồi tuyên bố đã tắt queue. Cờ thật đã có ởmain 92b7304: `queue_turns: bool = True`, đi qua `planner_options` tới constructor; launcher nhận `QUEUE=0`. Default vẫn ON. SFT/OPD huấn luyện target một call + end token sau observations thật; OFF gần cấu trúc train hơn queue tail. Tuy nhiên điều đó chưa cho biết tần suất multi-call, quality hoặc tail latency; không kết luận OFF chắc tốt hơn.

## 2. Ngữ nghĩa bắt buộc của queue OFF

1. Giữ toàn bộ decode và `_checked` của cả generation **trước** khi chọn call đầu, như A. Nếu tail chứa tool không hợp lệ, retry vẫn xảy ra như hiện tại. Chỉ kiểm call đầu sẽ trộn thêm một thay đổi vào thí nghiệm.
2. Nếu generation hợp lệ có N call: trả call0, xóa N−1 call còn lại khỏi queue thực thi. Những call bị bỏ chưa chạy, không được xuất hiện trong history/observations/SDK log.
3. Lần `next_call` sau dựng messages từ request và observation thật mới nhất rồi generate. Không thêm kế hoạch giả, không replay history, không reset/clone ToolEnv.
4. Không có call vẫn là finish theo decoder hiện tại; ask thành công vẫn kết thúc mẫu qua agent loop. Không thêm guard về ý định hay goal coverage.
5. Retry, lưu rationale bước0, sample-boundary cache reset, read-cache và handling `done:false` giữ nguyên. Không dịch chuyển deadline hay bỏ soft reserve để làm B có vẻ nhanh.
6. Rollback chọn flag ON **từ đầu run**, không đổi chính sách sau một write hay theo sample ID.

Đoạn core đã có trong `planner.py` tại 92b7304 (retry, rationale và key giữ logic hiện hữu):

```python
self._queue = calls if self.queue_turns else calls[:1]
return self._emit(request, observations) if calls else None
```

Không sửa whole-turn validation hoặc retry để cứu ứng viên. Metadata chưa đủ trong journal lịch sử; xem phase C của05 trước khi bổ sung.

## 3. Quan sát đủ để phân biệt lợi ích và chi phí

Recorder hiện ghi decisions/timing nhưng không đủ raw multi-call chunks để kết luận mọi call đến từ queue. Trace cũ thiếu trường phải ghi **unknown**, không suy queue-hit từ “llm_time rất nhỏ”.

Chỉ thêm metadata chẩn đoán: generation index, số call decode, call được emit từ generation hay queue, số tail bị bỏ, observation count, số generation/retry trên mẫu. Nếu token counters backend có sẵn thì dùng; thiếu thì ghi unavailable, không gọi model thêm để đếm. Metadata không sửa model input hay SDK log. Nếu cần qua worker RPC, dùng side-channel nội bộ nhỏ, không đổi `Request`/`Observation` contract.

Các assertions bắt buộc:

- Metadata ON/OFF không làm đổi decisions/log/hash của A trong fixture tất định.
- B nhìn observation mới ở lần generate thứ2; tail cũ không bị execute.
- A vẫn reuse queue khi đúng điều kiện; cache-hit/reject/`done:false`/đổi sample vẫn invalidation đúng.
- Cả generation có tail không hợp lệ vẫn qua retry như A.
- Dừng vì deadline/step-limit giữ partial log/hash thật; counters không biến partial thành completed.

## 4. Biên file và tích hợp dự kiến

| Lát | File hiện có / file dự kiến | Trách nhiệm |
|---|---|---|
| Cờ và hành vi | `src/lifemate/planner.py`, `src/lifemate/models.py`, `tests/test_planner.py`, `tests/test_cli_infer.py` | Flag default ON, truyền option, unit tests bằng fake LLM |
| Metadata | `src/lifemate/planner.py`, `src/lifemate/worker.py`, `src/lifemate/inference.py`, tests tương ứng | Tối đa5 file/task; chia nhỏ nếu caller thực tế rộng hơn |
| Config thử nghiệm | `configs/experiments/opd7_queue_off.json` dự kiến | Sinh từ exact baseline, diff chỉ flag; giữ repo/hash đúng artifact |
| Audit/compare | `training/audit_post_opd.py`, `training/compare_queue.py` dự kiến | CPU local; không phải CLI đã có ở main |
| Eval hiện hữu | `training/compare_runs.py`, runner e2e hiện hành | Dùng lại, không sửa thước đo để vượt gate |

Các tên mới là đề xuất; task phải kiểm inventory trước khi tạo để tránh ghi đè công việc khác. Không sửa config container mặc định cho tới khi có quyết định chọn ứng viên.

## 5. Vì sao không giữ hard semantic veto

“Predicate đã tính false” có thể đúng về số học nhưng predicate/operand lại diễn giải sai ý người dùng. Vì vậy không được hard-block write chỉ vì plan tự sinh nói false. Duplicate goal, ambiguity, thiếu mục tiêu cũng là các phán đoán semantic có thể sai.

Đợt final không thêm những check này. Nghiên cứu sau chỉ cho chúng ghi chẩn đoán/shadow, chưa tác động dispatch; phải đo cả lỗi sửa được và hành động đúng bị chặn. Schema/SDK checks hiện hữu vẫn giữ. Với protocol có ref trong tương lai, path không tồn tại/type sai là lỗi format cần trả lỗi rõ; không lén chuyển thành “không hành động” rồi tính là guard thành công.

## 6. Evidence Planner sau cuộc thi: hai hướng cần so sánh

### R-A — Plan chỉ ở train, inference vẫn call-only: ưu tiên khảo sát trước

Dùng annotation goal/evidence/predicate làm **target của một tác vụ phụ riêng**; tác vụ call-only OPD giữ nguyên bytes prompt, tokenizer, chuỗi token và loss KD. Không nối rationale vào đầu call-only target rồi gọi đó là giữ prefix. Task marker phụ chỉ xuất hiện trong batch phụ; inference dùng prompt call-only như baseline.

[Distilling step-by-step, §3.2](https://aclanthology.org/2023.findings-acl.507.pdf) nghiên cứu rationale như tác vụ phụ và không yêu cầu rationale ở test time. Đây là căn cứ cho giả thuyết, không xác nhận nó cải thiện tool calling tiếng Việt hay tương thích ngay với trainer LifeMate. Gradient tác vụ phụ vẫn có thể làm hỏng OPD: cần kiểm forgetting bằng đối chứng OPD-only cùng ngân sách và call-only runtime thực.

### R-B — Evidence tường minh ở inference: rủi ro cao hơn

State có goal/dependency, ref tới request/history/observation đã có, journal chỉ ghi actual execution; model đề xuất một call sau mỗi observation. Không có gold/future result/hidden state. Expression resolver dùng phép toán allowlist, không `eval`; model vẫn phải chọn đúng entity và ý định.

Nếu thêm `<plan>`, phải tạo rollout/dump teacher **trên đúng prefix mới**, kiểm đủ token IDs/target masks, rồi train bằng OPD tương thích ngay từ pilot có ý nghĩa. CE-only có thể dùng kiểm codec, **không dùng để kết luận ngang/hơn baseline OPD**. Các trần160/96 token của bản cũ bị bỏ khỏi cấu hình đề xuất: chưa có đo nào biện minh. Chỉ chọn token cap sau timing probe và kiểm đủ JSON/args.

Không viết ngay sáu module evidence/codec/resolver/worker/training mới. Chỉ thiết kế một lát lỗi được audit chứng minh trước; nếu R-A giải được thì không trả chi phí inference của R-B.

## 7. Điều kiện mở lại — cần đồng thời, chưa đủ để tự triển khai

- Audit post-OPD xác định headroom ≥3 điểm **trên một sampling frame được báo rõ**, có evidence trước lỗi, không đếm chồng; thiếu representativeness thì không ngoại suy public.
- R-B có protocol pilot hợp lệ đo end-to-end tail max≤28s trên cấu hình định chạy, sau đó vẫn cần qualification hardware BTC. Sinh ép160 token chỉ là cost probe, không chứng minh planner hoạt động. R-A không sinh plan lúc inference nhưng vẫn phải đo runtime/độ dài call mới.
- Có cách bảo toàn OPD từ đầu: R-A giữ prefix tác vụ chính hoặc R-B dump KD mới; chứng minh bằng token/mask hashes, không chỉ số lượng token.
- Có nhân lực/tài nguyên độc lập, không làm chậm OPD/release; decision mới được duyệt.

**Tới10/11 chưa đủ: đóng nhánh nghiên cứu cho kỳ thi.** Đủ trước10/11 cũng chỉ cho phép review lại, không tự đưa hướng3 vào final. [04](04-evaluation.md) quy định đối chứng; [05](05-phases.md) không cấp GPU cho R-A/R-B trong đợt này.
