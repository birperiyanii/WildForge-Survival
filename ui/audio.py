"""v1.1.1 ses kanalları ve açıklamalı alt yazılar (kullanıcı kararı 2026-12-17).

Kanallar: genel (ana), arka plan müziği, ses efektleri, çevresel ses, bloklar, düşman moblar, dost canlılar,
oyuncular, hava durumu. Bir sesin düzeyi = genel × kendi kanalı. Her ses bir kanala aittir.
Alt yazı: çalınan her ses için kısa Türkçe açıklama (Erişilebilirlik > Açıklamalı alt yazılar)."""

CHANNELS = (("vol_master", "Genel oyun sesi"), ("vol_music", "Arka plan müziği"), ("vol_sfx", "Ses efektleri"),
            ("vol_ambient", "Çevresel ses"), ("vol_blocks", "Bloklar"), ("vol_hostile", "Düşman moblar"),
            ("vol_friendly", "Dost canlılar"), ("vol_players", "Oyuncular"), ("vol_weather", "Hava durumu"))

CHANNEL_OF = {
    # bloklar ve yapılar
    "break": "vol_blocks", "chop": "vol_blocks", "crumble": "vol_blocks", "dig": "vol_blocks", "mine": "vol_blocks",
    "place": "vol_blocks", "hoe": "vol_blocks", "open": "vol_blocks", "anvil": "vol_blocks",
    # düşman moblar
    "roar": "vol_hostile", "bite": "vol_hostile", "slam": "vol_hostile", "trap": "vol_hostile",
    # dost canlılar
    "pet": "vol_friendly", "bird": "vol_friendly", "talk": "vol_friendly", "village": "vol_friendly",
    # oyuncular (kendin ve arkadaşların)
    "swing": "vol_players", "hit": "vol_players", "crit": "vol_players", "block": "vol_players",
    "dodge": "vol_players", "shoot": "vol_players", "zap": "vol_players", "eat": "vol_players",
    "drink": "vol_players", "pickup": "vol_players", "fall": "vol_players", "gather": "vol_players",
    "harvest": "vol_players", "pour": "vol_players", "splash": "vol_players",
    # hava durumu
    "rain": "vol_weather", "rumble": "vol_weather",
    # çevre
    "cave": "vol_ambient", "drip": "vol_ambient", "gas": "vol_ambient", "fire": "vol_ambient",
    "cart": "vol_ambient", "crystal": "vol_ambient",
    # genel efektler
    "achievement": "vol_sfx", "coin": "vol_sfx", "craft": "vol_sfx", "discover": "vol_sfx", "victory": "vol_sfx",
    "warn": "vol_sfx",
}

CAPTION = {
    "break": "Bir şey kırıldı", "chop": "Balta darbesi", "crumble": "Taş ufalanıyor", "dig": "Kazma sesi",
    "mine": "Kazma taşa vurdu", "place": "Bir şey yerleştirildi", "hoe": "Toprak çapalandı", "open": "Kapı/sandık açıldı",
    "anvil": "Örs sesi", "roar": "Kükreme", "bite": "Isırık", "slam": "Ağır darbe", "trap": "Tuzak kapandı",
    "pet": "Evcil hayvan sesi", "bird": "Kuş cıvıltısı", "talk": "Konuşma", "village": "Köy uğultusu",
    "swing": "Silah savruldu", "hit": "Darbe", "crit": "Kritik vuruş", "block": "Saldırı engellendi",
    "dodge": "Kaçınma", "shoot": "Ok/cıvata fırlatıldı", "zap": "Büyü sesi", "eat": "Yemek yeniyor",
    "drink": "Su içiliyor", "pickup": "Eşya alındı", "fall": "Düşme", "gather": "Toplandı", "harvest": "Hasat",
    "pour": "Su döküldü", "splash": "Su sıçradı", "rain": "Yağmur", "rumble": "Gök gürültüsü / sarsıntı",
    "cave": "Mağara yankısı", "drip": "Su damlıyor", "gas": "Gaz sızıntısı", "fire": "Ateş çıtırdıyor",
    "cart": "Maden arabası", "crystal": "Kristal çınlaması", "achievement": "Başarım kazanıldı",
    "coin": "Sikke", "craft": "Üretim tamamlandı", "discover": "Yeni keşif", "victory": "Zafer", "warn": "Uyarı",
    "music": "Müzik",
}


def channel(name):
    if name.startswith("voice_"):
        return "vol_friendly"
    return CHANNEL_OF.get(name, "vol_sfx")


def caption(name):
    if name.startswith("voice_"):
        return "Biri konuşuyor"
    return CAPTION.get(name, "")


def volume(settings, name):
    """Bir sesin çalınacağı düzey (0..1). Eski ayar 'volume' genel düzeyin yedeğidir."""
    if not settings.get("sound_on", True):
        return 0.0
    master = float(settings.get("vol_master", settings.get("volume", 0.6)))
    ch = "vol_music" if name == "music" else channel(name)
    return max(0.0, min(1.0, master * float(settings.get(ch, 1.0))))


DEFAULTS = {k: (0.6 if k == "vol_master" else (0.5 if k == "vol_music" else 1.0)) for k, _ in CHANNELS}
