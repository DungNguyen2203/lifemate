# Local toolchain / Docker — kiểm tra trước READY

Core starter dùng Python>=3.10/std library; giữ môi trường dự án, cài dependency đúng phase. Docker toolchain thuộc P01.a, **không phải Docker solution build** (P24). Đây là guide portable; đường dẫn E bên dưới là yêu cầu cho máy Windows đang được chuẩn bị, không phải layout bắt buộc cho mọi clone.

## Trạng thái đã quan sát

[P01](handoff/reports/P01.md) đã inventory máy. [P01.a](handoff/reports/P01.a.md) **COMPLETE / local READY** trên máy đã nghiệm thu27/10/2026: Desktop4.97.0/build244584 và CLI/Linux Engine29.9.2, actual client/server/info + official tiny hello-world smoke exit0. Application, WSL boot/data/images/volumes/swap trên E đã kiểm. Đây không chứng nhận clone/máy khác hoặc solution image/model/A30 timing.

## Modes, terms và quyền

Nguồn chính thức kiểm 27/10/2026:

- [Windows install](https://docs.docker.com/desktop/setup/install/windows-install/)
- [Windows permissions](https://docs.docker.com/desktop/setup/install/windows-permission-requirements/)
- [Release notes](https://docs.docker.com/desktop/release-notes/)
- [License summary](https://docs.docker.com/subscription/desktop-license/) / [agreement](https://www.docker.com/legal/docker-subscription-service-agreement/)
- [Docker WSL2](https://docs.docker.com/desktop/features/wsl/) / [Microsoft WSL settings](https://learn.microsoft.com/en-us/windows/wsl/wsl-config)

Bản đã cài trên máy nghiệm thu: **Desktop4.97.0, Windows AMD64, build244584, phát hành26/10/2026**. Official pinned binary có checksum khớp published SHA256 và Authenticode Valid/Docker Inc; installer exit0, actual application version/path đúng. Receipts local ở `outputs/phase_reports/P01.a/20261027_0021/`. Khi tái lập trên máy khác vẫn recheck nguồn/version/signature, không dùng floating download để giả pin.

- Per-user mode: tài liệu ghi default `%LOCALAPPDATA%\Programs\DockerDesktop`, không cần admin; **chưa có evidence xác nhận custom directory kết hợp `--user` cho phiên bản này**. Không suy cài E được chỉ vì từng flag xuất hiện riêng trong docs.
- All-users mode: tài liệu ghi cần admin/UAC, có `--installation-dir=<path>` đổi application default. Release4.97 đổi default EXE sang per-user; phải xác nhận mode thật, không đoán flag `--all-users` hoặc default command.
- All-users installer có privileged helper/service và theo permission docs có thể tự thêm installing user vào `docker-users`. Đây là tác động phải **được operator review/phối hợp**, không phải bước ẩn hoặc quyền tự cấp. Không tự gọi `net localgroup` để vá.
- Linux WSL2 không cần Windows containers/Hyper-V management/group expansion hay TCP daemon. Không dùng `--always-run-service`, mở2375/TCP hoặc bật Windows containers để né quyền.
- Operator đọc và đồng ý terms theo usage thật. Free categories gồm personal/education, small business dưới cả hai ngưỡng, non-commercial OSS; lớn hơn/gov có thể cần paid subscription. Không suy điều kiện miễn phí từ số thành viên; không tự đổi Billing hoặc dùng `--accept-license` ẩn.

**Approval và mode:** current operator đã duyệt riêng All-users E/UAC/terms/installer side effects; AUTHORIZATION mục6, không hỏi lại cùng approval. Đã dùng `--quiet --accept-license` công khai/có receipt và Windows RunAs hợp lệ; elevated token được kiểm, không bypass/click thay secure UAC. Actual HKLM InstallLocation E xác nhận all-users/custom-dir route hoạt động. Clone/máy khác cần operator riêng; nếu mode không đáp ứng E thì không silent fallback.

## Storage trước lần start đầu

| Thành phần | Target trên máy hiện tại |
|---|---|
| Installer được tải sau gate | `E:\Installers` |
| Application | `E:\Tools\Docker` |
| WSL virtual disk / images / volumes | `E:\DockerData\wsl` |
| ML/pip caches khi tới phase cần | `E:\AI-Cache` |

Installer docs mô tả `--installation-dir`, `--wsl-default-data-root`, `--backend=wsl-2`, `--no-windows-containers`; chỉ áp dụng sau khi chốt supported mode, không coi list flags là command đã kiểm/chạy. Hyper-V/Windows-container roots không cần cho WSL2 Linux-only workflow.

**App path khác virtual-disk path.** Sau install phải kiểm actual application và host VHDX/data location, không chỉ Linux `DockerRootDir` hoặc file `.exe`. Model/image pulls chỉ sau khi xác nhận bulk storage trên E.

WSL2 `swapFile` mặc định `%Temp%\swap.vhdx`, swap mặc định25% host RAM; disk này cũng có thể lớn. Trước start engine, kiểm `.wslconfig` hiện có và cấu hình scoped E swap path khi được phép; không overwrite config khác hoặc tạo disk lớn C rồi migrate. Thay đổi WSL settings/restart có thể ảnh hưởng workload khác: phối hợp, không tự `wsl --shutdown`/reboot.

Một số registry/config/user/system/WSL integration nhỏ vẫn có thể ở C; **không hứa zero-C usage**. Không move AppData/tools/user directories, không dọn dữ liệu của người khác.

## Checklist nghiệm thu trên mỗi máy

- [ ] Official installer exact version/build; Authenticode publisher/signature và SHA256 receipt, application actual path.
- [ ] OS/features/WSL/virtualization/service/disk checks thật; absence user distro không tự là blocker (Docker Windows commands không cần distro riêng).
- [ ] License acceptance hợp lệ do operator xử lý; installation mode/UAC/side effects đã review.
- [ ] Actual WSL VHDX/images/volumes/swap ở E trước tải image; không silent C fallback.
- [ ] `docker version` có **client và server**, `docker info` xác nhận Linux engine/context; lưu versions/logs.
- [ ] Pull một official tiny `hello-world` image khi storage đã xác minh, lưu image digest; chạy `docker run --rm --pull=never --network none hello-world`, không dataset mounts/GPU/privileged flags.
- [ ] Full project tests + report/guards; không biến smoke thành official competition container/latency validation.

Máy đã nghiệm thu có `E:\Tools\Docker\Docker Desktop.exe`, CLI `E:\Tools\Docker\resources\bin\docker.exe`; VHDX boot `E:\DockerData\wsl\main\ext4.vhdx`, data `...\disk\docker_data.vhdx`, swap `...\swap.vhdx`. User config/registry/log nhỏ C vẫn tồn tại. Machine PATH được installer thêm Docker bin; process đang chạy có thể chưa refresh, nên dùng absolute executable hoặc mở terminal mới, không cài lại.

Smoke thực dùng config CLI riêng trên E và explicit local named pipe, không truy cập remote engine/user credentials; hello-world:linux có [official source](https://hub.docker.com/_/hello-world) và [MIT license](https://github.com/docker-library/hello-world/blob/master/LICENSE), lưu actual digest. Chỉ removed ephemeral container/empty volume do probe tự tạo, không prune objects khác.

Không build image lời giải/archive repo, không đưa dataset/SDK/secrets/internal references vào container. Không cài ML stack hoặc dùng HPC Docker daemon trong checkpoint local này. Sau P01.a gate mới P01.b; xem [tracker](handoff/PHASE_STATUS.md)/[resume prompt](handoff/PROMPT_NEXT_SESSION.md).
