"""Nghe thử nhiều giọng VieNeu với biểu cảm ([cười], [thở dài], [hắng giọng]) để chọn giọng mặc định.

Ví dụ:
  python -I -X utf8 voice_test.py --out D:/.../output/thu_giong --voices "Ngọc Huyền" "Trúc Ly" --ref D:/.../mau_E.wav
"""
import argparse
from pathlib import Path

from vieneu import Vieneu

TEXT = ("Làm nghề chưng yến, nhưng khách VIP nhất nhà mình lại không trả đồng nào. [cười] "
        "Đó chính là ông tướng áo vàng này đây! "
        "[thở dài] Cả ngày chưng yến cho khách, tối về cứ tưởng được nằm nghỉ cơ.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--voices", nargs="*", default=["Ngọc Huyền", "Trúc Ly", "Đoan Trang", "Mai Anh"])
    ap.add_argument("--ref", nargs="*", default=[])
    ap.add_argument("--temperature", type=float, default=0.95)
    ap.add_argument("--text", default=TEXT)
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    tts = Vieneu(backend="onnx")
    jobs = [(v, {"voice": v}) for v in a.voices] + [(f"nhanban_{Path(r).stem}", {"ref_audio": r, "denoise": False}) for r in a.ref]
    for name, kw in jobs:
        audio = tts.infer(a.text, temperature=a.temperature, **kw)
        f = out / f"{name.replace(' ', '_')}.wav"
        tts.save(audio, str(f))
        print(f"  {f.name}", flush=True)


if __name__ == "__main__":
    main()
