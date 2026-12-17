"""v1.1.0 Aşama A ikonları: yeni silahlar, mühimmat, kalkanlar ve zırhlar mevcut ikonlardan türetilir
(metal kısmı malzeme rengine boyanır; ağır kılıç kalınlaştırılır, çift hançer çaprazlanır, uzun mızrak uzatılır).
Kaynak: Doğal paket ikonu (yoksa temel çizim). Çıktı: assets/sprites ve assets/packs/dogal (diğer paketler
tools/make_appearance.py ile bunlardan üretilir)."""
import os

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")
DOGAL = os.path.join(ROOT, "assets", "packs", "dogal")
OUTS = (SPR, DOGAL)

MAT = {"copper": (184, 104, 58), "iron": (125, 131, 140), "silver": (210, 214, 222), "gold": (232, 184, 58),
       "diamond": (168, 240, 248), "emerald": (60, 200, 120), "ruby": (216, 56, 80), "sapphire": (58, 106, 216),
       "amethyst": (154, 90, 208), "obsidian": (70, 54, 92), "ice": (150, 220, 250), "fire": (240, 110, 40),
       "poison": (90, 200, 70), "shock": (250, 230, 70), "crystal": (170, 120, 240), "rune": (250, 210, 90),
       "leather": (150, 96, 56), "sand": (220, 190, 120), "jungle": (70, 160, 70), "magma": (230, 80, 30),
       "brass": (210, 170, 70), "dark": (70, 70, 80)}


SRC = [DOGAL, SPR]                 # her çıktı klasörü kendi kaynağından üretilir (Doğal 24 px, temel 16 px)
OUT = [SPR]


def load(name):
    for d in SRC:
        p = os.path.join(d, "icon_%s.png" % name)
        if os.path.exists(p):
            return np.array(Image.open(p).convert("RGBA"))
    raise FileNotFoundError(name)


def save(a, name):
    Image.fromarray(a.astype(np.uint8), "RGBA").save(os.path.join(OUT[0], "icon_%s.png" % name))


def fit(a, H, W):
    """Merkezden H×W'ye kırp/doldur (kaynak ikonun boyutu korunur)."""
    h, w = a.shape[:2]
    out = np.zeros((H, W, 4), np.uint8)
    y0, x0 = (h - H) // 2, (w - W) // 2
    sy, sx = max(0, y0), max(0, x0)
    dy, dx = max(0, -y0), max(0, -x0)
    hh, ww = min(H - dy, h - sy), min(W - dx, w - sx)
    out[dy:dy + hh, dx:dx + ww] = a[sy:sy + hh, sx:sx + ww]
    return out


def scale(a, k):
    h, w = a.shape[:2]
    b = cv2.resize(a, (max(1, round(w * k)), max(1, round(h * k))), interpolation=cv2.INTER_NEAREST)
    return fit(b, h, w)


def metal_mask(a):
    rgb = a[..., :3].astype(np.float32)
    mx, mn = rgb.max(-1), rgb.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1)
    return (a[..., 3] > 0) & (sat < 0.28) & (mx > 45)


def recolor(a, col, mask=None, keep_dark=True):
    a = a.copy()
    m = metal_mask(a) if mask is None else mask
    L = a[..., :3].astype(np.float32).mean(-1) / 255.0
    c = np.array(col, np.float32)
    ramp = np.where(L[..., None] < 0.5, c * (0.35 + L[..., None] * 1.3), c + (255 - c) * (L[..., None] - 0.5) * 0.9)
    if keep_dark:
        m = m & (L > 0.16)
    a[..., :3] = np.where(m[..., None], np.clip(ramp, 0, 255), a[..., :3])
    return a


def thicken(a):
    b = a.copy()
    sh = np.roll(a, 1, axis=1)
    put = (b[..., 3] == 0) & (sh[..., 3] > 0)
    b[put] = sh[put]
    return b


def overlay(a, b):
    if b.shape != a.shape:
        b = fit(b, a.shape[0], a.shape[1])
    out = a.copy()
    m = b[..., 3] > 0
    out[m] = b[m]
    return out


def tint_all(a, col, k=0.55):
    a = a.copy()
    m = a[..., 3] > 0
    c = np.array(col, np.float32)
    a[..., :3] = np.where(m[..., None], a[..., :3] * (1 - k) + c * k * (a[..., :3].mean(-1, keepdims=True) / 160.0),
                          a[..., :3])
    return np.clip(a, 0, 255)


def head_tint(a, col):
    """Ok/cıvata ucu (sağ üst çeyrek) element rengine."""
    a = a.copy()
    h, w = a.shape[:2]
    m = np.zeros(a.shape[:2], bool)
    m[: h // 2, w // 2:] = True
    return recolor(a, col, mask=m & (a[..., 3] > 0))


def main():
    n = 0
    mats = ("bronze", "steel", "silver", "crystal", "star")
    for mat in mats:
        try:
            sw, dg, ax, sp, hm = (load("%s_%s" % (mat, t)) for t in ("sword", "dagger", "war_axe", "spear", "hammer"))
        except FileNotFoundError:
            sw, dg, ax, sp, hm = (load("steel_%s" % t) for t in ("sword", "dagger", "war_axe", "spear", "hammer"))
        save(thicken(scale(sw, 1.12)), "%s_heavy_sword" % mat)
        save(overlay(scale(dg, 0.9), scale(dg[:, ::-1], 0.9)), "%s_dual_daggers" % mat)
        save(overlay(thicken(scale(ax, 1.1)), scale(ax[:, ::-1], 0.6)), "%s_great_axe" % mat)
        save(scale(sp, 1.3), "%s_long_spear" % mat)
        save(scale(hm, 0.8), "%s_light_hammer" % mat)
        n += 5
    bow, xb = load("wood_bow"), load("steel_crossbow")
    save(scale(bow, 0.85), "short_bow")
    save(thicken(scale(bow, 1.15)), "long_bow")
    save(recolor(scale(xb, 0.9), MAT["iron"]), "light_crossbow")
    save(thicken(recolor(xb, MAT["dark"])), "heavy_crossbow")
    save(recolor(xb, MAT["brass"]), "repeater")
    save(scale(load("steel_dagger"), 0.75), "throwing_knife")
    save(scale(load("steel_war_axe"), 0.72), "throwing_axe")
    save(recolor(load("steel_sword"), MAT["sand"]), "desert_scimitar")
    save(recolor(load("steel_spear"), MAT["ice"]), "frost_spear")
    save(recolor(load("steel_sword"), MAT["jungle"]), "jungle_machete")
    save(thicken(recolor(load("steel_hammer"), MAT["magma"])), "magma_maul")
    save(recolor(load("steel_sword"), MAT["crystal"]), "crystal_blade")
    save(recolor(load("steel_sword"), MAT["rune"]), "rune_sword")
    n += 13
    ar, bo = load("arrow"), load("bolt")
    for k, c in (("pierce", "silver"), ("heavy", "dark"), ("fire", "fire"), ("ice", "ice"), ("poison", "poison"),
                 ("shock", "shock"), ("crystal", "crystal"), ("rune", "rune")):
        a = head_tint(ar, MAT[c])
        save(thicken(a) if k == "heavy" else a, "arrow_" + k)
        n += 1
    for k, c in (("pierce", "silver"), ("fire", "fire"), ("ice", "ice")):
        save(head_tint(bo, MAT[c]), "bolt_" + k)
        n += 1
    ws, bs, ss, cs = (load(x) for x in ("wood_shield", "bronze_shield", "steel_shield", "crystal_shield"))
    shields = {"leather_shield": tint_all(ws, MAT["leather"], 0.5), "copper_shield": recolor(bs, MAT["copper"]),
               "iron_shield": recolor(ss, MAT["iron"]), "silver_shield": recolor(ss, MAT["silver"]),
               "gold_shield": recolor(bs, MAT["gold"]), "obsidian_shield": recolor(ss, MAT["obsidian"]),
               "rune_shield": recolor(cs, MAT["rune"]), "flame_shield": recolor(ss, MAT["fire"]),
               "frost_shield": recolor(ss, MAT["ice"]), "desert_buckler": tint_all(scale(ws, 0.82), MAT["sand"], 0.5)}
    for k, a in shields.items():
        save(a, k)
        n += 1
    for mat in ("copper", "iron", "silver", "gold", "diamond", "emerald", "ruby", "sapphire", "amethyst",
                "obsidian"):
        for pc in ("helmet", "chest", "gloves", "pants", "boots"):
            save(recolor(load("steel_" + pc), MAT[mat]), "%s_%s" % (mat, pc))
            n += 1
    try:
        cr = load("crystal_shard")
    except FileNotFoundError:
        cr = load("refined_crystal")
    save(tint_all(cr, MAT["ice"], 0.7), "ice_crystal")
    print(n + 1, "ikon")


if __name__ == "__main__":
    for src, out in (([SPR], SPR), ([DOGAL, SPR], DOGAL)):
        SRC[:] = src
        OUT[0] = out
        main()
