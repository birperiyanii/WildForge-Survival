"""v0.4.0 köy yaşamı (oyun tarafı): keşif, NPC oluşturma ve günlük rutin, köy savunması, oyuncu katkıları ve
köy gelişimi, ticaret, görevler, kayıt. Game sınıfına VillageMixin olarak eklenir.

Performans: yalnızca oyuncuya yakın (aktif) köylerin NPC'leri güncellenir; rutin hedefleri saatlik seçilir,
hareket basit yönelme + çarpışmadır. Köy başına en fazla 7 NPC."""

import math
import random
import zlib

from .config import TILE, DAY_LENGTH
from . import npc_needs
from .entities import HOSTILE_AI
from .items import ITEMS
from .villages import villages_near_tile, layout, STYLES, COMMUNITIES, V_RADIUS, GUARD_R
from .npcs import (NPC, PROFS, new_npc, restock, buy_price, sell_price, will_buy, make_quest, greet_line, event_line, news_line, chat_line, self_line, COIN)

LEVEL_POINTS = [0, 0, 60, 160, 320]          # seviye için gereken toplam puan (index = seviye)
PROJECTS = {2: {"wood": 25, "stone": 15}, 3: {"wood": 30, "stone": 25, "iron_ingot": 4},
            4: {"stone": 40, "wood": 30, "iron_ingot": 6}}
PROJECT_NAMES = {2: "Pazar yeri ve yeni ev", 3: "İkinci gözetleme kulesi ve atölyeler", 4: "Taş yollar ve fenerler"}
LEVEL_PERKS = {1: "Temel ticaret, bekçi, ilk evler.", 2: "Yeni ev ve sakin, sancak, nadir mallar (eyer), çit.",
               3: "İkinci kule, daha iyi stok ve %5 indirim, yeni meslek.",
               4: "Fenerler, en nadir mallar, %10 indirim, köy dostu unvanı."}
NEED_POOL = {
    "default": [("wood", 20), ("stone", 15), ("fiber", 15), ("cooked_meat", 4), ("rope", 4), ("berry", 10),
                ("bowl_water", 4), ("hide", 3), ("coal", 5)],
    "oasis": [("bowl_water", 6), ("boiled_water", 4), ("cactus_flesh", 6), ("rope", 4), ("cloth", 3)],
    "cabin": [("wood", 30), ("cooked_meat", 5), ("hide", 4), ("leather", 2)],
    "mountain": [("coal", 8), ("cooked_meat", 5), ("wood", 20), ("iron_ore", 5)],
    "stilt": [("wood", 25), ("rope", 6), ("raw_fish", 5), ("clay", 6)],
    "ash": [("bowl_water", 6), ("boiled_water", 4), ("cloth", 3), ("raw_meat", 4)],
    "glow": [("moss", 8), ("flower", 8), ("crystal_shard", 2), ("mushroom", 6)],
}
NPC_SPEED = 52.0
ACTIVE_DIST = (V_RADIUS + 34) * TILE
MAX_QUESTS = 3


def shash(*parts):
    """Süreçten bağımsız (PYTHONHASHSEED'den etkilenmeyen) kararlı karma: aynı seed = aynı köylüler."""
    return zlib.crc32(repr(parts).encode("utf-8")) & 0x7FFFFFFF


def _d2(ax, ay, bx, by):
    return (ax - bx) ** 2 + (ay - by) ** 2


class VillageMixin:
    def _init_villages(self, data=None):
        data = data or {}
        self.vstates = {}
        self.npcs = {}
        self.active_npcs = []
        self.quests = {"active": [], "done": int(data.get("quests", {}).get("done", 0))}
        self.ui_request = None
        self.mount = None
        self.last_attacker = None
        self._vt = 0.0
        self._vt_slow = 0.0
        self._lays = {}
        for vid, st in (data.get("states") or {}).items():
            if not isinstance(st, dict):
                continue
            st.setdefault("events", {})
            st.setdefault("needs", [])
            st.setdefault("donated", {})
            st.setdefault("project", {})
            st.setdefault("watered", {})
            npcs = st.get("npcs", [])
            st["npcs"] = [n["id"] for n in npcs if isinstance(n, dict) and n.get("prof") in PROFS]
            self.vstates[vid] = st
            for n in npcs:
                if isinstance(n, dict) and n.get("prof") in PROFS:
                    self.npcs[n["id"]] = NPC(n)
        for q in data.get("quests", {}).get("active", []):
            if isinstance(q, dict) and "type" in q:
                self.quests["active"].append(q)
        surf = getattr(self, "surface", self.world)
        surf.__dict__.setdefault("vlevels", {}).update({vid: int(st.get("level", 1)) for vid, st in
                                                        self.vstates.items()})

    def villages_dump(self):
        states = {}
        for vid, st in self.vstates.items():
            s = dict(st)
            s["npcs"] = [self.npcs[i].dump() for i in st["npcs"] if i in self.npcs]
            states[vid] = s
        return {"states": states, "quests": self.quests}

    # -------------------------------------------------------------- yardımcılar
    def lay_of(self, vid):
        lay = self._lays.get(vid)
        if lay is None:
            surf = getattr(self, "surface", self.world)
            vx, vy = (int(x) for x in vid.split(":"))
            from .villages import village_at
            v = village_at(surf, vx, vy)
            lay = layout(surf, v) if v else None
            self._lays[vid] = lay
        return lay

    def npc_by_id(self, nid):
        return self.npcs.get(nid)

    def village_here(self, r_extra=0):
        """Oyuncunun içinde bulunduğu köy (lay, state) ya da (None, None)."""
        if getattr(self, "depth", 0) != 0:
            return None, None
        p = self.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        for vid, st in self.vstates.items():
            lay = self.lay_of(vid)
            if lay and _d2(tx, ty, lay["v"]["cx"], lay["v"]["cy"]) <= (V_RADIUS + 3 + r_extra) ** 2:
                return lay, st
        return None, None

    def npc_in_front(self, r=34):
        fx, fy = self.front_point(18)
        best, bd = None, r * r
        for n in self.active_npcs:
            if n.inside:
                continue
            d = min(_d2(n.x, n.y, fx, fy), _d2(n.x, n.y, self.player.x, self.player.y) * 1.4)
            if d < bd:
                best, bd = n, d
        return best

    # -------------------------------------------------------------- güncelleme
    def update_villages(self, dt):
        if getattr(self, "depth", 0) != 0:
            self.active_npcs = []
            return
        self._vt -= dt
        if self._vt <= 0:
            self._vt = 0.5
            self._scan_villages()
        for n in self.active_npcs:
            lay = self.lay_of(n.d["vid"])
            st = self.vstates[n.d["vid"]]
            self._npc_step(n, lay, st, dt)
        for vid in {n.d["vid"] for n in self.active_npcs}:
            self._village_defense(self.lay_of(vid), self.vstates[vid], dt)

    def _scan_villages(self):
        p = self.player
        surf = self.world
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        active = []
        for v in villages_near_tile(surf, tx, ty, 1):
            d2 = _d2(tx, ty, v["cx"], v["cy"])
            vid = v["vid"]
            if vid not in self.vstates and d2 <= (V_RADIUS + 20) ** 2:
                self._discover(v)
            if vid in self.vstates and d2 * TILE * TILE <= ACTIVE_DIST ** 2:
                st = self.vstates[vid]
                for i in st["npcs"]:
                    n = self.npcs.get(i)
                    if n is not None:
                        if n not in self.active_npcs:
                            npc_needs.catch_up(n.d, self)      # v0.4.0 PDF: uzakta geçen süre
                        active.append(n)
                self._village_daily(vid, st)
        self.active_npcs = active
        # keşif görevleri
        for q in self.quests["active"]:
            if q["type"] == "visit" and q["prog"] < 1 and _d2(tx, ty, q["x"], q["y"]) <= 25:
                q["prog"] = 1
                self.msg("Görev hedefi keşfedildi: %s" % q["title"], 3)

    def _discover(self, v):
        vid = v["vid"]
        lay = self.lay_of(vid)
        st = {"level": 1, "points": 0, "donated": {}, "project": {}, "needs": [], "damage": 0.0, "npcs": [],
              "events": {}, "watered": {}, "nday": -1, "bday": -1, "built": 0, "alert": 0.0}
        self.vstates[vid] = st
        self.world.__dict__.setdefault("vlevels", {})[vid] = 1
        rng = random.Random(shash(vid) ^ self.seed)
        n = 3
        if self.rules.get("apocalypse"):                 # v0.6.0 Kıyamet: terk edilmiş yerleşim
            st["abandoned"] = True
            st["damage"] = 0.8
            n = 0
            for k in range(3):
                tx = v["cx"] + rng.randint(-6, 6)
                ty = v["cy"] + rng.randint(-6, 6)
                if self.world.obj_at(tx, ty) is None and not self.world.tile_blocked(tx, ty):
                    o = self.world.place("supply_crate", tx, ty)
                    o["data"]["apoc"] = 1
        for i in range(n):
            self._add_npc(vid, lay, st, rng)
        comm = STYLES[v["style"]].get("community")
        label = "%s (%s)" % (v["name"], STYLES[v["style"]]["name"])
        if st.get("abandoned"):
            label = "%s (terk edilmiş)" % v["name"]
            self.msg("Terk edilmiş bir yerleşim buldun: %s. Sandıkları ara!" % v["name"], 4)
        else:
            self.msg("Bir köy keşfettin: %s" % label, 4)
        self._journal_mark("villages", vid, "Köy keşfedildi: %s" % label)
        if comm:
            self._journal_mark("communities", comm, "Topluluk: %s ile tanıştın" % COMMUNITIES[comm]["name"])
        self.sound("village")

    def _add_npc(self, vid, lay, st, rng):
        st_ = STYLES[lay["v"]["style"]]
        idx = len(st["npcs"])
        if idx >= min(7, len(st_["profs"])):
            return None
        prof = st_["profs"][idx]
        homes = lay["homes"]
        home = homes[(idx // 2) % len(homes)]["data"]["door"] if homes else lay["plaza"]
        d = new_npc(self.seed, vid, idx, prof, list(home), rng)
        mods_ = [n for n in getattr(self, "mod_npcs", ()) if n["prof"] == prof]
        if mods_ and rng.random() < 0.5:              # v1.0.0.3.4 NPC modu: aynı meslekte mod karakteri
            m_ = mods_[rng.randrange(len(mods_))]
            d["name"] = m_["name"]
            if m_.get("line"):
                d["mod_line"] = m_["line"]
        d["x"], d["y"] = (home[0] + 0.5) * TILE, (home[1] + 0.5) * TILE
        # aile: aynı evi paylaşan iki yetişkin eş; arkadaşlık: rastgele çiftler; mesleki ilişki
        for oid in st["npcs"]:
            o = self.npcs.get(oid)
            if o is None:
                continue
            if tuple(o.d["home"]) == tuple(d["home"]) and not o.d["family"] and o.d["female"] != d["female"]:
                d["family"].append(oid)
                o.d["family"].append(d["id"])
            elif rng.random() < 0.5:
                d["friends"].append(oid)
                o.d["friends"].append(d["id"])
        npc = NPC(d)
        self.npcs[d["id"]] = npc
        st["npcs"].append(d["id"])
        return npc

    def _village_daily(self, vid, st):
        if st.get("abandoned"):                          # terk edilmiş yerleşim büyümez, NPC gelmez
            return
        day = self.day
        if st.get("nday") == day:
            return
        st["nday"] = day
        lay = self.lay_of(vid)
        rng = random.Random(shash(vid, day) ^ self.seed)
        pool = NEED_POOL.get(lay["v"]["style"], NEED_POOL["default"])
        keep = [n for n in st.get("needs", []) if n[2] > 0][:1]
        cand = [p for p in pool if p[0] not in [k[0] for k in keep]]
        rng.shuffle(cand)
        st["needs"] = keep + [[it, n, 0] for it, n in cand[:3 - len(keep)]]
        st["built"] = 0
        st["damage"] = max(0.0, st.get("damage", 0) - 3.0)       # köylüler de biraz onarır
        lvl = st["level"]
        if lvl < 4 and not st.get("project"):
            st["project"] = {k: [v, 0] for k, v in PROJECTS[lvl + 1].items()}
        for nid in st["npcs"]:
            n = self.npcs.get(nid)
            if n is None:
                continue
            restock(n.d, day, lvl, rng)
            from .regional_food import add_regional_stock      # v0.5.0 PDF: aşçı bölge yemeğini satar
            add_regional_stock(n.d, self.lay_of(vid))
            if n.d.get("state") == "ko" or n.state == "ko":
                n.state = "idle"
                n.d["hp"] = 60.0
            n.d["hp"] = 60.0
            if n.d.get("quest") is None and n.d.get("qday", -1) != day:
                n.d["qday"] = day
                q = make_quest(self, n, lay, rng)
                n.d["quest"] = q

    # -------------------------------------------------------------- NPC rutini
    def _npc_target(self, n, lay, st):
        """Saate göre rutin hedefi: (durum, karo) — sabah iş, öğle yemek, akşam sosyal, gece uyku."""
        hour = (self.time * 24.0) % 24
        prof = n.prof
        home = tuple(n.d["home"])
        work = lay["work"].get(prof)
        if work is None:
            work = lay["work"].get("merchant") if prof == "merchant" else None
        plaza = lay["plaza"]
        if st.get("alert", 0) > 0 and prof != "guard":
            return "home", home
        if n.state == "ko":
            return "ko", None
        if prof == "guard":
            towers = [(it["tx"], it["ty"] - 1) for it in lay["items"] if it["role"] == "tower"
                      and it["min"] <= st["level"]]
            pts = [plaza] + towers + [home]
            k = int(self.time * 24 * 2) % len(pts)
            return "patrol", pts[k]
        if hour >= 22 or hour < 6:
            return "sleep", home
        if hour < 7:
            return "morning", plaza
        if 12 <= hour < 13:
            cook = lay["work"].get("cook")
            return "eat", cook or plaza
        if 18 <= hour < 21:
            return "social", plaza
        if hour >= 21:
            return "home", home
        if prof == "farmer":
            fields = [(it["tx"], it["ty"]) for it in lay["items"] if it["role"] == "field" and it["min"] <= st["level"]]
            if fields:
                k = (int(self.time * 24 * 3) + shash(n.id)) % len(fields)
                return "work", fields[k]
        return "work", work or plaza

    def _npc_step(self, n, lay, st, dt):
        npc_needs.step(n.d, n.state if not n.moving else "walk", dt * 24.0 / DAY_LENGTH)   # v0.4.0 PDF
        n.attack_cd = max(0.0, n.attack_cd - dt)
        n.hurt = max(0.0, n.hurt - dt)
        n.bubble_t = max(0.0, n.bubble_t - dt)
        if n.state == "ko":
            n.vx = n.vy = 0
            n.moving = False
            n.d["hp"] = min(60.0, n.d.get("hp", 0) + dt * 0.5)
            if n.d["hp"] >= 30:
                n.state = "idle"
            return
        if n.prof == "guard" and self._guard_fight(n, lay, st, dt):
            return
        n.timer -= dt
        if n.timer <= 0 or n.target is None:
            n.timer = 2.0
            state, tile = self._npc_target(n, lay, st)
            state, tile = npc_needs.override_target(n, (self.time * 24.0) % 24, state, tile, lay,
                                                    tuple(n.d["home"]))       # v0.4.0 PDF: NPC ihtiyaçları
            from .seasonal_life import npc_season_routine                     # v0.5.0 PDF: mevsime göre rutin
            state, tile = npc_season_routine(self, n, (self.time * 24.0) % 24, state, tile, lay,
                                             tuple(n.d["home"]))
            jitter = (shash(n.id, int(self.time * 24 * 6)) % 5) - 2 if state in ("work", "social", "morning",
                                                                                    "eat", "patrol") else 0
            if tile is not None:
                n.target = ((tile[0] + 0.5 + jitter * 0.6) * TILE, (tile[1] + 0.5) * TILE)
            n.goal_state = state
            if state == "social" and n.chat_with is None:
                for fid in n.d["friends"] + n.d["family"]:
                    o = self.npcs.get(fid)
                    if o and o in self.active_npcs and not o.inside and o.state != "ko":
                        n.chat_with = fid
                        break
            elif state != "social":
                n.chat_with = None
        tx, ty = n.target
        if getattr(n, "goal_state", "") == "social" and n.chat_with:
            o = self.npcs.get(n.chat_with)
            if o is not None:
                tx, ty = o.x + (18 if n.id < o.id else -18), o.y
        d2 = _d2(n.x, n.y, tx, ty)
        gs = getattr(n, "goal_state", "idle")
        if d2 > 10 * 10:
            if n.inside:
                n.inside = False
            sp = NPC_SPEED * (1.5 if gs == "home" and st.get("alert", 0) > 0 else 1.0)
            from .pathfind import waypoint                 # v0.5.1: evlerin ve çitlerin etrafından dolaşır
            wx, wy = waypoint(self.world, n, tx, ty, self.play_time, radius=22)
            dist = math.hypot(wx - n.x, wy - n.y) or 1.0
            vx, vy = (wx - n.x) / dist * sp, (wy - n.y) / dist * sp
            self._npc_move(n, vx, vy, dt)
            n.state = "walk"
        else:
            n.moving = False
            n.vx = n.vy = 0
            n.stuck = 0.0
            if gs in ("sleep", "home"):
                n.inside = True                   # eve girdi (çizilmez)
                n.state = "sleep" if gs == "sleep" else "home"
            else:
                n.inside = False
                n.state = gs
                if gs == "social" and n.chat_with and n.bubble_t <= 0 and self.rng.random() < 0.02:
                    n.bubble = "…"
                    n.bubble_t = 2.5
                if gs == "work" and self.rng.random() < dt * 0.5:
                    n.anim += 1
                    if _d2(n.x, n.y, self.player.x, self.player.y) < 300 * 300 \
                            and self.rng.random() < 0.3:
                        self.village_work_sound(n)          # v1.0.0.3.6: her mesleğin kendi iş sesi

    def _free_near(self, x, y):
        w = self.world
        for r in (28, 44, 60):
            for k in range(8):
                a = k * math.pi / 4
                px, py = x + math.cos(a) * r, y + math.sin(a) * r
                if not w.collides(px, py, 9):
                    return px, py
        return None

    def _npc_move(self, n, vx, vy, dt):
        w = self.world
        nx, ny = n.x + vx * dt, n.y + vy * dt
        moved = False
        if not w.collides(nx, n.y, 8):
            n.x = nx
            moved = True
        if not w.collides(n.x, ny, 8):
            n.y = ny
            moved = True
        if not moved:
            n.stuck += dt
            # dik yönde kaymayı dene
            for sx, sy in ((-vy, vx), (vy, -vx)):
                px, py = n.x + sx * dt, n.y + sy * dt
                if not w.collides(px, py, 8):
                    n.x, n.y = px, py
                    break
            if n.stuck > 3.0 and n.target:          # sıkıştı: hedefe ışınlan (görünmeyen kısa yol)
                if _d2(n.x, n.y, self.player.x, self.player.y) > 360 * 360 or n.stuck > 6.0:
                    n.x, n.y = n.target
                    n.stuck = 0.0
        else:
            n.stuck = max(0.0, n.stuck - dt)
        n.moving = True
        n.vx, n.vy = vx, vy
        n.anim += dt * 7
        n.dir = ("right" if vx > 0 else "left") if abs(vx) > abs(vy) else ("up" if vy > 0 else "down")

    # -------------------------------------------------------------- savunma
    def _hostiles_in(self, lay, r_tiles):
        v = lay["v"]
        cx, cy = (v["cx"] + 0.5) * TILE, (v["cy"] + 0.5) * TILE
        rr = (r_tiles * TILE) ** 2
        return [a for a in self.animals.animals if a.alive and not a.pet and not a.trust
                and a.spec["ai"] in HOSTILE_AI and a.age == "adult" and _d2(a.x, a.y, cx, cy) < rr]

    def _village_defense(self, lay, st, dt):
        st["_dt"] = st.get("_dt", 0.0) - dt
        if st["_dt"] > 0:
            return
        st["_dt"] = 0.5
        step = 0.5
        hostile = self._hostiles_in(lay, GUARD_R)
        was = st.get("alert", 0) > 0
        if hostile:
            if not was:
                p = self.player
                if _d2(p.x, p.y, (lay["v"]["cx"] + 0.5) * TILE, (lay["v"]["cy"] + 0.5) * TILE) < (45 * TILE) ** 2:
                    self.msg("%s saldırı altında! Bekçiler savunmaya geçti." % lay["v"]["name"], 3.5)
                    self.sound("warn")
                st["kills"] = 0
            st["alert"] = 8.0
            inside = self._hostiles_in(lay, V_RADIUS)
            st["damage"] = min(100.0, st.get("damage", 0) + 0.45 * len(inside) * step)
            # kuleler: bekçi varsa ok atar
            guards = [self.npcs[i] for i in st["npcs"] if i in self.npcs and self.npcs[i].prof == "guard"
                      and self.npcs[i].state != "ko"]
            if guards:
                for it in lay["items"]:
                    if it["role"] != "tower" or it["min"] > st["level"]:
                        continue
                    k = "_tw%d_%d" % (it["tx"], it["ty"])
                    st[k] = st.get(k, 0.0) - step
                    if st[k] > 0:
                        continue
                    tx_, ty_ = (it["tx"] + 0.5) * TILE, (it["ty"] + 1.5) * TILE
                    tgt = min(hostile, key=lambda a: _d2(a.x, a.y, tx_, ty_))
                    if _d2(tgt.x, tgt.y, tx_, ty_) < (9 * TILE) ** 2:
                        st[k] = 1.6
                        self._village_hit(tgt, 5.0, lay, st)
                        self.burst(tgt.x, tgt.y, (0.9, 0.85, 0.6), 4)
                        self.floater(tx_, ty_ + 40, "Ok!")
        else:
            st["alert"] = max(0.0, st.get("alert", 0) - step)
            if was and st["alert"] <= 0:
                st["events"]["attacked"] = self.day
                if st.get("kills", 0):
                    self.msg("%s tehdidi savuşturdu." % lay["v"]["name"], 3)

    def _village_hit(self, a, dmg, lay, st, by=None):
        a.hp -= dmg
        a.hurt = 0.25
        if by is not None:
            a.foe = by.uid
        if a.hp <= 0 and a.alive:
            a.alive = False
            st["kills"] = st.get("kills", 0) + 1

    def _guard_fight(self, n, lay, st, dt):
        if st.get("alert", 0) <= 0:
            return False
        hostile = self._hostiles_in(lay, GUARD_R + 2)
        if not hostile:
            return False
        tgt = min(hostile, key=lambda a: _d2(a.x, a.y, n.x, n.y))
        d2 = _d2(n.x, n.y, tgt.x, tgt.y)
        n.inside = False
        if d2 > 26 * 26:
            dist = math.sqrt(d2)
            self._npc_move(n, (tgt.x - n.x) / dist * NPC_SPEED * 1.7, (tgt.y - n.y) / dist * NPC_SPEED * 1.7, dt)
            n.state = "fight"
            if n.stuck > 2.0:                       # engele takıldı: hedefin yanındaki boş kareye geç
                spot = self._free_near(tgt.x, tgt.y)
                if spot:
                    n.x, n.y = spot
                n.stuck = 0.0
        else:
            n.moving = False
            n.state = "fight"
            if n.attack_cd <= 0:
                n.attack_cd = 1.1
                self._village_hit(tgt, 7.0, lay, st, by=n)
                n.anim += 1
                self.sound("hit") if _d2(n.x, n.y, self.player.x, self.player.y) < 400 * 400 else None
        return True

    # -------------------------------------------------------------- varlık arayüzü (evcil hayvan / NPC / canlı)
    def entity_by_uid(self, uid):
        if isinstance(uid, str) and uid.startswith("npc:"):
            return self.npcs.get(uid[4:])
        for a in self.animals.animals:
            if a.uid == uid:
                return a
        return None

    def entity_alive(self, e):
        if isinstance(e, NPC):
            return e.state != "ko" and not e.inside
        if e.pet:
            return e.alive and not e.pet.get("ko")
        return e.alive

    def entity_damage(self, e, dmg, src):
        if isinstance(e, NPC):
            e.d["hp"] = e.d.get("hp", 60.0) - dmg
            e.hurt = 0.25
            if e.d["hp"] <= 0:
                e.state = "ko"                # NPC ölmez: yaralanır, dinlenince iyileşir
                e.bubble = "Yaralandım!"
                e.bubble_t = 3
            return
        if e.pet:
            self.pet_hurt(e, dmg, src)
            return
        e.hp -= dmg
        e.hurt = 0.25
        if e.hp <= 0:
            e.alive = False

    # -------------------------------------------------------------- diyalog
    def talk(self, npc, topic="greet"):
        """(metin, [(seçenek metni, konu)]) döner. Oyuncunun seçimine göre cevap ve ilişki değişir."""
        d = npc.d
        st = self.vstates[d["vid"]]
        lay = self.lay_of(d["vid"])
        rng = random.Random(shash(npc.id, topic, self.day, int(self.time * 48)))
        text = ""
        if topic == "greet":
            text = greet_line(self, npc, rng)
            if d.get("mod_line"):                         # v1.0.0.3.4 NPC modunun kendi sözü
                text += "\n" + d["mod_line"]
            ev = event_line(self, npc, st)
            if ev and npc.state != "sleep":
                text += "\n" + ev
            nl = npc_needs.need_line(d, rng) if npc.state != "sleep" else None
            if nl:
                text += "\n" + nl
            from .seasonal_life import winter_fest_gift              # v0.5.0 PDF: Kış Şenliği hediyesi
            wg = winter_fest_gift(self, npc) if d["met"] and npc.state != "sleep" else None
            from .v1043.calendar43 import greeting
            wg = wg or (greeting(self, npc) if npc.state != "sleep" else None)
            if wg:
                text += "\n[color=a8d8ff]" + wg + "[/color]"
            if not d["met"]:
                d["met"] = True
                d["friend"] = max(d["friend"], 3.0)
                self.sound("talk")
        elif topic == "chat":
            text = chat_line(self, npc, rng)
            if d.get("chat_day") != self.day:
                d["chat_day"] = self.day
                d["friend"] = min(100.0, d["friend"] + (1.0 if d["pers"] == "huysuz" else 3.0))
                text += "  [color=a8f0a0](+dostluk)[/color]"
        elif topic == "self":
            text = self_line(self, npc, self)
        elif topic == "news":
            text = news_line(self, npc, lay, st, rng)
        elif topic == "work":
            text, extra = self._quest_talk(npc)
            return text, extra + [("Geri", "greet")]
        elif topic.startswith("accept:"):
            text = self.accept_quest(npc)
        elif topic.startswith("turnin:"):
            text = self.turn_in(topic[7:])
        elif topic == "gift":
            text = self.give_gift(npc)
        elif topic == "bye":
            return "", []
        else:
            text = "..."
        opts = []
        if npc.state == "sleep" or npc.inside:
            return text, [("Hoşça kal", "bye")]
        opts.append(("Nasılsın?", "chat"))
        opts.append(("Kendinden bahset", "self"))
        opts.append(("Buralarda neler oluyor?", "news"))
        opts.append(("İş var mı?", "work"))
        opts.append(("Hediye ver (seçili eşya)", "gift"))
        opts.append(("Ticaret", "trade"))
        opts.append(("Köy", "village"))
        opts.append(("Hoşça kal", "bye"))
        return text, opts

    def give_gift(self, npc):
        it = self.selected_item()
        if it is None:
            return "Elinde bir şey yok ki."
        if it == COIN:
            return "Para istemem; dostluk satın alınmaz."
        d = npc.d
        likes = PROFS[npc.prof]["likes"]
        self.inventory.remove_from_slot(self.hotbar_index, 1)
        d["hist"]["g"] = d["hist"].get("g", 0) + 1
        fed = npc_needs.feed(d, ITEMS[it]) if ITEMS[it].get("cat") == "food" else 0.0   # v0.4.0 PDF
        if fed:
            d["friend"] = min(100.0, d["friend"] + fed)
            if it not in likes:
                return "Tam acıkmıştım, çok makbule geçti!  [color=a8f0a0](+dostluk)[/color]"
        if it in likes:
            d["friend"] = min(100.0, d["friend"] + 8)
            d["trust"] = min(100.0, d["trust"] + 3)
            self.quest_event("gift", npc.prof)
            return "Bu tam istediğim şeydi! Çok teşekkürler.  [color=a8f0a0](+dostluk)[/color]"
        if ITEMS[it]["cat"] in ("resource", "material") and it not in likes and d["pers"] == "huysuz":
            d["friend"] = max(0.0, d["friend"] - 1)
            return "Bunu ne yapayım ben?"
        d["friend"] = min(100.0, d["friend"] + 3)
        return "Ne incelik... Sağ ol."

    # -------------------------------------------------------------- görevler
    def _quest_talk(self, npc):
        d = npc.d
        mine = [q for q in self.quests["active"] if q["npc"] == npc.id]
        opts = []
        if mine:
            q = mine[0]
            prog = self.quest_progress(q)
            if prog >= q["n"]:
                return ("%s: Görevi bitirmişsin! Ödülünü vereyim." % q["title"],
                        [("Teslim et", "turnin:" + q["id"])])
            return ("%s — %s\nİlerleme: %d/%d" % (q["title"], q["desc"], prog, q["n"]), [])
        q = d.get("quest")
        if q is None:
            return "Bugünlük bir işim yok. Yarın yine uğra.", []
        if len(self.quests["active"]) >= MAX_QUESTS:
            return "Zaten çok işin var gibi görünüyor. Önce onları bitir (en fazla %d görev)." % MAX_QUESTS, []
        rw = q["reward"]
        extra = ", ".join("%d %s" % (n, ITEMS[i]["name"]) for i, n in rw.get("items", {}).items())
        txt = "[b]%s[/b]\n%s\nÖdül: %d Sikke%s, köye katkı." % (q["title"], q["desc"], rw["coin"],
                                                              (", " + extra) if extra else "")
        return txt, [("Kabul et", "accept:" + q["id"])]

    def accept_quest(self, npc):
        q = npc.d.get("quest")
        if not q or len(self.quests["active"]) >= MAX_QUESTS:
            return "Şu an verebileceğim bir iş yok."
        npc.d["quest"] = None
        q = dict(q)
        q["start"] = {"kills": 0}
        self.quests["active"].append(q)
        self.msg("Yeni görev: %s" % q["title"], 3)
        if q["type"] == "visit":
            self.map_markers.append({"tx": q["x"], "ty": q["y"], "layer": 0, "label": "Görev: " + q["title"],
                                     "kind": "custom", "quest": q["id"]})
        return "Anlaştık! Dikkatli ol."

    def quest_progress(self, q):
        from .quests_v100 import quest_progress as _v100_progress
        v = _v100_progress(self, q)
        if v is not None:
            return v
        if q["type"] == "bring":
            return min(q["n"], self.inventory.count(q["target"]))
        if q["type"] == "craft":                    # üret (olay sayılır) ve getir (çantada olmalı)
            return min(q["n"], q["prog"], self.inventory.count(q["target"]))
        return min(q["n"], q["prog"])

    def quest_event(self, typ, target=None, n=1, vid=None):
        """Oyun olayları görev ilerlemesine yansır (avlanma, üretim, inşa, sulama, besleme, evcilleştirme...)."""
        for q in self.quests["active"]:
            if q["type"] != typ:
                continue
            if q.get("target") is not None and target is not None and q["target"] != target:
                if not (typ == "depth" and isinstance(target, int) and target >= q["target"]):
                    continue
            if typ in ("build", "water") and vid is not None and q["vid"] != vid:
                continue
            if q["prog"] < q["n"]:
                q["prog"] = min(q["n"], q["prog"] + n)
                if q["prog"] >= q["n"]:
                    self.msg("Görev tamamlandı: %s — %s'e dön." % (q["title"], self.npcs[q["npc"]].name
                                                                    if q["npc"] in self.npcs else "NPC"), 3.5)

    def turn_in(self, qid):
        q = next((x for x in self.quests["active"] if x["id"] == qid), None)
        if q is None:
            return "Böyle bir görev yok."
        if self.quest_progress(q) < q["n"]:
            return "Henüz bitmemiş."
        if q["type"] in ("bring", "craft"):
            self.inventory.remove(q["target"], q["n"])
        elif q["type"] == "collect":                    # v1.0.0.3.5: setin her parçasından birer tane
            from .quests_v100 import COLLECTIONS
            left = q["n"]
            for part in COLLECTIONS[q["target"]][1]:
                if left > 0 and self.inventory.count(part) > 0:
                    self.inventory.remove(part, 1)
                    left -= 1
            self.stat_add("collections", 1)
        elif q["type"] == "village":
            self.stat_add("village_quests", 1)
        rw = q["reward"]
        from .seasonal_life import quest_reward_mult     # v0.5.0 PDF: Hasat Şenliği görev ödülü
        qm = quest_reward_mult(self)
        if qm > 1.0:
            rw = dict(rw, coin=int(round(rw["coin"] * qm)))
            self.event_participate("quest")
        self.give({COIN: rw["coin"]})
        for it, k in rw.get("items", {}).items():
            self.give({it: k})
        npc = self.npcs.get(q["npc"])
        if npc:
            npc.d["friend"] = min(100.0, npc.d["friend"] + rw.get("friend", 10))
            npc.d["trust"] = min(100.0, npc.d["trust"] + 10)
            npc.d["hist"]["q"] = npc.d["hist"].get("q", 0) + 1
            npc.d["thanks"] = self.day
        self.add_village_points(q["vid"], rw.get("vp", 10), "görev")
        self.quests["active"].remove(q)
        self.quests["done"] += 1
        self.map_markers[:] = [m for m in self.map_markers if m.get("quest") != qid]
        self.journal_event("Görev tamamlandı: %s" % q["title"])
        self.sound("coin")
        return "Harika iş! İşte ödülün: %d Sikke." % rw["coin"]

    # -------------------------------------------------------------- ticaret
    def trade_buy(self, npc, idx):
        d = npc.d
        st = self.vstates[d["vid"]]
        if not d.get("stock") or idx >= len(d["stock"]):
            return False, "Stok yok."
        item, left = d["stock"][idx]
        if left <= 0:
            return False, "Bugünlük tükendi."
        price = buy_price(item, st["level"], d["friend"], self.trait("price"))
        if self.inventory.count(COIN) < price:
            return False, "Yeterli Sikke yok (%d gerekir)." % price
        if not self.inventory.space_for(item) >= 1:
            return False, "Çantada yer yok."
        self.inventory.remove(COIN, price)
        self.inventory.add(item, 1)
        d["stock"][idx][1] -= 1
        d["purse"] = d.get("purse", 0) + price
        d["hist"]["t"] = d["hist"].get("t", 0) + 1
        if d["hist"]["t"] % 5 == 0:
            d["trust"] = min(100.0, d["trust"] + 2)
        self.sound("coin")
        return True, "%s satın alındı (-%d Sikke)." % (ITEMS[item]["name"], price)

    def trade_sell(self, npc, slot_idx, n=1):
        d = npc.d
        s = self.inventory.slots[slot_idx]
        if not s:
            return False, "Boş yuva."
        item = s[0]
        if not will_buy(d, item):
            return False, "%s bunu almıyor." % npc.name
        if len(s) > 2 and ITEMS[s[0]].get("durability"):
            return False, "Kullanılmış/özel eşyalar satılmaz."
        done = 0
        got = 0
        for _ in range(n):
            price = sell_price(d, item)
            if price <= 0 or d.get("purse", 0) < price or not self.inventory.slots[slot_idx]:
                break
            if self.inventory.space_for(COIN) < price and self.inventory.slots[slot_idx][1] > 1:
                break
            self.inventory.remove_from_slot(slot_idx, 1)
            self.inventory.add(COIN, price)
            d["purse"] -= price
            d["sold"][item] = d["sold"].get(item, 0) + 1
            done += 1
            got += price
        if not done:
            return False, ("%s'in kesesinde para kalmadı (yarın yenilenir)." % npc.name) if d.get("purse", 0) <= 0 \
                else "Bu fiyata alamam."
        d["hist"]["t"] = d["hist"].get("t", 0) + 1
        self.sound("coin")
        return True, "%d %s satıldı (+%d Sikke)." % (done, ITEMS[item]["name"], got)

    def trade_barter(self, npc, k):
        d = npc.d
        offers = PROFS[npc.prof]["barter"]
        if k >= len(offers):
            return False, "?"
        give, get, limit = offers[k]
        used = d.setdefault("barter", {}).get(str(k), 0)
        if used >= limit:
            return False, "Bugünlük bu takası yaptık."
        if any(self.inventory.count(i) < n for i, n in give.items()):
            return False, "Takas için gereken eşyalar eksik."
        for i, n in give.items():
            self.inventory.remove(i, n)
        self.give(dict(get))
        d["barter"][str(k)] = used + 1
        d["hist"]["t"] = d["hist"].get("t", 0) + 1
        self.sound("coin")
        return True, "Takas yapıldı."

    # -------------------------------------------------------------- köy gelişimi
    def add_village_points(self, vid, pts, why=""):
        st = self.vstates.get(vid)
        if st is None:
            return
        st["points"] = st.get("points", 0) + pts
        self._try_level(vid, st)

    def _try_level(self, vid, st):
        lvl = st["level"]
        if lvl >= 4:
            return False
        proj = st.get("project") or {}
        done = all(v[1] >= v[0] for v in proj.values()) if proj else False
        if st["points"] >= LEVEL_POINTS[lvl + 1] and done:
            st["level"] = lvl + 1
            st["project"] = {k: [v, 0] for k, v in PROJECTS[lvl + 2].items()} if lvl + 2 in PROJECTS else {}
            st["events"]["levelup"] = self.day
            surf = getattr(self, "surface", self.world)
            surf.__dict__.setdefault("vlevels", {})[vid] = st["level"]
            surf.refresh_village(vid)
            lay = self.lay_of(vid)
            rng = random.Random(shash(vid, st["level"]) ^ self.seed)
            npc = self._add_npc(vid, lay, st, rng)
            if npc:
                restock(npc.d, self.day, st["level"], rng)
            name = lay["v"]["name"]
            self.msg("%s gelişti! Köy seviyesi %d. %s" % (name, st["level"], LEVEL_PERKS[st["level"]]), 5)
            self.journal_event("%s köyü %d. seviyeye ulaştı" % (name, st["level"]))
            self.sound("victory")
            return True
        return False

    def donate(self, vid, which, idx):
        """which: 'need' ya da 'project'. Elindekinin tamamını (eksik kadar) bağışlar."""
        st = self.vstates[vid]
        if which == "need":
            if idx >= len(st["needs"]):
                return "?"
            it, need, have = st["needs"][idx]
            want = need - have
        else:
            keys = sorted(st.get("project", {}))
            if idx >= len(keys):
                return "?"
            it = keys[idx]
            need, have = st["project"][it]
            want = need - have
        n = min(want, self.inventory.count(it))
        if n <= 0:
            return "Bağışlayacak %s yok." % ITEMS[it]["name"] if want > 0 else "Bu ihtiyaç zaten karşılandı."
        self.inventory.remove(it, n)
        st["donated"][it] = st["donated"].get(it, 0) + n
        if which == "project":
            self.quest_event("village", it, n, vid)          # v1.0.0.3.5 köy gelişim görevi
        if which == "need":
            st["needs"][idx][2] += n
            pts = 0
            if st["needs"][idx][2] >= need:
                pts = 15
                for nid in st["npcs"]:
                    o = self.npcs.get(nid)
                    if o:
                        o.d["friend"] = min(100.0, o.d["friend"] + 2)
                st["needs"].pop(idx)
                self.msg("Köyün ihtiyacı karşılandı! (+15 köy puanı)", 3)
            self.add_village_points(vid, pts + max(1, n // 4))
        else:
            st["project"][it][1] += n
            self.add_village_points(vid, max(1, n // 2))
            if not self._try_level(vid, st) and all(v[1] >= v[0] for v in st["project"].values()):
                self.msg("Proje malzemesi tamam! Seviye için %d köy puanı gerekiyor." %
                         LEVEL_POINTS[st["level"] + 1], 3.5)
        self.sound("place")
        return "%d %s bağışlandı." % (n, ITEMS[it]["name"])

    def repair_village(self, vid):
        st = self.vstates[vid]
        dmg = int(st.get("damage", 0))
        if dmg <= 0:
            return "Onarılacak hasar yok."
        units = min(dmg // 2 + 1, self.inventory.count("wood"), self.inventory.count("stone"))
        if units <= 0:
            return "Onarım için odun ve taş gerekiyor."
        self.inventory.remove("wood", units)
        self.inventory.remove("stone", units)
        st["damage"] = max(0.0, st["damage"] - units * 2)
        self.add_village_points(vid, max(1, units // 3))
        self.sound("place")
        return "Yapılar onarıldı (%d odun, %d taş)." % (units, units)

    def note_build(self, kind, tx, ty):
        """Köy içine yapı inşa etmek köye katkıdır (günlük sınırlı)."""
        if getattr(self, "depth", 0) != 0:
            return
        for vid, st in self.vstates.items():
            lay = self.lay_of(vid)
            if lay and _d2(tx, ty, lay["v"]["cx"], lay["v"]["cy"]) <= (V_RADIUS + 2) ** 2:
                self.quest_event("build", kind, vid=vid)
                if st.get("built", 0) < 8:
                    st["built"] = st.get("built", 0) + 1
                    self.add_village_points(vid, 3)
                return

    def water_crop(self, obj):
        vid = obj["data"]["vid"]
        st = self.vstates.get(vid)
        if st is None:
            return False
        it = self.selected_item()
        key = "%d,%d" % (obj["tx"], obj["ty"])
        if it not in ("bowl_water", "boiled_water"):
            self.msg("Ekinler susamış. Su dolu kaseyle sulayabilirsin.", 2.5)
            return True
        if st["watered"].get(key) == self.day:
            self.msg("Bu ekin bugün sulandı.", 1.8)
            return True
        self.inventory.remove_from_slot(self.hotbar_index, 1)
        self.give({"wooden_bowl": 1})
        st["watered"][key] = self.day
        self.floater(self.player.x, self.player.y + 20, "Ekin sulandı")
        self.quest_event("water", vid=vid)
        if sum(1 for v in st["watered"].values() if v == self.day) % 4 == 0:
            self.add_village_points(vid, 2)
        self.sound("drink")
        return True

    def map_points(self):
        """Haritada gösterilecek noktalar: (tx, ty, ad, renk, tür)."""
        out = []
        if getattr(self, "depth", 0) == 0:
            for vid, st in self.vstates.items():
                lay = self.lay_of(vid)
                if lay:
                    v = lay["v"]
                    out.append((v["cx"], v["cy"], "%s (Sv %d)" % (v["name"], st["level"]), (1.0, 0.85, 0.4, 1),
                                "village"))
            for n in self.active_npcs:
                if not n.inside:
                    out.append((int(n.x // TILE), int(n.y // TILE), n.name, (0.6, 0.85, 1.0, 1), "npc"))
            for q in self.quests["active"]:
                if q["type"] == "visit" and q["prog"] < 1:
                    out.append((q["x"], q["y"], "Görev", (1.0, 0.5, 0.9, 1), "quest"))
        for a in self.all_pets():
            if a.layer == getattr(self, "depth", 0):
                out.append((int(a.x // TILE), int(a.y // TILE), a.pet["name"], (0.6, 1.0, 0.6, 1), "pet"))
        for a in getattr(self, "guests", {}).values():          # v1.0.0: ikinci oyuncunun konumu
            if a.connected and a.state and a is not getattr(self, "_cur_actor", None) and self._same_layer(a):
                pp = a.state["player"]
                out.append((int(pp.x // TILE), int(pp.y // TILE), a.name, (0.45, 0.8, 1.0, 1), "player"))
        return out
