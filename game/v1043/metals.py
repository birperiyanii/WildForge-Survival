"""1.0.0.4.3 maden ve ekipman düzeni (kullanıcı kararları 2026-12-27 23:26 – 2026-12-28 01:06, plan dosyası).

* 13 maden: ekipman madenleri bakır, demir, altın, ametist, elmas, zümrüt, yıldız taşı; işlevli madenler kömür, gümüş,
  yakut, safir, Efsun Taşı (eski Kristal), uranyum. Kalay, bronz, Köz, Damla, Kıvılcım, Zehir kalktı; obsidyen yalnız
  yapı taşı.
* 7 madenin her biri aynı 14 parçayı yapar (98 eşya) ve bir özel silahı vardır; ayrıca Saçma Tüfeği ve Alev Kırbacı.
* Kalkan ekipman ("retired") eski kayıtta kalır ve kullanılır; üretilmez, satılmaz, sandıktan çıkmaz.
* Eski kayıt: SWAP tablosu eşyaları ve dünyadaki cevherleri yeni karşılığına çevirir (migrate)."""

from ..items import ITEMS
from ..recipes import RECIPES, RECIPE_BY_ID
from .. import equipment as EQ

# --------------------------------------------------------------------- 7 ekipman madeni (zayıftan güçlüye)
# dmg: silah hasarı · def: zırh çarpanı · dur: dayanıklılık · block/guard: kalkan · tier: kazma seviyesi
# pw: alet gücü · req: kullanmak için karakter seviyesi · cls: zırh sınıfı · per: parça başına özellik
METALS = {
    "copper": dict(name="Bakır", mat="copper_ingot", dmg=6, df=1.4, dur=130, block=.56, guard=52, tier=2, pw=4, req=0, rar=0,
                   cls="medium", fx="storm_ground", per={"res_lightning": .03}, st="armor_bench"),
    "iron": dict(name="Demir", mat="iron_ingot", dmg=8, df=2.0, dur=190, block=.62, guard=66, tier=3, pw=5, req=0, rar=0,
                 cls="heavy", fx="bash", per={}, st="armor_bench"),
    "gold": dict(name="Altın", mat="gold_ingot", dmg=10, df=2.6, dur=220, block=.66, guard=74, tier=4, pw=6, req=1, rar=1,
                 cls="medium", fx="mana_guard", per={"mana_regen": .06}, st="armor_bench"),
    "amethyst": dict(name="Ametist", mat="amethyst", dmg=12, df=3.2, dur=260, block=.70, guard=82, tier=4, pw=7, req=2, rar=1,
                     cls="mage", fx="reflect", per={"res_crystal": .03}, st="armor_bench"),
    "diamond": dict(name="Elmas", mat="diamond", dmg=14.5, df=4.0, dur=330, block=.75, guard=94, tier=5, pw=8, req=3, rar=2,
                    cls="crystal", fx="thorns", per={"res_light": .04, "crit": .01}, st="armor_bench"),
    "emerald": dict(name="Zümrüt", mat="emerald", dmg=17, df=4.8, dur=390, block=.79, guard=106, tier=5, pw=9, req=4, rar=2,
                    cls="elemental", fx="light_guard", per={"res_nature": .07}, st="armor_bench"),
    "star": dict(name="Yıldız", mat="starstone", dmg=20, df=5.6, dur=480, block=.83, guard=120, tier=5, pw=11, req=5, rar=3,
                 cls="rune", fx="rune_guard", per={"res_light": .03, "res_dark": .03, "spell_power": .02}, st="armor_bench"),
}
ORDER = tuple(METALS)
# parça: ad, istasyon, malzeme (m = maden)
PIECES = {
    "sword": ("Kılıç", "weapon_bench", {"m": 2, "wood": 1}),
    "halberd": ("Teber", "weapon_bench", {"m": 3, "wood": 2}),
    "hammer": ("Çekiç", "weapon_bench", {"m": 4, "wood": 1}),
    "pickaxe": ("Kazma", "anvil", {"m": 3, "wood": 2}),
    "axe": ("Balta", "anvil", {"m": 3, "wood": 2}),
    "shovel": ("Kürek", "anvil", {"m": 1, "wood": 2}),
    "hoe": ("Çapa", "anvil", {"m": 2, "wood": 2}),
    "sickle": ("Orak", "anvil", {"m": 2, "wood": 1}),
    "helmet": ("Miğfer", "armor_bench", {"m": 2, "cloth": 1}),
    "chest": ("Göğüslük", "armor_bench", {"m": 4, "cloth": 1}),
    "gloves": ("Eldiven", "armor_bench", {"m": 1, "cloth": 1}),
    "pants": ("Pantolon", "armor_bench", {"m": 3, "cloth": 1}),
    "boots": ("Bot", "armor_bench", {"m": 2, "cloth": 1}),
    "shield": ("Kalkan", "armor_bench", {"m": 3, "wood": 2}),
}
HALBERD = {"name": "Teber", "mult": 1.35, "cd": 0.82, "reach": 34, "crit": 0.07, "dtype": "slash", "ingots": 3,
           "weight": 6, "crit_mult": 1.9, "combo": (1.0, 1.15, 1.4), "special": "cleave", "power": 1.8, "class": "heavy",
           "pen": 2, "desc": "Uzun saplı; savurunca önündeki iki hedefe birden vurur."}
FLAIL = {"name": "Zincirli Gürz", "mult": 1.5, "cd": 0.9, "reach": 26, "crit": 0.06, "dtype": "blunt", "ingots": 3,
         "weight": 7, "crit_mult": 1.8, "combo": (1.0, 1.25), "special": "stagger", "power": 1.9, "class": "heavy", "pen": 4,
         "sunder": True}
# madene özel silahlar (her madene bir) + Saçma Tüfeği ve Alev Kırbacı
SPECIAL = {
    "copper_hook_spear": dict(name="Bakır Kancalı Mızrak", m="copper", sub="spear", needs={"copper_ingot": 3, "wood": 2, "rope": 1},
                              hook=True, desc="Kancası vurduğu düşmanı kendine çeker."),
    "iron_flail": dict(name="Demir Zincirli Gürz", m="iron", sub="flail", needs={"iron_ingot": 4, "chain_link": 2, "wood": 1},
                       desc="Zincirli topuz; kalkanın arkasına da ulaşır."),
    "gold_dual_daggers": dict(name="Altın Çifte Hançer", m="gold", sub="dual_daggers", needs={"gold_ingot": 3, "leather": 1},
                              desc="Her vuruşta iki darbe."),
    "amethyst_scythe": dict(name="Ametist Tırpan", m="amethyst", sub="scythe", needs={"amethyst": 4, "wood": 2}, mana_hit=3,
                            desc="Geniş savurur; her isabet 3 mana kazandırır."),
    "diamond_war_axe": dict(name="Elmas Savaş Baltası", m="diamond", sub="war_axe", needs={"diamond": 4, "wood": 2},
                            desc="Çift ağızlı ağır balta; savunmayı kırar."),
    "emerald_bow": dict(name="Zümrüt Yay", m="emerald", sub="bow", needs={"emerald": 3, "wood": 2, "rope": 1},
                        proc=("poison", 0.25), desc="Okları ara sıra zehirler."),
    "star_heavy_sword": dict(name="Yıldız Ağır Kılıç", m="star", sub="heavy_sword", needs={"starstone": 5, "wood": 1},
                             desc="En ağır kılıç; geniş yaylı güçlü vuruş."),
}
RETIRED_MELEE = ("sword", "war_axe", "dagger", "spear", "hammer", "heavy_sword", "dual_daggers", "hand_axe", "two_hand_axe",
                 "long_spear", "light_hammer")
RETIRED_SETS = ("bronze", "steel", "crystal", "silver", "ruby", "sapphire", "obsidian", "starstone")
PIECE_IDS = ("helmet", "chest", "gloves", "pants", "boots")

# --------------------------------------------------------------------- eski kayıt çevirisi: eşya -> (yeni, pay, payda)
SWAP = {
    "tin_ore": ("silver_ore", 1, 1), "tin_ingot": ("silver_ingot", 1, 1), "bronze_ingot": ("silver_ingot", 1, 1),
    "heat_crystal": ("coal", 3, 1), "water_crystal": ("sapphire", 1, 2), "spark_crystal": ("uranium", 1, 1),
    "toxic_crystal": ("uranium", 1, 1), "obsidian_arrow": ("amethyst_arrow", 1, 1),
    "water_lily": ("lotus_flower", 1, 1),
}
KIND_SWAP = {"ore_tin_ore": "ore_copper_ore", "ore_obsidian": "obsidian_rock", "living_heat": "ore_coal",
             "living_water": "ore_sapphire", "living_energy": "ore_uranium", "toxic_ore": "ore_uranium"}
RECIPE_SWAP = {"smelt_tin_ingot": None, "alloy_bronze": None, "cooling_water_crystal": "cooling_sapphire",
               "poison_arrow_crystal": "poison_arrow_uranium"}
# tarifte kalkan malzemenin yerine geçen
NEED_SWAP = {"tin_ore": "silver_ore", "tin_ingot": "silver_ingot", "bronze_ingot": "silver_ingot"}
RUBY_RECIPES = ("w24_ember_knives", "ac24_ember_ring", "v1036_heatstone_charm", "w_volcanic_maul", "w24_volcano_heart", "ember_grill")
STONE_USES = ("polish_obsidian",)           # obsidyenin yapı taşı işleri


def _piece(m, pk):
    d = METALS[m]
    nm, st, needs = PIECES[pk]
    iid = "%s_%s" % (m, pk)
    name = "%s %s" % (d["name"], nm)
    needs = {d["mat"] if k == "m" else k: v for k, v in needs.items()}
    i = ORDER.index(m)
    base = {"name": name, "stack": 1, "durability": d["dur"], "material": m, "upgrade": 2 + i // 2, "repair": {d["mat"]: 1},
            "rarity": d["rar"], "value": 14 + 18 * i, "metal43": True}
    if pk in ("sword", "hammer", "halberd"):
        from ..v110.arms import WEAPON_EXTRA
        w = HALBERD if pk == "halberd" else EQ.WEAPON_TYPES[pk]
        base.update({"cat": "weapon", "sub": pk, "hold": True, "damage": round(d["dmg"] * w["mult"], 1), "cd": w["cd"],
                     "reach": w["reach"], "crit": w["crit"], "dtype": w["dtype"], "desc": w["desc"], "req": d["req"], "tool": None})
        base.update({k: v for k, v in (HALBERD if pk == "halberd" else WEAPON_EXTRA[pk]).items()
                     if k in ("weight", "crit_mult", "combo", "special", "power", "class", "pen", "sunder", "hits")})
    elif pk in PIECE_IDS:
        from ..v110.arms import ARMOR_CLASSES
        c, pc = ARMOR_CLASSES[d["cls"]], EQ.ARMOR_PIECES[pk]
        props = {k: round(v * pc["share"] / 2 + v / 2, 3) for k, v in d["per"].items()}
        for k, v in c["per"].items():
            props[k] = round(props.get(k, 0) + v, 3)
        base.update({"cat": "armor", "sub": pk, "slot": pc["slot"], "defense": round(pc["def"] * d["df"], 1), "props": props,
                     "aclass": d["cls"], "set_key": m, "weight": c["weight"], "sockets": c.get("sockets", 0), "req": d["req"],
                     "desc": "%s · %s" % (c["name"], c["desc"])})
    elif pk == "shield":
        base.update({"cat": "armor", "sub": "shield", "slot": "offhand", "block": d["block"], "guard": d["guard"],
                     "defense": round(d["block"] * 4, 1), "weight": 4 + i // 2, "fx": d["fx"], "props": {}, "sockets": 0,
                     "req": d["req"], "upgrade": 3,
                     "desc": "Takılıyken saldırıları kendiliğinden engeller (%%%d)." % int(d["block"] * 100)})
    else:
        base.update({"cat": "tool", "hold": True, "damage": 2 + i, "value": 12 + 14 * i})
        if pk in ("pickaxe", "axe"):
            base.update({"tool": pk, "power": d["pw"]})
            if pk == "pickaxe":
                base["mine_tier"] = d["tier"]
            base["desc"] = "Daha hızlı %s." % ("kazar" if pk == "pickaxe" else "keser")
        else:
            base.update({"base": pk, "use": "dig" if pk == "shovel" else "farm", "tpow": 1 + i // 2, "yield": i // 2,
                         "desc": {"shovel": "Toprağı, kumu ve kazı alanını daha hızlı kazar.",
                                  "hoe": "Toprağı tarla yapar; daha az yorar.",
                                  "sickle": "Olgun ürünü biçer, %d fazla ürün verir." % (1 + i // 2)}[pk]})
    EQ._reg_item(iid, base)
    _recipe("m43_" + iid, iid, needs, st, 4.0 + i)


def _recipe(rid, out, needs, st, t=3.0, n=1, **kw):
    if rid in RECIPE_BY_ID:
        _drop(rid)
    EQ._reg_recipe(rid, out, needs, st, t, n=n)
    RECIPE_BY_ID[rid].update(kw)


def _drop(rid):
    r = RECIPE_BY_ID.pop(rid, None)
    if r is not None:
        RECIPES.remove(r)


def _special(iid, s):
    from ..v110.arms import WEAPON_EXTRA, NEW_MELEE
    from ..v1040.gear24_reg import TYPES
    d = METALS[s["m"]]
    sub = s["sub"]
    w = dict(FLAIL if sub == "flail" else TYPES["scythe"] if sub == "scythe" else EQ.WEAPON_TYPES.get(sub) or NEW_MELEE[sub])
    w.update({k: v for k, v in WEAPON_EXTRA.get(sub, {}).items() if k not in ("name", "desc")})
    i = ORDER.index(s["m"])
    data = {"name": s["name"], "cat": "weapon", "sub": sub, "hold": True, "damage": round(d["dmg"] * w["mult"] * 1.05, 1),
            "cd": w["cd"], "reach": w.get("reach", 0), "crit": w["crit"], "dtype": w["dtype"], "durability": int(d["dur"] * 1.15),
            "material": s["m"], "upgrade": 3 + i // 3, "repair": {d["mat"]: 1}, "rarity": min(3, d["rar"] + 1),
            "value": 40 + 30 * i, "desc": s["desc"], "req": d["req"], "tool": "axe" if sub == "war_axe" else None, "metal43": True}
    for k in ("weight", "crit_mult", "combo", "special", "power", "class", "pen", "sunder", "hits", "arc", "charge"):
        if k in w:
            data[k] = w[k]
    if sub == "bow":
        data.update({"range": 330, "ammo": "arrow", "ranged": True, "stamina_cost": 0})
    if sub == "war_axe":
        data["power_tool"] = 4
    for k in ("proc", "hook", "mana_hit"):
        if k in s:
            data[k] = s[k]
    EQ._reg_item(iid, data)
    for r in [q["id"] for q in RECIPES if q["out"] == iid]:
        _drop(r)
    _recipe("m43_" + iid, iid, s["needs"], "weapon_bench", 7.0 + i)


def _retire():
    """Kalkan ekipman: eşya eski kayıtlar için durur; tarif, dükkân ve listeler görmez."""
    from ..v1040 import gear24_reg as G24
    ids = set(G24.ARMOR)
    for mat in ("bronze", "steel", "silver", "crystal", "star"):
        ids |= {"%s_%s" % (mat, t) for t in RETIRED_MELEE}
    for s in RETIRED_SETS:
        ids |= {"%s_%s" % (s, p) for p in PIECE_IDS}
        ids.add(s + "_shield")
    ids |= {"bronze_pickaxe", "bronze_axe", "steel_pickaxe", "steel_axe"}
    keep = {"%s_%s" % (m, p) for m in METALS for p in PIECES} | set(SPECIAL)
    ids = {i for i in ids if i in ITEMS and i not in keep}
    for i in ids:
        ITEMS[i]["retired"] = ITEMS[i]["hidden"] = True
    for r in [q["id"] for q in RECIPES if q["out"] in ids]:
        _drop(r)
    ITEMS["steel_pickaxe"]["mine_tier"] = 5              # eskiden her cevheri kırıyordu, eski kayıtta öyle kalır
    ITEMS["bronze_pickaxe"]["mine_tier"] = 3
    return ids


def _ores():
    from .. import ores as O
    from ..nature import NATURE
    from .. import world as W
    O.ORES.pop("tin_ore", None)
    O.ORES.pop("obsidian", None)
    O.ORES["crystal_ore"].update({"name": "Efsun Cevheri", "rarity": "Nadir", "hp": 18, "drop": (1, 2)})
    O.ORES["uranium"] = {"name": "Uranyum", "rarity": "Efsanevi", "hp": 30, "drop": (1, 2), "regrow": None, "depths": {},
                         "surface": {"volcanic": 1.3, "rocky_mountains": 1.3}}
    for d in (O.ORE_TIER, O.ORE_KIND):
        d.pop("tin_ore", None)
        d.pop("obsidian", None)
    O.ORE_TIER.update({"coal": 1, "copper_ore": 1, "iron_ore": 2, "silver_ore": 2, "gold_ore": 3, "amethyst": 3, "crystal_ore": 3,
                       "diamond": 4, "ruby": 4, "sapphire": 4, "emerald": 5, "starstone": 5, "uranium": 5})
    O.TIER_NAMES.clear()
    O.TIER_NAMES.update({1: "Basit Kazma", 2: "Bakır Kazma", 3: "Demir Kazma", 4: "Altın Kazma", 5: "Elmas Kazma"})
    for oid, t in O.ORE_TIER.items():
        O.ORES[oid]["tier"] = t
    O.ORE_KIND["uranium"] = "ore_uranium"
    O.KIND_ORE.clear()
    O.KIND_ORE.update({v: k for k, v in O.ORE_KIND.items()})
    for k in ("ore_tin_ore", "ore_obsidian"):
        NATURE.pop(k, None)
    src = NATURE["ore_ruby"]
    NATURE["ore_uranium"] = dict(src, name="Uranyum Cevheri", hp=30, drops={"uranium": 1}, light=52.0)
    W.OBJ_SPECS["ore_uranium"] = dict(W.OBJ_SPECS.get("ore_ruby", {"block": True}), hp=30)
    W.GLOW_KINDS.add("ore_uranium")


LAYERS = {
    1: {"coal": 5.0, "copper_ore": 6.0},
    2: {"iron_ore": 5.0, "silver_ore": 3.0, "coal": 1.5},
    3: {"gold_ore": 3.0, "amethyst": 2.6, "crystal_ore": 2.2},
    4: {"diamond": 2.0, "ruby": 1.6, "sapphire": 1.6},
    5: {"emerald": 2.4, "starstone": 0.9, "uranium": 0.9},
}
# aynı kattaki paylar: elmas ve zümrüt biraz sıklaşır; en nadir yıldız taşı ve uranyum
RARE_MULT = {"diamond": 0.4, "emerald": 0.4, "ruby": 0.3, "sapphire": 0.3, "starstone": 0.18, "uranium": 0.2}


def register():
    if ITEMS.get("uranium"):
        return
    from ..v110 import arms as A
    from ..v1039 import mines as MN
    # --- yeni ham madde ve adlar
    EQ._reg_item("uranium", {"name": "Uranyum", "cat": "resource", "stack": 30, "material": True, "ore": True, "rarity": 2,
                             "value": 26, "desc": "Yeşil parlayan enerji madeni. Pil, elektrikli çit ve zehirli tuzaklarda; "
                                                  "Işınlanma İstasyonu'nu da doldurur."})
    for i, n, d in (("crystal_ore", "Efsun Cevheri", "Efsun Taşı bunun arıtılmasıyla çıkar."),
                    ("refined_crystal", "Efsun Taşı", "Büyü Masası'nda zırha ve alete büyü basar; asalarda da kullanılır."),
                    ("crystal_shard", "Efsun Parçası", None), ("crystal_alloy", "Efsun Alaşımı", None)):
        ITEMS[i]["name"] = n
        if d:
            ITEMS[i]["desc"] = d
    for i, n in (("shovel", "Basit Kürek"), ("hoe", "Basit Çapa"), ("sickle", "Basit Orak")):
        ITEMS[i]["name"] = n
        ITEMS[i]["base"] = i
    ITEMS["obsidian"]["desc"] = "Sert volkan camı. Taş Kesme Tezgâhı'nda yapı taşı olur."
    ITEMS["copper_ingot"]["desc"] = "Eritilmiş bakır. İlk metal alet, silah ve zırhlar."
    ITEMS["silver_ingot"]["desc"] = "Gümüş alaşımı, lehim, konserve kutusu ve takılar için."
    # --- malzeme tablosu
    for m, d in METALS.items():
        EQ.MATERIALS[m] = {"name": d["name"], "dmg": d["dmg"], "def": d["df"], "dur": d["dur"], "ingot": d["mat"],
                           "tier": ORDER.index(m), "station_fix": "anvil", "rarity": d["rar"]}
    EQ.MATERIALS["bronze"]["ingot"] = "silver_ingot"
    A.SPECIALS.setdefault("cleave", {})
    _ores()
    MN.LAYERS.clear()
    MN.LAYERS.update(LAYERS)
    # --- tarif düzeltmeleri
    gone = _retire()
    for rid, new in RECIPE_SWAP.items():
        _drop(rid)
    for r in RECIPES:
        n = r["needs"]
        for a, b in NEED_SWAP.items():
            if a in n:
                n[b] = n.get(b, 0) + n.pop(a)
        if r["id"] in STONE_USES or r["out"] in ("obsidian", "polished_obsidian") or r["station"] == "stonecutter" or \
                str(r["id"]).startswith("v1039_") or "wall" in r["out"] or "floor" in r["out"] or "roof" in r["out"] or \
                "fence" in r["out"]:
            continue
        to = "ruby" if r["id"] in RUBY_RECIPES else "amethyst"
        for a, half in (("obsidian", 2), ("polished_obsidian", 1)):
            if a in n:
                q = n.pop(a)
                n[to] = n.get(to, 0) + max(1, (q + half - 1) // half)
    _drop("arrows_flint")
    ITEMS["obsidian_dagger"]["name"] = "Ametist Hançer"
    ITEMS["obsidian_dagger"].update({"repair": {"amethyst": 1}, "material": "amethyst"})
    ITEMS["obsidian_fans"]["name"] = "Ametist Bıçaklar"
    a = dict(ITEMS.pop("obsidian_arrow"), name="Ametist Ok", desc="Keskin ametist uç: kanatır.")
    ITEMS["amethyst_arrow"] = a
    A.AMMO["amethyst_arrow"] = dict(A.AMMO.pop("obsidian_arrow"), name="Ametist Ok")
    A.AMMO_FAMILIES["arrow"] = ["amethyst_arrow" if x == "obsidian_arrow" else x for x in A.AMMO_FAMILIES["arrow"]]
    _drop("am_obsidian_arrow")
    _recipe("am_amethyst_arrow", "amethyst_arrow", {"wood": 1, "amethyst": 1, "fiber": 1}, "weapon_bench", 2.5, n=8)
    _recipe("cooling_sapphire", "cooling_potion", {"sapphire": 1, "wooden_bowl": 1}, "alchemy", 4.0)
    _recipe("poison_arrow_uranium", "poison_arrow", {"uranium": 1, "wood": 1, "stone": 1}, "weapon_bench", 2.5, n=8)
    # --- 98 parça ve özel silahlar
    for m in METALS:
        for pk in PIECES:
            for r in [q["id"] for q in RECIPES if q["out"] == "%s_%s" % (m, pk)]:
                _drop(r)
            _piece(m, pk)
    for iid, s in SPECIAL.items():
        _special(iid, s)
    _extra_guns()
    for k in ("tin_ore", "tin_ingot", "bronze_ingot"):
        ITEMS.pop(k, None)
    for r in ("palm_raft", "jungle_canoe"):              # aynı malzemeli çift tarifler
        _drop(r)
    from ..nature import NATURE                          # iki ayrı kayıt olan Nilüfer Çiçeği tek eşya
    for sp in NATURE.values():
        for key in ("drops", "bonus"):
            if "water_lily" in (sp.get(key) or {}):
                sp[key] = {("lotus_flower" if k == "water_lily" else k): v for k, v in sp[key].items()}
    for r in RECIPES:
        if "water_lily" in r["needs"]:
            r["needs"]["lotus_flower"] = r["needs"].get("lotus_flower", 0) + r["needs"].pop("water_lily")
    ITEMS.pop("water_lily", None)
    _rewire()
    for sid in ("ice_set", "crystal_set", "fire_set"):
        A.SET_BONUSES[sid]["old43"] = True
    A.SET_BONUSES["nature_set"].update(name="Tam Zümrüt Seti")
    A.SET_BONUSES["star_set43"] = {"name": "Tam Yıldız Seti", "kind": "items", "match": ("star",), "tiers": {
        3: {"spell_power": 0.06}, 5: {"spell_power": 0.12, "res_phys": 0.06}}, "desc": "Büyü gücü ve dayanıklılık."}
    return gone


def _rewire():
    """Kalkan malzemeyi anan tablolar (tamir, rün, bitki, diyar ekipmanı) yeni malzemeye bağlanır."""
    from ..v110 import runes as R
    from .. import v1036 as V36
    from ..v1040 import gear24 as G24
    sw = dict(NEED_SWAP, water_lily="lotus_flower")

    def fix(o):
        if isinstance(o, dict):
            for k in list(o):
                if k in sw:
                    o[sw[k]] = o.get(sw[k], 0) + o.pop(k)
                else:
                    fix(o[k])
        elif isinstance(o, (list, tuple)):
            for q in o:
                fix(q)
    for i in ITEMS.values():
        if i.get("repair"):
            i["repair"] = dict(i["repair"])
            fix(i["repair"])
        if "water_lily" in (i.get("group") or ()):
            i["group"] = type(i["group"])(x for x in i["group"] if x != "water_lily")
    fix(R.RUNES)
    fix(G24.GEAR)
    fix(EQ.SHIELDS)
    pl = V36.PLANT_PRODUCTS
    pl["lily"] = ("lotus_flower",) + tuple(pl["lily"][1:])


def _extra_guns():
    """Saçma Tüfeği (gümüş) ve Alev Kırbacı (yakut)."""
    from ..v110 import arms as A
    EQ._reg_item("gunpowder", {"name": "Barut", "cat": "material", "stack": 50, "material": True, "value": 4, "sub": "processed",
                               "desc": "Saçma, havai fişek ve mayın yapımında kullanılır."})
    _recipe("m43_gunpowder", "gunpowder", {"coal": 3, "ash": 1}, "alchemy", 3.0, n=2)
    A.AMMO["shot"] = {"name": "Saçma", "fam": "shot"}
    A.AMMO_FAMILIES["shot"] = ["shot"]
    EQ._reg_item("shot", {"name": "Saçma", "cat": "ammo", "stack": 40, "sub": "ammo", "fam": "shot", "value": 2,
                          "desc": "Saçma Tüfeği'nin mühimmatı."})
    _recipe("m43_shot", "shot", {"silver_ingot": 1, "gunpowder": 1}, "weapon_bench", 2.5, n=10)
    EQ._reg_item("scattergun", {"name": "Saçma Tüfeği", "cat": "weapon", "sub": "scattergun", "hold": True, "damage": 5.5,
                                "cd": 1.5, "range": 170, "reach": 0, "crit": 0.06, "dtype": "pierce", "ammo": "shot", "ranged": True,
                                "fan43": 6, "weight": 5, "crit_mult": 1.7, "special": "volley", "class": "ranged", "durability": 240,
                                "material": "silver", "upgrade": 3, "repair": {"silver_ingot": 1}, "rarity": 2, "value": 160,
                                "req": 2, "stamina_cost": 0,
                                "desc": "Kısa menzilde 6 saçma birden atar."})
    _recipe("m43_scattergun", "scattergun", {"silver_ingot": 5, "gear": 1, "spring": 1, "wood": 2}, "weapon_bench", 9.0)
    EQ._reg_item("flame_whip", {"name": "Alev Kırbacı", "cat": "weapon", "sub": "whip", "hold": True, "damage": 11.0, "cd": 0.6,
                                "reach": 62, "crit": 0.08, "dtype": "slash", "weight": 2, "crit_mult": 1.8, "combo": (1.0, 1.1, 1.3),
                                "special": "whirl", "power": 1.6, "class": "light", "durability": 260, "material": "ruby",
                                "el": ("fire", 5), "proc": ("burn", 0.35), "upgrade": 3, "repair": {"ruby": 1}, "rarity": 2,
                                "value": 180, "req": 3, "tool": None, "desc": "Uzun erişimli kırbaç; vurduğunu yakar."})
    _recipe("m43_flame_whip", "flame_whip", {"ruby": 4, "leather": 3, "coal": 2}, "weapon_bench", 9.0)


# --------------------------------------------------------------------- eski kayıt
def _slot(s):
    new, a, b = SWAP[s[0]]
    n = max(1, (int(s[1]) * a) // b)
    return [new, n]


def migrate(d):
    """Kayıt ağacındaki eski eşya, nesne ve tarif adlarını yerinde çevirir."""
    if isinstance(d, dict):
        k = d.get("kind")
        if isinstance(k, str) and k in KIND_SWAP:
            d["kind"] = KIND_SWAP[k]
        for key in list(d):
            v = d[key]
            if isinstance(key, str) and key in SWAP and isinstance(v, (int, float)):
                new, a, b = SWAP[key]
                del d[key]
                d[new] = d.get(new, 0) + (max(1, int(v * a // b)) if isinstance(v, int) else v)
                continue
            if isinstance(v, str) and v in SWAP:
                d[key] = SWAP[v][0]
            else:
                migrate(v)
    elif isinstance(d, list):
        if len(d) >= 2 and isinstance(d[0], str) and d[0] in SWAP and isinstance(d[1], (int, float)) and not isinstance(d[1], bool):
            d[:] = _slot(d) + d[2:]
            return
        if len(d) == 2 and isinstance(d[0], str) and d[0] in RECIPE_SWAP and isinstance(d[1], (int, float)):
            d[0] = RECIPE_SWAP[d[0]] or "rope"
        for i, v in enumerate(d):
            if isinstance(v, str) and v in SWAP:
                d[i] = SWAP[v][0]
            else:
                migrate(v)
        _spill(d)


def _spill(lst):
    """Yığın sınırını aşan yuvanın artanı aynı listedeki boş yuvalara dağılır."""
    if None not in lst:
        return
    for s in list(lst):
        if isinstance(s, list) and len(s) == 2 and isinstance(s[0], str) and s[0] in ITEMS and isinstance(s[1], int):
            st = ITEMS[s[0]].get("stack", 1)
            while s[1] > st > 1 and None in lst:
                n = min(st, s[1] - st)
                lst[lst.index(None)] = [s[0], n]
                s[1] -= n


def install(Game):
    register()
    from . import oregen
    oregen.install(Game)
    _from = Game.__dict__["from_save"].__func__

    def from_save(cls, data):
        if isinstance(data, dict) and not data.get("m43"):
            migrate(data)
        return _from(cls, data)
    Game.from_save = classmethod(from_save)
    _to = Game._to_save

    def _to_save(self):
        d = _to(self)
        d["m43"] = 1
        return d
    Game._to_save = _to_save

    # Efsun Taşı dışındaki yakıt işi: Uranyum Işınlanma İstasyonu'nu doldurur
    from ..v1040 import teleport as TP
    TP.FUEL.pop("spark_crystal", None)
    TP.FUEL["uranium"] = 40
