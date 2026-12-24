"""1.0.0.3.9 maden katı biyomları (kullanıcı onayı 2026-12-23 19:17 "Böyle olsun" ve 19:18 "Her kata 2").

Her maden katında 5 yeni biyom (3 + 2 ekstra). Bugünkü mantar, kristal ve buz mağaraları yerinde kalır; yeni
biyomlar katın sıradan bölgelerini (cave_N) bölgeler hâlinde paylaşır. Her biyomun kendi zemini, bitki ve
nesneleri, sıvısı ve (uygunsa) daha bol cevheri var. Yeni canlılar 1.0.0.4.4'te ("Sadece canlılar"); burada
katın bugünkü canlıları çıkar. Yeraltı Bahçesi ve Sessiz Göl saldırgansız (creatures.NO_AGGRO).
Eski kayıtta keşfedilmiş yerler değişmez (new_gen)."""

from ..world import fbm, hash2

# ---------------------------------------------------------------- yeni zemin karoları (47..)
(CLAY_FLOOR, COAL_FLOOR, SALT_FLOOR, RUST_FLOOR, SHADOW_FLOOR, STAR_FLOOR, OBSIDIAN_FLOOR, BONE_FLOOR,
 ROOT_FLOOR, MIST_FLOOR) = range(47, 57)
FLOOR_INFO = {
    CLAY_FLOOR: ("clay_floor", "Kil Zemin", 0.9), COAL_FLOOR: ("coal_floor", "Kömürlü Zemin", 1.0),
    SALT_FLOOR: ("salt_floor", "Tuz Zemin", 1.0), RUST_FLOOR: ("rust_floor", "Paslı Zemin", 1.0),
    SHADOW_FLOOR: ("shadow_floor", "Gölge Zemin", 1.0), STAR_FLOOR: ("star_floor", "Yıldız Tozu Zemin", 1.0),
    OBSIDIAN_FLOOR: ("obsidian_floor", "Obsidyen Zemin", 1.02), BONE_FLOOR: ("bone_floor", "Kemik Tozu Zemin", 1.0),
    ROOT_FLOOR: ("root_floor", "Köklü Toprak", 0.95), MIST_FLOOR: ("mist_floor", "Nemli Taş", 1.0),
}

# ---------------------------------------------------------------- yeni doğal nesneler (var olan eşyaları düşürür)
NEW_NATURE = {
    "cobweb": {"name": "Örümcek Ağı", "type": "pick", "hp": 1, "regrow": 900.0, "drops": {"fiber": 2}},
    "fossil_rock": {"name": "Fosilli Taş", "type": "rock", "hp": 5, "block": True, "drops": {"stone": 2}},
    "bone_pile": {"name": "Kemik Yığını", "type": "rock", "hp": 3, "drops": {"stone": 1}},
    "petrified_tree": {"name": "Taşlaşmış Ağaç", "type": "rock", "hp": 8, "block": True, "drops": {"stone": 3}},
    "salt_crystal": {"name": "Tuz Kristali", "type": "rock", "hp": 3, "block": True, "drops": {"stone": 1}},
    "star_shard_rock": {"name": "Yıldız Parçası", "type": "rock", "hp": 6, "block": True,
                        "drops": {"crystal_shard": 1}, "light": 40.0},
    "rust_scrap": {"name": "Paslı Hurda", "type": "rock", "hp": 4, "drops": {"iron_ore": 1}},
    "bug_mound": {"name": "Böcek Yuvası", "type": "rock", "hp": 4, "block": True, "drops": {"clay": 1}},
}


def _u(name, depth, theme, ground, flora, terrain, temp=12, danger=2, effects=None, liquid=None, ores=None):
    return {"name": name, "depth": depth, "theme": theme, "ground": ground, "flora": flora, "terrain": terrain,
            "temp": temp, "danger": danger, "effects": effects or {}, "liquid": liquid, "ores": ores or {}}


def _defs():
    from ..biomes import (DIRT_FLOOR, CAVE_FLOOR, DEEP_FLOOR, MOSS, CRYSTAL_FLOOR, BASALT, ASH, ANCIENT_FLOOR)
    return {
        # ---- 1. kat: Yüzey Altı
        "root_cave": _u("Kök Mağarası", 1, (120, 90, 52), [ROOT_FLOOR, DIRT_FLOOR],
                        {ROOT_FLOOR: [("cave_roots", 0.09), ("swamp_roots", 0.03), ("mushroom", 0.015)],
                         DIRT_FLOOR: [("cave_roots", 0.05), ("pebble", 0.02)]},
                        "Tavandan sarkan kalın kökler, nemli toprak", ores={"copper_ore": 1.5}),
        "seep_pools": _u("Sızıntı Havuzları", 1, (90, 120, 130), [CAVE_FLOOR, MIST_FLOOR],
                         {CAVE_FLOOR: [("moss_patch", 0.03), ("pebble", 0.02), ("stalagmite", 0.015)],
                          MIST_FLOOR: [("moss_patch", 0.04), ("lichen", 0.02), ("reeds", 0.01)]},
                         "Duvarlardan sızan sularla dolan küçük havuzlar", liquid=("water", 0.45)),
        "bug_nests": _u("Böcek Yuvaları", 1, (130, 100, 70), [DIRT_FLOOR, CLAY_FLOOR],
                        {DIRT_FLOOR: [("bug_mound", 0.05), ("cave_roots", 0.02), ("pebble", 0.02)],
                         CLAY_FLOOR: [("bug_mound", 0.04), ("clay_deposit", 0.015)]},
                        "Toprak tümsekleri ve böcek tünelleri"),
        "clay_tunnels": _u("Kil Tünelleri", 1, (170, 100, 70), [CLAY_FLOOR],
                           {CLAY_FLOOR: [("clay_deposit", 0.05), ("pebble", 0.02), ("cave_roots", 0.01)]},
                           "Kırmızımsı kil duvarlar ve yumuşak zemin", effects={"move": 0.95}),
        "underground_garden": _u("Yeraltı Bahçesi", 1, (90, 150, 80), [MOSS, ROOT_FLOOR],
                                 {MOSS: [("fern", 0.05), ("flower_blue", 0.02), ("flower_yellow", 0.015),
                                         ("glow_mushroom", 0.02), ("moss_patch", 0.02)],
                                  ROOT_FLOOR: [("fern", 0.03), ("cave_roots", 0.03), ("glow_mushroom", 0.015)]},
                                 "Yosun, çiçekler ve tavandan süzülen ışık", temp=16, danger=0),
        # ---- 2. kat: Sığ Madenler
        "coal_seams": _u("Kömür Damarları", 2, (50, 48, 48), [COAL_FLOOR, CAVE_FLOOR],
                         {COAL_FLOOR: [("coal_rock", 0.04), ("pebble", 0.02), ("mine_support", 0.004)],
                          CAVE_FLOOR: [("stalagmite", 0.02), ("pebble", 0.02)]},
                         "Kara kömür katmanları", ores={"coal": 4}),
        "stalactite_forest": _u("Sarkıt Ormanı", 2, (120, 118, 112), [CAVE_FLOOR],
                                {CAVE_FLOOR: [("stalagmite", 0.12), ("pebble", 0.02), ("lichen", 0.01)]},
                                "Sık sarkıt ve dikitlerle dolu salonlar"),
        "echo_canyon": _u("Yankı Kanyonu", 2, (105, 95, 90), [CAVE_FLOOR, MIST_FLOOR],
                          {CAVE_FLOOR: [("boulder", 0.03), ("pebble", 0.03), ("stalagmite", 0.015)],
                           MIST_FLOOR: [("boulder", 0.02), ("pebble", 0.03)]},
                          "Geniş, yüksek tavanlı kanyon salonları"),
        "salt_cave": _u("Tuz Mağarası", 2, (230, 210, 215), [SALT_FLOOR],
                        {SALT_FLOOR: [("salt_crystal", 0.05), ("pebble", 0.015)]},
                        "Beyaz ve pembe tuz kristalleri", effects={"thirst": 1.3}),
        "rust_gallery": _u("Paslı Galeri", 2, (150, 80, 50), [RUST_FLOOR, CAVE_FLOOR],
                           {RUST_FLOOR: [("rust_scrap", 0.04), ("mine_support", 0.01), ("supply_crate", 0.003)],
                            CAVE_FLOOR: [("rust_scrap", 0.015), ("pebble", 0.02)]},
                           "Eski maden araçları ve paslı demir", ores={"iron_ore": 2}),
        # ---- 3. kat: Derin Mağaralar
        "fossil_gallery": _u("Fosil Galerisi", 3, (190, 175, 140), [BONE_FLOOR, DEEP_FLOOR],
                             {BONE_FLOOR: [("fossil_rock", 0.05), ("bone_pile", 0.02)],
                              DEEP_FLOOR: [("fossil_rock", 0.02), ("pebble", 0.02)]},
                             "Duvarlarda eski canlıların fosilleri"),
        "underground_river": _u("Yeraltı Nehri", 3, (50, 100, 150), [MIST_FLOOR, DEEP_FLOOR],
                                {MIST_FLOOR: [("moss_patch", 0.03), ("reeds", 0.015), ("pebble", 0.02)],
                                 DEEP_FLOOR: [("pebble", 0.02), ("lichen", 0.01)]},
                                "Mağaraları kesen geniş bir nehir", liquid=("river", 0.075)),
        "spider_webs": _u("Örümcek Ağları", 3, (80, 80, 90), [DEEP_FLOOR],
                          {DEEP_FLOOR: [("cobweb", 0.09), ("bone_pile", 0.01), ("pebble", 0.01)]},
                          "Her yeri saran yapışkan ağlar", effects={"move": 0.9}, danger=3),
        "mist_corridor": _u("Sis Koridoru", 3, (140, 150, 160), [MIST_FLOOR],
                            {MIST_FLOOR: [("lichen", 0.03), ("pebble", 0.02), ("stalagmite", 0.015)]},
                            "Sisle dolu, görüşün azaldığı geçitler"),
        "silent_lake": _u("Sessiz Göl", 3, (40, 70, 110), [MIST_FLOOR, DEEP_FLOOR],
                          {MIST_FLOOR: [("stalagmite", 0.04), ("moss_patch", 0.02)],
                           DEEP_FLOOR: [("stalagmite", 0.03), ("glow_mushroom", 0.01)]},
                          "Durgun, derin bir yeraltı gölü", liquid=("lake", 0.54), danger=0),
        # ---- 4. kat: Kadim Yeraltı
        "magma_chambers": _u("Magma Odaları", 4, (170, 70, 40), [BASALT, ASH],
                             {BASALT: [("obsidian_rock", 0.02), ("heatstone_rock", 0.02), ("ember_bloom", 0.01)],
                              ASH: [("ash_pile", 0.03), ("volcanic_flower", 0.01)]},
                             "Lav havuzları ve sıcak bazalt", temp=38, danger=4, liquid=("lava", 0.44)),
        "shadow_pits": _u("Gölge Çukurları", 4, (50, 35, 70), [SHADOW_FLOOR],
                          {SHADOW_FLOOR: [("bone_pile", 0.015), ("obsidian_rock", 0.01), ("lichen", 0.01)]},
                          "Işığı yutan karanlık çukurlar", liquid=("shadow", 0.43), danger=4),
        "bone_yard": _u("Kemik Mezarlığı", 4, (200, 190, 160), [BONE_FLOOR, ANCIENT_FLOOR],
                        {BONE_FLOOR: [("bone_pile", 0.07), ("fossil_rock", 0.02), ("ruin_statue", 0.003)],
                         ANCIENT_FLOOR: [("bone_pile", 0.03), ("ancient_pillar", 0.01)]},
                        "Kemiklerle dolu eski bir mezarlık", danger=4),
        "acid_lakes": _u("Asit Gölleri", 4, (110, 160, 50), [MIST_FLOOR, DEEP_FLOOR],
                         {MIST_FLOOR: [("toxic_shroom", 0.03), ("poison_plant", 0.02)],
                          DEEP_FLOOR: [("toxic_shroom", 0.015), ("pebble", 0.02)]},
                         "Zehirli, yeşil sıvı gölleri", liquid=("poison", 0.45), danger=4),
        "petrified_forest": _u("Taşlaşmış Orman", 4, (130, 125, 115), [ANCIENT_FLOOR, DEEP_FLOOR],
                               {ANCIENT_FLOOR: [("petrified_tree", 0.07), ("fallen_log", 0.0), ("pebble", 0.02)],
                                DEEP_FLOOR: [("petrified_tree", 0.04), ("pebble", 0.02)]},
                               "Taşa dönmüş kadim ağaçlar"),
        # ---- 5. kat: Özel Derinlikler
        "star_well": _u("Yıldız Kuyusu", 5, (60, 60, 120), [STAR_FLOOR],
                        {STAR_FLOOR: [("star_shard_rock", 0.04), ("crystal_cluster", 0.015)]},
                        "Yıldız gibi parlayan taşlarla dolu kuyu", ores={"starstone": 3}, danger=4),
        "obsidian_keep": _u("Obsidyen Kalesi", 5, (40, 30, 55), [OBSIDIAN_FLOOR, ANCIENT_FLOOR],
                            {OBSIDIAN_FLOOR: [("obsidian_rock", 0.04), ("ancient_pillar", 0.015),
                                              ("ruin_statue", 0.004)],
                             ANCIENT_FLOOR: [("ancient_pillar", 0.02)]},
                            "Siyah camdan eski bir kale", ores={"obsidian": 2}, danger=5),
        "molten_core": _u("Erimiş Çekirdek", 5, (200, 80, 30), [BASALT],
                          {BASALT: [("heatstone_rock", 0.03), ("obsidian_rock", 0.02), ("ember_bloom", 0.01)]},
                          "Her yerde lav ırmakları", temp=46, danger=5, liquid=("lava", 0.5)),
        "diamond_cliffs": _u("Elmas Uçurumu", 5, (150, 200, 230), [CRYSTAL_FLOOR, DEEP_FLOOR],
                             {CRYSTAL_FLOOR: [("crystal_rock", 0.04), ("crystal_cluster", 0.02)],
                              DEEP_FLOOR: [("crystal_rock", 0.02), ("boulder", 0.02)]},
                             "Elmas damarlı dik kayalar", ores={"diamond": 3}, danger=5),
        "ancient_vent": _u("Kadim Volkan Ağzı", 5, (110, 60, 50), [ASH, BASALT],
                           {ASH: [("ash_pile", 0.04), ("volcanic_flower", 0.015)],
                            BASALT: [("heatstone_rock", 0.02), ("obsidian_rock", 0.015)]},
                           "Kül ve dumanla dolu eski bir volkan ağzı", temp=40, danger=5, liquid=("lava", 0.4)),
    }


LAYER_BIOMES = {}          # kat -> [biyom kimliği]
CELL = 84                  # bölge hücresi (karo)
NEW_SHARE = 0.72           # sıradan bölgenin bu kadarı yeni biyomlara gider


def register():
    if LAYER_BIOMES:
        return
    from .. import biomes as B
    from ..nature import NATURE
    from ..ores import ORES
    for t, (key, name, mv) in FLOOR_INFO.items():
        B.TILE_INFO[t] = (name, False, False, mv)
        B.LAND_WALK.add(t)
    from .. import world as W
    for k, v in NEW_NATURE.items():
        NATURE.setdefault(k, dict(v))
        W.OBJ_SPECS.setdefault(k, {"hp": v["hp"], "block": v.get("block", False)})
        if v.get("regrow"):
            W.REGROW.setdefault(k, v["regrow"])
        if v.get("light"):
            W.GLOW_KINDS.add(k)
    defs = _defs()
    for bid, d in defs.items():
        base = B.BIOMES["cave_%d" % d["depth"]]
        e = dict(B._UG, special=True, depth=d["depth"])
        e.update({"name": d["name"], "theme": d["theme"], "ground": d["ground"], "flora": d["flora"],
                  "terrain": d["terrain"], "climate": (0.5, 0.5, 0.5), "weight": 0.0, "rarity": "Yaygın",
                  "conditions": "Maden katı %d" % d["depth"], "resources": base.get("resources", []),
                  "fauna": list(base.get("fauna", [])), "temp": d["temp"], "danger": d["danger"],
                  "effects": d["effects"], "rare": [], "rewards": [], "v1039": d})
        for k_, v_ in (("night_temp", 0), ("weather", {"rain": 0.0}), ("water", "normal")):
            e.setdefault(k_, v_)
        cum = {}
        for tile, rows in e["flora"].items():
            acc, lst = 0.0, []
            for kind, p in rows:
                if p <= 0:
                    continue
                acc += p
                lst.append((acc, kind))
            cum[tile] = lst
        e["_flora_cum"] = cum
        B.BIOMES[bid] = e
        LAYER_BIOMES.setdefault(d["depth"], []).append(bid)
        for oid, w in d["ores"].items():
            if oid in ORES:
                ORES[oid].setdefault("special", {})[bid] = w


def region_biome(layer, tx, ty):
    """Bölge hücresinin (jitter'lı Voronoi) yeni biyomu ya da None (katın sıradan bölgesi kalır)."""
    lst = LAYER_BIOMES.get(layer.depth)
    if not lst:
        return None
    seed = layer.c_region + 3911 + 101 * layer.depth
    cx0, cy0 = tx // CELL, ty // CELL
    best = None
    for cx in (cx0 - 1, cx0, cx0 + 1):
        for cy in (cy0 - 1, cy0, cy0 + 1):
            px = (cx + 0.15 + 0.7 * hash2(seed, cx, cy)) * CELL
            py = (cy + 0.15 + 0.7 * hash2(seed + 1, cx, cy)) * CELL
            # kenarlar dalgalı olsun (düz çizgi değil)
            wob = (fbm(seed + 2, tx, ty, 23.0, 2) - 0.5) * CELL * 0.5
            dd = (tx - px) ** 2 + (ty - py) ** 2 + wob * abs(wob)
            if best is None or dd < best[0]:
                best = (dd, cx, cy)
    _, cx, cy = best
    h = hash2(seed + 7, cx, cy)
    if h >= NEW_SHARE:
        return None
    return lst[int(h / NEW_SHARE * len(lst)) % len(lst)]


def install(Layer):
    """Layer: underground.CaveLayer (biome_at, gen_tile sarılır)."""
    if getattr(Layer, "_v1039_cb", False):
        return
    Layer._v1039_cb = True
    register()
    from .. import biomes as B
    _ba = Layer.biome_at
    _gt = Layer.gen_tile

    def biome_at(self, tx, ty):
        b = _ba(self, tx, ty)
        if b == "cave_%d" % self.depth and self.new_gen(tx, ty):
            nb = region_biome(self, tx, ty)
            if nb:
                return nb
        return b
    Layer.biome_at = biome_at

    floors = {B.CAVE_FLOOR, B.DIRT_FLOOR, B.DEEP_FLOOR}       # ANCIENT_FLOOR: gizli oda ve eski yapılar olduğu gibi kalır

    def gen_tile(self, tx, ty):
        t = _gt(self, tx, ty)
        if t not in floors and t not in (B.WATER, B.DEEP, B.LAVA):
            return t
        b = self.biome_at(tx, ty)
        e = B.BIOMES.get(b)
        d = e.get("v1039") if e else None
        if not d:
            return t
        lq = d.get("liquid")
        if t in (B.WATER, B.DEEP, B.LAVA):
            if lq and lq[0] in ("lava", "poison", "shadow") and t != B.LAVA:
                return {"lava": B.LAVA, "poison": B.POISON, "shadow": B.SHADOW_POOL}[lq[0]]
            return t                     # bugünkü göller ve lav havuzları kalır
        if lq:
            kind, th = lq
            room = fbm(self.c_room, tx, ty, 34.0 + 6 * self.depth, 3) > 0.63 - 0.015 * self.depth
            if kind == "river":
                rv = abs(fbm(self.c_water + 91, tx, ty, 70.0, 2) - 0.5)
                if rv < th:
                    return B.DEEP if rv < th * 0.45 else B.WATER
            elif room:
                v = fbm(self.c_water + 17, tx, ty, 18.0, 2)
                if kind == "lake":
                    if v < th:
                        return B.DEEP if v < th - 0.1 else B.WATER
                elif v < th:
                    return {"water": B.WATER, "lava": B.LAVA, "poison": B.POISON,
                            "shadow": B.SHADOW_POOL}[kind]
        g = d["ground"]
        if len(g) == 1:
            return g[0]
        return g[0] if fbm(self.c_room + 41, tx, ty, 14.0, 2) > 0.42 else g[1]
    Layer.gen_tile = gen_tile


def install_game(Game):
    """Sis Koridoru: yüzeydeki Yoğun Sis bölgesinin kuralları (görüş daralır, canlılar geç fark eder)."""
    if getattr(Game, "_v1039_cbg", False) or not hasattr(Game, "zone39"):
        return
    Game._v1039_cbg = True
    _z = Game.zone39

    def zone39(self):
        z = _z(self)
        if z is None and getattr(self, "depth", 0):
            p = self.player
            from ..config import TILE
            if self.world.biome_at(int(p.x // TILE), int(p.y // TILE)) == "mist_corridor":
                return "fog"
        return z
    Game.zone39 = zone39
