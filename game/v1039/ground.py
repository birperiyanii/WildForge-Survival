"""1.0.0.3.9 Karo yükseklik oynanışı ve arazi hafızası (PLAN.md bölüm A, kullanıcı onayı 2026-12-23 13:21).

* Kazma: elde Kürek → önündeki boş zemin bir seviye iner (0 → -1 → -2). Taş katman (-2 → -3 → -4) yalnız Kazma ile;
  -4'te kazmaya devam edilirse alttaki yeraltı katmanına inilir. Boşa sallanan kazma (zemin -2'den yüksekse) çukur
  açmaz. Her seviye malzemeye göre birkaç vuruş sürer; zemin son vuruşta değişir (aletin darbesiyle eş zamanlı).
* Çıkan malzeme gerçek: 0→-1 Toprak (kumda Kum, çamurda Kil), -1→-2 Kil ya da Çakıl, taş katmanda Taş + derinliğe ve
  biyoma göre cevher (damarlar komşu karolara yayılır, kazdıkça parça parça açılır). Çanta doluysa yere düşer.
  Sert zemin aleti daha çok yıpratır; toprak, kum, kil ve taşın sesleri ayrı.
* Kazı engelleri: ağaç dibinde kök (baltayla kesilir, Kök verir; kökü kesilen ağaç 1 gün sonra devrilir); değerli
  damarlar (gümüş, altın, taşlar) kendi kazmasını ister (ores.ORE_TIER); sıkışık damar yandan kazılır.
* Yükseltme: elde Toprak, Kum, Kil, Çakıl ya da Taş → önündeki karo bir seviye yükselir (en çok +4). Yanlış kazılan
  çukur aynı yolla doldurulur; doğal seviyeye dönen karo eski görünümüne döner.
* Hareket: 1 seviye fark rampadır (yokuş yukarı %20 yavaş); 2 ve üstüne çıkılmaz; aşağı inen düşer (2 seviye hafif,
  3+ ağır hasar). Merdiven ya da Halat olan karoda hasarsız inilir ve çıkılır. Canlılar 2 seviyelik farkı aşmaz.
* Çökme: etrafı boş yüksek toprak/kaya sütunu bir süre sonra çöker; derin çukurun toprak kenarı kayar. Destek Kirişi
  bulunduğu karoyu ve dört komşusunu tutar.
* Yapılar: inşa parçaları ve eşyalar yalnız düz zemine konur (Merdiven, Destek Kirişi ve Halat hariç).
* Arazi hafızası: yağmurda çukurlarda su birikir, kanallar suyu yokuş aşağı taşır, doğal suya bağlanan çukur dolar;
  küçük bir gölete bağlanan daha derin kanal göleti boşaltır ve dibinden kalıntılar çıkar; çok yürünen çimen patikaya
  döner, 3 oyun günü yürünmezse yeniden çimenlenir.
Yalnız yüzey katmanında. Çizim (yamaç, gölge, katman renkleri, haritadaki iz) 1.0.0.3.8 görselleri bitince."""

import math

from .. import config as C
from ..config import TILE
from ..items import ITEMS, tool_base
from ..ores import ORE_TIER, TIER_NAMES
from ..world import derive_seed, fbm, hash2
from .terrain import Terrain, HMIN, HMAX

DIG_TOOLS_SHOVEL = ("shovel",)
RAISE_ITEMS = {"dirt": "soil", "sand": "sand", "clay": "soil", "gravel": "stone", "stone": "stone"}
CLIMB_KINDS = ("ladder", "pit_rope")
SUPPORT_KIND = "support_beam"
SLOPE_KINDS = ("ladder", "support_beam", "pit_rope", "cave_hole", "cave_up")
HEAVY_ITEMS = ("stone", "iron_ore", "copper_ore", "gold_ore", "silver_ore", "iron_ingot", "copper_ingot",
               "gold_ingot", "steel_ingot", "gravel")
FALL_DMG = {2: 8.0, 3: 22.0, 4: 38.0}
HITS = {"soil": 2, "sand": 1, "clay": 3, "stone": 4, "ore": 5}
SOUND = {"soil": "dig_soil", "sand": "dig_sand", "clay": "dig_clay", "stone": "dig_stone", "ore": "dig_stone"}
ORE_BAND = {
    -3: (("coal", 45), ("copper_ore", 45), ("iron_ore", 10)),
    -4: (("iron_ore", 34), ("coal", 22), ("silver_ore", 18), ("gold_ore", 12), ("amethyst", 8), ("ruby", 3),
         ("emerald", 3)),
}
BIOME_ORE = {"desert": ("gold_ore", "copper_ore"), "red_canyon": ("gold_ore", "copper_ore"),
             "snowy_mountains": ("silver_ore",), "snowy_forest": ("silver_ore",), "tundra": ("silver_ore",),
             "jungle": ("emerald",),
             "crystal_meadow": ("amethyst",)}
HARD_ORES = ("silver_ore", "gold_ore", "amethyst", "ruby", "emerald")
PACKED_ORES = ("gold_ore", "amethyst", "ruby", "emerald")
POND_LOOT = (("ancient_coin", 2), ("pottery_shard", 2), ("old_pottery", 1), ("relic", 1))
POND_MAX = 60
PATH_STEPS = 30
WATER_MAX = 4.0
WATER_SHOW = 0.3
FLOW_RATE = {"water": 1.0, "poison": 0.8, "mana": 0.8, "energy": 0.8, "satiety": 0.8, "vital": 0.8, "shadow": 0.7, "marsh": 0.5,
             "lava": 0.25}                      # 1.0.0.3.9: sıvı akış hızı (lav en yavaş)


def GROUP_OF(tile):
    from ..liquids import GROUP
    return GROUP.get(tile)


def _liquid_tile(grp):
    from .. import biomes as B
    base = {"water": B.WATER, "lava": B.LAVA, "poison": B.POISON, "marsh": B.MARSH}.get(grp)
    if base is not None:
        return base
    from ..v1037.liquids37 import tile_of
    return tile_of(grp)


def _tiles():
    from .. import biomes as B
    return B


def register():
    from .. import equipment as EQ
    from .. import world as W
    if "dirt" in ITEMS and "ladder" in ITEMS:
        return
    EQ._reg_item("dirt", {"name": "Toprak", "cat": "resource", "stack": 50, "value": 1,
                          "desc": "Kürekle kazılır. Elde tutup önündeki zemine eylem düğmesi: zemini bir seviye "
                                  "yükseltir."})
    EQ._reg_item("gravel", {"name": "Çakıl", "cat": "resource", "stack": 50, "value": 1,
                            "desc": "Kazının ikinci katmanından çıkar. Zemini yükseltmek için de kullanılır."})
    EQ._reg_item("root", {"name": "Kök", "cat": "resource", "stack": 30, "value": 2,
                          "desc": "Ağaç dibini kazarken baltayla kesilir. Kökü kesilen ağaç bir gün içinde devrilir."})
    EQ._reg_item("support_beam", {"name": "Destek Kirişi", "cat": "placeable", "stack": 20, "place": "support_beam",
                                  "value": 6, "desc": "Konduğu karoyu ve dört yanını çökmekten korur."})
    EQ._reg_item("ladder", {"name": "Merdiven", "cat": "placeable", "stack": 20, "place": "ladder", "value": 8,
                            "desc": "Çukurda ve basamakta hasarsız inip çıkmayı sağlar."})
    EQ._reg_recipe("v1039_support_beam", "support_beam", {"wood": 4}, "workbench", 3.0)
    EQ._reg_recipe("v1039_ladder", "ladder", {"wood": 6}, "workbench", 3.0)
    for k in ("support_beam", "ladder", "pit_rope"):
        W.OBJ_SPECS.setdefault(k, {"hp": 3, "block": False})
        W.STRUCTURES.add(k)


def terrain_of(world):
    if world is None:
        return None
    if getattr(world, "depth", 0):                  # 1.0.0.4: mağaralarda da doğal yükseklik
        from ..v1040.caveheight import of_layer
        return of_layer(world)
    t = world.__dict__.get("terrain39")
    if t is None:
        t = world.__dict__["terrain39"] = Terrain(world)
    return t


class GroundMixin:
    # ------------------------------------------------------------ yardımcılar
    def terrain(self):
        if getattr(self, "depth", 0):
            return terrain_of(self.world)           # 1.0.0.4: bulunduğun yeraltı katmanı
        return terrain_of(getattr(self, "surface", None) or self.world)

    def busy39(self):
        """Araçta, binekte, teknede, olta atarken ya da hayaletken arazi eylemi yok (düğme aracın/binin işini yapar)."""
        return bool(getattr(self, "ghost", False) or self.boat is not None or self.ride or
                    getattr(self, "veh", None) is not None or getattr(self, "mount", None) is not None or
                    getattr(self, "fishing", None))

    def height_at(self, tx, ty):
        t = self.terrain()
        return t.h(tx, ty) if t is not None else 0

    def _g39(self):
        t = self.terrain()
        if t is None:
            return None
        ex = t.extra
        ex.setdefault("orig", {})       # "x,y" -> karonun eski türü (kazılınca/doldurulunca geri döner)
        ex.setdefault("water", {})      # "x,y" -> su yüksekliği
        ex.setdefault("roots", {})      # "x,y" -> 1 (kesildi)
        ex.setdefault("fall", {})       # ağaç kimliği -> devrilme zamanı (oyun süresi)
        ex.setdefault("worn", {})       # "x,y" -> [adım, son zaman, patika mı]
        ex.setdefault("ponds", {})      # gölet kimliği -> kalan su
        return ex

    def _climb_at(self, tx, ty):
        o = self.world.obj_at(tx, ty)
        return bool(o and o["kind"] in CLIMB_KINDS)

    def _supported(self, tx, ty):
        w = self.world
        for x, y in ((tx, ty), (tx + 1, ty), (tx - 1, ty), (tx, ty + 1), (tx, ty - 1)):
            o = w.obj_at(x, y)
            if o and o["kind"] == SUPPORT_KIND:
                return True
        return False

    def _layer_mat(self, tx, ty, level):
        """Kazılan bandın malzemesi: level = kazılmadan önceki seviye."""
        B = _tiles()
        if level >= 0:
            orig = self._g39()["orig"].get("%d,%d" % (tx, ty))
            t = orig if orig is not None else self.world.tile_at(tx, ty)
            if t in (B.SAND, B.DUNE):
                return "sand", "sand"
            if t == B.MUD:
                return "clay", "clay"
            return "soil", "dirt"
        if level == -1:
            return ("clay", "clay") if hash2(self.world.seed + 39, tx, ty) < 0.5 else ("clay", "gravel")
        ore = self.ore_at(tx, ty, level - 1)
        return ("ore", ore) if ore else ("stone", "stone")

    def ore_at(self, tx, ty, target):
        """Taş katmanda bu karonun cevheri (ya da None). Damarlar komşulara yayılır: kazdıkça parça parça açılır."""
        band = ORE_BAND.get(target)
        if not band:
            return None
        s = derive_seed(self.world.seed, "ore39")
        if fbm(s, tx, ty, 6.0, 2) < 0.64:
            return None
        cx, cy = tx // 5, ty // 5
        pool = list(band)
        try:
            b = self.world.biome_at(tx, ty)
        except Exception:
            b = None
        for extra in BIOME_ORE.get(b, ()):
            pool.append((extra, 30))
        tot = sum(w for _, w in pool)
        r = hash2(s + 1, cx, cy + target * 7) * tot
        for item, wgt in pool:
            r -= wgt
            if r <= 0:
                return item if item in ITEMS else "stone"
        return pool[-1][0]

    def _front_free(self, tx, ty):
        """Kazılabilir/yükseltilebilir: nesne, engel, sıvı yok (çukurdaki birikmiş su hariç)."""
        from ..liquids import LIQUID_TILES
        w = self.world
        if w.obj_at(tx, ty) is not None or w.floor_at(tx, ty) is not None:
            return False
        t = w.tile_at(tx, ty)
        key = "%d,%d" % (tx, ty)
        if t in LIQUID_TILES and key not in self._g39()["water"]:
            return False
        from ..world import BLOCKING_TILES
        if t in BLOCKING_TILES or t == _tiles().ICE:
            return False
        p = self.player
        if int(p.x // TILE) == tx and int(p.y // TILE) == ty:
            return False
        return True

    def _set_surface_tile(self, tx, ty, level):
        """Kazılan/yükseltilen karonun görünümü; doğal seviyeye dönünce eski tür."""
        t = self.terrain()
        ex = self._g39()
        B = _tiles()
        key = "%d,%d" % (tx, ty)
        w = self.world
        if level == t.natural(tx, ty) and key in ex["orig"]:
            if key not in ex["water"]:
                w.set_tile(tx, ty, ex["orig"].pop(key))
            return
        if key not in ex["orig"]:
            ex["orig"][key] = w.tile_at(tx, ty)
        if key in ex["water"]:
            return
        if level <= -3:
            w.set_tile(tx, ty, B.CAVE_FLOOR)
        elif level < t.natural(tx, ty):
            w.set_tile(tx, ty, B.CAVE_FLOOR if getattr(self, "depth", 0) >= 2 else B.DIRT_FLOOR)

    # ------------------------------------------------------------ eylem: kaz / yükselt / kök / halat
    def terrain_action(self):
        """Eylem düğmesi (Vur/Topla ya da Kullan) önünde nesne ve canlı yokken: True = işlendi."""
        t = self.terrain()
        if t is None or t.disabled or self.busy39():
            return False
        it = self.selected_item()
        if not it:
            return False
        tx, ty = self.front_tile()
        if self.find_target_object() is not None:
            return False
        fx, fy = self.front_point(20)
        en = self.animals.nearest_to_point(fx, fy, 34)
        if en is not None and not en.pet:
            return False
        info = ITEMS.get(it, {})
        if it == "rope":
            return self._rope_action(tx, ty)
        if it in RAISE_ITEMS:
            return self._raise(tx, ty, it)
        if tool_base(it) in DIG_TOOLS_SHOVEL:
            return self._dig(tx, ty, "shovel")
        if info.get("tool") == "pickaxe" and t.h(tx, ty) <= -2:
            return self._dig(tx, ty, "pickaxe")
        if info.get("tool") == "axe":
            return self._cut_roots(tx, ty)
        return False

    def _tree_near(self, tx, ty):
        from ..nature import TREE_KINDS
        w = self.world
        for x, y in ((tx + 1, ty), (tx - 1, ty), (tx, ty + 1), (tx, ty - 1)):
            o = w.obj_at(x, y)
            if o and o["kind"] in TREE_KINDS:
                return o
        return None

    def _dig(self, tx, ty, tool):
        t = self.terrain()
        p = self.player
        if not self._front_free(tx, ty):
            return False
        lvl = t.h(tx, ty)
        ex = self._g39()
        key = "%d,%d" % (tx, ty)
        if tool == "shovel" and lvl <= -2:
            self.msg("Burası taş katman: Kazma ile kazılır.", 2)
            p.action_cd = 0.5
            return True
        if lvl >= 0 and key not in ex["roots"]:
            tree = self._tree_near(tx, ty)
            if tree is not None:
                self.msg("Ağaç kökleri var: önce baltayla kes.", 2.2)
                p.action_cd = 0.5
                return True
        if lvl <= HMIN:
            return self._break_through(tx, ty)
        mat, out = self._layer_mat(tx, ty, lvl)
        target = lvl - 1
        if mat == "ore":
            tier = self.pickaxe_tier() if hasattr(self, "pickaxe_tier") else 1
            if out in HARD_ORES and tier < ORE_TIER.get(out, 2):
                self.msg("Bu damar çok sert: en az %s gerekli." % TIER_NAMES[ORE_TIER.get(out, 2)], 2.5)
                p.action_cd = 0.5
                return True
            if out in PACKED_ORES and not any(t.h(x, y) <= target for x, y in t.neighbors(tx, ty)):
                self.msg("Damar sıkışık: önce yanındaki kayayı temizle, yandan kaz.", 2.5)
                p.action_cd = 0.5
                return True
        if tool == "pickaxe":
            power, slot = self._tool_power("pickaxe")
        else:
            slot = next((i for i, s in enumerate(self.inventory.slots)
                         if s and tool_base(s[0]) == "shovel" and i == self.hotbar_index), None)
            power = ITEMS[self.inventory.slots[slot][0]].get("tpow", 1) if slot is not None else 1      # 1.0.0.4.3
        need = HITS[mat]
        hp = ex.setdefault("hp", {}).get(key, need) - max(1, power if tool == "shovel" or mat in ("stone", "ore") else 1)
        cx, cy = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        self.health.spend(2.5 if mat in ("stone", "ore") else 1.5)
        if slot is not None and self.inventory.slots[slot] and len(self.inventory.slots[slot]) > 2:
            self._wear(slot)
            if mat in ("stone", "ore") and self.inventory.slots[slot]:
                self._wear(slot)                         # sert zemin aleti daha çok yıpratır
        self.burst(cx, cy, (0.55, 0.42, 0.3) if mat != "stone" else (0.55, 0.55, 0.58), 4)
        self.sound(SOUND[mat])
        p.action_cd = 0.35
        if hp > 0:
            ex["hp"][key] = hp
            return True
        ex["hp"].pop(key, None)
        who = getattr(getattr(self, "_cur_actor", None), "name", "") or "host"
        t.set_h(tx, ty, target, who, self.play_time)
        self._set_surface_tile(tx, ty, target)
        items = {out: 1} if mat != "ore" else {"stone": 1, out: 1}
        self._give_or_drop(items, cx, cy)
        self.sound("crumble")
        self._water_wake(tx, ty)
        if target == HMIN:
            self.msg("En derin seviyeye indin (-4). Kazmaya devam edersen alttaki mağaraya inersin.", 3)
        return True

    def _give_or_drop(self, items, x, y):
        if self.inventory.can_add_all(items):
            self.give(items, x, y)
        else:
            self.drop_items(items, x, y)
            self.msg("Çanta dolu: kazılan malzeme yere düştü.", 2)

    def _break_through(self, tx, ty):
        """-4'te kazmaya devam: alttaki yeraltı katmanına inilir (bugünkü çukurlar gibi, ip ile geri çıkılır)."""
        if not hasattr(self, "change_depth"):
            return False
        w = self.world
        here = int(getattr(self, "depth", 0) or 0)
        from ..underground import MAX_DEPTH
        if here >= MAX_DEPTH:
            self.msg("Daha derine inilemiyor.", 2)
            self.player.action_cd = 0.6
            return True
        if w.obj_at(tx, ty) is None:
            w.place("cave_hole", tx, ty)
        self.msg("Kaya delindi: alttaki mağaraya iniyorsun.", 3)
        self.sound("crumble")
        self.player.action_cd = 0.6
        self.change_depth(here + 1, tx, ty)
        return True

    def _raise(self, tx, ty, it):
        t = self.terrain()
        p = self.player
        if not self._front_free(tx, ty):
            return False
        lvl = t.h(tx, ty)
        if lvl >= HMAX:
            self.msg("Daha fazla yükseltilemez (+4 en yüksek seviye).", 2)
            p.action_cd = 0.5
            return True
        if not self.rules.get("creative"):
            self.inventory.remove_from_slot(self.hotbar_index, 1)
        key = "%d,%d" % (tx, ty)
        ex = self._g39()
        water = ex["water"].get(key, 0.0)
        who = getattr(getattr(self, "_cur_actor", None), "name", "") or "host"
        t.set_h(tx, ty, lvl + 1, who, self.play_time)
        if water:
            ex["water"][key] = max(0.0, water - 1.0)
            if ex["water"][key] < 0.05:
                self._water_set(tx, ty, 0.0)
        self._set_surface_tile(tx, ty, lvl + 1)
        if lvl + 1 > t.natural(tx, ty) and RAISE_ITEMS[it] == "sand":
            self.world.set_tile(tx, ty, _tiles().SAND)
        elif lvl + 1 > t.natural(tx, ty):
            self.world.set_tile(tx, ty, _tiles().CAVE_FLOOR if RAISE_ITEMS[it] == "stone" else _tiles().DIRT_FLOOR)
        self.burst((tx + 0.5) * TILE, (ty + 0.5) * TILE, (0.55, 0.42, 0.3), 3)
        self.sound("place")
        p.action_cd = 0.3
        self._water_wake(tx, ty)
        return True

    def _cut_roots(self, tx, ty):
        t = self.terrain()
        key = "%d,%d" % (tx, ty)
        ex = self._g39()
        if t.h(tx, ty) < 0 or key in ex["roots"] or not self._front_free(tx, ty):
            return False
        tree = self._tree_near(tx, ty)
        if tree is None:
            return False
        power, slot = self._tool_power("axe")
        if slot is not None:
            self._wear(slot)
        ex["roots"][key] = 1
        ex["fall"][tree["id"]] = round(self.play_time + C.DAY_LENGTH, 1)
        cx, cy = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        self._give_or_drop({"root": 1 + (1 if hash2(self.world.seed, tx, ty) < 0.5 else 0)}, cx, cy)
        self.sound("chop")
        self.msg("Kökler kesildi. Bu ağaç bir gün içinde devrilecek.", 3)
        self.player.action_cd = 0.4
        return True

    def _rope_action(self, tx, ty):
        t = self.terrain()
        p = self.player
        here = t.h(int(p.x // TILE), int(p.y // TILE))
        if here - t.h(tx, ty) < 2 or self.world.obj_at(tx, ty) is not None:
            return False
        if not self.rules.get("creative"):
            self.inventory.remove_from_slot(self.hotbar_index, 1)
        self.world.place("pit_rope", tx, ty)
        self.msg("Halat bağlandı: buradan hasarsız inip çıkabilirsin.", 2.5)
        self.sound("place")
        p.action_cd = 0.4
        return True

    # ------------------------------------------------------------ hareket ve düşme
    def _terrain_move(self, orig, dt, mx, my):
        t = self.terrain()
        p = self.player
        if t is None or t.disabled or getattr(self, "fly", False) or self.boat is not None or self.ride or \
                getattr(self, "veh", None) is not None or getattr(self, "mount", None) is not None:
            return orig(self, dt, mx, my)
        tx0, ty0 = int(p.x // TILE), int(p.y // TILE)
        h0 = t.h(tx0, ty0)
        w = self.world
        if mx or my:                                  # yokuş yukarı %20 yavaş
            m = math.hypot(mx, my) or 1.0
            ax, ay = int((p.x + mx / m * TILE * 0.6) // TILE), int((p.y + my / m * TILE * 0.6) // TILE)
            if (ax, ay) != (tx0, ty0) and t.h(ax, ay) == h0 + 1:
                mx, my = mx * 0.8, my * 0.8
        w._h39 = (h0, self._climb_at(tx0, ty0), False)
        try:
            r = orig(self, dt, mx, my)
        finally:
            w._h39 = None
        tx1, ty1 = int(p.x // TILE), int(p.y // TILE)
        if (tx1, ty1) != (tx0, ty0):
            drop = h0 - t.h(tx1, ty1)
            if drop >= 2 and not self._climb_at(tx1, ty1) and not self._climb_at(tx0, ty0):
                self._fall(drop)
            self._walk_step(tx1, ty1)
        return r

    def _fall(self, drop):
        dmg = FALL_DMG.get(drop, FALL_DMG[4] + 15.0 * (drop - 4))
        self.sound("fall")
        if getattr(self, "is_client", False):          # misafirde hasarı Host verir (konum girdisinden)
            return
        if not self.rules.get("needs", True) or self.rules.get("creative"):
            return
        p = self.player
        p.damage(dmg * self.rules.get("hazard_mult", 1.0), "Düşme")
        if drop >= 3 and hasattr(self.health, "add"):
            try:
                self.health.add("bruise")
            except Exception:
                pass
        self.msg("%d seviye yüksekten düştün!" % drop, 2)

    # ------------------------------------------------------------ yerleştirme
    def placement_level_ok(self, kind, tx, ty):
        t = self.terrain()
        if t is None or t.disabled or kind in SLOPE_KINDS or str(kind).startswith("veh_") or \
                kind in ("boat", "raft", "canoe", "minecart"):
            return True
        return t.is_level(tx, ty)

    # ------------------------------------------------------------ saniyelik: çökme, kök, patika, su
    def terrain_second(self):
        t = self.terrain()
        if t is None or t.disabled or getattr(self, "is_client", False):
            return
        ex = self._g39()
        self._collapse_tick(t, ex)
        self._fall_tick(ex)
        self._worn_tick(ex)
        self._water_tick(t, ex)

    def _near_over(self, t, r=18):
        p = self.player
        px, py = int(p.x // TILE), int(p.y // TILE)
        return [(x, y) for (x, y) in t.over if abs(x - px) <= r and abs(y - py) <= r]

    def _collapse_tick(self, t, ex):
        uns = ex.setdefault("unstable", {})
        for tx, ty in self._near_over(t):
            key = "%d,%d" % (tx, ty)
            hh = t.h(tx, ty)
            nat = t.natural(tx, ty)
            if self._supported(tx, ty):
                uns.pop(key, None)
                continue
            if hh > nat and hh >= 1:
                low = sum(1 for x, y in t.neighbors(tx, ty) if t.h(x, y) <= hh - 2)
                if low >= 3:
                    if key not in uns:
                        uns[key] = self.play_time + 15.0
                        self.msg("Yüksek toprak yığını sallanıyor! Destek Kirişi koy ya da uzaklaş.", 3)
                    elif self.play_time >= uns[key]:
                        uns.pop(key, None)
                        top = max(t.h(x, y) for x, y in t.neighbors(tx, ty)) + 1
                        lost = hh - top
                        if lost > 0:
                            t.set_h(tx, ty, top, "çökme", self.play_time)
                            self._set_surface_tile(tx, ty, top)
                            self.world.spawn_drop(["dirt", lost], (tx + 0.5) * TILE, (ty + 0.5) * TILE)
                            self.sound("crumble")
                            self.msg("Toprak yığını çöktü.", 2)
                            self._water_wake(tx, ty)
                    continue
                uns.pop(key, None)
            if hh < nat:                              # çukurun toprak kenarı kayar
                for x, y in t.neighbors(tx, ty):
                    hn = t.h(x, y)
                    loose = hn >= -1
                    sandy = self.world.tile_at(x, y) in (_tiles().SAND, _tiles().DUNE)
                    if loose and hn - hh >= (2 if sandy else 3) and not self._supported(x, y) and \
                            self.world.obj_at(x, y) is None and hash2(int(self.play_time), x, y) < 0.08:
                        t.set_h(x, y, hn - 1, "kayma", self.play_time)
                        t.set_h(tx, ty, hh + 1, "kayma", self.play_time)
                        self._set_surface_tile(x, y, hn - 1)
                        self._set_surface_tile(tx, ty, hh + 1)
                        self.sound("crumble")
                        self.msg("Çukurun kenarı kaydı.", 1.8)
                        break

    def _fall_tick(self, ex):
        if not ex["fall"]:
            return
        w = self.world
        for oid, at in list(ex["fall"].items()):
            if self.play_time < at:
                continue
            o = w.objects.get(oid)
            if o is None:
                if not any(oid in ids for ids in w.chunk_objs.values()) and oid.startswith("g:"):
                    if oid in w.removed:
                        ex["fall"].pop(oid, None)
                continue
            ex["fall"].pop(oid, None)
            cx, cy = (o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE
            w.remove_object(o)
            w.spawn_drop(["wood", 3], cx, cy)
            self.sound("chop")
            self.msg("Kökleri kesilen ağaç devrildi.", 2.5)

    def _walk_step(self, tx, ty):
        """Çok yürünen çimen patikaya döner (yalnız oyuncu yürüyüşü)."""
        B = _tiles()
        ex = self._g39()
        if ex is None:
            return
        key = "%d,%d" % (tx, ty)
        e = ex["worn"].get(key)
        t = self.world.tile_at(tx, ty)
        if e is None:
            if t not in (B.GRASS, B.MEADOW) or self.world.floor_at(tx, ty) is not None:
                return
            if len(ex["worn"]) > 6000:
                return
            e = ex["worn"][key] = [0, 0.0, 0]
        e[0] += 1
        e[1] = round(self.play_time, 1)
        if not e[2] and e[0] >= PATH_STEPS and key not in ex["orig"]:
            ex["orig"][key] = t
            self.world.set_tile(tx, ty, B.DIRT_FLOOR)
            e[2] = 1

    def _worn_tick(self, ex):
        if int(self.play_time) % 10:
            return
        day = C.DAY_LENGTH
        for key, e in list(ex["worn"].items()):
            idle = self.play_time - e[1]
            if e[2] and idle > 3 * day:              # 3 gün yürünmeyen patika yeniden çimenlenir
                x, y = (int(s) for s in key.split(","))
                o = ex["orig"].pop(key, None)
                if o is not None and self.terrain().h(x, y) == self.terrain().natural(x, y):
                    self.world.set_tile(x, y, o)
                ex["worn"].pop(key, None)
            elif not e[2] and idle > day:
                ex["worn"].pop(key, None)

    # ------------------------------------------------------------ su: yağmur, akış, gölet
    def _water_wake(self, tx, ty):
        ex = self._g39()
        ex.setdefault("wake", [])
        ex["wake"].append([tx, ty])
        if len(ex["wake"]) > 200:
            del ex["wake"][:100]

    def _water_set(self, tx, ty, amount, grp=None):
        """Karodaki sıvı miktarı (1.0.0.3.9: her sıvı; grp verilmezse karodaki ya da su)."""
        B = _tiles()
        ex = self._g39()
        lq = ex.setdefault("lq", {})
        key = "%d,%d" % (tx, ty)
        w = self.world
        if amount < 0.001:
            lq.pop(key, None)
            if ex["water"].pop(key, None) is not None:
                o = ex["orig"].get(key)
                t = self.terrain()
                lvl = t.h(tx, ty)
                if lvl <= -3:
                    w.set_tile(tx, ty, B.CAVE_FLOOR)
                elif lvl < t.natural(tx, ty):
                    w.set_tile(tx, ty, B.DIRT_FLOOR)
                elif o is not None:
                    w.set_tile(tx, ty, ex["orig"].pop(key))
            return
        grp = grp or lq.get(key) or "water"
        had = key in ex["water"]
        ex["water"][key] = round(min(WATER_MAX, amount), 3)
        if grp != "water":
            lq[key] = grp
        else:
            lq.pop(key, None)
        if grp == "water":
            want = B.DEEP if amount >= 2.0 else (B.WATER if amount >= WATER_SHOW else None)
        else:
            want = _liquid_tile(grp) if amount >= WATER_SHOW else None
        cur = w.tile_at(tx, ty)
        if want is not None and cur != want:
            if key not in ex["orig"]:
                ex["orig"][key] = cur
            w.set_tile(tx, ty, want)
        elif want is None and had and GROUP_OF(cur) is not None:
            lvl = self.terrain().h(tx, ty)
            w.set_tile(tx, ty, B.CAVE_FLOOR if lvl <= -3 else B.DIRT_FLOOR)

    def _natural_liquid(self, tx, ty):
        """Doğal sıvı karosu (göl, nehir, lav gölü, renkli gölet, dökülen kova): sıvının grubu, değilse None.
        Çukurdaki akan sıvı sayılmaz."""
        key = "%d,%d" % (tx, ty)
        if key in self._g39()["water"]:
            return None
        return GROUP_OF(self.world.tile_at(tx, ty))

    def _natural_water(self, tx, ty):
        """Doğal su karosu (göl, nehir, deniz): yüzeyi 0. Çukurun suyu değil."""
        return self._natural_liquid(tx, ty) == "water"

    def _pond_of(self, tx, ty):
        """Küçük gölet: bağlı aynı sıvı karoları POND_MAX'tan az. Dönüş: (kimlik, karolar) ya da None (bitmez)."""
        grp = self._natural_liquid(tx, ty)
        seen = {(tx, ty)}
        stack = [(tx, ty)]
        while stack:
            x, y = stack.pop()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n not in seen and self._natural_liquid(*n) == grp:
                    seen.add(n)
                    if len(seen) >= POND_MAX:
                        return None
                    stack.append(n)
        return ("%d,%d" % min(seen)), seen

    def _flow_ok(self, x, y):
        """Sıvı bu karoya akabilir mi (duvar, kaya, katı nesne yok)."""
        B = _tiles()
        w = self.world
        tile = w.tile_at(x, y)
        info = B.TILE_INFO.get(tile)
        if info is None or (info[1] and GROUP_OF(tile) is None):
            return False
        if tile in getattr(B, "CAVE_WALLS", ()):
            return False
        o = w.obj_at(x, y)
        return o is None or not w.obj_blocks(o)

    def _solidify(self, x, y):
        """Lav başka bir sıvıyla buluşursa taşlaşır (buhar çıkar)."""
        ex = self._g39()
        k = "%d,%d" % (x, y)
        ex["water"].pop(k, None)
        ex.setdefault("lq", {}).pop(k, None)
        t = self.terrain()
        if t is not None and t.h(x, y) < t.natural(x, y):
            t.set_h(x, y, t.natural(x, y), "lav", getattr(self, "play_time", 0.0))   # taş çukuru doldurur
        if hasattr(self, "_lava_meets_water"):
            self._lava_meets_water(x, y)
        else:
            self.world.set_tile(x, y, _tiles().BASALT)

    def _water_tick(self, t, ex):
        """1.0.0.3.9 (kullanıcı 2026-12-23 "Böyle olsun"): bütün sıvılar yüksekten alçağa akar. Büyük göl, nehir,
        lav gölü bitmez; küçük gölet ve dökülen kova akarak boşalır. Lav en yavaş akar; lav başka sıvıyla
        buluşunca taş olur. Yağmur yalnız çukurlarda su biriktirir."""
        water = ex["water"]
        lq = ex.setdefault("lq", {})
        B = _tiles()
        p = self.player
        px, py = int(p.x // TILE), int(p.y // TILE)
        rain = 0.0 if getattr(self, "depth", 0) else (getattr(self.health, "rain", 0.0) or 0.0)
        cells = set()
        for (x, y) in self._near_over(t, 24):
            if t.h(x, y) < t.natural(x, y) or "%d,%d" % (x, y) in water:
                cells.add((x, y))
        for k in list(water):
            x, y = (int(s) for s in k.split(","))
            if abs(x - px) <= 30 and abs(y - py) <= 30:
                cells.add((x, y))
        poured = ex.setdefault("poured", [])            # dökülen kova: alçak komşu zemine de akar
        for e in list(poured):
            x, y = e
            if self._natural_liquid(x, y) is None:
                poured.remove(e)
                continue
            if abs(x - px) <= 30 and abs(y - py) <= 30:
                for n in t.neighbors(x, y):
                    if t.h(*n) < t.h(x, y) and self._natural_liquid(*n) is None and self._flow_ok(*n):
                        cells.add(n)
        if rain > 0:                                    # yağmur çukurlarda birikir (çatı altında değil)
            for x, y in cells:
                k = "%d,%d" % (x, y)
                if t.h(x, y) < t.natural(x, y) and self.world.roof_at(x, y) is None and lq.get(k, "water") == "water":
                    self._water_set(x, y, water.get(k, 0.0) + 0.006 * rain, "water")
        flows = {}
        fgrp = {}

        def add(k, d, g):
            flows[k] = flows.get(k, 0.0) + d
            if d > 0:
                fgrp[k] = g
        for x, y in cells:
            k = "%d,%d" % (x, y)
            a = water.get(k, 0.0)
            g = lq.get(k, "water") if a > 0 else None
            h = t.h(x, y)
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                ng = self._natural_liquid(nx, ny)
                if ng is not None:                      # doğal sıvıdan çukura akış
                    src_h = t.h(nx, ny)
                    surf = h + a
                    if surf < src_h - 0.02 and self._flow_ok(x, y):
                        if g is not None and g != ng:
                            if "lava" in (g, ng):
                                self._solidify(x, y)
                            continue
                        amt = min(0.5, src_h - surf) * FLOW_RATE.get(ng, 0.8)
                        pond = self._pond_of(nx, ny)
                        if pond is not None:
                            pid, tiles_ = pond
                            left = ex["ponds"].setdefault(pid, float(len(tiles_)))
                            amt = min(amt, left)
                            if amt <= 0:
                                continue
                            ex["ponds"][pid] = left - amt
                            if left - amt <= 0.0:
                                self._drain_pond(tiles_, pid, ng)
                        add(k, amt, ng)
                    continue
                if a <= 0:
                    continue
                nk = "%d,%d" % (nx, ny)
                na = water.get(nk, 0.0)
                ngp = lq.get(nk, "water") if na > 0 else None
                if (nx, ny) not in cells and (t.h(nx, ny) >= h or not self._flow_ok(nx, ny)):
                    continue                            # düz/yüksek doğal zemine yayılmaz, yalnız aşağı akar
                diff = (h + a) - (t.h(nx, ny) + na)
                if diff > 0.02:
                    if ngp is not None and ngp != g:
                        if "lava" in (g, ngp):
                            self._solidify(nx, ny)
                        continue
                    mv = min(a / 4.0, diff / 3.0) * FLOW_RATE.get(g, 0.8)
                    add(k, -mv, g)
                    add(nk, mv, g)
        for k, d in flows.items():
            x, y = (int(s) for s in k.split(","))
            self._water_set(x, y, water.get(k, 0.0) + d, fgrp.get(k) or lq.get(k) or "water")
        if rain <= 0:                                   # yavaş buharlaşma (yağmur yokken, yalnız su)
            for k in list(water):
                x, y = (int(s) for s in k.split(","))
                if (x, y) in cells and lq.get(k, "water") == "water" and \
                        not any(self._natural_water(*n) for n in t.neighbors(x, y)):
                    self._water_set(x, y, water[k] - 0.0008)
        if hasattr(self, "burning_ids") and water:      # kanalla gelen su yangını söndürür
            for k, a in list(water.items()):
                if a >= WATER_SHOW and lq.get(k, "water") == "water":
                    x, y = (int(s) for s in k.split(","))
                    if (x, y) in cells and hasattr(self, "extinguish_at"):
                        self.extinguish_at(x, y, 1)

    def _drain_pond(self, tiles_, pid, grp="water"):
        """Gölet boşaldı: karolar çamura (lavda bazalta) döner, su göletinin dibinden kalıntılar çıkar."""
        B = _tiles()
        w = self.world
        ex = self._g39()
        tl = sorted(tiles_)
        for x, y in tl:
            key = "%d,%d" % (x, y)
            ex["orig"].setdefault(key, w.tile_at(x, y))
            w.set_tile(x, y, B.BASALT if grp == "lava" else B.MUD)
        if grp != "water":
            return
        n = max(1, len(tl) // 8)
        for i in range(n):
            x, y = tl[int(hash2(w.seed + 77, i, len(tl)) * len(tl)) % len(tl)]
            item, cnt = POND_LOOT[int(hash2(w.seed + 78, x, y) * len(POND_LOOT)) % len(POND_LOOT)]
            if item in ITEMS:
                w.spawn_drop([item, cnt], (x + 0.5) * TILE, (y + 0.5) * TILE)
        self.msg("Gölet boşaldı: dibinde eski kalıntılar var!", 3.5)
        if hasattr(self, "journal_event"):
            self.journal_event("Bir göletin suyunu boşalttın")
        self.sound("splash")

    # ------------------------------------------------------------ çok oyunculu
    def terrain_rows_since(self, seq):
        t = self.terrain()
        if t is None:
            return [], seq
        return t.rows_since(seq)


# ====================================================================== bağlama
def install(Game):
    from ..world import World
    from ..entities import AnimalManager
    register()
    for k, v in GroundMixin.__dict__.items():
        if not k.startswith("__"):
            setattr(Game, k, v)

    orig_pour = getattr(Game, "bucket_pour", None)
    if orig_pour is not None:
        def bucket_pour(self, slot_idx):                 # 1.0.0.3.9: dökülen sıvı alçak komşuya akar
            ok = orig_pour(self, slot_idx)
            t = self.terrain() if ok else None
            if t is not None and not t.disabled:
                tx, ty = self._lq_front()
                if self._natural_liquid(tx, ty) is not None:
                    pl = self._g39().setdefault("poured", [])
                    if [tx, ty] not in pl:
                        pl.append([tx, ty])
                        del pl[:-60]
            return ok
        Game.bucket_pour = bucket_pour

    orig_move = Game._move_player

    def _move_player(self, dt, mx, my):
        return self._terrain_move(orig_move, dt, mx, my)

    Game._move_player = _move_player

    orig_coll = World.collides

    def collides(self, px, py, r, *a, **kw):
        if orig_coll(self, px, py, r, *a, **kw):
            return True
        st = self.__dict__.get("_h39")
        t = self.__dict__.get("terrain39")
        if st is None or t is None or t.disabled:
            return False
        h0, climb0, animal = st
        rr = r * 0.55
        for ty in range(int((py - rr) // TILE), int((py + rr) // TILE) + 1):
            for tx in range(int((px - rr) // TILE), int((px + rr) // TILE) + 1):
                hh = t.h(tx, ty)
                if hh - h0 >= 2:
                    o = self.obj_at(tx, ty)
                    if not climb0 and not (o and o["kind"] in CLIMB_KINDS):
                        return True
                    if animal:
                        return True
                elif animal and h0 - hh >= 2:
                    return True                          # canlılar uçurumdan atlamaz
        return False

    World.collides = collides

    orig_amove = AnimalManager._move

    def _move(self, a, dt):
        w = self.game.world
        t = w.__dict__.get("terrain39")
        if t is None or t.disabled:
            return orig_amove(self, a, dt)
        w._h39 = (t.h(int(a.x // TILE), int(a.y // TILE)), False, True)
        try:
            return orig_amove(self, a, dt)
        finally:
            w._h39 = None

    AnimalManager._move = _move

    orig_pok = Game._placement_ok

    def _placement_ok(self, kind, tx, ty):
        """Oyuncunun koyduğu yapı ve eşyalar yalnız düz zemine (Merdiven, Kiriş, Halat, araçlar hariç).
        Dünya üretimi (kaya, çadır, göktaşı) World.can_place kullanır ve etkilenmez."""
        if not orig_pok(self, kind, tx, ty):
            return False
        return self.placement_level_ok(kind, tx, ty)

    Game._placement_ok = _placement_ok

    orig_interact = Game.interact

    def interact(self):
        p = self.player
        if not self.dead and p.action_cd <= 0 and not getattr(self, "fishing", None) and \
                self.build is None and self.terrain_action():
            return
        return orig_interact(self)

    Game.interact = interact

    orig_use = Game.use_selected

    def use_selected(self):
        if not self.dead and self.player.action_cd <= 0 and self.build is None and self.terrain_action():
            return True
        return orig_use(self)

    Game.use_selected = use_selected

    orig_ctx = Game.context_action

    def context_action(self):
        c = orig_ctx(self)
        it = self.selected_item()
        if c in ("attack", "use") and it and (it in RAISE_ITEMS or it in DIG_TOOLS_SHOVEL or it == "rope") and \
                not self.busy39():
            t = self.terrain()
            if t is not None and not t.disabled and self.find_target_object() is None:
                tx, ty = self.front_tile()
                if self._front_free(tx, ty):
                    return "use"
        return c

    Game.context_action = context_action

    orig_update = Game.update

    def update(self, dt, mx=0.0, my=0.0, run=False):
        orig_update(self, dt, mx, my, run)
        if getattr(self, "is_client", False) or self.dead:
            return
        self._t39 = getattr(self, "_t39", 0.0) + min(dt, 0.1)
        if self._t39 >= 1.0:
            self._t39 = 0.0
            self.terrain_second()

    Game.update = update

    orig_to_save = Game._to_save

    def _to_save(self):
        d = orig_to_save(self)
        surf = getattr(self, "surface", None) or self.world
        t = surf.__dict__.get("terrain39")
        if t is not None:
            d["terrain39"] = t.dump()
        return d

    Game._to_save = _to_save

    orig_from = Game.__dict__["from_save"].__func__

    def from_save(cls, data):
        g = orig_from(cls, data)
        surf = getattr(g, "surface", None) or g.world
        td = data.get("terrain39") if isinstance(data, dict) else None
        if isinstance(td, dict):
            t = Terrain(surf, td)
        else:                                  # eski kayıt: önceden gezilmiş yerler düz kalır
            t = Terrain(surf, None, flat=set(surf.explored))
        surf.__dict__["terrain39"] = t
        return g

    Game.from_save = classmethod(from_save)
    _install_net()


def _install_net():
    """Çok oyunculu: Host misafire yükseklik değişikliklerini dünya mesajıyla yollar; misafirin düşmesini ve iki
    seviyelik duvara tırmanmasını Host konum girdisinde denetler."""
    try:
        from ..net import session as S
        from ..net.client_game import ClientGame
    except Exception:
        return
    Host = getattr(S, "HostSession", None)
    if Host is None or getattr(Host, "_v1039", False):
        return
    Host._v1039 = True
    orig_send = Host._send_world_active_actor

    def _send_world_active_actor(self):
        orig_send(self)
        g = self.g
        if not hasattr(g, "terrain_rows_since"):
            return
        d = int(getattr(g, "depth", 0) or 0)            # 1.0.0.4: her katmanın kendi sırası
        seqs = self._h39_seqs
        rows, seq = g.terrain_rows_since(seqs.get(d, 0))
        t = g.terrain()
        flat = sorted(list(c) for c in t.flat) if t is not None and d not in seqs and t.flat else None
        seqs[d] = seq
        if (rows or flat) and self.conn:
            m = {"t": "world", "chunks": {}, "tiles": [], "depth": d, "removed": [], "h39": rows}
            if flat:
                m["h39f"] = flat
            self.conn.send(m)

    Host._send_world_active_actor = _send_world_active_actor
    orig_input = Host._input

    def _input(self, m):
        g = self.g
        a = self.guest
        p = a.state["player"] if a is not None else None
        if p is None:
            return orig_input(self, m)
        with g.acting(a):
            t = g.terrain()
            if t is None or t.disabled or a.state.get("boat") is not None or \
                    getattr(g, "veh", None) is not None or getattr(g, "mount", None) is not None:
                return orig_input(self, m)
            tx0, ty0 = int(p.x // TILE), int(p.y // TILE)
            h0, climb0 = t.h(tx0, ty0), g._climb_at(tx0, ty0)
        try:
            tx1, ty1 = int(float(m["x"]) // TILE), int(float(m["y"]) // TILE)
        except (KeyError, TypeError, ValueError):
            return orig_input(self, m)
        with g.acting(a):
            up = t.h(tx1, ty1) - h0
            if (tx1, ty1) != (tx0, ty0) and up >= 2 and not climb0 and not g._climb_at(tx1, ty1) and \
                    not getattr(g, "fly", False):
                if self.conn:
                    self.conn.send({"t": "fix", "x": round(p.x, 1), "y": round(p.y, 1)})
                return None
        r = orig_input(self, m)
        with g.acting(a):
            tx2, ty2 = int(p.x // TILE), int(p.y // TILE)
            if (tx2, ty2) != (tx0, ty0):
                drop = h0 - t.h(tx2, ty2)
                if drop >= 2 and not climb0 and not g._climb_at(tx2, ty2) and not getattr(g, "fly", False):
                    g._fall(drop)
                g._walk_step(tx2, ty2)
        return r

    Host._input = _input
    orig_apply = ClientGame.apply_world

    def apply_world(self, m):
        orig_apply(self, m)
        rows = m.get("h39") if isinstance(m, dict) else None
        flat = m.get("h39f") if isinstance(m, dict) else None
        if rows or flat:
            d = int(m.get("depth", 0) or 0)
            if d != int(getattr(self, "depth", 0) or 0):
                return
            t = terrain_of(self.world if d else (getattr(self, "surface", None) or self.world))
            if t is not None and flat:                  # eski kayıtta düz kalan bölümler
                t.flat = {(int(c[0]), int(c[1])) for c in flat if isinstance(c, list) and len(c) == 2}
                t.invalidate()
                w = t.w
                w.__dict__.setdefault("dirty_chunks", set()).update(w.chunks)
            if t is not None and rows:
                t.apply_remote(rows)

    ClientGame.apply_world = apply_world
