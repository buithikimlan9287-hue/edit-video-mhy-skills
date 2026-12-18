"""Tạo giọng đọc (VieNeu-TTS) + phụ đề karaoke (.ass) từ kịch bản.

Kịch bản: file .txt UTF-8, mỗi dòng là một câu. Bọc từ khoá cần làm nổi bằng *dấu sao*,
ví dụ:  Chỉ cần *kiên trì* đăng bài mỗi ngày.
Dòng không có *từ khoá* thì tự chọn từ dài nhất trong mỗi cụm.

Ví dụ:
  python -I -X utf8 voiceover.py kich_ban.txt --out D:/.../output/du_an1 --voice "Ngọc Huyền"
  python -I -X utf8 voiceover.py kich_ban.txt --out ... --ref D:/.../giong_toi/mau_E.wav

Kết quả trong --out: voice.wav, timings.json, subs.ass
"""
import argparse
import json
import re
from pathlib import Path

import numpy as np
import soundfile as sf

GAP = 0.25          # giây nghỉ giữa các câu
WORDS_PER_CHUNK = 4  # số chữ mỗi lần hiện phụ đề

ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Phudu SemiBold,70,&H00FFFFFF,&H00FFFFFF,&H00141414,&H96000000,0,0,0,0,100,100,1,0,1,5,3,2,70,70,430,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
# Font: Phudu (thư mục fonts/ của skill). Từ khoá: Phudu Black, vàng (#FFD54A -> BGR &H4AD5FF), to hơn ~1.25 lần
FONTS_DIR = Path(__file__).resolve().parent.parent / "fonts"
HL_ON = r"{\fnPhudu Black\c&H4AD5FF&\fs88}"
HL_OFF = r"{\r}"


def ts(t: float) -> str:
    h, rem = divmod(max(t, 0), 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def tokenize(line):
    """Tách câu thành token; cụm *từ khoá* (có thể nhiều tiếng, vd. *khẩu vị*) giữ nguyên là 1 token."""
    if isinstance(line, list):
        line = " ".join(line)
    return re.findall(r"\*[^*]+\*[,.;:!?]*|\S+", line)


def chunk_words(words, n=WORDS_PER_CHUNK):
    """words: câu (str) hoặc list chữ. Mỗi cụm ~n tiếng, ngắt ở dấu câu, không cắt đôi từ khoá."""
    chunks, cur, cnt = [], [], 0
    for w in tokenize(words):
        size = len(w.split())
        if cur and cnt + size > n + 1:
            chunks.append(cur)
            cur, cnt = [], 0
        cur.append(w)
        cnt += size
        if cnt >= n or re.search(r"[,.;:!?]$", w):
            chunks.append(cur)
            cur, cnt = [], 0
    if cur:
        if chunks and sum(len(x.split()) for x in cur) == 1:
            chunks[-1].extend(cur)
        else:
            chunks.append(cur)
    return chunks


def render_chunk(words):
    """Chỉ tô vàng các cụm đã đánh dấu *...* — cụm không có từ khoá thì để chữ trắng."""
    out = []
    for w in words:
        if w.startswith("*") and "*" in w[1:]:
            core, tail = w[1:].split("*", 1)
            out.append(f"{HL_ON}{core}{HL_OFF}{tail}")
        else:
            out.append(w.replace("*", ""))
    return " ".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--out", required=True)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--voice", help="Tên giọng có sẵn của VieNeu, vd. 'Ngọc Huyền'")
    g.add_argument("--ref", help="File wav 3–8 giây để nhân bản giọng")
    ap.add_argument("--denoise", type=int, default=0)
    a = ap.parse_args()

    from vieneu import Vieneu

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    lines = [l.strip() for l in Path(a.script).read_text(encoding="utf-8").splitlines() if l.strip()]

    tts = Vieneu(backend="onnx")
    kwargs = {}
    if a.ref:
        kwargs = {"ref_audio": a.ref, "denoise": bool(a.denoise)}
    elif a.voice:
        kwargs = {"voice": a.voice}

    pieces, timings, events, t = [], [], [], 0.0
    sr = None
    for i, line in enumerate(lines, 1):
        plain = line.replace("*", "")
        audio = np.asarray(tts.infer(plain, **kwargs), dtype=np.float32).reshape(-1)
        tmp = out / f"_tmp_{i}.wav"
        tts.save(audio, str(tmp))
        data, sr = sf.read(tmp, dtype="float32")
        tmp.unlink()
        if data.ndim > 1:
            data = data.mean(axis=1)
        dur = len(data) / sr
        timings.append({"index": i, "text": plain, "start": round(t, 3), "end": round(t + dur, 3)})

        chunks = chunk_words(line)
        total_chars = sum(len(" ".join(c)) for c in chunks)
        ct = t
        for c in chunks:
            cd = dur * len(" ".join(c)) / total_chars
            events.append(f"Dialogue: 0,{ts(ct)},{ts(ct + cd)},Sub,,0,0,0,,{render_chunk(c)}")
            ct += cd

        pieces.append(data)
        pieces.append(np.zeros(int(GAP * sr), dtype=np.float32))
        t += dur + GAP
        print(f"[{i}/{len(lines)}] {dur:.1f}s  {plain}", flush=True)

    sf.write(out / "voice.wav", np.concatenate(pieces), sr)
    (out / "timings.json").write_text(json.dumps(timings, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "subs.ass").write_text(ASS_HEADER + "\n".join(events) + "\n", encoding="utf-8-sig")
    print(f"Xong: {out/'voice.wav'} ({t:.1f}s), subs.ass, timings.json")


if __name__ == "__main__":
    main()
