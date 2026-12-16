"""Kullanıcının 400'lük eşya ikon sayfasını (assets/source/items_sheet400.png, 20x20) eşya kimliklerine aktarır.
Sayfa eşyaların alfabetik sırasına yakın dizilmiş; hücreler tek tek bakılarak eşleştirildi (MAP).
Sayfada karşılığı olmayan eşyalar eski ikonunu korur (MISSING listesi kullanıcıya bildirilir)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from cut_grid_sheet import clean
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "source", "items_sheet400.png")
OUT = os.path.join(ROOT, "assets", "source", "yeni_pack")          # "Yeni" doku paketi
CLASSIC = os.path.join(ROOT, "assets", "sprites")

MAP = {
    "acorn": 0, "alchemy": 1, "amethyst": 2, "amethyst_necklace": 3, "ancient_coin": 4, "antidote": 5,
    "anvil": 6, "aquarium": 7, "armor_bench": 8, "arrow": 9, "ash": 10, "axe": 11, "baked_potato": 12,
    "banana": 13, "bandage": 14, "beans": 15, "bear_trap": 16, "bed": 17, "bedroll": 18,
    "berry": 20, "berry_jam": 21, "blueberry": 22, "boat": 23, "boiled_water": 24, "bolt": 25,
    "bond_charm": 27, "bone_charm": 29, "bowl_milk": 30, "bowl_water": 31, "bread": 32,
    "bronze_axe": 33, "bronze_boots": 34, "bronze_brooch": 35, "bronze_chest": 36, "bronze_dagger": 37,
    "bronze_gloves": 38, "bronze_hammer": 40, "bronze_helmet": 41, "bronze_ingot": 80, "spear": 46, "bronze_pants": 42, "bronze_pickaxe": 43,
    "bronze_shield": 44, "bronze_spear": 45, "bronze_sword": 47, "bronze_war_axe": 48, "brush": 52,
    "burial_mask": 53, "cactus_flesh": 54, "camp_flag": 56, "camp_kit": 57, "campfire": 58, "carrot": 59,
    "chair": 60, "chest": 61, "clay": 63, "cloth": 64, "club": 65, "coal": 66, "coconut": 68, "coin": 69,
    "composite_bow": 70, "compost": 71, "cooked_fish": 72, "cooked_meat": 73, "cooking_pot": 75,
    "cooling_potion": 76, "copper_ingot": 77, "copper_ore": 78, "copper_ring": 81, "corn": 82, "cotton": 83,
    "crystal_alloy": 84, "crystal_boots": 85, "crystal_chest": 87, "crystal_dagger": 88, "crystal_gloves": 89,
    "crystal_hammer": 91, "crystal_helmet": 92, "crystal_ore": 93, "crystal_pants": 94, "crystal_shard": 95,
    "crystal_shield": 96, "crystal_spear": 97, "crystal_staff": 98, "crystal_sword": 99, "crystal_table": 101,
    "crystal_war_axe": 102, "cure_potion": 103, "desert_wrap": 104, "diamond": 105, "diamond_ring": 106,
    "display_case": 107, "display_shelf": 108, "egg": 109, "ember_grill": 110, "ember_pepper": 111,
    "ember_relic": 113, "ember_skewer": 114, "emerald": 116, "emerald_ring": 117, "explorer_amulet": 118,
    "explorer_jacket": 119, "farmer_sickle_old": 120, "feather": 123, "feeder": 124, "fiber": 125,
    "fine_rod": 126, "fish_bait": 127, "fish_carp": 129, "fish_catfish": 130, "fish_cod": 131,
    "fish_clownfish": 132, "fish_coelacanth": 133, "fish_crystal_fish": 134, "fish_ghost_koi": 135,
    "fish_golden_carp": 136, "fish_icefish": 137, "fish_mudfish": 138, "fish_perch": 139, "fish_pie": 143,
    "fish_pike": 145, "fish_piranha": 146, "fish_salmon": 147, "fish_sardine": 148, "fish_tilapia": 150,
    "fish_trout": 152, "fishing_rod": 154, "flour": 155, "flower": 156, "flower_pot": 158, "forest_pie": 160,
    "frozen_horn": 161, "furnace": 162, "gear": 163, "glow_mushroom": 164, "glow_relic": 165, "glowcap": 166,
    "glowcap_roast": 167, "gold_alloy": 168, "gold_ingot": 169, "gold_ore": 170, "golem_core": 171,
    "golem_hammer": 173, "grape": 174, "grilled_fish": 175, "healing_herb": 177, "health_potion": 180,
    "herbal_remedy": 182, "hide": 183, "hoe": 184, "inscribed_tablet": 185, "iron_ingot": 186, "iron_ore": 187,
    "ironskin_potion": 188, "jade_figurine": 189, "jewelry": 190, "lamp": 192, "leather": 193,
    "leather_bench": 194, "leather_boots": 195, "leather_chest": 196, "leather_gloves": 197,
    "leather_helmet": 198, "leather_pants": 199, "loom": 201, "manure": 202, "mech_door": 203,
    "mech_gear_old": 205, "mechanic": 206, "medicine": 207, "melon": 208, "meteor_fragment": 209,
    "minecart": 211, "miner_lamp_old": 212, "miner_lantern": 213, "moss": 214, "mushroom": 215,
    "mushroom_soup": 216, "obsidian_dagger": 217, "obsidian_mask": 218, "old_map": 220, "old_pottery": 221,
    "omelette": 223, "onion": 224, "oven": 225, "painting": 226, "pedestal": 227, "pet_bed": 228,
    "pickaxe": 229, "poison_herb": 230, "polished_obsidian": 231, "porridge": 232, "potato": 233,
    "pottery_shard": 234, "pressure_plate": 235, "pumpkin": 236, "pruning_shears": 237, "pumpkin_pie": 238,
    "purple_mushroom": 239, "raft": 240, "rail": 241, "raw_fish": 242, "raw_meat": 243, "recipe_scroll": 245,
    "refined_crystal": 246, "relic": 247, "rice": 248, "rice_beans": 249, "roasted_corn": 250, "rope": 251,
    "ruby": 252, "ruby_ring": 253, "rug": 254, "rusty_pick": 255, "saddle": 256, "sand": 258,
    "sapphire_ring": 259, "scarab_amulet": 260,
    "seed_beans": 261, "seed_blueberry": 262, "seed_carrot": 264, "seed_corn": 265, "seed_cotton": 266,
    "seed_ember_pepper": 267, "seed_glowcap": 268, "seed_grape": 269, "seed_herb": 271, "seed_melon": 272,
    "seed_onion": 276, "seed_potato": 278, "seed_pouch": 281, "seed_pumpkin": 282, "seed_rice": 283,
    "seed_strawberry": 284, "seed_tomato": 285, "seed_watermelon": 286, "seed_wheat": 287,
    "shelf": 289, "shovel": 290, "sickle": 291, "silver_bracelet": 292, "silver_dagger": 293,
    "silver_hammer": 294, "silver_ingot": 295, "silver_ore": 296, "silver_spear": 297, "silver_sword": 298,
    "silver_war_axe": 299, "snow_broth": 300, "spice_mix": 301, "spider_silk": 302, "spore_lantern": 303,
    "spring": 304, "stamina_tonic": 305, "star_boots": 306, "star_chest": 307, "star_charm": 308,
    "star_fragment_relic": 311, "spike_trap": 312, "star_dagger": 317, "star_spear": 319, "star_sword": 320,
    "star_gloves": 321, "star_helmet": 323, "star_staff": 324, "star_pants": 325,
    "steel_hammer": 314, "steel_ingot": 315, "steel_axe": 328, "steel_crossbow": 329, "steel_dagger": 330,
    "steel_gloves": 331, "steel_helmet": 332, "steel_pants": 334, "steel_pickaxe": 335, "steel_shield": 336,
    "steel_spear": 337, "steel_sword": 338, "steel_war_axe": 339, "stir_fry": 340, "stone": 341,
    "stone_brick": 342, "stone_idol": 343, "stonecutter": 344, "stove": 346, "straw_hat": 347,
    "strawberry": 349, "strength_potion": 350, "strong_antidote": 352, "swamp_stew": 353, "table": 354,
    "tent": 356, "tin_ingot": 357, "tin_ore": 358, "tomato": 359, "torch": 360, "toxic_mushroom": 361,
    "tropical_fruit": 363, "tropical_salad": 364, "vegetable_soup": 365, "venom_dagger": 366,
    "venom_gland": 367, "vision_potion": 368, "warmth_potion": 369, "water_trough": 370, "watering_can": 372,
    "watermelon": 373, "weapon_bench": 374, "wheat": 376, "winter_berry": 377, "wood": 379, "wood_bow": 380,
    "wood_door": 381, "wood_fence": 382, "wood_floor": 383, "wood_roof": 384, "wood_shield": 385,
    "wood_wall": 386, "wooden_bowl": 387, "wool": 388, "wool_scarf": 389, "wool_cape": 389, "workbench": 390,
    "worm_bait": 391, "wyrm_scale": 392, "wyrm_scale_chest": 393,
}
# HUD durum ikonları (sayfanın son satırı)
HUD = {"heart": 394, "food": 395, "energy": 396, "temp": 397, "water": 398, "coin": 399}


# zemine yakın tonlu ikonlar için daha sıkı eşik (ikonun kendi grisini korur)
TUNE = {3: dict(warm_min=8), 18: dict(warm_min=8), 25: dict(warm_min=8),
        130: dict(warm_min=6), 341: dict(warm_min=12), 342: dict(warm_min=12), 343: dict(warm_min=12),
        344: dict(warm_min=8), 358: dict(warm_min=12), 152: dict(warm_min=6), 154: dict(warm_min=10),
        162: dict(warm_min=10), 232: dict(warm_min=10), 127: dict(warm_min=-3, peel=6)}


def cell(im, i, n=20):
    W, H = im.size
    r, c = divmod(i, n)
    x0, x1 = round(c * W / n), round((c + 1) * W / n)
    y0, y1 = round(r * H / n), round((r + 1) * H / n)
    return clean(im.crop((x0 + 1, y0 + 1, x1 - 1, y1 - 1)), **TUNE.get(i, {}))


def main():
    im = Image.open(SRC).convert("RGB")
    cache = {}
    for item, i in MAP.items():
        if i not in cache:
            cache[i] = cell(im, i)
        cache[i].save(os.path.join(OUT, "icon_%s.png" % item))
    for name, i in HUD.items():
        cell(im, i).save(os.path.join(OUT, "ui_ic_stat_%s.png" % name))
    sys.path.insert(0, ROOT)
    from game.items import ITEMS
    import game.items_v040, game.items_v050  # noqa: F401
    missing = sorted(k for k in ITEMS if k not in MAP and not k.startswith("any_"))
    print("%d ikon yazıldı; sayfada karşılığı olmayan %d eşya: %s" % (len(MAP), len(missing), ", ".join(missing)))


if __name__ == "__main__":
    main()
