# 13 — Đầu vào qualification và checkpoint D2, 07/11/2026

**CANDIDATE_SELECTED / FREEZE_INCOMPLETE / RELEASE_NOT_READY; A30_NOT_VERIFIED.**
Incumbent OPD7/ON/ASR7244 vẫn public66.33. Trang này điền đầu vào còn thiếu cho [12](12-release-freeze.md), không thay lộ trình hoặc hạ gate. Tracker [#367](https://github.com/DungNguyen2203/lifemate/issues/367), release [#211](https://github.com/DungNguyen2203/lifemate/issues/211).

## 1. Bốn loại provenance phải giữ riêng

| Loại bằng chứng | Đã có | Giới hạn |
|---|---|---|
| Run9731 nguyên gốc | Journal/config/submission và scheduler receipt; submissionSHA `2d56c576a30e987405d795b4720ee1fe5758f8561be823a31f8f668a23386498` | Không có original repoSHA/whole-tree dirty receipt hoặc dependency lock |
| Source tái dựng | Reference36b06a6 + patch,31file inference +45file SDK tái tạo fingerprint9731 chính xác | Không bao phủ weights, launcher, dependency binaries hoặc toàn repo |
| Quan sát hiện tại | Metadata shared venv;32wheel packaging được copy về local và hash khớp receipt | Không chứng minh các binary này đã được dùng trong9731 |
| Gói release chuẩn bị mới | Source pin8249bef + overlay2config,58dependency version pins cho một profileCUDA128 | Chưa cài/resolve đủ binary closure, chưa model-load/inference/qualification; không tự nhận66.33 |

Tìm kiếm có giới hạn đã kiểm issue249/359/211/363, metadata trực tiếp của `wise_9730/merged`, `public_9731`, source archive305, logs9730/9731 và wheel receipts. Cộng với lượt trước đã tìm audit trong runs, chỉ audit7774 có ASR đúng path; LLM của nó là7274. Không tìm được original source/dependency receipt hay fullhash9730. Source archive305 không có `.git`; logs không ghi freeze/commit/dirty/lock. Provenance clean64 đã thu không chứa weight hash. Không tìm tiếp toàn Datastore, dữ liệu thi hoặc credentials. Không tìm thấy bản OPD7 local sẵn dùng trong các vị trí evidence/model của workspace đã kiểm; không tải weights nhiềuGB.

Nếu receipt gốc không thể phục hồi, đề xuất cho decision[#348](https://github.com/DungNguyen2203/lifemate/issues/348): cho phép **bộ release mới, qualification riêng** với source tái dựng được đối chiếu, source/overlay/version/binary hashes mới, weights đã hash và phép kiểm hardware/harness chính thức. Cần người có thẩm quyền chấp nhận rõ thay thế tiêu chí receipt lịch sử trước khi đóng gate. Hiện **chưa chấp nhận thay thế**, không gọi đây là historical reproduction. Checksum mới của file hiện tại cũng không tự chứng minh weights tại thời điểm9731 nếu thiếu receipt lịch sử.

## 2. Gói source/config/SDK/weights chuẩn bị

[Manifest máy đọc](release-evidence/release-inputs.json) ghi từng file source/config, tokenizer metadata,32wheel checksums, phần weights còn thiếu và nguồn từng lớp evidence. Dữ liệu thô ở ignored `outputs/planner_next/freeze-20261107/`.

- Source mới pin `8249bef8ae126ef82f1e33ccd0a06595b42946f6`. Lấy36file thuộc `src/`, `configs/container/`, Dockerfile, pyproject và README từ Git, thay **chỉ trong archive chuẩn bị** hai config bằng bytes của [release-config](release-config/llm.json). Không đổi checkout/default hoặc config lịch sử.
- Archive local `release-source-8249bef.tar`, SHA256 `64525ea07466e75d5c4d24fdc25049f53403b3af65c023064395125d698e8d6f`. USTAR, tên sắp xếp, uid/gid/mtime0, mode0644; manifest ghi size/hash từng file và hai overlay. Kiểm đọc lại36file khớp bytes. Đây chưa là Docker image; không có weights/SDK/dataset trong archive.
- SDK public digest `dcb41a0c1cc94bbbff9bc56eb875c4464df235e6109d991f1dd80502837998d5`. Khi BTC đổi split/SDK cần receipt chính thức của split đó; không mặc định publicSDK dùng cho private. Không đóng gói hoặc mở environment files trong bước này.
- LLM đúng artifact: `wise_9730/merged/model.safetensors`,8,411,558,400bytes, **SHA còn thiếu**. ASR đúng artifact: `asr_ft_7244/checkpoint/model.safetensors`,3,219,534,264bytes; hash tham chiếu audit7774 `3f991b5a16ee241bc94d7a0ce91ea4d7e82c6d945d35dd63c76ab62ba0b40447`, chưa kiểm file hiện tại/packaged. Tokenizer/config hashes ở manifest và12.
- Quality fallback là nguyên bộ OPD7/ON/ASR7244 gắn9731; gói source mới chỉ là đầu vào cần qualification. Image `lifemate:soup5-6381` là soup5B63.81, không mang score66.33. Không có fallback nào được phiên này chứng nhậnA30.

## 3. Environment pin dự kiến và phần còn thiếu

[environment-cu128.candidate.txt](release-evidence/environment-cu128.candidate.txt) khóa58version từ inventory hiện tại và32wheel đã kiểm, bỏ training-only peft/bitsandbytes. Đây là **profile ứng viên Linux x86_64/CPython3.12/CUDA12.8**, không phải lock của9731 hay môi trường đã dựng. Torch2.11.0+cu128/Triton3.6.0 được đối chiếu METADATA hiện tại; FLA0.6.0/einops0.8.2 có wheel đã hash. Không bật overlay training Triton3.7.1.

32wheel có tổng45,333,677bytes, SHA đều khớp receipt; version trong wheel METADATA khớp32pins. Trên marker Linux/Python3.12/default extras, metadata closure của nhóm32 thiếuTorch, không thấy version conflict trong nhóm. Đây chỉ là kiểm metadata, không chứng minh import/kernel compatibility. Ghi nhận requirements receiptSHA `0b8440131a462e858ee47424f3725446bed4eefaae4d99c4e80bf9bc94ae05f5`, SHA256SUMS receiptSHA `f757618228f315bb6b088b2c9a4e075776448af33e0558bfa245b1da8a112df2`.

Còn thiếu binary hashes/receipt choTorch, CUDA, Triton và closure phụ thuộc của chúng; Python patch và base-image digest; licenses đi kèm; isolated install report/`pip check`; actualimports và FLA/JIT trên hardware đích. Không dùng tag `python:3.12-slim` hoặc phiên bảnpackage thay binary digest. Không cài môi trường mới trong phiên này, không sửa sharedvenv.

Docker hiện mặc địnhcu126, khác profilecu128 đã quan sát trênHPC. Đây là **gap release phải giải quyết trước build**, không lặng lẽ đổi Dockerfile. Cần driver/hardwareBTC để chốt profile; nếu chọncu126 phải tạo manifest/closure riêng, không tái dùng checksumcu128. [NVIDIA compatibility](https://docs.nvidia.com/deploy/cuda-compatibility/610/minor-version-compatibility.html) cho phép một số CUDA12 workload trên driver cũ trong giới hạn tính năng, nhưng PTX/JIT có ràng buộc khác. Vì vậy không suy “driver đủ theo bảng chung” thành FLA/Triton đã chạy được; phải đo actualkernel/backend.

## 4. Payload hash cụ thể, chưa được chạy

**Phân loại:** CPU streaming SHA256 và đọc safetensors headers, không model-load/inference. Đọc khoảng11.63GBweights + tokenizer/config; không cầnGPU, cài package hoặc dữ liệu thi. Đề xuất nhu cầu2CPU/4GiB/20phút là estimate cho phép hash, **không phải profile đã được cấp**. Output riêng vài chụcKB; inputs read-only, không overwrite incumbent.

Hai đường hợp lệ: dùng bản copy local đã có và được phép đọc; hoặc allocation CPU Slurm được BQTUIT phê duyệt cho chính workload này. Hiện chưa xác định copy local đủ và chưa có phê duyệt CPU-only/allocation. [Policy nội bộ](../../.agents/skills/run-uit-hpc/references/uit-policy.md) §service scope yêu cầu: “Obtain administrator approval for CPU-only analysis/allocation; otherwise analyze locally.” Skill[run-uit-hpc](../../.agents/skills/run-uit-hpc/SKILL.md) và [AUTHORIZATION§7](../handoff/AUTHORIZATION.md#7-waiver-p01b-và-mở-rộng-batch--27102026) không biến storagewaiver cũ thành quota đã đo. Không xinGPU chỉ để vượt checker, không chèn vào job người khác. Policy references giữ local-only, không đưa nội dung nguồn lênGit.

Trước chạy trênUIT: bằng chứng BQT cho CPU-only/partition/account/caps; authorization workload; freshqueue≤3running; storage/quota hoặc waiver đúng phạm vi; resolvedpaths; allocation thật. Checker hiện chỉ nhận documentedGPUprofiles và từ chối `offline_analysis`; **chưa có checkerpass cho payload này**. Không sửa policy/checker để vượt; cần tuyến kiểm được duyệt choCPU hoặc chọnlocal. Snapshot13:40 chỉ có10747running và Datastore81Tavailable; đây không là quota cá nhân hoặc allocation.

Payload dưới dùng CLI hiện hữu, đã kiểm `--help`; không phải lệnh submit. Điền biến bằng đường dẫn đã duyệt; `SOURCE_ROOT` là thư mục đã giải archive pin ở§2. `RECEIPT_DIR` phải mới hoàn toàn, ngoài input. Giá trị biến tự khai không cấp quyền thực thi.

```bash
set -euo pipefail
: "${SOURCE_ROOT:?}" "${LLM_DIR:?}" "${ASR_DIR:?}" "${RECEIPT_DIR:?}"
: "${FREEZE_EXECUTION_CATEGORY:?operator-local or approved-slurm-cpu}"
case "$FREEZE_EXECUTION_CATEGORY" in
  approved-slurm-cpu) : "${SLURM_JOB_ID:?}" "${SLURMD_NODENAME:?}" ;;
  operator-local) ;;
  *) exit 2 ;;
esac
test ! -e "$RECEIPT_DIR"
mkdir "$RECEIPT_DIR"
export PYTHONPATH="$SOURCE_ROOT/src" PYTHONDONTWRITEBYTECODE=1
date -u +%FT%TZ > "$RECEIPT_DIR/started-utc.txt"
printf '%s\n' "$FREEZE_EXECUTION_CATEGORY" > "$RECEIPT_DIR/location-category.txt"
printf '%s\n' "${SLURM_JOB_ID:-not-slurm}" > "$RECEIPT_DIR/job-id.txt"
stat -c '%n|%s|%Y|%i' "$LLM_DIR/model.safetensors" "$ASR_DIR/model.safetensors" > "$RECEIPT_DIR/before.txt"
python -m lifemate.model_audit --component "llm=$LLM_DIR" --component "asr=$ASR_DIR" --out "$RECEIPT_DIR/model-audit.json" > "$RECEIPT_DIR/summary.json"
stat -c '%n|%s|%Y|%i' "$LLM_DIR/model.safetensors" "$ASR_DIR/model.safetensors" > "$RECEIPT_DIR/after.txt"
cmp "$RECEIPT_DIR/before.txt" "$RECEIPT_DIR/after.txt"
python - "$RECEIPT_DIR/model-audit.json" <<'PY'
import json, sys
from pathlib import Path
r = json.loads(Path(sys.argv[1]).read_text())
assert r['within_limits'] and r['llm_parameters'] < 5_000_000_000 and r['total_parameters'] < 6_000_000_000
llm = r['components']['llm']['files']['model.safetensors']
asr = r['components']['asr']['files']['model.safetensors']
assert llm['bytes'] == 8_411_558_400 and len(llm['sha256']) == 64
assert asr['bytes'] == 3_219_534_264
assert asr['sha256'] == '3f991b5a16ee241bc94d7a0ce91ea4d7e82c6d945d35dd63c76ab62ba0b40447', 'ASR weight mismatch'
PY
sha256sum "$SOURCE_ROOT/src/lifemate/model_audit.py" > "$RECEIPT_DIR/audit-tool-sha256.txt"
date -u +%FT%TZ > "$RECEIPT_DIR/finished-utc.txt"
```

Payload cần Bash/GNUstat trên hệlocalLinux hoặc allocationCPU đã duyệt; không chạy trênlogin, không source `hpc/env.sh` (có thểpipinstall/uninstall). Toàn directory model phải quiescent trong lúc đo. Collector phải kiểm filelist trước/sau, mọi config/tokenizer hash với manifest và status/exit từscheduler; stat haiweights không tự chứng minh toàn directory bất biến. Nếu artifact đổi giữa lúc đọc thì loại receipt, không gắn nhãnpass.

Acceptance sau chạy: đúng inputpaths/sizes, fullLLMhash thực, ASRhash khớp tham chiếu hoặc báo mismatch/dừng; LLM<5B/tổng<6B từheaders; mọi config/tokenizer và model file cósha/bytes; started/finishedUTC/location/job/sourceSHA được gắn cùng receipt. Sau copy đónggói kiểm lại **đúng packagedbytes**. Nếu ASRkhác không sửa manifest cho khớp mà chưa điều tra. Fullhash mới xác lập identity quan sát hiện tại, không khôi phục lịch sử9731 đã mất.

## 5. Checklist qualification bàn giao#211

| Mục | Input/receipt cần lưu | Gate hiện tại |
|---|---|---|
| Contract BTC | URL/tài liệu có version/ngày; CPU/RAM/GPU/driver, network/filesystem, lệnh chạy, mount và outputschema | [TrangBTC](https://challenge.zalo.ai/) mở07/11 không trả nội dung đọc được; contractrepo vẫnASSUMED |
| Entrypoint/mount | Candidate `python -m lifemate.container`; `/data`readonly, output`/app/result`, cache`/tmp`writable; splitSDK đúng mount, quyềnfile/user | Đây là giả định repo, chưaBTCxác nhận; Dockerfilecopy đúngoverlay của§2 mới cóconfigOPD7 |
| Warm-up/load/timing | Hardware receipt, coldstart/model-load/compile/warm-up và per-sampletiming tách riêng; BTCquy định phần nào tính vào30s, cả firstsample và restart | A30_NOT_VERIFIED; không tự loại load/JIT khỏi thời gianofficial |
| Model/backend | Fullweights/modelconfig/tokenizer/license hashes; safetensors actualcount; CUDA/Torch/FLA/Triton/driver và actualkernel/import/model-load report | Metadata/historicalcount không thay actualartifactaudit; không đổidecoder để vượtgate |
| Context/offline | Actual prompt+generation≤16384; generation448 không là toàncontext; networkdisabled; no runtime download; warmed/cold cache theo contract | Chưa image/realmodelqualification |
| SDK/outputs | MộtToolEnv/mẫu, khôngreset/clone/replay; mọi executed/rejectedcalls+SDKhash; uniqueIDs/lost/error/timeout/partial; p50/p95/p99/max,counts>25/>30 | Không dùng634rows hoặc exit0 thay tất cảsampleOK; không dùng labels/per-casepublic đểtune |
| New releaseenvironment | Complete binaryclosurehashes, Python/baseimagedigest, isolatedpipcheck/import/kernel, fullsuite trong environmentrelease khi có | 32wheelhash+58versionpins là preparation, chưacomplete lock |
| Candidate/rollback | Candidate run→SHA→owneraggregate; whole-run fallbackOPD7/ON; soup5image mappingriêng | KhôngghépR2/R3+OFF hoặc đổi theoID; chưa cóA30qualifiedfallback |
| Build/export/upload | Build16/11; manifesttrongimage/audit/offlineharness/timing; image/exportdigest; quyềnupload và portalquota | Khôngbuildsớm, khôngupload hoặcmerge trong#367 |

## 6. Waiting register cập nhật07/11 — score11118 và scheduler14:22:29 ICT

Scheduler14:22:29 ghi10747/10748/10749RUNNING, dùng3slot chung; không phải allocation của#367. Operator báo **public11118=66.02**, [owner xác nhận](https://github.com/DungNguyen2203/lifemate/issues/359#issuecomment-6703868613). Thấp hơn66.33 nên giữON, kết thúc nhánhOFF cho final và bỏC2/C3; không chờ cutoff để thực thi stop/go đã đủ điều kiện.

| Item / trạng thái mới nhất | Owner | Input chính xác còn thiếu | Trigger tiếp tục |
|---|---|---|---|
| OFF11118 COMPLETED13:24:23; public66.02;8step-limit | #359 | Đã cóscore gắnSHA `77970d1c…`; không còn chờOFF | **DONE cho nhánhOFF: giữON, C2/C3bỏ có lý do**; selectorASR của#359 vẫn riêng biệt |
| R2seed510747 RUNNING;10745/46done | #249 | Trainingartifact +exit/logvalid | Ownercôngbốfinalartifact; khôngsuy từETA |
| R2seed6/7 10748/49 RUNNING | #249 | Trainingartifact +exit/logvalid | Ownercôngbốfinalartifact;#367khôngthảhold hoặcduplicatejob |
| R2soup/public10750/51 DEPENDENCY | #249 | Upstreamcompleted,soup,submission/journal/config,score+SHA | Finaloutputổn định; khôngduplicatejob |
| R3train10516/17 HELD;10518/19 DEPENDENCY | #249 | Ownerschedulingdecision,upstream,finalpublicartifact+score | Ownercậpnhậtlịch;holdkhôngtựchạyvìđợi |
| Fullweights identity MISSING | #211/#367 | Receipt9730cósẵn hoặc đường chạy payload§4hợp lệ; current/packageASRcheck | BQTCPUallocationapproved hoặc authorizedlocalcopyđượcxácđịnh |
| Historicalreceipt NOT_RECOVERED | #249/#211, decision#348 | Receiptgốc hoặc explicitacceptance cho alternativequalifiedrelease | Córeceipt hoặc decisionđượcduyệt; khôngtựwaive |
| Hardware/contract/env closure NOT_VERIFIED | #211 | BTCguide+authorizedhardware; completedbinarylock+timing | Contract/driverđủ đểchốtprofile vàschedulequalification |

Phiên này submit **0job**, **0GPU slice-hour**;11118usage thuộc#359:1h39m33s =1.6592giờ mộtMIGinstance, khôngquyđổi thànhfullGPUhours. Khôngpoll/automation mới. Ưu tiên tiếp theo vẫn là xác lập đường được phép cho payloadhash§4; scoreOFF đã nhận, không launch probe để cứu candidate.

## 7. Verification và điểm tiếp tục

Phiên này:10tests hiện hữu `tests.test_model_audit` và `tests.test_container` pass,0skip;154relative links hợp lệ; protectedSHA của08-feedback/CLAUDE/skilluser giữ nguyên. Archive36file khớp Git+overlay;32wheelhash khớp;58versionpins thỏa các dependency trực tiếp được khai trongTorchMETADATA. Bashpayload qua `bash -n`, Pythonđoạn kiểmreceipt parse được; **chưa chạy payload trên weights**. Tựreview scopedfiles; không tuyên bố independentreview mới.

Không thay applicationbehavior nên không chạy lại fullsuite chỉ để lặp bàn giao. Review trước tại8249bef:479tests,474pass/5skip,0error,154.453s;5skip là4opt-in realmodel/tokenizer và1Windows symlink, không thiếudependency. Receipt `outputs/planner_next/execute-20261107/full-suite-review.log` giữ nguyên; không dùngCPUtest chứng nhậnimage/GPU.

Evidence mới và scripts local tại `outputs/planner_next/freeze-20261107/`: `audit_collected.py` kiểm11118/wheels, `verify_inputs.py` kiểmmanifest/archive/payloadsyntax, `scheduler-handoff.txt`, `queue11118-summary.json`, `wheel-audit.json`, `verification.log`. Không chạy lại `prepare_inputs.py` chỉ để kiểm: nó ghi manifest/pins chuẩn bị. Bản sao configs lịch sử và releaseconfig cũ nguyênbytes. Không cần download lại artifact hoặc chạy inference để tiếp tục từcheckpoint này.
