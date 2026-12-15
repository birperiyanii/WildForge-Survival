"""v0.4.0 pixel art üreticisi: yeni canlılar, nadir varyantlar, NPC meslek kıyafetleri, köy yapıları,
ağıl eşyaları ve ikonlar.  Çalıştırma: python tools/make_v040.py  (make_sprites.py'den sonra)

Bütün görseller özgündür ve bu dosyadaki kodla üretilir (lisans sorunu yoktur). Stil: 0.0.6 Beta kimliği —
üç çeyrek üstten bakış, sol üstten ışık, seçici ana hat, 5–6 tonluk rampalar."""

import colorsys
import os
import sys
import zlib

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixelart import (Canvas, ramp, hexc, LEAF, LEAF_DARK, BARK, STONE, WOOD, BERRY, FIRE, SKIN, HAIR,  # noqa
                      SHIRT, PANTS, CLOTH, BLUE, GOLD, FUR_GREY, FUR_BROWN, FUR_ORANGE, FUR_TAN, MUSH_BROWN,
                      MUSH_RED, WHITE, GRASS_BLADE)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "sprites")
OUT_IMG = {}
K = hexc("15151c")


def save(name, c):
    OUT_IMG[name] = c.img if isinstance(c, Canvas) else c


def quad(c, r, body, head, legs, leg_len, frame, tail=None, ears=None, extra=None, leg_r=None):
    bx, by, brx, bry = body
    hx, hy, hr = head
    c.shadow(bx, by + bry + leg_len - 0.5, brx + 1, 1.6, 75)
    lr = leg_r or r
    for i, lx in enumerate(legs):
        off = (1 if (i % 2) ^ frame else -1)
        c.rect(lx + off * 0.5, by + bry - 2, lx + off * 0.5 + 1, by + bry + leg_len - 1, lr[1])
        c.put(lx + off * 0.5, by + bry + leg_len - 1, lr[0])
    if tail:
        tail(c)
    c.blob(bx, by, brx, bry, r, light=0.55)
    c.blob(hx, hy, hr, hr * 0.85, r, light=0.62)
    if ears:
        ears(c)
    if extra:
        extra(c)
    c.outline(0.5)


# ==================================================================================== canlılar
HORSE = ramp("2e1a10", "4f2d18", "74431f", "985c2c", "b97a44", "d79e68")
CAMEL = ramp("5a4426", "7e6238", "a3824e", "c4a46a", "dcc088", "efdcaa")
HEDGE = ramp("2a1e16", "45332a", "64503e", "86705a", "a8927a")
TOAD = ramp("2a1438", "44205a", "623082", "8448a8", "aa70cc", "d2a8ec")
CRAB = ramp("1c1618", "2e2628", "463a3a", "5e5050", "7a6a68")
CROW = ramp("0c0c12", "18181f", "26262f", "383844", "50505e")
VULT = ramp("2a1c14", "44301f", "60462e", "806040", "9e7e58")
BRASS = ramp("3a2408", "6a4410", "9e6c1c", "cc9a34", "eccb6a", "fff0b0")


def horse(f):
    c = Canvas(30, 26, 71)
    quad(c, HORSE, (13, 13, 8.5, 4.5), (25.5, 6.5, 3.0), (7, 9, 17, 19), 8, f,
         tail=lambda c: (c.line(5, 11, 2, 18, HAIR[1]), c.line(4, 11, 1, 17, HAIR[2])),
         ears=lambda c: (c.line(19, 11, 23, 6, HORSE[3]), c.line(20, 12, 24, 7, HORSE[2]), c.line(21, 12, 24, 8, HORSE[3]),
                         c.put(24, 3, HORSE[2]), c.put(25, 3, HORSE[1])),
         extra=lambda c: ([c.put(19 + i // 2, 6 + i, HAIR[1 + i % 2]) for i in range(6)],
                          c.rect(27, 7, 28, 8, HORSE[4]), c.put(26, 5, K), c.put(28, 8, HORSE[0])),
         leg_r=HORSE)
    return c


def camel(f):
    c = Canvas(30, 28, 72)
    quad(c, CAMEL, (13, 15, 8, 4.2), (26, 7, 2.6), (8, 10, 17, 19), 9, f,
         tail=lambda c: c.line(5, 14, 3, 19, CAMEL[1]),
         ears=lambda c: (c.blob(13, 10, 4, 3.5, CAMEL, light=0.65), c.line(20, 13, 24, 7, CAMEL[3]),
                         c.line(21, 14, 25, 8, CAMEL[2]), c.put(25, 4, CAMEL[2])),
         extra=lambda c: (c.put(26, 6, K), c.rect(27, 8, 28, 8, CAMEL[4]), c.hline(9, 17, 12, CAMEL[5])),
         leg_r=CAMEL)
    return c


def hedgehog(f):
    c = Canvas(15, 10, 73)
    c.shadow(7, 9, 6, 1.2)
    c.blob(7, 6, 5.2, 3.2, HEDGE, light=0.5)
    for x in range(2, 12, 2):
        c.put(x, 2 + (x // 2 + f) % 2, HEDGE[4])
        c.put(x + 1, 3, HEDGE[1])
    c.blob(12, 7, 2.2, 1.8, FUR_TAN, light=0.7)
    c.put(14, 7, K)
    c.put(12, 6, K)
    for lx in (4, 9):
        c.put(lx + f, 9, HEDGE[0])
    c.outline(0.55)
    return c


def spore_toad(f):
    c = Canvas(15, 12, 74)
    c.shadow(7, 11, 6, 1.2)
    c.blob(7, 7.5 - f * 0.5, 5.5, 3.4, TOAD, light=0.6)
    c.blob(10.5, 5.5 - f * 0.5, 2.6, 2.2, TOAD, light=0.7)
    for x, y in ((4, 6), (7, 5), (6, 8), (9, 7)):
        c.put(x, y - f * 0.5, hexc("8ef0d8"))
    c.put(11, 4 - f, hexc("fff0a0"))
    c.put(12, 5, K)
    c.rect(2, 10, 4, 10, TOAD[1])
    c.rect(9, 10, 11, 10, TOAD[1])
    c.outline(0.55)
    return c


def lava_crab(f):
    c = Canvas(19, 12, 75)
    c.shadow(9, 11, 8, 1.2)
    for k, (ex, ey) in enumerate(((2, 10), (4, 11), (14, 11), (16, 10))):
        c.line(9, 7, ex + (f if k % 2 else -f), ey, CRAB[1])
    c.blob(9.5, 6.5, 6.2, 3.6, CRAB, light=0.55)
    for x, y in ((6, 5), (8, 6), (11, 5), (12, 7), (9, 4)):
        c.put(x, y, FIRE[3])
    c.put(10, 6, FIRE[4])
    c.blob(2.5, 5 - f, 2, 1.6, CRAB, light=0.6)
    c.blob(16.5, 5 + f, 2, 1.6, CRAB, light=0.6)
    c.put(8, 3, FIRE[5]); c.put(11, 3, FIRE[5])
    c.outline(0.5)
    return c


def bird(r, w, h, f, head=None, beak=hexc("e0b040"), stand=True):
    c = Canvas(w, h, 76)
    cx = w / 2.0
    if stand:
        c.shadow(cx, h - 1, w / 2 - 2, 1)
        c.blob(cx - 1, h - 6.5 - f, w / 2 - 2.5, 2.8, r, light=0.55)
        hc = head or r
        c.blob(cx + 2.8, h - 9 - f, 2.1, 1.9, hc, light=0.65)
        c.put(int(cx + 5), h - 9 - f, beak)
        c.put(int(cx + 3), h - 10 - f, K)
        c.line(1, h - 6 - f, 3, h - 5 - f, r[1])
        c.vline(int(cx - 1), h - 3, h - 2, hexc("504030"))
        c.vline(int(cx + 1), h - 3, h - 2, hexc("504030"))
        c.line(int(cx - 3), h - 7 - f, int(cx + 1), h - 6 - f, r[3])
    else:
        c.blob(cx, h / 2.0 + 1, 3, 1.8, r, light=0.6)
        c.blob(cx + 2.6, h / 2.0, 1.6, 1.5, head or r, light=0.7)
        c.put(int(cx + 4), int(h / 2.0), beak)
        if f == 0:
            c.line(int(cx - 1), int(h / 2), int(cx - 4), 0, r[2]); c.line(int(cx + 1), int(h / 2), int(cx - 1), 0, r[3])
        else:
            c.line(int(cx - 1), int(h / 2) + 1, int(cx - 4), h - 1, r[2]); c.line(int(cx), int(h / 2) + 1,
                                                                                 int(cx - 2), h - 1, r[3])
    c.outline(0.55)
    return c


def clockwork(f, broken=False):
    c = Canvas(19, 13, 77)
    R = BRASS if not broken else ramp("2a2622", "403a34", "5a5248", "766c60", "928878", "aaa090")
    c.shadow(9, 12, 8, 1.2)
    for k, (ex, ey) in enumerate(((2, 11), (5, 12), (13, 12), (16, 11))):
        c.line(9, 8, ex + (0 if broken else (f if k % 2 else -f)), ey, R[1])
    c.blob(9.5, 7, 6.5, 3.8, R, light=0.6)
    c.hline(4, 15, 7, R[1])
    for x, y in ((7, 5), (11, 5), (9, 4)):
        c.put(x, y, R[5])
    # dişli
    c.blob(9.5, 4.5, 2.2, 2.2, STONE, light=0.7, noise=0)
    for dx, dy in ((0, -3), (0, 3), (-3, 0), (3, 0)):
        c.put(9 + dx, 4 + dy, STONE[3])
    c.blob(16.5, 7, 2, 1.8, R, light=0.7)
    c.put(17, 6, hexc("ff6040") if not broken else hexc("404040"))
    c.outline(0.5)
    if broken:
        c.img = c.img.rotate(-12, resample=Image.NEAREST, expand=False)
    return c


def carcass():
    c = Canvas(16, 8, 78)
    c.shadow(8, 7, 7, 1.2, 60)
    c.blob(8, 4.5, 6, 2.4, ramp("4a1418", "6e2026", "8e3a3a", "a85a50", "c47c6c"), light=0.5)
    for x in (5, 7, 9, 11):
        c.vline(x, 2, 4, CLOTH[3])
    c.outline(0.55)
    return c


def make_creatures():
    for f in (0, 1):
        save("horse_%d" % f, horse(f))
        save("camel_%d" % f, camel(f))
        save("hedgehog_%d" % f, hedgehog(f))
        save("spore_toad_%d" % f, spore_toad(f))
        save("lava_crab_%d" % f, lava_crab(f))
        save("crow_%d" % f, bird(CROW, 12, 11, f, beak=hexc("3a3a40")))
        save("vulture_%d" % f, bird(VULT, 16, 14, f, head=ramp("8a6a6a", "b48e8a", "d8b0aa", "f0d0c8"),
                                    beak=hexc("e8d0a0")))
        save("songbird_%d" % f, bird(ramp("4a3010", "7a5420", "b0802c", "e0b040", "f8dc80"), 10, 8, f,
                                     head=ramp("6a4a20", "9a7038", "c49a56"), stand=False))
        save("clockwork_beetle_%d" % f, clockwork(f))
    save("clockwork_beetle_broken", clockwork(0, True))
    save("carcass", carcass())


# ---------------------------------------------------------------------------- varyantlar (yeniden renklendirme)
def recolor(img, mode):
    im = img.copy()
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0 or (a < 200 and r < 30 and g < 30):
                continue
            hh, ll, ss = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
            if mode in ("white", "snow", "pale"):
                ll = 0.35 + ll * 0.75
                ss *= 0.15
            elif mode in ("black", "dark"):
                ll *= 0.55
                ss *= 0.6 if mode == "black" else 1.1
                if mode == "dark":
                    hh = 0.02
            elif mode in ("silver", "grey"):
                ss *= 0.12
                ll = 0.2 + ll * 0.85
            elif mode == "gold":
                hh = 0.13
                ss = min(1.0, ss * 0.5 + 0.55)
                ll = min(0.85, ll * 1.15)
            elif mode in ("cinnamon", "red", "bay"):
                hh = 0.04 if mode != "bay" else 0.05
                ss = min(1.0, ss * 1.2 + 0.15)
                ll = ll * (0.8 if mode == "bay" else 1.0)
            elif mode == "blue":
                hh = 0.6
                ss = min(1.0, ss + 0.3)
            elif mode in ("glow", "bright", "prism"):
                hh = (hh + 0.42) % 1.0 if mode != "bright" else hh
                ss = min(1.0, ss + 0.35)
                ll = min(0.9, ll * 1.25 + 0.08)
            elif mode == "wind":
                ll = 0.4 + ll * 0.7
                ss = 0.25
                hh = 0.58
            elif mode == "spotted":
                pass
            r2, g2, b2 = colorsys.hls_to_rgb(hh, max(0, min(1, ll)), max(0, min(1, ss)))
            px[x, y] = (int(r2 * 255), int(g2 * 255), int(b2 * 255), a)
    if mode == "spotted":
        for (x, y) in ((4, 5), (6, 7), (8, 5), (5, 6)):
            if x < w and y < h and px[x, y][3] > 200:
                px[x, y] = (240, 236, 226, 255)
    return im


def make_variants():
    sys.path.insert(0, ROOT)
    from game.ecosystem import ECO
    for kind, d in ECO.items():
        for vid, _n, _ch, _b in d.get("variants", []):
            for f in (0, 1):
                src = OUT_IMG.get("%s_%d" % (kind, f))
                path = os.path.join(OUT, "%s_%d.png" % (kind, f))
                if src is None and os.path.exists(path):
                    src = Image.open(path).convert("RGBA")
                if src is None:
                    continue
                save("%s@%s_%d" % (kind, vid, f), recolor(src, vid))


# ==================================================================================== NPC'ler
LOOKS = {
    "farmer": {"shirt": ramp("1f3a14", "2e5a1e", "45802a", "62a03a", "88c058"), "pants": ramp("2a1e12", "44301e", "60462a", "7e5e3a"),
               "hat": "straw"},
    "hunter": {"shirt": ramp("2a2214", "443a22", "5e5432", "7a7046", "9a9060"), "pants": ramp("1e1a12", "302a1e", "443c2c", "5c523e"),
               "hat": "hood_green"},
    "fisher": {"shirt": ramp("10284a", "1c3e6e", "2c5a96", "4478b8", "6c9ad6"), "pants": PANTS, "hat": "rain"},
    "smith": {"shirt": ramp("2e2e34", "46464e", "62626c", "80808a", "a0a0aa"), "pants": PANTS, "hat": "band",
              "apron": ramp("2a1a10", "3e2818", "553822", "6e4a2e")},
    "carpenter": {"shirt": ramp("4a200a", "7a3612", "a8521e", "c8702e", "e09450"), "pants": PANTS, "hat": "cap_red",
                  "apron": ramp("3a2a1a", "5a4028", "7a5838", "9a744a")},
    "miner": {"shirt": ramp("30302e", "4a4a46", "66665e", "84847a", "a4a498"), "pants": ramp("1e1c1a", "302c28", "46403a", "5e564e"),
              "hat": "helmet"},
    "merchant": {"shirt": ramp("2a1040", "421a64", "5e2a8a", "7c44aa", "a070c8"), "pants": PANTS, "hat": "turban",
                 "sash": GOLD},
    "healer": {"shirt": ramp("8a8a82", "b8b8ae", "dcdcd0", "f0f0e6", "ffffff"), "pants": ramp("3a4a3a", "4e624e", "667e66", "80987e"),
               "hat": "hood_white"},
    "cook": {"shirt": ramp("8a8a82", "b8b8ae", "dcdcd0", "f0f0e6", "ffffff"), "pants": PANTS, "hat": "chef"},
    "crafter": {"shirt": ramp("0e3a3a", "1a5656", "287474", "3a9494", "5ab4b0"), "pants": PANTS, "hat": None,
                "scarf": BERRY},
    "guard": {"shirt": ramp("2a2c34", "464a56", "666c7a", "8a909e", "b4bac6"), "pants": ramp("2a1414", "441e1e", "602a2a", "7c3838"),
              "hat": "helm"},
    "ash_guide": {"shirt": ramp("1a1818", "2a2626", "3c3636", "524a48", "6a605c"), "pants": ramp("1a1818", "2a2626", "3c3636", "524a48"),
                  "hat": "hood_ash", "skin": ramp("4a3a34", "6e5a50", "94786a", "b89a88", "d2b8a6")},
    "glow_sage": {"shirt": ramp("0c1438", "142058", "1e307c", "2e46a0", "4864c0"), "pants": ramp("0c1438", "142058", "1e307c", "2e46a0"),
                  "hat": "mush_glow"},
}


def person(direction, frame, look):
    shirt, pants = look["shirt"], look["pants"]
    skin = look.get("skin", SKIN)
    hair = HAIR

    def fn(c):
        c.shadow(8, 22, 6, 1.8, 80)
        step = (0, 1, -1)[frame]
        if direction in ("down", "up"):
            c.rect(5, 17, 7, 21 - max(0, step), pants[2]); c.rect(9, 17, 11, 21 - max(0, -step), pants[2])
            c.rect(5, 21 - max(0, step), 7, 21 - max(0, step), hexc("3a2a20"))
            c.rect(9, 21 - max(0, -step), 11, 21 - max(0, -step), hexc("3a2a20"))
        else:
            c.rect(6 + step, 17, 8 + step, 21, pants[2]); c.rect(8 - step, 17, 10 - step, 21, pants[1])
            c.hline(6 + step, 9 + step, 21, hexc("3a2a20")); c.hline(8 - step, 11 - step, 21, hexc("2a1e18"))
        c.box(4, 11, 11, 17, shirt, top=0.65, front=0.55, top_h=2)
        c.hline(4, 11, 16, pants[3])
        if look.get("apron") and direction != "up":
            ap = look["apron"]
            c.rect(5, 12, 10, 17, ap[2]); c.hline(5, 10, 12, ap[3]); c.vline(5, 12, 17, ap[1])
        if look.get("sash"):
            for i in range(6):
                c.put(4 + i + (0 if direction != "left" else 0), 11 + i, look["sash"][3])
        if look.get("scarf"):
            c.hline(5, 10, 11, look["scarf"][2]); c.put(9, 12, look["scarf"][3])
        swing = step
        if direction in ("down", "up"):
            c.rect(3, 12 + swing, 3, 15 + swing, skin[3]); c.rect(12, 12 - swing, 12, 15 - swing, skin[3])
            c.rect(3, 11 + swing, 3, 12 + swing, shirt[2]); c.rect(12, 11 - swing, 12, 12 - swing, shirt[2])
        else:
            ax = 7 + swing
            c.rect(ax, 12, ax + 1, 15, shirt[1]); c.put(ax, 16, skin[3])
        c.blob(8, 7, 5.2, 5, skin, light=0.62, noise=0.02)
        if direction == "up":
            c.blob(8, 6.5, 5.4, 5, hair, light=0.5, noise=0.05)
        elif direction == "down":
            c.blob(8, 4.2, 5.4, 3.2, hair, light=0.55, noise=0.05)
            c.put(3, 6, hair[2]); c.put(13, 6, hair[2])
            c.put(6, 8, hexc("1c1c28")); c.put(10, 8, hexc("1c1c28"))
            c.put(6, 7, hexc("ffffff")); c.put(10, 7, hexc("ffffff"))
            c.put(8, 10, skin[1])
        else:
            right = direction == "right"
            c.blob(8 - (1 if right else -1), 4.6, 5.2, 3.6, hair, light=0.55, noise=0.05)
            ex = 10 if right else 6
            c.put(ex, 8, hexc("1c1c28")); c.put(ex, 7, hexc("ffffff"))
        hat(c, look.get("hat"), direction)
        c.outline(0.5)
    return fn


def hat(c, kind, direction):
    if not kind:
        return
    if kind == "straw":
        Y = ramp("6a5420", "a08440", "d0b460", "ecd488", "fff0b8")
        c.hline(1, 14, 4, Y[2]); c.hline(2, 13, 5, Y[1]); c.rect(5, 1, 10, 3, Y[3]); c.hline(5, 10, 3, BERRY[2])
    elif kind in ("hood_green", "hood_white", "hood_ash"):
        R = {"hood_green": ramp("142a14", "1e401e", "2c5a2c", "3e763a", "5a9450"),
             "hood_white": ramp("9a9a90", "c4c4b8", "e4e4d8", "f6f6ee", "ffffff"),
             "hood_ash": ramp("201c1c", "322c2c", "463e3c", "5c5250", "74686a")}[kind]
        c.blob(8, 4.5, 5.8, 3.8, R, light=0.55, noise=0.03)
        if direction == "up":
            c.blob(8, 7, 5.6, 4.6, R, light=0.5, noise=0.03)
        else:
            c.vline(2, 5, 10, R[1]); c.vline(14, 5, 10, R[1])
        if kind == "hood_green":
            c.line(12, 2, 15, 0, BERRY[3])
        if kind == "hood_ash":
            c.put(8, 1, FIRE[3])
    elif kind == "rain":
        Y = ramp("6a5000", "a88000", "e0b010", "f8d84a", "fff090")
        c.hline(1, 14, 4, Y[2]); c.rect(4, 1, 11, 3, Y[3]); c.hline(4, 11, 1, Y[4])
    elif kind == "band":
        c.hline(3, 13, 4, BERRY[1])
    elif kind == "cap_red":
        c.rect(4, 1, 11, 3, BERRY[2]); c.hline(4, 11, 1, BERRY[3])
        if direction == "right":
            c.hline(11, 14, 4, BERRY[1])
        elif direction == "left":
            c.hline(1, 4, 4, BERRY[1])
        elif direction == "down":
            c.hline(4, 11, 4, BERRY[1])
    elif kind == "helmet":
        Y = ramp("5a4000", "8e6a08", "c8980e", "f0c830", "fff090")
        c.blob(8, 3.5, 5.4, 3, Y, light=0.6, noise=0)
        c.hline(2, 14, 5, Y[1])
        if direction != "up":
            c.blob(8 if direction == "down" else (11 if direction == "right" else 5), 3, 1.3, 1.3,
                   ramp("fff0a0", "ffffd8", "ffffff"), light=0.9, noise=0)
    elif kind == "turban":
        c.blob(8, 3.5, 5.4, 3.0, ramp("3a2a6a", "5a3ea0", "7a58c8", "a084e0", "c8b0f4"), light=0.6, noise=0.02)
        c.put(8, 2, GOLD[3]); c.put(8, 1, GOLD[4])
    elif kind == "chef":
        c.rect(5, 0, 11, 4, CLOTH[3]); c.blob(8, 1.5, 4, 2, WHITE, light=0.9, noise=0); c.hline(4, 12, 4, CLOTH[2])
    elif kind == "helm":
        S = ramp("2a2c34", "4a4e5a", "70768a", "9aa0b0", "c8ccd8", "eef0f6")
        c.blob(8, 4, 5.6, 3.6, S, light=0.62, noise=0)
        c.hline(2, 14, 6, S[1])
        c.vline(8, 0, 2, BERRY[2])
        if direction == "down":
            c.vline(8, 6, 8, S[2])
    elif kind == "mush_glow":
        G = ramp("0a3a4a", "0e5a70", "1a88a0", "34b8c8", "7ae8f0", "d0fcff")
        c.blob(8, 3, 6.2, 3.2, G, light=0.7, noise=0.02)
        for x in (5, 8, 11):
            c.put(x, 2, G[5])


def make_npcs():
    for prof, look in LOOKS.items():
        for d in ("down", "up", "right"):
            for f in range(3):
                c = Canvas(16, 24, 1)
                person(d, f, look)(c)
                save("npc_%s_%s_%d" % (prof, d, f), c)
                if d == "right":
                    l_ = Canvas(16, 24, 1)
                    l_.img = c.img.transpose(0)
                    save("npc_%s_left_%d" % (prof, f), l_)


# ==================================================================================== köy yapıları
PLANK = ramp("3a2412", "5a3a1e", "7a5430", "9a7044", "b88c5c", "d4ac7c")
DARKWOOD = ramp("24160e", "3a2414", "52341e", "6a462a", "86603c", "a07a50")
BRICK = ramp("3a3a44", "54545e", "70707c", "8e8e9a", "aeaeba", "ccccd6")
ADOBE = ramp("6a4a2a", "8e6a40", "b08a58", "ccaa74", "e2c696", "f2dcb4")
ROOF_RED = ramp("3a1010", "5e1a18", "862a22", "a8402e", "c86040", "e08a5a")
ROOF_BLUE = ramp("101a34", "1a2a50", "283e70", "385690", "5274b0", "7896cc")
THATCH = ramp("4a3610", "6e5420", "927232", "b49248", "d0b062", "e8cc88")
LEAFR = ramp("102a14", "1a401c", "265a26", "347830", "4c963e", "6cb454")
SNOWR = ramp("8a9aae", "aebccc", "ccd8e4", "e2eaf2", "f4f8fc", "ffffff")
BASALT = ramp("141214", "201c20", "2e282c", "3e3638", "524848", "6a5e5c")
MUSHCAP = ramp("1a2a5a", "24408a", "3060b0", "4a88d0", "78b4ec", "b4e0ff")
STEM = ramp("8a8270", "aaa290", "c8c0aa", "e0d8c4", "f2ecdc")
AUTUMN_R = ramp("4a1a08", "7a2e0c", "a84612", "cc6a1c", "e8902e", "f8b860")

HOUSE_STYLES = {
    "wood": {"wall": PLANK, "roof": ROOF_RED, "walltype": "plank"},
    "farm": {"wall": PLANK, "roof": THATCH, "walltype": "plank", "rooftype": "thatch"},
    "tree": {"wall": DARKWOOD, "roof": LEAFR, "walltype": "plank", "tree": True},
    "autumn": {"wall": PLANK, "roof": AUTUMN_R, "walltype": "plank"},
    "oasis": {"wall": ADOBE, "roof": ADOBE, "walltype": "adobe", "rooftype": "flat"},
    "cabin": {"wall": DARKWOOD, "roof": DARKWOOD, "walltype": "log", "snow": True},
    "mountain": {"wall": BRICK, "roof": ROOF_BLUE, "walltype": "brick", "snow": True},
    "stilt": {"wall": DARKWOOD, "roof": THATCH, "walltype": "plank", "rooftype": "thatch", "stilt": True},
    "stone": {"wall": BRICK, "roof": ROOF_RED, "walltype": "brick"},
    "jungle": {"wall": DARKWOOD, "roof": LEAFR, "walltype": "plank", "rooftype": "thatch", "stilt": True},
    "ash": {"wall": BASALT, "roof": BASALT, "walltype": "brick", "rooftype": "flat", "glowcrack": True},
    "glow": {"wall": STEM, "roof": MUSHCAP, "walltype": "stem", "rooftype": "mushroom"},
}


def window(c, x, y, lit=True):
    c.rect(x, y, x + 4, y + 4, hexc("2a1a10"))
    col = hexc("ffd46a") if lit else hexc("3a4a5a")
    c.rect(x + 1, y + 1, x + 3, y + 3, col)
    c.put(x + 2, y + 1, hexc("2a1a10")); c.put(x + 2, y + 3, hexc("2a1a10"))
    c.put(x + 1, y + 2, hexc("2a1a10")); c.put(x + 3, y + 2, hexc("2a1a10"))
    if lit:
        c.put(x + 1, y + 1, hexc("fff4c0"))


def walls(c, x0, y0, x1, y1, R, kind):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            v = 0.5 + 0.1 * (1 - (x - x0) / max(1, x1 - x0)) - 0.15 * ((y - y0) / max(1, y1 - y0))
            c.put(x, y, c._shade(R, x, y, v + (c.rng.random() - 0.5) * 0.06))
    if kind == "plank":
        for y in range(y0 + 3, y1 + 1, 4):
            c.hline(x0, x1, y, R[1])
        for x in range(x0 + 7, x1, 9):
            for y in range(y0, y1 + 1, 8):
                c.vline(x + (y // 8) % 3, y, min(y1, y + 3), R[1])
    elif kind == "log":
        for y in range(y0 + 1, y1 + 1, 3):
            c.hline(x0, x1, y, R[1]); c.hline(x0, x1, y - 1, R[3])
            c.put(x0, y - 1, R[4]); c.put(x1, y - 1, R[4])
    elif kind == "brick":
        for y in range(y0 + 2, y1 + 1, 3):
            c.hline(x0, x1, y, R[1])
            off = 0 if (y // 3) % 2 else 3
            for x in range(x0 + off, x1, 6):
                c.vline(x, y - 2, y - 1, R[1])
    elif kind == "adobe":
        c.speckle(x0, y0, x1, y1, [R[2], R[4]], (x1 - x0) * (y1 - y0) // 14)
    elif kind == "stem":
        for x in range(x0 + 2, x1, 4):
            c.vline(x, y0, y1, R[2])


def roof(c, x0, x1, ytop, ybot, R, kind=None, snow=False):
    for y in range(ytop, ybot + 1):
        t = (y - ytop) / max(1, ybot - ytop)
        inset = int((1 - t) * (x1 - x0) * 0.22) if kind != "flat" else 0
        for x in range(x0 + inset, x1 - inset + 1):
            v = 0.72 - 0.35 * t + 0.08 * (1 - (x - x0) / max(1, x1 - x0))
            col = c._shade(R, x, y, v + (c.rng.random() - 0.5) * 0.05)
            c.put(x, y, col)
        if kind == "thatch" and y % 2 == 0:
            for x in range(x0 + inset, x1 - inset + 1, 3):
                c.put(x, y, R[1])
        elif kind not in ("flat",) and y % 3 == 0:
            for x in range(x0 + inset + (y % 6 == 0) * 2, x1 - inset, 5):
                c.put(x, y, R[1])
    c.hline(x0, x1, ybot, R[0])
    c.hline(x0 + 1, x1 - 1, ybot - 1, R[2])
    if snow:
        for y in range(ytop, ytop + 4):
            t = (y - ytop) / max(1, ybot - ytop)
            inset = int((1 - t) * (x1 - x0) * 0.22)
            for x in range(x0 + inset, x1 - inset + 1):
                if c.rng.random() < 0.92 - (y - ytop) * 0.2:
                    c.put(x, y, SNOWR[4 if y == ytop else 3])
        for x in range(x0, x1 + 1, 3):
            c.put(x, ybot, SNOWR[4])


def house(style, lvl2=False):
    st = HOUSE_STYLES[style]
    W, H = 48, 52
    c = Canvas(W, H, 100 + zlib.crc32(style.encode()) % 50)
    c.shadow(24, 49, 22, 3, 80)
    base = 48
    lift = 9 if st.get("stilt") else 0
    if st.get("tree"):
        c.rect(19, 10, 29, base, BARK[2]); c.vline(19, 10, base, BARK[1]); c.vline(29, 10, base, BARK[3])
        c.blob(24, 9, 22, 9, LEAF, light=0.55)
    wy0, wy1 = 26 - lift, base - lift
    if st.get("stilt"):
        for x in (6, 15, 32, 41):
            c.rect(x, wy1, x + 1, base, DARKWOOD[2]); c.vline(x, wy1, base, DARKWOOD[1])
        c.rect(3, wy1 - 1, 44, wy1 + 1, PLANK[3]); c.hline(3, 44, wy1 + 1, PLANK[1])
        c.rect(21, wy1 + 2, 26, base, PLANK[2])
        for y in range(wy1 + 3, base, 2):
            c.hline(21, 26, y, PLANK[1])
    if st.get("rooftype") == "mushroom":
        walls(c, 10, wy0 - 2, 37, wy1, STEM, "stem")
        c.blob(24, 15, 23, 13, MUSHCAP, light=0.6)
        for x, y in ((12, 10), (20, 6), (30, 8), (36, 14), (16, 16), (27, 13)):
            c.blob(x, y, 2, 1.6, ramp("b4e0ff", "d8f2ff", "ffffff"), light=0.9, noise=0)
        c.hline(4, 44, 25, MUSHCAP[1])
    else:
        walls(c, 5, wy0, 42, wy1, st["wall"], st["walltype"])
        c.vline(5, wy0, wy1, st["wall"][1]); c.vline(42, wy0, wy1, st["wall"][1])
        ry0 = 6 - lift if not st.get("rooftype") == "flat" else 18 - lift
        if st.get("rooftype") == "flat":
            c.rect(3, ry0, 44, wy0, st["roof"][3]); c.hline(3, 44, ry0, st["roof"][4]); c.hline(3, 44, wy0, st["roof"][1])
            for x in range(4, 44, 5):
                c.rect(x, ry0 - 2, x + 2, ry0, st["roof"][4])
        else:
            roof(c, 1, 46, max(0, ry0), wy0 + 1, st["roof"], st.get("rooftype"), st.get("snow"))
    # kapı ve pencereler
    dy0 = wy1 - 15
    c.rect(20, dy0, 27, wy1, DARKWOOD[1])
    c.rect(21, dy0 + 1, 26, wy1, DARKWOOD[3])
    c.vline(23, dy0 + 1, wy1, DARKWOOD[2]); c.put(25, dy0 + 8, GOLD[3])
    c.hline(20, 27, dy0, DARKWOOD[0])
    window(c, 9, wy0 + 6)
    window(c, 33, wy0 + 6)
    if st.get("glowcrack"):
        for x, y in ((8, wy0 + 14), (14, wy0 + 18), (36, wy0 + 15), (40, wy0 + 9)):
            c.line(x, y, x + 2, y + 3, FIRE[3])
    if lvl2:
        for x0 in (8, 32):                     # çiçek kasaları
            c.rect(x0, wy0 + 11, x0 + 6, wy0 + 12, PLANK[2])
            for x in range(x0, x0 + 7, 2):
                c.put(x, wy0 + 10, BERRY[3] if x % 4 else hexc("f0e060"))
        c.rect(36, 1 if not st.get("rooftype") == "flat" else 12, 39, 10, BRICK[2])   # baca
        c.hline(36, 39, 1 if not st.get("rooftype") == "flat" else 12, BRICK[4])
        c.rect(29, dy0 + 2, 30, dy0 + 4, GOLD[3])                                      # fener
    c.outline(0.5)
    return c


def well(oasis=False):
    c = Canvas(30, 32 if oasis else 30, 120)
    h = c.h
    c.shadow(15, h - 3, 13, 2.5)
    R = ADOBE if oasis else STONE
    c.blob(15, h - 8, 12, 5.5, R, light=0.6)
    c.blob(15, h - 9, 8.5, 3.2, ramp("10233f", "1d3f6e", "2d62a0", "5a95cc"), light=0.5, noise=0)
    if oasis:
        c.rect(3, 4, 26, 6, BERRY[2]); c.hline(3, 26, 4, BERRY[3])
        for x in range(3, 27, 4):
            c.rect(x, 4, x + 1, 6, hexc("f0e0b0"))
        c.vline(4, 6, h - 9, PLANK[2]); c.vline(25, 6, h - 9, PLANK[2])
    else:
        c.vline(5, 6, h - 10, PLANK[2]); c.vline(24, 6, h - 10, PLANK[2])
        roof(c, 2, 27, 1, 8, ROOF_RED)
        c.hline(6, 23, 10, PLANK[1]); c.vline(15, 10, 14, hexc("8a7a60"))
        c.rect(13, 14, 17, 17, PLANK[3])
    c.outline(0.5)
    return c


def totem(kind):
    if kind == "v_brazier":
        c = Canvas(16, 22, 121)
        c.shadow(8, 20, 6, 1.5)
        c.rect(6, 10, 9, 20, BASALT[2]); c.blob(8, 9, 6, 3, BASALT, light=0.6)
        c.blob(8, 6, 3.5, 4, FIRE, light=0.7, noise=0.1); c.blob(8, 4, 1.8, 2.5, FIRE, light=0.9, noise=0)
    elif kind == "v_glowtotem":
        c = Canvas(18, 32, 122)
        c.shadow(9, 30, 6, 1.5)
        c.rect(7, 12, 10, 30, STEM[2]); c.vline(7, 12, 30, STEM[1])
        c.blob(9, 10, 8, 6, MUSHCAP, light=0.75)
        for x, y in ((5, 8), (9, 6), (13, 9)):
            c.put(x, y, hexc("ffffff"))
    else:
        c = Canvas(14, 32, 123)
        c.shadow(7, 30, 5, 1.5)
        c.rect(4, 4, 9, 30, BARK[3]); c.vline(4, 4, 30, BARK[1]); c.vline(9, 4, 30, BARK[4])
        for y, col in ((8, BERRY[2]), (16, hexc("f0c040")), (24, hexc("3a9a5a"))):
            c.hline(4, 9, y, col); c.put(5, y - 2, K); c.put(8, y - 2, K)
        c.line(1, 3, 6, 6, BERRY[3]); c.line(12, 3, 7, 6, hexc("f0c040"))
    c.outline(0.5)
    return c


def stall(style):
    cols = {"wood": (BERRY[2], hexc("f4efe2")), "mushroom": (hexc("c06a20"), hexc("f8dca0")),
            "oasis": (hexc("2a6ab0"), hexc("f0e0b0")), "ash": (hexc("3a3436"), FIRE[3]),
            "glow": (hexc("2e46a0"), hexc("7ae8f0"))}[style]
    c = Canvas(34, 30, 124)
    c.shadow(17, 27, 15, 2.5)
    c.box(3, 16, 30, 26, PLANK, top=0.7, front=0.4, top_h=3)
    for x, col in ((7, BERRY[3]), (11, hexc("f0c040")), (15, hexc("6ab64a")), (21, hexc("e07a28")),
                   (25, hexc("c88aff"))):
        c.blob(x, 16, 1.8, 1.4, ramp(*["%02x%02x%02x" % tuple(int(v * k) for v in col[:3]) for k in (0.5, 0.8, 1.0)]),
               light=0.7, noise=0)
    c.vline(3, 4, 26, DARKWOOD[2]); c.vline(30, 4, 26, DARKWOOD[2])
    for x in range(1, 33):
        col = cols[0] if (x // 4) % 2 else cols[1]
        c.vline(x, 2, 7, col)
        c.put(x, 8 if x % 4 < 2 else 7, col)
    c.hline(1, 32, 2, K)
    if style == "mushroom":
        c.blob(26, 14, 2.5, 1.5, MUSH_RED, light=0.7, noise=0)
    c.outline(0.5)
    return c


def board():
    c = Canvas(18, 24, 125)
    c.shadow(9, 22, 7, 1.5)
    c.vline(3, 8, 22, DARKWOOD[2]); c.vline(14, 8, 22, DARKWOOD[2])
    c.box(1, 3, 16, 15, PLANK, top=0.65, front=0.5, top_h=1)
    for x, y in ((3, 6), (9, 5), (5, 10), (11, 10)):
        c.rect(x, y, x + 3, y + 3, CLOTH[3]); c.hline(x, x + 3, y + 1, CLOTH[1])
    c.put(4, 6, BERRY[2]); c.put(10, 5, BERRY[2])
    c.outline(0.5)
    return c


def barn(stone):
    R = BRICK if stone else ramp("3a1210", "5a1c16", "7a2a20", "9a3c2c", "b8563e", "d07a5a")
    c = Canvas(48, 44, 126)
    c.shadow(24, 41, 22, 3)
    walls(c, 4, 18, 43, 40, R, "brick" if stone else "plank")
    roof(c, 1, 46, 2, 19, DARKWOOD if not stone else ROOF_BLUE)
    c.rect(16, 24, 31, 40, DARKWOOD[2]); c.line(16, 24, 31, 40, PLANK[4]); c.line(31, 24, 16, 40, PLANK[4])
    c.rect(16, 24, 31, 24, PLANK[4])
    for x in (6, 36):
        c.box(x, 33, x + 6, 40, PLANK, top=0.7, front=0.45, top_h=2)
    c.outline(0.5)
    return c


def tower(stone):
    c = Canvas(32, 62, 127)
    c.shadow(16, 59, 13, 2.5)
    R = BRICK if stone else DARKWOOD
    if stone:
        walls(c, 8, 18, 23, 58, BRICK, "brick")
    else:
        for x in (7, 23):
            c.rect(x, 18, x + 2, 58, R[2]); c.vline(x, 18, 58, R[1])
        for y in range(24, 58, 9):
            c.line(9, y, 23, y + 8, R[3]); c.line(23, y, 9, y + 8, R[3])
    c.box(3, 14, 28, 22, PLANK, top=0.7, front=0.45, top_h=3)
    for x in range(4, 28, 3):
        c.vline(x, 8, 14, PLANK[3])
    c.hline(3, 28, 8, PLANK[2])
    roof(c, 2, 29, 0, 8, ROOF_RED if not stone else ROOF_BLUE)
    c.vline(16, 0, 1, BERRY[2])
    c.outline(0.5)
    return c


def vfence(stone):
    c = Canvas(16, 20, 128)
    c.shadow(8, 18, 7, 1.2)
    if stone:
        c.box(1, 8, 14, 18, STONE, top=0.7, front=0.42, top_h=3)
        for y in (12, 15):
            c.hline(1, 14, y, STONE[1])
    else:
        for x in (2, 6, 10, 13):
            h = 2 + (x * 7) % 3
            c.rect(x, h, x + 2, 18, PLANK[3]); c.vline(x, h, 18, PLANK[1])
            c.put(x + 1, h - 1, PLANK[4])
        c.hline(1, 15, 9, PLANK[1]); c.hline(1, 15, 14, PLANK[1])
    c.outline(0.55)
    return c


def crop(kind):
    c = Canvas(16, 14, 129)
    soil = ramp("2a1a10", "3e2818", "553822", "6e4a2e")
    c.rect(0, 6, 15, 13, soil[1])
    for y in (7, 10):
        c.hline(0, 15, y, soil[3])
    leaf = {"v_crop": GRASS_BLADE, "v_crop_glow": ramp("0a3a4a", "0e5a70", "1a88a0", "34b8c8", "7ae8f0"),
            "v_crop_ash": ramp("2a1a10", "4a2e14", "7a5020", "b07a30", "e0a848")}[kind]
    for x in range(1, 16, 3):
        for y in (8, 11):
            c.vline(x, y - 4, y, leaf[2]); c.put(x - 1, y - 3, leaf[3]); c.put(x + 1, y - 2, leaf[1])
            if kind == "v_crop":
                c.put(x, y - 5, hexc("f0d060"))
            else:
                c.put(x, y - 5, leaf[4])
    c.outline(0.6)
    return c


def banner(kind):
    c = Canvas(12, 32, 130)
    c.shadow(4, 30, 3, 1)
    c.vline(3, 1, 30, DARKWOOD[3]); c.vline(4, 1, 30, DARKWOOD[1])
    col = {"v_banner": ramp("5a1010", "8a1c1c", "b82c2c", "e04848"), "v_banner_ash": ramp("2a2626", "3c3636", "524a48", "f07a12"),
           "v_banner_glow": ramp("0e2a5a", "1a4a90", "2e70c0", "7ae8f0")}[kind]
    for y in range(3, 15):
        w = 7 - max(0, y - 11)
        c.hline(5, 5 + w, y, col[2] if y % 4 else col[1])
    c.put(8, 7, col[3]); c.put(7, 8, col[3]); c.put(9, 8, col[3])
    c.put(3, 0, GOLD[3])
    c.outline(0.5)
    return c


def make_village():
    for style in HOUSE_STYLES:
        save("vh_" + style, house(style))
        save("vh_%s_2" % style, house(style, True))
    save("v_well", well())
    save("v_oasis_well", well(True))
    for k in ("v_totem", "v_brazier", "v_glowtotem"):
        save(k, totem(k))
    for s in ("wood", "mushroom", "oasis", "ash", "glow"):
        save("v_stall_" + s, stall(s))
    save("v_board", board())
    save("v_barn_wood", barn(False))
    save("v_barn_stone", barn(True))
    save("v_tower_wood", tower(False))
    save("v_tower_stone", tower(True))
    save("v_fence_wood", vfence(False))
    save("v_fence_stone", vfence(True))
    for k in ("v_crop", "v_crop_glow", "v_crop_ash"):
        save(k, crop(k))
    for k in ("v_banner", "v_banner_ash", "v_banner_glow"):
        save(k, banner(k))


# ==================================================================================== ağıl eşyaları ve ikonlar
def fence(vertical=False):
    c = Canvas(16, 18, 131)
    if vertical:
        c.shadow(8, 16, 3, 1)
        c.rect(7, 0, 9, 16, PLANK[3]); c.vline(7, 0, 16, PLANK[1]); c.put(8, 0, PLANK[5])
        c.rect(6, 3, 10, 4, PLANK[2]); c.rect(6, 10, 10, 11, PLANK[2])
    else:
        c.shadow(8, 16, 7, 1)
        for x in (1, 13):
            c.rect(x, 4, x + 2, 16, PLANK[3]); c.vline(x, 4, 16, PLANK[1]); c.put(x + 1, 3, PLANK[5])
        c.rect(0, 7, 15, 8, PLANK[4]); c.hline(0, 15, 8, PLANK[2])
        c.rect(0, 12, 15, 13, PLANK[4]); c.hline(0, 15, 13, PLANK[2])
    c.outline(0.55)
    return c


def feeder(full):
    c = Canvas(20, 14, 132)
    c.shadow(10, 12, 9, 1.2)
    c.box(1, 4, 18, 12, PLANK, top=0.7, front=0.42, top_h=3)
    c.rect(3, 5, 16, 6, DARKWOOD[1])
    if full:
        for x in range(3, 17, 2):
            c.put(x, 5, GRASS_BLADE[3]); c.put(x + 1, 4, hexc("d0a030"))
        c.blob(9, 4.5, 2, 1, BERRY, light=0.7, noise=0)
    c.outline(0.55)
    return c


def trough(full):
    c = Canvas(20, 12, 133)
    c.shadow(10, 10, 9, 1.2)
    c.box(1, 3, 18, 10, STONE, top=0.7, front=0.4, top_h=3)
    c.rect(3, 4, 16, 5, ramp("10233f", "2d62a0", "5a95cc")[1] if full else STONE[1])
    if full:
        c.hline(5, 9, 4, hexc("8ab8e2"))
    c.outline(0.55)
    return c


def pet_bed():
    c = Canvas(18, 11, 134)
    c.shadow(9, 9, 8, 1.2)
    c.blob(9, 6, 8, 3.6, ramp("4a1a1a", "6e2a2a", "943c3c", "b85858", "d07a72"), light=0.6)
    c.blob(9, 5.5, 5, 2, ramp("8a7a60", "b0a080", "d0c4a4", "ece2c8"), light=0.7)
    c.outline(0.55)
    return c


def icon(name, fn):
    c = Canvas(16, 16, zlib.crc32(name.encode()) & 0xFF)
    fn(c)
    c.outline(0.5)
    save("icon_" + name, c)
    return c


def make_items():
    save("wood_fence", fence())
    save("wood_fence_v", fence(True))
    save("feeder", feeder(False))
    save("feeder_full", feeder(True))
    save("water_trough", trough(False))
    save("water_trough_full", trough(True))
    save("pet_bed", pet_bed())
    h = Canvas(7, 6, 3)
    for x, y in ((1, 0), (2, 0), (4, 0), (5, 0), (0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1),
                 (0, 2), (1, 2), (2, 2), (3, 2), (4, 2), (5, 2), (6, 2), (1, 3), (2, 3), (3, 3), (4, 3), (5, 3),
                 (2, 4), (3, 4), (4, 4), (3, 5)):
        h.put(x, y, hexc("ff5a78"))
    h.put(1, 1, hexc("ffc0cc"))
    save("fx_heart", h)
    icon("coin", lambda c: (c.blob(8, 8, 6, 6, GOLD, light=0.7, noise=0), c.blob(8, 8, 3.5, 3.5, GOLD, light=0.4, noise=0),
                            c.vline(8, 5, 11, GOLD[4])))
    FISH = ramp("1c3040", "2e5068", "4a7a96", "78a8c0", "b0d4e4")
    icon("raw_fish", lambda c: (c.blob(7, 8, 5.5, 3, FISH, light=0.65), c.line(12, 8, 15, 5, FISH[2]),
                                c.line(12, 8, 15, 11, FISH[2]), c.put(4, 7, K)))
    icon("cooked_fish", lambda c: (c.blob(7, 8, 5.5, 3, ramp("4a2a10", "7a4a1e", "a86e34", "d09a58", "ecc488"),
                                          light=0.6), c.line(12, 8, 15, 5, BARK[3]), c.line(12, 8, 15, 11, BARK[3]),
                                   c.put(4, 7, K), c.hline(5, 9, 9, BARK[1])))
    icon("fishing_rod", lambda c: (c.line(2, 14, 13, 2, BARK[3]), c.line(3, 14, 14, 2, BARK[2]),
                                   c.line(14, 2, 14, 12, CLOTH[2]), c.put(14, 13, BERRY[3]), c.rect(2, 12, 4, 14, BARK[1])))
    icon("saddle", lambda c: (c.blob(8, 8, 6.5, 4, ramp("3a1e0e", "5e3218", "844a26", "a86638", "c88a58"), light=0.6),
                              c.hline(3, 13, 9, GOLD[2]), c.rect(7, 11, 9, 15, CLOTH[1]), c.put(8, 14, GOLD[3])))
    icon("pet_treat", lambda c: (c.blob(6, 8, 3.5, 2.5, BERRY, light=0.6, noise=0),
                                 c.blob(10, 8, 3.5, 2.5, ramp("6e2a14", "a84a24", "d07a48", "f0a878"), light=0.6, noise=0),
                                 c.rect(5, 7, 11, 9, CLOTH[2])))
    icon("bond_charm", lambda c: (c.line(4, 2, 8, 6, CLOTH[2]), c.line(12, 2, 8, 6, CLOTH[2]),
                                  c.blob(8, 10, 4.5, 4.5, ramp("0a3a4a", "1a88a0", "34b8c8", "7ae8f0", "d0fcff"), light=0.75),
                                  c.put(8, 9, hexc("ffffff")), c.line(2, 12, 4, 15, hexc("e0e0e0"))))
    icon("seed_pouch", lambda c: (c.blob(8, 9, 5.5, 5, ramp("4a3418", "6e5028", "927040", "b49058", "d4b47c"), light=0.6),
                                  c.hline(5, 11, 5, BERRY[2]), c.put(7, 10, hexc("f0e060")), c.put(9, 11, hexc("f0e060"))))
    for k, src in (("wood_fence", "wood_fence"), ("feeder", "feeder_full"), ("water_trough", "water_trough_full"),
                   ("pet_bed", "pet_bed")):
        im = OUT_IMG[src]
        cv = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        sm = im.copy()
        sm.thumbnail((16, 16), Image.NEAREST)
        cv.paste(sm, ((16 - sm.size[0]) // 2, (16 - sm.size[1]) // 2), sm)
        OUT_IMG["icon_" + k] = cv


# ---------------------------------------------------------------------------- arayüz ikonları (64×64)
def ui_icon(name, fn):
    c = Canvas(16, 16, 9)
    fn(c)
    c.outline(0.35)
    OUT_IMG["ui_ic_" + name] = c.img.resize((64, 64), Image.NEAREST)


def make_ui():
    W_ = ramp("c0c0c0", "e0e0e0", "f4f4f4", "ffffff")
    ui_icon("paw", lambda c: (c.blob(8, 10.5, 4, 3.5, W_, light=0.8, noise=0),
                              [c.blob(x, y, 1.7, 1.9, W_, light=0.8, noise=0) for x, y in ((3, 6), (6, 3.5), (10, 3.5), (13, 6))]))
    ui_icon("talk", lambda c: (c.blob(8, 7, 7, 5, W_, light=0.85, noise=0), c.line(4, 11, 2, 15, W_[2]),
                               c.line(5, 11, 3, 15, W_[2]), [c.put(x, 7, hexc("3a3a3a")) for x in (5, 8, 11)]))
    ui_icon("coin", lambda c: (c.blob(8, 8, 6, 6, GOLD, light=0.7, noise=0), c.vline(8, 5, 11, GOLD[1])))
    ui_icon("ride", lambda c: (c.blob(8, 10, 6, 3, W_, light=0.8, noise=0), c.line(12, 9, 14, 4, W_[3]),
                               c.rect(5, 13, 6, 15, W_[2]), c.rect(10, 13, 11, 15, W_[2]), c.blob(8, 6, 2, 2, GOLD, light=0.8, noise=0)))


def write():
    for name, im in OUT_IMG.items():
        if name.startswith("ui_"):
            im.save(os.path.join(OUT, name + ".png"))
        else:
            im.save(os.path.join(OUT, name + ".png"))
    print("v0.4.0: %d görsel yazıldı" % len(OUT_IMG))


def sheet(path):
    items = [(k, v) for k, v in OUT_IMG.items() if not k.startswith("npc_") or k.endswith("down_0")]
    cols = 12
    cell = 112
    rows = (len(items) + cols - 1) // cols
    im = Image.new("RGBA", (cols * cell, rows * cell), (70, 110, 60, 255))
    for i, (k, v) in enumerate(items):
        s = 2 if max(v.size) > 40 else 3
        t = v.resize((v.size[0] * s, v.size[1] * s), Image.NEAREST)
        im.paste(t, ((i % cols) * cell + (cell - t.size[0]) // 2, (i // cols) * cell + (cell - t.size[1]) // 2), t)
    im.save(path)


if __name__ == "__main__":
    make_creatures()
    make_variants()
    make_npcs()
    make_village()
    make_items()
    make_ui()
    write()
    if len(sys.argv) > 1:
        sheet(sys.argv[1])
