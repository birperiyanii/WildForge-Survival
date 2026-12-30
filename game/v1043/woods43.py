"""1.0.0.4.3 odunlar, ağaçlar ve fidanlar (veri: woods_data.py; kullanıcı kararları 2026-12-28 00:18-01:06).

* 44 odun: yeni tür de "Odun" grubundadır, sal/tekne/bütün yapı parçaları o odundan yapılır.
* 8 yeni ağaç yalnız ilk kez gezilen bölümlerde çıkar (biyom revizyonu 15); eski bölümler aynı kalır.
* Her ağaç kesilince fidanını bırakabilir; fidan toprağa dikilir, ağacın kendi yenilenme süresinde büyür.
* 6 mobilya 44 odundan, Marangoz Tezgâhı'nda; her odun ayrı ürün, etkisi Meşe olanla aynı."""

from ..items import ITEMS
from .blocks_data import STONES31
from .woods_data import NEW_WOODS, NEW_TREES, SAPLINGS, FURNITURE, OWN_WOOD

SAP_CHANCE = 0.35                      # kesilen ağacın fidan bırakma olasılığı (Fidancı büyüsü artırır)
MID_AT = 0.5                           # sürenin yarısında fidan orta boy ağaç olur (kullanıcı 2026-12-29 23:31)
SAP_TREE = {iid: k for k, (iid, _n) in SAPLINGS.items()}
STONES = {                             # taş kayası: (eşya, ad, vuruş, {biyom: oran})
    "granite_rock": ("granite", "Granit Kaya", 9, {"rocky_mountains": 0.02, "red_canyon": 0.022}),
    "diorite_rock": ("diorite", "Diorit Kaya", 9, {"snowy_mountains": 0.022, "tundra": 0.014}),
    "andesite_rock": ("andesite", "Andezit Kaya", 10, {"volcanic": 0.022, "ashlands": 0.02}),
}
CAVE_STONE = {1: ["granite_rock"], 2: ["granite_rock"], 3: ["diorite_rock"], 4: ["andesite_rock"], 5: ["andesite_rock"]}
# 31 gerçek kaya: her biri iki yüzey biyomunda ve kendi maden katında; aynı yerde aynı taş kümelenir
STONES.update({k + "_rock": (k, v[0] + (" Kaya" if not v[0].endswith("taşı") else " Kayası"), int(4 + v[2] * 2.2), {b: 0.014 * n for b, n in v[5].items()})
               for k, v in STONES31.items()})
for _k, _v in STONES31.items():
    for _d in _v[6]:
        CAVE_STONE[_d].append(_k + "_rock")
STATION = "carpenter"
GLOW_TREES = ("moon_tree", "glow_shroom")


def fur_id(base, wood):
    return base if wood == "wood" else "%s__%s" % (base, wood)


def fur_split(iid):
    """'table__pine_wood' -> ('table', 'pine_wood'); mobilya değilse None."""
    b, _s, w = iid.partition("__")
    return (b, w or "wood") if b in FURNITURE else None


def register():
    from .. import equipment as EQ, woods as W, world as WD
    from ..biomes import BIOMES, SAND, MUD, MARSH, GRASS, FOREST, ROCKY, MOSS, MYCEL, ASH, BASALT, MEADOW, SNOW, DRY, CLIFF
    from ..nature import NATURE
    from ..v1039 import blocks as B
    from ..recipes import RECIPES, RECIPE_BY_ID
    if "cherry_wood" in ITEMS:
        return
    for w, (short, name, desc, price, pal) in NEW_WOODS.items():
        B.WOOD_PAL[w] = (short, pal)
        if w not in ITEMS:
            EQ._reg_item(w, {"name": name, "cat": "resource", "stack": 50, "material": True, "price": price, "value": price,
                             "wood": True, "desc": desc + " Tariflerde Odun yerine kullanılabilir."})
        ITEMS[w]["wood"] = True
        if w not in W.WOOD_GROUP:
            W.WOOD_GROUP.append(w)
        for base in B.BOAT_KINDS:
            iid = B.variant_id(base, w)
            if iid not in ITEMS:
                d = dict(ITEMS[base], name=B.BOAT_NAME[base] % short, boat_wood=w, place=base)
                EQ._reg_item(iid, d)
                needs = {w: B.BOAT_WOOD[base]}
                needs.update(B.BOAT_NEEDS[base])
                EQ._reg_recipe("v39_%s_%s" % (base, w), iid, needs, "workbench", 3.0)
    ITEMS["wood"]["group"] = list(W.WOOD_GROUP)
    # mobilyalar
    for base, fmt in FURNITURE.items():
        r = RECIPE_BY_ID.get(base)
        for w, (short, _p) in B.WOOD_PAL.items():
            if w == "wood":
                continue
            iid = fur_id(base, w)
            EQ._reg_item(iid, dict(ITEMS[base], name=fmt % short, fur=base, fur_wood=w))
            if r is not None:
                needs = {w if k == "wood" else k: v for k, v in r["needs"].items()}
                EQ._reg_recipe(iid, iid, needs, r["station"], r["time"], r.get("n", 1))
    # ağaçlar ve taş kayaları
    for k, (name, hp, regrow, drops, _b) in NEW_TREES.items():
        NATURE[k] = {"name": name, "type": "tree", "hp": hp, "block": True, "regrow": regrow, "drops": dict(drops)}
        W.TREE_WOOD[k] = next(iter(drops))
    # muz dışında her ağaç kendi odununu verir (kullanıcı 2026-12-29 23:19); öteki düşenler (palamut, mantar...) kalır
    for k, (w, n) in OWN_WOOD.items():
        W.TREE_WOOD[k] = w
        if k in NATURE:
            NATURE[k]["drops"] = dict({w: n}, **{i: c for i, c in NATURE[k]["drops"].items() if i != "wood" and not ITEMS[i].get("wood")})
    ITEMS["wood"]["desc"] = "Meşe ağacının odunu. Tariflerde her odun türü kullanılabilir."
    NATURE["cherry_tree"]["bonus"] = {"cherry": (0.5, 2)}
    for k in GLOW_TREES:
        NATURE[k]["light"] = 80
        WD.GLOW_KINDS.add(k)
    for k, (iid, name, hp, _b) in STONES.items():
        NATURE[k] = {"name": name, "type": "rock", "hp": hp, "block": True, "drops": {iid: 3}}
    for k in list(NEW_TREES) + list(STONES):
        n = NATURE[k]
        WD.OBJ_SPECS.setdefault(k, {"hp": n["hp"], "block": True})
        if n.get("regrow"):
            WD.REGROW.setdefault(k, n["regrow"])
        if n["type"] == "tree":
            WD.TREE_KINDS.add(k)
    # biyom tablosu (revizyon 15): ağaç o biyomun ağaç çıkan zeminlerine eklenir
    soil = {GRASS, FOREST, MOSS, MYCEL, MEADOW, SNOW, ASH, BASALT, MUD, DRY, SAND}
    from ..v1037.ecology import _cum
    add = {}
    for k, (_n, _h, _r, _d, bs) in NEW_TREES.items():
        for bid, p in bs.items():
            # 1.0.0.4.4 (kullanıcı): mangrov yalnız bataklıklarda; Mercan Kıyıları'ndaki yerini palmiye alır (öteki nesneler kaymasın)
            kk = "palm" if k == "mangrove_tree" and bid not in ("swamp", "deep_mire") else k
            add.setdefault(bid, []).append((kk, p, soil | ({ROCKY} if k == "sequoia" else set())))
    for k, (_i, _n, _h, bs) in STONES.items():
        for bid, p in bs.items():
            add.setdefault(bid, []).append((k, p, {ROCKY, SNOW, DRY, BASALT, ASH, CLIFF, SAND, MYCEL}))
    for bid, rows in add.items():
        b = BIOMES[bid]
        f = {t: list(r) for t, r in (b.get("flora13") or b["flora"]).items()}
        for k, p, tiles in rows:
            for t in f:
                if t in tiles and t != MARSH:
                    f[t] = f[t] + [(k, p)]
        b["flora43"] = f
        b["_flora_cum43"] = _cum(f)
    # fidanlar
    for k, (iid, name) in SAPLINGS.items():
        if k != "tree" and k not in NATURE:
            continue
        spore = "Spor" in name
        EQ._reg_item(iid, {"name": name, "cat": "placeable", "sub": "seed", "stack": 30, "place": iid, "value": 4,
                           "desc": "%s Toprağa dik, zamanla %s olur." % (
                               "Dev mantarın sporu." if spore else "Ağaç kesince düşer.",
                               "dev mantar" if spore else "ağaç")})
        WD.OBJ_SPECS[iid] = {"hp": 1, "block": False}


def grow_time(kind):
    from ..world import REGROW
    return float(REGROW.get(kind, 600.0))


def soil_ok(world, tx, ty):
    from ..biomes import SAND, MUD, GRASS, FOREST, ROCKY, MOSS, MYCEL, ASH, BASALT, MEADOW, SNOW, DRY, LEAVES, JUNGLE, DUNE, \
        DIRT_FLOOR
    return world.tile_at(tx, ty) in (SAND, MUD, GRASS, FOREST, ROCKY, MOSS, MYCEL, ASH, BASALT, MEADOW, SNOW, DRY, LEAVES,
                                     JUNGLE, DUNE, DIRT_FLOOR) and (tx, ty) not in world.floors


def install(Game):
    register()
    from ..world import World
    from ..underground import CaveLayer
    from ..nature import NATURE
    _can = World.can_place

    def can_place(self, kind, tx, ty):
        if kind in SAP_TREE and not soil_ok(self, tx, ty):
            return False
        return _can(self, kind, tx, ty)
    World.can_place = can_place
    _place = World.place

    def place(self, kind, tx, ty, rot=0, side=None):
        o = _place(self, kind, tx, ty, rot, side) if side is not None else _place(self, kind, tx, ty, rot)
        if kind in SAP_TREE:
            t = getattr(self, "_now43", 0.0)
            o["data"]["t0"] = round(t, 1)
            self.schedule(t, grow_time(SAP_TREE[kind]), o["id"], "sap43")
            self.schedule(t, grow_time(SAP_TREE[kind]) * MID_AT, o["id"], "mid43")
        return o
    World.place = place
    _upd = World.update_regrowth

    def update_regrowth(self, now, occupied):
        self._now43 = now
        due = [e for e in self.regrow if e[2] == "sap43" and e[0] <= now]
        grown = []
        for e in [e for e in self.regrow if e[2] == "mid43" and e[0] <= now]:
            self.regrow.remove(e)
            o = self.objects.get(e[1])
            if o is None or o["kind"] not in SAP_TREE:
                continue
            if occupied(o["tx"], o["ty"]):                    # üstünde duran varken gövde oluşmaz
                self.regrow.append([now + 5.0, e[1], "mid43"])
                continue
            o["data"]["mid"] = 1
            self.mark_changed(o)
        if due:
            self.regrow = [e for e in self.regrow if e not in due]
            for e in due:
                o = self.objects.get(e[1])
                if o is None or o["kind"] not in SAP_TREE:
                    continue
                if occupied(o["tx"], o["ty"]) or (o["tx"], o["ty"]) in self.floors:
                    self.regrow.append([now + 20.0, e[1], "sap43"])
                    continue
                o["data"] = {}
                self.change_kind(o, SAP_TREE[o["kind"]])
                if o["kind"] in GLOW_TREES:
                    self.glows.add(o["id"])
                grown.append(o)
        return grown + (_upd(self, now, occupied) or [])
    World.update_regrowth = update_regrowth
    _blk = World.obj_blocks

    def obj_blocks(self, obj):
        if obj["kind"] in SAP_TREE:
            return bool((obj.get("data") or {}).get("mid"))       # orta boy ağacın gövdesi yolu kapatır
        return _blk(self, obj)
    World.obj_blocks = obj_blocks
    # mobilya eşyası kendi odunuyla kurulur
    _ps = Game.place_selected

    def place_selected(self):
        it = self.selected_item()
        w = ITEMS.get(it or "", {}).get("fur_wood")
        prev = self.placement_preview() if w else None
        r = _ps(self)
        if r and w and prev:
            o = self.world.obj_at(prev[1], prev[2])
            if o is not None and o["kind"] == ITEMS[it]["fur"]:
                o["data"]["wood"] = w
                self.world.mark_changed(o)
        return r
    Game.place_selected = place_selected
    # yeni gezilen maden bölümlerinde katın yapı taşı
    _cg = CaveLayer.gen_object_kind

    def gen_object_kind(self, tx, ty, tile):
        k = _cg(self, tx, ty, tile)
        if k is None and (tx >> 4, ty >> 4) not in getattr(self, "m43_old", ()):
            from ..biomes import CAVE_WALL, ANCIENT_WALL, SECRET_WALL, WATER, DEEP, LAVA, RUBBLE
            if tile not in (CAVE_WALL, ANCIENT_WALL, SECRET_WALL, WATER, DEEP, LAVA, RUBBLE):
                from ..world import hash2
                if hash2(self.c_obj + 43, tx, ty) < 0.009:
                    ls = CAVE_STONE[max(1, min(5, self.depth))]
                    return ls[int(hash2(self.c_obj + 44, tx // 12, ty // 12) * len(ls)) % len(ls)]
        return k
    CaveLayer.gen_object_kind = gen_object_kind
    # kesilen ağaç fidan bırakır
    _io = Game._interact_object

    def _interact_object(self, obj):
        k = obj["kind"]
        if k in SAP_TREE:
            left = next((e[0] for e in self.world.regrow if e[1] == obj["id"] and e[2] == "sap43"), None)
            if self._try_demolish_sap(obj):
                return None
            self.msg("%s: %s" % (ITEMS[k]["name"], "büyümesine %d dakika var." % max(1, round((left - self.play_time) / 60.0))
                                 if left else "büyüyor."), 2.0)
            return None
        tree = k == "tree" or (NATURE.get(k) or {}).get("type") == "tree"
        r = _io(self, obj)
        if tree and obj["kind"] == "stump" and k in SAPLINGS and obj["hp"] > 0:
            ch = SAP_CHANCE
            ch += self.ench_held("sapling_care")
            if self.rng.random() < ch:
                self.drop_items({SAPLINGS[k][0]: 1}, (obj["tx"] + 0.5) * 32, (obj["ty"] + 0.5) * 32)
        return r
    Game._interact_object = _interact_object

    def _try_demolish_sap(self, obj):
        """Balta ya da kürekle fidan sökülür ve geri alınır."""
        from ..items import tool_base
        if tool_base(self.selected_item()) not in ("axe", "shovel"):
            return False
        self.world.remove_object(obj)
        self._give_or_drop({obj["kind"]: 1}, self.player.x, self.player.y)
        self.sound("pickup")
        return True
    Game._try_demolish_sap = _try_demolish_sap
