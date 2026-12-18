"""Cắt thô: tự loại các đoạn xấu/lỗi trong video quay, chỉ giữ đoạn đẹp để dựng.

Loại bỏ:
  - 0,3 giây đầu và cuối mỗi clip (lúc bấm quay/dừng quay hay bị rung)
  - đoạn mờ / mất nét (độ nét thấp hơn nhiều so với phần còn lại của clip)
  - đoạn quá tối hoặc cháy sáng
  - đoạn rung lắc mạnh / lia máy quá nhanh
Đoạn đẹp ngắn hơn --min-keep giây cũng bị bỏ.

File gốc KHÔNG bị sửa. Đoạn đẹp được xuất ra thư mục --out (tên_goc_partNN.mp4),
kèm bao_cao_cat_tho.json ghi rõ đoạn nào bị bỏ và vì sao.

Ví dụ:
  python -I -X utf8 roughcut.py D:/.../video_quay --out D:/.../output/du_an1/roughcut
"""
import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

import numpy as np

VIDEO_EXT = {".mp4", ".mov", ".mkv", ".m4v", ".avi", ".webm"}
FPS = 5          # số khung hình phân tích mỗi giây
W, H = 144, 256  # kích thước thu nhỏ để phân tích (nhẹ cho máy yếu)


def tool(name):
    p = shutil.which(name)
    if p:
        return p
    links = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links" / f"{name}.exe"
    if links.exists():
        return str(links)
    raise SystemExit(f"Không tìm thấy {name}.")


FFMPEG, FFPROBE = tool("ffmpeg"), tool("ffprobe")


def duration(path):
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def frames(path):
    cmd = [FFMPEG, "-v", "error", "-i", str(path), "-vf",
           f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},format=gray",
           "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    n = len(raw) // (W * H)
    return np.frombuffer(raw[: n * W * H], dtype=np.uint8).reshape(n, H, W).astype(np.float32)


def analyse(f):
    bright = f.mean(axis=(1, 2))
    lap = (f[:, 1:-1, 2:] + f[:, 1:-1, :-2] + f[:, 2:, 1:-1] + f[:, :-2, 1:-1] - 4 * f[:, 1:-1, 1:-1])
    sharp = lap.var(axis=(1, 2))
    diff = np.r_[0, np.abs(np.diff(f, axis=0)).mean(axis=(1, 2))]
    return bright, sharp, diff


def segments(mask):
    """Trả về [(start_idx, end_idx_exclusive)] các đoạn True liên tục."""
    out, start = [], None
    for i, m in enumerate(list(mask) + [False]):
        if m and start is None:
            start = i
        elif not m and start is not None:
            out.append((start, i))
            start = None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+", help="file video hoặc thư mục")
    ap.add_argument("--out", required=True)
    ap.add_argument("--trim", type=float, default=0.3, help="bỏ bao nhiêu giây đầu/cuối mỗi clip")
    ap.add_argument("--min-keep", type=float, default=1.0, help="đoạn đẹp ngắn nhất được giữ (giây)")
    ap.add_argument("--strict", type=float, default=1.0, help=">1 lọc gắt hơn, <1 lọc nhẹ hơn")
    ap.add_argument("--dry-run", action="store_true", help="chỉ báo cáo, không xuất file")
    a = ap.parse_args()

    clips = []
    for x in a.inputs:
        p = Path(x)
        clips += sorted(f for f in p.iterdir() if f.suffix.lower() in VIDEO_EXT) if p.is_dir() else [p]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    report = []

    for clip in clips:
        dur = duration(clip)
        f = frames(clip)
        if len(f) < 3:
            report.append({"clip": clip.name, "skipped": "quá ngắn"})
            continue
        bright, sharp, diff = analyse(f)
        s = a.strict
        med_sharp = np.median(sharp)
        med_diff = np.median(diff[1:]) if len(diff) > 1 else 0
        reasons = [[] for _ in range(len(f))]
        for i in range(len(f)):
            t = i / FPS
            if t < a.trim or t > dur - a.trim:
                reasons[i].append("đầu/cuối clip")
            if sharp[i] < med_sharp * 0.35 * s and sharp[i] < 60 * s:
                reasons[i].append("mờ")
            if bright[i] < 30 * s:
                reasons[i].append("quá tối")
            if bright[i] > 235 - 10 * (s - 1):
                reasons[i].append("cháy sáng")
            if diff[i] > max(med_diff * 4 / s, 22 / s):
                reasons[i].append("rung/lia nhanh")
        bad = np.array([bool(r) for r in reasons])
        # nới vùng xấu thêm 1 khung mỗi bên cho chắc
        bad = bad | np.r_[bad[1:], False] | np.r_[False, bad[:-1]]

        removed = []
        for s0, s1 in segments(bad):
            why = sorted({r for i in range(s0, s1) for r in reasons[i]})
            removed.append({"start": round(s0 / FPS, 2), "end": round(min(s1 / FPS, dur), 2), "ly_do": why or ["sát vùng lỗi"]})

        kept = []
        for k0, k1 in segments(~bad):
            st, en = k0 / FPS, min(k1 / FPS, dur)
            if en - st < a.min_keep:
                removed.append({"start": round(st, 2), "end": round(en, 2), "ly_do": ["đoạn đẹp quá ngắn"]})
                continue
            name = f"{clip.stem}_part{len(kept) + 1:02d}.mp4"
            if not a.dry_run:
                r = subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", f"{st:.2f}", "-i", str(clip), "-t", f"{en - st:.2f}",
                                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                                    "-c:a", "aac", "-b:a", "160k", str(out / name)], capture_output=True, text=True,
                                   encoding="utf-8", errors="replace")
                if r.returncode != 0:
                    raise SystemExit(f"Lỗi khi cắt {name}:\n{r.stderr[-1500:]}")
            kept.append({"file": name, "start": round(st, 2), "end": round(en, 2)})

        removed.sort(key=lambda x: x["start"])
        kept_s = sum(k["end"] - k["start"] for k in kept)
        report.append({"clip": clip.name, "duration": round(dur, 2), "giu_lai_giay": round(kept_s, 2),
                       "giu_lai": kept, "da_bo": removed})
        print(f"{clip.name}: giữ {kept_s:.1f}/{dur:.1f}s trong {len(kept)} đoạn, bỏ {len(removed)} đoạn", flush=True)
        for r in removed:
            print(f"   bỏ {r['start']:6.2f}–{r['end']:6.2f}s: {', '.join(r['ly_do'])}")

    (out / "bao_cao_cat_tho.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Báo cáo: {out / 'bao_cao_cat_tho.json'}")


if __name__ == "__main__":
    main()
