"""1.0.0.4.1 canlı ve tepkisel madenler + zehirli mineraller (kullanıcı: "Bazı özel cevherler çevresindeki koşullara
tepki verebilir. Isıyla parlayan, suyla etkinleşen veya yakınındaki enerji kaynaklarıyla güçlenen mineral türleri
bulunabilir." · onay: "Böyle olsun").

* Köz Cevheri: lav, ateş, fırın ya da sıcak bölge yanında parlar ve 3 kat kristal verir.
* Damla Cevheri: suyun yanında ya da üstüne su dökülünce canlanır (60 sn) ve 3 kat verir.
* Kıvılcım Cevheri: yakınındaki her enerji kaynağı bir kat ekler, en çok 4 kat verir.
* Zehir Cevheri: çevresine sürekli zehirli gaz yayar. Gaz Maskesi korur; cevher kırılınca gaz kalkar.
* Durumu Host hesaplar ve nesnenin verisine yazar (data["on"]); misafirler chunk eşitlemesiyle aynısını görür.
* Yalnız yeni üretilen bölümlerde çıkar: eski kayıtta keşfedilmiş yerler değişmez. Saf Python."""

import math

from ..config import TILE
from ..items import ITEMS
from ..world import derive_seed, hash2

# tür: ad, kristal, kazma seviyesi, vuruş, katlar (ağırlık), sönükken ışık
KINDS = {
    "living_heat": {"name": "Köz Cevheri", "out": "heat_crystal", "tier": 2, "hp": 14, "light": 34.0,
                    "depths": {2: 1.0, 3: 1.4, 4: 1.6, 5: 1.2}, "col": (1.0, 0.6, 0.2),
                    "info": "Isının yanında parlar ve 3 kat kristal verir."},
    "living_water": {"name": "Damla Cevheri", "out": "water_crystal", "tier": 1, "hp": 12, "light": 34.0,
                     "depths": {1: 1.6, 2: 1.4, 3: 1.4, 4: 0.8}, "col": (0.35, 0.7, 1.0),
                     "info": "Suyun yanında ya da üstüne su dökünce canlanır ve 3 kat kristal verir."},
    "living_energy": {"name": "Kıvılcım Cevheri", "out": "spark_crystal", "tier": 3, "hp": 18, "light": 40.0,
                      "depths": {3: 0.9, 4: 1.1, 5: 1.6}, "col": (1.0, 0.9, 0.35),
                      "info": "Yakınındaki her enerji kaynağıyla güçlenir, en çok 4 kat kristal verir."},
    "toxic_ore": {"name": "Zehir Cevheri", "out": "toxic_crystal", "tier": 2, "hp": 14, "light": 46.0,
                  "depths": {2: 0.8, 3: 1.0, 4: 1.3, 5: 1.2}, "col": (0.55, 0.9, 0.25),
                  "info": "Çevresine zehirli gaz yayar. Gaz Maskesi tak ya da çabuk kır."},
}
REACT = ("living_heat", "living_water", "living_energy")
CELL = 16
CHANCE = 0.24                       # 16×16 karoluk hücrede bir küme olasılığı
HEAT_R, WATER_R, ENERGY_R = 3, 2, 5
WET_T = 60.0
GAS = "toxic_gas"
GAS_R = 2.7                         # karo
GAS_DMG = 2.0                       # saniyede
REGROW = 5400.0
WATER_ITEMS = {"bowl_water": "wooden_bowl", "boiled_water": "wooden_bowl", "bucket_water": "bucket"}
ENERGY_KINDS = {"crystal_cluster", "star_shard_rock", "ore_crystal_ore", "crystal_ore_rock", "meteor_core"}
ITEMS_NEW = {
    "heat_crystal": ("Köz Kristali", "Kömürden çok daha uzun yanan yakıt: kamp ateşinde ve araçlarda kullanılır.", 14),
    "water_crystal": ("Damla Kristali", "Simya Masası'nda Serinlik İksiri yapımında kullanılır.", 12),
    "spark_crystal": ("Kıvılcım Kristali", "Işınlanma İstasyonu'nun enerjisini doldurur.", 20),
    "toxic_crystal": ("Zehir Kristali", "Silah Tezgâhı'nda Zehirli Ok yapımında kullanılır.", 14),
}
HEAT_FUEL = 60.0                    # araçta saniye (kömür 20)
HEAT_FIRE = 4                       # kamp ateşinde odunun katı (kömür 2)


def register():
    from ..nature import NATURE
    from .. import world as W
    from .. import v1036_fluids as F
    from ..equipment import _reg_item, _reg_recipe
    from ..v1037 import liquids37 as LQ
    from ..v1040 import teleport as TP
    if "living_heat" in NATURE:
        return
    for k, d in KINDS.items():
        NATURE[k] = {"name": d["name"], "type": "living", "hp": d["hp"], "block": True, "light": d["light"],
                     "drops": {d["out"]: 1}, "info": d["info"]}
        W.OBJ_SPECS[k] = {"hp": d["hp"], "block": True}
        W.GLOW_KINDS.add(k)
    for iid, (nm, desc, val) in ITEMS_NEW.items():
        _reg_item(iid, {"name": nm, "cat": "resource", "stack": 30, "material": True, "living": True, "rarity": 1,
                        "value": val, "desc": desc})
    _reg_recipe("cooling_water_crystal", "cooling_potion", {"water_crystal": 2, "wooden_bowl": 1}, "alchemy", 4.0)
    _reg_recipe("poison_arrow_crystal", "poison_arrow", {"toxic_crystal": 1, "wood": 1, "stone": 1}, "weapon_bench",
                2.5, n=8)
    F.GASES[GAS] = {"name": "Zehirli maden gazı", "color": (0.52, 0.86, 0.22),
                    "text": "canın azalıyor, Gaz Maskesi tak ya da uzaklaş"}
    LQ.HARMFUL.add(GAS)
    TP.FUEL["spark_crystal"] = 40
    from ..entities import SOFT_FLASH_CAUSES
    from .. import entities as E
    E.SOFT_FLASH_CAUSES = frozenset(SOFT_FLASH_CAUSES) | {"Zehirli maden", "Sıcak bölge"}


# ---------------------------------------------------------------------- dünya üretimi
def _seed(layer):
    s = layer.__dict__.get("_l41s")
    if s is None:
        s = layer.__dict__["_l41s"] = derive_seed(layer.seed, "cave%d-living41" % layer.depth)
    return s


def _pick(layer, h):
    row = [(k, d["depths"].get(layer.depth, 0.0)) for k, d in KINDS.items()]
    h *= sum(w for _, w in row)
    for k, w in row:
        h -= w
        if w and h <= 0:
            return k
    return next((k for k, w in row if w), None)


def cluster(layer, cx, cy, gen):
    """Hücredeki küme: {(tx, ty): tür}. gen(tx, ty) → (karo, var olan nesne türü)."""
    cache = layer.__dict__.setdefault("_l41", {})
    key = (cx, cy)
    m = cache.get(key)
    if m is not None:
        return m
    if len(cache) > 4000:
        cache.clear()
    m = cache[key] = {}
    s = _seed(layer)
    if hash2(s, cx, cy) >= CHANCE:
        return m
    from ..biomes import TILE_INFO, LAVA, WATER, DEEP, GAS_FLOOR, CRACKED
    kind = _pick(layer, hash2(s + 1, cx, cy))
    if kind is None:
        return m

    def free(x, y):
        t, o = gen(x, y)
        i = TILE_INFO.get(t)
        return o is None and i is not None and not i[1] and not i[2] and t not in (GAS_FLOOR, CRACKED)
    want = {"living_heat": (LAVA,), "living_water": (WATER, DEEP)}.get(kind, ())
    best = None
    for n in range(7):
        x = cx * CELL + int(hash2(s + 10 + n, cx, cy) * CELL)
        y = cy * CELL + int(hash2(s + 30 + n, cx, cy) * CELL)
        if not free(x, y):
            continue
        near = bool(want) and any(layer.gen_tile(x + i, y + j) in want for i, j in
                                  ((2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (-1, 1), (1, -1), (-1, -1)))
        if best is None or near:
            best = (x, y)
        if near or not want:
            break
    if best is None:
        return m
    m[best] = kind
    extra = 0 if kind == "toxic_ore" else int(hash2(s + 50, cx, cy) * 3)
    for i, j in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        if extra <= 0:
            break
        c = (best[0] + i, best[1] + j)
        if hash2(s + 51, c[0], c[1]) < 0.6 and c[0] // CELL == cx and c[1] // CELL == cy and free(*c):
            m[c] = kind
            extra -= 1
    return m


def _install_gen():
    from .. import underground as U
    L = U.CaveLayer
    if getattr(L, "_m41", False):
        return
    L._m41 = True
    _init, _save, _go = L.__init__, L.to_save, L.gen_object_kind

    def __init__(self, seed, depth, surface=None, saved=None):
        old = ()
        if saved:                                          # eski kayıt: keşfedilmiş bölümler olduğu gibi kalır
            old = saved["m41_old"] if "m41_old" in saved else saved.get("explored", [])
        self.m41_old = {tuple(c) for c in old}
        _init(self, seed, depth, surface, saved)

    def to_save(self):
        d = _save(self)
        d["m41_old"] = sorted(list(c) for c in self.m41_old)
        return d

    def gen_object_kind(self, tx, ty, tile):
        k = _go(self, tx, ty, tile)
        if k is not None or (tx >> 4, ty >> 4) in self.m41_old:
            return k
        if self.mine_at(tx, ty) or self._secret_room(tx, ty)[0] is not None:
            return None

        def gen(x, y):
            t = self.gen_tile(x, y)
            if self.mine_at(x, y) or self._secret_room(x, y)[0] is not None:
                return t, "x"
            return t, _go(self, x, y, t)
        return cluster(self, tx // CELL, ty // CELL, gen).get((tx, ty))
    L.__init__, L.to_save, L.gen_object_kind = __init__, to_save, gen_object_kind


# ---------------------------------------------------------------------- gaz
def _install_gas():
    from .. import v1036_fluids as F
    orig = F.gas_zones
    if getattr(orig, "_v1041", False):
        return

    def gas_zones(world, x0, y0, x1, y1):
        out = orig(world, x0, y0, x1, y1)
        if getattr(world, "depth", 0) >= 2 or world.__dict__.get("_tox41"):
            r = GAS_R * TILE
            for oid in world.glows:
                o = world.objects.get(oid)
                if o is None or o["kind"] != "toxic_ore":
                    continue
                x, y = (o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE
                if x0 - r < x < x1 + r and y0 - r < y < y1 + r:
                    out.append((x, y, r, GAS))
        return out
    gas_zones._v1037 = gas_zones._v1041 = True
    F.gas_zones = gas_zones


def level(obj):
    """Çizim ve ışık için durum: 0 sönük, 1–3 etkin."""
    return int((obj.get("data") or {}).get("on", 0) or 0)


def mult(kind, lv):
    """Kristal katı."""
    if kind == "living_energy":
        return 1 + min(3, max(0, lv))
    return 3 if lv else 1


# ---------------------------------------------------------------------- oyun
def install(Game):
    from ..biomes import LAVA, WATER, DEEP, ENERGY_POOL, MARSH
    from ..v1039.physics import HEAT_OBJS
    register()
    _install_gen()
    _install_gas()

    def _around(w, tx, ty, r):
        for y in range(ty - r, ty + r + 1):
            for x in range(tx - r, tx + r + 1):
                if math.hypot(x - tx, y - ty) <= r + 0.3:
                    yield x, y

    def living_state(self, obj):
        """Cevherin şu anki durumu, çevresinden hesaplanır."""
        k, w = obj["kind"], self.world
        tx, ty = obj["tx"], obj["ty"]
        if k == "living_heat":
            hot = getattr(self, "hot_at41", None)
            if hot is not None and hot((tx + 0.5) * TILE, (ty + 0.5) * TILE) > 0.05:
                return 1
            burning = set(w.__dict__.get("fires", {}).get("burn", ())) | \
                set(w.__dict__.get("phy39", {}).get("sburn", ()))
            for x, y in _around(w, tx, ty, HEAT_R):
                if w.tile_at(x, y) == LAVA:
                    return 1
                o = w.obj_at(x, y)
                if o is not None and (o["id"] in burning or o["kind"] in HEAT_OBJS or
                                      (o["kind"] == "campfire" and o.get("state") == "lit")):
                    return 1
            return 0
        if k == "living_water":
            if obj["data"].get("wet", 0) > self.play_time:
                return 1
            return 1 if any(w.tile_at(x, y) in (WATER, DEEP, MARSH) for x, y in _around(w, tx, ty, WATER_R)) else 0
        if k == "living_energy":
            n = 0
            pool = False
            seen = set()
            for x, y in _around(w, tx, ty, ENERGY_R):
                if not pool and w.tile_at(x, y) == ENERGY_POOL:
                    pool = True                            # bir gölet tek kaynak sayılır
                    n += 1
                o = w.obj_at(x, y)
                if o is None or o["id"] in seen:
                    continue
                seen.add(o["id"])
                if o["kind"] in ENERGY_KINDS or (o["kind"] == "tp_station" and (o.get("data") or {}).get("e", 0) > 0):
                    n += 1
            return min(3, n)
        return 0
    Game.living_state = living_state

    def living_refresh(self, obj, quiet=False):
        """Durumu tazeler; değişirse ekranda ve seste belli olur."""
        lv = self.living_state(obj)
        old = level(obj)
        if lv != old:
            obj["data"]["on"] = lv
            if lv > old and not quiet:
                x, y = (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE
                self.burst(x, y, KINDS[obj["kind"]]["col"], 8)
                self.sound("sfx_event_start")
        return lv
    Game.living_refresh = living_refresh

    _nat = Game._interact_nature

    def _interact_nature(self, obj, spec, cx, cy):
        if spec.get("type") != "living":
            return _nat(self, obj, spec, cx, cy)
        from ..ores import TIER_NAMES
        k = obj["kind"]
        d = KINDS[k]
        t = self.current_tool()
        if t and ITEMS[t[0]].get("tool") == "pickaxe" and self.pickaxe_tier() < d["tier"]:
            self.msg("%s için en az %s gerekli." % (d["name"], TIER_NAMES[d["tier"]]), 2.2)
            self.player.action_cd = 0.5
            return None
        if not self._hit_resource(obj, "pickaxe", False, "%s: %s Çıkarmak için kazma gerekli." % (d["name"], d["info"])):
            return None
        self.burst(cx, cy, d["col"], 4)
        self.sound("mine")
        if obj["hp"] > 0:
            return None
        n = mult(k, self.living_refresh(obj, True)) if k in REACT else self.rng.randint(1, 2)
        self.pollute("mine", obj["tx"], obj["ty"])
        self.drop_items({d["out"]: n}, cx, cy)
        if self.rng.random() < 0.5:
            self.drop_items({"stone": 1}, cx, cy)
        self.world.remove_object(obj)
        if obj["id"].startswith("g:"):
            self.world.schedule(self.play_time, REGROW, obj["id"], "respawn")
        self.sound("crumble")
        if n > 1 and k in REACT:
            self.floater(cx, cy + 22, "%d kat kristal!" % n)
        self._journal_mark("living41", k, "Yeni maden: %s" % d["name"])
        return None
    Game._interact_nature = _interact_nature

    # ---- üstüne su dökmek
    def living_water_target(self):
        o = self.find_target_object()
        return o if o is not None and o["kind"] == "living_water" else None

    def water_ore(self, idx):
        """Seçili su kabını önündeki Damla Cevheri'ne boşaltır."""
        s = self.inventory.slots[idx] if 0 <= idx < self.inventory.size else None
        o = living_water_target(self)
        if not s or s[0] not in WATER_ITEMS or o is None:
            return False
        empty = WATER_ITEMS[s[0]]
        self.inventory.remove_from_slot(idx, 1)
        if self.inventory.add(empty, 1):
            self.world.spawn_drop([empty, 1], self.player.x, self.player.y, delay=2.0)
        o["data"]["wet"] = round(self.play_time + WET_T, 1)
        self.world.mark_changed(o)
        self.living_refresh(o)
        x, y = (o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE
        self.burst(x, y, (0.35, 0.65, 1.0), 10)
        self.floater(x, y + 24, "Damla Cevheri canlandı")
        self.sound("splash")
        self.player.action_cd = 0.4
        return True
    Game.water_ore = water_ore
    _use = Game.use_selected

    def use_selected(self):
        if self.selected_item() in WATER_ITEMS and not self.dead and living_water_target(self) is not None:
            if self.player.action_cd <= 0:                # bekleme sürerken suyu içmesin
                self.water_ore(self.hotbar_index)
            return None
        return _use(self)
    Game.use_selected = use_selected
    _ctx = Game.context_action

    def context_action(self):
        if self.player is not None and self.selected_item() in WATER_ITEMS and living_water_target(self) is not None:
            return "use"
        return _ctx(self)
    Game.context_action = context_action

    # ---- yakıt
    _camp = Game.campfire_action

    def campfire_action(self, obj, action):
        if action != "fuel" or self.inventory.count("heat_crystal") <= 0 or self.selected_item() != "heat_crystal" and \
                self.inventory.count("coal") + self.inventory.count("wood") > 0:
            return _camp(self, obj, action)                # elde değilse önce odun ve kömür harcanır
        from .. import config as C
        amount = C.FUEL_PER_WOOD * HEAT_FIRE
        if obj["data"].get("fuel", 0) > C.MAX_FUEL - amount:
            self.msg("Ateş zaten dolu.", 1.5)
            return False
        self.inventory.remove("heat_crystal", 1)
        obj["data"]["fuel"] = obj["data"].get("fuel", 0) + amount
        obj["state"] = "lit"
        self.world.lit_campfires.add(obj["id"])
        self.sound("fire")
        self.fx("fire", (obj["tx"] + 0.5) * TILE, obj["ty"] * TILE + 10, 1.1)
        return True
    Game.campfire_action = campfire_action

    # ---- gaz şişesi: maden gazı şişeye girmez
    _flask = Game.use_gas_flask

    def use_gas_flask(self, slot_idx):
        from ..v1037.liquids37 import raw_gas_at
        self.world.__dict__["_mask_on"] = False
        if raw_gas_at(self.world, self.player.x, self.player.y) == GAS:
            self.msg("Maden gazı şişede durmuyor.", 2)
            return False
        return _flask(self, slot_idx)
    Game.use_gas_flask = use_gas_flask

    def mask_on41(self):
        m = self.equipment.get("accessory")
        return bool(m and m[0] == "gas_mask" and len(m) > 2 and m[2] > 0)
    Game.mask_on41 = mask_on41

    # ---- saniyede bir: her oyuncunun çevresi
    def living_second(self):
        from ..v1037.liquids37 import raw_gas_at
        done = set()
        for a in self.all_actors():
            with self.acting(a):
                if not self.depth or self.dead:
                    continue
                p, w = self.player, self.world
                ptx, pty = int(p.x // TILE), int(p.y // TILE)
                for oid in list(w.glows):
                    o = w.objects.get(oid)
                    if o is None or o["kind"] not in REACT or (self.depth, oid) in done:
                        continue
                    if abs(o["tx"] - ptx) <= 26 and abs(o["ty"] - pty) <= 18:
                        done.add((self.depth, oid))
                        self.living_refresh(o)
                if harmless41(self) or not self.rules["needs"] or self.mask_on41():
                    continue
                if raw_gas_at(w, p.x, p.y) == GAS:
                    p.damage(GAS_DMG * self.rules.get("hazard_mult", 1.0), "Zehirli maden")
    Game.living_second = living_second
    _sec = Game._v050_second

    def _v050_second(self):
        _sec(self)
        if not self.is_client:
            self.living_second()
    Game._v050_second = _v050_second


def harmless41(g):
    return bool(g.rules.get("creative")) or g.mode == "peaceful" or getattr(g, "ghost", False)
