"""v1.0.0.3.4 çoklu dil hazırlığı. Oyunun kaynak dili Türkçedir; t("metin") seçili dilde karşılığı varsa onu,
yoksa Türkçesini döndürür. Yeni dil eklemek için LANGS'e ad ve TABLES'a sözlük eklenir.
Şimdilik İngilizce: ana menü, ayarlar, ortak pencere düğmeleri ve oyun içi düğmeler (beta)."""

LANGS = (("tr", "Türkçe"), ("en", "English (beta)"))

TABLES = {
    "en": {
        # ana menü
        "Giriş": "Play", "Çok Oyunculu": "Multiplayer", "Modlar": "Mods", "Ayarlar": "Settings",
        "Oyun Hakkında": "About", "Market": "Market",
        # ortak
        "Ara…": "Search…", "Kapat": "Close", "Açık": "On", "Kapalı": "Off", "Sonuç yok.": "No results.",
        # ayarlar
        "Genel": "General", "Görüntü": "Video", "Arayüz": "Interface", "Tema ve Doku": "Theme & Textures",
        "Ses": "Sound", "Dokunmatik": "Touch", "Klavye / Fare": "Keyboard / Mouse", "Kumanda": "Gamepad",
        "Erişilebilirlik": "Accessibility", "Dil": "Language", "Beta": "Beta", "Arayüz boyutu": "Interface size",
        "Yazı boyutu": "Text size", "Ses düzeyi": "Master volume", "Sesler": "Sounds", "Koordinatlar": "Coordinates",
        "Öğretici mod": "Tutorial mode", "Altyazılar": "Subtitles", "Oyun içi efektler": "In-game effects",
        "Hava durumunu göster": "Show weather", "Kontrol türü": "Control type",
        # oyun içi
        "Vur / Topla": "Hit / Gather", "Kullan": "Use", "Savun": "Block", "Kaçın": "Dodge", "İnşa": "Build",
        "Çanta": "Bag", "Günlük": "Journal",
    },
}

_LANG = ["tr"]


def set_lang(code):
    _LANG[0] = code if code in TABLES or code == "tr" else "tr"
    return _LANG[0]


def lang():
    return _LANG[0]


def t(text):
    tab = TABLES.get(_LANG[0])
    return tab.get(text, text) if tab else text


def fold(s):
    """v1.0.0.3.4: aramalar için Türkçe büyük/küçük harf eşleme ("İp" aranırken "ip" de bulunur)."""
    return (s or "").replace("İ", "i").replace("I", "i").lower().replace("ı", "i").replace("i̇", "i")
