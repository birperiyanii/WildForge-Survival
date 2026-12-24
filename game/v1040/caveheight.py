"""1.0.0.4 mağaralarda doğal yükseklik (kullanıcı 2026-12-23 20:19: "tepe, çukur, yarık; 1.0.0.3.9 yüzey sistemi gibi").

Her yeraltı katmanının kendi CaveTerrain'i var; yüzeydeki Terrain'in aynısı (kazma, yükseltme, halat, merdiven, düşme,
çökme, sıvı akışı, eşitleme), yalnız doğal arazisi başka: dalgalı taban + küçük çukurlar + dar yarıklar.

* Tohumdan deterministik; komşu iki karo arasında doğal fark en fazla 1 seviye (oyuncu hiçbir yerde kapana kısılmaz).
* Göller, lav, gizli odalar ve eski maden ocakları düz (0): yükseklik onlara yaklaşırken basamak basamak 0'a iner.
* Eski kayıtlarda önceden gezilmiş mağara bölümleri düz kalır.
Saf Python."""

import math

from ..v1039.terrain import Terrain, _clamp
from ..world import derive_seed, fbm, hash2

PIT = 22
CLEFT = 34
REACH = 4                     # düz yerlerin etkisi (karo); doğal yükseklik en çok ±(REACH-1)


class CaveTerrain(Terrain):
    def __init__(self, world, data=None, flat=None):
        self._gen = {}
        k = "cave%d-h40-" % world.depth
        super().__init__(world, data, flat)
        self.disabled = False
        self.s_h = derive_seed(world.seed, k + "hill")
        self.s_pit = derive_seed(world.seed, k + "pit")
        self.s_crack = derive_seed(world.seed, k + "cleft")
        self._cfeat = {}

    # ------------------------------------------------------------ üretilmiş karo (oyuncu değişikliklerinden bağımsız)
    def _base(self, tx, ty):
        w = self.w
        ch = w.chunks.get((tx >> 4, ty >> 4))
        if ch is not None and (tx, ty) not in w.tile_over:
            return ch[(ty & 15) * 16 + (tx & 15)]
        key = (tx, ty)
        t = self._gen.get(key)
        if t is None:
            if len(self._gen) > 12000:
                self._gen.clear()
            t = self._gen[key] = w.gen_tile(tx, ty)
        return t

    def _is_flat(self, tx, ty):
        from ..liquids import LIQUID_TILES
        w = self.w
        if self._base(tx, ty) in LIQUID_TILES:
            return True
        if w.mine_at(tx, ty):
            return True
        return w._secret_room(tx, ty)[1] is not None

    def _cave_feat(self, cx, cy):
        key = (cx, cy)
        f = self._cfeat.get(key)
        if f is not None:
            return f
        x0, y0 = cx * 16, cy * 16
        pits, clefts = [], []
        for gy in range((y0 - 8) // PIT, (y0 + 24) // PIT + 1):
            for gx in range((x0 - 8) // PIT, (x0 + 24) // PIT + 1):
                h = hash2(self.s_pit, gx, gy)
                if h < 0.55:                               # çukur ya da tepecik
                    px = gx * PIT + 3 + hash2(self.s_pit + 1, gx, gy) * (PIT - 6)
                    py = gy * PIT + 3 + hash2(self.s_pit + 2, gx, gy) * (PIT - 6)
                    dep = 1.3 + hash2(self.s_pit + 3, gx, gy) * 1.4
                    pits.append((px, py, dep if h < 0.32 else -dep))
        for gy in range((y0 - 20) // CLEFT, (y0 + 36) // CLEFT + 1):
            for gx in range((x0 - 20) // CLEFT, (x0 + 36) // CLEFT + 1):
                if hash2(self.s_crack, gx, gy) < 0.4:
                    ax = gx * CLEFT + hash2(self.s_crack + 1, gx, gy) * CLEFT
                    ay = gy * CLEFT + hash2(self.s_crack + 2, gx, gy) * CLEFT
                    ang = hash2(self.s_crack + 3, gx, gy) * math.pi
                    ln = 7 + hash2(self.s_crack + 4, gx, gy) * 9
                    clefts.append((ax, ay, ax + math.cos(ang) * ln, ay + math.sin(ang) * ln,
                                   1.6 + hash2(self.s_crack + 5, gx, gy) * 1.2))
        if len(self._cfeat) > 300:
            self._cfeat.clear()
        f = self._cfeat[key] = (pits, clefts)
        return f

    def raw_height(self, tx, ty, lays=None):
        hh = (fbm(self.s_h, tx, ty, 24.0, 2) - 0.49) * 5.2
        pits, clefts = self._cave_feat(tx >> 4, ty >> 4)
        cut = 0.0
        for px, py, dep in pits:
            d = math.hypot(tx - px, ty - py)
            v = abs(dep) - 0.5 * d
            if v > 0:
                cut = max(cut, v) if dep > 0 else cut
                if dep < 0:
                    hh += v * 0.8
        for ax, ay, bx, by, dep in clefts:
            vx, vy = bx - ax, by - ay
            L2 = vx * vx + vy * vy or 1.0
            t = max(0.0, min(1.0, ((tx - ax) * vx + (ty - ay) * vy) / L2))
            v = dep - 0.55 * math.hypot(tx - (ax + vx * t), ty - (ay + vy * t))
            if v > cut:
                cut = v
        return (hh - cut) * self._flat_factor(tx, ty)

    def natural(self, tx, ty):
        key = (tx >> 4, ty >> 4)
        arr = self._nat.get(key)
        if arr is None:
            if len(self._nat) > 160:
                self._nat.clear()
            arr = self._nat[key] = self._make(*key)
        return arr[(ty & 15) * 16 + (tx & 15)]

    def _make(self, cx, cy):
        if (cx, cy) in self.flat:
            return [0] * 256
        x0, y0 = cx * 16, cy * 16
        # 24×24: düz karolara Chebyshev uzaklığı (REACH ile sınırlı), iki geçişli
        n = 16 + 2 * REACH
        D = [[0 if self._is_flat(x0 - REACH + i, y0 - REACH + j) else REACH for i in range(n)] for j in range(n)]
        for j in range(n):
            for i in range(n):
                v = D[j][i]
                if v:
                    if i:
                        v = min(v, D[j][i - 1] + 1)
                    if j:
                        v = min(v, D[j - 1][i] + 1, D[j - 1][i - 1] + 1 if i else 9, D[j - 1][i + 1] + 1 if i < n - 1 else 9)
                    D[j][i] = v
        for j in range(n - 1, -1, -1):
            for i in range(n - 1, -1, -1):
                v = D[j][i]
                if v:
                    if i < n - 1:
                        v = min(v, D[j][i + 1] + 1)
                    if j < n - 1:
                        v = min(v, D[j + 1][i] + 1, D[j + 1][i + 1] + 1 if i < n - 1 else 9,
                                D[j + 1][i - 1] + 1 if i else 9)
                    D[j][i] = v
        # ham yükseklik (bir karo çevresiyle) ve komşu farkını 1'e indiren düzeltme
        out = []
        for j in range(16):
            for i in range(16):
                lim = max(0, D[j + REACH][i + REACH] - 1)
                h = _clamp(int(math.floor(self.raw_height(x0 + i, y0 + j) + 0.5))) if lim else 0
                out.append(max(-lim, min(lim, h)))
        return out


def of_layer(layer):
    """Yeraltı katmanının arazisi (yoksa kurulur). Eski kayıt: önceden gezilmiş bölümler düz."""
    t = layer.__dict__.get("terrain39")
    if t is None:
        sv = layer.__dict__.pop("_h40_saved", None)
        if isinstance(sv, dict):
            t = CaveTerrain(layer, sv)
        else:
            t = CaveTerrain(layer, None, flat=layer.__dict__.pop("_h40_flat", ()))
        layer.__dict__["terrain39"] = t
    return t


def install(Game):
    from .. import underground as U
    L = U.CaveLayer
    if getattr(L, "_h40", False):
        return
    L._h40 = True
    _init, _save = L.__init__, L.to_save

    def __init__(self, seed, depth, surface=None, saved=None):
        if saved:
            if isinstance(saved.get("terrain39"), dict):
                self._h40_saved = saved["terrain39"]
            else:
                self._h40_flat = {tuple(c) for c in saved.get("explored", [])}
        _init(self, seed, depth, surface, saved)

    def to_save(self):
        d = _save(self)
        d["terrain39"] = of_layer(self).dump()
        return d
    L.__init__ = __init__
    L.to_save = to_save
