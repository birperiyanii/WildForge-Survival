"""1.0.0.4.2 yapı yerleşimleri: her biri (baş parça, yan parça) alıp küçük bir plan çizer. Saf Python, deterministik.

Koordinatlar yerel: (0, 0) merkez, +x sağ, +y kuzey (yukarı). Plan hücreleri: obj {(x, y): (parça, veri)},
slab: taş döşeme, tile: {(x, y): karo adı}, clear: nesnesiz tutulan yer."""
import json
import math
import os

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pieces.json")) as _f:
    PIECES = json.load(_f)
# altından / içinden geçilen parçalar: yalnız iki ucu engel
OPEN = {"arch", "rootarch", "vines", "flags", "ribs"}
SOFT = {"flower", "leaf", "bone", "shroomlet", "plate", "plate_on", "vent", "spikes", "nest"}   # üstünden geçilir


def span(piece):
    """Parçanın karo genişliği."""
    return max(1, int(round((PIECES[piece]["w"] - 5) / 16.0)))


class Sketch:
    def __init__(self, rng):
        self.r = rng
        self.obj, self.block = {}, {}
        self.slab, self.tile, self.clear = {}, {}, set()

    def free(self, x, y):
        return (x, y) not in self.obj and (x, y) not in self.block and (x, y) not in self.tile

    def put(self, x, y, piece, **data):
        n = span(piece)
        cells = [(x - (n - 1) // 2 + i, y) for i in range(n)]
        if not all(self.free(*c) for c in cells):
            return False
        self.obj[(x, y)] = (piece, data)
        ends = (cells[0], cells[-1])
        for c in cells:
            if c != (x, y):
                self.block[c] = (x, y, c not in ends if piece in OPEN else False)       # (sahibi, geçilir mi)
            self.clear.add((c[0], c[1] - 1))
        return True

    def floor(self, x, y, v=0):
        self.slab[(x, y)] = v

    def disc(self, rx, ry, fn, ragged=0.0):
        for y in range(-int(ry) - 1, int(ry) + 2):
            for x in range(-int(rx) - 1, int(rx) + 2):
                d = (x / (rx + 0.4)) ** 2 + (y / (ry + 0.4)) ** 2
                if d <= 1.0 and not (ragged and d > 0.72 and self.r.random() < ragged):
                    fn(x, y)

    def rnd_floor(self, x, y):
        self.floor(x, y, self.r.choice((0, 0, 0, 1, 1, 2)))

    def scatter(self, piece, n, rx, ry, rmin=0.0, **data):
        k = 0
        for _ in range(n * 12):
            if k >= n:
                break
            x, y = self.r.randint(-rx, rx), self.r.randint(-ry, ry)
            if math.hypot(x, y) < rmin or (x, y) in self.clear:
                continue
            k += bool(self.put(x, y, piece, **data))

    def bbox(self):
        ks = list(self.obj) + list(self.block) + list(self.slab) + list(self.tile)
        return min(k[0] for k in ks), min(k[1] for k in ks), max(k[0] for k in ks), max(k[1] for k in ks)


def terrace(s, c, d):
    """Yükseltilmiş taş teras: ortada baş parça, köşelerde yan parça."""
    for y in range(-3, 4):
        for x in range(-5, 6):
            if abs(x) == 5 and abs(y) == 3 or s.r.random() < 0.06 and max(abs(x) / 5.0, abs(y) / 3.0) > 0.8:
                continue
            s.rnd_floor(x, y)
    s.put(0, 1, c)
    for x, y in ((-4, 2), (4, 2), (-4, -2), (4, -2)):
        s.put(x, y, d)
    if s.r.random() < 0.5:
        s.put(-3 + s.r.randint(0, 1), -4, "rubble")
    s.scatter("rubble", 1 + s.r.randint(0, 2), 6, 4, 4)


def ring(s, c, d):
    """Baş parçalardan halka, ortada yan parça."""
    n = s.r.choice((6, 7, 8))
    a0 = s.r.random() * math.tau
    s.disc(2, 2, s.rnd_floor, 0.3)
    s.put(0, 0, d)
    miss = s.r.randrange(n)
    for i in range(n):
        a = a0 + i * math.tau / n
        x, y = int(round(math.cos(a) * 5.2)), int(round(math.sin(a) * 4.4))
        s.put(x, y, "rubble" if i == miss and s.r.random() < 0.6 else c)


def gate(s, c, d):
    """Yol üstünde kapı, iki yanında yan parçalar."""
    for y in range(-6, 6):
        for x in (-1, 0, 1):
            if s.r.random() > 0.12:
                s.rnd_floor(x, y)
    s.put(0, 0, c)
    for x, y in ((-3, 0), (3, 0), (-2, -3), (2, -3), (-2, 3), (2, 3)):
        if s.r.random() < 0.85:
            s.put(x, y, d)
    s.put(4 * s.r.choice((-1, 1)), 2, "pot")


def _walls(s, x0, y0, x1, y1, doors, keep=0.75, low=0.4):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if (x in (x0, x1) or y in (y0, y1)) and (x, y) not in doors:
                r = s.r.random()
                corner = x in (x0, x1) and y in (y0, y1)
                if corner or r < keep:
                    s.put(x, y, "wall_low" if s.r.random() < low and not corner else "wall")
                elif r < keep + 0.12:
                    s.put(x, y, "rubble")


def house(s, c, d):
    """Yıkık bina: baş parça arkada, yan parçalar içeride."""
    for y in range(-3, 4):
        for x in range(-4, 5):
            s.rnd_floor(x, y)
    _walls(s, -4, -3, 4, 3, {(0, -3), (0 + s.r.choice((-1, 1)), -3)})
    s.put(s.r.choice((-1, 0, 1)), 1, c)
    for x, y in s.r.sample([(-3, 0), (3, 0), (-3, -2), (3, -2), (-3, 2), (3, 2)], 3):
        s.put(x, y, d)
    s.put(s.r.choice((-2, 2)), -1, "crate")
    s.scatter("rubble", 2, 6, 5, 5)


def giant(s, c, d):
    """Tek dev parça ve çevresi."""
    s.put(0, 0, c)
    n = s.r.randint(4, 6)
    a0 = s.r.random() * math.tau
    for i in range(n):
        a = a0 + i * math.tau / n
        s.put(int(round(math.cos(a) * 4.4)), int(round(math.sin(a) * 3.2)), d)
    s.scatter(d, 2, 6, 5, 5)


def road(s, c, d):
    """Baş parçaların dizildiği yol."""
    hz = s.r.random() < 0.6
    for i in range(-8, 9):
        for j in (-1, 0, 1):
            if s.r.random() > 0.15:
                s.rnd_floor(*((i, j) if hz else (j, i)))
    for k, i in enumerate((-6, -2, 2, 6)):
        side = 3 if k % 2 else -3
        s.put(*(((i, side) if hz else (side, i)) + (c,)))
        s.put(*(((i, -side) if hz else (-side, i)) + (d,)))


def rows(s, c, d):
    """Sıra sıra baş parçalar."""
    w = span(c) + 2
    for y in (-3, 0, 3):
        for k in range(-1, 3):
            if s.r.random() < 0.86:
                s.put(k * w - w // 2, y, c)
    for x in (-2 * w, 2 * w + 1):
        s.put(x, 0, d)
        s.put(x, s.r.choice((-3, 3)), d)


def plaza(s, c, d):
    """Yuvarlak meydan."""
    s.disc(6, 5, s.rnd_floor, 0.25)
    s.put(0, 0, c)
    n = s.r.choice((4, 6))
    for i in range(n):
        a = i * math.tau / n + math.pi / n
        s.put(int(round(math.cos(a) * 5)), int(round(math.sin(a) * 4)), d)
    s.scatter("rubble", 1, 6, 5, 3)


def garden(s, c, d):
    """Sınırı belli bahçe: sıra sıra yan parça, ortada baş parça."""
    s.put(0, 0, c)
    for y in (-3, -2, 2, 3):
        for x in range(-5, 6, 2):
            if s.r.random() < 0.8:
                s.put(x, y, d)
    for x, y in ((-6, -4), (6, -4), (-6, 4), (6, 4)):
        s.put(x, y, "pillar_low")
    for x in range(-6, 7):
        s.floor(x, 0 if abs(x) > 1 else -1, s.r.choice((0, 1)))


def pool(s, c, d):
    """Küçük gölet, kuzeyinde baş parça."""
    rx, ry = s.r.choice(((3, 2), (3.4, 2.4), (4, 2)))

    def w(x, y):
        s.tile[(x, y)] = "pool"
    s.disc(rx, ry, w)
    s.put(0, int(ry) + 2, c)
    a0 = s.r.random() * math.tau
    for i in range(6):
        a = a0 + i * math.tau / 6
        s.put(int(round(math.cos(a) * (rx + 2))), int(round(math.sin(a) * (ry + 2))), d)


def cluster(s, c, d):
    """Baş parçalar bir arada, araları yan parça dolu."""
    s.put(0, 0, c)
    for x, y in s.r.sample([(-4, 1), (4, 1), (-3, -3), (3, -3), (-2, 4), (3, 4)], 3 + s.r.randint(0, 1)):
        s.put(x, y, c)
    s.scatter(d, 5, 5, 4, 1)


def nest(s, c, d):
    """Çevrili yuva: güneyi açık halka."""
    for i in range(16):
        a = math.pi * 1.5 + 0.55 + i * (math.tau - 1.1) / 15
        x, y = int(round(math.cos(a) * 4.6)), int(round(math.sin(a) * 3.6))
        s.put(x, y, d if i % 3 == 1 else "rubble")
    s.put(0, 0, c)
    s.scatter(d, 2, 3, 2, 1)


def spiral(s, c, d):
    """Merkeze dolanan sarmal."""
    a, k = s.r.random() * math.tau, 0
    r = 6.6
    while r > 1.6:
        x, y = int(round(math.cos(a) * r)), int(round(math.sin(a) * r * 0.82))
        s.put(x, y, c if k % 2 == 0 else d)
        a += 2.3 / r
        r -= 0.36
        k += 1
    s.disc(1, 1, s.rnd_floor)
    s.put(0, 0, "pots")


def tower(s, c, d):
    """Yıkık yuvarlak kule."""
    s.disc(3, 3, s.rnd_floor)
    for y in range(-4, 5):
        for x in range(-4, 5):
            q = math.hypot(x, y)
            if 3.4 < q < 4.5 and not (y < 0 and abs(x) <= 1):
                if s.r.random() < 0.85:
                    s.put(x, y, "wall" if s.r.random() < 0.7 else "wall_low")
    s.put(0, 1, c)
    for x, y in ((-2, -1), (2, -1)):
        s.put(x, y, d)
    s.scatter("rubble", 3, 7, 6, 5)


def maze(s, c, d):
    """Küçük labirent: ortada baş parça, çıkmazlarda yan parça."""
    n, m = 7, 5                                               # hücre
    W, H = 2 * n + 1, 2 * m + 1
    op = set()
    st = [(n // 2, m // 2)]
    seen = {st[0]}
    ends = []
    while st:
        x, y = st[-1]
        nb = [(x + i, y + j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))
              if 0 <= x + i < n and 0 <= y + j < m and (x + i, y + j) not in seen]
        op.add((2 * x + 1, 2 * y + 1))
        if not nb:
            if len(ends) < 6 and (x, y) != (n // 2, m // 2):
                ends.append((x, y))
            st.pop()
            continue
        q = s.r.choice(nb)
        op.add((x + q[0] + 1, y + q[1] + 1))
        seen.add(q)
        st.append(q)
    cx, cy = W // 2, H // 2
    for i in range(-1, 2):
        for j in range(-1, 2):
            op.add((cx + i, cy + j))
    op.add((2 * s.r.randrange(n) + 1, 0))
    op.add((2 * s.r.randrange(n) + 1, H - 1))
    s.put(0, 0, c)
    for x, y in ends[:5]:
        s.put(2 * x + 1 - cx, 2 * y + 1 - cy, d if span(d) == 1 else "pots" if False else d)
    for y in range(H):
        for x in range(W):
            if (x, y) not in op:
                if s.r.random() < 0.92:
                    s.put(x - cx, y - cy, "wall_low" if s.r.random() < 0.55 else "wall")
            elif s.r.random() < 0.8:
                s.rnd_floor(x - cx, y - cy)


def pit(s, c, d):
    """Çevresi taşla örülü çukur."""
    s.disc(3, 2.4, lambda x, y: s.floor(x, y, 3))
    s.put(0, 0, c)
    for i in range(12):
        a = i * math.tau / 12
        x, y = int(round(math.cos(a) * 5)), int(round(math.sin(a) * 4))
        if s.r.random() < 0.8:
            s.put(x, y, d if i % 3 == 0 else "rubble")


def camp(s, c, d):
    """Terk edilmiş konak: çadırlar ateşin çevresinde."""
    s.put(0, 0, d)
    s.put(-4, 2, c)
    if s.r.random() < 0.7:
        s.put(4, 1, c)
    s.put(2, -2, "crate")
    s.put(-2, -3, s.r.choice(("pots", "crate", "pot")))
    s.scatter("bone", 2, 5, 4, 2)


def wreck(s, c, d):
    """Devrilmiş ana parça ve saçılmış eşya."""
    s.put(0, 0, c)
    a = s.r.random() * math.tau
    for i in range(6):
        q = 2.6 + i * 0.9
        s.put(int(round(math.cos(a + i * 0.5) * q)), int(round(math.sin(a + i * 0.5) * q * 0.8)), d if i % 2 == 0 else "rubble")
    s.scatter(d, 2, 5, 4, 3)


def wall(s, c, d):
    """Uzun yıkık sur, ortadaki gedikte baş parça."""
    hw = span(c) // 2 + 1
    for x in range(-8, 9):
        if abs(x) > hw and s.r.random() < 0.85:
            s.put(x, 0, "wall_low" if s.r.random() < 0.35 else "wall")
        if s.r.random() < 0.7:
            s.rnd_floor(x, -1)
    s.put(0, 0, c)
    for x in (-6, -3, 3, 6):
        s.put(x, -2, d)
    s.scatter("rubble", 3, 7, 3, 2)


def shelter(s, c, d):
    """Üç duvarlı sığınak."""
    for y in range(-2, 3):
        for x in range(-3, 4):
            s.rnd_floor(x, y)
    for x in range(-4, 5):
        s.put(x, 3, "wall")
    for y in range(-1, 3):
        for x in (-4, 4):
            s.put(x, y, "wall" if y > 0 or s.r.random() < 0.5 else "wall_low")
    s.put(-1, 1, c)
    for x, y in ((2, 1), (-3, -1), (3, -1)):
        s.put(x, y, d)
    s.put(1, -3, "firepit")


LAYOUTS = {f.__name__: f for f in (terrace, ring, gate, house, giant, road, rows, plaza, garden, pool, cluster, nest,
                                   spiral, tower, maze, pit, camp, wreck, wall, shelter)}


def build(rng, layout, c, d):
    s = Sketch(rng)
    LAYOUTS[layout](s, c, d)
    return s
