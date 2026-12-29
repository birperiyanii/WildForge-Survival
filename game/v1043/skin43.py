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
            if (wood and not _wood_px(r, g, b)) or (not wood and v < 40 and name not in FLAT and name not in WALLISH):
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
