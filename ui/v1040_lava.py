"""1.0.0.4 Lav kabarcıkları (onaylı örnek: lav-ornek/, 2. fikir). Yer yer kabarcık şişer, patlar; patlayınca kısa bir
halka, koyu iz ve sıçrayan küçük kıvılcımlar. Kabuk ve nabız yok. Klasik: 2×2 blok."""

from kivy.graphics.texture import Texture

from game.config import TILE
from game.world import hash2
from . import sprites as S

PERIOD = 6.0
SHARE = 0.32                # bir turda kabarcık çıkaran lav karosu oranı
GROW = 0.55
P = 14                      # doku kenarı (sanat pikseli)
_TEX = {}


def _mk(fn, kl):
    c = P / 2.0 - 0.5
    buf = bytearray()
    for y in range(P):
        for x in range(P):
            xx, yy = ((x // 2) * 2 + 0.5, (y // 2) * 2 + 0.5) if kl else (x, y)
            buf += bytes(fn(xx - c, yy - c))
    t = Texture.create(size=(P, P), colorfmt="rgba")
    t.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    t.min_filter = t.mag_filter = "nearest"
    return t


def _set(kl):
    t = _TEX.get(kl)
    if t is not None:
        return t

    def disc(r):
        def f(dx, dy):
            d = (dx * dx + dy * dy) ** 0.5
            if d > r:
                return (0, 0, 0, 0)
            if r > 1.8 and ((dx + r * 0.35) ** 2 + (dy - r * 0.4) ** 2) ** 0.5 <= (1.2 if kl else 0.8):
                return (255, 246, 204, 255)
            if d > r - (1.6 if kl else 1.1):
                return (214, 86, 34, 255)
            return (255, 196, 92, 166)
        return f

    def ring(r):
        def f(dx, dy):
            d = (dx * dx + dy * dy) ** 0.5
            return (255, 214, 104, 204) if r - 1.4 < d <= r else (0, 0, 0, 0)
        return f
    grow = [_mk(disc(1.0 + 3.2 * (i / 7.0) ** 0.8), kl) for i in range(8)]
    rings = [_mk(ring(r), kl) for r in (4.6, 5.6, 6.4)]
    crater = _mk(lambda dx, dy: (150, 42, 22, 255) if (dx * dx + dy * dy) ** 0.5 <= 2.2 else (0, 0, 0, 0), kl)
    t = _TEX[kl] = (grow, rings, crater)
    return t


def draw(fp, sp, tx, ty, d, t, fx):
    """Bir lav karosunun kabarcığı. d: derinlik (1 kıyı); fx kapalıysa (düşük kalite) kıvılcım çizilmez."""
    k = 1 if hash2(61, tx, ty) < 0.66 else 2                  # tur uzunluğu 6 sn ya da 3 sn
    v = t / PERIOD * k + hash2(62, tx, ty)
    n = int(v)
    if hash2(63 + n % 977, tx, ty) > SHARE:
        return
    u = v - n
    kl = (S._PACK or "klasik").split("_")[0] == "klasik"
    m = 6 if d <= 1 else 2                                    # kıyıda ortada kalsın, toprağa taşmasın
    ax = m + int(hash2(64 + n % 977, tx, ty) * (16 - 2 * m))
    ay = m + int(hash2(65 + n % 977, tx, ty) * (16 - 2 * m))
    if kl:
        ax, ay = ax // 2 * 2, ay // 2 * 2
    x0, y0 = tx * TILE + ax * 2, ty * TILE + ay * 2           # 2 dünya birimi = 1 sanat pikseli
    grow, rings, crater = _set(kl)
    sz = P * 2
    if u < GROW:
        fp.draw(grow[min(7, int(u / GROW * 8))], x0 - P, y0 - P, sz, sz)
        return
    if u < 0.85:
        fp.draw(crater, x0 - P, y0 - P, sz, sz, (1, 1, 1, 0.55 * (1 - (u - GROW) / 0.3)))
    if u < 0.62:
        fp.draw(rings[min(2, int((u - GROW) / 0.07 * 3))], x0 - P, y0 - P, sz, sz)
    if not fx:
        return
    s = (u - GROW) * PERIOD / k
    if s > 1.1:
        return
    life = s / 1.1
    c = (1.0 - 0.137 * life, 0.84 - 0.605 * life, 0.408 - 0.314 * life, 0.3 + 0.7 * (1 - life))
    b = 4 if kl else 2
    for i in range(4 + int(hash2(66, tx + n, ty) * 3)):
        vx = (hash2(70 + i, tx + n, ty) - 0.5) * 24
        vy = 18 + hash2(80 + i, tx, ty + n) * 14
        px = x0 + int(vx * s) * 2
        py = y0 + int(vy * s - 17 * s * s) * 2
        if not kl and life < 0.5:
            fp.draw(sp.white, px - 2, py, 6, 2, c[:3] + (0.25,))
            fp.draw(sp.white, px, py - 2, 2, 6, c[:3] + (0.25,))
        fp.draw(sp.white, px, py, b, b, c)
