"""1.0.0.4.3 kısayol tuşları (Tuş ekle): ye, iç, bandaj. Önce Alet ve İhtiyaç yuvası, sonra envanter. Saf Python."""

from ..items import ITEMS
from ..net.sync43 import command
from ..v1038_kit import KIT_INDEX, kind_of

WHAT = {"food": (("food", "food2"), "Yiyecek yok."), "water": (("water", "water2"), "İçecek yok."), "bandage": (("bandage",), "Bandaj yok.")}


@command("quick43")
def quick(g, what):
    if what not in WHAT or g.dead:
        return False
    keys, none = WHAT[what]
    for k in keys:
        if g.kit.slots[KIT_INDEX[k]]:
            g._with_kit_item(k, g.eat, g.hotbar_index)
            return True
    best = None
    for i, s in enumerate(g.inventory.slots):
        if s and kind_of(s[0]) == what:
            d = ITEMS[s[0]]
            v = d.get("food", 0) if what == "food" else d.get("water", 0)
            if what == "food" and v <= 0:
                continue
            if best is None or v > best[0]:
                best = (v, i)
    if best is None:
        g.msg(none, 1.5)
        return False
    g.eat(best[1])
    return True


@command("kituse43")
def kit_use(g, key):
    """Alet ve İhtiyaç'taki aracı kutusundan kurar."""
    return g.kit_use(str(key))
