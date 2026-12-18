"""Nghe lời nói trong video (faster-whisper, tiếng Việt) để hiểu nội dung trước khi viết kịch bản.

Ví dụ:
  python -I -X utf8 transcribe.py video1.mp4 video2.mp4 --out D:/.../output/du_an/loi_noi
Kết quả: <tên>.txt (có mốc thời gian) cho mỗi video. Model mặc định "medium" (CPU, int8).
"""
import argparse
import os
import shutil
import subprocess
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel


def load_audio(path):
    """Đọc âm thanh 16 kHz mono bằng FFmpeg (PyAV bản mới không tương thích faster-whisper)."""
    ff = shutil.which("ffmpeg") or str(Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/WinGet/Links/ffmpeg.exe")
    raw = subprocess.run([ff, "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="medium")
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    model = WhisperModel(a.model, device="cpu", compute_type="int8")
    for v in a.videos:
        segs, info = model.transcribe(load_audio(v), language="vi", vad_filter=True, beam_size=5,
                                      word_timestamps=True)
        segs = list(segs)
        lines = [f"[{s.start:6.1f} – {s.end:6.1f}] {s.text.strip()}" for s in segs]
        txt = out / f"{Path(v).stem}.txt"
        txt.write_text("\n".join(lines) + "\n", encoding="utf-8")
        # thời gian từng chữ — dùng cho giongthat.py (cắt đúng chỗ lặng)
        import json
        js = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
               "words": [[round(w.start, 2), round(w.end, 2), w.word.strip()] for w in (s.words or [])]}
              for s in segs]
        (out / f"{Path(v).stem}.json").write_text(json.dumps(js, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"=== {Path(v).name} ({info.duration:.1f}s) ===")
        print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main()
