"""1.0.0.3.9 Fizik (PLAN.md bölüm B; kullanıcı kararı 2026-12-23 13:26–13:28).

Kullanıcının istediği kadarı, fazlası yok:
* Akıntı: nehre düşen eşya suyun akış yönünde sürüklenir (batma, kırılma, ağırlık yok).
* Isı yalnız 2 karo yakınında: ağaçlar ve ahşap yapılar (duvar, kapı, çit, merdiven, destek kirişi) yalnız lav, yanan
  ağaç ya da yanan yapıya 2 karo veya daha yakınsa tutuşur; kamp ateşi evi yakmaz. "Yangın yayılır" dünya kuralı
  kapalıysa hiçbir şey tutuşmaz. Yağmur ve kanalla gelen su söndürür.
* Buz karo; ateş, yanan ağaç/yapı, yanan kamp ateşi, ocak ya da lava 2 karo veya daha yakınsa erir, suya döner.
* Alternatif çözümler: elde Meşale ile ahşap duvar ya da çite iki kez dokun → yakılır (ilk dokunuş sorar); basınç
  plakasının üstüne bırakılan ağır taş/cevher/külçe plakayı basılı tutar → yakındaki mekanik kapılar açık kalır;
  buzu ateşle eritip yol açmak; suyu kanalla yangına akıtmak (ground.py su akışı).
Malzeme sistemi, kırılma, çanta ağırlığı ve metal zırh ısınması yok (kullanıcı)."""

from ..config import TILE
from ..items import ITEMS

HEAT_R = 2                       # kullanıcı: "2 karodan yakın"
STRUCT_BURN = 10.0
WOOD_BURNABLE = ("wood_wall", "wood_door", "wood_fence", "ladder", "support_beam", "pit_rope")
TORCH_TARGETS = ("wood_wall", "wood_fence")
HEAT_OBJS = ("furnace", "stove", "oven", "ember_grill")
MELT_TIME = 8.0
SCAN_R = 16
HEAVY = ("stone", "iron_ore", "copper_ore", "tin_ore", "gold_ore", "silver_ore", "coal", "iron_ingot",
         "copper_ingot", "gold_ingot", "steel_ingot", "silver_ingot", "bronze_ingot", "gravel", "stone_brick")


def _B():
    from .. import biomes as B
    return B


class PhysicsMixin:
    def _phy39(self):
        st = self.world.__dict__.get("phy39")
        if st is None:
            st = self.world.__dict__["phy39"] = {"sburn": {}, "melt": {}, "held": {}}
        return st

    # ------------------------------------------------------------ ısı kaynakları
    def _lava_within(self, tx, ty, r=HEAT_R):
        B = _B()
        w = self.world
        for y in range(ty - r, ty + r + 1):
            for x in range(tx - r, tx + r + 1):
                if w.tile_at(x, y) == B.LAVA:
                    return True
        return False

    def _burning_within(self, tx, ty, r=HEAT_R, skip=None):
        w = self.world
        ids = set(self._fire_state()["burn"]) | set(self._phy39()["sburn"])
        for oid in ids:
            if oid == skip:
                continue
            o = w.objects.get(oid)
            if o is not None and abs(o["tx"] - tx) <= r and abs(o["ty"] - ty) <= r:
                return True
        return False

    def _flammable(self, o):
        from ..nature import TREE_KINDS
        return o is not None and (o["kind"] in TREE_KINDS or o["kind"] in WOOD_BURNABLE)

    # ------------------------------------------------------------ tutuşma
    def ignite_any(self, o, why=""):
        """Ağaç ise orman yangını sistemine, ahşap yapı ise yapı yangınına."""
        from ..nature import TREE_KINDS
        if o is None or not self.rules.get("fire_spread", True):
            return False
        if o["kind"] in TREE_KINDS:
            return self.ignite(o)
        if o["kind"] not in WOOD_BURNABLE:
            return False
        sb = self._phy39()["sburn"]
        if o["id"] in sb:
            return False
        sb[o["id"]] = STRUCT_BURN
        if why:
            self.msg(why, 2.5)
        self.sound("fire")
        return True

    def _heat_second(self):
        """Saniyede bir: yanan yapılar, 2 karo içinde yayılma, lavın yanındaki ahşap, buz erimesi, plakalar."""
        w = self.world
        st = self._phy39()
        rain = (getattr(self.health, "rain", 0.0) or 0.0) > 0.2 and not getattr(self, "depth", 0)
        p = self.player
        # yanan yapılar
        for oid in list(st["sburn"]):
            o = w.objects.get(oid)
            if o is None:
                st["sburn"].pop(oid, None)
                continue
            st["sburn"][oid] -= 3.0 if rain else 1.0
            x, y = (o["tx"] + 0.5) * TILE, (o["ty"] + 0.6) * TILE
            if hasattr(self, "fx"):
                self.fx("fire", x, y, 0.9)
            if self.rules.get("needs") and (p.x - x) ** 2 + (p.y - y) ** 2 < (TILE * 1.2) ** 2:
                p.damage(3 * self.rules.get("hazard_mult", 1.0), "Yangın")
            if not rain and self.rng.random() < 0.18:
                self._spread_from(o)
            if st["sburn"][oid] <= 0:
                st["sburn"].pop(oid, None)
                self._struct_burnout(o)
        if rain and st["sburn"]:
            st["sburn"].clear()
        # yanan ağaçlar da yakındaki ahşap yapıları tutuşturabilir (2 karo)
        for oid in list(self._fire_state()["burn"]):
            o = w.objects.get(oid)
            if o is not None and not rain and self.rng.random() < 0.12:
                self._spread_from(o, structs_only=True)
        # lav: 2 karo içindeki ağaç ve ahşap yapılar
        if self.rules.get("fire_spread", True) and not rain:
            ptx, pty = int(p.x // TILE), int(p.y // TILE)
            for ty in range(pty - SCAN_R, pty + SCAN_R + 1):
                for tx in range(ptx - SCAN_R, ptx + SCAN_R + 1):
                    o = w.obj_at(tx, ty)
                    if o is not None and self._flammable(o) and o["id"] not in st["sburn"] and \
                            o["id"] not in self._fire_state()["burn"] and self._lava_within(tx, ty) and \
                            self.rng.random() < 0.15:
                        self.ignite_any(o, "Lavın yanındaki ahşap tutuştu!")
        self._melt_second()
        self._plates_second()

    def _spread_from(self, o, structs_only=False):
        if not self.rules.get("fire_spread", True):
            return
        from ..nature import TREE_KINDS
        w = self.world
        cand = []
        for y in range(o["ty"] - HEAT_R, o["ty"] + HEAT_R + 1):
            for x in range(o["tx"] - HEAT_R, o["tx"] + HEAT_R + 1):
                n = w.obj_at(x, y)
                if n is None or n is o or not self._flammable(n):
                    continue
                if structs_only and n["kind"] in TREE_KINDS:
                    continue
                cand.append(n)
        if cand:
            self.ignite_any(self.rng.choice(cand))

    def _struct_burnout(self, o):
        w = self.world
        tx, ty = o["tx"], o["ty"]
        w.remove_object(o)
        if w.obj_at(tx, ty) is None and not w.tile_blocked(tx, ty):
            w.place("ash_pile", tx, ty)
        w.spawn_drop(["charcoal" if "charcoal" in ITEMS else "coal", 1], (tx + 0.5) * TILE, (ty + 0.5) * TILE)
        self.msg("Ahşap yapı yanıp kül oldu.", 2)

    # ------------------------------------------------------------ buz erimesi
    def _heat_points(self):
        """Oyuncunun çevresinde ısı veren karolar: yanan ağaç/yapı, yanan kamp ateşi, ocaklar, lav."""
        B = _B()
        w = self.world
        p = self.player
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        pts = []
        burning = set(self._fire_state()["burn"]) | set(self._phy39()["sburn"])
        for ty in range(pty - SCAN_R, pty + SCAN_R + 1):
            for tx in range(ptx - SCAN_R, ptx + SCAN_R + 1):
                if w.tile_at(tx, ty) == B.LAVA:
                    pts.append((tx, ty))
                    continue
                o = w.obj_at(tx, ty)
                if o is None:
                    continue
                if o["id"] in burning or o["kind"] in HEAT_OBJS or \
                        (o["kind"] == "campfire" and o.get("state") == "lit"):
                    pts.append((tx, ty))
        return pts

    def _melt_second(self):
        B = _B()
        w = self.world
        st = self._phy39()["melt"]
        hot = self._heat_points()
        seen = set()
        for hx, hy in hot:
            for y in range(hy - HEAT_R, hy + HEAT_R + 1):
                for x in range(hx - HEAT_R, hx + HEAT_R + 1):
                    if (x, y) in seen or w.tile_at(x, y) != B.ICE or w.obj_at(x, y) is not None:
                        continue
                    seen.add((x, y))
                    k = "%d,%d" % (x, y)
                    st[k] = st.get(k, 0.0) + 1.0
                    if st[k] >= MELT_TIME:
                        st.pop(k, None)
                        w.set_tile(x, y, B.WATER)
                        if hasattr(self, "burst"):
                            self.burst((x + 0.5) * TILE, (y + 0.5) * TILE, (0.7, 0.85, 1.0), 4)
                        if not self.__dict__.get("_melt39_msg"):
                            self._melt39_msg = True
                            self.msg("Buz ısının yanında eriyip suya döndü.", 2.5)
        for k in list(st):
            x, y = (int(s) for s in k.split(","))
            if (x, y) not in seen:
                st[k] = st[k] - 0.5
                if st[k] <= 0:
                    st.pop(k, None)

    # ------------------------------------------------------------ basınç plakası + ağır taş
    def _plates_second(self):
        w = self.world
        held = self._phy39()["held"]
        on = {}
        for d in w.drops:
            if d.get("item") not in HEAVY or d.get("n", 0) <= 0:
                continue
            tx, ty = int(d["x"] // TILE), int(d["y"] // TILE)
            o = w.obj_at(tx, ty)
            if o is not None and o["kind"] == "pressure_plate":
                on[o["id"]] = (tx, ty)
        for oid, (tx, ty) in on.items():
            if oid not in held:
                self.msg("Basınç plakası taşın ağırlığıyla basılı: yakındaki mekanik kapılar açık kalır.", 3)
                self.sound("trap")
        held.clear()
        held.update({k: list(v) for k, v in on.items()})

    def _hold_doors(self):
        w = self.world
        for oid, (tx, ty) in self._phy39()["held"].items():
            for y in range(ty - 3, ty + 4):
                for x in range(tx - 3, tx + 4):
                    d = w.obj_at(x, y)
                    if d is not None and d["kind"] == "mech_door":
                        d["data"]["lock"] = 0
                        d["state"] = "open"

    # ------------------------------------------------------------ meşale ile ahşap engel yakma
    def torch_burn_action(self):
        it = self.selected_item()
        if it != "torch" or self.busy39():
            return False
        o = self.find_target_object()
        if o is None or o["kind"] not in TORCH_TARGETS:
            return False
        if o["id"] in self._phy39()["sburn"]:
            return True
        ask = self.__dict__.get("_torch39")
        now = self.play_time
        if not ask or ask[0] != o["id"] or now - ask[1] > 3.0:
            self._torch39 = (o["id"], now)
            self.msg("Meşaleyle yakmak için 3 sn içinde tekrar dokun.", 2.5)
            self.player.action_cd = 0.6
            return True
        self._torch39 = None
        if not self.rules.get("fire_spread", True):
            self.msg("Bu dünyada yangın kapalı (dünya kuralı).", 2.5)
            return True
        self.ignite_any(o, "Ahşap engel tutuştu.")
        self.player.action_cd = 0.4
        return True

    # ------------------------------------------------------------ akıntı
    def drift_drops(self, dt):
        w = self.world
        if getattr(self, "depth", 0) or not hasattr(w, "river_flow"):
            return
        from ..liquids import CURRENT_SPEED
        for d in w.drops:
            if d.get("n", 0) <= 0:
                continue
            fl = w.river_flow(int(d["x"] // TILE), int(d["y"] // TILE))
            if fl is None:
                continue
            nx = d["x"] + fl[0] * CURRENT_SPEED * 0.8 * dt
            ny = d["y"] + fl[1] * CURRENT_SPEED * 0.8 * dt
            if not w.collides(nx, ny, 4, swim=True):
                d["x"], d["y"] = nx, ny

    def phy_dump(self):
        st = self.world.__dict__.get("phy39")
        return {"sburn": dict(st["sburn"])} if st and st["sburn"] else {}


def install(Game):
    for k, v in PhysicsMixin.__dict__.items():
        if not k.startswith("__"):
            setattr(Game, k, v)

    orig_ext = Game.extinguish_at

    def extinguish_at(self, tx, ty, r=1):
        out = orig_ext(self, tx, ty, r)
        sb = self._phy39()["sburn"]
        n = 0
        for oid in list(sb):
            o = self.world.objects.get(oid)
            if o is not None and abs(o["tx"] - tx) <= r and abs(o["ty"] - ty) <= r:
                sb.pop(oid, None)
                n += 1
        if n and not out:
            self.msg("Yangını söndürdün.", 2)
        return out + n

    Game.extinguish_at = extinguish_at

    orig_mech = Game._update_mechanics

    def _update_mechanics(self, dt):
        orig_mech(self, dt)
        st = self.world.__dict__.get("phy39")
        if st and st["held"]:
            self._hold_doors()

    Game._update_mechanics = _update_mechanics

    orig_interact = Game.interact

    def interact(self):
        if not self.dead and self.player.action_cd <= 0 and self.build is None and self.torch_burn_action():
            return
        return orig_interact(self)

    Game.interact = interact

    orig_update = Game.update

    def update(self, dt, mx=0.0, my=0.0, run=False):
        orig_update(self, dt, mx, my, run)
        if getattr(self, "is_client", False) or self.dead:
            return
        self.drift_drops(min(dt, 0.1))
        self._p39 = getattr(self, "_p39", 0.0) + min(dt, 0.1)
        if self._p39 >= 1.0:
            self._p39 = 0.0
            self._heat_second()

    Game.update = update

    orig_dump = Game.fires_dump

    def fires_dump(self):
        d = orig_dump(self)
        extra = self.phy_dump()
        if extra:
            d["s39"] = extra["sburn"]
        return d

    Game.fires_dump = fires_dump
    orig_load = Game.fires_load

    def fires_load(self, d):
        orig_load(self, d)
        if isinstance(d, dict) and isinstance(d.get("s39"), dict):
            self._phy39()["sburn"] = {k: float(v) for k, v in d["s39"].items()
                                      if isinstance(v, (int, float))}

    Game.fires_load = fires_load
