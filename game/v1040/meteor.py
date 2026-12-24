"""1.0.0.4 göktaşları (kullanıcı: "Dünyanın belirli bölgelerine göktaşları düşebilir. Çarpma alanında özel cevherler ve
tehlikeli çevresel koşullar oluşur." · plan: "düşen taş, içinden nadir cevher").

* Yüzeyde 2–4 oyun gününde bir (Yıldız Düşen Ovalar'da daha sık) oyuncudan 14–34 karo uzağa düşer. Önce uyarı ve yön,
  altı saniye ateş topu, sonra çarpma: krater (arazi yüksekliği), kızgın zemin, göktaşı çekirdeği ve nadir cevherler.
* Krater yarım güne yakın kızgındır: içinde yanma hasarı, çevrede ağaçlar tutuşur; yağmur iki kat hızlı soğutur.
  Barışçıl ve Yaratıcı'da hasar yok. Köylere, oyuncunun yapılarına ve suya düşmez.
* Haritada işaretlenir, kayda yazılır; çok oyunculuda herkes görür (netsync40). Saf Python."""

import math

from ..config import TILE

FALL_T = 6.0
HOT_DAYS = 0.4
R = 4                       # krater yarıçapı (karo)
HOT_R = 3.6
MAX_KEEP = 12
DIRS = ("doğuya", "kuzeydoğuya", "kuzeye", "kuzeybatıya", "batıya", "güneybatıya", "güneye", "güneydoğuya")
RARE = (("starstone", 3), ("diamond", 2), ("ruby", 2), ("emerald", 2), ("sapphire", 2), ("gold_ore", 3), ("amethyst", 2))


def register():
    from ..nature import NATURE
    from .. import world as W
    if "meteor_core" in NATURE:
        return
    NATURE["meteor_core"] = {"name": "Göktaşı Çekirdeği", "type": "rock", "hp": 42, "block": True, "light": 90.0,
                             "drops": {"meteor_fragment": 4, "starstone": 1, "iron_ore": 3},
                             "info": "Gökten düşen taşın kızgın çekirdeği. İçinden nadir cevher çıkar."}
    W.OBJ_SPECS["meteor_core"] = {"hp": 42, "block": True}
    W.GLOW_KINDS.add("meteor_core")


def install(Game):
    from .. import biomes as B
    from ..world import BLOCKING_TILES
    from ..ores import ORE_KIND
    register()
    NO_LAND = {B.WATER, B.DEEP, B.LAVA, B.MARSH, B.ICE, B.MOUNTAIN, B.PEAK, B.CLIFF, B.POISON} | set(BLOCKING_TILES)

    def met40(self):
        d = self.__dict__.get("_met40")
        if d is None:
            d = self._met40 = {"next": self.day + self.time + 1.2 + self.rng.random() * 1.5, "fall": [], "craters": []}
        return d
    Game.met40 = met40

    def meteor_spot(self, x, y, r0=14, r1=34, tries=70):
        """Düşülecek düz ve boş yer: köy, yapı, su yok; zemin olabildiğince düz."""
        surf = self.surface
        t = self.terrain() if self.world is surf else None
        ptx, pty = int(x // TILE), int(y // TILE)
        placed = [(o["tx"], o["ty"]) for o in surf.objects.values() if not o["id"].startswith("g:") and
                  abs(o["tx"] - ptx) < r1 + 12 and abs(o["ty"] - pty) < r1 + 12]
        for n in range(tries):
            a = self.rng.uniform(0, math.tau)
            r = self.rng.uniform(r0, r1)
            tx, ty = int(ptx + math.cos(a) * r), int(pty + math.sin(a) * r)
            if any(surf.tile_at(tx + i, ty + j) in NO_LAND for i, j in
                   ((0, 0), (R, 0), (-R, 0), (0, R), (0, -R), (3, 3), (-3, 3), (3, -3), (-3, -3), (2, 0), (0, 2))):
                continue
            if any(abs(px - tx) <= R + 3 and abs(py - ty) <= R + 3 for px, py in placed):
                continue
            if t is not None and not t.disabled:
                if t._village_factor(tx, ty) < 1.0:
                    continue
                hs = [t.h(tx + i, ty + j) for i in range(-R - 1, R + 2, 1) for j in range(-R - 1, R + 2, 1)]
                if max(hs) - min(hs) > (0 if n < tries // 2 else 1) or min(hs) < -1 or max(hs) > 2:
                    continue
            return tx, ty
        return None
    Game.meteor_spot = meteor_spot

    def meteor_start(self, tx, ty, t=FALL_T):
        """Uyarı ve ateş topu; süre dolunca çarpar."""
        m = met40(self)
        m["fall"].append([int(tx), int(ty), float(t)])
        for a in self.all_actors():
            with self.acting(a):
                if self.depth or self.dead:
                    continue
                p = self.player
                dx, dy = (tx + 0.5) * TILE - p.x, (ty + 0.5) * TILE - p.y
                d = DIRS[int((math.degrees(math.atan2(dy, dx)) % 360 + 22.5) // 45) % 8]
                self.msg("Gökyüzünde bir ateş topu belirdi! %s düşüyor, uzak dur." % d.capitalize(), 4.5)
                self.sound("rumble")
    Game.meteor_start = meteor_start

    def meteor_impact(self, tx, ty):
        surf = self.surface
        rng = self.rng
        surf.ensure_chunks((tx + 0.5) * TILE, (ty + 0.5) * TILE, 1, 3, budget=99)
        from ..v1039.ground import terrain_of
        t = terrain_of(surf)
        base = t.h(tx, ty) if t is not None and not t.disabled else 0
        for j in range(-R - 1, R + 2):
            for i in range(-R - 1, R + 2):
                d = math.hypot(i, j)
                x, y = tx + i, ty + j
                if d > R + 0.7:
                    continue
                if surf.tile_at(x, y) in NO_LAND:
                    continue
                o = surf.obj_at(x, y)
                if o is not None and o["id"].startswith("g:") and d <= R:
                    surf.remove_object(o)
                if t is not None and not t.disabled:
                    lv = -2 if d < 1.5 else (-1 if d < 2.9 else (0 if d < 3.7 else 1))
                    if surf.obj_at(x, y) is None:
                        t.set_h(x, y, base + lv, "göktaşı", self.play_time)
                if d < 1.6:
                    surf.set_tile(x, y, B.BASALT)
                elif d < 3.0:
                    surf.set_tile(x, y, B.CRACKED if rng.random() < 0.6 else B.BASALT)
                elif d < R + 0.5:
                    surf.set_tile(x, y, B.ASH)
        if surf.can_place("meteor_core", tx, ty):
            surf.place("meteor_core", tx, ty)
        ring = [(i, j) for i in range(-3, 4) for j in range(-3, 4) if 1.3 < math.hypot(i, j) < 3.4]
        rng.shuffle(ring)
        pool = [o for o, w in RARE for _ in range(w) if o in ORE_KIND]
        kinds = ["meteor_rock"] * rng.randint(2, 3) + [ORE_KIND[rng.choice(pool)] for _ in range(rng.randint(2, 3))]
        done = []
        for i, j in ring:
            if not kinds:
                break
            if any(abs(i - a) + abs(j - b) < 2 for a, b in done) or not surf.can_place(kinds[0], tx + i, ty + j):
                continue
            surf.place(kinds.pop(0), tx + i, ty + j)
            done.append((i, j))
        for i in range(-R - 3, R + 4):                       # çevredeki birkaç ağaç tutuşur
            for j in range(-R - 3, R + 4):
                o = surf.obj_at(tx + i, ty + j)
                if o is not None and R < math.hypot(i, j) < R + 3 and rng.random() < 0.3:
                    self.ignite_any(o)
        m = met40(self)
        m["craters"].append([tx, ty, 1.0])
        del m["craters"][:-MAX_KEEP]
        self.add_marker("Göktaşı krateri", "meteor", tx, ty, 0)
        self.journal_event("Göktaşı düştü (Gün %d)" % self.day)
        cx, cy = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        for a in self.all_actors():
            with self.acting(a):
                if self.depth or self.dead:
                    continue
                p = self.player
                d = math.hypot(p.x - cx, p.y - cy) / TILE
                self.sound("meteor40" if d < 40 else "rumble")
                if d < 26:
                    self.quake40 = max(self.__dict__.get("quake40", 0.0), 0.9 * (1 - d / 30))
                if d < R + 1.5 and not harmless(self):
                    p.damage(34 * (1 - d / (R + 3)) + 8, "Göktaşı")
                if d <= R:                                 # çekirdeğin altında kalmasın
                    p.x, p.y = self._free_spot(self.world, tx + R + 2, ty) if hasattr(self, "_free_spot") else (p.x, p.y)
                self.msg("Göktaşı düştü! Krater haritada işaretli. Soğuyana kadar içi yakar.", 4.5)
        if self.depth == 0:
            for a in list(self.animals.animals):
                if a.alive and not a.pet and math.hypot(a.x - cx, a.y - cy) < R * TILE:
                    self._no_grudge40 = True
                    self.animals.hit(a, 30)
                    self._no_grudge40 = False
            for k, s in (("explosion", 3.2), ("dust", 3.0), ("fire", 1.8)):
                self.fx(k, cx, cy, s)
        return True
    Game.meteor_impact = meteor_impact

    def harmless(self):
        return bool(self.rules.get("creative")) or self.mode == "peaceful" or getattr(self, "ghost", False)

    def crater_heat(self, x, y):
        """0..1: bu noktadaki krater sıcaklığı (yalnız yüzey)."""
        best = 0.0
        for c in met40(self)["craters"]:
            if c[2] <= 0:
                continue
            d = math.hypot((c[0] + 0.5) * TILE - x, (c[1] + 0.5) * TILE - y) / TILE
            if d < HOT_R:
                best = max(best, c[2] * (1.0 - 0.45 * d / HOT_R))
        return best
    Game.crater_heat = crater_heat

    def meteor_second(self):
        from ..config import DAY_LENGTH
        m = met40(self)
        wet = 2.0 if getattr(self.health, "rain", 0) > 0.2 else 1.0
        for c in m["craters"]:
            if c[2] > 0:
                c[2] = max(0.0, c[2] - wet / (DAY_LENGTH * HOT_DAYS))
                if c[2] == 0.0:
                    for i in range(-3, 4):                     # soğudu: çatlaklar bazalta döner
                        for j in range(-3, 4):
                            if self.surface.tile_at(c[0] + i, c[1] + j) == B.CRACKED:
                                self.surface.set_tile(c[0] + i, c[1] + j, B.BASALT)
        if any(c[2] > 0 for c in m["craters"]):
            for a in self.all_actors():
                with self.acting(a):
                    if self.depth or self.dead or getattr(self, "fly", False):
                        continue
                    k = crater_heat(self, self.player.x, self.player.y)
                    if k > 0.05 and not harmless(self):
                        self.player.damage(1.0 + 2.6 * k, "Yanma")
                        if self.play_time - self.__dict__.get("_met_warn", -99) > 12:
                            self._met_warn = self.play_time
                            self.msg("Krater kızgın! Soğumasını bekle ya da çabuk çık.", 2.5)
        now = self.day + self.time
        if m["fall"] or now < m["next"] or not self.rules.get("meteors", True) or self.surface.gen_version == 1:
            return
        who = [a for a in self.all_actors() if self.actor_depth40(a) == 0 and not self.actor_state(a, "dead")]
        if not who:
            m["next"] = now + 0.05
            return
        p = self.actor_player(self.rng.choice(who))
        spot = self.meteor_spot(p.x, p.y)
        star = self.surface.biome_at(int(p.x // TILE), int(p.y // TILE)) == "starfall_fields"
        if spot is None:
            m["next"] = now + 0.04
            return
        m["next"] = now + (0.8 + self.rng.random() if star else 2.0 + self.rng.random() * 2.0)
        self.meteor_start(*spot)
    Game.meteor_second = meteor_second

    def actor_depth40(self, a):
        reg = getattr(self, "layer_runtimes", None)
        return reg.for_actor(a).depth if reg is not None else self.depth
    Game.actor_depth40 = actor_depth40

    _upd = Game.update

    def update(self, dt, mx=0.0, my=0.0, run=False):
        r = _upd(self, dt, mx, my, run)
        q = self.__dict__.get("quake40", 0.0)
        if q > 0:
            self.quake40 = max(0.0, q - dt)
        if not self.is_client:
            f = met40(self)["fall"]
            for it in list(f):
                it[2] -= dt
                if it[2] <= 0:
                    f.remove(it)
                    self.meteor_impact(it[0], it[1])
        return r
    Game.update = update

    _sec = Game._v050_second

    def _v050_second(self):
        _sec(self)
        if not self.is_client:
            self.meteor_second()
    Game._v050_second = _v050_second
    if not hasattr(Game, "is_client"):
        Game.is_client = False

    _ts, _fs = Game._to_save, Game.from_save.__func__

    def _to_save(self):
        d = _ts(self)
        m = met40(self)
        d["met40"] = {"next": round(m["next"], 4), "craters": [[c[0], c[1], round(c[2], 4)] for c in m["craters"]],
                      "fall": [[f[0], f[1], round(f[2], 2)] for f in m["fall"]]}
        return d
    Game._to_save = _to_save

    def from_save(cls, data):
        g = _fs(cls, data)
        s = data.get("met40")
        if isinstance(s, dict):
            m = met40(g)
            try:
                m["next"] = float(s.get("next", m["next"]))
                m["craters"] = [[int(c[0]), int(c[1]), float(c[2])] for c in s.get("craters", [])][-MAX_KEEP:]
                m["fall"] = [[int(c[0]), int(c[1]), float(c[2])] for c in s.get("fall", [])][:3]
            except (TypeError, ValueError, IndexError):
                pass
        return g
    Game.from_save = classmethod(from_save)
