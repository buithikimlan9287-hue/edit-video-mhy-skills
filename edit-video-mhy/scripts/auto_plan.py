"""Tạo plan.json cho vlog.py từ một "brief" ngắn — tự tính tốc độ, chia cảnh, xen zoom.

brief.json (UTF-8):
{
  "clips": ["D:/.../roughcut/abc_part01.mp4"],   // 1 hoặc nhiều đoạn roughcut, theo thứ tự
  "target": 50,                                  // (tuỳ chọn) thời lượng mong muốn, mặc định tự chọn trong 45–60s
  "title_sub": "Chạy đơn buổi sáng",
  "cta": "Chưng yến theo yêu cầu\\nINBOX MÌNH NHÉ",
  "captions": [[2.0, "7:00: Chuẩn bị nguyên liệu"], [12.0, "7:15: Mỗi khách một kiểu"]],
              // [giây trên dòng thời gian NGUỒN (cộng dồn các clip), chữ]
  "script": ["Câu 1 có *từ khoá*.", "Câu 2…"],     // đọc liền mạch
  "voice": {"voice": "Ngọc Huyền"},               // (tuỳ chọn) hoặc {"ref": "mau.wav"}
  "skip": [[30.0, 34.0]]                          // (tuỳ chọn) bỏ đoạn nguồn không muốn dùng
}

Ví dụ:
  python -I -X utf8 auto_plan.py brief.json --out plan.json
"""
import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

ZOOMS = [None, (1.45, [0.5, 0.62]), None, (1.7, [0.5, 0.5]), None, (1.35, [0.45, 0.7])]
SYL_PER_SEC = 4.0  # đo thực tế giọng Ngọc Huyền ≈ 4,1 tiếng/giây (lấy thấp cho an toàn)
TAIL = 3.0         # giây chừa sau câu cuối cho CTA + nhạc nhỏ dần


def duration(p):
    ffprobe = shutil.which("ffprobe") or str(Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/WinGet/Links/ffprobe.exe")
    return float(subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True).stdout.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("brief")
    ap.add_argument("--out", required=True)
    ap.add_argument("--shot", type=float, default=2.3)
    a = ap.parse_args()
    b = json.loads(Path(a.brief).read_text(encoding="utf-8"))

    clips = [(Path(c), duration(c)) for c in b["clips"]]
    src_total = sum(d for _, d in clips) - 0.15 * len(clips)
    import re
    tags = sum(len(re.findall(r"\[[^\]]+\]", s)) for s in b.get("script", []))
    clean = [re.sub(r"\[[^\]]+\]", " ", s).replace("*", "") for s in b.get("script", [])]
    syl = sum(sum(1 for w in c.split() if re.search(r"\w", w)) for c in clean)  # bỏ emoji, dấu câu
    speech = syl / SYL_PER_SEC + 0.45 * tags + 0.15 * len(clean) + 0.3
    target = b.get("target") or min(60.0, max(45.0, speech + TAIL))
    speed = min(1.0, max(0.75, src_total / target))
    if src_total / speed < target - 0.5:
        print(f"⚠ Nguồn chỉ có {src_total:.1f}s; chậm tối đa 0.75 được {src_total / 0.75:.1f}s < {target:.0f}s "
              "— sẽ dùng lại vài cảnh đầu (có zoom khác) để đủ thời lượng.")
    step = a.shot * speed
    skip = b.get("skip", [])

    shots, out_t, k, gpos = [], 0.0, 0, 0.0  # gpos = vị trí trên dòng thời gian nguồn cộng dồn
    rounds = 0
    while out_t < target - 0.05 and rounds < 3:
        offset = 0.0
        for clip, d in clips:
            t = 0.0
            while t + step <= d - 0.15 and out_t < target - 0.05:
                g = offset + t
                if any(s0 <= g < s1 for s0, s1 in skip):
                    t += step
                    continue
                dur = min(a.shot, target - out_t)
                if dur < 0.8:
                    break
                s = {"clip": str(clip), "start": round(t, 2), "dur": round(dur, 2), "speed": round(speed, 3)}
                cap = None
                for frm, txt in b.get("captions", []):
                    if g >= frm:
                        cap = txt
                if cap:
                    s["caption"] = cap
                z = ZOOMS[(k + rounds * 3) % len(ZOOMS)]
                if rounds and not z:
                    z = (1.3, [0.5, 0.55])  # cảnh dùng lại thì luôn đổi khung
                if z and k > 0:
                    s["zoom"], s["focus"] = z
                shots.append(s)
                out_t += dur
                t += dur * speed
                k += 1
            offset += d
        rounds += 1

    plan = {
        "title_small": "Daily", "title_big": "Vlog",
        "title_sub": b.get("title_sub", ""),
        "voice": b.get("voice", {"voice": "Ngọc Huyền"}),
        "music": b.get("music"), "music_db": b.get("music_db", -20),
        "cta": b.get("cta", "Yến chưng sẵn mỗi ngày\nINBOX MÌNH NHÉ"), "cta_dur": 3.0,
        "script": b.get("script", []),
        "shots": shots,
    }
    Path(a.out).write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"plan: {len(shots)} cảnh, {out_t:.1f}s, speed {speed:.2f}; lời ước tính {speech:.1f}s ({syl} tiếng)"
          + ("  ⚠ lời ngắn hơn video >3s — thêm câu" if out_t - speech > 3 else "")
          + ("  ⚠ lời dài hơn video — bớt câu" if speech > out_t - 0.3 else ""))


if __name__ == "__main__":
    main()
