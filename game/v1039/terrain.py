"""1.0.0.3.9 Karo yükseklik ve arazi hafızası (kullanıcı onaylı plan, 2026-12-23: PLAN.md bölüm A).

Her yüzey karosunun bir yüksekliği var: -4 (en derin) … 0 (zemin) … +4. Tek koordinat sistemi: yükseklik, çarpışma,
düşme ve (sonra eklenecek) çizim aynı (tx, ty) → seviye verisini kullanır.

* Doğal arazi: tohumdan deterministik (aynı tohum → aynı tepe, vadi, çukur, yarık). Komşu iki karo arasında doğal
  fark en fazla 1 seviye (keskin yapay basamak yok). Su ve kıyı 0, dağlar pozitif.
* Eski kayıtlar: bu sistemden önce gezilmiş chunk'lar düz (0) kalır; çevrelerinde 12 karoluk yumuşak geçiş.
* Oyuncu değişiklikleri karo başına "over" sözlüğünde; kayıtta chunk chunk saklanır. Değişiklik günlüğü (son 1500
  işlem) kayıtta; bozuk satırlar yüklenirken atlanır, değerler -4..+4 aralığına kısılır.
* Yalnız yüzey katmanında (yeraltı katmanlarının kendi duvar/zemin sistemi var).
Saf Python: Kivy gerektirmez."""

import math

from ..world import derive_seed, fbm, hash2

HMIN, HMAX = -4, 4
FLAT_RAMP = 12.0          # eski (düz) chunk'lardan doğal araziye geçiş genişliği (karo)
PIT_CELL = 28
CRACK_CELL = 52
VILLAGE_MARGIN = 6
LOG_MAX = 1500


def _clamp(v):
    return HMIN if v < HMIN else (HMAX if v > HMAX else v)


class Terrain:
    def __init__(self, world, data=None, flat=None):
        self.w = world
        seed = world.seed
        self.s_h = derive_seed(seed, "height39")
        self.s_pit = derive_seed(seed, "pit39")
        self.s_crack = derive_seed(seed, "crack39")
        self.over = {}               # (tx, ty) -> seviye (oyuncu değişikliği)
        self.flat = set(flat or ())  # (cx, cy): eski kayıtta önceden gezilmiş, düz kalan chunk'lar
        self.log = []                # [zaman, tx, ty, eski, yeni, kim]
        self.net = []                # çok oyunculu: [sıra, tx, ty, h] (her misafir kendi sırasından okur)
        self.seq = 0
        self._nat = {}               # (cx, cy) -> 256 doğal seviye
        self._feat = {}
        self.extra = {}              # arazi hafızası (su, kök, patika...) modüllerinin kayıt alanı
        if world.gen_version == 1:
            self.disabled = True     # v0.0.x sonlu dünya: her yer düz
        else:
            self.disabled = False
        if isinstance(data, dict):
            self.load(data)

    # ------------------------------------------------------------ doğal arazi
    def _features(self, cx, cy):
        """Bu chunk'ı etkileyebilecek çukur ve yarıklar (deterministik)."""
        key = (cx, cy)
        f = self._feat.get(key)
        if f is not None:
            return f
        pits, cracks = [], []
        x0, y0 = cx * 16, cy * 16
        for gy in range((y0 - 14) // PIT_CELL, (y0 + 30) // PIT_CELL + 1):
            for gx in range((x0 - 14) // PIT_CELL, (x0 + 30) // PIT_CELL + 1):
                if hash2(self.s_pit, gx, gy) < 0.22:
                    px = gx * PIT_CELL + 4 + int(hash2(self.s_pit + 1, gx, gy) * (PIT_CELL - 8))
                    py = gy * PIT_CELL + 4 + int(hash2(self.s_pit + 2, gx, gy) * (PIT_CELL - 8))
                    depth = 1.2 + hash2(self.s_pit + 3, gx, gy) * 2.6          # 1..3 seviye
                    pits.append((px, py, depth))
        for gy in range((y0 - 30) // CRACK_CELL, (y0 + 46) // CRACK_CELL + 1):
            for gx in range((x0 - 30) // CRACK_CELL, (x0 + 46) // CRACK_CELL + 1):
                if hash2(self.s_crack, gx, gy) < 0.18:
                    ax = gx * CRACK_CELL + int(hash2(self.s_crack + 1, gx, gy) * CRACK_CELL)
                    ay = gy * CRACK_CELL + int(hash2(self.s_crack + 2, gx, gy) * CRACK_CELL)
                    ang = hash2(self.s_crack + 3, gx, gy) * math.pi
                    ln = 8 + hash2(self.s_crack + 4, gx, gy) * 10
                    cracks.append((ax, ay, ax + math.cos(ang) * ln, ay + math.sin(ang) * ln,
                                   1.4 + hash2(self.s_crack + 5, gx, gy) * 1.4))
        f = (pits, cracks)
        if len(self._feat) > 400:
            self._feat.clear()
        self._feat[key] = f
        return f

    def _flat_factor(self, tx, ty):
        if not self.flat:
            return 1.0
        cx, cy = tx >> 4, ty >> 4
        best = FLAT_RAMP
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if (cx + dx, cy + dy) in self.flat:
                    if dx == 0 and dy == 0:
                        return 0.0
                    x0, y0 = (cx + dx) * 16, (cy + dy) * 16
                    ddx = max(x0 - tx, 0, tx - (x0 + 15))
                    ddy = max(y0 - ty, 0, ty - (y0 + 15))
                    best = min(best, max(ddx, ddy))
        return min(1.0, best / FLAT_RAMP)

    def _lays(self, cx, cy):
        """Bu chunk ve 8 komşusundaki köy yerleşimleri (chunk başına bir kez)."""
        fn = getattr(self.w, "_chunk_villages", None)
        if fn is None:
            return ()
        lays = []
        try:
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    lays.extend(fn(cx + dx, cy + dy) or ())
        except Exception:
            return ()
        return [lay["bbox"] for lay in lays if isinstance(lay, dict) and "bbox" in lay]

    def _village_factor(self, tx, ty, lays=None):
        if lays is None:
            lays = self._lays(tx >> 4, ty >> 4)
        if not lays:
            return 1.0
        best = 99.0
        for bbox in lays:
            bx0, by0, bx1, by1 = bbox
            d = max(bx0 - tx, 0, tx - bx1, by0 - ty, 0, ty - by1)
            best = min(best, d)
        if best >= 99.0:
            return 1.0
        return min(1.0, max(0.0, (best - 1) / VILLAGE_MARGIN))

    def raw_height(self, tx, ty, lays=None):
        """Sürekli doğal yükseklik (seviye birimi). Komşu karolar arası değişim < 1."""
        w = self.w
        # dünya yüksekliğinin yumuşak hâli (ince oktavlar olmadan): komşu farkı küçük kalır
        el = fbm(w.s_elev, tx, ty, 34.0, 2) * 0.55 + fbm(w.s_cont, tx, ty, 240.0, 2) * 0.65 - 0.10
        land = min(1.0, max(0.0, (el - 0.36) / 0.3))
        if land <= 0.0:
            return 0.0
        n = fbm(self.s_h, tx, ty, 58.0, 2)
        hh = (n - 0.5) * 3.2 * land + 0.35 * land
        hh += min(1.0, max(0.0, (el - 0.56) / 0.3)) * 2.6                 # dağ ve kayalık: pozitif
        pits, cracks = self._features(tx >> 4, ty >> 4)
        for px, py, depth in pits:
            d = math.hypot(tx - px, ty - py)
            if d < depth / 0.38:
                hh -= (depth - 0.38 * d) * land
        for ax, ay, bx, by, depth in cracks:
            vx, vy = bx - ax, by - ay
            L2 = vx * vx + vy * vy or 1.0
            t = max(0.0, min(1.0, ((tx - ax) * vx + (ty - ay) * vy) / L2))
            d = math.hypot(tx - (ax + vx * t), ty - (ay + vy * t))
            if d < depth / 0.38:
                hh -= (depth - 0.38 * d) * land
        return hh * self._flat_factor(tx, ty) * self._village_factor(tx, ty, lays)

    def natural(self, tx, ty):
        if self.disabled or getattr(self.w, "depth", 0):
            return 0
        key = (tx >> 4, ty >> 4)
        arr = self._nat.get(key)
        if arr is None:
            if len(self._nat) > 160:
                self._nat.clear()
            x0, y0 = key[0] * 16, key[1] * 16
            lays = self._lays(key[0], key[1])
            arr = [_clamp(int(math.floor(self.raw_height(x0 + i % 16, y0 + i // 16, lays) + 0.5)))
                   for i in range(256)]
            self._nat[key] = arr
        return arr[(ty & 15) * 16 + (tx & 15)]

    def invalidate(self):
        self._nat.clear()

    # ------------------------------------------------------------ sorgular
    def h(self, tx, ty):
        v = self.over.get((tx, ty))
        return v if v is not None else self.natural(tx, ty)

    def changed(self, tx, ty):
        return (tx, ty) in self.over

    def neighbors(self, tx, ty):
        return ((tx + 1, ty), (tx - 1, ty), (tx, ty + 1), (tx, ty - 1))

    def is_level(self, tx, ty):
        """Düz zemin: dört komşu da aynı seviyede (eğimli yerde yapı ve eşya konmaz)."""
        h = self.h(tx, ty)
        return all(self.h(x, y) == h for x, y in self.neighbors(tx, ty))

    def set_h(self, tx, ty, v, who="", now=0.0):
        v = _clamp(int(v))
        old = self.h(tx, ty)
        if v == old:
            return False
        if v == self.natural(tx, ty):
            self.over.pop((tx, ty), None)
        else:
            self.over[(tx, ty)] = v
        self.log.append([round(now, 1), tx, ty, old, v, who])
        if len(self.log) > LOG_MAX:
            del self.log[:len(self.log) - LOG_MAX]
        self._redraw(((tx, ty),))       # 1.0.0.3.9 yükseklik çizimi: değişen karo ve komşularının chunk'ları
        self.seq += 1
        self.net.append([self.seq, tx, ty, v])
        if len(self.net) > 4000:
            del self.net[:len(self.net) - 4000]
        return True

    def rows_since(self, seq):
        """Çok oyunculu: bu sıradan sonraki değişiklikler. Çok gerideyse (liste kısaldıysa) tam anlık görüntü."""
        if seq >= self.seq:
            return [], self.seq
        if self.net and self.net[0][0] > seq + 1:
            return [[x, y, v] for (x, y), v in self.over.items()] + [[0, 0, None]], self.seq
        return [r[1:] for r in self.net if r[0] > seq], self.seq

    def apply_remote(self, rows):
        """Çok oyunculu: Host'tan gelen değişiklikler (istemcide). Sonu [0, 0, None] ise tam anlık görüntü."""
        rows = list(rows or ())
        touched = []
        if rows and isinstance(rows[-1], list) and len(rows[-1]) == 3 and rows[-1][2] is None:
            touched.extend(self.over)
            self.over = {}
            rows = rows[:-1]
        for r in rows:
            try:
                tx, ty, v = int(r[0]), int(r[1]), _clamp(int(r[2]))
            except (TypeError, ValueError, IndexError):
                continue
            if v == self.natural(tx, ty):
                self.over.pop((tx, ty), None)
            else:
                self.over[(tx, ty)] = v
            touched.append((tx, ty))
        self._redraw(touched)

    def _redraw(self, cells):
        """1.0.0.3.9 yükseklik çizimi: karonun yüzü/gölgesi komşularına da düştüğü için 3×3 komşuluğun chunk'ları
        yeniden çizilsin (renderer dirty_chunks'ı okur, dokuyu yerinde yeniler)."""
        try:
            d = self.w.__dict__.setdefault("dirty_chunks", set())
        except AttributeError:
            return
        for tx, ty in cells:
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    d.add(((tx + dx) >> 4, (ty + dy) >> 4))

    def snapshot(self):
        return {"over": [[x, y, v] for (x, y), v in self.over.items()], "flat": sorted(list(c) for c in self.flat)}

    def history(self):
        """Haritada işaretlenecek değişmiş karolar: [(tx, ty, kazılmış mı)]."""
        return [(x, y, v < self.natural(x, y)) for (x, y), v in self.over.items()]

    # ------------------------------------------------------------ kayıt
    def dump(self):
        by = {}
        for (x, y), v in self.over.items():
            by.setdefault("%d,%d" % (x >> 4, y >> 4), []).append([x & 15, y & 15, v])
        return {"ver": 1, "over": by, "flat": sorted(list(c) for c in self.flat), "log": self.log[-LOG_MAX:],
                "extra": self.extra}

    def load(self, d):
        self.over = {}
        for key, rows in (d.get("over") or {}).items():
            try:
                cx, cy = (int(s) for s in str(key).split(","))
            except ValueError:
                continue
            for r in rows if isinstance(rows, list) else ():
                try:
                    lx, ly, v = int(r[0]), int(r[1]), int(r[2])
                except (TypeError, ValueError, IndexError):
                    continue
                if 0 <= lx < 16 and 0 <= ly < 16:
                    self.over[(cx * 16 + lx, cy * 16 + ly)] = _clamp(v)
        fl = set()
        for c in d.get("flat") or ():
            try:
                fl.add((int(c[0]), int(c[1])))
            except (TypeError, ValueError, IndexError):
                continue
        self.flat = fl
        self.log = [list(r) for r in (d.get("log") or []) if isinstance(r, list) and len(r) == 6][-LOG_MAX:]
        ex = d.get("extra")
        self.extra = ex if isinstance(ex, dict) else {}
        self._nat.clear()
