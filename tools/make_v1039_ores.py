"""1.0.0.3.9 cevherlerin ham eşya ikonları (kullanıcı onayı "Önerilen olsun", örnek
v1.0.0.3.9/cevher-gorsel/cevher-ornek.png): kayadan kopmuş, cevherin kendi rengi baskın parça; değerli taşlar
kaya matrisinden çıkan kristal uçları. Ayrıca tariflerdeki "Herhangi bir meyve" ikonu.
Çalıştırma: python tools/make_v1039_ores.py"""
import os
import random
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")
OUT = (40, 25, 47)
STONE = [(70, 68, 74), (104, 100, 108), (134, 130, 138)]
ORES = [  # (ikon adı, rampa, tür)
    ("copper_ore", [(120, 56, 30), (176, 92, 46), (220, 132, 70), (246, 186, 120)], "nug"),
    ("tin_ore", [(110, 112, 118), (150, 152, 160), (190, 192, 200), (226, 228, 234)], "nug"),
    ("coal", [(18, 16, 20), (38, 34, 40), (62, 58, 66), (96, 92, 104)], "lump"),
    ("iron_ore", [(96, 50, 40), (138, 78, 58), (170, 112, 92), (200, 160, 148)], "nug"),
    ("silver_ore", [(130, 136, 150), (176, 182, 196), (214, 220, 232), (248, 250, 255)], "nug"),
    ("gold_ore", [(150, 100, 20), (210, 156, 40), (246, 204, 70), (255, 240, 160)], "nug"),
    ("raw_diamond", [(80, 150, 190), (130, 200, 230), (190, 236, 250), (240, 252, 255)], "gem"),
    ("raw_emerald", [(20, 90, 40), (40, 140, 60), (90, 196, 100), (170, 236, 170)], "gem"),
    ("raw_ruby", [(110, 16, 30), (170, 30, 46), (220, 70, 80), (250, 150, 150)], "gem"),
    ("raw_sapphire", [(20, 40, 120), (36, 70, 180), (80, 120, 230), (160, 190, 250)], "gem"),
    ("raw_amethyst", [(70, 30, 110), (110, 56, 170), (150, 100, 210), (200, 160, 240)], "gem"),
    ("obsidian", [(14, 8, 22), (34, 22, 50), (64, 46, 92), (120, 100, 170)], "lump"),
    ("crystal_ore", [(70, 110, 170), (110, 160, 220), (170, 210, 245), (230, 245, 255)], "gem"),
    ("raw_starstone", [(120, 90, 30), (190, 150, 50), (240, 210, 90), (255, 246, 190)], "gem"),
]


def _outline(im):
    px = im.load()
    o = im.copy()
    po = o.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            if px[x, y][3] == 0 and any(0 <= x + a < w and 0 <= y + b < h and px[x + a, y + b][3]
                                        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                po[x, y] = OUT + (255,)
    return o


def raw_icon(ramp, kind, seed):
    r = random.Random(seed)
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    if kind in ("nug", "lump"):
        blobs = [(8, 9, 4.6), (4.5, 10.5, 2.8), (11.5, 11, 2.6)] if kind == "nug" else [(8, 9, 5.6), (11.5, 11.5, 3)]
        for y in range(16):
            for x in range(16):
                for (cx, cy, rr) in blobs:
                    d = ((x - cx) ** 2 + ((y - cy) * 1.15) ** 2) ** 0.5
                    if d <= rr:
                        sh = (cx - x) * 0.6 + (cy - y) * 0.8 + r.uniform(-0.8, 0.8)
                        i = 0 if sh < -1.4 else (1 if sh < 0.2 else (2 if sh < 1.6 else 3))
                        px[x, y] = ramp[i] + (255,)
                        break
        if kind == "nug":
            for _ in range(5):
                x, y = r.randrange(3, 13), r.randrange(6, 14)
                if px[x, y][3]:
                    px[x, y] = STONE[r.randrange(3)] + (255,)
    else:
        for y in range(16):
            for x in range(16):
                d = ((x - 8) ** 2 + ((y - 12) * 1.6) ** 2) ** 0.5
                if d <= 5.5:
                    px[x, y] = STONE[0 if y > 13 else (1 if x > 8 else 2)] + (255,)
        for (bx, h, w) in ((6, 9, 2), (9, 11, 2), (11, 6, 1), (4, 5, 1)):
            for k in range(h):
                for j in range(w):
                    x, y = bx + j, 12 - k
                    if 0 <= y < 16:
                        i = 3 if (j == 0 and k > h - 3) else (2 if j == 0 else 1)
                        if k == h - 1:
                            i = 3
                        px[x, y] = ramp[i] + (255,)
            px[bx + w - 1 if w > 1 else bx, 12] = ramp[0] + (255,)
    return _outline(im)


def berries():
    """Herhangi bir meyve: çilek, yaban mersini ve üzüm tanelerinden küçük bir yığın."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    balls = [(5, 10, 2.6, [(140, 20, 30), (200, 40, 50), (240, 110, 110)]),
             (10.5, 10.5, 2.6, [(30, 40, 110), (60, 80, 170), (130, 150, 220)]),
             (8, 6.5, 2.4, [(70, 30, 90), (120, 60, 150), (180, 120, 210)])]
    for (cx, cy, rr, ramp) in balls:
        for y in range(16):
            for x in range(16):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if d <= rr:
                    sh = (cx - x) + (cy - y)
                    px[x, y] = (ramp[0] if sh < -1 else (ramp[1] if sh < 1.4 else ramp[2])) + (255,)
    for (x, y) in ((8, 3), (8, 4), (9, 3)):
        px[x, y] = (60, 130, 50, 255)
    return _outline(im)


def main():
    for i, (name, ramp, kind) in enumerate(ORES):
        raw_icon(ramp, kind, i).save(os.path.join(SPR, "icon_%s.png" % name))
    berries().save(os.path.join(SPR, "icon_any_berry.png"))


if __name__ == "__main__":
    main()
    sys.exit(0)
