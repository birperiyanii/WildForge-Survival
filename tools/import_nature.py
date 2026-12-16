"""Kullanıcının MADENLER / AĞAÇLAR / ÇALILAR / EKİLEBİLİR BİTKİLER sayfasını (assets/source/nature_sheet.png)
dünya görsellerine ve eksik eşya ikonlarına aktarır. Görseller 3 kat yoğunlukta (hd3.txt) saklanır."""
import io, os, subprocess, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from sheetcut import extract, fit, square_icon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "source", "nature_sheet.png")
OUT = os.path.join(ROOT, "assets", "sprites")

ORES = ["copper_ore", "tin_ore", "coal", "iron_ore", "silver_ore", "gold_ore", "diamond", "emerald", "ruby",
        "sapphire", "amethyst", "obsidian", "crystal_ore", "starstone"]
ORE_C = [64, 156, 250, 344, 436, 530, 624, 718, 812, 905, 998, 1090, 1188, 1280]
TREES = ["tree", "oak", "beech", "maple_red", "maple_orange", "birch_yellow", "dead_tree", "palm", "pine_snow",
         "fir_snow", "swamp_tree", "jungle_tree", "banana_tree", "giant_mushroom"]
TREE_C = [62, 160, 255, 348, 440, 535, 625, 713, 808, 900, 990, 1085, 1185, 1275]
BUSHES = ["bush_bare", "winter_bush_berries", "fruit_bush_berries", "tall_grass", "fern", "moss_patch", "flower_red",
          "flower_yellow", "flower_blue", "leaf_pile", "dead_bush", "cactus", "reeds", "lily", None, "cave_roots",
          "mushroom", "mushroom_toxic", "glow_mushroom", "mushroom_purple", None]
BUSH_C = [52, 120, 190, 255, 322, 388, 449, 510, 572, 632, 697, 755, 812, 870, 936, 1000, 1060, 1118, 1177, 1236, 1293]
CROPS = ["wheat", "corn", "potato", "carrot", "onion", "tomato", "pumpkin", "beans", "rice", "strawberry", "blueberry",
         "grape", "watermelon", "melon", "cotton", "herb", "glowcap", "ember_pepper"]
CROP_C = [52, 118, 194, 262, 339, 415, 490, 560, 630, 706, 778, 850, 925, 995, 1070, 1140, 1215, 1287]
# sayfada ikonu olmayan eşyalar: maden satırının altındaki parçalardan (sol/sağ)
ITEM_PIECES = {"obsidian": (11, "L"), "sapphire": (9, "L"), "starstone": (13, "R")}
GLOW = {"glow_mushroom", "glowcap"}
# zemine yakın tonlu öğeler: daha sıkı zemin eşiği (gri taş, huş gövdesi, bataklık yosunu)
TUNE = {"birch_yellow": dict(warm_min=14, bg_hi=230, peel=6, peel_hi=230),
        "swamp_tree": dict(warm_min=10, bg_hi=230, peel=4, peel_hi=230),
        "maple_orange": dict(peel=5), "dead_tree": dict(warm_min=6)}
TUNE.update({"ore_" + o: dict(warm_min=14, peel=0) for o in ORES})


def orig_size(name):
    for ref in ("HEAD~3", "HEAD"):
        try:
            data = subprocess.check_output(["git", "-C", ROOT, "show", "%s:assets/sprites/%s.png" % (ref, name)],
                                           stderr=subprocess.DEVNULL)
        except Exception:
            continue
        im = Image.open(io.BytesIO(data))
        if max(im.size) <= 48:
            return im.size
    return Image.open(os.path.join(OUT, name + ".png")).size


def recolor(im, pick, col):
    a = np.array(im).astype(int)
    m = pick(a) & (a[..., 3] > 0)
    for i in range(3):
        a[m, i] = col[i] if not callable(col) else col(a[m])[i]
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def main():
    arr = np.array(Image.open(SRC).convert("RGB"))
    hd = []

    def put(name, box, **kw):
        kw.update(TUNE.get(name, {}))
        im = extract(arr, box, **kw)
        im = fit(im, *orig_size(name))
        im.save(os.path.join(OUT, name + ".png"))
        hd.append(name)
        return im

    for n, c in zip(ORES, ORE_C):
        put("ore_" + n, (c - 32, 106, c + 32, 170))
    for n, (i, side) in ITEM_PIECES.items():
        c = ORE_C[i]
        box = (c - 32, 172, c, 212) if side == "L" else (c, 172, c + 32, 212)
        square_icon(extract(arr, box, peel=5)).save(os.path.join(OUT, "icon_%s.png" % n))
    for n, c in zip(TREES, TREE_C):
        if n == "beech":                    # tepe temiz ayarla, gövde bandı gövdeyi koruyan ayarla birleştirilir
            box = (c - 47, 282, c + 47, 406)
            a1 = np.array(extract(arr, box, warm_min=10, bg_hi=230, peel=4, peel_hi=230, crop=False))
            a2 = np.array(extract(arr, box, warm_min=14, bg_hi=230, peel=6, peel_hi=230, crop=False))
            H, W = a1.shape[:2]
            band = np.zeros((H, W), bool)
            band[int(H * 0.5):, int(W * 0.36):int(W * 0.66)] = True
            a1[..., 3] = np.where(band & (a2[..., 3] > 0), 255, a1[..., 3])
            im = Image.fromarray(a1, "RGBA")
            im = fit(im.crop(im.getbbox()), *orig_size(n))
            im.save(os.path.join(OUT, n + ".png"))
            hd.append(n)
            continue
        put(n, (c - 47, 282, c + 47, 406))
    for n, c in zip(BUSHES, BUSH_C):
        if n:
            put(n, (c - 31, 492, c + 31, 560), dark=n in GLOW)
    # çalı hâlleri: meyveli = çalı + kırmızı meyve; toplanmış = meyvesiz; kış/tropik çalı meyveleri silinerek
    bare = Image.open(os.path.join(OUT, "bush_bare.png"))
    berries = bare.copy()
    a = np.array(berries)
    ys, xs = np.nonzero(a[..., 3] > 0)
    rng = np.random.RandomState(7)
    for _ in range(9):
        j = rng.randint(len(ys))
        y, x = ys[j], xs[j]
        if y < a.shape[0] * 0.8:
            a[max(0, y - 2):y + 2, max(0, x - 2):x + 2] = (200, 30, 45, 255)
            a[max(0, y - 2), max(0, x - 2)] = (255, 140, 150, 255)
    Image.fromarray(a).save(os.path.join(OUT, "bush_berries.png"))
    bare.save(os.path.join(OUT, "bush_picked.png"))
    leafy = (60, 110, 50)
    for k in ("winter_bush", "fruit_bush"):
        full = Image.open(os.path.join(OUT, k + "_berries.png"))
        fruit = (lambda c: ((c[..., 0] - c[..., 1] > 45) & (c[..., 0] > 140))) if k == "fruit_bush" else \
            (lambda c: (c[..., 0] - c[..., 2] > 50) & (c[..., 0] > 120))
        picked = recolor(full, fruit, leafy if k == "fruit_bush" else (225, 235, 245))
        picked.save(os.path.join(OUT, k + "_picked.png"))
        picked.save(os.path.join(OUT, k + "_bare.png"))
    hd += ["bush_berries", "bush_picked", "winter_bush_picked", "winter_bush_bare", "fruit_bush_picked",
           "fruit_bush_bare"]
    # ekinler: olgun (3) sayfadan; 2 ve 1 küçültülerek (büyüme), 0 = eski fide
    for n, c in zip(CROPS, CROP_C):
        name = "crop_%s_3" % n
        im = put(name, (c - 36, 646, c + 36, 714), dark=n in GLOW)
        for st, f in ((2, 0.78), (1, 0.55)):
            sm = im.resize((max(1, round(im.width * f)), max(1, round(im.height * f))), Image.LANCZOS)
            if st == 1:                                   # olgunlaşmamış: meyve renklerini yeşile çek
                sm = recolor(sm, lambda c: (c[..., 0] - c[..., 1] > 40) | (c[..., 2] - c[..., 1] > 30),
                             (78, 140, 60))
            sm.save(os.path.join(OUT, "crop_%s_%d.png" % (n, st)))
            hd.append("crop_%s_%d" % (n, st))
    path = os.path.join(OUT, "hd3.txt")
    old = set(open(path).read().split()) if os.path.exists(path) else set()
    with open(path, "w") as f:
        f.write("\n".join(sorted(old | set(hd))) + "\n")
    print("%d doğa görseli yazıldı; ikonlar: %s" % (len(hd), ", ".join(ITEM_PIECES)))


if __name__ == "__main__":
    main()
