"""1.0.0.4.2 doğal yapılar: her biyoma köyler dışında 8 tür (kullanıcı: "her biyomda köyler dışında en az 3 tane" +
"5" ekstra; "Seed e göre random oluşacak"). 24 yüzey + 28 maden biyomu.

Satır: ad | yerleşim | baş parça | yan parça. Yerleşimler sites.py LAYOUTS'ta, parçalar tools/make_v1042_objs.py'de.
Renkler: (malzeme, süs, ışık); Yuva Taşı örneklerinde onaylanan biyom renkleriyle aynı aile."""

# biyom: (malzeme, süs, ışık)
PAL = {
    "green_forest": ((138, 112, 84), (98, 178, 72), (110, 236, 110)),
    "meadow": ((190, 180, 130), (150, 204, 84), (250, 220, 80)),
    "dense_forest": ((104, 98, 78), (54, 128, 62), (84, 200, 118)),
    "autumn_forest": ((158, 100, 68), (236, 122, 48), (255, 160, 60)),
    "desert": ((226, 184, 118), (246, 222, 160), (255, 176, 60)),
    "snowy_forest": ((166, 204, 232), (250, 252, 255), (100, 176, 255)),
    "snowy_mountains": ((164, 174, 192), (245, 250, 255), (150, 224, 255)),
    "swamp": ((112, 118, 84), (96, 138, 88), (168, 216, 72)),
    "rocky_mountains": ((150, 144, 136), (110, 134, 92), (224, 158, 98)),
    "tropical_forest": ((120, 134, 88), (62, 178, 82), (255, 110, 170)),
    "savanna": ((206, 168, 100), (184, 164, 80), (255, 196, 70)),
    "tundra": ((168, 180, 176), (226, 236, 234), (150, 222, 240)),
    "volcanic": ((84, 70, 92), (255, 112, 48), (255, 104, 40)),
    "mushroom_forest": ((150, 118, 160), (214, 74, 96), (212, 140, 255)),
    "ancient_forest": ((122, 94, 64), (92, 122, 62), (150, 232, 130)),
    "luminous_forest": ((78, 104, 130), (130, 240, 226), (130, 255, 236)),
    "ashlands": ((128, 122, 126), (92, 86, 90), (255, 150, 86)),
    "blossom_valley": ((176, 200, 148), (255, 158, 206), (255, 132, 206)),
    "red_canyon": ((198, 104, 70), (232, 160, 102), (255, 180, 88)),
    "coral_shores": ((234, 214, 168), (255, 148, 136), (255, 138, 126)),
    "deep_mire": ((84, 98, 82), (78, 112, 86), (130, 212, 150)),
    "forgotten_ruins": ((172, 166, 146), (142, 158, 104), (230, 210, 130)),
    "waterfall_valley": ((138, 160, 150), (112, 184, 128), (90, 200, 255)),
    "starfall_fields": ((112, 112, 158), (206, 206, 255), (255, 242, 150)),
    # ---- maden katları
    "root_cave": ((116, 92, 68), (110, 150, 74), (180, 228, 110)),
    "seep_pools": ((112, 134, 134), (128, 206, 196), (130, 228, 210)),
    "bug_nests": ((146, 114, 80), (214, 200, 156), (230, 210, 76)),
    "clay_tunnels": ((190, 126, 94), (224, 170, 128), (246, 180, 130)),
    "underground_garden": ((106, 128, 92), (238, 130, 206), (255, 208, 130)),
    "coal_seams": ((82, 80, 88), (120, 116, 122), (255, 150, 56)),
    "stalactite_forest": ((152, 150, 160), (208, 208, 218), (188, 208, 244)),
    "echo_canyon": ((136, 124, 146), (170, 150, 196), (206, 170, 255)),
    "salt_cave": ((226, 214, 220), (255, 255, 255), (255, 188, 208)),
    "rust_gallery": ((146, 104, 80), (204, 102, 54), (244, 150, 70)),
    "fossil_gallery": ((186, 166, 134), (232, 222, 190), (234, 224, 186)),
    "underground_river": ((98, 120, 142), (112, 184, 230), (90, 180, 255)),
    "spider_webs": ((104, 98, 104), (232, 232, 238), (214, 74, 74)),
    "mist_corridor": ((140, 150, 160), (208, 218, 228), (224, 234, 244)),
    "silent_lake": ((92, 114, 136), (146, 196, 224), (156, 224, 255)),
    "magma_chambers": ((112, 72, 64), (255, 146, 50), (255, 122, 40)),
    "shadow_pits": ((70, 60, 90), (128, 80, 206), (178, 104, 255)),
    "bone_yard": ((154, 144, 130), (238, 232, 216), (234, 226, 206)),
    "acid_lakes": ((106, 126, 80), (168, 240, 70), (186, 255, 72)),
    "petrified_forest": ((154, 152, 140), (120, 122, 110), (188, 208, 160)),
    "star_well": ((72, 78, 128), (190, 190, 255), (255, 250, 184)),
    "obsidian_keep": ((72, 60, 92), (134, 92, 176), (206, 112, 255)),
    "molten_core": ((130, 70, 52), (255, 178, 50), (255, 206, 70)),
    "diamond_cliffs": ((110, 134, 158), (206, 250, 255), (176, 250, 255)),
    "ancient_vent": ((86, 60, 60), (255, 100, 32), (255, 76, 32)),
    "crystal_caverns": ((112, 124, 160), (150, 220, 250), (130, 220, 255)),
    "frozen_caverns": ((158, 198, 226), (244, 250, 255), (120, 196, 255)),
    "mushroom_caverns": ((132, 106, 142), (206, 84, 116), (196, 130, 255)),
}

_S = """
green_forest
Yosunlu Taş Çember|ring|rune|stump
Oduncu Kulübesi Harabesi|house|stump|pots
Kovuk Çınar|giant|bigtree|shroomlet
Kök Kemeri|gate|rootarch|rubble
Avcı Barınağı|camp|tent|firepit
Unutulmuş Kuyu|plaza|well|pillar_low
Orman Nöbetçisi|terrace|statue|pillar
Yaban Arısı Korusu|garden|hive|flower
meadow
Çiçek Çemberi|ring|bloom|flower
Yel Bayrakları|road|flags|rubble
Çoban Kulübesi|house|cart|pots
Güneş Saati|plaza|sundial|pillar_low
Arıcı Bahçesi|garden|hive|flower
Dilek Kuyusu|terrace|well|lantern
Devrik Kervan|wreck|cart|crate
Rüzgâr Taşları|spiral|rune|flower
dense_forest
Sarmaşık Kapı|gate|vines|rubble
Gölge Yazıtı|terrace|monolith|pillar
Kaybolmuş Keşişhane|house|shelf|lantern
Diken Labirenti|maze|idol|rubble
Dev Kök Salonu|giant|rootarch|stump
Kurt İni|nest|skull|bone
Ağaç Halkı Totemi|ring|totem|firepit
Yosunlu Mezarlık|rows|grave|lantern
autumn_forest
Kızıl Yaprak Kapısı|gate|arch|leaf
Hasat Alanı|garden|cart|pots
Eski Değirmen|tower|gears|crate
Kovuk Akçaağaç|giant|bigtree|stump
Rüzgâr Çanı|terrace|bell|pillar_low
Orman Mezarlığı|rows|grave|leaf
Yaprak Sarmalı|spiral|rune|leaf
Kışlık Kiler|shelter|pots|crate
desert
Kumtaşı Dikilitaş|plaza|obelisk|pillar_low
Gömülü Sfenks|giant|head|pots
Kervansaray Harabesi|house|well|pots
Sütunlu Yol|road|statue|pillar
Kum Mezarı|rows|coffin|pots
Vaha Havuzu|pool|fountain|flower
Dev Kaburga|giant|ribs|bone
Göçebe Kampı|camp|tent|pots
snowy_forest
Buz Kemeri|gate|arch|ice
Donmuş Avcı Kulübesi|house|firepit|crate
Kar Çemberi|ring|rune|ice
Buz Sarkıtı Korusu|cluster|spire|ice
Kutup Gözcü Kulesi|tower|lantern|crate
Mamut Dişleri|giant|tusks|bone
Donmuş Çeşme|plaza|fountain|pillar_low
Kızak Enkazı|wreck|cart|crate
snowy_mountains
Zirve Sunağı|terrace|altar|pillar
Dağcı Kampı|camp|tent|flags
Buzul Kapısı|gate|arch|ice
Donmuş Muhafızlar|road|statue|pillar
Kartal Yuvası|nest|nest|bone
Çığ Altındaki Kule|tower|bell|rubble
Buz Kristali Tepesi|cluster|crystal|ice
Rüzgâr Bayrakları|ring|flags|pillar_low
swamp
Kazık Ev|house|cage|pots
Bataklık Cadısının Kazanı|ring|kiln|shroomlet
Batık Kayık|wreck|boat|rubble
Kurbağa Totemi|terrace|totem|lantern
Sazlık Labirenti|maze|idol|flower
Hayalet Fenerler|road|well|lantern
Kök Adacığı|giant|rootarch|shroomlet
Çamur Mezarlar|rows|grave|bone
rocky_mountains
Dolmen|plaza|dolmen|rubble
Dağ Kemeri|gate|arch|rubble
Eski Taş Ocağı|pit|cart|crate
Gözcü Kulesi|tower|flags|crate
Kaya Yazıtları|road|monolith|pillar_low
Keçi Ağılı|house|well|rubble
Bazalt Sütunlar|cluster|columns|rubble
Mağara Ayısı İni|nest|skull|bone
tropical_forest
Sarmaşıklı Piramit|terrace|idol|pillar
Taş Başlar|road|head|rubble
Orkide Bahçesi|garden|bloom|flower
Maymun Köprüsü|gate|vines|pots
Kayıp Kâşif Kampı|camp|tent|crate
Jaguar Sunağı|ring|altar|totem
Dev Kapok|giant|bigtree|shroomlet
Papağan Kafesi|house|cage|flower
savanna
Termit Kaleleri|cluster|mound|rubble
Fil Mezarlığı|giant|tusks|bone
Aslan Kayası|nest|skull|bone
Avcı Totemleri|ring|totem|firepit
Kurumuş Su Kuyusu|plaza|well|pots
Göç Yolu Taşları|road|rune|pillar_low
Kabile Kampı|camp|tent|totem
Akasya Çardağı|garden|vines|pots
tundra
İnuksuk Halkası|ring|dolmen|rubble
Mamut Kemikleri|giant|ribs|bone
Buz Kulübe|shelter|firepit|ice
Kutup Işığı Taşı|terrace|star|pillar_low
Terk Edilmiş Kızak|wreck|cart|crate
Donmuş Mezarlar|rows|coffin|ice
Rüzgâr Kırıcı|wall|flags|crate
Liken Sarmalı|spiral|rune|ice
volcanic
Lav Kapısı|gate|arch|ember
Obsidyen Dikilitaş|plaza|obelisk|ember
Kor Demirhanesi|house|kiln|crate
Bazalt Tarak|cluster|columns|ember
Ateş Taşı Çemberi|ring|brazier_on|ember
Ejder Kafatası|giant|skull|bone
Kükürt Bacası|pool|geyser|ember
Kül Muhafızı|terrace|statue|brazier_on
mushroom_forest
Peri Halkası|ring|bigshroom|shroomlet
Şapkalı Ev|giant|bigshroom|pots
Spor Kuyusu|pool|well|shroomlet
Miselyum Sunağı|terrace|altar|shroomlet
Koza Korusu|cluster|cocoon|shroomlet
Mantar Labirenti|maze|idol|shroomlet
Salyangoz Yolu|spiral|shell|shroomlet
Simyacı Kulübesi|house|shelf|pots
ancient_forest
Bilge Ağaç|giant|bigtree|rune
Kadim Kök Kapısı|gate|rootarch|rune
Druid Çemberi|ring|monolith|rune
Unutulmuş Kütüphane|house|shelf|lantern
Orman Tahtı|terrace|throne|stump
Fısıldayan Taşlar|spiral|rune|flower
Ruh Pınarı|pool|fountain|flower
Yıkık Köprü Ayakları|road|statue|pillar
luminous_forest
Işık Pınarı|pool|fountain|shroomlet
Parlayan Koza|nest|cocoon|shroomlet
Ay Kapısı|gate|arch|glow
Ateş Böceği Fenerleri|road|orrery|lantern
Işıl Mantar Salonu|giant|bigshroom|glow
Kristal Bahçe|garden|crystal|glow
Işık Halkı Sunağı|terrace|star|pillar
Gece Çiçeği Halkası|ring|bloom|glow
ashlands
Kül Altında Kalan Ev|house|firepit|pots
Kavrulmuş Çan|terrace|bell|rubble
Yanık Orman Yolu|road|totem|pillar_low
Kemik Tarlası|giant|ribs|bone
Kor Ocağı|ring|kiln|ember
Taşlaşmış Kervan|wreck|cart|bone
Kül Mezarları|rows|coffin|ember
Çatlak Dikilitaş|plaza|obelisk|rubble
blossom_valley
Kiraz Kapısı|gate|vines|flower
Bahar Çeşmesi|plaza|fountain|flower
Kelebek Bahçesi|garden|bloom|flower
Çay Evi|house|pots|lantern
Taç Yaprak Sarmalı|spiral|sundial|flower
Aşıklar Tahtı|terrace|throne|flower
Bal Peteği Kayası|giant|hive|flower
Çiçekli Kemerler|road|bloom|vines
red_canyon
Kızıl Kemer|gate|arch|rubble
Kaya Oyma Ev|house|kiln|pots
Kartal Totemi|terrace|totem|firepit
Eski Altın Ocağı|pit|cart|crate
Rüzgâr Oyması Kuleler|cluster|spire|rubble
Haydut Sığınağı|shelter|cage|crate
Şimşek Taşı|ring|monolith|pillar_low
Güneş Aynası|plaza|lens|pillar_low
coral_shores
Batık Kadırga|giant|wreckship|crate
Deniz Kabuğu Sunağı|terrace|shell|coral
Mercan Kemeri|gate|arch|coral
Kumdan Kale|tower|flags|pots
Balıkçı Barakası|house|boat|crate
Gelgit Havuzu|pool|clam|coral
Eski İskele|road|anchor|mooring
Mercan Bahçesi|garden|coral|shell
deep_mire
Batık Tapınak Taşları|ring|statue|pillar_low
Cadı Kulübesi|house|cage|shroomlet
Sülük Havuzu|pool|idol|bone
Asılı Kozalar|cluster|cocoon|rubble
Boğulmuş Çan|terrace|bell|lantern
Kara Kök Labirenti|maze|coffin|rubble
Hortlak Mezarlığı|rows|grave|lantern
Çürük Tekne|wreck|boat|bone
forgotten_ruins
Yıkık Saray|house|throne|pillar
Kadim Rasathane|terrace|orrery|pillar
Sütunlu Meydan|plaza|statue|pillar
Taş Kütüphane|tower|shelf|pots
Dişli Atölyesi|pit|gears|crate
Zafer Takı|gate|arch|pillar
Unutulmuş Kral Mezarı|rows|coffin|pillar_low
Kum Saati Salonu|maze|hourglass|pillar_low
waterfall_valley
Çağlayan Sunağı|pool|altar|flower
Yosunlu Köprü Kapısı|gate|arch|rubble
Su Değirmeni|tower|gears|crate
Gökkuşağı Aynası|terrace|lens|pillar_low
Kaynak Çemberi|ring|fountain|flower
Kaya Bahçesi|garden|dolmen|flower
Nehir Bekçileri|road|statue|pillar
Balıkçıl Yuvası|nest|nest|flower
starfall_fields
Göktaşı Çemberi|ring|star|pillar_low
Yıldız Gözlemevi|tower|orrery|lens
Düşen Yıldız Çukuru|pit|star|rubble
Gök Haritası|plaza|sundial|star
Yıldız Tozu Kapısı|gate|arch|glow
Kuyruklu Yıldız Sarmalı|spiral|star|glow
Kâhin Çadırı|camp|tent|lens
Ay Taşı Tahtı|terrace|throne|glow
root_cave
Kök Düğümü|giant|rootarch|shroomlet
Köklerin Yuttuğu Ev|house|stump|pots
Dolaşık Kökler|maze|idol|rubble
Kök Örgülü Kapı|gate|vines|rubble
Yeraltı Fidanlığı|garden|bloom|shroomlet
Köstebek Yuvası|nest|nest|bone
Kovuk Kütük|terrace|stump|lantern
Kök Totemi|ring|totem|rubble
seep_pools
Damla Çeşmesi|pool|fountain|rubble
Nem Taşları|ring|rune|shroomlet
Kireç Terasları|spiral|geyser|rubble
Sızıntı Sunağı|terrace|altar|pillar_low
Eski Sarnıç|plaza|well|pillar
Semender Yuvası|nest|nest|flower
Su Kemeri|gate|arch|rubble
Batık Kiler|house|pots|crate
bug_nests
Böcek Kulesi|cluster|mound|rubble
Kraliçe Odası|terrace|cocoon|mound
Petek Duvarları|maze|hive|rubble
Koza Mahzeni|rows|cocoon|bone
Dev Kabuk|giant|shell|bone
Terk Edilmiş Kazı|pit|cart|crate
Yumurta Çukuru|nest|nest|rubble
Böcek Avcısı Kampı|camp|tent|cage
clay_tunnels
Çömlekçi Atölyesi|house|kiln|pots
Kil Heykeller|road|statue|pots
Kırık Testiler|garden|pots|pot
Kil Ocağı|pit|cart|pots
Kil Fırını Çemberi|ring|kiln|pot
Kabartma Duvar|wall|idol|pots
Kil Mezar Odası|rows|coffin|pot
Kil Kapı|gate|arch|pot
underground_garden
Işık Bahçesi|garden|bloom|shroomlet
Çiçekli Kuyu|plaza|well|flower
Sarmaşık Çardak|gate|vines|flower
Bahçıvanın Evi|house|shelf|flower
Peri Çeşmesi|pool|fountain|flower
Dev Mantar Gölgesi|giant|bigshroom|flower
Çiçek Sarmalı|spiral|bloom|flower
Bahçe Bekçisi|terrace|statue|flower
coal_seams
Madenci Kulübesi|house|firepit|crate
Kömür Ocağı|pit|cart|crate
Eski Kazan Dairesi|terrace|gears|kiln
Göçük Anıtı|rows|grave|lantern
Kömür Kemeri|gate|arch|rubble
Fener Yolu|road|monolith|lantern
Kor Fırınlar|ring|kiln|rubble
Mola Kampı|camp|tent|lantern
stalactite_forest
Taş Diken Korusu|cluster|spire|rubble
Damlataş Kapısı|gate|arch|rubble
Dikit Tahtı|terrace|throne|spire
Taş Org|giant|columns|rubble
Yarasa Kovuğu|nest|skull|bone
Sarkıt Labirenti|maze|monolith|rubble
Damla Halkası|ring|spire|pillar_low
Mağaracı Kampı|camp|tent|crate
echo_canyon
Yankı Çanı|terrace|bell|pillar
Fısıltı Halkası|ring|monolith|pillar_low
Rüzgâr Borusu|road|spire|flags
Kayıp Köprübaşı|wall|statue|rubble
Ses Taşı Sarmalı|spiral|rune|rubble
Uçurum Gözetleme|tower|lens|crate
Yankı Kapısı|gate|arch|rubble
Kanyon Mezarları|rows|coffin|bone
salt_cave
Tuz Sütunları|road|obelisk|pillar
Tuz Heykeli|terrace|statue|salt
Tuz Ocağı|pit|cart|crate
Pembe Kristal Bahçe|garden|crystal|salt
Tuz Kapısı|gate|arch|salt
Tuzcu Barakası|house|pots|crate
Tuz Çiçeği Halkası|ring|crystal|salt
Kurumuş Göl|pool|shell|salt
rust_gallery
Paslı Makine|giant|gears|crate
Eski Demirhane|house|kiln|crate
Hurda Yığını|cluster|gears|rubble
Kırık Asansör|tower|gears|crate
Çark Yolu|road|gears|lantern
Madenci Mezarlığı|rows|grave|lantern
Paslı Kafes|ring|cage|rubble
Araba Deposu|wreck|cart|crate
fossil_gallery
Dev Sürüngen İskeleti|giant|ribs|bone
Sarmal Kabuk Duvarı|wall|fossil|bone
Fosil Çemberi|ring|fossil|bone
Kazı Kampı|camp|tent|crate
Dev Kafatası|nest|skull|bone
Fosil Sergisi|rows|fossil|pillar_low
Diş Kapısı|gate|tusks|bone
Taş Yumurtalar|garden|nest|bone
underground_river
Batık Sal|wreck|boat|crate
Taş Rıhtım|road|anchor|mooring
Nehir Sunağı|pool|altar|pillar
Su Çarkı|terrace|gears|rubble
Köprü Ayağı|gate|arch|rubble
Balıkçı Mağarası|shelter|firepit|crate
Akıntı Taşları|spiral|rune|rubble
Kayıkçı Evi|house|boat|pots
spider_webs
Ağ Salonu|cluster|webpost|bone
Ağa Düşen Kervan|wreck|cart|webpost
Koza Deposu|rows|cocoon|bone
Ağ Labirenti|maze|coffin|webpost
Örümcek Kraliçe Tahtı|terrace|throne|webpost
Ağlı Kapı|gate|webpost|bone
Yumurta Yuvası|nest|nest|webpost
Kayıp Kâşif|house|skull|webpost
mist_corridor
Sis Feneri|tower|lantern|rubble
Sis Kapısı|gate|arch|lantern
Kaybolan Yol|road|statue|lantern
Hayalet Çemberi|ring|coffin|lantern
Buhar Bacaları|cluster|geyser|rubble
Sessiz Çan|terrace|bell|pillar_low
Sis Labirenti|maze|hourglass|rubble
Yolcu Mezarları|rows|grave|bone
silent_lake
Göl Aynası|plaza|lens|pillar_low
Su Altı Merdivenleri|pool|statue|pillar
Taş Nilüfer|garden|bloom|rubble
Kayık Mezarlığı|rows|boat|bone
Dalgın Heykel|terrace|head|pillar_low
Sessizlik Halkası|ring|fountain|pillar_low
İnci Oyuğu|nest|clam|shell
Göl Kapısı|gate|arch|rubble
magma_chambers
Magma Demirhanesi|house|kiln|ember
Kor Sunağı|terrace|altar|brazier_on
Lav Bacaları|cluster|geyser|ember
Ateş Kapısı|gate|arch|brazier_on
Yanık Zırhlılar|road|statue|brazier_on
Obsidyen Çember|ring|obelisk|ember
Isı Kuyusu|pool|well|ember
Dökümhane|pit|gears|crate
shadow_pits
Gölge Kapısı|gate|arch|bone
Karanlık Ayna|terrace|lens|pillar
Göz Taşları|ring|head|pillar_low
Kayıp Zindan|house|cage|bone
Gölge Labirenti|maze|idol|bone
Boşluk Sarmalı|spiral|monolith|rubble
Işıksız Fenerler|road|coffin|brazier
Fısıltı Kuyusu|plaza|well|bone
bone_yard
Kemik Kapı|gate|tusks|bone
Kemik Taht|terrace|throne|bone
Dev Göğüs Kafesi|giant|ribs|bone
Kafatası Yığını|cluster|skull|bone
Eski Mezarlık|rows|grave|bone
Kemik Halka|ring|skull|bone
Mezarcı Kulübesi|house|coffin|bone
Ruh Çanı|plaza|bell|lantern
acid_lakes
Eriyen Heykeller|road|statue|rubble
Asit Kuyusu|pool|well|bone
Zehir Laboratuvarı|house|shelf|pots
Yeşil Gayzer|ring|geyser|shroomlet
Aşınmış Kemer|gate|arch|rubble
Zehirli Koza|nest|cocoon|bone
Simyacı Mezarı|rows|coffin|pots
Sarı Sis Kulesi|tower|cage|crate
petrified_forest
Taş Ağaç|giant|bigtree|rubble
Taşlaşmış Kök|gate|rootarch|rubble
Taşlaşmış Köy|house|statue|pots
Taş Kütükler|garden|stump|rubble
Zamanın Taşı|terrace|hourglass|pillar_low
Taş Mantarlar|ring|bigshroom|rubble
Taşlaşmış Yuva|nest|nest|bone
Fosil Orman Yolu|road|totem|fossil
star_well
Yıldız Kuyusu Ağzı|pool|well|glow
Gök Küresi|terrace|orrery|pillar
Yıldız Taşı Halkası|ring|star|glow
Takımyıldız Zemini|garden|star|glow
Yıldız Kapısı|gate|arch|glow
Kayıp Gözlemci|house|lens|shelf
Işık Dikilitaşı|plaza|obelisk|glow
Yıldız Tozu Sarmalı|spiral|crystal|glow
obsidian_keep
Kara Kale Kapısı|gate|arch|brazier_on
Obsidyen Taht|terrace|throne|brazier_on
Siyah Cam Kule|tower|crystal|crate
Şövalye Mezarları|rows|coffin|brazier
Silah Deposu|house|cage|crate
Kara Duvar|wall|monolith|brazier
Cam Bahçe|garden|crystal|rubble
Mühür Çemberi|ring|rune|brazier_on
molten_core
Çekirdek Sunağı|terrace|altar|brazier_on
Erimiş Dişliler|giant|gears|ember
Lav Çeşmesi|pool|fountain|ember
Kor Dikenleri|cluster|spire|ember
Demirci Devler|road|head|brazier_on
Eriyen Kapı|gate|arch|ember
Ateş Yumurtaları|nest|nest|ember
Volkan Örsü|ring|kiln|ember
diamond_cliffs
Elmas Taç|ring|crystal|glow
Buzul Cam Kapı|gate|arch|glow
Elmas Ocağı|pit|cart|crate
Işık Kırıcı|plaza|lens|glow
Prizma Bahçesi|garden|crystal|glow
Uçurum Kulesi|tower|star|crate
Kristal Taht|terrace|throne|crystal
Parıltılı Dikitler|cluster|spire|glow
ancient_vent
Kadim Baca|pool|geyser|ember
Kül Tahtı|terrace|throne|ember
Ejder Kemikleri|giant|ribs|bone
Volkan Kapısı|gate|tusks|ember
Ateş Yazıtları|road|monolith|brazier_on
Son Demirhane|house|kiln|crate
Kor Halkası|ring|brazier_on|ember
Magma Mezarları|rows|coffin|ember
crystal_caverns
Dev Jeot|giant|crystal|glow
Kristal Kapı|gate|arch|glow
Prizma Halkası|ring|crystal|glow
Billur Sarmalı|spiral|crystal|rubble
Kristal Ocağı|pit|cart|crate
Işık Merceği|terrace|lens|glow
Billur Yolu|road|obelisk|glow
Kristalci Evi|house|shelf|crate
frozen_caverns
Donmuş Çağlayan|pool|fountain|ice
Donmuş Taht Odası|house|throne|pillar
Buz Dikitleri|cluster|spire|ice
Donmuş Şövalyeler|road|statue|ice
Buzdaki Canavar|giant|skull|ice
Buz Kapısı|gate|arch|ice
Kırağı Halkası|ring|crystal|ice
Donmuş Mezar Odası|rows|coffin|ice
mushroom_caverns
Mantar Katedrali|giant|bigshroom|shroomlet
Spor Bacaları|cluster|geyser|shroomlet
Miselyum Kapısı|gate|vines|shroomlet
Mantarcı Kulübesi|house|pots|shroomlet
Mor Şapka Halkası|ring|bigshroom|glow
Kurbağa Tahtı|terrace|throne|shroomlet
Spor Yuvası|nest|cocoon|shroomlet
Parlak Mantar Yolu|road|bigshroom|glow
"""


def _parse():
    out, cur = {}, None
    for ln in _S.strip().split("\n"):
        if "|" in ln:
            nm, lay, cen, side = ln.split("|")
            out[cur].append((nm, lay, cen, side))
        else:
            cur = ln.strip()
            out[cur] = []
    return out


STRUCTS = _parse()
SURFACE = tuple(list(PAL)[:24])
