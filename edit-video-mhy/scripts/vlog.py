"""Dựng vlog bán hàng: lồng tiếng liền mạch có biểu cảm, phụ đề karaoke Phudu ở dưới, chuyển cảnh
(xfade), chuyển động nhẹ (lia), icon emoji động, nhạc nền nhẹ + hiệu ứng âm thanh.

Mặc định (bản v5 người dùng yêu cầu): KHÔNG có chữ giữa màn hình ("center_text": false) — chỉ phụ đề dưới.
Câu trong "script" có thể chứa:
  - [cười] [thở dài] [hắng giọng] → biểu cảm cho giọng đọc (ẩn khỏi phụ đề)
  - một emoji (vd. 👑 🥣 💸) → icon động bật lên phía trên phụ đề khi đọc câu đó (ẩn khỏi phụ đề, không đọc)
Tuỳ chọn plan: "transitions": false, "motion": false, "temperature": 0.95 (cao hơn = nhiều cảm xúc hơn),
"center_text": true (bật lại tiêu đề / chú thích mốc giờ / CTA chữ giữa).

Đầu vào: file kế hoạch dựng JSON (UTF-8), ví dụ:
{
  "title_small": "Daily", "title_big": "Vlog", "title_sub": "Một ngày làm yến chưng",
  "voice": {"voice": "Ngọc Huyền"},          // hoặc {"ref": "D:/.../mau_E.wav"}; bỏ trống = không lồng tiếng
  "music": null, "music_db": -16,
  "cta": "Đặt yến chưng tươi\\nINBOX MÌNH NHÉ", "cta_dur": 2.5,
  "shots": [
    {"clip": "D:/.../roughcut/a_part01.mp4", "start": 0.0, "dur": 1.5, "caption": "6:00: Ngâm yến"},
    {"clip": "...", "start": 3.0, "dur": 2.0, "caption": "7:00: Nhặt lông yến",
     "say": "Từng sợi lông được nhặt *thủ công* bằng tay"}
  ]
}
- "speed": <1 chạy chậm (0.75 = chậm 25%); "zoom": >1 phóng to (1.5), "focus": [x, y] tâm phóng (0–1).
- "script": ["câu 1", "câu 2", ...] ở cấp plan → đọc LIỀN MẠCH, nghỉ "gap" (0.15s) giữa câu — MẶC ĐỊNH NÊN DÙNG.
  Cần ~4,3 tiếng/giây: video 50s ≈ 200–220 tiếng (13–16 câu). Script in ra số giây dư để thêm/bớt câu.
- "say": câu lồng tiếng bắt đầu ở cảnh đó (có thể kéo sang cảnh sau). *từ khoá* được tô vàng.
- Các cảnh liền nhau cùng "caption" sẽ hiện liền một chú thích.

Ví dụ chạy:
  python -I -X utf8 vlog.py plan.json --out D:/.../output/du_an/vlog_v1.mp4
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
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vo = load("voiceover")
rd = load("render")

STYLES = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Phudu SemiBold,70,&H00FFFFFF,&H00FFFFFF,&H00141414,&H96000000,0,0,0,0,100,100,1,0,1,5,3,2,70,70,430,1
Style: TSmall,Phudu Medium,96,&H00FFFFFF,&H00FFFFFF,&H00141414,&H80000000,0,0,0,0,100,100,6,0,1,3,4,5,0,0,0,1
Style: TBig,Phudu Black,250,&H00C8E6F5,&H00C8E6F5,&H00203040,&H80000000,0,0,0,0,100,100,2,0,1,4,8,5,0,0,0,1
Style: TSub,Phudu Medium,56,&H00FFFFFF,&H00FFFFFF,&H00141414,&H80000000,0,0,0,0,100,100,1,0,1,3,3,5,0,0,0,1
Style: Cap,Phudu SemiBold,64,&H00FFFFFF,&H00FFFFFF,&H00141414,&H80000000,0,0,0,0,100,100,1,0,1,4,3,5,80,80,0,1
Style: CTA,Phudu Black,84,&H00FFFFFF,&H00FFFFFF,&H001E3CC8,&H80000000,0,0,0,0,100,100,1,0,1,7,4,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


ASSETS = HERE.parent / "assets"
OUT_SR = 48000


def load_wav(path):
    """Đọc wav/mp3… thành stereo float32 48 kHz."""
    import soxr
    p = Path(path)
    if p.suffix.lower() != ".wav":
        tmp = Path(tempfile.mkdtemp()) / "a.wav"
        rd.run([rd.FFMPEG, "-y", "-v", "error", "-i", str(p), "-ac", "2", "-ar", str(OUT_SR), str(tmp)])
        p = tmp
    x, s = sf.read(p, dtype="float32", always_2d=True)
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1)
    if s != OUT_SR:
        x = soxr.resample(x, s, OUT_SR)
    return x[:, :2].astype(np.float32)


def moving_avg(x, k):
    """Trung bình trượt O(n) bằng tổng tích luỹ (np.convolve với cửa sổ lớn quá chậm)."""
    c = np.cumsum(np.r_[np.zeros(k // 2 + 1), x, np.full(k - k // 2, x[-1])], dtype=np.float64)
    return ((c[k:] - c[:-k]) / k)[: len(x)].astype(np.float32)


def place(track, clip, t, gain=1.0):
    i = int(t * OUT_SR)
    if i >= len(track):
        return
    n = min(len(clip), len(track) - i)
    track[i:i + n] += clip[:n] * gain


def build_mix(plan, total, voice_track, voice_sr, sfx_events):
    """Trộn giọng + nhạc nền + hiệu ứng.
    plan["music"]: bỏ trống/null = nhạc mặc định assets/music_nhe.wav; "none" = không nhạc; hoặc đường dẫn file nhạc.
    plan["music_db"]: nhạc so với giọng (mặc định -20 dB), tự hạ thêm 6 dB khi đang có lời.
    plan["sfx"]: false để tắt hiệu ứng.
    """
    import soxr
    n = int(total * OUT_SR) + 1
    mix = np.zeros((n, 2), dtype=np.float32)

    voice = None
    if voice_track is not None:
        v = voice_track if voice_sr == OUT_SR else soxr.resample(voice_track, voice_sr, OUT_SR)
        voice = np.zeros(n, dtype=np.float32)
        voice[: min(n, len(v))] = v[:n]
        mix += voice[:, None]
    vrms = float(np.sqrt(np.mean(voice[np.abs(voice) > 1e-3] ** 2))) if voice is not None and np.any(np.abs(voice) > 1e-3) else 0.1

    music = plan.get("music")
    if music != "none":
        m = load_wav(music or ASSETS / "music_nhe.wav")
        reps = int(np.ceil(n / len(m)))
        m = np.tile(m, (reps, 1))[:n]
        mrms = float(np.sqrt(np.mean(m ** 2))) + 1e-9
        m *= vrms * 10 ** (plan.get("music_db", -20) / 20) / mrms if voice is not None else 0.25 / mrms
        if voice is not None:  # ducking: hạ nhạc khi có giọng
            env = moving_avg(np.abs(voice), int(0.25 * OUT_SR))
            duck = np.where(env > vrms * 0.15, 10 ** (-6 / 20), 1.0)
            duck = moving_avg(duck, int(0.3 * OUT_SR))
            m *= duck[:, None]
        fade = int(1.5 * OUT_SR)
        m[-fade:] *= np.linspace(1, 0, fade)[:, None]
        m[: int(0.5 * OUT_SR)] *= np.linspace(0, 1, int(0.5 * OUT_SR))[:, None]
        mix += m

    if plan.get("sfx", True):
        gains = {"whoosh": 0.35, "pop": 0.4, "ding": 0.35}
        cache = {}
        for name, t in sfx_events:
            if name not in cache:
                cache[name] = load_wav(ASSETS / f"{name}.wav")
            place(mix, cache[name], t, gains.get(name, 0.4) * vrms / 0.1)
    return mix


def ev(style, t0, t1, text, layer=0):
    return f"Dialogue: {layer},{vo.ts(t0)},{vo.ts(t1)},{style},,0,0,0,,{text}"


# ---------------- Biểu cảm, icon, chuyển cảnh ----------------
import re
import urllib.request

TAG_RE = re.compile(r"\[[^\]]+\]")  # [cười] [thở dài] [hắng giọng] → gửi cho TTS, ẩn khỏi phụ đề
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿⌀-⏿]"
                      "[️‍\U0001F3FB-\U0001F3FF\U0001F000-\U0001FAFF☀-➿]*")
ICON_DIR = ASSETS / "icons"
ICON_URL = "https://fonts.gstatic.com/s/e/notoemoji/latest/{}/512.png"  # Noto Emoji (Google), PNG 512px
TRANSITIONS = ["smoothleft", "zoomin", "slideup", "circleopen", "smoothright", "fadewhite", "slidedown", "radial"]
T_DUR = 0.35  # giây chuyển cảnh


def emoji_png(seq):
    code = "_".join(f"{ord(c):x}" for c in seq if c != "️")
    f = ICON_DIR / f"emoji_u{code}.png"
    if not f.exists():
        ICON_DIR.mkdir(parents=True, exist_ok=True)
        try:
            data = urllib.request.urlopen(ICON_URL.format(code), timeout=20).read()
            f.write_bytes(data)
        except Exception as e:  # không có mạng / không có icon → bỏ qua icon
            print(f"  (không tải được icon {seq}: {e})")
            return None
    return f


def tts_text(line):
    return EMOJI_RE.sub("", line.replace("*", "")).strip()


def sub_text(line):
    return re.sub(r"\s{2,}", " ", TAG_RE.sub("", EMOJI_RE.sub("", line))).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    shots = plan["shots"]
    out = Path(a.out)
    if out.exists():
        raise SystemExit(f"{out} đã tồn tại — đặt tên khác (vd. _v2) để không ghi đè.")
    out.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="mhy_vlog_"))
    print(f"Thư mục tạm: {work}")

    # 1) Mốc thời gian các cảnh
    t = 0.0
    for s in shots:
        s["_t0"], s["_t1"] = t, t + s["dur"]
        t += s["dur"]
    total = t

    # 2) Lồng tiếng
    events, voice_track, sr = [], None, OUT_SR
    # "script": [câu, câu, ...] → đọc LIỀN MẠCH (mặc định nên dùng); "say" trong từng cảnh → đọc theo cảnh
    continuous = bool(plan.get("script"))
    gap = float(plan.get("gap", 0.15))
    if continuous:
        lines = [{"say": x} for x in plan["script"]]
    else:
        lines = [s for s in shots if s.get("say")]
    last_start = None
    if lines and plan.get("voice"):
        from vieneu import Vieneu
        tts = Vieneu(backend="onnx")
        v = plan["voice"]
        kw = {"ref_audio": v["ref"], "denoise": False} if v.get("ref") else {"voice": v.get("voice")}
        placed, prev_end = [], float(plan.get("voice_start", 0.3)) - gap
        temp = float(plan.get("temperature", 0.95))
        icon_events = []
        for s in lines:
            raw = s["say"]
            text = sub_text(raw)
            emo = EMOJI_RE.findall(raw)
            audio = np.asarray(tts.infer(tts_text(raw), temperature=temp, **kw), dtype=np.float32).reshape(-1)
            tmp = work / "line.wav"
            tts.save(audio, str(tmp))
            data, sr = sf.read(tmp, dtype="float32")
            if data.ndim > 1:
                data = data.mean(axis=1)
            st = prev_end + gap if continuous else max(s["_t0"] + 0.15, prev_end + 0.2)
            en = st + len(data) / sr
            last_start = st
            placed.append((st, data))
            prev_end = en
            if emo:
                icon_events.append((emo[0], st + 0.15, min(en - st, 2.2)))
            chunks = vo.chunk_words(text)
            tot = sum(len(" ".join(c)) for c in chunks)
            ct = st
            for c in chunks:
                cd = (en - st) * len(" ".join(c)) / tot
                events.append(ev("Sub", ct, ct + cd, vo.render_chunk(c), layer=2))
                ct += cd
            print(f"  lời: {st:5.1f}–{en:5.1f}s  {tts_text(raw)}  {''.join(emo)}", flush=True)
        if prev_end + 0.3 > total:
            # Giọng nhân bản đọc dài ngắn khác nhau mỗi lần → tự kéo dài cảnh cuối (tpad giữ khung cuối nếu hết nguồn)
            extra = round(prev_end + 1.5 - total, 3)
            shots[-1]["dur"] = round(shots[-1]["dur"] + extra, 3)
            shots[-1]["_t1"] += extra
            total += extra
            print(f"  Lời dài hơn cảnh → kéo dài cảnh cuối thêm {extra:.1f}s (video {total:.1f}s)")
        print(f"  Lời đọc kết thúc ở {prev_end:.1f}s / video {total:.1f}s "
              f"(dư {total - prev_end:.1f}s{' — nên thêm câu' if continuous and total - prev_end > 3 else ''})")
        voice_track = np.zeros(int(total * sr) + 1, dtype=np.float32)
        for st, data in placed:
            i = int(st * sr)
            voice_track[i:i + len(data)] += data[: len(voice_track) - i]
        sf.write(work / "voice.wav", voice_track, sr)

    # 3) Chữ giữa màn hình (tiêu đề, chú thích mốc giờ, CTA) — MẶC ĐỊNH TẮT, chỉ giữ phụ đề dưới
    if not plan.get("center_text", False):
        for k in ("title_big", "cta"):
            plan.pop(k, None)
        for s in shots:
            s.pop("caption", None)
    if "icon_events" not in locals():
        icon_events = []
    tdur = min(2.8, total)
    if plan.get("title_big"):
        events.append(ev("TSmall", 0, tdur, r"{\fad(250,300)\pos(420,640)}" + plan.get("title_small", ""), 1))
        events.append(ev("TBig", 0, tdur, r"{\fad(250,300)\pos(560,780)}" + plan["title_big"], 0))
        if plan.get("title_sub"):
            events.append(ev("TSub", 0, tdur, r"{\fad(250,300)\pos(540,975)}" + plan["title_sub"], 1))
    # CTA hiện từ lúc bắt đầu câu cuối (đọc liền mạch) hoặc cta_dur giây cuối
    cta_t0 = max(total - plan.get("cta_dur", 2.5), 0)
    if continuous and last_start is not None:
        cta_t0 = min(cta_t0, last_start)
    cap_end = cta_t0 if plan.get("cta") else total  # ẩn chú thích khi hiện CTA
    sfx_events = [("pop", 0.08)] if plan.get("title_big") else []
    if plan.get("cta"):
        sfx_events.append(("ding", cta_t0))
    elif last_start is not None:
        sfx_events.append(("ding", last_start))
    for _, t_ic, _ in icon_events:
        sfx_events.append(("pop", t_ic))
    i = 0
    while i < len(shots):
        cap = shots[i].get("caption")
        j = i
        while j + 1 < len(shots) and shots[j + 1].get("caption") == cap:
            j += 1
        if cap:
            t0 = max(shots[i]["_t0"], tdur if plan.get("title_big") else 0)
            t1 = min(shots[j]["_t1"], cap_end)
            if t0 < t1:
                events.append(ev("Cap", t0, t1, r"{\fad(150,150)\pos(540,900)}" + cap, 1))
                sfx_events.append(("whoosh", max(t0 - 0.25, 0)))
        i = j + 1
    if plan.get("cta"):
        events.append(ev("CTA", cta_t0, total, r"{\fad(200,0)\pos(540,1050)}" + plan["cta"].replace("\n", r"\N"), 3))
    (work / "subs.ass").write_text(STYLES + "\n".join(events) + "\n", encoding="utf-8-sig")

    # 4) Cắt cảnh + chuyển động nhẹ (lia) + chuyển cảnh (xfade)
    use_tr = plan.get("transitions", True) and len(shots) > 1
    T = T_DUR if use_tr else 0.0
    # Phóng bằng lanczos + làm nét nhẹ (nguồn hay chỉ 480p do đi qua Zalo) — đỡ mờ khi xem trên điện thoại
    vf = ("scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,"
          "setsar=1,fps=30,eq=brightness=0.02:saturation=1.08,unsharp=5:5:0.6:5:5:0.0")
    pans =["x='(iw-ow)*{p}':y='(ih-oh)/2'", "x='(iw-ow)*(1-{p})':y='(ih-oh)/2'",
            "x='(iw-ow)/2':y='(ih-oh)*{p}'", "x='(iw-ow)/2':y='(ih-oh)*(1-{p})'"]
    for k, s in enumerate(shots):
        sp = float(s.get("speed", 1.0))  # <1 = chạy chậm (vd. 0.75)
        L = s["dur"] + (T if k < len(shots) - 1 else 0.0)
        src = L * sp
        z = float(s.get("zoom", 1.0))     # >1 = phóng to giả làm góc máy khác (vd. 1.6)
        fx, fy = s.get("focus", [0.5, 0.5])  # tâm vùng phóng to, tỉ lệ 0–1 theo chiều ngang/dọc
        pre = f"setpts=PTS/{sp},"
        if z > 1.001:
            pre += f"crop=iw/{z}:ih/{z}:(iw-iw/{z})*{fx}:(ih-ih/{z})*{fy},"
        motion = ""
        if plan.get("motion", True):
            p = f"min(t/{L:.3f},1)"  # nằm trong '…' nên dấu phẩy không cần escape
            motion = ",scale=1166:2074:flags=lanczos,crop=1080:1920:" + pans[k % len(pans)].format(p=p)
        rd.run([rd.FFMPEG, "-y", "-ss", f"{s['start']:.3f}", "-t", f"{src:.3f}", "-i", s["clip"], "-an",
                "-vf", pre + vf + motion + f",tpad=stop_mode=clone:stop_duration={L:.2f}", "-t", f"{L:.3f}",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
                str(work / f"shot_{k:03d}.mp4")])
        print(f"  cảnh {k + 1}/{len(shots)}: {Path(s['clip']).name} @{s['start']}s ({s['dur']}s)", flush=True)
    if use_tr:
        inputs, chain, prev, off = [], [], "0:v", 0.0
        for k in range(len(shots)):
            inputs += ["-i", f"shot_{k:03d}.mp4"]
        for k in range(1, len(shots)):
            off += shots[k - 1]["dur"]
            tr = TRANSITIONS[(k - 1) % len(TRANSITIONS)]
            lab = f"x{k}"
            chain.append(f"[{prev}][{k}:v]xfade=transition={tr}:duration={T}:offset={off:.3f}[{lab}]")
            prev = lab
            sfx_events.append(("whoosh", max(off - 0.12, 0)))
        rd.run([rd.FFMPEG, "-y", *inputs, "-filter_complex", ";".join(chain), "-map", f"[{prev}]",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "broll.mp4"], cwd=work)
    else:
        (work / "list.txt").write_text("".join(f"file 'shot_{k:03d}.mp4'\n" for k in range(len(shots))), encoding="utf-8")
        rd.run([rd.FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "broll.mp4"], cwd=work)

    # 5) Âm thanh: giọng + nhạc nền (tự hạ khi có giọng) + hiệu ứng → stereo 48 kHz
    mix_wav = build_mix(plan, total, voice_track, sr, sfx_events)
    sf.write(work / "mix.wav", mix_wav, 48000)
    cmd = [rd.FFMPEG, "-y", "-i", "broll.mp4", "-i", "mix.wav"]
    af = "[1:a]loudnorm=I=-14:TP=-1.5:LRA=11,aformat=channel_layouts=stereo[a]"
    shutil.copytree(vo.FONTS_DIR, work / "fonts", dirs_exist_ok=True)
    # Icon động (emoji Noto) bật lên phía trên phụ đề, xen trái/phải
    vchain, base = [], "0:v"
    for i, (emo, t_ic, d_ic) in enumerate(icon_events):
        png = emoji_png(emo)
        if not png:
            continue
        idx = 2 + len([c for c in cmd if c == "-loop"])
        cmd += ["-loop", "1", "-t", f"{d_ic:.2f}", "-i", str(png)]
        S, X, Y = 190, (330 if i % 2 else 750), 1255
        # kích thước cố định; "bật lên" = hiện dần + nảy từ dưới lên (ease-out) + nhún nhẹ
        vchain.append(f"[{idx}:v]format=rgba,scale={S}:{S},fade=t=in:st=0:d=0.15:alpha=1,"
                      f"fade=t=out:st={max(d_ic - 0.25, 0):.2f}:d=0.25:alpha=1,setpts=PTS+{t_ic:.3f}/TB[ic{i}]")
        dy = f"70*pow(max(0,1-(t-{t_ic:.3f})/0.28),2)+7*sin((t-{t_ic:.3f})*7)"
        vchain.append(f"[{base}][ic{i}]overlay=x='{X}-w/2':y='{Y}-h/2+{dy}':eof_action=pass:"
                      f"enable='between(t,{t_ic:.3f},{t_ic + d_ic:.3f})'[b{i}]")
        base = f"b{i}"
    vchain.append(f"[{base}]ass=subs.ass:fontsdir=fonts[v]")
    cmd += ["-filter_complex", ";".join(vchain) + f";{af}", "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}", "-ac", "2",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-maxrate", "14M", "-bufsize", "20M", "-ar", "48000", "-movflags", "+faststart", str(out.resolve())]
    rd.run(cmd, cwd=work)
    shutil.copy(work / "subs.ass", out.with_suffix(".ass"))
    shutil.rmtree(work, ignore_errors=True)
    print(f"Xong: {out} ({total:.1f}s, {len(shots)} cảnh)")


if __name__ == "__main__":
    main()
