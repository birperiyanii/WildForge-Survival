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
                 {"wool": 4}, 1, "Yumuşak, bembeyaz blok."),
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
    # kullanıcı 2026-12-30 04:17-04:24: yerden toplanan kaynakların blokları
    "blk_mud": ("Çamur Tuğlası", "Çamur Tuğlası", "tas", 1.2, [(48, 36, 28), (82, 64, 48), (112, 90, 66), (144, 120, 90)],
                {"mud": 4}, 1, "Çamurdan kesilip kurutulmuş tuğla."),
    "blk_shadow": ("Gölge Bloğu", "Gölge", "blok", 1.6, [(20, 14, 34), (44, 30, 68), (74, 52, 110), (124, 92, 172)],
                   {"shadow_dirt": 4}, 1, "Sıkışmış gölge toprağından koyu mor blok."),
    "blk_star": ("Yıldız Tozu Bloğu", "Yıldız Tozu", "blok", 1.4, [(52, 56, 122), (92, 104, 178), (140, 156, 222), (206, 216, 250)],
                 {"stardust": 4}, 1, "Geceleri hafifçe parlar."),
    "blk_root": ("Kök Örgüsü", "Kök Örgüsü", "blok", 1.3, [(50, 30, 18), (92, 58, 34), (138, 92, 54), (186, 136, 88)],
                 {"root": 4}, 1, "Birbirine geçmiş köklerden örgü."),
    "blk_lush": ("Yosun Bloğu", "Yosun", "blok", 0.7, [(34, 70, 30), (58, 108, 42), (92, 148, 58), (146, 192, 92)],
                 {"moss": 4}, 1, "Yumuşak, yemyeşil."),
    "blk_coal": ("Kömür Bloğu", "Kömür", "blok", 2.0, [(12, 12, 16), (30, 30, 36), (54, 54, 62), (104, 106, 118)],
                 {"coal": 4}, 1, "Yakıt olarak 4 kömür eder."),
    "granite": ("Granit", "Granit", "tas", 2.4, [(108, 60, 54), (152, 94, 84), (188, 130, 116), (222, 176, 160)],
                None, 0, "Pembe benekli sert taş. Kazmayla çıkarılır."),
    "diorite": ("Diorit", "Diorit", "tas", 2.4, [(112, 114, 120), (164, 166, 170), (204, 206, 208), (238, 240, 240)],
                None, 0, "Siyah beyaz benekli taş. Kazmayla çıkarılır."),
    "andesite": ("Andezit", "Andezit", "tas", 2.4, [(62, 68, 72), (92, 100, 104), (122, 132, 134), (156, 166, 166)],
                 None, 0, "Yanardağların sık dokulu gri taşı. Kazmayla çıkarılır."),
}
# 31 gerçek kaya (kullanıcı 2026-12-29 23:35-23:37: "Gerçek dünyada bulunan tüm taş türlerinide ekleyelim", kristaller hariç):
# kimlik -> (ad, grup, dayanıklılık, 4 ton, açıklama, {yüzey biyomu: oran çarpanı}, maden katları)
STONES31 = {
    "basalt": ("Bazalt", "volkanik", 2.6, [(18, 20, 26), (36, 40, 48), (58, 64, 74), (94, 102, 114)],
               "Sütun sütun soğumuş koyu lav taşı.", {"volcanic": 1, "ashlands": 1}, (4, 5)),
    "gabbro": ("Gabro", "volkanik", 2.6, [(16, 34, 34), (30, 58, 56), (50, 86, 82), (150, 186, 176)],
               "Yerin derininde soğumuş, koyu yeşil, iri taneli taş.", {"coral_shores": 1, "deep_mire": 1}, (5,)),
    "rhyolite": ("Riyolit", "volkanik", 2.3, [(172, 96, 66), (216, 142, 100), (242, 184, 142), (255, 224, 194)],
                 "Şeftali renkli, akıntı çizgili lav taşı.", {"volcanic": 1, "red_canyon": 1}, (4,)),
    "peridotite": ("Peridotit", "volkanik", 2.6, [(56, 72, 14), (92, 114, 26), (138, 162, 44), (196, 216, 92)],
                   "Zeytin yeşili taneli, çok derin taş.", {"volcanic": 1, "ancient_forest": 1}, (5,)),
    "tuff": ("Tüf", "volkanik", 1.6, [(104, 92, 44), (146, 130, 70), (182, 166, 100), (214, 202, 146)],
             "Sıkışmış yanardağ külü. Kolay kesilir.", {"ashlands": 1, "savanna": 1}, (2,)),
    "pumice": ("Süngertaşı", "volkanik", 1.2, [(134, 126, 112), (188, 180, 164), (218, 211, 196), (242, 238, 228)],
               "Delikli, çok hafif lav taşı.", {"ashlands": 1, "coral_shores": 1}, (4,)),
    "scoria": ("Skorya", "volkanik", 2.0, [(52, 12, 18), (92, 26, 28), (134, 44, 40), (186, 86, 74)],
               "Kabarcıklı, koyu kızıl lav taşı.", {"volcanic": 1, "ashlands": 1}, (4,)),
    "limestone": ("Kireçtaşı", "tortul", 1.8, [(172, 150, 84), (212, 194, 126), (236, 222, 164), (252, 244, 208)],
                  "İçinde deniz kabuğu izleri olan taş.", {"meadow": 1, "coral_shores": 1}, (1,)),
    "dolomite": ("Dolomit", "tortul", 2.0, [(118, 88, 104), (160, 128, 144), (194, 164, 178), (226, 204, 214)],
                 "Morumsu gri dağ taşı.", {"rocky_mountains": 1, "snowy_mountains": 1}, (2,)),
    "travertine": ("Traverten", "tortul", 1.8, [(138, 96, 62), (188, 142, 100), (220, 182, 142), (246, 220, 188)],
                   "Sıcak suların bıraktığı, yatay çizgili taş.", {"waterfall_valley": 1, "forgotten_ruins": 1}, (1,)),
    "chalk": ("Tebeşir", "tortul", 1.2, [(204, 206, 200), (230, 232, 226), (246, 247, 242), (255, 255, 252)],
              "Yumuşak, bembeyaz taş.", {"coral_shores": 1, "meadow": 1}, (1,)),
    "shale": ("Şeyl", "tortul", 1.5, [(40, 32, 28), (66, 54, 48), (94, 80, 72), (130, 114, 104)],
              "İnce ince katmanlı kil taşı.", {"swamp": 1, "deep_mire": 1}, (1,)),
    "flint": ("Çakmaktaşı", "tortul", 2.4, [(56, 30, 10), (100, 60, 22), (148, 98, 42), (222, 180, 116)],
              "Kırılınca keskin kenarlı, bal rengi taş.", {"green_forest": 1, "meadow": 1}, (1,)),
    "gypsum": ("Alçıtaşı", "tortul", 1.1, [(140, 176, 166), (182, 214, 204), (212, 236, 228), (240, 254, 250)],
               "İpeksi, nane yeşili beyaz taş.", {"desert": 1, "savanna": 1}, (2,)),
    "conglomerate": ("Konglomera", "tortul", 2.0, [(88, 70, 54), (128, 104, 82), (166, 140, 112), (204, 180, 150)],
                     "Renkli çakılların birbirine kaynadığı taş.", {"waterfall_valley": 1, "green_forest": 1}, (1,)),
    "marble": ("Mermer", "baskalasim", 2.2, [(176, 178, 196), (218, 220, 232), (240, 241, 248), (255, 255, 255)],
               "Beyaz, altın ve gri damarlı taş.", {"forgotten_ruins": 1, "snowy_mountains": 1}, (2,)),
    "slate": ("Arduvaz", "baskalasim", 2.1, [(26, 42, 78), (42, 66, 112), (64, 94, 146), (108, 140, 188)],
              "Levha levha ayrılan mavi taş.", {"rocky_mountains": 1, "ancient_forest": 1}, (2,)),
    "schist": ("Şist", "baskalasim", 2.1, [(72, 58, 98), (106, 90, 136), (144, 128, 174), (208, 198, 230)],
               "Pul pul parlayan gümüşi mor taş.", {"tundra": 1, "autumn_forest": 1}, (3,)),
    "gneiss": ("Gnays", "baskalasim", 2.5, [(42, 40, 48), (100, 96, 104), (176, 172, 174), (232, 228, 226)],
               "Siyah beyaz bantlı sert taş.", {"tundra": 1, "snowy_mountains": 1}, (3,)),
    "quartzite": ("Kuvarsit", "baskalasim", 2.7, [(168, 92, 116), (214, 138, 158), (242, 180, 194), (255, 222, 228)],
                  "Gül renkli, çok sert taş.", {"blossom_valley": 1, "savanna": 1}, (3,)),
    "serpentine": ("Serpantin", "baskalasim", 2.2, [(8, 60, 50), (20, 98, 78), (44, 140, 108), (128, 206, 166)],
                   "Yılan derisi gibi desenli yeşil taş.", {"tropical_forest": 1, "luminous_forest": 1}, (3,)),
    "red_sandstone": ("Kızıl Kumtaşı", "tortul", 1.6, [(134, 50, 20), (180, 78, 34), (212, 110, 54), (238, 156, 98)],
                      "Kızıl kum katmanlarından taş.", {"red_canyon": 1, "desert": 1}, (1,)),
    "black_marble": ("Siyah Mermer", "baskalasim", 2.3, [(10, 10, 14), (22, 22, 28), (40, 40, 48), (92, 92, 104)],
                     "Parlak siyah, beyaz damarlı taş.", {"starfall_fields": 1, "forgotten_ruins": 1}, (3, 5)),
    "green_marble": ("Yeşil Mermer", "baskalasim", 2.3, [(6, 44, 20), (14, 72, 34), (28, 102, 50), (82, 158, 98)],
                     "Koyu yeşil, beyaz damarlı taş.", {"tropical_forest": 1, "luminous_forest": 1}, (3,)),
    "red_marble": ("Kırmızı Mermer", "baskalasim", 2.3, [(78, 8, 26), (122, 18, 42), (164, 36, 60), (214, 98, 112)],
                   "Bordo, açık damarlı taş.", {"autumn_forest": 1, "blossom_valley": 1}, (3,)),
    "larvikite": ("Larvikit", "volkanik", 2.6, [(34, 44, 60), (56, 70, 90), (82, 100, 124), (136, 172, 214)],
                  "Mavi parıltılı koyu gri taş.", {"tundra": 1, "starfall_fields": 1}, (4,)),
    "syenite": ("Siyenit", "volkanik", 2.4, [(112, 82, 84), (156, 122, 122), (192, 160, 158), (224, 200, 198)],
                "Pembemsi gri, iri taneli taş.", {"dense_forest": 1, "snowy_forest": 1}, (4,)),
    "soapstone": ("Sabuntaşı", "baskalasim", 1.3, [(108, 134, 112), (146, 172, 148), (178, 202, 178), (212, 230, 210)],
                  "Elde kaygan, yumuşak yeşilimsi taş.", {"snowy_forest": 1, "mushroom_forest": 1}, (2,)),
    "eclogite": ("Eklojit", "baskalasim", 2.8, [(34, 70, 24), (58, 104, 40), (88, 142, 60), (140, 190, 104)],
                 "Yeşil üstüne kırmızı benekli, en derin taşlardan.", {"ancient_forest": 1, "swamp": 1}, (5,)),
    "migmatite": ("Migmatit", "baskalasim", 2.6, [(66, 50, 44), (118, 96, 86), (188, 164, 148), (240, 226, 210)],
                  "Dalga dalga açık ve koyu çizgili taş.", {"dense_forest": 1, "rocky_mountains": 1}, (4,)),
    "breccia": ("Breş", "tortul", 2.1, [(84, 56, 44), (134, 94, 74), (178, 134, 108), (218, 182, 154)],
                "Köşeli, renkli iri parçalardan oluşan taş.", {"red_canyon": 1, "mushroom_forest": 1}, (2,)),
}
try:                                                            # Sıva Bloğu: boyanabilen tek yapı bloğu (2026-12-30 04:33)
    from .dye_data import DYES, PLASTER, tones
except ImportError:                                             # çizim araçları bu dosyayı paketsiz okur
    from game.v1043.dye_data import DYES, PLASTER, tones
MAT[PLASTER] = ("Sıva Bloğu", "Sıva", "tas", 1.8, [(196, 196, 194), (226, 226, 222), (244, 244, 240), (255, 255, 253)],
                {"sand": 2, "clay": 1, "gypsum": 1}, 4, "Düz beyaz. Boyayla 16 renge boyanır, su kovasıyla temizlenir.")
for _k, _v in DYES.items():
    MAT["%s_%s" % (PLASTER, _k)] = ("%s Sıva Bloğu" % _v[0], "%s Sıva" % _v[0], "tas", 1.8, tones(_v[1]), None, 0,
                                    "Boyanmış sıva. Su kovasıyla boyası çıkar.")
for _k, _v in STONES31.items():
    MAT[_k] = (_v[0], _v[0], "tas", _v[2], _v[3], None, 0, _v[4] + " Kazmayla çıkarılır.")
METALS = {
    "copper": ("Bakır", "copper_ingot", [(110, 52, 26), (172, 88, 46), (216, 128, 74), (246, 184, 134)]),
    "iron": ("Demir", "iron_ingot", [(78, 82, 96), (128, 134, 148), (172, 178, 190), (222, 226, 234)]),
    "gold": ("Altın", "gold_ingot", [(150, 96, 20), (212, 152, 36), (246, 200, 72), (255, 238, 156)]),
    "amethyst": ("Ametist", "amethyst", [(72, 38, 112), (118, 70, 170), (162, 112, 214), (212, 176, 246)]),
    "diamond": ("Elmas", "diamond", [(38, 118, 138), (76, 176, 194), (130, 222, 232), (204, 250, 252)]),
    "emerald": ("Zümrüt", "emerald", [(14, 92, 54), (32, 142, 82), (72, 190, 116), (150, 234, 176)]),
    "starstone": ("Yıldız Taşı", "starstone", [(110, 96, 56), (168, 150, 90), (214, 198, 132), (255, 246, 196)]),
    "silver": ("Gümüş", "silver_ingot", [(112, 122, 140), (164, 176, 192), (206, 216, 226), (246, 250, 255)]),
    "ruby": ("Yakut", "ruby", [(104, 14, 34), (164, 28, 52), (214, 58, 78), (255, 146, 152)]),
    "sapphire": ("Safir", "sapphire", [(18, 40, 116), (36, 76, 176), (72, 124, 222), (158, 196, 255)]),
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
PAT_MATS.update({_k: (_v[0], _k, None) for _k, _v in STONES31.items()})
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
