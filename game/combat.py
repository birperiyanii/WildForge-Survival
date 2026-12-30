"""v0.3.0: ekipman kuşanma, savunma, savaş, mermiler, kaçınma, iksirler ve süreli etkiler.

Game'e karışım (mixin) olarak eklenir. Hasar formülü:
  saldırı  = silah hasarı × nadirlik × nitelik × iksir × (kritikte 1.8) × hedef zayıflığı − hedef zırhı
  savunma  = gelen hasar × 100 / (100 + 4 × toplam savunma); kalkanla savunurken ek olarak × (1 − engelleme)
Çevresel hasar (lav, çökme) ve iklim etkileri ilgili dirençlerle azalır."""

import math

from . import config as C
from .config import TILE
from .entities import SPECS
from .equipment import (ACC_SLOTS, SPARE_SLOTS, EQUIP_SLOTS, REMOVED_EQUIP_SLOTS, POTIONS, MAX_BUFFS, RARITY, TRAITS, armor_value, meta_of,
                        weapon_stats, max_dur, upgrade_options, upgrade_cost, max_level, repair_cost, repair_station,
                        new_meta)
from .items import ITEMS

ENV_RES = {"Lav yanığı": "res_heat", "Mağara çökmesi": "res_fall", "Yorgunken ağır kaya": "res_fall"}
DODGE_COST = 18.0
DODGE_DIST = 96.0
CRIT_MULT = 1.8


BUFF_NAMES = {"dmg": "Güç", "def": "Demir Deri", "res_cold": "Sıcaklık", "res_heat": "Serinlik",
              "res_poison": "Panzehir", "light": "Görüş", "stamina_regen": "Enerji", "move": "Hız",
              "mana_regen": "Mana", "stam_eff": "Dayanıklılık", "spell_power": "Büyü Gücü", "guard_buff": "Savunma",
              "res_all": "Direnç", "res_fire": "Ateş Direnci", "res_ice": "Buz Direnci",
              "res_lightning": "Yıldırım Direnci", "res_dark": "Karanlık Direnci"}


def buff_name(k):
    """Ekranda yazılan etki adı; tabloda yoksa etkiyi veren iksirin adı (kod adı hiç görünmez)."""
    n = BUFF_NAMES.get(k)
    if n is None:
        n = next((p["name"] for p in POTIONS.values() if p.get("buff") and p["buff"][0] == k), "Etki")
        n = BUFF_NAMES[k] = n[:-6] if n.endswith(" İksir") else n
    return n


class CombatMixin:
    # ================================================================ kurulum / kayıt
    def _init_combat(self, data=None):
        data = data or {}
        eq = data.get("equipment", {})
        self.equipment = {s: None for s in EQUIP_SLOTS}
        moved = 0
        for s, v in eq.items():
            if not (v and v[0] in ITEMS):
                continue
            if s in self.equipment:
                self.equipment[s] = list(v)
            elif s in REMOVED_EQUIP_SLOTS:
                # v1.0.0.3.4: eski kayıtlardaki Yedek 2 / Yedek 3 eşyaları kaybolmasın: envantere geri gelir.
                if self.inventory.add_slot(list(v)) == 0:
                    moved += 1
                else:
                    self.equipment["spare1"] = self.equipment["spare1"] or list(v)
        if moved:
            self.msg("Yedek 2 ve Yedek 3 yuvaları kaldırıldı; içlerindeki eşyalar envantere taşındı.", 4)
        self.buffs = {k: list(v) for k, v in data.get("buffs", {}).items()}
        self.potion_cd = 0.0
        self.projectiles = []
        self.blocking = False
        self.dodge_t = 0.0
        self.dodge_cd = 0.0
        self._dodge_v = (0.0, 0.0)
        self.slow_t = 0.0
        self.player.mitigate = self.mitigate_damage

    def combat_dump(self):
        return {"equipment": {s: v for s, v in self.equipment.items() if v},
                "buffs": {k: v for k, v in self.buffs.items()}}

    # ================================================================ kuşanma
    def equip_slot_for(self, item_id, target=None):
        """Eşyanın kuşanılacağı yuva. target verilirse (oyuncu belirli bir yuvaya dokundu) o yuva uygunsa o."""
        info = ITEMS[item_id]
        if info["cat"] not in ("armor", "accessory"):
            return None
        if target is not None:
            if target in SPARE_SLOTS:
                return target                        # yedek: kuşanılabilir her şey (etkisiz saklama)
            if target in ("bag", "sleepbag") and info["cat"] == "accessory" and info.get("slot") == target:
                return target
            if target == "accessory" and info["cat"] == "accessory":
                return target
            if info["cat"] == "armor" and info["slot"] == target:
                return target
            if info["cat"] == "accessory" and target in ACC_SLOTS[info["slot"]]:
                return target
            return None
        if info["cat"] == "armor":
            return info["slot"]
        if info.get("slot") in ("bag", "sleepbag"):
            return info["slot"]
        slots = ACC_SLOTS[info["slot"]]
        for s in slots:
            if self.equipment[s] is None:
                return s
        if self.equipment.get("accessory") is None:
            return "accessory"                       # v0.5.1: asıl yuvalar doluysa Aksesuar yuvası
        return slots[0]

    def equip(self, inv_idx, target=None):
        """Envanterdeki zırh/takıyı kuşanır; o yerdeki eski eşya envantere döner."""
        inv = self.inventory
        s = inv.slots[inv_idx]
        if not s:
            return False
        slot = self.equip_slot_for(s[0], target)
        if slot is None:
            self.msg("Bu eşya bu yuvaya takılamaz." if target else "Bu eşya kuşanılamaz.", 1.8)
            return False
        if ITEMS[s[0]]["cat"] == "accessory" and slot not in SPARE_SLOTS:
            for k in ACC_SLOTS[ITEMS[s[0]]["slot"]] + ("accessory",):
                if k != slot and self.equipment.get(k) and self.equipment[k][0] == s[0]:
                    self.msg("Aynı takıdan ikisi birden takılamaz.", 2)
                    return False
        old = self.equipment[slot]
        self.equipment[slot] = list(s)
        inv.slots[inv_idx] = list(old) if old else None
        inv._changed()
        self.msg("%s %s." % (ITEMS[s[0]]["name"], "yedeğe kondu" if slot in SPARE_SLOTS else "kuşanıldı"), 1.5)
        self.sound("place")
        return True

    def unequip(self, slot):
        it = self.equipment.get(slot)
        if not it:
            return False
        if self.inventory.add_slot(list(it)) > 0:
            self.msg("Envanterde yer yok.", 1.5)
            return False
        self.equipment[slot] = None
        return True

    # ================================================================ değerler
    def stat(self, key):
        """Kuşanılan ekipman, takılar, nitelikler ve iksirlerden gelen toplam değer."""
        total = 0.0
        for s, it in self.equipment.items():
            if not it or s in SPARE_SLOTS:
                continue                              # yedek yuvalar etki vermez
            info = ITEMS[it[0]]
            if info.get("durability") and len(it) > 2 and it[2] <= 0:
                continue                              # kırık ekipman işe yaramaz
            total += info.get("props", {}).get(key, 0)
            if key != "def":
                total += meta_of(it).get("tr", {}).get(key, 0)
        b = self.buffs.get(key)
        if b:
            total += b[0]
        if hasattr(self, "skill_stat"):
            total += self.skill_stat(key)            # v1.0.0.3.4 yetenek ağacı
        return total

    def defense(self):
        d = 0.0
        for s, it in self.equipment.items():
            if it and ITEMS[it[0]]["cat"] == "armor" and s != "offhand" and s not in SPARE_SLOTS and \
                    (len(it) < 3 or it[2] > 0):
                d += armor_value(it[0], meta_of(it))
        return d + self.stat("def")

    def resist(self, key):
        return max(0.0, min(0.9, self.stat(key)))

    def move_bonus(self):
        m = self.stat("move")
        if self.blocking:
            m -= 0.5
        if self.slow_t > 0:
            m -= 0.4
        return max(-0.7, m)

    # ================================================================ gelen hasar
    def mitigate_damage(self, amount, cause):
        """Player.damage içinden çağrılır; azaltılmış hasarı döndürür."""
        if self.dodge_t > 0:
            return 0.0
        env = ENV_RES.get(cause)
        if env:
            return amount * (1 - self.resist(env))
        if cause in ("Kaktüs dikeni", "Çiğ et"):
            return amount
        shield = self.equipment.get("offhand")
        if self.blocking and shield and shield[2] > 0 and self.health.stamina > 4:
            block = ITEMS[shield[0]].get("block", 0.5) * RARITY[meta_of(shield).get("r", 0)]["stat"]
            amount *= 1 - min(0.9, block)
            self.health.spend(6.0)
            self._wear_equipped("offhand")
            self.sound("block")
            self.floater(self.player.x, self.player.y + 40, "Engellendi")
        d = self.defense()
        if d > 0:
            amount *= 100.0 / (100.0 + 4.0 * d)
            self._wear_armor()
        return amount

    def _wear_equipped(self, slot, n=1):
        it = self.equipment.get(slot)
        if it and len(it) > 2 and it[2] > 0:
            it[2] = max(0, it[2] - n)
            if it[2] == 0:                       # v1.0.0.3.4: kırılan ekipman kalıcı olarak silinir
                self.equipment[slot] = None
                from .v1043.slots43 import spill
                spill(self, it)                      # 1.0.0.4.3 Gizli Cep: içindekiler kaybolmaz
                self.msg("%s kırıldı ve yok oldu!" % ITEMS[it[0]]["name"], 3)
                self.sound("break")

    def _wear_armor(self):
        pieces = [s for s in ("head", "chest", "hands", "legs", "feet") if self.equipment.get(s)]
        if pieces:
            self._wear_equipped(pieces[self.rng.randrange(len(pieces))])

    # ================================================================ saldırı
    def weapon(self):
        it = self.selected_item()
        if it and ITEMS[it]["cat"] == "weapon":
            s = self.inventory.slots[self.hotbar_index]
            if len(s) < 3 or s[2] > 0:
                return it, s
        return None, None

    def attack_stats(self):
        it, s = self.weapon()
        if it:
            st = weapon_stats(it, meta_of(s))
        else:
            tool = self.selected_item()
            dmg = ITEMS[tool].get("damage", 1) if tool else 1
            st = {"damage": dmg, "cd": C.ACTION_COOLDOWN, "crit": 0.04, "reach": ITEMS[tool].get("reach", 0) if tool else 0,
                  "range": 0, "dtype": "blunt"}
        st["damage"] *= 1 + self.stat("dmg")          # güç iksiri (zırhta hasar niteliği yok)
        st["damage"] *= self.trait("damage")          # v1.0.0.1 Savaşçı kişiliği
        st["crit"] += self.stat("crit")               # elmas yüzük vb.
        return st

    def roll_damage(self, st, target_spec):
        dmg = st["damage"]
        crit = self.rng.random() < st["crit"]
        if crit:
            dmg *= CRIT_MULT
        weak = target_spec.get("weak", {}).get(st["dtype"], 1.0)
        dmg *= weak
        dmg = max(1.0, dmg - target_spec.get("armor", 0))
        return dmg, crit, weak

    def friendly_fire_hit(self, st):
        """v1.0.0.3.4 dünya kuralı 'Çok oyunculuda dost ateşi': silahla öndeki diğer oyuncuya vurulur."""
        if not self.rules.get("friendly_fire", False) or not getattr(self, "guests", None):
            return False
        p = self.player
        fx, fy = p.facing
        me = getattr(self, "_cur_actor", None)
        for a in self.actors_here():
            if a is me:
                continue
            o = self.actor_player(a)
            if o is None or o is p or getattr(o, "health", 0) <= 0:
                continue
            dx, dy = o.x - p.x, o.y - p.y
            dist = math.hypot(dx, dy)
            if dist > 30 + st["reach"] + 10 or (dist > 14 and (dx * fx + dy * fy) / dist < 0.35):
                continue
            o.damage(st["damage"] * 0.5, "Dost ateşi")
            self.sound("hit")
            self.burst(o.x, o.y, (0.75, 0.1, 0.1), 4)
            return True
        return False

    def melee_target(self, reach):
        """Önündeki yay içinde (yaklaşık 100°) ve menzildeki en yakın hedef (canlı ya da boss)."""
        p = self.player
        fx, fy = p.facing
        best, bd = None, 1e9
        cands = [a for a in self.animals.animals if a.alive and not a.ambient] + \
            [b for b in getattr(self, "bosses", []) if b.alive]
        for a in cands:
            dx, dy = a.x - p.x, a.y - p.y
            dist = math.hypot(dx, dy)
            lim = 30 + reach + a.radius
            if dist > lim:
                continue
            if dist > 14 and (dx * fx + dy * fy) / dist < 0.35:
                continue                               # arkadaki hedefe vurulmaz
            if dist < bd:
                best, bd = a, dist
        return best

    def try_weapon_attack(self):
        """interact() içinden: silah varsa saldırır. True = eylem tüketildi."""
        it, s = self.weapon()
        if not it:
            return False
        info = ITEMS[it]
        st = self.attack_stats()
        p = self.player
        if info.get("ranged"):
            return self.fire(it, s, st)
        tgt = self.melee_target(st["reach"])
        p.action_cd = st["cd"] * self.health.effects["cd"]
        self.attack_anim = 0.18
        if tgt is None and self.friendly_fire_hit(st):
            return True
        if tgt is None:
            self.sound("swing")
            self.health.spend(1.0)
            return info.get("tool") is None              # savaş baltası boşta ağaç da kesebilsin
        self.hit_target(tgt, st, info.get("fx"))
        if self.use_dur42(self.hotbar_index):
            self.msg("%s kırıldı ve yok oldu!" % info["name"], 3)
            self.sound("break")
        if info.get("fx") == "quake":                    # Golem Çekici: çevredekiler de sarsılır
            for a in self.animals.animals:
                if a is not tgt and a.alive and not a.ambient and math.hypot(a.x - tgt.x, a.y - tgt.y) < 70:
                    self.hit_target(a, dict(st, damage=st["damage"] * 0.4), None)
        if info.get("sub") == "hammer":
            self._knockback(tgt, 26)
        return True

    def hit_target(self, tgt, st, fx=None):
        spec = tgt.spec
        dmg, crit, weak = self.roll_damage(st, spec)
        self.health.spend(2.5)
        p = self.player
        if getattr(tgt, "is_boss", False):
            killed = tgt.take_hit(dmg, st["dtype"], self)
        else:
            killed = self.animals.hit(tgt, dmg)
            if fx == "venom" and not killed:
                tgt.poison = 5.0
        txt = ("KRİTİK -%d" if crit else "-%d") % dmg
        if weak > 1.05:
            txt += " Etkili!"
        elif weak < 0.95:
            txt += " Etkisiz"
        self.floater(tgt.x, tgt.y + 30, txt)
        self.burst(tgt.x, tgt.y, (1, 0.85, 0.3) if crit else (0.75, 0.1, 0.1), 6 if crit else 4)
        self.sound("crit" if crit else "hit")
        if killed and not getattr(tgt, "is_boss", False):
            self._loot_animal(tgt)
        return killed

    def _knockback(self, a, d):
        p = self.player
        dx, dy = a.x - p.x, a.y - p.y
        L = math.hypot(dx, dy) or 1
        nx, ny = a.x + dx / L * d, a.y + dy / L * d
        if not self.world.collides(nx, ny, a.radius):
            a.x, a.y = nx, ny

    def _loot_animal(self, a):
        self.msg("%s avlandı." % SPECS[a.kind]["name"], 1.8)
        drops = dict(SPECS[a.kind]["drops"])
        for k, n in SPECS[a.kind].get("bonus", {}).items():
            drops[k] = drops.get(k, 0) + n
        if SPECS[a.kind].get("hide") and self.rng.random() < SPECS[a.kind]["hide"]:
            drops["hide"] = drops.get("hide", 0) + 1
        if a.age == "baby":
            drops = {k: 1 for k in drops if k == "raw_meat"}
        if self.rules.get("mob_loot", True):              # v1.0.0.3.4 dünya kuralı: ganimet kapalıysa düşmez
            self.drop_items(drops, a.x, a.y)
        self._journal_mark("creatures", a.kind)
        self.quest_event("kill", a.kind)
        vl, vs = self.village_here()
        if vs is not None and vs.get("alert", 0) > 0 and a.spec["ai"] in ("predator", "defensive"):
            vs["events"]["helped"] = self.day
            vs["kills"] = vs.get("kills", 0) + 1
            self.add_village_points(vl["v"]["vid"], 5)
            for nid in vs["npcs"]:
                o = self.npcs.get(nid)
                if o is not None and o.prof == "guard":
                    o.d["friend"] = min(100.0, o.d["friend"] + 3)

    # ================================================================ uzak saldırı
    def fire(self, it, s, st):
        info = ITEMS[it]
        p = self.player
        ammo = info.get("ammo")
        if ammo and self.inventory.count(ammo) <= 0 and not self.rules["creative"]:
            self.msg("%s yok!" % ITEMS[ammo]["name"], 1.5)
            p.action_cd = 0.4
            return True
        cost = info.get("stamina_cost", 0)
        mana = 10.0 if info.get("sub") == "staff" and (not self.rules["creative"] or self.rules.get("creative_survival")) else 0.0   # v1.0.0.3.4
        if mana and getattr(p, "mana", 100.0) < mana:
            self.msg("Asa için manan yetersiz.", 1.5)
            p.action_cd = 0.4
            return True
        if cost and self.health.stamina < cost:
            self.msg("Asa için enerjin yetersiz.", 1.5)
            p.action_cd = 0.4
            return True
        if mana:
            p.mana -= mana
        if ammo and not self.rules["creative"]:
            self.inventory.remove(ammo, 1)
        if cost:
            self.health.spend(cost)
        fx, fy = p.facing
        speed = 520.0 if info["sub"] != "staff" else 380.0
        self.projectiles.append({"x": p.x + fx * 14, "y": p.y + fy * 14, "vx": fx * speed, "vy": fy * speed,
                                 "left": st["range"], "st": st, "owner": "player", "kind": info["sub"],
                                 "fx": info.get("fx")})
        if self.use_dur42(self.hotbar_index):
            self.msg("%s kırıldı ve yok oldu!" % info["name"], 3)
            self.sound("break")
        p.action_cd = st["cd"] * self.health.effects["cd"]
        self.attack_anim = 0.18
        self.sound("shoot" if info["sub"] != "staff" else "zap")
        return True

    def enemy_projectile(self, x, y, tx, ty, dmg, kind, cause, speed=260.0, effect=None, rng=360.0):
        dx, dy = tx - x, ty - y
        L = math.hypot(dx, dy) or 1
        self.projectiles.append({"x": x, "y": y, "vx": dx / L * speed, "vy": dy / L * speed, "left": rng,
                                 "dmg": dmg, "owner": "enemy", "kind": kind, "cause": cause, "effect": effect})

    def update_projectiles(self, dt):
        if not self.projectiles:
            return
        p = self.player
        keep = []
        for pr in self.projectiles:
            step = math.hypot(pr["vx"], pr["vy"]) * dt
            pr["x"] += pr["vx"] * dt
            pr["y"] += pr["vy"] * dt
            pr["left"] -= step
            if pr["left"] <= 0 or self.world.tile_blocked(int(pr["x"] // TILE), int(pr["y"] // TILE)):
                if pr.get("kind") == "staff" and hasattr(self, "fx"):
                    self.fx("magic", pr["x"], pr["y"], 0.8)
                continue
            hit = False
            if pr["owner"] == "player":
                for a in [b for b in getattr(self, "bosses", []) if b.alive] + self.animals.animals:
                    if a.alive and not getattr(a, "ambient", False) and \
                            (a.x - pr["x"]) ** 2 + (a.y - pr["y"]) ** 2 < (a.radius + 5) ** 2:
                        self.hit_target(a, pr["st"], pr.get("fx"))
                        hit = True
                        if pr.get("kind") == "staff" and hasattr(self, "fx"):
                            self.fx("magic", pr["x"], pr["y"], 1.0)
                        break
            elif pr["owner"] != "mech":                  # 1.0.0.4.3: Ok Fırlatıcı'nın oku oyuncuya değmez
                for act in self.actors_here():
                    q = self.actor_player(act)
                    if (q.x - pr["x"]) ** 2 + (q.y - pr["y"]) ** 2 < (q.radius + 5) ** 2 and q.health > 0:
                        with self.acting(act):
                            self._enemy_proj_hit(pr)
                        hit = True
                        break
            if not hit:
                keep.append(pr)
        self.projectiles = keep

    def _enemy_proj_hit(self, pr):
        p = self.player
        if p.damage(pr["dmg"], pr["cause"]):
            if pr.get("effect") == "slow":
                self.slow_t = 2.5
                self.msg("Ağa takıldın, yavaşladın!", 1.5)
            elif pr.get("effect") == "poison" and self.rules["needs"]:
                self.health.add("poison")

    # ================================================================ kaçınma / savunma
    def dodge(self, mx=0.0, my=0.0):
        p = self.player
        if self.dodge_cd > 0 or self.dead or self.ride:
            return False
        if self.health.stamina < DODGE_COST and self.rules["needs"]:
            self.msg("Kaçınmak için enerjin yok.", 1.2)
            return False
        L = math.hypot(mx, my)
        dx, dy = (mx / L, my / L) if L > 0.2 else p.facing
        self.health.spend(DODGE_COST)
        self.dodge_t = 0.22
        self.dodge_cd = 0.9
        self._dodge_v = (dx * DODGE_DIST / 0.22, dy * DODGE_DIST / 0.22)
        p.invuln = max(p.invuln, 0.3)
        self.sound("dodge")
        return True

    def set_blocking(self, on):
        sh = self.equipment.get("offhand")
        self.blocking = bool(on and sh and sh[2] > 0)

    def update_combat(self, dt):
        self.combat_player_tick(dt)
        self.combat_world_tick(dt)

    def combat_player_tick(self, dt):
        """Oyuncuya özgü savaş zamanlayıcıları (çok oyunculuda her oyuncu için ayrı)."""
        p = self.player
        self.potion_cd = max(0.0, self.potion_cd - dt)
        self.dodge_cd = max(0.0, self.dodge_cd - dt)
        self.slow_t = max(0.0, self.slow_t - dt)
        self.attack_anim = max(0.0, getattr(self, "attack_anim", 0.0) - dt)
        if self.dodge_t > 0:
            self.dodge_t -= dt
            vx, vy = self._dodge_v
            nx, ny = p.x + vx * dt, p.y + vy * dt
            if not self.world.collides(nx, p.y, p.radius):
                p.x = nx
            if not self.world.collides(p.x, ny, p.radius):
                p.y = ny
        for k in list(self.buffs):
            self.buffs[k][1] -= dt
            if self.buffs[k][1] <= 0:
                del self.buffs[k]
                self.msg("İksirin etkisi geçti.", 1.5)
        regen = self.stat("stamina_regen")
        if regen > 0:
            self.health.stamina = min(100.0, self.health.stamina + 7.0 * regen * dt)

    def combat_world_tick(self, dt):
        for a in self.animals.animals:                        # zehirli hançer: süreli hasar
            if getattr(a, "poison", 0) > 0 and a.alive:
                a.poison -= dt
                a.hp -= 2.0 * dt
                if a.hp <= 0:
                    a.alive = False
                    self._loot_animal(a)
        self.update_projectiles(dt)

    # ================================================================ iksirler
    def drink_potion(self, slot_idx):
        s = self.inventory.slots[slot_idx]
        pid = s[0]
        pt = POTIONS[pid]
        if pt.get("heal") and self.potion_cd > 0:
            self.msg("Sağlık iksiri için %d sn bekle." % (self.potion_cd + 1), 1.5)
            return False
        buff = pt.get("buff")
        if buff:
            key = buff[0]
            group = pt.get("group")
            active_same = key in self.buffs
            if not active_same and len(self.buffs) >= MAX_BUFFS:
                self.msg("Vücudun daha fazla iksir etkisi kaldıramaz.", 2)
                return False
            if group:
                for other, ot in POTIONS.items():
                    if other != pid and ot.get("group") == group and ot.get("buff") and ot["buff"][0] in self.buffs:
                        del self.buffs[ot["buff"][0]]      # aynı gruptan iki iksir birlikte etki etmez
            self.buffs[key] = [buff[1], float(buff[2])]   # süre yenilenir, değer birikmez
        if pt.get("heal"):
            self.player.health = min(self.player.max_health, self.player.health + pt["heal"])
            self.potion_cd = pt.get("cooldown", 20)
        if pt.get("stamina"):
            self.health.stamina = min(100.0, self.health.stamina + pt["stamina"])
        for c in pt.get("cure", []):
            self.health.conditions.pop(c, None)
        self.inventory.remove_from_slot(slot_idx, 1)
        if self.inventory.add("wooden_bowl", 1):
            self.world.spawn_drop(["wooden_bowl", 1], self.player.x, self.player.y, delay=2.0)
        self.floater(self.player.x, self.player.y + 30, pt["name"])
        self.sound("drink")
        return True

    # ================================================================ geliştirme ve tamir
    def _gear_ref(self, where):
        """('inv', i) ya da ('eq', yuva) → yuva listesi."""
        kind, key = where
        return self.inventory.slots[key] if kind == "inv" else self.equipment.get(key)

    def _ensure_meta(self, s):
        if len(s) < 4 or not isinstance(s[3], dict):
            meta = new_meta(s[0], rarity=ITEMS[s[0]].get("rarity", 0))
            while len(s) < 3:
                s.append(ITEMS[s[0]].get("durability") or 0)
            s[3:] = [meta]
        return s[3]

    def can_upgrade(self, where, station=None):
        s = self._gear_ref(where)
        if not s or not ITEMS[s[0]].get("durability"):
            return "invalid"
        meta = meta_of(s) or {"lvl": 0, "r": ITEMS[s[0]].get("rarity", 0)}
        if meta.get("lvl", 0) >= max_level(s[0], meta):
            return "max"
        if not self.rules["creative"] and not self.near_station("anvil"):
            return "station"
        if not self.rules["creative"] and not self.inventory.has_all(upgrade_cost(s[0], meta)):
            return "materials"
        return "ok"

    def upgrade(self, where, trait):
        """Ekipmanı bir seviye geliştirir; oyuncu sunulan niteliklerden BİRİNİ seçer."""
        st = self.can_upgrade(where)
        if st != "ok":
            return False
        s = self._gear_ref(where)
        meta = self._ensure_meta(s)
        if trait not in upgrade_options(s[0], meta):
            return False
        if not self.rules["creative"]:
            for i, n in upgrade_cost(s[0], meta).items():
                self.inventory.remove(i, n)
        meta["lvl"] = meta.get("lvl", 0) + 1
        meta.setdefault("tr", {})[trait] = round(meta["tr"].get(trait, 0) + TRAITS[trait]["step"], 3)
        old_md = meta.get("md") or ITEMS[s[0]]["durability"]
        meta["md"] = max_dur(s[0], meta)
        s[2] = min(meta["md"], s[2] + (meta["md"] - old_md))
        self.msg("%s +%d: %s" % (ITEMS[s[0]]["name"], meta["lvl"], TRAITS[trait]["name"]), 2.5)
        self.sound("anvil")
        return True

    def repair_status(self, where):
        s = self._gear_ref(where)
        if not s or len(s) < 3:
            return "invalid", None
        cost = repair_cost(s[0], meta_of(s), s[2])
        if cost is None:
            return "full", None
        if not self.rules["creative"] and not self.near_station(repair_station(s[0])):
            return "station", cost
        if not self.rules["creative"] and not self.inventory.has_all(cost):
            return "materials", cost
        return "ok", cost

    def repair(self, where):
        st, cost = self.repair_status(where)
        if st != "ok":
            return False
        s = self._gear_ref(where)
        if not self.rules["creative"]:
            for i, n in cost.items():
                self.inventory.remove(i, n)
        md = meta_of(s).get("md") or ITEMS[s[0]]["durability"]
        s[2] = md                                       # kimlik ve nitelikler korunur
        self.inventory._changed()
        self.msg("%s tamir edildi." % ITEMS[s[0]]["name"], 2)
        self.sound("anvil")
        return True
