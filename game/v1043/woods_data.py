"""1.0.0.4.3 odunlar: 26 odun türü (11 + 15 yeni), 27 ağaç ve fidanları. Kivy'siz veri; çizim araçları da okur."""

# yeni odun -> (kısa ad, eşya adı, açıklama, fiyat, koyudan açığa 4 ton)
NEW_WOODS = {
    "cherry_wood": ("Kiraz", "Kiraz Odunu", "Kiraz ağacının pembemsi, düzgün damarlı odunu.", 3,
                    [(134, 58, 80), (190, 98, 122), (226, 144, 162), (246, 192, 204)]),
    "mangrove_wood": ("Mangrov", "Mangrov Odunu", "Suda çürümeyen koyu kızıl odun.", 3,
                      [(48, 14, 18), (78, 24, 28), (110, 40, 38), (146, 68, 58)]),
    "pale_oak_wood": ("Soluk Meşe", "Soluk Meşe Odunu", "Harabelerde yetişen, kemik rengi sert odun.", 3,
                      [(130, 132, 146), (176, 180, 194), (208, 212, 224), (236, 240, 248)]),
    "bamboo": ("Bambu", None, None, 1, [(74, 104, 36), (120, 152, 56), (162, 190, 82), (206, 224, 128)]),
    "willow_wood": ("Söğüt", "Söğüt Odunu", "Su kenarının gri yeşil, esnek odunu.", 2,
                    [(74, 84, 62), (108, 120, 88), (142, 154, 116), (178, 188, 148)]),
    "sequoia_wood": ("Sekoya", "Sekoya Odunu", "Dev sekoyanın kızıl odunu; bir ağaçtan çok çıkar.", 3,
                     [(110, 44, 20), (158, 72, 34), (198, 102, 52), (228, 142, 84)]),
    "ash_wood": ("Kül Ağacı", "Kül Ağacı Odunu", "Kül diyarının kömür karası odunu.", 3,
                 [(24, 22, 28), (44, 42, 50), (66, 64, 74), (98, 96, 108)]),
    "shroom_wood": ("Mantar", "Mantar Odunu", "Dev mantarın krem kırmızı, hafif gövdesi.", 2,
                    [(150, 84, 72), (210, 146, 130), (240, 194, 176), (252, 226, 210)]),
    "moon_wood": ("Ay Ağacı", "Ay Ağacı Odunu", "Mavi odun; geceleri hafifçe parlar.", 4,
                  [(40, 58, 116), (66, 98, 168), (104, 146, 212), (166, 206, 246)]),
    # 2026-12-29 23:19 (kullanıcı: "Hepsinin odunu olsun"): bugünkü altı ağacın kendi odunu
    "linden_wood": ("Ihlamur", "Ihlamur Odunu", "Ihlamurun sarı yeşil, yumuşak odunu.", 1,
                    [(120, 120, 44), (174, 172, 74), (212, 208, 112), (238, 236, 166)]),
    "giant_oak_wood": ("Dev Meşe", "Dev Meşe Odunu", "Yüzlerce yıllık dev meşenin mor kahve odunu.", 3,
                       [(44, 26, 40), (78, 48, 68), (110, 72, 94), (146, 104, 126)]),
    "orange_maple_wood": ("Turuncu Akçaağaç", "Turuncu Akçaağaç Odunu", "Güneş sarısı, parlak odun.", 3,
                          [(150, 96, 0), (208, 146, 6), (242, 186, 30), (255, 220, 96)]),
    "spruce_wood": ("Ladin", "Ladin Odunu", "Karlı ladinin buz mavisi gri odunu.", 2,
                    [(62, 76, 90), (94, 114, 132), (130, 152, 170), (172, 192, 206)]),
    "fir_wood": ("Köknar", "Köknar Odunu", "Karlı köknarın deniz yeşili, reçineli odunu.", 2,
                 [(18, 62, 58), (34, 98, 90), (62, 136, 124), (110, 176, 160)]),
    "giant_shroom_wood": ("Dev Mantar", "Dev Mantar Odunu", "Dev mantarın şapkası gibi kırmızı, hafif gövdesi.", 2,
                          [(122, 20, 22), (178, 38, 36), (220, 68, 56), (244, 122, 98)]),
}
# bugünkü ağaç -> (kendi odunu, düşen adet). Meşe, Kızıl Akçaağaç ve öteki ağaçlar değişmez.
OWN_WOOD = {"tree": ("linden_wood", 4), "giant_oak": ("giant_oak_wood", 14), "maple_orange": ("orange_maple_wood", 4),
            "pine_snow": ("spruce_wood", 5), "fir_snow": ("fir_wood", 5), "giant_mushroom": ("giant_shroom_wood", 4),
            "small_pine": ("pine_wood", 3)}

# ağaç -> (ad, vuruş, yeniden çıkma sn, düşen, {biyom: oran})
NEW_TREES = {
    "cherry_tree": ("Kiraz Ağacı", 6, 700.0, {"cherry_wood": 4, "cherry": 2}, {"blossom_valley": 0.022}),
    "mangrove_tree": ("Mangrov", 7, 750.0, {"mangrove_wood": 5, "leaves": 1},
                      {"coral_shores": 0.02, "swamp": 0.014, "deep_mire": 0.018}),
    "pale_oak": ("Soluk Meşe", 9, 900.0, {"pale_oak_wood": 5, "leaves": 1},
                 {"forgotten_ruins": 0.02, "ancient_forest": 0.004}),
    "willow_tree": ("Söğüt", 6, 700.0, {"willow_wood": 4, "fiber": 2}, {"waterfall_valley": 0.018, "meadow": 0.004}),
    "sequoia": ("Sekoya", 18, 2400.0, {"sequoia_wood": 14, "leaves": 1}, {"rocky_mountains": 0.007}),
    "ash_tree": ("Kül Ağacı", 7, 900.0, {"ash_wood": 4, "ash": 1}, {"ashlands": 0.016, "volcanic": 0.01}),
    "shroom_tree": ("Mantar Ağacı", 6, 700.0, {"shroom_wood": 4, "mushroom": 1}, {"mushroom_forest": 0.022}),
    "moon_tree": ("Ay Ağacı", 7, 900.0, {"moon_wood": 4, "leaves": 1}, {"luminous_forest": 0.02}),
}
# ağaç -> (fidan eşyası, ad). Her ağaç türünün fidanı var; dev mantarlarda spor.
SAPLINGS = {
    "oak": ("sapling_oak", "Meşe Fidanı"), "tree": ("sapling_tree", "Ihlamur Fidanı"),
    "beech": ("sapling_beech", "Kayın Fidanı"),
    "maple_red": ("sapling_maple_red", "Kızıl Akçaağaç Fidanı"),
    "maple_orange": ("sapling_maple_orange", "Turuncu Akçaağaç Fidanı"),
    "birch_yellow": ("sapling_birch", "Sarı Huş Fidanı"), "dead_tree": ("sapling_dead", "Kuru Ağaç Fidanı"),
    "palm": ("sapling_palm", "Palmiye Fidanı"), "pine_snow": ("sapling_pine", "Karlı Ladin Fidanı"),
    "fir_snow": ("sapling_fir", "Karlı Köknar Fidanı"), "small_pine": ("sapling_small_pine", "Çam Fidanı"),
    "swamp_tree": ("sapling_swamp", "Bataklık Ağacı Fidanı"), "jungle_tree": ("sapling_jungle", "Tropikal Fidan"),
    "banana_tree": ("sapling_banana", "Muz Fidanı"), "giant_oak": ("sapling_giant_oak", "Dev Meşe Fidanı"),
    "giant_mushroom": ("sapling_giant_mushroom", "Dev Mantar Sporu"), "acacia": ("sapling_acacia", "Akasya Fidanı"),
    "baobab": ("sapling_baobab", "Baobab Fidanı"), "bamboo": ("sapling_bamboo", "Bambu Filizi"),
    "cherry_tree": ("sapling_cherry", "Kiraz Fidanı"), "mangrove_tree": ("sapling_mangrove", "Mangrov Fidanı"),
    "pale_oak": ("sapling_pale_oak", "Soluk Meşe Fidanı"), "willow_tree": ("sapling_willow", "Söğüt Fidanı"),
    "sequoia": ("sapling_sequoia", "Sekoya Fidanı"), "ash_tree": ("sapling_ash", "Kül Ağacı Fidanı"),
    "shroom_tree": ("sapling_shroom", "Mantar Ağacı Sporu"), "moon_tree": ("sapling_moon", "Ay Ağacı Fidanı"),
}
FURNITURE = {"table": "%s Masası", "chair": "%s Sandalyesi", "bed": "%s Yatağı", "shelf": "%s Rafı",
             "display_shelf": "%s Sergi Rafı", "pet_bed": "%s Hayvan Yatağı"}
