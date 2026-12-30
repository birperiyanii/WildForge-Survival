"""1.0.0.4.3 Tarım ve Doğa modu verisi (bağımlılıksız; çizim araçları da okur).

Küçük, bakımsız bir çiftlikle başlanır; Derebahçe kasabası, orman, nehir, göl, sahil, maden ve gizli koru vardır."""

TOWN = "Derebahçe"
Q_NAMES = ("", "Bronz", "Gümüş", "Altın")
Q_MULT = (1.0, 1.25, 1.5, 2.0)
# ---------------------------------------------------------------------------------------- 5 aşama
STAGES = ("Yeni Çiftlik", "Çiftliğin Büyümesi", "Bölgenin Keşfi", "Gelişmiş Çiftlik", "Kasabanın Geleceği")
# aşama i'den i+1'e: [(ölçü, hedef, yazı)]
GOALS = (
    (("harvest", 15, "15 ürün hasat et"), ("met", 6, "6 kasabalıyla tanış"), ("sold", 150, "150 Sikkelik ürün sat")),
    (("build", 2, "Kümes ve bir yapı daha kur"), ("animals", 3, "3 hayvana bak"), ("sold", 900, "Toplam 900 Sikkelik ürün sat")),
    (("bundles", 2, "Topluluk Merkezi'nde 2 oda aç"), ("museum", 8, "Müzeye 8 parça bağışla"), ("depth", 3, "Madenin 3. katına in")),
    (("made", 25, "Makinelerde 25 ürün işle"), ("friends", 4, "4 kişiyle 6 kalbe ulaş"), ("bundles", 5, "5 oda aç")),
)
# ---------------------------------------------------------------------------------------- bölgeler
AREAS = {
    "gol": ("Söğüt Gölü", "Çiftliğin batısı", ("stage", 2)),
    "maden": ("Bakır Sırtı", "Kasabanın kuzeyi, madenin girişi", ("stage", 2)),
    "sahil": ("Deniz Feneri Sahili", "Çiftliğin güneyi", ("bundle", "balik")),
    "bahce": ("Çiçek Bahçesi", "Çiftliğin güneybatısı", ("bundle", "mutfak")),
    "koru": ("Fısıltı Korusu", "Ormanın batı ucu", ("museum", 12)),
}
MINE_BIOMES = ("root_cave", "coal_seams", "crystal_caverns", "magma_chambers", "star_well")
# ---------------------------------------------------------------------------------------- eşyalar
# kimlik: (ad, tür, yığın, değer, yiyecek, su, açıklama)
ITEMS_EV = {
    "ev_duck_egg": ("Ördek Yumurtası", "food", 50, 7, 14, 4, "Ördek verir. Tavuk yumurtasından iri."),
    "ev_star_egg": ("Yıldız Yumurtası", "food", 50, 28, 22, 6, "Yıldız Tavuğu üç günde bir verir. Gece hafifçe parlar."),
    "ev_goat_milk": ("Keçi Sütü", "drink", 20, 9, 8, 26, "Keçiden sağılır. Keçi Peyniri olur."),
    "ev_cloud_wool": ("Bulut Yünü", "resource", 50, 45, 0, 0, "Bulut Koyunu'ndan kırkılır. Tüy kadar hafif."),
    "ev_angora": ("Tavşan Yünü", "resource", 50, 12, 0, 0, "Tüylü tavşandan taranır. İnce Kumaş olur."),
    "ev_truffle": ("Yer Mantarı", "food", 50, 30, 10, 2, "Domuz otlarken toprağın altından bulur."),
    "ev_hay": ("Kuru Ot", "resource", 99, 1, 0, 0, "Hayvan yemi. Otlaktan orakla biçilir ya da satın alınır."),
    "ev_vet": ("Hayvan İlacı", "resource", 20, 18, 0, 0, "Hasta hayvanı iyileştirir."),
    "ev_jam": ("Çiftlik Reçeli", "food", 20, 20, 24, 4, "Reçel Kavanozu'nda bir gece bekler."),
    "ev_pickle": ("Kavanoz Turşusu", "food", 20, 16, 16, 2, "Reçel Kavanozu'nda sebzeden olur."),
    "ev_juice": ("Fıçı Şırası", "drink", 20, 30, 6, 44, "Meyvenin suyu fıçıda dinlenir. Alkolsüzdür."),
    "ev_mayo": ("Mayonez", "food", 20, 12, 14, 0, "Yumurtadan yapılır."),
    "ev_star_mayo": ("Yıldız Kreması", "food", 20, 60, 30, 6, "Yıldız Yumurtası'ndan. Kasabada çok sevilir."),
    "ev_goat_cheese": ("Keçi Peyniri", "food", 20, 24, 26, 2, "Keçi sütünden preslenir."),
    "ev_fine_cloth": ("İnce Kumaş", "material", 50, 40, 0, 0, "Bulut Yünü ya da Tavşan Yünü'nden dokunur."),
    "ev_truffle_oil": ("Yer Mantarı Yağı", "resource", 20, 66, 0, 0, "Yağ Makinesi'nde sıkılır."),
    "ev_ring": ("Söz Yüzüğü", "other", 1, 300, 0, 0, "10 kalplik bir dostuna uzat. Kabul ederse evlenirsiniz."),
    "ev_book": ("Tarif Defteri", "other", 5, 30, 0, 0, "Kullan: bilmediğin bir çiftlik yemeğini öğretir."),
    "ev_medal": ("Şenlik Madalyası", "other", 99, 0, 0, 0, "Şenliklerde kazanılır. Şenlik Dükkânı'nda geçer."),
    "ev_sprinkler1": ("Fıskiye", "placeable", 20, 25, 0, 0, "Her sabah dört yanındaki karoyu sular."),
    "ev_sprinkler2": ("İyi Fıskiye", "placeable", 20, 60, 0, 0, "Her sabah çevresindeki 8 karoyu sular."),
    "ev_sprinkler3": ("Usta Fıskiyesi", "placeable", 20, 130, 0, 0, "Her sabah 5x5 alanı sular."),
    # müze: fosil, antik, tarihî, gizli
    "ev_fos_fern": ("Eğrelti Fosili", "other", 5, 25, 0, 0, "Madenin 1. ve 2. katında topraktan çıkar."),
    "ev_fos_shell": ("Sarmal Kabuk Fosili", "other", 5, 30, 0, 0, "Sahilde ve 3. katta bulunur."),
    "ev_fos_tooth": ("Dev Diş Fosili", "other", 5, 45, 0, 0, "Madenin 4. katında bulunur."),
    "ev_ant_mask": ("Çömlek Maske", "other", 5, 40, 0, 0, "Eski yerleşimden kalma. Ormanda ve madende bulunur."),
    "ev_ant_flute": ("Kemik Kaval", "other", 5, 35, 0, 0, "Üflesen hâlâ ses çıkıyor."),
    "ev_his_key": ("Paslı Kasaba Anahtarı", "other", 5, 30, 0, 0, "Derebahçe'nin ilk kapısının anahtarı."),
    "ev_his_letter": ("Kurucunun Mektubu", "other", 5, 30, 0, 0, "Kasabayı kuran kişinin mektubu."),
    "ev_his_bell": ("Küçük Gemi Çanı", "other", 5, 40, 0, 0, "Fener Sahili'nde batan geminin çanı."),
    "ev_sec_eye": ("Fısıldayan Taş", "other", 5, 80, 0, 0, "Kulağına tutunca koruyu duyarsın."),
    "ev_sec_seed": ("Işıklı Tohum", "other", 5, 90, 0, 0, "Hangi bitkinin tohumu, kimse bilmiyor."),
    "ev_pl_bell": ("Çan Orkidesi", "resource", 20, 22, 0, 0, "Yalnız Çiçek Bahçesi'nde açar."),
    "ev_pl_moon": ("Ay Eğreltisi", "resource", 20, 30, 0, 0, "Yalnız Fısıltı Korusu'nda, gece parlar."),
    "ev_drop": ("Damla Özü", "resource", 99, 5, 0, 0, "Damla yaratıklarından kalır. Hayvan İlacı ve Fıskiye yapılır."),
    # şenlik dükkânı süsleri
    "ev_d_garland": ("Çiçek Kemeri", "placeable", 5, 60, 0, 0, "Çiçek Bayramı süsü."),
    "ev_d_scare": ("Şenlik Korkuluğu", "placeable", 5, 60, 0, 0, "Hasat şenliği süsü."),
    "ev_d_lamp": ("Kâğıt Fener", "placeable", 10, 40, 0, 0, "Gece ışık verir."),
    "ev_d_fish": ("Balık Bayrağı", "placeable", 5, 50, 0, 0, "Rüzgârda dalgalanır."),
    "ev_d_cup": ("Şampiyon Kupası", "placeable", 5, 120, 0, 0, "Bir yarışmayı kazandığını gösterir."),
    "ev_d_snow": ("Kardan Ayı", "placeable", 5, 50, 0, 0, "Kış Işıkları süsü, erimez."),
}
# ---------------------------------------------------------------------------------------- çiftlik hayvanları
# tür: (ad, yapı, fiyat, ürün, kaç günde, yetişme günü, uyku/otlama, görünüşler [(kimlik, ad)])
LIVE = {
    "chicken": ("Tavuk", "coop", 60, "egg", 1, 2, (("white", "Beyaz"), ("red", "Kızıl"), ("black", "Kara"), ("gold", "Altın Tüylü"))),
    "duck": ("Ördek", "coop", 110, "ev_duck_egg", 2, 2, (("white", "Ak"), ("green", "Yeşilbaş"))),
    "rabbit": ("Tüylü Tavşan", "coop", 160, "ev_angora", 3, 3, (("cream", "Krem"), ("grey", "Gri"))),
    "star_hen": ("Yıldız Tavuğu", "coop", 600, "ev_star_egg", 3, 4, (("star", "Yıldızlı"),)),
    "cow": ("İnek", "barn", 260, "bowl_milk", 1, 4, (("pied", "Alaca"), ("brown", "Kızıl"), ("shaggy", "Uzun Tüylü"))),
    "goat": ("Keçi", "barn", 220, "ev_goat_milk", 2, 3, (("white", "Ak"), ("brown", "Kahve"))),
    "sheep": ("Koyun", "barn", 240, "wool", 2, 3, (("white", "Ak"), ("black", "Kara"))),
    "pig": ("Domuz", "barn", 380, "ev_truffle", 2, 4, (("pink", "Pembe"), ("spot", "Benekli"))),
    "cloud_sheep": ("Bulut Koyunu", "barn", 900, "ev_cloud_wool", 3, 5, (("cloud", "Bulut"),)),
}
BREED_ODDS = {"gold": 0.08, "shaggy": 0.15}
PERS = {
    "sakin": ("Sakin", "Mutluluğu yavaş düşer."), "oyuncu": ("Oyuncu", "Okşanınca iki kat sevinir."),
    "obur": ("Obur", "İki kat yem yer, ürünü iri olur."), "urkek": ("Ürkek", "Yağmurda huzursuz olur, sana zor alışır."),
    "sefkatli": ("Şefkatli", "Yanındaki hayvanları da mutlu eder."),
}
LIVE_NAMES = ("Pamuk", "Zeytin", "Fındık", "Karamel", "Boncuk", "Tarçın", "Limon", "Bulut", "Duman", "Çilek", "Kestane", "Papatya",
              "Biber", "Susam", "Minnoş", "Şeker", "Yonca", "Ponpon", "Badem", "Kömür", "Safran", "Nohut", "Lokum", "Çıtır")
# ---------------------------------------------------------------------------------------- çiftlik yapıları
# yapı: (ad, (gen, yük), yer, [(Sikke, malzeme, açıklama)], en az aşama)
BUILD = {
    "house": ("Çiftlik Evi", (4, 2), (0, 11), [
        (0, {}, "Yatak ve küçük bir ocak."),
        (400, {"wood": 80, "stone": 40}, "Mutfak açılır: evde çiftlik yemekleri pişer."),
        (1200, {"wood": 120, "stone": 100, "glass": 8, "iron_ingot": 6}, "İkinci kat. Evlenince eşin buraya taşınır."),
        (3000, {"wood": 200, "stone_brick": 60, "gold_ingot": 4}, "Kiler: yiyecekler evde bozulmaz, uyuyunca canın fazla dolar.")], 1),
    "coop": ("Kümes", (3, 2), (-9, 11), [
        (120, {"wood": 40, "stone": 15}, "4 küçük hayvan."), (400, {"wood": 70, "stone": 40}, "8 küçük hayvan."),
        (1000, {"wood": 100, "stone": 80, "iron_ingot": 4}, "12 küçük hayvan, yemi kendisi dağıtır.")], 1),
    "barn": ("Ahır", (4, 2), (-16, 11), [
        (300, {"wood": 80, "stone": 40}, "4 büyük hayvan."), (900, {"wood": 120, "stone": 80, "iron_ingot": 4}, "8 büyük hayvan."),
        (2200, {"wood": 160, "stone_brick": 60, "steel_ingot": 2}, "Büyük Ahır: 12 hayvan, yemi kendisi dağıtır.")], 2),
    "silo": ("Yem Deposu", (2, 2), (-21, 5), [
        (80, {"stone": 30, "clay": 8}, "100 Kuru Ot alır."), (300, {"stone": 60, "copper_ingot": 4}, "250 Kuru Ot alır.")], 1),
    "hatch": ("Kuluçka Evi", (2, 2), (-21, 0), [
        (250, {"wood": 40, "cloth": 4, "copper_ingot": 3}, "2 yumurta aynı anda ısınır, civciv 2 günde çıkar."),
        (700, {"wood": 60, "iron_ingot": 4}, "4 yumurta, civciv 1 günde çıkar.")], 2),
    "care": ("Bakım Tesisi", (3, 2), (-21, -6), [
        (500, {"wood": 60, "stone": 40, "bandage": 4}, "Hastalık yarıya iner, hayvanlar her sabah temizlenir."),
        (1300, {"stone_brick": 40, "ev_drop": 20}, "Hasta hayvanlar kendiliğinden iyileşir.")], 3),
    "pond": ("Balık Havuzu", (3, 2), (18, -8), [
        (300, {"stone": 50, "clay": 10}, "Seçtiğin balık türü 2 günde bir çoğalır."),
        (900, {"stone_brick": 30, "gold_ingot": 1}, "Her gün balık verir.")], 2),
    "well": ("Sulama Kuyusu", (2, 2), (18, 5), [
        (150, {"stone": 40}, "Sulama Kabı burada dolar."), (600, {"stone": 60, "copper_ingot": 8}, "Her sabah tarlanın yarısını sular."),
        (1600, {"iron_ingot": 10, "gear": 4}, "Her sabah bütün tarlayı sular.")], 1),
    "green": ("Sera", (3, 2), (10, 11), [
        (0, {}, "Topluluk Merkezi'nin Bahçe Odası açar. İçinde her mevsim her ürün yetişir."),
        (1500, {"glass": 20, "iron_ingot": 6}, "Seradaki ürünler %25 hızlı büyür.")], 9),
    "shed": ("Atölye", (3, 2), (17, 11), [
        (350, {"wood": 70, "stone": 30}, "Makineler %15 hızlı çalışır."),
        (1100, {"wood": 80, "iron_ingot": 10, "gear": 4}, "Makineler %30 hızlı çalışır.")], 2),
}
B_CAP = {"coop": (0, 4, 8, 12), "barn": (0, 4, 8, 12), "silo": (30, 100, 250), "hatch": (0, 2, 4)}
FIELD = (-15, -15, 13, 5)                       # tarla alanı (x0, y0, x1, y1)
PASTURE = (-19, 6, -5, 8)                       # hayvanların gezdiği yer: yapıların önü
GREEN = (6, 6, 14, 9)                           # sera içi
# ---------------------------------------------------------------------------------------- makineler
# makine: (ad, tarif, istasyon, {girdi: (çıktı, adet, oyun saati)}, açıklama). Girdi "@fruit" gibi gruplar olabilir
MACH = {
    "ev_barrel": ("Fıçı", {"wood": 20, "copper_ingot": 2}, "carpenter", {"@fruit": ("ev_juice", 1, 20)}, "Meyveden şıra yapar."),
    "ev_jar": ("Reçel Kavanozu", {"glass": 3, "wood": 6, "coal": 2}, "carpenter", {"@fruit": ("ev_jam", 1, 12), "@veg": ("ev_pickle", 1, 12)},
               "Meyveden reçel, sebzeden turşu yapar."),
    "ev_press": ("Peynir Presi", {"wood": 12, "stone": 10, "copper_ingot": 3}, "carpenter",
                 {"bowl_milk": ("cheese", 1, 4), "ev_goat_milk": ("ev_goat_cheese", 1, 5)}, "Sütten peynir yapar."),
    "ev_mayom": ("Mayonez Makinesi", {"wood": 10, "stone": 6, "copper_ingot": 2, "glass": 1}, "carpenter",
                 {"egg": ("ev_mayo", 1, 3), "ev_duck_egg": ("ev_mayo", 2, 4), "ev_star_egg": ("ev_star_mayo", 1, 6)}, "Yumurtadan mayonez yapar."),
    "ev_loomm": ("Dokuma Tezgâhı", {"wood": 25, "rope": 6}, "carpenter",
                 {"wool": ("cloth", 2, 5), "ev_angora": ("ev_fine_cloth", 1, 8), "ev_cloud_wool": ("ev_fine_cloth", 2, 8), "cotton": ("cloth", 1, 5)},
                 "Yün ve pamuktan kumaş dokur."),
    "ev_oilm": ("Yağ Makinesi", {"stone": 20, "iron_ingot": 3, "gear": 1}, "carpenter",
                {"sunflower": ("plant_oil", 2, 6), "olive": ("plant_oil", 1, 5), "corn": ("plant_oil", 1, 8), "ev_truffle": ("ev_truffle_oil", 1, 8)},
                "Ayçiçeği, zeytin, mısır ve yer mantarını sıkar."),
    "ev_ovenm": ("Çiftlik Fırını", {"stone": 30, "clay": 12, "iron_ingot": 1}, "carpenter",
                 {"flour": ("bread", 2, 2), "wheat": ("bread", 1, 3), "potato": ("baked_potato", 1, 2), "corn": ("roasted_corn", 1, 2)},
                 "Hamur ve sebzeyi kendi kendine pişirir."),
    "ev_dryer": ("Kurutucu", {"wood": 14, "cloth": 2, "copper_ingot": 2}, "carpenter",
                 {"@fruit": ("dried_fruit", 2, 8), "mushroom": ("dried_mushroom", 2, 8), "tomato": ("dried_tomato", 2, 8)}, "Kurutur, bozulmaz yapar."),
    "ev_seedm": ("Tohum Makinesi", {"stone": 16, "gold_ingot": 1, "gear": 2}, "carpenter", {"@crop": ("@seed", 3, 4)}, "Üründen 3 tohum çıkarır."),
}
MACH_UP = ((0, {}), (150, {"copper_ingot": 3}), (450, {"iron_ingot": 4, "gear": 1}))       # hız: 1, 1.35, 1.8 ; kapasite 1, 3, 6
MACH_CAP, MACH_SPEED = (1, 3, 6), (1.0, 1.35, 1.8)
SPRINK = {"ev_sprinkler1": ({"copper_ingot": 1, "clay": 1}, 1), "ev_sprinkler2": ({"iron_ingot": 1, "ev_drop": 3}, 2),
          "ev_sprinkler3": ({"gold_ingot": 1, "ev_drop": 8, "amethyst": 1}, 3)}
# ---------------------------------------------------------------------------------------- balıklar
# kimlik: (ad, sular, nadirlik, boy, mevsimler, saatler, hava, değer, açıklama)
FISH_EV = {
    "reed_perch": ("Sazlık Levreği", ("river",), 0, (18, 40), None, (6, 20), None, 5, "Nehirde her gün."),
    "copper_dace": ("Bakır Yanak", ("river",), 1, (15, 32), ("autumn",), (6, 12), None, 12, "Sonbahar sabahları nehirde."),
    "rain_eel": ("Yağmur Yılanbalığı", ("river", "lake"), 1, (40, 90), ("spring", "summer"), None, "rain", 16, "Yalnız yağmurda."),
    "willow_bream": ("Söğüt Çapağı", ("lake",), 0, (20, 45), None, None, None, 6, "Gölde her zaman."),
    "glass_minnow": ("Cam Balık", ("lake",), 2, (5, 11), ("winter",), (8, 16), None, 26, "Kışın gölde, içi görünür."),
    "dusk_tench": ("Alaca Kadife", ("lake",), 1, (25, 55), ("summer",), (18, 24), None, 15, "Yaz akşamları gölde."),
    "fan_flounder": ("Yelpaze Pisi", ("sea",), 0, (18, 40), None, None, None, 8, "Sahilde her zaman."),
    "sail_mackerel": ("Yelkenli Uskumru", ("sea",), 1, (28, 60), ("summer", "autumn"), (6, 18), None, 15, "Yaz ve sonbaharda denizde."),
    "lantern_ray": ("Fener Vatozu", ("sea",), 2, (40, 100), None, (20, 30), None, 34, "Gece denizde ışık saçar."),
    "blind_loach": ("Kör Çöpçü", ("mine",), 1, (8, 18), None, None, None, 14, "Madenin sularında."),
    "river_lord": ("Nehir Beyi", ("river",), 3, (90, 140), ("spring",), (5, 9), None, 180, "Efsane. İlkbahar şafağında köprünün altında."),
    "moon_carp": ("Ay Sazanı", ("lake",), 3, (70, 120), ("autumn",), (21, 30), "clear", 190, "Efsane. Açık sonbahar gecelerinde gölde."),
    "storm_blade": ("Fırtına Kılıcı", ("sea",), 3, (160, 260), ("summer",), None, "rain", 240, "Efsane. Yaz fırtınasında denizde."),
    "ember_cat": ("Kor Yayını", ("mine",), 3, (100, 170), None, None, None, 220, "Efsane. Madenin 4. katında."),
}


def where_fish(i):
    return FISH_EV[i[5:]][8] if i.startswith("fish_") and i[5:] in FISH_EV else ""


LEGEND = ("river_lord", "moon_carp", "storm_blade", "ember_cat")
# ---------------------------------------------------------------------------------------- yaratıklar
# kimlik: (ad, yapı ai, can, hız, koşu, yarıçap, hasar, görme, düşen, açıklama)
MOBS = {
    "ev_jelly": ("Çayır Damlası", "predator", 12, 34, 70, 9, 4, 120, {"ev_drop": 1}, "Madenin ilk iki katında. Zıplayarak gelir."),
    "ev_jelly_ice": ("Kristal Damla", "predator", 20, 32, 74, 9, 6, 130, {"ev_drop": 2, "crystal_shard": 1}, "3. katta, içinde kristal taşır."),
    "ev_jelly_fire": ("Kor Damla", "predator", 26, 38, 84, 9, 8, 140, {"ev_drop": 2, "coal": 2}, "4. katta, dokunduğu yer yanar."),
    "ev_jelly_gold": ("Altın Damla", "prey", 14, 60, 170, 8, 0, 0, {"ev_drop": 6, "gold_ingot": 1}, "Çok nadir. Kaçar, yakalarsan altın düşürür."),
    "ev_flit": ("Tünel Yarasası", "predator", 9, 70, 120, 6, 3, 150, {"leather": 1}, "Alçaktan uçar, sürü gezer."),
    "ev_shade": ("Gölge Gezen", "predator", 24, 40, 92, 9, 8, 150, {"shadow_dirt": 2, "ev_drop": 1}, "5. katta ve geceleri ormanda."),
    "ev_shell": ("Kabuklu Bekçi", "defensive", 40, 22, 60, 11, 9, 0, {"iron_ore": 2, "stone": 3}, "Zırhı kalındır, vurmazsan saldırmaz."),
    "ev_queen": ("Ana Damla", "predator", 160, 30, 78, 20, 12, 200, {"ev_drop": 20, "gold_ingot": 2, "ev_sec_seed": 1}, "Boss. 5. katın dibinde uyur."),
    "ev_spirit": ("Orman Ruhu", "ambient", 3, 40, 40, 6, 0, 0, {}, "Koruda ve sabah ormanda. Yaklaşınca bitki bırakır."),
    "ev_strider": ("Su Gezeri", "prey", 2, 50, 120, 5, 0, 0, {"worm_bait": 1}, "Su kenarında kayar gibi yürür."),
    "ev_moth": ("Fener Pervanesi", "ambient", 1, 45, 45, 5, 0, 0, {}, "Geceleri kasaba fenerlerinin çevresinde."),
    "ev_hopper": ("Yaprak Zıpzıpı", "prey", 3, 46, 130, 6, 0, 0, {"leaves": 2}, "Yalnız sonbaharda, yaprak öbeklerinde."),
}
JELLY = ("ev_jelly", "ev_jelly_ice", "ev_jelly_fire", "ev_jelly_gold", "ev_queen")
MINE_MOBS = {1: (("ev_jelly", 3), ("ev_flit", 1.4)), 2: (("ev_jelly", 2.4), ("ev_flit", 2), ("ev_shell", .3)),
             3: (("ev_jelly_ice", 3), ("ev_shell", .4), ("ev_flit", 1)), 4: (("ev_jelly_fire", 3), ("ev_shell", .4), ("ev_flit", 1)),
             5: (("ev_shade", 3), ("ev_jelly_fire", 1.4), ("ev_shell", .5))}
# ---------------------------------------------------------------------------------------- ustalıklar
SKILLS = {
    "farm": ("Tarım", "item:wheat", (("Bol Hasat", "Hasatta %20 ihtimalle bir ürün fazla"), ("Seçkin Tohum", "Kaliteli ürün şansı +%15")),
             (("Usta Çiftçi", "Ürünler %15 pahalıya satılır"), ("Hızlı Filiz", "Ekinler %15 hızlı büyür"))),
    "live": ("Hayvancılık", "item:egg", (("Şefkat", "Okşayınca bağ iki kat artar"), ("Yemci", "Hayvanlar yarı yem yer")),
             (("Süt ve Yün", "Hayvan ürünleri %20 pahalı"), ("Damızlık", "Yavrular 1 gün erken doğar"))),
    "mine": ("Madencilik", "item:iron_pickaxe", (("Damar Gözü", "Cevherden %25 ihtimalle bir tane fazla"), ("Sağlam Kask", "Madende %20 az hasar")),
             (("Kâşif", "Müze parçası bulma şansı iki kat"), ("Tüccar", "Cevher ve külçe %20 pahalı"))),
    "fish": ("Balıkçılık", "item:fishing_rod", (("Sabır", "Balık %25 çabuk vurur"), ("Yem Ustası", "Yem harcanmayabilir (%50)")),
             (("Balık Pazarı", "Balıklar %25 pahalı"), ("Efsane Avcısı", "Efsane balık şansı iki kat"))),
    "forage": ("Toplayıcılık", "item:berry", (("Keskin Göz", "Yabani bitkiden %25 ihtimalle bir tane fazla"), ("Oduncu", "Ağaçtan 2 odun fazla")),
               (("Botanikçi", "Topladıkların Gümüş kalite olur"), ("İzci", "Ormanda %10 hızlı yürürsün"))),
    "fight": ("Savaş", "item:iron_sword", (("Güç", "Hasar +%10"), ("Dayanıklı", "Alınan hasar -%10")),
              (("Damla Avcısı", "Damla Özü iki kat düşer"), ("Atılgan", "Öldürünce 5 can kazanırsın"))),
    "craft": ("Üretim", "item:rope", (("Hızlı El", "Makineler %15 hızlı"), ("Tutumlu", "Yükseltmeler %15 ucuz")),
              (("Zanaat Ustası", "Makine ürünleri %25 pahalı"), ("Kaliteci", "Makine ürünü bir kalite yüksek çıkar"))),
}
XP_LV = (0, 30, 80, 160, 280, 450, 680, 980, 1360, 1840, 2450)
