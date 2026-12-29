"""1.0.0.4.3 yapı blokları (kullanıcı kararları 2026-12-28 00:20-01:06): 22 yeni malzeme, 14 malzemede 5 desen, buz ve
reçineye 3'er özel görünüş. Kivy'siz veri; çizim aracı da okur.
MAT: kimlik -> (eşya adı, parça adı, sekme, dayanıklılık, 4 ton, tarif (malzeme, adet), kaç çıkar, açıklama)"""

MAT = {
    "blk_snow": ("Kar Bloğu", "Kar", "blok", 0.7, [(176, 196, 224), (212, 226, 244), (236, 244, 252), (255, 255, 255)],
                 {"snow": 4}, 1, "Sıkıştırılmış kar. Sıcakta erimez."),
    "blk_ice": ("Buz Bloğu", "Buz", "blok", 0.9, [(92, 150, 206), (136, 194, 234), (180, 224, 248), (232, 248, 255)],
                {"ice": 4}, 1, "Yarı saydam. Zemini kaygandır."),
    "blk_adobe": ("Kerpiç", "Kerpiç", "tas", 1.3, [(124, 80, 48), (166, 114, 70), (198, 148, 96), (224, 182, 130)],
                  {"dirt": 3, "fiber": 1}, 1, "Toprak ve liften güneşte kurutulmuş tuğla."),
    "blk_gravel": ("Çakıl Taşı", "Çakıl", "tas", 1.7, [(74, 72, 78), (114, 110, 114), (152, 148, 148), (192, 188, 184)],
                   {"gravel": 4}, 1, "Birbirine kaynamış çakıllar."),
    "blk_rust": ("Paslı Tuğla", "Paslı Tuğla", "tas", 1.7, [(92, 40, 24), (142, 66, 34), (184, 96, 48), (218, 138, 76)],
                 {"rust_dirt": 4}, 1, "Paslı topraktan pişmiş tuğla."),
    "blk_salt": ("Tuz Bloğu", "Tuz", "tas", 1.2, [(196, 176, 180), (224, 208, 208), (242, 232, 230), (255, 250, 248)],
                 {"salt": 4}, 1, "Pembemsi tuz kristali."),
    "blk_ash": ("Kül Tuğlası", "Kül Tuğlası", "tas", 1.8, [(44, 42, 48), (70, 68, 76), (98, 96, 104), (134, 132, 138)],
                {"ash": 4}, 1, "Sıkıştırılmış külden koyu tuğla."),
    "blk_moss": ("Yosunlu Taş", "Yosunlu Taş", "tas", 2.0, [(72, 80, 78), (108, 116, 112), (146, 152, 146), (184, 190, 182)],
                 {"stone": 2, "moss": 1}, 1, "Yosun tutmuş eski taş."),
    "blk_glass": ("Cam Blok", "Cam", "blok", 0.6, [(120, 176, 196), (160, 210, 226), (200, 234, 244), (240, 252, 255)],
                  {"glass": 2}, 1, "Saydam. Işığı geçirir."),
    "blk_wool": ("Yün Blok", "Yün", "blok", 0.8, [(186, 180, 172), (214, 210, 202), (234, 231, 224), (250, 248, 244)],
                 {"wool": 4}, 1, "Boyalarla istediğin renge boyanır."),
    "blk_coral": ("Mercan Bloğu", "Mercan", "blok", 1.2, [(168, 52, 72), (218, 86, 96), (246, 130, 124), (255, 184, 168)],
                  {"coral": 4}, 1, "Canlı renkli mercandan blok."),
    "blk_bone": ("Kemik Bloğu", "Kemik", "blok", 1.6, [(150, 134, 108), (198, 184, 152), (228, 218, 190), (248, 243, 224)],
                 {"bone": 4}, 1, "Yan yana dizilmiş kemikler."),
    "blk_light": ("Işık Bloğu", "Işık", "blok", 0.8, [(196, 120, 40), (240, 176, 70), (255, 220, 120), (255, 248, 204)],
                  {"glass": 1, "torch": 1}, 1, "Gece çevresini aydınlatır."),
    "blk_honey": ("Bal Bloğu", "Bal", "blok", 0.8, [(172, 92, 18), (222, 138, 30), (248, 180, 54), (255, 220, 120)],
                  {"honey": 4}, 1, "Yapışkan: üstünden geçen düşman yavaşlar."),
    "blk_resin": ("Reçine Bloğu", "Reçine", "blok", 1.0, [(148, 58, 14), (204, 94, 22), (238, 138, 44), (255, 190, 104)],
                  {"resin": 4}, 1, "Yarı saydam turuncu. Işığı geçirir."),
    "blk_slime": ("Balçık Bloğu", "Balçık", "blok", 0.8, [(44, 118, 60), (78, 164, 82), (122, 204, 112), (184, 240, 166)],
                  {"slime_gel": 4}, 1, "Üstüne basanı zıplatır."),
    "blk_wax": ("Balmumu Bloğu", "Balmumu", "blok", 0.8, [(196, 144, 64), (226, 184, 100), (244, 214, 144), (253, 238, 192)],
                {"beeswax": 4}, 1, "Ateşte odundan uzun yanar."),
    "blk_straw": ("Saman Bloğu", "Saman", "blok", 0.6, [(158, 116, 38), (202, 158, 60), (232, 196, 90), (250, 228, 144)],
                  {"wheat": 4}, 1, "Düşme hasarını önler. Ot yiyen hayvanlar yer."),
    "granite": ("Granit", "Granit", "tas", 2.4, [(108, 60, 54), (152, 94, 84), (188, 130, 116), (222, 176, 160)],
                None, 0, "Pembe benekli sert taş. Kazmayla çıkarılır."),
    "diorite": ("Diorit", "Diorit", "tas", 2.4, [(112, 114, 120), (164, 166, 170), (204, 206, 208), (238, 240, 240)],
                None, 0, "Siyah beyaz benekli taş. Kazmayla çıkarılır."),
    "andesite": ("Andezit", "Andezit", "tas", 2.4, [(62, 68, 72), (92, 100, 104), (122, 132, 134), (156, 166, 166)],
                 None, 0, "Yanardağların sık dokulu gri taşı. Kazmayla çıkarılır."),
}
METALS = {
    "copper": ("Bakır", "copper_ingot", [(110, 52, 26), (172, 88, 46), (216, 128, 74), (246, 184, 134)]),
    "iron": ("Demir", "iron_ingot", [(78, 82, 96), (128, 134, 148), (172, 178, 190), (222, 226, 234)]),
    "gold": ("Altın", "gold_ingot", [(150, 96, 20), (212, 152, 36), (246, 200, 72), (255, 238, 156)]),
    "amethyst": ("Ametist", "amethyst", [(72, 38, 112), (118, 70, 170), (162, 112, 214), (212, 176, 246)]),
    "diamond": ("Elmas", "diamond", [(38, 118, 138), (76, 176, 194), (130, 222, 232), (204, 250, 252)]),
    "emerald": ("Zümrüt", "emerald", [(14, 92, 54), (32, 142, 82), (72, 190, 116), (150, 234, 176)]),
    "starstone": ("Yıldız Taşı", "starstone", [(110, 96, 56), (168, 150, 90), (214, 198, 132), (255, 246, 196)]),
}
for _k, (_n, _i, _p) in METALS.items():
    MAT["plate_" + _k] = (_n + " Plaka", _n + " Plaka", "metal", 4.0, _p, {_i: 1}, 2, "En dayanıklı yapı malzemesi.")

# desenli malzemeler: kimlik -> (desenli eşya ön adı, kaynak eşya, 4 ton); taş ve obsidyenin var olan desenleri atlanır
PATTERNS = {"polished": "Cilalı %s", "bricks": "%s Tuğla", "carved": "Oymalı %s", "tiles": "%s Karo",
            "cracked": "Çatlak %s"}
STONE_T = [(78, 80, 90), (118, 120, 132), (152, 154, 166), (190, 192, 202)]
PAT_MATS = {
    "stone": ("Taş", "stone", STONE_T),
    "sandstone": ("Kumtaşı", "sandstone", [(150, 116, 66), (196, 160, 100), (224, 194, 136), (244, 224, 180)]),
    "obsidian": ("Obsidyen", "obsidian", [(18, 14, 28), (40, 30, 60), (70, 56, 100), (150, 130, 200)]),
    "starstone": ("Yıldız Taşı", "starstone", METALS["starstone"][2]),
    "blk_snow": ("Kar", "blk_snow", None), "blk_ice": ("Buz", "blk_ice", None), "blk_salt": ("Tuz", "blk_salt", None),
    "blk_adobe": ("Kerpiç", "blk_adobe", None), "blk_ash": ("Kül", "blk_ash", None),
    "blk_gravel": ("Çakıl", "blk_gravel", None), "blk_resin": ("Reçine", "blk_resin", None),
    "granite": ("Granit", "granite", None), "diorite": ("Diorit", "diorite", None),
    "andesite": ("Andezit", "andesite", None),
}
SKIP = {("stone", "bricks"), ("obsidian", "polished")}          # bugünkü Taş Tuğla ve Cilalı Obsidyen
LOOKS = {                                                       # özel görünüşler
    "blk_resin": {"bug": "Böcekli Reçine", "leaf": "Yapraklı Reçine", "amber": "Koyu Kehribar"},
    "blk_ice": {"frost": "Karlı Buz", "deep": "Derin Mavi Buz", "fish": "Balıklı Buz"},
}
SEE = {"blk_glass": 0.55, "blk_ice": 0.86, "blk_resin": 0.88}     # saydamlık


def pal_of(m):
    return PAT_MATS[m][2] or MAT[m][4] if m in PAT_MATS else MAT[m][4]


def variants():
    """{kimlik: (ad, taban malzeme, desen/görünüş)}"""
    out = {}
    for m, (nm, _src, _p) in PAT_MATS.items():
        for p, f in PATTERNS.items():
            if (m, p) not in SKIP:
                out["%s_%s" % (m, p)] = (f % nm, m, p)
    for m, d in LOOKS.items():
        for p, nm in d.items():
            out["%s_%s" % (m, p)] = (nm, m, p)
    return out
