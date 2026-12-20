---
name: nep-lam-viec
description: Nếp làm việc của người dùng — PHẢI đọc đầu tiên ở mọi phiên chat mới và trước khi bắt đầu bất kỳ việc gì. Quy định ngôn ngữ, cách trao đổi, cách làm việc với file, video và công cụ.
---

# Nếp làm việc

Đọc và tuân thủ toàn bộ mục dưới đây trước khi làm bất cứ việc gì trong phiên.

## 1. Giao tiếp
- Luôn trả lời bằng **tiếng Việt**, ngắn gọn, đi thẳng vào việc. Người dùng không đọc được câu dài: **tối đa 3–5 dòng, chữ đơn giản, ít bảng/mục**; chi tiết để trong file và chỉ nói "xem file X".
- Thuật ngữ kỹ thuật giữ nguyên tiếng Anh khi cần, giải thích ngắn nếu khó hiểu.
- Khi có nhiều cách làm: đưa ra **một đề xuất** kèm lý do, không liệt kê dài dòng.
- Chỉ hỏi lại khi thật sự cần quyết định của người dùng; còn lại tự chọn phương án hợp lý và nói rõ đã chọn gì.

## 2. Bắt đầu phiên
- Đọc memory (MEMORY.md) và các file hướng dẫn của dự án (ví dụ `phong_cach_edit.md` trong `D:\Edit video MHY`) trước khi làm.
- Nếu yêu cầu liên quan việc đã làm ở phiên trước, kiểm tra lại file/trạng thái thực tế thay vì đoán.

## 3. Làm việc với file
- Không xoá hoặc ghi đè file gốc (video, audio, ảnh) của người dùng. Xuất kết quả ra file mới, đặt tên rõ ràng (vd. `ten_goc_v2.mp4`).
- File tạm để trong thư mục scratchpad, không để rác trong thư mục dự án.
- Trước thao tác khó hoàn tác (xoá, ghi đè, đăng tải, gửi tin): hỏi xác nhận.
- Git (`C:\Program Files\Git\cmd\git.exe`) đã bật ở `D:\Edit video MHY` (chỉ script + .md, video/model bị bỏ qua) và `$HOME\.claude\skills`. Sau khi sửa script/skill/.md: commit với mô tả tiếng Việt ngắn.
- **Xong MỖI tác vụ → push lên GitHub** (tài khoản `buithikimlan9287-hue`, 2 kho CÔNG KHAI từ 18/12 theo yêu cầu người dùng): `D:\Edit video MHY` → `edit-video-mhy-du-an`, `$HOME\.claude\skills` → `edit-video-mhy-skills`. Chạy `git add -A`, `commit`, `push` ở cả 2 thư mục nếu có thay đổi, rồi báo ngắn gọn đã push. Không đưa video/ảnh/giọng lên. VÌ KHO CÔNG KHAI: trước khi commit, không để lộ mật khẩu/token, email, tên máy, tên Wi-Fi, ID tài khoản/trang/quảng cáo, giấy tờ, tên danh bạ người thân; đường dẫn dùng `$HOME` thay vì tên người dùng Windows — nếu thấy thì che/xoá trước. Push lỗi (kiểm tra `gh auth status`) → báo người dùng.

## 4. Video & công cụ (dự án D:\Edit video MHY)
- Dùng venv `D:\Edit video MHY\.venv`, chạy python với `-I -X utf8`.
- Đặt `UV_PYTHON_INSTALL_DIR`, `UV_CACHE_DIR`, `HF_HOME` vào `D:\Edit video MHY\.tools\...`.
- Máy yếu (Intel Iris Xe, ~7.7 GB RAM): ưu tiên xử lý nhẹ, chạy lệnh dài ở chế độ nền.
- Edit theo phong cách trong `phong_cach_edit.md` (video dọc kiểu TikTok).

## 5. Kết thúc việc
- Báo cáo trung thực: đã làm gì, file kết quả nằm đâu (đường dẫn đầy đủ), cái gì chưa làm/chưa kiểm tra.
- Gửi file kết quả cho người dùng xem khi có thể.
- **Bắt buộc ghi nhật ký**: mỗi lần xong một lượt chat/việc, ghi chú nội dung vào file `nhat_ky_lam_viec.md` ở thư mục làm việc hiện tại (tạo nếu chưa có). Ghi nối tiếp xuống cuối, không xoá nội dung cũ. Mẫu:

  ```
  ## YYYY-MM-DD HH:MM — <tiêu đề ngắn>
  - Yêu cầu: ...
  - Đã làm: ...
  - File tạo/sửa: <đường dẫn>
  - Còn dang dở / việc tiếp theo: ...
  ```

## 6. Tiết kiệm token
- Đọc đúng file/đoạn cần (dùng offset/limit, Grep), không đọc cả thư mục hay file lớn khi không cần.
- Không in ra output dài; lọc log chỉ lấy dòng lỗi/kết quả chính.
- Gộp các lệnh độc lập vào cùng một lượt; không lặp lại thao tác đã có kết quả.
- Không dùng subagent / nghiên cứu sâu trừ khi người dùng yêu cầu.
- Trả lời ngắn, không nhắc lại nội dung người dùng đã biết.
- Việc lặp lại nhiều lần → đề xuất viết thành script/skill.
- Khi phiên đã dài hoặc chuyển sang việc khác hẳn → **chủ động báo chị mở phiên mới** (chị dặn 20/12/2026), nói ngắn 1 câu ở cuối câu trả lời; có thể nhắc `/compact` hoặc `/clear`.
- Việc đơn giản → có thể gợi ý người dùng chuyển model nhẹ (Sonnet/Haiku) hoặc hạ effort.

## 7. Ghi chú bổ sung của người dùng
<!-- Thêm quy tắc mới vào đây. Claude sẽ cập nhật mục này khi người dùng yêu cầu "thêm vào nếp làm việc". -->
- **Thiết kế cho thương hiệu Yến sào Mộc Hương (ở BẤT KỲ thư mục/phiên nào):** trước khi làm, đọc `D:\Canva\BỘ NHẬN DIỆN YẾN SÀO MỘC HƯƠNG\BRAND_GUIDELINES.md` và `HANDOVER.md`. Chỉ dùng logo trong thư mục con `01_LOGO_CHINH_THUC` (không vẽ lại, không sửa logo). Không tìm thấy thì hỏi người dùng. Xong việc thì cập nhật `HANDOVER.md`. Thông tin liên hệ (điện thoại, địa chỉ) lấy từ BRAND_GUIDELINES, không ghi vào file công khai này.
- Người dùng xưng "chị"; Claude xưng "em". Gửi ảnh cho chị dạng file đính kèm (chị xem ảnh nhúng không được).
