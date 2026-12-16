"""v1.0.0 arayüz parçaları (kullanıcı görsellerine göre): parşömen pencere (ahşap kenar + altın köşe), kurdele,
parşömen iç kutu, küp blok ikonları (Yaratıcı > Bloklar). Piksel sanat, 9 dilimli kullanım için."""
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "sprites")


def parchment(w=96, h=96, border=10, seed=3):
    rng = np.random.default_rng(seed)
    base = np.array([236, 214, 170], float)
    n = rng.normal(0, 1, (h, w))
    from scipy import ndimage as nd
    n = nd.gaussian_filter(n, 2.0) * 9 + nd.gaussian_filter(rng.normal(0, 1, (h, w)), 0.6) * 3
    img = np.clip(base[None, None, :] + n[..., None] * np.array([1.0, 0.9, 0.7]), 0, 255)
    yy, xx = np.mgrid[0:h, 0:w]
    edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)).astype(float)
    burn = np.clip(1 - (edge - border) / 10.0, 0, 1)[..., None]
    img = img * (1 - 0.22 * burn) + np.array([150, 105, 60]) * 0.22 * burn
    a = np.full((h, w), 255, np.uint8)
    out = np.dstack([img.astype(np.uint8), a])
    im = Image.fromarray(out, "RGBA")
    d = ImageDraw.Draw(im)
    wood = [(92, 54, 26), (128, 80, 40), (160, 104, 54), (110, 66, 32)]
    for i, c in enumerate(wood):                               # ahşap kenar
        d.rectangle([i, i, w - 1 - i, h - 1 - i], outline=c + (255,))
    for i in range(4, border - 2):
        d.rectangle([i, i, w - 1 - i, h - 1 - i], outline=(140 - i * 3, 92 - i * 2, 48 - i, 255))
    d.rectangle([border - 2, border - 2, w - border + 1, h - border + 1], outline=(70, 40, 20, 255))
    gold = [(120, 82, 30), (200, 150, 60), (240, 200, 110), (255, 236, 170)]
    for cx, cy, sx, sy in ((0, 0, 1, 1), (w - 1, 0, -1, 1), (0, h - 1, 1, -1), (w - 1, h - 1, -1, -1)):
        for k in range(14):                                    # L biçimli altın köşe
            for t in range(4):
                for px, py in ((cx + sx * k, cy + sy * t), (cx + sx * t, cy + sy * k)):
                    d.point((px, py), fill=gold[min(3, t if k > 2 else 3 - t)] + (255,))
        d.point((cx + sx * 6, cy + sy * 2), fill=(90, 60, 20, 255))
        d.point((cx + sx * 2, cy + sy * 6), fill=(90, 60, 20, 255))
    return im


def inset(w=48, h=24):
    im = Image.new("RGBA", (w, h), (226, 200, 152, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=(150, 110, 62, 255))
    d.rectangle([1, 1, w - 2, h - 2], outline=(244, 226, 190, 255))
    d.rectangle([2, 2, w - 3, h - 3], outline=(196, 160, 110, 255))
    return im


def ribbon(w=120, h=28):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    body = (226, 196, 140, 255)
    dark = (150, 108, 60, 255)
    d.polygon([(0, 6), (16, 6), (16, h - 2), (0, h - 2), (6, (h + 4) // 2)], fill=(198, 160, 100, 255),
              outline=dark)
    d.polygon([(w - 1, 6), (w - 17, 6), (w - 17, h - 2), (w - 1, h - 2), (w - 7, (h + 4) // 2)],
              fill=(198, 160, 100, 255), outline=dark)
    d.rectangle([12, 2, w - 13, h - 6], fill=body, outline=dark)
    d.line([14, 4, w - 15, 4], fill=(246, 228, 190, 255))
    d.line([14, h - 8, w - 15, h - 8], fill=(200, 164, 110, 255))
    return im


def cube(top, side, front, n=32, pattern=None, seed=0):
    """Küçük izometrik küp ikonu: üst, sol ve ön yüz renkleri (+ desen)."""
    rng = random.Random(seed)
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    px = im.load()
    s = n // 2

    def shade(c, k):
        return tuple(max(0, min(255, int(v * k))) for v in c) + (255,)
    for y in range(n):
        for x in range(n):
            # üst eşkenar dörtgen
            dx, dy = abs(x - s + 0.5), y - n * 0.27
            if abs(dy) * 2 + dx <= s * 0.98 and y < n * 0.55:
                c = top
                k = 1.0 + (rng.random() - 0.5) * 0.12
            elif x < s and y >= n * 0.27 + (x / 2) * -1 + s * 0.5 - (s - x) * 0.5 and y <= n - 2 - (s - x) * 0.5 \
                    and y >= n * 0.27 + (s - x) * 0.5 - 0.5 and x >= 1:
                c = side
                k = 0.82 + (rng.random() - 0.5) * 0.1
            elif x >= s and y <= n - 2 - (x - s) * 0.5 and y >= n * 0.27 + (x - s) * 0.5 - 0.5 and x <= n - 2:
                c = front
                k = 0.68 + (rng.random() - 0.5) * 0.1
            else:
                continue
            if pattern:
                k *= pattern(x, y)
            px[x, y] = shade(c, k)
    a = np.array(im)
    m = a[..., 3] > 0
    e = np.zeros_like(m)
    e[1:] |= m[:-1]; e[:-1] |= m[1:]; e[:, 1:] |= m[:, :-1]; e[:, :-1] |= m[:, 1:]
    e &= ~m
    a[e] = (40, 26, 16, 255)
    return Image.fromarray(a, "RGBA")


if __name__ == "__main__":
    parchment().save(os.path.join(OUT, "ui_parchment.png"))
    inset().save(os.path.join(OUT, "ui_parch_inset.png"))
    ribbon().save(os.path.join(OUT, "ui_ribbon.png"))
    print("ok")


BLOCKS = ("grass", "forest", "meadow", "dry", "sand", "dirt_floor", "rocky", "mountain", "water", "deep", "snow", "ice",
          "lava", "moss", "mud", "marsh", "ash", "basalt", "mycel", "dune", "jungle", "leaves", "cave_floor",
          "crystal_floor", "ancient_floor")


def tile_img(name, variant=0):
    import json
    d = json.load(open(os.path.join(ROOT, "assets", "packs", "dogal", "tiles.json")))
    blob = open(os.path.join(ROOT, "assets", "packs", "dogal", "tiles.bin"), "rb").read()
    n = d["size"]
    o = d["tiles"][name][variant]
    return Image.frombytes("RGBA", (n, n), blob[o:o + n * n * 4])


def tile_cube(name, N=48):
    """Gerçek zemin dokusundan izometrik küp: üst yüz döşeme, yan yüzler aynı dokunun koyulaşmış hali."""
    t = tile_img(name).convert("RGBA").resize((32, 32), Image.NEAREST)
    top = np.array(t).astype(float)
    side_src = top.copy()
    if name in ("grass", "forest", "meadow", "jungle", "moss", "leaves"):       # çimen küpü: yan yüz toprak
        dirt = np.array(tile_img("dirt_floor").convert("RGBA").resize((32, 32), Image.NEAREST)).astype(float)
        side_src = dirt.copy()
        side_src[:5] = top[:5]
    out = np.zeros((N, N, 4), np.uint8)
    cx, ty, h = N / 2.0, 3, 21                # üst eşkenar dörtgen: genişlik N-4, yükseklik ~h
    hw = N / 2.0 - 2
    side_h = N - 4 - h
    for y in range(N):
        for x in range(N):
            # üst yüz: (u, v) dokuya ters izometrik eşleme
            dx, dy = (x + 0.5 - cx) / hw, (y + 0.5 - ty - h / 2.0) / (h / 2.0)
            u, v = (dx + dy) / 2 + 0.5, (dy - dx) / 2 + 0.5
            if 0 <= u < 1 and 0 <= v < 1:
                c = top[int(v * 32), int(u * 32)] * 1.0
                out[y, x] = np.clip(c, 0, 255)
                continue
            # yan yüzler
            if x < cx:
                yy = y - (ty + h / 2.0 + (x - 2) / hw * h / 2.0)
                if 0 <= yy < side_h and x >= 2:
                    u = (x - 2) / hw
                    c = side_src[min(31, int(yy / side_h * 32)), min(31, int(u * 32))] * np.array([0.78, 0.78, 0.78, 1])
                    out[y, x] = np.clip(c, 0, 255)
            else:
                yy = y - (ty + h - (x - cx) / hw * h / 2.0)
                if 0 <= yy < side_h and x <= N - 3:
                    u = (x - cx) / hw
                    c = side_src[min(31, int(yy / side_h * 32)), min(31, int(u * 32))] * np.array([0.6, 0.6, 0.62, 1])
                    out[y, x] = np.clip(c, 0, 255)
    out[..., 3] = np.where(out[..., 3] > 0, 255, 0)
    m = out[..., 3] > 0
    e = np.zeros_like(m)
    e[1:] |= m[:-1]; e[:-1] |= m[1:]; e[:, 1:] |= m[:, :-1]; e[:, :-1] |= m[:, 1:]
    e &= ~m
    out[e] = (40, 26, 16, 255)
    return Image.fromarray(out, "RGBA")


def make_cubes():
    for b in BLOCKS:
        tile_cube(b).save(os.path.join(OUT, "cube_%s.png" % b))


if __name__ == "__main__":
    make_cubes()
