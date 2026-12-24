"""1.0.0.4 "Yirmi Dört Diyar" ekipmanının oyuna kaydı: silah türleri, 72 silah, 72 zırh parçası, 24 büyü eşyası,
24 takı, 24 rün (3 kademe), 24 Diyar Özü, 12 özel eşya, tarifler ve set bonusları. Veri gear24.py'de, etkiler
gear_fx.py'de. Yeni bir diyar eklemek için yalnız gear24.GEAR'a satır eklenir; buradaki kayıt kendiliğinden çalışır."""

from ..items import ITEMS
from . import gear24 as D

EL = {"energy": "arcane", "poison": "toxin"}              # veri dilindeki ad -> element kimliği
TIER = {D.LOW: {"dmg": 9.0, "dur": 170, "req": 0, "rar": 0, "value": 30},
        D.HIGH: {"dmg": 15.0, "dur": 320, "req": 3, "rar": 2, "value": 140},
        D.RARE: {"dmg": 20.0, "dur": 480, "req": 5, "rar": 3, "value": 320}}

# tür: ad, hasar çarpanı, saldırı arası (sn), erişim/menzil, kritik, hasar türü, ağırlık, özel saldırı, istasyon, ek
MELEE = "weapon_bench"
MAGIC = "staff_bench"


def _t(name, mult, cd, reach, crit, dtype, weight, special, **kw):
    d = {"name": name, "mult": mult, "cd": cd, "reach": reach, "crit": crit, "dtype": dtype, "weight": weight,
         "special": special, "class": "light", "combo": (1.0, 1.1, 1.3), "power": 1.6, "crit_mult": 1.9, "st": MELEE}
    d.update(kw)
    return d


TYPES = {
    "sword": _t("Kılıç", 1.0, 0.45, 14, 0.08, "slash", 3, "whirl"),
    "heavy_sword": _t("Ağır Kılıç", 1.55, 0.85, 20, 0.07, "slash", 7, "cleave", **{"class": "heavy"}, power=1.9),
    "dagger": _t("Hançer", 0.62, 0.24, 4, 0.22, "pierce", 1, "backstab", combo=(0.9, 0.9, 1.0, 1.4), crit_mult=2.2),
    "dual_daggers": _t("Çift Hançer", 0.5, 0.2, 4, 0.2, "pierce", 2, "flurry", hits=2, combo=(0.8, 0.8, 0.9, 1.5)),
    "claws": _t("Pençe", 0.55, 0.19, 5, 0.16, "slash", 2, "flurry", hits=2, combo=(0.8, 0.9, 1.0, 1.0, 1.7)),
    "war_axe": _t("Savaş Baltası", 1.45, 0.78, 12, 0.06, "slash", 6, "sunder", sunder=True, tool="axe", power_tool=3),
    "hand_axe": _t("El Baltası", 1.12, 0.5, 8, 0.08, "slash", 4, "sunder", sunder=True, tool="axe", power_tool=3),
    "two_hand_axe": _t("Çift Elli Balta", 1.9, 1.05, 16, 0.06, "slash", 9, "cleave", sunder=True, tool="axe",
                       power_tool=6, **{"class": "heavy"}, power=2.1, combo=(1.0, 1.4)),
    "hammer": _t("Savaş Çekici", 1.8, 0.98, 12, 0.04, "blunt", 8, "quake", pen=4, sunder=True,
                 **{"class": "heavy"}, power=2.0, combo=(1.0, 1.3)),
    "light_hammer": _t("Topuz", 1.18, 0.6, 8, 0.06, "blunt", 4, "stagger", pen=3),
    "spear": _t("Mızrak", 0.95, 0.62, 36, 0.08, "pierce", 4, "thrust", pen=2, combo=(1.0, 1.2)),
    "long_spear": _t("Uzun Mızrak", 1.05, 0.72, 56, 0.08, "pierce", 5, "thrust", pen=3, combo=(1.0, 1.25),
                     **{"class": "heavy"}),
    "scythe": _t("Tırpan", 1.2, 0.85, 26, 0.07, "slash", 6, "whirl", arc=True, **{"class": "heavy"},
                 combo=(1.0, 1.25)),
    "chain": _t("Zincir", 0.95, 0.75, 76, 0.08, "blunt", 4, "stagger", combo=(1.0, 1.15)),
    "guard_blade": _t("Muhafız Kılıcı", 0.95, 0.52, 14, 0.07, "slash", 6, "whirl", guard=0.25),
    # --- uzak
    "bow": _t("Yay", 1.0, 0.72, 0, 0.1, "pierce", 2, "volley", range=290, ammo="arrow", charge=1.8, ranged=True,
              **{"class": "ranged"}, crit_mult=2.0),
    "crossbow": _t("Arbalet", 1.8, 1.45, 0, 0.12, "pierce", 5, "pierce_shot", range=340, ammo="bolt", charge=1.3,
                   ranged=True, pen=4, **{"class": "ranged"}, crit_mult=2.0),
    "boomerang": _t("Bumerang", 1.0, 1.0, 0, 0.1, "slash", 2, "spin_throw", range=210, ranged=True, ret=True,
                    pierce=9, speed=360, stamina_cost=5, **{"class": "ranged"}),
    "sling": _t("Sapan", 0.95, 0.62, 0, 0.09, "blunt", 1, "triple", range=250, ranged=True, ammo24="stone",
                **{"class": "ranged"}),
    "javelin": _t("Cirit", 1.45, 1.05, 0, 0.1, "pierce", 4, "pierce_shot", range=330, ranged=True, pen=3, speed=560,
                  stamina_cost=8, **{"class": "ranged"}),
    "thrown_set": _t("Fırlatma Takımı", 0.55, 0.8, 0, 0.16, "pierce", 1, "volley", range=230, ranged=True, fan=3,
                     stamina_cost=6, **{"class": "ranged"}, crit_mult=2.1),
    "blaster": _t("Püskürtücü", 1.6, 1.15, 0, 0.08, "arcane", 6, "triple", range=310, ranged=True, speed=600,
                  ammo24="crystal_shard", **{"class": "ranged"}),
    # --- büyü
    "staff": _t("Asa", 1.15, 0.85, 0, 0.06, "arcane", 3, "arcane_burst", range=260, ranged=True, mana=9, charge=1.6,
                speed=380, st=MAGIC, **{"class": "magic"}, crit_mult=1.6),
    "orb": _t("Küre", 0.95, 0.8, 0, 0.07, "arcane", 2, "elemental", range=300, ranged=True, mana=8, home=True,
              speed=250, st=MAGIC, **{"class": "magic"}, crit_mult=1.6),
    "tome": _t("Büyü Kitabı", 0.9, 1.6, 0, 0.05, "arcane", 2, None, range=230, ranged=True, mana=15, st=MAGIC,
               **{"class": "magic"}, crit_mult=1.6),
    "totem": _t("Totem", 0.8, 2.4, 0, 0.05, "arcane", 3, None, range=200, ranged=True, mana=24, st=MAGIC,
                **{"class": "magic"}, crit_mult=1.6),
}
AMMO_OF = {"magma_cannon": "coal", "mud_sling": "clay"}
REAL_CD = {"gear_repeater": 0.3, "petal_blade": 0.42}
WEAPONS = {}        # eşya -> gear24 satırı
ARMOR = {}          # zırh parçası -> diyar
SETS = {}           # set kimliği -> diyar
ACCS = {}
RUNES24 = {}
SPELLITEMS = {}     # büyü eşyası -> büyü kimliği
ESSENCE = {}        # diyar -> öz
OWNER = {}          # eşya -> diyar (bilgi kartı)
ARMOR_DEF = {"light": 2.6, "medium": 3.2, "heavy": 4.4, "mage": 2.2, "crystal": 3.4}
ARMOR_ST = {"light": "loom", "medium": "leather_bench", "heavy": "armor_bench", "mage": "loom", "crystal": "crystal_table"}
PROP_MAP = {"thirst": ("thirst_save", -1.0), "hunger": ("hunger_save", -1.0), "hp_max": ("max_health", 1.0),
            "breath": ("water_breath", 1.0), "res_energy": ("res_arcane", 1.0)}
# set başına yazılı sözün tam karşılığı
FULL_EXTRA = {"peak": {"fall_safe": 1}, "granite": {"steady": 1}, "bog": {"poison_immune": 1}, "wraith": {"leech24": 0.06},
              "blossom": {"heal_share": 1}}
SPELL_COST = {}


def el(e):
    return EL.get(e, e)


def props(d):
    """Veri dilindeki özellikleri oyunun kullandığı anahtarlara çevirir."""
    out = {}
    for k, v in (d or {}).items():
        nk, m = PROP_MAP.get(k, (k, 1.0))
        out[nk] = round(out.get(nk, 0) + v * m, 4)
    return out


def icon_name(iid):
    return iid


def _names():
    from ..biomes import BIOMES
    return {b: BIOMES[b]["name"] for b in D.GEAR}


def _needs(n):
    return dict(n)


def register():
    if "forest_essence" in ITEMS:
        return
    from .. import equipment as EQ
    from ..v110 import arms as A
    from ..v110 import runes as R
    from .spells24 import SPELLS24
    nm = _names()
    EQ.CATEGORY_NAMES.setdefault("special", "Özel Eşya")
    if "special" not in EQ.CATEGORY_ORDER:
        EQ.CATEGORY_ORDER.insert(4, "special")
    for b, g in D.GEAR.items():
        # --- Diyar Özü
        iid, name = g["essence"]
        ESSENCE[b] = iid
        OWNER[iid] = b
        EQ._reg_item(iid, {"name": name, "cat": "material", "stack": 50, "rarity": 1, "value": 12,
                           "desc": "%s canlılarından düşer. Bu diyarın güçlü ekipmanında kullanılır." % nm[b]})
        # --- silahlar
        for w in g["weapons"]:
            _weapon(EQ, b, w, nm[b])
        # --- zırh seti
        _armor(EQ, A, b, g, nm[b])
        # --- büyü
        sid, sname, sel, _k, sdesc = g["spell"]
        iid = "spell24_" + sid
        SPELLITEMS[iid] = sid
        OWNER[iid] = b
        s = SPELLS24[sid]
        EQ._reg_item(iid, {"name": sname, "cat": "weapon", "sub": "spell_staff", "hold": True, "cast": sid,
                           "school": el(sel), "durability": 160, "rarity": 2, "value": 120, "weight": 1,
                           "class": "magic", "damage": 0, "cd": s["cd"], "biome24": b,
                           "repair": {g["essence"][0]: 1},
                           "desc": "%s Elindeyken eylem düğmesi büyüyü yapar (%d mana, %d sn bekleme)." % (
                               sdesc, s["cost"], s["cd"])})
        EQ._reg_recipe("sp24_" + sid, iid, {g["essence"][0]: 3, "refined_crystal": 1, "cloth": 1}, MAGIC, 8.0)
        # --- takı
        aid, aname, kind, needs, pr, desc = g["acc"]
        ACCS[aid] = b
        OWNER[aid] = b
        EQ._reg_item(aid, {"name": aname, "cat": "accessory", "sub": kind, "slot": kind, "props": props(pr), "rarity": 2,
                           "value": 90, "desc": desc, "biome24": b})
        EQ._reg_recipe("ac24_" + aid, aid, needs, "jewelry", 6.0)
        # --- rün
        _rune(EQ, R, b, g["rune"])
    for iid, (name, b, needs, cd, desc) in D.SPECIAL.items():
        OWNER[iid] = b
        EQ._reg_item(iid, {"name": name, "cat": "special", "stack": 1, "rarity": 3, "value": 260, "use24": iid, "cd24": cd,
                           "hold": True, "biome24": b, "desc": "%s Kullan düğmesiyle çalışır, %d sn bekler." % (desc, cd)})
        EQ._reg_recipe("sx24_" + iid, iid, needs, "crystal_table", 10.0)


def _weapon(EQ, b, w, bname):
    iid = w["id"]
    t = TYPES[w["type"]]
    T = TIER[w["tier"]]
    e = el(w["el"]) if w["el"] else None
    base = T["dmg"] * t["mult"] * w["mult"]
    magic = t["class"] == "magic"
    d = {"name": w["name"], "cat": "weapon", "sub": w["type"], "hold": True, "w24": True, "biome24": b,
         "cd": REAL_CD.get(iid, t["cd"]), "crit": t["crit"], "crit_mult": t["crit_mult"], "weight": t["weight"],
         "class": t["class"], "combo": t["combo"], "power": t["power"], "special": t["special"],
         "durability": T["dur"], "material": "biome", "upgrade": 3, "rarity": T["rar"], "value": T["value"],
         "req": T["req"], "desc": w["desc"], "pen": t.get("pen", 0), "sunder": t.get("sunder", False),
         "hits": t.get("hits", 1), "props24": props(w["props"]), "sockets": int(w["props"].get("sockets", 0))}
    if e and (magic or t["dtype"] == "arcane"):
        d["damage"], d["dtype"] = round(base, 1), e
    elif e:
        d["damage"], d["dtype"], d["el"] = round(base * 0.68, 1), t["dtype"], (e, round(base * 0.45, 1))
    else:
        d["damage"], d["dtype"] = round(base * 1.06, 1), t["dtype"] if t["dtype"] != "arcane" else "physical"
    if t.get("ranged"):
        d["ranged"] = True
        d["range"] = t["range"]
        for k in ("ammo", "charge", "mana", "stamina_cost", "ammo24"):
            if k in t:
                d[k] = t[k]
        if "ammo24" in t:
            d["ammo24"] = d["ammo"] = AMMO_OF.get(iid, t["ammo24"])
    else:
        d["reach"] = t["reach"]
    if t.get("tool"):
        d["tool"], d["power_tool"] = t["tool"], int(w["props"].get("chop", t["power_tool"]))
    if w["props"].get("mine"):
        d["tool"], d["power_tool"] = "pickaxe", int(w["props"]["mine"])
        d["power"], d["mine_tier"] = t["power"], int(w["props"]["mine"])
    d["repair"] = {next(k for k in w["needs"] if not k.endswith("_essence")): 1}
    WEAPONS[iid] = w
    OWNER[iid] = b
    EQ._reg_item(iid, d)
    EQ._reg_recipe("w24_" + iid, iid, w["needs"], w["st"] or t["st"], 5.0 + 3.0 * w["tier"])


def _armor(EQ, A, b, g, bname):
    a = g["armor"]
    sid = a["id"]
    SETS[sid] = b
    c = A.ARMOR_CLASSES[a["aclass"]]
    ess = g["essence"][0]
    items = list(a["needs"].items())
    for pk, pname, slot, share in D.PIECES:
        iid = "%s_%s" % (sid, pk)
        pr = {}
        for k, v in c["per"].items():
            pr[k] = round(v, 3)
        for k, v in props(a["two"]).items():                 # setin ilk özelliğinin küçük payı tek parçada da vardır
            if k.startswith("res_"):
                pr[k] = round(pr.get(k, 0) + v * 0.25, 3)
        ARMOR[iid] = b
        OWNER[iid] = b
        EQ._reg_item(iid, {"name": "%s %s" % (a["name"], pname), "cat": "armor", "sub": pk, "slot": slot,
                           "defense": round(share * ARMOR_DEF[a["aclass"]], 1), "durability": 260, "material": sid,
                           "upgrade": 3, "props": pr, "aclass": a["aclass"], "set_key": sid, "weight": c["weight"],
                           "sockets": 0, "req": 2, "repair": {items[0][0]: 1}, "rarity": 2, "value": 40 * share,
                           "biome24": b, "desc": "%s. %s" % (c["name"], c["desc"])})
        k = {"helmet": 0.6, "chest": 1.0, "pants": 0.8}[pk]
        needs = {m: max(1, int(n * k + 0.5)) for m, n in items}
        needs[ess] = 2 if pk == "chest" else 1
        EQ._reg_recipe("a24_" + iid, iid, needs, ARMOR_ST[a["aclass"]], 7.0)
    two = props(a["two"])
    full = dict(two)
    for k, v in props(a["props"]).items():
        full[k] = round(full.get(k, 0) + v, 4)
    full.update(FULL_EXTRA.get(sid, {}))
    A.SET_BONUSES["r24_" + sid] = {"name": "%s Seti" % a["name"], "kind": "items", "match": (sid,),
                                   "tiers": {2: two, 3: full}, "desc": a["desc"], "slots": ("head", "chest", "legs")}


def _rune(EQ, R, b, r):
    rid, name, mat, desc, ex = r
    RUNES24[rid] = b
    d = {"name": name, "fits": ("weapon", "armor", "shield"), "w": dict(ex.get("w", {})), "mat": dict(mat), "desc": desc,
         "a": {}}
    for k, v in ex.get("a", {}).items():
        nk, m = PROP_MAP.get(k, (k, 1.0))
        d["a"][nk] = tuple(round(x * m, 4) for x in v)
    if ex.get("elem"):
        d["elem"] = el(ex["elem"])
    R.RUNES[rid] = d
    for k in d["a"]:
        R.RUNE_TOTAL_CAP.setdefault(k, max(d["a"][k], key=abs) * 2.5)
    for tier in (1, 2, 3):
        iid = R.rune_item(rid, tier)
        OWNER[iid] = b
        EQ._reg_item(iid, {"name": "%s %s" % (name, R.TIER_NAMES[tier - 1]), "cat": "material", "stack": 10, "sub": "rune",
                           "rune": rid, "rune_tier": tier, "rarity": tier, "value": 20 * tier * tier, "biome24": b,
                           "desc": "%s Takılır: silah, zırh, kalkan." % desc})
    needs = {"blank_rune": 1, ESSENCE[b]: 1}
    needs.update(mat)
    EQ._reg_recipe("rn_" + rid, R.rune_item(rid, 1), needs, "crystal_table", 5.0)
