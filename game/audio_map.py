"""v1.0.0.3.4 ses kanalları ve altyazılar.

Her ses bir kanala bağlıdır; Ayarlar > Ses'te her kanalın düzeyi ayrı ayarlanır (genel ses ile çarpılır).
Erişilebilirlik > Altyazılar açıkken çalan her ses ekranda kısa bir açıklama olarak gösterilir."""

CHANNELS = (("music", "Arka plan müziği"), ("sfx", "Ses efektleri"), ("ambient", "Çevresel sesler"),
            ("blocks", "Bloklar"), ("hostile", "Düşman canlılar"), ("friendly", "Dost canlılar"),
            ("players", "Oyuncular"), ("weather", "Hava durumu"))

# kanal -> sesler. Listede olmayan ses "players" sayılır.
_GROUPS = {
    "blocks": ("break", "chop", "crumble", "dig", "mine", "place", "hoe", "gather", "harvest", "crystal", "open",
               "anvil", "craft"),
    "hostile": ("roar", "bite", "slam", "warn", "zap", "gas_hiss"),
    "friendly": ("pet", "talk", "village", "moo", "baa", "cluck", "neigh", "insect", "cricket"),
    "ambient": ("bird", "cave", "drip", "fire", "gas", "rumble", "wind", "waves", "forest", "night_amb", "boat",
                "cook", "sizzle", "bubble", "ice", "ambient_day", "ambient_night", "ambient_cave"),
    "weather": ("rain", "thunder", "storm"),
    "music": ("music_day", "music_night", "music_cave", "music_apoc", "music_menu", "music_calm"),
}
_GROUPS["sfx_ui"] = ("ui_cozy_click", "ui_cozy_click2", "ui_cozy_confirm", "ui_cozy_back", "ui_cozy_open",
                     "ui_cozy_close", "ui_cozy_toggle_on", "ui_cozy_toggle_off", "ui_cozy_tab", "ui_cozy_error",
                     "ui_cozy_success", "ui_cozy_reward", "ui_cozy_coin", "ui_cozy_levelup", "ui_cozy_notify")
CHANNEL_OF = {snd: ch for ch, names in _GROUPS.items() for snd in names}
CHANNEL_OF.update({n: "sfx" for n in _GROUPS.pop("sfx_ui")})      # v1.0.0.3.6 arayüz sesleri: Ses efektleri
EFFECT_CHANNELS = {"blocks", "hostile", "friendly", "players"}      # Ses efektleri bunları da etkiler

CAPTIONS = {
    "achievement": "Başarım kazanıldı", "anvil": "Örs çınlıyor", "bird": "Kuş ötüyor", "bite": "Isırık",
    "block": "Kalkanla savunma", "break": "Bir şey kırıldı", "cart": "Vagon gıcırdıyor", "cave": "Mağara uğultusu",
    "chop": "Balta vuruşu", "coin": "Sikke şıngırtısı", "craft": "Üretim yapılıyor", "crit": "Kritik vuruş",
    "crumble": "Taş ufalanıyor", "crystal": "Kristal çınlaması", "dig": "Kazı", "discover": "Yeni keşif",
    "dodge": "Kaçınma", "drink": "İçiliyor", "drip": "Su damlıyor", "eat": "Yeniyor", "fall": "Düşme",
    "fire": "Ateş çıtırdıyor", "gas": "Gaz tıslıyor", "gather": "Toplanıyor", "harvest": "Hasat",
    "hit": "Vuruş", "hoe": "Toprak çapalanıyor", "mine": "Kazma vuruşu", "open": "Açılıyor", "pet": "Evcil hayvan",
    "pickup": "Eşya alındı", "place": "Yerleştirildi", "pour": "Su dökülüyor", "rain": "Yağmur yağıyor",
    "roar": "Kükreme", "rumble": "Yer gürlüyor", "shoot": "Atış", "slam": "Ağır darbe", "splash": "Su sıçradı",
    "swing": "Savurma", "talk": "Konuşma", "trap": "Tuzak", "victory": "Zafer", "village": "Köy sesleri",
    "warn": "Tehlike uyarısı", "zap": "Şimşek çaktı", "thunder": "Gök gürlüyor", "heal": "İyileşme",
    "wind": "Rüzgâr esiyor", "waves": "Dalga sesi", "forest": "Orman sesleri", "night_amb": "Gece sesleri",
    "cricket": "Cırcır böceği", "insect": "Böcek vızıltısı", "moo": "İnek böğürüyor", "baa": "Koyun meliyor",
    "cluck": "Tavuk gıdaklıyor", "neigh": "At kişniyor", "boat": "Kürek sesi", "cook": "Yemek pişiyor",
    "sizzle": "Cızırtı", "bubble": "Kaynıyor", "ice": "Buz çatırdıyor", "storm": "Fırtına",
}


def channel_of(name):
    if name.startswith("voice_"):
        return "players"
    if name.startswith("music_"):
        return "music"
    if name in CHANNEL_OF:
        return CHANNEL_OF[name]
    if name.startswith("amb_"):                           # v0.4–0.6 PDF: canlı sesleri dost/düşman, gerisi ortam
        low = name[4:]
        if low in ("wolf", "bear", "boar", "snake", "croc", "jaguar", "mosquito", "vulture", "slosh"):
            return "hostile"
        if low in ("bat", "bee", "beetle", "camel", "chicken", "cicada", "clockwork", "cow", "cricket", "crow", "deer", "duck",
                   "eagle", "fox", "frog", "glowbug", "goat", "heron", "horse", "monkey", "owl", "parrot", "sheep",
                   "squeak", "toad"):
            return "friendly"
        return "ambient"
    if name.startswith("ambient_"):
        return "ambient"
    if name.startswith("sfx_"):
        low = name[4:]
        if any(k in low for k in ("wolf", "bear", "boar", "snake", "hostile", "growl", "roar")):
            return "hostile"
        if any(k in low for k in ("cow", "sheep", "chicken", "horse", "bird", "insect", "cricket", "cat", "dog",
                                  "rabbit", "deer", "frog", "bee")):
            return "friendly"
        if any(k in low for k in ("ice", "snow", "rain", "wind", "storm")):
            return "weather"
        return "sfx"
    return "players"


def caption_of(name):
    if name.startswith("voice_"):
        return "Karakter sesi"
    if name.startswith("music_"):
        return None
    return CAPTIONS.get(name)


def volume_for(settings, name):
    """Genel ses × kanal (× ses efektleri). 0 ise çalınmaz."""
    if not settings.get("sound_on", True):
        return 0.0
    v = float(settings.get("volume", 0.6))
    ch = channel_of(name)
    v *= float(settings.get("vol_" + ch, 1.0))
    if ch in EFFECT_CHANNELS:
        v *= float(settings.get("vol_sfx", 1.0))
    return max(0.0, min(1.0, v))
