"""v1.0.0.3.6 "Fantezi" görünümü: kullanıcının gönderdiği varlık paketlerinden (Raven Fantasy Icons, 16x16 Icon
Pack, Franuka RPG UI, Pixel UI pack 3, Snoblin Animated HUD, Cryos Mini Items, Fruits & Vegetables, Cozy UI
Sounds, Effect and FX Pixel, Spell effects) oyunun dosyalarını üretir:

  assets/packs/fantezi/icon_*.png   Fantezi doku paketi: oyundaki her eşyanın ikonu (eşlenmeyenler klasikten)
  assets/themes/fantezi/ui_*.png    Fantezi arayüz teması (çerçeve, düğme, yuva, pano, şerit)
  assets/themes/fantezi/hud_*.png   Fantezi HUD ikonları (kalp, damla, zırh ...)
  assets/sprites/hud_armor_*.png, hud_breath*.png   zırh barı ve nefes baloncukları (her temada)
  assets/sprites/icon_<yeni>.png    v1.0.0.3.6'da eklenen eşyaların klasik ikonları
  assets/sounds/ui_cozy_*.wav       Fantezi temasının arayüz sesleri
  docs/VARLIK_PAKETLERI.md          hangi paketten ne kullanıldı, oyunda karşılığı olmayanların tam listesi

Kaynak paketler depoya eklenmez (lisansları ham dosyaların yeniden dağıtımını yasaklar). Açılmış paketlerin
klasörü WF_ASSETS ile verilir: python tools/make_v1036_fantasy.py  (varsayılan /tmp/wfa)."""
import colorsys
import json
import os
import shutil
import sys
import wave

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
SRC = os.environ.get("WF_ASSETS", "/tmp/wfa")
SP = os.path.join(ROOT, "assets", "sprites")
PACK = os.path.join(ROOT, "assets", "packs", "fantezi")
THEME = os.path.join(ROOT, "assets", "themes", "fantezi")
SND = os.path.join(ROOT, "assets", "sounds")

RAVEN16 = os.path.join(SRC, "Raven_Fantasy_Icons", "Free - Raven Fantasy Icons", "Full Spritesheet", "16x16.png")
I16 = os.path.join(SRC, "16x16_Icon_Pack", "16x16 Icon Pack", "Individual Icons")
FRANUKA = os.path.join(SRC, "RPG_UI_pack_Demo_Franuka", "UI assets Demo (1x).png")
PIXUI3 = os.path.join(SRC, "Pixel_UI_pack_3", "All.png")
SNOBLIN = os.path.join(SRC, "Snoblin_Pixel-RPG_Animated_HUD", "HUD Containers")
COZY = os.path.join(SRC, "cozy-ui-sounds", "cozy-ui-sounds", "sfx")

_RAVEN = None
USED = {"raven": set(), "i16": set()}


def raven(r, c):
    global _RAVEN
    if _RAVEN is None:
        _RAVEN = Image.open(RAVEN16).convert("RGBA")
    USED["raven"].add((r, c))
    return _RAVEN.crop((c * 16, r * 16, c * 16 + 16, r * 16 + 16))


def i16(name):
    for d in os.listdir(I16):
        p = os.path.join(I16, d, name + ".png")
        if os.path.exists(p):
            USED["i16"].add(name)
            im = Image.open(p).convert("RGBA")
            return im if im.size == (16, 16) else im.resize((16, 16), Image.NEAREST)
    raise KeyError(name)


# ---------------------------------------------------------------- renk
MAT = {"copper": (0.92, 0.52, 0.30), "bronze": (0.82, 0.60, 0.32), "iron": (0.74, 0.76, 0.80),
       "steel": (0.80, 0.86, 0.95), "silver": (0.96, 0.97, 1.0), "gold": (1.0, 0.80, 0.25),
       "crystal": (0.55, 0.95, 1.0), "diamond": (0.70, 0.97, 1.0), "emerald": (0.40, 0.95, 0.50),
       "amethyst": (0.78, 0.50, 1.0), "obsidian": (0.48, 0.36, 0.64), "star": (1.0, 0.94, 0.60),
       "starstone": (0.86, 0.80, 1.0), "ruby": (1.0, 0.36, 0.42), "sapphire": (0.40, 0.58, 1.0),
       "jungle": (0.50, 0.82, 0.40), "nomad": (0.96, 0.84, 0.58), "polar": (0.88, 0.95, 1.0),
       "storm": (0.62, 0.70, 1.0), "tide": (0.40, 0.85, 0.90), "wyrm": (1.0, 0.50, 0.30),
       "fire": (1.0, 0.50, 0.25), "frost": (0.62, 0.86, 1.0), "ice": (0.62, 0.86, 1.0), "rune": (0.45, 0.95, 0.85),
       "desert": (0.96, 0.80, 0.48), "tin": (0.86, 0.86, 0.80), "stone": (0.70, 0.70, 0.66),
       "poison": (0.55, 0.95, 0.30), "thorn": (0.55, 0.80, 0.35), "storm_": (0.65, 0.75, 1.0),
       "light": (1.0, 0.95, 0.65), "dark": (0.55, 0.40, 0.70), "lightning": (1.0, 0.92, 0.35),
       "nature": (0.45, 0.90, 0.40), "water": (0.40, 0.70, 1.0), "mana": (0.55, 0.60, 1.0),
       "power": (1.0, 0.45, 0.35), "defense": (0.70, 0.80, 0.90), "durability": (0.85, 0.75, 0.55),
       "venom": (0.55, 0.95, 0.30), "pierce": (0.85, 0.85, 0.90), "heavy": (0.60, 0.60, 0.65),
       "leather": (0.78, 0.56, 0.34), "wood": (0.80, 0.60, 0.40)}


def tint(im, rgb, sat_max=0.30, keep_dark=0.22):
    """Gri/az doygun pikselleri (metal) malzeme rengine boyar; ahşap sap ve koyu kontur aynı kalır."""
    out = im.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            if s > sat_max or v < keep_dark:
                continue
            lum = (r * 0.3 + g * 0.59 + b * 0.11) / 255.0
            k = 0.35 + lum * 0.9
            px[x, y] = (min(255, int(rgb[0] * k * 255)), min(255, int(rgb[1] * k * 255)),
                        min(255, int(rgb[2] * k * 255)), a)
    return out


def hue(im, rgb, min_sat=0.25):
    """Renkli pikselleri (iksir sıvısı vb.) verilen renge çevirir."""
    th, ts, tv = colorsys.rgb_to_hsv(*rgb)
    out = im.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            if s < min_sat:
                continue
            r2, g2, b2 = colorsys.hsv_to_rgb(th, max(s, ts * 0.8), v)
            px[x, y] = (int(r2 * 255), int(g2 * 255), int(b2 * 255), a)
    return out


# ---------------------------------------------------------------- eşya -> ikon kuralları
WEAPON = {"dagger": (90, 3), "dual_daggers": (94, 7), "sword": (90, 7), "heavy_sword": (90, 15),
          "hand_axe": (91, 7), "war_axe": (91, 9), "two_hand_axe": (91, 10), "hammer": (92, 4),
          "light_hammer": (92, 3), "spear": (91, 4), "long_spear": (91, 13), "staff": (93, 4),
          "wand": (93, 1), "crossbow": (92, 8), "blade": (90, 15), "maul": (92, 4), "glaive": (90, 11),
          "scimitar": (94, 2), "machete": (94, 4), "trident": (92, 5), "fang": (90, 10)}
ARMOR = {"helmet": (119, 0), "chest": (120, 0), "boots": (121, 0), "gloves": (92, 15), "pants": (128, 0),
         "shield": (132, 2)}
CLOTH = {"helmet": (122, 5), "chest": (123, 5), "boots": (124, 5), "gloves": (92, 15), "pants": (128, 0),
         "shield": (132, 0)}
ELEM = ("fire", "frost", "ice", "poison", "thorn", "storm", "rune", "crystal", "obsidian", "pierce", "heavy")

DIRECT = {
    # aletler
    "axe": (91, 7), "bronze_axe": ("tint", (91, 7), "bronze"), "steel_axe": ("tint", (91, 7), "steel"),
    "pickaxe": (91, 0), "bronze_pickaxe": ("tint", (91, 0), "bronze"), "steel_pickaxe": ("tint", (91, 0), "steel"),
    "shovel": (91, 3), "hoe": (91, 2), "sickle": (90, 11), "fishing_rod": (21, 0), "fine_rod": (21, 2),
    "torch": (5, 0), "miner_lantern": (5, 4), "explorer_compass": "Compass", "club": (91, 11),
    "short_bow": (92, 10), "long_bow": (92, 11), "wood_bow": (92, 10), "composite_bow": (94, 10),
    "elemental_bow": (112, 12), "light_crossbow": (92, 8), "heavy_crossbow": (92, 9), "repeater": (92, 9),
    "steel_crossbow": ("tint", (92, 8), "steel"), "throwing_axe": (91, 6), "throwing_knife": (90, 3),
    "ember_fang": (112, 0), "frost_glaive": (112, 11), "prism_blade": (112, 7), "golem_hammer": ("tint", (92, 4), "stone"),
    "volcanic_maul": ("tint", (92, 4), "fire"), "venom_dagger": ("tint", (90, 3), "venom"),
    "silk_whisper": (112, 13), "swamp_trident": ("tint", (92, 5), "jungle"), "desert_scimitar": ("tint", (94, 2), "desert"),
    "jungle_machete": ("tint", (94, 4), "jungle"), "warden_staff": (93, 7), "rune_wand": (93, 6),
    "rune_blade": ("tint", (90, 15), "rune"), "rune_spear": ("tint", (91, 4), "rune"), "spear": (91, 4),
    "obsidian_dagger": ("tint", (90, 3), "obsidian"), "wood_shield": (132, 0), "stoneheart": ("tint", (132, 2), "stone"),
    "wyrm_scale_chest": ("tint", (120, 0), "wyrm"),
    # cephane
    "arrow": (134, 9), "bolt": (134, 10), "heavy_arrow": ("tint", (134, 9), "heavy"),
    # malzemeler
    "copper_ingot": ("tint", (9, 7), "copper"), "tin_ingot": ("tint", (9, 7), "tin"), "bronze_ingot": ("tint", (9, 7), "bronze"),
    "iron_ingot": (9, 7), "steel_ingot": ("tint", (9, 7), "steel"), "silver_ingot": (9, 3), "gold_ingot": (9, 5),
    "silver_alloy": (9, 4), "gold_alloy": (9, 6), "crystal_alloy": ("tint", (9, 4), "crystal"),
    "star_alloy": ("tint", (9, 4), "star"), "refined_crystal": (10, 13), "polished_obsidian": ("tint", (13, 6), "obsidian"),
    "stone_brick": "Brick", "rope": "Rope", "cloth": "Fabric_1", "leather": (12, 11), "hide": (12, 11),
    "spider_silk": "Spider_Web", "gear": "Gear", "spring": "Coil", "venom_gland": (23, 2), "wyrm_scale": "Monster_Scale",
    "golem_core": (10, 15), "blank_rune": (19, 10),
    "copper_ore": "Copper_Ore", "iron_ore": "Iron_Ore", "gold_ore": "Gold_Ore", "tin_ore": ("tint", (13, 0), "tin"),
    "silver_ore": ("tint", (13, 0), "silver"), "crystal_ore": ("tint", (13, 0), "crystal"), "coal": "Coal",
    "stone": (13, 1), "clay": (12, 1), "obsidian": ("tint", (13, 4), "obsidian"), "meteor_fragment": (12, 0),
    "starstone": (10, 10), "heatstone": (10, 3), "ice": (10, 13), "crystal_shard": (10, 13),
    "diamond": (10, 7), "emerald": (10, 1), "ruby": (10, 2), "sapphire": (10, 4), "amethyst": (10, 5),
    "feather": "Feather", "wool": "Wool_Cluster_1", "cotton": "Wool_Cluster_3", "flower": "Flower", "moss": (15, 1),
    "fiber": (15, 0), "reed": (15, 12), "poison_herb": (15, 4), "wood": "Wood_Log", "pine_wood": ("tint", (12, 8), "wood"),
    "ancient_coin": "Coin_Ancient", "coin": "Coin_1", "relic": "Statue_1", "fish_bait": (26, 0), "worm_bait": (21, 5),
    "spice_mix": (29, 3), "flour": (29, 13), "wheat": (35, 9), "seed_pouch": (26, 11), "sand": (26, 14),
    "ash": (13, 2), "heartwood": (12, 9), "golden_leaf": (15, 3),
    # yiyecek
    "strawberry": (27, 0), "tomato": (34, 9), "berry": (27, 3), "blueberry": (36, 7), "winter_berry": (36, 6),
    "carrot": (27, 8), "potato": (27, 9), "baked_potato": "Potato", "grape": (27, 10), "corn": (27, 15),
    "roasted_corn": (36, 3), "melon": (27, 12), "watermelon": (34, 4), "pumpkin": (27, 13), "onion": (27, 7),
    "ember_pepper": (27, 5), "banana": "Banana", "coconut": (34, 3), "tropical_fruit": (35, 0),
    "raw_meat": (30, 0), "cooked_meat": (30, 13), "raw_fish": (22, 8), "cooked_fish": (25, 13), "grilled_fish": (25, 13),
    "bread": (32, 0), "egg": "Egg", "omelette": (33, 2), "fish_pie": (33, 4), "forest_pie": (33, 4),
    "pumpkin_pie": (33, 4), "berry_jam": (33, 6), "mushroom": (15, 9), "glow_mushroom": (15, 8),
    "glowcap": (15, 8), "purple_mushroom": ("hue", (15, 9), (0.7, 0.4, 1.0)), "toxic_mushroom": (16, 0),
    "mushroom_soup": "Bowl_Of_Soup_2", "vegetable_soup": "Bowl_Of_Soup_1", "snow_broth": "Bowl_Of_Soup_3",
    "swamp_stew": "Bowl_Of_Soup_4", "porridge": (29, 9), "rice": (29, 13), "rice_beans": (29, 14),
    "beans": (35, 7), "stir_fry": (32, 14), "tropical_salad": (29, 1), "desert_wrap": (33, 9),
    "ember_skewer": (36, 0), "glowcap_roast": (36, 1), "acorn": (14, 13), "cactus_flesh": (34, 12),
    "healing_herb": "Herbs_Bundle", "pet_treat": (30, 9),
    "bowl_water": "Water_Bottle", "boiled_water": "Canteen_1", "bowl_milk": "Milk_1",
    # tedavi, iksir
    "bandage": "Bandage", "medicine": "Pill_Bottle", "herbal_remedy": "Herbs_Bundle", "antidote": "Antidote_Vial",
    # takılar
    "copper_ring": (115, 3), "ruby_ring": (115, 4), "sapphire_ring": (115, 6), "emerald_ring": ("hue", (115, 4), (0.3, 0.9, 0.4)),
    "diamond_ring": (115, 2), "amethyst_necklace": (115, 9), "explorer_amulet": (115, 7), "silver_bracelet": "Bracelet_1",
    "star_charm": (136, 7), "bone_charm": (14, 6), "wool_cape": "Cloak_Red_1", "desert_cloak": "Cloak_Yellow_1",
    "leather_belt": "Belt", "copper_brooch": (136, 10), "leather_satchel": "Backpack_1", "heatstone_charm": (136, 11),
    "life_heart_brooch": (41, 2), "satiety_belt": "Belt", "dew_necklace": (115, 10), "wind_cape": "Cloak_White_1",
    "mana_ring": (115, 5), "sea_breath_bracelet": (136, 0),
    # diğer
    "old_map": "Map", "ore_map": "Map", "recipe_scroll": "Scroll", "ancient_scroll": (6, 8), "burial_mask": "Mask_2",
    "obsidian_mask": "Mask_4", "stone_idol": "Statue_2", "scarab_amulet": "Necklace_3", "jade_figurine": "Statue_1",
    "inscribed_tablet": (19, 0), "old_pottery": (3, 5), "pottery_shard": (13, 2), "wooden_bowl": (3, 4),
    "straw_hat": (125, 0), "wool_scarf": "Cloak_Red_2", "explorer_jacket": (123, 5), "saddle": (7, 4),
    "rusty_pick": ("tint", (91, 0), "copper"), "miner_lamp_old": (5, 5), "frozen_horn": (14, 4),
    # bitki ürünleri ve büyü kitapları
    "poppy": (16, 6), "buttercup": ("hue", (16, 6), (1.0, 0.85, 0.2)), "cornflower": ("hue", (16, 6), (0.35, 0.5, 1.0)),
    "water_lily": ("hue", (16, 7), (1.0, 0.7, 0.85)), "alpine_aster": ("hue", (16, 6), (0.75, 0.55, 1.0)),
    "desert_bloom": ("hue", (16, 7), (1.0, 0.6, 0.3)), "ash_lily": ("hue", (16, 7), (1.0, 0.45, 0.15)),
    "autumn_crocus": ("hue", (16, 6), (0.7, 0.35, 0.9)), "hibiscus": (16, 7), "lotus_flower": ("hue", (16, 7), (1.0, 0.75, 0.9)),
    "edelweiss_flower": "Flower", "orchid": ("hue", (16, 7), (0.85, 0.4, 0.95)), "ember_petal": (16, 2),
    "sky_petal": ("hue", (16, 2), (0.5, 0.75, 1.0)), "fern_frond": (15, 1), "dry_leaves": (16, 3),
    "cave_root": (15, 12), "vine_strand": (15, 2), "swamp_root": (15, 13), "alpine_grass": (15, 0),
    "heat_leaf": ("hue", (15, 6), (0.85, 0.6, 0.2)), "broad_leaf": (15, 6), "lichen_tuft": (15, 7),
    "dry_twig": (15, 11), "shrub_twig": (15, 13), "swamp_leaf": (15, 6), "ash_stem": ("tint", (15, 11), "stone"),
    "spellbook_fire": (6, 0), "spellbook_dark": (6, 2), "spellbook_water": (6, 4), "spellbook_ice": (18, 3),
    "spellbook_nature": (6, 6), "spellbook_light": (18, 3), "spellbook_lightning": (18, 2), "spellbook_crystal": (18, 1),
    "chest": "Treasure_Chest_1", "anvil": (7, 12), "lamp": (5, 4), "campfire": (1, 6), "tent": (5, 12),
    # v1.0.0.3.6 paketlerden gelen yeni eşyalar (game/v1036_packs.py)
    "bone": "Bone", "fang": "Fang_1", "claw": "Claw_1", "monster_scale": "Monster_Scale", "slime_gel": "Slime",
    "glass": "Glass_Shard", "bamboo": "Bamboo_1", "iron_nails": "Iron_Nails", "chain_link": "Chain_Link",
    "thread": "Thread", "needle": "Needle", "brick": "Brick", "herbs_bundle": "Herbs_Bundle",
    "bone_meal": ("tint", (29, 13), "silver"),
    "apple": "Apple_1", "cherry": (27, 4), "lemon": ("fv", "Fruits", 1, 0), "honey": ("tint", (32, 9), "gold"), "cheese": "Cheese_1",
    "toast": "Toast", "croissant": "Croissant_1", "donut": "Donut", "cake": "Cake_1", "sushi": (25, 12),
    "herbal_tea": "Coffee_Cup_1", "rations": "Rations_Pack_1", "canteen": "Canteen_2", "full_canteen": "Canteen_1",
    "crab": (23, 3), "shrimp": (22, 2), "octopus": (23, 0), "cooked_crab": (23, 4), "grilled_shrimp": ("tint", (22, 2), "gold"),
    "grilled_octopus": (23, 1), "starfish": (23, 6), "seashell": (23, 8), "coral": (23, 11), "pearl": (23, 14),
    "fang_necklace": "Necklace_3", "pearl_necklace": "Necklace_1", "claw_gloves": "Gauntlets_2",
    "big_backpack": "Backpack_2", "telescope": "Telescope", "grappling_hook": "Grappling Hook",
    "pocket_watch": "Gold_Pocket_Watch", "gold_sack": "Gold_Sack_1", "slingshot": "Slingshot", "katana": "Katana",
    "scythe": "Scythe_1", "mace": "Mace_1", "hunting_knife": "Knife", "bone_arrow": "Arrow_2",
    "scale_shield": "Shield_3", "first_aid_kit": "First_Aid_Kit", "salve": "Ointment_Tube_1",
    "old_crown": "Crown", "golden_chalice": "Golden_Chalice", "hand_mirror": "Mirror_1",
    "old_hourglass": "Old_Hourglass", "royal_scepter": "Imperial_Scepter_1", "small_statue": "Statue_1",
    "old_letter": "Letter_1", "wanted_poster": "Wanted_Poster",
    "padlock": "Padlock_1", "chest_key": "Key_2",
}
POTION = {"health_potion": (1.0, 0.25, 0.25), "greater_health_potion": (1.0, 0.2, 0.3), "mana_potion": (0.3, 0.45, 1.0),
          "greater_mana_potion": (0.35, 0.35, 1.0), "mana_tonic": (0.45, 0.6, 1.0), "stamina_tonic": (1.0, 0.85, 0.2),
          "endurance_potion": (1.0, 0.7, 0.2), "strong_antidote": (0.35, 0.9, 0.3), "cure_potion": (0.4, 1.0, 0.6),
          "purifying_draught": (0.7, 1.0, 0.9), "warmth_potion": (1.0, 0.5, 0.2), "cooling_potion": (0.4, 0.85, 1.0),
          "ironskin_potion": (0.7, 0.72, 0.78), "strength_potion": (0.95, 0.3, 0.2), "vision_potion": (0.9, 0.9, 0.4),
          "speed_potion": (0.4, 1.0, 0.95), "guard_potion": (0.6, 0.7, 0.9), "arcane_elixir": (0.75, 0.4, 1.0),
          "fire_ward": (1.0, 0.45, 0.2), "frost_ward": (0.6, 0.85, 1.0), "storm_ward": (0.95, 0.9, 0.35),
          "shadow_ward": (0.5, 0.3, 0.6), "prismatic_ward": (1.0, 0.6, 0.9)}
SEEDS = ["seed_wheat", "seed_carrot", "seed_potato", "seed_tomato", "seed_corn", "seed_pumpkin", "seed_melon",
         "seed_watermelon", "seed_strawberry", "seed_blueberry", "seed_grape", "seed_onion", "seed_beans",
         "seed_rice", "seed_cotton", "seed_herb", "seed_ember_pepper", "seed_glowcap"]
SEED_CELLS = [(26, c) for c in range(16)] + [(28, 0), (28, 2)]
FISH_CELLS = [(21, 9), (21, 10), (21, 11), (21, 12), (21, 13), (21, 14), (21, 15), (22, 8), (22, 9), (22, 10),
              (22, 11), (22, 12), (22, 13), (22, 14), (22, 15), (22, 0), (22, 1), (21, 8)]
SCROLL_EL = {"fire": "fire", "flame": "fire", "ice": "ice", "frost": "ice", "freezing": "ice", "lightning": "lightning",
             "electric": "lightning", "charged": "lightning", "chain": "lightning", "light": "light", "dark": "dark",
             "shadow": "dark", "energy": "mana", "crystal": "crystal", "nature": "nature", "plant": "nature",
             "root": "nature", "natural": "nature", "healing": "water", "water": "water", "pressure": "water",
             "purification": "light"}


SCHOOL_COL = {"fire": (1.0, 0.45, 0.25), "ice": (0.62, 0.86, 1.0), "lightning": (1.0, 0.92, 0.35),
              "water": (0.35, 0.62, 1.0), "nature": (0.45, 0.92, 0.40), "light": (1.0, 0.97, 0.78),
              "dark": (0.62, 0.40, 0.85), "crystal": (0.55, 0.95, 1.0)}


def icon_for(iid, info):
    """(PIL ikon, kaynak açıklaması) ya da None (klasik ikon kalır)."""
    spec = DIRECT.get(iid)
    if spec is None:
        cat = info.get("cat")
        parts = iid.split("_")
        if cat == "potion" and iid in POTION:
            base = raven(17, 14 if iid.startswith("greater") else 7)
            return hue(base, POTION[iid]), "raven iksir"
        if iid in SEEDS:
            return raven(*SEED_CELLS[SEEDS.index(iid)]), "raven tohum"
        if iid.startswith("fish_"):
            from game.fishing import FISH
            keys = sorted(FISH)
            k = iid[5:]
            if k in keys:
                return raven(*FISH_CELLS[keys.index(k) % len(FISH_CELLS)]), "raven balık"
        if (iid.startswith("staff_") and iid != "staff_bench") or iid.startswith("master_staff_"):
            sc = info.get("school", "fire")
            col = SCHOOL_COL.get(sc, (1, 1, 1))
            if iid.startswith("master_"):
                return tint(raven(93, 8), col, sat_max=0.9), "raven usta asa"
            return tint(raven(93, 7), col, sat_max=0.6), "raven asa"
        if iid.startswith("grimoire_"):
            el = iid[9:]
            cell = {"fire": (6, 0), "dark": (6, 2), "water": (6, 4), "ice": (6, 4), "nature": (6, 6),
                    "light": (18, 3), "lightning": (18, 2), "crystal": (18, 1)}.get(el, (6, 0))
            return raven(*cell), "raven kitap"
        if iid.startswith("scroll_"):
            el = next((SCROLL_EL[p] for p in parts[1:] if p in SCROLL_EL), "light")
            return tint(raven(18, 12), MAT.get(el, (1, 1, 1)), sat_max=0.6), "raven parşömen"
        if iid.startswith("rune_") and parts[-1] in ("1", "2", "3"):
            el = parts[1]
            cell = {"1": (19, 11), "2": (19, 13), "3": (20, 5)}[parts[-1]]
            return tint(raven(*cell), MAT.get(el, (1, 1, 1)), sat_max=0.2), "raven rün"
        if cat == "ammo":
            el = next((p for p in parts if p in MAT), None)
            base = raven(134, 10) if "bolt" in iid else raven(134, 9)
            return (tint(base, MAT[el], sat_max=0.7) if el else base), "raven ok"
        if cat == "armor" and parts[-1] in ARMOR:
            mat = "_".join(parts[:-1])
            tbl = CLOTH if mat in ("leather", "jungle", "nomad", "polar", "tide") else ARMOR
            base = raven(*tbl[parts[-1]])
            col = MAT.get(mat) or MAT.get(parts[0])
            return (tint(base, col, sat_max=0.45 if tbl is ARMOR else 0.9) if col else base), "raven zırh"
        if cat == "weapon":
            for n in (3, 2, 1):
                kind = "_".join(parts[-n:])
                if kind in WEAPON and len(parts) > n:
                    mat = "_".join(parts[:-n])
                    col = MAT.get(mat)
                    base = raven(*WEAPON[kind])
                    return (tint(base, col) if col else base), "raven silah"
        if iid.endswith("_wood") and iid != "wood":
            col = {"birch": (0.95, 0.9, 0.8), "jungle": (0.6, 0.5, 0.3), "maple": (0.9, 0.5, 0.35),
                   "palm": (0.85, 0.7, 0.45), "pine": (0.7, 0.5, 0.3), "swamp": (0.5, 0.5, 0.35)}.get(iid[:-5])
            return (tint(raven(12, 8), col, sat_max=1.0) if col else raven(12, 8)), "raven kütük"
        return None
    if isinstance(spec, str):
        return i16(spec), "16x16 " + spec
    if spec[0] == "fv":
        im = Image.open(os.path.join(SRC, "FruitsVegetables", "Fruits&Vegetables", spec[1] + ".png")).convert("RGBA")
        USED.setdefault("fv", set()).add((spec[1], spec[2], spec[3]))
        return im.crop((spec[3] * 16, spec[2] * 16, spec[3] * 16 + 16, spec[2] * 16 + 16)), "meyve-sebze"
    if spec[0] == "tint":
        return tint(raven(*spec[1]), MAT[spec[2]]), "raven boyalı"
    if spec[0] == "hue":
        return hue(raven(*spec[1]), spec[2]), "raven renk"
    return raven(*spec), "raven"


def make_staff_bench():
    """Asa Tezgâhı: Büyü Masası çiziminden altın-kahve tonda, üstünde bir asa (klasik ve fantezi)."""
    desk = Image.open(os.path.join(SP, "arcane_desk.png")).convert("RGBA")
    bench = hue(desk, (0.85, 0.62, 0.30), min_sat=0.15)
    st = raven(93, 7).resize((max(8, desk.width // 2), max(8, desk.width // 2)), Image.NEAREST)
    bench.paste(st, (desk.width - st.width - 1, 0), st)
    bench.save(os.path.join(SP, "staff_bench.png"))
    ic = Image.open(os.path.join(SP, "icon_arcane_desk.png")).convert("RGBA")
    ic = hue(ic, (0.85, 0.62, 0.30), min_sat=0.15)
    s16 = raven(93, 7).resize((ic.width * 3 // 4, ic.height * 3 // 4), Image.NEAREST)
    ic.paste(s16, (ic.width - s16.width, 0), s16)
    ic.save(os.path.join(SP, "icon_staff_bench.png"))
    ic.resize((16, 16), Image.NEAREST).save(os.path.join(PACK, "icon_staff_bench.png"))


def make_icons():
    from game.game_state import Game        # bütün eşyalar kayıtlı olsun
    from game.items import ITEMS
    Game(seed=1)
    os.makedirs(PACK, exist_ok=True)
    done, kept = {}, []
    for iid, info in sorted(ITEMS.items()):
        if ":" in iid or iid.startswith("any_"):
            continue
        try:
            r = icon_for(iid, info)
        except KeyError as e:
            print("eksik kaynak", iid, e)
            r = None
        if r is None:
            kept.append(iid)
            continue
        im, src = r
        im.save(os.path.join(PACK, "icon_%s.png" % iid))
        done[iid] = src
        if not os.path.exists(os.path.join(SP, "icon_%s.png" % iid)):
            im.save(os.path.join(SP, "icon_%s.png" % iid))       # yeni eşyanın klasik ikonu da olsun
    with open(os.path.join(PACK, "base.txt"), "w") as f:
        f.write("dogal\n")          # dünya dokuları Doğal paketten, ikonlar bu paketten
    return done, kept


# ---------------------------------------------------------------- arayüz teması
def _franuka():
    return Image.open(FRANUKA).convert("RGBA")


def nine(src, box, size, border=4, scale=3):
    """Kaynak kutuyu (piksel sanat) ölçekleyip 9 dilimle verilen boyuta yayar (kenar/köşe korunur)."""
    piece = src.crop(box)
    piece = piece.resize((piece.width * scale, piece.height * scale), Image.NEAREST)
    b = border * scale
    W, H = size
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    pw, ph = piece.size
    cols = [(0, b, 0, b), (b, pw - b, b, W - b), (pw - b, pw, W - b, W)]
    rows = [(0, b, 0, b), (b, ph - b, b, H - b), (ph - b, ph, H - b, H)]
    for sx0, sx1, dx0, dx1 in cols:
        for sy0, sy1, dy0, dy1 in rows:
            if sx1 <= sx0 or sy1 <= sy0 or dx1 <= dx0 or dy1 <= dy0:
                continue
            part = piece.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0), Image.NEAREST)
            out.paste(part, (dx0, dy0), part)
    return out


def bbox_of(src, x0, y0, x1, y1):
    """Bölgedeki görünür piksellerin sınırı (paketteki öğeleri ölçmeden bulmak için)."""
    reg = src.crop((x0, y0, x1, y1))
    b = reg.getbbox()
    return (x0 + b[0], y0 + b[1], x0 + b[2], y0 + b[3]) if b else (x0, y0, x1, y1)


def darken_fill(im, col=(0.30, 0.18, 0.21), vmin=0.62):
    """Açık pembe-bej dolguyu koyu şarap rengine çevirir (oyunun krem yazıları okunsun); çerçeve ve süsler kalır."""
    out = im.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            if v >= vmin and s < 0.55 and (h < 0.12 or h > 0.9):
                k = 0.75 + (v - vmin) * 0.8
                px[x, y] = (int(col[0] * k * 255), int(col[1] * k * 255), int(col[2] * k * 255), a)
    return out


def make_theme():
    """Franuka RPG UI (1x sayfa, kesin koordinatlar) + Pixel UI pack 3 + Snoblin HUD -> Fantezi teması."""
    os.makedirs(THEME, exist_ok=True)
    F = _franuka()
    box_light = (6, 6, 42, 42)
    box_orange = (54, 6, 90, 42)
    box_gold = (98, 2, 142, 46)
    banner = (0, 50, 48, 63)
    ribbon = (50, 50, 94, 64)
    flat = (97, 50, 143, 63)
    slot = (0, 80, 16, 96)
    btn = {"salmon": (1, 130, 47, 143), "orange": (49, 129, 95, 144), "wine": (97, 130, 143, 143),
           "red_down": (1, 145, 47, 160), "orange_down": (49, 144, 95, 160), "wine_down": (97, 145, 143, 160)}

    def save(name, im):
        im.save(os.path.join(THEME, name + ".png"))

    def size(nm):
        return Image.open(os.path.join(SP, nm + ".png")).size

    dark = lambda im: darken_fill(im)                                     # noqa: E731
    for nm, bx, sc in (("ui_panel", box_light, 3), ("ui_panel_dark", box_gold, 3), ("ui_panel_wood", box_light, 3),
                       ("ui_pause_frame", box_gold, 2), ("ui_menu_frame", box_gold, 2), ("ui_parchment", box_gold, 1),
                       ("ui_enter_frame", box_gold, 2)):
        im = nine(F, bx, size(nm), border=7 if bx == box_gold else 5, scale=sc)
        save(nm, dark(im))
    for nm, bx in (("ui_pause_inset", box_light), ("ui_parch_inset", box_light), ("ui_enter_desc", box_light),
                   ("ui_menu_iconbox", box_orange), ("ui_mode_card", box_light), ("ui_mode_card_sel", box_orange),
                   ("ui_world_card", box_light), ("ui_input", box_light), ("ui_enter_input", box_light),
                   ("ui_square", box_light)):
        im = nine(F, bx, size(nm), border=5, scale=2)
        save(nm, dark(im) if bx == box_light else darken_fill(im, (0.45, 0.24, 0.14), 0.5))
    save("ui_plate", nine(F, banner, size("ui_plate"), border=5, scale=2))
    pairs = {"ui_btn": "salmon", "ui_btn_down": "red_down", "ui_btn_wood": "wine", "ui_btn_wood_down": "wine_down",
             "ui_btn_red": "red_down", "ui_btn_red_down": "wine_down", "ui_btn_gold": "orange",
             "ui_btn_gold_down": "orange_down", "ui_btn_sel": "orange", "ui_pbtn_wood": "wine",
             "ui_pbtn_wood_down": "wine_down", "ui_pbtn_red": "red_down", "ui_pbtn_red_down": "wine_down",
             "ui_pbtn_amber": "orange", "ui_pbtn_amber_down": "orange_down", "ui_pbtn_green": "salmon",
             "ui_pbtn_green_down": "red_down", "ui_pbtn_blue": "wine", "ui_pbtn_blue_down": "wine_down"}
    for nm, key in pairs.items():
        im = nine(F, btn[key], size(nm), border=4, scale=3)
        if "green" in nm:
            im = hue(im, (0.32, 0.62, 0.30), min_sat=0.3)
        elif "blue" in nm:
            im = hue(im, (0.30, 0.45, 0.75), min_sat=0.2)
        save(nm, im)
    for nm in ("ui_plank_wood", "ui_plank_red", "ui_plank_green", "ui_plank_blue", "ui_plank_tile"):
        im = nine(F, banner, size(nm), border=5, scale=3)
        for k, c in {"red": (0.80, 0.30, 0.30), "green": (0.32, 0.62, 0.32), "blue": (0.32, 0.45, 0.80)}.items():
            if k in nm:
                im = hue(im, c, min_sat=0.12)
        save(nm, im)
    save("ui_ribbon", nine(F, ribbon, size("ui_ribbon"), border=7, scale=2))
    save("ui_pause_banner", nine(F, banner, size("ui_pause_banner"), border=5, scale=3))
    s = F.crop(slot).resize((54, 54), Image.NEAREST)
    s = darken_fill(s, (0.34, 0.22, 0.24), 0.55)
    save("ui_slot", s)
    sel = s.copy()
    gold = nine(F, box_gold, (54, 54), border=7, scale=2)
    gold = Image.composite(gold, Image.new("RGBA", gold.size, (0, 0, 0, 0)),
                           gold.split()[3].point(lambda a: a))
    inner = darken_fill(gold, (0.34, 0.22, 0.24), 0.55)
    sel.paste(inner, (0, 0), inner)
    save("ui_slot_sel", sel)
    for nm in ("ui_round", "ui_round_down", "ui_round_act", "ui_round_act_down", "ui_joy_base", "ui_minimap_ring"):
        base = Image.open(os.path.join(SP, nm + ".png")).convert("RGBA")
        save(nm, hue(base, (0.78, 0.42, 0.38), min_sat=0.12))
    for key, folder in (("health", "Heart Red"), ("thirst", "Drop")):
        save("hud_" + key, Image.open(os.path.join(SNOBLIN, folder, "full.png")).convert("RGBA"))
    for key, cell in (("hunger", (30, 13)), ("stamina", (64, 0)), ("mana", (10, 12)), ("temp", (62, 0))):
        save("hud_" + key, raven(*cell))


def make_hud_extras():
    """Zırh barı (Snoblin gümüş/altın) ve nefes baloncukları: her temada."""
    for kind, folder in (("armor", "Armor Silver"), ("armor_gold", "Armor Golden"), ("heart_poison", "Heart Poison")):
        for st in ("full", "half", "empty"):
            Image.open(os.path.join(SNOBLIN, folder, st + ".png")).convert("RGBA").save(
                os.path.join(SP, "hud_%s_%s.png" % (kind, st)))
    # nefes baloncuğu (kendi çizimimiz, 10×10)
    b = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    px = b.load()
    for y in range(10):
        for x in range(10):
            d = ((x - 4.5) ** 2 + (y - 4.5) ** 2) ** 0.5
            if d <= 4.6:
                px[x, y] = (30, 60, 110, 255) if d > 3.7 else (120, 190, 250, 200)
    for x, y in ((3, 3), (3, 4), (4, 3)):
        px[x, y] = (240, 250, 255, 255)
    b.save(os.path.join(SP, "hud_breath.png"))
    e = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    pe = e.load()
    for y in range(10):
        for x in range(10):
            d = ((x - 4.5) ** 2 + (y - 4.5) ** 2) ** 0.5
            if 3.7 < d <= 4.6:
                pe[x, y] = (60, 90, 130, 160)
    e.save(os.path.join(SP, "hud_breath_empty.png"))


COZY_MAP = {"ui_cozy_click": "click-wood-1", "ui_cozy_click2": "click-soft-1", "ui_cozy_confirm": "confirm-1",
            "ui_cozy_back": "back-1", "ui_cozy_open": "popup-open", "ui_cozy_close": "popup-close",
            "ui_cozy_toggle_on": "toggle-on", "ui_cozy_toggle_off": "toggle-off", "ui_cozy_tab": "tab-switch-1",
            "ui_cozy_error": "error-1", "ui_cozy_success": "success-1", "ui_cozy_reward": "item-get", "ui_cozy_coin": "coin", "ui_cozy_levelup": "level-up-short",
            "ui_cozy_notify": "notify-chime"}


def make_sounds():
    got = {}
    for dst, src in COZY_MAP.items():
        cands = [f for f in os.listdir(COZY) if f.startswith(src.rsplit("-", 1)[0])]
        f = src + ".wav" if os.path.exists(os.path.join(COZY, src + ".wav")) else (sorted(cands)[0] if cands else None)
        if f:
            shutil.copy(os.path.join(COZY, f), os.path.join(SND, dst + ".wav"))
            got[dst] = f
    return got


# --- arayüz simgeleri (ui_ic_*): Icons Essential, 16x16 Icon Pack ve Pixel UI pack 3 -> Fantezi teması
ESS = os.path.join(SRC, "Icons_Essential", "Icons_Essential", "v1.2", "Icons")
UI_ICONS = {
    "bag": ("ess", "Backpack"), "book": ("ess", "Book"), "chest": ("ess", "ChestTreasure"), "coin": ("ess", "Coin"),
    "exit": ("ess", "Exit"), "eye": ("ess", "Eye"), "gear": ("ess", "Gear"), "settings": ("ess", "Gear"),
    "hammer": ("ess", "Hammer"), "house": ("ess", "Home"), "info": ("ess", "Info"), "key": ("ess", "Key"),
    "keyboard": ("ess", "Keyboard"), "lock": ("ess", "Locked"), "search": ("ess", "MagnifyingGlass"),
    "pencil": ("ess", "Pencil"), "edit": ("ess", "Pencil"), "play": ("ess", "Play"), "reload": ("ess", "Restart"),
    "skull": ("ess", "Skull"), "sun": ("ess", "Sun"), "trophy": ("ess", "Trophy"), "trash": ("ess", "Trashbin"),
    "food": ("ess", "Cutlery"),
    "herb": ("ess", "Flower"), "cloud": ("ess", "Cloud"), "palette": ("ess", "PaintBrush"), "build": ("ess", "Wrench"),
    "save": ("ess", "Document"), "journal": ("ess", "Document"), "sprout": ("ess", "Wheat"), "pet": ("ess", "PetBowl"),
    "talk": ("ess", "Letter"), "chat": ("ess", "Letter"), "needle_sew": ("ess", "Scissors"),
    "seeds": ("ess", "Basket"), "medal": ("ess", "Trophy"),
    "sword": ("i16", "Sword_1"), "shield": ("i16", "Shield_3"), "heart": ("i16", "Heart_1"), "anvil": ("i16", "Anvil"),
    "compass": ("i16", "Compass"), "map": ("i16", "Map"), "pickaxe": ("i16", "Pickaxe"), "helmet": ("i16", "Helmet_1"),
    "scroll": ("i16", "Scroll"), "fire": ("i16", "Fire"), "flame": ("i16", "Fire"), "target": ("i16", "Target_1"),
    "sparkle": ("i16", "Star_1"), "clock": ("i16", "Old_Hourglass"), "fish": ("i16", "Fish_1"),
    "meat": ("i16", "Meat_Cooked_1"), "apple": ("i16", "Apple_1"), "relic": ("i16", "Golden_Chalice"),
    "quest": ("i16", "Exclamation_Mark"), "warn": ("i16", "Exclamation_Mark"), "stats": ("i16", "Leaderboard_1"),
    "rating": ("i16", "Star_2"),
}


def make_ui_icons():
    out = []
    pui = Image.open(PIXUI3).convert("RGBA")
    for name, (src, key) in UI_ICONS.items():
        if src == "ess":
            im = Image.open(os.path.join(ESS, key + ".png")).convert("RGBA")
        elif src == "i16":
            im = i16(key)
        else:
            im = pui.crop(key)
            bb = im.getbbox()
            im = im.crop(bb) if bb else im
            cv = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
            cv.paste(im, ((16 - im.width) // 2, (16 - im.height) // 2), im)
            im = cv
        im.resize((64, 64), Image.NEAREST).save(os.path.join(THEME, "ui_ic_%s.png" % name))
        out.append(name)
    # gösterge çubuğu çerçevesi (Pixel UI pack 3, bakır eğik çerçeve)
    bar = pui.crop((576, 35, 624, 46))
    px = bar.load()
    for y in range(bar.height):                 # iç kısım saydam: dolgu çerçevenin altında görünsün
        for x in range(bar.width):
            r, g_, b, a = px[x, y]
            if a and r > 235 and g_ > 235 and b > 235:
                px[x, y] = (0, 0, 0, 0)
    bar.save(os.path.join(THEME, "ui_bar_frame.png"))
    return out


# --- Efekt paketleri: Effect_and_FX_Pixel (64x64 kareler, 9 renk satırı) ve kanat efekti ---
FXE = os.path.join(SRC, "Effect_and_FX_Pixel_All_Free", "Free")
WINGS = os.path.join(SRC, "Spell_effects_of_wings_and_skill_All", "All Spell effects of wings and skill")
# oyun efekti -> (Part, dosya sırası, renk satırı)  satırlar: 0 turuncu 1 mor 2 camgöbeği 3 yeşil 4 kahve 5 beyaz 6 gri 7 kırmızı 8 mavi
FX_MAP = {"magic": (1, 0, 1), "explosion": (1, 0, 0), "splash": (3, 0, 2), "heal": (5, 0, 3),
          "slash": (2, 0, 5), "dust": (4, 0, 4), "fire": (10, 0, 0)}


def _frames(sheet, row, fw=64, fh=64):
    out = []
    for i in range(sheet.width // fw):
        f = sheet.crop((i * fw, row * fh, i * fw + fw, row * fh + fh))
        if f.getbbox():
            out.append(f)
    return out


def _six(frames):
    n = len(frames)
    return [frames[min(n - 1, int(round(i * (n - 1) / 5.0)))] for i in range(6)]


def make_fx():
    made = []
    for kind, (part, idx, row) in FX_MAP.items():
        d = os.path.join(FXE, "Part %d" % part)
        fs = sorted(f for f in os.listdir(d) if f.endswith(".png"))
        sh = Image.open(os.path.join(d, fs[idx])).convert("RGBA")
        for i, f in enumerate(_six(_frames(sh, row))):
            f.save(os.path.join(PACK, "fxa_%s_%d.png" % (kind, i)))
        made.append(kind)
    # kanat efekti (seviye atlama): 64x32 kareler, renk döngüsü -> her pakette aynı (klasik dahil)
    sh = Image.open(os.path.join(WINGS, "A", "01.png")).convert("RGBA")
    fr = _frames(sh, 0, 64, 32)
    for i, f in enumerate(_six(fr)):
        cv = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        cv.paste(f, (0, 22), f)
        cv.save(os.path.join(ROOT, "assets", "sprites", "fxa_wings_%d.png" % i))
    made.append("wings")
    # köylü portreleri (72 Character Free): her karakterin ilk bekleme karesi, konuşma penceresinde
    import glob
    chars = sorted(glob.glob(os.path.join(SRC, "72_Character_Free", "72 Character Free", "Char *", "*.png")))
    chars = [c for i, c in enumerate(chars) if i not in (6, 7, 8, 9)]     # canavar yüzlüler köylü olmaz
    for f in os.listdir(PACK):
        if f.startswith("portrait_"):
            os.remove(os.path.join(PACK, f))
    for i, fp in enumerate(chars):
        sh = Image.open(fp).convert("RGBA")
        fr = sh.crop((0, 0, 64, 64))
        bb = fr.getbbox()
        if bb:
            fr = fr.crop(bb)
        cv = Image.new("RGBA", (40, 40), (0, 0, 0, 0))
        cv.paste(fr, ((40 - fr.width) // 2, 40 - fr.height - 1), fr)
        cv.save(os.path.join(PACK, "portrait_%d.png" % i))
    made.append("portrait x%d" % len(chars))
    return made


def main():
    make_staff_bench()
    done, kept = make_icons()
    make_theme()
    make_hud_extras()
    snd = make_sounds()
    fx = make_fx()
    uic = make_ui_icons()
    out = {"icons": done, "kept_classic": kept, "sounds": snd, "fx": fx, "ui_icons": uic,
           "raven_used": sorted(USED["raven"]), "i16_used": sorted(USED["i16"]),
           "fv_used": sorted(USED.get("fv", ()))}
    with open(os.path.join(ROOT, "tools", "v1036_fantasy_map.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("ikon:", len(done), "klasik kalan:", len(kept), "ses:", len(snd))


if __name__ == "__main__":
    main()
