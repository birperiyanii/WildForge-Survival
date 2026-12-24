"""1.0.0.3.9 yüksekliğin dünyada görünüşü (kullanıcı onayı 2026-12-23 16:38 "Böyle olsun",
v1.0.0.3.9/yukseklik-ornek/). Dağ ön yüzleriyle aynı üç çeyrek bakış: güney komşusundan yüksek karonun alt kısmı
yamaç/duvar yüzü olarak görünür (seviye başına 5 sanat pikseli, en çok karonun tamamı). Yüzün bantları kazı
kuralındaki malzemeden: 0 üstü toprak (çimenli üst dudak), -1 kil, daha aşağısı taş. 1 seviye fark yumuşak rampa
(çizgisiz), 2 ve üstü duvar (Yeni Tarz'da üst kenarda koyu çizgi). Işık sol üstten: yüksek karo doğu komşusuna
gölge düşer; kazılmış derin tabanlar biraz koyu. Yalnız çizim; chunk dokusu çizilirken bir kez eklenir."""

_DONE = []
LEV = 5
OUTL = (38, 26, 38)
MAT = {"soil": ((92, 64, 40), (120, 86, 54), (146, 108, 70)),
       "clay": ((120, 58, 40), (152, 80, 56), (182, 108, 78)),
       "stone": ((84, 82, 92), (112, 108, 118), (140, 136, 146)),
       "sand": ((176, 146, 96), (202, 172, 120), (224, 198, 148))}


def _mat(level, top_name):
    if level >= 0:
        if top_name in ("sand", "dune"):
            return "sand"
        if top_name in ("rocky", "mountain", "basalt", "ash"):
            return "stone"
        return "soil"
    if level == -1:
        return "clay"
    return "stone"


def stamp(world, buf, x0, y0, n, tpx, name_at, yeni):
    from game.v1039.ground import terrain_of
    ter = terrain_of(world)
    if ter is None:
        return buf
    H = {}

    def h(tx, ty):
        k = (tx, ty)
        v = H.get(k)
        if v is None:
            try:
                v = H[k] = int(ter.h(tx, ty))
            except Exception:
                v = H[k] = 0
        return v
    any_ = False
    for ty in range(y0 - 1, y0 + n + 1):
        for tx in range(x0 - 1, x0 + n + 1):
            if h(tx, ty):
                any_ = True
    if not any_:
        return buf
    out = bytearray(buf)
    size = n * tpx
    row = size * 4
    sc = tpx / 16.0

    def px(ax, ay):
        """Sanat pikseli (karo içi 0..15, y yukarı) -> tampondaki konumlar."""
        return ax, ay

    def put(tx, ty, ax, ay, col=None, mul=None):
        lx0 = int(((tx - x0) * 16 + ax) * sc)
        ly0 = int(((ty - y0) * 16 + ay) * sc)
        reps = max(1, int(sc))
        for oy in range(reps):
            for ox in range(reps):
                xx, yy = lx0 + ox, ly0 + oy
                if not (0 <= xx < size and 0 <= yy < size):
                    continue
                q = yy * row + xx * 4
                if col is not None:
                    out[q], out[q + 1], out[q + 2] = col
                else:
                    out[q] = int(out[q] * mul)
                    out[q + 1] = int(out[q + 1] * mul)
                    out[q + 2] = int(out[q + 2] * mul)
    for ty in range(y0, y0 + n):
        for tx in range(x0, x0 + n):
            a = h(tx, ty)
            if a < 0:                                  # kazılmış taban: derinleştikçe koyu
                k = max(0.62, 1.0 - 0.07 * (-a))
                for ay in range(16):
                    for ax in range(16):
                        put(tx, ty, ax, ay, mul=k)
            b = h(tx, ty - 1)                          # güney komşusu
            if a > b:
                diff = a - b
                fh = min(16, LEV * diff)
                top_name = name_at(tx, ty)
                for k in range(fh):                    # k: yüzün üstünden aşağı
                    ay = fh - 1 - k                    # karonun alttan yukarı satırı
                    lvl = a - 1 - k // LEV             # bu bandın malzeme seviyesi
                    dark, mid, light = MAT[_mat(lvl, top_name)]
                    for ax in range(16):
                        shade = mid
                        if diff == 1:                  # yumuşak rampa: üstten alta açıktan koyuya
                            shade = light if k < 2 else (mid if k < 4 else dark)
                        else:
                            shade = light if ax < 3 else (dark if ax > 12 else mid)
                            if (ax * 7 + k * 3 + tx) % 11 == 0:
                                shade = dark
                        if k == 0 and lvl >= 0 and top_name in ("grass", "forest", "meadow", "jungle", "moss"):
                            shade = (74, 120, 52)      # çimenli üst dudak
                        put(tx, ty, ax, ay, col=shade)
                    if diff >= 2 and yeni and k == 0:
                        for ax in range(16):
                            put(tx, ty, ax, ay, col=OUTL)
                if fh < 16:                            # yüzün altına ince gölge (taban birleşimi)
                    pass
            e = h(tx - 1, ty)                          # batı komşusu yüksekse bu karoya gölge düşer
            if e > a:
                w_ = min(7, 3 * (e - a))
                for ax in range(w_):
                    m = 0.72 + 0.04 * ax
                    for ay in range(16):
                        put(tx, ty, ax, ay, mul=m)
            nn = h(tx, ty + 1)                         # kuzey komşusu yüksekse üst kenarda hafif gölge
            if nn > a:
                for ay in range(13, 16):
                    for ax in range(16):
                        put(tx, ty, ax, ay, mul=0.86 + 0.04 * (15 - ay))
    return bytes(out)


def install():
    if _DONE:
        return
    _DONE.append(True)
    from . import sprites as S
    _lg = S._liquid_gradient

    def _liquid_gradient(world, x0, y0, n, tpx, buf, tiles, name_at):
        buf = _lg(world, x0, y0, n, tpx, buf, tiles, name_at)
        try:
            from .sprites import _PACK
            pk = (_PACK or "klasik").split("_")[0]
            buf = stamp(world, buf, x0, y0, n, tpx, name_at, yeni=(pk == "yenitarz"))
        except Exception:                 # görsel iyileştirme: hata zemin çizimini durdurmasın
            pass
        return buf
    S._liquid_gradient = _liquid_gradient
