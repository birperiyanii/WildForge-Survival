"""v1.0.0.3.6 (kullanıcı isteği): büyüler artık hızlı yuvaya konmaz; her büyü ayrı bir asadır.

- 48 büyünün her biri için bir asa (örn. Ateş Topu Asası). Eldeyken eylem düğmesi o büyüyü yapar.
- Her okul için bir Usta Asa (8 tane, en güçlü; eski Kristal Asa = Kristal, Yıldız Asası = Işık, Rün Değneği =
  Yıldırım, Muhafız Asası = Karanlık okulunun Usta Asası oldu): Asa Tezgâhı'nda o okulun 6 büyüsünden biri seçilir; asa
  değiştirilene kadar o büyüyü yapar. Oyun içinde ayrı bir büyü paneli yoktur.
- Bütün asalar yeni istasyon Asa Tezgâhı'nda üretilir. Bir büyünün asa tarifi, o büyü öğrenilince (Büyü
  Masası'nda araştırılınca ya da başka yoldan öğrenilince) açılır; Usta Asa'nın tarifi o okulun 6 büyüsü de
  öğrenilince açılır.
Game'e install(Game) ile bağlanır; veriler register() ile eklenir (bir kez)."""

from .items import ITEMS
from .equipment import _reg_item, _reg_recipe

STATION = "staff_bench"
MASTER_DMG = 1.35          # Usta Asa: hasar/şifa ×1,35
MASTER_COST = 0.75         # Usta Asa: mana ×0,75
WOOD_OF = {"fire": "maple_wood", "ice": "pine_wood", "lightning": "birch_wood", "water": "palm_wood",
           "nature": "jungle_wood", "light": "birch_wood", "dark": "swamp_wood", "crystal": "wood"}
TIER_EXTRA = {1: {}, 2: {"refined_crystal": 1}, 3: {"refined_crystal": 2, "relic": 1}}
# kullanıcı: eski dört asa Usta Asa olur (eşleştirme bana bırakıldı)
MASTER_ITEM = {"crystal": "crystal_staff", "light": "star_staff", "lightning": "rune_wand", "dark": "warden_staff"}
MASTER_RECIPE = {"crystal": "w_crystal_staff", "light": "w_star_staff", "lightning": "w_rune_wand"}
_REG = []


def staff_id(sid):
    return "staff_" + sid


def master_id(school):
    return "master_staff_" + school


def register():
    if _REG:
        return
    from .v110 import spells as SP
    from .v110 import magic as MG
    MG.register()
    _REG.append(True)
    from .recipes import STATIONS
    from . import equipment as EQ
    STATIONS[STATION] = {"name": "Asa Tezgâhı", "object": STATION, "range": 2.5}
    from . import world as W
    W.OBJ_SPECS.setdefault(STATION, {"hp": 15, "block": True})
    W.STRUCTURES.add(STATION)
    EQ.STATION_DEFS.setdefault(STATION, ("Asa Tezgâhı", "Büyü asaları ve Usta Asaların büyü seçimi."))
    _reg_item(STATION, {"name": "Asa Tezgâhı", "cat": "placeable", "stack": 2, "place": STATION, "sub": "station",
                        "value": 40, "desc": "Her büyünün asası burada üretilir. Usta Asa'nın hangi büyüyü "
                                             "yapacağı burada seçilir."})
    _reg_recipe("st_" + STATION, STATION, {"wood": 8, "stone_brick": 3, "crystal_shard": 4, "silver_ingot": 1},
                "arcane_desk", 6.0)
    for sid, d in SP.SPELLS.items():
        sc = d["school"]
        sd = SP.SCHOOLS[sc]
        iid = staff_id(sid)
        _reg_item(iid, {"name": "%s Asası" % d["name"], "cat": "weapon", "sub": "spell_staff", "hold": True,
                        "cast": sid, "school": sc, "durability": 60 + 40 * d["tier"], "rarity": d["tier"],
                        "value": 30 * d["tier"], "weight": 2, "class": "magic", "damage": 0, "cd": d["cd"],
                        "desc": "Eldeyken eylem düğmesi %s yapar (%s, %d. kademe). %s" % (
                            d["name"], sd["name"], d["tier"], d["desc"])})
        needs = {WOOD_OF[sc]: 2, sd["gem"]: d["tier"], "crystal_shard": 1}
        if WOOD_OF[sc] == "wood":
            needs["wood"] = 3
        needs.update(TIER_EXTRA[d["tier"]])
        _reg_recipe("stf_" + sid, iid, needs, STATION, 4.0 + 2.0 * d["tier"])
    # Usta Asalar: eski 4 asa dört okulun Usta Asası olur (kullanıcı), kalan dört okul için yeni asa
    from .recipes import RECIPES, RECIPE_BY_ID
    for sc, sd in SP.SCHOOLS.items():
        iid = MASTER_ITEM.get(sc, master_id(sc))
        rid = MASTER_RECIPE.get(sc, "stf_master_" + sc)
        desc = ("%s okulunun en güçlü asası: büyüler %%35 daha güçlü, %%25 daha az mana. Hangi büyüyü yapacağını "
                "Asa Tezgâhı'nda seçersin." % sd["name"])
        if iid in ITEMS:                             # eski asa: büyü asasına dönüşür, adı ve dayanıklılığı kalır
            d = ITEMS[iid]
            for k in ("ranged", "ammo", "special", "charge", "stamina_cost", "range"):
                d.pop(k, None)
            d.update({"sub": "spell_staff", "master": sc, "school": sc, "damage": 0, "class": "magic",
                      "rarity": max(3, d.get("rarity", 0)), "desc": desc})
        else:
            _reg_item(iid, {"name": "Usta %s Asası" % sd["name"].replace(" Büyüsü", ""), "cat": "weapon",
                            "sub": "spell_staff", "master": sc, "school": sc, "hold": True, "durability": 400,
                            "rarity": 3, "value": 300, "weight": 3, "class": "magic", "damage": 0, "cd": 0.5,
                            "desc": desc})
        needs = {WOOD_OF[sc] if WOOD_OF[sc] != "wood" else "heartwood": 2, sd["gem"]: 5, "refined_crystal": 3,
                 "star_alloy": 1, "relic": 2}
        r = RECIPE_BY_ID.get(rid)
        if r is None:
            _reg_recipe(rid, iid, needs, STATION, 14.0)
        else:                                        # eski tarif Asa Tezgâhı'na taşınır
            r.update({"out": iid, "needs": needs, "station": STATION, "time": 14.0, "n": 1})
            for k in ("hidden", "boss", "tier"):
                r.pop(k, None)

register()


def master_recipe_school(rid):
    for sc, r in MASTER_RECIPE.items():
        if r == rid:
            return sc
    if rid.startswith("stf_master_"):
        return rid[len("stf_master_"):]
    return None


def is_staff_recipe(rid):
    return rid.startswith("stf_") or rid in MASTER_RECIPE.values()


def staff_spell(item_slot):
    """Eldeki asa yuvasının yapacağı büyü (asa değilse None)."""
    if not item_slot:
        return None
    info = ITEMS.get(item_slot[0], {})
    if info.get("cast"):
        return info["cast"]
    if isinstance(info.get("master"), str):                # Ustalık Kitabı asa değildir
        meta = item_slot[3] if len(item_slot) > 3 and isinstance(item_slot[3], dict) else {}
        from .v110 import spells as SP
        sid = meta.get("spell")
        if sid in SP.SPELLS and SP.SPELLS[sid]["school"] == info["master"]:
            return sid
        return SP.spells_of(info["master"])[0]
    return None


class StaffMixin:
    def staff_unlocked(self, rid):
        """Asa tarifi açık mı? (büyü öğrenildiyse; Usta Asa için okulun 6 büyüsü)."""
        from .v110 import spells as SP
        sc = master_recipe_school(rid)
        if sc is not None:
            return all(self.knows_spell(s) for s in SP.spells_of(sc))
        if rid.startswith("stf_"):
            return self.knows_spell(rid[4:])
        return True

    def cast_with_staff(self):
        """Eldeki asayla büyü. True: eylem tüketildi."""
        s = self.inventory.slots[self.hotbar_index]
        sid = staff_spell(s)
        if sid is None:
            return False
        info = ITEMS[s[0]]
        b = self.spellbook
        if self.dead or not self.st110.can_act():
            return True
        st = self.spell_stats(sid)
        if isinstance(info.get("master"), str):                # Ustalık Kitabı asa değildir
            st = dict(st)
            st["dmg"] *= MASTER_DMG
            st["cost"] *= MASTER_COST
        if b["cds"].get(sid, 0) > 0:
            self.msg("%s için %d sn bekle." % (st["name"], b["cds"][sid] + 1), 1.2)
            self.player.action_cd = 0.2
            return True
        if not self.rules["creative"] and not self.mana.spend(st["cost"]):
            self.msg("Manan yetersiz (%d gerekli)." % int(st["cost"] + 0.99), 1.5)
            self.player.action_cd = 0.3
            return True
        if not self._cast(sid, st):
            self.mana.refund(st["cost"])
            return True
        b["cds"][sid] = st["cd"]
        if sid in b["known"]:
            b["known"][sid] += 1.0
        sc = st["school"]
        b["school_xp"][sc] = b["school_xp"].get(sc, 0.0) + 1.0
        self.player.action_cd = max(self.player.action_cd, 0.35)
        self.attack_anim = 0.2
        self.sound("zap")
        support = st["kind"] in ("heal", "purify", "shield", "armor", "haste", "enchant", "reflect")
        self.mastery_xp("support" if support else "elemental", 1.0)
        self._wear(self.hotbar_index)
        return True

    def master_staff_slots(self):
        """Çantadaki Usta Asalar: [(yuva, okul)]."""
        out = []
        for i, s in enumerate(self.inventory.slots):
            if s and ITEMS.get(s[0], {}).get("master"):
                out.append((i, ITEMS[s[0]]["master"]))
        return out

    def set_master_spell(self, idx, sid):
        """Asa Tezgâhı'nda Usta Asa'nın büyüsünü seçer. Tezgâh yakında olmalı; büyü o okuldan olmalı."""
        from .v110 import spells as SP
        s = self.inventory.slots[idx] if 0 <= idx < len(self.inventory.slots) else None
        info = ITEMS.get(s[0], {}) if s else {}
        if not info.get("master") or sid not in SP.SPELLS or SP.SPELLS[sid]["school"] != info["master"]:
            return False
        if not self.rules["creative"] and not self.near_station(STATION):
            self.msg("Usta Asa'nın büyüsü yalnız Asa Tezgâhı'nda değişir.", 2)
            return False
        while len(s) < 3:
            s.append(info.get("durability", 0))
        if len(s) < 4 or not isinstance(s[3], dict):
            if len(s) < 4:
                s.append({})
            else:
                s[3] = {}
        s[3]["spell"] = sid
        self.inventory._changed()
        self.msg("%s artık %s yapıyor." % (info["name"], SP.SPELLS[sid]["name"]), 2.2)
        return True


def install(Game):
    if getattr(Game, "_v1036_staffs", False):
        return
    Game._v1036_staffs = True
    for name, fn in StaffMixin.__dict__.items():
        if callable(fn) and not name.startswith("__") and not hasattr(Game, name):
            setattr(Game, name, fn)

    _old_try = Game.try_weapon_attack

    def try_weapon_attack(self, *a, **kw):
        if self.cast_with_staff():
            return True
        return _old_try(self, *a, **kw)
    Game.try_weapon_attack = try_weapon_attack

    _old_status = Game.craft_status

    def craft_status(self, rid):
        r = self.recipe_by_id.get(rid)
        if r and r.get("station") == STATION and is_staff_recipe(rid) and not self.staff_unlocked(rid):
            return "locked"
        return _old_status(self, rid)
    Game.craft_status = craft_status

    if hasattr(Game, "station_status"):
        _old_ss = Game.station_status

        def station_status(self, obj, rid):
            r = self.recipe_by_id.get(rid)
            if r and r.get("station") == STATION and is_staff_recipe(rid) and not self.staff_unlocked(rid):
                return "locked"
            return _old_ss(self, obj, rid)
        Game.station_status = station_status
