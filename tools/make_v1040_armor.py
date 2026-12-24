"""1.0.0.4: 24 diyar zırhının karakter üstündeki çizimi + silahların 16 açılı hâli + mermi ve yardımcı çizimleri.
Kaynak: eşya simgeleri (tools/make_v1040_gear.py) ve karakterin gövde katmanları. Çıktı:
  assets/fx/armor24.png  : satır = set (gear24 sırası), sütun = parça(3) × yön(4) × kare(3), hücre 16×28
  assets/fx/arms24.png   : satır = silah, sütun = 16 açı, hücre 24×24 (açı 0 = sağ, saat yönü tersine)
  assets/fx/shots24.png  : satır = biçim, sütun = 16 açı, hücre 16×16 (gri; element rengiyle boyanır)
Çalıştır: python tools/make_v1040_armor.py"""
import math
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from game.v1040 import gear24 as D   # noqa: E402

SPR = os.path.join(ROOT, "assets", "sprites")
OUT = os.path.join(ROOT, "assets", "fx")
DIRS = ("down", "up", "left", "right")
CW, CH = 16, 28


def lum(c):
    return c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11


def load(n):
    return Image.open(os.path.join(SPR, n + ".png")).convert("RGBA")


def ramp(ic):
    """Simgenin gövde rengi: en çok geçen renk ailesinin koyudan açığa dört tonu ve vurgu rengi."""
    cnt = {}
    for y in range(16):
        for x in range(16):
            c = ic.getpixel((x, y))
            if c[3] > 128:
                cnt[c[:3]] = cnt.get(c[:3], 0) + 1
    cs = sorted(cnt, key=lambda c: -cnt[c])
    dark = min(cs, key=lum)
    body = [c for c in cs if lum(c) > lum(dark) + 24] or cs
    main = body[0]

    def near(a, b):
        ha = [v / (max(a) or 1) for v in a]
        hb = [v / (max(b) or 1) for v in b]
        return sum((p - q) ** 2 for p, q in zip(ha, hb)) < 0.09
    fam = sorted([c for c in body if near(c, main)], key=lum)
    acc = [c for c in body if not near(c, main)]
    hi = tuple(min(255, int(v * 1.18 + 12)) for v in fam[-1])
    lo = tuple(int(v * 0.72) for v in fam[0])
    return dark, [lo, fam[0], main, fam[-1] if len(fam) > 1 else hi], (acc[0] if acc else hi)


def recolor(mask, r, dark, acc, kind):
    out = Image.new("RGBA", (CW, CH))
    px = {}
    for y in range(24):
        for x in range(16):
            c = mask.getpixel((x, y))
            if c[3] > 100:
                px[(x, y)] = lum(c)
    if not px:
        return out
    lo, hi = min(px.values()), max(px.values())
    y0, y1 = min(y for _x, y in px), max(y for _x, y in px)
    for (x, y), v in px.items():
        k = (v - lo) / max(1, hi - lo)
        edge = (x - 1, y) not in px or (x + 1, y) not in px or (x, y + 1) not in px
        c = r[3] if k > 0.8 else r[2] if k > 0.45 else r[1]
        if edge:
            c = r[1] if k > 0.6 else r[0]
        if kind == "chest" and (y == y0 or y == y1 - 1):
            c = acc if not edge else c
        if kind == "legs" and y == y0 + 1:
            c = acc if not edge else c
        out.putpixel((x, y + 4), c + (255,))
    if kind == "chest":                                     # orta süs
        xs = [x for x, y in px if y == (y0 + y1) // 2]
        if xs:
            m = (min(xs) + max(xs)) // 2
            for dx, dy in ((0, 0), (1, 0), (0, -1), (1, -1)):
                if (m + dx, (y0 + y1) // 2 + dy) in px:
                    out.putpixel((m + dx, (y0 + y1) // 2 + dy + 4), acc + (255,))
    return out


def helmet(ic, d, r, dark):
    """Miğfer simgesi başa oturur: önde yüz açık, arkada kapalı, yanda yalnız baktığı yön açık."""
    out = Image.new("RGBA", (CW, CH))
    px = {(x, y): ic.getpixel((x, y)) for y in range(16) for x in range(16) if ic.getpixel((x, y))[3] > 100}
    x0, x1 = min(x for x, _ in px), max(x for x, _ in px)
    y1 = max(y for _, y in px)
    cx = (x0 + x1 + 1) / 2.0
    oy = 14 - y1                                            # çene hizası (28'lik tuvalde)
    for (x, y), c in px.items():
        nx, ny = int(math.floor(x + 8 - cx + 0.5)), y + oy
        if 0 <= nx < CW and 0 <= ny < CH:
            out.putpixel((nx, ny), c)
    rows = {}
    for (x, y) in px:
        rows.setdefault(y, []).append(x)
    face = []
    for y, xs in rows.items():
        if y < y1 - 7:
            continue
        for x in range(min(xs) + 2, max(xs) - 1):
            c = px.get((x, y))
            nx, ny = int(math.floor(x + 8 - cx + 0.5)), y + oy
            if y >= y1 - 6 and 0 <= nx < CW and 0 <= ny < CH and (c is None or lum(c) <= lum(dark) + 14):
                face.append((nx, ny))
    dy = 0
    if face:
        dy = max(0, min(3, int(round(11.6 - sum(q[1] for q in face) / float(len(face))))))
    for nx, ny in face:
        if d == "down":
            out.putpixel((nx, ny), (0, 0, 0, 0))
        elif d == "up" or (d == "left" and nx > 8) or (d == "right" and nx < 7):
            out.putpixel((nx, ny), (r[2] if (nx + ny) % 5 else r[1]) + (255,))
        else:
            out.putpixel((nx, ny), (0, 0, 0, 0))
    if dy:
        o2 = Image.new("RGBA", out.size)
        o2.paste(out, (0, dy))
        out = o2
    return out


def rot(im, size, deg):
    """En yakın komşuyla dönen piksel çizim; önce 4 kat büyütülür, sonra çoğunluk rengi alınır."""
    k = 4
    big = im.resize((im.width * k, im.height * k), 0)
    can = Image.new("RGBA", (size * k, size * k))
    can.paste(big, ((size * k - big.width) // 2, (size * k - big.height) // 2))
    can = can.rotate(deg, resample=0)
    out = Image.new("RGBA", (size, size))
    for y in range(size):
        for x in range(size):
            cnt = {}
            for j in range(k):
                for i in range(k):
                    c = can.getpixel((x * k + i, y * k + j))
                    c = c if c[3] > 100 else (0, 0, 0, 0)
                    cnt[c] = cnt.get(c, 0) + 1
            c = max(cnt, key=lambda q: cnt[q])
            if c[3] == 0 and cnt[c] < k * k * 0.62:
                del cnt[c]
                c = max(cnt, key=lambda q: cnt[q])
            out.putpixel((x, y), c)
    return out


W, L, M, K = (255, 255, 255, 255), (226, 226, 226, 255), (170, 170, 170, 255), (84, 84, 84, 255)


def shape(n):
    im = Image.new("RGBA", (16, 16))
    P = im.putpixel

    def rows(txt, ox, oy):
        for j, ln in enumerate(txt):
            for i, ch in enumerate(ln):
                c = {"#": K, "o": M, "+": L, "W": W}.get(ch)
                if c:
                    P((ox + i, oy + j), c)
    if n == "arrow":
        rows(["#o........##..", "+#oooooooo#W#.", "##++++++++#WW#", "+#oooooooo#W#.", "#o........##.."], 1, 5)
    elif n == "bolt":
        rows(["##.......##.", "o#ooooooo#W#", "o#+++++++#WW", "##.......##."], 2, 6)
    elif n == "shard":
        rows(["....#####...", "..##+WWW+##.", "##o++WWWWWW#", "..##oo+++##.", "....#####..."], 2, 5)
    elif n == "orb":
        rows(["..####..", ".#++++#.", "#+WWW++#", "#+WWW+o#", "#++W++o#", "#o+++oo#", ".#oooo#.", "..####.."], 4, 4)
    elif n == "stone":
        rows([".####.", "#+W+o#", "#WW++#", "#+++o#", "#ooo##", ".####."], 5, 5)
    elif n == "ball":
        rows(["......####..", "..o..#+WW+#.", "o..o#+WWWW+#", ".o.+#+WWWW+#", "o..o#++WW+o#", "..o..#o++o#.", "......####.."], 2, 5)
    elif n == "slash":
        rows(["###.......", ".#++##....", "..#WW+#...", "...#WW+#..", "....#WW+#.", "....#WW+#.", "....#WW+#.", "....#WW+#.",
              "...#WW+#..", "..#WW+#...", ".#++##....", "###......."], 3, 2)
    elif n == "star":
        rows([".....#.....", "....#W#....", "....#W#....", "#####W#####", "#+WWWWWWW+#", ".##+WWW+##.", "..#+WWW+#..",
              ".#+W+#+W+#.", ".#+##.##+#.", ".##.....##."], 3, 3)
    return im


SHAPES = ("arrow", "bolt", "shard", "orb", "stone", "ball", "slash", "star")


def main():
    os.makedirs(OUT, exist_ok=True)
    sets = [g["armor"]["id"] for g in D.GEAR.values()]
    sh = Image.new("RGBA", (CW * 36, CH * len(sets)))
    for j, s in enumerate(sets):
        for pi, part in enumerate(("helmet", "chest", "pants")):
            ic = load("icon_%s_%s" % (s, part))
            dark, r, acc = ramp(ic)
            for di, d in enumerate(DIRS):
                for f in range(3):
                    if part == "helmet":
                        im = helmet(ic, d, r, dark)
                    elif part == "chest":
                        im = recolor(load("pc_shirt_tunic_%s_%d" % (d, f)), r, dark, acc, "chest")
                    else:
                        im = recolor(load("pc_pants_%s_%d" % (d, f)), r, dark, acc, "legs")
                    sh.paste(im, ((pi * 12 + di * 3 + f) * CW, j * CH))
    sh.save(os.path.join(OUT, "armor24.png"), optimize=True)
    ws = [w["id"] for g in D.GEAR.values() for w in g["weapons"]]
    sh = Image.new("RGBA", (24 * 16, 24 * len(ws)))
    for j, w in enumerate(ws):
        ic = load("icon_" + w)
        for a in range(16):
            sh.paste(rot(ic, 24, a * 22.5 - 45), (a * 24, j * 24))      # simge sağ üste bakar
    sh.save(os.path.join(OUT, "arms24.png"), optimize=True)
    sh = Image.new("RGBA", (256, 16 * len(SHAPES)))
    for j, n in enumerate(SHAPES):
        im = shape(n)
        for a in range(16):
            sh.paste(rot(im, 16, a * 22.5) if a else im, (a * 16, j * 16))
    sh.save(os.path.join(OUT, "shots24.png"), optimize=True)
    # buz duvarı (Klasik); Yeni Tarz da aynı dili kullanır
    R = [(52, 96, 150), (96, 158, 214), (150, 206, 242), (206, 238, 255), (246, 253, 255)]
    im = Image.new("RGBA", (18, 26))
    for x0, w, h in ((1, 6, 17), (11, 6, 15), (5, 8, 24)):
        for y in range(h):
            k = max(0, 3 - y) if y < 4 else 0
            for x in range(k // 1 if k < w / 2 else w // 2 - 1, w - (k if k < w / 2 else w // 2 - 1)):
                e = x == (k if k < w / 2 else 0) or x == w - 1 - k or y == h - 1
                c = R[0] if e else R[4] if x == k + 1 and y < h * 0.6 else R[3] if x < w * 0.45 else R[2] if x < w * 0.75 else R[1]
                im.putpixel((x0 + x, 25 - (h - 1 - y)), c + (240,))
    im.save(os.path.join(SPR, "ice_wall24.png"))


if __name__ == "__main__":
    main()
