"""Tạo bộ âm thanh tự tổng hợp (không vướng bản quyền) vào thư mục assets/ của skill:
  whoosh.wav  — tiếng "vút" chuyển cảnh
  pop.wav     — tiếng "pop" khi chú thích / tiêu đề hiện
  ding.wav    — tiếng "ting" khi hiện CTA
  music_nhe.wav — nhạc nền piano + pad nhẹ nhàng, 76 BPM, ~70 giây

Chạy 1 lần:  python -I -X utf8 make_audio_assets.py
"""
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt

SR = 44100
OUT = Path(__file__).resolve().parent.parent / "assets"
rng = np.random.default_rng(7)


def t_axis(sec):
    return np.arange(int(sec * SR)) / SR


def norm(x, peak=0.9):
    return (x / (np.abs(x).max() + 1e-9) * peak).astype(np.float32)


def reverb(x, sec=1.6, mix=0.25):
    n = int(sec * SR)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / (SR * sec / 5))
    ir = sosfilt(butter(2, 4000, "low", fs=SR, output="sos"), ir)
    wet = fftconvolve(x, ir)[: len(x)]
    wet = wet / (np.abs(wet).max() + 1e-9) * np.abs(x).max()
    return (1 - mix) * x + mix * wet


def stereo(x, width=0.0):
    if width == 0:
        return np.stack([x, x], axis=1)
    d = int(0.012 * SR)
    r = np.r_[np.zeros(d), x[:-d]]
    return np.stack([x, (1 - width) * x + width * r], axis=1)


# ---------------- SFX ----------------
def whoosh(sec=0.55):
    n = int(sec * SR)
    noise = rng.standard_normal(n)
    # quét dải tần từ thấp lên cao: trộn 4 băng lọc theo thời gian
    bands = [(200, 600), (500, 1500), (1200, 3500), (3000, 8000)]
    filt = [sosfilt(butter(2, b, "band", fs=SR, output="sos"), noise) for b in bands]
    pos = np.linspace(0, len(bands) - 1, n)
    out = np.zeros(n)
    for i, f in enumerate(filt):
        out += f * np.clip(1 - np.abs(pos - i), 0, 1)
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    env *= np.linspace(0.6, 1.0, n)
    return norm(reverb(out * env, 0.6, 0.2), 0.8)


def pop(sec=0.18):
    t = t_axis(sec)
    f = 900 * np.exp(-t * 18) + 260
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-t * 32)
    x[: int(0.002 * SR)] += rng.standard_normal(int(0.002 * SR)) * 0.3
    return norm(x, 0.8)


def ding(sec=2.2):
    t = t_axis(sec)
    f0 = 1318.5  # E6
    x = sum(a * np.sin(2 * np.pi * f0 * r * t) * np.exp(-t * d)
            for r, a, d in [(1, 1.0, 2.2), (2.0, 0.35, 3.5), (2.76, 0.25, 5), (5.4, 0.08, 8)])
    x[: int(0.003 * SR)] *= np.linspace(0, 1, int(0.003 * SR))
    return norm(reverb(x, 1.2, 0.2), 0.75)


# ---------------- Nhạc nền ----------------
def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def piano(freq, sec, vel=1.0):
    t = t_axis(sec)
    x = sum(a * np.sin(2 * np.pi * freq * h * t) * np.exp(-t * (1.6 + h * 1.2))
            for h, a in [(1, 1.0), (2, 0.45), (3, 0.18), (4, 0.08)])
    att = int(0.004 * SR)
    x[:att] *= np.linspace(0, 1, att)
    return x * vel


def pad(freqs, sec):
    t = t_axis(sec)
    x = sum(np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t + 0.3) for f in freqs)
    env = np.minimum(1, t / 0.6) * np.minimum(1, (sec - t) / 0.6)
    return x * env


def music(total=70.0, bpm=76):
    beat = 60 / bpm
    bar = 4 * beat
    # C – G – Am – F  |  F – G – Em – Am  (nhẹ, ấm)
    prog = [(60, [60, 64, 67]), (55, [55, 59, 62]), (57, [57, 60, 64]), (53, [53, 57, 60]),
            (53, [53, 57, 60]), (55, [55, 59, 62]), (52, [52, 55, 59]), (57, [57, 60, 64])]
    n = int((total + 3) * SR)
    L = np.zeros(n)
    t0, k = 0.0, 0
    while t0 < total:
        root, chord = prog[k % len(prog)]
        i = int(t0 * SR)
        p = pad([midi(m) for m in chord], bar + 0.6) * 0.05
        L[i:i + len(p)] += p[: n - i]
        b = piano(midi(root - 12), bar, 0.35)
        L[i:i + len(b)] += b[: n - i]
        arp = [chord[0] + 12, chord[1] + 12, chord[2] + 12, chord[1] + 12,
               chord[0] + 24, chord[2] + 12, chord[1] + 12, chord[2] + 12]
        for j, m in enumerate(arp):
            tj = t0 + j * beat / 2
            vel = 0.22 if j % 2 else 0.3
            if (k + j) % 7 == 6:
                continue  # chừa khoảng nghỉ cho tự nhiên
            s = piano(midi(m), 1.6, vel)
            ii = int(tj * SR)
            L[ii:ii + len(s)] += s[: n - ii]
        t0 += bar
        k += 1
    L = sosfilt(butter(2, 5500, "low", fs=SR, output="sos"), L)
    L = reverb(L, 2.2, 0.3)[: int(total * SR)]
    fade = int(2.0 * SR)
    L[:fade] *= np.linspace(0, 1, fade)
    L[-fade:] *= np.linspace(1, 0, fade)
    return norm(L, 0.7)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sf.write(OUT / "whoosh.wav", stereo(whoosh(), 0.5), SR)
    sf.write(OUT / "pop.wav", stereo(pop()), SR)
    sf.write(OUT / "ding.wav", stereo(ding(), 0.4), SR)
    sf.write(OUT / "music_nhe.wav", stereo(music(), 0.6), SR)
    print("Đã tạo:", ", ".join(p.name for p in sorted(OUT.glob("*.wav"))))


if __name__ == "__main__":
    main()
