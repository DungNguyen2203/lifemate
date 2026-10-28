# Dataset local: root và biên an toàn

Dataset tải riêng theo quyền đội thi; repository private cũng **không** được dùng để phân phối dữ liệu/SDK. Không tự chuyển, copy hoặc xóa gói để khớp ví dụ.

## Chọn đúng root

`DATA_ROOT` là thư mục trực tiếp chứa `train/`, `public_test/` (và `private_test/` khi được phát hành), cùng README/VERSION của gói. Có thể đặt ngoài repository hoặc trong `dataset/train+public_test/` local đã được Git ignore.

Từ root repository, thay đường dẫn dưới đây theo dữ liệu thực:

```powershell
$dataRoot = (Resolve-Path './dataset/train+public_test').Path
Get-ChildItem -LiteralPath $dataRoot  # chỉ cấp root, KHÔNG -Recurse
Get-Content -LiteralPath (Join-Path $dataRoot 'VERSION')
$env:LIFEMATE_DATA_ROOT = $dataRoot
.\.venv\Scripts\python.exe -m lifemate inspect --data-root "$dataRoot" --split train
.\.venv\Scripts\python.exe -m lifemate inspect --data-root "$dataRoot" --split public_test
```

Linux/macOS:

```bash
export LIFEMATE_DATA_ROOT="$(cd ./dataset/train+public_test && pwd)"
.venv/bin/python -m lifemate inspect --data-root "$LIFEMATE_DATA_ROOT" --split train
.venv/bin/python -m lifemate inspect --data-root "$LIFEMATE_DATA_ROOT" --split public_test
```

`.env.example` chỉ là placeholder. Nếu cần, tự tạo `.env` local theo root của mình; **CLI hiện không tự đọc `.env` hoặc biến `LIFEMATE_DATA_ROOT`**. Luôn truyền `--data-root` rõ ràng. Không cần cài dotenv hoặc sửa adapter.

`inspect` kiểm allowed manifest/catalog, đường dẫn audio và tool permissions; không tạo ToolEnv, không chạy actions, không chấm điểm. Đọc README/VERSION gói hiện tại; không ép số lượng của release cũ. Snapshot nghiệm thu P00 (xem report): release v3.2.0, schema 2.7.0, train 1545/public 634; đây không phải constants của solution.

## Git / build / package là ba biên riêng

- `.gitignore` chặn dataset/splits, `*_environment/`, SDK, audio/JSONL, models/weights, outputs/results, cấu hình local và keys. Ignore không có tác dụng với file **đã tracked**.
- `.dockerignore` hiện deny-all, chỉ allow README, pyproject, Dockerfile và Python trực tiếp của package `src/lifemate`. Không allow dataset, SDK, `.agents`/policy, `.venv`, tests, logs, outputs hay secrets. Chưa build image/context; **P24 phải kiểm context thật** và review mọi allow-list bổ sung, kể cả model artifacts.
- `pyproject.toml` dùng `src` layout, chỉ discover package dưới `src`; không đặt dataset/SDK/weights/secrets dưới source hoặc thêm package-data tùy tiện. P00 chỉ review cấu hình, **không chứng nhận nội dung wheel/sdist đã build**. Khi cần build package, dùng staging sạch chỉ gồm source đã review, kiểm file list trước chia sẻ; không archive toàn repo.
- Không dùng recursive search, zip/tar/upload hay Docker context qua dataset. Không mở/copy/parse bất kỳ file dưới `*_environment/`; chỉ SDK chính thức nạp state ở phase được phép.

Kiểm trước commit từ root (chỉ kiểm paths/index, không đọc dữ liệu):

```bash
git check-ignore -v -- dataset/train+public_test/train/train.jsonl
git ls-files -- dataset data train public_test private_test models weights outputs result .agents/skills/run-uit-hpc/references
git diff --cached --name-only
git diff --cached --stat
```

Lệnh `ls-files` phải rỗng với restricted roots; vẫn cần review toàn bộ named staging vì file hạn chế có thể nằm sai chỗ. Không `git add .`, `git add -f`, `git clean` hoặc sửa history. Nếu phát hiện restricted file đã tracked: dừng và phối hợp xử lý, không tự xóa/index-rewrite.

Không đưa dữ liệu/SDK/weights/labels/output vào CI; tests dùng fixtures tự tạo. Giữ model caches trong nơi local được phép, không đặt vào source. Xem [README](../README.md), [quyền thực hiện](handoff/AUTHORIZATION.md), [report P00](handoff/reports/P00.md) và [tracker](handoff/PHASE_STATUS.md).
