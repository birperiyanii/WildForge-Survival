"""v1.0.0.3.8: Fantezi ve Doğal paketlerine (depoda duran iki paket) yeni tarz çizimlerin (kaya, maden, mağara ve maden girişleri) Fantezi tarzı
sürümlerini yazar. Tarz, kullanıcının onayladığı karşılaştırmadaki (doku-yeni-13.png) Fantezi satırıdır: renk biraz
mora kayar, doygunluk ve parlaklık artar, dış çizgi mor olur ve birkaç parıltı pikseli eklenir.

Kullanım: python3 tools/make_fantezi_yeni.py"""
import colorsys
import os
import random

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YENI = os.path.join(ROOT, "assets", "packs", "yenitarz")
PACKS = os.path.join(ROOT, "assets", "packs")


def _dark(c):
    return sum(c) / 3 < 48 and max(c) - min(c) < 30


def fantezi(im, seed):
    im = im.convert("RGBA")
    px = im.load()
    pts = []
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            if _dark((r, g, b)):
                px[x, y] = (70, 30, 90, a)
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            h, s, v = (h + 0.02) % 1, min(1, s * 1.25), min(1, v * 1.05)
            px[x, y] = tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, s, v)) + (a,)
            if a > 200:
                pts.append((x, y))
    rnd = random.Random(seed)
    for x, y in rnd.sample(pts, min(max(2, len(pts) // 180), len(pts))):
        px[x, y] = (255, 250, 210, 255)
    return im


def dogal(im, seed):
    """Doğal satırı: doygunluk ve parlaklık biraz düşer, dış çizgi toprak kahvesi."""
    im = im.convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            if _dark((r, g, b)):
                px[x, y] = (62, 48, 40, a)
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            px[x, y] = tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, s * 0.85, v * 0.95)) + (a,)
    return im


def main():
    for pack, fn_ in (("fantezi", fantezi), ("dogal", dogal)):
        n = 0
        for fn in sorted(os.listdir(YENI)):
            if not fn.endswith(".png"):
                continue
            fn_(Image.open(os.path.join(YENI, fn)), sum(map(ord, fn))).save(os.path.join(PACKS, pack, fn))
            n += 1
        print("%s: %d yeni tarz görsel" % (pack, n))


if __name__ == "__main__":
    main()
