"""'Doğal' paket zemin karoları: 41 tür x 4 varyant, 16x16 (tiles.bin: satırlar alttan üste RGBA).
Her türün 4 varyantı aynı periyodik taban dokuyu paylaşır (aralarında dikiş yok); yalnız seyrek detaylar değişir."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from dogal_style import ramp, periodic_noise, Img

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "packs", "dogal")
CLASSIC = os.path.join(ROOT, "assets", "sprites")
S = 16


def base(R, seed, mid, amp=0.5, dither=0.95, cells=2, v=0):
    """Taban: çok hafif periyodik dalga (karo tekrarı sezilmesin) + varyanta göre değişen ince titreşim.
    Titreşim piksel ölçeğinde olduğundan varyantlar arası dikiş oluşmaz."""
    lf = periodic_noise(np.random.default_rng(seed), S, cells)
    hf = np.random.default_rng(seed * 101 + v).random((S, S))
    img = Img(S, S)
    for y in range(S):
        for x in range(S):
            v = mid + (lf[y, x] - 0.5) * 2 * amp + (hf[y, x] - 0.5) * dither
            img.px(x, y, R[int(round(max(0, min(len(R) - 1, v))))])
    return img


def copy(img):
    n = Img(S, S)
    n.a = img.a.copy()
    return n


def spots(img, rng, n, fn, margin=1):
    for _ in range(n):
        fn(img, int(rng.integers(margin, S - margin)), int(rng.integers(margin, S - margin)), rng)


# ---------- detay çiziciler
def tuft(R, hi=None):
    """Ot öbeği: koyu dip, 3 açık uç (ışık soldan: sol uç en açık)."""
    def f(img, x, y, rng):
        d, l = R[1], R[-1] if hi is None else hi
        img.px(x - 1, y, d); img.px(x, y, d); img.px(x + 1, y, d)
        img.px(x - 1, y - 1, l); img.px(x, y - 1, R[-2]); img.px(x + 1, y - 1, R[-2])
        img.px(x, y - 2, l)
        if rng.random() < 0.5:
            img.px(x - 2, y - 1, R[-2])
    return f


def flower(cols):
    def f(img, x, y, rng):
        c = cols[int(rng.integers(len(cols)))]
        img.px(x, y, c); img.px(x - 1, y, c); img.px(x + 1, y, c); img.px(x, y - 1, c); img.px(x, y + 1, c)
        img.px(x, y, (250, 230, 120, 255))
    return f


def dot(c, c2=None):
    def f(img, x, y, rng):
        img.px(x, y, c)
        if c2 is not None:
            img.px(x + 1, y, c2)
    return f


def pebble(R):
    def f(img, x, y, rng):
        img.px(x, y, R[-2]); img.px(x + 1, y, R[-3]); img.px(x, y + 1, R[1]); img.px(x + 1, y + 1, R[1])
    return f


def leaf(cols):
    def f(img, x, y, rng):
        c = cols[int(rng.integers(len(cols)))]
        img.px(x, y, c); img.px(x + 1, y, c); img.px(x, y + 1, c)
    return f


def ripple(R):
    def f(img, x, y, rng):
        for i in range(-2, 3):
            img.px(x + i, y + (1 if abs(i) == 2 else 0), R[2] if abs(i) < 2 else R[2])
        for i in range(-1, 2):
            img.px(x + i, y - 1, R[-2])
    return f


def crack(c):
    def f(img, x, y, rng):
        for i in range(int(rng.integers(3, 6))):
            img.px(x, y, c)
            x += int(rng.integers(-1, 2)); y += 1
    return f


def wave(R):
    def f(img, x, y, rng):
        img.px(x, y, R[-1]); img.px(x + 1, y, R[-1]); img.px(x + 2, y, R[-2]); img.px(x - 1, y + 1, R[-3])
    return f


def stone(R):
    def f(img, x, y, rng):
        img.px(x, y, R[-2]); img.px(x + 1, y, R[-2]); img.px(x - 1, y + 1, R[-2]); img.px(x, y + 1, R[-3])
        img.px(x + 1, y + 1, R[-3]); img.px(x + 2, y + 1, R[2]); img.px(x, y + 2, R[1]); img.px(x + 1, y + 2, R[1])
    return f


# ---------- türler: (rampa, taban parametreleri, [(detay, adet aralığı)])
G = ramp("#5e9a45")
FOR = ramp("#3d6e3a", spread=0.38)
MEAD = ramp("#7fb052")
LEAV = ramp("#b8692e", hue_light=-0.03)
MOSS = ramp("#3f7a4e")
SAND = ramp("#dcc187", spread=0.32)
DRY = ramp("#c2a05a", spread=0.34)
MUD = ramp("#6d5538", spread=0.34)
MARSH = ramp("#4e6b4e", spread=0.32)
JUNG = ramp("#2f8a48")
SNOW = ramp("#e6edf3", spread=0.24, hue_dark=0.0)
ICE = ramp("#a9d4ec", spread=0.3)
ROCK = ramp("#8a8f7a", spread=0.38)
MNT = ramp("#5d5b68", spread=0.42)
PEAK = ramp("#cfd6e2", spread=0.34)
CLIFF = ramp("#8c6a52", spread=0.4)
WAT = ramp("#3a7cc0", spread=0.34)
DEEP = ramp("#1f4a86", spread=0.3)
ASH = ramp("#5e5a5c", spread=0.3)
LAVA = ramp("#e8742a", spread=0.4, hue_light=-0.04)
BAS = ramp("#3e383d", spread=0.3)
MYC = ramp("#7a5a86", spread=0.34)
CAVE = ramp("#5f5c66", spread=0.34)
DIRT = ramp("#6e5236", spread=0.34)
DFLOOR = ramp("#3e4a66", spread=0.32)
CRYS = ramp("#334b72", spread=0.3)
ANC = ramp("#9a8c6e", spread=0.34)
GAS = ramp("#6a8a3a", spread=0.34)
WALLD = ramp("#3a3640", spread=0.3)

FLOWERS = [(240, 240, 235, 255), (242, 205, 70, 255), (230, 120, 160, 255), (150, 150, 235, 255)]
AUTUMN = [(205, 80, 40, 255), (232, 150, 50, 255), (176, 70, 50, 255), (240, 190, 80, 255)]


NV = 12                 # tür başına varyant: çoğu sade, birkaçı detaylı (tekrar deseni sezilmesin)


def flat(R, seed, mid, details, amp=0.18, dither=0.95):
    def make(v):
        img = base(R, seed, mid, amp, dither, v=v)
        rng = np.random.default_rng(seed * 31 + v * 7 + 1)
        rich = v >= NV // 2                        # yarısı sade (detay yok ya da 1 küçük detay)
        for det in details:
            fn, (lo, hi) = det[0], det[1]
            p = det[2] if len(det) > 2 else 0.35            # sade varyantta görünme olasılığı
            n = int(rng.integers(lo, hi + 1)) if rich else int(rng.random() < p)
            spots(img, rng, n, fn)
        return img
    return make


def slabs(R, seed, size=8, mortar=1):
    """Taş döşeme: karo kenarına hizalı levhalar (varyantlarda çatlak/yosun)."""
    def make(v):
        img = base(R, seed, 3, 0.3, 0.7, v=v)
        for y in range(S):
            for x in range(S):
                off = (size // 2) if (y // size) % 2 else 0
                if y % size == 0 or (x + off) % size == 0:
                    img.px(x, y, R[1])
                elif y % size == 1 or (x + off) % size == 1:
                    img.px(x, y, R[4])
        rng = np.random.default_rng(seed + v)
        if v >= 2:
            spots(img, rng, 1, crack(R[0]))
        if v == 3:
            spots(img, rng, 3, dot((84, 120, 70, 255), (100, 140, 80, 255)))
        return img
    return make


def face(R, seed, strata=True, cap=None):
    """Ön yüz (dağ/uçurum/duvar): üstte ışıklı kenar, aşağı koyulaşan dikey katmanlar."""
    def make(v):
        rng = np.random.default_rng(seed + v)
        img = Img(S, S)
        cols = np.random.default_rng(seed).integers(0, 3, S)
        for y in range(S):
            for x in range(S):
                t = y / (S - 1)
                i = int(round((1 - t) * 3.2 + 0.8 + (cols[x] - 1) * 0.5 + (rng.random() - 0.5) * 0.5))
                img.px(x, y, R[max(0, min(len(R) - 1, i))])
        for x in range(S):
            img.px(x, 0, R[-1] if cap is None else cap)
            img.px(x, 1, R[-2] if cap is None else cap)
        if strata:
            for k in range(3):                         # düzensiz dikey çatlaklar (kısa, kırık)
                x = int(rng.integers(1, S - 1))
                y = int(rng.integers(3, 7))
                for _ in range(int(rng.integers(4, 9))):
                    img.px(x, y, R[0] if y > 7 else R[1])
                    y += 1
                    if rng.random() < 0.3:
                        x += int(rng.integers(-1, 2))
        img.px(int(rng.integers(2, 14)), int(rng.integers(5, 13)), R[0])
        return img
    return make


def water(R, seed, deep=False, edge=False):
    def make(v):
        img = base(R, seed, 2 if deep else 3, 0.4, 0.5, v=v)
        rng = np.random.default_rng(seed * 5 + v)
        if not deep:
            spots(img, rng, 2 + v % 2, wave(R))
        else:
            spots(img, rng, 1, dot(R[3]))
        if edge:                                      # kıyı dudağı: üstte köpük + ışıklı şerit
            for x in range(S):
                img.px(x, 0, (236, 244, 246, 255) if (x + v) % 5 else R[-1])
                img.px(x, 1, R[-1] if (x + v) % 3 else (236, 244, 246, 255))
                img.px(x, 2, R[-2])
        return img
    return make


def lava(seed):
    def make(v):
        img = base(LAVA, seed, 3.2, 0.7, 1.0, v=v)
        rng = np.random.default_rng(seed + v)
        spots(img, rng, 3, crack((90, 40, 30, 255)))
        spots(img, rng, 2, dot((255, 230, 140, 255)))
        return img
    return make


TYPES = {
    "grass": flat(G, 11, 2.5, [(tuft(G), (2, 4), 0.7), (flower(FLOWERS[:2]), (0, 1), 0.03)]),
    "forest": flat(FOR, 12, 2.3, [(leaf([(96, 74, 42, 255), (74, 96, 48, 255), (60, 50, 36, 255)]), (2, 4), 0.6),
                                  (tuft(FOR), (1, 2), 0.5)]),
    "meadow": flat(MEAD, 13, 2.6, [(flower(FLOWERS), (1, 2), 0.25), (tuft(MEAD), (1, 3), 0.6)]),
    "leaves": flat(LEAV, 14, 2.6, [(leaf(AUTUMN), (3, 6))]),
    "moss": flat(MOSS, 15, 2.6, [(dot(MOSS[-1], MOSS[-2]), (2, 4))]),
    "sand": flat(SAND, 16, 3.0, [(ripple(SAND), (0, 1)), (pebble(SAND), (0, 1))], amp=0.9),
    "dune": flat(SAND, 17, 3.0, [(ripple(SAND), (1, 3))], amp=1.0),
    "dry": flat(DRY, 18, 2.7, [(tuft(DRY, DRY[-1]), (2, 4))]),
    "mud": flat(MUD, 19, 2.6, [(dot(MUD[0], MUD[1]), (1, 3)), (dot(MUD[-1]), (0, 2))]),
    "marsh": flat(MARSH, 20, 2.5, [(dot((110, 150, 90, 255), (90, 130, 80, 255)), (2, 4))], amp=0.9),
    "jungle": flat(JUNG, 21, 2.5, [(leaf([JUNG[-1], JUNG[-2], (50, 120, 60, 255)]), (2, 4)), (tuft(JUNG), (1, 2))]),
    "snow": flat(SNOW, 22, 3.0, [(ripple(SNOW), (1, 2), 0.5), (dot((255, 255, 255, 255), (205, 222, 240, 255)), (1, 2), 0.5)],
                 dither=1.2),
    "ice": flat(ICE, 23, 3.0, [(crack(ICE[-1]), (1, 2))], amp=0.8),
    "rocky": flat(ROCK, 24, 2.7, [(stone(ROCK), (1, 2)), (pebble(ROCK), (0, 2))]),
    "mountain": flat(MNT, 25, 2.6, [(crack(MNT[0]), (1, 2)), (dot(MNT[-1]), (0, 2))]),
    "mountain_face": face(MNT, 25),
    "peak": flat(PEAK, 26, 3.0, [(crack(PEAK[1]), (0, 1)), (dot(PEAK[1]), (1, 2))], amp=0.9),
    "peak_face": face(MNT, 26, cap=(238, 244, 250, 255)),
    "cliff": flat(CLIFF, 27, 2.7, [(crack(CLIFF[0]), (1, 2))]),
    "cliff_face": face(CLIFF, 27),
    "water": water(WAT, 28),
    "water_edge": water(WAT, 28, edge=True),
    "deep": water(DEEP, 29, deep=True),
    "ash": flat(ASH, 30, 2.6, [(dot((230, 120, 50, 255)), (0, 1)), (dot(ASH[-1]), (1, 2))]),
    "lava": lava(31),
    "basalt": flat(BAS, 32, 2.5, [(crack(BAS[0]), (1, 3))]),
    "mycel": flat(MYC, 33, 2.6, [(dot((220, 200, 240, 255)), (1, 3)), (dot(MYC[0], MYC[1]), (0, 2))]),
    "cave_floor": flat(CAVE, 34, 2.6, [(pebble(CAVE), (1, 2)), (crack(CAVE[0]), (0, 1))]),
    "dirt_floor": flat(DIRT, 35, 2.6, [(pebble(DIRT), (1, 2))]),
    "deep_floor": flat(DFLOOR, 36, 2.5, [(pebble(DFLOOR), (0, 2))]),
    "cave_wall": flat(WALLD, 37, 2.2, [(crack(WALLD[0]), (0, 1))], amp=0.8),
    "cave_wall_face": face(WALLD, 37),
    "crystal_floor": flat(CRYS, 38, 2.5, [(dot((150, 220, 255, 255), (90, 160, 230, 255)), (1, 2)),
                                           (dot((210, 150, 255, 255)), (0, 1))]),
    "ancient_floor": slabs(ANC, 39),
    "ancient_wall": slabs(ramp("#6e6450"), 40, size=4),
    "ancient_wall_face": face(ramp("#7a6e56"), 40),
    "secret_wall": slabs(ramp("#6e6450"), 40, size=4),
    "secret_wall_face": face(ramp("#7a6e56"), 40),
    "gas_floor": flat(GAS, 41, 2.5, [(dot((190, 230, 110, 255)), (1, 3))]),
    "cracked": flat(CAVE, 42, 2.3, [(crack(CAVE[0]), (2, 3))]),
    "rubble": flat(CAVE, 43, 2.4, [(stone(CAVE), (2, 3)), (pebble(CAVE), (1, 2))]),
}


FEW = {"mountain_face", "peak_face", "cliff_face", "cave_wall_face", "ancient_wall_face", "secret_wall_face",
       "ancient_floor", "ancient_wall", "secret_wall", "water_edge"}


def main():
    names = list(json.load(open(os.path.join(CLASSIC, "tiles.json")))["tiles"])
    blob = bytearray()
    idx = {"size": S, "tiles": {}}
    done = 0
    for name in names:
        mk = TYPES[name]
        offs = []
        for v in range(4 if name in FEW else NV):
            offs.append(len(blob))
            blob += mk(v).a[::-1].tobytes()                        # alttan üste
            done += 1
        idx["tiles"][name] = offs
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "tiles.bin"), "wb").write(bytes(blob))
    json.dump(idx, open(os.path.join(OUT, "tiles.json"), "w"))
    print("%d karo çizildi (%d tür)" % (done, len(names)))


if __name__ == "__main__":
    main()
