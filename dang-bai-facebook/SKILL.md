---
name: dang-bai-facebook
description: Luồng đăng bài lên Facebook (trang cá nhân hoặc Page) - nhận nội dung, soạn bài, mở Facebook bằng trình duyệt, điền bài, xin xác nhận rồi mới bấm Đăng, ghi nhật ký. Dùng khi người dùng nói "đăng bài trên facebook", "đăng video lên FB", "post Facebook".
---

# Luồng đăng bài Facebook

## Bước 1 — Thu thập (hỏi gọn, 1 lần)
- Nội dung bài (hoặc ý chính để mình viết caption).
- File ảnh/video kèm (đường dẫn). Video dọc 9:16 → ưu tiên đăng dạng Reels.
- Đăng ở đâu: trang cá nhân hay Page nào. Đăng ngay hay hẹn giờ.

## Bước 2 — Soạn bài
- Caption tiếng Việt, ngắn, giọng gần gũi (bán yến chưng sẵn: hài hước, kêu gọi nhắn tin/đặt hàng).
- Thêm 3–5 hashtag. Không bịa công dụng y tế, không cam kết quá mức.
- Lưu bản nháp vào `bai_dang/YYYY-MM-DD_<ten>.md` ở thư mục làm việc.
- Gửi bản nháp cho người dùng duyệt.

## Bước 3 — Mở Facebook
- Dùng trình duyệt tích hợp (`mcp__Claude_Browser__*`), mở facebook.com.
- Chưa đăng nhập → nhờ người dùng tự đăng nhập. KHÔNG nhập mật khẩu/mã xác thực.
- Có popup cookie → chọn từ chối loại không cần thiết.

## Bước 4 — Điền bài
- Mở ô "Bạn đang nghĩ gì?" (hoặc Reels/Page tương ứng), dán caption, tải file lên (`file_upload`).
- Chọn đúng nơi đăng và chế độ hiển thị (Công khai/Bạn bè) theo yêu cầu.

## Bước 5 — Xác nhận rồi mới đăng
- Chụp màn hình bản xem trước, hỏi người dùng: "Đăng bài này lên <nơi đăng>, chế độ <...>?"
- Chỉ bấm **Đăng** khi người dùng đồng ý rõ ràng. Mỗi bài xác nhận riêng.

## Bước 6 — Sau khi đăng
- Kiểm tra bài đã lên, lấy link bài, báo người dùng.
- Ghi nhật ký `nhat_ky_lam_viec.md` (nội dung, nơi đăng, link, giờ đăng).
- Không đưa link tài khoản/ID Page, token lên kho GitHub công khai.

## Lưu ý
- Không tự đăng, không đăng hàng loạt, không bình luận/nhắn tin thay người dùng nếu chưa được yêu cầu.
- Không né CAPTCHA/kiểm tra bảo mật của Facebook: dừng và báo người dùng.
