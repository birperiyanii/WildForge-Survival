"""v1.1.0 savaş kuralları: CombatMixin'in üstüne eklenen karışım (MRO'da önce gelir, super() ile eskiye düşer).

Gelen hasar sırası (mitigate_damage):
  kaçınma/yuvarlanma dokunulmazlığı → çevresel → kusursuz savunma / savuşturma (hasar yok, saldırgan sersemler,
  karşı saldırı penceresi) → büyü kalkanı (emer) → kalkanla blok (blok kapasitesi; biterse kalkan kırılır ve
  oyuncu sersemler) → element/fiziksel direnç ve savunma → durum çarpanları → gelen durum etkisi
Giden hasar sırası (hit_target):
  düşman kaçınma/blok → körlük ıskası → hasar parçaları (fiziksel + element) → kritik → element tepkileri →
  her parça için direnç (zırh delme, direnç delme) → durum etkileri → can emme / mana → teslim (hayvan / boss)"""

import math

from .. import config as C
from ..items import ITEMS
from ..entities import SPECS
from ..equipment import (POTIONS, RARITY, TRAITS, meta_of, weapon_stats, max_dur, new_meta)
from . import elements as E
from . import status as S
from . import combos as CB
from . import runes as R
from . import arms as A
from . import gear as G
from . import potions as P
from . import enemies as EN

PERFECT_WINDOW = 0.22        # sn: blok tuşuna bastıktan sonra kusursuz savunma penceresi
PARRY_WINDOW = 0.18
PARRY_CD = 1.2
COUNTER_WINDOW = 1.2
GUARD_REGEN = 22.0           # kalkan blok kapasitesi/sn (blok yokken)
GUARD_BREAK_STUN = 0.8
COMBO_WINDOW = 0.9
POWER_HOLD = 0.35            # sn: güçlü saldırı
CHARGE_HOLD = 1.0            # sn: şarjlı saldırı
WEIGHT_CAP = 22.0
SIDESTEP = {"dist": 52.0, "t": 0.14, "cost": 9.0, "cd": 0.45, "inv": 0.16}
ROLL = {"dist": 128.0, "t": 0.34, "cost": 24.0, "cd": 1.1, "inv": 0.42}
STATUS_CAUSE = {k: v["name"] for k, v in S.STATUS.items()}
STATUS_CAUSES = set(STATUS_CAUSE.values())
HOSTILE = ("predator", "defensive", "hunter")
GEAR_SLOTS = ("head", "chest", "hands", "legs", "feet", "offhand", "ring1", "ring2", "neck", "wrist", "charm", "cape",
              "belt", "brooch", "accessory")
CAUSE_INFO = {}              # saldırı adı -> {"elem", "status", "src"} (enemies.install doldurur)


def _rp(info, meta, key):
    """Rün gücü çarpanı: eşyanın kendisi + rünlü kalkan + set."""
    return 1.0 + info.get("rune_power", 0.0)


class CombatV110Mixin:
    # ================================================================ kurulum / kayıt
    def _init_combat(self, data=None):
        super()._init_combat(data)
        v = (data or {}).get("v110") or {}
        self._v110_reset_actor(v)

    def _v110_reset_actor(self, v=None):
        v = v or {}
        self.st110 = S.StatusSet(v.get("status"))
        self.def110 = {"guard": float(v.get("guard", 100.0)), "guard_t": 9.0, "parry_t": 0.0, "parry_cd": 0.0,
                       "counter_t": 0.0, "broken_t": 0.0, "bash_cd": 0.0, "sw_cd": 0.0}
        self.atk110 = {"combo": 0, "combo_t": 0.0, "hold": None, "special_cd": dict(v.get("special_cd", {})),
                       "lock": None, "req_warn": 0.0, "last": None}
        self.ammo_pref = {k: s for k, s in (v.get("ammo") or {}).items() if s in ITEMS}
        self.tox110 = {"tox": float(v.get("tox", 0.0)), "nausea": float(v.get("nausea", 0.0)), "mana_cd": 0.0}
        self._v110_cache = None
        self._init_magic(v.get("magic"))
        self._init_mastery(v.get("mastery"))

    def combat_dump(self):
        d = super().combat_dump()
        d["v110"] = {"ver": 1, "status": self.st110.dump(), "guard": round(self.def110["guard"], 1),
                     "special_cd": {k: round(t, 1) for k, t in self.atk110["special_cd"].items() if t > 0},
                     "ammo": dict(self.ammo_pref), "tox": round(self.tox110["tox"], 1),
                     "nausea": round(self.tox110["nausea"], 1), "magic": self.magic_dump(),
                     "mastery": self.mastery_dump()}
        return d

    def _v110_dirty(self):
        self._v110_cache = None
        if hasattr(self, "apply_skills"):
            self.apply_skills()

    def equip(self, inv_idx, target=None):
        info = None
        s = self.inventory.slots[inv_idx] if 0 <= inv_idx < len(self.inventory.slots) else None
        if s:
            info = ITEMS.get(s[0])
        if info and info.get("req") and self.char_level() < info["req"] and info.get("cat") == "armor":
            self.msg("%s için seviye %d gerekli (şu an %d). Etkisi azalır." % (info["name"], info["req"],
                                                                           self.char_level()), 2.5)
        ok = super().equip(inv_idx, target)
        if ok:
            self._v110_dirty()
        return ok

    def unequip(self, slot):
        ok = super().unequip(slot)
        if ok:
            self._v110_dirty()
        return ok

    def char_level(self):
        return self.skill_level() if hasattr(self, "skill_level") else 0

    # ================================================================ ekipman toplamları
    def gear110(self):
        """Kuşanılan ekipmandaki v1.1.0 katkıları (rün, element, set, özel özellik): önbellekli sözlük."""
        c = self._v110_cache
        if c is not None:
            return c
        tot = {}

        def add(k, v):
            tot[k] = tot.get(k, 0.0) + v
        rune_tot = {}
        rune_mult = 1.0 + A.set_stats(self.equipment).get("rune_power", 0.0)
        sh = self.equipment.get("offhand")
        if sh and ITEMS.get(sh[0], {}).get("fx") == "rune_guard":
            rune_mult += 0.25
        weight = 0.0
        for s in GEAR_SLOTS:
            it = self.equipment.get(s)
            if not it or it[0] not in ITEMS:
                continue
            info = ITEMS[it[0]]
            broken = info.get("durability") and len(it) > 2 and it[2] <= 0
            weight += info.get("weight", 0) if info.get("cat") == "armor" else 0
            if broken:
                continue
            meta = meta_of(it)
            kind = R.gear_kind(info)
            under = info.get("req", 0) > self.char_level()
            k_mult = 0.6 if under else 1.0
            if kind in ("armor", "shield"):
                for rid in meta.get("runes", []):
                    for k, v in R.rune_values(rid, kind).items():
                        if isinstance(v, (int, float)):
                            rune_tot[k] = rune_tot.get(k, 0.0) + v * rune_mult * k_mult
                el = meta.get("el")
                if el:
                    add("res_" + el, 0.08 * k_mult)
                sp = meta.get("sp")
                if sp:
                    add("fx_" + sp, 1)
                for k, v in (info.get("props") or {}).items():
                    if under and k in E.RES_KEYS:
                        add(k, -v * 0.4)                  # gereksinim karşılanmadan özellik %60
        for k, v in rune_tot.items():
            cap = R.RUNE_TOTAL_CAP.get(k)
            add(k, v if cap is None else (max(cap, v) if cap < 0 else min(cap, v)))
        for k, v in A.set_stats(self.equipment).items():
            add(k, v)
        it, s = self.weapon()
        if it:
            weight += ITEMS[it].get("weight", 0)
        tot["_weight"] = weight
        self._v110_cache = tot
        return tot

    def stat(self, key):
        v = super().stat(key)
        g = self.gear110()
        v += g.get(key, 0.0)
        if key.startswith("res_") and key != "res_all" and key[4:] in E.ELEMS:
            b = self.buffs.get("res_all")
            if b:
                v += b[0]
        v += self.mastery_stat(key)
        v += self.spell_buff_stat(key)
        return v

    def weight_load(self):
        cap = WEIGHT_CAP + self.mastery_stat("weight_cap")
        return self.gear110().get("_weight", 0.0), cap

    def move_bonus(self):
        m = super().move_bonus()
        w, cap = self.weight_load()
        if w > cap:
            m -= 0.015 * (w - cap)
        if self.blocking:
            sh = self.equipment.get("offhand")
            if sh and ITEMS.get(sh[0], {}).get("fx") == "light_guard":
                m += 0.25                              # blok cezasının yarısı geri
        st = self.st110
        if st.s:
            sm = st.speed_mult()
            if sm <= 0:
                return -1.0
            m -= 1.0 - sm
        if self.tox110["nausea"] > 0:
            m -= 0.25
        return max(-1.0, m)

    def stam_eff(self):
        return max(0.0, min(0.6, self.stat("stam_eff")))

    def spend_stamina(self, n):
        self.health.spend(n * (1.0 - self.stam_eff()))

    # ================================================================ gelen hasar
    def _find_attacker(self, r=110.0):
        p = self.player
        best, bd = None, r * r
        for a in [b for b in getattr(self, "bosses", []) if b.alive] + self.animals.animals:
            if not a.alive or getattr(a, "ambient", False) or getattr(a, "pet", False):
                continue
            if not getattr(a, "is_boss", False) and a.spec.get("ai") not in HOSTILE:
                continue
            d = (a.x - p.x) ** 2 + (a.y - p.y) ** 2
            lim = (r + getattr(a, "radius", 10)) ** 2
            if d < lim and d < bd + lim:
                best, bd = a, d
        return best

    def mitigate_damage(self, amount, cause):
        if self.dodge_t > 0:
            if self.mastery_has("lt_3a"):
                self.atk110["crit_t"] = 2.0
            self.mastery_xp("defense", 0.5)
            return 0.0
        if cause in STATUS_CAUSES:
            return amount
        env = {"Lav yanığı": "res_heat", "Mağara çökmesi": "res_fall", "Yorgunken ağır kaya": "res_fall"}.get(cause)
        if env:
            amount *= 1 - self.resist(env)
            if cause == "Lav yanığı":
                amount *= 1 - E.player_res(self.stat, "fire") * 0.5
            return amount
        if cause in ("Kaktüs dikeni", "Çiğ et"):
            return amount
        inc = getattr(self, "_incoming", None) or CAUSE_INFO.get(cause) or {}
        self._incoming = None
        elem = inc.get("elem")
        dv = self.def110
        shield = self.equipment.get("offhand")
        sh_ok = bool(shield and (len(shield) < 3 or shield[2] > 0))
        attacker = self._find_attacker()
        # --- kusursuz savunma / savuşturma
        perfect = self.blocking and sh_ok and dv["guard_t"] <= PERFECT_WINDOW + self.mastery_stat("perfect_win")
        parried = dv["parry_t"] > 0
        if perfect or parried:
            self._on_perfect(attacker, amount, parried, shield)
            return 0.0
        # --- büyü kalkanı
        amount = self.absorb_barrier(amount, attacker)
        if amount <= 0.01:
            return 0.0
        # --- kalkanla blok
        if self.blocking and sh_ok and dv["broken_t"] <= 0:
            amount = self._block(amount, attacker, shield, elem)
        # --- dirençler ve savunma
        if elem:
            amount = E.mitigate(amount, E.player_res(self.stat, elem))
        else:
            d = self.defense()
            if self.player.health < self.player.max_health * 0.3 and self.mastery_has("df_3a"):
                d *= 1.25
            if d > 0:
                amount *= 100.0 / (100.0 + 4.0 * d)
            amount = E.mitigate(amount, min(E.RES_GEAR_CAP, self.stat("res_phys")))
            self._wear_armor()
        amount *= 1.0 + self.st110.dmg_taken_bonus()
        # --- gelen durum etkisi
        stt = inc.get("status")
        if stt and amount > 0.5:
            self.player_status(stt[0], stt[1], stt[2], stt[3])
        # --- zırh özel özellikleri
        if attacker is not None and self.gear110().get("fx_thorns") and not inc.get("ranged"):
            self.deal_raw(attacker, amount * 0.15, "physical")
        if self.gear110().get("fx_second_wind") and self.player.health - amount < self.player.max_health * 0.25 \
                and dv["sw_cd"] <= 0:
            dv["sw_cd"] = 90.0
            self.st110.apply("regen", 5.0, 8.0)
            self.floater(self.player.x, self.player.y + 46, "İkinci Nefes")
        return amount

    def _on_perfect(self, attacker, amount, parried, shield):
        dv = self.def110
        dv["counter_t"] = COUNTER_WINDOW
        self.floater(self.player.x, self.player.y + 40, "Savuşturma!" if parried else "Kusursuz Savunma!")
        self.sound("block")
        self.burst(self.player.x, self.player.y, (1.0, 0.95, 0.5), 7)
        if attacker is not None:
            self.enemy_status(attacker, "stun", 1.0, 1.2 if parried else 1.0)
            if self.mastery_has("sh_3a") and not parried:
                self.deal_raw(attacker, amount * 0.5, "physical")
        if parried:
            dv["parry_t"] = 0.0
            self.mastery_xp("defense", 2.0)
        else:
            self.mastery_xp("shield", 2.0)
            if shield is not None:
                self._shield_fx(ITEMS[shield[0]].get("fx"), attacker, perfect=True)

    def _block(self, amount, attacker, shield, elem):
        dv = self.def110
        info = ITEMS[shield[0]]
        meta = meta_of(shield)
        blk = info.get("block", 0.5) * RARITY[min(len(RARITY) - 1, meta.get("r", 0))]["stat"]
        if info.get("fx") == "anti_dark" and attacker is not None and "dark" in getattr(attacker, "tags110", ()):
            blk += 0.3
        blk = min(0.92, blk + self.mastery_stat("block"))
        absorbed = amount * blk
        cost = absorbed * (1.0 - self.mastery_stat("block_cost")) * (1.0 - self.stam_eff())
        dv["guard"] -= cost
        if dv["guard"] <= 0:
            dv["guard"] = 0.0
            dv["broken_t"] = 2.0
            self.blocking = False
            self.player_status("stun", 1.0, GUARD_BREAK_STUN, resist=False)
            self.msg("Kalkan savunman kırıldı!", 1.5)
            self.sound("break")
            absorbed *= 0.5
        self.health.spend(3.0 * (1 - self.stam_eff()))
        self._wear_equipped("offhand")
        self.sound("block")
        self.floater(self.player.x, self.player.y + 40, "Engellendi")
        self.mastery_xp("shield", 0.6)
        self._shield_fx(info.get("fx"), attacker)
        if info.get("fx") == "mana_guard":
            p = self.player
            p.mana = min(p.max_mana, getattr(p, "mana", 0.0) + 4.0)
        return amount - absorbed

    def _shield_fx(self, fx, attacker, perfect=False):
        if attacker is None or not fx:
            return
        if fx == "burn_back":
            self.enemy_status(attacker, "burn", 1.0, 3.0)
        elif fx == "chill_back":
            self.enemy_status(attacker, "slow", 1.0, 0.45)
        elif fx == "shock_back":
            self.enemy_status(attacker, "shock", 1.0, 1.0)
        elif fx == "thorns":
            self.deal_raw(attacker, 4.0, "physical")
        elif fx == "bash" and perfect:
            self._knockback(attacker, 30)

    def guard_max(self):
        sh = self.equipment.get("offhand")
        if not sh:
            return 0.0
        info = ITEMS[sh[0]]
        g = info.get("guard", 60) * (1 + meta_of(sh).get("tr", {}).get("guard", 0))
        g *= 1 + self.stat("guard_buff") + self.mastery_stat("guard") + (0.2 if self.gear110().get("fx_bulwark") else 0)
        return g

    # ================================================================ oyuncu durum etkileri
    def player_status(self, sid, chance=1.0, power=None, dur=None, resist=True):
        d = S.STATUS.get(sid)
        if d is None:
            return False
        if sid == "burn" and self.stat("burn_immune") > 0:
            return False
        r = self._res_for(d.get("res")) if resist else 0.0
        if self.rng.random() > chance * (1.0 - r * 0.5):
            return False
        ok = self.st110.apply(sid, power, dur, resist=r)
        if ok and d["neg"]:
            self.floater(self.player.x, self.player.y + 52, d["name"])
        return ok

    def _res_for(self, key):
        if not key:
            return 0.0
        if key == "res_stun":
            return max(0.0, min(0.75, self.stat("res_stun")))
        t = "physical" if key == "res_phys" else key[4:]
        return max(0.0, E.player_res(self.stat, t))

    def _player_status_tick(self, dt):
        st = self.st110
        if not st:
            return
        dmg, heal, drain = st.tick(dt)
        p = self.player
        for t, v in dmg.items():
            if v > 0:
                name = {"fire": "Yanma", "nature": "Zehir Etkisi", "physical": "Kanama", "dark": "Enerji Emilimi",
                        "lightning": "Elektrik Çarpması", "toxin": "Asit"}.get(t, "Yanma")
                p.damage(v, name)
        if heal > 0:
            p.health = min(p.max_health, p.health + heal * st.heal_mult())
        if drain > 0:
            p.mana = max(0.0, getattr(p, "mana", 0.0) - drain * 1.5)
            self.health.stamina = max(0.0, self.health.stamina - drain * 2.0)

    # ================================================================ düşman durum etkileri
    def enemy_status(self, tgt, sid, chance=1.0, power=None, dur=None):
        d = S.STATUS.get(sid)
        if d is None or not getattr(tgt, "alive", False):
            return False
        EN.ensure(tgt)
        prof = getattr(tgt, "prof110", None) or {}
        if sid in prof.get("immune", ()):
            return False
        r = 0.0
        if d.get("res") and d["res"] != "res_stun":
            r = max(0.0, E.target_res(tgt, d["res"][4:] if d["res"] != "res_phys" else "physical"))
        cc = S.CC_TARGET_RES["boss"] if getattr(tgt, "is_boss", False) else 1.0
        if d["kind"] == "cc":
            cc *= 1.0 - prof.get("cc_res", 0.0)
        bonus = self.mastery_stat("status_chance")
        if self.rng.random() > min(1.0, chance + bonus) * (1.0 - r * 0.6):
            return False
        return S.of(tgt).apply(sid, power, dur, resist=r, cc_mult=cc)

    def deal_raw(self, tgt, dmg, dtype="physical"):
        """Direnç uygulanmış basit hasar (yansıma, dikenler, durum etkileri). Ganimet ve öldürme kuralları geçerli."""
        if not getattr(tgt, "alive", False) or dmg <= 0:
            return False
        EN.ensure(tgt)
        dmg = E.mitigate(dmg, E.target_res(tgt, dtype))
        if getattr(tgt, "is_boss", False):
            return tgt.take_hit(dmg, dtype, self)
        killed = self.animals.hit(tgt, dmg)
        if killed:
            self._loot_animal(tgt)
        return killed

    def _world_status_tick(self, dt):
        cands = [b for b in getattr(self, "bosses", []) if b.alive] + self.animals.animals
        for a in cands:
            st = getattr(a, "st110", None)
            if not st or not a.alive:
                continue
            dmg, heal, _drain = st.tick(dt)
            tot = 0.0
            for t, v in dmg.items():
                tot += E.mitigate(v, E.target_res(a, t))
            if tot > 0:
                if getattr(a, "is_boss", False):
                    a.take_hit(tot, "fire", self)
                else:
                    a.hp -= tot
                    a.hurt = max(getattr(a, "hurt", 0.0), 0.08)
                    if a.hp <= 0:
                        a.hp = 0.01
                        if self.animals.hit(a, 0.02):
                            self._loot_animal(a)
            if heal > 0 and not getattr(a, "is_boss", False):
                a.hp = min(a.spec["hp"] * getattr(a, "hp_mult", 1.0), a.hp + heal)

    # ================================================================ silah profili
    def weapon_profile(self, it, s):
        info = ITEMS[it]
        meta = meta_of(s)
        st = weapon_stats(it, meta)
        st["crit_mult"] = info.get("crit_mult", 1.8) + meta.get("tr", {}).get("crit_mult", 0.0)
        st["pen"] = info.get("pen", 0) + meta.get("tr", {}).get("pen", 0.0)
        st["elem"] = {}
        st["procs"] = []
        st["leech"] = 0.0
        st["mana_hit"] = 0.0
        st["vs_dark"] = 0.0
        st["sunder"] = bool(info.get("sunder"))
        st["hits"] = info.get("hits", 1)
        st["class"] = info.get("class", "light")
        st["weight"] = info.get("weight", 3)
        if info.get("el"):
            el, amt = info["el"]
            st["elem"][el] = st["elem"].get(el, 0.0) + amt
        if info.get("proc"):
            st["procs"].append((info["proc"][0], info["proc"][1], None, None))
        el = meta.get("el")
        if el:
            st["elem"][el] = st["elem"].get(el, 0.0) + st["damage"] * 0.25
            dflt = {"fire": "burn", "ice": "slow", "lightning": "shock", "water": "wet", "nature": "poison",
                    "light": "blind", "dark": "weaken", "crystal": "bleed"}[el]
            st["procs"].append((dflt, 0.12, None, None))
        rp = _rp(info, meta, None)
        for rid in meta.get("runes", []):
            vals = R.rune_values(rid, "weapon")
            if "dmg" in vals:
                st["damage"] *= 1 + vals["dmg"] * rp
            if "el" in vals:
                e = vals["elem"]
                st["elem"][e] = st["elem"].get(e, 0.0) + vals["el"] * rp
            if "proc" in vals:
                st["procs"].append((vals["proc"][0], vals["proc"][1] * rp, None, None))
            st["crit"] += vals.get("crit", 0) * rp
            st["leech"] += vals.get("leech", 0) * rp
            st["mana_hit"] += vals.get("mana_hit", 0) * rp
            st["vs_dark"] += vals.get("vs_dark", 0) * rp
            if "dur" in vals:
                pass
        sp = meta.get("sp")
        if sp == "bleed_edge":
            st["procs"].append(("bleed", 0.2, None, None))
        elif sp == "swift":
            st["cd"] *= 0.9
            st["crit"] += 0.05
        elif sp == "armor_break":
            st["pen"] += 4
        elif sp == "lunge":
            st["reach"] += 12
        elif sp == "concuss":
            st["procs"].append(("stun", 0.15, None, None))
        elif sp == "eagle":
            st["range"] *= 1.25
            st["crit"] += 0.08
        elif sp == "arcane_flow":
            st["mana_hit"] += 2
        st["sp"] = sp
        # büyüyle silah güçlendirme (Alevli Silah, Doğanın Gücü, Hızlandırılmış Elektrik)
        for k in ("enchant", "haste"):
            fx = self.spellfx.get(k)
            if fx:
                st["elem"][fx["el"]] = st["elem"].get(fx["el"], 0.0) + fx["dmg"] * (1 + self.mastery_stat("ench_dmg"))
                if fx.get("status"):
                    s_ = fx["status"]
                    st["procs"].append((s_[0], s_[1] + self.mastery_stat("ench_proc"), s_[2], s_[3]))
                if k == "haste":
                    st["cd"] *= 1.0 - fx.get("haste", 0.0)
        st["damage"] *= 1 + self.stat("dmg")
        st["damage"] *= self.trait("damage")
        st["crit"] += self.stat("crit")
        branch = st["class"]
        st["damage"] *= 1 + self.mastery_dmg(branch, info)
        st["cd"] *= 1 - self.mastery_stat("atk_speed_" + branch)
        st["crit"] += self.mastery_stat("crit_" + branch)
        st["crit_mult"] += self.mastery_stat("crit_mult_" + branch)
        st["pen"] += self.mastery_stat("pen")
        st["reach"] += self.mastery_stat("reach_" + branch)
        if self.atk110.get("crit_t", 0) > 0:
            st["crit"] += 1.0
        st["damage"] *= self.st110.dmg_dealt_mult()
        req = info.get("req", 0)
        if req and self.char_level() < req:
            st["damage"] *= 0.6
            st["cd"] *= 1.2
            if self.atk110["req_warn"] <= 0:
                self.atk110["req_warn"] = 20.0
                self.msg("%s için seviye %d gerekli: zayıf ve yavaş kullanıyorsun." % (info["name"], req), 3)
        st["cd"] = max(0.12, st["cd"])
        st["crit"] = min(0.9 if self.atk110.get("crit_t", 0) <= 0 else 1.0, st["crit"])
        st["item"] = it
        return st

    def attack_stats(self):
        it, s = self.weapon()
        if it:
            return self.weapon_profile(it, s)
        return super().attack_stats()

    # ================================================================ hedef seçimi
    def _hostiles(self, x, y, r):
        out = []
        for a in [b for b in getattr(self, "bosses", []) if b.alive] + self.animals.animals:
            if not a.alive or getattr(a, "ambient", False) or getattr(a, "pet", False):
                continue
            d2 = (a.x - x) ** 2 + (a.y - y) ** 2
            if d2 <= (r + getattr(a, "radius", 8)) ** 2:
                out.append((d2, a))
        out.sort(key=lambda t: t[0])
        return [a for _, a in out]

    @staticmethod
    def _uid(a):
        return "boss:" + a.bid if getattr(a, "is_boss", False) else "a:%s" % getattr(a, "uid", id(a))

    def locked_target(self):
        uid = self.atk110.get("lock")
        if not uid:
            return None
        p = self.player
        for a in self._hostiles(p.x, p.y, 420):
            if self._uid(a) == uid:
                return a
        self.atk110["lock"] = None
        return None

    def auto_target(self, rng):
        """v1.0.0.3.5: kilit yoksa fırlatılan/atılan saldırı için menzildeki canlıya otomatik odak.
        Önce düşmanlar, sonra diğer canlılar; önündeki (yaklaşık 150° koni) yakın olan öne geçer."""
        t = self.locked_target()
        p = self.player
        if t is not None and math.hypot(t.x - p.x, t.y - p.y) <= rng + 40:
            return t
        if not self.settings_auto_aim():
            return None
        fx, fy = p.facing
        best = None
        for a in self._hostiles(p.x, p.y, rng):
            if getattr(a, "dead", False) or a.hp <= 0:
                continue
            dx, dy = a.x - p.x, a.y - p.y
            d = math.hypot(dx, dy) or 1.0
            ahead = (dx * fx + dy * fy) / d >= -0.26
            hostile = getattr(a, "is_boss", False) or a.spec.get("ai") in HOSTILE or getattr(a, "angry", 0) > 0
            key = (0 if hostile else 1, 0 if ahead else 1, d)
            if best is None or key < best[0]:
                best = (key, a)
        return best[1] if best else None

    def settings_auto_aim(self):
        return bool(getattr(self, "settings", {}).get("auto_aim", True)) if isinstance(
            getattr(self, "settings", None), dict) else True

    def target_cycle(self, step=1):
        """Hedef seçimi: yakındaki düşmanlar arasında sırayla kilitlenir; listenin sonunda kilit kalkar."""
        p = self.player
        cands = [a for a in self._hostiles(p.x, p.y, 300)
                 if getattr(a, "is_boss", False) or a.spec.get("ai") in HOSTILE or a.angry > 0]
        cur = self.atk110.get("lock")
        ids = [self._uid(a) for a in cands]
        if not cands:
            self.atk110["lock"] = None
            self.msg("Yakında hedef yok.", 1.2)
            return None
        if cur in ids:
            i = ids.index(cur) + step
            if i >= len(ids) or i < 0:
                self.atk110["lock"] = None
                self.msg("Hedef kilidi kalktı.", 1.0)
                return None
        else:
            i = 0
        self.atk110["lock"] = ids[i]
        a = cands[i]
        self.msg("Hedef: %s" % (a.spec.get("name", "?")), 1.2)
        return a

    def target_info(self):
        """Arayüz için kilitli hedefin özeti: ad, can oranı, dirençler/zayıflıklar, durum etkileri."""
        a = self.locked_target()
        if a is None:
            return None
        mx = getattr(a, "max_hp", None) or a.spec.get("hp", 1) * getattr(a, "hp_mult", 1.0)
        res = {}
        for t in E.ALL_TYPES:
            v = E.target_res(a, t)
            if abs(v) > 0.04:
                res[t] = v
        st = getattr(a, "st110", None)
        return {"name": a.spec.get("name", "?"), "hp": max(0.0, a.hp) / max(1.0, mx), "res": res,
                "status": st.icons() if st else [], "boss": getattr(a, "is_boss", False),
                "phase": getattr(a, "phase110", None)}

    def _face(self, tgt):
        p = self.player
        dx, dy = tgt.x - p.x, tgt.y - p.y
        L = math.hypot(dx, dy)
        if L > 1:
            p.facing = (dx / L, dy / L)

    def melee_target(self, reach):
        t = self.locked_target()
        if t is not None:
            p = self.player
            if math.hypot(t.x - p.x, t.y - p.y) <= 30 + reach + t.radius:
                self._face(t)
                return t
        return super().melee_target(reach)

    # ================================================================ saldırı
    def try_weapon_attack(self, mult=1.0, mode="normal"):
        it, s = self.weapon()
        if not it:
            return False
        if not self.st110.can_act():
            self.msg("Hareket edemiyorsun!", 1.0)
            self.player.action_cd = 0.3
            return True
        info = ITEMS[it]
        st = self.weapon_profile(it, s)
        p = self.player
        if info.get("ranged"):
            t = self.auto_target(st.get("range", 300) * 0.95)
            if t is not None:
                self._face(t)
            return self.fire_v110(it, s, st, mult=mult, mode=mode)
        a = self.atk110
        if mode == "normal":
            combo = info.get("combo") or (1.0,)
            win = COMBO_WINDOW + self.mastery_stat("combo_win")
            if a["combo_t"] > 0 and a["last"] == it:
                a["combo"] = (a["combo"] + 1) % len(combo)
            else:
                a["combo"] = 0
            a["combo_t"] = win
            a["last"] = it
            step = a["combo"]
            mult *= combo[step]
            final = step == len(combo) - 1 and len(combo) > 1
            if final:
                mult *= 1 + self.mastery_stat("combo_final")
        else:
            final = False
            a["combo"] = 0
        if self.def110["counter_t"] > 0:
            self.def110["counter_t"] = 0.0
            st["crit"] = 1.0
            mult *= 1.3 * (1 + self.mastery_stat("counter_dmg"))
            if self.gear110().get("fx_riposte"):
                mult *= 1.3
            st["counter"] = True
            self.floater(p.x, p.y + 44, "Karşı Saldırı!")
        st["damage"] *= mult
        st["mode"] = mode
        cd = st["cd"] * (1.4 if mode == "power" else 1.7 if mode == "charged" else 1.0)
        p.action_cd = cd * self.health.effects["cd"] + self.st110.attack_delay()
        self.attack_anim = 0.18
        self.spend_stamina(1.0 + st["weight"] * 0.35)
        reach = st["reach"] + (30 if mode == "charged" else 0)
        if mode == "charged":
            targets = self._arc_targets(reach + 30, 0.0)
        else:
            tgt = self.melee_target(reach)
            targets = [tgt] if tgt is not None else []
        if not targets:
            self.sound("swing")
            return info.get("tool") is None
        for tgt in targets:
            for _h in range(int(st["hits"])):
                if not tgt.alive:
                    break
                self.hit_target(tgt, st, info.get("fx"))
            if final and tgt.alive and st["class"] == "heavy":
                self._knockback(tgt, 22)
            if final and tgt.alive and self.mastery_has("ml_3a"):
                self.enemy_status(tgt, "stun", 1.0, 0.6)
            if mode in ("power", "charged") and tgt.alive:
                self.enemy_status(tgt, "stun", 0.35 if mode == "power" else 0.6, 1.0, 0.8)
                c = getattr(tgt, "c110", None)
                if c is not None and st.get("sunder"):
                    c["sunder_t"] = 3.0
        self.inventory.use_durability(self.hotbar_index)
        if s[2] <= 0:
            self.msg("%s kırıldı! Tamir etmelisin." % info["name"], 3)
            self.sound("break")
        tgt = targets[0]
        if info.get("fx") == "quake":
            for a2 in self.animals.animals:
                if a2 is not tgt and a2.alive and not a2.ambient and math.hypot(a2.x - tgt.x, a2.y - tgt.y) < 70:
                    self.hit_target(a2, dict(st, damage=st["damage"] * 0.4), None)
        if info.get("sub") == "hammer" and tgt.alive:
            self._knockback(tgt, 26)
        self.mastery_xp(st["class"] if st["class"] in ("heavy", "light") else "melee", 1.0)
        self.mastery_xp("melee", 0.5)
        if st["elem"]:
            self.mastery_xp("spellblade", 0.5)
            if self.mastery_has("sb_3a"):
                self.reduce_spell_cds(0.3)
        return True

    def _arc_targets(self, reach, cos_min=0.35, extra=0):
        p = self.player
        fx, fy = p.facing
        out = []
        for a in self._hostiles(p.x, p.y, reach + 30):
            dx, dy = a.x - p.x, a.y - p.y
            d = math.hypot(dx, dy)
            if d > 14 and (dx * fx + dy * fy) / d < cos_min:
                continue
            out.append(a)
        return out

    def attack_hold_start(self):
        self.atk110["hold"] = self.play_time
        return True

    def attack_release(self, held=None):
        """Saldırı düğmesi bırakıldı. held: basılı tutma süresi (sn); verilmezse ölçülen süre.
        Yakın dövüş: <0.35 normal, ≥0.35 güçlü, ≥1.0 şarjlı (alan) saldırı. Yay/arbalet: çekme süresine göre şarj."""
        a = self.atk110
        if held is None:
            held = self.play_time - a["hold"] if a.get("hold") is not None else 0.0
        a["hold"] = None
        held = max(0.0, min(3.0, float(held)))
        if self.player.action_cd > 0 or self.dead:
            return False
        it, s = self.weapon()
        if not it:
            self.interact()
            return True
        info = ITEMS[it]
        if info.get("ranged") and info.get("sub") in ("bow", "crossbow", "staff"):
            mx = info.get("charge", 1.0)
            spd = 1.0 + self.mastery_stat("draw_speed")
            k = min(1.0, held * spd / 1.2)
            return self.try_weapon_attack(mult=1.0 + (mx - 1.0) * k, mode="charged" if k >= 0.99 else "normal")
        if held >= CHARGE_HOLD:
            cost = (16 + info.get("weight", 3) * 1.5) * (1 - self.mastery_stat("power_cost"))
            if self.health.stamina < cost and self.rules["needs"]:
                self.msg("Şarjlı saldırı için enerjin yok.", 1.2)
                return self.try_weapon_attack()
            self.spend_stamina(cost)
            self.mastery_xp("heavy" if info.get("class") == "heavy" else "melee", 1.0)
            return self.try_weapon_attack(mult=info.get("power", 1.6) * 1.3, mode="charged")
        if held >= POWER_HOLD:
            cost = (10 + info.get("weight", 3)) * (1 - self.mastery_stat("power_cost"))
            if self.health.stamina < cost and self.rules["needs"]:
                self.msg("Güçlü saldırı için enerjin yok.", 1.2)
                return self.try_weapon_attack()
            self.spend_stamina(cost)
            return self.try_weapon_attack(mult=info.get("power", 1.6), mode="power")
        return self.try_weapon_attack()

    # ================================================================ özel saldırı
    def special_attack(self):
        it, s = self.weapon()
        if not it or self.dead:
            return False
        info = ITEMS[it]
        sid = info.get("special")
        sp = A.SPECIALS.get(sid)
        if sp is None:
            self.msg("Bu silahın özel saldırısı yok.", 1.2)
            return False
        a = self.atk110
        cdl = a["special_cd"].get(sid, 0.0)
        if cdl > 0:
            self.msg("%s için %d sn bekle." % (sp["name"], cdl + 1), 1.2)
            return False
        if not self.st110.can_act():
            return False
        if self.health.stamina < sp["stam"] and self.rules["needs"]:
            self.msg("Enerjin yetersiz.", 1.2)
            return False
        p = self.player
        if sp.get("mana") and getattr(p, "mana", 0.0) < sp["mana"] and not self.rules["creative"]:
            self.msg("Manan yetersiz.", 1.2)
            return False
        st = self.weapon_profile(it, s)
        ok = self._run_special(sid, info, s, st)
        if not ok:
            return False
        if sp.get("mana") and not self.rules["creative"]:
            p.mana -= sp["mana"]
        self.spend_stamina(sp["stam"])
        a["special_cd"][sid] = sp["cd"] * (1 - self.mastery_stat("special_cd"))
        p.action_cd = max(p.action_cd, 0.45)
        self.attack_anim = 0.3
        self.floater(p.x, p.y + 48, sp["name"])
        self.mastery_xp("melee" if not info.get("ranged") else "ranged", 2.0)
        return True

    def _run_special(self, sid, info, s, st):
        p = self.player
        t = self.locked_target() or self.melee_target(st["reach"] + 20)
        if sid == "whirl":
            hit = self._hostiles(p.x, p.y, st["reach"] + 44)
            for a in hit:
                self.hit_target(a, dict(st, damage=st["damage"] * 1.2))
            self.sound("swing")
            return True
        if sid == "quake":
            for a in self._hostiles(p.x, p.y, 92):
                self.hit_target(a, dict(st, damage=st["damage"] * 1.3))
                self.enemy_status(a, "stun", 1.0, 1.0)
            if hasattr(self, "fx"):
                self.fx("explosion", p.x, p.y, 1.0)
            return True
        if sid == "cleave":
            for a in self._arc_targets(st["reach"] + 34, -0.2):
                self.hit_target(a, dict(st, damage=st["damage"] * 1.6, procs=st["procs"] + [("bleed", 0.5, None, None)]))
            self.sound("swing")
            return True
        if sid == "thrust":
            fx, fy = p.facing
            L = st["reach"] + 70
            for a in self._hostiles(p.x, p.y, L + 20):
                dx, dy = a.x - p.x, a.y - p.y
                along = dx * fx + dy * fy
                side = abs(dx * fy - dy * fx)
                if 0 < along <= L + a.radius and side < 18 + a.radius:
                    self.hit_target(a, dict(st, damage=st["damage"] * 1.4, pen=st["pen"] + 4))
            return True
        if sid == "volley":
            return self.fire_v110(self.selected_item(), s, st, spread=5)
        if sid == "pierce_shot":
            return self.fire_v110(self.selected_item(), s, st, pierce=99, mult=1.3)
        if sid == "triple":
            return self.fire_v110(self.selected_item(), s, st, burst=3)
        if sid == "spin_throw":
            return self.fire_v110(self.selected_item(), s, st, pierce=1, ret=True)
        if sid == "arcane_burst":
            for a in self._hostiles(p.x, p.y, 92):
                self.hit_target(a, dict(st, damage=st["damage"] * 1.5, spell=True))
            if hasattr(self, "fx"):
                self.fx("magic", p.x, p.y, 1.6)
            return True
        if sid == "elemental":
            el = next(iter(st["elem"]), None) or "crystal"
            self.spawn_spell_proj(p.x, p.y, p.facing, {"damage": st["damage"] * 1.6, "dtype": el, "crit": st["crit"],
                                                        "crit_mult": 1.6, "spell": True, "procs": st["procs"]},
                                  speed=440, rng=320, kind="spell_" + el)
            return True
        if t is None:
            self.msg("Önünde hedef yok.", 1.0)
            return False
        if sid == "sunder":
            c = getattr(t, "c110", None)
            if c is not None:
                c["sunder_t"] = 6.0 * (1 + self.mastery_stat("sunder_dur"))
            self.hit_target(t, dict(st, damage=st["damage"] * 1.5, pen=99, sunder=True))
            self.floater(t.x, t.y + 40, "Savunma kırıldı")
            return True
        if sid == "backstab":
            dx, dy = t.x - p.x, t.y - p.y
            L = math.hypot(dx, dy) or 1
            bx, by = t.x + dx / L * (t.radius + 14), t.y + dy / L * (t.radius + 14)
            if not self.world.collides(bx, by, p.radius):
                p.x, p.y = bx, by
                self._face(t)
            self.hit_target(t, dict(st, damage=st["damage"] * 1.5, crit=1.0,
                                    procs=st["procs"] + [("bleed", 1.0, None, None)]))
            return True
        if sid == "flurry":
            for _ in range(6):
                if t.alive:
                    self.hit_target(t, dict(st, damage=st["damage"] * 0.7))
            return True
        if sid == "stagger":
            self.hit_target(t, dict(st, damage=st["damage"] * 1.3))
            self.enemy_status(t, "stun", 1.0, 1.0, 1.2)
            self._knockback(t, 40)
            return True
        return False

    # ================================================================ uzak saldırı
    def ammo_for(self, info):
        fam = None
        sub = info.get("sub")
        if info.get("thrown"):
            return info.get("ammo"), {}
        if sub == "bow":
            fam = "arrow"
        elif sub == "crossbow":
            fam = "bolt"
        if fam is None:
            return None, {}
        pref = self.ammo_pref.get(fam)
        order = ([pref] if pref else []) + [a for a in A.AMMO_FAMILIES[fam] if a != pref]
        for a in order:
            if self.inventory.count(a) > 0 or self.rules["creative"]:
                return a, A.AMMO.get(a, {})
        return fam, {}

    def set_ammo(self, ammo_id):
        a = A.AMMO.get(ammo_id)
        if a is None:
            return False
        self.ammo_pref[a["fam"]] = ammo_id
        self.msg("Mühimmat: %s" % ITEMS[ammo_id]["name"], 1.2)
        return True

    def fire_v110(self, it, s, st, mult=1.0, mode="normal", spread=0, pierce=0, burst=0, ret=False):
        info = ITEMS[it]
        p = self.player
        ammo, ad = self.ammo_for(info)
        need = max(1, spread or burst or 1)
        thrown = info.get("thrown")
        if info.get("sub") == "staff" or info.get("mana"):
            mana = info.get("mana", 10.0)
            if not self.rules["creative"] and getattr(p, "mana", 100.0) < mana:
                self.msg("Manan yetersiz.", 1.5)
                p.action_cd = 0.4
                return True
            if not self.rules["creative"]:
                p.mana -= mana * (1 - min(0.5, self.stat("mana_eff")))
            ammo = None
        elif ammo:
            have = self.inventory.count(ammo) if not thrown else (s[1] if len(s) > 1 else 1)
            if have <= 0 and not self.rules["creative"]:
                self.msg("%s yok!" % ITEMS[ammo]["name"] if ammo in ITEMS else "Mühimmat yok!", 1.5)
                p.action_cd = 0.4
                return True
            need = min(need, have) if not self.rules["creative"] else need
            if not self.rules["creative"]:
                save = self.mastery_stat("ammo_save")
                n_use = sum(1 for _ in range(need) if self.rng.random() >= save)
                if thrown:
                    self.inventory.remove_from_slot(self.hotbar_index, n_use)
                elif n_use:
                    self.inventory.remove(ammo, n_use)
        st = dict(st)
        st["damage"] *= mult * ad.get("dmg", 1.0)
        st["elem"] = dict(st["elem"])
        st["procs"] = list(st["procs"])
        if ad.get("el"):
            e, frac = ad["el"]
            st["elem"][e] = st["elem"].get(e, 0.0) + st["damage"] * frac
        if ad.get("rune"):
            for rid in meta_of(s).get("runes", []):
                pr = R.parse_rune(rid)
                if pr and R.RUNES[pr[0]].get("elem"):
                    e = R.RUNES[pr[0]]["elem"]
                    st["elem"][e] = st["elem"].get(e, 0.0) + st["damage"] * 0.4
            st["res_pen"] = ad.get("res_pen", 0.0)
        if ad.get("status"):
            st["procs"].append(ad["status"])
        st["pen"] += ad.get("pen", 0)
        st["crit"] += ad.get("crit", 0)
        rng = st["range"] * ad.get("range", 1.0) * (1 + self.mastery_stat("range"))
        speed = (520.0 if info["sub"] != "staff" else 380.0) * ad.get("speed", 1.0)
        n_pierce = pierce + ad.get("pierce", 0) + int(self.mastery_stat("pierce"))
        fx, fy = p.facing
        dirs = []
        if spread:
            for k in range(spread):
                ang = math.radians((k - (spread - 1) / 2) * 9)
                ca, sa = math.cos(ang), math.sin(ang)
                dirs.append((fx * ca - fy * sa, fx * sa + fy * ca, 0.0))
        elif burst:
            dirs = [(fx, fy, 0.12 * k) for k in range(burst)]
        else:
            dirs = [(fx, fy, 0.0)]
        if self.gear110().get("fx_multishot") or meta_of(s).get("sp") == "multishot":
            if self.rng.random() < 0.2:
                dirs.append((fx, fy, 0.1))
        kind = {"bow": "arrow", "crossbow": "bolt", "staff": "staff", "thrown": "knife"}.get(info["sub"], "arrow")
        for dx, dy, delay in dirs:
            pr = self._proj()
            pr.update({"x": p.x + dx * 14, "y": p.y + dy * 14, "vx": dx * speed, "vy": dy * speed, "left": rng,
                       "st": st, "owner": "player", "kind": kind, "fx": info.get("fx"), "v110": True,
                       "pierce": n_pierce, "hit": [], "knock": ad.get("knock", 0), "delay": delay,
                       "actor": self._actor_name(), "ret": ret, "drop": it if thrown else None})
            self.projectiles.append(pr)
        if not thrown:
            self.inventory.use_durability(self.hotbar_index)
        p.action_cd = st["cd"] * self.health.effects["cd"] * (1.3 if mode == "charged" else 1.0) + \
            self.st110.attack_delay()
        self.attack_anim = 0.18
        self.sound("shoot" if info["sub"] != "staff" else "zap")
        self.mastery_xp("ranged", 0.8)
        return True

    def _actor_name(self):
        a = getattr(self, "_cur_actor", None)
        return a.name if a is not None else "Host"

    def _actor_by_name(self, name):
        h = getattr(self, "host_actor", None)
        if h is None or name in (None, h.name):
            return h
        return self.guests.get(name) or h

    def _proj(self):
        pool = getattr(self, "_pool110", None)
        if pool:
            d = pool.pop()
            d.clear()
            return d
        return {}

    def _recycle(self, pr):
        pool = self.__dict__.setdefault("_pool110", [])
        if len(pool) < 96:
            pool.append(pr)

    # ================================================================ mermi güncelleme
    def update_projectiles(self, dt):
        if not self.projectiles:
            return
        keep = []
        legacy = []
        for pr in self.projectiles:
            if pr.get("v110") or pr.get("zone"):
                if self._step_v110(pr, dt):
                    keep.append(pr)
                else:
                    self._recycle(pr)
            else:
                legacy.append(pr)
        if legacy:
            self.projectiles = legacy
            self._reflect_scan(legacy)
            super().update_projectiles(dt)
            keep.extend(self.projectiles)
        self.projectiles = keep

    def _reflect_scan(self, prs):
        """Enerji Yansıtma / kristal kalkan kusursuz bloğu: oyuncuya yaklaşan düşman mermileri geri döner."""
        for act in self.all_actors():
            with self.acting(act):
                refl = self.spellfx.get("reflect", 0) > 0
                sh = self.equipment.get("offhand")
                if not refl and not (sh and ITEMS.get(sh[0], {}).get("fx") == "reflect" and self.blocking
                                     and self.def110["guard_t"] <= PERFECT_WINDOW):
                    continue
                q = self.player
                for pr in prs:
                    if pr.get("owner") == "enemy" and (q.x - pr["x"]) ** 2 + (q.y - pr["y"]) ** 2 < 40 ** 2:
                        pr["owner"] = "player"
                        pr["vx"], pr["vy"] = -pr["vx"], -pr["vy"]
                        pr["left"] = 300
                        pr["st"] = {"damage": pr.get("dmg", 8) * 1.5, "dtype": pr.get("elem") or "crystal",
                                    "crit": 0.1, "dtype_name": "reflect"}
                        self.floater(q.x, q.y + 40, "Yansıtıldı!")

    def _step_v110(self, pr, dt):
        if pr.get("zone"):
            return self._step_zone(pr, dt)
        if pr.get("delay", 0) > 0:
            pr["delay"] -= dt
            return True
        step = math.hypot(pr["vx"], pr["vy"]) * dt
        pr["x"] += pr["vx"] * dt
        pr["y"] += pr["vy"] * dt
        pr["left"] -= step
        blocked = self.world.tile_blocked(int(pr["x"] // C.TILE), int(pr["y"] // C.TILE))
        if pr["left"] <= 0 or blocked:
            if pr.get("ret") and not blocked and not pr.get("returned"):
                pr["returned"] = True
                pr["vx"], pr["vy"] = -pr["vx"], -pr["vy"]
                pr["left"] = 200
                pr["hit"] = []
                return True
            self._proj_end(pr)
            return False
        if pr["owner"] == "player":
            for a in [b for b in getattr(self, "bosses", []) if b.alive] + self.animals.animals:
                if not a.alive or getattr(a, "ambient", False) or getattr(a, "pet", False):
                    continue
                if (a.x - pr["x"]) ** 2 + (a.y - pr["y"]) ** 2 >= (a.radius + 6) ** 2:
                    continue
                uid = self._uid(a)
                if uid in pr["hit"]:
                    continue
                pr["hit"].append(uid)
                act = self._actor_by_name(pr.get("actor"))
                with self.acting(act):
                    self.hit_target(a, pr["st"], pr.get("fx"))
                    if pr.get("knock") and a.alive:
                        self._knockback(a, pr["knock"])
                    if pr.get("aoe"):
                        self._aoe(pr["x"], pr["y"], pr["aoe"], pr["st"], skip=a)
                if pr.get("kind", "").startswith("spell") and hasattr(self, "fx"):
                    self.fx("magic", pr["x"], pr["y"], 1.0)
                if pr["pierce"] > 0:
                    pr["pierce"] -= 1
                    continue
                self._proj_end(pr, hit=True)
                return False
        else:
            for act in self.all_actors():
                q = self.actor_player(act)
                if q.health > 0 and (q.x - pr["x"]) ** 2 + (q.y - pr["y"]) ** 2 < (q.radius + 6) ** 2:
                    with self.acting(act):
                        self._enemy_proj_hit(pr)
                    return False
        return True

    def _proj_end(self, pr, hit=False):
        if pr.get("aoe") and not hit and pr["owner"] == "player":
            act = self._actor_by_name(pr.get("actor"))
            with self.acting(act):
                self._aoe(pr["x"], pr["y"], pr["aoe"], pr["st"])
        if pr.get("drop") and self.rng.random() < 0.65:          # fırlatılan bıçak/balta yerden alınabilir
            x, y = pr["x"], pr["y"]
            if self.world.collides(x, y, 4):
                x, y = x - pr["vx"] * 0.03, y - pr["vy"] * 0.03
            self.world.spawn_drop([pr["drop"], 1], x, y, delay=0.8)
        if pr.get("kind", "").startswith("spell") and hasattr(self, "fx"):
            self.fx("magic", pr["x"], pr["y"], 0.8)

    def _aoe(self, x, y, r, st, skip=None, factor=0.6):
        for a in self._hostiles(x, y, r):
            if a is not skip and a.alive:
                self.hit_target(a, dict(st, damage=st["damage"] * factor, aoe_hit=True))

    def _enemy_proj_hit(self, pr):
        if pr.get("elem") or pr.get("status"):
            self._incoming = {"elem": pr.get("elem"), "status": pr.get("status"), "ranged": True}
        else:
            inf = CAUSE_INFO.get("__atk_%s" % pr.get("kind"))
            if inf:
                self._incoming = dict(inf, ranged=True)
        p = self.player
        if p.damage(pr["dmg"], pr["cause"]):
            if pr.get("effect") == "slow":
                self.slow_t = 2.5
                self.msg("Ağa takıldın, yavaşladın!", 1.5)
            elif pr.get("effect") == "poison" and self.rules["needs"]:
                self.health.add("poison")
        self._incoming = None

    # ================================================================ vuruş
    def hit_target(self, tgt, st, fx=None):
        if not getattr(tgt, "alive", False):
            return False
        EN.ensure(tgt)
        spec = tgt.spec
        p = self.player
        prof = getattr(tgt, "prof110", None) or {}
        c = getattr(tgt, "c110", None)
        tst = S.of(tgt)
        is_spell = st.get("spell")
        sundered = st.get("sunder") or (c is not None and c.get("sunder_t", 0) > 0) or tst.has("acid")
        # --- düşman kaçınma ve blok
        if c is not None and tst.can_act() and not st.get("counter") and not st.get("aoe_hit"):
            if prof.get("dodge") and c.get("dodge_cd", 0) <= 0 and self.rng.random() < prof["dodge"]:
                c["dodge_cd"] = 2.2
                self._enemy_sidestep(tgt)
                self.floater(tgt.x, tgt.y + 30, "Kaçtı!")
                if prof.get("counter"):
                    c["counter_t"] = 0.5
                return False
            if prof.get("block") and not sundered and c.get("block_cd", 0) <= 0 and not is_spell and \
                    st.get("mode") not in ("power", "charged") and self.rng.random() < prof["block"]:
                c["block_cd"] = 1.4
                self.floater(tgt.x, tgt.y + 30, "Engelledi")
                self.sound("block")
                st = dict(st, damage=st["damage"] * 0.3, elem={k: v * 0.3 for k, v in st.get("elem", {}).items()})
                if prof.get("counter"):
                    c["counter_t"] = 0.4
        # --- ıska (körlük)
        miss = self.st110.miss_chance() * (0.6 if is_spell else 1.0)
        if miss and self.rng.random() < miss:
            self.floater(tgt.x, tgt.y + 30, "Iska")
            return False
        parts = E.parts_of(st)
        crit = self.rng.random() < st.get("crit", 0.05)
        if crit:
            cm = st.get("crit_mult", 1.8 if not is_spell else 1.6)
            parts = {k: v * cm for k, v in parts.items()}
        vs = st.get("vs_dark", 0.0)
        if vs and "dark" in getattr(tgt, "tags110", ()):
            parts = {k: v * (vs if vs > 1.0 else 1.0 + vs) for k, v in parts.items()}
        parts, events = CB.react(tgt, tst, parts, self.play_time)
        if events and self.mastery_stat("react_dmg"):
            parts = {k: v * (1 + self.mastery_stat("react_dmg")) for k, v in parts.items()}
        total = 0.0
        armor = spec.get("armor", 0)
        res_pen = st.get("res_pen", 0.0)
        main_t, main_v = "physical", -1
        for t, v in parts.items():
            r = E.target_res(tgt, t)
            if r > 0:
                r *= 1.0 - res_pen
            v = E.mitigate(v, r)
            if t in E.PHYS and not sundered:
                v = max(v * 0.25, v - max(0.0, armor - st.get("pen", 0)))
            total += v
            if v > main_v:
                main_t, main_v = t, v
        dmg = max(1.0, total)
        if not is_spell:
            self.spend_stamina(2.5)
        # --- durum etkileri ve tepki sonuçları
        for sid, chance, power, dur in st.get("procs", []):
            self.enemy_status(tgt, sid, chance, power, dur)
        if fx == "venom":
            tgt.poison = 5.0
        labels = []
        for rid, label, info in events:
            labels.append(label)
            if "apply" in info:
                sid, power, dur = info["apply"]
                tst.apply(sid, power, dur, cc_mult=0.5 if getattr(tgt, "is_boss", False) else 1.0)
            if "aoe" in info:
                r_, amt, dt_ = info["aoe"]
                for o in self._hostiles(tgt.x, tgt.y, r_):
                    if o is not tgt:
                        self.deal_raw(o, amt * 0.5, dt_)
            if "cloud" in info:
                r_, sid, dur = info["cloud"]
                for o in self._hostiles(tgt.x, tgt.y, r_):
                    S.of(o).apply(sid, None, dur)
            if "spread" in info:
                need, el, amt = info["spread"]
                n = 0
                for o in self._hostiles(tgt.x, tgt.y, CB.SPREAD_R):
                    if o is tgt or n >= CB.SPREAD_N:
                        continue
                    if S.of(o).has(need):
                        S.of(o).remove(need)
                        self.deal_raw(o, amt, el)
                        n += 1
        # --- emme
        if st.get("leech"):
            p.health = min(p.max_health, p.health + dmg * st["leech"] * self.st110.heal_mult())
        if st.get("mana_hit"):
            p.mana = min(p.max_mana, getattr(p, "mana", 0.0) + st["mana_hit"])
        # --- teslim
        if getattr(tgt, "is_boss", False):
            killed = tgt.take_hit(dmg, main_t, self)
        else:
            killed = self.animals.hit(tgt, dmg)
        txt = ("KRİTİK -%d" if crit else "-%d") % dmg
        if labels:
            txt += " " + labels[0]
        else:
            w = E.target_res(tgt, main_t)
            if w < -0.05:
                txt += " Etkili!"
            elif w > 0.3:
                txt += " Etkisiz"
        self.floater(tgt.x, tgt.y + 30, txt)
        col = E.COLORS.get(main_t, (0.75, 0.1, 0.1)) if main_t not in E.PHYS else ((1, 0.85, 0.3) if crit else
                                                                                   (0.75, 0.1, 0.1))
        self.burst(tgt.x, tgt.y, col, 6 if crit else 4)
        self.sound("crit" if crit else "hit")
        if killed and not getattr(tgt, "is_boss", False):
            self._loot_animal(tgt)
        return killed

    def _enemy_sidestep(self, a):
        p = self.player
        dx, dy = a.x - p.x, a.y - p.y
        L = math.hypot(dx, dy) or 1
        side = 1 if self.rng.random() < 0.5 else -1
        nx, ny = a.x - dy / L * 36 * side, a.y + dx / L * 36 * side
        if not self.world.collides(nx, ny, a.radius):
            a.x, a.y = nx, ny

    # ================================================================ aktif savunma
    def set_blocking(self, on):
        was = self.blocking
        super().set_blocking(on and self.def110["broken_t"] <= 0 and self.st110.can_act())
        if self.blocking and not was:
            self.def110["guard_t"] = 0.0
            self.def110["guard"] = min(self.def110["guard"], self.guard_max())

    def parry(self):
        """Savuşturma: silahla kısa pencere; başarılıysa hasar yok, saldırgan sersemler, karşı saldırı açılır."""
        dv = self.def110
        if dv["parry_cd"] > 0 or self.dead or not self.st110.can_act():
            return False
        it, _s = self.weapon()
        if not it and not self.equipment.get("offhand"):
            self.msg("Savuşturmak için silah ya da kalkan gerekli.", 1.2)
            return False
        cost = 10.0
        if self.health.stamina < cost and self.rules["needs"]:
            return False
        self.spend_stamina(cost)
        dv["parry_t"] = PARRY_WINDOW + self.mastery_stat("perfect_win")
        dv["parry_cd"] = PARRY_CD
        self.attack_anim = 0.15
        self.sound("swing")
        return True

    def shield_bash(self):
        """Geri itme: kalkanla önündekini iter ve kısa sersemletir."""
        dv = self.def110
        sh = self.equipment.get("offhand")
        if not sh or dv["bash_cd"] > 0 or self.dead or not self.st110.can_act():
            return False
        if self.health.stamina < 14 and self.rules["needs"]:
            return False
        self.spend_stamina(14)
        dv["bash_cd"] = 3.0
        info = ITEMS[sh[0]]
        strong = info.get("fx") == "bash"
        hit = False
        for a in self._arc_targets(30, 0.3):
            self._knockback(a, 46 if strong else 30)
            self.enemy_status(a, "stun", 1.0, 1.0, (0.9 if strong else 0.5) + self.mastery_stat("bash_stun"))
            self.deal_raw(a, 3.0 + info.get("defense", 2), "blunt")
            hit = True
        self.sound("block" if hit else "swing")
        self.mastery_xp("shield", 1.0)
        return True

    def _evade(self, cfg, mx, my, name):
        p = self.player
        if self.dodge_cd > 0 or self.dead or self.ride or not self.st110.can_move():
            return False
        cost = cfg["cost"] * (1 + self.stat("dodge_cost")) * (1 - self.mastery_stat("evade_cost"))
        if self.health.stamina < cost and self.rules["needs"]:
            self.msg("Kaçınmak için enerjin yok.", 1.2)
            return False
        L = math.hypot(mx, my)
        dx, dy = (mx / L, my / L) if L > 0.2 else p.facing
        self.spend_stamina(cost)
        self.dodge_t = cfg["t"] + self.mastery_stat("iframe")
        self.dodge_cd = cfg["cd"]
        self._dodge_v = (dx * cfg["dist"] / cfg["t"], dy * cfg["dist"] / cfg["t"])
        p.invuln = max(p.invuln, cfg["inv"] + self.mastery_stat("iframe"))
        self.sound("dodge")
        self.mastery_xp("defense", 0.5)
        return True

    def sidestep(self, mx=0.0, my=0.0):
        return self._evade(SIDESTEP, mx, my, "sidestep")

    def roll(self, mx=0.0, my=0.0):
        return self._evade(ROLL, mx, my, "roll")

    # ================================================================ zaman
    def combat_player_tick(self, dt):
        super().combat_player_tick(dt)
        dv = self.def110
        dv["guard_t"] += dt
        for k in ("parry_t", "parry_cd", "counter_t", "broken_t", "bash_cd", "sw_cd"):
            if dv[k] > 0:
                dv[k] = max(0.0, dv[k] - dt)
        gm = self.guard_max()
        if not self.blocking and dv["guard"] < gm:
            dv["guard"] = min(gm, dv["guard"] + GUARD_REGEN * dt)
        a = self.atk110
        a["combo_t"] = max(0.0, a["combo_t"] - dt)
        a["req_warn"] = max(0.0, a["req_warn"] - dt)
        a["crit_t"] = max(0.0, a.get("crit_t", 0.0) - dt)
        for k in list(a["special_cd"]):
            a["special_cd"][k] -= dt
            if a["special_cd"][k] <= 0:
                del a["special_cd"][k]
        tx = self.tox110
        tx["tox"] = max(0.0, tx["tox"] - P.TOX_DECAY * dt)
        tx["nausea"] = max(0.0, tx["nausea"] - dt)
        tx["mana_cd"] = max(0.0, tx["mana_cd"] - dt)
        if not self.st110.can_act() and self.blocking:
            self.blocking = False
        self._player_status_tick(dt)
        self.magic_player_tick(dt)
        p = self.player
        mr = self.stat("mana_regen")
        if mr and getattr(p, "mana", None) is not None and p.mana < p.max_mana:
            p.mana = min(p.max_mana, p.mana + 1.2 * mr * dt)

    def combat_world_tick(self, dt):
        super().combat_world_tick(dt)
        self._world_status_tick(dt)

    # ================================================================ iksirler
    def drink_potion(self, slot_idx):
        s = self.inventory.slots[slot_idx]
        pid = s[0]
        pt = POTIONS[pid]
        tx = self.tox110
        if tx["nausea"] > 0:
            self.msg("Midén bulanıyor, şimdi iksir içemezsin (%d sn)." % (tx["nausea"] + 1), 1.8)
            return False
        if pt.get("mana") and tx["mana_cd"] > 0:
            self.msg("Mana iksiri için %d sn bekle." % (tx["mana_cd"] + 1), 1.5)
            return False
        cd_heal = self.potion_cd
        if not super().drink_potion(slot_idx):
            return False
        if pt.get("heal") and pt.get("cooldown"):
            self.potion_cd = max(self.potion_cd, pt["cooldown"], cd_heal)
        p = self.player
        if pt.get("mana"):
            p.mana = min(p.max_mana, getattr(p, "mana", 0.0) + pt["mana"])
            tx["mana_cd"] = pt.get("mana_cd", 15)
        if pt.get("cleanse"):
            self.st110.cleanse_all_negative(immune=pt.get("immune", 0.0))
            self.health.conditions.pop("poison", None)
        for sid in pt.get("status_cure", []):
            self.st110.remove(sid)
        if pt.get("buff") and pt["buff"][0] in ("res_all",):
            self._v110_cache = None
        tx["tox"] += P.TOX_PER
        if tx["tox"] > P.TOX_LIMIT:
            tx["nausea"] = P.NAUSEA_T
            tx["tox"] = P.TOX_LIMIT * 0.5
            self.st110.apply("slow", 0.35, P.NAUSEA_T)
            self.msg("Çok fazla iksir içtin, miden bulandı!", 2.5)
        return True

    # ================================================================ ekipman geliştirme
    def _station_ok(self, st):
        return self.rules["creative"] or self.near_station(st)

    def _pay(self, cost):
        if self.rules["creative"]:
            return True
        if not self.inventory.has_all(cost):
            return False
        for i, n in cost.items():
            self.inventory.remove(i, n)
        return True

    def gear_options(self, where):
        """Arayüz için: bu eşyaya uygulanabilecek geliştirmeler ve durumları."""
        s = self._gear_ref(where)
        if not s or s[0] not in ITEMS:
            return []
        info = ITEMS[s[0]]
        meta = meta_of(s)
        out = []
        st = self.can_upgrade(where)
        out.append(("level", "Seviye Yükselt (Örs)", st, None))
        tgt = G.material_target(s[0])
        out.append(("material", "Malzeme: %s" % ITEMS[tgt]["name"] if tgt else "Malzeme yükseltmesi yok",
                    self._gear_check("anvil", G.material_cost(s[0])) if tgt else "max", G.material_cost(s[0])))
        if R.gear_kind(info):
            out.append(("infuse", "Element Kazandır (Kristal Masası)", "ok" if self._station_ok("crystal_table")
                        else "station", None))
            sk = meta.get("sock", 0)
            out.append(("socket", "Kristal Yerleştir (+1 yuva)", "max" if R.sockets(info, meta) >= R.MAX_SOCKETS or sk
                        >= 1 else self._gear_check("crystal_table", G.SOCKET_COST), G.SOCKET_COST))
            ok_sp = meta.get("lvl", 0) >= 3 and meta.get("r", 0) >= 2 and not meta.get("sp")
            out.append(("special", "Özel Özellik Aç", self._gear_check("anvil", G.SPECIAL_COST) if ok_sp else
                        ("done" if meta.get("sp") else "locked"), G.SPECIAL_COST))
            r = meta.get("r", info.get("rarity", 0))
            if not info.get("unique") and r < 4:
                out.append(("quality", "Kalite: %s → %s" % (RARITY[r]["name"], RARITY[r + 1]["name"]),
                            self._gear_check("anvil", G.quality_cost(r)), G.quality_cost(r)))
            else:
                out.append(("quality", "Kalite en yüksek", "max", None))
        return out

    def _gear_check(self, station, cost):
        if cost is None:
            return "invalid"
        if not self._station_ok(station):
            return "station"
        if not self.rules["creative"] and not self.inventory.has_all(cost):
            return "materials"
        return "ok"

    def gear_material_upgrade(self, where):
        s = self._gear_ref(where)
        if not s:
            return False
        tgt = G.material_target(s[0])
        cost = G.material_cost(s[0])
        if tgt is None or self._gear_check("anvil", cost) != "ok" or not self._pay(cost):
            return False
        meta = self._ensure_meta(s)
        old = ITEMS[s[0]]["name"]
        frac = s[2] / max(1, meta.get("md") or ITEMS[s[0]].get("durability") or 1)
        s[0] = tgt
        meta["md"] = max_dur(tgt, meta)
        s[2] = int(round(meta["md"] * frac))
        self.inventory._changed()
        self._v110_dirty()
        self.msg("%s → %s" % (old, ITEMS[tgt]["name"]), 2.5)
        self.sound("anvil")
        return True

    def gear_infuse(self, where, elem):
        s = self._gear_ref(where)
        if not s or elem not in G.INFUSE_COST or not R.gear_kind(ITEMS.get(s[0], {})):
            return False
        cost = dict(G.INFUSE_COST[elem])
        cost["refined_crystal"] = cost.get("refined_crystal", 0) + 1
        if self._gear_check("crystal_table", cost) != "ok" or not self._pay(cost):
            return False
        meta = self._ensure_meta(s)
        meta["el"] = elem
        self.inventory._changed()
        self._v110_dirty()
        self.msg("%s: %s özelliği kazandı." % (ITEMS[s[0]]["name"], E.TYPE_NAMES[elem]), 2.5)
        self.sound("anvil")
        return True

    def gear_add_socket(self, where):
        s = self._gear_ref(where)
        if not s:
            return False
        info = ITEMS[s[0]]
        meta = meta_of(s)
        if not R.gear_kind(info) or meta.get("sock", 0) >= 1 or R.sockets(info, meta) >= R.MAX_SOCKETS:
            return False
        if self._gear_check("crystal_table", G.SOCKET_COST) != "ok" or not self._pay(G.SOCKET_COST):
            return False
        meta = self._ensure_meta(s)
        meta["sock"] = meta.get("sock", 0) + 1
        self.inventory._changed()
        self.msg("Kristal yerleştirildi: %d rün yuvası." % R.sockets(info, meta), 2.0)
        self.sound("anvil")
        return True

    def special_options(self, where):
        s = self._gear_ref(where)
        return G.special_pool(ITEMS[s[0]]) if s and s[0] in ITEMS else []

    def gear_unlock_special(self, where, sp_id):
        s = self._gear_ref(where)
        if not s:
            return False
        meta = meta_of(s)
        pool = [k for k, _n, _d in G.special_pool(ITEMS[s[0]])]
        if sp_id not in pool or meta.get("sp") or meta.get("lvl", 0) < 3 or meta.get("r", 0) < 2:
            return False
        if self._gear_check("anvil", G.SPECIAL_COST) != "ok" or not self._pay(G.SPECIAL_COST):
            return False
        meta = self._ensure_meta(s)
        meta["sp"] = sp_id
        self.inventory._changed()
        self._v110_dirty()
        self.msg("Özel özellik açıldı: %s" % G.SPECIAL_FX[sp_id][0], 2.5)
        self.sound("anvil")
        return True

    def gear_quality_up(self, where):
        s = self._gear_ref(where)
        if not s or ITEMS[s[0]].get("unique"):
            return False
        meta = self._ensure_meta(s)
        r = meta.get("r", 0)
        if r >= 4:
            return False
        cost = G.quality_cost(r)
        if self._gear_check("anvil", cost) != "ok" or not self._pay(cost):
            return False
        old_md = meta.get("md") or ITEMS[s[0]].get("durability") or 0
        meta["r"] = r + 1
        if RARITY[r + 1]["traits"] > RARITY[r]["traits"]:
            meta["pick"] = meta.get("pick", 0) + 1         # oyuncu yeni nitelik seçer (gear_pick_trait)
        if old_md:
            meta["md"] = max_dur(s[0], meta)
            s[2] = min(meta["md"], s[2] + meta["md"] - old_md)
        self.inventory._changed()
        self._v110_dirty()
        self.msg("Kalite yükseldi: %s" % RARITY[r + 1]["name"], 2.5)
        self.sound("anvil")
        return True

    def gear_pick_trait(self, where, trait):
        s = self._gear_ref(where)
        if not s:
            return False
        meta = meta_of(s)
        if meta.get("pick", 0) <= 0 or trait not in TRAITS:
            return False
        from ..equipment import upgrade_options
        if trait not in upgrade_options(s[0], meta, 4):
            return False
        meta["pick"] -= 1
        meta.setdefault("tr", {})[trait] = round(meta["tr"].get(trait, 0) + TRAITS[trait]["step"], 3)
        self.inventory._changed()
        self._v110_dirty()
        return True

    # ================================================================ rünler
    def rune_socket(self, where, inv_idx):
        s = self._gear_ref(where)
        r = self.inventory.slots[inv_idx] if 0 <= inv_idx < len(self.inventory.slots) else None
        if not s or not r:
            return "invalid"
        meta = meta_of(s) or {"r": ITEMS[s[0]].get("rarity", 0)}
        why = R.can_socket(ITEMS[s[0]], meta, r[0])
        if why != "ok":
            return why
        if not self._station_ok("crystal_table"):
            return "station"
        meta = self._ensure_meta(s)
        meta.setdefault("runes", []).append(r[0])
        self.inventory.remove_from_slot(inv_idx, 1)
        self.inventory._changed()
        self._v110_dirty()
        self.msg("%s takıldı." % ITEMS[r[0]]["name"], 2.0)
        self.sound("anvil")
        return "ok"

    def rune_remove(self, where, k):
        s = self._gear_ref(where)
        meta = meta_of(s) if s else {}
        rl = meta.get("runes", [])
        if not (0 <= k < len(rl)):
            return False
        if not self._station_ok("crystal_table") or not self._pay({"refined_crystal": 1}):
            self.msg("Sökmek için Kristal İşleme Masası ve 1 Arıtılmış Kristal gerekli.", 2.0)
            return False
        rid = rl.pop(k)
        if self.inventory.add(rid, 1):
            self.world.spawn_drop([rid, 1], self.player.x, self.player.y, delay=1.0)
        self.inventory._changed()
        self._v110_dirty()
        return True

    def rune_combine(self, rtype, tier):
        if tier not in (1, 2) or rtype not in R.RUNES:
            return False
        cost = R.combine_cost(rtype, tier)
        if self._gear_check("crystal_table", cost) != "ok" or not self._pay(cost):
            return False
        out = R.rune_item(rtype, tier + 1)
        if self.inventory.add(out, 1):
            self.world.spawn_drop([out, 1], self.player.x, self.player.y, delay=1.0)
        self.msg("%s üretildi." % ITEMS[out]["name"], 2.0)
        self.sound("anvil")
        return True

    # ================================================================ karşılaştırma / bilgi kartı
    def item_card(self, slot):
        """Eşyanın bütün savaş özellikleri (arayüz: silah/zırh/kalkan istatistikleri ve karşılaştırma)."""
        if not slot or slot[0] not in ITEMS:
            return []
        it = slot[0]
        info = ITEMS[it]
        meta = meta_of(slot)
        r = meta.get("r", info.get("rarity", 0))
        rows = [("Kalite", RARITY[min(r, len(RARITY) - 1)]["name"])]
        if info.get("cat") == "weapon":
            st = self.weapon_profile(it, slot) if info.get("cat") == "weapon" else {}
            rows += [("Hasar", "%.1f %s" % (st["damage"], E.TYPE_NAMES.get(st["dtype"], ""))),
                     ("Saldırı hızı", "%.2f sn" % st["cd"]),
                     ("Menzil" if info.get("ranged") else "Erişim", "%d" % (st["range"] if info.get("ranged")
                                                                           else 30 + st["reach"])),
                     ("Kritik", "%%%d x%.1f" % (st["crit"] * 100, st["crit_mult"])),
                     ("Ağırlık", "%d" % info.get("weight", 3))]
            for e, v in st["elem"].items():
                rows.append((E.TYPE_NAMES[e], "+%.1f" % v))
            if st["pen"]:
                rows.append(("Zırh delme", "%d" % st["pen"]))
            sp = A.SPECIALS.get(info.get("special"))
            if sp:
                rows.append(("Özel saldırı", sp["name"]))
            for sid, ch, _p, _d in st["procs"]:
                rows.append((S.STATUS[sid]["name"], "%%%d" % int(ch * 100)))
        elif info.get("cat") == "armor":
            from ..equipment import armor_value
            if info.get("slot") == "offhand":
                rows += [("Blok", "%%%d" % int(info.get("block", 0.5) * 100)),
                         ("Blok kapasitesi", "%d" % info.get("guard", 60)), ("Ağırlık", "%d" % info.get("weight", 5))]
                if info.get("fx"):
                    rows.append(("Yetenek", A.SHIELD_FX.get(info["fx"], info["fx"])))
            else:
                rows += [("Savunma", "%.1f" % armor_value(it, meta)),
                         ("Sınıf", A.ARMOR_CLASSES.get(info.get("aclass"), {}).get("name", "-")),
                         ("Ağırlık", "%d" % info.get("weight", 2))]
            for k, v in (info.get("props") or {}).items():
                if k in E.RES_NAMES:
                    rows.append((E.RES_NAMES[k], "%%%d" % int(v * 100)))
        if info.get("durability"):
            rows.append(("Dayanıklılık", "%d / %d" % (slot[2] if len(slot) > 2 else 0,
                                                       meta.get("md") or info["durability"])))
        if info.get("req"):
            rows.append(("Gereksinim", "Seviye %d" % info["req"]))
        n = R.sockets(info, meta) if R.gear_kind(info) else 0
        if n:
            names = [ITEMS[x]["name"] for x in meta.get("runes", []) if x in ITEMS]
            rows.append(("Rün yuvası", "%d/%d %s" % (len(names), n, ", ".join(names))))
        if meta.get("el"):
            rows.append(("Element", E.TYPE_NAMES[meta["el"]]))
        if meta.get("sp"):
            rows.append(("Özel özellik", G.SPECIAL_FX[meta["sp"]][0]))
        for t, v in meta.get("tr", {}).items():
            if t in TRAITS:
                rows.append((TRAITS[t]["name"], "+%g" % v))
        return rows

    def compare_items(self, a, b):
        """İki eşyanın kartı yan yana: [(etiket, a_değeri, b_değeri)]."""
        ca, cb = dict(self.item_card(a)), dict(self.item_card(b))
        keys = list(dict.fromkeys([k for k, _ in self.item_card(a)] + [k for k, _ in self.item_card(b)]))
        return [(k, ca.get(k, "-"), cb.get(k, "-")) for k in keys]

    def defense_summary(self):
        """Ekipman ekranı: toplam savunma, dirençler, setler, ağırlık, blok."""
        res = {k: (E.player_res(self.stat, k[4:]) if k != "res_phys" else min(E.RES_GEAR_CAP, self.stat("res_phys")))
               for k in E.RES_KEYS}
        w, cap = self.weight_load()
        return {"def": self.defense(), "res": res, "sets": A.set_progress(self.equipment), "weight": (w, cap),
                "guard": (self.def110["guard"], self.guard_max()), "move": self.move_bonus()}

    # ================================================================ boss ödülü (Benzersiz)
    def boss_defeated(self, boss):
        first = not self.boss_state.get(boss.bid, {}).get("defeated")
        super().boss_defeated(boss)
        if first:
            for iid, u in A.UNIQUES.items():
                if u["boss"] == boss.bid:
                    info = ITEMS[iid]
                    meta = {"r": A.UNIQUE_RARITY, "lvl": 0, "tr": {}}
                    if info.get("durability"):
                        meta["md"] = max_dur(iid, meta)
                    self.world.spawn_drop([iid, 1, meta.get("md", 0), meta], boss.x - 12, boss.y, delay=0.8)
                    self.msg("Benzersiz eşya: %s!" % info["name"], 5)
