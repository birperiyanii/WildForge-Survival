"""v1.0.0.3.6 ek istek: kullanıcının gönderdiği ikon/efekt paketlerinde olup oyunda karşılığı olmayan nesneler.

Her nesnenin bir kaynağı (av, olta, ağaç/çalı, kazı, terk edilmiş kamp ya da tarif) ve bir işi vardır:
yiyecekler doyurur, tıbbi malzemeler iyileştirir, araçlar Kullan ile çalışır, değerli eşyalar müzede sergilenir
ya da tüccara satılır. Liste ve hangi paketten geldikleri: docs/VARLIK_PAKETLERI.md.
Game'e install(Game) ile bağlanır; veri register() ile ITEMS / tariflere eklenir (bir kez)."""

import math

from .config import TILE
from .items import ITEMS
from .equipment import _reg_item, _reg_recipe

# ------------------------------------------------------------------ eşyalar
PACK_ITEMS = {
    # --- hayvan parçaları ve malzemeler
    "bone": {"name": "Kemik", "cat": "resource", "stack": 50, "material": True, "value": 2,
             "desc": "Avlanan hayvanlardan. Kemik uçlu ok ve kemik unu yapımında."},
    "fang": {"name": "Diş", "cat": "resource", "stack": 30, "material": True, "value": 4,
             "desc": "Kurt, jaguar, ayı ve yılan gibi avcılardan. Diş Kolye yapımında."},
    "claw": {"name": "Pençe", "cat": "resource", "stack": 30, "material": True, "value": 4,
             "desc": "Ayı, jaguar, kartal ve kurttan. Pençe Eldiveni yapımında."},
    "monster_scale": {"name": "Canavar Pulu", "cat": "resource", "stack": 30, "material": True, "value": 6,
                      "desc": "Timsah, yılan ve kertenkelelerden. Pullu Kalkan yapımında."},
    "slime_gel": {"name": "Balçık", "cat": "resource", "stack": 50, "material": True, "value": 2,
                  "desc": "Kurbağa ve bataklık balığından. Yapışkan yem ve Büyük Sırt Çantası yapımında."},
    "glass": {"name": "Cam", "cat": "resource", "stack": 50, "material": True, "value": 3,
              "desc": "Fırında kumdan dökülür. Dürbün ve El Aynası yapımında."},
    "bamboo": {"name": "Bambu", "cat": "resource", "stack": 50, "material": True, "value": 2,
               "desc": "Tropikal ormanda orman ağaçlarını keserken çıkar. Hafif ve sağlam."},
    "iron_nails": {"name": "Demir Çivi", "cat": "material", "stack": 60, "material": True, "value": 1,
                   "desc": "Örste demirden dövülür. Sırt çantası ve sağlam yapılarda."},
    "chain_link": {"name": "Zincir Halkası", "cat": "material", "stack": 40, "material": True, "value": 3,
                   "desc": "Örste dövülür. Kancalı Halat ve Gürz yapımında."},
    "thread": {"name": "İplik", "cat": "material", "stack": 60, "material": True, "value": 1,
               "desc": "Dokuma tezgâhında pamuktan eğrilir. Dikiş ve çanta yapımında."},
    "needle": {"name": "Dikiş İğnesi", "cat": "material", "stack": 20, "material": True, "value": 2,
               "desc": "Örste dövülen ince iğne. Deri işlerinde kullanılır."},
    "brick": {"name": "Tuğla", "cat": "resource", "stack": 60, "material": True, "value": 2,
              "desc": "Fırında kilden pişirilir. Ocak ve fırın yapımında taşın yerine geçer."},
    "herbs_bundle": {"name": "Şifalı Ot Demeti", "cat": "medical", "stack": 10, "treat": True, "heal": 12,
                     "value": 6, "desc": "Bağlanmış şifalı otlar. +12 can, hafif yaraları iyileştirir."},
    "bone_meal": {"name": "Kemik Unu", "cat": "resource", "stack": 50, "material": True, "value": 2,
                  "desc": "Öğütülmüş kemik. Gübre yapımında."},
    # --- yiyecek ve içecekler
    "apple": {"name": "Elma", "cat": "food", "stack": 20, "food": 12, "water": 6, "nutr": 9, "value": 3,
              "desc": "Yeşil orman ve çayırlarda meşe ve kayın ağaçlarından düşer."},
    "cherry": {"name": "Kiraz", "cat": "food", "stack": 30, "food": 8, "water": 5, "nutr": 6, "value": 3,
               "desc": "Meyve çalılarından ve kayın ağaçlarından."},
    "lemon": {"name": "Limon", "cat": "food", "stack": 20, "food": 5, "water": 8, "nutr": 8, "value": 3,
              "desc": "Palmiyelerden düşer. Ekşi ama susuzluğa iyi gelir."},
    "honey": {"name": "Bal", "cat": "food", "stack": 10, "food": 14, "nutr": 8, "stamina": 20, "value": 10,
              "desc": "Terk edilmiş kamplarda ve tüccarlarda. Enerjiyi hızla doldurur."},
    "cheese": {"name": "Peynir", "cat": "food", "stack": 10, "food": 22, "nutr": 16, "value": 9, "dish": True,
               "desc": "Basit ocakta sütten yapılır. Uzun süre bozulmaz."},
    "toast": {"name": "Kızarmış Ekmek", "cat": "food", "stack": 10, "food": 30, "nutr": 18, "value": 9, "dish": True,
              "desc": "Kamp ateşinde kızartılmış ekmek."},
    "croissant": {"name": "Kruvasan", "cat": "food", "stack": 10, "food": 32, "nutr": 20, "value": 14, "dish": True,
                  "desc": "Fırında un, yumurta ve sütle yapılır."},
    "donut": {"name": "Halka Tatlı", "cat": "food", "stack": 10, "food": 28, "nutr": 14, "stamina": 15, "value": 14,
              "dish": True, "desc": "Mutfak ocağında un, yumurta ve reçelle yapılır."},
    "cake": {"name": "Çilekli Pasta", "cat": "food", "stack": 5, "food": 55, "water": 6, "nutr": 34, "value": 30,
             "dish": True, "desc": "Fırında yapılır. Çok doyurur; özel günlerin tatlısı."},
    "sushi": {"name": "Suşi", "cat": "food", "stack": 10, "food": 30, "nutr": 24, "value": 16, "dish": True,
              "desc": "Basit ocakta pirinç ve taze balıkla."},
    "herbal_tea": {"name": "Ot Çayı", "cat": "drink", "stack": 5, "water": 30, "stamina": 30, "value": 6,
                   "returns": "wooden_bowl", "desc": "Kaynamış suya şifalı ot. Susuzluğu ve yorgunluğu giderir."},
    "rations": {"name": "Kumanya", "cat": "food", "stack": 10, "food": 60, "water": 10, "nutr": 40, "value": 24,
                "desc": "Tezgâhta paketlenen yol azığı: et, ekmek ve meyve. Uzun keşiflerde bir öğün yerine geçer."},
    "canteen": {"name": "Boş Matara", "cat": "other", "stack": 1, "value": 10,
                "desc": "Kamp ateşinde göl suyuyla doldurulur (su kaynatılarak)."},
    "full_canteen": {"name": "Dolu Matara", "cat": "drink", "stack": 1, "water": 60, "returns": "canteen", "value": 14,
                     "desc": "Kaynatılmış suyla dolu matara. Kaseden iki kat su taşır."},
    # --- deniz ürünleri (olta ile, ek ganimet)
    "crab": {"name": "Yengeç", "cat": "food", "stack": 10, "food": 6, "harm": 3, "nutr": 5, "contam": 20, "value": 5,
             "desc": "Olta ile kıyıdan çıkar. Çiğ yenmez; kamp ateşinde haşla."},
    "shrimp": {"name": "Karides", "cat": "food", "stack": 20, "food": 4, "harm": 2, "nutr": 4, "contam": 20, "value": 4,
               "desc": "Olta ile tatlı ve tropikal sulardan. Kamp ateşinde ızgara yap."},
    "octopus": {"name": "Ahtapot", "cat": "food", "stack": 5, "food": 8, "harm": 3, "nutr": 6, "contam": 20, "value": 9,
                "desc": "Soğuk ve derin sulardan, olta ile. Kamp ateşinde ızgara yap."},
    "cooked_crab": {"name": "Haşlanmış Yengeç", "cat": "food", "stack": 10, "food": 26, "nutr": 20, "value": 10,
                    "desc": "Lezzetli ve besleyici."},
    "grilled_shrimp": {"name": "Izgara Karides", "cat": "food", "stack": 20, "food": 18, "nutr": 14, "value": 8,
                       "desc": "Hafif bir atıştırmalık."},
    "grilled_octopus": {"name": "Izgara Ahtapot", "cat": "food", "stack": 5, "food": 36, "nutr": 26, "value": 18,
                        "desc": "Çok doyurucu deniz yemeği."},
    "starfish": {"name": "Deniz Yıldızı", "cat": "resource", "stack": 10, "value": 12, "rarity": 1,
                 "desc": "Olta ile kıyıdan. Vitrinde sergilenir ya da tüccara satılır."},
    "seashell": {"name": "Deniz Kabuğu", "cat": "resource", "stack": 30, "value": 4,
                 "desc": "Olta ile çıkar. Süs ve İnci Kolye yapımında."},
    "coral": {"name": "Mercan", "cat": "resource", "stack": 20, "value": 15, "rarity": 1, "gem": True,
              "desc": "Tropikal sulardan, olta ile. Vitrinde sergilenir."},
    "pearl": {"name": "İnci", "cat": "resource", "stack": 20, "value": 40, "rarity": 2, "gem": True,
              "desc": "Çok nadir: olta ile deniz kabuğunun içinden. Takı yapımında."},
    # --- takı ve ekipman
    "fang_necklace": {"name": "Diş Kolye", "cat": "accessory", "sub": "neck", "slot": "neck", "stack": 1,
                      "props": {"dmg": 0.06}, "rarity": 1, "value": 50, "desc": "Takılıyken hasar %6 artar."},
    "pearl_necklace": {"name": "İnci Kolye", "cat": "accessory", "sub": "neck", "slot": "neck", "stack": 1,
                       "props": {"mana_regen": 0.25, "res_cold": 0.1}, "rarity": 2, "value": 110,
                       "desc": "Takılıyken mana %25 hızlı dolar, soğuğa %10 direnç."},
    "claw_gloves": {"name": "Pençe Eldiveni", "cat": "accessory", "sub": "charm", "slot": "charm", "stack": 1,
                    "props": {"dmg": 0.05, "def": 1}, "rarity": 1, "value": 55,
                    "desc": "Takılıyken hasar %5 artar, +1 savunma."},
    "big_backpack": {"name": "Büyük Sırt Çantası", "cat": "accessory", "slot": "bag", "stack": 1, "durability": 160,
                     "bag_slots": 36, "rarity": 1, "value": 70,
                     "desc": "Kuşanıldığında sahibine bağlı 6×6 özel eşya bölmesi açar (Deri Kese gibi envanterden de açılır)."},
    # --- araçlar
    "telescope": {"name": "Dürbün", "cat": "tool", "stack": 1, "durability": 30, "use": "telescope", "value": 40,
                  "desc": "Kullan: çevrendeki geniş bir alanı haritanda açar (yaklaşık 50 karo)."},
    "grappling_hook": {"name": "Kancalı Halat", "cat": "tool", "stack": 1, "durability": 40, "use": "grapple",
                       "value": 35, "desc": "Kullan: baktığın yöne 7 karoya kadar kanca atar ve oraya çekilirsin; "
                                            "dere, lav ya da çukur üzerinden geçmek için."},
    "padlock": {"name": "Asma Kilit", "cat": "tool", "stack": 5, "use": "padlock", "value": 18,
                "desc": "Kullan: önündeki sandığı ya da rafı kilitler ve sana o kilidin anahtarını verir. Kilitli "
                        "sandığı yalnızca anahtarı taşıyan açar."},
    "chest_key": {"name": "Sandık Anahtarı", "cat": "tool", "stack": 10, "use": "key", "value": 6,
                  "desc": "Kilitli sandığı açar. Kullan: önündeki kilidi söker, Asma Kilit geri gelir."},
    "pocket_watch": {"name": "Altın Cep Saati", "cat": "other", "stack": 1, "use": "watch", "value": 60, "rarity": 2,
                     "desc": "Kullan: saati ve kaçıncı gün olduğunu gösterir. Kazı alanlarında bulunur."},
    "gold_sack": {"name": "Altın Kesesi", "cat": "other", "stack": 10, "use": "gold_sack", "value": 25,
                  "desc": "Kullan: içindeki sikkeleri çantana boşaltır (15-40)."},
    # --- silahlar (mevcut silah sisteminin kurallarıyla)
    "slingshot": {"name": "Sapan", "cat": "weapon", "sub": "bow", "hold": True, "damage": 3.5, "cd": 0.42,
                  "range": 170, "crit": 0.08, "dtype": "blunt", "ammo": "stone", "durability": 90, "material": "wood",
                  "value": 14, "ranged": True, "weight": 1, "crit_mult": 1.8, "class": "ranged",
                  "repair": {"wood": 1}, "desc": "Taş atar. Küçük av ve kuşlar için ucuz bir uzak silah."},
    "katana": {"name": "Katana", "cat": "weapon", "sub": "sword", "hold": True, "damage": 11.0, "cd": 0.4, "reach": 15,
               "crit": 0.14, "dtype": "slash", "durability": 200, "material": "steel", "upgrade": 3,
               "repair": {"steel_ingot": 1}, "value": 90, "weight": 3, "crit_mult": 2.0, "combo": (1.0, 1.15, 1.4),
               "special": "whirl", "class": "light", "power": 1, "tool": None,
               "desc": "Hızlı ve keskin; kritik vuruşu yüksek çelik kılıç."},
    "scythe": {"name": "Tırpan", "cat": "weapon", "sub": "long_spear", "hold": True, "damage": 12.0, "cd": 0.85,
               "reach": 40, "crit": 0.1, "dtype": "slash", "durability": 180, "material": "steel", "upgrade": 3,
               "repair": {"steel_ingot": 1}, "value": 80, "weight": 5, "crit_mult": 1.9, "combo": (1.0, 1.3),
               "special": "thrust", "class": "heavy", "power": 1.5, "pen": 2, "hits": 2, "tool": None,
               "desc": "Geniş yay çizen uzun bıçak; önündeki iki hedefe birden işler."},
    "mace": {"name": "Gürz", "cat": "weapon", "sub": "hammer", "hold": True, "damage": 14.0, "cd": 0.78, "reach": 12,
             "crit": 0.05, "dtype": "blunt", "durability": 220, "material": "iron", "upgrade": 3,
             "repair": {"iron_ingot": 1}, "value": 65, "weight": 6, "crit_mult": 1.7, "combo": (1.0, 1.25),
             "special": "quake", "class": "heavy", "pen": 3, "sunder": True, "power": 1, "tool": None,
             "desc": "Zincirli demir topuz; zırhlı düşmanlara karşı etkili."},
    "hunting_knife": {"name": "Av Bıçağı", "cat": "weapon", "sub": "dagger", "hold": True, "damage": 4.6, "cd": 0.26,
                      "reach": 4, "crit": 0.2, "dtype": "pierce", "durability": 150, "material": "iron", "upgrade": 3,
                      "repair": {"iron_ingot": 1}, "value": 25, "weight": 1, "crit_mult": 2.1,
                      "combo": (0.9, 0.9, 1.0, 1.4), "special": "backstab", "class": "light", "power": 1, "tool": None,
                      "skin": 0.25, "desc": "Hızlı hançer. Elindeyken avladığın hayvandan kemik, diş ve pençe çıkma olasılığı %25 artar."},
    "bone_arrow": {"name": "Kemik Uçlu Ok", "cat": "ammo", "sub": "ammo", "stack": 60, "fam": "arrow", "value": 2,
                   "dmg": 1.15, "desc": "Yay için. Normal oktan biraz daha sert vurur."},
    "scale_shield": {"name": "Pullu Kalkan", "cat": "armor", "sub": "shield", "slot": "offhand", "stack": 1,
                     "block": 0.65, "defense": 3.2, "guard": 65, "weight": 4, "fx": "bash", "durability": 200,
                     "material": "iron", "upgrade": 3, "repair": {"monster_scale": 1}, "props": {"res_poison": 0.15},
                     "rarity": 1, "value": 70,
                     "desc": "Canavar pulu kaplı kalkan: Savun ile saldırıların %65'ini engeller, zehre %15 direnç."},
    # --- tıbbi
    "first_aid_kit": {"name": "İlk Yardım Çantası", "cat": "medical", "stack": 5, "treat": True, "heal": 40,
                      "value": 30, "desc": "Bandaj, ot ve bezle hazırlanır. +40 can, yaraları tedavi eder."},
    "salve": {"name": "Merhem", "cat": "medical", "stack": 10, "treat": True, "heal": 20, "value": 12,
              "desc": "Simya masasında otlardan. +20 can, kesik ve yanıklara iyi gelir."},
}

# değerli eserler: kazı alanlarında ve terk edilmiş kamplarda; müzede sergilenir, tüccara satılır
VALUABLES = {
    "old_crown": ("Eski Taç", 3, "Takı", "Mücevherleri sökülmüş bir kral tacı. Kimin olduğu bilinmiyor."),
    "golden_chalice": ("Altın Kadeh", 2, "Takı", "Tören kadehi. Kenarında yıldız işaretleri."),
    "hand_mirror": ("El Aynası", 1, "Antik araç", "Bronz çerçeveli küçük ayna; camı hâlâ sağlam."),
    "old_hourglass": ("Eski Kum Saati", 1, "Antik araç", "İçindeki kum kırmızı; bu topraklardan değil."),
    "royal_scepter": ("Kraliyet Asası", 3, "Takı", "Ucunda boş bir taş yuvası olan altın asa."),
    "small_statue": ("Küçük Heykel", 1, "Heykel", "Elinde meşale tutan bir gezgin heykelciği."),
    "old_letter": ("Eski Mektup", 0, "Yazıt", "Mührü kırık bir mektup: 'Kuyunun yanındaki taşı kaldır…'"),
    "wanted_poster": ("Aranıyor İlanı", 0, "Yazıt", "Yüzü silinmiş bir haydut için ödül ilanı."),
}

# hangi kazı alanında ne çıkar (mevcut ganimete eklenir)
SITE_LOOT = {"settlement": ["hand_mirror", "old_letter", "gold_sack"],
             "tomb": ["golden_chalice", "old_crown", "pocket_watch"],
             "mine": ["old_hourglass", "gold_sack"],
             "ruin": ["royal_scepter", "small_statue", "wanted_poster"],
             "frozen": ["old_hourglass", "small_statue"],
             "ashsite": ["golden_chalice"], "glowshrine": ["hand_mirror"]}
CAMP_EXTRA = (("honey", 1, 2), ("rations", 1, 2), ("gold_sack", 1, 1), ("thread", 3, 6), ("iron_nails", 4, 10),
              ("telescope", 1, 1), ("salve", 1, 2))

# av ganimeti: tür -> [(eşya, olasılık, adet)]
HUNT_EXTRA = {
    "wolf": [("bone", 0.6, 1), ("fang", 0.5, 1), ("claw", 0.3, 1)],
    "bear": [("bone", 0.9, 2), ("claw", 0.6, 2), ("fang", 0.4, 1)],
    "jaguar": [("bone", 0.6, 1), ("fang", 0.5, 1), ("claw", 0.45, 1)],
    "fox": [("bone", 0.3, 1)], "deer": [("bone", 0.5, 2)], "boar": [("bone", 0.5, 1), ("fang", 0.25, 1)],
    "mountain_goat": [("bone", 0.4, 1)], "eagle": [("claw", 0.4, 1)],
    "snake": [("fang", 0.3, 1), ("monster_scale", 0.35, 1)],
    "crocodile": [("monster_scale", 0.75, 2), ("fang", 0.4, 1), ("bone", 0.4, 1)],
    "lizard": [("monster_scale", 0.3, 1)], "ember_lizard": [("monster_scale", 0.45, 1)],
    "frog": [("slime_gel", 0.45, 1)], "swamp_fish": [("slime_gel", 0.5, 1)],
    "magma_hound": [("fang", 0.5, 1), ("bone", 0.5, 1)],
}
# ağaç ve çalı ganimeti: nesne -> [(eşya, olasılık, adet)]
NATURE_EXTRA = {
    "oak": [("apple", 0.35, 1)], "beech": [("apple", 0.2, 1), ("cherry", 0.2, 2)],
    "fruit_bush": [("cherry", 0.25, 2)], "jungle_tree": [("bamboo", 0.55, 2)], "banana_tree": [("bamboo", 0.3, 1)],
    "palm": [("lemon", 0.3, 1)], "artifact_pile": [("gold_sack", 0.15, 1)],
}
# olta ek ganimeti: su ortamı -> [(eşya, ağırlık)]
SEA_LOOT = {
    "sea": [("crab", 4), ("starfish", 2), ("seashell", 4), ("octopus", 1), ("pearl", 0.5)],
    "tropical": [("shrimp", 4), ("coral", 2), ("seashell", 3), ("crab", 2), ("pearl", 0.4)],
    "fresh": [("shrimp", 3), ("crab", 1), ("seashell", 1)],
    "cold": [("octopus", 2), ("seashell", 2), ("starfish", 1)],
    "swamp": [("shrimp", 1)],
}
SEA_CHANCE = 0.16                 # başarılı bir avın ardından ek ganimet olasılığı

PACK_RECIPES = [
    # (kimlik, çıktı, malzeme, istasyon, süre, adet)
    ("p36_glass", "glass", {"sand": 2}, "furnace", 3.0, 1),
    ("p36_brick", "brick", {"clay": 2}, "furnace", 3.0, 2),
    ("p36_nails", "iron_nails", {"iron_ingot": 1}, "anvil", 2.5, 6),
    ("p36_chain", "chain_link", {"iron_ingot": 1}, "anvil", 2.5, 3),
    ("p36_needle", "needle", {"iron_ingot": 1}, "anvil", 2.0, 2),
    ("p36_thread", "thread", {"cotton": 1}, "loom", 2.0, 4),
    ("p36_herbs", "herbs_bundle", {"healing_herb": 3, "fiber": 1}, "workbench", 2.0, 1),
    ("p36_bone_meal", "bone_meal", {"bone": 1}, "stonecutter", 1.5, 3),
    ("p36_compost", "compost", {"bone_meal": 2, "dry_leaves": 1}, None, 2.0, 1),
    ("p36_cheese", "cheese", {"bowl_milk": 2}, "cooking_pot", 5.0, 1),
    ("p36_toast", "toast", {"bread": 1}, "campfire", 2.0, 1),
    ("p36_croissant", "croissant", {"flour": 2, "egg": 1, "bowl_milk": 1}, "oven", 5.0, 2),
    ("p36_donut", "donut", {"flour": 2, "egg": 1, "berry_jam": 1}, "stove", 4.0, 2),
    ("p36_cake", "cake", {"flour": 3, "egg": 2, "bowl_milk": 1, "strawberry": 2}, "oven", 8.0, 1),
    ("p36_sushi", "sushi", {"rice": 1, "raw_fish": 1}, "cooking_pot", 3.0, 1),
    ("p36_tea", "herbal_tea", {"boiled_water": 1, "healing_herb": 1}, "campfire", 2.0, 1),
    ("p36_rations", "rations", {"cooked_meat": 1, "bread": 1, "berry": 2, "cloth": 1}, "workbench", 3.0, 1),
    ("p36_canteen", "canteen", {"leather": 2, "rope": 1, "thread": 2}, "leather_bench", 4.0, 1),
    ("p36_fill_canteen", "full_canteen", {"canteen": 1, "bowl_water": 2}, "campfire", 4.0, 1),
    ("p36_crab", "cooked_crab", {"crab": 1}, "campfire", 3.0, 1),
    ("p36_shrimp", "grilled_shrimp", {"shrimp": 2}, "campfire", 2.5, 2),
    ("p36_octopus", "grilled_octopus", {"octopus": 1}, "campfire", 4.0, 1),
    ("p36_fang_necklace", "fang_necklace", {"fang": 4, "rope": 1}, "jewelry", 4.0, 1),
    ("p36_pearl_necklace", "pearl_necklace", {"pearl": 3, "seashell": 2, "silver_ingot": 1}, "jewelry", 6.0, 1),
    ("p36_claw_gloves", "claw_gloves", {"claw": 4, "leather": 2, "thread": 2}, "leather_bench", 5.0, 1),
    ("p36_backpack", "big_backpack", {"leather": 6, "thread": 4, "iron_nails": 4, "slime_gel": 2},
     "leather_bench", 8.0, 1),
    ("p36_telescope", "telescope", {"glass": 2, "copper_ingot": 2, "leather": 1}, "workbench", 6.0, 1),
    ("p36_grapple", "grappling_hook", {"rope": 3, "chain_link": 2, "iron_ingot": 2}, "anvil", 6.0, 1),
    ("p36_slingshot", "slingshot", {"wood": 2, "leather": 1, "fiber": 2}, "workbench", 3.0, 1),
    ("p36_katana", "katana", {"steel_ingot": 4, "leather": 1, "wood": 1}, "weapon_bench", 9.0, 1),
    ("p36_scythe", "scythe", {"steel_ingot": 3, "wood": 3}, "weapon_bench", 8.0, 1),
    ("p36_mace", "mace", {"iron_ingot": 4, "chain_link": 2, "wood": 1}, "weapon_bench", 7.0, 1),
    ("p36_hunting_knife", "hunting_knife", {"iron_ingot": 1, "bone": 1}, "weapon_bench", 4.0, 1),
    ("p36_bone_arrow", "bone_arrow", {"bone": 1, "dry_twig": 2, "feather": 1}, "workbench", 2.5, 6),
    ("p36_scale_shield", "scale_shield", {"monster_scale": 6, "wood": 3, "iron_nails": 6}, "armor_bench", 7.0, 1),
    ("p36_first_aid", "first_aid_kit", {"bandage": 2, "herbs_bundle": 1, "cloth": 1}, "alchemy", 5.0, 1),
    ("p36_salve", "salve", {"healing_herb": 2, "slime_gel": 1}, "alchemy", 3.0, 2),
    ("p36_padlock", "padlock", {"iron_ingot": 2, "iron_nails": 2}, "anvil", 4.0, 1),
    ("p36_hand_mirror", "hand_mirror", {"glass": 1, "bronze_ingot": 1}, "jewelry", 4.0, 1),
]
PRICES = {"bone": 2, "fang": 5, "claw": 5, "monster_scale": 7, "slime_gel": 2, "glass": 4, "bamboo": 2,
          "honey": 12, "cheese": 10, "apple": 3, "cherry": 3, "lemon": 3, "crab": 6, "shrimp": 4, "octopus": 10,
          "starfish": 14, "seashell": 4, "coral": 18, "pearl": 45, "gold_sack": 25, "old_crown": 150,
          "golden_chalice": 80, "royal_scepter": 160, "hand_mirror": 30, "old_hourglass": 30, "small_statue": 30,
          "old_letter": 8, "wanted_poster": 8, "pocket_watch": 60, "telescope": 45, "rations": 26}

_REG = []


def register():
    if _REG:
        return
    _REG.append(True)
    for iid, d in PACK_ITEMS.items():
        if iid not in ITEMS:
            _reg_item(iid, dict(d))
    from . import archaeology as A
    for aid, (nm, r, cat, story) in VALUABLES.items():
        A.ARTIFACTS.setdefault(aid, (nm, r, cat, story))
        if aid not in ITEMS:
            _reg_item(aid, {"name": nm, "cat": "other", "stack": 5, "artifact_v5": True, "rarity_a": r,
                            "value": (8, 20, 45, 100)[r], "desc": "%s · %s. %s" % (
                                cat, A.ART_RAR[r], story)})
    for sid, extra in SITE_LOOT.items():
        if sid in A.SITES:
            for it in extra:
                if it not in A.SITES[sid]["loot"]:
                    A.SITES[sid]["loot"].append(it)
    from . import map_markers as MM
    if not any(x[0] == "honey" for x in MM.CAMP_LOOT):
        MM.CAMP_LOOT = tuple(MM.CAMP_LOOT) + CAMP_EXTRA
    for rid, out, needs, st, tm, n in PACK_RECIPES:
        _reg_recipe(rid, out, needs, st, tm, n)
    try:
        from .v110 import arms as AR
        AR.AMMO.setdefault("bone_arrow", {"name": "Kemik Uçlu Ok", "fam": "arrow", "dmg": 1.15, "crit": 0.04})
        if "bone_arrow" not in AR.AMMO_FAMILIES["arrow"]:
            AR.AMMO_FAMILIES["arrow"].append("bone_arrow")
    except Exception:
        pass
    from . import npcs as N
    for k, v in PRICES.items():
        N.PRICE.setdefault(k, v)


register()


def sea_loot(env, rng):
    tbl = SEA_LOOT.get(env)
    if not tbl:
        return None
    tot = sum(w for _, w in tbl)
    r = rng.uniform(0, tot)
    for k, w in tbl:
        r -= w
        if r <= 0:
            return k
    return tbl[-1][0]


class PacksMixin:
    # ------------------------------------------------------------ araç kullanımı
    def use_pack_tool(self, idx):
        """Paket araçlarının Kullan işlevi. True: işlendi."""
        s = self.inventory.slots[idx] if 0 <= idx < len(self.inventory.slots) else None
        if not s:
            return False
        use = ITEMS.get(s[0], {}).get("use")
        if use == "telescope":
            p = self.player
            cx, cy = int(p.x // TILE) >> 4, int(p.y // TILE) >> 4
            rv = 3
            self.world.explored.update((x, y) for x in range(cx - rv, cx + rv + 1) for y in range(cy - rv, cy + rv + 1)
                                       if (x - cx) ** 2 + (y - cy) ** 2 <= rv * rv + 1)
            self._wear(idx)
            self.msg("Dürbünle çevreye baktın: haritanda geniş bir alan açıldı.", 2.5)
            return True
        if use == "grapple":
            return self.grapple(idx)
        if use in ("padlock", "key"):
            from .world import STORAGE
            o = self.find_target_object()
            if o is None or o["kind"] not in STORAGE:
                self.msg("Önünde kilitlenecek bir sandık yok.", 1.8)
                return True
            if use == "padlock":
                if o.get("lock"):
                    self.msg("Bu sandık zaten kilitli.", 1.8)
                    return True
                o["lock"] = True
                self.world.mark_changed(o)
                self.inventory.remove_from_slot(idx, 1)
                self.give({"chest_key": 1})
                self.msg("Sandığı kilitledin; anahtarı çantana koydun.", 2.2)
                return True
            if not o.get("lock"):
                self.msg("Bu sandık kilitli değil.", 1.8)
                return True
            o.pop("lock", None)
            self.world.mark_changed(o)
            self.give({"padlock": 1})
            self.msg("Kilidi söktün; asma kilit çantana döndü.", 2.2)
            return True
        if use == "watch":
            self.msg("Saat %s · %d. gün" % (self.clock_text(), int(getattr(self, "day", 1))), 3)
            return True
        if use == "gold_sack":
            n = self.rng.randint(15, 40)
            self.inventory.remove_from_slot(idx, 1)
            self.give({"coin": n})
            self.msg("Keseden %d sikke çıktı." % n, 2.2)
            return True
        return False

    def grapple(self, idx):
        p = self.player
        fx, fy = p.facing
        L = math.hypot(fx, fy) or 1.0
        fx, fy = fx / L, fy / L
        best = None
        for k in range(7, 1, -1):                 # en uzaktaki güvenli noktaya çekil
            nx, ny = p.x + fx * TILE * k, p.y + fy * TILE * k
            if not self.world.collides(nx, ny, p.radius) and self.liquid_at_px(nx, ny) is None:
                best = (nx, ny)
                break
        if best is None:
            self.msg("Kanca tutunacak bir yer bulamadı.", 2)
            return True
        p.x, p.y = best
        self._wear(idx)
        if hasattr(self, "fx"):
            self.fx("dust", p.x, p.y, 1.0)
        self.msg("Kancalı halatla karşıya geçtin.", 1.8)
        return True

    def liquid_at_px(self, x, y):
        from . import liquids as L
        try:
            return L.info(self.world, int(x // TILE), int(y // TILE))
        except Exception:
            return None

    # ------------------------------------------------------------ ganimet
    def _roll_extra(self, table, x, y, mult=1.0):
        out = {}
        for it, ch, n in table:
            if self.rng.random() < ch * mult:
                out[it] = out.get(it, 0) + n
        if out:
            self.drop_items(out, x, y)
        return out


def install(Game):
    if getattr(Game, "_v1036_packs", False):
        return
    Game._v1036_packs = True
    for name, fn in PacksMixin.__dict__.items():
        if callable(fn) and not name.startswith("__") and not hasattr(Game, name):
            setattr(Game, name, fn)

    _old_loot = Game._loot_animal

    def _loot_animal(self, a):
        _old_loot(self, a)
        tbl = HUNT_EXTRA.get(a.kind)
        if tbl and self.rules.get("mob_loot", True) and getattr(a, "age", "") != "baby":
            it = self.selected_item() if hasattr(self, "selected_item") else None
            mult = 1.0 + float(ITEMS.get(it, {}).get("skin", 0.0)) if it else 1.0
            self._roll_extra(tbl, a.x, a.y, mult)
    Game._loot_animal = _loot_animal

    _old_nat = Game._interact_nature

    def _interact_nature(self, obj, spec, cx, cy):
        k, oid = obj["kind"], obj.get("id")
        r = _old_nat(self, obj, spec, cx, cy)
        tbl = NATURE_EXTRA.get(k)
        if tbl and (obj["kind"] != k or oid in self.world.removed):
            self._roll_extra(tbl, cx, cy)
        return r
    Game._interact_nature = _interact_nature

    _old_reel = Game.reel

    def reel(self):
        f = self.fishing
        before = sum(s[1] for s in self.inventory.slots if s and s[0].startswith("fish_")) if f else 0
        r = _old_reel(self)
        if f and f.get("state") == "bite":
            after = sum(s[1] for s in self.inventory.slots if s and s[0].startswith("fish_"))
            if after > before and self.rng.random() < SEA_CHANCE:
                it = sea_loot(f.get("env"), self.rng)
                if it:
                    self.give({it: 1}, self.player.x, self.player.y)
                    self.msg("Oltaya ayrıca %s takıldı!" % ITEMS[it]["name"], 2.4)
        return r
    Game.reel = reel

    _old_io = Game._interact_object

    def _interact_object(self, obj):
        from .world import STORAGE
        if obj.get("lock") and obj["kind"] in STORAGE and not self.inventory.count("chest_key") \
                and not getattr(self, "creative", False):
            self.msg("Kilitli. Açmak için Sandık Anahtarı gerekir.", 2)
            self.interact_held = False
            return
        return _old_io(self, obj)
    Game._interact_object = _interact_object

    _old_use_sel = Game.use_selected

    def use_selected(self):
        if not self.fishing and self.use_pack_tool(self.hotbar_index):
            return
        return _old_use_sel(self)
    Game.use_selected = use_selected

    _old_use_slot = Game.use_slot

    def use_slot(self, idx):
        if self.use_pack_tool(idx):
            return True
        return _old_use_slot(self, idx)
    Game.use_slot = use_slot
