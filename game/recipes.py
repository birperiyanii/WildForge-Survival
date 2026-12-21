"""Merkezi üretim tarifleri.

Alanlar: id, out (ürün), n (miktar), needs (malzemeler), station (None = el ile,
"workbench" = çalışma tezgâhı yanında), time (sn). Yeni istasyonlar (ocak, örs,
dokuma tezgâhı...) STATIONS sözlüğüne eklenip tariflerde kullanılabilir."""

STATIONS = {
    None: {"name": "El ile"},
    "workbench": {"name": "Çalışma Tezgâhı", "object": "workbench", "range": 2.5},
}

RECIPES = [
    # El ile
    {"id": "rope", "out": "rope", "n": 1, "needs": {"fiber": 3}, "station": None, "time": 1.0},
    {"id": "axe", "out": "axe", "n": 1, "needs": {"wood": 3, "stone": 2, "fiber": 2}, "station": None, "time": 2.0},
    {"id": "pickaxe", "out": "pickaxe", "n": 1, "needs": {"wood": 3, "stone": 3, "fiber": 2}, "station": None, "time": 2.0},
    {"id": "club", "out": "club", "n": 1, "needs": {"wood": 4}, "station": None, "time": 1.5},
    {"id": "campfire", "out": "campfire", "n": 1, "needs": {"wood": 5, "stone": 4}, "station": None, "time": 2.0},
    {"id": "workbench", "out": "workbench", "n": 1, "needs": {"wood": 10, "stone": 2, "rope": 1}, "station": None, "time": 3.0},
    {"id": "wood_floor", "out": "wood_floor", "n": 2, "needs": {"wood": 2}, "station": None, "time": 1.0},
    # Çalışma tezgâhı
    {"id": "spear", "out": "spear", "n": 1, "needs": {"wood": 3, "stone": 1, "rope": 1}, "station": "workbench", "time": 2.5},
    {"id": "wood_wall", "out": "wood_wall", "n": 2, "needs": {"wood": 5}, "station": "workbench", "time": 1.5},
    {"id": "wood_door", "out": "wood_door", "n": 1, "needs": {"wood": 5, "rope": 1}, "station": "workbench", "time": 2.0},
    {"id": "chest", "out": "chest", "n": 1, "needs": {"wood": 8, "rope": 1}, "station": "workbench", "time": 3.0},
    {"id": "wood_roof", "out": "wood_roof", "n": 2, "needs": {"wood": 4, "fiber": 2}, "station": "workbench", "time": 1.5},
    {"id": "bed", "out": "bed", "n": 1, "needs": {"wood": 6, "fiber": 6, "rope": 1}, "station": "workbench", "time": 3.0},
    {"id": "table", "out": "table", "n": 1, "needs": {"wood": 6}, "station": "workbench", "time": 2.0},
    {"id": "chair", "out": "chair", "n": 1, "needs": {"wood": 4}, "station": "workbench", "time": 1.5},
    {"id": "shelf", "out": "shelf", "n": 1, "needs": {"wood": 5, "rope": 1}, "station": "workbench", "time": 2.0},
    {"id": "tnt", "out": "tnt", "n": 1, "needs": {"coal": 3, "fiber": 2, "stone": 1}, "station": "workbench", "time": 3.0},
    {"id": "lamp", "out": "lamp", "n": 1, "needs": {"wood": 3, "stone": 2, "fiber": 2}, "station": "workbench", "time": 2.0},
    {"id": "bandage", "out": "bandage", "n": 1, "needs": {"fiber": 4}, "station": None, "time": 1.5},
    {"id": "herbal_remedy", "out": "herbal_remedy", "n": 1, "needs": {"berry": 3, "mushroom": 1, "fiber": 1}, "station": None, "time": 2.0},
    {"id": "medicine", "out": "medicine", "n": 1, "needs": {"herbal_remedy": 1, "mushroom": 2, "rope": 1}, "station": "workbench", "time": 3.0},
    {"id": "antidote", "out": "antidote", "n": 1, "needs": {"berry": 4, "stone": 1, "fiber": 2}, "station": "workbench", "time": 2.5},
    {"id": "moss_bandage", "out": "bandage", "n": 1, "needs": {"moss": 2, "fiber": 1}, "station": None, "time": 1.5},
    {"id": "flower_remedy", "out": "herbal_remedy", "n": 1, "needs": {"flower": 3, "mushroom": 1}, "station": None, "time": 2.0},
    {"id": "herb_antidote", "out": "antidote", "n": 1, "needs": {"poison_herb": 1, "berry": 2}, "station": "workbench", "time": 2.5},
    {"id": "torch", "out": "torch", "n": 2, "needs": {"wood": 1, "fiber": 2}, "station": None, "time": 1.0},
    {"id": "coal_torch", "out": "torch", "n": 4, "needs": {"wood": 1, "coal": 1}, "station": None, "time": 1.0},
    {"id": "rail", "out": "rail", "n": 6, "needs": {"wood": 2, "stone": 2, "iron_ore": 1}, "station": "workbench", "time": 3.0},
    {"id": "minecart", "out": "minecart", "n": 1, "needs": {"wood": 8, "iron_ore": 3, "stone": 2}, "station": "workbench", "time": 6.0},
    {"id": "elevator", "out": "elevator", "n": 1, "needs": {"wood": 10, "iron_ore": 4, "stone": 6, "fiber": 4},
     "station": "workbench", "time": 8.0},
    {"id": "rail_stop", "out": "rail_stop", "n": 1, "needs": {"wood": 3, "stone": 2}, "station": "workbench", "time": 2.0},
    {"id": "miner_lantern", "out": "miner_lantern", "n": 1, "needs": {"coal": 3, "copper_ore": 2, "wood": 2},
     "station": "workbench", "time": 4.0, "hidden": True},
    {"id": "wooden_bowl", "out": "wooden_bowl", "n": 1, "needs": {"wood": 2}, "station": "workbench", "time": 1.5},
]

RECIPE_BY_ID = {r["id"]: r for r in RECIPES}
MAX_QUEUE = 20                        # v1.0.0.3.4: toplu üretim (eski: 5)
