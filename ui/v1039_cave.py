"""1.0.0.3.9 maden katı biyomlarının çizimi: 10 yeni zemin karosu her doku paketinde bugünkü mağara zemininden
türetilir (paketin kendi tarzı korunur); harita renkleri biyom renginden."""

_DONE = []

# karo adı: (kaynak karo, hedef koyu ton, hedef açık ton, benek rengi ya da None, benek sıklığı)
PLAN = {
    "clay_floor": ("dirt_floor", (104, 52, 36), (196, 112, 74), None, 0),
    "coal_floor": ("cave_floor", (22, 21, 24), (74, 70, 72), (12, 12, 14), 9),
    "salt_floor": ("cave_floor", (184, 168, 172), (246, 236, 238), (250, 196, 210), 13),
    "rust_floor": ("cave_floor", (86, 46, 30), (172, 96, 54), (60, 34, 24), 11),
    "shadow_floor": ("deep_floor", (16, 10, 26), (60, 44, 84), (110, 70, 160), 29),
    "star_floor": ("deep_floor", (18, 20, 46), (58, 62, 118), (255, 226, 120), 17),
    "obsidian_floor": ("deep_floor", (12, 8, 18), (66, 50, 88), (150, 120, 200), 23),
    "bone_floor": ("cave_floor", (150, 136, 108), (224, 212, 182), (110, 98, 78), 14),
    "root_floor": ("dirt_floor", (64, 42, 24), (132, 96, 58), (44, 30, 16), 7),
    "mist_floor": ("cave_floor", (70, 82, 92), (150, 164, 172), None, 0),
}


def _h(x, y):
    v = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
    v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
    return v ^ (v >> 16)


def _fn(dark, light, speck, every):
    def f(r, g, b, x, y):
        lum = (r * 0.3 + g * 0.59 + b * 0.11) / 255.0
        lum = max(0.0, min(1.0, (lum - 0.12) * 1.5))
        if speck and every and _h(x, y) % every == 0:
            return speck
        return tuple(int(dark[i] + (light[i] - dark[i]) * lum) for i in range(3))
    return f


def install():
    if _DONE:
        return
    _DONE.append(True)
    from game.v1039 import cavebiomes as CB
    from game import biomes as B
    from . import sprites as S
    CB.register()
    for t, (key, _nm, _mv) in CB.FLOOR_INFO.items():
        S.TILE_NAMES[t] = key
        d, li = PLAN[key][1], PLAN[key][2]
        S.MAP_COLORS[t] = tuple((d[i] + li[i]) // 2 for i in range(3))
    _dt = S._derive_tiles

    def _derive_tiles(tiles):
        tiles = _dt(tiles)
        for name, (src, dark, light, speck, every) in PLAN.items():
            if name not in tiles and src in tiles:
                tiles[name] = [S._recolor(v, _fn(dark, light, speck, every)) for v in tiles[src]]
        return tiles
    S._derive_tiles = _derive_tiles
    S._TILES = None
    _ = B
