"""v0.5.1 klavye/fare: tuş atamaları (oyuncu değiştirebilir) ve varsayılanlar."""

ACTIONS = (("up", "Yukarı"), ("down", "Aşağı"), ("left", "Sol"), ("right", "Sağ"), ("attack", "Vur / Topla"),
           ("use", "Kullan"), ("block", "Savun"), ("dodge", "Kaçın"), ("run", "Koş"), ("inventory", "Çanta"),
           ("craft", "Üretim"), ("build", "İnşa Et"), ("rotate", "Döndür (inşa)"), ("map", "Harita"),
           ("journal", "Günlük"), ("health", "Sağlık"), ("pets", "Evcil hayvanlar"))
DEFAULT_KEYS = {"up": "w", "down": "s", "left": "a", "right": "d", "attack": "spacebar", "use": "f",
                "block": "q", "dodge": "x", "run": "shift", "inventory": "i", "craft": "c", "build": "b",
                "rotate": "r", "map": "m", "journal": "j", "health": "h", "pets": "p"}
# 1.0.0.4 (kullanıcı): çanta penceresi açıkken düğmelerin tuşları. Ayrı küme: oyundaki aynı tuşlarla çakışma sayılmaz.
# "shift+g" gibi birleşik tuş yazılabilir. Çantayı açan tuş (inventory) çantayı kapatır da.
BAG_ACTIONS = (("bag_use", "Kullan"), ("bag_drop", "1 Bırak"), ("bag_drop_all", "Hepsini Bırak"), ("bag_del", "Sil"),
               ("bag_split", "Böl"), ("bag_sort", "Sırala"), ("bag_equip", "Ekipman"))
BAG_KEYS = {"bag_use": "f", "bag_drop": "g", "bag_drop_all": "shift+g", "bag_del": "delete", "bag_split": "b",
            "bag_sort": "r", "bag_equip": "e"}
DEFAULT_KEYS.update(BAG_KEYS)
SHIFTS = ("shift", "lshift", "rshift")
KEY_LABELS = {"spacebar": "Boşluk", "shift": "Shift", "lshift": "Shift", "rshift": "Sağ Shift", "tab": "Tab",
              "enter": "Enter", "up": "Yukarı ok", "down": "Aşağı ok", "left": "Sol ok", "right": "Sağ ok",
              "lctrl": "Ctrl", "rctrl": "Sağ Ctrl", "alt": "Alt", "backspace": "Geri sil",
              "delete": "Delete", "insert": "Insert", "home": "Home", "end": "End", "pageup": "Page Up",
              "pagedown": "Page Down"}


def bindings(settings):
    b = dict(DEFAULT_KEYS)
    for k, v in (settings.get("keybinds") or {}).items():
        if k in b and isinstance(v, str) and v:
            b[k] = v
    return b


def rebind(saved, act, key):
    """Kayıtlı atamalara yenisini ekler; aynı kümede (oyun ya da çanta) bir tuş iki eyleme atanmaz."""
    kb = dict(saved or {})
    bag = act in BAG_KEYS
    for a, k in list(kb.items()):
        if k == key and (a in BAG_KEYS) == bag:
            kb.pop(a)
    kb[act] = key
    return kb


def bag_action(kb, name, shift):
    """Çanta açıkken basılan tuşun eylemi: bag_* , "inventory" (kapat) ya da None. Atanmış tuş varsayılandan önce gelir."""
    keys = [a for a, _ in BAG_ACTIONS]
    keys.sort(key=lambda a: kb[a] == BAG_KEYS[a])
    if shift:
        hit = next((a for a in keys if kb[a] == "shift+" + name), None)
        if hit:
            return hit
    hit = next((a for a in keys if kb[a] == name), None)
    if hit is None and name == kb["inventory"]:
        return "inventory"
    return hit


def label(key):
    if key.startswith("shift+"):
        return "Shift + " + label(key[6:])
    return KEY_LABELS.get(key, key.upper() if len(key) == 1 else key)


def pressed(keys, name):
    if name == "shift":
        return bool(keys & {"shift", "lshift", "rshift"})
    return name in keys
