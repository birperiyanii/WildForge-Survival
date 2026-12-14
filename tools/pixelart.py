"""Küçük pixel art çizim kütüphanesi (yalnızca Pillow).

Tasarım kuralları (0.0.6 Beta görsel kimliği):
- Üç çeyrek üstten bakış: nesnelerin üst yüzü açık, ön yüzü koyu tonla görünür.
- Işık sol üstten gelir. Her malzeme 5–6 tonluk bir renk rampası kullanır.
- Elle çizilmiş his: seçici ana hat (siyah değil, kendi renginin koyusu),
  sıralı dither ile yumuşak geçişler, hafif renk kayması (gölgeler soğuk, ışıklar sıcak)."""

import math
import random

from PIL import Image

BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def ramp(*hexes):
    return [hexc(h) for h in hexes]


# Ortak paletler (koyudan açığa)
LEAF = ramp("1d3b2a", "2a5a32", "3b7a3a", "56993f", "7fb84c", "b0d96a")
LEAF_DARK = ramp("142c22", "1f4429", "2d5e33", "3f7a3a", "5a9644", "86b85a")
BARK = ramp("2b1a12", "4a2c1b", "6b4127", "8b5a35", "a87548", "c79a68")
STONE = ramp("26252e", "3d3c48", "5a5a68", "7d7e8c", "a3a5b0", "cfd1d8")
WOOD = ramp("3b2414", "5c3a20", "7e532f", "a06e40", "c08d58", "dcb07a")
BERRY = ramp("4a0d1e", "8a1530", "c8243f", "ee4f5e", "ff8f8f")
FIRE = ramp("7a1d08", "c43d0c", "f07a12", "ffb52b", "ffe27a", "fff7d0")
SKIN = ramp("5e3326", "8f5a43", "c48a68", "e8b48e", "fbd3b0")
HAIR = ramp("1e120c", "3a2416", "5c3a22", "7e5530")
SHIRT = ramp("123a37", "1e5650", "2e7a6e", "45a08e", "78c7b1")
PANTS = ramp("1a1a2a", "2a2c44", "3d4163", "585e88")
CLOTH = ramp("6e6a62", "a9a396", "d8d2c2", "f4efe2")
BLUE = ramp("1b2c52", "28457e", "3a66a8", "5b8fd0", "92bff0")
GOLD = ramp("5a3b0c", "8e6214", "c79a2a", "f0cc52", "fff0a0")
FUR_GREY = ramp("2a2a30", "45454f", "62626e", "828392", "a9aab6", "d0d1da")
FUR_BROWN = ramp("2e1c12", "4d2f1c", "71472a", "96633b", "b98454", "d9ab7c")
FUR_ORANGE = ramp("4a1c08", "8a3610", "c0561a", "e07a28", "f5a24d", "ffd08a")
FUR_TAN = ramp("4a3a2c", "6e5843", "93795c", "b59a78", "d3bc9a", "efe0c6")
MUSH_BROWN = ramp("3b2216", "62402a", "8a5e3c", "b08158", "d2a77e")
MUSH_RED = ramp("4a0c0c", "84141a", "c02028", "e84848", "ff8a80")
WHITE = ramp("8a8a8a", "c4c4c4", "eaeaea", "ffffff")
GRASS_BLADE = ramp("1f4a24", "2e6a2f", "45903a", "6ab64a", "98d466")


class Canvas:
    def __init__(self, w, h, seed=1):
        self.w = w
        self.h = h
        self.img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.px = self.img.load()
        self.rng = random.Random(seed)

    # ---------------------------------------------------------- temel
    def put(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            if len(c) == 4 and c[3] < 255:
                o = self.px[x, y]
                a = c[3] / 255.0
                if o[3] == 0:
                    self.px[x, y] = c
                else:
                    self.px[x, y] = (int(o[0] * (1 - a) + c[0] * a), int(o[1] * (1 - a) + c[1] * a),
                                     int(o[2] * (1 - a) + c[2] * a), max(o[3], c[3]))
            else:
                self.px[x, y] = c

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.px[x, y]
        return (0, 0, 0, 0)

    def solid(self, x, y):
        return self.get(x, y)[3] > 0

    def rect(self, x0, y0, x1, y1, c):
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                self.put(x, y, c)

    def hline(self, x0, x1, y, c):
        for x in range(int(x0), int(x1) + 1):
            self.put(x, y, c)

    def vline(self, x, y0, y1, c):
        for y in range(int(y0), int(y1) + 1):
            self.put(x, y, c)

    def line(self, x0, y0, x1, y1, c):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n):
            t = i / max(1, n - 1)
            self.put(round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t), c)

    # ---------------------------------------------------------- gölgeli şekiller
    def _shade(self, r, x, y, v):
        """v: 0..1 arası parlaklık -> rampa rengi (sıralı dither ile)."""
        n = len(r)
        f = max(0.0, min(0.999, v)) * n
        i = int(f)
        frac = f - i
        if i < n - 1 and frac * 16 > BAYER4[y % 4][x % 4] + 0.5:
            i += 1
        return r[min(i, n - 1)]

    def blob(self, cx, cy, rx, ry, r, light=0.55, noise=0.08, lx=-0.6, ly=-0.8, flat_bottom=None):
        """Işık sol üstten gelen yuvarlak, hacimli şekil."""
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                dx = (x + 0.5 - cx) / rx
                dy = (y + 0.5 - cy) / ry
                d = dx * dx + dy * dy
                if d > 1.0:
                    continue
                if flat_bottom is not None and y > flat_bottom:
                    continue
                nz = math.sqrt(max(0.0, 1 - d))
                lum = light + 0.45 * (-(dx * lx + dy * ly) * 0.7 + nz * 0.5 - 0.25)
                lum += (self.rng.random() - 0.5) * noise
                self.put(x, y, self._shade(r, x, y, lum))

    def box(self, x0, y0, x1, y1, r, top=0.75, front=0.35, top_h=None):
        """3/4 kutu: üst yüz açık, ön yüz koyu."""
        top_h = top_h if top_h is not None else max(1, (y1 - y0) // 3)
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                if y < y0 + top_h:
                    v = top + 0.08 * (1 - (x - x0) / max(1, x1 - x0))
                else:
                    v = front - 0.12 * ((y - y0 - top_h) / max(1, y1 - y0 - top_h))
                self.put(x, y, self._shade(r, x, y, v))

    def shadow(self, cx, cy, rx, ry, a=70):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                dx = (x + 0.5 - cx) / rx
                dy = (y + 0.5 - cy) / ry
                if dx * dx + dy * dy <= 1 and 0 <= x < self.w and 0 <= y < self.h:
                    if not self.solid(x, y):
                        self.px[x, y] = (12, 16, 24, a)

    def outline(self, k=0.5, skip_shadow=True):
        """Seçici ana hat: dış kenardaki pikselleri kendi renginin koyusuyla çiz."""
        src = self.img.copy()
        sp = src.load()
        for y in range(self.h):
            for x in range(self.w):
                c = sp[x, y]
                if c[3] < 200:
                    continue
                edge = False
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if not (0 <= nx < self.w and 0 <= ny < self.h) or sp[nx, ny][3] < 200:
                        edge = True
                        break
                if edge:
                    self.px[x, y] = (int(c[0] * k), int(c[1] * k), int(c[2] * k * 1.08), 255)

    def speckle(self, x0, y0, x1, y1, colors, n):
        for _ in range(n):
            x = self.rng.randint(int(x0), int(x1))
            y = self.rng.randint(int(y0), int(y1))
            if self.solid(x, y):
                self.put(x, y, self.rng.choice(colors))

    def save(self, path):
        self.img.save(path)


def tile_from_func(fn, size=16, seed=1):
    c = Canvas(size, size, seed)
    fn(c)
    return c


def bytes_bottom_up(img):
    """Kivy/GL dokuları için alttan üste satır sırası."""
    w, h = img.size
    raw = img.convert("RGBA").tobytes()
    rows = [raw[y * w * 4:(y + 1) * w * 4] for y in range(h)]
    return b"".join(reversed(rows))
