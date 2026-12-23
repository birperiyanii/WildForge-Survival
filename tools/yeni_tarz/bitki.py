"""v1.0.0.3.8 Yeni Tarz bitkiler: Klasik çizimin şekli korunur, onaylı yeni tarza çevrilir
(4 kademeli renk rampası, ışık sol üstten, gölgeler mora / ışıklar sarıya kayar, koyu mor dış çizgi)."""
import colorsys, math, os, sys
from PIL import Image

OUT = (38, 26, 38, 255)


def hue_toward(h, target, amt):
    d = ((target - h + 0.5) % 1.0) - 0.5
    return (h + d * amt) % 1.0


def restyle(im, outline=True, light=0.22):
    im = im.convert("RGBA")
    W, H = im.size
    px = im.load()
    bb = im.getbbox() or (0, 0, W, H)
    cx, cy = (bb[0] + bb[2]) / 2.0, (bb[1] + bb[3]) / 2.0
    hw, hh = max(1.0, (bb[2] - bb[0]) / 2.0), max(1.0, (bb[3] - bb[1]) / 2.0)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    op = out.load()
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a < 100:
                continue
            if a < 200:                                   # yarı saydam gölge vb. olduğu gibi
                op[x, y] = (r, g, b, a)
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            # sol üstten ışık
            t = -((x - cx) / hw * 0.45 + (y - cy) / hh * 0.75)
            v2 = v + t * light
            # kenarlara yakın pikseller biraz koyu (hacim)
            edge = sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                       if not (0 <= x + dx < W and 0 <= y + dy < H) or px[x + dx, y + dy][3] < 100)
            v2 -= 0.06 * edge
            lv = 0 if v2 < 0.36 else 1 if v2 < 0.58 else 2 if v2 < 0.78 else 3
            if s < 0.12:                                   # gri/beyaz: tonu koru, sadece kademele
                nv = (0.34, 0.55, 0.76, 0.95)[lv]
                ns = s * 0.6 + (0.06 if lv < 2 else 0.0)
                nh = 0.72 if lv < 2 else h
            else:
                nv = (0.30, 0.52, 0.76, 0.96)[lv]
                ns = min(1.0, s * (1.25, 1.12, 1.0, 0.78)[lv] + (0.08 if lv == 0 else 0))
                nh = hue_toward(h, 0.76, 0.18) if lv == 0 else hue_toward(h, 0.70, 0.06) if lv == 1 else \
                    h if lv == 2 else hue_toward(h, 0.14, 0.14)
            rr, gg, bb2 = colorsys.hsv_to_rgb(nh, ns, nv)
            op[x, y] = (int(rr * 255), int(gg * 255), int(bb2 * 255), 255)
    if outline:
        # dış çizgi yalnız dolgun parçaların (yaprak, taç, şapka) çevresine; tek piksellik sap ve otlar çizgisiz kalır
        def solid(x, y):
            return 0 <= x < W and 0 <= y < H and op[x, y][3] >= 200

        thick = set()
        for y in range(H):
            for x in range(W):
                if solid(x, y) and sum(solid(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                                       if dx or dy) >= 4:
                    thick.add((x, y))
        o2 = out.copy()
        p2 = o2.load()
        for y in range(H):
            for x in range(W):
                if op[x, y][3] < 200 and any((x + dx, y + dy) in thick
                                             for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    if solid(x - 1, y) and solid(x + 1, y):        # iki sap arasındaki boşluk dolmasın
                        continue
                    p2[x, y] = OUT
        out = o2
    return out


PLANTS = ("ash_plant autumn_flower big_leaf cave_roots coconut dead_bush desert_flower edelweiss ember_bloom fern "
          "flower_blue flower_red flower_yellow glow_mushroom golden_leaf_pile heat_plant jungle_orchid leaf_pile "
          "lichen lily lotus moss_patch mountain_flower mountain_grass mountain_shrub mushroom_purple poison_plant "
          "reeds sky_bloom swamp_roots swamp_shrub toxic_shroom tropical_flower tropical_mushroom vine volcanic_flower "
          "bush_bare bush_berries bush_picked fruit_bush_bare fruit_bush_berries fruit_bush_picked winter_bush_bare "
          "winter_bush_berries winter_bush_picked mushroom mushroom_toxic tall_grass cactus stump").split()

if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    for k in PLANTS:
        restyle(Image.open(os.path.join(src, k + ".png"))).save(os.path.join(dst, k + ".png"))
