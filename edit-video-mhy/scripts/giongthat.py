"""Dựng video bằng GIỌNG THẬT của người dùng (không giọng AI).

Giữ lời nói gốc trong video, cắt bỏ khoảng lặng/đoạn thừa (jump cut), mỗi đoạn đổi khung (zoom) cho có nhịp,
lọc ồn + làm rõ giọng, phụ đề chữ chạy kiểu karaoke (Phudu, từ khoá vàng), icon emoji, nhạc nền nhẹ tự hạ khi nói,
whoosh ở mỗi cú cắt, xuất nét (lanczos + unsharp, CRF 17).

plan.json:
{
  "clip": "D:/.../roughcut/IMG_3549_part01.mp4",
  "segments": [                       // giây trên file clip; giữ theo thứ tự
    {"start": 1.25, "end": 4.85, "text": "Các chị ơi, em vừa về lấy ít *yến thô* 🪺", "zoom": 1.0},
    {"start": 4.9,  "end": 8.6,  "text": "...", "zoom": 1.15, "focus": [0.5, 0.4]}
  ],
  "music_db": -24,      // nhạc so với giọng (giọng thật nên nhạc nhỏ hơn bản AI)
  "denoise": 12,        // mức lọc ồn afftdn (dB), 0 = tắt
  "fps": 30
}
- "text": phụ đề ĐÚNG lời người dùng nói (sửa lại từ Whisper); *từ khoá* tô vàng; 1 emoji cuối câu = icon.
Chạy:  python -I -X utf8 giongthat.py plan.json --out D:/.../video_giongthat_v1.mp4
"""
import argparse
import importlib.util
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


vl = load("vlog")
vo, rd = vl.vo, vl.rd

STYLES = vl.STYLES.replace(
    # Karaoke: chữ chưa đọc trắng (Secondary), chữ đang/đã đọc vàng nhạt (Primary)
    "Style: Sub,Phudu SemiBold,70,&H00FFFFFF,&H00FFFFFF,",
    "Style: Sub,Phudu SemiBold,70,&H0080E6FF,&H00FFFFFF,")


def karaoke(chunk_words, dur):
    """Trả về text ASS có \\kf cho từng chữ (thời lượng chia theo độ dài chữ)."""
    plain = [w.replace("*", "") for w in chunk_words]
    total = sum(len(w) for w in plain) or 1
    out = []
    for w in chunk_words:
        cs = max(1, int(round(dur * 100 * len(w.replace("*", "")) / total)))
        if w.startswith("*") and "*" in w[1:]:
            core, tail = w[1:].split("*", 1)
            out.append(f"{{\\kf{cs}}}{vo.HL_ON}{core}{vo.HL_OFF}{tail}")
        else:
            out.append(f"{{\\kf{cs}}}{w.replace('*', '')}")
    return " ".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    out = Path(a.out)
    if out.exists():
        raise SystemExit(f"{out} đã tồn tại — đặt tên khác (vd. _v2).")
    out.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="mhy_gt_"))
    clip = plan["clip"]
    segs = plan["segments"]
    fps = int(plan.get("fps", 30))
    T = vl.T_DUR if plan.get("transitions", False) else 0.0  # mặc định cắt thẳng (jump cut) cho giọng thật

    # 1) Âm thanh gốc: lọc ồn + làm rõ giọng
    dn = float(plan.get("denoise", 12))
    af = "highpass=f=80,lowpass=f=12000"
    if dn > 0:
        af += f",afftdn=nr={dn}:nf=-40:tn=1"
    af += ",acompressor=threshold=-24dB:ratio=3:attack=10:release=150:makeup=4,equalizer=f=3000:t=q:w=1.2:g=3"
    rd.run([rd.FFMPEG, "-y", "-v", "error", "-i", clip, "-vn", "-ac", "1", "-ar", "48000", "-af", af, str(work / "clean.wav")])
    src, sr = sf.read(work / "clean.wav", dtype="float32")

    # 2) Ghép các đoạn giữ lại (âm thanh) + thời gian mới
    pieces, t, events, icon_events, sfx = [], 0.0, [], [], []
    fade = int(0.012 * sr)
    for i, s in enumerate(segs):
        a0, a1 = int(s["start"] * sr), int(s["end"] * sr)
        p = src[a0:a1].copy()
        if len(p) > 2 * fade:
            p[:fade] *= np.linspace(0, 1, fade)
            p[-fade:] *= np.linspace(1, 0, fade)
        d = len(p) / sr
        s["_t0"], s["_t1"] = t, t + d
        raw = s.get("text", "")
        emo = vl.EMOJI_RE.findall(raw)
        text = vl.sub_text(raw)
        chunks = vo.chunk_words(text)
        tot = sum(len(" ".join(c).replace("*", "")) for c in chunks) or 1
        ct = t
        for c in chunks:
            cd = d * len(" ".join(c).replace("*", "")) / tot
            events.append(vl.ev("Sub", ct, ct + cd, karaoke(c, cd), layer=2))
            ct += cd
        if emo:
            icon_events.append((emo[0], t + 0.1, min(d, 2.2)))
            sfx.append(("pop", t + 0.1))
        if i > 0:
            sfx.append(("whoosh", max(t - 0.1, 0)))
        pieces.append(p)
        t += d
        print(f"  {s['_t0']:5.1f}–{s['_t1']:5.1f}s  {text.replace('*', '')} {''.join(emo)}", flush=True)
    total = t
    voice = np.concatenate(pieces)
    sfx.append(("ding", max(segs[-1]["_t0"], 0)))
    (work / "subs.ass").write_text(STYLES + "\n".join(events) + "\n", encoding="utf-8-sig")

    # 3) Hình: cắt từng đoạn, đổi khung (zoom) + lia nhẹ, nét
    vf_base = ("scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1,"
               f"fps={fps},eq=brightness=0.02:saturation=1.06,unsharp=5:5:0.4:5:5:0.0")
    zooms = [1.0, 1.18, 1.0, 1.3, 1.08]
    for k, s in enumerate(segs):
        d = s["_t1"] - s["_t0"]
        z = float(s.get("zoom", zooms[k % len(zooms)]))
        fx, fy = s.get("focus", [0.5, 0.42])
        pre = f"crop=iw/{z}:ih/{z}:(iw-iw/{z})*{fx}:(ih-ih/{z})*{fy}," if z > 1.001 else ""
        rd.run([rd.FFMPEG, "-y", "-v", "error", "-ss", f"{s['start']:.3f}", "-t", f"{d:.3f}", "-i", clip, "-an",
                "-vf", pre + vf_base, "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
                str(work / f"seg_{k:03d}.mp4")])
    (work / "list.txt").write_text("".join(f"file 'seg_{k:03d}.mp4'\n" for k in range(len(segs))), encoding="utf-8")
    rd.run([rd.FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "broll.mp4"], cwd=work)

    # 4) Trộn giọng thật + nhạc nhẹ + SFX
    plan.setdefault("music_db", -24)
    mix = vl.build_mix(plan, total, voice, sr, sfx)
    sf.write(work / "mix.wav", mix, 48000)

    # 5) Xuất: icon + phụ đề + âm thanh
    shutil.copytree(vo.FONTS_DIR, work / "fonts", dirs_exist_ok=True)
    cmd = [rd.FFMPEG, "-y", "-i", "broll.mp4", "-i", "mix.wav"]
    chain, base = [], "0:v"
    for i, (emo, t_ic, d_ic) in enumerate(icon_events):
        png = vl.emoji_png(emo)
        if not png:
            continue
        idx = 2 + sum(1 for c in cmd if c == "-loop")
        cmd += ["-loop", "1", "-t", f"{d_ic:.2f}", "-i", str(png)]
        X, Y = (330 if i % 2 else 750), 1255
        chain.append(f"[{idx}:v]format=rgba,scale=190:190,fade=t=in:st=0:d=0.15:alpha=1,"
                     f"fade=t=out:st={max(d_ic - 0.25, 0):.2f}:d=0.25:alpha=1,setpts=PTS+{t_ic:.3f}/TB[ic{i}]")
        dy = f"70*pow(max(0,1-(t-{t_ic:.3f})/0.28),2)+7*sin((t-{t_ic:.3f})*7)"
        chain.append(f"[{base}][ic{i}]overlay=x='{X}-w/2':y='{Y}-h/2+{dy}':eof_action=pass:"
                     f"enable='between(t,{t_ic:.3f},{t_ic + d_ic:.3f})'[b{i}]")
        base = f"b{i}"
    chain.append(f"[{base}]ass=subs.ass:fontsdir=fonts[v]")
    afx = "[1:a]loudnorm=I=-14:TP=-1.5:LRA=11,aformat=channel_layouts=stereo[a]"
    cmd += ["-filter_complex", ";".join(chain) + ";" + afx, "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-maxrate", "14M", "-bufsize", "20M",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", str(out.resolve())]
    rd.run(cmd, cwd=work)
    shutil.copy(work / "subs.ass", out.with_suffix(".ass"))
    shutil.rmtree(work, ignore_errors=True)
    print(f"Xong: {out} ({total:.1f}s, {len(segs)} đoạn)")


if __name__ == "__main__":
    main()
