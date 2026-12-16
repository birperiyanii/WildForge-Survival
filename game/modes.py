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
}

MODES = {
    "infinite": {
        "name": "Sonsuz Hayatta Kalma",
        "desc": "Aynı dünyada yaşamaya devam et. Ölünce envanterin, yapıların ve dünyan korunur.",
        "rules": {},
    },
    "brutal": {
        "name": "Acımasız Hayatta Kalma",
        "desc": "Ölüm kalıcıdır. Karakter ölünce macera biter, dünya silinir. Hiçbir şey aktarılmaz.",
        "rules": {"permadeath": True},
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
                  "night_ext": 0.06, "scarcity": 0.35, "extra_wolves": 3, "escalation": 0.06},
    },
    "creative": {
        "name": "Yaratıcı",
        "desc": "Sınırsız kaynak, ücretsiz üretim ve inşa, bütün tarifler. Açlık ve tehditler isteğe bağlı.",
        "rules": {"creative": True, "needs": False, "hostile": False},
        "toggles": ("needs", "hostile"),
    },
}
MODES["custom"] = {
    "name": "Özelleştirilmiş Dünya",
    "desc": "Biyomları, köyleri, tehditleri ve ihtiyaçları sen belirle. Varsayılan dünya özelliklerini düzenle; "
            "ölünce envanterin ve dünyan korunur.",
    "rules": {},
}
MODE_ORDER = ["infinite", "brutal", "peaceful", "apocalypse", "creative", "custom"]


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


def _biome_choices(first):
    from .biomes import BIOMES, available
    out = [first]
    for b in available():
        if not BIOMES[b].get("underground"):
            out.append((b, BIOMES[b]["name"]))
    return tuple(out)


# Yalnızca "Özelleştirilmiş Dünya" modunda (dünya üretimini değiştirir; sonradan değiştirilemez)
WORLD_CUSTOM = (
    ("start_biome", "Başlangıç biyomu", _biome_choices(("random", "Rastgele")), "random"),
    ("only_biome", "Tek biyomlu dünya", _biome_choices(("none", "Kapalı")), "none"),
    ("biome_size", "Biyom boyutu", (("small", "Küçük"), ("normal", "Normal"), ("large", "Büyük")), "normal"),
    ("villages", "Köyler", (("on", "Açık"), ("off", "Kapalı")), "on"),
    ("hostile_opt", "Saldırgan canlılar", (("on", "Açık"), ("off", "Kapalı")), "on"),
    ("needs_opt", "Açlık / susuzluk baskısı", (("on", "Açık"), ("off", "Kapalı")), "on"),
)
ALL_OPTIONS = CUSTOM + WORLD_CUSTOM
CUSTOM_DEFAULTS = {k: d for k, _, _, d in ALL_OPTIONS}
PRESET_KEYS = tuple(k for k, _, _, _ in CUSTOM)                 # "Dünyayı Özelleştir" (her mod)
WORLD_KEYS = tuple(k for k, _, _, _ in WORLD_CUSTOM)            # Özelleştirilmiş Dünya modu
# Kayıtlı dünyada güvenle değiştirilebilen (dünyayı bozmayan) ayarlar
EDIT_KEYS = ("difficulty", "needs_rate", "nights", "hostile_opt", "needs_opt")
START_TIMES = {"morning": 0.30, "noon": 0.48, "evening": 0.70}
START_KITS = {"basic": {"axe": 1, "pickaxe": 1, "cooked_meat": 3, "torch": 3},
              "explorer": {"axe": 1, "pickaxe": 1, "fishing_rod": 1, "cooked_meat": 5, "torch": 5, "camp_kit": 1,
                           "bowl_water": 2}}


def rules_for(mode, overrides=None):
    r = dict(BASE)
    r.update(MODES[mode]["rules"])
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
    res = o.get("resources")
    if res == "scarce":
        r["scarcity"] = max(r["scarcity"], 0.3)
    elif res == "rich":
        r["scarcity"] = 0.0
    r["night_ext"] += {"short": -0.04, "long": 0.05}.get(o.get("nights"), 0.0)
    return r
