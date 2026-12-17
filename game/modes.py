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
    # Dünya özelleştirme
    "fire_spread": True,
    "tnt_explosions": True,
    "mob_loot": True,
    "natural_regen": True,
    "sleep_skip_night": True,
    "immediate_respawn": False,
    "friendly_fire": False,
    # Hileler
    "keep_inventory": False,
    "corpse_loot": False,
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


WORLD_OPTION_KEYS = (
    "fire_spread","tnt_explosions","mob_loot","natural_regen","sleep_skip_night",
    "immediate_respawn","friendly_fire","keep_inventory","corpse_loot","needs","hostile"
)

def rules_for(mode, overrides=None):
    r = dict(BASE)
    r.update(MODES.get(mode, MODES["infinite"])["rules"])
    if overrides:
        # Creative mevcut toggle davranışı korunur
        if mode == "creative":
            for k in MODES[mode].get("toggles", ()):
                if k in overrides:
                    r[k] = bool(overrides[k])
        # Dünya özelleştirme/hile seçenekleri (tüm modlarda uygulanabilir)
        for k in WORLD_OPTION_KEYS:
            if k in overrides:
                r[k] = bool(overrides[k])
    return r
