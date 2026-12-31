"""0.0.6 Beta — beş temel oyun modu. Kurallar tek yerde tanımlanır; oyun sistemleri
yalnızca Game.rules sözlüğünü okur, böylece modlar arasında kural sızıntısı olmaz."""

BASE = {
    "permadeath": False,     # ölüm kalıcı mı
    "hostile": True,         # saldırgan canlılar var mı
    "needs": True,           # açlık/susuzluk/sıcaklık/hastalık baskısı
    "hunger": 1.0,           # ihtiyaç azalma çarpanları
    "thirst": 1.0,
    "enemy_dmg": 1.0,        # düşman hasarı
    "enemy_hp": 1.0,         # düşman canı
    "detect": 1.0,           # düşmanların fark etme mesafesi
    "night_ext": 0.0,        # gecenin her iki uçtan uzaması (gün kesri)
    "scarcity": 0.0,         # doğal kaynakların yok olma oranı
    "extra_wolves": 0,
    "escalation": 0.0,       # her gün düşman gücüne eklenen oran
    "creative": False,       # ücretsiz üretim ve inşa, bütün tarifler
    # v0.6.0 dünya kuralları / zorluk
    "creature_mult": 1.0,    # canlı yoğunluğu
    "weather_mult": 1.0,     # hava olaylarının sıklığı
    "seasons": True,         # mevsim döngüsü
    "day_cycle": True,       # gündüz/gece döngüsü (kapalıysa hep gündüz)
    "time_speed": 1.0,       # zaman akış hızı
    "bosses": True,          # boss etkinliği
    "temp_mult": 1.0,        # sıcaklık etkileri
    "hazard_mult": 1.0,      # çevresel tehlikeler (lav, zehir, düşme)
    "boss_mult": 1.0,        # boss zorluğu
    "apocalypse": False,     # Kıyamet dünyası: terk edilmiş yerleşimler, tehlike bölgeleri, ganimet sandıkları
    # v1.0.0.3.4 oyun kuralları ve hileler
    "fire_spread": True,     # ateş ağaçtan ağaca yayılır
    "tnt": True,             # TNT patlaması çevreyi kırar
    "mob_loot": True,        # avlanan canlı ganimet bırakır
    "natural_regen": True,   # tokken can kendiliğinden dolar
    "sleep_skip": True,      # yatakta uyuyunca gece atlanır
    "instant_respawn": False,  # ölüm ekranı beklemeden hemen doğ
    "friendly_fire": False,  # çok oyunculuda oyuncular birbirine hasar verir
    # v1.0.0.3.5 (kullanıcı: hileler her dünyada açık olmamalı): hileler varsayılan KAPALI; yalnız dünya
    # oluştururken Özelleştir > Hileler'den açılır. Kapalıyken ölünce eşyalar ölüm yerine düşer (toplanabilir).
    "keep_inventory": False,  # ölünce envanter korunur (hile)
    "off_causes": (),         # 1.0.0.4: bu modda hiç olmayan durumlar (Normal modu)
    "corpse_recover": False,  # eşyalar cesette kalır, haritada Ceset işareti (hile)
}

MODES = {
    "infinite": {
        "name": "Sonsuz Hayatta Kalma",
        "desc": "Aynı dünyada yaşamaya devam et. Ölünce eşyaların ölüm yerine düşer; yapıların ve dünyan korunur.",
        "rules": {},
    },
    "brutal": {
        "name": "Acımasız Hayatta Kalma",
        "desc": "Ölüm kalıcıdır. Karakter ölünce macera biter, dünya silinir. Hiçbir şey aktarılmaz.",
        "rules": {"permadeath": True, "hunger": 1.25, "thirst": 1.2, "enemy_dmg": 1.3, "enemy_hp": 1.2,
                  "temp_mult": 1.2, "hazard_mult": 1.2, "boss_mult": 1.2},
    },
    "peaceful": {
        "name": "Barışçıl Keşif",
        "desc": "Saldırgan tehdit yok, açlık ve susuzluk baskısı yok. Özgürce keşfet, üret ve inşa et.",
        "rules": {"hostile": False, "needs": False},
    },
    "apocalypse": {
        "name": "Kıyamet",
        "desc": "Güçlü düşmanlar, uzun geceler, kıt kaynaklar ve hızlı acıkma. Düşmanlar her gün güçlenir.",
        "rules": {"hunger": 1.5, "thirst": 1.3, "enemy_dmg": 1.5, "enemy_hp": 1.4, "detect": 1.4,
                  "night_ext": 0.06, "scarcity": 0.35, "extra_wolves": 3, "escalation": 0.06, "apocalypse": True,
                  "hazard_mult": 1.3},
    },
    "creative": {
        "name": "Yaratıcı",
        "desc": "Sınırsız kaynak, ücretsiz üretim ve inşa, bütün tarifler. Açlık ve tehditler isteğe bağlı.",
        "rules": {"creative": True, "needs": False, "hostile": False},
        "toggles": ("needs", "hostile"),
    },
}
# 1.0.0.4 (kullanıcı): "Normal" modu: sağlık ekipmanı gerektiren durumlar kapalı; açlık, susuzluk, enerji ve öteki
# tehlikeler (saldırı, lav, boğulma) açık. "off_causes" game/v1038_causes.py'deki satır kimlikleri.
NORMAL_OFF = ("cold_body", "hypothermia", "cold", "cut", "bruise", "infected_wound", "infection", "stomach", "poison")
MODES["normal"] = {
    "name": "Normal",
    "desc": "Üşüme, kesik, enfeksiyon, mide rahatsızlığı ve zehirlenme yok; ilaç ve bandaj derdi olmadan hayatta kal.",
    "rules": {"off_causes": NORMAL_OFF},
}
# 1.0.0.4.2 Sefer Modu (game/v1042/sefer.py): merkezden seferlere çıkılan ayrı oyun
MODES["sefer"] = {
    "name": "Sefer Modu",
    "desc": "Merkezde hazırlan, panodan bir sefer seç, yeni bir bölgeye yola çık ve kazandıklarınla geri dön.",
    "rules": {"world_events": False},
}
# 1.0.0.4.3 Kolay Yolculuk (game/v1043/easy43.py): ilk kez oynayanlar için hafif mod
MODES["easy"] = {
    "name": "Kolay Yolculuk",
    "desc": "Oyunu ilk kez oynayanlar için. Az biyom, 6 maden ve 6 istasyon var; düşmanlar zayıf, ölünce eşyaların sende kalır.",
    "rules": {"off_causes": NORMAL_OFF, "keep_inventory": True, "enemy_hp": 0.5, "enemy_dmg": 0.5},
}
# 1.0.0.4.3 yönetim modları (ortak pencere: game/v1043/modeview.py); en fazla 2 oyuncu, kendi dünyaları
MODES["farm"] = {
    "name": "Tarım ve Doğa",
    "desc": "Küçük, bakımsız bir çiftlikle başla. Ekip biç, hayvan bak, Derebahçe halkıyla dost ol, şenliklere katıl ve kasabayı canlandır.",
    "rules": {"world_events": False, "off_causes": NORMAL_OFF + ("trauma",), "keep_inventory": True, "enemy_hp": 0.8, "enemy_dmg": 0.7},
}
MODE2 = ("farm",)                                       # kendi dünyası olan, en fazla 2 kişilik yönetim modları
MODES["custom"] = {
    "name": "Özelleştirilmiş Dünya",
    "desc": "6 moddan en az birini seç (birden çoğunu birleştirebilirsin); biyomları, köyleri ve yapıları sen "
            "belirle.",
    "rules": {},
}
MODE_ORDER = ["easy", "infinite", "normal", "brutal", "peaceful", "apocalypse", "creative", "sefer", *MODE2, "custom"]

# v0.6.0 mod seçim ekranı bilgileri: temel özellikler, zorluk, ölüm kuralı, (varsa) uyarı
MODE_INFO = {
    "farm": {"features": "Çiftlik, 9 tür hayvan, 12 kasabalı, 8 şenlik, balıkçılık, 5 katlı maden, müze; en fazla 2 oyuncu",
             "difficulty": "Kolay", "death": "Evinin önünde uyanırsın, eşyaların sende kalır."},
    "easy": {"features": "6 yüzey, 10 yer altı biyomu; üretim, inşa, tarım, balık, köyler. Büyü, hastalık ve sıcaklık yok",
             "difficulty": "Çok kolay", "death": "Yatağında ya da başlangıçta doğarsın, eşyaların sende kalır; neden öldüğün yazar."},
    "infinite": {"features": "İhtiyaçlar, üretim, inşa, tarım, balık, köyler, bosslar",
                 "difficulty": "Orta", "death": "Yatağında ya da başlangıçta doğarsın; eşyaların öldüğün yere düşer, dünya korunur."},
    "normal": {"features": "İhtiyaçlar, üretim, inşa, tarım, balık, köyler, bosslar; yaralanma ve hastalık yok",
               "difficulty": "Kolay - Orta", "death": "Yatağında ya da başlangıçta doğarsın; eşyaların öldüğün yere düşer, dünya korunur."},
    "brutal": {"features": "Daha sert ihtiyaçlar, tehlikeli düşmanlar, ağır sonuçlar",
               "difficulty": "Çok zor", "death": "KALICI ÖLÜM: koşu biter, dünya silinir, hiçbir şey aktarılmaz.",
               "warn": "Dikkat: Bu modda ölüm geri alınamaz ve mod sonradan değiştirilemez."},
    "peaceful": {"features": "Keşif, tarım, balık, inşa, köy, koleksiyon, evcil hayvanlar",
                 "difficulty": "Kolay", "death": "Ölüm yok sayılır gibi: aynı dünyada yeniden doğarsın."},
    "apocalypse": {"features": "Terk edilmiş yerleşimler, tehlike bölgeleri, değerli ganimet, uzun geceler",
                   "difficulty": "Zor", "death": "Yatağında ya da başlangıçta doğarsın; eşyaların öldüğün yere düşer, dünya korunur.",
                   "warn": "Özel tehlikeler: ölümcül bölgeler, kıt kaynaklar, her gün güçlenen düşmanlar."},
    "creative": {"features": "Sınırsız eşya, serbest inşa, dünya düzenleme, zaman/hava, canlı oluşturma",
                 "difficulty": "Yok", "death": "Hayatta kalma kuralları uygulanmaz.",
                 "warn": "Yaratıcı dünyadaki eşyalar başka modlara taşınamaz."},
    "sefer": {"features": "7 tür sefer, 36 bölge, rütbeler, kamp, arşiv; en fazla 2 oyuncu",
              "difficulty": "Kolaydan Uzmana, sen seçersin",
              "death": "Sefer biter, o seferde topladıklarının bir kısmı kaybolur; kalıcı ilerlemen durur."},
    "custom": {"features": "Biyomlar, köyler, tehditler ve ihtiyaçları sen belirlersin",
               "difficulty": "Ayarlarına göre", "death": "Yatağında ya da başlangıçta doğarsın; eşyaların öldüğün yere düşer, dünya korunur."},
}


def mode_card_text(mode):
    i = MODE_INFO.get(mode, {})
    out = "%s\n\n[b]Özellikler:[/b] %s\n[b]Zorluk:[/b] %s\n[b]Ölüm:[/b] %s" % (
        MODES[mode]["desc"], i.get("features", ""), i.get("difficulty", ""), i.get("death", ""))
    if i.get("warn"):
        out += "\n[color=ff7a6a][b]%s[/b][/color]" % i["warn"]
    return out


# v0.5.1 dünya özelleştirmesi: (anahtar, ad, [(değer, ad)], varsayılan). Bütün modlarda geçerli; modun kendi
# kuralları (ör. Acımasız'da kalıcı ölüm, Barışçıl'da tehdit yok) korunur, bu ayarlar onların üstüne çarpan ekler.
CUSTOM = (
    ("difficulty", "Düşman gücü", (("easy", "Kolay"), ("normal", "Normal"), ("hard", "Zor")), "normal"),
    ("needs_rate", "Açlık / susuzluk", (("slow", "Yavaş"), ("normal", "Normal"), ("fast", "Hızlı")), "normal"),
    ("resources", "Kaynaklar", (("rich", "Bol"), ("normal", "Normal"), ("scarce", "Kıt")), "normal"),
    ("nights", "Geceler", (("short", "Kısa"), ("normal", "Normal"), ("long", "Uzun")), "normal"),
    ("start_kit", "Başlangıç", (("none", "Boş"), ("basic", "Temel set"), ("explorer", "Kâşif seti")), "none"),
    ("start_coins", "Başlangıç sikkesi", ((0, "0"), (50, "50"), (150, "150")), 0),
)
CUSTOM = CUSTOM + (
    ("start_time", "Başlangıç saati", (("morning", "Sabah"), ("noon", "Öğle"), ("evening", "Akşam")), "morning"),
)


START_MAX_DANGER = 3        # başlangıç için güvenli biyomlar (tehlike 4-5 olanlar seçilemez)


def _biome_choices(first, start=False):
    from .biomes import BIOMES, available
    out = [first]
    for b in available():
        if not BIOMES[b].get("underground"):
            if start and BIOMES[b].get("danger", 1) > START_MAX_DANGER:
                continue
            out.append((b, BIOMES[b]["name"]))
    return tuple(out)


# Yalnızca "Özelleştirilmiş Dünya" modunda (dünya üretimini değiştirir; sonradan değiştirilemez)
WORLD_CUSTOM = (
    ("only_biome", "Tek biyomlu dünya", _biome_choices(("none", "Kapalı")), "none"),
    ("biome_size", "Biyom boyutu", (("small", "Küçük"), ("normal", "Normal"), ("large", "Büyük")), "normal"),
    ("villages", "Köyler", (("on", "Açık"), ("off", "Kapalı")), "on"),
    ("hostile_opt", "Saldırgan canlılar", (("on", "Açık"), ("off", "Kapalı")), "on"),
    ("needs_opt", "Açlık / susuzluk baskısı", (("on", "Açık"), ("off", "Kapalı")), "on"),
)
# v0.6.0 dünya üretimi, dünya kuralları ve zorluk ayarları (dünya oluşturulurken seçilir; üretime/kurallara etki eder)
LMH = (("low", "Az"), ("normal", "Normal"), ("high", "Çok"))
ONOFF = (("on", "Açık"), ("off", "Kapalı"))
V060 = (
    ("start_biomes", "Başlangıç biyomları (çoklu)", _biome_choices(("random", "Rastgele"), start=True), ()),
    ("rare_biomes", "Nadir biyom sıklığı", LMH, "normal"),
    ("structures", "Yapı / köy yoğunluğu", LMH, "normal"),
    ("special_sites", "Özel alanlar (mağara, sunak, kazı)", LMH, "normal"),
    ("creatures", "Canlı yoğunluğu", LMH, "normal"),
    ("weather_freq", "Hava olayı sıklığı", LMH, "normal"),
    ("seasons", "Mevsim döngüsü", ONOFF, "on"),
    ("day_cycle", "Gündüz / gece döngüsü", (("on", "Açık"), ("off", "Hep gündüz")), "on"),
    ("time_speed", "Gün uzunluğu", (("fast", "Kısa"), ("normal", "Normal"), ("slow", "Uzun")), "normal"),
    ("bosses", "Boss etkinliği", ONOFF, "on"),
    ("temp_effects", "Sıcaklık etkileri", (("mild", "Hafif"), ("normal", "Normal"), ("harsh", "Sert")), "normal"),
    ("hazards", "Çevresel tehlikeler", (("mild", "Hafif"), ("normal", "Normal"), ("harsh", "Sert")), "normal"),
    ("boss_diff", "Boss zorluğu", (("easy", "Kolay"), ("normal", "Normal"), ("hard", "Zor")), "normal"),
)
# v1.0.0 yeni ayarlar: başlangıç mevsimi ve harita (her mod); maden ve ağaç yoğunluğu, deniz/göl (Özelleştirilmiş)
V100 = (
    ("start_season", "Başlangıç mevsimi", (("spring", "İlkbahar"), ("summer", "Yaz"), ("autumn", "Sonbahar"),
                                           ("winter", "Kış")), "spring"),
    ("season_len", "Mevsim uzunluğu", (("15", "15 gün"), ("90", "90 gün")), "15"),      # 1.0.0.4.3 takvim
    ("map_reveal", "Başlangıç haritası", (("off", "Kapalı"), ("near", "Çevre açık"), ("wide", "Geniş alan açık")),
     "off"),
    ("ore_amount", "Maden bolluğu", LMH, "normal"),
    ("tree_density", "Ağaç yoğunluğu", (("sparse", "Seyrek"), ("normal", "Normal"), ("dense", "Sık")), "normal"),
    ("tame_speed", "Evcilleştirme hızı", (("slow", "Yavaş"), ("normal", "Normal"), ("fast", "Hızlı")), "normal"),
)
# v1.0.0.3.4: yeni dünya oyun kuralları ve Hileler başlığı
V1034 = (
    ("fire_spread", "Ateş yayılımı", ONOFF, "on"),
    ("tnt", "TNT patlamaları", ONOFF, "on"),
    ("mob_loot", "Canlı ganimeti", ONOFF, "on"),
    ("natural_regen", "Doğal yenilenme", ONOFF, "on"),
    ("sleep_skip", "Geceyi uyuyarak atlama", ONOFF, "on"),
    ("instant_respawn", "Hemen yeniden doğma", ONOFF, "off"),
    ("friendly_fire", "Çok oyunculuda dost ateşi", ONOFF, "off"),
    ("keep_inventory", "Envanteri koru", ONOFF, "off"),
    ("corpse_recover", "Öldüğünde cesetten eşyaları geri alma", ONOFF, "off"),
)
# v1.0.0.3.6 (cihaz testi): hastalıklar Özelleştir'den seçilir. Zehirlenme hastalık sayılmaz (zehirli canlı,
# zehirli su, gaz), bu ayardan etkilenmez.
# 1.0.0.4.3 (kullanıcı 2026-12-29 22:42-22:43): yeni dünyada kapalı gelir ve yaraları da kapsar ("none"). Eski kayıttaki "off"
# yalnız hastalıkları kapatır, ayarı olmayan eski kayıt Hafif sayılır.
DISEASE_OPTS = (("none", "Kapalı"), ("mild", "Hafif"), ("on", "Tam"))
V1036 = (
    ("diseases", "Hastalıklar ve yaralar", DISEASE_OPTS, "none"),
)
# v0.6.0 PDF: ayrı açlık ve susuzluk hızları, özel dünya olayları anahtarı (her modda; anlamsız olduğu modda gizli)
SPEED3 = (("slow", "Yavaş"), ("normal", "Normal"), ("fast", "Hızlı"))
V060_PDF = (
    ("hunger_rate", "Açlık tüketim hızı", SPEED3, "normal"),
    ("thirst_rate", "Susuzluk tüketim hızı", SPEED3, "normal"),
    ("world_events", "Özel dünya olayları", ONOFF, "on"),
)
MULTI_KEYS = ("start_biomes",)          # birden çok değer seçilebilen ayarlar (liste)
# ayar kategorileri (dünya oluşturma ekranında sekmeler): temel ve gelişmiş ayrımı
# v1.0.0 (kullanıcı kararı): "Özelleştir" yalnız oynanış ayarları; "Özelleştirilmiş Dünya" yalnız dünya üretimi
# ayarları + zorunlu taban mod (5 moddan biri).
CATEGORIES = (
    ("basic", "Temel", ("difficulty", "needs_rate", "hunger_rate", "thirst_rate", "resources", "start_kit",
                        "start_coins", "start_time", "start_season", "map_reveal")),
    ("rules", "Dünya Kuralları", ("creatures", "weather_freq", "seasons", "season_len", "world_events", "day_cycle",
                                   "time_speed", "nights", "bosses", "hostile_opt", "needs_opt", "tame_speed")),
    ("hard", "Zorluk", ("temp_effects", "hazards", "diseases", "boss_diff")),
    ("game", "Oyun Kuralları", ("fire_spread", "tnt", "mob_loot", "natural_regen", "sleep_skip", "mp_sleep",
                                "instant_respawn", "friendly_fire")),
    ("toggles", "Aç / Kapa", ("t_temp", "t_hunger", "t_thirst", "t_energy", "t_wounds", "t_fall", "t_night", "t_breed",
                              "t_weather", "t_gas", "t_cave", "t_magic", "t_vehicles", "t_mappos", "t_spoil", "t_pests")),
    ("cheats", "Hileler", ("cheats_on", "keep_inventory", "corpse_recover") + tuple(
        "cause_" + r for r, _n, _g in __import__("game.v1038_causes", fromlist=["ROWS"]).ROWS)),
    ("survival", "Hayatta Kalma", ("creative_survival",)),
)
WORLDGEN_KEYS = ("start_biomes", "only_biome", "villages", "biome_size", "rare_biomes", "structures",
                 "special_sites", "ore_amount", "tree_density")
WORLDGEN_CATEGORIES = (
    ("start", "Başlangıç ve Biyomlar", ("start_biomes", "only_biome", "biome_size", "rare_biomes")),
    ("gen", "Yapılar ve Kaynaklar", ("villages", "structures", "special_sites", "ore_amount", "tree_density")),
)
BASE_MODES = ("infinite", "normal", "brutal", "peaceful", "apocalypse", "creative")
# bir ayar o modda anlamsızsa gizlenir (mod kimliği korunur)
HIDE_IN = {
    "creative": {"keep_inventory", "corpse_recover", "difficulty", "needs_rate", "hunger_rate", "thirst_rate", "resources", "start_kit", "start_coins",
                 "nights", "temp_effects", "hazards", "diseases", "boss_diff", "hostile_opt", "needs_opt"},
    "peaceful": {"difficulty", "boss_diff", "hostile_opt", "needs_opt", "needs_rate", "hunger_rate", "thirst_rate",
                 "temp_effects"},
    "brutal": {"hostile_opt", "needs_opt", "keep_inventory", "corpse_recover", "instant_respawn", "cheats_on"},
    "apocalypse": {"hostile_opt", "needs_opt"},
    "infinite": {"creative_survival"},
    "custom": {"creative_survival"},
    "normal": {"creative_survival", "diseases"} | {"cause_" + r for r in NORMAL_OFF},      # 1.0.0.4
}
for _m in ("peaceful", "brutal", "apocalypse"):
    HIDE_IN[_m] = set(HIDE_IN[_m]) | {"creative_survival"}
for _m in ("brutal", "apocalypse"):                       # 1.0.0.4: çok oyunculuya kapalı modlar
    HIDE_IN[_m] = set(HIDE_IN[_m]) | {"mp_sleep"}
# v1.0.0.3.8: Acımasız'da hile yok; Yaratıcı'da ölüm olmadığı için ölüm sebebi kademeleri gizli
_CK = {"cause_" + r for r, _n, _g in __import__("game.v1038_causes", fromlist=["ROWS"]).ROWS}
HIDE_IN["brutal"] = set(HIDE_IN["brutal"]) | _CK
HIDE_IN["creative"] = set(HIDE_IN["creative"]) | _CK
_N42 = {"t_temp", "t_hunger", "t_thirst", "t_energy", "t_wounds", "t_fall"}      # ihtiyaç ve yara olmayan modlarda gizli
for _m in ("creative", "peaceful"):
    HIDE_IN[_m] = set(HIDE_IN[_m]) | _N42
HIDE_IN["creative"] |= {"t_spoil"}
HIDE_IN["sefer"] = {"creative_survival", "keep_inventory", "corpse_recover", "map_reveal", "hostile_opt", "needs_opt",
                    "world_events", "bosses", "start_kit", "t_pests"}
HIDE_IN["easy"] = {"creative_survival", "diseases", "keep_inventory", "corpse_recover", "temp_effects", "t_temp", "t_magic", "t_vehicles",
                   "t_wounds", "nights"} | {"cause_" + r for r in NORMAL_OFF}
for _m in MODE2:
    HIDE_IN[_m] = {"creative_survival", "diseases", "start_kit"} | {"cause_" + r for r in NORMAL_OFF}
CUSTOM_ONLY = set(WORLDGEN_KEYS)   # v1.0.0.3.4: kullanıcı kararı, köy ayarı yalnız Özelleştirilmiş Dünya'da (PDF'teki "her modda" yerine)                    # yalnız Özelleştirilmiş Dünya penceresinde   # yalnız Özelleştirilmiş Dünya modunda


def options_for_mode(mode, cat=None):
    """Bu modda gösterilecek ayar anahtarları (isteğe bağlı kategori süzgeci)."""
    if mode == "custom":                             # Özelleştirilmiş Dünya: yalnız dünya üretimi
        return [k for cid, _, keys in WORLDGEN_CATEGORIES if not cat or cid == cat for k in keys]
    hide = HIDE_IN.get(mode, set())
    out = []
    for cid, _, keys in CATEGORIES:
        if cat and cid != cat:
            continue
        for k in keys:
            if k in hide or k in CUSTOM_ONLY:
                continue
            out.append(k)
    return out


def start_biome_pool(opts):
    """Seçilen başlangıç biyomları (rastgele/boş -> None). Çoklu seçimde dünya bunlardan birini seçer."""
    v = (opts or {}).get("start_biomes") or ()
    if isinstance(v, str):
        v = (v,)
    v = [b for b in v if b and b not in ("random", "none")]
    old = (opts or {}).get("start_biome")                     # v0.5.1 tekli seçim (geri uyumluluk)
    if not v and old and old not in ("random", "none"):
        v = [old]
    return v or None


# v1.0.0.3.7 (cihaz testi hatası): Yaratıcı modda can, açlık, susuzluk, enerji, mana göstergeleri, etkileri ve ölüm
V1037 = (
    ("creative_survival", "Hayatta kalma göstergeleri ve ölüm", ONOFF, "off"),   # v1.0.0.3.8 (kullanıcı): varsayılan kapalı
)

# v1.0.0.3.8 (kullanıcı): Oynanış ayarlarında Hileler paneli: "Hileler aktif" düğmesi ve bütün hile ayarları orada.
# Hileler kapalıyken öteki hile ayarları uygulanmaz ve duraklatma menüsündeki Gerçeklik ile Hileler pasif kalır.
# Ölüm sebepleri ve durumlar için 5 kademe (Kapalı, Hafif, Normal, Zor, Ölümcül) her biri ayrı satır.
from .v1038_causes import ROWS as _CAUSE_ROWS, LEVELS as _CAUSE_LEVELS      # noqa: E402
CAUSE_OPTS = tuple((k, n) for k, n, _f in _CAUSE_LEVELS)
CAUSE_KEYS = tuple("cause_" + r for r, _n, _g in _CAUSE_ROWS)
V1038 = (("cheats_on", "Hileler aktif", ONOFF, "off"),) + tuple(
    ("cause_" + r, n, CAUSE_OPTS, "normal") for r, n, _g in _CAUSE_ROWS)

# 1.0.0.4 (kullanıcı): çok oyunculuda gece nasıl geçer; varsayılan herkes yatınca
V1040 = (("mp_sleep", "Çok oyunculuda uyku", (("all", "Herkes uyuyunca"), ("half", "Yarısı uyuyunca")), "all"),)

# 1.0.0.4.2 (kullanıcı 2026-12-24 03:03-03:06): 20 oynanış ayarı. Bosslar, Mevsimler, Ateş yayılımı ve Gün uzunluğu
# zaten kendi sekmelerindeydi; öteki 16'sı "Aç / Kapa" sekmesinde. Yemek bozulması ile Ekin zararlılarının kendisi
# 1.0.0.4.3'te gelir; seçim dünyaya şimdiden kaydedilir.
V1042 = (
    ("t_temp", "Sıcaklık", ONOFF, "on"),
    ("t_hunger", "Açlık", ONOFF, "on"),
    ("t_thirst", "Susuzluk", ONOFF, "on"),
    ("t_energy", "Enerji", ONOFF, "on"),
    ("t_wounds", "Yaralar", ONOFF, "on"),
    ("t_fall", "Düşme hasarı", ONOFF, "on"),
    ("t_night", "Gece canlıları", ONOFF, "on"),
    ("t_breed", "Hayvan üremesi", ONOFF, "on"),
    ("t_weather", "Hava olayları", ONOFF, "on"),
    ("t_gas", "Gazlar ve sis", ONOFF, "on"),
    ("t_cave", "Yer altı tehlikeleri", ONOFF, "on"),
    ("t_magic", "Büyücülük", ONOFF, "on"),
    ("t_vehicles", "Araçlar", ONOFF, "on"),
    ("t_mappos", "Haritada konumum", ONOFF, "on"),
    ("t_spoil", "Yemek bozulması", ONOFF, "on"),
    ("t_pests", "Ekin zararlıları", ONOFF, "on"),
)
T42 = tuple(o[0] for o in V1042)

ALL_OPTIONS = CUSTOM + WORLD_CUSTOM + V060 + V100 + V060_PDF + V1034 + V1036 + V1037 + V1038 + V1040 + V1042
CUSTOM_DEFAULTS = {k: d for k, _, _, d in ALL_OPTIONS}
PRESET_KEYS = tuple(k for k, _, _, _ in CUSTOM)                 # "Dünyayı Özelleştir" (her mod)
WORLD_KEYS = tuple(k for k, _, _, _ in WORLD_CUSTOM)            # Özelleştirilmiş Dünya modu
# Kayıtlı dünyada güvenle değiştirilebilen (dünyayı bozmayan) ayarlar
EDIT_KEYS = ("difficulty", "needs_rate", "nights", "hostile_opt", "needs_opt",        # v1.0.0: + dünyayı bozmayan
             "creatures", "weather_freq", "seasons", "day_cycle", "time_speed", "bosses", "temp_effects",
             "hazards", "boss_diff", "tame_speed", "fire_spread", "tnt", "mob_loot", "natural_regen", "sleep_skip", "mp_sleep",
             "instant_respawn", "friendly_fire",
             "hunger_rate", "thirst_rate", "world_events", "diseases", "creative_survival") + T42
# v1.0.0.3.6 (kullanıcı): hileler yalnız dünya oluşturulmadan önce seçilir; kayıtlı dünyada değiştirilemez ve
# Acımasız ile Yaratıcı modda hiç gösterilmez.
CHEAT_KEYS = ("keep_inventory", "corpse_recover")


def edit_keys_for(mode):
    """Kayıtlı dünyada bu modda gösterilecek güvenli ayarlar (mod kimliğine uymayanlar gizli)."""
    allowed = set(options_for_mode(mode))
    return tuple(k for k in EDIT_KEYS if k in allowed)


# Dünyayı Özelleştir hızlı ön ayarları (seçilince ilgili ayarları birlikte değiştirir)
PRESETS = (
    ("easy", "Kolay", {"difficulty": "easy", "needs_rate": "slow", "resources": "rich", "start_kit": "basic",
                       "hazards": "mild", "temp_effects": "mild", "boss_diff": "easy", "nights": "short"}),
    ("balanced", "Dengeli", {"difficulty": "normal", "needs_rate": "normal", "resources": "normal",
                             "start_kit": "none", "hazards": "normal", "temp_effects": "normal",
                             "boss_diff": "normal", "nights": "normal"}),
    ("hard", "Zor", {"difficulty": "hard", "needs_rate": "fast", "resources": "scarce", "start_kit": "none",
                     "hazards": "harsh", "temp_effects": "harsh", "boss_diff": "hard", "nights": "long"}),
    ("explorer", "Kâşif", {"start_kit": "explorer", "map_reveal": "wide", "rare_biomes": "high",
                           "special_sites": "high", "structures": "high", "start_coins": 50}),
)
START_TIMES = {"morning": 0.30, "noon": 0.48, "evening": 0.70}
START_KITS = {"basic": {"axe": 1, "pickaxe": 1, "cooked_meat": 3, "torch": 3},
              "explorer": {"axe": 1, "pickaxe": 1, "fishing_rod": 1, "cooked_meat": 5, "torch": 5, "camp_kit": 1,
                           "bowl_water": 2}}


def merge_mode_rules(r, extra):
    """v1.0.0.3.5 Özelleştirilmiş Dünya: birden çok mod seçildiğinde kuralları birleştirir. Açık/kapalı kurallarda
    'daha belirgin' olan kazanır (kalıcı ölüm, kıyamet, yaratıcı açılır; tehdit ve ihtiyaç kapanır), sayısal
    çarpanlarda büyük olan alınır."""
    for m in extra or ():
        if m not in MODES or m == "custom":
            continue
        for k, v in MODES[m]["rules"].items():
            if k == "off_causes":                    # 1.0.0.4 Normal: kapalı durumlar birleşimde de kapalı
                r[k] = tuple(sorted(set(r.get(k) or ()) | set(v)))
            elif k in ("hostile", "needs"):
                r[k] = r[k] and v
            elif isinstance(v, bool):
                r[k] = r.get(k, False) or v
            elif isinstance(v, (int, float)):
                r[k] = max(r.get(k, 0), v)
    return r


def rules_for(mode, overrides=None):
    r = dict(BASE)
    r.update(MODES[mode]["rules"])
    merge_mode_rules(r, (overrides or {}).get("extra_modes"))
    if overrides and mode == "creative":
        for k in MODES[mode].get("toggles", ()):
            if k in overrides:
                r[k] = bool(overrides[k])
    o = overrides or {}
    if o.get("hostile_opt") in ("on", "off"):          # v0.5.1: dünya ayarı olarak tehditler / ihtiyaçlar
        r["hostile"] = o["hostile_opt"] == "on" and r["hostile"] if mode != "custom" else o["hostile_opt"] == "on"
    if o.get("needs_opt") in ("on", "off"):
        r["needs"] = o["needs_opt"] == "on" and r["needs"] if mode != "custom" else o["needs_opt"] == "on"
    d = {"easy": 0.7, "normal": 1.0, "hard": 1.35}.get(o.get("difficulty"), 1.0)
    r["enemy_dmg"] *= d
    r["enemy_hp"] *= d
    n = {"slow": 0.7, "normal": 1.0, "fast": 1.4}.get(o.get("needs_rate"), 1.0)
    r["hunger"] *= n
    r["thirst"] *= n
    sp3 = {"slow": 0.7, "normal": 1.0, "fast": 1.4}                     # v0.6.0 PDF: ayrı hızlar
    r["hunger"] *= sp3.get(o.get("hunger_rate"), 1.0)
    r["thirst"] *= sp3.get(o.get("thirst_rate"), 1.0)
    r["world_events"] = o.get("world_events") != "off"
    res = o.get("resources")
    if res == "scarce":
        r["scarcity"] = max(r["scarcity"], 0.3)
    elif res == "rich":
        r["scarcity"] = 0.0
    r["night_ext"] += {"short": -0.04, "long": 0.05}.get(o.get("nights"), 0.0)
    # v0.6.0 dünya kuralları ve zorluk (mod kimliği korunur: Acımasız'da kalıcı ölüm, Barışçıl'da tehdit yok)
    r["creature_mult"] = {"low": 0.6, "high": 1.5}.get(o.get("creatures"), 1.0)
    r["weather_mult"] = {"low": 0.5, "high": 1.6}.get(o.get("weather_freq"), 1.0)
    r["seasons"] = o.get("seasons") != "off"
    r["season_days"] = season_len(o)                                   # 1.0.0.4.3: 15 ya da 90 gün
    r["season_offset"] = r["season_days"] * {"summer": 1, "autumn": 2, "winter": 3}.get(o.get("start_season"), 0) + \
        int(o.get("season_shift", 0) or 0)                             # 1.0.0.4.3: kayıtlı dünyada değiştirilen mevsim
    r["tame_mult"] = {"slow": 0.6, "fast": 1.7}.get(o.get("tame_speed"), 1.0)
    r["day_cycle"] = o.get("day_cycle") != "off"
    r["time_speed"] = {"slow": 0.6, "fast": 1.6}.get(o.get("time_speed"), 1.0)
    r["bosses"] = o.get("bosses") != "off"
    r["temp_mult"] *= {"mild": 0.6, "harsh": 1.4}.get(o.get("temp_effects"), 1.0)
    r["hazard_mult"] *= {"mild": 0.6, "harsh": 1.5}.get(o.get("hazards"), 1.0)
    r["boss_mult"] *= {"easy": 0.75, "hard": 1.35}.get(o.get("boss_diff"), 1.0)
    r["diseases"] = {"none": "off"}.get(o.get("diseases"), o.get("diseases") if o.get("diseases") in ("off", "mild", "on") else "mild")
    for k in ("fire_spread", "tnt", "mob_loot", "natural_regen", "sleep_skip", "instant_respawn",
              "friendly_fire", "keep_inventory", "corpse_recover"):
        if o.get(k) in ("on", "off"):
            r[k] = o[k] == "on"
    r["mp_sleep"] = "half" if o.get("mp_sleep") == "half" else "all"
    for k in T42:                                       # 1.0.0.4.2 Aç / Kapa sekmesi
        r[k] = o.get(k) != "off"
    if mode == "easy":                                  # 1.0.0.4.3: bu modda hiç olmayanlar ayarla açılmaz
        r["t_temp"] = r["t_magic"] = r["t_vehicles"] = r["t_wounds"] = False
        r["boss_mult"] *= 0.5
    if not r["t_temp"]:
        r["temp_mult"] = 0.0
    off = set(r.get("off_causes") or ())
    if o.get("diseases") == "none":
        off |= set(NORMAL_OFF)
    if not r["t_wounds"]:
        off |= {"cut", "infected_wound", "infection", "bruise", "trauma", "fx_bleed"}
    if not r["t_cave"]:
        off |= {"cave_in", "hot_zone", "toxic_ore"}
    if not r["t_hunger"]:
        off |= {"hunger", "malnutrition"}
    if not r["t_thirst"]:
        off.add("thirst")
    if not r["t_temp"]:
        off |= {"cold_body", "hypothermia", "hot", "cold"}
    r["off_causes"] = tuple(sorted(off))
    if o.get("cheats_on") == "off":                     # v1.0.0.3.8: Hileler kapalıyken hile ayarları uygulanmaz
        r["keep_inventory"] = False
        r["corpse_recover"] = False
    if mode == "easy":
        r["keep_inventory"], r["corpse_recover"] = True, False
    if mode == "brutal" or "brutal" in ((overrides or {}).get("extra_modes") or ()):
        r["permadeath"] = True                          # hiçbir ayar kalıcı ölümü kaldıramaz
        r["keep_inventory"] = False
        r["instant_respawn"] = False
    if mode == "peaceful" or "peaceful" in ((overrides or {}).get("extra_modes") or ()):
        r["hostile"] = False
    if mode == "creative":                              # v1.0.0.3.7: eski kayıtlarda ayar yoksa kapalı kalır
        r["creative_survival"] = o.get("creative_survival") == "on"
        if r["creative_survival"]:
            r["needs"] = True
    return r


MODE2_DENY = "%s modunun kendi dünyası var; başka modla değiştirilemez."
EASY_DENY = "Kolay Yolculuk'un kendi dünyası var; başka modla değiştirilemez."


def mode_change_allowed(old, new):
    """v0.6.0 modlar arası veri güvenliği: kayıtlı dünyada mod değişimi. (izin, açıklama)"""
    if old == new:
        return True, ""
    if "sefer" in (old, new):
        return False, "Sefer Modu'nun kendi dünyası var; başka modla değiştirilemez."
    if "easy" in (old, new):
        return False, EASY_DENY
    if old in MODE2 or new in MODE2:
        return False, MODE2_DENY % MODES[old if old in MODE2 else new]["name"]
    if old == "brutal":
        return False, "Acımasız dünyanın modu değiştirilemez (kalıcı ölüm atlatılamaz)."
    if new == "brutal":
        return False, "Acımasız koşu yeni bir dünya ve karakterle başlar; var olan dünya çevrilemez."
    if old == "creative":
        return False, "Yaratıcı dünyadaki sınırsız eşyalar hayatta kalma moduna taşınamaz."
    if "apocalypse" in (old, new):
        return False, "Kıyamet dünyası kendine özgü üretilir; başka modla değiştirilemez."
    if new == "creative":
        return True, "Dünya Yaratıcı moda geçerse bir daha hayatta kalma moduna dönemez."
    return True, ""


EDIT_MODES = ("infinite", "normal", "peaceful", "apocalypse", "creative")  # Sefer Modu kendi içinde kalır   # v1.0.0: Düzenle'deki mod satırı


def mode_change_policy(old, new):
    """v1.0.0 (kullanıcı kararı) kayıtlı dünyada mod değişimi: ("inplace" | "copy" | "deny", açıklama).
    Acımasız'a geçiş ve Acımasız/Kıyamet'ten çıkış dünyanın bir kopyasını oluşturur; eski dünya kayıtlı kalır."""
    if old == new:
        return "inplace", ""
    if "sefer" in (old, new):
        return "deny", "Sefer Modu'nun kendi dünyası var; başka modla değiştirilemez."
    if "easy" in (old, new):
        return "deny", EASY_DENY
    if old in MODE2 or new in MODE2:
        return "deny", MODE2_DENY % MODES[old if old in MODE2 else new]["name"]
    if old == "creative":                         # v1.0.0.3.4: Yaratıcı -> Acımasız kopya açığı kapatıldı
        return "deny", "Yaratıcı dünyadaki sınırsız eşyalar hayatta kalma moduna taşınamaz."
    if new == "brutal":
        return "copy", "Dünyanın Acımasız bir kopyası oluşturulur; bu dünya olduğu gibi kalır."
    if old in ("brutal", "apocalypse"):
        return "copy", "%s dünyası değişmez: %s modunda yeni bir kopya oluşturulur." % (
            MODES[old]["name"], MODES[new]["name"])
    if new == "apocalypse":
        return "copy", "Kıyamet kopyası oluşturulur (yeni bölgeler kıyamet dünyası olarak üretilir)."
    if old == "creative":
        return "deny", "Yaratıcı dünyadaki sınırsız eşyalar hayatta kalma moduna taşınamaz."
    if new == "creative":
        return "inplace", "Dünya Yaratıcı moda geçerse bir daha hayatta kalma moduna dönemez."
    return "inplace", ""


# 1.0.0.4.3 (kullanıcı, 2026-12-29 01:06): kayıtlı dünyada da bütün oynanış ayarları değişir; önce o dünyada hileler
# açılır (dünya hilesiz oluşturulmuş olsa bile). Dünyanın üretimini ya da yalnız ilk anını belirleyenler START_ONLY.
# 2026-12-29 21:10 (kullanıcı): yalnız Başlangıç seti ve Kaynaklar listede olmaz; sikke, saat, mevsim ve harita listede
# durur ve oyuncu değiştirdiyse kaydedince hemen uygulanır (WorldStore.update → apply_now).
START_ONLY = ("resources", "start_kit")
NOW_KEYS = ("start_coins", "start_time", "start_season", "map_reveal")
NOW_NAMES = {"start_coins": "Sikke ekle", "start_time": "Saat", "start_season": "Mevsim", "map_reveal": "Harita"}
SEASON_IDX = {"spring": 0, "summer": 1, "autumn": 2, "winter": 3}


REVEAL_R = {"near": 4, "wide": 10}


def season_len(o):
    return 90 if str((o or {}).get("season_len", "15")) == "90" else 15


def season_now(world):
    """Kayıtlı dünyanın bugünkü mevsimi (dünya özeti: day, options)."""
    from .seasons import season_of_day
    from .v1043.calendar43 import convert
    o = dict(world.get("options") or {})
    convert(o, int(world.get("day", 1)))
    r = rules_for(world.get("mode", "infinite"), o)
    return season_of_day((int(world.get("day", 1)) if o.get("seasons") != "off" else 1) + r["season_offset"], r["season_days"])


def apply_now(data, changed):
    """Kayıtlı dünyada değiştirilen "hemen uygulanan" ayarları kayda işler (sikke ve harita oyuna girince:
    deliver_due)."""
    o = data["options"]
    if changed.get("start_time") in START_TIMES:
        data["time"] = START_TIMES[changed["start_time"]]
    if changed.get("start_coins"):
        o["coins_due"] = int(o.get("coins_due", 0) or 0) + int(changed["start_coins"])
    if changed.get("start_season") in SEASON_IDX:
        n = season_len(o)
        base = n * SEASON_IDX.get(o.get("start_season"), 0)
        day = int(data.get("day", 1)) if o.get("seasons") != "off" else 1
        want = n * SEASON_IDX[changed["start_season"]]
        o["season_shift"] = (want - (day - 1) - base) % (n * 4)        # o mevsimin ilk günü
    if changed.get("map_reveal") in REVEAL_R:
        o["reveal_due"] = REVEAL_R[changed["map_reveal"]]
    o["start_coins"] = 0


def edit_keys_for_world(mode):
    """Kayıtlı dünyada düzenlenebilen ayarlar (hileler açıkken): Acımasız hiçbiri, öteki modlarda hepsi."""
    if mode == "brutal":
        return ()
    m = mode if mode != "custom" else "infinite"
    return tuple(k for k in options_for_mode(m) if k not in START_ONLY and k != "cheats_on")


def edit_cats_for_world(mode):
    """[(kimlik, ad, anahtarlar)] : Oynanış Ayarları penceresindeki sekmelerin aynısı."""
    ok = set(edit_keys_for_world(mode))
    out = [(cid, nm, tuple(k for k in keys if k in ok)) for cid, nm, keys in CATEGORIES]
    return [c for c in out if c[2]]


def validate_save(data):
    """Kayıt doğrulama: bilinmeyen mod ya da bozuk alanlar. (geçerli mi, açıklama)"""
    if not isinstance(data, dict):
        return False, "kayıt bozuk"
    m = data.get("mode", "infinite")
    if m not in MODES:
        return False, "bilinmeyen oyun modu: %s" % m
    if not isinstance(data.get("options", {}) or {}, dict):
        return False, "dünya ayarları bozuk"
    return True, ""


def share_code(seed, mode, options):
    """v0.6.0 seed paylaşımı: seed + mod + dünya ayarları tek bir koda ("WF-…")."""
    import base64, json, zlib
    o = {k: v for k, v in (options or {}).items() if not str(k).startswith("_")}
    raw = json.dumps({"v": 1, "s": seed, "m": mode, "o": o}, separators=(",", ":"), ensure_ascii=False)
    return "WF-" + base64.urlsafe_b64encode(zlib.compress(raw.encode("utf-8"), 9)).decode("ascii").rstrip("=")


def parse_share_code(code):
    """Paylaşım kodunu çözer: (seed, mod, ayarlar) ya da geçersizse None. Bilinmeyen ayar/mod süzülür."""
    import base64, json, zlib
    if not isinstance(code, str) or not code.strip().upper().startswith("WF-"):
        return None
    body = code.strip()[3:]
    try:
        data = json.loads(zlib.decompress(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))).decode("utf-8"))
    except Exception:
        return None
    mode = data.get("m") if data.get("m") in MODES else "infinite"
    known = {k: (opts, d) for k, _, opts, d in ALL_OPTIONS}
    clean = {}
    for k, v in (data.get("o") or {}).items():
        if k not in known:
            continue
        allowed = [o[0] for o in known[k][0]]
        if k in MULTI_KEYS:
            v = [x for x in (v or []) if x in allowed]
        elif v not in allowed:
            continue
        clean[k] = v
    return data.get("s"), mode, clean
