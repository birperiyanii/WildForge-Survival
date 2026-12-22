"""v1.0.0.3.7: v1.0.0.3.4 cihaz testinden bu sürüme ayrılan hatalar (veri tarafı).

1. Yapı varyantları: inşa parçaları (duvar, zemin, çatı, çit) odun türlerinin yanında Taş ve Tuğla malzemesiyle de
   yapılır (game/v1037/materials.py).
2. Düz odunun adı: sıradan "Odun" artık "Meşe Odunu"; kayın ağacı "Kayın Odunu", kuru ağaç "Kuru Odun" verir.
   Tariflerde istenen odun hâlâ her tür odunla karşılanır ("Odun (her tür)" olarak gösterilir).
4. Kaynağa uygun düşmeler: ağaçlar bitki lifi yerine yaprak, buz sütunu taş yerine buz, örümcek lif yerine ipek
   bırakır. Bitki toplama ürünleri v1.0.0.3.6'da (biyoma özgü bitki ürünleri) ele alınır.
7. Madenlerin ham halleri: değerli taş damarları işlenmemiş (ham) taş bırakır; Mücevher Tezgâhında kesilip
   parlatılarak bilinen taşa dönüşür. Metal cevherleri zaten ham (cevher) olarak düşer ve fırında eritilir.
"""

from ..items import ITEMS
from ..recipes import RECIPES, RECIPE_BY_ID
from .. import woods as _woods

PLAIN_WOOD_NAME = "Meşe Odunu"
WOOD_NEED_NAME = "Odun (her tür)"
NEW_WOODS = {
    "beech_wood": ("Kayın Odunu", "Kayın ağacının sert, açık renkli odunu.", 2, "#c09868"),
    "dry_wood": ("Kuru Odun", "Kurumuş ağaçtan; hafif ve çabuk tutuşur.", 1, "#8a7a62"),
}
NEW_TREE_WOOD = {"beech": "beech_wood", "dead_tree": "dry_wood", "dead_bush": "dry_wood"}

# 7. değerli taşların ham halleri: (ham kimlik, ad, kesilmiş taş)
RAW_GEMS = {
    "raw_diamond": ("Ham Elmas", "diamond"),
    "raw_emerald": ("Ham Zümrüt", "emerald"),
    "raw_ruby": ("Ham Yakut", "ruby"),
    "raw_sapphire": ("Ham Safir", "sapphire"),
    "raw_amethyst": ("Ham Ametist", "amethyst"),
    "raw_starstone": ("Ham Yıldız Taşı", "starstone"),
}
GEM_RAW = {cut: raw for raw, (_n, cut) in RAW_GEMS.items()}

# 4. kaynağa uygun düşmeler (nesne türü -> {eski eşya: yeni eşya ya da None (kaldır)})
DROP_FIX = {
    "oak": {"fiber": "leaves"}, "beech": {"fiber": "leaves"}, "maple_red": {"fiber": "leaves"},
    "maple_orange": {"fiber": "leaves"}, "birch_yellow": {"fiber": "leaves"}, "palm": {"fiber": "palm_leaf"},
    "pine_snow": {"fiber": "pine_cone"}, "fir_snow": {"fiber": "pine_cone"}, "swamp_tree": {"fiber": "leaves"},
    "jungle_tree": {"fiber": "leaves"}, "banana_tree": {"fiber": "palm_leaf"}, "giant_mushroom": {"fiber": "mushroom"},
    "ice_pillar": {"stone": "ice"}, "ice_crystal": {},
}
MOB_DROP_FIX = {"cave_spider": {"fiber": "spider_silk"}}
NEW_ITEMS = {
    "leaves": {"name": "Yaprak", "cat": "resource", "stack": 50, "material": True, "price": 1,
               "desc": "Ağaçtan dökülen yapraklar. Kompost yapılır, kuru yaprakla ateş tutuşur."},
    "palm_leaf": {"name": "Palmiye Yaprağı", "cat": "resource", "stack": 30, "material": True, "price": 1,
                  "desc": "Geniş, lifli yaprak. Çatı örtüsü ve hasır için kullanılır; ip yapılabilir."},
    "pine_cone": {"name": "Çam Kozalağı", "cat": "resource", "stack": 30, "material": True, "price": 1,
                  "desc": "Reçineli kozalak; ateşi uzun süre canlı tutar."},
    "ice": {"name": "Buz", "cat": "resource", "stack": 30, "material": True, "price": 1,
            "desc": "Donmuş su. Ateşte eritilince içilebilir suya dönüşür."},
    "brick": {"name": "Tuğla", "cat": "resource", "stack": 50, "material": True, "price": 2,
              "desc": "Fırında pişirilmiş kil. Tuğla duvar, zemin ve kiremit çatı yapımında kullanılır."},
}


def _reg_item(iid, spec):
    if iid not in ITEMS:
        ITEMS[iid] = dict(spec)


def _reg_recipe(rid, out, needs, station, time=2.0, n=1):
    if rid in RECIPE_BY_ID or out not in ITEMS:
        return
    r = {"id": rid, "out": out, "n": n, "needs": dict(needs), "station": station, "time": time}
    RECIPES.append(r)
    RECIPE_BY_ID[rid] = r


def register():
    from ..nature import NATURE
    # 2. odun adları
    w = ITEMS["wood"]
    w["name"] = PLAIN_WOOD_NAME
    w["need_name"] = WOOD_NEED_NAME
    w["desc"] = "Meşe ve sıradan ağaçların odunu. Tariflerde her odun türü kullanılabilir."
    for iid, (name, desc, price, col) in NEW_WOODS.items():
        _woods.WOODS.setdefault(iid, (name, desc, price, col))
        _reg_item(iid, {"name": name, "cat": "resource", "stack": 50, "material": True, "price": price,
                        "desc": desc + " Tariflerde Odun yerine kullanılabilir.", "wood": True})
        if iid not in _woods.WOOD_GROUP:
            _woods.WOOD_GROUP.append(iid)
    w["group"] = list(_woods.WOOD_GROUP)
    for kind, wid in NEW_TREE_WOOD.items():
        _woods.TREE_WOOD.setdefault(kind, wid)
        spec = NATURE.get(kind)
        if spec and "wood" in spec.get("drops", {}):
            d = dict(spec["drops"])
            d[wid] = d.pop("wood")
            spec["drops"] = d
    # 4. yeni eşyalar ve düşme düzeltmeleri
    for iid, spec in NEW_ITEMS.items():
        _reg_item(iid, spec)
    for kind, fix in DROP_FIX.items():
        spec = NATURE.get(kind)
        if not spec or not spec.get("drops"):
            continue
        d = dict(spec["drops"])
        for old, new in fix.items():
            if old in d:
                n = d.pop(old)
                if new:
                    d[new] = d.get(new, 0) + n
        spec["drops"] = d
    from .. import entities as _ent
    for kind, fix in MOB_DROP_FIX.items():
        sp = getattr(_ent, "SPECS", {}).get(kind)
        if sp and sp.get("drops"):
            d = dict(sp["drops"])
            for old, new in fix.items():
                if old in d and new in ITEMS:
                    d[new] = d.get(new, 0) + d.pop(old)
            sp["drops"] = d
    try:
        from .. import bosses as _b
        for b in getattr(_b, "BOSSES", {}).values():
            lt = b.get("loot")
            if isinstance(lt, dict) and "fiber" in lt and "spider_silk" in lt:
                lt["spider_silk"] += max(1, lt.pop("fiber") // 3)
    except Exception:
        pass
    # 7. ham değerli taşlar
    for raw, (name, cut) in RAW_GEMS.items():
        if cut not in ITEMS:
            continue
        _reg_item(raw, {"name": name, "cat": "resource", "stack": 20, "material": True,
                        "price": max(1, int(ITEMS[cut].get("price", 6) * 0.6)),
                        "desc": "İşlenmemiş %s. Mücevher Tezgâhında kesilip parlatılınca %s olur." % (
                            ITEMS[cut]["name"].lower(), ITEMS[cut]["name"])})
        _reg_recipe("cut_" + cut, cut, {raw: 1}, "jewelry", 3.0)
    # yaprak, kozalak, buz ve tuğla tarifleri
    _reg_recipe("compost_leaves", "compost", {"leaves": 6}, None, 1.5)
    _reg_recipe("rope_palm", "rope", {"palm_leaf": 2}, None, 1.0)
    _reg_recipe("pinecone_torch", "torch", {"pine_cone": 1, "wood": 1}, None, 1.0, n=3)
    # v1.0.0.3.6 tuğla tarifini (p36_brick) zaten ekledi; ikinci bir tuğla tarifi eklenmez
    if not any(r.get("out") == "brick" for r in RECIPES):
        _reg_recipe("brick", "brick", {"clay": 2, "coal": 1}, "furnace", 3.0, n=4)


def need_name(item_id):
    """Tarif gereksinimi olarak gösterilen ad (grup malzemelerinde 'her tür')."""
    it = ITEMS.get(item_id) or {}
    return it.get("need_name") or it.get("name", item_id)


def gem_drop(ore_id):
    """Damar kırılınca düşen eşya: değerli taşlarda ham hali."""
    return GEM_RAW.get(ore_id, ore_id)
