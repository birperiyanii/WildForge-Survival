"""1.0.0.4 Tozlu Kar çizimi: karo dokusu ve gövdenin kara batması (game/v1040/powder.py).

Batma: gövde aşağı çizilir, ayak çizgisinin altı o yerin kendi zemin dokusuyla örtülür. Böylece hangi yönde ve
karede olursa olsun alt bacak görünmez."""
from game.v1040.powder import sink_of

TILE = 32
PS = 2


def install():
    from . import sprites as S
    _dt = S._derive_tiles

    def _derive_tiles(tiles):
        tiles = _dt(tiles)
        if "powder_snow" not in tiles and "snow" in tiles:
            def fn(r, g, b, x, y):
                h = (x * 73 + y * 151 + x * y * 7) % 23
                k = 14 if h < 4 else (-10 if h == 9 else 5)
                return tuple(max(0, min(255, int(v + (255 - v) * 0.35 + k))) for v in (r, g, b))
            tiles["powder_snow"] = [S._recolor(rows, fn) for rows in tiles["snow"]]
        return tiles
    S._derive_tiles = _derive_tiles
    S._TILES = None


def ground_patch(r, pool, x0, y0, x1, y1):
    """Ekrandaki zemin dokusundan aynı yerin parçası (dünya koordinatı, chunk sınırında bölünür)."""
    cs = 16 * TILE
    x0, y0, x1, y1 = (int(round(v / PS)) * PS for v in (x0, y0, x1, y1))
    y = y0
    while y < y1:
        cy = int(y // cs)
        ye = min(y1, (cy + 1) * cs)
        x = x0
        while x < x1:
            cx = int(x // cs)
            xe = min(x1, (cx + 1) * cs)
            tex = r.chunk_tex.get((cx, cy))
            if tex is not None:
                k = tex.width / float(cs)
                reg = tex.get_region((x - cx * cs) * k, (y - cy * cs) * k, (xe - x) * k, (ye - y) * k)
                pool.draw(reg, x, y, xe - x, ye - y, getattr(r, "_trgba40", (1, 1, 1, 1)))
            x = xe
        y = ye


def sink_px(w, x, y, height):
    """Batan yükseklik (dünya birimi, sanat pikseline yuvarlı)."""
    k = sink_of(w, x, y)
    return max(PS, int(round(height * k / PS)) * PS) if k else 0


def cover(r, pool, x, foot, half, s):
    """Ayak çizgisi foot olan, s kadar aşağı çizilmiş gövdenin gömülü bölümünü örter."""
    ground_patch(r, pool, x - half, foot - s - PS, x + half, foot)
