"""1.0.0.4.2 Sefer Modu verileri: sefer türleri, zorluklar, bölgeler, rütbeler, eserler (adlar ve sayılar tek yerde)."""

RANK_MAX = 10
RANKS = ("Çaylak", "Gezgin", "İzci", "Kâşif", "Öncü", "Kılavuz", "Usta Kâşif", "Sefer Ustası", "Efsane Kâşif", "Yol Atası")


def rank_xp(r):
    """r. rütbeye (1'den) ulaşmak için gereken toplam sefer deneyimi."""
    return 50 * (r - 1) * r


def cap_slots(rank):
    """Yola çıkarken yanına alınabilen eşya yuvası."""
    return 14 + rank


# tür: ad, simge, tek satır açıklama, açıldığı rütbe, temel deneyim
TYPES = {
    "kesif": ("Keşif", "map", "Bilinmeyen bölgede doğal oluşumları bul, haritaya işle.", 1, 60),
    "kaynak": ("Kaynak", "pickaxe", "İstenen madeni ya da bitkiyi topla, merkeze getir.", 1, 55),
    "arkeo": ("Arkeoloji", "scroll", "Kalıntıyı kaz, gizli odadaki antik eseri merkeze taşı.", 1, 70),
    "kurtar": ("Kurtarma", "heart", "Kayıp keşif ekibine ulaş, yaralıları iyileştir.", 1, 70),
    "av": ("Av", "sword", "İzleri takip et, istenen yaratıkları avla.", 1, 65),
    "savun": ("Savunma", "shield", "Kampın sancağını düşman dalgalarına karşı koru.", 2, 85),
    "boss": ("Boss", "skull", "İzlerden zayıflığını öğren, inini bul ve yen.", 3, 130),
}
TYPE_ORDER = tuple(TYPES)
# zorluk: ad, açıldığı rütbe, düşman çarpanı, ödül çarpanı, ölünce kaybedilen ganimet payı
DIFFS = {
    "kolay": ("Kolay", 1, 0.8, 1.0, 0.25),
    "normal": ("Normal", 2, 1.0, 1.5, 0.35),
    "zor": ("Zor", 4, 1.35, 2.2, 0.50),
    "uzman": ("Uzman", 7, 1.8, 3.2, 0.65),
}
DIFF_ORDER = tuple(DIFFS)

# bölge (biyom): (mağara katı, tehlike 1-5, ilk düşman, güçlü düşman, av hedefi, cevher ya da None)
REGIONS = {
    "green_forest": (0, 1, "thorn_crawler", "storm_lizard", ("boar", 3), "copper_ore"),
    "meadow": (0, 1, "thorn_crawler", "storm_lizard", ("snake", 4), "copper_ore"),
    "blossom_valley": (0, 1, "thorn_crawler", "storm_lizard", ("snake", 4), "copper_ore"),
    "autumn_forest": (0, 2, "thorn_crawler", "shade_stalker", ("wolf", 3), "coal"),
    "dense_forest": (0, 2, "thorn_crawler", "shade_stalker", ("wolf", 4), "coal"),
    "savanna": (0, 2, "storm_lizard", "ruin_sentinel", ("lion", 2), "copper_ore"),
    "mushroom_forest": (0, 2, None, None, None, "amethyst"),
    "luminous_forest": (0, 2, "storm_lizard", "crystal_sentinel", ("shade_stalker", 3), "silver_ore"),
    "coral_shores": (0, 2, "storm_lizard", "marsh_wraith", ("snake", 5), "copper_ore"),
    "waterfall_valley": (0, 2, None, None, None, "silver_ore"),
    "starfall_fields": (0, 2, "storm_lizard", "crystal_sentinel", ("storm_lizard", 4), "starstone"),
    "desert": (0, 3, "ember_lizard", "ruin_sentinel", ("scorpion", 5), "gold_ore"),
    "snowy_forest": (0, 3, "ice_beetle", "frost_wisp", ("moose", 2), "silver_ore"),
    "swamp": (0, 3, "thorn_crawler", "marsh_wraith", ("crocodile", 2), "iron_ore"),
    "rocky_mountains": (0, 3, "storm_lizard", "crystal_sentinel", ("bear", 2), "iron_ore"),
    "tropical_forest": (0, 3, "thorn_crawler", "shade_stalker", ("jaguar", 2), "emerald"),
    "tundra": (0, 3, "ice_beetle", "frost_wisp", ("polar_bear", 1), "iron_ore"),
    "ancient_forest": (0, 3, "thorn_crawler", "shade_stalker", ("shade_stalker", 4), "gold_ore"),
    "red_canyon": (0, 3, "storm_lizard", "ruin_sentinel", ("scorpion", 6), "ruby"),
    "forgotten_ruins": (0, 3, "ruin_sentinel", "shade_stalker", ("ruin_sentinel", 3), "gold_ore"),
    "snowy_mountains": (0, 4, "frost_wisp", "crystal_sentinel", ("polar_bear", 2), "sapphire"),
    "ashlands": (0, 4, "ember_imp", "magma_hound", ("ember_imp", 5), "obsidian"),
    "deep_mire": (0, 4, "marsh_wraith", "shade_stalker", ("marsh_wraith", 5), "gold_ore"),
    "volcanic": (0, 5, "ember_imp", "magma_hound", ("magma_hound", 4), "ruby"),
    "root_cave": (1, 1, "cave_spider", "thorn_crawler", ("cave_spider", 5), "copper_ore"),
    "clay_tunnels": (1, 1, "cave_spider", "spore_shambler", ("cave_spider", 5), "copper_ore"),
    "coal_seams": (2, 2, "cave_spider", "crystal_crawler", ("crystal_crawler", 4), "iron_ore"),
    "salt_cave": (2, 2, "cave_spider", "crystal_crawler", ("crystal_crawler", 4), "silver_ore"),
    "fossil_gallery": (3, 3, "cave_spider", "cave_lurker", ("cave_lurker", 2), "amethyst"),
    "spider_webs": (3, 3, "cave_spider", "cave_lurker", ("cave_spider", 8), "emerald"),
    "crystal_caverns": (3, 4, "crystal_crawler", "crystal_sentinel", ("crystal_sentinel", 3), "crystal_ore"),
    "frozen_caverns": (3, 4, "ice_beetle", "frost_wisp", ("frost_wisp", 5), "sapphire"),
    "magma_chambers": (4, 4, "ember_imp", "lava_salamander", ("lava_salamander", 5), "obsidian"),
    "shadow_pits": (4, 4, "shadow_stalker", "cave_lurker", ("shadow_stalker", 4), "ruby"),
    "molten_core": (5, 5, "lava_salamander", "magma_hound", ("magma_hound", 5), "diamond"),
    "diamond_cliffs": (5, 5, "crystal_crawler", "crystal_sentinel", ("crystal_sentinel", 4), "diamond"),
}
# Kaynak seferinde maden yerine istenebilen özel bitkiler: bölge -> (bitki, toplanan eşya)
PLANTS = {
    "green_forest": ("flower_blue", "cornflower"), "dense_forest": ("mushroom_purple", "purple_mushroom"),
    "ancient_forest": ("glow_mushroom", "glow_mushroom"), "desert": ("desert_flower", "desert_bloom"),
    "coral_shores": ("coral", "coral"), "snowy_forest": ("edelweiss", "edelweiss_flower"),
    "meadow": ("sky_bloom", "sky_petal"),
    "blossom_valley": ("sky_bloom", "sky_petal"), "autumn_forest": ("golden_leaf_pile", "golden_leaf"),
    "mushroom_forest": ("glow_mushroom", "glow_mushroom"), "luminous_forest": ("glow_mushroom", "glow_mushroom"),
    "swamp": ("lotus", "lotus_flower"), "waterfall_valley": ("lotus", "lotus_flower"),
    "deep_mire": ("poison_plant", "poison_herb"), "rocky_mountains": ("edelweiss", "edelweiss_flower"),
    "snowy_mountains": ("edelweiss", "edelweiss_flower"), "tundra": ("edelweiss", "edelweiss_flower"),
    "tropical_forest": ("jungle_orchid", "orchid"), "volcanic": ("ember_bloom", "ember_petal"),
    "ashlands": ("ember_bloom", "ember_petal"), "root_cave": ("toxic_shroom", "toxic_mushroom"),
    "clay_tunnels": ("toxic_shroom", "toxic_mushroom"),
}
START_OPEN = ("green_forest", "meadow", "root_cave")
OPEN_COST = {1: 1, 2: 2, 3: 4, 4: 6, 5: 9}                   # tehlikeye göre Keşif Kaydı bedeli
RANK_DANGER = {1: 2, 2: 2, 3: 3, 4: 3, 5: 4, 6: 4}            # rütbeye göre açılabilen en yüksek tehlike (7+: 5)


def max_danger(rank):
    return RANK_DANGER.get(rank, 5)


BOSS_IN = {                                                   # bölge -> boss
    "stone_golem": ("rocky_mountains", "snowy_mountains", "red_canyon", "forgotten_ruins", "ancient_forest",
                    "crystal_caverns", "diamond_cliffs", "coal_seams", "salt_cave"),
    "spider_queen": ("dense_forest", "autumn_forest", "swamp", "deep_mire", "root_cave", "clay_tunnels", "spider_webs",
                     "fossil_gallery", "shadow_pits", "tropical_forest"),
    "ember_wyrm": ("volcanic", "ashlands", "desert", "magma_chambers", "molten_core"),
}
WEAK_TIPS = {
    "stone_golem": ("Kaya parçalarında ezik izleri var: ağır darbeler onu çatlatıyor.",
                    "Yarısı kırık bir kılıç: keskin uçlar gövdesinde sekiyor.",
                    "Derin çatlaklar: yere vurunca kızaran alandan uzak dur."),
    "spider_queen": ("Ağda delik deşik bir kabuk: mızrak ve ok kabuğunu deliyor.",
                     "Boş kozalar: savaşın ortasında yavrularını çağırıyor.",
                     "Yeşil lekeler: zehir tükürüyor, uzakta ve hareketli kal."),
    "ember_wyrm": ("Buz tutmuş pençe izi: soğuk ona çok işliyor.",
                   "Erimiş kayalar: ateş soluğunun önünde durma, yanına geç.",
                   "Kavrulmuş halka: lav yağmurunda parlayan yerden kaç."),
}
# yan görev: ad, deneyim
SIDES = {
    "maden": ("Nadir bir maden bul", 15), "iz": ("Alfa yaratığı avla", 25), "sandik": ("Gizli sandığı bul", 15),
    "kayip": ("Kayıp gezgini kurtar", 20),
}
EVENTS = {
    "hava": "Ani hava değişimi", "suru": "Yaratık sürüsü", "kamp": "Terk edilmiş kamp", "yardim": "Yardım isteyen gezgin",
    "olusum": "Nadir doğal oluşum", "gecit": "Gizli geçit", "bossiz": "Boss izi",
}
LOST_NAMES = ("Alp", "Bora", "Ceyda", "Defne", "Ege", "Ferit", "Gonca", "Hazan", "İlter", "Jale", "Kaya", "Lale", "Mert",
              "Nil", "Oya", "Poyraz", "Rüya", "Suna", "Tuna", "Umut", "Yaman", "Zerrin")
# her bölgenin antik eseri (Arşiv koleksiyonu): ad, biçim
ARTIFACTS = {
    "green_forest": ("Yosunlu Orman Maskesi", "mask"), "meadow": ("Arı Kraliçesi Broşu", "brooch"),
    "blossom_valley": ("Çiçekli Yazıt", "tablet"), "autumn_forest": ("Kehribar Meşe Heykelciği", "figure"),
    "dense_forest": ("Sarmaşık Taç", "crown"), "savanna": ("Aslan Heykelciği", "figure"),
    "mushroom_forest": ("Mantar Şamanı Kadehi", "cup"), "luminous_forest": ("Ay Işığı Küresi", "orb"),
    "coral_shores": ("Denizkızı Broşu", "brooch"), "waterfall_valley": ("Sis Kadehi", "cup"),
    "starfall_fields": ("Göktaşı Küresi", "orb"), "desert": ("Güneş Küresi", "orb"),
    "snowy_forest": ("Donmuş Kurt Totemi", "figure"), "swamp": ("Balçık Tablet", "tablet"),
    "rocky_mountains": ("Dağ Kralı Mührü", "brooch"), "tropical_forest": ("Yeşim Jaguar", "figure"),
    "tundra": ("Mamut Dişi Oyması", "tablet"), "ancient_forest": ("İlk Ağacın Tohumu", "orb"),
    "red_canyon": ("Kızıl Kanyon Kadehi", "cup"), "forgotten_ruins": ("Son Kralın Tacı", "crown"),
    "snowy_mountains": ("Kartal Gözü Taşı", "orb"), "ashlands": ("Kül Rahibi Maskesi", "mask"),
    "deep_mire": ("Batık Kral Kadehi", "cup"), "volcanic": ("Lav Dövmesi Miğfer", "crown"),
    "root_cave": ("Kök Örgüsü Muska", "brooch"), "clay_tunnels": ("Pişmiş Toprak Asker", "figure"),
    "coal_seams": ("Kara Madenci Kupası", "cup"), "salt_cave": ("Tuz Kristali Kadeh", "cup"),
    "fossil_gallery": ("Taşlaşmış Yumurta", "orb"), "spider_webs": ("Gümüş Ağ Broşu", "brooch"),
    "crystal_caverns": ("Şarkı Söyleyen Kristal", "orb"), "frozen_caverns": ("Buz Kraliçesi Maskesi", "mask"),
    "magma_chambers": ("Kor Yürekli Heykel", "figure"), "shadow_pits": ("Gölge Tableti", "tablet"),
    "molten_core": ("Dünya Çekirdeği Parçası", "orb"), "diamond_cliffs": ("Elmas Göz", "brooch"),
}
# rütbe ödülleri: görünüm (market anahtarı) ya da "tarif": o anda bilinmeyen gizli tariflerden biri
RANK_GIFTS = {2: "hat_straw", 3: "tarif", 4: "acc_scarf", 5: "tarif", 6: "hat_fisher", 7: "tarif", 8: "acc_cape",
              9: "tarif", 10: "noble"}
# sefer başarıları: ad, açıklama, ödül
ACHV = {
    "ilk": ("İlk Adım", "İlk seferini tamamla", {"silver_ingot": 2}),
    "yedi": ("Her Yolun Yolcusu", "Yedi sefer türünün hepsini tamamla", {"diamond": 2}),
    "on": ("Yol Arkadaşı", "10 sefer tamamla", {"gold_ingot": 3}),
    "elli": ("Yolların Efendisi", "50 sefer tamamla", {"diamond": 5}),
    "bolge10": ("Harita Ustası", "10 bölge aç", {"gold_ingot": 3}),
    "bolgeler": ("Bütün Dünya", "Bütün bölgeleri aç", {"diamond": 6}),
    "eser5": ("Koleksiyoncu", "5 farklı antik eser getir", {"gold_ingot": 2}),
    "eser20": ("Müze Müdürü", "20 farklı antik eser getir", {"diamond": 3}),
    "kurtar10": ("Can Dostu", "10 kişiyi kurtar", {"gold_ingot": 3}),
    "alfa5": ("Alfa Avcısı", "5 Alfa yaratık avla", {"gold_ingot": 3}),
    "boss3": ("Üç Efsane", "Üç bossu da seferde yen", {"diamond": 4}),
    "uzman": ("Korkusuz", "Uzman zorlukta bir sefer tamamla", {"diamond": 3}),
    "temiz": ("Eksiksiz", "Bir seferde bütün yan görevleri bitir", {"gold_ingot": 1}),
}
KIT = {"axe": 1, "pickaxe": 1, "torch": 3, "bread": 6, "cooked_meat": 4, "bandage": 4, "camp_kit": 1, "boiled_water": 4, "spear": 1}
