"""Misafirin oyunu: Host dünyasının eşzamanlı kopyası.

Dünya burada simüle edilmez (hayvan yapay zekâsı, yenilenme, boss, hasar Host'ta). Misafir kendi
hareketini yerelde tahmin eder; dünyayı değiştiren her işlem Host'a istek olarak gider ve sonucu
Host'tan gelen durumla uygulanır. Arayüz pencereleri aynı Game yöntemlerini çağırır; burada bu
yöntemler Host'a yönlendirilir."""

import math

from .. import config as C
from ..config import TILE
from ..entities import Animal, SPECS
from ..game_state import Game
from ..items import ITEMS


class ClientGame(Game):
    is_client = True

    @classmethod
    def from_snapshot(cls, world, me, session):
        g = cls.from_save(world)
        g.session = session
        g.perms = dict(me.get("perms", {}))
        g.guests = {}
        g.saved_guests = {}
        g._apply_me_full(me)
        g.animals.animals = []
        g._anims = {}
        g.bosses = []
        g.projectiles = []
        g.world.drops = []
        g._ui_block = 0.0
        g._chunk_t = 0.0
        g._status_t = 0.0
        g.player.mitigate = None
        g.world.ensure_chunks(g.player.x, g.player.y, C.CHUNK_LOAD_R, C.CHUNK_KEEP_R, budget=99)
        g.update_status()
        return g

    def takeover_save(self):
        """v0.5.1 Host devri: misafirin elindeki dünya (Host'tan gelen bütün değişikliklerle) ve kendi
        karakteri, tek oyunculu bir kayıt olarak. Ağ alanları kaydedilmez.
        v1.1.1: Host'tan tam kayıt geldiyse (Host devri, Beta) dünya o kayıttan kurulur, eski Host misafir olur."""
        sess = getattr(self, "session", None)
        full = getattr(sess, "mig_save", None) if sess is not None else None
        if full:
            from .migration import swap_roles
            host = sess.welcome["host"] if sess.welcome else "Host"
            live = {"player": self.player.to_dict(), "inventory": self.inventory.to_list(),
                    "health": self.health.to_dict()}
            d = swap_roles(full, sess.name, host, live)
            if d is not None:
                return d
        data = Game.to_save(self)
        data["world_name"] = (self.world_name or "Dünya") + " (devralındı)"
        data.pop("guests", None)
        return data

    def _apply_me_full(self, me):
        p = self.player
        for k, v in me.get("player", {}).items():
            if hasattr(p, k) and isinstance(v, (int, float, str)) and not isinstance(v, bool):
                setattr(p, k, v)
        self.inventory.load_list(me.get("inventory", []))
        self._inv_sent = self.inventory.to_list()
        from ..game_state import HOTBAR
        self.hotbar_index = int(me.get("hotbar_index", 0)) % HOTBAR
        cb = me.get("combat", {})
        self.equipment = {s: None for s in self.equipment}
        for s, v in cb.get("equipment", {}).items():
            if s in self.equipment and v and v[0] in ITEMS:
                self.equipment[s] = list(v)
        self.buffs = {k: list(v) for k, v in cb.get("buffs", {}).items()}
        self.craft_queue = [list(q) for q in me.get("craft_queue", [])]
        if me.get("health"):
            self.health.load(me["health"])
        self.dead = bool(me.get("dead"))

    # ------------------------------------------------------------ yerel adım (simülasyon yok)
    def update(self, dt, mx=0.0, my=0.0, run=False):
        self.client_update(dt, mx, my, run)

    def client_update(self, dt, mx=0.0, my=0.0, run=False):
        dt = min(dt, 0.1)
        p = self.player
        p.action_cd = max(0.0, p.action_cd - dt)
        p.hurt_flash = max(0.0, p.hurt_flash - dt)
        p.invuln = max(0.0, p.invuln - dt)
        self.attack_anim = max(0.0, getattr(self, "attack_anim", 0.0) - dt)
        self._ui_block = max(0.0, self._ui_block - dt)
        self.time += dt / C.DAY_LENGTH
        if self.time >= 1.0:
            self.time -= 1.0
        if not self.dead:
            self._run_req = run
            if self.dodge_t > 0:                       # kaçınma tahmini
                self.dodge_t -= dt
                vx, vy = self._dodge_v
                nx, ny = p.x + vx * dt, p.y + vy * dt
                if not self.world.collides(nx, p.y, p.radius):
                    p.x = nx
                if not self.world.collides(p.x, ny, p.radius):
                    p.y = ny
            elif getattr(self, "ride_remote", None):    # v1.1.1 arabadayken konum Host'tan gelir
                rx, ry = self.ride_remote
                p.x += (rx - p.x) * min(1.0, dt * 12)
                p.y += (ry - p.y) * min(1.0, dt * 12)
                p.moving = False
            else:
                speed_mult = 0.55 if self.slow_t > 0 else (0.5 if self.blocking else 1.0)
                self._move_player(dt, mx * speed_mult, my * speed_mult)
        self._chunk_t -= dt
        budget = 0
        if self._chunk_t <= 0:
            self._chunk_t = 0.1
            budget = 1
        self.world.ensure_chunks(p.x, p.y, C.CHUNK_LOAD_R, C.CHUNK_KEEP_R, budget=budget)
        for a in self.animals.animals:                 # Host görüntüleri arasında yumuşatma
            a.x += a.vx * dt * 0.6
            a.y += a.vy * dt * 0.6
            a.anim += dt * 8
            a.bob += dt * 6
            a.hurt = max(0.0, a.hurt - dt)
        for q in self.projectiles:
            q["x"] += q["vx"] * dt
            q["y"] += q["vy"] * dt
        self._update_fx(dt)
        self._status_t -= dt
        if self._status_t <= 0:
            self._status_t = 1.0
            self._biome = self.world.biome_at(int(p.x // TILE), int(p.y // TILE))

    # ------------------------------------------------------------ Host'tan gelenler
    def apply_state(self, m, session):
        self.time = float(m.get("tm", self.time))
        self.day = int(m.get("day", self.day))
        self.play_time = float(m.get("pt", self.play_time))
        me = m.get("me") or {}
        p = self.player
        p.health = float(me.get("hp", p.health))
        p.max_health = float(me.get("mhp", p.max_health))
        p.hunger = float(me.get("hu", p.hunger))
        p.thirst = float(me.get("th", p.thirst))
        p.invuln = float(me.get("invuln", p.invuln))
        if float(me.get("hurt", 0)) > p.hurt_flash:
            p.hurt_flash = float(me["hurt"])
        self.slow_t = float(me.get("slow", 0))
        self.potion_cd = float(me.get("pcd", 0))
        was_dead = self.dead
        self.dead = bool(me.get("dead"))
        self.death_cause = me.get("cause", "") or ""
        if self.dead and not was_dead:
            self.interact_held = False
        if isinstance(me.get("cq"), list):
            self.craft_queue = me["cq"]
        if isinstance(me.get("buffs"), dict):
            self.buffs = me["buffs"]
        if "mana" in me:                                               # v1.1.0
            self.mana = float(me["mana"])
            if isinstance(me.get("spells"), dict):
                self.spells = me["spells"]
            if isinstance(me.get("quick"), list):
                self.quick = (me["quick"] + [None] * 4)[:4]
            if isinstance(me.get("pst"), dict):
                self.pstatus = {k: list(v) for k, v in me["pst"].items()}
            if isinstance(me.get("ward"), list):
                self.ward = list(me["ward"])
            if isinstance(me.get("scd"), dict):
                self.spell_cd = dict(me["scd"])
            if isinstance(me.get("spec"), dict):
                self.spec_xp = dict(me["spec"])
            pr = me.get("prog")                                            # v1.1.1 kişisel ilerleme
            if isinstance(pr, dict):
                if isinstance(pr.get("stats"), dict):
                    self.stats = {k: float(v) for k, v in pr["stats"].items() if isinstance(v, (int, float))}
                if isinstance(pr.get("ach"), dict):
                    self.achievements = dict(pr["ach"])
                if isinstance(pr.get("cos"), list):
                    self.cosmetics = {c for c in pr["cos"] if isinstance(c, str)}
            rd = me.get("ride")                                            # v1.1.1 maden arabası
            self.ride_remote = (float(rd[0]), float(rd[1])) if isinstance(rd, list) and len(rd) == 2 else None
            if isinstance(me.get("ds"), list) and len(me["ds"]) == 2:          # v1.1.0 derin uyku
                self.ds_on, self.ds_free = bool(me["ds"][0]), int(me["ds"][1])
            if isinstance(me.get("sbuf"), dict):
                self.spell_buffs = {k: list(v) for k, v in me["sbuf"].items()}
            self.lock_uid = me.get("lock")
            self.power_cd = float(me.get("pwcd", 0))
        if isinstance(me.get("inv"), list):
            self.inventory.load_list(me["inv"])
            self._inv_sent = self.inventory.to_list()
        if isinstance(me.get("eq"), dict):
            self.equipment = {k: (list(v) if v else None) for k, v in me["eq"].items()}
        if isinstance(me.get("health"), dict):
            self.health.load(me["health"])
        if isinstance(me.get("sh"), dict):
            self.shelter = me["sh"]
            self.warm = bool(me.get("warm"))
        for text, dur in me.get("msgs", []):
            self.msg(str(text), float(dur))
        for s in me.get("snd", []):
            self.sound(s)
        ui = me.get("ui")
        if isinstance(ui, dict) and self._ui_block <= 0:
            obj = self.world.objects.get(ui.get("id", ""))
            if ui.get("kind") == "chest" and obj:
                if self.open_chest is None:
                    self.open_chest = obj
            elif ui.get("kind") == "campfire" and obj:
                if self.open_campfire is None:
                    self.open_campfire = obj
            elif ui.get("kind") == "craft":
                self.open_craft = ui.get("station") or True
            elif ui.get("kind") == "npc":                      # v1.1.1 köylü konuşması / ticaret
                self.guest_npc = ui
        if isinstance(m.get("mk"), list):                     # v1.0.0 ortak harita işaretleri
            own = [x for x in self.map_markers if not x.get("shared")]
            for row in m["mk"][:40]:
                if isinstance(row, list) and len(row) == 4 and all(isinstance(v, int) for v in row[:3]):
                    own.append({"layer": row[0], "kind": "custom", "tx": row[1], "ty": row[2],
                                "label": str(row[3])[:40], "shared": True})
            self.map_markers[:] = own
        if session.host_peer is not None and isinstance(m.get("host"), dict):
            session.host_peer.apply(m["host"])
        session.rtt_host = m.get("ping")
        # canlılar
        seen = set()
        out = []
        for row in m.get("an", []):
            if not isinstance(row, list) or len(row) < 11 or row[1] not in SPECS:
                continue
            uid = row[0]
            a = self._anims.get(uid)
            if a is None:
                a = Animal(row[1], row[2], row[3], self.rng)
                a.uid = uid
                self._anims[uid] = a
            a.x, a.y, a.hp = float(row[2]), float(row[3]), float(row[4])
            a.face_left = bool(row[5])
            a.hurt = max(a.hurt, float(row[6]))
            a.windup = float(row[7])
            a.vx, a.vy = float(row[8]), float(row[9])
            a.state = str(row[10])
            if len(row) >= 15:                         # v0.4.0 görünüm alanları
                a.variant = row[11] if isinstance(row[11], str) and row[11] else None
                a.age = "baby" if row[12] else "adult"
                a.pet = {"name": str(row[13])[:16]} if row[13] else None
                a.hidden = float(row[14]) if isinstance(row[14], (int, float)) else 0.0
                a.sleep = a.state == "sleep"
            seen.add(uid)
            out.append(a)
        self._anims = {k: v for k, v in self._anims.items() if k in seen}
        self.animals.animals = out
        # v0.4.0 NPC'ler (yalnızca çizim; konuşma/ticaret Beta'da dünya sahibinde)
        from ..npcs import NPC, PROFS
        npcs = []
        cache = self.__dict__.setdefault("_npc_view", {})
        for row in m.get("np", []) or []:
            if not isinstance(row, list) or len(row) < 9 or row[1] not in PROFS:
                continue
            n = cache.get(row[0])
            if n is None:
                n = NPC({"id": str(row[0]), "name": str(row[6])[:20], "prof": row[1], "vid": "", "friends": [],
                         "family": []})
                cache[row[0]] = n
            n.x, n.y = float(row[2]), float(row[3])
            n.dir = row[4] if row[4] in ("up", "down", "left", "right") else "down"
            n.moving = bool(row[5])
            n.state = str(row[7])
            n.inside = bool(row[8])
            if n.moving:
                n.anim += 0.25
            npcs.append(n)
        self.active_npcs = npcs
        drops = []
        for row in m.get("dr", []):
            if isinstance(row, list) and len(row) >= 5 and row[1] in ITEMS:
                drops.append({"id": int(row[0]), "item": row[1], "n": int(row[2]), "x": float(row[3]),
                              "y": float(row[4]), "pop": 0.0, "delay": 1.0, "vx": 0.0, "vy": 0.0})
        self.world.drops = drops
        from ..bosses import Boss, BOSSES
        bosses = []
        for d in m.get("bo", []):
            if not isinstance(d, dict) or d.get("bid") not in BOSSES:
                continue
            b = next((x for x in self.bosses if x.bid == d["bid"]), None) or Boss(d["bid"], d["x"], d["y"])
            b.x, b.y, b.hp, b.max_hp = d["x"], d["y"], d["hp"], d["max_hp"]
            b.phase = int(d.get("phase", 0))
            b.face = tuple(d.get("face", (0, -1)))
            b.hurt = float(d.get("hurt", 0))
            b.zones = d.get("zones", [])
            b.anim = float(d.get("anim", 0))
            b.alive = True
            bosses.append(b)
        self.bosses = bosses
        self.projectiles = [{"kind": r[0], "x": r[1], "y": r[2], "vx": r[3], "vy": r[4], "owner": r[5], "left": 999}
                            for r in m.get("pr", []) if isinstance(r, list) and len(r) == 6]
        fl = m.get("fl")
        if isinstance(fl, list):
            self.floaters = [list(f) for f in fl if isinstance(f, list) and len(f) == 4]

    def apply_world(self, m):
        if int(m.get("depth", 0)) != getattr(self, "depth", 0):
            return
        w = self.world
        from ..world import OBJ_SPECS
        for key, objs in (m.get("chunks") or {}).items():
            try:
                cx, cy = [int(v) for v in key.split(",")]
            except ValueError:
                continue
            x0, y0 = cx * 16, cy * 16
            new_ids = {o.get("id") for o in objs if isinstance(o, dict)}
            for lay in (w.tile_obj, w.floors, w.roofs):
                for (tx, ty), oid in list(lay.items()):
                    if x0 <= tx < x0 + 16 and y0 <= ty < y0 + 16 and oid not in new_ids:
                        o = w.objects.get(oid)
                        if o is not None:
                            w.remove_object(o)
                        else:
                            del lay[(tx, ty)]
            for o in objs:
                if not isinstance(o, dict) or o.get("kind") not in OBJ_SPECS or not isinstance(o.get("id"), str):
                    continue
                self._put_obj(w, o)
        for row in m.get("tiles", []):
            if isinstance(row, list) and len(row) == 3:
                w.set_tile(int(row[0]), int(row[1]), int(row[2]))

    @staticmethod
    def _put_obj(w, o):
        oid = o["id"]
        old = w.objects.get(oid)
        if old is not None and (old["tx"], old["ty"], old["kind"]) != (o["tx"], o["ty"], o["kind"]):
            lay = w.layer_of(old["kind"])
            if lay.get((old["tx"], old["ty"])) == oid:
                del lay[(old["tx"], old["ty"])]
        obj = dict(o)
        obj.setdefault("data", {})
        w.objects[oid] = obj
        w.layer_of(obj["kind"])[(obj["tx"], obj["ty"])] = oid
        if oid.startswith("g:"):
            w.modified.add(oid)
            w.removed.discard(oid)
        k = obj["kind"]
        if k == "lamp":
            w.lamps.add(oid)
        if k == "campfire" and obj.get("state") == "lit":
            w.lit_campfires.add(oid)
        else:
            w.lit_campfires.discard(oid)

    def apply_layer(self, depth, x, y, tiles=()):
        depth = int(depth)
        dst = self.get_layer(depth) if depth > 0 else self.surface
        for row in tiles or ():
            if isinstance(row, list) and len(row) == 3:
                dst.set_tile(int(row[0]), int(row[1]), int(row[2]))
        self.world = dst
        self.depth = depth
        self.player.x, self.player.y = float(x), float(y)
        self.animals.animals = []
        self._anims = {}
        self.bosses = []
        self.world.drops = []
        self.layer_changed = True
        self.world.ensure_chunks(x, y, C.CHUNK_LOAD_R, C.CHUNK_KEEP_R, budget=99)

    # ------------------------------------------------------------ yerel değişiklikler Host'a
    def flush_local_changes(self):
        cur = self.inventory.to_list()
        if cur != self._inv_sent:
            self._inv_sent = cur
            self.session.conn and self.session.conn.send({"t": "inv_set", "slots": cur})

    def _rpc(self, m, *a):
        self.session.rpc(m, *a)
        return True

    def npc_action(self, topic, nid, arg=0):
        """v1.1.1: misafirin köylü konuşması/ticaret isteği (Host doğrular, cevabı pencereye gelir)."""
        return self._rpc("npc", str(topic), str(nid), int(arg))

    def send_look(self):
        """v1.1.1: kendi karakter görünümünü Host'a gönderir (diğer oyuncular seni böyle görür)."""
        lk = getattr(self, "look", None) or {}
        return self._rpc("look", [[k, v] for k, v in lk.items() if isinstance(v, (str, int))])

    def set_look(self, key, value):
        ok = super().set_look(key, value)
        if ok:
            self.send_look()
        return ok

    # ------------------------------------------------------------ Host'a yönlendirilen işlemler
    def interact(self):
        p = self.player
        if p.action_cd > 0 or self.dead:
            return False
        p.action_cd = 0.3
        self.attack_anim = 0.15 if (self.selected_item() and ITEMS[self.selected_item()]["cat"] == "weapon") else 0
        return self._rpc("interact")

    def use_selected(self):
        return self._rpc("use_selected")

    def craft(self, rid):
        if self.perms.get("craft") is False:
            self.msg("Host üretim iznini kapattı.", 2)
            return False
        st = self.craft_status(rid)
        if st != "ok":
            return False
        return self._rpc("craft", rid)

    def cancel_craft(self, index):
        return self._rpc("cancel_craft", int(index))

    def equip(self, inv_idx, target=None):
        if target:                       # v0.5.1: belirli yuvaya (18 yuvalı ekipman, sürükle-bırak)
            return self._rpc("equip_to", int(inv_idx), str(target))
        return self._rpc("equip", int(inv_idx))

    def unequip(self, slot):
        return self._rpc("unequip", str(slot))

    def drop_slot(self, idx, n=1):
        return self._rpc("drop_slot", int(idx), int(n))

    def use_slot(self, idx):
        return self._rpc("use_slot", int(idx))

    def destroy_slot(self, idx):
        return self._rpc("destroy_slot", int(idx))

    def fill_bowl(self, slot_idx):
        return self._rpc("fill_bowl", int(slot_idx))

    def eat(self, slot_idx):
        return self._rpc("eat", int(slot_idx))

    def use_scroll(self, slot_idx):
        return self._rpc("use_scroll", int(slot_idx))

    def campfire_action(self, obj, action):
        return self._rpc("campfire_action", obj["id"], str(action))

    def upgrade(self, where, trait):
        return self._rpc("upgrade", list(where), str(trait))

    def repair(self, where):
        return self._rpc("repair", list(where))

    # ---- v1.1.0 savaş ve büyü: Host'ta uygulanır
    def cast_spell(self, sid, tx=None, ty=None):
        err = self.cast_check(sid)
        if err:
            self.msg(err, 1.5)
            return False
        return self._rpc("cast", str(sid))

    def power_attack(self):
        return self._rpc("power")

    def cycle_target(self):
        return self._rpc("target")

    def choose_upgrade(self, sid, up):
        return self._rpc("spell_up", str(sid), str(up))

    def set_quick(self, slot, sid):
        return self._rpc("quick", int(slot), str(sid or ""))

    def socket_rune(self, where, idx):
        return self._rpc("socket", list(where), int(idx))

    def unsocket_rune(self, where, i):
        return self._rpc("unsocket", list(where), int(i))

    def upgrade_quality(self, where):
        return self._rpc("quality", list(where))

    def dodge(self, mx=0.0, my=0.0):
        if self.dodge_cd > 0 or self.dead:
            return False
        L = math.hypot(mx, my)
        dx, dy = (mx / L, my / L) if L > 0.2 else self.player.facing
        self.dodge_t = 0.22
        self.dodge_cd = 0.9
        from ..combat import DODGE_DIST
        self._dodge_v = (dx * DODGE_DIST / 0.22, dy * DODGE_DIST / 0.22)
        self.sound("dodge")
        return self._rpc("dodge", max(-1.0, min(1.0, float(dx))), max(-1.0, min(1.0, float(dy))))

    def add_custom_marker(self):
        p = self.player
        n = sum(1 for m in self.map_markers if m["kind"] == "custom") + 1
        self._rpc("mark", int(p.x // TILE), int(p.y // TILE), int(getattr(self, "depth", 0)), "İşaret %d" % n)
        self.msg("Ortak işaret gönderildi.", 1.5)

    def coop_action(self, action, slot=-1):
        self._rpc("coop", action, int(slot))
        return True

    def map_points(self):
        out = super().map_points()
        hp = getattr(getattr(self, "session", None), "host_peer", None)
        if hp is not None and getattr(hp, "layer", 0) == getattr(self, "depth", 0):
            out.append((int(hp.x // TILE), int(hp.y // TILE), getattr(hp, "name", "Host"), (0.45, 0.8, 1.0, 1),
                        "player"))
        return out

    def respawn(self):
        self.dead = False                   # iyimser: Host onaylayınca durum gelir
        self._ui_block = 1.0
        return self._rpc("respawn")

    def creative_supply(self):
        return self._rpc("creative_supply")

    def set_option(self, key, value):
        self.msg("Dünya ayarlarını yalnızca Host değiştirebilir.", 2)

    def build_confirm(self):
        if self.build is None:
            return False
        tx, ty = self.build_target()
        return self._rpc("build", self.build["piece"], int(tx), int(ty), int(self.build["rot"]))

    def build_remove(self):
        if self.build is None:
            return False
        tx, ty = self.build_target()
        return self._rpc("build_remove", int(tx), int(ty))

    def store_chest(self, obj, inv):
        obj["data"]["items"] = inv.to_list()
        self._inv_sent = self.inventory.to_list()
        if self.session.conn:
            self.session.conn.send({"t": "chest_set", "id": obj["id"], "items": inv.to_list(),
                                    "slots": self.inventory.to_list()})

    def close_ui(self):
        self.open_chest = None
        self.open_campfire = None
        self._ui_block = 1.0
        self._rpc("close_ui")

    def save_allowed(self):
        return False

    def to_save(self):
        raise RuntimeError("Misafir Host dünyasını kaydedemez")
