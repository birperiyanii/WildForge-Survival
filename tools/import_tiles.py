"""Kullanıcının BİYOMLAR (zemin karoları) sayfasındaki (assets/source/biome_ground_sheet.png) her biyomun 2x2
sade zemin karosunu, o zemin türünün 4 varyantı olarak tiles.bin'e yazar (16x16, satırlar alttan üste RGBA)."""
import json, os
import numpy as np
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "source", "biome_ground_sheet.png")
SP = os.path.join(ROOT, "assets", "sprites")              # klasik karolar (taban)
PACK = os.path.join(ROOT, "assets", "source", "yeni_pack")      # "Yeni" doku paketi
S = 86              # 2x2 bloğun kenarı (sayfa pikseli)
BLOCKS = {          # karo adı: blok sol-üst köşe   (sayfadaki biyom)
    "grass": (25, 103),          # Yeşil Orman
    "meadow": (245, 103),        # Çayır
    "forest": (463, 103),        # Sık Orman
    "leaves": (683, 103),        # Sonbahar Ormanı
    "sand": (903, 103),          # Çöl
    "dune": (903, 103),
    "snow": (1123, 103),         # Karlı Orman
    "marsh": (245, 218),         # Bataklık
    "rocky": (463, 218),         # Kayalık Dağlar
    "jungle": (683, 218),        # Tropikal Orman
    "basalt": (903, 525),        # Volkanik Bölge: lav çatlaklı karo yürünür zeminde yanıltıcı, Kül Diyarı karosu
    "dirt_floor": (25, 372),     # Yüzey Altı (yalnız alt sıra: üst sırada çim şeridi var)
    "cave_floor": (213, 372),    # Sığ Madenler
    "ancient_floor": (590, 372),  # Antik Yeraltı
    "dry": (25, 525),            # Savan
    "ash": (903, 525),           # Kül Diyarı
    "mud": (463, 640),           # Derin Bataklık
}
BOTTOM_ONLY = {"dirt_floor"}
# Karlı Dağlar, Mantar Ormanı, Kristal Mağaraları karoları süs (kaya/mantar/kristal) dolu: zeminde duvar kâğıdı
# gibi tekrar ettiği için eski karolar korunur.
INSET = 4


def quads(im, name, x, y):
    h = S / 2.0
    cells = [(0, 1), (1, 1)] if name in BOTTOM_ONLY else [(0, 0), (1, 0), (0, 1), (1, 1)]
    out = []
    for i, j in cells:
        x0, y0 = x + i * h + INSET, y + j * h + INSET
        out.append(im.crop((round(x0), round(y0), round(x0 + h - 2 * INSET), round(y0 + h - 2 * INSET)))
                   .resize((16, 16), Image.LANCZOS).convert("RGBA"))
    if len(out) == 2:
        out += [ImageOps.mirror(t) for t in out]
    return out


def main():
    im = Image.open(SRC).convert("RGB")
    idx = json.load(open(os.path.join(SP, "tiles.json")))
    blob = bytearray(open(os.path.join(SP, "tiles.bin"), "rb").read())
    n = 0
    for name, (x, y) in BLOCKS.items():
        for o, t in zip(idx["tiles"].get(name, []), quads(im, name, x, y)):
            blob[o:o + 1024] = np.array(t)[::-1].tobytes()          # alttan üste
            n += 1
    os.makedirs(PACK, exist_ok=True)
    open(os.path.join(PACK, "tiles.bin"), "wb").write(bytes(blob))
    open(os.path.join(PACK, "tiles.json"), "w").write(open(os.path.join(SP, "tiles.json")).read())
    print("%d zemin karosu yazıldı (%d tür)" % (n, len(BLOCKS)))


if __name__ == "__main__":
    main()
