"""1.0.0.4 Bakırlı Kaya (eski adı Cevherli Kaya; kullanıcı 2026-12-24 "Evet, olsun"): Yeni Tarz, Fantezi ve Doğal
paketlerindeki mavi kristal noktalar bakır turuncusu olur; biçim ve öbür pikseller aynı kalır. Bu görselden daha
önce türetilmiş nesneler (kömür, gümüş, fosil, hurda) dokunulmaz. Çalıştır: python tools/make_v1040_copper.py"""
import colorsys
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    for pk in ("yenitarz", "fantezi", "dogal"):
        p = os.path.join(ROOT, "assets", "packs", pk, "mineral_rock.png")
        im = Image.open(p).convert("RGBA")
        n = 0
        for y in range(im.height):
            for x in range(im.width):
                r, g, b, a = im.getpixel((x, y))
                h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
                if a and 0.44 < h < 0.62 and s > 0.16 and (g + b) / 2 - r > 24:
                    c = colorsys.hsv_to_rgb(0.065 + 0.03 * (v - 0.5), min(0.92, max(0.45, s * 1.35 + 0.1)), min(1.0, v * 1.06))
                    im.putpixel((x, y), tuple(int(q * 255) for q in c) + (a,))
                    n += 1
        if n:
            im.save(p)
        print(pk, n)


if __name__ == "__main__":
    main()
