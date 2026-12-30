"""1.0.0.4.3 Kolay Yolculuk: oyunu ilk kez oynayanlar için hafif mod (kullanıcı 2026-12-24 02:49-03:01, 04:02; 2026-12-29 23:21).

6 yüzey biyomu, katta 2 yer altı biyomu, 6 maden, 6 istasyon; büyü, hastalık, sıcaklık yok; sıvı yalnız su, zehir, lav; gaz yalnız
zehir ve sis; araç yalnız sal ve tekne. Açlık, susuzluk, enerji ve can vardır. Yapı çeşidi azalmaz: öteki biyomların ağaçları ve
küçük doğal nesneleri bu 6 biyoma dağılır. Başka modların hiçbir şeyi değişmez."""

MODE = "easy"
SURFACE = {
    "dense_forest": "green_forest", "autumn_forest": "green_forest", "ancient_forest": "green_forest", "luminous_forest": "green_forest",
    "savanna": "meadow", "blossom_valley": "meadow", "coral_shores": "meadow", "starfall_fields": "meadow",
    "ashlands": "desert", "red_canyon": "desert", "snowy_mountains": "snowy_forest", "tundra": "snowy_forest",
    "tropical_forest": "swamp", "mushroom_forest": "swamp", "deep_mire": "swamp",
    "volcanic": "rocky_mountains", "forgotten_ruins": "rocky_mountains", "waterfall_valley": "rocky_mountains",
}
BIOMES6 = ("green_forest", "meadow", "desert", "snowy_forest", "swamp", "rocky_mountains")
CAVES = {1: ("root_cave", "underground_garden"), 2: ("coal_seams", "stalactite_forest"), 3: ("fossil_gallery", "underground_river"),
         4: ("magma_chambers", "petrified_forest"), 5: ("star_well", "diamond_cliffs")}
# kat -> ((maden, pay), ...); payların kalanı boş damar
VEINS = {1: (("coal", 0.5), ("copper_ore", 0.5)), 2: (("iron_ore", 0.9),), 3: (("gold_ore", 0.6),), 4: (("diamond", 0.36),),
         5: (("starstone", 0.26),)}
ORES6 = ("coal", "copper_ore", "iron_ore", "gold_ore", "diamond", "starstone")
STATIONS6 = ("workbench", "carpenter", "cooking_pot", "oven", "anvil", "kitchen_bench", "dye_vat")
MAP = {"stonecutter": "workbench", "loom": "workbench", "mechanic": "workbench", "stove": "cooking_pot", "ember_grill": "cooking_pot",
       "water_filter43": "cooking_pot", "furnace": "oven", "weapon_bench": "anvil", "armor_bench": "anvil", "leather_bench": "anvil",
       "jewelry": "anvil", "alchemy": "kitchen_bench", "drying_rack": "kitchen_bench", "smoker": "kitchen_bench",
       "compost_bin": "kitchen_bench"}
CLOSED = ("arcane_desk", "staff_bench", "crystal_table")
# başka biyomun ağaçları: öbek öbek bu biyomlarda
GROVES = {
    "green_forest": ("oak", "beech", "birch_yellow", "maple_red", "maple_orange", "giant_oak", "lilac_tree", "bracket_shroom",
                     "bolet_shroom", "umbrella_shroom", "tier_shroom"),
    "meadow": ("cherry_tree", "willow_tree", "acacia", "baobab", "jacaranda_tree", "bougain_tree", "banana_tree", "funnel_shroom"),
    "desert": ("palm", "acacia", "dead_tree", "ash_tree", "baobab"),
    "snowy_forest": ("pine_snow", "fir_snow", "moon_tree", "night_tree", "cone_shroom"),
    "swamp": ("mangrove_tree", "jungle_tree", "bamboo", "eucalyptus_tree", "jade_tree", "giant_mushroom", "shroom_tree", "glow_shroom",
              "veil_shroom", "swan_shroom", "ink_shroom", "banana_tree"),
    "rocky_mountains": ("sequoia", "small_pine", "pale_oak", "coral_shroom", "cluster_shroom"),
}
SMALL = {
    "green_forest": ("autumn_flower", "leaf_pile", "bug_mound", "fruit_bush", "mushroom_purple"),
    "meadow": ("fruit_bush", "tropical_flower", "autumn_flower", "shell_pile"),
    "desert": ("salt_crystal", "heat_plant", "ash_plant", "shell_pile"),
    "snowy_forest": ("ice_block", "ice_crystal"),
    "swamp": ("poison_plant", "toxic_shroom", "mushroom_purple", "tropical_mushroom", "big_leaf", "tropical_flower", "coral"),
    "rocky_mountains": ("salt_crystal", "ruin_statue"),
}
GROVE, SMALL_P = 26, 0.005
TIPS = (
    (("Susuzluk",), "Susuz kaldın. Suya bak ve Kullan'a bas, yanında dolu matara taşı."),
    (("Açlık",), "Aç kaldın. Meyve topla ya da ocakta et pişir, çantanda yemek bulunsun."),
    (("Boğulma",), "Nefesin bitti. Derin suda nefes baloncukları azalınca kıyıya dön."),
    (("Lav",), "Lava değdin. Yer altında parlayan turuncu zeminden uzak dur."),
    (("Yanma", "yangın"), "Ateşte kaldın. Yanınca hemen suya gir ve ateşten uzaklaş."),
    (("Zehir",), "Zehirlendin. Yeşil sudan ve gazdan çık, yanında panzehir taşı."),
    (("çökme", "kaya"), "Tavan çöktü. Çatlak zemin titreyince hemen geri çekil."),
    (("TNT",), "Patlamaya yakındın. TNT'yi yakınca en az 6 kare uzaklaş."),
    (("Düş", "düş"), "Yüksekten düştün. Uçurumlarda ip ya da basamak kullan."),
    (("Çiğ",), "Çiğ et yedin. Eti önce kamp ateşinde ya da ocakta pişir."),
    (("Kaktüs",), "Kaktüse çok yaklaştın. Çölde kaktüslerin arasından yavaş geç."),
    (("tuzak",), "Bir tuzağa bastın. Eski yapılarda yerdeki farklı taşlara dikkat et."),
    (("Kanama",), "Kanaman durmadı. Lif ile bandaj yap ve hızlı erişime koy."),
)
TIP_BOSS = "%s çok güçlü. Demir ya da altın ekipmanla ve dolu canla yeniden dene."
TIP_ATTACK = "Seni öldüren: %s. Canın azalınca uzaklaş, geceyi ışıklı ve kapalı bir yerde geçir."


def easy(world):
    s = getattr(world, "surface", None) or world
    return getattr(s, "easy", False)


def is_easy(g):
    return getattr(g, "mode", None) == MODE


def death_tip(cause):
    cause = cause or ""
    from ..bosses import BOSSES
    if cause in {b["name"] for b in BOSSES.values()}:
        return TIP_BOSS % cause
    for keys, t in TIPS:
        if any(k in cause for k in keys):
            return t
    return TIP_ATTACK % (cause or "Bilinmeyen")


# ---------------------------------------------------------------------- tarifler
_CACHE = {}


def natural():
    """Bu modun dünyasından doğrudan çıkan eşyalar (doğa, canlılar, 6 maden)."""
    from ..biomes import BIOMES
    from ..nature import NATURE
    from .woods43 import CAVE_STONE
    bs = BIOMES6 + tuple(b for v in CAVES.values() for b in v)
    kinds = {k for b in bs for f in ("flora", "flora13", "flora43") for r in (BIOMES[b].get(f) or {}).values() for k, *_ in r}
    kinds |= {k for v in list(GROVES.values()) + list(SMALL.values()) + list(CAVE_STONE.values()) for k in v} | {"obsidian_rock"}
    out = set()
    for k in kinds:
        n = NATURE.get(k) or {}
        out |= set(n.get("drops", ())) | set(n.get("bonus", ()))
    return out


def forbidden():
    """Kolay Yolculuk'ta hiç bulunmayan eşyalar ve kalan tarifler: (yasak eşya kümesi, tarif listesi, kimlik sözlüğü)."""
    if _CACHE:
        return _CACHE["ban"], _CACHE["recipes"], _CACHE["ids"]
    from ..biomes import BIOMES
    from ..items import ITEMS
    from ..ores import ORES
    from ..recipes import RECIPES, STATIONS
    from ..v1042.toggles import magic_item
    from ..v1037.vehicles37 import VEH
    from ..v1037.liquids37 import PLANT
    from ..v1040 import gear24
    have = natural()
    ban = {o for o in ORES if o not in ORES6 and o != "obsidian"} | {"raw_" + g for g in ("amethyst", "emerald", "ruby", "sapphire")}
    ban |= {"crystal_shard", "refined_crystal", "tin_ore"} | set(PLANT.values())
    ban |= {i for i in ITEMS if i.startswith(("bucket_", "potion_")) and i != "bucket_water" and
            i.split("_", 1)[1].split("_")[0] in ("mana", "energy", "satiety", "shadow", "vital", "mix")}
    ban |= {i for i, v in ITEMS.items() if magic_item(v) or "mana" in i.split("_") or v.get("rune")}
    ban |= {i for i in ITEMS if i in VEH or ITEMS[i].get("place") in VEH}
    ban |= {"minecart", "hand_cart", "cargo_cart", "horse_cart", "caravan_wagon", "rail", "rail_stop", "rail_boost", "rail_switch",
            "elevator", "tp_station", "cargo_platform", "cargo_wagon", "gas_flask"} & set(ITEMS)
    ban |= {k for k in STATIONS if k and k not in STATIONS6 and k != "campfire" and k in ITEMS}
    ess = {}
    for bid, d in gear24.GEAR.items():
        ess[bid] = d.get("essence", (None,))[0]
    ban |= {e for b, e in ess.items() if b not in BIOMES6 and e}
    ban -= have & {"ice"}
    recipes, gone = [], set()
    pool = [r for r in RECIPES if r["station"] not in CLOSED and r["out"] not in ban]

    def ok(r):
        for i in r["needs"]:
            grp = ITEMS.get(i, {}).get("group")
            if i in ban and not (grp and any(x not in ban for x in grp)):
                return False
        return True
    while True:                                    # malzemesi kalmayan ürün de yasak olur; zincir bitene kadar
        left = [r for r in pool if ok(r)]
        new = {r["out"] for r in pool} - {r["out"] for r in left} - have - ban
        pool = left
        if not new:
            break
        ban |= new
        gone |= new
    for r in pool:
        q = dict(r)
        q["station"] = MAP.get(r["station"], r["station"])
        recipes.append(q)
    _CACHE.update(ban=ban, recipes=recipes, ids={r["id"]: r for r in recipes})
    return _CACHE["ban"], _CACHE["recipes"], _CACHE["ids"]


def coins_for(iid, n):
    from ..items import ITEMS
    return max(1, int(round(float(ITEMS.get(iid, {}).get("price") or ITEMS.get(iid, {}).get("value") or 4) * n * 0.5)))


def swap(slot):
    """Yasak eşya yerine değerinin yarısı kadar sikke."""
    if slot and slot[0] in forbidden()[0]:
        return ["coin", min(99, coins_for(slot[0], slot[1]))]
    return slot


# ---------------------------------------------------------------------- dünya
def _grove(w, tx, ty, biome):
    from ..world import hash2
    s = w.s_obj + 4343
    cx, cy = tx // GROVE, ty // GROVE
    if hash2(s, cx, cy) > 0.55:
        return None
    px = (cx + 0.3 + 0.4 * hash2(s + 1, cx, cy)) * GROVE
    py = (cy + 0.3 + 0.4 * hash2(s + 2, cx, cy)) * GROVE
    r = 5 + 4 * hash2(s + 3, cx, cy)
    if (tx - px) ** 2 + (ty - py) ** 2 > r * r:
        return None
    ls = GROVES[biome]
    return ls[int(hash2(s + 4, cx, cy) * len(ls)) % len(ls)]


def install_world():
    from .. import v1036_fluids as F
    from ..biomes import WATER, DEEP
    from ..nature import NATURE
    from ..ores import ORE_KIND
    from ..underground import CaveLayer as L
    from ..world import World, hash2, fbm
    if getattr(World, "_easy43", False):
        return
    World._easy43 = True
    World.easy = False
    _init = World.__init__

    def __init__(self, seed, *a, **k):
        self.easy = bool((k.get("opts") or {}).get("_easy"))
        _init(self, seed, *a, **k)
    World.__init__ = __init__
    _pc = World._planned_cell

    def _planned_cell(self, bx, by):
        b = _pc(self, bx, by)
        return SURFACE.get(b, b) if self.easy else b
    World._planned_cell = _planned_cell
    _go = World.gen_object_kind
    bad = {k for o, k in ORE_KIND.items() if o not in ORES6 and o != "obsidian"} | {"silver_rock", "crystal_rock"}

    def gen_object_kind(self, tx, ty, tile):
        k = _go(self, tx, ty, tile)
        if not self.easy or getattr(self, "depth", 0):
            return k
        if k in bad:
            return "rock"
        if tile in (WATER, DEEP):
            return k
        n = NATURE.get(k) if k else None
        tree = k == "tree" or bool(n) and n["type"] == "tree"
        if k is not None and not tree:
            return k
        b = self.biome_at(tx, ty)
        if b not in GROVES:
            return k
        g = _grove(self, tx, ty, b)
        if g and (tree or hash2(self.s_obj + 4350, tx, ty) < 0.05) and _plantable(tile):
            return g
        if k is None and hash2(self.s_obj + 4351, tx, ty) < SMALL_P and _plantable(tile):
            ls = SMALL[b]
            return ls[int(hash2(self.s_obj + 4352, tx, ty) * len(ls)) % len(ls)]
        return k
    World.gen_object_kind = gen_object_kind

    # ---- yer altı
    _ba, _sp = L.biome_at, L.special_ok

    def biome_at(self, tx, ty):
        if not easy(self):
            return _ba(self, tx, ty)
        s = self.c_region + 777
        cx = int(tx + (fbm(s + 1, tx, ty, 26.0, 2) - 0.5) * 60) // 70          # sınır dalgalı
        cy = int(ty + (fbm(s + 2, tx, ty, 26.0, 2) - 0.5) * 60) // 70
        a, b = CAVES[max(1, min(5, self.depth))]
        return a if hash2(s, cx, cy) < 0.5 else b
    L.biome_at = biome_at
    L.special_ok = lambda self, tx, ty: not easy(self) and _sp(self, tx, ty)
    _lo = L.gen_object_kind

    def cave_object(self, tx, ty, tile):
        k = _lo(self, tx, ty, tile)
        if k in bad and easy(self):
            return "obsidian_rock" if self.depth >= 4 and hash2(self.c_obj + 4353, tx, ty) < 0.3 else None
        return k
    L.gen_object_kind = cave_object
    from ..underground import _CaveLayerBase as LB
    _vo = LB._vein_ore

    def _vein_ore(self, cx, cy):
        if not easy(self):
            return _vo(self, cx, cy)
        r = hash2(self.c_vein + 4343, cx, cy)
        for o, p in VEINS[max(1, min(5, self.depth))]:
            r -= p
            if r <= 0:
                return o
        return None
    LB._vein_ore = _vein_ore

    # ---- renkli sıvı ve gaz yok
    _pt, _gc = F.pool_tile, F._gas_in_cell
    F.pool_tile = lambda world, *a: None if easy(world) else _pt(world, *a)
    F._gas_in_cell = lambda world, *a: None if easy(world) else _gc(world, *a)


def _plantable(tile):
    from ..biomes import SAND, MUD, GRASS, FOREST, ROCKY, MOSS, MEADOW, SNOW, DRY, LEAVES, DUNE, MARSH
    return tile in (SAND, MUD, GRASS, FOREST, ROCKY, MOSS, MEADOW, SNOW, DRY, LEAVES, DUNE, MARSH)


# ---------------------------------------------------------------------- oyun
def install(Game):
    from ..entities import AnimalManager as AM, SPECS
    from ..recipes import STATIONS
    from ..world import World
    from .. import crane
    crane.register()                                             # tarif listesi ilk dünyadan önce tam olsun
    install_world()
    _sm = Game._set_mods

    def _set_mods(self, raw, off=()):
        _sm(self, raw, off)
        if not is_easy(self):
            return
        ban, rs, ids = forbidden()
        extra = [r for r in self.recipes if r["id"] not in _base_ids()]            # dünyanın mod tarifleri kalır
        self.recipes = list(rs) + extra
        full = self.recipe_by_id
        self.recipe_by_id = dict(ids, **{r["id"]: r for r in extra})
        self.easy_gone = set(full) - set(self.recipe_by_id)
    Game._set_mods = _set_mods

    _ns = Game.near_station

    def near_station(self, station, *a, **k):
        if is_easy(self) and station in STATIONS6:                 # köydeki eski istasyon da karşılığı sayılır
            return _ns(self, station, *a, **k) or station == "cooking_pot" and _ns(self, "campfire", *a, **k) or any(
                _ns(self, s, *a, **k) for s, t in MAP.items() if t == station)
        return _ns(self, station, *a, **k)
    Game.near_station = near_station
    _sa = Game.station_accepts

    def station_accepts(self, obj, r):
        if not is_easy(self):
            return _sa(self, obj, r)
        k = MAP.get(obj["kind"], obj["kind"])
        return r["station"] == k or (k == "workbench" and not r["station"]) or (k == "cooking_pot" and r["station"] == "campfire")
    Game.station_accepts = station_accepts

    # ---- canlılar: saldırganlar az
    _wt = AM._weights

    def _weights(self, biome, air):
        out = _wt(self, biome, air)
        if not is_easy(self.game):
            return out
        k = 0.3 if self.game.is_night() else 0.45
        return [(q, w * k if SPECS[q]["ai"] == "predator" else w) for q, w in out]
    AM._weights = _weights

    # ---- yasak eşya: yere düşen, sandıktaki ve dükkândaki
    _sd = World.spawn_drop

    def spawn_drop(self, slot, *a, **k):
        return _sd(self, swap(list(slot)) if easy(self) else slot, *a, **k)
    World.spawn_drop = spawn_drop
    _gv = Game.give

    def give(self, items, *a, **k):
        if is_easy(self) and any(i in forbidden()[0] for i in items):
            q = {}
            for i, n in items.items():
                i, n = swap([i, n])
                q[i] = q.get(i, 0) + n
            items = q
        return _gv(self, items, *a, **k)
    Game.give = give
    _up = Game.update

    def update(self, dt, *a, **k):
        r = _up(self, dt, *a, **k)
        if is_easy(self) and self.open_chest is not None:
            d = self.open_chest["data"]
            if not d.get("ez") and d.get("items"):
                d["items"] = [swap(s) for s in d["items"]]
                d["ez"] = 1
        return r
    Game.update = update
    from .. import npcs as N
    from .. import village_life as VL
    _rs = N.restock

    def restock(npc_d, day, village_level, rng):
        _rs(npc_d, day, village_level, rng)
        if _EASY["on"]:
            npc_d["stock"] = [s for s in npc_d.get("stock") or [] if s[0] not in forbidden()[0]]
    N.restock = restock
    if hasattr(VL, "restock"):
        VL.restock = restock

    # ---- ölüm: sayaç ve kısa ipucu
    _di = Game._die

    def _die(self):
        _di(self)
        if is_easy(self):
            self.options["deaths"] = int(self.options.get("deaths", 0) or 0) + 1
            self.death_tip = death_tip(self.death_cause)
    Game._die = _die
    _gi = Game.__init__

    def __init__(self, *a, **k):
        _EASY["on"] = (k.get("mode") or (a[1] if len(a) > 1 else "infinite")) == MODE
        _gi(self, *a, **k)
    Game.__init__ = __init__


_EASY = {"on": False}
_IDS = set()


def _base_ids():
    if not _IDS:
        from ..recipes import RECIPES
        _IDS.update(r["id"] for r in RECIPES)
    return _IDS
