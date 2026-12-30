"""1.0.0.4.3 yerden toplanan kaynaklar (kullanıcı 2026-12-30 04:17-04:23, resim 44 ve 44b onaylı).

13 kaynak, küçük ve büyük boy. 1.0.0.4.4 (kullanıcı 2026-12-30 "Yalnız kürekle" + "Kendi aletiyle"): elle toplanmaz; toprak,
kum, kar gibi yığınlar kürekle, buz ve yıldız tozu kazmayla, reçine, kök ve kovan baltayla. Alet elde ya da takılı olsun yeter. Küçüğü 1, büyüğü 3 oyun gününde
yeniden çıkar. Yalnız ilk kez gezilen bölümlerde çıkar (öteki 1.0.0.4.3 bitkileri gibi)."""

from ..items import ITEMS, tool_base

DAY = 1440.0
# kaynak: (ad, eşyalar, alet, aletle (küçük, büyük))
PILES = {
    "dirt": ("Toprak Yığını", ("dirt",), "shovel", (3, 8)),
    "sand": ("Kum Yığını", ("sand",), "shovel", (3, 8)),
    "snow": ("Kar Yığını", ("snow",), "shovel", (3, 8)),
    "ice": ("Buz Kütlesi", ("ice",), "pickaxe", (3, 8)),
    "mud": ("Çamur Yığını", ("mud",), "shovel", (3, 8)),
    "clay": ("Kil Yığını", ("clay",), "shovel", (3, 8)),
    "gravel": ("Çakıl Yığını", ("gravel",), "shovel", (3, 8)),
    "rust_dirt": ("Paslı Toprak Yığını", ("rust_dirt",), "shovel", (3, 8)),
    "resin": ("Reçine Topağı", ("resin",), "axe", (2, 5)),
    "shadow_dirt": ("Gölge Toprağı Yığını", ("shadow_dirt",), "shovel", (3, 8)),
    "stardust": ("Yıldız Tozu Yığını", ("stardust",), "pickaxe", (2, 5)),
    "root": ("Kök Yumağı", ("root",), "axe", (3, 8)),
    "wild_hive": ("Yabani Arı Kovanı", ("honey", "beeswax"), "axe", (1, 3)),
}
TOOL_TR = {"shovel": "kürek", "pickaxe": "kazma", "axe": "balta"}
BIG = 0.24                             # büyük boyun payı
KINDS = {}                             # nesne kimliği -> (kaynak, büyük mü)
for _k in PILES:
    KINDS["pile_" + _k] = (_k, False)
    KINDS["pile_%s_big" % _k] = (_k, True)
# yüzey: biyom -> [(kaynak, olasılık, zeminler)] ; zeminler ad olarak (biomes.py)
SURFACE = {
    "green_forest": [("dirt", 0.008, "GRASS FOREST")], "meadow": [("dirt", 0.007, "GRASS MEADOW"), ("wild_hive", 0.0016, "GRASS MEADOW")],
    "dense_forest": [("dirt", 0.007, "MOSS FOREST")], "autumn_forest": [("dirt", 0.007, "LEAVES GRASS")],
    "tropical_forest": [("sand", 0.02, "SAND"), ("dirt", 0.005, "JUNGLE GRASS")],
    "desert": [("sand", 0.012, "SAND DUNE")], "savanna": [("sand", 0.014, "SAND DRY"), ("dirt", 0.006, "GRASS")],
    "coral_shores": [("sand", 0.014, "SAND")], "red_canyon": [("rust_dirt", 0.011, "DRY ROCKY"), ("sand", 0.012, "SAND")],
    "snowy_forest": [("snow", 0.012, "SNOW")], "snowy_mountains": [("snow", 0.01, "SNOW"), ("ice", 0.008, "SNOW ICE CLIFF")],
    "tundra": [("snow", 0.012, "SNOW"), ("ice", 0.006, "SNOW ICE")],
    "swamp": [("mud", 0.018, "MUD"), ("clay", 0.01, "MUD")], "deep_mire": [("mud", 0.022, "MUD")],
    "rocky_mountains": [("gravel", 0.014, "ROCKY GRASS")], "waterfall_valley": [("gravel", 0.012, "ROCKY GRASS"), ("dirt", 0.006, "GRASS FOREST")],
    "blossom_valley": [("dirt", 0.006, "GRASS MEADOW"), ("wild_hive", 0.0018, "GRASS MEADOW")],
    "ancient_forest": [("root", 0.011, "MOSS FOREST"), ("dirt", 0.006, "MOSS FOREST")], "forgotten_ruins": [("dirt", 0.006, "GRASS")],
    "starfall_fields": [("stardust", 0.008, "GRASS MEADOW"), ("dirt", 0.005, "GRASS MEADOW")],
    # Toprak Yığını: toprak ya da çim zeminli bütün biyomlar (kullanıcı 2026-12-30 04:37)
    "mushroom_forest": [("dirt", 0.007, "MYCEL")], "luminous_forest": [("dirt", 0.006, "MYCEL MOSS")],
}
# maden: biyom -> [(kaynak, olasılık)] ; bütün yürünür zeminlerde
CAVE = {
    "clay_tunnels": [("clay", 0.02), ("dirt", 0.01)], "frozen_caverns": [("ice", 0.02)], "stalactite_forest": [("gravel", 0.016)],
    "rust_gallery": [("rust_dirt", 0.02)], "shadow_pits": [("shadow_dirt", 0.02)], "star_well": [("stardust", 0.015)],
    "root_cave": [("root", 0.018), ("dirt", 0.012)], "underground_garden": [("dirt", 0.014)], "bug_nests": [("dirt", 0.012)],
    "cave_1": [("dirt", 0.01)], "petrified_forest": [("root", 0.012)],
}
RESIN_TREES = ("pine_snow", "fir_snow", "small_pine")
RESIN_P, SHORE_P = 0.05, 0.03


def is_pile(kind):
    return kind in KINDS


def hint(kind):
    """HUD: neyle toplandığı."""
    n = PILES[KINDS[kind][0]]
    return "%s ile %s" % (TOOL_TR[n[2]].capitalize(), "kırılır" if KINDS[kind][0] == "ice" else "toplanır")


def need(kind):
    """Bu yığının istediği alet."""
    return PILES[KINDS[kind][0]][2]


def register():
    from .. import equipment as EQ, world as WD, creative as CR
    from .. import biomes as B
    from ..biomes import BIOMES
    from ..nature import NATURE
    from ..v1037.ecology import _cum
    if "pile_dirt" in NATURE:
        return
    if "mud" not in ITEMS:
        EQ._reg_item("mud", {"name": "Çamur", "cat": "resource", "stack": 50, "material": True, "value": 1,
                             "desc": "Bataklıktan ve göl kenarından. Çamur Tuğlası yapılır."})
    for k, (src, big) in KINDS.items():
        nm, items, tool, much = PILES[src]
        NATURE[k] = {"name": ("Büyük " if big else "") + nm, "type": "pile43", "hp": 6 if big else 2, "block": big,
                     "regrow": DAY * (3 if big else 1), "drops": {i: much[big] for i in items}}
        WD.OBJ_SPECS.setdefault(k, {"hp": NATURE[k]["hp"], "block": big})
        WD.REGROW.setdefault(k, NATURE[k]["regrow"])
    CR.NATURE_KINDS = tuple(CR.NATURE_KINDS) + tuple(KINDS)
    NATURE["bone_pile"]["drops"] = {"bone": 3}                # eskiden yanlışlıkla taş veriyordu
    for bid, rows in SURFACE.items():
        b = BIOMES[bid]
        f = {t: list(r) for t, r in (b.get("flora43") or b.get("flora13") or b["flora"]).items()}
        for src, p, tiles in rows:
            for tn in tiles.split():
                t = getattr(B, tn)
                f[t] = f.get(t, []) + [("pile_" + src, p * (1 - BIG)), ("pile_%s_big" % src, p * BIG)]
        b["flora43"] = f
        b["_flora_cum43"] = _cum(f)


def install(Game):
    register()
    from .. import biomes as B
    from ..world import World, hash2
    from ..underground import CaveLayer
    from ..nature import NATURE
    TILE = 32
    soft = {B.GRASS, B.FOREST, B.SAND, B.MEADOW, B.MOSS, B.LEAVES, B.JUNGLE, B.SNOW, B.MUD}
    _gen = World.gen_object_kind

    def sized(src, h):
        return "pile_" + src + ("_big" if h < BIG else "")

    def gen_object_kind(self, tx, ty, tile):
        k = _gen(self, tx, ty, tile)
        if k is not None or tile not in soft or getattr(self, "depth", 0) or getattr(self, "gen_version", 2) == 1 or \
                self.rev_at(tx, ty) < 15:
            return k
        s = self.s_obj
        if hash2(s + 4401, tx, ty) < RESIN_P * 6:                # çam, ladin ve köknar dibi
            for dx, dy in ((-1, 0), (1, 0), (0, 1)):
                t = self.tile_over.get((tx + dx, ty + dy))
                t = self.gen_tile(tx + dx, ty + dy) if t is None else t
                if t in soft and _gen(self, tx + dx, ty + dy, t) in RESIN_TREES and hash2(s + 4402, tx, ty) < RESIN_P * 3:
                    return sized("resin", hash2(s + 4403, tx, ty))
        if tile != B.SNOW and hash2(s + 4404, tx, ty) < SHORE_P:  # su kenarı: çamur ya da kil
            for dx, dy in ((-1, 0), (1, 0), (0, 1), (0, -1)):
                t = self.tile_over.get((tx + dx, ty + dy))
                t = self.gen_tile(tx + dx, ty + dy) if t is None else t
                if t in (B.WATER, B.MARSH):
                    if tile == B.SAND:
                        return None
                    return sized("clay" if hash2(s + 4405, tx // 24, ty // 24) < 0.5 else "mud", hash2(s + 4406, tx, ty))
        return k
    World.gen_object_kind = gen_object_kind
    _cg = CaveLayer.gen_object_kind
    walls = (B.CAVE_WALL, B.ANCIENT_WALL, B.SECRET_WALL, B.WATER, B.DEEP, B.LAVA, B.RUBBLE)

    def cave_kind(self, tx, ty, tile):
        k = _cg(self, tx, ty, tile)
        if k is None and tile not in walls and (tx >> 4, ty >> 4) not in getattr(self, "m43_old", ()):
            h = hash2(self.c_obj + 47, tx, ty)
            if h < 0.021:
                for src, p in CAVE.get(self.biome_at(tx, ty), ()):
                    if h < p:
                        return sized(src, hash2(self.c_obj + 48, tx, ty))
        return k
    CaveLayer.gen_object_kind = cave_kind

    # ------------------------------------------------------------ toplama
    _in = Game._interact_nature

    def _interact_nature(self, obj, spec, cx, cy):
        k = obj["kind"]
        if k not in KINDS:
            return _in(self, obj, spec, cx, cy)
        src, big = KINDS[k]
        nm, items, tool, much = PILES[src]
        hp = obj["hp"]
        it = self.selected_item()
        held = bool(it) and (tool_base(it) == "shovel" if tool == "shovel" else self._tool_power(tool)[1] is not None)
        if self.rules.get("creative") and not held:
            obj["hp"] = 0
        elif not held:
            self.msg("%s gerekli: %s yalnız %s ile toplanır." % (TOOL_TR[tool].capitalize(), nm, TOOL_TR[tool]), 1.8)
            self.player.action_cd = 0.5
            return None
        elif tool == "shovel":
            obj["hp"] -= 2 + ITEMS[it].get("tpow", 1)
            self.health.spend(1.0)
            self.add_xp(0.4)
            self._wear(self.hotbar_index)
        elif not self._hit_resource(obj, tool, False, ""):
            return None
        self.hit_fx[obj["id"]] = 0.15
        self.world.mark_changed(obj)
        self.player.action_cd = max(getattr(self.player, "action_cd", 0) or 0, 0.3)
        self.burst(cx, cy, COLOR[src], 4)
        self.sound("mine" if src == "ice" else "chop" if src == "root" else "gather" if src in ("resin", "wild_hive") else
                   "dig_sand" if src in ("sand", "snow", "stardust") else "dig_clay" if src in ("mud", "clay") else "dig_soil")
        if obj["hp"] > 0:
            return None
        n = much[big]
        got = self._roll({"type": "pile43", "drops": {i: n for i in items}})
        self.drop_items(got, cx, cy)
        self.world.remove_object(obj)
        self.world.schedule(self.play_time, spec["regrow"], obj["id"], "respawn")
        self.fx("dust", cx, cy, 1.2 if big else 0.8)
        return hp
    Game._interact_nature = _interact_nature

    _kn = Game._kit_need

    def _kit_need(self):                                      # takılı alet de olur (elde olması gerekmez)
        o = self.find_target_object() if self.player is not None else None
        if o is not None and o["kind"] in KINDS:
            return need(o["kind"])
        return _kn(self)
    Game._kit_need = _kit_need

    # ------------------------------------------------------------ Kömür Bloğu ateşte 4 kömür eder
    _cf = Game.campfire_action

    def campfire_action(self, obj, action):
        if action == "fuel" and self.inventory.count("coal") <= 0 and self.inventory.count("blk_coal") > 0:
            self.inventory.remove("blk_coal", 1)
            left = self.inventory.add("coal", 4)
            if left:
                self.world.spawn_drop(["coal", left], self.player.x, self.player.y, delay=0.4)
        return _cf(self, obj, action)
    Game.campfire_action = campfire_action


COLOR = {"dirt": (0.5, 0.33, 0.2), "sand": (0.9, 0.76, 0.48), "snow": (0.95, 0.97, 1.0), "ice": (0.7, 0.88, 0.97),
         "mud": (0.4, 0.32, 0.25), "clay": (0.78, 0.5, 0.38), "gravel": (0.6, 0.6, 0.62), "rust_dirt": (0.68, 0.36, 0.18),
         "resin": (0.95, 0.6, 0.2), "shadow_dirt": (0.36, 0.26, 0.52), "stardust": (0.8, 0.84, 1.0), "root": (0.48, 0.32, 0.2),
         "wild_hive": (0.95, 0.72, 0.26)}
