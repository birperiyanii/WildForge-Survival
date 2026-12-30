"""1.0.0.4.3 Tarım ve Doğa haritası: rastgele değil, tasarlanmış tek bir dünya (saf Python).

Çiftlik ortada, köprünün ötesinde Derebahçe; kuzeyde orman, batıda göl, güneyde sahil ve çiçek bahçesi, kuzeydoğuda maden,
en batıda gizli koru. Bölgeler arası sırt aşılmaz; kapalı bölgenin yolunda bir kapı durur (ever43.unlock kaldırır). Tohum
yalnız ağaçların ve taşların yerini değiştirir. Maden 5 kattır, her kat girişin çevresinde sınırlı bir alandır."""

import math

from . import ever_data as D

FARM = (0, 0)
TOWN = (62, 0)
MINE = (74, 46)
SPAWN = (0, 9)
# katlar arası geçitler: 1. kata MINE'dan inilir, i. kattan aşağı HOLES[i] ile
HOLES = (MINE, (92, 38), (68, 58), (90, 54), (70, 36))
MINE_C, MINE_R = (80, 47), 30
QUEEN = (90, 58)                        # 5. kat: Ana Damla'nın uyuduğu yer
GATES = {"gol": (-31, 0), "maden": (62, 25), "sahil": (0, -26), "bahce": (-30, -21), "koru": (-45, 52)}
# yollar: (x0, y0, x1, y1), 3 karo enli
ROADS = ((0, 0, 50, 0), (0, 0, -44, 0), (0, 0, 0, 34), (0, 0, 0, -36), (62, 12, 62, 40), (62, 40, 74, 40), (74, 40, 74, 45), (0, 34, -30, 34),
         (-30, 34, -30, 52), (-30, 52, -60, 52), (0, -21, -44, -21), (62, -12, 62, -18))
BRIDGE = (33, 41)                       # köprünün x aralığı (y -1..1)
BIOME = {"ciftlik": "meadow", "kasaba": "meadow", "nehir": "waterfall_valley", "orman": "green_forest", "gol": "waterfall_valley",
         "sahil": "coral_shores", "bahce": "blossom_valley", "maden": "rocky_mountains", "koru": "ancient_forest"}
NAMES = {"ciftlik": "Çiftliğin", "kasaba": D.TOWN, "nehir": "Söğüt Nehri", "orman": "Kuzey Ormanı"}
NAMES.update({k: v[0] for k, v in D.AREAS.items()})
SPOTS = {"meydan": (62, -3), "nehir": (45, 6), "sahil": (4, -40), "orman": (6, 30), "bahce": (-46, -24), "han": (56, 6)}


def place_name(g):
    if g.depth:
        return "Maden"
    return NAMES.get(zone(int(g.player.x // 32), int(g.player.y // 32)), "Sırt")


def on(w):
    s = getattr(w, "surface", None) or w
    return bool(getattr(s, "ever", False))


def river_x(y):
    return 37 + 2.6 * math.sin(y / 9.0)


def _w(x, y, s=0.0):
    """Sınırları dalgalandıran küçük, sabit gürültü."""
    return 1.6 * math.sin(x * 0.37 + s) + 1.4 * math.sin(y * 0.31 + s * 2 + x * 0.11)


def road(x, y):
    for x0, y0, x1, y1 in ROADS:
        if min(x0, x1) - 1 <= x <= max(x0, x1) + 1 and min(y0, y1) - 1 <= y <= max(y0, y1) + 1:
            return True
    return False


def zone(x, y):
    """Karonun bölgesi ya da None (sırt)."""
    q = _w(x, y)
    if -25 < y < 24 and abs(x - river_x(y)) < 7 + q * 0.4 and y > -25:
        return "nehir"
    if ((x - TOWN[0]) / 21.0) ** 2 + ((y - TOWN[1]) / 18.0) ** 2 < 1 + q * 0.02:
        return "kasaba"
    if -27 + q * .5 < x <= 32 and -20 + q * .4 < y < 20 + q * .4:
        return "ciftlik"
    if -40 + q < x < 30 + q and 20 + q * .4 <= y < 60 + q:
        return "orman"
    if -78 + q < x < (-34 if y < 14 else -43.5) + q * .5 and -14 + q * .5 < y < 40 + q:
        return "gol"
    if -76 + q < x < -48 + q * .5 and 44 + q * .5 < y < 64 + q:
        return "koru"
    if -76 + q < x < -32 + q * .5 and -56 + q < y < -17 + q * .3:
        return "bahce"
    if -20 + q < x < 78 + q and -78 < y < -30 + q * .4:
        return "sahil"
    if 48 + q < x < 104 + q and 28 + q * .5 < y < 66 + q:
        return "maden"
    if road(x, y):                                     # sırtın içinden geçen yol, kapısının bölgesine aittir
        if y > 40 and x < -40:
            return "koru"
        if x < -29:
            return "gol" if y > -10 and y < 20 else "bahce" if y < -10 else "orman"
        return "maden" if y > 18 and x > 50 else "sahil" if y < -19 else "ciftlik"
    return None


def lake(x, y):
    return ((x + 57) / 12.5) ** 2 + ((y - 18) / 10.0) ** 2 + 0.05 * _w(x, y, 2.0)


def beach_w(x):
    return -50 + 1.5 * math.sin(x / 6.0)


def ground(w, x, y):
    """Yüzey karosu."""
    from ..biomes import (WATER, DEEP, SAND, GRASS, FOREST, ROCKY, MOUNTAIN, MEADOW, MOSS, LEAVES, DIRT_FLOOR)
    from ..world import hash2
    z = zone(x, y)
    if z is None:
        return MOUNTAIN
    n = hash2(w.seed & 0xFFFF, x // 3, y // 3)
    if z == "nehir":
        d = abs(x - river_x(y))
        if -1 <= y <= 1:
            return DIRT_FLOOR if d >= 3.4 else SAND
        return DEEP if d < 1.2 else WATER if d < 2.7 else SAND if d < 3.5 else GRASS
    if z == "gol" and lake(x, y) < 1.12:
        d = lake(x, y)
        return DEEP if d < .42 else WATER if d < .94 else SAND
    if z == "sahil":
        b = beach_w(x)
        if y < b - 5:
            return DEEP
        if y < b:
            return WATER
        return SAND if y < -31 or not road(x, y) else DIRT_FLOOR
    if z == "maden" and ((x - 92) / 5.0) ** 2 + ((y - 40) / 3.5) ** 2 < 1:
        return WATER
    if road(x, y) and z != "kasaba":
        return DIRT_FLOOR
    return {"ciftlik": MEADOW if n < .22 else GRASS, "kasaba": GRASS, "orman": LEAVES if n < .08 else FOREST, "gol": GRASS if n < .7 else MEADOW,
            "bahce": MEADOW, "maden": ROCKY if n < .75 else GRASS, "koru": MOSS}.get(z, GRASS)


def _in(r, x, y, pad=0):
    return r[0] - pad <= x <= r[2] + pad and r[1] - pad <= y <= r[3] + pad


def build_cells(key):
    (gw, gh), (bx, by) = D.BUILD[key][1:3]
    return [(bx - gw // 2 + i, by + j) for j in range(gh) for i in range(gw)]


_KEEP = set()


def keep():
    """Çiftlikte doğal nesne çıkmayan karolar: yapı yerleri ve önleri."""
    if not _KEEP:
        for k in D.BUILD:
            cs = build_cells(k)
            _KEEP.update((x, y - j) for x, y in cs for j in range(3))
        _KEEP.update((x, y) for x in range(D.GREEN[0] - 1, D.GREEN[2] + 2) for y in range(D.GREEN[1] - 1, D.GREEN[3] + 2))
        _KEEP.update((x, y) for x in range(D.PASTURE[0], D.PASTURE[2] + 1) for y in range(D.PASTURE[1], D.PASTURE[3] + 1))
        _KEEP.update((SPAWN[0] + i, SPAWN[1] + j) for i in range(-2, 5) for j in range(-3, 2))
    return _KEEP


def farm_thing(w, x, y):
    """Bakımsız çiftlik: tarlayı kaplayan ot, taş, kütük ve fidanlar."""
    from ..world import hash2
    if road(x, y) or (x, y) in keep():
        return None
    h = hash2(w.seed & 0xFFFFF, x * 7 + 3, y * 5 + 1)
    if _in(D.FIELD, x, y):
        return "tall_grass" if h < .10 else "pebble" if h < .14 else "stump" if h < .155 else "rock" if h < .185 else "tree" if h < .20 else \
            "leaf_pile" if h < .215 else None
    return "tree" if h < .10 else "oak" if h < .125 else "bush" if h < .15 else "tall_grass" if h < .24 else "flower_yellow" if h < .26 else \
        "flower_blue" if h < .28 else "rock" if h < .295 else None


BAN = {"cave_entrance", "mine_entrance", "cave_hole", "cave_up", "spider_nest", "golem_altar", "fire_shrine", "supply_crate", "pit_rope",
       "elevator", "bear_den", "dig_site"}


# ====================================================================== maden katları
def _seg(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / float(dx * dx + dy * dy)))
    o = 2.4 * math.sin(t * math.pi * 3)
    n = math.hypot(dx, dy)
    return math.hypot(x - a[0] - dx * t + dy / n * o, y - a[1] - dy * t - dx / n * o)


def cave_free(d, x, y):
    """Geçitler arası yol, gizli oda ve boss salonu her zaman açıktır."""
    up = HOLES[d - 1]
    if d < 5 and _seg(x, y, up, HOLES[d]) < 2.2:
        return True
    if math.hypot(x - up[0], y - up[1]) < 3.4:
        return True
    if d == 5:
        return _seg(x, y, up, QUEEN) < 2.2 or ((x - QUEEN[0]) / 7.0) ** 2 + ((y - QUEEN[1]) / 5.5) ** 2 < 1
    return math.hypot(x - HOLES[d][0], y - HOLES[d][1]) < 3.4


def secret(d):
    return (80 + (-1) ** d * 14, 30 + d * 3)


# ====================================================================== kasaba
_T = {}


def village():
    return {"vid": "0:0", "cell": (0, 0), "cx": TOWN[0], "cy": TOWN[1], "biome": "meadow", "style": "farm", "name": D.TOWN, "starter": True}


# (yapı, x, y, çizim, en az kasaba seviyesi)
HOUSES = (("tohum", -12, 5, "ev_t_seed", 1), ("genel", -7, 9, "ev_t_store", 1), ("han", 0, 10, "ev_t_inn", 1), ("topluluk", 8, 9, "ev_t_hall", 1),
          ("muze", 13, 4, "ev_t_museum", 1), ("demirci", 13, -5, "ev_t_smith", 1), ("marangoz", -13, -4, "ev_t_wood", 1),
          ("sifa", -8, -9, "ev_t_heal", 1), ("terzi", 8, -10, "ev_t_tailor", 1), ("hayvan", -1, -10, "ev_t_animal", 1), ("balikci", -17, 0, "ev_t_fish", 1))
HOME_OF = {"tohum": ("nalan",), "genel": ("hayri",), "han": ("elvan",), "topluluk": ("nazire",), "muze": ("aras",), "demirci": ("tunc", "bora"),
           "marangoz": ("cemil",), "sifa": ("selin",), "terzi": ("ipek",), "hayvan": ("gulce",), "balikci": ("deniz",)}


def town_layout(world, v):
    if "lay" in _T:
        return dict(_T["lay"], v=v)
    cx, cy = TOWN
    items, paths, used = [], set(), set()

    def add(kind, x, y, w, h, spr, role, mn=1, data=None):
        x, y = cx + x, cy + y
        foot = [(i, j) for j in range(y, y + h) for i in range(x - w // 2, x - w // 2 + w)]
        used.update(foot)
        items.append({"kind": kind, "tx": x, "ty": y, "spr": spr, "min": mn, "role": role, "foot": foot, "data": data or {}})
        return items[-1]

    def path(x1, y1):
        x, y = cx, cy - 1
        while x != cx + x1:
            paths.update(((x, y), (x, y - 1)))
            x += 1 if cx + x1 > x else -1
        while y != cy + y1:
            paths.update(((x, y), (x + 1, y)))
            y += 1 if cy + y1 > y else -1
        paths.add((x, y))
    for j in range(-4, 4):
        for i in range(-6, 7):
            if abs(i) / 6.6 + abs(j) / 5.0 <= 1.12:
                paths.add((cx + i, cy + j))
    for i in range(-22, 0):
        paths.update(((cx + i, cy), (cx + i, cy - 1), (cx + i, cy + 1)))
    for j in range(-18, 19):
        paths.update(((cx, cy + j), (cx + 1, cy + j)))
    homes, work = [], {}
    for key, x, y, spr, mn in HOUSES:
        it = add("v_house", x, y, 3, 2, spr, "ev:" + key, mn, {"door": (cx + x, cy + y - 1)})
        homes.append(it)
        path(x, y - 1)
        for who in HOME_OF[key]:
            work[who] = (cx + x + 1, cy + y - 1)
    add("v_well", 0, 1, 2, 1, "ev_t_fountain", "center")
    add("v_board", -5, 2, 1, 1, "v_board", "ev:pano")
    add("v_board", 5, 2, 1, 1, "ev_t_stage", "ev:senlik")
    add("v_stall", 4, -4, 2, 1, "v_stall_wood", "ev:satis")
    for x, y in ((-4, -4), (6, -2), (-7, 3), (7, 4), (-10, 1), (10, -1), (-3, 7), (3, 7), (-3, -7), (4, -8)):
        add("v_lamp", x, y, 1, 1, "lamp", "lamp")
    for x, y in ((-2, 4), (3, 4), (-9, -3), (9, -5)):
        add("v_banner", x, y, 1, 1, "v_banner", "deco", 3)
    for x in range(-11, -7):
        for y in (12, 13):
            add("v_crop", x, y, 1, 1, "v_crop", "field")
    add("v_tower", 17, 9, 2, 2, "v_tower_wood", "tower", 2)
    paths -= used
    tiles = {c: it for it in items for c in it["foot"]}
    work["bora"] = (cx - 18, cy + 3)
    lay = {"items": items, "paths": paths, "homes": homes, "work": work, "plaza": (cx, cy - 3), "bbox": (cx - 24, cy - 20, cx + 24, cy + 20), "tiles": tiles}
    _T["lay"] = lay
    return dict(lay, v=v)


# ====================================================================== üretime bağlama
def install():
    from .. import world as W, underground as U, villages as V, biomes as B
    from ..v1039 import terrain as T
    from ..v1040 import caveheight as H
    from ..v1042 import sites as S
    if getattr(W.World, "_ever43", False):
        return
    W.World._ever43 = True
    W.World.ever = False
    _init, _spawn = W.World.__init__, W.World._find_spawn

    def __init__(self, seed, gen_version=None, scarcity=0.0, saved=None, opts=None):
        self.ever = bool((opts or {}).get("_farm"))
        _init(self, seed, gen_version, scarcity, saved=saved, opts=opts)
    W.World.__init__ = __init__
    W.World._find_spawn = lambda self: SPAWN if self.ever else _spawn(self)

    # ---- yüzey
    C = W.World
    _gt, _go, _bi, _pl = C.gen_tile, C.gen_object_kind, C.biome_at, C.planned_biome_at

    def biome_at(self, tx, ty):
        if self.ever and not getattr(self, "depth", 0):
            return BIOME.get(zone(tx, ty), "rocky_mountains")
        return _bi(self, tx, ty)

    def planned(self, tx, ty):
        if self.ever and not getattr(self, "depth", 0):
            return BIOME.get(zone(tx, ty), "rocky_mountains")
        return _pl(self, tx, ty)

    def gen_tile(self, tx, ty):
        if self.ever and not getattr(self, "depth", 0):
            return ground(self, tx, ty)
        return _gt(self, tx, ty)

    def gen_object_kind(self, tx, ty, tile):
        if not self.ever or getattr(self, "depth", 0):
            return _go(self, tx, ty, tile)
        if (tx, ty) == MINE:
            return "mine_entrance"
        if tile == B.MOUNTAIN:
            return None
        z = zone(tx, ty)
        if z == "ciftlik":
            return farm_thing(self, tx, ty)
        if z in (None, "kasaba") or (z == "nehir" and -2 <= ty <= 2) or road(tx, ty):
            return None
        if any(abs(tx - x) <= 3 and abs(ty - y) <= 3 for x, y in GATES.values()) or abs(tx - MINE[0]) < 4 and abs(ty - MINE[1]) < 4:
            return None
        k = _go(self, tx, ty, tile)
        if k in BAN or k and k.startswith("v_"):
            return None
        h = W.hash2(self.seed & 0xFFFFF, tx * 3 + 11, ty * 3 + 5)
        if k is None and tile not in (B.WATER, B.DEEP):
            if z == "bahce" and h < .02:
                return "ev_n_bell"
            if z == "koru" and h < .022:
                return "ev_n_moon"
        return k
    C.gen_tile, C.gen_object_kind, C.biome_at, C.planned_biome_at = gen_tile, gen_object_kind, biome_at, planned

    # ---- maden
    L = U.CaveLayer
    _lt, _lo, _lb, _lp = L.gen_tile, L.gen_object_kind, L.biome_at, L.planned_biome_at

    def l_biome(self, tx, ty):
        return D.MINE_BIOMES[min(5, max(1, self.depth)) - 1] if on(self) else _lb(self, tx, ty)

    def l_tile(self, tx, ty):
        if not on(self):
            return _lt(self, tx, ty)
        d = min(5, max(1, self.depth))
        r = math.hypot(tx - MINE_C[0], ty - MINE_C[1])
        if r > MINE_R:
            return B.CAVE_WALL
        s = secret(d)
        if abs(tx - s[0]) <= 2 and abs(ty - s[1]) <= 2:
            return B.ANCIENT_FLOOR
        if abs(tx - s[0]) <= 3 and abs(ty - s[1]) <= 3:
            return B.SECRET_WALL if tx == s[0] else B.ANCIENT_WALL
        t = _lt(self, tx, ty)
        if cave_free(d, tx, ty) and (t in B.CAVE_WALLS or t in (B.GAS_FLOOR, B.CRACKED, B.WATER, B.DEEP, B.LAVA, B.POISON)):
            return B.DIRT_FLOOR if d < 3 else B.CAVE_FLOOR
        return t

    def l_obj(self, tx, ty, tile):
        if not on(self):
            return _lo(self, tx, ty, tile)
        d = min(5, max(1, self.depth))
        if (tx, ty) == HOLES[d - 1]:
            return "cave_up"
        if d < 5 and (tx, ty) == HOLES[d]:
            return "cave_hole"
        s = secret(d)
        if (tx, ty) == s:
            return "old_chest"
        if tile in B.CAVE_WALLS:
            return None
        if d == 5 and math.hypot(tx - QUEEN[0], ty - QUEEN[1]) < 5:
            return None
        k = _lo(self, tx, ty, tile)
        if k in BAN:
            return None
        h = W.hash2(self.seed & 0xFFFF, tx * 5 + 3, ty * 7 + 1)
        if d == 3 and (k == "ore_amethyst" and h < .4 or k is None and h < .004):      # bütün müze taşları bu madenden çıkar
            k = "ore_emerald"
        elif d == 5 and (k == "ore_uranium" or k is None and h < .005):
            k = "ore_ruby"
        elif d == 4 and k is None and h < .002:
            k = "ore_diamond"
        if cave_free(d, tx, ty) and k and W.OBJ_SPECS.get(k, {}).get("block") and W.hash2(self.seed & 0xFFFF, tx, ty) < .8:
            return None
        return k
    L.gen_tile, L.gen_object_kind, L.biome_at, L.planned_biome_at = l_tile, l_obj, l_biome, l_biome

    # ---- yükselti yok, başka yapı yok
    _n, _cn = T.Terrain.natural, H.CaveTerrain.natural
    T.Terrain.natural = lambda self, tx, ty: 0 if on(self.w) else _n(self, tx, ty)
    H.CaveTerrain.natural = lambda self, tx, ty: 0 if on(self.w) else _cn(self, tx, ty)
    _plan = S.plan
    S.plan = lambda w, name, cx, cy: None if on(w) else _plan(w, name, cx, cy)
    _prep = S.prep                                               # hazırlanacak yapı yok: yoksa her karede boşuna arar
    S.prep = lambda w, x, y: False if on(w) else _prep(w, x, y)

    # ---- tek köy: Derebahçe
    _va, _la = V.village_at, V.layout

    def village_at(world, vx, vy):
        if getattr(world, "ever", False):
            return village() if (vx, vy) == (0, 0) and not getattr(world, "depth", 0) else None
        return _va(world, vx, vy)

    def layout(world, v):
        return town_layout(world, v) if getattr(world, "ever", False) else _la(world, v)
    from .. import village_life as VL
    V.village_at, V.layout, VL.layout = village_at, layout, layout
