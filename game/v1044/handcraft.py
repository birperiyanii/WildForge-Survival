"""1.0.0.4.4 elle üretim (kullanıcı 2026-12-30: "belli başlı elle üretilen şeyler olmalı geriye kalanlar kendi istasyonuna sahip
zaten" ve "temel ihtiyaçlar elle üretilmeli oyunda gelişebilmek için"). Elle yalnız HAND kalır; öbürleri istasyonuna gider."""

HAND = ("rope", "axe", "pickaxe", "shovel", "club", "torch", "campfire", "workbench", "bandage")
FARM = "compost_bin"                                   # çiftçilik istasyonu: tohum, fidan, yem ve gübre
AT = {"compost": FARM, "pet_treat": FARM, "worm_bait": FARM, "fish_bait": FARM, "straw_hat": "loom"}


def station_for(out):
    from ..items import ITEMS
    d = ITEMS.get(out) or {}
    if out in AT:
        return AT[out]
    if d.get("sub") == "seed" or out.startswith(("seed_", "sap_", "sapling")):
        return FARM
    return "workbench"


def register(recipes=None):
    """Kolay Yolculuk'un tarif listesi bundan sonra kurulur; oyuncunun kendi modlarının elle tarifleri değişmez."""
    from ..recipes import RECIPES
    n = 0
    for r in (RECIPES if recipes is None else recipes):
        if r["out"] == "shovel":
            r["station"] = None
        elif not r.get("station") and r["out"] not in HAND:
            r["station"] = station_for(r["out"])
            n += 1
        if r["out"] == FARM:                           # erken oyunda da çiftçilik yapılabilsin: Marangoz (demir) beklenmez
            r["station"] = "workbench"
    return n
