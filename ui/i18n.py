"""v1.1.1 çoklu dil altyapısı (kullanıcı kararı 2026-12-17: Türkçe, İngilizce, Fransızca, İtalyanca, İspanyolca,
Almanca).

Kaynak dil Türkçedir: kodda yazılan Türkçe metin anahtardır; T("Ayarlar") seçili dilde karşılığını verir,
karşılığı yoksa Türkçe metni aynen döndürür (eksik çeviri oyunu bozmaz). Çeviriler assets/lang/<kod>.json
dosyalarındadır (düz anahtar -> metin). Yeni metin eklemek için yalnız JSON'a satır eklenir.

Kapsam (v1.1.1): ana menü, Ayarlar penceresinin tamamı, duraklatma menüsü, HUD düğmeleri ve sık kullanılan
ortak sözcükler. Oyun içi diğer metinler (eşya adları, görevler, diyaloglar) şimdilik Türkçe kalır; aşamalı
olarak eklenecek. Fransızca, İtalyanca, İspanyolca ve Almanca çeviriler Claude tarafından yapıldı; ana dili
konuşan birinin gözden geçirmesi önerilir."""
import json
import os

LANGS = (("tr", "Türkçe"), ("en", "English"), ("fr", "Français"), ("it", "Italiano"), ("es", "Español"),
         ("de", "Deutsch"))
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "lang")

_lang = "tr"
_table = {}


def set_language(code):
    global _lang, _table
    code = code if code in dict(LANGS) else "tr"
    _lang = code
    _table = {}
    if code != "tr":
        try:
            with open(os.path.join(ROOT, code + ".json"), encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                _table = {k: v for k, v in data.items() if isinstance(v, str) and v}
        except (OSError, ValueError):
            _table = {}
    return _lang


def language():
    return _lang


def T(text):
    """Türkçe kaynak metnin seçili dildeki karşılığı (yoksa kendisi)."""
    if _lang == "tr" or not text:
        return text
    return _table.get(text, text)


def Tf(text, *args):
    """Biçimli metin: T("Gün %d") % args."""
    t = T(text)
    try:
        return t % args
    except (TypeError, ValueError):
        return text % args


def coverage(code):
    """Bir dil dosyasının, Türkçe kaynak listesindeki (assets/lang/keys.json) metinlerin ne kadarını karşıladığı."""
    try:
        with open(os.path.join(ROOT, "keys.json"), encoding="utf-8") as f:
            keys = json.load(f)
        with open(os.path.join(ROOT, code + ".json"), encoding="utf-8") as f:
            tab = json.load(f)
    except (OSError, ValueError):
        return 0.0
    if not keys:
        return 0.0
    return sum(1 for k in keys if tab.get(k)) / float(len(keys))
