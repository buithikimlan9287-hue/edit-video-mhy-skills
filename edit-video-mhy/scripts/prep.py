"""Bước chuẩn bị (1 lệnh): cắt thô → nghe lời nói → bảng khung hình, cho mọi video người dùng gửi.

Ví dụ:
  python -I -X utf8 prep.py "D:/Edit video MHY/Video cần edit" --out "D:/Edit video MHY/output/20261217_yen"

Kết quả trong --out:
  roughcut/            đoạn đẹp sau cắt thô + bao_cao_cat_tho.json
  loi_noi/<tên>.txt    lời nói (Whisper small)
  sheets/<tên>.jpg     bảng khung hình mỗi 2 giây có mốc thời gian (xem bằng Read)
  frames/<tên>_NN.jpg  4 khung hình nét để nhận ra chi tiết (nguyên liệu, người…)
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".m4v", ".avi", ".webm"}
# Font Phudu đi kèm skill → chạy được cả Windows lẫn Mac (dấu ":" phải escape trong ffmpeg)
FONT = (HERE.parent / "fonts" / "Phudu-500.ttf").as_posix().replace(":", "\\:")


def ff(name):
    import shutil
    p = shutil.which(name)
    return p or str(Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/WinGet/Links" / f"{name}.exe")


def run(args):
    print("»", " ".join(str(a) for a in args[:4]), "…", flush=True)
    r = subprocess.run([str(a) for a in args], text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise SystemExit(f"Lỗi ở bước: {args[2] if len(args) > 2 else args}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--whisper", default="small")
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":  # Windows: để cache model trên ổ D; Mac/Linux dùng cache mặc định (~/.cache/huggingface)
        os.environ.setdefault("HF_HOME", r"D:\Edit video MHY\.tools\hf")
    os.environ["HF_HUB_DISABLE_XET"] = "1"
    os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
    py = [sys.executable, "-I", "-X", "utf8"]

    videos = []
    for x in a.inputs:
        p = Path(x)
        videos += sorted(f for f in p.iterdir() if f.suffix.lower() in VIDEO_EXT) if p.is_dir() else [p]
    if not videos:
        raise SystemExit("Không thấy video nào.")

    run(py + [HERE / "roughcut.py", *videos, "--out", out / "roughcut"])
    run(py + [HERE / "transcribe.py", *videos, "--model", a.whisper, "--out", out / "loi_noi"])

    (out / "sheets").mkdir(exist_ok=True)
    (out / "frames").mkdir(exist_ok=True)
    ffmpeg, ffprobe = ff("ffmpeg"), ff("ffprobe")
    parts = sorted((out / "roughcut").glob("*.mp4"))
    summary = []
    for p in parts:
        dur = float(subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                   capture_output=True, text=True).stdout.strip())
        cols = 8
        rows = max(1, int(dur // 2) // cols + 1)
        subprocess.run([ffmpeg, "-v", "error", "-y", "-i", str(p), "-vf",
                        f"fps=1/2,scale=160:-1,drawtext=fontfile='{FONT}':text='%{{pts\\:hms}}':"
                        f"x=4:y=4:fontsize=16:fontcolor=yellow:box=1:boxcolor=black@0.6,tile={cols}x{rows}",
                        "-frames:v", "1", str(out / "sheets" / f"{p.stem}.jpg")])
        for k, frac in enumerate((0.1, 0.35, 0.6, 0.85), 1):
            subprocess.run([ffmpeg, "-v", "error", "-y", "-ss", f"{dur * frac:.2f}", "-i", str(p), "-frames:v", "1",
                            "-vf", "scale=480:-1", str(out / "frames" / f"{p.stem}_{k:02d}.jpg")])
        summary.append({"part": p.name, "duration": round(dur, 2)})
        print(f"  {p.name}: {dur:.1f}s")

    (out / "prep.json").write_text(json.dumps({"videos": [str(v) for v in videos], "parts": summary},
                                              ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Xong chuẩn bị: {out}")


if __name__ == "__main__":
    main()
