Closes #<!-- số issue -->

## Thay đổi
<!-- Đổi gì, một vài dòng. -->

## Cách dùng
<!-- Lệnh hoặc API mới để người khác dùng mà không phải đọc code. -->

## Cách kiểm thử và kết quả

## Ảnh hưởng tới người khác
<!-- File chung, cấu hình, sự thật trong docs/STATE.md, issue nào cần biết. -->

## Giới hạn / việc còn lại

- [ ] Có issue tương ứng và đã comment kết quả vào issue.
- [ ] Đã sửa `docs/STATE.md` nếu PR đổi cấu hình, số đo hoặc quyết định; đã báo các issue bị ảnh hưởng.
- [ ] Full tests pass; không coi proxy metric là điểm chính thức.
- [ ] Không chứa dataset, SDK BTC, weights, outputs hoặc secrets.
- [ ] Không đọc raw state hoặc replay/reset môi trường để thử nhiều phương án.
- [ ] Không leak nhãn/transcript train vào inference; không gán nhãn test để tune.
- [ ] API/plugin changes đã thống nhất và cập nhật docs.
