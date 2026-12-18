"""Dựng video dọc 9:16 theo phong cách Mẫu A (lồng tiếng + B-roll cắt nhanh).

Lấy các clip B-roll, cắt thành cảnh ~2 giây (xoay vòng qua các clip), phủ kín độ dài giọng đọc,
ghép giọng + nhạc nền (nhỏ hơn giọng ~16 dB), đốt phụ đề .ass, chuẩn hoá -14 LUFS.

Ví dụ:
  python -I -X utf8 render.py --broll D:/.../broll --voice-dir D:/.../output/du_an1 \
      --out D:/.../output/du_an1/video_v1.mp4 [--music nhac.mp3] [--shot 2.0]

--broll: thư mục chứa video (mp4/mov/...) hoặc liệt kê nhiều file.
--voice-dir: thư mục do voiceover.py tạo (voice.wav, subs.ass).
"""
import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

VIDEO_EXT = {".mp4", ".mov", ".mkv", ".m4v", ".avi", ".webm"}


def tool(name):
    p = shutil.which(name)
    if p:
        return p
    links = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links" / f"{name}.exe"
    if links.exists():
        return str(links)
    raise SystemExit(f"Không tìm thấy {name}. Cài: winget install --id Gyan.FFmpeg -e")


FFMPEG, FFPROBE = tool("ffmpeg"), tool("ffprobe")


def run(args, cwd=None):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise SystemExit(f"Lỗi ffmpeg:\n{r.stderr[-2000:]}")


def duration(path):
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--broll", nargs="+", required=True)
    ap.add_argument("--voice-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--music")
    ap.add_argument("--shot", type=float, default=2.0, help="độ dài mỗi cảnh (giây)")
    ap.add_argument("--music-db", type=float, default=-16.0, help="nhạc nền so với giọng (dB)")
    a = ap.parse_args()

    clips = []
    for b in a.broll:
        p = Path(b)
        clips += sorted(f for f in p.iterdir() if f.suffix.lower() in VIDEO_EXT) if p.is_dir() else [p]
    if not clips:
        raise SystemExit("Không có clip B-roll nào.")

    vdir = Path(a.voice_dir)
    voice = vdir / "voice.wav"
    subs = vdir / "subs.ass"
    out = Path(a.out)
    if out.exists():
        raise SystemExit(f"{out} đã tồn tại — đặt tên khác (vd. _v2) để không ghi đè.")
    out.parent.mkdir(parents=True, exist_ok=True)

    total = duration(voice) + 0.3
    work = Path(tempfile.mkdtemp(prefix="mhy_render_"))
    print(f"Thư mục tạm: {work}")

    # 1) Cắt cảnh: xoay vòng qua các clip, mỗi lần lấy đoạn kế tiếp của clip đó
    durs = {c: duration(c) for c in clips}
    offsets = {c: 0.0 for c in clips}
    vf = ("scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
          "setsar=1,fps=30,eq=brightness=0.02:saturation=1.08")
    shots, t, i = [], 0.0, 0
    while t < total - 0.01:
        c = clips[i % len(clips)]
        d = min(a.shot, total - t)
        if offsets[c] + d > durs[c]:
            offsets[c] = 0.0
        d = min(d, durs[c])
        sp = work / f"shot_{len(shots):03d}.mp4"
        run([FFMPEG, "-y", "-ss", f"{offsets[c]:.3f}", "-t", f"{d:.3f}", "-i", str(c), "-an", "-vf", vf,
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(sp)])
        offsets[c] += d
        shots.append(sp)
        t += d
        i += 1
        print(f"  cảnh {len(shots)}: {c.name} ({d:.1f}s)", flush=True)

    (work / "list.txt").write_text("".join(f"file '{s.name}'\n" for s in shots), encoding="utf-8")
    run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "broll.mp4"], cwd=work)

    # 2) Âm thanh + phụ đề + xuất
    shutil.copy(subs, work / "subs.ass")
    shutil.copytree(Path(__file__).resolve().parent.parent / "fonts", work / "fonts", dirs_exist_ok=True)
    inputs = [FFMPEG, "-y", "-i", "broll.mp4", "-i", str(voice)]
    if a.music:
        inputs += ["-stream_loop", "-1", "-i", str(a.music)]
        af = (f"[2:a]volume={a.music_db}dB,afade=t=out:st={max(total-1.5,0):.2f}:d=1.5[m];"
              f"[1:a][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    else:
        af = "[1:a]loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    run(inputs + ["-filter_complex", f"[0:v]ass=subs.ass:fontsdir=fonts[v];{af}", "-map", "[v]", "-map", "[a]",
                  "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                  "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                  "-movflags", "+faststart", str(out.resolve())], cwd=work)

    shutil.rmtree(work, ignore_errors=True)
    print(f"Xong: {out} ({total:.1f}s, {len(shots)} cảnh)")


if __name__ == "__main__":
    main()
