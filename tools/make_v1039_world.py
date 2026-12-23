"""1.0.0.3.9 yeni dünya nesneleri için Klasik çizimler (Merdiven, Destek Kirişi, Halat kazığı). Mevcut Maden Desteği
(mine_support.png) çizimiyle aynı ahşap renkleri ve yumuşak kenar. Yeni tarz görseller 1.0.0.3.8 görselleri bitince.
Çalıştır: python tools/make_v1039_world.py -> assets/sprites/{ladder,support_beam,pit_rope}.png"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")


def palette():
    im = Image.open(os.path.join(SPR, "mine_support.png")).convert("RGBA")
    cols = sorted({im.getpixel((x, y))[:3] for x in range(im.width) for y in range(im.height)
                   if im.getpixel((x, y))[3] > 200}, key=lambda c: sum(c))
    n = len(cols)
    return [cols[0], cols[n // 4], cols[n // 2], cols[(3 * n) // 4], cols[-1]]


def grid(rows, pal):
    h, w = len(rows), max(len(r) for r in rows)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in pal:
                im.putpixel((x, y), pal[ch] + (255,))
    return im


def main():
    p = palette()
    pal = {"0": p[0], "1": p[1], "2": p[2], "3": p[3], "4": p[4], "r": (186, 150, 96), "R": (140, 104, 60),
           "s": (78, 78, 84), "S": (120, 120, 126)}
    ladder = [
        "01200000001200",
        "01200000001200",
        "01243333341200",
        "01211111111200",
        "01200000001200",
        "01200000001200",
        "01200000001200",
        "01243333341200",
        "01211111111200",
        "01200000001200",
        "01200000001200",
        "01200000001200",
        "01243333341200",
        "01211111111200",
        "01200000001200",
        "01200000001200",
        "01200000001200",
        "01243333341200",
        "01211111111200",
        "01200000001200",
        "01200000001200",
        "01200000001200",
        "01243333341200",
        "01211111111200",
        "01200000001200",
        "01200000001200"]
    lad = grid([r[:3] + r[3:11].replace("0", ".") + r[11:13] + "." for r in ladder], pal)
    beam = grid([
        "..444444444444..",
        ".33333333333333.",
        ".22222222222222.",
        ".11111111111111.",
        "......1243......",
        "......1243......",
        "......1243......",
        "......1243......",
        "......1243......",
        "......1243......",
        "......1243......",
        "......1243......",
        "......1243......",
        "......1243......",
        "......1243......",
        "......1243......",
        "......1243......",
        "......1243......",
        "......1243......",
        "......1243......",
        "......1243......",
        ".....112433.....",
        "....11122333....",
        "....00000000....",
    ], pal)
    rope = grid([
        "......14......",
        "......24......",
        "....rRRrr.....",
        "...rRrrRRr....",
        "...Rr..rRr....",
        "...rRrrRRr....",
        "....rRRrr.....",
        "......24......",
        "......24r.....",
        "......24.R....",
        "......24..r...",
        "......24..R...",
        "......24...r..",
        "....SSSSSS.R..",
        "...SssssssS.r.",
        "...ssssssss.R.",
        "....ssssss..r.",
    ], pal)
    for name, im in (("ladder", lad), ("support_beam", beam), ("pit_rope", rope)):
        im.save(os.path.join(SPR, name + ".png"), optimize=True)
        print(name, im.size)


if __name__ == "__main__":
    main()
