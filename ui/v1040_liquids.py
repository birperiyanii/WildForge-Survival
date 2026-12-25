"""1.0.0.4 sıvı ve gaz hareketleri (kullanıcının onayladığı örnekler: lav-ornek/, sivi-gaz-ornek/):
  Lav: kabarcıklar ve kıvılcım · Bataklık Suyu: çamur kabarcıkları ve halkalar · Zehirli Su: yükselen zehirli buhar ·
  Mor Sıvı: yükselen ışık zerreleri · Sarı Sıvı: ışık halkaları · Pembe Sıvı: tatlı pembe buhar ·
  Siyah Sıvı: kıyıya uzanan gölgeler (v1040_waves.ShadowLayer) · Gazlar: bugünkü bulut, ağır ağır süzülür.
Parçacıklar karo başına, konumdan ve zamandan hesaplanır (kayıt ya da ağ verisi yok). Klasik: 2×2 blok, az ton."""

import math

from kivy.graphics.texture import Texture

from game.config import TILE
from game.world import hash2
from . import sprites as S

PERIOD = 6.0
TAU = math.pi * 2
_TEX = {}


def klasik():
    return (S._PACK or "klasik").split("_")[0] == "klasik"


def _mk(p, fn, kl):
    c = p / 2.0 - 0.5
    buf = bytearray()
    for y in range(p):
        for x in range(p):
            xx, yy = ((x // 2) * 2 + 0.5, (y // 2) * 2 + 0.5) if kl else (x, y)
            buf += bytes(int(v) for v in fn(xx - c, yy - c))
    t = Texture.create(size=(p, p), colorfmt="rgba")
    t.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    t.min_filter = t.mag_filter = "nearest"
    return t


def _bubble_set(key, fill, rim, hl, rmax):
    """8 büyüme karesi (14×14 sanat pikseli)."""
    kl = klasik()
    k = (key, kl)
    if k not in _TEX:
        def disc(r):
            def f(dx, dy):
                d = math.hypot(dx, dy)
                if d > r:
                    return (0, 0, 0, 0)
                if r > 1.8 and math.hypot(dx + r * 0.35, dy - r * 0.4) <= (1.2 if kl else 0.8):
                    return hl + (255,)
                return rim + (255,) if d > r - (1.6 if kl else 1.1) else fill + (166,)
            return f
        _TEX[k] = [_mk(14, disc(0.95 + (rmax - 0.95) * (i / 7.0) ** 0.8), kl) for i in range(8)]
    return _TEX[k]


def _rings(rmax, width, n=10):
    """Beyaz halka kareleri: yarıçap 1..rmax."""
    kl = klasik()
    k = ("ring", rmax, width, kl)
    if k not in _TEX:
        p = int(rmax + 2) * 2
        ww = width * (1.5 if kl else 1.0)
        _TEX[k] = [_mk(p, lambda dx, dy, r=1 + (rmax - 1) * i / (n - 1.0): (255, 255, 255, 255)
                       if r - ww < math.hypot(dx, dy) <= r else (0, 0, 0, 0), kl) for i in range(n)]
    return _TEX[k]


def _spot():
    k = ("spot", klasik())
    if k not in _TEX:
        _TEX[k] = _mk(6, lambda dx, dy: (255, 255, 255, 255) if math.hypot(dx, dy) <= 2.2 else (0, 0, 0, 0), k[1])
    return _TEX[k]


def _wisp():
    kl = klasik()
    k = ("wisp", kl)
    if k not in _TEX:
        def f(dx, dy):
            a = max(0.0, 1 - math.hypot(dx, dy) / 4.6)
            return (255, 255, 255, 255 * (round(a * 2) / 2 if kl else a))
        _TEX[k] = _mk(10, f, kl)
    return _TEX[k]


def _site(seed, tx, ty, t, share, d, k):
    """Bu karoda şu an doğan parçacık: (döngü payı 0..1, dünya x, dünya y, tur no) ya da None."""
    v = t / PERIOD * k + hash2(seed, tx, ty)
    n = int(v)
    q = n % 977
    if hash2(seed + 1 + q, tx, ty) > share:
        return None
    m = 6 if d <= 1 else 2                                    # kıyıda ortada kalsın, toprağa taşmasın
    ax = m + int(hash2(seed + 2 + q, tx, ty) * (16 - 2 * m))
    ay = m + int(hash2(seed + 3 + q, tx, ty) * (16 - 2 * m))
    if klasik():
        ax, ay = ax // 2 * 2, ay // 2 * 2
    return v - n, tx * TILE + ax * 2, ty * TILE + ay * 2, n   # 2 dünya birimi = 1 sanat pikseli


def _put(fp, tex, x, y, rgba=(1, 1, 1, 1)):
    w = tex.width * 2
    fp.draw(tex, x - w / 2, y - w / 2, w, w, rgba)


def _c(r, g, b):
    return (r / 255.0, g / 255.0, b / 255.0)


def _bubble(fp, st, tex, ring, crater, rmax, end=0.62):
    """Büyür, patlar (halka), koyu iz bırakır."""
    u, x, y, _n = st
    if u < end:
        _put(fp, tex[min(7, int(u / end * 8))], x, y)
        return
    if u < end + 0.28:
        _put(fp, _spot(), x, y, crater + (0.5 * (1 - (u - end) / 0.28),))
    if u < end + 0.08:
        rr = _rings(7, 1.4)
        _put(fp, rr[min(9, 5 + int((u - end) / 0.08 * 5))], x, y, ring + (0.78,))


def lava(fp, sp, tx, ty, d, t, fx):
    k = 1 if hash2(61, tx, ty) < 0.66 else 2
    st = _site(62, tx, ty, t, 0.32, d, k)
    if st is None:
        return
    _bubble(fp, st, _bubble_set("lava", (255, 196, 92), (214, 86, 34), (255, 246, 204), 4.2), _c(255, 214, 104),
            _c(150, 42, 22), 4.2, 0.55)
    u, x0, y0, n = st
    if not fx or u < 0.55:
        return
    s = (u - 0.55) * PERIOD / k
    if s > 1.1:
        return
    life = s / 1.1
    c = (1.0 - 0.137 * life, 0.84 - 0.605 * life, 0.408 - 0.314 * life, 0.3 + 0.7 * (1 - life))
    kl = klasik()
    b = 4 if kl else 2
    for i in range(4 + int(hash2(66, tx + n, ty) * 3)):       # kıvılcımlar
        vx = (hash2(70 + i, tx + n, ty) - 0.5) * 24
        vy = 18 + hash2(80 + i, tx, ty + n) * 14
        px, py = x0 + int(vx * s) * 2, y0 + int(vy * s - 17 * s * s) * 2
        if not kl and life < 0.5:
            fp.draw(sp.white, px - 2, py, 6, 2, c[:3] + (0.25,))
            fp.draw(sp.white, px, py - 2, 2, 6, c[:3] + (0.25,))
        fp.draw(sp.white, px, py, b, b, c)


def _ripple(fp, st, life, rmax, width, col, alpha):
    if st is None or st[0] > life:
        return
    s = st[0] / life
    a = alpha * (1 - s)
    if klasik():
        a = alpha * (0.75 if a > 0.4 else 0.35)
    _put(fp, _rings(rmax, width)[min(9, int(s * 10))], st[1], st[2], col + (a,))


def marsh(fp, sp, tx, ty, d, t, fx):
    """Çamur kabarcıkları ve halkalar (bataklık hep sığdır: kıyı karosunda ortada kalır)."""
    st = _site(301, tx, ty, t, 0.2, 1, 1 + (hash2(300, tx, ty) < 0.5))
    if st is not None and st[0] < 0.92:
        _bubble(fp, st, _bubble_set("marsh", (146, 140, 84), (48, 44, 24), (214, 210, 160), 3.6),
                _c(190, 190, 140), _c(42, 38, 20), 3.6)
    if fx:
        _ripple(fp, _site(331, tx, ty, t, 0.14, 1, 1), 0.6, 7, 1.2, _c(160, 162, 120), 0.5)


def energy(fp, sp, tx, ty, d, t, fx):
    """Işık halkaları: sıvının üstünde büyüyüp solan parlak halkalar."""
    rmax = 9 if d <= 1 else 13 if d == 2 else 16
    _ripple(fp, _site(611, tx, ty, t, 0.2, d, 2 + (hash2(610, tx, ty) < 0.5)), 0.45, rmax, 2.0, _c(255, 255, 240), 1.0)


# ------------------------------------------------------------------ karışım sıvıları (1.0.0.4)
def _art(key, w, h, px):
    """Küçük piksel çizimi; Klasik'te her piksel 2x2 blok."""
    kl = klasik()
    k = (key, kl)
    if k not in _TEX:
        m = 2 if kl else 1
        buf = bytearray(w * h * 4 * m * m)
        for (x, y), c in px.items():
            for j in range(m):
                for i in range(m):
                    o = ((y * m + j) * w * m + x * m + i) * 4
                    buf[o:o + 4] = bytes(c) + b"\xff"
        t = Texture.create(size=(w * m, h * m), colorfmt="rgba")
        t.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
        t.min_filter = t.mag_filter = "nearest"
        _TEX[k] = t
    return _TEX[k]


PET1 = {(1, 1): (255, 226, 255), (2, 1): (236, 170, 250), (1, 0): (214, 130, 236), (0, 1): (250, 210, 255),
        (2, 0): (214, 130, 236), (3, 1): (226, 150, 244), (1, 2): (255, 240, 255)}
PET2 = {(0, 1): (255, 240, 255), (1, 0): (226, 150, 244), (1, 1): (244, 196, 255), (2, 0): (214, 130, 236),
        (0, 0): (244, 196, 255)}
HEART = {(1, 3): 1, (3, 3): 1, (0, 2): 1, (1, 2): 2, (2, 2): 1, (3, 2): 1, (4, 2): 1, (1, 1): 1, (2, 1): 1, (3, 1): 1, (2, 0): 1}


def petals(fp, sp, tx, ty, d, t, fx):
    """Mor-Pembe: küçük daireler çizerek süzülen orkide yaprakları."""
    for i in range(2):
        if hash2(811 + i, tx, ty) > 0.34:
            continue
        ph = hash2(815 + i, tx, ty) * TAU
        am = 2.0 if d <= 1 else 4.5
        x = tx * TILE + 2 * (5 + int(hash2(821 + i, tx, ty) * 6) + am * math.cos(TAU * t / PERIOD + ph))
        y = ty * TILE + 2 * (5 + int(hash2(825 + i, tx, ty) * 6) + am * 0.6 * math.sin(TAU * t / PERIOD + ph))
        tex = _art("pet1", 4, 3, PET1) if i == 0 else _art("pet2", 3, 2, PET2)
        x, y = x // 2 * 2, y // 2 * 2
        fp.draw(tex, x, y, tex.width * 2, tex.height * 2, (1, 1, 1, 1), flip=int(t / PERIOD * 2 + ph) % 2 == 1)


def stars(fp, sp, tx, ty, d, t, fx):
    """Mor-Siyah: yüzeye yansıyan, yanıp sönen yıldızlar; arada kayan bir yıldız."""
    b = 4 if klasik() else 2
    for i in range(2):
        if hash2(841 + i, tx, ty) > 0.42:
            continue
        a = max(0.0, math.sin(TAU * (t / PERIOD * (1 + int(hash2(843 + i, tx, ty) * 3)) + hash2(845 + i, tx, ty)))) ** 2
        if a < 0.08:
            continue
        x = tx * TILE + 2 * (4 + int(hash2(847 + i, tx, ty) * 8))
        y = ty * TILE + 2 * (4 + int(hash2(849 + i, tx, ty) * 8))
        c = _c(255, 250, 220)
        fp.draw(sp.white, x, y, b, b, c + (a,))
        if a > 0.55:
            for dx, dy in ((b, 0), (-b, 0), (0, b), (0, -b)):
                fp.draw(sp.white, x + dx, y + dy, b, b, c + (a - 0.4,))
    st = _site(855, tx, ty, t, 0.05, d, 1)
    if st is not None and d >= 2 and st[0] < 0.16:
        f = st[0] / 0.16
        for k in range(7):
            fp.draw(sp.white, st[1] - 24 + 48 * f - k * 5, st[2] + 8 - 14 * f + k * 1.5, b, b,
                    _c(255, 250, 220) + ((1 - k / 7.0) * math.sin(math.pi * f),))


def _inks():
    """Dalgalı kenarlı leke kareleri: (dolu, halka) × 10 büyüme adımı."""
    kl = klasik()
    k = ("ink", kl)
    if k not in _TEX:
        def blot(r, ring):
            def f(dx, dy):
                q = r * (1 + 0.18 * math.sin(math.atan2(dy, dx) * 5 + 1.1))
                m = math.hypot(dx, dy)
                ok = (q - (2.0 if kl else 1.5) < m <= q) if ring else m <= q
                return (255, 255, 255, 255) if ok else (0, 0, 0, 0)
            return f
        rs = [1.5 + 9 * (1 - (1 - i / 9.0) ** 2) for i in range(10)]
        _TEX[k] = [(_mk(26, blot(r, False), kl), _mk(26, blot(r, True), kl)) for r in rs]
    return _TEX[k]


def ink(fp, sp, tx, ty, d, t, fx):
    """Mor-Kırmızı: düşen damla koyu bir leke açar, genişler, kenarı incelerek kaybolur."""
    st = _site(861, tx, ty, t, 0.24, d, 1 + (hash2(860, tx, ty) < 0.5))
    if st is None or st[0] > 0.82:
        return
    s = st[0] / 0.82
    i = min(9, int(s * 10))
    if d <= 1:
        i = min(i, 3)                                         # kıyıda küçük kalır, toprağa taşmaz
    a = 0.6 * (1 - s)
    full, ring = _inks()[i]
    _put(fp, full, st[1], st[2], _c(70, 6, 46) + (a,))
    _put(fp, ring, st[1], st[2], _c(250, 150, 200) + (a,))


def bolts(fp, sp, tx, ty, d, t, fx):
    """Sarı-Kırmızı: yüzeyde kısa çakan sarı şimşekler."""
    st = _site(871, tx, ty, t, 0.16, d, 3)
    if st is None or st[0] > 0.16 or d < 1:
        return
    u, x0, y0, n = st
    ang = hash2(873 + n % 97, tx, ty) * TAU
    ln = (10 if d <= 1 else 22 + 16 * hash2(875, tx, ty)) * 2
    fr = int(t * 12)
    a = 1.0 if u < 0.1 else 0.5
    b = 4 if klasik() else 2
    px, py = x0, y0
    seg = 7
    for i in range(1, seg + 1):
        f = i / float(seg)
        jx, jy = (hash2(880 + i, fr, tx) - 0.5) * 12, (hash2(890 + i, fr, ty) - 0.5) * 12
        qx, qy = x0 + math.cos(ang) * ln * f + jx * (i < seg), y0 + math.sin(ang) * ln * 0.7 * f + jy * (i < seg)
        k = max(1, int(math.hypot(qx - px, qy - py) / b))
        for j in range(k):
            x, y = (px + (qx - px) * j / k) // b * b, (py + (qy - py) * j / k) // b * b
            fp.draw(sp.white, x - b, y - b, b * 3, b * 3, _c(255, 246, 120) + (a * 0.55,))
            fp.draw(sp.white, x, y, b, b, (1, 1, 1, a))
        px, py = qx, qy


def hearts(fp, sp, tx, ty, d, t, fx):
    """Pembe-Kırmızı: yükselip solan küçük kalpler."""
    st = _site(901, tx, ty, t, 0.26, d, 1 + (hash2(900, tx, ty) < 0.5))
    if st is None or st[0] > 0.8:
        return
    s = st[0] / 0.8
    tex = _art("heart", 5, 4, {k: (255, 236, 242) if v == 1 else (255, 255, 255) for k, v in HEART.items()})
    w = 20
    fp.draw(tex, st[1] - w / 2, (st[2] - 8 + 12 * s) // 2 * 2, w, w * 0.8, (1, 1, 1, math.sin(math.pi * s)))


SURF = {"mix_ms": petals, "mix_mh": stars, "mix_mr": ink, "mix_er": bolts, "mix_sr": hearts}
STILL = {"vital", "mix_me", "mix_es", "mix_eh", "mix_sh", "mix_hr"}      # hareketleri v1040_waves havuz katmanında


AIR = {   # grup: ((tür, pay, yükselme, salınım, renk, saydamlık, tohum), ...) — nesnelerin üstünde, havada
    "poison": (("wisp", 0.34, 30, 4, _c(218, 255, 176), 0.7, 411), ("wisp", 0.2, 26, 4, _c(196, 244, 140), 0.6, 431)),
    "mana": (("spark", 0.42, 26, 3, _c(236, 214, 255), 0.9, 501), ("spark", 0.2, 30, 3, _c(210, 170, 255), 0.8, 531)),
    "satiety": (("wisp", 0.34, 24, 4, _c(255, 200, 228), 0.55, 721), ("spark", 0.16, 20, 3, _c(255, 246, 250), 0.8, 741)),
}


def air(op, sp, tiles, t, low):
    """tiles: [(tx, ty, derinlik, grup)] — yükselen buhar tutamları ve ışık zerreleri."""
    kl = klasik()
    for tx, ty, d, grp in tiles:
        for kind, share, rise, sway, col, alpha, seed in AIR[grp][:1 if low else 2]:
            st = _site(seed, tx, ty, t, share, d, 1 + (hash2(seed - 1, tx, ty) < 0.5))
            if st is None or st[0] > 0.9:
                continue
            s = st[0] / 0.9
            r0 = hash2(seed + 5, tx, ty)
            x = st[1] + 2 * sway * math.sin(TAU * (s * 1.3 + r0))
            y = st[2] + 2 * rise * s * (0.7 + 0.6 * r0)
            a = alpha * math.sin(math.pi * s)
            if kl:
                x, y = x // 4 * 4, y // 4 * 4
            if kind == "wisp":
                w = (4.4 + r0 * 4.4) * 2
                op.draw(_wisp(), x - w, y - w, w * 2, w * 2, col + (a,))
            else:
                b = 4 if kl else 2
                op.draw(sp.white, x - b, y, b * 3, b, col + (a * 0.4,))
                op.draw(sp.white, x, y - b, b, b * 3, col + (a * 0.4,))
                op.draw(sp.white, x, y, b, b, col + (a,))


# ------------------------------------------------------------------ gaz: ağır ağır süzülme
def drift(t):
    """Bulut bütün olarak yavaşça küçük bir oval çizer (6 sn döngü)."""
    w = TAU / PERIOD
    return math.sin(w * t) * 10, math.sin(2 * w * t) * 4


def gas_puff(sp):
    """Yeni Tarz bugünkü yumuşak doku; Klasik aynı bulut 2×2 sanat pikseli bloklarda, 8 basamaklı saydamlık."""
    if not klasik():
        return getattr(sp, "puff_steps", None) or sp.puff
    k = ("puff", True)
    if k not in _TEX:
        def f(dx, dy):
            d = math.hypot(dx, dy) / 7.0
            return (255, 255, 255, 255 * (0.0 if d >= 1 else round((1 - d * d) ** 1.4 * 8) / 8.0))
        _TEX[k] = _mk(14, f, False)
    return _TEX[k]
