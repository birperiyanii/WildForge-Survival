"""1.0.0.4 göktaşı çizimi: ateş topu ve izi, düşeceği yerdeki gölge, kızgın krater parıltısı (game/v1040/meteor.py)."""
import math

TILE = 32


def quake(g):
    """Çarpmada kısa ekran sarsıntısı (dünya birimi)."""
    q = g.__dict__.get("quake40", 0.0)
    if q <= 0:
        return 0.0, 0.0
    a = 7.0 * min(1.0, q)
    return math.sin(g.play_time * 71) * a, math.cos(g.play_time * 83) * a


def _hot_tile(t):
    from game.biomes import BASALT, CRACKED
    return t in (CRACKED, BASALT)


def draw_ground(r, op, tx0, tx1, ty0, ty1):
    """Krater zemininde yanıp sönen kızıllık (nesnelerin altında)."""
    g = r.game
    if g.depth:
        return
    w = r.sprites.white
    t = g.play_time
    m = g.met40()
    for cx, cy, k in m["craters"]:
        if k <= 0.02 or not (tx0 - 5 <= cx <= tx1 + 5 and ty0 - 5 <= cy <= ty1 + 5):
            continue
        for j in range(-3, 4):
            for i in range(-3, 4):
                d = math.hypot(i, j)
                if d > 3.2 or not _hot_tile(g.world.tile_at(cx + i, cy + j)):
                    continue
                p = 0.5 + 0.5 * math.sin(t * 2.1 + i * 1.7 + j * 2.3)
                a = k * (0.34 - 0.07 * d) * (0.6 + 0.4 * p)
                op.draw(w, (cx + i) * TILE, (cy + j) * TILE, TILE, TILE, (1.0, 0.38 + 0.16 * p, 0.1, a))
    for tx, ty, left in m["fall"]:                       # düşeceği yer: büyüyen gölge ve kırmızı halka
        k = max(0.0, 1.0 - left / 6.0)
        x, y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        n = 28
        rad = 26 + 110 * k
        a = 0.35 + 0.35 * abs(math.sin(t * (3 + 6 * k)))
        for i in range(n):
            q = i * math.tau / n + t * 0.4
            op.draw(w, x + math.cos(q) * rad - 3, y + math.sin(q) * rad * 0.8 - 3, 6, 6, (1.0, 0.3, 0.2, a))
        s = 20 + 60 * k
        hh = s * 0.5                                     # piksel basamaklı elips gölge
        yy = -hh
        while yy < hh:
            ww = s * math.sqrt(max(0.0, 1 - ((yy + 2) / hh) ** 2))
            ww = round(ww / 4) * 4
            op.draw(w, x - ww, y + yy, 2 * ww, 4, (0, 0, 0, 0.2 + 0.16 * k))
            yy += 4


def draw_sky(r, op):
    """Ateş topu, izi ve kraterden yükselen kıvılcımlar (nesnelerin üstünde)."""
    g, sp = r.game, r.sprites
    if g.depth:
        return
    w = sp.white
    t = g.play_time
    m = g.met40()
    for cx, cy, k in m["craters"]:
        if k <= 0.02 or abs((cx + 0.5) * TILE - g.player.x) > 900 or abs((cy + 0.5) * TILE - g.player.y) > 600:
            continue
        for i in range(int(4 + 14 * k)):
            ph = (t * (0.35 + 0.05 * (i % 5)) + i * 0.137) % 1.0
            x = (cx + 0.5) * TILE + math.sin(i * 12.9) * 84 + math.sin(t * 1.6 + i) * 6
            y = (cy + 0.5) * TILE + math.cos(i * 7.3) * 58 + ph * 74
            if i % 3 == 0:                                # duman
                s = 8 + 14 * ph
                op.draw(w, x - s / 2, y, s, s, (0.32, 0.29, 0.31, 0.22 * k * (1 - ph)))
            else:
                op.draw(w, round(x / 2) * 2, round(y / 2) * 2, 4, 4, (1.0, 0.55 + 0.35 * (1 - ph), 0.2, k * (1 - ph)))
    for tx, ty, left in m["fall"]:
        far = left * 210.0
        x = (tx + 0.5) * TILE + far * 0.72
        y = (ty + 0.5) * TILE + far * 0.95
        s = 44 + 26 * max(0.0, 1 - left / 6.0)
        k = max(0.0, 1.0 - left / 6.0)
        dx, dy = (tx + 0.5) * TILE - g.player.x, (ty + 0.5) * TILE - g.player.y
        D = math.hypot(dx, dy)
        vx, vy = 0.6, 0.8                                 # kuyruğun yönü (geldiği yer)
        if D > 380:                                       # uzağa düşüyor: gökyüzünden geçişi ekranda görünür
            ux, uy = dx / D, dy / D
            q = -330 + 1000 * k
            x, y = g.player.x + ux * q, g.player.y + uy * q * 0.62 + 96 * (1 - k)
            s, vx, vy = 34, -ux, -uy * 0.8 + 0.25
        for i in range(26, 0, -1):                        # iz: arkaya doğru incelen alev, sonra duman ve kıvılcım
            q = i / 26.0
            L = i * s * 0.17
            jx, jy = math.sin(t * 17 + i * 2.4) * 5 * q, math.cos(t * 13 + i * 1.9) * 5 * q
            bx, by = x + L * vx + jx, y + L * vy + jy
            if q < 0.55:
                tx_ = sp.tex.get("met_ball_%d" % ((i + int(t * 12)) % 3))
                sz = s * (0.82 - 1.0 * q)
                if tx_ is not None:
                    op.draw(tx_, bx - sz / 2, by - sz / 2, sz, sz, (1, 0.9 - 0.5 * q, 0.8 - q, 0.8 * (1 - q)))
            else:
                sz = 5 + 7 * (i * 7 % 5) / 5.0
                op.draw(w, bx - sz / 2 + jy, by - sz / 2 + jx, sz, sz, (0.36, 0.32, 0.35, 0.55 * (1.15 - q)))
            if i % 4 == 0:
                op.draw(w, round((bx + jy * 3) / 2) * 2, round((by - jx * 3) / 2) * 2, 4, 4, (1.0, 0.8, 0.3, 0.9 * (1 - q)))
        tex = sp.tex.get("met_ball_%d" % (int(t * 12) % 3))
        if tex is not None:
            op.draw(tex, x - s / 2, y - s / 2, s, s, (1, 1, 1, 1))


def lights(g):
    """Gece ışık kaynakları: ateş topu ve kızgın kraterler [(x, y, yarıçap)]."""
    if g.depth:
        return []
    m = g.met40()
    out = [((c[0] + 0.5) * TILE, (c[1] + 0.5) * TILE, 90 + 110 * c[2]) for c in m["craters"] if c[2] > 0.02]
    out += [((f[0] + 0.5) * TILE + f[2] * 151, (f[1] + 0.5) * TILE + f[2] * 199, 230) for f in m["fall"]]
    return out
