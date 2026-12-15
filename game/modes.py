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
MODE_ORDER = ["infinite", "brutal", "peaceful", "apocalypse", "creative"]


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
CUSTOM_DEFAULTS = {k: d for k, _, _, d in CUSTOM}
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
