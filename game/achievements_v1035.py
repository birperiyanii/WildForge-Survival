"""v1.0.0.3.5 (v1.0.0 Final PDF §10, v1.0.1 PDF): yeni sistemler için istatistik ve başarımlar.

progress.STAT_NAMES ve progress.ACH listesine içe aktarılırken eklenir (progress.py'ye dokunmadan). Biçim aynıdır:
(kimlik, kategori, ad, açıklama, istatistik, eşik, ödül). Çok oyunculu dünyada istatistik ve başarımlar kişiseldir
(her oyuncunun kendi kaydında); köy gelişimi ve dünya olayları gibi ortak ilerleme dünya kaydındadır."""

from . import progress

NEW_STATS = {
    "special_caves": ("Keşfedilen özel mağara", ""),
    "cave_creatures": ("Görülen yeraltı canlısı türü", ""),
    "crane_lifts": ("Vinç kullanımı", ""),
    "cleaned": ("Temizlenen kirlilik", ""),
    "wild_camps": ("Toplanan terk edilmiş kamp", ""),
    "boss_areas": ("Bulunan boss alanı", ""),
    "collections": ("Tamamlanan koleksiyon görevi", ""),
    "village_quests": ("Köy gelişim görevi", ""),
}
NEW_ACH = [
    ("cave_s1", "Keşif", "Mağara Bilimci", "3 farklı özel mağara türü keşfet", "special_caves", 3,
     {"items": {"torch": 10}}),
    ("cave_s2", "Keşif", "Derinlerin Haritacısı", "8 farklı özel mağara türü keşfet", "special_caves", 8,
     {"items": {"miner_lantern": 1}}),
    ("fauna_1", "Canlılar", "Karanlığın Sakinleri", "6 yeraltı canlısı türü gör", "cave_creatures", 6, {}),
    ("crane_1", "İnşa", "Vinç Ustası", "Vinci 20 kez kullan", "crane_lifts", 20, {"items": {"rope": 5}}),
    ("clean_1", "Hayatta kalma", "Doğanın Bekçisi", "100 birim kirlilik temizle", "cleaned", 100,
     {"items": {"sapling": 5}}),
    ("camp_w1", "Keşif", "Eski Yolların İzi", "5 terk edilmiş kamp topla", "wild_camps", 5, {"items": {"camp_kit": 1}}),
    ("boss_a1", "Savaş", "Tehlike Avcısı", "3 boss alanı bul", "boss_areas", 3, {}),
    ("col_q1", "Koleksiyon", "Set Tamamlayıcı", "3 koleksiyon görevi bitir", "collections", 3, {"items": {"coin": 40}}),
    ("vill_q1", "Köy", "Köyün Mimarı", "5 köy gelişim görevi bitir", "village_quests", 5, {}),
]


def register():
    for k, v in NEW_STATS.items():
        progress.STAT_NAMES.setdefault(k, v)
    known = {a[0] for a in progress.ACH}
    for a in NEW_ACH:
        if a[0] not in known:
            progress.ACH.append(a)
            progress.ACH_BY_ID[a[0]] = a


register()
