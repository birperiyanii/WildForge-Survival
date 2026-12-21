"""v0.5.0 (PDF §16) keşif günlüğü kayıtlarına konum ve harita bağlantısı.

Günlüğe düşen her olay ve her ilk keşif (biyom, canlı, balık, eser, mineral, yemek, etkinlik...) oyuncunun o anki
konumuyla (karo x, y ve katman) saklanır. Günlükteki 'Harita' düğmesi haritayı o noktaya ortalar.
Veri: journal["where"] = {anahtar: [tx, ty, katman]}; anahtar olay için "e|gün|saat|metin", kitap için
"b|tür|kimlik". Eski kayıtlarda alan yoktur (konumsuz kayıtlar düğmesiz gösterilir)."""

from .config import TILE

MAX_WHERE = 400


def _here(g):
    p = g.player
    return [int(p.x // TILE), int(p.y // TILE), int(getattr(g, "depth", 0) or 0)]


def _book(g):
    w = g.journal.get("where")
    if not isinstance(w, dict):
        w = g.journal["where"] = {}
    if len(w) > MAX_WHERE:
        for k in list(w)[: len(w) - MAX_WHERE + 50]:
            del w[k]
    return w


def event_key(day, clock, text):
    return "e|%s|%s|%s" % (day, clock, text)


def note_event(g, day, clock, text):
    try:
        _book(g)[event_key(day, clock, text)] = _here(g)
    except Exception:
        pass


def note_mark(g, kind, key):
    try:
        _book(g)["b|%s|%s" % (kind, key)] = _here(g)
    except Exception:
        pass


def where_event(g, entry):
    """Günlük olay satırının konumu [tx, ty, katman] ya da None."""
    w = g.journal.get("where") or {}
    return w.get(event_key(entry[0], entry[1], entry[2]))


def where_mark(g, kind, key):
    w = g.journal.get("where") or {}
    return w.get("b|%s|%s" % (kind, key))


def show_on_map(g, loc, label):
    """Haritada geçici bir 'Günlük' işareti bırakır (aynı noktaya ikinci kez eklemez)."""
    tx, ty, layer = loc
    for m in g.map_markers:
        if m.get("journal") and m["tx"] == tx and m["ty"] == ty:
            return m
    m = {"tx": tx, "ty": ty, "layer": layer, "kind": "custom", "label": label[:24], "journal": True}
    g.map_markers.append(m)
    js = [x for x in g.map_markers if x.get("journal")]
    if len(js) > 5:
        g.map_markers.remove(js[0])
    return m
