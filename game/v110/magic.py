"""v1.1.0 aktif büyü sistemi: büyü kitabı, öğrenme, mana harcama, büyü nesneleri, okul ağaçları.

Mana v1.0.0.3.4'teki tek mana sistemidir (player.mana / player.max_mana, HUD'daki mana barı). Burada ikinci bir
mana yoktur; ManaProvider (mana.py) yalnızca bu alanlara erişen ince bir arayüzdür. Okul ağacı düğümleri
v1.0.0.3.4 yetenek puanlarını harcar (skills.SKILLS içine gizli dal olarak kaydedilir)."""

import math

from ..items import ITEMS
from . import spells as SP
from . import status as S
from . import elements as E
from .mana import PlayerMana

MAX_SPELL_OBJS = 48
RESEARCH_TIME = {1: 60.0, 2: 150.0, 3: 300.0}       # oyun içi sn
TEACHERS = {"healer": ("light", "water", "nature"), "crafter": ("crystal", "lightning", "fire"),
            "smith": ("fire",), "hunter": ("nature", "ice"), "miner": ("crystal", "dark")}
TEACH_COST = {1: 30, 2: 80, 3: 180}


def book_id(school, master=False):
    return ("grimoire_%s" if master else "spellbook_%s") % school


def scroll_id(sid):
    return "scroll_" + sid


def register():
    from .. import equipment as EQ
    from ..recipes import STATIONS
    if "arcane_desk" in ITEMS:
        return
    EQ.CATEGORY_NAMES.setdefault("magic", "Büyü")
    if "magic" not in EQ.CATEGORY_ORDER:
        EQ.CATEGORY_ORDER.insert(4, "magic")
    STATIONS["arcane_desk"] = {"name": "Büyü Masası", "object": "arcane_desk", "range": 2.5}
    EQ._reg_item("arcane_desk", {"name": "Büyü Masası", "cat": "placeable", "stack": 2, "place": "arcane_desk",
                                 "sub": "station", "desc": "Büyü parşömenleri yazar, büyü araştırır, ağacı sıfırlar."})
    EQ._reg_recipe("st_arcane_desk", "arcane_desk", {"wood": 6, "stone_brick": 2, "crystal_shard": 3, "cloth": 1},
                   "workbench", 5.0)
    for school, sd in SP.SCHOOLS.items():
        for master in (False, True):
            iid = book_id(school, master)
            EQ._reg_item(iid, {"name": ("%s Ustalık Kitabı" if master else "%s Çırak Kitabı") % sd["name"],
                               "cat": "magic", "stack": 1, "sub": "book", "spellbook": school, "master": master,
                               "rarity": 2 if master else 1, "value": 60 if master else 25,
                               "desc": ("Okunduğunda bu okuldan öğrenebileceğin bir büyüyü öğretir. Kitap kaybolmaz, "
                                        "koleksiyonuna eklenir.") + (" 3. kademeye kadar." if master else
                                                                      " Yalnızca 1. kademe.")})
        gem = sd["gem"]
        EQ._reg_recipe("mg_book_" + school, book_id(school), {"cloth": 2, "leather": 1, gem: 1, "crystal_shard": 1},
                       "arcane_desk", 6.0)
    for sid, d in SP.SPELLS.items():
        iid = scroll_id(sid)
        EQ._reg_item(iid, {"name": "Parşömen: %s" % d["name"], "cat": "magic", "stack": 5, "sub": "scroll",
                           "spell_scroll": sid, "rarity": d["tier"], "value": 15 * d["tier"],
                           "desc": "%s (%s, %d. kademe). Okununca öğretilir." % (d["desc"],
                                                                               SP.SCHOOLS[d["school"]]["name"],
                                                                               d["tier"])})
        if d["tier"] == 1:
            EQ._reg_recipe("mg_scroll_" + sid, iid, {"cloth": 1, SP.SCHOOLS[d["school"]]["gem"]: 1,
                                                     "crystal_shard": 1}, "arcane_desk", 4.0)
    EQ._reg_item("ancient_scroll", {"name": "Eski Büyü Parşömeni", "cat": "magic", "stack": 5, "sub": "scroll",
                                    "ancient_scroll": True, "rarity": 2, "value": 40,
                                    "desc": "Antik kalıntılardan. Okununca rastgele bir büyü öğretir."})


class MagicMixin:
    # ================================================================ durum
    def _init_magic(self, data=None):
        d = data or {}
        known = {k: float(v) for k, v in (d.get("known") or {}).items() if k in SP.SPELLS}
        slots = [s if s in known else None for s in (d.get("slots") or [])][:SP.QUICK_SLOTS]
        slots += [None] * (SP.QUICK_SLOTS - len(slots))
        self.spellbook = {"known": known, "school_xp": {k: float(v) for k, v in (d.get("school_xp") or {}).items()
                                                         if k in SP.SCHOOLS},
                          "slots": slots, "active": int(d.get("active", 0)) % SP.QUICK_SLOTS,
                          "cds": {k: float(v) for k, v in (d.get("cds") or {}).items() if k in SP.SPELLS},
                          "collection": [c for c in (d.get("collection") or []) if c in ITEMS],
                          "research": d.get("research") if isinstance(d.get("research"), list) else None,
                          "taught": list(d.get("taught") or [])}
        self.spellfx = {}
        self.mana = PlayerMana(self)

    def magic_dump(self):
        b = self.spellbook
        return {"known": {k: round(v, 1) for k, v in b["known"].items()}, "school_xp": dict(b["school_xp"]),
                "slots": list(b["slots"]), "active": b["active"],
                "cds": {k: round(v, 1) for k, v in b["cds"].items() if v > 0}, "collection": list(b["collection"]),
                "research": b["research"], "taught": list(b["taught"])}

    # ================================================================ sorgular
    def knows_spell(self, sid):
        return sid in self.spellbook["known"]

    def spell_level(self, sid):
        return SP.spell_level_of(self.spellbook["known"].get(sid, 0.0))

    def school_level(self, school):
        return SP.school_level_of(self.spellbook["school_xp"].get(school, 0.0))

    def can_learn_tier(self, school, tier):
        return self.school_level(school) >= SP.TIER_SCHOOL_LEVEL[tier]

    def tree_pick(self, school, tier):
        """Okul ağacında bu kademede seçilen seçenek (0/1) ya da None."""
        rk = self._skills()["ranks"] if hasattr(self, "_skills") else {}
        for opt in (0, 1):
            if rk.get(SP.node_id(school, tier, opt)):
                return opt
        return None

    def tree_mods(self, school):
        out = {}
        for tier in range(1, 5):
            opt = self.tree_pick(school, tier)
            if opt is None:
                continue
            node = SP.TREE[school][tier - 1][opt]
            for k, v in node["mods"].items():
                if k == "extra":
                    out.setdefault("extra", []).append(v)
                else:
                    out[k] = out.get(k, 0.0) + v
        return out

    def tree_status(self, school, tier, opt):
        """'ok' / 'taken' / 'locked' (diğer seçenek alındı) / 'level' (okul seviyesi) / 'points'."""
        cur = self.tree_pick(school, tier)
        if cur == opt:
            return "taken"
        if cur is not None:
            return "locked"
        if self.school_level(school) < SP.TREE_TIER_LEVEL[tier - 1]:
            return "level"
        if tier > 1 and self.tree_pick(school, tier - 1) is None:
            return "prev"
        if self.skill_points() <= 0:
            return "points"
        return "ok"

    def learn_tree_node(self, school, tier, opt):
        if self.tree_status(school, tier, opt) != "ok":
            return False
        self._skills()["ranks"][SP.node_id(school, tier, opt)] = 1
        node = SP.TREE[school][tier - 1][opt]
        self.msg("%s: %s" % (SP.SCHOOLS[school]["name"], node["name"]), 2.5)
        return True

    def reset_school_tree(self, school):
        """Büyü Masası'nda okul ağacını sıfırlar; puanlar geri döner. Bedel: 20 sikke × alınan düğüm."""
        rk = self._skills()["ranks"]
        ids = [SP.node_id(school, t, o) for t in range(1, 5) for o in (0, 1) if rk.get(SP.node_id(school, t, o))]
        if not ids:
            return False
        if not self.rules["creative"] and not self.near_station("arcane_desk"):
            self.msg("Büyü Masası yakınında olmalısın.", 2)
            return False
        cost = {"coin": 20 * len(ids)}
        if not self.rules["creative"]:
            if not self.inventory.has_all(cost):
                self.msg("%d sikke gerekli." % cost["coin"], 2)
                return False
            self.inventory.remove("coin", cost["coin"])
        for i in ids:
            rk.pop(i, None)
        self.msg("%s ağacı sıfırlandı, %d puan geri döndü." % (SP.SCHOOLS[school]["name"], len(ids)), 2.5)
        return True

    def spell_stats(self, sid):
        """Seviye, ağaç, ekipman, iksir ve uzmanlıkla değiştirilmiş büyü değerleri."""
        d = SP.SPELLS[sid]
        sc = d["school"]
        lv = self.spell_level(sid)
        tm = self.tree_mods(sc)
        sp = self.stat("spell_power") + self.stat("spell_" + sc) + self.mastery_stat("spell_dmg")
        heal_like = d["kind"] in ("heal", "purify")
        dmg = d["dmg"] * (1 + 0.1 * (lv - 1)) * (1 + tm.get("dmg", 0) + sp)
        if heal_like:
            dmg = d["dmg"] * (1 + 0.1 * (lv - 1)) * (1 + tm.get("heal", 0) + self.mastery_stat("heal") + sp * 0.5)
        if d["kind"] in ("shield", "armor"):
            dmg *= 1 + tm.get("shield", 0) + self.mastery_stat("barrier")
        eff = min(0.5, self.stat("mana_eff") + self.mastery_stat("spell_cost") + 0.03 * (lv - 1))
        cost = d["cost"] * max(0.4, 1 + tm.get("cost", 0)) * (1 - eff)
        if self.spellfx.get("enchant") and self.mastery_has("sb_3b"):
            cost *= 0.85
        cd = d["cd"] * max(0.4, 1 + tm.get("cd", 0))
        rng = d["range"] * (1 + tm.get("range", 0))
        r = d["r"] * (1 + tm.get("area", 0) + self.mastery_stat("area"))
        dur = d["dur"] * (1 + tm.get("dur", 0) + (self.mastery_stat("buff_dur") if d["kind"] in
                                                  ("shield", "armor", "enchant", "haste", "reflect") else 0))
        if d["kind"] == "enchant":
            dur *= 1 + self.mastery_stat("ench_dur")
        st = d["status"]
        if st:
            ex = tm.get("extra", [])
            chance = st[1] + tm.get("chance", 0)
            power = st[2] * (1.5 if "burn_power" in ex and st[0] == "burn" else 1.0)
            sdur = st[3] * (1 + tm.get("dur", 0))
            if "freeze_chance" in ex and st[0] in ("freeze", "slow"):
                chance += 0.15
            st = (st[0], min(1.0, chance), power, sdur)
        extra = tm.get("extra", [])
        out = dict(d)
        out.update({"dmg": dmg, "cost": cost, "cd": cd, "range": rng, "r": r, "dur": dur, "status": st, "lv": lv,
                    "crit": d.get("crit", 0.05) + (0.1 if "crit" in extra else 0) + self.mastery_stat("spell_crit"),
                    "jumps": d.get("jumps", 0) + (1 if "chain" in extra else 0),
                    "vs_dark": d.get("vs_dark", 0) * (1.3 if "vs_dark" in extra else 1.0),
                    "leech": d.get("leech", 0) * (1.4 if "leech" in extra else 1.0) + self.mastery_stat("drain"),
                    "knock": d.get("knock", 0) * (1.4 if "knock" in extra else 1.0)})
        return out

    # ================================================================ öğrenme
    def learn_spell(self, sid, source="scroll", quiet=False):
        if sid not in SP.SPELLS:
            return False
        d = SP.SPELLS[sid]
        if self.knows_spell(sid):
            if not quiet:
                self.msg("%s zaten biliniyor." % d["name"], 1.5)
            return False
        if not self.can_learn_tier(d["school"], d["tier"]):
            if not quiet:
                self.msg("%s için %s seviyesi %d gerekli (şu an %d)." % (
                    d["name"], SP.SCHOOLS[d["school"]]["name"], SP.TIER_SCHOOL_LEVEL[d["tier"]],
                    self.school_level(d["school"])), 3)
            return False
        b = self.spellbook
        b["known"][sid] = 0.0
        b["school_xp"][d["school"]] = b["school_xp"].get(d["school"], 0.0) + 3.0
        if None in b["slots"]:
            b["slots"][b["slots"].index(None)] = sid
        self.msg("Yeni büyü: %s (%s)" % (d["name"], SP.SRC_NAMES.get(source, source)), 3)
        self.sound("victory" if d["tier"] >= 3 else "pickup")
        if hasattr(self, "journal_event"):
            self.journal_event("Büyü öğrenildi: %s" % d["name"])
        return True

    def learnable(self, school=None, max_tier=3):
        out = []
        for sid, d in SP.SPELLS.items():
            if self.knows_spell(sid) or (school and d["school"] != school) or d["tier"] > max_tier:
                continue
            if self.can_learn_tier(d["school"], d["tier"]):
                out.append(sid)
        return out

    def read_magic_item(self, slot_idx):
        """Büyü kitabı, parşömen ya da eski parşömen kullanımı (Kullan düğmesi)."""
        s = self.inventory.slots[slot_idx]
        if not s:
            return False
        info = ITEMS[s[0]]
        b = self.spellbook
        if info.get("spellbook"):
            school = info["spellbook"]
            cands = self.learnable(school, 3 if info.get("master") else 1)
            cands = [c for c in cands if "book" in SP.SPELLS[c]["src"]]
            if s[0] not in b["collection"]:
                b["collection"].append(s[0])
            if not cands:
                self.msg("Bu kitaptan şimdi öğrenebileceğin yeni bir büyü yok.", 2.5)
                return False
            cands.sort(key=lambda c: (SP.SPELLS[c]["tier"], c))
            return self.learn_spell(cands[0], "book")
        if info.get("spell_scroll"):
            if self.learn_spell(info["spell_scroll"], "scroll"):
                if s[0] not in b["collection"]:
                    b["collection"].append(s[0])
                self.inventory.remove_from_slot(slot_idx, 1)
                return True
            return False
        if info.get("ancient_scroll"):
            cands = self.learnable()
            if not cands:
                self.msg("Parşömendeki büyüyü henüz çözemiyorsun.", 2.5)
                return False
            low = min(SP.SPELLS[c]["tier"] for c in cands)
            cands = [c for c in cands if SP.SPELLS[c]["tier"] == low]
            sid = cands[self.rng.randrange(len(cands))]
            self.inventory.remove_from_slot(slot_idx, 1)
            return self.learn_spell(sid, "ruins")
        return False

    def teacher_spells(self, npc):
        """NPC öğretmen: mesleğe göre öğretilebilecek büyüler [(büyü, bedel)]."""
        schools = TEACHERS.get(getattr(npc, "prof", None), ())
        out = []
        for sid in self.learnable(max_tier=2):
            d = SP.SPELLS[sid]
            if d["school"] in schools and "teacher" in d["src"]:
                out.append((sid, TEACH_COST[d["tier"]]))
        return out

    def learn_from_teacher(self, npc, sid):
        offer = dict(self.teacher_spells(npc))
        if sid not in offer:
            return False
        cost = offer[sid]
        if not self.rules["creative"]:
            if self.inventory.count("coin") < cost:
                self.msg("%d sikke gerekli." % cost, 2)
                return False
            self.inventory.remove("coin", cost)
        return self.learn_spell(sid, "teacher")

    def start_research(self, sid):
        """Büyü Masası'nda araştırma: malzeme + süre; bitince büyü öğrenilir. Aynı anda bir araştırma."""
        if sid not in SP.SPELLS or self.knows_spell(sid):
            return False
        b = self.spellbook
        if b["research"]:
            self.msg("Zaten bir araştırma sürüyor.", 2)
            return False
        d = SP.SPELLS[sid]
        if not self.can_learn_tier(d["school"], d["tier"]):
            self.msg("Okul seviyen yetersiz.", 2)
            return False
        if not self.rules["creative"] and not self.near_station("arcane_desk"):
            self.msg("Büyü Masası yakınında olmalısın.", 2)
            return False
        cost = self.research_cost(sid)
        if not self.rules["creative"]:
            if not self.inventory.has_all(cost):
                self.msg("Araştırma malzemen yetersiz.", 2)
                return False
            for i, n in cost.items():
                self.inventory.remove(i, n)
        b["research"] = [sid, RESEARCH_TIME[d["tier"]] * (0.1 if self.rules["creative"] else 1.0)]
        self.msg("Araştırma başladı: %s" % d["name"], 2)
        return True

    @staticmethod
    def research_cost(sid):
        d = SP.SPELLS[sid]
        cost = {SP.SCHOOLS[d["school"]]["gem"]: d["tier"], "cloth": 1}
        if d["tier"] >= 2:
            cost["refined_crystal"] = d["tier"] - 1
        if d["tier"] >= 3:
            cost["relic"] = 1
        return cost

    # ================================================================ yuvalar
    def set_spell_slot(self, sid, slot):
        b = self.spellbook
        if not (0 <= slot < SP.QUICK_SLOTS) or (sid is not None and not self.knows_spell(sid)):
            return False
        if sid in b["slots"]:
            b["slots"][b["slots"].index(sid)] = None
        b["slots"][slot] = sid
        return True

    def select_spell(self, slot):
        if 0 <= slot < SP.QUICK_SLOTS:
            self.spellbook["active"] = slot
            return True
        return False

    def spell_cd(self, sid):
        return self.spellbook["cds"].get(sid, 0.0)

    def reduce_spell_cds(self, t):
        for k in self.spellbook["cds"]:
            self.spellbook["cds"][k] = max(0.0, self.spellbook["cds"][k] - t)

    # ================================================================ büyü kullanma
    def cast_spell(self, slot=None, sid=None):
        b = self.spellbook
        if sid is None:
            slot = b["active"] if slot is None else slot
            if not (0 <= slot < SP.QUICK_SLOTS):
                return False
            sid = b["slots"][slot]
        if sid is None or not self.knows_spell(sid):
            self.msg("Bu yuvada büyü yok. Büyü Kitabı'ndan bir büyü yerleştir.", 2)
            return False
        if self.dead or not self.st110.can_act():
            return False
        st = self.spell_stats(sid)
        if b["cds"].get(sid, 0) > 0:
            self.msg("%s için %d sn bekle." % (st["name"], b["cds"][sid] + 1), 1.2)
            return False
        if not self.rules["creative"] and not self.mana.spend(st["cost"]):
            self.msg("Manan yetersiz (%d gerekli)." % int(st["cost"] + 0.99), 1.5)
            return False
        if not self._cast(sid, st):
            self.mana.refund(st["cost"])
            return False
        b["cds"][sid] = st["cd"]
        b["known"][sid] += 1.0
        sc = st["school"]
        b["school_xp"][sc] = b["school_xp"].get(sc, 0.0) + 1.0
        if SP.spell_level_of(b["known"][sid]) > st["lv"]:
            self.msg("%s seviye %d!" % (st["name"], st["lv"] + 1), 2)
        self.player.action_cd = max(self.player.action_cd, 0.35)
        self.attack_anim = 0.2
        self.sound("zap")
        support = st["kind"] in ("heal", "purify", "shield", "armor", "haste", "enchant", "reflect")
        self.mastery_xp("support" if support else "elemental", 1.0)
        if st["kind"] in ("enchant", "haste"):
            self.mastery_xp("spellblade", 1.0)
        return True

    def _spell_hit(self, st):
        return {"damage": st["dmg"], "dtype": st["school"], "crit": st["crit"], "crit_mult": 1.6, "spell": True,
                "procs": [st["status"]] if st["status"] else [], "vs_dark": st.get("vs_dark", 0),
                "leech": st.get("leech", 0)}

    def spawn_spell_proj(self, x, y, facing, hit, speed=360, rng=300, kind="spell", pierce=0, aoe=0, knock=0):
        if sum(1 for pr in self.projectiles if pr.get("v110")) >= MAX_SPELL_OBJS:
            for pr in self.projectiles:
                if pr.get("zone"):
                    self.projectiles.remove(pr)
                    break
            else:
                return False
        fx, fy = facing
        pr = self._proj()
        pr.update({"x": x + fx * 14, "y": y + fy * 14, "vx": fx * speed, "vy": fy * speed, "left": rng, "st": hit,
                   "owner": "player", "kind": kind, "v110": True, "pierce": pierce, "hit": [], "knock": knock,
                   "aoe": aoe, "actor": self._actor_name(), "delay": 0.0})
        self.projectiles.append(pr)
        return True

    def _aim(self, rng):
        """Büyü hedef noktası ve yönü: kilitli hedef varsa ona, yoksa önüne."""
        p = self.player
        t = self.auto_target(rng) if hasattr(self, "auto_target") else self.locked_target()
        if t is not None and math.hypot(t.x - p.x, t.y - p.y) <= rng + 40:
            self._face(t)
            return t.x, t.y, p.facing, t
        fx, fy = p.facing
        tx, ty = p.x + fx * rng * 0.7, p.y + fy * rng * 0.7
        return tx, ty, p.facing, None

    def _cast(self, sid, st):
        p = self.player
        k = st["kind"]
        hit = self._spell_hit(st)
        sc = st["school"]
        fxk = {"fire": "explosion"}.get(sc, "magic")
        if k in ("bolt", "lance", "bind"):
            _x, _y, facing, _t = self._aim(st["range"])
            if k == "bind" and st.get("curse"):
                hit["procs"] = hit["procs"] + [("curse", 1.0, None, None)]
            return self.spawn_spell_proj(p.x, p.y, facing, hit, speed=st["speed"], rng=st["range"],
                                         kind="spell_" + sc, pierce=st.get("pierce", 0),
                                         aoe=st["r"] if k == "bolt" and st["r"] else 0, knock=st.get("knock", 0))
        if k == "wave":
            fx, fy = p.facing
            n = 0
            for a in self._hostiles(p.x, p.y, st["range"]):
                dx, dy = a.x - p.x, a.y - p.y
                along = dx * fx + dy * fy
                side = abs(dx * fy - dy * fx)
                if along < -8 or side > st["r"] * (0.4 + 0.6 * max(0.0, along) / max(1.0, st["range"])) + a.radius:
                    continue
                self.hit_target(a, hit)
                if st.get("knock") and a.alive:
                    self._knockback(a, st["knock"])
                n += 1
            if hasattr(self, "fx"):
                self.fx(fxk, p.x + fx * 50, p.y + fy * 50, 1.2)
            return True
        if k in ("nova", "strike"):
            if k == "nova":
                x, y = p.x, p.y
            else:
                x, y, _f, _t = self._aim(st["range"])
            for a in self._hostiles(x, y, st["r"]):
                self.hit_target(a, hit)
                if st.get("knock") and a.alive:
                    self._knockback(a, st["knock"])
            if hasattr(self, "fx"):
                self.fx(fxk, x, y, 1.0 + st["r"] / 80.0)
            return True
        if k == "chain":
            _x, _y, _f, t = self._aim(st["range"])
            first = t or (self._arc_targets(st["range"], 0.2) or [None])[0]
            if first is None:
                self.msg("Menzilde hedef yok.", 1.0)
                return False
            done = []
            cur = first
            for j in range(1 + st["jumps"]):
                if cur is None:
                    break
                self.hit_target(cur, dict(hit, damage=hit["damage"] * (0.85 ** j), aoe_hit=j > 0))
                done.append(cur)
                if hasattr(self, "fx"):
                    self.fx("magic", cur.x, cur.y, 0.8)
                nxt = [a for a in self._hostiles(cur.x, cur.y, st["r"]) if a not in done and a.alive]
                cur = nxt[0] if nxt else None
            return True
        if k in ("zone", "ring"):
            if k == "ring":
                x, y = p.x, p.y
            else:
                x, y, _f, _t = self._aim(st["range"])
            z = self._proj()
            z.update({"zone": True, "v110": True, "x": x, "y": y, "r": st["r"], "t": st["dur"], "tick": 0.0,
                      "st": hit, "kind": "zone_" + sc, "owner": "player", "actor": self._actor_name(),
                      "follow": k == "ring", "slow": st.get("slow", 0), "weaken": st.get("weaken", False),
                      "spell": sid})
            if sum(1 for pr in self.projectiles if pr.get("zone")) >= 8:
                for pr in self.projectiles:
                    if pr.get("zone"):
                        self.projectiles.remove(pr)
                        break
            self.projectiles.append(z)
            return True
        if k == "drain":
            _x, _y, _f, t = self._aim(st["range"])
            t = t or (self._arc_targets(st["range"], 0.5) or [None])[0]
            if t is None:
                self.msg("Menzilde hedef yok.", 1.0)
                return False
            before = t.hp
            self.hit_target(t, hit)
            got = max(0.0, before - max(0.0, t.hp))
            p.health = min(p.max_health, p.health + got * st["leech"] * self.st110.heal_mult())
            self.mana.give(st.get("mana_leech", 0))
            return True
        if k == "shield":
            self.spellfx["barrier"] = {"hp": st["dmg"], "t": st["dur"], "sid": sid, "status": st["status"],
                                       "thorns": st.get("thorns", 0), "res": st.get("res", {}),
                                       "regen": st.get("regen", 0)}
            if st.get("cleanse"):
                self.st110.cleanse(st["cleanse"])
            if st.get("bless"):
                self.st110.apply("bless", None, st["dur"])
            self.floater(p.x, p.y + 44, st["name"])
            return True
        if k == "armor":
            self.spellfx["armor"] = {"t": st["dur"], "buff": {kk: v * (1 + self.tree_mods(sc).get("shield", 0))
                                                             for kk, v in st["buff"].items()},
                                     "status": st["status"], "sid": sid}
            self._v110_cache = None
            self.floater(p.x, p.y + 44, st["name"])
            return True
        if k in ("enchant", "haste"):
            self.spellfx[k] = {"t": st["dur"], "el": sc, "dmg": st["dmg"], "status": st["status"],
                               "haste": st.get("haste", 0.0), "sid": sid}
            self.floater(p.x, p.y + 44, st["name"])
            return True
        if k == "reflect":
            self.spellfx["reflect"] = st["dur"]
            self.floater(p.x, p.y + 44, st["name"])
            return True
        if k == "heal":
            amt = st["dmg"] * self.st110.heal_mult()
            p.health = min(p.max_health, p.health + amt)
            if st.get("regen"):
                self.st110.apply("regen", st["regen"], st.get("regen_dur", 5.0))
            if st.get("cleanse"):
                self.st110.cleanse(st["cleanse"])
            if self.mastery_has("sp_3a"):
                neg = [k_ for k_ in self.st110.s if S.STATUS[k_]["neg"]]
                if neg:
                    self.st110.remove(neg[0])
            self._heal_allies(amt * 0.5)
            self.floater(p.x, p.y + 44, "+%d" % amt)
            return True
        if k == "purify":
            gone = self.st110.cleanse_all_negative(immune=st.get("immune", 0))
            p.health = min(p.max_health, p.health + st["dmg"])
            if self.mastery_has("sp_2b"):
                self.st110.apply("regen", 3.0, 3.0)
            self._heal_allies(st["dmg"], cleanse=True)
            self.floater(p.x, p.y + 44, "Arındın" if gone else st["name"])
            return True
        return False

    def _heal_allies(self, amt, cleanse=False):
        """Yakındaki diğer oyuncu da iyileşir (çok oyunculu destek büyüsü)."""
        if not getattr(self, "guests", None):
            return
        me = self.player
        for act in self.actors_here():
            q = self.actor_player(act)
            if q is me or q.health <= 0 or (q.x - me.x) ** 2 + (q.y - me.y) ** 2 > 140 ** 2:
                continue
            q.health = min(q.max_health, q.health + amt)
            if cleanse:
                with self.acting(act):
                    self.st110.cleanse_all_negative()

    # ================================================================ alanlar
    def _step_zone(self, z, dt):
        z["t"] -= dt
        if z["t"] <= 0:
            return False
        if z.get("follow"):
            act = self._actor_by_name(z.get("actor"))
            q = self.actor_player(act)
            z["x"], z["y"] = q.x, q.y
        z["tick"] -= dt
        if z["tick"] > 0:
            return True
        z["tick"] = 0.5
        act = self._actor_by_name(z.get("actor"))
        with self.acting(act):
            for a in self._hostiles(z["x"], z["y"], z["r"]):
                if not a.alive:
                    continue
                self.hit_target(a, dict(z["st"], aoe_hit=True))
                if z.get("slow"):
                    S.of(a).apply("slow", z["slow"], 1.0)
                if z.get("weaken"):
                    S.of(a).apply("weaken", None, 2.0)
        return True

    # ================================================================ kalkan ve süreli büyüler
    def absorb_barrier(self, amount, attacker=None):
        b = self.spellfx.get("barrier")
        if not b:
            return amount
        take = min(b["hp"], amount)
        b["hp"] -= take
        amount -= take
        if attacker is not None and getattr(attacker, "alive", False):
            st = b.get("status")
            if st:
                self.enemy_status(attacker, st[0], st[1], st[2], st[3])
            if b.get("thorns"):
                self.deal_raw(attacker, b["thorns"], SP.SPELLS[b["sid"]]["school"])
        if b["hp"] <= 0:
            del self.spellfx["barrier"]
            self.floater(self.player.x, self.player.y + 44, "Kalkan kırıldı")
        return amount

    def spell_buff_stat(self, key):
        v = 0.0
        a = self.spellfx.get("armor") if hasattr(self, "spellfx") else None
        if a:
            v += a["buff"].get(key, 0.0)
        b = self.spellfx.get("barrier") if hasattr(self, "spellfx") else None
        if b:
            v += b.get("res", {}).get(key, 0.0)
        return v

    def magic_player_tick(self, dt):
        b = self.spellbook
        for k in list(b["cds"]):
            b["cds"][k] -= dt
            if b["cds"][k] <= 0:
                del b["cds"][k]
        fx = self.spellfx
        for k in list(fx):
            v = fx[k]
            if isinstance(v, dict):
                v["t"] -= dt
                if k == "barrier" and v.get("regen"):
                    p = self.player
                    p.health = min(p.max_health, p.health + v["regen"] * dt)
                if v["t"] <= 0:
                    del fx[k]
                    if k == "armor":
                        self._v110_cache = None
            else:
                fx[k] = v - dt
                if fx[k] <= 0:
                    del fx[k]
        r = b.get("research")
        if r:
            r[1] -= dt
            if r[1] <= 0:
                b["research"] = None
                self.learn_spell(r[0], "research")
        a = self.spellfx.get("armor")
        if a and a.get("status"):
            pass                                    # buz zırhı: saldıranlar mitigate_damage içinde yavaşlar

    def spellbook_view(self):
        """Arayüz için okul okul büyü listesi: [(okul, seviye, [(id, ad, kademe, bilinir, seviye, öğrenilebilir,
        mana, bekleme)])]."""
        out = []
        for sc in SP.SCHOOL_ORDER:
            rows = []
            for sid in SP.spells_of(sc):
                d = SP.SPELLS[sid]
                known = self.knows_spell(sid)
                st = self.spell_stats(sid)
                rows.append((sid, d["name"], d["tier"], known, self.spell_level(sid) if known else 0,
                             self.can_learn_tier(sc, d["tier"]), int(st["cost"] + 0.99), st["cd"]))
            out.append((sc, self.school_level(sc), rows))
        return out
