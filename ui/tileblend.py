"""Biyomlar arası zemin geçişi (Kivy'siz, saf Python; Android'de numpy yok).

Komşu karo farklı bir zemin türündeyse ve "baskın"sa (BLEND_PRIO daha yüksek), bu karonun o kenarına doğru
BAND piksellik düzensiz bir şeritte komşunun dokusu taşar. Yalnız baskın taraf taşar: her kenar tek kez
karışır, iki chunk arasında da dikiş oluşmaz. Su, dağ/uçurum yüzleri, lav ve duvarlar karışmaz.
Satırlar alttan üste (GL dokusu): r=0 karonun alt kenarı."""
from game.world import hash2

BAND = 8
BLEND_PRIO = {
    # yüzey: düşük olan altta kalır, yüksek olan üstüne taşar (sığ su en altta: kara kıyıya düzensiz taşar)
    "deep": -1, "water": 0, "water_edge": 0, "mana_pool": 0, "energy_pool": 0, "satiety_pool": 0, "shadow_pool": 0, "vital_pool": 0, "marsh": 1, "mud": 2, "forest": 3, "jungle": 3, "moss": 4, "grass": 5, "leaves": 6, "meadow": 6,
    "mycel": 6, "basalt": 4, "ash": 7, "dry": 7, "rocky": 8, "sand": 9, "dune": 9, "snow": 10,
    # yeraltı zeminleri
    "dirt_floor": 1, "deep_floor": 2, "cave_floor": 3, "rubble": 4, "cracked": 4, "gas_floor": 5, "gas_ground": 3,
    "ancient_floor": 6, "crystal_floor": 7,
    # v1.0.0.3.6
    "poison": 0, "poison_edge": 0, "basalt_path": 5, "cracked_hot": 4,
}
_cache = {}


def _noise(x, r, seed):
    # 2x2 piksellik benekler: sınır pikselli ama tırtıklı değil
    return hash2(seed, x // 2, r // 2)


def blended(self_name, self_rows, sides, seed):
    """sides: [(kenar, komşu_adı, komşu_satırları)], kenar: 'l','r','d','u'. Satır listesi döner."""
    key = (self_name, id(self_rows), tuple((s, n, id(rw)) for s, n, rw in sides), seed)
    hit = _cache.get(key)
    if hit is not None:
        return hit
    size = len(self_rows)
    out = [bytearray(rw) for rw in self_rows]
    for side, _n, nrows in sides:
        for r in range(size):
            for x in range(size):
                if len(side) == 2:                       # köşe: çapraz komşu, çeyrek daire
                    dx = x if side[0] == "l" else size - 1 - x
                    dy = r if side[1] == "d" else size - 1 - r
                    d = (dx * dx + dy * dy) ** 0.5 * 1.3
                else:
                    d = x if side == "l" else (size - 1 - x) if side == "r" else r if side == "d" else size - 1 - r
                    along = r if side in "lr" else x     # kenar boyunca yumuşak dalgalanma
                    d += (hash2(seed + 3, along // 4, "lrdu".index(side)) - 0.5) * 4.0
                if d >= BAND:
                    continue
                if _noise(x, r, seed * 7 + len(side) * 5 + "lrdu".index(side[-1])) < 1.0 - (d + 0.5) / BAND:
                    o = x * 4
                    out[r][o:o + 4] = nrows[r][o:o + 4]
    res = [bytes(rw) for rw in out]
    if len(_cache) > 6000:
        _cache.clear()
    _cache[key] = res
    return res


def blend_sides(name, nbr_names):
    """nbr_names: {'l': ad, ...}. Taşacak (baskın) komşu kenarlar."""
    p = BLEND_PRIO.get(name)
    if p is None:
        return []
    out = []
    for side in "lrdu":
        n = nbr_names.get(side)
        q = BLEND_PRIO.get(n)
        if n != name and q is not None and q > p:
            out.append((side, n))
    for side in ("ld", "lu", "rd", "ru"):           # köşe: yalnız iki yan kenar o türü getirmiyorsa
        n = nbr_names.get(side)
        q = BLEND_PRIO.get(n)
        if n is None or n == name or q is None or q <= p:
            continue
        if nbr_names.get(side[0]) != n and nbr_names.get(side[1]) != n:
            out.append((side, n))
    return out


# ---------------------------------------------------------------- v1.0.0 organik biyom geçişleri
# Sınır karolarında her piksel, gürültüyle bükülmüş (warp) bir konumdaki zemin türünü alır: biyom sınırları
# düz karo kenarı yerine kıvrımlı, doğal bir çizgi olur ve komşu karoya ±%60 taşar. Bükme alanı 64×64 piksellik
# periyodik pürüzsüz gürültüdür (iki oktav) — bütün doku paketlerinde aynı çalışır. Sonuç önbelleklenir
# (karo konumu mod 4, kendi türü/varyantı ve 8 komşunun türü), bu yüzden telefonda da hızlıdır.
_P = 128


def _smooth_table(seed, period, amp):
    n = _P // period
    grid = [[(hash2(seed, gx, gy) - 0.5) * 2 for gx in range(n)] for gy in range(n)]
    out = [[0.0] * _P for _ in range(_P)]
    for y in range(_P):
        for x in range(_P):
            fx, fy = x / float(period), y / float(period)
            x0, y0 = int(fx), int(fy)
            tx, ty = fx - x0, fy - y0
            tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
            a = grid[y0 % n][x0 % n]
            b = grid[y0 % n][(x0 + 1) % n]
            c = grid[(y0 + 1) % n][x0 % n]
            d = grid[(y0 + 1) % n][(x0 + 1) % n]
            out[y][x] = amp * ((a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty)
    return out


def _warp_tables():
    wx = [[0] * _P for _ in range(_P)]
    wy = [[0] * _P for _ in range(_P)]
    a0, a1, a2 = _smooth_table(100, 64, 6.0), _smooth_table(101, 32, 6.0), _smooth_table(102, 16, 2.4)
    b0, b1, b2 = _smooth_table(200, 64, 6.0), _smooth_table(201, 32, 6.0), _smooth_table(202, 16, 2.4)
    for y in range(_P):
        for x in range(_P):
            j = (hash2(303, x, y) - 0.5) * 1.6          # piksel sanatı için hafif tane
            wx[y][x] = int(round(a0[y][x] + a1[y][x] + a2[y][x] + j))
            wy[y][x] = int(round(b0[y][x] + b1[y][x] + b2[y][x] - j))
    return wx, wy


_WX, _WY = _warp_tables()
_wcache = {}


_geo = {}


def _geometry(cls_x, cls_y, size):
    """Bir karo sınıfı (konum mod 4) için her pikselin 4 komşu-merkez indeksi ve ağırlığı (türlerden bağımsız)."""
    key = (cls_x, cls_y, size)
    g = _geo.get(key)
    if g is not None:
        return g
    k = size / 16.0
    inv = 1.0 / size
    bx, by = cls_x * size, cls_y * size
    g = []
    for r in range(size):
        for x in range(size):
            ix, iy = int((bx + x) / k) % _P, int((by + r) / k) % _P
            u = (x + 0.5 + _WX[iy][ix] * k * 0.9) * inv - 0.5
            v = (r + 0.5 + _WY[iy][ix] * k * 0.9) * inv - 0.5
            gx = -1 if u < 0 else 0
            gy = -1 if v < 0 else 0
            fx = min(1.0, max(0.0, u - gx))
            fy = min(1.0, max(0.0, v - gy))
            corners = []
            for cy_, wy_ in ((gy, 1 - fy), (gy + 1, fy)):
                for cx_, wx_ in ((gx, 1 - fx), (gx + 1, fx)):
                    if 0 <= cx_ + 1 <= 2 and 0 <= cy_ + 1 <= 2:
                        corners.append(((cy_ + 1) * 3 + cx_ + 1, wx_ * wy_))
            g.append((r, x * 4, tuple(corners), hash2(404, bx + x, by + r)))
    _geo[key] = g
    return g


def warped_tile(name, rows, nb_names, nb_rows, tx, ty, size):
    """Bir sınır karosu. Her piksel için çevredeki 4 karo merkezinden çift doğrusal (bilinear) ağırlıkla hangi
    zeminin baskın olduğu bulunur; konum önce gürültüyle bükülür. Sonuç: karo basamakları yerine yumuşak, çapraz
    ve kıvrımlı biyom sınırları; sınırın hemen çevresinde ince, benekli (piksel sanatı) bir geçiş bandı.
    nb_names / nb_rows: 3×3 komşuluk (satır satır, alttan üste)."""
    key = (tx & 7, ty & 7, name, id(rows), nb_names, size)
    hit = _wcache.get(key)
    if hit is not None:
        return hit
    out = [bytearray(rw) for rw in rows]
    names = [m or name for m in nb_names]
    for r, o, corners, h in _geometry(tx & 7, ty & 7, size):
        acc = {}
        for j, w in corners:
            m = names[j]
            acc[m] = acc.get(m, 0.0) + w
        if len(acc) == 1:
            m = next(iter(acc))
        else:
            ranked = sorted(acc.items(), key=lambda kv: (-kv[1], -BLEND_PRIO.get(kv[0], 0)))
            m = ranked[0][0]
            if ranked[0][1] - ranked[1][1] < 0.14 and h < 0.5 - (ranked[0][1] - ranked[1][1]) * 3.2:
                m = ranked[1][0]                              # sınırda benekli geçiş
        if m == name:
            continue
        nr = nb_rows[names.index(m)]
        out[r][o:o + 4] = nr[r][o:o + 4]
    res = [bytes(rw) for rw in out]
    if len(_wcache) > 8000:
        _wcache.clear()
    _wcache[key] = res
    return res


def chunk_rows(x0, y0, n, tpx, tiles, name_at):
    """n x n karoluk chunk'ın satırlarını (alttan üste) organik geçişlerle üretir. name_at(tx, ty) -> karo adı."""
    names = {}
    for ty in range(y0 - 1, y0 + n + 1):
        for tx in range(x0 - 1, x0 + n + 1):
            names[(tx, ty)] = name_at(tx, ty)

    def rows_of(name, tx, ty):
        variants = tiles.get(name) or tiles["grass"]
        return variants[int(hash2(7, tx, ty) * len(variants)) % len(variants)]

    def base_rows(name):
        variants = tiles.get(name) or tiles["grass"]
        return variants[0]

    buf = bytearray()
    for ly in range(n):
        ty = y0 + ly
        sel = []
        for lx in range(n):
            tx = x0 + lx
            name = names[(tx, ty)]
            rows = rows_of(name, tx, ty)
            if name in BLEND_PRIO:
                nbn = []
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        m = names[(tx + dx, ty + dy)]
                        nbn.append(m if m in BLEND_PRIO else None)
                nbn = tuple(nbn)
                if any(m is not None and m != name for m in nbn):
                    rows = warped_tile(name, rows, nbn, [base_rows(m) if m else None for m in nbn], tx, ty, tpx)
            sel.append(rows)
        for r in range(tpx):
            buf += b"".join(s[r] for s in sel)
    return bytes(buf)
