"""v1.0.0 Biyoma göre odun türleri (kullanıcı onayıyla eklendi).

Her ağaç türü kendi odununu verir: Çam (karlı ormanlar, tundra), Palmiye (çöl vahası, sahiller), Tropik
(tropikal orman), Bataklık (bataklıklar), Akçaağaç (sonbahar ormanı), Huş (sarı huş). Meşe, kayın ve sıradan
ağaçlar "Odun" verir.

Uyumluluk: tariflerde, inşada, köy isteklerinde ve görevlerde istenen "Odun" yerine HERHANGİ bir odun türü
kullanılabilir (Odun bir grup malzemesidir: envanter sayımı ve harcama bütün türleri kapsar). Eski kayıtlardaki
Odun aynen kalır. Türlerin farkı: satış değeri ve birkaç özel tarif (çam meşalesi, palmiye salı, tropik kano)."""

from .items import ITEMS
from .recipes import RECIPES, RECIPE_BY_ID

WOODS = {
    "pine_wood": ("Çam Odunu", "Karlı ormanların reçineli odunu. Meşalesi uzun yanar.", 2, "#b08a58"),
    "palm_wood": ("Palmiye Odunu", "Hafif ve lifli; suda iyi yüzer (sal).", 2, "#c8a870"),
    "jungle_wood": ("Tropik Odun", "Sert ve dayanıklı tropikal odun (kano).", 3, "#7a4a2a"),
    "swamp_wood": ("Bataklık Odunu", "Neme dayanıklı koyu odun.", 2, "#5a5038"),
    "maple_wood": ("Akçaağaç Odunu", "Kırmızımsı, değerli bir odun.", 3, "#a05030"),
    "birch_wood": ("Huş Odunu", "Açık renkli, ince lifli odun.", 2, "#d8c8a0"),
}
TREE_WOOD = {"pine_snow": "pine_wood", "fir_snow": "pine_wood", "palm": "palm_wood", "jungle_tree": "jungle_wood",
             "swamp_tree": "swamp_wood", "maple_red": "maple_wood", "maple_orange": "maple_wood",
             "birch_yellow": "birch_wood"}
WOOD_GROUP = ["wood"] + list(WOODS)


def register():
    from .nature import NATURE
    for iid, (name, desc, price, _c) in WOODS.items():
        if iid not in ITEMS:
            ITEMS[iid] = {"name": name, "cat": "resource", "stack": 50, "material": True, "price": price,
                          "desc": desc + " Tariflerde Odun yerine kullanılabilir.", "wood": True}
    w = ITEMS["wood"]
    w["group"] = list(WOOD_GROUP)
    w.setdefault("desc", "")
    if "her odun türü" not in w["desc"]:
        w["desc"] += " Tariflerde her odun türü kullanılabilir."
    for kind, wid in TREE_WOOD.items():              # ağaç türü kendi odununu düşürür
        spec = NATURE.get(kind)
        if spec and "wood" in spec.get("drops", {}):
            d = dict(spec["drops"])
            d[wid] = d.pop("wood")
            spec["drops"] = d
    for rid, out, n, needs, st, t in (
            ("pine_torch", "torch", 5, {"pine_wood": 1, "fiber": 1}, None, 1.0),
            ("palm_raft", "raft", 1, {"palm_wood": 9, "rope": 3}, "workbench", 3.0),
            ("jungle_canoe", "boat", 1, {"jungle_wood": 18, "rope": 4, "iron_ingot": 1}, "workbench", 3.0)):
        if rid not in RECIPE_BY_ID and out in ITEMS:
            r = {"id": rid, "out": out, "n": n, "needs": needs, "station": st, "time": t}
            RECIPES.append(r)
            RECIPE_BY_ID[rid] = r


register()
