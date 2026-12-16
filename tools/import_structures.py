"""Kullanıcının YAPILAR sayfasını (assets/source/structures_sheet.png) dünya nesnelerine aktarır.
Görseller 3 kat yoğunlukta (HD=3) saklanır; renderer bunları eski dünya boyutunda çizer (assets/sprites/hd3.txt).
Kutular (y, x, w, h) sayfadaki nesnelerin yeridir; etiketler sayfadaki adlarla birebir eşleşir."""
import os
from collections import deque
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "source", "structures_sheet.png")
OUT = os.path.join(ROOT, "assets", "sprites")
HD = 3

BOX = {  # sprite: (y, x, w, h)   (sayfadaki ad)
    "campfire_lit": (181, 48, 71, 74),        # Kamp Ateşi
    "workbench": (182, 704, 83, 73), "furnace": (178, 815, 64, 77), "anvil": (196, 916, 66, 68),
    "weapon_bench": (183, 1010, 84, 73), "armor_bench": (187, 1113, 83, 69), "leather_bench": (181, 1219, 79, 74),
    "chest": (305, 52, 61, 56), "bed": (290, 138, 87, 76), "bedroll": (298, 240, 85, 67),
    "table": (305, 338, 78, 60), "chair": (298, 429, 50, 85), "shelf": (292, 493, 67, 73), "lamp": (286, 589, 62, 72),
    "loom": (288, 706, 79, 78), "stonecutter": (306, 807, 80, 60), "jewelry": (301, 908, 83, 65),
    "alchemy": (295, 1010, 84, 71), "mechanic": (294, 1115, 80, 50), "crystal_table": (296, 1216, 83, 70),
    "cooking_pot": (510, 50, 66, 62), "stove": (500, 142, 82, 81), "oven": (485, 242, 73, 87),
    "ember_grill": (512, 340, 64, 58), "pedestal": (501, 819, 39, 57), "display_case": (494, 907, 78, 70),
    "display_shelf": (494, 1006, 76, 61), "aquarium": (491, 1102, 81, 79), "raft": (497, 1213, 90, 58),
    "feeder_full": (593, 703, 83, 46), "flower_pot": (583, 820, 51, 71), "painting": (577, 907, 54, 64),
    "tent": (586, 966, 89, 63), "camp_flag": (575, 1057, 50, 91), "rug": (598, 1113, 81, 63),
    "boat": (587, 1217, 82, 60), "spike_trap": (643, 43, 80, 50), "bear_trap": (648, 128, 72, 50),
    "pressure_plate": (653, 214, 67, 38), "rail_stop": (630, 475, 66, 65), "minecart": (632, 566, 69, 58),
    "water_trough_full": (671, 703, 82, 41), "pet_bed": (665, 801, 75, 49),
}
# dünya boyutu (sanat pikseli) eski görselden alınır; bu adların eski görseli farklı adla durur
DARK_BG = {"campfire_lit", "lamp"}          # ışıltılı yapılar: koyu hale de zemin sayılır
SIZE_OVER = {"lamp": (16, 24)}
SIZE_FROM = {"campfire_lit": "campfire", "feeder_full": "feeder", "water_trough_full": "water_trough"}


def cut(a, box, dark=False):
    y, x, w, h = box
    p = 4
    c = a[max(0, y - p):y + h + p, max(0, x - p):x + w + p].astype(int)
    H, W, _ = c.shape
    r, b = c[..., 0], c[..., 2]
    mx = c.max(2)
    g = c[..., 1]
    bg = ((b - r) >= 12) & ((b - g) >= 6) & (mx < 84)        # koyu lacivert zemin ve ızgara çizgileri
    if dark:
        bg |= mx < 78
    seen = np.zeros((H, W), bool)
    q = deque((yy, xx) for yy in range(H) for xx in (0, W - 1) if bg[yy, xx])
    q.extend((yy, xx) for xx in range(W) for yy in (0, H - 1) if bg[yy, xx])
    for yy, xx in list(q):
        seen[yy, xx] = True
    while q:
        yy, xx = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = yy + dy, xx + dx
            if 0 <= ny < H and 0 <= nx < W and not seen[ny, nx] and bg[ny, nx]:
                seen[ny, nx] = True
                q.append((ny, nx))
    from scipy import ndimage as nd
    hole, nh = nd.label(bg & ~seen)                            # taş halka içi gibi kapalı zemin boşlukları
    if nh:
        hs = nd.sum(bg & ~seen, hole, range(1, nh + 1))
        for k in range(nh):
            if hs[k] >= 25:
                seen |= hole == k + 1
    fg = ~seen
    lab, n = nd.label(fg)
    if n > 1:                                                  # ana parça + ona değen/çok yakın parçalar (etiket yazısı atılır)
        sz = nd.sum(fg, lab, range(1, n + 1))
        big = int(np.argmax(sz)) + 1
        sl = nd.find_objects(lab)
        y0, y1, x0, x1 = sl[big - 1][0].start - 3, sl[big - 1][0].stop + 3, sl[big - 1][1].start - 3, sl[big - 1][1].stop + 3
        keep = [big]
        for k in range(1, n + 1):
            if k == big or sz[k - 1] < 6:
                continue
            ys, xs = sl[k - 1]
            if ys.start < y1 - 4 and ys.stop <= y1 + 1 and sz[k - 1] >= 10:     # altta kalan etiket yazısı atılır
                keep.append(k)
        fg = np.isin(lab, keep)
    im = Image.fromarray(np.dstack([c.astype(np.uint8), (fg * 255).astype(np.uint8)]), "RGBA")
    return im.crop(im.getbbox())


def orig_size(name):
    """Dünya boyutu: depodaki ilk (piksel sanat) görselin boyutu (git v0.5.1 öncesi sürüm)."""
    import subprocess, io
    for ref in ("4e0a1f0", "HEAD"):
        try:
            data = subprocess.check_output(["git", "-C", ROOT, "show", "%s:assets/sprites/%s.png" % (ref, name)],
                                           stderr=subprocess.DEVNULL)
        except Exception:
            continue
        im = Image.open(io.BytesIO(data))
        if max(im.size) <= 40:
            return im.size
    raise SystemExit("eski boyut bulunamadı: " + name)


def fit(im, tw, th):
    s = min(HD * tw / im.width, HD * th / im.height)
    return im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)


def recolor(im, pick, col):
    a = np.array(im).astype(int)
    m = pick(a) & (a[..., 3] > 0)
    a[m, 0], a[m, 1], a[m, 2] = col
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def main():
    a = np.array(Image.open(SRC).convert("RGB"))
    hd = []
    for name, box in BOX.items():
        old = SIZE_OVER.get(name) or orig_size(SIZE_FROM.get(name, name))
        im = fit(cut(a, box, name in DARK_BG), *old)
        im.save(os.path.join(OUT, name + ".png"))
        hd.append(name)
    # türetilen hâller
    lit = Image.open(os.path.join(OUT, "campfire_lit.png"))
    arr = np.array(lit).astype(int)
    fl = (arr[..., 0] > 170) & (arr[..., 1] > 70) & (arr[..., 2] < 120) & (arr[..., 0] - arr[..., 2] > 90)
    flicker = arr.copy()
    flicker[fl, 1] = np.minimum(255, flicker[fl, 1] + 35)            # alev titremesi: daha sarı kare
    Image.fromarray(flicker.astype(np.uint8), "RGBA").save(os.path.join(OUT, "campfire_lit2.png"))
    off = arr.copy()
    mxa, mna = arr[..., :3].max(2), arr[..., :3].min(2)
    stone = (mxa - mna < 40) & (mxa > 95) & (arr[..., 3] > 0)
    rows = np.nonzero(stone.sum(1) >= 3)[0]
    cut_y = int(rows.min()) + 2 if len(rows) else arr.shape[0] // 2   # taş halkanın üstü (alev) silinir
    off[:cut_y] = 0
    hot = (arr[..., 0] - arr[..., 2] > 70) & (arr[..., 0] > 140)
    hot[:cut_y] = False
    off[hot, 0], off[hot, 1], off[hot, 2] = 72, 58, 52                  # sönmüş kor/kül
    Image.fromarray(off.astype(np.uint8), "RGBA").save(os.path.join(OUT, "campfire.png"))
    recolor(Image.open(os.path.join(OUT, "feeder_full.png")),
            lambda c: (c[..., 0] > 150) & (c[..., 1] > 110) & (c[..., 2] < 110) & (c[..., 0] - c[..., 2] > 60),
            (74, 50, 32)).save(os.path.join(OUT, "feeder.png"))
    recolor(Image.open(os.path.join(OUT, "water_trough_full.png")),
            lambda c: (c[..., 2] - c[..., 0] > 30) & (c[..., 2] > 110),
            (74, 50, 32)).save(os.path.join(OUT, "water_trough.png"))
    Image.open(os.path.join(OUT, "bed.png")).rotate(90, expand=True).save(os.path.join(OUT, "bed_v.png"))
    hd += ["campfire", "campfire_lit2", "feeder", "water_trough", "bed_v"]
    with open(os.path.join(OUT, "hd3.txt"), "w") as f:
        f.write("\n".join(sorted(hd)) + "\n")
    print("%d yapı görseli yazıldı" % len(hd))


if __name__ == "__main__":
    main()
