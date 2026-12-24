"""1.0.0.3.9 zemine doğal detay (kullanıcı onayı 2026-12-23 19:42, 3. örnek: zemin-detay/ornek3.py).

Ton lekeleri yok; zemine yalnız doğada gerçekten olan küçük şeyler (ot tutamı, çiçek, çakıl, yaprak, dal, kum izi,
kar, mantar, yosun, kristal, su birikintisi) seyrek ve öbek öbek serpilir. Bütün yüzey ve maden biyomlarında,
her zemine uygun detaylarla. Yeni Tarz'da detayın altında 1 piksellik gölge, Klasik'te yok. Yalnız çizim: oyun
kurallarına, nesnelere ve kayda dokunmaz. Chunk dokusu çizilirken bir kez eklenir (her karede maliyet yok)."""

import random

_DONE = []
CELL = 2            # karo: her 2x2 karoluk hücrede en çok bir öbek (onaylı örnekteki sıklık)
P_CLUSTER = 0.7     # hücrede öbek olma olasılığı


def shape(kind, r):
    """Detayın pikselleri: (x, y, renk). (0, 0) taban ortası, y yukarı doğru negatif (ornek3.py ile aynı)."""
    p = []
    if kind == "grass":
        for bx, hgt in ((-2, 3), (-1, 4), (0, 5), (1, 4), (2, 3))[r.randrange(2):]:
            for k in range(hgt):
                p.append((bx + (1 if k == hgt - 1 and bx > 0 else (-1 if k == hgt - 1 and bx < 0 else 0)), -k,
                          (58, 120, 40) if k < hgt - 1 else (120, 182, 72)))
    elif kind in ("flower_w", "flower_y", "flower_p"):
        pet = {"flower_w": (246, 244, 236), "flower_y": (250, 214, 70), "flower_p": (214, 120, 196)}[kind]
        mid = (240, 180, 40) if kind != "flower_y" else (200, 120, 30)
        p += [(0, 0, (58, 120, 40)), (0, -1, (58, 120, 40)), (0, -3, mid),
              (-1, -3, pet), (1, -3, pet), (0, -4, pet), (0, -2, pet)]
    elif kind in ("pebble", "pebble_dark", "pebble_light"):
        a, b, c = {"pebble": ((110, 106, 100), (168, 164, 154), (140, 136, 128)),
                   "pebble_dark": ((40, 36, 40), (88, 82, 84), (64, 60, 62)),
                   "pebble_light": ((170, 160, 150), (226, 218, 206), (198, 190, 178))}[kind]
        p += [(0, 0, a), (1, 0, a), (0, -1, b), (1, -1, c)]
    elif kind == "stone":
        p += [(x, 0, (150, 122, 86)) for x in range(-1, 2)] + [(x, -1, (196, 168, 124)) for x in range(-1, 2)] + \
             [(0, -2, (214, 190, 146))]
    elif kind == "rock_snow":
        p += [(x, 0, (100, 104, 112)) for x in range(-1, 3)] + [(x, -1, (130, 134, 142)) for x in range(-1, 3)] + \
             [(x, -2, (248, 250, 255)) for x in range(0, 2)]
    elif kind in ("leaf", "leaf_red", "leaf_green"):
        c1, c2, c3 = {"leaf": ((176, 104, 40), (200, 128, 52), (150, 86, 34)),
                      "leaf_red": ((170, 52, 38), (206, 80, 52), (130, 40, 30)),
                      "leaf_green": ((50, 110, 44), (74, 140, 58), (40, 90, 36))}[kind]
        p += [(0, 0, c1), (1, 0, c2), (1, -1, c2), (2, -1, c3)]
    elif kind in ("twig", "dry_twig"):
        c = (104, 74, 46) if kind == "twig" else (168, 140, 100)
        p += [(i, -(i // 2), c) for i in range(5)] + [(2, -2, c)]
    elif kind == "needles":
        p += [(0, 0, (50, 96, 60)), (1, -1, (50, 96, 60)), (3, 0, (66, 112, 70)), (2, 0, (50, 96, 60))]
    elif kind == "snow_grass":
        p += [(0, 0, (150, 140, 96)), (0, -1, (170, 160, 110)), (2, 0, (150, 140, 96)), (2, -1, (150, 140, 96)),
              (2, -2, (180, 170, 120))]
    elif kind == "dry_grass":
        p += [(0, 0, (176, 150, 80)), (-1, -1, (200, 176, 100)), (1, -1, (200, 176, 100)), (0, -2, (210, 188, 110))]
    elif kind == "ripple":
        for i in range(7):
            p.append((i, 0 if i in (0, 6) else -1, (232, 208, 150)))
            p.append((i, 1 if i in (0, 6) else 0, (196, 166, 108)))
    elif kind in ("mush_red", "mush_brown"):
        cap = (206, 60, 52) if kind == "mush_red" else (150, 104, 62)
        p += [(0, 0, (236, 226, 204)), (0, -1, (236, 226, 204)), (-1, -2, cap), (0, -2, cap), (1, -2, cap),
              (0, -3, cap)]
        if kind == "mush_red":
            p.append((0, -2, (250, 240, 230)))
    elif kind == "moss":
        for x in range(-2, 3):
            for y in range(-1, 1):
                if (x, y) not in ((-2, -1), (2, -1)) and r.random() < 0.85:
                    p.append((x, y, (74, 122, 58) if (x + y) % 2 else (94, 146, 70)))
    elif kind in ("crystal", "crystal_pink", "crystal_gold"):
        a, b, c, d, e = {"crystal": ((110, 150, 210), (150, 196, 240), (200, 230, 255), (90, 120, 190), (130, 170, 230)),
                         "crystal_pink": ((200, 150, 170), (236, 196, 210), (252, 236, 240), (176, 128, 150),
                                          (220, 176, 192)),
                         "crystal_gold": ((200, 150, 40), (240, 196, 80), (255, 236, 160), (170, 120, 30),
                                          (224, 176, 60))}[kind]
        p += [(0, 0, a), (0, -1, b), (0, -2, c), (1, 0, d), (1, -1, e)]
    elif kind == "puddle":
        for x in range(-2, 3):
            p.append((x, 0, (64, 88, 120)))
            if abs(x) < 2:
                p.append((x, -1, (90, 120, 156)))
        p.append((0, -1, (150, 180, 210)))
    elif kind == "ash":
        p += [(0, 0, (70, 68, 68)), (1, 0, (90, 88, 88)), (-1, 0, (110, 108, 106)), (0, -1, (120, 118, 116))]
    elif kind == "ember":
        p += [(0, 0, (60, 40, 36)), (1, 0, (230, 110, 40)), (0, -1, (250, 170, 60))]
    elif kind == "bone":
        p += [(0, 0, (230, 222, 200)), (1, 0, (230, 222, 200)), (2, 0, (230, 222, 200)), (-1, -1, (240, 234, 216)),
              (3, -1, (240, 234, 216)), (-1, 1, (200, 190, 168)), (3, 1, (200, 190, 168))]
    elif kind == "root":
        p += [(i, -(1 if 1 < i < 4 else 0), (92, 62, 36)) for i in range(6)]
    elif kind == "speck_star":
        p += [(0, 0, (255, 236, 150)), (1, 0, (200, 170, 80)), (0, -1, (200, 170, 80))]
    elif kind == "rust":
        p += [(0, 0, (120, 60, 34)), (1, 0, (160, 84, 44)), (1, -1, (190, 110, 60))]
    return p


# karo adı -> [(detay, ağırlık)]
G_GRASS = [("grass", 5), ("flower_w", 2), ("flower_y", 2), ("pebble", 1), ("leaf", 1), ("twig", 1)]
BY_TILE = {
    "grass": G_GRASS, "forest": [("grass", 3), ("leaf_green", 2), ("twig", 2), ("pebble", 1), ("mush_brown", 1)],
    "meadow": [("grass", 3), ("flower_w", 3), ("flower_y", 3), ("flower_p", 2)],
    "jungle": [("grass", 3), ("leaf_green", 3), ("twig", 1), ("flower_p", 1)],
    "leaves": [("leaf", 4), ("leaf_red", 3), ("twig", 2)],
    "moss": [("moss", 3), ("grass", 2), ("pebble", 1), ("mush_brown", 1)],
    "sand": [("stone", 3), ("dry_twig", 2), ("ripple", 3), ("dry_grass", 1)],
    "dune": [("ripple", 4), ("stone", 1), ("dry_grass", 1)],
    "dry": [("pebble", 3), ("dry_grass", 2), ("dry_twig", 2)],
    "rocky": [("pebble", 4), ("pebble_light", 2), ("grass", 1)],
    "snow": [("rock_snow", 2), ("twig", 2), ("needles", 2), ("snow_grass", 2)],
    "mycel": [("mush_red", 2), ("mush_brown", 3), ("pebble", 1), ("moss", 2)],
    "mud": [("pebble", 2), ("puddle", 2), ("twig", 1)],
    "ash": [("ash", 3), ("pebble_dark", 2), ("ember", 1)],
    "basalt": [("pebble_dark", 3), ("ember", 1)],
    "cave_floor": [("pebble", 4), ("moss", 2), ("crystal", 1), ("puddle", 1)],
    "dirt_floor": [("pebble", 3), ("root", 2), ("mush_brown", 1)],
    "deep_floor": [("pebble", 3), ("crystal", 1), ("puddle", 1)],
    "ancient_floor": [("pebble", 3), ("pebble_light", 1), ("bone", 1)],
    "crystal_floor": [("crystal", 3), ("pebble_light", 1)],
    "root_floor": [("root", 3), ("pebble", 1), ("mush_brown", 1)],
    "clay_floor": [("pebble", 2), ("stone", 1)],
    "coal_floor": [("pebble_dark", 4)],
    "salt_floor": [("crystal_pink", 2), ("pebble_light", 3)],
    "rust_floor": [("rust", 3), ("pebble", 1)],
    "shadow_floor": [("pebble_dark", 3)],
    "star_floor": [("speck_star", 2), ("crystal_gold", 1)],
    "obsidian_floor": [("pebble_dark", 3), ("crystal", 1)],
    "bone_floor": [("bone", 3), ("pebble_light", 2)],
    "mist_floor": [("puddle", 2), ("moss", 2), ("pebble", 2)],
}
SINGLE = {"puddle", "crystal", "crystal_pink", "crystal_gold", "ripple", "moss", "bone"}


def _rnd(cx, cy, salt=0):
    v = (cx * 73856093) ^ (cy * 19349663) ^ (salt * 83492791)
    return random.Random(v & 0xFFFFFFFF)


def stamp(buf, x0, y0, n, tpx, name_at, shadow):
    """Chunk satır tamponuna (alttan üste, karo başına tpx piksel) doğal detayları basar."""
    out = bytearray(buf)
    size = n * tpx
    row = size * 4
    names = {}

    def nm(tx, ty):
        k = (tx, ty)
        v = names.get(k)
        if v is None:
            v = names[k] = name_at(tx, ty)
        return v
    sc = tpx / 16.0
    for gy in range(y0 // CELL - 1, (y0 + n) // CELL + 1):
        for gx in range(x0 // CELL - 1, (x0 + n) // CELL + 1):
            r = _rnd(gx, gy, 39)
            if r.random() > P_CLUSTER:
                continue
            ctx = gx * CELL + r.randrange(CELL)
            cty = gy * CELL + r.randrange(CELL)
            kinds = BY_TILE.get(nm(ctx, cty))
            if not kinds:
                continue
            names_w = [k for k, w in kinds for _ in range(w)]
            kind = r.choice(names_w)
            # öbek merkezi (piksel, dünya koordinatı; y yukarı)
            cpx = ctx * 16 + r.randrange(3, 13)
            cpy = cty * 16 + r.randrange(3, 13)
            cnt = 1 if kind in SINGLE else r.randrange(2, 5)
            taken = []
            for _ in range(cnt):
                px = cpx + r.randrange(-6, 7)
                py = cpy + r.randrange(-3, 4)
                if any(abs(px - a) < 4 and abs(py - b) < 3 for a, b in taken):
                    continue
                taken.append((px, py))
                pts = shape(kind, r)
                if not pts:
                    continue
                base = nm(px // 16, py // 16)
                if base not in BY_TILE:
                    continue

                def put(wx, wy, col, dark=False):
                    if nm(wx // 16, wy // 16) not in BY_TILE:
                        return
                    lx = int((wx - x0 * 16) * sc)
                    ly = int((wy - y0 * 16) * sc)
                    if not (0 <= lx < size and 0 <= ly < size):
                        return
                    reps = max(1, int(sc))
                    for oy in range(reps):
                        for ox in range(reps):
                            xx, yy = lx + ox, ly + oy
                            if xx >= size or yy >= size:
                                continue
                            q = yy * row + xx * 4
                            if dark:
                                out[q] = int(out[q] * 0.78)
                                out[q + 1] = int(out[q + 1] * 0.78)
                                out[q + 2] = int(out[q + 2] * 0.78)
                            else:
                                out[q], out[q + 1], out[q + 2] = col
                if shadow:
                    for qx, qy, _c in pts:
                        if qy == 0:
                            put(px + qx, py - 1, None, dark=True)
                for qx, qy, col in pts:
                    put(px + qx, py - qy, col)
    return bytes(out)


def install():
    if _DONE:
        return
    _DONE.append(True)
    from . import sprites as S
    _lg = S._liquid_gradient

    def _liquid_gradient(world, x0, y0, n, tpx, buf, tiles, name_at):
        buf = _lg(world, x0, y0, n, tpx, buf, tiles, name_at)
        try:
            from .sprites import _PACK
            pk = (_PACK or "klasik").split("_")[0]
            buf = stamp(buf, x0, y0, n, tpx, name_at, shadow=(pk == "yenitarz"))
        except Exception:                 # görsel iyileştirme: hata zemin çizimini durdurmasın
            pass
        return buf
    S._liquid_gradient = _liquid_gradient
