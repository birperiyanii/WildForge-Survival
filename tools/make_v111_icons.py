"""v1.1.1 ikonları: Canlandırma İksiri (Sağlık İksiri ikonunun altın/mavi tonlu türevi). Temel 16 px ve Doğal 24 px."""
import colorsys
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETS = (os.path.join(ROOT, "assets", "sprites"), os.path.join(ROOT, "assets", "packs", "dogal"))


def hue_shift(src, dst, hue, sat=1.1):
    im = Image.open(src).convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            h, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
            if s > 0.25 and (h < 0.08 or h > 0.9):           # kırmızı sıvı -> altın
                h = hue
                s = min(1.0, s * sat)
            r2, g2, b2 = colorsys.hls_to_rgb(h, l, s)
            px[x, y] = (int(r2 * 255), int(g2 * 255), int(b2 * 255), a)
    im.save(dst)


def main():
    for d in SETS:
        hue_shift(os.path.join(d, "icon_health_potion.png"), os.path.join(d, "icon_revive_potion.png"), 0.13)
        print("icon_revive_potion", d)


if __name__ == "__main__":
    main()
