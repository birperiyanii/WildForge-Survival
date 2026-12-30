"""1.0.0.4.3 yapı blokları (veri: blocks_data.py; kullanıcı kararları 2026-12-28 00:20-01:06).

* 22 yeni malzeme (metal plaka 7 madenden) + 14 malzemede 5 desen + buz ve reçineye 3'er görünüş. Hepsinden zemin,
  duvar bloğu, ince duvar, çit, çatı, sütun, basamak; pencere ve bahçe kapısı yalnız odun ve taş çeşitlerinden.
* Yeni parçalar: Pencere (ışık geçirir, duvar sayılır), Sütun (yanındaki toprağı tutar), Basamak (iki seviyelik
  farkta yürüyerek çıkılır), Bahçe Kapısı (çit için açılır kapı).
* İşlevler: Buz zemin kaygan, Bal zemin düşmanı yavaşlatır, Balçık zıplatır ve düşmeyi yumuşatır, Saman düşme
  hasarını önler ve ot yiyenleri çeker, Balmumu uzun yanar, Işık Bloğu aydınlatır, Cam/Reçine/Buz saydam.
* Malzemesi seçilen parça kaldırılınca malzemesi geri verilir."""

import math

from ..config import TILE
from ..items import ITEMS
from .blocks_data import MAT, PAT_MATS, variants

WINDOW, PILLAR, STEP, GATE = "wood_window", "wood_pillar", "wood_step", "garden_gate"
NEW_PIECES = {
    WINDOW: ("Pencere", "Işık geçirir, duvar sayılır. Malzemesi inşa çubuğundan seçilir.", {"wood": 4, "glass": 1}, 1, 18),
    PILLAR: ("Sütun", "Tavanı taşıyan direk; yanındaki kazılmış toprak çökmez.", {"wood": 3}, 1, 22),
    STEP: ("Basamak", "İki seviyelik farkta bile zıplamadan çıkarsın.", {"wood": 2}, 1, 14),
    GATE: ("Bahçe Kapısı", "Çitin arasına konur, dokununca açılır kapanır.", {"wood": 4, "rope": 1}, 1, 14),
}
MATV = variants()                                    # desenli ve özel görünüşlüler
TABS = (("odun", "Odun"), ("tas", "Taş"), ("blok", "Blok"), ("metal", "Metal"))
BASE_OF = {}                                         # malzeme -> taban malzeme (işlevler tabandan gelir)
ANIMAL_EAT = ("herb", "graze")


def base_mat(m):
    return BASE_OF.get(m, m)


def tab_of(m):
    """Malzeme Penceresi sekmesi."""
    from ..woods import WOOD_GROUP
    if m in WOOD_GROUP:
        return "odun"
    b = base_mat(m)
    return MAT[b][2] if b in MAT else "tas"


def all_mats():
    from ..woods import WOOD_GROUP
    from ..v1037 import materials as M
    return list(WOOD_GROUP) + [m for m in M.MATS if not m.startswith("rk_")]


def allowed(piece, mat):
    """Bu parça bu malzemeden yapılır mı?"""
    from ..v1037 import materials as M
    from ..woods import WOOD_GROUP
    if mat is None or mat in WOOD_GROUP:
        return True
    if piece in (WINDOW, GATE):
        return tab_of(mat) == "tas"
    return piece in M.MAT_PIECES


LIT = {"blk_light": 130.0, "blk_star": 58.0}               # ışık veren bloklar (yarıçap)


def register():
    from .. import equipment as EQ, game_state as GS, world as WD
    from ..v1037 import materials as M
    from ..v1039 import blocks as B
    if WINDOW in ITEMS:
        return
    for iid, (nm, desc) in (("resin", ("Reçine", "Çamı baltayla kesince akar. Reçine Bloğu ve Zift yapılır.")),
                            ("beeswax", ("Balmumu", "Arı kovanından çıkar. Mum ve Balmumu Bloğu yapılır."))):
        if iid not in ITEMS:
            EQ._reg_item(iid, {"name": nm, "cat": "resource", "stack": 50, "material": True, "value": 3, "desc": desc})
    ITEMS["resin"]["desc"] = "Çamı baltayla kesince akar. Reçine Bloğu yapılır."
    for m, (name, piece, tab, hits, _pal, needs, n, desc) in MAT.items():
        EQ._reg_item(m, {"name": name, "cat": "resource", "stack": 50, "material": True, "value": 3, "block43": tab,
                         "desc": desc + (" İnşada malzeme olarak seçilir." if tab != "metal" else " İnşada malzemedir.")})
        if needs:
            EQ._reg_recipe("cut_" + m, m, needs, "stonecutter", 2.0, n)
        M.MATS[m] = piece
        M.MAT_HITS[m] = hits
    for m, (name, src, p) in MATV.items():
        BASE_OF[m] = src if src in MAT else src
        EQ._reg_item(m, {"name": name, "cat": "resource", "stack": 50, "material": True, "value": 3, "block43": "tas",
                         "desc": "Taş Kesme Tezgâhı'nda kesilmiş görünüş. İnşada malzeme olarak seçilir."})
        EQ._reg_recipe("cut_" + m, m, {PAT_MATS[src][1]: 1}, "stonecutter", 1.0, 1)
        M.MATS[m] = name
        M.MAT_HITS[m] = MAT[src][3] if src in MAT else {"stone": 2.0, "sandstone": 1.6, "obsidian": 3.0,
                                                        "starstone": 3.0}[src]
    M.MAT_PIECES = tuple(M.MAT_PIECES) + (PILLAR, STEP, WINDOW, GATE)
    M.PIECE_NAMES.update({k: v[0] for k, v in NEW_PIECES.items()})
    at = GS.BUILD_PIECES.index("wood_roof") + 1
    for k, (name, desc, needs, n, hp) in NEW_PIECES.items():
        EQ._reg_item(k, {"name": name, "cat": "placeable", "stack": 30, "place": k, "desc": desc, "value": 5})
        WD.OBJ_SPECS[k] = {"hp": hp, "block": k != STEP}
        WD.STRUCTURES.add(k)
        EQ._reg_recipe(k, k, needs, "workbench", 2.0, n)
        GS.BUILD_PIECES.insert(at, k)
        at += 1
    WD.ROTATABLE.add(GATE)
    from ..v1039 import physics as P
    P.WOOD_BURNABLE = tuple(P.WOOD_BURNABLE) + (WINDOW, PILLAR, STEP, GATE, B.BLOCK)
    # reçine: çam türlerinden
    from ..nature import NATURE
    for k in ("pine_snow", "fir_snow", "small_pine"):
        NATURE[k].setdefault("bonus", {})["resin"] = (0.5, 1)


def install(Game):
    register()
    from .. import game_state as GS
    from ..world import World
    from ..v1037 import materials as M
    from ..v1039 import physics as P
    from ..woods import WOOD_GROUP

    def fmat(self, tx, ty):
        """Karodaki zeminin taban malzemesi."""
        o = self.floor_at(tx, ty)
        return base_mat((o.get("data") or {}).get("wood")) if o is not None else None
    World.floor_mat = fmat

    # ------------------------------------------------------------ inşa
    _cost = Game.build_cost

    def build_cost(self, item_id):
        mat = (self.build or {}).get("wood")
        if mat in M.MATS and not allowed(item_id, mat):
            self.build["wood"] = None
            try:
                return _cost(self, item_id)
            finally:
                self.build["wood"] = mat
        return _cost(self, item_id)
    Game.build_cost = build_cost
    _uses = Game.build_uses_wood

    def build_uses_wood(self, item_id):
        mat = (self.build or {}).get("wood")
        return _uses(self, item_id) and (mat is None or allowed(item_id, mat))
    Game.build_uses_wood = build_uses_wood

    def build_set_mat(self, mat):
        """Malzeme Penceresi'nden seçim; son kullanılan 5 malzeme üstte tutulur."""
        if self.build is None or (mat is not None and mat not in WOOD_GROUP and mat not in M.MATS):
            return False
        self.build["wood"] = mat
        if mat is not None:
            self.recent43 = [mat] + [m for m in self.__dict__.get("recent43", []) if m != mat][:4]
        return True
    Game.build_set_mat = build_set_mat
    Game.recent43 = []
    _dem = Game._demolish

    def _demolish(self, obj):
        mat = (obj.get("data") or {}).get("wood")
        from .woods43 import FURNITURE, fur_id
        if obj["kind"] in FURNITURE and mat and mat != "wood":        # mobilya kendi odunuyla geri gelir
            iid = fur_id(obj["kind"], mat)
            have = self.inventory.count(obj["kind"])
            r = _dem(self, obj)
            if r and self.inventory.count(obj["kind"]) > have:
                self.inventory.remove(obj["kind"], 1)
                if self.inventory.add(iid, 1):
                    self.world.spawn_drop([iid, 1], self.player.x, self.player.y, delay=0.4)
            else:
                for d in self.world.drops[::-1]:
                    if d["item"] == obj["kind"]:
                        d["item"] = iid
                        break
            return r
        r_ = self.recipe_by_id.get(obj["kind"])
        if mat is None or mat == "wood" or r_ is None or "wood" not in r_["needs"] or obj["kind"] in GS.STORAGE:
            return _dem(self, obj)
        self.world.remove_object(obj)
        cx, cy = (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE
        for k, v in r_["needs"].items():
            n = max(1, v // r_["n"])
            left = self.inventory.add(mat if k == "wood" else k, n)
            if left:
                self.world.spawn_drop([mat if k == "wood" else k, left], cx, cy, delay=0.4)
        self.burst(cx, cy, (0.6, 0.45, 0.3), 6)
        self.msg("%s kaldırıldı, malzemesi geri verildi." % M.piece_label(obj["kind"], mat), 1.5)
        self.sound("crumble")
        return True
    Game._demolish = _demolish

    # ------------------------------------------------------------ dünya: kapı, duvar sayılma, çit bağlantısı, ışık
    _blk = World.obj_blocks

    def obj_blocks(self, obj):
        if obj["kind"] == GATE and obj["state"] == "open":
            return False
        return _blk(self, obj)
    World.obj_blocks = obj_blocks
    _fence = World.fence_mask

    def fence_mask(self, tx, ty):
        m = _fence(self, tx, ty)
        out = []
        for i, (x, y) in enumerate(((tx - 1, ty), (tx + 1, ty), (tx, ty - 1), (tx, ty + 1))):
            o = self.obj_at(x, y)
            out.append(bool(m[i] or (o and o["kind"] == GATE)))
        return tuple(out)
    World.fence_mask = fence_mask
    _mask = World.wall_mask

    def wall_mask(self, tx, ty):
        m = _mask(self, tx, ty)
        out = []
        for i, (x, y) in enumerate(((tx - 1, ty), (tx + 1, ty), (tx, ty - 1), (tx, ty + 1))):
            o = self.obj_at(x, y)
            out.append(bool(m[i] or (o and o["kind"] in (WINDOW, PILLAR))))
        return tuple(out)
    World.wall_mask = wall_mask

    def enclosed(self, tx, ty, limit=150):
        """Kapalı alan: duvar bloğu, pencere ve sütun da duvar sayılır (1.0.0.4.3; öncesinde yalnız ince duvar)."""
        from ..world import BLOCKING_TILES
        from ..v1039.blocks import BLOCK
        walls = ("wood_wall", "wood_door", BLOCK, WINDOW, PILLAR)
        seen = {(tx, ty)}
        stack = [(tx, ty)]
        while stack:
            x, y = stack.pop()
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if (nx, ny) in seen:
                    continue
                o = self.obj_at(nx, ny)
                if o and o["kind"] in walls and self.obj_blocks(o):
                    continue
                if self.tile_at(nx, ny) in BLOCKING_TILES:
                    return False, len(seen)
                seen.add((nx, ny))
                if len(seen) > limit:
                    return False, len(seen)
                stack.append((nx, ny))
        return True, seen
    World.enclosed = enclosed
    _light = World.light_sources

    def light_sources(self):
        for q in _light(self):
            yield q
        ids = self.__dict__.get("lit43")
        if ids is None or self.__dict__.get("_lit43_n") != self.next_id:
            ids = self.lit43 = [o["id"] for o in self.objects.values()
                                if base_mat((o.get("data") or {}).get("wood")) in LIT]
            self._lit43_n = self.next_id
            self._lit43_g = None
        if self.__dict__.get("_lit43_g") is None:      # yan yana parlayan parçalar tek ışık sayılır (ışık sınırı dolmasın)
            grp = {}
            for oid in ids:
                o = self.objects.get(oid)
                if o is not None:
                    m = base_mat((o.get("data") or {}).get("wood"))
                    if m in LIT:
                        grp.setdefault((m, o["tx"] // 3, o["ty"] // 3), []).append((o["tx"] + 0.5, o["ty"] + 0.5))
            out = []
            for (m, _a, _b), ps in grp.items():
                cx, cy = sum(q[0] for q in ps) / len(ps), sum(q[1] for q in ps) / len(ps)
                far = max(((q[0] - cx) ** 2 + (q[1] - cy) ** 2) ** 0.5 for q in ps)
                out.append((cx * TILE, cy * TILE, LIT[m] + far * TILE))
            self._lit43_g = (len(ids), out)
        for q in self._lit43_g[1]:
            yield q
    World.light_sources = light_sources
    _confirm = Game.build_confirm

    def build_confirm(self):
        r = _confirm(self)
        if r:
            self.world.__dict__.pop("lit43", None)
            self.world.__dict__.pop("_lit43_g", None)
        return r
    Game.build_confirm = build_confirm
    _io = Game._interact_object

    def _interact_object(self, obj):
        k = obj["kind"]
        if k == GATE:
            if self._demolish_tool() and self._try_demolish(obj):
                return None
            self.toggle_door(obj)
            self.sound("open")
            return None
        if k in (WINDOW, PILLAR, STEP):
            if not self._try_demolish(obj):
                self.msg(M.piece_label(k, (obj.get("data") or {}).get("wood")), 1.2)
            return None
        return _io(self, obj)
    Game._interact_object = _interact_object

    # ------------------------------------------------------------ zemin işlevleri
    _move = Game._move_player

    def _move_player(self, dt, mx, my):
        p = self.player
        w = self.world
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        m = w.floor_mat(tx, ty) if w.floors else None
        if m == "blk_ice" and not getattr(self, "fly", False) and self.boat is None:
            return self._move_on_ice(dt, mx, my)
        if m == "blk_slime" and (mx or my) and self.__dict__.get("_bounce43") != (tx, ty):
            self._bounce43 = (tx, ty)
            self.hop43 = 0.35                            # çizimde zıplama; geçilen her balçık karosunda bir kez
            self.sound("bounce43")
        elif m != "blk_slime":
            self._bounce43 = None
        hop = self.__dict__.get("hop43", 0.0)
        if hop > 0:
            self.hop43 = max(0.0, hop - dt)
            mx, my = mx * 1.7, my * 1.7
        return _move(self, dt, mx, my)
    Game._move_player = _move_player
    _fall = Game._fall

    def _fall_(self, drop):
        p = self.player
        m = self.world.floor_mat(int(p.x // TILE), int(p.y // TILE))
        o = self.world.obj_at(int(p.x // TILE), int(p.y // TILE))
        if m in ("blk_straw", "blk_slime") or (o and o["kind"] == STEP):
            if m == "blk_slime":
                self.hop43 = 0.5
            self.sound("fall")
            return None
        return _fall(self, drop)
    Game._fall = _fall_
    # basamak: iki seviyelik fark yürüyerek çıkılır
    from ..v1039 import ground as G
    _climb = Game._climb_at

    def _climb_at(self, tx, ty):
        o = self.world.obj_at(tx, ty)
        return bool(o and o["kind"] == STEP) or _climb(self, tx, ty)
    Game._climb_at = _climb_at
    G.SLOPE_KINDS = tuple(G.SLOPE_KINDS) + (STEP,)
    _sup = Game._supported

    def _supported(self, tx, ty):
        if _sup(self, tx, ty):
            return True
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                o = self.world.obj_at(tx + dx, ty + dy)
                if o and o["kind"] == PILLAR:
                    return True
        return False
    Game._supported = _supported

    # ------------------------------------------------------------ yangın: taş, metal, cam yanmaz; balmumu uzun yanar
    _fl = Game._flammable

    def _flammable(self, o):
        if o is None:
            return False
        m = base_mat((o.get("data") or {}).get("wood"))
        if m in M.MATS:
            return m in ("blk_wax", "blk_straw", "blk_wool", "blk_resin") and o["kind"] in P.WOOD_BURNABLE
        return _fl(self, o)
    Game._flammable = _flammable
    _ign = Game.ignite_any

    def ignite_any(self, o, why=""):
        if o is not None and (o.get("data") or {}).get("wood") in M.MATS and not self._flammable(o):
            return False
        r = _ign(self, o, why)
        if r and o is not None and base_mat((o.get("data") or {}).get("wood")) == "blk_wax":
            sb = self._phy39()["sburn"]
            if o["id"] in sb:
                sb[o["id"]] = P.STRUCT_BURN * 6
        return r
    Game.ignite_any = ignite_any

    # ------------------------------------------------------------ canlılar: bal yavaşlatır, saman yenir
    from ..entities import AnimalManager
    _mv = AnimalManager._move

    def amove(self, a, dt):
        w = self.game.world
        if w.floors and not a.ambient and w.floor_mat(int(a.x // TILE), int(a.y // TILE)) == "blk_honey":
            vx, vy = a.vx, a.vy
            a.vx, a.vy = vx * 0.35, vy * 0.35
            try:
                return _mv(self, a, dt)
            finally:
                a.vx, a.vy = vx, vy
        return _mv(self, a, dt)
    AnimalManager._move = amove
    _dig = Game._dig

    def _dig43(self, tx, ty, tool):
        t = self.terrain()
        h = t.h(tx, ty) if t is not None and not t.disabled else 0
        r = _dig(self, tx, ty, tool)
        if t is not None and not t.disabled and t.h(tx, ty) < h:
            v = self.ench_held("treasure_nose")
            if v and self.rng.random() < v * 0.5:            # Gömü Kokusu
                it, n = self.rng.choice((("clay", 1), ("bone", 1), ("fiber", 2), ("coin", 3), ("copper_ore", 1),
                                         ("iron_ore", 1), ("amethyst", 1)))
                if it in ITEMS:
                    self._give_or_drop({it: n}, (tx + 0.5) * TILE, (ty + 0.5) * TILE)
        return r
    Game._dig = _dig43


def eats_straw(game, a):
    """Ot yiyen aç canlı yakındaki saman bloğunu yer (farming43 saniyede bir çağırır)."""
    w = game.world
    tx, ty = int(a.x // TILE), int(a.y // TILE)
    for y in range(ty - 2, ty + 3):
        for x in range(tx - 2, tx + 3):
            for o in (w.obj_at(x, y), w.floor_at(x, y)):
                if o and base_mat((o.get("data") or {}).get("wood")) == "blk_straw" and \
                        math.hypot(x - tx, y - ty) <= 2:
                    return o
    return None
