"""1.0.0.3.9 (kullanıcı "1.0.0.3.9'da"): Yeni Tarz pakette hâlâ Klasik çizimle duran 45 dünya nesnesi, 1.0.0.3.8'in
onaylı yöntemiyle (tools/yeni_tarz/restyle.py) yeni tarza çevrilir. Yollar döşenen parça: çizgisiz, düz ışık.
Çalıştırma: python tools/make_v1039_yeni45.py [--sheet çıktı.png]"""
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "yeni_tarz"))
from restyle import restyle  # noqa: E402

SPR = os.path.join(ROOT, "assets", "sprites")
YT = os.path.join(ROOT, "assets", "packs", "yenitarz")
GROUPS = [
    ("Ağaç ve bitki", "acacia baobab bamboo saguaro pond_dusk_moss pond_gold_reed pond_rose_lotus pond_violet_lily coral"),
    ("Doğal", "stalagmite ice_block ice_crystal ice_pillar crystal_cluster ash_pile shell_pile termite_mound "
              "sandstone_arch adobe_ruin inuksuk beaver_dam artifact_pile"),
    ("Yollar", "road_dirt road_stone road_forest road_desert road_swamp road_boardwalk road_bridge road_pass "
               "road_tunnel road_crystal"),
    ("Yapılar", "ladder pit_rope support_beam crane terrarium charcoal_filter moss_filter reed_filter"),
    ("Araçlar", "veh_balloon veh_canoe veh_sled veh_drill veh_harvester"),
]
KINDS = [k for _g, s in GROUPS for k in s.split()]


def files(kind):
    out = []
    for fn in sorted(os.listdir(SPR)):
        if not fn.endswith(".png"):
            continue
        b = fn[:-4]
        if b == kind or re.match(re.escape(kind) + r"(_[a-z0-9]+|__[a-z0-9]+)+$", b):
            out.append(b)
    return out


def build():
    done = {}
    for k in KINDS:
        fs = files(k)
        tile = k.startswith("road_")
        for b in fs:
            if os.path.exists(os.path.join(YT, b + ".png")):
                continue
            im = restyle(Image.open(os.path.join(SPR, b + ".png")), outline=not tile, tile=tile)
            im.save(os.path.join(YT, b + ".png"))
        done[k] = fs
    return done


def sheet(path, done):
    sc = 3
    fb = ImageFont.truetype(os.path.join(ROOT, "assets/fonts/FiraSans-Bold.ttf"), 22)
    cell = 64 * sc // 2 + 20
    rows = []
    for g, s in GROUPS:
        rows.append((g, s.split()))
    W = 12 * cell + 200
    Hh = sum(((len(ks) + 5) // 6) * (cell * 1 + 10) for _g, ks in rows) + 40 * len(rows) + 20
    im = Image.new("RGB", (W, Hh), (60, 92, 52))
    d = ImageDraw.Draw(im)
    y = 10
    for g, ks in rows:
        d.text((10, y), g + "  (her çiftte solda Klasik, sağda Yeni Tarz)", font=fb, fill=(250, 240, 210))
        y += 36
        for i, k in enumerate(ks):
            fs = done.get(k) or []
            b = fs[0] if fs else k
            x = 10 + (i % 6) * 2 * cell
            if i and i % 6 == 0:
                y += cell + 10
            for j, src in enumerate((SPR, YT)):
                p = os.path.join(src, b + ".png")
                if not os.path.exists(p):
                    continue
                a = Image.open(p).convert("RGBA")
                f = min(sc, (cell - 8) / max(a.width, a.height))
                a = a.resize((max(1, int(a.width * f)), max(1, int(a.height * f))), Image.NEAREST)
                im.paste(a, (x + j * cell + (cell - a.width) // 2, y + (cell - a.height) // 2), a)
        y += cell + 14
    im.save(path)


if __name__ == "__main__":
    dn = build()
    print(sum(len(v) for v in dn.values()), "dosya")
    if "--sheet" in sys.argv:
        sheet(sys.argv[sys.argv.index("--sheet") + 1], dn)
