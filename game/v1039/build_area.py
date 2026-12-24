"""1.0.0.3.9 inşa modunda parmakla alan seçerek yerleştirme (kullanıcı: "Oyuncu inşa modundayken dokunma
işlemleri ile 4x4 karoya kendi seçimiyle yapı yerleştirebilir."; seçtiği örnek "Parmakla alan seç",
v1.0.0.3.9/insa-4x4/insa-4x4-ornek.png orta sütun).

Dünyada bir karoya dokunup sürükleyince başlangıç karosundan parmağın altındaki karoya kadar en çok 4x4 karoluk
bir dikdörtgen seçilir. Parmak kalkınca seçili parça, alandaki her uygun karoya malzeme yettiği sürece TEK
DOKUNUŞLA YERLEŞTİRMENİN AYNI YOLUYLA (Game.build_confirm / Game.build_remove) konur ya da kaldırılır; böylece
maliyet, kurallar, duvar yönü, yükseklik kuralları ve çok oyunculu eşitleme tek karodaki gibi işler.
İnşa menzili dışındaki karolar atlanır. Kısa dokunuş (başlangıç karosundan çıkmayan) bugünkü gibi tek karo seçer.
Çizim ve dokunuş: ui/v1039_build_area.py. Kayda dokunmaz."""

import math

from ..config import TILE
from ..items import ITEMS

AREA_MAX = 4                     # en çok 4x4 karo


def area_rect(start, cur, n=AREA_MAX):
    """Başlangıç karosundan parmağın karosuna, her eksende en çok n karo. (x0, y0, x1, y1), uçlar dahil."""
    sx, sy = start
    cx, cy = cur
    dx = max(-(n - 1), min(n - 1, cx - sx))
    dy = max(-(n - 1), min(n - 1, cy - sy))
    ex, ey = sx + dx, sy + dy
    return min(sx, ex), min(sy, ey), max(sx, ex), max(sy, ey)


def area_tiles(start, cur, n=AREA_MAX):
    """Alandaki karolar; başlangıç karosundan başlayıp parmağa doğru (malzeme biterse önce başlangıç tarafı
    dolar)."""
    x0, y0, x1, y1 = area_rect(start, cur, n)
    sx, sy = start
    xs = list(range(x0, x1 + 1)) if sx <= x0 else list(range(x1, x0 - 1, -1))
    ys = list(range(y0, y1 + 1)) if sy <= y0 else list(range(y1, y0 - 1, -1))
    return [(x, y) for y in ys for x in xs]


def area_size(start, cur, n=AREA_MAX):
    x0, y0, x1, y1 = area_rect(start, cur, n)
    return x1 - x0 + 1, y1 - y0 + 1


def in_range(g, tx, ty):
    """Game.build_set_cursor ile aynı menzil ölçüsü."""
    from ..game_state import BUILD_RANGE
    p = g.player
    return math.hypot((tx + 0.5) * TILE - p.x, (ty + 0.5) * TILE - p.y) <= BUILD_RANGE


def _remove_target(g, tx, ty):
    from ..world import STRUCTURES
    w = g.world
    for getter in (w.obj_at, w.roof_at, w.floor_at):
        o = getter(tx, ty)
        if o and o["kind"] in STRUCTURES:
            return o
    return None


def tile_status(g, tx, ty):
    """(uygun mu, neden). Tek karodaki önizlemeyle aynı denetimler (Game.build_preview /
    Game.build_remove_target): menzil, yer uygunluğu (engel, yükseklik/eğim, dolu karo), malzeme."""
    b = g.build
    if b is None:
        return False, "off"
    if not in_range(g, tx, ty):
        return False, "far"
    if b.get("remove"):
        return (True, "") if _remove_target(g, tx, ty) is not None else (False, "empty")
    kind = ITEMS[b["piece"]]["place"]
    ok = g._placement_ok(kind, tx, ty) or g._wall_join_ok(kind, tx, ty, b["rot"])
    if not ok:
        return False, "blocked"
    if not getattr(g, "is_client", False) and g.build_cost(b["piece"]) is None:
        return False, "cost"
    return True, ""


def area_preview(g, start, cur):
    """[(tx, ty, uygun, neden)] — sürüklerken çizilen ızgara için."""
    return [(x, y) + tile_status(g, x, y) for (x, y) in area_tiles(start, cur)]


def area_label(g, start, cur, cells=None):
    w, h = area_size(start, cur)
    txt = "%dx%d alan (%d karo)" % (w, h, w * h)
    if cells is not None:
        n_ok = sum(1 for c in cells if c[2])
        if n_ok < len(cells):
            txt += " · %d uygun" % n_ok
    if g.build is not None and g.build.get("remove"):
        txt = "Kaldır: " + txt
    return txt


def area_apply(g, start, cur):
    """Parmak kalkınca: alandaki her uygun karoya tek dokunuşun yoluyla yerleştirir ya da kaldırır.
    Dönüş: {"placed", "valid", "total", "short", "remove"}; oyuncuya tek bir özet ileti gösterilir."""
    b = g.build
    if b is None:
        return None
    tiles = area_tiles(start, cur)
    remove = bool(b.get("remove"))
    client = getattr(g, "is_client", False)
    snap = [list(m) for m in g.messages]          # karo başına iletiler yerine tek özet
    placed = valid = 0
    short = False
    for (tx, ty) in tiles:
        if not in_range(g, tx, ty):
            continue                                # menzil dışı: atlanır (kırmızı)
        if remove:
            if _remove_target(g, tx, ty) is None:
                continue
            valid += 1
            b["cursor"] = (tx, ty)
            if g.build_remove():
                placed += 1
            continue
        kind = ITEMS[b["piece"]]["place"]
        if not (g._placement_ok(kind, tx, ty) or g._wall_join_ok(kind, tx, ty, b["rot"])):
            continue
        valid += 1
        if short:
            continue
        if not client and g.build_cost(b["piece"]) is None:
            short = True                            # malzeme bitti: kalan karolar boş kalır
            continue
        b["cursor"] = (tx, ty)
        if g.build_confirm():
            placed += 1
    if g.build is not None:
        g.build["cursor"] = None        # tek karo önizlemesi dolu alanın köşesinde kırmızı kalmasın: öndeki karoya döner
    g.messages[:] = snap
    if remove:
        g.msg(("%d parça kaldırıldı." % placed) if placed else "Bu alanda kaldırılabilecek bir yapı yok.", 2.0)
    elif short:
        g.msg("Malzeme yetmedi: %d/%d" % (placed, valid), 2.5)
    elif valid == 0:
        g.msg("Bu alanda yerleştirilecek uygun karo yok.", 2.0)
    else:
        g.msg("%d parça yerleştirildi." % placed, 2.0)
    return {"placed": placed, "valid": valid, "total": len(tiles), "short": short, "remove": remove}
