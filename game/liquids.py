"""v1.0.0.3.6 sıvı sistemi: su, derin su, bataklık suyu, lav ve zehirli su.

Her sıvının bir derinliği (1 sığ · 2 orta · 3 derin), şeffaflığı ve kendine özgü rengi vardır; hepsinin içine
girilebilir. Sıvı ve derinliğe göre hareket hızı ve etkiler farklıdır:
  Su         — sığda yürünür, ortada yüzülür, derinde yüzmek dayanıklılık harcar; dayanıklılık biterse boğulma.
               Islatır, üstündeki ateşi söndürür. Nehirde akıntı seni yokuş aşağı sürükler.
  Bataklık   — hep sığ, çamurlu ve bulanık; çok yavaşlatır, ıslatır, kirlilik (hastalık riski) bulaştırır.
  Lav        — opak ve parlak; içinde çok yavaşlarsın ve her an yanarsın (Ateştaşı Tılsımı ve sıcak direnci azaltır).
  Zehirli su — yeşil ve bulanık; yavaşlatır, zehirler ve dayanıklılığı emer.
Barışçıl ve Yaratıcı modda (ihtiyaçlar kapalı) hasar ve durum etkisi yoktur; yalnız yavaşlama kalır.
Saf Python: Kivy gerektirmez (testler ve sunucu tarafı için)."""

import math

from .biomes import WATER, DEEP, MARSH, LAVA, POISON, MANA_POOL, ENERGY_POOL, SATIETY_POOL, SHADOW_POOL, VITAL_POOL

# grup: aynı gruptaki karolar derinlik hesabında tek gövde sayılır
GROUP = {WATER: "water", DEEP: "water", MARSH: "marsh", LAVA: "lava", POISON: "poison",
         MANA_POOL: "mana", ENERGY_POOL: "energy", SATIETY_POOL: "satiety", SHADOW_POOL: "shadow", VITAL_POOL: "vital"}
LIQUID_TILES = frozenset(GROUP)

LIQUIDS = {
    "water": {"name": "Su", "speed": {1: 0.62, 2: 0.46, 3: 0.36}, "swim_from": 2,
              "stamina": {1: 0.0, 2: 4.0, 3: 9.0}, "color": (0.24, 0.52, 0.92), "clarity": 0.75,
              "submerge": {1: 0.22, 2: 0.42, 3: 0.6}},
    "marsh": {"name": "Bataklık Suyu", "speed": {1: 0.5, 2: 0.42, 3: 0.36}, "swim_from": 9,
              "stamina": {1: 0.4, 2: 0.8, 3: 1.2}, "color": (0.30, 0.36, 0.20), "clarity": 0.25,
              "submerge": {1: 0.3, 2: 0.4, 3: 0.5}},
    "lava": {"name": "Lav", "speed": {1: 0.38, 2: 0.28, 3: 0.2}, "swim_from": 9,
             "stamina": {1: 1.0, 2: 2.0, 3: 3.0}, "color": (1.0, 0.42, 0.08), "clarity": 0.0,
             "submerge": {1: 0.26, 2: 0.42, 3: 0.56}, "burn": {1: 9.0, 2: 15.0, 3: 22.0}},
    "poison": {"name": "Zehirli Su", "speed": {1: 0.52, 2: 0.4, 3: 0.3}, "swim_from": 3,
               "stamina": {1: 1.5, 2: 2.5, 3: 3.5}, "color": (0.36, 0.78, 0.18), "clarity": 0.35,
               "submerge": {1: 0.24, 2: 0.42, 3: 0.58}, "dmg": {1: 1.2, 2: 2.0, 3: 3.0}},
    # v1.0.0.3.6 renkli göletler (etkiler v1036_fluids): mor mana, sarı enerji, pembe tokluk, siyah gölge
    "mana": {"name": "Mor Sıvı", "speed": {1: 0.6, 2: 0.48, 3: 0.4}, "swim_from": 3,
             "stamina": {1: 0.0, 2: 1.0, 3: 2.0}, "color": (0.62, 0.36, 0.92), "clarity": 0.55,
             "submerge": {1: 0.22, 2: 0.42, 3: 0.58}},
    "energy": {"name": "Sarı Sıvı", "speed": {1: 0.66, 2: 0.52, 3: 0.44}, "swim_from": 3,
               "stamina": {1: 0.0, 2: 0.0, 3: 0.0}, "color": (0.96, 0.82, 0.20), "clarity": 0.5,
               "submerge": {1: 0.22, 2: 0.42, 3: 0.58}},
    "satiety": {"name": "Pembe Sıvı", "speed": {1: 0.56, 2: 0.44, 3: 0.36}, "swim_from": 3,
                "stamina": {1: 0.0, 2: 1.0, 3: 2.0}, "color": (0.94, 0.52, 0.74), "clarity": 0.45,
                "submerge": {1: 0.22, 2: 0.42, 3: 0.58}},
    # 1.0.0.4 Kırmızı Sıvı: can yavaşça dolar, kanama durur
    "vital": {"name": "Kırmızı Sıvı", "speed": {1: 0.6, 2: 0.48, 3: 0.4}, "swim_from": 3,
              "stamina": {1: 0.0, 2: 0.5, 3: 1.0}, "color": (0.86, 0.20, 0.32), "clarity": 0.45,
              "submerge": {1: 0.22, 2: 0.42, 3: 0.58}},
    "shadow": {"name": "Siyah Sıvı", "speed": {1: 0.5, 2: 0.4, 3: 0.32}, "swim_from": 3,
               "stamina": {1: 0.5, 2: 1.5, 3: 2.5}, "color": (0.10, 0.10, 0.14), "clarity": 0.05,
               "submerge": {1: 0.26, 2: 0.46, 3: 0.62}},
}
DEPTH_NAMES = {1: "sığ", 2: "orta derin", 3: "derin"}
DROWN_DMG = 6.0            # derin suda dayanıklılık bitince saniyede
CURRENT_SPEED = 34.0       # nehir akıntısı (dünya pikseli / sn)
LAVA_CAUSE = "Lavda yanma"
POISON_CAUSE = "Zehirli su"
DROWN_CAUSE = "Boğulma"


def group_of(tile):
    return GROUP.get(tile)


def _ring_has_other(world, tx, ty, r, grp):
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if max(abs(dx), abs(dy)) != r:
                continue
            if GROUP.get(world.tile_at(tx + dx, ty + dy)) != grp:
                return True
    return False


def depth_at(world, tx, ty):
    """0 = sıvı değil; 1 sığ, 2 orta, 3 derin. Önbellekli (arazi değişince temizlenir)."""
    t = world.tile_at(tx, ty)
    grp = GROUP.get(t)
    if grp is None:
        return 0
    cache = world.__dict__.get("_liq_depth")
    stamp = len(world.tile_over)
    if cache is None or world.__dict__.get("_liq_stamp") != stamp or len(cache) > 20000:
        cache = world.__dict__["_liq_depth"] = {}
        world.__dict__["_liq_stamp"] = stamp
    key = (tx, ty)
    d = cache.get(key)
    if d is not None:
        return d
    if grp == "marsh":
        d = 1
    elif t == DEEP:
        d = 3
    elif _ring_has_other(world, tx, ty, 1, grp):
        d = 1
    elif grp == "water" or _ring_has_other(world, tx, ty, 2, grp):
        d = 2
    else:
        d = 3
    cache[key] = d
    return d


def depth_f(world, tx, ty):
    """1.0.0.3.9 (kullanıcı: göller köşeli/kare görünüyor): çizim için yumuşak derinlik (1..3). Kıyıya olan
    gerçek (Öklid) uzaklıktan; kare halkalar yerine yuvarlak geçiş. Oyun kuralları depth_at'i kullanır."""
    t = world.tile_at(tx, ty)
    grp = GROUP.get(t)
    if grp is None:
        return 0
    cache = world.__dict__.get("_liq_depthf")
    stamp = len(world.tile_over)
    if cache is None or world.__dict__.get("_liq_stampf") != stamp or len(cache) > 20000:
        cache = world.__dict__["_liq_depthf"] = {}
        world.__dict__["_liq_stampf"] = stamp
    key = (tx, ty)
    d = cache.get(key)
    if d is not None:
        return d
    if grp == "marsh":
        d = 1.0
    else:
        best = 9.0
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                dd = dx * dx + dy * dy
                if dd and dd < best and GROUP.get(world.tile_at(tx + dx, ty + dy)) != grp:
                    best = dd
        dist = best ** 0.5
        d = 1.0 + min(2.0, max(0.0, (dist - 1.0) / 1.3))
        if grp == "water" and t != DEEP:
            d = min(2.0, d)
        if t == DEEP:
            d = max(2.6, d)
    cache[key] = d
    return d


def info(world, tx, ty):
    """(grup, derinlik, LIQUIDS kaydı) ya da None."""
    grp = GROUP.get(world.tile_at(tx, ty))
    if grp is None:
        return None
    return grp, depth_at(world, tx, ty), LIQUIDS[grp]


def speed_mult(world, tx, ty):
    i = info(world, tx, ty)
    if i is None:
        return 1.0
    return i[2]["speed"][i[1]]


def flow_at(world, tx, ty):
    """Nehir akıntısı (birim vektör × güç 0..1) ya da None. Akış, arazinin yokuş aşağı yönündedir."""
    f = getattr(world, "river_flow", None)
    if f is None:
        return None
    return f(tx, ty)


def describe(grp, depth):
    return "%s %s" % (DEPTH_NAMES[depth].capitalize(), LIQUIDS[grp]["name"].lower())


def bubble_phase(tx, ty, t):
    """Lav/zehir kabarcıkları için karoya özgü deterministik faz (çizim)."""
    return (math.sin(t * 1.3 + tx * 2.17 + ty * 1.31) + 1.0) * 0.5
