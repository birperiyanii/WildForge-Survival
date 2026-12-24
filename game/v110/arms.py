"""v1.1.0 silah, mühimmat, kalkan ve zırh verisi; ITEMS / RECIPES içine kaydedilir (bir kez, install()).

Mevcut v0.3.0 eşyaları korunur. Yeni alanlar (bütün silah/zırhlarda, eskiler için varsayılanlar):
  weight (ağırlık) · crit_mult (kritik çarpanı) · req (kullanım için karakter seviyesi) · special (özel saldırı)
  combo (seri saldırı çarpanları) · power / charge (güçlü ve şarjlı saldırı) · pen (zırh delme)
  aclass (zırh sınıfı) · guard (kalkan bloklama kapasitesi) · shield_fx (kalkan özel yeteneği)"""

from ..items import ITEMS
from ..recipes import RECIPES, RECIPE_BY_ID
from .. import equipment as EQ

# ------------------------------------------------------------------------------ yakın dövüş türleri
# Eski türlere v1.1.0 alanları eklenir; yeni türler malzeme başına üretilir.
WEAPON_EXTRA = {
    "sword": {"weight": 3, "crit_mult": 1.8, "combo": (1.0, 1.1, 1.35), "special": "whirl", "power": 1.6,
              "class": "light"},
    "war_axe": {"weight": 6, "crit_mult": 1.9, "combo": (1.0, 1.25), "special": "sunder", "power": 1.8,
                "class": "heavy", "sunder": True},
    "dagger": {"weight": 1, "crit_mult": 2.2, "combo": (0.9, 0.9, 1.0, 1.4), "special": "backstab", "power": 1.4,
               "class": "light"},
    "spear": {"weight": 4, "crit_mult": 1.8, "combo": (1.0, 1.2), "special": "thrust", "power": 1.6,
              "class": "light", "pen": 2},
    "hammer": {"weight": 8, "crit_mult": 1.7, "combo": (1.0, 1.3), "special": "quake", "power": 2.0,
               "class": "heavy", "pen": 4, "sunder": True},
    "bow": {"weight": 2, "crit_mult": 2.0, "charge": 1.8, "special": "volley", "class": "ranged"},
    "crossbow": {"weight": 5, "crit_mult": 2.0, "charge": 1.3, "special": "pierce_shot", "class": "ranged", "pen": 4},
    "staff": {"weight": 3, "crit_mult": 1.6, "charge": 1.6, "special": "arcane_burst", "class": "magic"},
}
NEW_MELEE = {
    "heavy_sword": {"name": "Ağır Kılıç", "mult": 1.55, "cd": 0.85, "reach": 18, "crit": 0.07, "dtype": "slash",
                    "ingots": 4, "weight": 7, "crit_mult": 1.9, "combo": (1.0, 1.2, 1.5), "special": "cleave",
                    "power": 1.9, "class": "heavy", "req": 2, "desc": "Yavaş ama güçlü, geniş yaylı vuruş."},
    "dual_daggers": {"name": "Çift Hançer", "mult": 0.5, "cd": 0.18, "reach": 4, "crit": 0.2, "dtype": "pierce",
                     "ingots": 2, "weight": 2, "crit_mult": 2.1, "combo": (0.8, 0.8, 0.9, 0.9, 1.6),
                     "special": "flurry", "power": 1.3, "class": "light", "hits": 2,
                     "desc": "Her vuruşta iki darbe; uzun seri saldırı."},
    "hand_axe": {"name": "El Baltası", "mult": 1.15, "cd": 0.52, "reach": 8, "crit": 0.08, "dtype": "slash",
                 "ingots": 2, "weight": 4, "crit_mult": 1.9, "combo": (1.0, 1.15, 1.3), "special": "sunder",
                 "power": 1.7, "class": "light", "sunder": True, "desc": "Hızlı balta; kalkanları parçalar."},
    "two_hand_axe": {"name": "Çift Elli Balta", "mult": 1.9, "cd": 1.05, "reach": 16, "crit": 0.06, "dtype": "slash",
                     "ingots": 5, "weight": 9, "crit_mult": 2.0, "combo": (1.0, 1.4), "special": "cleave",
                     "power": 2.1, "class": "heavy", "sunder": True, "req": 3,
                     "desc": "Çok yüksek hasar, savunmaları kırar; çok yavaş."},
    "long_spear": {"name": "Uzun Mızrak", "mult": 1.05, "cd": 0.75, "reach": 54, "crit": 0.08, "dtype": "pierce",
                   "ingots": 2, "weight": 5, "crit_mult": 1.8, "combo": (1.0, 1.25), "special": "thrust",
                   "power": 1.7, "class": "heavy", "pen": 3, "req": 1,
                   "desc": "En uzun erişim; düşmanı uzakta tutar."},
    "light_hammer": {"name": "Hafif Çekiç", "mult": 1.2, "cd": 0.6, "reach": 8, "crit": 0.06, "dtype": "blunt",
                     "ingots": 2, "weight": 4, "crit_mult": 1.7, "combo": (1.0, 1.1, 1.35), "special": "stagger",
                     "power": 1.7, "class": "light", "pen": 3,
                     "desc": "Hızlı ezici darbe; zırhlı düşmanlara karşı iyi."},
}
SPECIALS = {
    "whirl": {"name": "Kılıç Fırtınası", "desc": "Çevrendeki herkese dönerek vurur (x1.2).", "cd": 9, "stam": 22},
    "sunder": {"name": "Kalkan Kırma", "desc": "Hedefin savunmasını 6 sn kırar, zırhı yok sayar (x1.5).", "cd": 10,
               "stam": 20},
    "backstab": {"name": "Sırttan Bıçak", "desc": "Hedefin arkasına geçer, kesin kritik ve kanama.", "cd": 9,
                 "stam": 18},
    "thrust": {"name": "Delici Hamle", "desc": "Önündeki çizgideki herkesi deler (x1.4).", "cd": 8, "stam": 18},
    "quake": {"name": "Yer Sarsma", "desc": "Çevredekileri sersemletir (x1.3).", "cd": 12, "stam": 28},
    "cleave": {"name": "Yarma", "desc": "Geniş yaylı güçlü vuruş, kanama (x1.6).", "cd": 10, "stam": 26},
    "flurry": {"name": "Hançer Yağmuru", "desc": "Hedefe hızlı 6 darbe.", "cd": 10, "stam": 22},
    "stagger": {"name": "Sendeletme", "desc": "Hedefi sersemletir ve geri iter (x1.3).", "cd": 8, "stam": 16},
    "volley": {"name": "Ok Yağmuru", "desc": "Yelpaze biçiminde 5 ok (5 ok harcar).", "cd": 10, "stam": 18},
    "pierce_shot": {"name": "Delici Atış", "desc": "Sıradaki bütün düşmanları delen cıvata.", "cd": 9, "stam": 16},
    "arcane_burst": {"name": "Gizem Patlaması", "desc": "Çevrende enerji patlaması (15 mana).", "cd": 10, "stam": 10,
                     "mana": 15},
    "triple": {"name": "Üçlü Atış", "desc": "Arka arkaya 3 cıvata.", "cd": 8, "stam": 14},
    "spin_throw": {"name": "Dönen Atış", "desc": "Geri dönen ve iki kez vuran atış.", "cd": 8, "stam": 14},
    "elemental": {"name": "Element Akını", "desc": "Silahın elementiyle güçlü bir büyü mermisi (12 mana).", "cd": 7,
                  "stam": 8, "mana": 12},
}
# ------------------------------------------------------------------------------ uzak dövüş
NEW_RANGED = {
    # id: (ad, alt tür, hasar, dayanıklılık, tarif, istasyon, nadirlik, malzeme, ek)
    "short_bow": ("Kısa Yay", "bow", 5, 120, {"wood": 3, "rope": 1}, "weapon_bench", 0, "wood",
                  {"cd": 0.5, "range": 210, "weight": 1, "charge": 1.5, "desc": "Hızlı ama kısa menzilli yay."}),
    "long_bow": ("Uzun Yay", "bow", 9, 180, {"wood": 5, "rope": 2, "leather": 1}, "weapon_bench", 1, "wood",
                 {"cd": 0.95, "range": 360, "weight": 3, "charge": 2.0, "req": 1,
                  "desc": "Uzun menzil ve güçlü şarjlı atış; yavaş."}),
    "light_crossbow": ("Hafif Arbalet", "crossbow", 8, 180, {"iron_ingot": 2, "wood": 2, "spring": 1},
                       "weapon_bench", 0, "steel", {"cd": 1.05, "range": 290, "weight": 3,
                                                    "desc": "Daha hızlı kurulan hafif arbalet."}),
    "heavy_crossbow": ("Ağır Arbalet", "crossbow", 15, 300, {"steel_ingot": 3, "gear": 2, "spring": 2, "wood": 2},
                       "weapon_bench", 1, "steel", {"cd": 1.9, "range": 380, "weight": 7, "pen": 6, "req": 2,
                                                    "desc": "Zırh delen çok güçlü atış; çok yavaş."}),
    "repeater": ("Mekanik Fırlatıcı", "crossbow", 6, 220, {"steel_ingot": 2, "gear": 3, "spring": 2},
                 "mechanic", 1, "steel", {"cd": 0.32, "range": 260, "weight": 5, "special": "triple", "req": 2,
                                          "desc": "Seri cıvata atan mekanik fırlatıcı."}),
    "rune_wand": ("Rün Değneği", "staff", 9, 220, {"silver_alloy": 1, "refined_crystal": 1, "wood": 1},
                  "crystal_table", 1, "silver", {"cd": 0.6, "range": 260, "weight": 1, "sockets": 1, "mana": 6,
                                                 "special": "elemental", "class": "magic",
                                                 "desc": "Rününün elementiyle büyü mermisi atar (mana)."}),
    "elemental_bow": ("Element Yayı", "bow", 10, 240, {"crystal_alloy": 1, "spider_silk": 1, "wood": 2},
                      "crystal_table", 2, "crystal", {"cd": 0.8, "range": 320, "weight": 2, "sockets": 1,
                                                      "imbue": True, "special": "elemental", "req": 3,
                                                      "desc": "Oklar yayın rün/element gücünü taşır."}),
}
THROWN = {
    "throwing_knife": {"name": "Fırlatma Bıçağı", "dmg": 7, "range": 220, "cd": 0.35, "dtype": "pierce", "crit": 0.18,
                       "needs": {"iron_ingot": 1}, "n": 6, "st": "weapon_bench", "special": "spin_throw",
                       "desc": "Hızlı fırlatılan bıçak. İsabetten sonra çoğu zaman yerden geri alınır."},
    "throwing_axe": {"name": "Fırlatma Baltası", "dmg": 13, "range": 180, "cd": 0.7, "dtype": "slash", "crit": 0.1,
                     "needs": {"iron_ingot": 2, "wood": 1}, "n": 3, "st": "weapon_bench", "special": "spin_throw",
                     "sunder": True, "desc": "Ağır fırlatma baltası; kalkan kırar. Yerden geri alınır."},
}
# ------------------------------------------------------------------------------ mühimmat
# fam: arrow / bolt · dmg: hasar çarpanı · el: element parçası (temel hasarın oranı) · pen: zırh delme
AMMO = {
    "arrow": {"fam": "arrow"},
    "bolt": {"fam": "bolt"},
    "pierce_arrow": {"name": "Delici Ok", "fam": "arrow", "pen": 6, "pierce": 1, "needs": {"wood": 1, "iron_ingot": 1,
                     "fiber": 1}, "n": 8, "desc": "Zırhı deler, bir hedefi geçip arkadakine de vurur."},
    "heavy_arrow": {"name": "Ağır Ok", "fam": "arrow", "dmg": 1.4, "speed": 0.75, "range": 0.8, "knock": 22,
                    "needs": {"wood": 2, "stone": 2, "fiber": 1}, "n": 6, "desc": "Yavaş ama sert; geri iter."},
    "fire_arrow": {"name": "Ateş Oku", "fam": "arrow", "el": ("fire", 0.6), "status": ("burn", 0.6, 3.0, 4.0),
                   "needs": {"arrow": 4, "coal": 1, "cloth": 1}, "n": 4, "desc": "Yakar."},
    "ice_arrow": {"name": "Buz Oku", "fam": "arrow", "el": ("ice", 0.6), "status": ("slow", 0.8, 0.45, 3.0),
                  "needs": {"arrow": 4, "winter_berry": 1, "crystal_shard": 1}, "n": 4, "desc": "Yavaşlatır."},
    "poison_arrow": {"name": "Zehirli Ok", "fam": "arrow", "el": ("nature", 0.4), "status": ("poison", 0.8, 1.6, 7.0),
                     "needs": {"arrow": 4, "poison_herb": 1}, "n": 4, "desc": "Zehirler."},
    "storm_arrow": {"name": "Fırtına Oku", "fam": "arrow", "el": ("lightning", 0.6), "status": ("shock", 0.6, 1.0, 2.5),
                    "needs": {"arrow": 4, "copper_ingot": 1, "crystal_shard": 1}, "n": 4,
                    "desc": "Patlamayan elektrik oku; çarpar."},
    "thorn_arrow": {"name": "Diken Oku", "fam": "arrow", "el": ("nature", 0.5), "status": ("bleed", 0.6, 2.0, 4.0),
                    "needs": {"arrow": 4, "cactus_flesh": 1, "moss": 1}, "n": 4, "desc": "Kanatır."},
    "crystal_arrow": {"name": "Kristal Ok", "fam": "arrow", "el": ("crystal", 0.5), "crit": 0.12,
                      "needs": {"arrow": 4, "refined_crystal": 1}, "n": 4, "desc": "Yüksek kritik şansı."},
    "rune_arrow": {"name": "Rünlü Ok", "fam": "arrow", "rune": True, "dmg": 1.15, "res_pen": 0.2,
                   "needs": {"arrow": 4, "silver_alloy": 1, "crystal_shard": 1}, "n": 4,
                   "desc": "Yayın rün elementini taşır, dirençlerin %20'sini yok sayar."},
    "obsidian_arrow": {"name": "Obsidyen Ok", "fam": "arrow", "dmg": 1.2, "crit": 0.06, "status": ("bleed", 0.5, 2.0, 4.0),
                       "needs": {"wood": 1, "polished_obsidian": 1, "fiber": 1}, "n": 8,
                       "desc": "Volkanik bölge mühimmatı: keskin, kanatır."},
    "frost_shard_arrow": {"name": "Ayaz Oku", "fam": "arrow", "el": ("ice", 0.4), "status": ("freeze", 0.12, 1.0, 1.2),
                          "needs": {"wood": 1, "crystal_shard": 1, "wool": 1}, "n": 6,
                          "desc": "Karlı bölge mühimmatı: nadiren dondurur."},
    "pierce_bolt": {"name": "Delici Cıvata", "fam": "bolt", "pen": 8, "pierce": 2, "needs": {"steel_ingot": 1, "wood": 1},
                    "n": 5, "desc": "İki hedefi delip geçer."},
    "frost_bolt": {"name": "Buz Cıvatası", "fam": "bolt", "el": ("ice", 0.5), "status": ("slow", 0.9, 0.5, 3.0),
                   "needs": {"bolt": 3, "sapphire": 1}, "n": 3, "desc": "Yavaşlatır."},
    "fire_bolt": {"name": "Ateş Cıvatası", "fam": "bolt", "el": ("fire", 0.5), "status": ("burn", 0.7, 3.5, 4.0),
                  "needs": {"bolt": 3, "coal": 2}, "n": 3, "desc": "Yakar."},
}
AMMO_FAMILIES = {"arrow": [k for k, v in AMMO.items() if v["fam"] == "arrow"],
                 "bolt": [k for k, v in AMMO.items() if v["fam"] == "bolt"]}
# ------------------------------------------------------------------------------ kalkanlar
# block: hasar azaltma · guard: blok kapasitesi (enerji yerine kalkan gücü) · weight · fx: özel yetenek
SHIELD_EXTRA = {
    "wood_shield": {"guard": 40, "weight": 3, "fx": None},
    "bronze_shield": {"guard": 60, "weight": 5, "fx": "bash"},
    "steel_shield": {"guard": 85, "weight": 7, "fx": "bash"},
    "crystal_shield": {"guard": 95, "weight": 5, "fx": "reflect"},
}
NEW_SHIELDS = {
    "leather_shield": {"name": "Deri Destekli Kalkan", "block": 0.55, "guard": 50, "dur": 120, "weight": 3,
                       "needs": {"wood": 4, "leather": 2, "rope": 1}, "st": "leather_bench", "fx": "light_guard",
                       "desc": "Hafif; blok sırasında hareket cezası azdır."},
    "copper_shield": {"name": "Bakır Kalkan", "block": 0.58, "guard": 55, "dur": 140, "weight": 4, "mat": "copper",
                      "needs": {"copper_ingot": 3, "wood": 2}, "st": "armor_bench", "fx": "storm_ground",
                      "desc": "Yıldırım hasarını topraklar (+%20 yıldırım direnci)."},
    "iron_shield": {"name": "Demir Kalkan", "block": 0.68, "guard": 75, "dur": 200, "weight": 6, "mat": "iron",
                    "needs": {"iron_ingot": 4, "wood": 2}, "st": "armor_bench", "fx": "bash"},
    "silver_shield": {"name": "Gümüş Kalkan", "block": 0.7, "guard": 75, "dur": 190, "weight": 5, "mat": "silver",
                      "needs": {"silver_alloy": 3, "leather": 1}, "st": "armor_bench", "fx": "anti_dark",
                      "desc": "Karanlık varlıklara karşı +%30 blok; karanlık direnci."},
    "gold_shield": {"name": "Altın Kalkan", "block": 0.66, "guard": 70, "dur": 170, "weight": 6, "mat": "gold",
                    "needs": {"gold_alloy": 3, "leather": 1}, "st": "armor_bench", "fx": "mana_guard",
                    "desc": "Başarılı bloklar mana kazandırır."},
    "obsidian_shield": {"name": "Obsidyen Kalkan", "block": 0.8, "guard": 110, "dur": 280, "weight": 9,
                        "mat": "obsidian", "needs": {"polished_obsidian": 4, "steel_ingot": 2},
                        "st": "armor_bench", "fx": "thorns", "req": 3,
                        "desc": "Çok sağlam; bloklanan yakın saldırganlara hasar yansıtır."},
    "rune_shield": {"name": "Rünlü Kalkan", "block": 0.72, "guard": 85, "dur": 240, "weight": 5, "mat": "silver",
                    "needs": {"silver_alloy": 2, "refined_crystal": 2, "stone_brick": 2}, "st": "crystal_table",
                    "fx": "rune_guard", "sockets": 1, "req": 2, "desc": "Fazladan rün yuvası; rün etkileri %25 güçlü."},
    "fire_shield": {"name": "Alev Kalkanı", "block": 0.7, "guard": 80, "dur": 220, "weight": 6, "mat": "steel",
                    "needs": {"steel_ingot": 2, "ruby": 2, "coal": 2}, "st": "armor_bench", "fx": "burn_back",
                    "res": {"res_fire": 0.25}, "req": 3, "desc": "Ateş direnci; blokta saldırganı yakar."},
    "frost_shield": {"name": "Buz Kalkanı", "block": 0.7, "guard": 80, "dur": 220, "weight": 6, "mat": "steel",
                     "needs": {"steel_ingot": 2, "sapphire": 2, "winter_berry": 2}, "st": "armor_bench",
                     "fx": "chill_back", "res": {"res_ice": 0.25}, "req": 3,
                     "desc": "Buz direnci; blokta saldırganı yavaşlatır."},
    "storm_shield": {"name": "Fırtına Kalkanı", "block": 0.7, "guard": 80, "dur": 220, "weight": 6, "mat": "steel",
                     "needs": {"steel_ingot": 2, "gold_ingot": 2, "crystal_shard": 2}, "st": "armor_bench",
                     "fx": "shock_back", "res": {"res_lightning": 0.25}, "req": 3,
                     "desc": "Yıldırım direnci; blokta saldırgana elektrik çarpar."},
    "desert_shield": {"name": "Çöl Kalkanı", "block": 0.62, "guard": 65, "dur": 160, "weight": 4,
                      "needs": {"hide": 2, "cactus_flesh": 2, "wood": 3}, "st": "leather_bench", "fx": "light_guard",
                      "res": {"res_heat": 0.2, "res_fire": 0.1}, "desc": "Çöl bölgesi kalkanı: sıcağa dayanıklı, hafif."},
    "jungle_shield": {"name": "Sarmaşık Kalkanı", "block": 0.64, "guard": 70, "dur": 170, "weight": 4,
                      "needs": {"wood": 4, "moss": 3, "spider_silk": 1}, "st": "workbench", "fx": "thorns",
                      "res": {"res_nature": 0.2, "res_poison": 0.15},
                      "desc": "Orman bölgesi kalkanı: dikenli, zehre dayanıklı."},
}
SHIELD_FX = {"bash": "Kalkan Darbesi: güçlü geri itme ve sersemletme", "reflect": "Kusursuz blok mermileri geri yollar",
             "light_guard": "Blokta hareket cezası yarıya iner", "storm_ground": "+%20 yıldırım direnci",
             "anti_dark": "Karanlığa karşı güçlü blok", "mana_guard": "Blok başına 4 mana",
             "thorns": "Bloklanan saldırgana %30 hasar yansır", "rune_guard": "Rün etkileri %25 güçlü",
             "burn_back": "Blokta saldırgan yanar", "chill_back": "Blokta saldırgan yavaşlar",
             "shock_back": "Blokta saldırgana elektrik çarpar"}
# ------------------------------------------------------------------------------ zırh sınıfları
# defm: savunma çarpanı · per: parça başına katkı · weight: parça başına ağırlık
ARMOR_CLASSES = {
    "light": {"name": "Hafif Zırh", "defm": 0.75, "weight": 1, "per": {"move": 0.012, "stamina_regen": 0.04},
              "desc": "Hızlı hareket, çabuk toparlanma; düşük savunma."},
    "medium": {"name": "Orta Zırh", "defm": 1.0, "weight": 2, "per": {}, "desc": "Dengeli."},
    "heavy": {"name": "Ağır Zırh", "defm": 1.35, "weight": 4, "per": {"res_phys": 0.025, "move": -0.015,
                                                                      "res_stun": 0.06},
              "desc": "Yüksek fiziksel savunma ve sersemleme direnci; yavaşlatır."},
    "mage": {"name": "Büyücü Zırhı", "defm": 0.6, "weight": 1, "per": {"mana_max": 6, "spell_power": 0.03,
                                                                      "mana_eff": 0.025},
             "desc": "Mana, büyü gücü ve büyü verimliliği; düşük savunma."},
    "elemental": {"name": "Element Zırhı", "defm": 0.85, "weight": 2, "per": {}, "desc": "Bir elemente güçlü direnç."},
    "crystal": {"name": "Kristal Zırh", "defm": 1.1, "weight": 2, "per": {"res_crystal": 0.05, "spell_power": 0.015},
                "desc": "Sağlam ve kristal büyüsünü güçlendirir."},
    "rune": {"name": "Rünlü Zırh", "defm": 1.0, "weight": 2, "per": {}, "sockets": 1,
             "desc": "Her parçada fazladan rün yuvası."},
    "biome": {"name": "Bölge Zırhı", "defm": 0.9, "weight": 2, "per": {}, "desc": "Bölge koşullarına dayanıklı."},
}
EXISTING_ARMOR_CLASS = {"leather": "light", "bronze": "medium", "steel": "heavy", "crystal": "crystal", "star": "rune"}
# yeni zırh setleri: id: (ad, sınıf, malzeme katsayısı def, dayanıklılık, kademe, ana malzeme, ek malzeme, istasyon,
#                       parça başına özellik, nadirlik)
NEW_ARMOR_SETS = {
    "copper": ("Bakır", "medium", 1.6, 120, 1, "copper_ingot", None, "armor_bench", {"res_lightning": 0.03}, 0),
    "iron": ("Demir", "heavy", 2.4, 180, 1, "iron_ingot", None, "armor_bench", {}, 0),
    "silver": ("Gümüş", "light", 2.6, 170, 2, "silver_alloy", None, "armor_bench", {"res_dark": 0.04}, 1),
    "gold": ("Altın", "medium", 2.4, 150, 2, "gold_alloy", None, "armor_bench", {"mana_regen": 0.06}, 1),
    "diamond": ("Elmas", "crystal", 4.4, 300, 3, "crystal_alloy", "diamond", "crystal_table",
                {"res_light": 0.04, "crit": 0.01}, 2),
    "emerald": ("Zümrüt", "elemental", 3.0, 220, 2, "gold_alloy", "emerald", "jewelry", {"res_nature": 0.07}, 2),
    "ruby": ("Yakut", "elemental", 3.0, 220, 2, "gold_alloy", "ruby", "jewelry", {"res_fire": 0.07}, 2),
    "sapphire": ("Safir", "elemental", 3.0, 220, 2, "silver_alloy", "sapphire", "jewelry", {"res_ice": 0.07}, 2),
    "storm": ("Fırtına", "elemental", 3.0, 220, 2, "gold_alloy", "crystal_shard", "jewelry",
              {"res_lightning": 0.07}, 2),
    "tide": ("Gelgit", "elemental", 2.8, 210, 2, "silver_alloy", "winter_berry", "jewelry", {"res_water": 0.07}, 2),
    "amethyst": ("Ametist", "mage", 2.2, 180, 2, "cloth", "amethyst", "loom", {"res_crystal": 0.03}, 2),
    "obsidian": ("Obsidyen", "heavy", 4.2, 300, 3, "polished_obsidian", "steel_ingot", "armor_bench",
                 {"res_dark": 0.05, "res_fire": 0.03}, 2),
    "starstone": ("Yıldıztaşı", "rune", 5.0, 380, 4, "star_alloy", "starstone", "crystal_table",
                  {"res_light": 0.03, "res_dark": 0.03, "spell_power": 0.02}, 3),
    "nomad": ("Çöl Göçebesi", "biome", 1.6, 140, 1, "cloth", "hide", "loom", {"res_heat": 0.08}, 1),
    "polar": ("Kutup", "biome", 1.8, 150, 1, "wool", "hide", "loom", {"res_cold": 0.08, "res_ice": 0.03}, 1),
    "jungle": ("Orman", "biome", 2.0, 160, 1, "leather", "spider_silk", "leather_bench",
               {"res_poison": 0.06, "res_nature": 0.04}, 1),
    "wyrm": ("Kor Pulu", "biome", 4.0, 400, 4, "wyrm_scale", "steel_ingot", "armor_bench",
             {"res_fire": 0.08, "res_heat": 0.08}, 3),
}
NEW_MATERIALS = {
    "copper": {"name": "Bakır", "dmg": 5, "def": 1.6, "dur": 120, "ingot": "copper_ingot", "tier": 0,
               "station_fix": "anvil", "rarity": 0},
    "iron": {"name": "Demir", "dmg": 8, "def": 2.4, "dur": 180, "ingot": "iron_ingot", "tier": 1,
             "station_fix": "anvil", "rarity": 0},
    "obsidian": {"name": "Obsidyen", "dmg": 13, "def": 4.2, "dur": 300, "ingot": "polished_obsidian", "tier": 3,
                 "station_fix": "anvil", "rarity": 2},
}
# ------------------------------------------------------------------------------ set bonusları
# pieces: sayı -> özellikler. kind="items": belirli eşya listesi · kind="class": aynı zırh sınıfından parçalar
SET_BONUSES = {
    "fire_set": {"name": "Tam Ateş Seti", "kind": "items", "match": ("ruby",), "tiers": {
        3: {"res_fire": 0.1}, 5: {"res_fire": 0.2, "spell_fire": 0.15}}, "desc": "Ateş direnci ve ateş büyüsü."},
    "ice_set": {"name": "Tam Buz Seti", "kind": "items", "match": ("sapphire",), "tiers": {
        3: {"res_ice": 0.1}, 5: {"res_ice": 0.2, "res_cold": 0.2, "spell_ice": 0.15}},
        "desc": "Soğuk direnci ve buz büyüsü."},
    "storm_set": {"name": "Tam Fırtına Seti", "kind": "items", "match": ("storm",), "tiers": {
        3: {"res_lightning": 0.1}, 5: {"res_lightning": 0.2, "spell_lightning": 0.15}}, "desc": "Yıldırım."},
    "tide_set": {"name": "Tam Gelgit Seti", "kind": "items", "match": ("tide",), "tiers": {
        3: {"res_water": 0.1}, 5: {"res_water": 0.2, "spell_water": 0.15}}, "desc": "Su."},
    "nature_set": {"name": "Tam Zümrüt Seti", "kind": "items", "match": ("emerald",), "tiers": {
        3: {"res_nature": 0.1}, 5: {"res_nature": 0.2, "spell_nature": 0.15, "res_poison": 0.15}}, "desc": "Doğa."},
    "crystal_set": {"name": "Tam Kristal Seti", "kind": "items", "match": ("crystal", "diamond"), "tiers": {
        3: {"res_crystal": 0.1}, 5: {"spell_crystal": 0.25, "res_crystal": 0.15, "def": 4}},
        "desc": "Kristal büyüsü güçlendirmesi."},
    "light_set": {"name": "Tam Hafif Set", "kind": "class", "match": ("light",), "tiers": {
        3: {"move": 0.03}, 5: {"move": 0.06, "dodge_cost": -0.25}}, "desc": "Hareket kabiliyeti."},
    "heavy_set": {"name": "Tam Ağır Set", "kind": "class", "match": ("heavy",), "tiers": {
        3: {"res_phys": 0.05}, 5: {"res_phys": 0.12, "def": 6, "res_stun": 0.3}}, "desc": "Fiziksel savunma."},
    "mage_set": {"name": "Tam Büyücü Seti", "kind": "class", "match": ("mage",), "tiers": {
        3: {"mana_eff": 0.08}, 5: {"mana_eff": 0.15, "mana_regen": 0.5, "spell_power": 0.1}},
        "desc": "Mana verimliliği."},
    "rune_set": {"name": "Tam Rünlü Set", "kind": "class", "match": ("rune",), "tiers": {
        5: {"rune_power": 0.2}}, "desc": "Rün etkileri %20 güçlü."},
    "wyrm_set": {"name": "Tam Kor Pulu Seti", "kind": "items", "match": ("wyrm",), "tiers": {
        3: {"res_fire": 0.1}, 5: {"res_fire": 0.25, "burn_immune": 1}}, "desc": "Yanmaya bağışıklık."},
}
PIECE_IDS = ("helmet", "chest", "gloves", "pants", "boots")
# ------------------------------------------------------------------------------ bölge silahları ve benzersizler
BIOME_WEAPONS = {
    "desert_scimitar": {"name": "Çöl Palası", "sub": "sword", "damage": 13, "dur": 240, "el": ("fire", 3),
                        "needs": {"steel_ingot": 2, "cactus_flesh": 2, "leather": 1}, "props": {"res_heat": 0.1},
                        "desc": "Çöl bölgesi silahı: ateşli kesik, sıcağa dayanıklılık."},
    "frost_glaive": {"name": "Ayaz Kargısı", "sub": "long_spear", "damage": 14, "dur": 240, "el": ("ice", 4),
                     "proc": ("slow", 0.2), "needs": {"steel_ingot": 2, "sapphire": 1, "wool": 2},
                     "desc": "Karlı bölge silahı: uzun erişim, yavaşlatır."},
    "jungle_machete": {"name": "Orman Palası", "sub": "hand_axe", "damage": 12, "dur": 220, "proc": ("bleed", 0.25),
                       "needs": {"iron_ingot": 2, "moss": 2, "spider_silk": 1}, "desc": "Kanatan orman palası."},
    "volcanic_maul": {"name": "Volkan Gürzü", "sub": "hammer", "damage": 26, "dur": 320, "el": ("fire", 6),
                      "proc": ("burn", 0.25), "needs": {"polished_obsidian": 3, "steel_ingot": 2, "coal": 3},
                      "req": 3, "desc": "Volkanik bölge silahı: yakıcı ağır darbe."},
    "swamp_trident": {"name": "Bataklık Zıpkını", "sub": "spear", "damage": 13, "dur": 220, "el": ("water", 4),
                      "proc": ("wet", 0.4), "needs": {"iron_ingot": 2, "moss": 3, "rope": 1},
                      "desc": "Bataklık silahı: ıslatır (yıldırımla birleşir)."},
    "prism_blade": {"name": "Prizma Kılıcı", "sub": "sword", "damage": 18, "dur": 300, "el": ("crystal", 5),
                    "crit": 0.12, "needs": {"crystal_alloy": 2, "refined_crystal": 2, "diamond": 1},
                    "st": "crystal_table", "req": 4, "desc": "Kristal silah: yüksek kritik, kristal hasarı."},
    "rune_blade": {"name": "Rünlü Kılıç", "sub": "sword", "damage": 15, "dur": 280, "sockets": 2, "rune_power": 0.25,
                   "needs": {"silver_alloy": 2, "refined_crystal": 1, "stone_brick": 1}, "st": "crystal_table",
                   "req": 3, "desc": "İki fazla rün yuvası; rünleri %25 güçlendirir."},
    "rune_spear": {"name": "Rünlü Mızrak", "sub": "spear", "damage": 14, "dur": 260, "sockets": 1, "rune_power": 0.2,
                   "needs": {"silver_alloy": 2, "refined_crystal": 1, "wood": 1}, "st": "crystal_table", "req": 3,
                   "desc": "Fazladan rün yuvası; rünleri %20 güçlendirir."},
}
UNIQUES = {   # Benzersiz kalite: sabit özellikler, kalite yükseltilemez, seviye ve rün alır. Boss ilk zaferinde düşer.
    "ember_fang": {"name": "Kor Dişi", "cat": "weapon", "sub": "dagger", "damage": 16, "dur": 420, "crit": 0.3,
                   "el": ("fire", 6), "proc": ("burn", 0.35), "boss": "ember_wyrm",
                   "desc": "Kor Yılanı'nın dişinden: her vuruş yakabilir."},
    "stoneheart": {"name": "Taşkalp", "cat": "shield", "block": 0.85, "guard": 140, "dur": 600, "weight": 8,
                   "fx": "bash", "boss": "stone_golem", "res": {"res_phys": 0.08},
                   "desc": "Golem'in çekirdek kabuğu: en güçlü blok."},
    "silk_whisper": {"name": "Örümcek Fısıltısı", "cat": "weapon", "sub": "bow", "damage": 14, "dur": 400,
                     "range": 380, "proc": ("poison", 0.4), "boss": "spider_queen",
                     "desc": "Sessiz ve zehirli yay."},
    "warden_staff": {"name": "Muhafız Asası", "cat": "weapon", "sub": "staff", "damage": 22, "dur": 450,
                     "props": {"spell_power": 0.2, "mana_regen": 0.4}, "boss": "element_warden", "sockets": 1,
                     "desc": "Element Muhafızı'nın asası: büyü gücü ve mana yenilenmesi."},
}
UNIQUE_RARITY = 5


def _reg(iid, data):
    EQ._reg_item(iid, data)


def _recipe(rid, out, needs, station, time=4.0, n=1, hidden=False, tier=None):
    needs = {k: v for k, v in needs.items() if not k.endswith("_or")}
    EQ._reg_recipe(rid, out, needs, station, time, n=n, hidden=hidden)
    if tier is not None:
        RECIPE_BY_ID[rid]["tier"] = tier


def register():
    if ITEMS.get("heavy_crossbow"):
        return
    EQ.MATERIALS.update({k: v for k, v in NEW_MATERIALS.items() if k not in EQ.MATERIALS})
    # --- eski türlere yeni alanlar
    for iid, info in list(ITEMS.items()):
        if info.get("cat") == "weapon":
            ex = WEAPON_EXTRA.get(info.get("sub"), {})
            for k, v in ex.items():
                info.setdefault(k, v)
            info.setdefault("weight", 3)
            info.setdefault("crit_mult", 1.8)
        elif info.get("cat") == "armor":
            if info.get("slot") == "offhand":
                ex = SHIELD_EXTRA.get(iid, {"guard": 60, "weight": 5, "fx": None})
                for k, v in ex.items():
                    info.setdefault(k, v)
            else:
                info.setdefault("aclass", EXISTING_ARMOR_CLASS.get(info.get("material"), "medium"))
                info.setdefault("weight", ARMOR_CLASSES[info["aclass"]]["weight"])
                info.setdefault("set_key", info.get("material"))
    # --- yeni yakın dövüş türleri
    for mat in EQ.MELEE_MATERIALS:
        m = EQ.MATERIALS[mat]
        for wt, w in NEW_MELEE.items():
            iid = "%s_%s" % (mat, wt)
            _reg(iid, {"name": "%s %s" % (m["name"], w["name"]), "cat": "weapon", "sub": wt, "hold": True,
                       "damage": round(m["dmg"] * w["mult"], 1), "cd": w["cd"], "reach": w["reach"], "crit": w["crit"],
                       "dtype": w["dtype"], "durability": m["dur"], "material": mat, "upgrade": 2 + m["tier"] // 2,
                       "repair": {m["ingot"]: 1}, "rarity": m["rarity"],
                       "value": 10 * (m["tier"] + 1) * w["ingots"], "desc": w["desc"], "weight": w["weight"],
                       "crit_mult": w["crit_mult"], "combo": w["combo"], "special": w["special"], "power": w["power"],
                       "class": w["class"], "pen": w.get("pen", 0), "sunder": w.get("sunder", False),
                       "hits": w.get("hits", 1), "req": w.get("req", 0) + m["tier"],
                       "tool": "axe" if wt in ("hand_axe", "two_hand_axe") else None,
                       "power_tool": 3 if wt in ("hand_axe", "two_hand_axe") else 1})
            needs = {m["ingot"]: w["ingots"], "wood": 1}
            if mat in ("crystal", "star"):
                needs["leather"] = 1
            _recipe("w_" + iid, iid, needs, "weapon_bench", 5.0 + 2 * m["tier"], hidden=(mat == "star"))
    # --- yeni uzak dövüş
    for iid, (nm, wt, dmg, dur, needs, st, rar, mat, ex) in NEW_RANGED.items():
        w = EQ.WEAPON_TYPES[wt]
        base = dict(WEAPON_EXTRA.get(wt, {}))
        data = {"name": nm, "cat": "weapon", "sub": wt, "hold": True, "damage": round(dmg * w["mult"], 1),
                "cd": w["cd"], "range": w["range"], "crit": w["crit"], "dtype": w["dtype"], "ammo": w.get("ammo"),
                "stamina_cost": w.get("stamina", 0), "durability": dur, "material": mat, "upgrade": 3, "rarity": rar,
                "repair": {EQ.MATERIALS[mat]["ingot"] if mat in EQ.MATERIALS else "wood": 1},
                "value": 20 + dmg * 3, "ranged": True}
        data.update(base)
        data.update(ex)
        _reg(iid, data)
        _recipe("w_" + iid, iid, needs, st, 6.0)
    # --- fırlatılabilir (silah = mühimmat)
    for iid, t in THROWN.items():
        _reg(iid, {"name": t["name"], "cat": "weapon", "sub": "thrown", "hold": True, "stack": 20, "damage": t["dmg"],
                   "cd": t["cd"], "range": t["range"], "crit": t["crit"], "dtype": t["dtype"], "ranged": True,
                   "thrown": True, "ammo": iid, "weight": 1, "crit_mult": 2.0, "special": t["special"],
                   "sunder": t.get("sunder", False), "class": "ranged", "value": 4, "desc": t["desc"]})
        _recipe("w_" + iid, iid, t["needs"], t["st"], 3.0, n=t["n"])
    # --- mühimmat
    for iid, a in AMMO.items():
        if iid in ITEMS:
            ITEMS[iid].setdefault("fam", a["fam"])
            continue
        _reg(iid, {"name": a["name"], "cat": "ammo", "stack": 60 if a["fam"] == "arrow" else 40, "sub": "ammo",
                   "fam": a["fam"], "desc": a["desc"], "value": 2})
        _recipe("am_" + iid, iid, a["needs"], "weapon_bench", 2.5, n=a["n"])
    # --- kalkanlar
    for iid, s in NEW_SHIELDS.items():
        _reg(iid, {"name": s["name"], "cat": "armor", "sub": "shield", "slot": "offhand", "block": s["block"],
                   "defense": round(s["block"] * 4, 1), "durability": s["dur"], "material": s.get("mat", "wood"),
                   "upgrade": 3, "guard": s["guard"], "weight": s["weight"], "fx": s.get("fx"),
                   "props": dict(s.get("res", {})), "sockets": s.get("sockets", 0), "req": s.get("req", 0),
                   "repair": {EQ.MATERIALS[s["mat"]]["ingot"] if s.get("mat") in EQ.MATERIALS else "wood": 1},
                   "rarity": 1 if s.get("res") else 0, "value": 25,
                   "desc": s.get("desc") or "Takılıyken saldırıları kendiliğinden engeller (%%%d)." % int(s["block"] * 100)})
        _recipe("a_" + iid, iid, s["needs"], s["st"], 5.0)
    # --- zırh setleri
    for sid, (nm, cls, defm, dur, tier, mat_main, mat_extra, st, per, rar) in NEW_ARMOR_SETS.items():
        c = ARMOR_CLASSES[cls]
        for pk in PIECE_IDS:
            pc = EQ.ARMOR_PIECES[pk]
            iid = "%s_%s" % (sid, pk)
            if iid in ITEMS:                       # ör. wyrm_scale_chest zaten var: yalnızca set alanları eklenir
                continue
            if sid == "wyrm" and pk == "chest":
                info = ITEMS["wyrm_scale_chest"]
                info.update({"aclass": cls, "set_key": "wyrm", "weight": c["weight"]})
                continue
            props = {k: round(v * pc["share"] / 2 + v / 2, 3) for k, v in per.items()}
            for k, v in c["per"].items():
                props[k] = round(props.get(k, 0) + v, 3)
            _reg(iid, {"name": "%s %s" % (nm, pc["name"]), "cat": "armor", "sub": pk, "slot": pc["slot"],
                       "defense": round(pc["def"] * defm * c["defm"], 1), "durability": dur, "material": sid,
                       "upgrade": 2 + tier // 2, "props": props, "aclass": cls, "set_key": sid,
                       "weight": c["weight"], "sockets": c.get("sockets", 0), "req": max(0, tier * 2 - 1),
                       "repair": {mat_main: 1}, "rarity": rar, "value": 8 * (tier + 1) * pc["share"],
                       "desc": "%s · %s" % (c["name"], c["desc"])})
            needs = {mat_main: pc["share"] + 1}
            if mat_extra:
                needs[mat_extra] = 1 if pc["share"] < 3 else 2
            if mat_main not in ("cloth", "wool", "leather", "wyrm_scale"):
                needs["cloth"] = 1
            if sid == "wyrm":
                needs = {"wyrm_scale": 1, "steel_ingot": pc["share"], "leather": 1}
            _recipe("a_" + iid, iid, needs, st, 4.0 + 2 * tier, hidden=(tier >= 4))
    # --- bölge / rünlü / kristal silahları
    for iid, b in BIOME_WEAPONS.items():
        base_sub = b["sub"]
        wt = dict(EQ.WEAPON_TYPES.get(base_sub, {}))
        wt.update(NEW_MELEE.get(base_sub, {}))
        ex = dict(WEAPON_EXTRA.get(base_sub, {}))
        ex.update({k: v for k, v in NEW_MELEE.get(base_sub, {}).items() if k in ("weight", "crit_mult", "combo",
                                                                               "special", "power", "class", "pen",
                                                                               "sunder", "hits")})
        data = {"name": b["name"], "cat": "weapon", "sub": base_sub, "hold": True, "damage": b["damage"],
                "cd": wt.get("cd", 0.5), "reach": wt.get("reach", 10), "crit": b.get("crit", wt.get("crit", 0.08)),
                "dtype": wt.get("dtype", "slash"), "durability": b["dur"], "material": "biome", "upgrade": 3,
                "repair": {next(iter(b["needs"])): 1}, "rarity": 2, "value": 120, "desc": b["desc"],
                "req": b.get("req", 2), "sockets": b.get("sockets", 0), "rune_power": b.get("rune_power", 0),
                "props": dict(b.get("props", {}))}
        data.update(ex)
        if b.get("el"):
            data["el"] = b["el"]
        if b.get("proc"):
            data["proc"] = b["proc"]
        _reg(iid, data)
        _recipe("w_" + iid, iid, b["needs"], b.get("st", "weapon_bench"), 8.0)
    # --- benzersizler (tarifi yok: boss ilk zaferinde düşer)
    for iid, u in UNIQUES.items():
        if u["cat"] == "shield":
            _reg(iid, {"name": u["name"], "cat": "armor", "sub": "shield", "slot": "offhand", "block": u["block"],
                       "defense": round(u["block"] * 5, 1), "durability": u["dur"], "material": "unique", "upgrade": 5,
                       "guard": u["guard"], "weight": u["weight"], "fx": u["fx"], "props": dict(u.get("res", {})),
                       "repair": {"star_alloy": 1}, "rarity": UNIQUE_RARITY, "value": 900, "unique": True,
                       "boss_drop": u["boss"], "desc": u["desc"]})
            continue
        sub = u["sub"]
        wt = EQ.WEAPON_TYPES[sub]
        data = {"name": u["name"], "cat": "weapon", "sub": sub, "hold": True, "damage": u["damage"], "cd": wt["cd"],
                "reach": wt.get("reach", 0), "range": u.get("range", wt.get("range", 0)),
                "crit": u.get("crit", wt["crit"]), "dtype": wt["dtype"], "durability": u["dur"],
                "material": "unique", "upgrade": 5, "repair": {"star_alloy": 1}, "rarity": UNIQUE_RARITY,
                "value": 900, "unique": True, "boss_drop": u["boss"], "desc": u["desc"],
                "props": dict(u.get("props", {})), "sockets": u.get("sockets", 0)}
        data.update(WEAPON_EXTRA.get(sub, {}))
        if wt.get("range"):
            data["ranged"] = True
            data["ammo"] = wt.get("ammo")
        if sub == "staff":
            data["stamina_cost"] = 0
        if u.get("el"):
            data["el"] = u["el"]
        if u.get("proc"):
            data["proc"] = u["proc"]
        _reg(iid, data)


def armor_class_of(info):
    return info.get("aclass") if info.get("cat") == "armor" and info.get("slot") != "offhand" else None


def set_progress(equipment):
    """Kuşanılan zırhlara göre setler: [(set_id, ad, parça_sayısı, aktif_kademeler, bütün_kademeler, eksik_yuvalar)].
    Arayüz hangi parçanın bonus verdiğini ve neyin eksik olduğunu buradan gösterir."""
    worn = [ITEMS[it[0]] for s, it in equipment.items()
            if it and s in ("head", "chest", "hands", "legs", "feet") and it[0] in ITEMS and (len(it) < 3 or it[2] > 0)]
    worn_ids = [it[0] for s, it in equipment.items() if it and s in ("head", "chest", "hands", "legs", "feet")]
    out = []
    for sid, sb in SET_BONUSES.items():
        if sb["kind"] == "class":
            n = sum(1 for info in worn if info.get("aclass") in sb["match"])
        else:
            n = sum(1 for info in worn if info.get("set_key") in sb["match"])
        if n == 0:
            continue
        active = [t for t in sorted(sb["tiers"]) if n >= t]
        slots_have = set()
        for iid in worn_ids:
            info = ITEMS.get(iid, {})
            ok = info.get("aclass") in sb["match"] if sb["kind"] == "class" else info.get("set_key") in sb["match"]
            if ok:
                slots_have.add(info.get("slot"))
        missing = [s for s in sb.get("slots", ("head", "chest", "hands", "legs", "feet")) if s not in slots_have]
        out.append((sid, sb["name"], n, active, sorted(sb["tiers"]), missing))
    return out


def set_stats(equipment):
    """Etkin set bonuslarının toplamı {anahtar: değer} (kademeler birikmez: en yüksek kademe geçerlidir)."""
    tot = {}
    for sid, _nm, n, active, _all, _miss in set_progress(equipment):
        if not active:
            continue
        for k, v in SET_BONUSES[sid]["tiers"][active[-1]].items():
            tot[k] = tot.get(k, 0) + v
    return tot
