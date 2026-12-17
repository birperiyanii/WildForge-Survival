"""v1.1.0 Uyku Tulumu ikonu (piksel çizim). Çıktı: assets/sprites (16 px) ve assets/packs/dogal (24 px);
diğer görünüm paketleri tools/make_appearance.py ile bunlardan üretilir."""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = ((os.path.join(ROOT, "assets", "sprites"), 16), (os.path.join(ROOT, "assets", "packs", "dogal"), 24))

OUTL = (46, 30, 20, 255)
BAG = (74, 120, 70, 255)
BAG_D = (52, 88, 52, 255)
BAG_L = (112, 160, 96, 255)
LIN = (226, 204, 150, 255)       # iç astar / yastık
LIN_D = (190, 162, 110, 255)
STRAP = (128, 82, 44, 255)


def draw(n):
    """Yatık, yarı açık tulum: sağda rulo, solda astarlı başlık. 24 px'lik ızgarada çizilip küçültülmez;
    her boyut kendi ızgarasında çizilir (piksel netliği)."""
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    px = im.load()
    k = n / 24.0

    def rect(x0, y0, x1, y1, c):
        for y in range(int(y0 * k), max(int(y0 * k) + 1, int(round(y1 * k)))):
            for x in range(int(x0 * k), max(int(x0 * k) + 1, int(round(x1 * k)))):
                if 0 <= x < n and 0 <= y < n:
                    px[x, y] = c
    # gövde
    rect(2, 9, 22, 18, OUTL)
    rect(3, 10, 21, 17, BAG)
    rect(3, 10, 21, 11, BAG_L)
    rect(3, 16, 21, 17, BAG_D)
    # astarlı başlık (yastık)
    rect(3, 10, 8, 17, LIN)
    rect(3, 15, 8, 17, LIN_D)
    rect(8, 9, 9, 18, OUTL)
    # sağ uçta rulo
    rect(16, 7, 23, 19, OUTL)
    rect(17, 8, 22, 18, BAG)
    rect(17, 8, 22, 9, BAG_L)
    rect(18, 11, 21, 15, BAG_D)
    rect(19, 12, 20, 14, BAG)
    # kayış
    rect(13, 9, 15, 18, STRAP)
    rect(13, 13, 15, 14, (200, 170, 80, 255))
    return im


def main():
    for d, n in OUT:
        draw(n).save(os.path.join(d, "icon_sleeping_bag.png"))
        print("icon_sleeping_bag", n, d)


if __name__ == "__main__":
    main()
