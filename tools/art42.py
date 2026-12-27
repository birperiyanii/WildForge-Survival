"""1.0.0.4.2 çizim kütüphanesi: katmanlı piksel çizim. Roller: m = malzeme (biyomun taşı/ahşabı; oyunda biyom
rengiyle çarpılır), a = süs (yosun, kar, çiçek...), c = ışık (rün, kristal, alev çekirdeği), n = kendi rengi.
Işık sol üstten; 5 ton, hafif 2×2 örgü. Dış hat Yeni Tarz'da (38,26,38), Klasik'te yok."""
import math
import random

from PIL import Image

DARK = (38, 26, 38)
GRAY = [(96, 86, 108), (136, 129, 146), (180, 175, 186), (218, 215, 219), (250, 248, 244)]
RAMP = {
    "wood": [(62, 34, 28), (98, 56, 36), (140, 86, 50), (182, 122, 72), (220, 168, 110)],
    "bark": [(46, 32, 34), (74, 50, 44), (106, 74, 56), (140, 104, 74), (178, 142, 102)],
    "bone": [(120, 104, 96), (170, 154, 134), (210, 198, 172), (236, 228, 206), (253, 249, 236)],
    "iron": [(48, 46, 64), (82, 84, 104), (126, 130, 150), (174, 178, 196), (226, 230, 240)],
    "gold": [(112, 66, 28), (170, 110, 36), (222, 164, 52), (250, 212, 96), (255, 244, 180)],
    "red": [(82, 22, 34), (132, 34, 42), (184, 56, 52), (220, 94, 72), (244, 146, 112)],
    "blue": [(26, 38, 84), (40, 66, 130), (62, 104, 180), (104, 154, 220), (168, 208, 248)],
    "leaf": [(26, 54, 40), (42, 86, 48), (68, 124, 56), (108, 164, 72), (164, 206, 104)],
    "cloth": [(110, 92, 80), (156, 134, 110), (200, 180, 148), (230, 214, 184), (248, 238, 216)],
    "fire": [(150, 36, 24), (214, 74, 28), (248, 134, 40), (255, 200, 80), (255, 246, 186)],
    "water": [(24, 60, 112), (36, 98, 160), (62, 146, 204), (118, 196, 232), (206, 240, 250)],
    "clay": [(92, 44, 36), (138, 70, 50), (186, 102, 68), (220, 142, 96), (244, 190, 142)],
    "dark": [(18, 14, 24), (28, 22, 36), (40, 34, 50), (56, 50, 68), (78, 72, 92)],
    "green": [(24, 74, 44), (44, 116, 58), (84, 164, 76), (138, 206, 104), (206, 240, 162)],
    "purple": [(54, 28, 82), (88, 48, 126), (130, 78, 174), (176, 124, 216), (224, 186, 246)],
}
ROLES = "manc"


class Cv:
    def __init__(self, w, h, seed=1):
        self.w, self.h = w, h
        self.px = {}                       # (x, y) -> (rol, renk)
        self.r = random.Random(seed)

    def put(self, x, y, role, v, ramp=None):
        """v: 0..1 aydınlık (tona örgüyle yuvarlanır) ya da doğrudan renk."""
        x, y = int(x), int(y)
        if not (0 <= x < self.w and 0 <= y < self.h):
            return
        if isinstance(v, tuple):
            self.px[(x, y)] = (role, v)
            return
        q = max(0.0, min(0.999, v)) * 5
        i = int(q)
        f = q - i
        bay = ((0.12, 0.62), (0.87, 0.37))[y % 2][x % 2]
        if f > 0.78 and f > bay + 0.05 and i < 4:
            i += 1
        rp = RAMP[ramp] if ramp else GRAY
        self.px[(x, y)] = (role, rp[i])

    def cut(self, x, y):
        self.px.pop((int(x), int(y)), None)

    def has(self, x, y):
        return (x, y) in self.px

    # ---------------------------------------------------------------- biçimler
    def ell(self, cx, cy, rx, ry, role="m", ramp=None, lo=0.12, hi=0.95, noise=0.04, clip=None, flat=0.0):
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                d = dx * dx + dy * dy
                if d > 1 or (clip and not clip(x, y)):
                    continue
                nz = math.sqrt(1 - d)
                li = -0.5 * dx - 0.62 * dy + 0.6 * nz
                v = lo + (hi - lo) * max(0.0, min(1.0, 0.5 + 0.5 * li)) ** 1.15
                v = v * (1 - flat) + flat * (lo + hi) / 2
                self.put(x, y, role, v + self.r.uniform(-noise, noise), ramp)

    def box(self, x0, y0, x1, y1, role="m", ramp=None, lo=0.2, hi=0.8, noise=0.035, top=True):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                u = (x - x0) / max(1.0, x1 - x0)
                w = (y - y0) / max(1.0, y1 - y0)
                v = hi - (hi - lo) * (0.55 * u + 0.45 * w)
                if top and y == y0:
                    v = hi + 0.18
                if x == x0:
                    v += 0.1
                if x == x1 or y == y1:
                    v -= 0.16
                self.put(x, y, role, v + self.r.uniform(-noise, noise), ramp)

    def cyl(self, x0, y0, x1, y1, role="m", ramp=None, lo=0.12, hi=0.92, noise=0.03):
        n = max(1.0, x1 - x0)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                u = (x - x0) / n
                v = lo + (hi - lo) * max(0.0, math.cos((u - 0.3) * math.pi * 0.72)) ** 1.4
                self.put(x, y, role, v + self.r.uniform(-noise, noise), ramp)

    def poly(self, pts, role="m", ramp=None, lo=0.2, hi=0.85, noise=0.03, shade=None):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                ins = False
                j = len(pts) - 1
                px, py = x + 0.5, y + 0.5
                for i in range(len(pts)):
                    xi, yi, xj, yj = pts[i][0], pts[i][1], pts[j][0], pts[j][1]
                    if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / float(yj - yi) + xi:
                        ins = not ins
                    j = i
                if ins:
                    u = (x - x0) / max(1.0, x1 - x0)
                    w = (y - y0) / max(1.0, y1 - y0)
                    v = shade(u, w) if shade else hi - (hi - lo) * (0.6 * u + 0.4 * w)
                    self.put(x, y, role, v + self.r.uniform(-noise, noise), ramp)

    def line(self, x0, y0, x1, y1, role="m", v=0.2, ramp=None, wd=1, only=True):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) or 1
        for i in range(n + 1):
            x, y = round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)
            for k in range(wd):
                if not only or self.has(x + k, y):
                    self.put(x + k, y, role, v, ramp)

    def crystal(self, cx, by, w, h, lean=0, role="c", ramp=None):
        """Tabanı by'de, h yüksek, w geniş, uçlu kristal: sol yüz açık, sağ yüz koyu."""
        for i in range(h):
            y = by - i
            t = i / float(h)
            hw = w / 2.0 * (0.85 + 0.35 * min(1, t * 3)) if t < 0.62 else w / 2.0 * 1.2 * (1 - (t - 0.62) / 0.38)
            c = cx + lean * t
            for x in range(int(round(c - hw)), int(round(c + hw)) + 1):
                u = (x - (c - hw)) / max(1.0, 2 * hw)
                v = 0.96 if u < 0.2 else 0.78 if u < 0.48 else 0.5 if u < 0.8 else 0.28
                self.put(x, y, role, v - 0.22 * (1 - t), ramp)

    def bricks(self, x0, y0, x1, y1, h=5, w=8, d=0.24, role="m"):
        for y in range(y0, y1 + 1):
            row = (y - y0) // h
            for x in range(x0, x1 + 1):
                if self.has(x, y) and ((y - y0) % h == h - 1 or ((x - x0) + (row % 2) * (w // 2)) % w == w - 1):
                    if self.px[(x, y)][0] == role:
                        self.put(x, y, role, d + self.r.uniform(-0.04, 0.08))

    def crack(self, x, y, n, role="m", v=0.06, dx=0.6):
        for _ in range(n):
            if self.has(int(x), int(y)):
                self.put(x, y, role, v)
            y += 1
            x += self.r.choice((-1, 0, 1, 1 if dx > 0 else -1)) * (1 if self.r.random() < 0.7 else 0)

    def moss(self, dens=0.5, depth=2, role="a", x0=0, x1=999, y1=999):
        """Üstü açık kenarlara süs (yosun/kar/kum) serper."""
        for x in range(max(0, x0), min(self.w, x1 + 1)):
            y = next((q for q in range(self.h) if self.has(x, q)), None)
            if y is None or y > y1 or self.r.random() > dens:
                continue
            for k in range(1 + self.r.randrange(depth)):
                if self.has(x, y + k) and self.px[(x, y + k)][0] == "m":
                    self.put(x, y + k, role, 0.86 - 0.2 * k + self.r.uniform(-0.08, 0.08))

    def specks(self, n, role="m", v=0.1, ramp=None, src=None):
        ks = [k for k, q in self.px.items() if src is None or q[0] == src]
        for k in self.r.sample(ks, min(n, len(ks))):
            self.put(k[0], k[1], role, v, ramp)

    def rows(self, x0, y0, rows, role="n", ramp="iron", pal=None):
        """ASCII: 0-4 ton; pal harfi -> (rol, ton, rampa)."""
        for j, r in enumerate(rows):
            for i, c in enumerate(r):
                if c.isdigit():
                    self.put(x0 + i, y0 + j, role, (int(c) + 0.4) / 5.0, ramp)
                elif pal and c in pal:
                    ro, v, rp = pal[c]
                    self.put(x0 + i, y0 + j, ro, (v + 0.4) / 5.0, rp)
        return self

    def flip(self):
        self.px = {(self.w - 1 - x, y): v for (x, y), v in self.px.items()}
        return self

    # ---------------------------------------------------------------- çıktı
    def layers(self, new=True):
        """{rol: görüntü}. new: dış hatlı Yeni Tarz; değilse Klasik (hatsız, soluk, altta gölge)."""
        pad = 1
        W, H = self.w + 2 * pad, self.h + pad
        out = {}

        def lay(ro):
            if ro not in out:
                out[ro] = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            return out[ro]
        for (x, y), (ro, c) in self.px.items():
            if not new:
                m = sum(c) / 3.0
                k = 0.93 if (x + y) % 2 else 0.86
                c = tuple(int((q * 0.88 + m * 0.12) * k) for q in c)
            lay(ro).putpixel((x + pad, y + pad), tuple(c) + (255,))
        hat = "n" if "n" in out or "m" not in out else "m"
        if new:
            for (x, y) in list(self.px):
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    q = (x + dx, y + dy)
                    if q not in self.px and 0 <= q[0] + pad < W and 0 <= q[1] + pad < H:
                        lay(hat).putpixel((q[0] + pad, q[1] + pad), DARK + (255,))
        else:
            for x in range(W):
                if any((x - pad + k, self.h - 1 - j) in self.px for k in (-1, 0, 1) for j in range(2)) and \
                        (x - pad, self.h - 1) not in self.px:
                    lay(hat).putpixel((x, H - 1), (12, 16, 24, 70))
        return out


def tint(im, rgb):
    r = Image.new("RGBA", im.size)
    for y in range(im.height):
        for x in range(im.width):
            p = im.getpixel((x, y))
            r.putpixel((x, y), tuple(min(255, int(p[i] * rgb[i] / 255.0)) for i in range(3)) + (p[3],))
    return r


def compose(layers, mat, acc, core):
    """Önizleme: katmanları biyom renkleriyle birleştirir."""
    any_ = next(iter(layers.values()))
    out = Image.new("RGBA", any_.size, (0, 0, 0, 0))
    for ro in ROLES:
        if ro in layers:
            out.alpha_composite(tint(layers[ro], {"m": mat, "a": acc, "c": core, "n": (255, 255, 255)}[ro]))
    return out
