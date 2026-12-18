# Phong cách edit — học từ kênh @thuycontentthuonghieu

Nguồn: 3 video mới nhất (không tính video ghim), tải ngày 2026-12-16, lưu trong `mau_tiktok/`.
Chỉ dùng để học phong cách, KHÔNG đăng lại hay dùng lại cảnh quay của họ.

## Số liệu đo được

| Video | Loại | Dài | Số lần cắt | Mỗi cảnh TB | Âm lượng |
|---|---|---|---|---|---|
| 20261126 | Lồng tiếng + B-roll | 62,5s | 25 | ~2,4s | -11 LUFS |
| 20261211 | Daily vlog | 41,5s | 36 | ~1,1s | -21 LUFS |
| 20261125 | Feedback khách / chứng thực | 25s | 17 | ~1,4s | -17 LUFS |

Tất cả quay dọc 9:16 (576x1024 hoặc 720x1280), 30fps.

## Quy tắc chung
- **Cắt nhanh**: mỗi cảnh 1–2,5 giây, không cảnh nào đứng quá ~5 giây.
- **Không lộ mặt nhiều**: chủ yếu là B-roll đời thường (laptop hồng, bàn làm việc, hoa, trái cây, đồ ăn, quán cà phê, studio), thỉnh thoảng mới có cảnh người.
- **Tông màu**: ấm, sáng, pastel (hồng, trắng, xanh lá), ánh nắng tự nhiên.
- **Kết thúc bằng lời kêu gọi** (CTA) dạng chữ, ví dụ "Xây kênh chuyển đổi — INBOX MÌNH NHÉ".

## 3 mẫu edit

### Mẫu A — Lồng tiếng + B-roll (giống nhất với nhu cầu lồng tiếng)
- Giọng đọc chạy suốt video, ghép trên các cảnh B-roll cắt theo nhịp câu (~2–3s/cảnh).
- **Phụ đề kiểu karaoke**: mỗi lần hiện 3–5 chữ, chữ trắng có viền hoặc bóng đen, đặt ở khoảng 75–80% chiều cao màn hình.
  - **1 từ khoá mỗi dòng** được làm nổi: in đậm, màu vàng, to hơn khoảng 1,3 lần (ví dụ "**hãy**", "**chuẩn**", "**tin**").
- Âm lượng tổng khoảng -11 đến -14 LUFS. Có nhạc nền nhỏ dưới giọng nói.

### Mẫu B — Daily vlog
- Mở đầu bằng tiêu đề "Daily **Vlog**": chữ "Daily" viết tay, chữ "Vlog" kiểu có chân (serif) to, đậm, màu kem. Dòng phụ in nghiêng mảnh bên dưới.
- Chú thích theo mốc giờ, chữ nghiêng mảnh, màu trắng, đặt giữa màn hình: "8:00: Pha bột sắn dây", "15:00: Đưa mẹ đi siêu thị".
- Chỉ có nhạc nền, không có lời. Âm lượng nhỏ (khoảng -20 LUFS). Cắt rất nhanh (khoảng 1 giây/cảnh).

### Mẫu C — Chứng thực / feedback khách
- Tiêu đề gây tò mò, phủ suốt mấy cảnh đầu: chữ có chân to, có viền, cộng thêm một dòng viết tay. Ví dụ "Lỡ không được / Thì sao?" rồi "Thế lỡ được / Thì sao?".
- Xen kẽ ảnh chụp màn hình tin nhắn khách (Zalo/Messenger), đóng khung đỏ chỗ quan trọng, với cảnh lớp học và buổi tư vấn.
- Kết thúc bằng chữ CTA đậm màu trắng trên cảnh laptop.

## Cách áp dụng khi edit cho bạn
1. Video có lồng tiếng thì dùng **Mẫu A**. Giọng đọc được tạo từ kịch bản bằng VieNeu.
2. Cắt cảnh theo câu hoặc ý trong kịch bản, mỗi cảnh 1,5–2,5 giây.
3. Phụ đề tạo tự động theo thời gian của giọng đọc (ASS subtitle, đốt cứng vào video bằng FFmpeg).
4. Chuẩn hoá âm lượng về khoảng -14 LUFS. Nhạc nền nhỏ hơn giọng nói khoảng 15–18 dB.
5. Xuất video 1080x1920, 30fps, H.264.
