"""1.0.0.4.3 çiftçilik ve mutfak verisi (bağımlılıksız; araçlar da okur)."""

SPSU, SUAU, ALLS = ("spring", "summer"), ("summer", "autumn"), ("spring", "summer", "autumn")
# kimlik: (ad, tür, mevsimler, iklimler, gün, hasat(az, çok), yeniden ürün, yiyecek, su, değer, görünüş(biçim, yaprak, ürün))
CROPS43 = {
    "pepper": ("Biber", "veg", ("summer",), ("temperate", "hot", "tropical"), 1.8, (2, 4), .6, 5, 5, 5, ("bush", "3a8a34", "e23a34")),
    "cucumber": ("Salatalık", "veg", SPSU, ("temperate", "tropical"), 1.5, (2, 4), .55, 5, 10, 4, ("vine", "3a8a34", "4aa03c")),
    "eggplant": ("Patlıcan", "veg", ("summer",), ("temperate", "hot", "tropical"), 2.0, (1, 3), .6, 6, 3, 6, ("bush", "4a7a34", "6a3a96")),
    "lettuce": ("Marul", "veg", ("spring", "autumn"), ("temperate", "cold"), 1.2, (1, 3), 0, 4, 6, 4, ("root", "7ac84a", "8ed85a")),
    "cabbage": ("Lahana", "veg", ("autumn", "winter"), ("temperate", "cold"), 2.0, (1, 2), 0, 7, 4, 6, ("vine", "5a9a4a", "9ccc6a")),
    "spinach": ("Ispanak", "veg", ("spring", "autumn", "winter"), ("temperate", "cold"), 1.2, (2, 4), 0, 4, 3, 4, ("root", "2a7a3a", "2e8a40")),
    "radish": ("Turp", "veg", ("spring", "autumn"), ("temperate", "cold"), 1.0, (2, 4), 0, 4, 4, 3, ("root", "5aa840", "e85a96")),
    "beet": ("Pancar", "veg", ("summer", "autumn"), ("temperate", "cold"), 1.7, (2, 3), 0, 6, 3, 5, ("root", "5a7a3a", "96284e")),
    "peas": ("Bezelye", "veg", ("spring",), ("temperate", "cold"), 1.4, (2, 5), .55, 4, 2, 4, ("stalk", "4a9a3a", "7ccc4a")),
    "garlic": ("Sarımsak", "veg", ("autumn", "winter", "spring"), ("temperate", "hot", "cold"), 1.8, (2, 3), 0, 2, 0, 5, ("root", "6aaa5a", "f0e8dc")),
    "broccoli": ("Brokoli", "veg", ("spring", "autumn"), ("temperate", "cold"), 1.9, (1, 3), 0, 6, 3, 6, ("vine", "4a8a4a", "3a9a44")),
    "raspberry": ("Ahududu", "fruit", ("summer",), ("temperate", "cold"), 1.6, (3, 5), .6, 6, 4, 5, ("bush", "3a7a3a", "e04a78")),
    "pineapple": ("Ananas", "fruit", ("summer",), ("tropical", "hot"), 2.6, (1, 2), .4, 14, 12, 12, ("vine", "4a9a4a", "e8a82c")),
    "sunflower": ("Ayçiçeği", "flower", ("summer",), ("temperate", "hot"), 2.0, (1, 3), 0, 0, 0, 5, ("stalk", "4a8a34", "ffd02c")),
    "mint": ("Nane", "spice", SPSU, ("temperate", "tropical"), 1.2, (2, 4), .5, 1, 2, 5, ("bush", "4ab870", "8ee8a0")),
    "thyme": ("Kekik", "spice", ALLS, ("temperate", "hot"), 1.3, (2, 4), .5, 1, 0, 5, ("bush", "5a8a5a", "c8a0ec")),
    "basil": ("Fesleğen", "spice", SPSU, ("temperate", "hot", "tropical"), 1.2, (2, 4), .5, 1, 0, 5, ("bush", "2a8a3a", "4ab84a")),
    "cumin": ("Kimyon", "spice", ("summer",), ("hot", "temperate"), 1.6, (2, 4), 0, 1, 0, 6, ("grain", "b4b45a", "ecc880")),
    "black_pepper": ("Karabiber", "spice", SUAU, ("tropical", "hot"), 2.0, (2, 4), .6, 1, 0, 8, ("stalk", "3a7a3a", "4a3a50")),
    "saffron": ("Safran", "spice", ("autumn",), ("temperate", "hot"), 2.2, (1, 2), 0, 1, 0, 20, ("root", "4a8a4a", "a05ad8")),
}
# baharat: Kullan → sonraki yediğin yemek bu etkiyi de verir (etki, güç, saniye, açıklama)
SPICE = {
    "mint": ("res_heat", .25, 240, "sıcağa dayanıklılık"),
    "thyme": ("res_cold", .25, 240, "soğuğa dayanıklılık"),
    "basil": ("stamina_regen", .25, 240, "enerji yenilenmesi"),
    "cumin": ("res_poison", .3, 240, "zehre direnç"),
    "black_pepper": ("dmg", .08, 240, "güç"),
    "saffron": ("move", .08, 240, "hız"),
}
# meyve ağaçları: kimlik: (ad, meyve, fidan adı, büyüme süresi (gün), kaç günde bir meyve, meyve sayısı, mevsimler, iklimler)
FRUIT_TREES = {
    "apple_tree43": ("Elma Ağacı", "apple", "Elma Fidanı", 3, 2, (3, 5), ("summer", "autumn"), ("temperate", "cold")),
    "lemon_tree43": ("Limon Ağacı", "lemon", "Limon Fidanı", 3, 2, (3, 5), ("spring", "summer", "winter"), ("hot", "tropical", "temperate")),
    "orange_tree43": ("Portakal Ağacı", "orange", "Portakal Fidanı", 3, 2, (3, 5), ("autumn", "winter"), ("hot", "tropical", "temperate")),
    "olive_tree43": ("Zeytin Ağacı", "olive", "Zeytin Fidanı", 4, 3, (4, 7), ("autumn",), ("hot", "temperate")),
}
FRUITS43 = {"orange": ("Portakal", 10, 12, 5, "Portakal Ağacı'ndan toplanır."), "olive": ("Zeytin", 4, 0, 4, "Zeytin Ağacı'ndan toplanır. Yağı çıkarılır.")}

K, POT, OVEN, STOVE, FIRE, DRY, SMOKE = "kitchen_bench", "cooking_pot", "oven", "stove", "campfire", "drying_rack", "smoker"
# yemekler: kimlik: (ad, yiyecek, su, istasyon, malzeme, adet, süre, etki, bozulma günü (0: bozulmaz), açıklama)
DISHES43 = {
    # Mutfak Tezgâhı: pişmeden
    "shepherd_salad": ("Çoban Salatası", 28, 12, K, {"tomato": 1, "cucumber": 1, "onion": 1, "pepper": 1}, 1, 3, ("stamina_regen", .3, 240), 2, "Domates, salatalık, soğan ve biber."),
    "season_salad": ("Mevsim Salatası", 22, 10, K, {"lettuce": 1, "carrot": 1, "radish": 1}, 1, 3, None, 2, "Marul, havuç ve turp."),
    "fruit_salad": ("Meyve Salatası", 26, 16, K, {"any_fruit43": 3}, 1, 3, ("stamina_regen", .25, 240), 2, "Üç çeşit meyve, tek kâse."),
    "cacik": ("Cacık", 18, 26, K, {"bowl_milk": 1, "cucumber": 1, "garlic": 1}, 1, 3, ("res_heat", .3, 300), 2, "Salatalıklı, sarımsaklı, serin."),
    "sandwich": ("Peynirli Sandviç", 42, 4, K, {"bread": 1, "cheese": 1, "lettuce": 1, "tomato": 1}, 1, 3, None, 3, "Yola çıkarken yanına al."),
    "meat_wrap": ("Etli Dürüm", 50, 4, K, {"bread": 1, "cooked_meat": 1, "onion": 1, "lettuce": 1}, 1, 3, ("dmg", .06, 240), 2, "Doyurucu, güç verir."),
    "honey_bread": ("Ballı Ekmek", 38, 0, K, {"bread": 1, "honey": 1}, 1, 2, ("stamina_regen", .2, 180), 6, "Üstüne bol bal."),
    "lemonade": ("Limonata", 4, 46, K, {"lemon": 2, "honey": 1, "bowl_water": 1}, 1, 2, ("res_heat", .3, 240), 4, "Ballı limonata."),
    "fruit_juice": ("Meyve Suyu", 8, 42, K, {"any_fruit43": 3, "wooden_bowl": 1}, 1, 2, None, 3, "Taze sıkılmış."),
    "melon_juice": ("Karpuz Suyu", 6, 56, K, {"watermelon": 1, "wooden_bowl": 1}, 1, 2, None, 3, "Yazın en iyisi."),
    "ayran": ("Naneli Ayran", 10, 44, K, {"bowl_milk": 1, "bowl_water": 1, "mint": 1}, 1, 2, ("res_heat", .25, 240), 3, "Serinletir."),
    "pickles": ("Karışık Turşu", 18, 2, K, {"cucumber": 1, "cabbage": 1, "salt": 1, "bowl_water": 1}, 2, 6, None, 0, "Kavanozda bekler, bozulmaz."),
    "plant_oil": ("Bitkisel Yağ", 0, 0, K, {"sunflower": 2}, 1, 4, None, 0, "Kızartmada kullanılır."),
    # pişen yemekler
    "fries": ("Patates Kızartması", 32, 0, STOVE, {"potato": 2, "plant_oil": 1}, 2, 4, None, 2, "Dışı çıtır."),
    "menemen": ("Menemen", 38, 6, STOVE, {"egg": 2, "tomato": 1, "pepper": 1}, 1, 4, ("stamina_regen", .25, 240), 2, "Yumurta, domates, biber."),
    "tomato_soup": ("Domates Çorbası", 28, 20, POT, {"tomato": 3, "onion": 1, "bowl_water": 1}, 1, 5, ("res_cold", .2, 240), 3, "Sıcacık."),
    "broccoli_soup": ("Brokoli Çorbası", 30, 18, POT, {"broccoli": 2, "bowl_milk": 1}, 1, 5, ("stamina_regen", .3, 240), 3, "Sütlü, yumuşak."),
    "beet_soup": ("Pancar Çorbası", 32, 18, POT, {"beet": 2, "cabbage": 1, "bowl_water": 1}, 1, 5, ("res_cold", .35, 300), 3, "Kışın içini ısıtır."),
    "stuffed_pepper": ("Biber Dolması", 46, 4, POT, {"pepper": 2, "rice": 1, "raw_meat": 1}, 1, 6, ("dmg", .08, 240), 3, "Pirinçli ve etli."),
    "cabbage_roll": ("Lahana Sarması", 40, 4, POT, {"cabbage": 1, "rice": 2, "onion": 1}, 1, 6, ("res_cold", .25, 300), 3, "İnce ince sarılmış."),
    "pea_rice": ("Bezelyeli Pilav", 38, 0, POT, {"rice": 2, "peas": 2}, 1, 5, None, 3, "Tane tane."),
    "karniyarik": ("Karnıyarık", 52, 4, OVEN, {"eggplant": 2, "raw_meat": 1, "tomato": 1}, 1, 6, ("dmg", .1, 300), 3, "Fırında patlıcan ve kıyma."),
    "spinach_pie": ("Ispanaklı Börek", 44, 0, OVEN, {"flour": 2, "spinach": 2, "cheese": 1}, 1, 6, ("stamina_regen", .25, 300), 4, "Kat kat yufka."),
    "pizza": ("Pizza", 58, 2, OVEN, {"flour": 2, "tomato": 1, "cheese": 1, "pepper": 1}, 1, 6, None, 3, "Bol peynirli."),
    "apple_pie": ("Elmalı Turta", 42, 4, OVEN, {"flour": 2, "apple": 2, "egg": 1}, 1, 6, ("move", .05, 240), 4, "Tarçın kokar."),
    "pineapple_cake": ("Ananaslı Kek", 44, 6, OVEN, {"flour": 2, "egg": 1, "pineapple": 1}, 1, 6, ("move", .06, 240), 4, "Islak ve tatlı."),
    "mint_tea": ("Nane Çayı", 0, 36, FIRE, {"boiled_water": 1, "mint": 1}, 1, 3, ("res_cold", .15, 180), 0, "Mis kokulu."),
    # saklama: kurutma ve tütsüleme
    "dried_fruit": ("Kuru Meyve", 16, -2, DRY, {"any_fruit43": 2}, 2, 40, None, 0, "Güneşte kurudu, bozulmaz."),
    "dried_tomato": ("Kuru Domates", 14, -2, DRY, {"tomato": 2}, 2, 40, None, 0, "Çorbaya da iyi gider."),
    "dried_fish": ("Kuru Balık", 22, -4, DRY, {"any_fish": 2, "salt": 1}, 2, 50, None, 0, "Tuzlu ve kuru, bozulmaz."),
    "dried_mushroom": ("Kuru Mantar", 14, -2, DRY, {"mushroom": 2}, 2, 40, None, 0, "Hafif, yolda taşınır."),
    "smoked_meat": ("Tütsülenmiş Et", 42, -2, SMOKE, {"raw_meat": 2, "wood": 1}, 2, 45, ("dmg", .05, 180), 0, "Dumanda pişti, bozulmaz."),
    "smoked_fish": ("Tütsülenmiş Balık", 34, -2, SMOKE, {"any_fish": 2, "wood": 1}, 2, 45, None, 0, "Dumanda pişti, bozulmaz."),
    "smoked_cheese": ("Tütsülenmiş Peynir", 28, -2, SMOKE, {"cheese": 1, "wood": 1}, 1, 40, None, 0, "Kabuğu dumanlı."),
}
MOVED = {"tropical_salad": K, "sushi": K, "rations": K, "p36_rations": K, "spice_mix": K, "dried_meat": DRY}
ROTTEN = "rotten_food"
# yapılar: kimlik: (ad, açıklama, tarif, istasyon)
OBJECTS43 = {
    K: ("Mutfak Tezgâhı", "Pişirmeden yapılan yemekler: salata, sandviç, içecek, turşu.", {"wood": 6, "stone": 4, "iron_ingot": 1}, "carpenter"),
    DRY: ("Kurutma Askısı", "Et, balık, meyve ve mantar kurutur. Ateş istemez.", {"wood": 4, "rope": 2}, "carpenter"),
    SMOKE: ("Tütsüleme Dolabı", "Et, balık ve peyniri odun dumanında tütsüler.", {"wood": 8, "clay": 4, "iron_ingot": 1}, "carpenter"),
    "beehive": ("Arı Kovanı", "Çevresinde çiçek varsa bal ve balmumu verir. Yakındaki ekinler daha hızlı büyür.", {"wood": 8, "honey": 1, "fiber": 4}, "carpenter"),
    "compost_bin": ("Kompost Kutusu", "Çürük yiyecek, yaprak ve bitki artıklarını gübreye çevirir.", {"wood": 6}, "carpenter"),
    "scarecrow": ("Korkuluk", "8 kare çevresinden kuş ve tavşanları uzak tutar.", {"wood": 3, "fiber": 6, "cloth": 1}, "carpenter"),
}
# bozulma: yaklaşık ömür (oyun günü) → yiyecekler. Listede olmayan yiyecek bozulmaz (bal, reçel, tahıl, turşu, kuru, tütsülü).
SPOIL = {
    4: ("raw_meat", "raw_fish", "crab", "shrimp", "octopus", "bowl_milk"),
    6: ("cooked_fish", "cooked_crab", "grilled_shrimp", "grilled_octopus", "grilled_fish", "berry", "strawberry", "raspberry", "banana",
        "tropical_fruit", "mushroom", "sushi", "tropical_salad", "blueberry", "lettuce", "spinach"),
    8: ("cooked_meat", "vegetable_soup", "mushroom_soup", "porridge", "rice_beans", "omelette", "stir_fry", "desert_wrap", "snow_broth",
        "swamp_stew", "ember_skewer", "glowcap_roast", "fish_pie", "cherry", "grape", "winter_berry", "tomato", "cucumber", "glow_mushroom"),
    12: ("bread", "toast", "croissant", "donut", "cake", "pumpkin_pie", "forest_pie", "egg", "pepper", "eggplant", "peas", "broccoli",
         "apple", "corn", "roasted_corn", "baked_potato", "melon", "watermelon", "pineapple", "orange", "olive"),
    20: ("carrot", "potato", "onion", "radish", "beet", "cabbage", "pumpkin", "cheese", "lemon", "beans", "coconut", "garlic"),
}
# yabani meyve ağaçları: ağaç → {biyom: oran} (yalnız ilk kez gezilen bölümler)
TREE_BIOMES = {
    "apple_tree43": {"green_forest": .003, "meadow": .004, "autumn_forest": .004},
    "lemon_tree43": {"savanna": .004, "coral_shores": .004},
    "orange_tree43": {"tropical_forest": .004, "coral_shores": .003, "blossom_valley": .003},
    "olive_tree43": {"savanna": .004, "red_canyon": .004, "forgotten_ruins": .003},
}
TREE_WOOD = "wood"
HIVE_R, HIVE_DAYS, HIVE_BOOST, SCARE_R, PEST_R = 6, 1.0, 1.25, 8, 9
