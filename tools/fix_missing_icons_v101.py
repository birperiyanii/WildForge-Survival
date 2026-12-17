"""v1.0.1 denetim: bir ikon setinde eksik kalan ikonları diğer setten türetir (tools/audit_data.py bulur).
Doğal (24 px) -> temel (16 px): alan ortalamasıyla küçültme + alfa eşiği (keskin kenar).
Temel (16 px) -> Doğal (24 px): her pikseli koruyan en yakın komşu büyütme."""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")
DOG = os.path.join(ROOT, "assets", "packs", "dogal")

TO_BASE = ("copper_brooch", "desert_cloak", "leather_belt", "wool_cape")
TO_DOGAL = ("explorer_compass",)


def down(src, dst, n=16):
    im = Image.open(src).convert("RGBA").resize((n, n), Image.BOX)
    px = im.load()
    for y in range(n):
        for x in range(n):
            r, g, b, a = px[x, y]
            px[x, y] = (r, g, b, 255 if a >= 110 else 0)
    im.save(dst)


def up(src, dst, n=24):
    Image.open(src).convert("RGBA").resize((n, n), Image.NEAREST).save(dst)


def main():
    for i in TO_BASE:
        d = os.path.join(SPR, "icon_%s.png" % i)
        if not os.path.exists(d):
            down(os.path.join(DOG, "icon_%s.png" % i), d)
            print("temel:", i)
    for i in TO_DOGAL:
        d = os.path.join(DOG, "icon_%s.png" % i)
        if not os.path.exists(d):
            up(os.path.join(SPR, "icon_%s.png" % i), d)
            print("Doğal:", i)


if __name__ == "__main__":
    main()
