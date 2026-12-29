"""1.0.0.4.3 eşya ikonları: onaylı 16×16 tarz (koyu dış hat, 5 ton, ışık sağ üstten). Biçimler kodla çizilir;
98 parçada her sütunun tek biçimi vardır (piece); özel silahlar ayrı çizilir."""
import math
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = (38, 26, 38)


def hx(s):
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def ramp(*a):
    return [hx(x) for x in a]


R = {
    "copper": ramp("6e2f24", "a04a30", "cf6f42", "ee9a62", "ffd0a0"),
    "iron": ramp("4a4a58", "72727f", "a0a0aa", "cbccd0", "f4f4f2"),
    "gold": ramp("8a4b14", "c07f16", "eeb327", "fbd854", "fff6b4"),
    "amethyst": ramp("3d1c66", "6432a0", "914fd0", "be86ee", "ead0ff"),
    "diamond": ramp("1c5f86", "2f97b8", "5fd0e0", "a8f2f4", "f2ffff"),
    "emerald": ramp("0f4a34", "177a46", "2fb05a", "78dc74", "d6ffb0"),
    "star": ramp("4a3f78", "8a6fae", "e2c86a", "fff0a0", "ffffff"),
    "silver": ramp("54586e", "8088a0", "b2bccc", "dbe4ec", "ffffff"),
    "ruby": ramp("6a1026", "a81c36", "dc3a4a", "ff7a74", "ffd0c0"),
    "sapphire": ramp("1a2a72", "2a4cae", "4a7ee0", "8ab8ff", "dceeff"),
    "uranium": ramp("1f4a1c", "3f8a22", "74cc2e", "b8f24a", "f2ffa8"),
    "coal": ramp("16141c", "2a2832", "403e4a", "5e5c6a", "8c8a98"),
    "wood": ramp("54342a", "7a4c38", "a06a48", "c48c60", "e4b888"),
    "leather": ramp("4a2a20", "74442c", "a0643c", "c48a54", "e4b47c"),
    "cloth": ramp("6a6078", "9a92a4", "c6c0c8", "e6e2e2", "ffffff"),
    "stone": ramp("44404e", "66626e", "8c8892", "b2aeb4", "d8d4d4"),
    "fire": ramp("8a1c1c", "d0461e", "f58a26", "ffca4a", "fff4b0"),
    "clay": ramp("6c3830", "984c3c", "c26e50", "de9670", "f4c4a0"),
    "leaf": ramp("1e4a30", "2f7238", "539c40", "88c654", "ccec8c"),
    "honey": ramp("8a4a10", "c27818", "eea428", "fccc50", "fff0a0"),
    "glass": ramp("5a8a9e", "86bcca", "b4dee4", "dcf4f4", "ffffff"),
    "bone": ramp("8a7a68", "b8a68c", "dccdae", "f2e8cc", "ffffff"),
    "pink": ramp("8a2e5a", "c04c80", "ea78a4", "ffa8c4", "ffdce8"),
    "water": ramp("1c3f78", "2c6cb0", "46a0dc", "84d0f4", "d4f4ff"),
    "red": ramp("6a1a1e", "a02c2a", "d04a38", "ee7c58", "ffbe94"),
    "paper": ramp("7a5a38", "b08a56", "dcbc84", "f2dcae", "fff6dc"),
}
METALS = ("copper", "iron", "gold", "amethyst", "diamond", "emerald", "star")


class Ic:
    """16×16 ikon. put(x, y, renk, ton 0-4)."""

    def __init__(self, n=16):
        self.n = n
        self.p = {}

    def put(self, x, y, c, t=None):
        if 0 <= x < self.n and 0 <= y < self.n:
            self.p[(x, y)] = R[c][max(0, min(4, int(t)))] if isinstance(c, str) else c

    def fill(self, pred, c, tone):
        for y in range(self.n):
            for x in range(self.n):
                if pred(x, y):
                    self.put(x, y, c, tone(x, y) if callable(tone) else tone)

    def rows(self, rows, pal, x0=0, y0=0, mirror=False):
        """Harfli şablon; pal: harf -> (renk, ton). mirror: 8 sütunluk sol yarı, sağa bir ton açık yansır."""
        for y, r in enumerate(rows):
            for x, ch in enumerate(r):
                if ch in pal:
                    c, t = pal[ch]
                    self.put(x0 + x, y0 + y, c, t)
                    if mirror:
                        self.put(x0 + 15 - x, y0 + y, c, min(4, t + (1 if t < 4 else 0)))

    def img(self, outline=True):
        im = Image.new("RGBA", (self.n, self.n), (0, 0, 0, 0))
        px = im.load()
        for (x, y), c in self.p.items():
            px[x, y] = tuple(c[:3]) + (c[3] if len(c) > 3 else 255,)
        if outline:
            for y in range(self.n):
                for x in range(self.n):
                    if (x, y) not in self.p and any((x + a, y + b) in self.p for a, b in
                                                    ((1, 0), (-1, 0), (0, 1), (0, -1))):
                        px[x, y] = OUT + (255,)
        return im


def uv(x, y):
    """Köşegen eksen: u uçtan (sol üst) sapa, v sağ üst yan (+)."""
    return (x + y) / 2.0, x - y


# her madenin kesici kenar profili: uçtan kabzaya sağ (+) ve sol (-) genişlik
EDGE = {
    "copper": ([1, 2, 2, 2, 2, 2, 2, 2], [1, 1, 1, 1, 1, 1, 1, 1]),
    "iron": ([1, 1, 2, 2, 2, 2, 2, 2], [1, 1, 2, 2, 2, 2, 2, 2]),
    "gold": ([1, 2, 1, 2, 3, 2, 1, 2], [1, 1, 2, 1, 2, 3, 2, 1]),
    "amethyst": ([1, 2, 3, 1, 2, 3, 1, 2], [1, 1, 1, 3, 1, 2, 3, 1]),
    "diamond": ([1, 2, 3, 3, 2, 2, 2, 1], [1, 2, 3, 3, 2, 2, 2, 1]),
    "emerald": ([1, 1, 2, 3, 3, 3, 2, 1], [1, 1, 2, 3, 3, 3, 2, 1]),
    "star": ([1, 1, 3, 2, 1, 2, 3, 3], [1, 1, 3, 2, 1, 2, 3, 3]),
}
GRIP = {"copper": "leather", "iron": "leather", "gold": "red", "amethyst": "cloth", "diamond": "silver",
        "emerald": "gold", "star": "amethyst"}
TRIM = {"copper": "iron", "iron": "wood", "gold": "ruby", "amethyst": "gold", "diamond": "gold", "emerald": "gold",
        "star": "gold"}
HAFT = {"copper": "wood", "iron": "wood", "gold": "wood", "amethyst": "wood", "diamond": "wood", "emerald": "wood",
        "star": "amethyst"}


def blade(ic, m, u0, u1, wide=1.0, col=None):
    r, l = EDGE[m]
    n = len(r)
    for y in range(ic.n):
        for x in range(ic.n):
            u, v = uv(x, y)
            if u0 <= u <= u1:
                k = min(n - 1, int((u - u0) / max(0.5, u1 - u0) * n))
                if -l[k] * wide <= v <= r[k] * wide:
                    t = 2 if v == 0 else (3 + (v >= 2) if v > 0 else 1)
                    if u < u0 + 1.2:
                        t = 4
                    if m in ("diamond", "amethyst", "emerald") and int(u * 2) % 5 == 0:
                        t = min(4, t + 1)
                    ic.put(x, y, col or m, t)


def haft(ic, m, u0, u1, two=True):
    c = HAFT[m]
    for y in range(ic.n):
        for x in range(ic.n):
            u, v = uv(x, y)
            if u0 <= u <= u1 and v in ((0, 1) if two and False else (0,)):
                ic.put(x, y, c, 2 if int(u) % 3 else 3)


def sword(m, big=False):
    ic = Ic()
    e = 9.5 if not big else 10
    blade(ic, m, 1 if big else 2, e, 1.0 if not big else 1.6)
    g = TRIM[m]
    span = {"copper": 3, "iron": 4, "gold": 4, "amethyst": 3, "diamond": 4, "emerald": 4, "star": 5}[m]
    for v in range(-span, span + 1):
        u = 10 + (0.5 if (v % 2) else 0)
        if m in ("gold", "emerald") and abs(v) >= 3:
            u -= 1
        if m == "star" and abs(v) >= 4:
            u += 1
        x, y = int(u + v / 2.0), int(u - v / 2.0)
        ic.put(x, y, g, 3 if v > 0 else 2)
    for u in (11, 12):
        ic.put(u, u, GRIP[m], 2)
        ic.put(u + 1, u, GRIP[m], 1)
    ic.put(13, 13, m if m != "iron" else "wood", 4)
    return ic


def teber(m):
    ic = Ic()
    haft(ic, m, 4, 14)
    # uç
    for y in range(16):
        for x in range(16):
            u, v = uv(x, y)
            w = {"diamond": 2, "star": 2}.get(m, 1)
            if 1 <= u <= 4 and abs(v) <= min(w, u):
                ic.put(x, y, m, 4 if v >= 0 else 2)
            # hilal ağız sağ üstte
            d = math.hypot(u - 6.2, (v - 1) / 2.0)
            R0 = {"copper": 2.9, "iron": 3.2, "gold": 3.2, "amethyst": 3.0, "diamond": 3.3, "emerald": 3.3, "star": 3.4}[m]
            ang = math.atan2(u - 6.2, (v - 1) / 2.0)
            if m == "amethyst":
                R0 += 0.7 * (int(ang * 3) % 2)
            if m == "star":
                R0 += 0.6 * math.cos(ang * 5)
            if v >= 1 and d <= R0 and abs(u - 6.2) <= 0.6 + v * 0.5:
                ic.put(x, y, m, 4 if d > R0 - 0.8 else (3 if u < 6.2 else 2))
            # arka çengel
            if -4 <= v <= -1 and abs(u - (6 + (0.5 * (abs(v) - 1) if m in ("copper", "gold", "emerald") else 0))) <= 0.6:
                ic.put(x, y, m, 1 if v < -2 else 2)
    ic.put(6, 6, TRIM[m], 3)
    ic.put(7, 7, TRIM[m], 2)
    ic.put(14, 14, TRIM[m], 3)
    return ic


def hammer(m):
    ic = Ic()
    haft(ic, m, 5, 14)
    L = {"copper": 5, "iron": 6, "gold": 5, "amethyst": 6, "diamond": 6, "emerald": 5, "star": 6}[m]
    for y in range(16):
        for x in range(16):
            u, v = uv(x, y)
            half = 1.6
            if m in ("diamond", "amethyst"):
                half = 1.9 - 0.14 * abs(v) if m == "amethyst" else 1.0 + 0.16 * abs(v)
            if m == "gold" and abs(v) in (2, 3):
                half = 1.1
            if m == "emerald":
                half = 2.0 if v > 0 else 1.2
            if m == "star":
                half = 1.4 + (0.7 if abs(v) >= 4 else 0)
            if abs(u - 5) <= half and abs(v) <= L:
                t = 3 if u < 4.6 else (2 if u < 5.6 else 1)
                if abs(v) >= L - 1:
                    t += 1
                ic.put(x, y, m, t)
            if m in ("copper", "iron", "gold") and abs(v) == 2 and abs(u - 5) <= half:
                ic.put(x, y, TRIM[m], 3)
    if m in ("amethyst", "diamond", "emerald", "star"):
        ic.put(5, 5, TRIM[m], 4)
        ic.put(6, 5, TRIM[m], 3)
        ic.put(5, 6, TRIM[m], 2)
    return ic


def pickaxe(m):
    ic = Ic()
    haft(ic, m, 5, 14)
    for y in range(16):
        for x in range(16):
            u, v = uv(x, y)
            c = 3.2 + v * v * {"copper": 0.05, "iron": 0.05, "gold": 0.065, "amethyst": 0.03, "diamond": 0.045,
                               "emerald": 0.065, "star": 0.05}[m]
            th = {"copper": 0.9, "iron": 0.8, "gold": 0.8, "amethyst": 0.95, "diamond": 1.0, "emerald": 0.9, "star": 0.9}[m]
            if m == "amethyst" and v % 3 == 0:
                th += 0.5
            if m == "star" and abs(v) in (5, 6):
                th += 0.6
            lim = {"copper": 7, "gold": 7}.get(m, 8)
            if abs(u - c) <= th * (1.15 - abs(v) * 0.05) and abs(v) <= lim:
                ic.put(x, y, m, 4 if u < c - 0.3 and v >= 0 else (3 if v >= 0 else 2) if u <= c else 1)
    for q in (4, 5):
        ic.put(q, q, TRIM[m], 3 if q == 4 else 2)
    return ic


def axe(m):
    ic = Ic()
    haft(ic, m, 3, 14)
    for y in range(16):
        for x in range(16):
            u, v = uv(x, y)
            k = {"copper": 0.35, "iron": 0.42, "gold": 0.5, "amethyst": 0.3, "diamond": 0.45, "emerald": 0.55, "star": 0.5}[m]
            cu = 5.2 + (0.25 * v if m == "emerald" else 0) * 0.4
            L = {"copper": 5, "iron": 6, "gold": 6, "amethyst": 7, "diamond": 6, "emerald": 6, "star": 6}[m]
            if m == "amethyst" and v == L and int(u * 2) % 2:
                continue
            if 1 <= v <= L and abs(u - cu) <= 1.0 + k * v:
                t = 4 if v >= L - 1 else (3 if u < cu else 2)
                if m == "star" and v == 3 and abs(u - cu) < 0.6:
                    ic.put(x, y, "amethyst", 3)
                    continue
                ic.put(x, y, m, t)
            if -2 <= v <= -1 and abs(u - 5.2) <= 0.9:
                ic.put(x, y, m, 1)
    if m == "gold":
        ic.put(7, 4, "ruby", 3)
    return ic


def shovel(m):
    ic = Ic()
    haft(ic, m, 7, 13)
    for y in range(16):
        for x in range(16):
            u, v = uv(x, y)
            W = {"copper": 3, "iron": 4, "gold": 3, "amethyst": 4, "diamond": 4, "emerald": 3, "star": 4}[m]
            tip = {"copper": 0.9, "iron": 0.9, "gold": 1.2, "amethyst": 0.8, "diamond": 1.6, "emerald": 0.75, "star": 1.4}[m]
            w = min(W, (u - 1.2) * 2 * tip)
            if m == "star" and u > 5:
                w = W - 1
            if m == "emerald" and u > 4:
                w = W + 1 - (u - 4) * 1.2
            if 1.5 <= u <= 7 and abs(v) <= w:
                ic.put(x, y, m, 3 + (v > 1) if v > 0 else (1 if v == 0 and u > 3 else 2))
    ic.put(7, 7, TRIM[m], 3)
    for v in (-2, -1, 0, 1, 2):
        ic.put(int(13 + v / 2.0), int(13 - v / 2.0), HAFT[m], 3)
    return ic


def hoe(m):
    ic = Ic()
    haft(ic, m, 4, 14)
    for y in range(16):
        for x in range(16):
            u, v = uv(x, y)
            if 0 <= v <= 7 and abs(u - (4 + (0.12 * v * v * 0.35 if m in ("gold", "emerald", "star") else 0))) <= 0.7:
                ic.put(x, y, m, 3 if v < 5 else 4)
            wid = {"copper": 1.7, "iron": 2.0, "gold": 2.0, "amethyst": 2.3, "diamond": 2.3, "emerald": 2.2, "star": 2.4}[m]
            if 5 <= v <= 8 and 3.6 <= u <= 3.8 + wid - (0.35 * abs(v - 6.5) if m in ("diamond", "emerald") else 0):
                ic.put(x, y, m, 4 if u > 5 else (3 if v > 6 else 2))
            if m == "star" and v == -2 and abs(u - 4) <= 0.6:
                ic.put(x, y, m, 2)
    ic.put(4, 4, TRIM[m], 3)
    ic.put(5, 5, TRIM[m], 2)
    return ic


def sickle(m):
    ic = Ic()
    cx, cy = 7.4, 6.6
    r = {"copper": 4.6, "iron": 5.0, "gold": 5.0, "amethyst": 5.0, "diamond": 5.0, "emerald": 5.2, "star": 5.2}[m]
    for y in range(16):
        for x in range(16):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            a = math.degrees(math.atan2(-dy, dx))                 # 0 sağ, 90 yukarı
            if -75 <= a <= 172 or a > 172:
                th = 1.7 * (1 - max(0, a) / 230.0) if a >= 0 else 1.5
                if m == "amethyst" and int(a / 20) % 2:
                    th += 0.6
                if m == "star" and 80 < a < 110:
                    th += 1.0
                if m == "gold":
                    th += 0.25
                if r - th <= d <= r + 0.5:
                    ic.put(x, y, m, 4 if d > r - 0.5 and a > 30 else (3 if d > r - 1.2 else 1))
    for i in range(5):
        ic.put(8 - i + (1 if i == 0 else 0), 11 + (i if i < 4 else 3), GRIP[m] if m != "diamond" else "wood", 2 if i % 2 else 3)
    for i in range(4):
        ic.put(7 - i, 11 + i, "wood" if m not in ("star",) else "amethyst", 1)
    ic.put(9, 11, TRIM[m], 3)
    return ic


def _pal(m):
    p = {str(i + 1): (m, i) for i in range(5)}
    p.update({"t": (TRIM[m], 2), "T": (TRIM[m], 3), "l": ("leather", 1), "L": ("leather", 2), "g": (GRIP[m], 2),
              "k": ("coal", 0), "w": ("wood", 2)})
    return p


HELM = {
    "copper": ["", "", "", "....1233", "...12233", "..122233", "..12233T", "..1222tT", "..112kkk", "..112kkk", "..1122kk", "..1122..", "..1112..", "...11..."],
    "iron": ["", "", "......12", "....1233", "...12233", "..122234", "..122234", "..tttttt", "..12kk33", "..12kk33", "..1222kk", "..1122kk", "...1122k", "....112."],
    "gold": [".......4", "..4...43", "..34.343", "..234334", "..222T33", "..122222", "..tttttt", "..12kkkk", "..12kkkk", "..1222kk", "..1122..", "..1112..", "...11..."],
    "amethyst": ["", ".4......", ".34..4..", "..23.34.", "..122334", "..122234", "..1222T3", "..tttttt", "..12kkkk", "..122kkk", "..1122..", "..1112..", "...11..."],
    "diamond": ["", ".......4", "......34", ".....334", "...12334", "..122334", "..122234", "..tttttt", "..13kkkk", "..122kkk", "..1222kk", "..1122..", "...112..", "....1..."],
    "emerald": ["", "3.......", "43.....3", "343...33", ".33.1233", "..322233", "..122223", "..tttttt", "..12kkkk", "..122kkk", "..1122kk", "..1122..", "...112.."],
    "star": [".......5", "......45", ".4....45", ".34.1345", "..322335", "..1222T5", "..12223T", "..tttttt", "..12kkkk", "..12kkkk", "..1222kk", "..1122..", "..1112..", "...11..."],
}
CHEST = {
    "copper": ["", "", "..12....", ".1233.l.", ".1222lLL", ".1122222", "..112223", "...12223", "...1222t", "...12223", "...1222t", "...12223", "...lLLLL", "...12222", "...112.."],
    "iron": ["", "..13....", ".1234...", ".1233.12", ".1122222", "..112223", "...12234", "...12233", "...tttTT", "...12223", "...12222", "...lLLLL", "...12222", "...1122.", "...11..."],
    "gold": ["", "..44....", ".3344...", ".2334.t.", ".1222tTT", ".112222T", "...12223", "...1223T", "...122T4", "...1223T", "...12222", "...tTTTT", "...12222", "...1122.", "...11..."],
    "amethyst": [".4......", ".34.4...", ".2334...", ".1233.t.", ".1122tTT", "..112222", "...12233", "...12334", "...12344", "...12233", "...12222", "...tTTTT", "...11222", "....112.", "....1..."],
    "diamond": ["", ".34.....", ".2344...", ".12334..", ".1122234", "..112234", "...12344", "...12234", "...12223", "...1222T", "...12222", "...tTTTT", "...12222", "...1122.", "...1...."],
    "emerald": ["", ".34.....", ".2334...", ".12233.t", "..1222tT", "..112223", "...1223T", "...122T4", "...1223T", "...12223", "...tTTTT", "...12222", "...11222", "....112.", "....1..."],
    "star": ["4.......", ".34.....", ".23344..", ".12334t.", ".1122tTT", "..112222", "...12234", "...12345", "...13455", "...12345", "...12234", "...tTTTT", "...12222", "...1122.", "...1...."],
}
PANTS = {
    "copper": ["", "", "...lLLLL", "...12222", "...12223", "...12223", "...1222k", "...1222.", "...1t22.", "...1222.", "...1122.", "...1122.", "...1112.", "..11112."],
    "iron": ["", "", "..lLLLLL", "..122233", "..122233", "..12223k", "..12223.", "..tttT..", "..12223.", "..12223.", "..11223.", "..11223.", "..11122.", "..1112.."],
    "gold": ["", "", "..tTTTTT", "..122333", "..122334", "..1223Tk", "..12233.", "..11T33.", "..1TTT..", "..11T33.", "..11223.", "..11223.", "..11122.", ".11112.."],
    "amethyst": ["", "", "..tTTTTT", "..122334", "..122344", "..12233k", "...1233.", "..41233.", "..34123.", "...1123.", "...1122.", "..41122.", "..34112.", "...111.."],
    "diamond": ["", "", "..tTTTTT", "..122344", "..122334", "..12233k", "..12234.", "..1244..", "..12344.", "..1234..", "..11223.", "..11223.", "..11122.", "...112.."],
    "emerald": ["", "", "..tTTTTT", ".1122333", ".1122334", ".112233k", "..12233.", "..11333.", "..13T3..", "..11333.", "...1223.", "...1123.", "..11122.", "..1112.."],
    "star": ["", "", "..tTTTTT", "..122345", "..122334", "..12233k", "..12233.", "..1225..", "..12555.", "..1225..", "..11223.", "..11223.", ".411122.", "..4112.."],
}
# eldiven ve bot tek yönlü (aynalanmaz)
GLOVE = {
    "copper": ["", "", "....2.2.2", "...23.23.23", "...23.23.23.2", "...2323232.23", "...122222223.", "..T1222222223", "..tT12222223.", "...112222223.", "...11222222..", "....lLLLLL...", "....1222223..", "....112222...", ".....1111...."],
    "iron": ["", "....3.3.3", "...23.23.23", "...23.23.23.3", "...tt.tt.tt23", "...2323232.23", "...122222333.", "..11222222233", "..1112222233.", "...112222223.", "....lLLLLL...", "...11222223..", "...11222223..", "....111222..."],
    "gold": ["", "....4.4.4", "...34.34.34", "...23.23.23.4", "...23.23.2334", "...TTTTTTT.34", "...122222333.", "..1122T2222333", "..112TTT2223.", "...112T22223.", "....tTTTTT...", "...4122222.4.", "...11222223..", "....111222..."],
    "amethyst": ["...4..4..4", "...3.34.34", "...23.23.23.4", "...23.23.2334", "...2323232.34", "...122233333.", "..4122222223", "..34122222233", "...112222223.", "....tTTTTT...", "...4122222.4", "...3412222.3.", "....111222..."],
    "diamond": ["", "....4.4.4", "...34.34.34", "...23.23.23.4", "...3434343.34", "...122234433.", "..11222344333", "..1112223433.", "...112222333.", "....tTTTTT...", "...41222234..", "...11222223..", "....1112.2..."],
    "emerald": ["...4..4..4", "...34.34.34", "...23.23.23..", "...23.23.23.4", "...2323232.34", "...122222333.", "..112222T2333", "..11122TTT33.", "...11222T22..", "....tTTTTT...", "..44122223.4.", "...31222234..", "....111222..."],
    "star": ["....5.5.5", "...45.45.45", "...23.23.23.5", "...23.23.2345", "...TTTTTTT.34", "...122252333.", "..11222552333", "..11125552233", "...1122522233", "....tTTTTT...", "...41222225..", "..441222225..", "....111222..."],
}
BOOT = {
    "copper": ["", "", "...lLLL", "...1223", "...1223", "...12233", "...1t233", "...12223", "...122233", "...1222233", "...122222233", "...1222222233", "...lllllllll", ""],
    "iron": ["", "..12333", "..12233", "..tttTT", "..12233", "..12233", "..12223", "..122233", "..1222233.", "..tt2222233", "..1122222233.", "..11122222233", "..kkkkkkkkkk"],
    "gold": ["", "..3...4", "..23.34", "..12334", "..tTTTT", "..12233", "..12233", "..122T33", "..12TTT33", "..122T22334", "..11222222334", "..11122222233.", "..tttttttttt"],
    "amethyst": [".4.....", ".34..4.", ".12334.", ".12233.", ".tTTTT.", "..12233", "..12233", "..122233.", "..4122233.", "..341222334", "..11222222334", "..11122222233.", "..tttttttttt"],
    "diamond": ["", "..1234.", "..12344", "..tTTTT", "..12234", "..12344", "..12334", "..122334.", "..1222344.", "..12222344", "..112222233444", "..11122222334.", "..tttttttttt"],
    "emerald": ["", "4.12334", "3412233", ".tTTTT.", ".112233", "..12233", "..12T33", "..1TTT33.", "..12T2233.", "..122222333", "..112222223344", "..11122222333.", "..tttttttttt"],
    "star": ["5......", "45.1345", ".412345", "..tTTTT", "..12255", "..12555", "..12255", "..122234.", "4.1222334.", "34122222345", ".2112222233455", "..11122222334.", "..tttttttttt"],
}
SHIELD = {
    "copper": ["", "....1222", "...12222", "..122333", "..12T333", "..122333", "..12233T", "..1223TT", "..12233T", "..12T333", "..112233", "...11223", "....1122", "......11"],
    "iron": ["", "..122222", "..123333", "..12333t", "..12333t", "..12333t", "..1ttttt", "..12333t", "..12333t", "..11233t", "...1123t", "....112t", ".....11t", "......11"],
    "gold": ["", ".4.....4", ".34...34", "..233334", "..22333T", "..1233TT", "..123TTT", "..1233TT", "..12333T", "..112333", "...11233", "....1123", ".....112", ".......1"],
    "amethyst": ["", ".4..4..4", ".34.34.3", "..233334", "..123344", "..123444", "..122344", "..122334", "..11223T", "...1122T", "...1122T", "....1122", ".....112", ".......1"],
    "diamond": ["", ".......4", ".....334", "...32344", "..32t344", ".322tt34", ".1222tT4", ".12222T4", ".11222T3", "..112t33", "...1t223", "....1122", ".....112", ".......1"],
    "emerald": ["", "...3...4", "..333.34", ".2333334", ".1233334", ".122333T", ".12233TT", ".1223T3T", "..122333", "..112233", "...11223", "....1122", ".....112", ".......1"],
    "star": [".......5", "......45", ".4...345", ".3423345", "..223345", "..12335T", "..1235TT", "..12335T", "..122345", "..112234", "...11223", "..4.1122", ".....112", ".......1"],
}


def mir(m, T):
    ic = Ic()
    ic.rows(T[m], _pal(m), mirror=True)
    return ic


def flat(m, T, dx=0):
    ic = Ic()
    ic.rows(T[m], _pal(m), x0=1 + dx)
    return ic


PIECES = {"sword": sword, "halberd": teber, "hammer": hammer, "pickaxe": pickaxe, "axe": axe, "shovel": shovel,
          "hoe": hoe, "sickle": sickle, "helmet": lambda m: mir(m, HELM), "chest": lambda m: mir(m, CHEST),
          "gloves": lambda m: flat(m, GLOVE), "pants": lambda m: mir(m, PANTS), "boots": lambda m: flat(m, BOOT, 1),
          "shield": lambda m: mir(m, SHIELD)}


# ------------------------------------------------------------------ madene özel silahlar ve öteki yeni eşyalar
def S(rows, pal, mirror=False, x0=0):
    ic = Ic()
    p = {"k": ("coal", 0), "K": ("coal", 1), "w": ("wood", 1), "W": ("wood", 3), "l": ("leather", 1),
         "L": ("leather", 3), "0": ("stone", 0), "n": ("stone", 1), "N": ("stone", 2), "M": ("stone", 3)}
    p.update(pal)
    ic.rows(rows, p, x0=x0, mirror=mirror)
    return ic


def P(**kw):
    """a='ruby' -> a1..a5 yerine harf öbekleri: her renge 5 harf."""
    out = {}
    for letters, c in kw.items():
        for i, ch in enumerate(letters):
            out[ch] = (c, i)
    return out


def hook_spear():
    ic = Ic()
    haft(ic, "copper", 5, 14)
    for y in range(16):
        for x in range(16):
            u, v = uv(x, y)
            if 1 <= u <= 5 and abs(v) <= min(1, u - 1) + (1 if 3 <= u <= 4 else 0):
                ic.put(x, y, "copper", 4 if v > 0 else (3 if v == 0 else 1))
    for x, y, t in ((8, 4, 3), (9, 4, 3), (10, 5, 4), (10, 6, 4), (9, 7, 3), (7, 5, 2), (8, 5, 2), (4, 8, 1), (4, 9, 1), (5, 10, 2),
                    (6, 10, 2), (5, 7, 1)):
        ic.put(x, y, "copper", t)
    for q in (7, 8):
        ic.put(q, q, "iron", 3)
    ic.put(14, 14, "copper", 2)
    return ic


def flail():
    ic = Ic()
    for q in range(8, 15):
        ic.put(q, q + 0, "wood", 2 if q % 3 else 3)
        ic.put(q - 1, q, "wood", 1)
    for x, y in ((8, 7), (9, 6), (9, 4), (8, 3)):
        ic.put(x, y, "iron", 3)
    for x, y in ((9, 5), (8, 4)):
        ic.put(x, y, "iron", 1)
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 4, y - 5)
            if d <= 2.6:
                ic.put(x, y, "iron", 4 if x + (9 - y) > 9 and d > 1 else (3 if x - y > -1 else 1))
    for x, y in ((4, 1), (4, 9), (0, 5), (1, 2), (7, 2), (1, 8), (7, 8)):
        ic.put(x, y, "iron", 4 if y < 5 else 2)
    ic.put(8, 8, "gold", 3)
    return ic


def twin_daggers():
    ic = Ic()
    for i, (dx, f) in enumerate(((0, 1), (0, -1))):
        for k in range(8):
            x = 2 + k if f == 1 else 13 - k
            y = 2 + k
            ic.put(x, y, "gold", 4 if k < 2 else 3)
            ic.put(x + f, y, "gold", 3 if k % 2 else 2)
            ic.put(x, y + 1, "gold", 1)
        for a, b in ((10, 10), (9, 11), (11, 9)):
            ic.put(a if f == 1 else 15 - a, b, "ruby", 3 if a == 10 else 2)
        for q in (11, 12):
            ic.put(q if f == 1 else 15 - q, q, "red", 1)
        ic.put(13 if f == 1 else 2, 13, "gold", 4)
    return ic


def amethyst_scythe():
    ic = Ic()
    haft(ic, "gold", 4, 14)
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7, y - 8.5)
            if 5.0 - 0.02 * x * x * 0.4 <= d <= 7.4 and y <= 6 and x >= 2:
                t = 4 if d > 6.6 else (3 if d > 5.8 else 1)
                ic.put(x, y, "amethyst", t)
    for x, y in ((15, 7), (14, 7), (15, 8)):
        ic.put(x, y, "amethyst", 4)
    for x, y in ((6, 1), (10, 1)):
        ic.put(x, y, "amethyst", 4)
    ic.put(4, 4, "gold", 4)
    ic.put(5, 5, "gold", 3)
    ic.put(3, 3, "gold", 2)
    return ic


def diamond_war_axe():
    ic = Ic()
    haft(ic, "iron", 3, 14)
    for y in range(16):
        for x in range(16):
            u, v = uv(x, y)
            a = abs(v)
            if 1 <= a <= 6 and abs(u - 5.5) <= 0.7 + 0.42 * a - (1.2 if a == 6 else 0) and not (a >= 4 and abs(u - 5.5) < 0.3 and a > 5):
                ic.put(x, y, "diamond", (4 if a >= 5 else (3 if u < 5.5 else 2)) if v > 0 else (3 if a >= 5 else (2 if u < 5.5 else 1)))
    for q in (4, 5, 6):
        ic.put(q, q, "gold", 3)
    ic.put(14, 14, "gold", 4)
    return ic


def emerald_bow():
    ic = Ic()
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 2.0, y - 13.0)
            if 9.2 <= d <= 11.4 and x >= 2 and y <= 13:
                a = math.degrees(math.atan2(13 - y, x - 2))
                ic.put(x, y, "emerald", 4 if d > 10.6 and 30 < a < 70 else (3 if d > 10.2 else 2))
    for x, y in ((2, 1), (3, 1), (14, 13), (14, 12), (13, 14)):
        ic.put(x, y, "gold", 3)
    for x, y in ((9, 5), (10, 6), (10, 5), (9, 6)):
        ic.put(x, y, "gold", 3 if x == 10 else 2)
    for k in range(1, 11):
        ic.put(2 + k, 2 + k, "bone", 4 if k % 2 else 3)
    for x, y in ((6, 1), (12, 8), (13, 6)):
        ic.put(x, y, "emerald", 4)
    return ic


def star_heavy_sword():
    """Geniş, küt uçlu ağır kılıç: ortasında mor oluk, kenarda altın parıltı, yıldız kabza."""
    ic = Ic()
    for y in range(16):
        for x in range(16):
            u, v = uv(x, y)
            if 1.5 <= u <= 9.5 and abs(v) <= (3 if u >= 3 else 2):
                t = 4 if v >= 2 else 3 if v == 1 else 2 if v >= -1 else 1
                ic.put(x, y, "star", t)
                if v == 0 and u >= 3:
                    ic.put(x, y, "amethyst", 3 if int(u) % 3 else 4)
    for x, y in ((7, 12), (8, 11), (9, 11), (9, 10), (10, 10), (11, 9), (11, 8), (12, 7), (10, 9)):
        ic.put(x, y, "gold", 3 if x > y else 2)
    for x, y in ((7, 13), (13, 7)):
        ic.put(x, y, "gold", 4)
    for q in (11, 12, 13):
        ic.put(q, q, "amethyst", 1 if q % 2 else 2)
    ic.put(14, 14, "gold", 4)
    ic.put(10, 10, "star", 4)
    return ic


def scattergun():
    ic = Ic()
    for y in range(16):
        for x in range(16):
            u, v = uv(x, y)
            w = 3 if u < 2.6 else (2 if u < 9 else 0)
            if 1 <= u <= 9 and -w <= v <= w:
                ic.put(x, y, "silver", (3 if v > 0 else 1) + (1 if v == w or u < 1.6 else 0))
                if v == 0:
                    ic.put(x, y, "silver", 0)
            if 8.5 <= u <= 13 and -1 - (u - 9) * 0.7 <= v <= 1:
                ic.put(x, y, "wood", 3 if v > 0 else 1)
    for x, y in ((6, 3), (3, 6), (9, 6), (6, 9), (8, 5), (5, 8)):
        ic.put(x, y, "gold", 3 if x > y else 2)
    ic.put(8, 11, "iron", 3)
    ic.put(9, 12, "iron", 2)
    return ic


def flame_whip():
    ic = Ic()
    pts = [(1, 9), (1, 7), (2, 5), (4, 3), (6, 2), (8, 2), (10, 3), (11, 5), (10, 7), (8, 7), (7, 6)]
    for i, (x, y) in enumerate(pts):
        ic.put(x, y, "ruby", 3)
        ic.put(x + 1, y, "ruby", 2 if i % 2 else 4)
        ic.put(x, y + 1, "ruby", 1)
    for x, y in ((3, 2), (7, 0), (12, 3), (0, 6), (12, 6), (5, 1)):
        ic.put(x, y, "fire", 3)
    for x, y in ((4, 1), (11, 2), (0, 5)):
        ic.put(x, y, "fire", 4)
    for q in range(10, 15):
        ic.put(q, q, "leather", 3 if q % 2 else 1)
        ic.put(q - 1, q, "leather", 1)
    ic.put(9, 9, "gold", 3)
    ic.put(10, 9, "gold", 4)
    ic.put(9, 8, "ruby", 2)
    return ic


def piece(m, p):
    """98 parça: her parçanın tek biçimi var, madene göre yalnız renk değişir (kullanıcı 2026-12-29)."""
    ic = PIECES[p]("iron")
    mp = dict(zip(R["iron"], R[m]))
    ic.p = {k: mp.get(c, c) for k, c in ic.p.items()}
    return ic


SPECIAL = {"copper_hook_spear": hook_spear, "iron_flail": flail, "gold_dual_daggers": twin_daggers,
           "amethyst_scythe": amethyst_scythe, "diamond_war_axe": diamond_war_axe, "emerald_bow": emerald_bow,
           "star_heavy_sword": star_heavy_sword, "scattergun": scattergun, "flame_whip": flame_whip}
