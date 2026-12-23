"""v1.0.0.3.7 araç görselleri (kullanıcı istekleri, 2026-12-23): Uçan Balon, Buz Kızağı, Bataklık Kanosu,
Matkaplı Kazıcı, Ağaç Biçer.

Onaylı eşya ikonu tarzı (tools/make_v1037_items.py, yeni_esya.py): harf ızgarasıyla çizilir, koyu mor-siyah
(40,25,47) dış hat kendiliğinden eklenir, renkler dolgun, üstte açık vurgu.
- assets/sprites/icon_<id>.png: 16x16 eşya ikonu
- assets/sprites/<id>.png: dünyada duran araç (yer görseli, sanat pikseli = dünya pikseli/PS)
- assets/sprites/veh_balloon_front.png: binilen balonun sepet önü (oyuncunun bacaklarını örter)
Çalıştırma: python tools/make_v1037_vehicles.py [--sheet çıktı.png]"""

import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from make_v1037_items import outline   # noqa: E402

SPR = os.path.join(ROOT, "assets", "sprites")

PAL = {
    # balon: kırmızı-sarı şeritli kumaş, hasır sepet, ip
    "R": (214, 58, 52), "r": (150, 34, 40), "P": (240, 110, 90), "Y": (250, 206, 70), "y": (214, 150, 40),
    "b": (122, 78, 40), "B": (176, 120, 62), "H": (214, 168, 98), "k": (70, 54, 48),
    # ahşap / demir / deri
    "w": (120, 76, 40), "W": (170, 112, 60), "h": (214, 160, 96), "s": (96, 102, 118), "S": (150, 158, 176),
    "L": (206, 214, 228), "l": (122, 80, 52),
    # kızak: buz mavisi kızaklar
    "i": (110, 170, 214), "I": (176, 222, 246),
    # kano: koyu yeşil-kahve gövde
    "g": (64, 104, 58), "G": (98, 146, 80), "q": (150, 196, 110),
    # kazıcı: sarı gövde, gri matkap
    "o": (220, 160, 40), "O": (250, 204, 70), "d": (78, 82, 96), "D": (130, 136, 152), "E": (190, 196, 210),
    # biçer: yeşil gövde, testere
    "v": (60, 140, 70), "V": (110, 190, 100), "c": (60, 64, 76), "x": (230, 236, 244),
    # ametist süs
    "a": (160, 90, 210), "A": (210, 150, 250),
}


def grid(rows, w=None, h=None):
    w = w or max(len(r) for r in rows)
    h = h or len(rows)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for y, r in enumerate(rows):
        for x, ch in enumerate(r.ljust(w, ".")[:w]):
            if ch != ".":
                px[x, y] = PAL[ch] + (255,)
    return outline(im)


# ------------------------------------------------------------------ 16x16 ikonlar
ICONS = {
    "veh_balloon": [
        "................",
        ".....RRRRRR.....",
        "...RPYYRRRRRR...",
        "..RPYYYRRRRRRr..",
        "..RPYYYRRRRRRr..",
        ".RRPYYYRRRRRRrr.",
        ".RRRYYYRRRRRRrr.",
        "..RRYYYRRRRRrr..",
        "...RRYYRRRRrr...",
        "....rRRRRRrr....",
        ".....k....k.....",
        ".....k....k.....",
        "....bHHHHHHb....",
        "....bBbBbBbb....",
        "....bbbbbbbb....",
        "................"],
    "veh_sled": [
        "................",
        "................",
        "................",
        "..lWWWWWWWWl....",
        "..lWhhhhhhWl....",
        "..lWWWWWWWWlA...",
        "..llllllllll....",
        "...s..s..s..s...",
        "...s..s..s..s...",
        "IIIIIIIIIIIIII..",
        ".iiiiiiiiiiiiIi.",
        "..............ii",
        "................",
        "................",
        "................",
        "................"],
    "veh_canoe": [
        "................",
        "................",
        "............k...",
        "...........k....",
        "..........k.....",
        ".........k......",
        "........k.......",
        "q......k.......q",
        "GqGGGGkGGGGGGqG.",
        ".gGGGGGGGGGGGGg.",
        "..ggwwwwwwwwgg..",
        "...gggggggggg...",
        ".......kA.......",
        "......kk........",
        "................",
        "................"],
    "veh_drill": [
        "................",
        "................",
        "......SSS.......",
        "....OOOOOOOs....",
        "...OOhOOOOOoE...",
        "...OOOOaOOOoED..",
        "...OOOOOOOOoEEDd",
        "...oOOOOOOOoEDd.",
        "...ooooooooo....",
        "...dddddddddd...",
        "..dDDdDDdDDdDd..",
        "..ddddddddddddd.",
        "...dd..dd..dd...",
        "................",
        "................",
        "................"],
    "veh_harvester": [
        "................",
        "...........x....",
        "..........xEx...",
        "....VVVVV.xEDx..",
        "...VVhVVVvxEcDx.",
        "...VVVVaVvxDccDx",
        "...VVVVVVvxEcDx.",
        "...vVVVVVv.xDDx.",
        "...vvvvvvv..xx..",
        "...dddddddddd...",
        "..dDDdDDdDDdDd..",
        "..ddddddddddddd.",
        "...dd..dd..dd...",
        "................",
        "................",
        "................"],
}

# ------------------------------------------------------------------ dünya görselleri (park hâli)
WORLD = {
    "veh_balloon": [
        "........RRRRRRRRRR........",
        "......RRPPYYYYRRRRRR......",
        ".....RPPYYYYYYRRRRRRr.....",
        "....RPPYYYYYYYRRRRRRRr....",
        "...RRPYYYYYYYYRRRRRRRrr...",
        "...RRPYYYYYYYYRRRRRRRrr...",
        "..RRRPYYYYYYYYRRRRRRRRrr..",
        "..RRRRYYYYYYYYRRRRRRRRrr..",
        "..RRRRYYYYYYYYRRRRRRRRrr..",
        "..RRRRYYYYYYYYRRRRRRRRrr..",
        "...RRRYYYYYYYYRRRRRRRrr...",
        "...RRRRYYYYYYRRRRRRRRrr...",
        "....RRRYYYYYYRRRRRRRrr....",
        ".....RRRYYYYRRRRRRrrr.....",
        "......rRRYYRRRRRRrr.......",
        ".......rrRRRRRRrrr........",
        ".........rrrrrrr..........",
        ".........k.....k..........",
        "........k.......k.........",
        "........k.......k.........",
        ".......k.........k........",
        ".......k.........k........",
        "......bHHHHHHHHHHHb.......",
        "......bBBbBBbBBbBBb.......",
        "......bBbBBbBBbBBbb.......",
        "......bBBbBBbBBbBBb.......",
        "......bbbbbbbbbbbbb.......",
    ],
    "veh_sled": [
        "...lWWWWWWWWWWWWWWl.....",
        "...lWhhhhhhhhhhhhWl.....",
        "...lWWWWWWWWWWWWWWlA....",
        "...llllllllllllllll.....",
        "....s...s....s...s......",
        "....s...s....s...s......",
        "IIIIIIIIIIIIIIIIIIIII...",
        ".iiiiiiiiiiiiiiiiiiiiIi.",
        "......................ii",
    ],
    "veh_canoe": [
        "qq..........................qq",
        "GqqGGGGGGGGGGGGGGGGGGGGGGGGqqG",
        ".gGGGGGGGGGGGGGGGGGGGGGGGGGGg.",
        "..gGwwwwwwwwwwwwwwwwwwwwwwGg..",
        "...ggGGGGGGGGGAGGGGGGGGGGgg...",
        ".....gggggggggggggggggggg.....",
    ],
    "veh_drill": [
        ".......SSSS..............",
        ".....OOOOOOOOOOs.........",
        "....OOhhhhhhhOOoE........",
        "....OOOOOOOOOOOoEE.......",
        "....OOOOOaOOOOOoEED......",
        "....OOOOOOOOOOOoEEDD.....",
        "....oOOOOOOOOOOoEEDDd....",
        "....oOOOOOOOOOOoEEDd.....",
        "....ooooooooooooEDd......",
        "...ddddddddddddddd.......",
        "..dDDDdDDDdDDDdDDDd......",
        "..dddddddddddddddddd.....",
        "...ddd..ddd..ddd.........",
    ],
    "veh_harvester": [
        "...................x.x.x..",
        "..................xEEEEEx.",
        ".....VVVVVVVVVV..xEEEDDDDx",
        "....VVhhhhhhhVVv..xEDDDDDx",
        "....VVVVVVVVVVVv.xEDDccDDx",
        "....VVVVVaVVVVVvvvxEDccDDx",
        "....VVVVVVVVVVVv.xEDDDDDDx",
        "....vVVVVVVVVVVv..xDDDDDDx",
        "....vvvvvvvvvvvv.xDDDDDDx.",
        "...ddddddddddddddd.x.x.x..",
        "..dDDDdDDDdDDDdDDDd.......",
        "..dddddddddddddddddd......",
        "...ddd..ddd..ddd..........",
    ],
}
BALLOON_FRONT = [
    "bHHHHHHHHHHHb",
    "bBBbBBbBBbBBb",
    "bBbBBbBBbBBbb",
    "bBBbBBbBBbBBb",
    "bbbbbbbbbbbbb",
]


def build():
    out = []
    for k, rows in ICONS.items():
        im = grid(rows, 16, 16)
        im.save(os.path.join(SPR, "icon_%s.png" % k), optimize=True)
        out.append(("icon_" + k, im))
    for k, rows in WORLD.items():
        im = grid(rows)
        im.save(os.path.join(SPR, "%s.png" % k), optimize=True)
        out.append((k, im))
    im = grid(BALLOON_FRONT)
    im.save(os.path.join(SPR, "veh_balloon_front.png"), optimize=True)
    out.append(("veh_balloon_front", im))
    import json                                   # ikon listesi (eşya ikonu kuralı: her yeni eşya kayıtlı)
    mp = os.path.join(ROOT, "assets", "source", "item_icons_v1037.json")
    data = json.load(open(mp, encoding="utf-8"))
    for k in ICONS:
        data[k] = "çizim"
    with open(mp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=0)
    return out


if __name__ == "__main__":
    res = build()
    if "--sheet" in sys.argv:
        path = sys.argv[sys.argv.index("--sheet") + 1]
        s = 6
        W = sum(im.width * s + 24 for _, im in res)
        H = max(im.height for _, im in res) * s + 24
        sh = Image.new("RGBA", (W, H), (60, 70, 60, 255))
        x = 12
        for _, im in res:
            sh.alpha_composite(im.resize((im.width * s, im.height * s), Image.NEAREST), (x, 12))
            x += im.width * s + 24
        sh.save(path)
    print(len(res), "görsel")
