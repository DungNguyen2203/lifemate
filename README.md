# LifeMate Starter

Khung Python cơ bản cho **LifeMate — Zalo AI Challenge 2026**, để hai người bắt đầu cộng tác.

> **Chưa có ASR/LLM thật, chưa huấn luyện, chưa có điểm thi.** Demo dùng transcript, planner và môi trường **giả lập tự tạo**; không hiểu giọng nói, không dùng hash BTC và **không được nộp file demo lên cuộc thi**. Adapter SDK thật đã có để cắm các plugin sau này.

## Đã có gì?

- Đọc manifest/context/history, loại nhãn và transcript train khỏi input inference.
- Kiểm đường dẫn audio, duplicate IDs; không đọc trực tiếp `*_environment/`.
- Đọc catalog động, lọc từng tool được cài + `sys.ask_missing_info`; giữ schema extensions.
- Protocol `Transcriber`, `Planner`; agent loop theo kết quả từng tool.
- Adapter SDK ngoài repo: một `ToolEnv`/mẫu/run, chặn nhầm runtime do module cache.
- Xuất JSONL từ log/hash môi trường; validator cấu trúc/ID, không ghi đè file cũ.
- Demo 3 trường hợp: nhiều bước, thiếu thông tin, không gọi tool.
- Tests không cần dataset/GPU/mạng; CI Linux/Windows, Python 3.10 và 3.12.

## 1. Cài đặt

Python **3.10+**. Không cần GPU cho demo/tests. Chỉ cài package vào virtual environment; core không có thư viện runtime ngoài stdlib.

**Windows PowerShell**, sau khi clone repo:

```powershell
cd E:\LifeMate
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
.\.venv\Scripts\python.exe -m lifemate demo --output result/demo.jsonl
```

Không cần activate virtual environment hoặc đổi execution policy. Nếu đã có file output, chọn **tên mới**; chương trình cố ý không ghi đè.

**Linux/macOS:**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m unittest discover -s tests -t . -v
.venv/bin/python -m lifemate demo --output result/demo.jsonl
```

Sau cài đặt, cũng có lệnh `lifemate --help`. Cài package/build có thể cần mạng để lấy setuptools; demo/core inference không gọi dịch vụ ngoài.

## 2. Dataset để bên ngoài repo

Máy hiện tại có root:

```text
E:\dataset\train+public_test\
├── README.md
├── VERSION
├── train\
│   ├── train.jsonl
│   ├── train_tools_catalog.json
│   ├── audio\...
│   ├── train_environment\...  # chỉ SDK tự nạp; agent không mở
│   └── zaic_tools\...
└── public_test\...
```

Chọn **thư mục cha chứa train/public_test**, không phải `E:\dataset`.

```powershell
.\.venv\Scripts\python.exe -m lifemate inspect `
  --data-root "E:\dataset\train+public_test" --split train
```

`inspect` chỉ đọc manifest/catalog và kiểm đường dẫn audio, không khởi tạo môi trường hoặc in transcript/label/app data. Gói đã kiểm tra là **v3.2.0**, catalog **2.7.0**, train **1.545 mẫu**, public **634 mẫu**. Không hard-code số này vào thuật toán; luôn dùng manifest của split đang chạy.

README BTC hạn chế phân phối dataset. **Không commit/push dataset, catalog/manifest BTC, SDK `zaic_tools`, audio, labels, outputs, weights hoặc secrets**, kể cả repo private. `.gitignore` hỗ trợ phòng tránh nhưng không thay thế review `git diff --cached` trước khi commit. Collaborator phải tải dataset hợp lệ bằng tài khoản/đội của mình; không gửi dataset qua GitHub.

## 3. Kiểm tra file kết quả của pipeline sau này

```powershell
.\.venv\Scripts\python.exe -m lifemate validate `
  --data-root "E:\dataset\train+public_test" --split public_test `
  --submission result/submission.jsonl
```

Kiểm **UTF-8 JSONL, kiểu dữ liệu, hash hex 64 ký tự, ID thiếu/thừa/trùng, duplicate JSON keys, NaN**. Không chạy tools, không xác nhận hash đúng, không kiểm toàn bộ tool schema và **không tính điểm chính thức**. Không dùng file demo để validate theo manifest BTC vì IDs khác nhau.

## 4. Cắm ASR và planner thật

Hai giao diện trong [`contracts.py`](src/lifemate/contracts.py):

```python
class MyTranscriber:
    def transcribe(self, audio):
        # audio: Path của WAV yêu cầu cuối hoặc user history
        # Chạy ASR offline và trả str; không đọc audio_text/label.
        raise NotImplementedError("Implement offline ASR")

class MyPlanner:
    def next_call(self, request, tools, observations):
        # request: text cuối, context, history đã transcribe
        # tools: schemas đúng quyền gọi của mẫu
        # observations: từng tool call/result, với executed=True/False
        # Trả ToolCall(name, arguments) hoặc None để dừng.
        raise NotImplementedError("Implement tool-calling model")
```

`None` chỉ là quyết định dừng, không phải chứng nhận hoàn thành tác vụ. `done:false` hoặc `ok:false` được chuyển lại planner, không tự coi thành công. Validation thất bại chưa thực thi có `executed=False`; mọi lần `env.call()` đã thực thi đều phải có trong output.

Khi **đã có hai plugin thật**, tích hợp theo mẫu sau (mẫu kiến trúc, không phải script inference hoàn chỉnh):

```python
from pathlib import Path
from lifemate.data import Dataset
from lifemate.agent import run_sample
from lifemate.runtime import ToolEnvFactory
from lifemate.submission import write_submission

# asr = MyTranscriber(...)
# planner = MyPlanner(...)
dataset = Dataset(Path(r"E:\dataset\train+public_test"), "train")
samples = dataset.load_samples()  # không trả label/audio_text
catalog = dataset.load_catalog()
factory = ToolEnvFactory(dataset)  # giữ một factory cho toàn bộ run
# rows = [run_sample(s, catalog, asr, planner, factory) for s in samples]
# write_submission(Path("result/train.jsonl"), rows, forbidden_root=dataset.root)
```

- **Không dùng DemoPlanner/DemoTranscriber cho dataset thật.** CLI chưa có lệnh real inference để tránh tạo baseline giả.
- SDK `ToolEnv` chính thức tự nạp state; code của đội không mở/copy/parse file môi trường, không dùng full-state debug API làm input planner.
- Không replay calls trong history: các thao tác đó đã được áp dụng trước yêu cầu cuối.
- Mỗi mẫu chỉ tạo môi trường một lần. Không tạo factory/môi trường mới để thử lại phương án hoặc lấy gold hash.
- Đổi split → process mới, tránh Python cache SDK train khi chạy public/private.
- Plugin có state hội thoại phải reset đúng mẫu; không mang lịch sử của mẫu trước sang mẫu sau.
- Mặc định tối đa 8 quyết định/mẫu, budget 30 giây **cooperative**: checks trước/sau thao tác, không ngắt được ASR/LLM đang treo. Hard timeout/model scheduling cần làm ở bước sau. Timeout/step exhaustion báo lỗi, không giả thành prediction rỗng.
- JSONL writer không tự đảm bảo pipeline không chạy lại trước khi phát hiện output tồn tại: batch runner tương lai phải kiểm tra output sớm, có chiến lược lỗi/checkpoint hợp lệ và không reset môi trường.

## 5. Cấu trúc và chia việc

```text
src/lifemate/
├── contracts.py     # API chung — thống nhất trước khi đổi
├── data.py          # Dataset, input sạch, audio paths
├── catalog.py       # Tool permissions/schema động
├── agent.py         # ASR/history → planner → validate/call → observations
├── runtime.py       # SDK ngoài repo, đúng split
├── submission.py    # JSONL và ID coverage
├── demo.py          # Chỉ demo giả lập tự tạo
└── cli.py           # demo / inspect / validate
```

| Nhánh đề xuất | Công việc tiếp theo |
|---|---|
| `feat/asr-history` | Chọn ASR hợp lệ, xử lý tiếng Việt và audio history, đo WER/dev latency. |
| `feat/planner` | LLM tool-calling offline, structured output, context/token budget, nhiều bước. |
| Sau tích hợp | Batch inference, evaluator dev đúng metric, hard timeout, benchmark và Docker theo BTC. |

Đọc [CONTRIBUTING.md](CONTRIBUTING.md), [roadmap](docs/roadmap.md), [thiết kế](docs/superpowers/specs/2026-10-26-lifemate-starter-design.md) và [plan](docs/superpowers/plans/2026-10-26-lifemate-starter.md).

## Trạng thái kiểm chứng starter

- Local Windows: **42/42 tests pass** trên Python 3.10 và 3.12; editable install, wheel build, demo và inspect hai split chạy được.
- SDK integration smoke: một mẫu train, một ToolEnv, không gọi tool hành động; log/hash lấy từ SDK. Không phải kiểm chứng năng lực giải bài.
- Code đã tự review; chưa có review độc lập.
- [GitHub Actions](https://github.com/DungNguyen2203/lifemate-starter/actions) đã cấu hình nhưng lần chạy đầu **bị chặn trước mọi step**: “The job was not started because recent account payments have failed or your spending limit needs to be increased.” Chủ tài khoản cần kiểm tra **Settings → Billing & plans** và re-run workflow sau khi giải quyết. Chưa xác nhận CI pass trên Linux/Windows hosted runners. Không cần đổi repo public, bật trả phí hay giảm bảo mật để dùng starter local.

## 6. Các giới hạn thi đấu phải giữ

- Toàn hệ thống **<6B** tham số; LLM **<5B**; context tối đa **16.384 tokens**.
- Inference offline, tối đa **30 giây/mẫu** trên A30/16-core CPU/64 GB RAM theo luật.
- Tài nguyên công khai đúng điều kiện ngày phát hành/license; không gán nhãn public/private để train/tune.
- Hash/calls phải từ SDK đúng split; không tự hash `label.final_state`.
- Docker mount/entrypoint và scorer đầy đủ còn phải lấy hướng dẫn chính thức. Starter chưa phải Docker nộp thi.

Nguồn và cập nhật luật ưu tiên [portal LifeMate chính thức](https://challenge.zalo.ai/portal/lifemate). Đây là project độc lập của đội, không phải starter chính thức do BTC phát hành.
