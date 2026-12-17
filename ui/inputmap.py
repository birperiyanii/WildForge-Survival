"""v0.5.1 klavye/fare: tuş atamaları (oyuncu değiştirebilir) ve varsayılanlar."""

ACTIONS = (("up", "Yukarı"), ("down", "Aşağı"), ("left", "Sol"), ("right", "Sağ"), ("attack", "Vur / Topla"),
           ("use", "Kullan"), ("block", "Savun"), ("dodge", "Kaçın"), ("run", "Koş"), ("inventory", "Çanta"),
           ("craft", "Üretim"), ("build", "İnşa Et"), ("rotate", "Döndür (inşa)"), ("map", "Harita"),
           ("journal", "Günlük"), ("health", "Sağlık"), ("pets", "Evcil hayvanlar"), ("spellbook", "Büyü Kitabı"),
           ("spell1", "Büyü 1"), ("spell2", "Büyü 2"), ("spell3", "Büyü 3"), ("spell4", "Büyü 4"),
           ("power", "Güçlü saldırı"), ("target", "Hedef seç"))
DEFAULT_KEYS = {"up": "w", "down": "s", "left": "a", "right": "d", "attack": "spacebar", "use": "f",
                "block": "q", "dodge": "x", "run": "shift", "inventory": "i", "craft": "c", "build": "b",
                "rotate": "r", "map": "m", "journal": "j", "health": "h", "pets": "p", "spellbook": "g",
                "spell1": "z", "spell2": "v", "spell3": "n", "spell4": "t", "power": "e", "target": "tab"}
KEY_LABELS = {"spacebar": "Boşluk", "shift": "Shift", "lshift": "Shift", "rshift": "Sağ Shift", "tab": "Tab",
              "enter": "Enter", "up": "Yukarı ok", "down": "Aşağı ok", "left": "Sol ok", "right": "Sağ ok",
              "lctrl": "Ctrl", "rctrl": "Sağ Ctrl", "alt": "Alt", "backspace": "Geri sil"}


def bindings(settings):
    b = dict(DEFAULT_KEYS)
    for k, v in (settings.get("keybinds") or {}).items():
        if k in b and isinstance(v, str) and v:
            b[k] = v
    return b


def label(key):
    return KEY_LABELS.get(key, key.upper() if len(key) == 1 else key)


def pressed(keys, name):
    if name == "shift":
        return bool(keys & {"shift", "lshift", "rshift"})
    return name in keys
