# LifeMate Starter

Khung phát triển AI agent cho **LifeMate — Agentic AI That Turns Your Voice Into Action**, thuộc **Zalo AI Challenge 2026**. Dự án cung cấp các thành phần nền tảng để xử lý dữ liệu, tích hợp công cụ và xây dựng pipeline từ giọng nói đến hành động.

> **Chưa tích hợp ASR/LLM thật, chưa huấn luyện và chưa có điểm thi.** Demo sử dụng transcript, planner và môi trường giả lập tự tạo, không nhận dạng giọng nói và không sinh hash chính thức của ban tổ chức (BTC). **Không nộp file demo lên cuộc thi.**

## Mục lục

- [Tính năng hiện có](#tính-năng-hiện-có)
- [Cài đặt và chạy thử](#1-cài-đặt-và-chạy-thử)
- [Chuẩn bị dữ liệu](#2-chuẩn-bị-dữ-liệu)
- [Các lệnh CLI](#3-các-lệnh-cli)
- [Tích hợp ASR và planner](#4-tích-hợp-asr-và-planner)
- [Cấu trúc dự án](#5-cấu-trúc-dự-án)
- [Phát triển và cộng tác](#6-phát-triển-và-cộng-tác)
- [Giới hạn và quy tắc cuộc thi](#7-giới-hạn-và-quy-tắc-cuộc-thi)

## Tính năng hiện có

- Đọc manifest, context và history; loại nhãn và transcript train khỏi đầu vào inference.
- Kiểm tra đường dẫn audio và ID trùng; không đọc trực tiếp `*_environment/`.
- Nạp catalog động, lọc từng tool theo quyền của mẫu và bổ sung `sys.ask_missing_info`.
- Cung cấp giao diện `Transcriber`, `Planner` và vòng lặp agent theo kết quả từng tool.
- Tích hợp SDK bên ngoài repository, giữ một `ToolEnv` cho mỗi mẫu trong một run và kiểm tra runtime đúng split.
- Xuất JSONL từ log/hash của môi trường; kiểm tra cấu trúc và ID coverage, không ghi đè file cũ.
- Demo ba tình huống: thực hiện nhiều bước, yêu cầu thông tin còn thiếu và không gọi tool.
- Bộ kiểm thử không cần dataset, GPU hoặc kết nối mạng; workflow CI cho Linux/Windows với Python 3.10 và 3.12.

**Chưa có:** ASR/LLM thật, pipeline huấn luyện, batch inference cho cuộc thi, scorer đầy đủ và Docker nộp thi. Các hạng mục tiếp theo được theo dõi trong [roadmap](docs/roadmap.md).

## 1. Cài đặt và chạy thử

### Yêu cầu

- Python **3.10 trở lên**.
- Git và quyền truy cập repository nếu repository đang private.
- Không cần GPU hoặc dữ liệu BTC để chạy demo/tests.

Core chỉ dùng thư viện chuẩn Python. Quá trình cài đặt/build có thể cần mạng để tải công cụ đóng gói; demo không gọi API hoặc dịch vụ bên ngoài.

### Clone repository

```bash
git clone https://github.com/DungNguyen2203/lifemate-starter.git
cd lifemate-starter
```

Các lệnh dưới đây chạy từ thư mục gốc của repository, không phụ thuộc vị trí clone hoặc ký tự ổ đĩa.

### Windows PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
.\.venv\Scripts\python.exe -m lifemate demo --output result/demo.jsonl
```

Nếu máy có nhiều phiên bản Python, chọn phiên bản từ 3.10 trở lên, ví dụ `py -3.12`. Không cần activate môi trường hoặc thay đổi execution policy.

### Linux/macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m unittest discover -s tests -t . -v
.venv/bin/python -m lifemate demo --output result/demo.jsonl
```

Nếu output đã tồn tại, chọn tên file khác. Writer cố ý không ghi đè kết quả cũ. Sau khi cài đặt, có thể dùng console command `lifemate` trong môi trường Python tương ứng.

## 2. Chuẩn bị dữ liệu

Tải và giải nén dữ liệu theo hướng dẫn của BTC. Giữ dữ liệu **ngoài Git**: có thể đặt bên ngoài thư mục mã nguồn hoặc trong `dataset/` local đã được `.gitignore` bỏ qua. Đặt dataset trong workspace **không có nghĩa** được commit/push dữ liệu. Ví dụ bố trí hai thư mục cạnh nhau:

```text
workspace/
├── lifemate-starter/                 # repository mã nguồn
└── lifemate-data/                    # DATA_ROOT, chứa các split
    ├── README.md
    ├── VERSION
    ├── train/
    │   ├── train.jsonl
    │   ├── train_tools_catalog.json
    │   ├── audio/...
    │   ├── train_environment/...     # chỉ SDK chính thức tự nạp
    │   └── zaic_tools/...
    └── public_test/
        ├── public_test.jsonl
        ├── public_test_tools_catalog.json
        ├── audio/...
        ├── public_test_environment/...
        ├── sample_submission.jsonl
        └── zaic_tools/...
```

**Data root là thư mục trực tiếp chứa `train/`, `public_test/` hoặc `private_test/`**, không phải thư mục audio, môi trường hay thư mục cha của gói giải nén.

Để dùng các ví dụ tiếp theo, đặt biến môi trường trỏ đến data root. Thay đường dẫn tương đối nếu dữ liệu nằm ở vị trí khác.

**PowerShell:**

```powershell
$env:LIFEMATE_DATA_ROOT = (Resolve-Path "../lifemate-data").Path
```

**Linux/macOS:**

```bash
export LIFEMATE_DATA_ROOT="$(cd ../lifemate-data && pwd)"
```

`LIFEMATE_DATA_ROOT` là biến tiện dụng cho shell và ví dụ Python; CLI vẫn nhận đường dẫn qua `--data-root`, không tự đọc biến này.

Nếu đặt gói dữ liệu trong workspace tại `dataset/train+public_test/`, dùng root đó thay cho `../lifemate-data`, ví dụ PowerShell:

```powershell
$env:LIFEMATE_DATA_ROOT = (Resolve-Path "./dataset/train+public_test").Path
```

Xác minh thư mục này trực tiếp chứa các split trước khi chạy. Không chuyển dữ liệu chỉ để khớp ví dụ; chọn đúng root thực tế. Khi có dataset trong workspace, phải loại khỏi Docker/package/archive context; không build hoặc đóng gói toàn thư mục trước khi kiểm tra biên an toàn.

Gói v3.2.0 đã được kiểm tra có catalog schema 2.7.0, **1.545 mẫu train** và **634 mẫu public test**. Số lượng/phiên bản có thể thay đổi theo bản phát hành; luôn lấy ID từ manifest thay vì hard-code.

### Bảo vệ dữ liệu

README BTC hạn chế phân phối gói dữ liệu. **Không commit/push dataset, manifest/catalog BTC, SDK `zaic_tools`, audio, labels, outputs, weights hoặc secrets**, kể cả khi repository private.

Mỗi thành viên cần truy cập dữ liệu theo quyền hợp lệ của đội thi. Không dùng GitHub để phân phối lại dataset. `.gitignore` hỗ trợ phòng tránh nhưng không thay thế việc review `git diff --cached`.

## 3. Các lệnh CLI

| Lệnh | Mục đích | Phạm vi |
|---|---|---|
| `demo` | Chạy ba kịch bản tự tạo và xuất JSONL. | Giả lập hoàn toàn; không dùng cho bài nộp. |
| `inspect` | Kiểm tra metadata manifest/catalog và đường dẫn audio. | Không khởi tạo môi trường hoặc in transcript/label/app data. |
| `validate` | Kiểm tra cấu trúc JSONL và ID coverage theo manifest. | Không thực thi tools, kiểm hash đúng hay tính điểm. |

### Xem hướng dẫn

```powershell
.\.venv\Scripts\python.exe -m lifemate --help
```

### Kiểm tra metadata của split

```powershell
.\.venv\Scripts\python.exe -m lifemate inspect `
  --data-root "$env:LIFEMATE_DATA_ROOT" --split train
```

### Kiểm tra file kết quả

```powershell
.\.venv\Scripts\python.exe -m lifemate validate `
  --data-root "$env:LIFEMATE_DATA_ROOT" --split public_test `
  --submission result/submission.jsonl
```

Trên Linux/macOS, dùng executable và cú pháp biến môi trường tương ứng:

```bash
.venv/bin/python -m lifemate inspect \
  --data-root "$LIFEMATE_DATA_ROOT" --split train

.venv/bin/python -m lifemate validate \
  --data-root "$LIFEMATE_DATA_ROOT" --split public_test \
  --submission result/submission.jsonl
```

`validate` kiểm tra UTF-8 JSONL, kiểu dữ liệu, hash hex 64 ký tự, ID thiếu/thừa/trùng, duplicate JSON keys và NaN. Lệnh này **không kiểm toàn bộ tool schema, không replay môi trường và không phải scorer chính thức**. File demo có ID tự tạo nên không khớp manifest BTC.

## 4. Tích hợp ASR và planner

Các giao diện được định nghĩa trong [`src/lifemate/contracts.py`](src/lifemate/contracts.py).

### ASR

```python
class MyTranscriber:
    def transcribe(self, audio):
        # audio: Path của WAV yêu cầu cuối hoặc user history.
        # Chạy ASR offline và trả về str; không đọc audio_text/label.
        raise NotImplementedError("Implement offline ASR")
```

### Planner

```python
class MyPlanner:
    def next_call(self, request, tools, observations):
        # request: text yêu cầu cuối, context và history đã transcribe.
        # tools: schema của các công cụ mẫu được phép gọi.
        # observations: call/result theo thứ tự, có executed=True/False.
        # Trả ToolCall(name, arguments) hoặc None để dừng.
        raise NotImplementedError("Implement tool-calling model")
```

`None` là quyết định dừng, không phải chứng nhận hoàn thành tác vụ. Kết quả `done:false` hoặc `ok:false` được chuyển lại planner để quyết định bước tiếp theo. Validation thất bại trước khi thực thi có `executed=False`.

### Kết nối với agent loop

Ví dụ dưới đây minh họa cách ghép các thành phần sau khi đã có ASR/planner thật; **chưa phải script inference hoàn chỉnh**:

```python
import os
from pathlib import Path

from lifemate.agent import run_sample
from lifemate.data import Dataset
from lifemate.runtime import ToolEnvFactory
from lifemate.submission import write_submission

# asr = MyTranscriber(...)
# planner = MyPlanner(...)
dataset = Dataset(Path(os.environ["LIFEMATE_DATA_ROOT"]), "train")
samples = dataset.load_samples()  # không trả label/audio_text
catalog = dataset.load_catalog()
factory = ToolEnvFactory(dataset)  # một factory cho toàn bộ run

# rows = [run_sample(s, catalog, asr, planner, factory) for s in samples]
# write_submission(Path("result/train.jsonl"), rows, forbidden_root=dataset.root)
```

Các nguyên tắc tích hợp:

- Không dùng `DemoPlanner`/`DemoTranscriber` cho dữ liệu BTC. CLI chưa cung cấp lệnh real inference để tránh tạo kết quả giả.
- SDK chính thức tự nạp state. Solution không mở/copy/parse file môi trường hoặc dùng full-state debug API làm đầu vào planner.
- Không replay calls trong history: các thao tác đó đã được áp dụng trước yêu cầu cuối.
- Mọi lần `env.call()` thực thi, kể cả bị từ chối, phải giữ trong log nộp bài. Lấy calls/hash qua `env.get_tool_calls()` và `env.get_state_hash()`.
- Mỗi mẫu chỉ tạo môi trường một lần; không tạo factory/môi trường khác để thử lại các phương án.
- Đổi split cần process mới để tránh cache module SDK sai phiên bản.
- Plugin có trạng thái hội thoại phải được reset giữa các mẫu, không mang history của mẫu trước sang mẫu sau.
- Mặc định tối đa 8 quyết định/mẫu và budget 30 giây dạng **cooperative**. Checks trước/sau thao tác không ngắt được ASR/LLM đang treo; hard timeout cần triển khai thêm. Hết bước hoặc thời gian sẽ báo lỗi, không tự chuyển thành prediction rỗng.
- Batch runner cần kiểm tra output tồn tại trước khi chạy, quản lý lỗi/checkpoint hợp lệ và không reset môi trường để thử lại.

## 5. Cấu trúc dự án

```text
src/lifemate/
├── contracts.py     # Giao diện chung giữa các thành phần
├── data.py          # Dataset, input sạch và audio paths
├── catalog.py       # Tool permissions và schema động
├── agent.py         # ASR/history → planner → validate/call → observations
├── runtime.py       # Adapter SDK bên ngoài repo, đúng split
├── submission.py    # JSONL và ID coverage
├── demo.py          # Demo giả lập tự tạo
├── cli.py           # demo / inspect / validate
└── __main__.py      # Entry point cho python -m lifemate

tests/              # Fixtures tự tạo; không cần dữ liệu BTC
docs/               # Roadmap, thiết kế và kế hoạch triển khai
.github/            # CI và Pull Request template
```

## 6. Phát triển và cộng tác

Có thể chia công việc theo bốn mảng độc lập, điều chỉnh theo năng lực và khối lượng thực tế của nhóm:

| Mảng | Nhánh gợi ý | Công việc tiếp theo |
|---|---|---|
| ASR và history | `feat/asr-history` | Nhận dạng tiếng Việt, xử lý audio history, đánh giá WER và độ trễ trên dev. |
| Planner và reasoning | `feat/planner` | LLM tool calling offline, structured output, context/token budget và quyết định nhiều bước. |
| Dữ liệu và tool runtime | `feat/data-runtime` | Input/schema validation, SDK integration, quyền gọi tool và batch runner. |
| Đánh giá và triển khai | `feat/evaluation-deployment` | Evaluator dev, kiểm thử tích hợp, benchmark, hard timeout, CI và Docker theo hướng dẫn BTC. |

Mỗi thay đổi nên có nhánh riêng, tests và Pull Request vào `main`. Thống nhất trước khi sửa giao diện trong `contracts.py`; thành viên khác review trước khi merge. Không chia sẻ credentials hoặc đưa dữ liệu BTC vào CI/artifacts.

Ví dụ dưới đây dùng tên nhánh và danh sách file minh họa; điều chỉnh theo thay đổi thực tế.

```bash
git switch -c feat/ten-hang-muc
# Chỉnh sửa và chạy tests.
git add src tests docs README.md
git diff --cached
git commit -m "feat: describe the change"
git push -u origin feat/ten-hang-muc
```

Xem thêm [CONTRIBUTING.md](CONTRIBUTING.md), [roadmap](docs/roadmap.md), [thiết kế starter](docs/superpowers/specs/2026-10-26-lifemate-starter-design.md) và [plan triển khai starter](docs/superpowers/plans/2026-10-26-lifemate-starter.md). Thiết kế/plan ghi lại phạm vi của lần khởi tạo; roadmap là backlog phát triển tiếp theo.

### Tiếp tục theo từng phase

Để chuyển việc sang session mới, đọc [context bàn giao](docs/handoff/CONTEXT.md), [roadmap theo phase](docs/superpowers/plans/2026-10-26-lifemate-end-to-end-phases.md), [trạng thái phase](docs/handoff/PHASE_STATUS.md) và sao chép [prompt mở session](docs/handoff/PROMPT_NEXT_SESSION.md). Prompt hiện hành giao batch **P00 → P01 → P01.a → P01.b → P02 → P03 → P04 → P05**: một plan/gate/tests/report cho mỗi phase, tự tiếp tục khi gate đạt, dừng sau P05 và handoff P06 hoặc sớm hơn vì blocker/quyền cần phối hợp. Ngoài batch được giao, mặc định một phase/session. Không chạy P06–P29 hoặc viết lại starter từ đầu.

### Công cụ và hướng dẫn agent/HPC

Đọc [AGENTS.md](AGENTS.md) và [quyền thực hiện](docs/handoff/AUTHORIZATION.md) khi dùng coding agent. Công cụ cần thiết được phép cài theo phase; Docker application và dữ liệu nặng trên máy Windows hiện tại ưu tiên ổ E, nhưng phải kiểm prerequisites/vị trí thật, không coi là đã cài. Local tooling và HPC preflight được tách thành P01.a/P01.b.

Bộ [.agents](.agents/README.md) đã được adaptation cho LifeMate: `lifemate-project` và `run-uit-hpc` thay routing project cũ; rules/roles/workflows được đồng bộ. Trước planning/commands trên trường phải đọc đủ HPC skill và policy; compute/install/tests/train qua Slurm, không login compute. Site policy/checker giữ nguyên. Thư mục references chứa nguồn nội bộ được giữ local/Git-ignore, không tự publish cùng source; clone thiếu policy phải nhận hợp lệ trước khi dùng HPC, nếu thiếu thì fail-closed. Xem [báo cáo adaptation](docs/handoff/AGENTS_ADAPTATION.md).

### Kiểm thử và CI

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

Workflow [GitHub Actions](https://github.com/DungNguyen2203/lifemate-starter/actions) được cấu hình cho Python 3.10/3.12 trên Linux/Windows. Xem kết quả từng run để xác nhận trạng thái; cấu hình workflow không đồng nghĩa CI đã pass. Nếu runner bị chặn bởi quota/billing, quản trị viên repository/tài khoản cần xử lý trước khi chạy lại.

## 7. Giới hạn và quy tắc cuộc thi

- Toàn hệ thống **<6B** tham số; LLM **<5B**; context tối đa **16.384 tokens**.
- Inference offline, tối đa **30 giây/mẫu** trên phần cứng chấm A30/16-core CPU/64 GB RAM theo luật BTC.
- Tài nguyên công khai phải đáp ứng điều kiện ngày phát hành và giấy phép.
- Không gán nhãn public/private test để train/tune.
- Chỉ SDK được truy cập dữ liệu môi trường; một `ToolEnv` cho mỗi mẫu và giữ đầy đủ tool-call log.
- Hash phải lấy từ SDK đúng split; không tự hash `label.final_state`.
- Docker mount/entrypoint và scorer đầy đủ cần theo hướng dẫn chính thức. Starter hiện chưa phải gói Docker nộp thi.

Ưu tiên luật và cập nhật từ [portal LifeMate chính thức](https://challenge.zalo.ai/portal/lifemate). Đây là dự án độc lập, không phải starter chính thức do BTC phát hành.
