---
name: edit-video-mhy
description: Edit video MHY — người dùng gọi skill + gửi video là tự edit trọn gói thành vlog bán yến chưng sẵn dọc 9:16, 45–60 giây kiểu TikTok - cắt thô cảnh xấu, nghe và xem video, viết kịch bản hài hước kiểu storytelling, lồng tiếng đọc liền mạch (VieNeu-TTS), phụ đề karaoke font Phudu từ khoá vàng (chỉ phụ đề dưới), chuyển cảnh motion graphic, icon emoji động, giọng có biểu cảm cười/thở, nhạc nền nhẹ, hiệu ứng âm thanh. Dùng khi người dùng gọi "Edit video MHY", gửi video cần edit, hoặc muốn dựng, lồng tiếng, làm phụ đề cho video TikTok, Reels, Shorts.
---

# Edit video MHY

Người dùng bán **yến chưng sẵn**. Khi họ gọi skill và gửi video (file hoặc thư mục), **làm trọn gói từ đầu đến cuối, không hỏi lại** — trừ khi thiếu video. Cấu hình bên dưới là bản **v5** (2026-12-16: v4 đã duyệt + chuyển cảnh, icon, biểu cảm, bỏ chữ giữa): giữ nguyên, chỉ đổi khi người dùng yêu cầu.

Trả lời tiếng Việt, ngắn gọn, báo tiến độ từng bước. Đọc skill `nep-lam-viec` nếu có (ghi nhật ký bắt buộc).

## Quy trình một lệnh (làm theo đúng thứ tự)

Mọi lệnh chạy trong PowerShell, đặt biến môi trường trước:
```powershell
$env:Path = [Environment]::GetEnvironmentVariable('Path','User') + ';' + [Environment]::GetEnvironmentVariable('Path','Machine')
$env:HF_HOME='D:\Edit video MHY\.tools\hf'; $env:HF_HUB_DISABLE_SYMLINKS_WARNING='1'; $env:HF_HUB_DISABLE_XET='1'
$py='D:\Edit video MHY\.venv\Scripts\python.exe'; $sk="$HOME\.claude\skills\edit-video-mhy\scripts"
$o='D:\Edit video MHY\output\<YYYYMMDD>_<ten_ngan>'   # thư mục dự án mới cho mỗi lần edit
```

1. **Chuẩn bị** (cắt thô + nghe lời + bảng khung hình, ~30s cho 2 video):
   ```powershell
   & $py -I -X utf8 "$sk\prep.py" '<file hoặc thư mục video>' --out $o
   ```
   Báo người dùng đoạn nào bị cắt bỏ và vì sao (từ output / `roughcut\bao_cao_cat_tho.json`).
   **Kiểm tra độ phân giải nguồn** (`ffprobe -show_entries stream=width,height,bit_rate`): dưới 720p hoặc bitrate < 3 Mbps (thường do gửi qua Zalo/Messenger) → video thành phẩm sẽ mờ trên điện thoại. Báo người dùng và xin **file gốc** (gửi Zalo dạng "File" thay vì "Video", hoặc cắm cáp / Quick Share / Google Drive). Vẫn dựng tiếp được nếu họ muốn.
2. **Xem và hiểu từng video**: Read `$o\sheets\*.jpg` (mỗi 2 giây có mốc thời gian) và `$o\frames\*.jpg` (khung nét), đọc `$o\loi_noi\*.txt`.
   - Whisper small nghe tiếng Việt được đại ý, sai nhiều chữ → hiểu bằng cả hình và lời.
   - Câu kiểu "Hãy subscribe cho kênh Ghiền Mì Gõ…" là Whisper tự bịa khi không có lời → coi như video không có lời.
   - Ghi lại: ai, đang làm gì, nguyên liệu nào, đoạn nào (giây) là cảnh gì, đoạn nào xấu cần `skip`.
3. **Viết kịch bản** cho từng video theo "Giọng văn" bên dưới, rồi viết `$o\brief_<ten>.json`:
   ```json
   {
     "clips": ["<$o>/roughcut/<ten>_part01.mp4"],
     "script": ["Câu hook có *từ khoá*. 👑", "Câu có miếng hài! [cười] 😎", "…", "Câu CTA hài, *inbox* mình nhé! [cười] 💬"]
   }
   ```
   - Mỗi câu: 1 `*từ khoá*` + 1 emoji cuối câu (icon) + thẻ biểu cảm khi hợp. Mẫu: `D:\Edit video MHY\output\test_auto\brief_video1.json`, `brief_video2.json`.
   - Tuỳ chọn: `"skip": [[a, b]]` bỏ đoạn nguồn; `"target": 50`; `"music": "<file nhạc người dùng>"` hoặc `"none"`; `"music_db": -20`; `"voice": {"ref": "<wav 3–8s>"}`.
   - Ghi file JSON bằng Write (UTF-8), không dùng PowerShell `ConvertTo-Json` cho chữ tiếng Việt dài.
4. **Tạo kế hoạch dựng + dựng**:
   ```powershell
   & $py -I -X utf8 "$sk\auto_plan.py" "$o\brief_<ten>.json" --out "$o\plan_<ten>.json"
   & $py -I -X utf8 "$sk\vlog.py" "$o\plan_<ten>.json" --out "$o\<ten>_v1.mp4"
   ```
   - `auto_plan` tự chọn tốc độ (0.75–1.0) và thời lượng 45–60s theo độ dài lời, chia cảnh 2,3s, xen zoom giả góc máy, dùng lại cảnh (đổi khung) nếu nguồn quá ngắn. Nếu nó báo "⚠ lời ngắn/dài" → thêm/bớt câu rồi chạy lại.
   - `vlog.py` in "Lời đọc kết thúc ở Xs / video Ys": dư nên 2–4s. Dư > 4s → thêm câu; lỗi "Lời đọc dài…" → bớt câu hoặc đặt `target` lớn hơn.
   - Mỗi video ~1,5 phút trên máy này. Nhiều video → chạy lần lượt trong 1 lệnh nền; KHÔNG chạy 2 lần dựng cùng ra một file.
   - Script không ghi đè: sửa lại thì xuất `_v2`, `_v3`.
5. **Kiểm tra** (bắt buộc trước khi gửi):
   ```powershell
   ffmpeg -hide_banner -i <out.mp4> -af "silencedetect=noise=-30dB:d=0.6" -vn -f null - 2>&1 | Select-String silence_duration   # chỉ được còn đoạn cuối
   ffmpeg -hide_banner -i <out.mp4> -af ebur128 -f null - 2>&1 | Select-String '^\s+I:' | Select-Object -Last 1                # ≈ -14 LUFS
   ffmpeg -v error -y -i <out.mp4> -vf "select='eq(n\,40)+eq(n\,700)+eq(n\,<khung gần cuối>)',scale=300:-1,tile=3x1" -frames:v 1 <scratchpad>\check.jpg
   ```
   Read ảnh check: phụ đề không tràn, icon không che mặt/phụ đề, không còn chữ giữa màn hình. Nếu `vlog.py` in "(không tải được icon …)" → đổi emoji khác.
6. **Nhắc cách chuyển video sang điện thoại không bị nén**: không gửi kiểu "Video" qua Zalo/Messenger; dùng Zalo "Gửi file", Quick Share (Samsung), cáp USB hoặc Google Drive. Xuất mặc định: lanczos + unsharp nhẹ, CRF 17, maxrate 14M.
7. **Gửi** video + `kich_ban.md` (kịch bản từng video, ghi rõ chi tiết nào là đoán để người dùng kiểm tra) bằng SendUserFile; **ghi nhật ký** `D:\Edit video MHY\nhat_ky_lam_viec.md`.

## Hướng làm content đã chốt (2026-12-17) — ĐỌC TRƯỚC
- **Hình thật · giọng thật · chuyện thật.** KHÔNG dùng giọng AI/nhân bản (người dùng thử đều thấy không giống, khách không tin). Claude chỉ làm hậu trường.
- Bộ khung: `D:\Edit video MHY\bo_khung_content.md` (quy trình hằng ngày, 5 chủ đề, lịch + thẻ gợi ý quay, đồ quay, mẫu trả lời khách).
- Lệnh người dùng **"Edit video MHY hôm nay"** = lấy các file chị gửi trong chat (thư mục uploads) hoặc mới nhận trong `$HOME\Downloads` theo ngày → chép vào `Video cần edit\<YYYYMMDD>\` → dựng bằng `giongthat.py` (đoạn có lời) + chèn cảnh lẻ không lời → caption TikTok/Facebook/Zalo (mẫu `output\20261217_giongthat\caption_dang_bai.md`) → gửi người dùng.
- Tối Chủ nhật (khi người dùng yêu cầu): xem số liệu tuần người dùng gửi, viết lịch + thẻ gợi ý tuần tới nối tiếp file bộ khung.

## Chế độ GIỌNG THẬT (ưu tiên khi video có người dùng nói — yêu cầu 2026-12-17)
Người dùng muốn giọng **thật của mình, không giọng AI**. Nếu video gốc có lời người dùng nói → dùng `scripts/giongthat.py` thay cho `vlog.py`:
1. `prep.py` như bước 1 (transcribe.py giờ lưu thêm `loi_noi\<tên>.json` có thời gian từng chữ).
2. Viết `plan_giongthat.json` (định dạng ở đầu giongthat.py): các đoạn `start/end` theo thời gian chữ (đệm ~0,1s), bỏ khoảng lặng > 0,6s và đoạn nói không rõ; `text` = lời **sửa đúng** theo ngữ cảnh + hình (Whisper small sai nhiều), 1 `*từ khoá*` + 1 emoji/câu; xen `zoom` 1.0 / 1.15–1.3 (`focus` vào mặt/tay) để có nhịp jump-cut.
3. Chạy giongthat.py → lọc ồn (afftdn), nén + EQ cho giọng rõ, phụ đề **chữ chạy karaoke** (\kf), icon, nhạc nền -24 dB tự hạ khi nói, whoosh mỗi cú cắt, xuất 1080p nét.
4. Ghi `loi_phu_de.md` (bảng lời từng đoạn, đánh dấu ⚠️ dòng đoán) để người dùng sửa; sửa xong chỉ cần dựng lại (giọng giữ nguyên).
- Không có lời trong video → giọng thật thì người dùng **tự thu đọc kịch bản** (gửi file ghi âm thẳng vào chat), rồi làm như trên với file ghi âm; chỉ dùng VieNeu khi người dùng đồng ý.
- Mẫu: `D:\Edit video MHY\output\20261217_giongthat\` (plan_giongthat.json, video_giongthat_v1.mp4, loi_phu_de.md).
- Whisper medium tải từ HF hay treo ở 0 MB — dùng small + tự sửa lời.
- Nhận video từ điện thoại: chị **gửi thẳng vào chat** (đính kèm file). **KHÔNG bắt chị dùng LocalSend** (chị dặn 20/12/2026: rất bất tiện). Gửi bình thường vào chat là giữ nguyên chất lượng (đã thử 20/12: .MOV gốc vẫn 1080p, không cần qua Tệp). File .mp4 hoặc video nhận qua Zalo thì đã bị nén sẵn (720p), có gửi lại cũng không nét hơn.

## Cấu hình hiện tại (v5, yêu cầu 2026-12-16)
- **Định dạng**: dọc 1080x1920, 30fps, H.264, âm thanh AAC stereo 48 kHz, -14 LUFS. **45–60 giây/video.**
- **CHỈ có phụ đề ở dưới — KHÔNG chữ giữa màn hình** (không tiêu đề Daily Vlog, không chú thích mốc giờ, không CTA chữ). `vlog.py` mặc định `center_text: false`; `title_sub`, `cta`, `captions` trong brief bị bỏ qua.
- **Motion graphic**: chuyển cảnh xfade 0,35s luân phiên 8 kiểu (smoothleft, zoomin, slideup, circleopen, smoothright, fadewhite, slidedown, radial) kèm tiếng whoosh; mỗi cảnh lia nhẹ (trái/phải/lên/xuống); cảnh 2,3s, xen zoom.
- **Icon động**: mỗi câu script thêm **1 emoji hợp nội dung ở cuối câu** (👑 🥣 🧋 💎 🔥 💬…) → icon Noto 190px bật lên phía trên phụ đề (xen trái/phải) + tiếng pop. Câu nối tiếp ý có thể không có icon. Icon tải từ `fonts.gstatic.com/s/e/notoemoji/latest/<mã>/512.png`, lưu cache `assets/icons/`.
- **Biểu cảm giọng**: chèn `[cười]`, `[thở dài]`, `[hắng giọng]` vào câu (VieNeu v3 Turbo hỗ trợ đúng 3 thẻ này) — 2–4 thẻ/video, đặt ở chỗ có "miếng" hài. Thẻ ẩn khỏi phụ đề. `temperature` 0.95 (plan) cho ngữ điệu nhiều cảm xúc hơn.
- **Font: Phudu** cho mọi chữ (`fonts/`, nạp tự động). Phụ đề Phudu SemiBold trắng viền đen; từ khoá Phudu Black vàng #FFD54A.
- **Lồng tiếng**: giọng VieNeu **"Ngọc Huyền"** (cho tới khi người dùng chọn giọng khác — nghe thử bằng `scripts/voice_test.py`), **đọc liền mạch** — nghỉ 0,15s giữa câu, lời phủ kín video.
- **Nhạc nền nhẹ**: `assets/music_nhe.wav` (piano tự tổng hợp, không bản quyền), thấp hơn giọng 20 dB, tự hạ thêm khi có lời.
- **Hiệu ứng âm thanh**: whoosh (mỗi chuyển cảnh), pop (mỗi icon), ding (câu cuối).
- **Giới hạn giọng (nói thật với người dùng)**: không "train" giọng kiểu ElevenLabs trên máy này được — fine-tune VieNeu (LoRA) cần GPU ≥ 6 GB + 15–30 phút giọng thu sạch; máy chỉ có Iris Xe. Lựa chọn: (1) VieNeu + thẻ biểu cảm (đang dùng); (2) fine-tune trên Google Colab GPU miễn phí với bản thu dài của người dùng; (3) ElevenLabs (trả phí, người dùng tự tạo tài khoản và nhập API key).

## Giọng văn kịch bản (bắt buộc)
- **Hài hước, kể chuyện kiểu storytelling**, ngôi "mình", đúng những gì có trong video.
- **Độ dài**: ~4 tiếng/giây → 45s ≈ 12–13 câu, 55s ≈ 13–15 câu; mỗi câu 10–18 tiếng. Mỗi câu 1 cụm `*từ khoá*` (được tô vàng; có thể nhiều tiếng như `*thăm người ốm*`).
- **Câu 1 là hook** gây tò mò/bất ngờ: "Làm nghề chưng yến, nhưng khách VIP nhất nhà mình lại không trả đồng nào." / "Người ta sáng ra uống cà phê, còn mình sáng ra đứng đếm hũ."
- **Nhân vật + tình huống**: biệt danh vui ("ông tướng áo vàng"), thoại khách ("em ơi, thêm đông trùng cho chị nha"), so sánh đời thường ("y như đi gọi trà sữa", "chạy đơn sấp mặt", "hũ này béo hũ kia gầy", "như chủ kho báu").
- **Tự trào nhẹ**, mỗi 2–3 câu có một "miếng" ở cuối câu.
- **Giá trị sản phẩm lồng vào câu chuyện** (sạch, chia tay từng hũ, đều phần, theo khẩu vị, "yến không dám cho người nhà ăn thì không bán") — không giảng giải.
- **CTA cuối cũng hài**: "inbox mình nhé, nhưng mà có tính tiền nha!". Tiêu đề phụ vui: "Khách VIP của nhà mình", "Chạy đơn buổi sáng".
- **Cấm**: claim chữa bệnh/trị bệnh/thay thuốc, bịa số liệu sản phẩm (giá, tỉ lệ yến, nguồn), bịa tên/quan hệ người trong video — đoán thì ghi vào `kich_ban.md` để người dùng kiểm tra.
- Mẫu hay để học theo: `D:\Edit video MHY\output\edit_thu_2video\kich_ban.md` (bản v4).

## Môi trường (đã cài)
- Venv `D:\Edit video MHY\.venv` (Python 3.12): VieNeu-TTS 3.8.7, faster-whisper (model small đã tải), yt-dlp, soxr. FFmpeg 9.1 (winget).
- Python luôn chạy `-I -X utf8`. `tokenizers` phải < 1.0. Tải model HF phải có `HF_HUB_DISABLE_XET=1` (không thì treo ở 0 MB). App Claude ảo hoá %APPDATA% → mọi cache để trong `D:\Edit video MHY\.tools`.
- Máy yếu (Iris Xe, 7,7 GB RAM): lệnh dài chạy nền; không chạy song song nhiều lần dựng.

## Scripts (`scripts/`)
| Script | Việc |
|---|---|
| `prep.py` | cắt thô + nghe lời + bảng khung hình (bước 1) |
| `roughcut.py` | cắt thô: bỏ 0,3s đầu/cuối, mờ, tối, cháy sáng, rung; `--strict 1.3` gắt hơn |
| `transcribe.py` | Whisper tiếng Việt (đọc audio qua FFmpeg) |
| `auto_plan.py` | brief → plan.json (tốc độ, cảnh, zoom, chú thích) |
| `vlog.py` | dựng: lồng tiếng liền mạch, phụ đề Phudu, nhạc, SFX, CTA |
| `voiceover.py` | tạo giọng + phụ đề .ass (dùng chung cho vlog.py) |
| `render.py` | Mẫu A cũ: lồng tiếng + B-roll xoay vòng, không tiêu đề vlog |
| `make_audio_assets.py` | tạo lại `assets/*.wav` (nhạc, SFX) |

## Khác
- Phong cách gốc học từ kênh @thuycontentthuonghieu: `references/phong_cach_edit.md`. Video mẫu trong `D:\Edit video MHY\mau_tiktok\` chỉ để học, không dùng lại cảnh.
- Kịch bản mẫu + danh sách cảnh nên quay: `D:\Edit video MHY\kich_ban_vlog_yen.md` (gợi ý người dùng quay thêm cận hũ yến, rót yến, đóng gói).
- **Giọng nhân bản**: giọng gốc `D:\Edit video MHY\giong_toi\giong_goc.wav`; đã thử 2 lần (A–G), lần 1 không giống, lần 2 chưa phản hồi. Khi người dùng chọn được → đặt `"voice": {"ref": "<mau_X.wav>"}` làm mặc định ở đây. Không giống → thu riêng 8–10s giọng sạch, hoặc ElevenLabs (người dùng tự nhập API key). Chỉ nhân bản giọng của chính người dùng.
- Không xoá/ghi đè file gốc của người dùng. Báo trung thực: không tự nghe được âm thanh, chỉ đo bằng số.

## Tiêu đề kiểu kênh mẫu (chị duyệt hướng 20/12/2026)
- 3,5s đầu: dòng 1 Phudu 900 to (~200px) vàng kem #FFE9A8, bóng nâu; dòng 2 chữ viết tay onts/DancingScript-VF.ttf trắng ~125px, ngay dưới. Font viết tay của Windows (Gabriola, Segoe Script) thiếu dấu tiếng Việt, không dùng. Mẫu: output\20261220_IMG_2285.
- Cắt bỏ đoạn đầu không có người.
