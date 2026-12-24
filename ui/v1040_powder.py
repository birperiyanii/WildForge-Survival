"""1.0.0.4 Tozlu Kar ve Kum Birikintisi çizimi (game/v1040/powder.py, storms.py).

Görünüm (kullanıcı 2026-12-24 23:22 "1"): kabarık yığın. Pamuk gibi tümsekler, sağ altı gölgeli, kenarı yükselmiş.
Tümsek deseni dünyaya sabittir; karo sınırında tekrar etmez. Öbeğin kıvrımlı kenarı zemin geçişinden gelir.
Batma: gövde aşağı çizilir, ayak çizgisinin altı o yerin kendi zemin dokusuyla örtülür, çevresine kabarık halka konur."""
import math

from game.v1040.powder import sink_of

TILE = 32
PS = 2
P = 144                                   # tümsek deseninin tekrar aralığı (sanat pikseli)
NAMES = ("powder_snow", "sand_drift")
SNOW = ((204, 218, 236), (240, 246, 253), (255, 255, 255), (184, 200, 224))      # gölge, orta, ışık, dış gölge
MARK = {254: 0, 253: 1}                   # alfa işareti: karo dokusunda hangi birikinti
_tone = []
_cols = {}


def _sand_cols(tiles):
    """Paketin kum renginden aynı ton basamakları."""
    r = tiles["sand"][0]
    n = len(r) * (len(r[0]) // 4)
    a = [sum(sum(row[c::4]) for row in r) / n for c in range(3)]
    f = lambda k, add: tuple(int(max(0, min(255, v * k + add))) for v in a)      # noqa: E731
    return f(0.84, -4), f(1.03, 6), f(1.10, 18), f(0.70, 0)


def install():
    from . import sprites as S
    from . import tileblend as TB
    TB.BLEND_PRIO.setdefault("powder_snow", 11)
    TB.BLEND_PRIO.setdefault("sand_drift", 11)
    S.TILE_NAMES[58] = "sand_drift"
    S.MAP_COLORS[58] = (236, 206, 138)
    _dt = S._derive_tiles

    def _derive_tiles(tiles):
        tiles = _dt(tiles)
        n = len(tiles["sand"][0])
        _cols[0] = SNOW
        _cols[1] = _sand_cols(tiles)
        for j, nm in enumerate(NAMES):
            row = bytes(_cols[j][1] + (254 - j,)) * n
            tiles[nm] = [[row] * n]
        return tiles
    S._derive_tiles = _derive_tiles
    S._TILES = None


def _tones():
    """P×P tablo: 0 gölge, 1 orta, 2 ışık (iki kat pürüzsüz gürültünün eğimi, ışık sol üstten)."""
    if _tone:
        return _tone
    from .tileblend import hash2

    def layer(cell, seed):
        n = P // cell
        g = [[hash2(seed, x, y) for x in range(n)] for y in range(n)]
        sm = [(k / cell) ** 2 * (3 - 2 * k / cell) for k in range(cell)]
        out = []
        for y in range(P):
            gy, fy = divmod(y, cell)
            a, b, ty = g[gy], g[(gy + 1) % n], sm[fy]
            row = [a[x] * (1 - ty) + b[x] * ty for x in range(n)]
            out.append([row[x // cell] * (1 - sm[x % cell]) + row[(x // cell + 1) % n] * sm[x % cell] for x in range(P)])
        return out
    A, B = layer(9, 11), layer(6, 13)
    h = [[A[y][x] * 0.82 + B[y][x] * 0.18 for x in range(P)] for y in range(P)]
    for y in range(P):
        up, dn = h[(y + 1) % P], h[y - 1]
        r = h[y]
        row = bytearray(P)
        for x in range(P):
            lit = -((r[(x + 1) % P] - r[x - 1]) - (up[x] - dn[x])) * 7.0
            row[x] = 2 if lit > 0.3 else (0 if lit < -0.42 else 1)
        _tone.append(bytes(row))
    return _tone


def paint(world, x0, y0, n, tpx, buf):
    """Chunk dokusunda birikinti piksellerine tümsek tonlarını ve yükselmiş kenarı işler."""
    from . import sprites as S
    tiles = set()
    for ty in range(y0 - 1, y0 + n + 1):
        for tx in range(x0 - 1, x0 + n + 1):
            if world.tile_at(tx, ty) in (57, 58):
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        a, b = tx + dx - x0, ty + dy - y0
                        if 0 <= a < n and 0 <= b < n:
                            tiles.add((a, b))
    if not tiles:
        return buf
    T = _tones()
    out = bytearray(buf)
    size = n * tpx
    W = size * 4
    blk = 2 if S._PACK is None else 1
    st = max(1, blk * tpx // 16)
    for a, b in tiles:
        for py in range(b * tpx, (b + 1) * tpx):
            ay = (((y0 * tpx + py) * 16 // tpx) // blk * blk) % P
            row = T[ay]
            o = py * W + a * tpx * 4
            for px in range(a * tpx, (a + 1) * tpx):
                m = MARK.get(buf[o + 3])
                if m is None:
                    if buf[o + 3] == 255:                      # öbeğin alt kenarının dışında yumuşak gölge
                        for k in (1, 2, 3):
                            q = o + k * st * W
                            if q >= len(buf):
                                break
                            m2 = MARK.get(buf[q + 3])
                            if m2 is not None:
                                c, al = _cols[m2][3], (0.75 if k == 1 else 0.4)
                                for j in (0, 1, 2):
                                    out[o + j] = int(buf[o + j] * (1 - al) + c[j] * al)
                                break
                else:
                    cs = _cols[m]
                    c = cs[row[(((x0 * tpx + px) * 16 // tpx) // blk * blk) % P]]
                    u = o + st * W
                    if u < len(buf) and buf[u + 3] not in MARK:
                        c = cs[2]
                    elif px >= st and buf[o - st * 4 + 3] not in MARK:
                        c = tuple((c[j] * 2 + cs[2][j] * 3) // 5 for j in (0, 1, 2))
                    out[o], out[o + 1], out[o + 2], out[o + 3] = c[0], c[1], c[2], 255
                o += 4
    return bytes(out)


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


_rims = {}


def _rim(kind, w):
    """Gövdenin çevresindeki kabarık halka: üstü ışıklı elips, altı gölgeli (w sanat pikseli genişlik)."""
    t = _rims.get((kind, w))
    if t is not None:
        return t
    from kivy.graphics.texture import Texture
    c = _cols.get(kind) or SNOW
    h = max(5, w * 2 // 5)
    dark = tuple(int(v * 0.8) for v in c[3])
    rows = []
    for y in range(h):                                        # alttan üste
        row = bytearray()
        for x in range(w):
            u = (x + 0.5 - w / 2.0) / (w / 2.0)
            top = ((y + 0.5 - (h + 2) / 2.0) / ((h - 2) / 2.0)) ** 2 + u * u
            low = ((y + 0.5 - h / 2.0) / (h / 2.0)) ** 2 + u * u
            if top < 0.72:
                col = c[2] + (255,)
            elif top <= 1.0:
                col = (c[1] if y > h / 2.0 else c[0]) + (255,)
            elif low <= 1.0:
                col = (dark if y < 1 else c[3]) + (255,)
            else:
                col = (0, 0, 0, 0)
            row += bytes(col)
        rows.append(bytes(row))
    t = Texture.create(size=(w, h), colorfmt="rgba")
    t.blit_buffer(b"".join(rows), colorfmt="rgba", bufferfmt="ubyte")
    t.mag_filter = t.min_filter = "nearest"
    _rims[(kind, w)] = t
    return t


def cover(r, pool, x, foot, half, s):
    """Ayak çizgisi foot olan, s kadar aşağı çizilmiş gövdenin gömülü bölümünü örter, çevresine halka koyar."""
    ground_patch(r, pool, x - half, foot - s - PS, x + half, foot)
    w = r.game.world
    kind = 1 if w.tile_at(int(x // TILE), int((foot + 8) // TILE)) == 58 else 0
    n = max(8, int(half * 0.92)) // 2 * 2
    t = _rim(kind, n)
    pool.draw(t, round((x - n) / PS) * PS, round((foot - t.height * 0.55 * PS) / PS) * PS, n * PS, t.height * PS,
              getattr(r, "_trgba40", (1, 1, 1, 1)))


# ---------------------------------------------------------------- arkada kalan iz
TRAIL_T = 14.0


def track(r, g):
    """Karakterin birikintide açtığı oluk: son geçtiği noktalar (yalnız görünüm)."""
    lst = r.__dict__.setdefault("_trail40", [])
    now = g.play_time
    who = [("", g.player)] + [(n, q) for n, q in getattr(g, "remote_players", {}).items()]
    if getattr(g, "depth", 0) or getattr(g, "fly", False):
        who = []
    last = r.__dict__.setdefault("_trail_last", {})
    for n, p in who:
        if not sink_of(g.world, p.x, p.y):
            last.pop(n, None)
            continue
        q = last.get(n)
        if q is None or abs(q[0] - p.x) + abs(q[1] - p.y) > 60:
            last[n] = (p.x, p.y)
        elif math.hypot(q[0] - p.x, q[1] - p.y) >= 6:
            lst.append((q[0], q[1], p.x, p.y, now, 1 if g.world.tile_at(int(p.x // 32), int(p.y // 32)) == 58 else 0))
            last[n] = (p.x, p.y)
    if lst and (now - lst[0][4] > TRAIL_T or now < lst[0][4]):
        lst[:] = [e for e in lst if 0 <= now - e[4] <= TRAIL_T]
    del lst[:-160]
    return lst


def draw_trail(r, fp):
    g = r.game
    lst = track(r, g)
    if not lst:
        return
    now, wh = g.play_time, r.sprites.white
    w = g.world
    for half, i in ((9, 2), (6, 3), (3, 4)):                  # kabarık dudak, oluk, oluğun dibi
        for x0, y0, x1, y1, t, k in lst:
            c = (_cols.get(k) or SNOW)
            c = c[2] if i == 2 else (c[3] if i == 3 else tuple(int(v * 0.86) for v in c[3]))
            a = min(1.0, (TRAIL_T - (now - t)) / 5.0)
            for u in (0.0, 0.5):
                x = x0 + (x1 - x0) * u
                y = y0 + (y1 - y0) * u - 10
                if w.tile_at(int(x // 32), int((y + 4) // 32)) in (57, 58):
                    fp.draw(wh, round((x - half) / 2) * 2, round((y - half * 0.6) / 2) * 2, half * 2, round(half * 0.6) * 2,
                            (c[0] / 255.0, c[1] / 255.0, c[2] / 255.0, a))


# ---------------------------------------------------------------- fırtına perdesi
def draw_storm(r, rp, W, H, t, dt):
    """Tipi ve kum fırtınası: savrulan bulutlar ve hızlı taneler. Telefonda hafif: az sayıda dikdörtgen."""
    g = r.game
    pw = g.storm_power() if hasattr(g, "storm_power") and not getattr(g, "depth", 0) else 0.0
    kind = "sand" if pw and g.weather_id() == "sandstorm" else "snow"
    v = r.__dict__.setdefault("_storm_v", {"snow": 0.0, "sand": 0.0})
    kf = 1.0 - math.exp(-dt / 2.2)
    for k in v:
        v[k] += ((pw if k == kind else 0.0) - v[k]) * kf
    low = r.quality == "low"
    for k, a in v.items():
        if a < 0.02:
            continue
        snow = k == "snow"
        col = (0.93, 0.96, 1.0) if snow else (0.86, 0.68, 0.40)
        gust = 0.75 + 0.25 * math.sin(t * 0.9) * math.sin(t * 0.37 + 1.0)
        rp.draw(r.sprites.white, 0, 0, W, H, col + ((0.36 if snow else 0.28) * a * gust,))
        puff = getattr(r.sprites, "puff_steps", None) or r.sprites.puff
        for i in range(4 if low else 8):                     # savrulan yoğun bulutlar
            fx_, fy_, sp_ = r._drops[i * 3 + 2]
            size = (0.5 + fy_ * 0.4) * max(W, H)
            x = (fx_ * (W + size) + t * (260 + 160 * sp_)) % (W + size) - size
            y = fy_ * (H + size * 0.3) - size * 0.25 - math.sin(t * 0.7 + i) * 24
            rp.draw(puff, x, y, size, size * 0.42, col + ((0.38 if snow else 0.30) * a * gust,))
        z = r.zoom
        for i in range(int((60 if low else 130) * a)):        # hızlı taneler
            fx_, fy_, sp_ = r._drops[i % len(r._drops)]
            vx = (520 if snow else 640) * sp_
            x = (fx_ * W + t * vx + i * 37) % (W + 40) - 20
            y = (fy_ * H - t * (150 if snow else 40) * sp_ + math.sin(t * 2.1 + i) * 14) % H
            if snow:
                rp.draw(r.sprites.white, x, y, (4.5 + i % 3 * 2) * z * sp_, (1.6 + i % 3 * 0.5) * z * sp_, (1, 1, 1, 0.95))
            else:
                rp.draw(r.sprites.white, x, y, (8 + i % 4 * 3) * z * sp_, 1.2 * z, (1.0, 0.9, 0.62, 0.8))
