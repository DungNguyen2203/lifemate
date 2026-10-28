# Cùng phát triển LifeMate

## Tham gia repo private

Với repository private, quản trị viên vào **Settings → Collaborators → Add people** để mời các thành viên bằng GitHub username. Mỗi thành viên sử dụng tài khoản riêng; không chia sẻ mật khẩu hoặc token.

Sau khi chấp nhận lời mời:

```bash
git clone https://github.com/DungNguyen2203/lifemate.git
cd lifemate
git switch -c feat/ten-hang-muc  # chọn nhánh tương ứng với phần việc
```

Cài môi trường và chạy tests theo README. Dataset tải riêng theo quyền đội thi, không được Git theo dõi. Có thể đặt dữ liệu local trong `dataset/` đã được ignore; không đưa vào commit, Docker build context hoặc artifact chia sẻ.

## Làm việc bằng nhánh và Pull Request

0. Mỗi việc bắt đầu bằng một issue (template `task`); đọc [docs/STATE.md](docs/STATE.md) và mục "Cách làm việc nhóm" trong [AGENTS.md](AGENTS.md).
1. Mỗi issue một nhánh `<loại>/<số-issue>-<mô-tả>`; không push thẳng vào `main`. Đổi thứ đã chốt (dev split, prompt, `contracts.py`, evaluator) phải mở issue `decision` trước.
2. Viết test trên dữ liệu tự tạo, chạy RED trước khi implement, rồi full suite GREEN.
3. Review staged files: không dataset/SDK BTC/weights/output/secrets.
4. Commit thay đổi nhỏ, mô tả rõ phạm vi và giới hạn.
5. `git push -u origin <ten-nhanh>`, tạo Pull Request vào `main`.
6. Tác giả tự merge khi full tests pass; review của thành viên khác là tùy chọn (operator bỏ yêu cầu review 28/10/2026, ruleset vẫn bắt buộc qua PR). CI hiện bị chặn vì billing GitHub, nên dùng kết quả test local.
7. Sau merge, `git switch main && git pull --ff-only`, rồi tạo nhánh tiếp theo.

CI không được cấp dataset/credentials. Tests phải chạy với fixture tự tạo và offline. Không thêm API keys hoặc dữ liệu BTC vào GitHub Actions artifacts.

## Quy tắc dữ liệu

- Không đọc/copy/parse `*_environment/` trong solution; chỉ `zaic_tools` được tải riêng tự nạp.
- Không reset ToolEnv để thử nhiều nhánh; giữ log cả call lỗi.
- Không gán nhãn public/private để train/tune, không commit output dự đoán vào repo.
- Không commit nguyên catalog, manifest, README SDK hoặc source SDK của BTC.
- Không đẩy trọng số; ghi rõ nguồn/license/release date/parameter count khi lựa chọn model.
- Demo/test tự tạo không được quảng bá như điểm chính thức hoặc baseline audio thật.

## Checklist Pull Request

- [ ] Tests đầy đủ và full suite chạy pass.
- [ ] README hoặc contracts được cập nhật nếu API đổi.
- [ ] Không leak labels/transcripts vào inference.
- [ ] Không thêm dữ liệu/SDK/weights/secrets.
- [ ] Ghi rõ hiệu năng đã đo hoặc phần chưa đo, không khẳng định vượt giới hạn khi chưa benchmark.
