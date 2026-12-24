"""1.0.0.4 Yaratıcı modda biyomu parmakla alan seçerek yerleştirme (kullanıcı: "4x4 inşadaki gibi").

Biyom Değiştir aracı açıkken bir karoya dokunup sürükleyince başlangıçtan parmağa kadar dikdörtgen seçilir; parmak
kalkınca bütün alan seçili biyoma döner (tek işlem: Geri Al tek dokunuşla hepsini geri getirir). Kısa dokunuş
bugünkü fırça gibi çalışır. Çizim ve dokunuş: ui/v1040_biome_area.py."""

from ..biomes import DEEP, GRASS, WATER

AREA_MAX = 32                 # her eksende en çok karo


def rect(start, cur):
    from ..v1039.build_area import area_rect
    return area_rect(start, cur, AREA_MAX)


def label(g, start, cur):
    from ..biomes import BIOMES
    x0, y0, x1, y1 = rect(start, cur)
    w, h = x1 - x0 + 1, y1 - y0 + 1
    b = BIOMES.get(g._cr()["biome"])
    return "%s · %dx%d alan (%d karo)" % (b["name"] if b else g._cr()["biome"], w, h, w * h)


def apply(g, start, cur):
    """Dönüş: değişen karo sayısı (Yaratıcı değilse 0)."""
    from ..creative import BIOME_GROUND
    if not g.creative_ok():
        return 0
    st = g._cr()
    w = g.world
    bid = st["biome"]
    ground = BIOME_GROUND.get(bid, GRASS)
    bo = w.__dict__.setdefault("biome_over", {})
    x0, y0, x1, y1 = rect(start, cur)
    rec = g._rec()
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            rec["biomes"].append((x, y, bo.get((x, y)), bid))
            bo[(x, y)] = bid
            if w.tile_at(x, y) not in (WATER, DEEP):
                g._set_tile(rec, x, y, ground)
    n = len(rec["biomes"])
    g._push(rec, "Biyom Değiştir")
    return n
