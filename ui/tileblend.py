"""Biyomlar arası zemin geçişi (Kivy'siz, saf Python; Android'de numpy yok).

Komşu karo farklı bir zemin türündeyse ve "baskın"sa (BLEND_PRIO daha yüksek), bu karonun o kenarına doğru
BAND piksellik düzensiz bir şeritte komşunun dokusu taşar. Yalnız baskın taraf taşar: her kenar tek kez
karışır, iki chunk arasında da dikiş oluşmaz. Su, dağ/uçurum yüzleri, lav ve duvarlar karışmaz.
Satırlar alttan üste (GL dokusu): r=0 karonun alt kenarı."""
from game.world import hash2

BAND = 8
BLEND_PRIO = {
    # yüzey: düşük olan altta kalır, yüksek olan üstüne taşar (sığ su en altta: kara kıyıya düzensiz taşar)
    "deep": -1, "water": 0, "water_edge": 0, "marsh": 1, "mud": 2, "forest": 3, "jungle": 3, "moss": 4, "grass": 5, "leaves": 6, "meadow": 6,
    "mycel": 6, "basalt": 4, "ash": 7, "dry": 7, "rocky": 8, "sand": 9, "dune": 9, "snow": 10,
    # yeraltı zeminleri
    "dirt_floor": 1, "deep_floor": 2, "cave_floor": 3, "rubble": 4, "cracked": 4, "gas_floor": 5,
    "ancient_floor": 6, "crystal_floor": 7,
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


def chunk_rows(x0, y0, n, tpx, tiles, name_at):
    """n x n karoluk chunk'ın satırlarını (alttan üste) geçişlerle üretir. name_at(tx, ty) -> karo adı."""
    names = {}
    for ty in range(y0 - 1, y0 + n + 1):
        for tx in range(x0 - 1, x0 + n + 1):
            names[(tx, ty)] = name_at(tx, ty)

    def rows_of(name, tx, ty):
        variants = tiles.get(name) or tiles["grass"]
        return variants[int(hash2(7, tx, ty) * len(variants)) % len(variants)]

    buf = bytearray()
    for ly in range(n):
        ty = y0 + ly
        sel = []
        for lx in range(n):
            tx = x0 + lx
            name = names[(tx, ty)]
            rows = rows_of(name, tx, ty)
            nb = {"l": names[(tx - 1, ty)], "r": names[(tx + 1, ty)], "d": names[(tx, ty - 1)],
                  "u": names[(tx, ty + 1)], "ld": names[(tx - 1, ty - 1)], "lu": names[(tx - 1, ty + 1)],
                  "rd": names[(tx + 1, ty - 1)], "ru": names[(tx + 1, ty + 1)]}
            sides = blend_sides(name, nb)
            if sides:
                off = {"l": (-1, 0), "r": (1, 0), "d": (0, -1), "u": (0, 1), "ld": (-1, -1), "lu": (-1, 1),
                       "rd": (1, -1), "ru": (1, 1)}
                rows = blended(name, rows, [(s, nn, rows_of(nn, tx + off[s][0], ty + off[s][1]))
                                            for s, nn in sides], int(hash2(11, tx, ty) * 4))
            sel.append(rows)
        for r in range(tpx):
            buf += b"".join(s[r] for s in sel)
    return buf
