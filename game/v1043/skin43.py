"""1.0.0.4.3 yapı parçası kaplama: 16×16 malzeme karosu + parçanın biçimi → o malzemeden parça dokusu. Saf Python; hem oyun
(ui/v1043_blocks.py, doku paketinin kendi boyunda) hem çizim aracı (ikonlar) kullanır."""
from .blocks_data import SEE

FLAT = {"floor_inner": 0.94, "wood_floor": 0.94, "wall_face": 0.80, "wall_cap_h": 1.06, "wall_cap_v": 1.06, "wall_post": 1.06}
WALLISH = ("block_wall", "wall_h", "wall_v")            # üstü açık, yüzü koyu
WOODMASK = ("wood_window", "wood_pillar", "wood_step", "garden_gate", "garden_gate_open", "garden_gate_v",
            "garden_gate_v_open", "wood_door", "wood_door_v", "wood_door_open", "wood_door_v_open")
NARROW = {"wall_post": 6}


def _wood_px(r, g, b):
    """Ahşap renkli piksel mi (cam, ip ve demir boyanmaz)."""
    hi, lo = max(r, g, b), min(r, g, b)
    if hi + lo < 61 or hi == lo or hi != r:
        return False
    d = hi - lo
    s = d / float(hi + lo) if hi + lo <= 255 else d / float(510 - hi - lo)
    h = (g - b) / float(d) / 6.0
    return 0 <= h <= 0.14 and s > 0.18


def compose(name, base, w, h, tile, tw, th, alpha=1.0, top_first=True):
    """base: w×h RGBA baytları, tile: tw×th RGBA. Dönüş: w×h RGBA (bytearray). top_first: ilk satır üstte mi."""
    out = bytearray(base)
    nom = NARROW.get(name, 16)
    k = max(1, int(round(w / float(nom))))              # HD pakette bir oyun pikseli kaç piksel
    ks = max(1, tw // 16)
    wood = name in WOODMASK
    cells = []
    vals = []
    for y in range(h):
        yt = y if top_first else h - 1 - y
        for x in range(w):
            i = (y * w + x) * 4
            a = base[i + 3]
            if a == 0:
                continue
            r, g, b = base[i], base[i + 1], base[i + 2]
            v = 0.3 * r + 0.59 * g + 0.11 * b
            if (wood and not _wood_px(r, g, b)) or (not wood and v < 40 and not (r > 55 and g < 26) and name not in FLAT and name not in WALLISH):
                continue
            cells.append((i, x, yt, v))
            vals.append(v)
    if not vals:
        return out
    lo, hi = min(vals), max(vals)
    span = max(1.0, hi - lo)
    split = h * 16 // 30 if name == "block_wall" else h * 8 // 22
    for i, x, yt, v in cells:
        gx, gy = x // k, yt // k
        if name in FLAT:
            f = FLAT[name]
        elif name in WALLISH:
            f = 1.06 if yt < split else 0.80
            if yt >= split:
                gy -= split // k
            if yt // k in (split // k,):                # yüzün üst kenarında gölge
                f = 0.66
        else:
            f = 0.62 + 0.52 * (v - lo) / span
        ty = (gy % 16) * ks
        if not top_first:
            ty = th - 1 - ty
        j = (ty * tw + (gx % 16) * ks) * 4
        for c in range(3):
            out[i + c] = min(255, int(tile[j + c] * f))
        if alpha < 1.0:
            out[i + 3] = int(out[i + 3] * alpha)
    return out


def alpha_of(mat):
    from .blocks_data import variants
    v = variants().get(mat)
    return SEE.get(v[1] if v else mat, 1.0)


# yatak örtüsü ve hayvan yatağı minderi: her odunun kendi renk ailesinden, tahtadan açık ya da koyu (kullanıcı 2026-12-29 23:40)
CLOTH = {
    "wood": (230, 158, 74), "pine_wood": (192, 112, 54), "palm_wood": (126, 122, 32), "jungle_wood": (204, 116, 56),
    "swamp_wood": (166, 166, 90), "maple_wood": (238, 122, 132), "birch_wood": (200, 154, 88), "beech_wood": (142, 68, 48),
    "dry_wood": (82, 86, 96), "acacia_wood": (170, 58, 14), "baobab_wood": (124, 54, 74), "cherry_wood": (176, 38, 84),
    "mangrove_wood": (216, 88, 68), "pale_oak_wood": (108, 120, 162), "bamboo": (62, 126, 44), "willow_wood": (70, 110, 58),
    "sequoia_wood": (244, 184, 118), "ash_wood": (146, 142, 160), "shroom_wood": (202, 72, 64), "moon_wood": (44, 60, 160),
    "linden_wood": (132, 144, 34), "giant_oak_wood": (210, 144, 184), "orange_maple_wood": (222, 98, 16),
    "spruce_wood": (50, 82, 124), "fir_wood": (134, 212, 188), "giant_shroom_wood": (253, 180, 160),
    "jacaranda_wood": (216, 174, 255), "lilac_wood": (128, 80, 184), "bougain_wood": (255, 174, 224),
    "eucalyptus_wood": (10, 104, 130), "jade_wood": (170, 242, 180), "night_wood": (108, 136, 234),
    "bolet_wood": (214, 190, 96), "umbrella_wood": (222, 186, 240), "cone_wood": (156, 206, 255), "funnel_wood": (186, 150, 0),
    "glowcap_wood": (6, 112, 92), "veil_wood": (84, 156, 100), "tier_wood": (255, 170, 200), "bracket_wood": (255, 196, 140),
    "swan_wood": (206, 246, 140), "coralcap_wood": (178, 48, 58), "cluster_wood": (150, 178, 214), "ink_wood": (142, 112, 184),
}


def cloth_pal(wood):
    c = CLOTH.get(wood)
    return c and [tuple(int(v * 0.56) for v in c), c, tuple(int(v + (255 - v) * 0.4) for v in c)]


def _cloth_px(r, g, b):
    """Mavi ya da mor kumaş, Doğal paketteki kırmızı minder (yastık, tahta ve dış çizgi değil)."""
    if r > 150 and g < 90 and abs(g - b) < 14:
        return True
    return b > r + 22 and b >= g + 12 and max(r, g, b) > 60


def recolor_cloth(base, wood):
    """Yalnız örtü ve minder pikselleri; tahta dahil geri kalan aynen kalır."""
    pal = cloth_pal(wood)
    out = bytearray(base)
    if pal is None:
        return out
    ids = [i for i in range(0, len(base), 4) if base[i + 3] and _cloth_px(base[i], base[i + 1], base[i + 2])]
    if not ids:
        return out
    vs = [0.3 * base[i] + 0.59 * base[i + 1] + 0.11 * base[i + 2] for i in ids]
    mid = max(set(int(v) for v in vs), key=[int(v) for v in vs].count)
    lo, hi = min(vs), max(vs)
    for i, v in zip(ids, vs):
        a, b, f = (pal[0], pal[1], (v - lo) / max(1.0, mid - lo)) if v < mid else (pal[1], pal[2], (v - mid) / max(1.0, hi - mid))
        f = max(0.0, min(1.0, f))
        for c in range(3):
            out[i + c] = int(a[c] * (1 - f) + b[c] * f)
    return out


def recolor_wood(base, pal, lo_h=0.035):
    """Yalnız ahşap pikselleri 4 tonlu palete boyar (minder, battaniye, cam ve demir kalır)."""
    out = bytearray(base)
    ids, vals = [], []
    for i in range(0, len(base), 4):
        if base[i + 3] == 0:
            continue
        r, g, b = base[i], base[i + 1], base[i + 2]
        leg = 60 <= r <= 90 and g <= 26 and b <= g          # bacak ve çerçevedeki koyu kızıl gölge de ahşaptır
        if not leg and (b > 185 or not _wood_px(r, g, b) or (g - b) / float(max(1, r - min(r, g, b))) / 6.0 < lo_h):
            continue
        ids.append(i)
        vals.append(0.3 * r + 0.59 * g + 0.11 * b)
    if not vals:
        return out
    lo, span = min(vals), max(1.0, max(vals) - min(vals))
    for i, v in zip(ids, vals):
        t = (v - lo) / span * 3.0
        j = min(2, int(t))
        f = t - j
        for c in range(3):
            out[i + c] = int(pal[j][c] * (1 - f) + pal[j + 1][c] * f)
    return out
