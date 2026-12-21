"""v1.0.0.3.4: TNT dokuları (yapı, yanan yapı, simge). Temel sprite klasörüne yazılır; paketler make_appearance ile."""
import os
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "sprites")
RED, DARK, BAND, WICK, SPARK = (196, 46, 38, 255), (120, 24, 20, 255), (232, 214, 170, 255), (70, 50, 30, 255), (255, 210, 80, 255)


def block(w=14, h=14, lit=False):
    im = Image.new("RGBA", (w, h + 3), (0, 0, 0, 0))
    px = im.load()
    for y in range(3, h + 3):
        for x in range(w):
            edge = x in (0, w - 1) or y in (3, h + 2)
            px[x, y] = DARK if edge else RED
            if not edge and 3 + h // 2 - 2 <= y <= 3 + h // 2 + 1:
                px[x, y] = BAND
    for x in range(3, w - 3, 3):                # şerit üstünde "TNT" çizgileri
        px[x, 3 + h // 2 - 1] = DARK
        px[x, 3 + h // 2] = DARK
    px[w // 2, 2] = WICK
    px[w // 2, 1] = WICK
    if lit:
        px[w // 2, 0] = SPARK
        px[w // 2 + 1, 1] = SPARK
    return im


if __name__ == "__main__":
    block().save(os.path.join(OUT, "tnt.png"))
    block(lit=True).save(os.path.join(OUT, "tnt_lit.png"))
    ic = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    ic.paste(block(12, 12), (2, 0))
    ic.save(os.path.join(OUT, "icon_tnt.png"))
    print("ok")


def mana_icon():
    """v1.0.0.3.4: mana satırı simgesi (10×10 mor-mavi kristal)."""
    im = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    px = im.load()
    rows = {0: (4, 5), 1: (3, 6), 2: (2, 7), 3: (1, 8), 4: (1, 8), 5: (1, 8), 6: (2, 7), 7: (3, 6), 8: (4, 5)}
    for y, (a, b) in rows.items():
        for x in range(a, b + 1):
            edge = x in (a, b) or y in (0, 8)
            px[x, y] = (60, 40, 140, 255) if edge else ((150, 120, 255, 255) if x < 5 else (100, 90, 230, 255))
    px[3, 3] = (230, 225, 255, 255)
    return im


if __name__ == "__main__":
    mana_icon().save(os.path.join(OUT, "hud_mana.png"))
