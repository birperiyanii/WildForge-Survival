"""1.0.0.3.9 maden katı biyomlarının yeni doğal nesneleri: Klasik (assets/sprites) ve Yeni Tarz
(assets/packs/yenitarz) çizimleri. Bugünkü nesnelerden boyanarak türetilir; Yeni Tarz'da koyu dış hat.
Çalıştırma: python tools/make_v1039_cave.py [--sheet çıktı.png]"""

import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from make_v1037_items import recolor, outline   # noqa: E402

SPR = os.path.join(ROOT, "assets", "sprites")
YT = os.path.join(ROOT, "assets", "packs", "yenitarz")

PLAN = {
    # ad: (kaynak, renk rampası koyudan açığa)
    "fossil_rock": ("mineral_rock", [(110, 98, 80), (160, 146, 118), (204, 192, 160), (236, 228, 204)]),
    "bone_pile": ("ash_pile", [(150, 140, 118), (198, 188, 162), (230, 222, 200), (250, 246, 232)]),
    "petrified_tree": ("dead_tree", [(70, 68, 72), (112, 108, 110), (150, 146, 144), (186, 182, 176)]),
    "salt_crystal": ("crystal_cluster", [(196, 160, 172), (230, 200, 210), (246, 228, 234), (255, 250, 252)]),
    "star_shard_rock": ("crystal_cluster", [(150, 110, 30), (220, 170, 50), (255, 214, 96), (255, 244, 190)]),
    "rust_scrap": ("mineral_rock", [(80, 40, 24), (140, 70, 38), (186, 104, 56), (220, 146, 90)]),
    "bug_mound": ("clay_deposit", [(70, 46, 30), (110, 74, 46), (146, 104, 66), (178, 136, 92)]),
}


def _open(d, n):
    p = os.path.join(d, n + ".png")
    return Image.open(p).convert("RGBA") if os.path.exists(p) else None


def cobweb(n=18, yeni=False):
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = (n - 1) / 2.0
    col = (236, 236, 240, 210) if not yeni else (244, 244, 250, 235)
    import math
    for k in range(8):
        a = k * math.pi / 4 + 0.2
        d.line((c, c, c + math.cos(a) * c, c + math.sin(a) * c), fill=col)
    for r in (2.6, 5.2, 7.8):
        pts = []
        for k in range(9):
            a = k * math.pi / 4 + 0.2
            pts.append((c + math.cos(a) * r, c + math.sin(a) * r))
        d.line(pts, fill=col)
    if yeni:
        im = outline(im)
    return im


def build():
    out = {}
    for name, (src, ramp) in PLAN.items():
        k = _open(SPR, src)
        kk = recolor(k, ramp, mode="all")
        kk.save(os.path.join(SPR, name + ".png"))
        y = _open(YT, src)
        yy = recolor(y, ramp, mode="all") if y is not None else outline(recolor(k, ramp, mode="all"))
        yy.save(os.path.join(YT, name + ".png"))
        out[name] = (kk, yy)
    k, y = cobweb(), cobweb(yeni=True)
    k.save(os.path.join(SPR, "cobweb.png"))
    y.save(os.path.join(YT, "cobweb.png"))
    out["cobweb"] = (k, y)
    return out


def sheet(out, path, sc=6):
    cw = 40 * sc
    im = Image.new("RGBA", (cw * len(out), 2 * 44 * sc), (40, 38, 44, 255))
    for i, (k, (a, b)) in enumerate(out.items()):
        for j, s in enumerate((b, a)):
            s2 = s.resize((s.width * sc, s.height * sc), Image.NEAREST)
            im.paste(s2, (i * cw + (cw - s2.width) // 2, j * 44 * sc + (44 * sc - s2.height) // 2), s2)
    im.save(path)


if __name__ == "__main__":
    o = build()
    if "--sheet" in sys.argv:
        sheet(o, sys.argv[sys.argv.index("--sheet") + 1])
