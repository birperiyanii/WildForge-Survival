"""Kullanıcının efekt sayfalarındaki 6 karelik animasyonları fxa_<tür>_<kare>.png olarak çıkarır.
fx_sheet1.jpg: beyaz zemin (beyaz -> saydamlık dönüşümü, parıltılar yumuşak kalır).
fx_sheet2.png: gri gürültülü zemin (sheetcut ile)."""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from sheetcut import extract

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "source")
OUT = os.path.join(ROOT, "assets", "source", "yeni_pack")          # "Yeni" doku paketi
CLASSIC = os.path.join(ROOT, "assets", "sprites")
COLS1 = [(40, 260), (260, 470), (470, 680), (680, 890), (890, 1100), (1100, 1320)]
ROWS1 = {"slash": (62, 205), "magic": (256, 390), "dust": (440, 545), "heal": (612, 705)}
COLS2 = [(i * 192, (i + 1) * 192) for i in range(6)]
ROWS2 = {"fire": (40, 145), "splash": (185, 285), "wind": (325, 425), "fog": (470, 565), "explosion": (606, 720)}
TUNE2 = {"fire": dict(peel=6, peel_sat=75, peel_hi=200), "explosion": dict(warm_min=6, peel=2)}
SIZE = 64


def white_to_alpha(c):
    """Beyaz zemini saydamlığa çevirir (GIMP 'renkten saydamlık' gibi)."""
    a = c.astype(float) / 255.0
    alpha = np.clip((1.0 - a.min(2)) * 3.2, 0, 1)        # parıltı: renk korunur, beyazlık saydamlığa döner
    alpha[alpha < 0.08] = 0
    rgb = np.clip(a * 0.92, 0, 1)                          # biraz koyulaştır: yeşil/koyu zeminde de seçilsin
    out = np.dstack([rgb * 255, alpha * 255]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def norm(frames):
    """Tüm kareler aynı ölçekte (en büyük kareye göre) SIZE x SIZE tuvale ortalanır: animasyon titremez."""
    bbs = [f.getbbox() for f in frames]
    W = max(b[2] - b[0] for b in bbs if b)
    H = max(b[3] - b[1] for b in bbs if b)
    s = SIZE / float(max(W, H))
    out = []
    for f, b in zip(frames, bbs):
        cv = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
        if b:
            g = f.crop(b)
            g = g.resize((max(1, round(g.width * s)), max(1, round(g.height * s))), Image.LANCZOS)
            # yatayda ortala, dikeyde kare kutusundaki yerini koru
            cy = ((b[1] + b[3]) / 2.0 - f.height / 2.0) * s
            cv.paste(g, ((SIZE - g.width) // 2, int(SIZE / 2 + cy - g.height / 2)), g)
        out.append(cv)
    return out


def main():
    s1 = np.array(Image.open(os.path.join(SRC, "fx_sheet1.jpg")).convert("RGB"))
    n = 0
    for kind, (y0, y1) in ROWS1.items():
        frames = [white_to_alpha(s1[y0:y1, x0:x1]) for x0, x1 in COLS1]
        for i, f in enumerate(norm(frames)):
            f.save(os.path.join(OUT, "fxa_%s_%d.png" % (kind, i)))
            n += 1
    s2 = np.array(Image.open(os.path.join(SRC, "fx_sheet2.png")).convert("RGB"))
    for kind, (y0, y1) in ROWS2.items():
        frames = []
        for x0, x1 in COLS2:
            kw = dict(peel=3)
            kw.update(TUNE2.get(kind, {}))
            f = extract(s2, (x0, y0, x1, y1), crop=False, **kw)
            frames.append(f)
        for i, f in enumerate(norm(frames)):
            f.save(os.path.join(OUT, "fxa_%s_%d.png" % (kind, i)))
            n += 1
    # asa mermisi: büyü küresi karesi, klasik mermi boyutunda
    orb = Image.open(os.path.join(OUT, "fxa_magic_1.png"))
    orb = orb.crop(orb.getbbox())
    orb.resize(Image.open(os.path.join(CLASSIC, "proj_staff.png")).size, Image.LANCZOS).save(
        os.path.join(OUT, "proj_staff.png"))
    print("%d efekt karesi yazıldı" % n)


if __name__ == "__main__":
    main()
