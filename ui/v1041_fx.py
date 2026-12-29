"""1.0.0.4.1 görünüm: sıcak bölgenin kızgın zemini ve ısı titremesi, sıcak bölge ışığı."""
import math

from game.v1041.hotzone import zones_near

TILE = 32


def _h(a, b, c=0):
    return ((a * 73856093) ^ (b * 19349663) ^ (c * 83492791)) & 1023


def draw_air(r, op, tx0, tx1, ty0, ty1):
    g, w = r.game, r.game.world
    if not getattr(g, "depth", 0):
        return
    sp = r.sprites
    white, t = sp.white, g.play_time
    low = r.quality == "low"
    from game.world import BLOCKING_TILES
    for zx, zy, rad in zones_near(w, tx0, ty0, tx1, ty1):
        R = int(rad) + 1
        for ty in range(max(ty0, zy - R), min(ty1, zy + R + 1)):
            for tx in range(max(tx0, zx - R), min(tx1, zx + R + 1)):
                d = math.hypot(tx - zx, ty - zy) / rad
                if d >= 1.0 or w.tile_at(tx, ty) in BLOCKING_TILES:
                    continue
                k = 1.0 - d * d
                h = _h(tx, ty)
                p = 0.5 + 0.5 * math.sin(t * 1.7 + h * 0.05)
                op.draw(white, tx * TILE, ty * TILE, TILE, TILE, (1.0, 0.36, 0.08, 0.13 * k + 0.05 * k * p))
                if h % 3 == 0:                                   # kızgın çatlak: üç basamaklı piksel çizgi
                    x, y = tx * TILE + 4 + h % 9, ty * TILE + 6 + h % 13
                    a = k * (0.55 + 0.45 * p)
                    s = 1 if h & 8 else -1
                    for i in range(4):
                        yy = y + (6 if s < 0 else 0) + s * (i // 2 + i % 2) * 2
                        op.draw(white, x + i * 4, yy, 4, 2, (1.0, 0.62 + 0.25 * p, 0.2, a))
                        op.draw(white, x + i * 4, yy - 2, 4, 2, (0.75, 0.2, 0.06, a * 0.8))
                if not low and h % 5 == 0:                       # yükselen kor ve ısı buharı
                    ph = (t * 0.42 + h * 0.0173) % 1.0
                    ex = tx * TILE + h % 29 + math.sin(t * 2.1 + h) * 4
                    ey = ty * TILE + ph * 46
                    if h % 2:
                        op.draw(white, round(ex / 2) * 2, round(ey / 2) * 2, 3, 3, (1.0, 0.7, 0.28, k * (1 - ph)))
                    else:
                        q = 10 + 14 * ph
                        op.draw(sp.puff, ex - q / 2, ey, q, q, (1.0, 0.75, 0.55, 0.16 * k * (1 - ph)))


def lights(g):
    """Sıcak bölgeler karanlıkta hafifçe ışır."""
    if not getattr(g, "depth", 0):
        return []
    p = g.player
    tx, ty = int(p.x // TILE), int(p.y // TILE)
    return [((z[0] + 0.5) * TILE, (z[1] + 0.5) * TILE, z[2] * TILE * 0.9)
            for z in zones_near(g.world, tx - 24, ty - 16, tx + 24, ty + 16)]
