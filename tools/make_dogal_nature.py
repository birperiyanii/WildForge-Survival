"""'Doğal' paket doğa görselleri: ağaçlar (yaprak kümesi tekniği), çalılar, kayalar, otlar, çiçekler, mantarlar.
Boyutlar klasik görsellerle aynı (sanat pikseli), böylece oyundaki çarpışma ve yerleşim değişmez."""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from dogal_style import ramp, Img, hexrgb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "packs", "dogal")
CLASSIC = os.path.join(ROOT, "assets", "sprites")
LX, LY = -0.62, -0.78           # ışık yönü (sol üst)


def size_of(name):
    return Image.open(os.path.join(CLASSIC, name + ".png")).size


def canopy(img, blobs, R, rng, outline=True, highlight=True, lit_bias=0.0):
    """blobs: [(cx, cy, r)]. Her piksel, içinde bulunduğu en öndeki (en alttaki) kümeye göre tonlanır."""
    h, w = img.h, img.w
    owner = -np.ones((h, w), int)
    order = sorted(range(len(blobs)), key=lambda i: blobs[i][1])   # üstteki önce, alttaki üstüne çizilir
    for i in order:
        cx, cy, r = blobs[i]
        for y in range(max(0, int(cy - r - 1)), min(h, int(cy + r + 2))):
            for x in range(max(0, int(cx - r - 1)), min(w, int(cx + r + 2))):
                if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r:
                    owner[y, x] = i
    n = len(R)
    for y in range(h):
        for x in range(w):
            i = owner[y, x]
            if i < 0:
                continue
            cx, cy, r = blobs[i]
            dx, dy = (x + 0.5 - cx) / r, (y + 0.5 - cy) / r
            lit = (dx * LX + dy * LY) * 0.85 + lit_bias           # normal · ışık (sol üst = +)
            # alt kenarı komşu küme ile kesişen yerler daha koyu (kümeler arası gölge)
            if y + 1 < h and owner[y + 1, x] >= 0 and owner[y + 1, x] != i and blobs[owner[y + 1, x]][1] > cy:
                lit -= 0.35
            lit += (rng.random() - 0.5) * 0.08               # çok az: temiz piksel kümeleri
            k = int(round((lit + 1) / 2 * (n - 1) * 0.9 + 0.3))
            img.px(x, y, R[max(0, min(n - 1, k))])
    if highlight:                                          # küme başına 1-2 parlak benek (sol üst)
        for cx, cy, r in blobs:
            hx, hy = int(cx - r * 0.45), int(cy - r * 0.5)
            if 0 <= hx < w and 0 <= hy < h and owner[hy, hx] >= 0 and rng.random() < 0.7:
                img.px(hx, hy, R[-1])
    if outline:
        m = owner >= 0
        e = np.zeros_like(m)
        e[1:] |= m[:-1]; e[:-1] |= m[1:]; e[:, 1:] |= m[:, :-1]; e[:, :-1] |= m[:, 1:]
        e &= ~m
        oc = tuple(int(c * 0.55) for c in R[0][:3]) + (255,)
        for y, x in zip(*np.nonzero(e)):
            img.px(x, y, oc)
    return owner


def trunk(img, x0, x1, y0, y1, B, flare=True, rng=None):
    """Gövde: sol açık, sağ koyu sütun; dikey kabuk çizgileri; dipte kök kabarıklığı."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, x1 - x0)
            k = 3 if t < 0.3 else 2 if t < 0.7 else 1
            if rng is not None and rng.random() < 0.12:
                k = max(0, k - 1)
            img.px(x, y, B[k])
    oc = tuple(int(c * 0.55) for c in B[0][:3]) + (255,)
    for y in range(y0, y1 + 1):
        img.px(x0 - 1, y, oc)
        img.px(x1 + 1, y, oc)
    if flare:
        img.px(x0 - 1, y1, B[2]); img.px(x0 - 2, y1, oc); img.px(x1 + 1, y1, B[1]); img.px(x1 + 2, y1, oc)
        img.px(x0 - 1, y1 - 1, B[2]); img.px(x1 + 1, y1 - 1, B[1])
        for x in range(x0 - 2, x1 + 3):
            img.px(x, y1 + 1, oc) if y1 + 1 < img.h else None


def ground_shadow(img, cx, cy, rx, ry=1.6):
    """Dibe yumuşak zemin gölgesi (önce çizilir; üstüne gövde gelir)."""
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if 0 <= y < img.h and ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1:
                img.px(x, y, (16, 30, 18, 80))


def clamp_blobs(blobs, w, h):
    out = []
    for x, y, r in blobs:
        r = min(r, (w - 3) / 2.0)
        out.append((min(max(x, r + 1.2), w - r - 1.2), max(y, r + 1.2), r))
    return out


def dome(cx, top, bottom, half_w, rng, n=9, rmin=3.0, rmax=5.5):
    """Yuvarlak taç için küme dizilimi (üstte küçük, altta geniş)."""
    blobs = []
    for i in range(n):
        t = rng.random()
        y = top + (bottom - top) * (0.25 + 0.65 * t)
        spread = half_w * (0.45 + 0.55 * np.sin(np.pi * (0.25 + 0.7 * t)))
        x = cx + (rng.random() * 2 - 1) * spread * 0.75
        r = rmin + (rmax - rmin) * (0.5 + 0.5 * rng.random())
        blobs.append((x, y, r))
    blobs.append((cx, top + (bottom - top) * 0.32, rmax))          # merkez
    blobs.append((cx - half_w * 0.5, top + (bottom - top) * 0.55, rmax * 0.9))
    blobs.append((cx + half_w * 0.5, top + (bottom - top) * 0.6, rmax * 0.9))
    return blobs


BARK = ramp("#7a5533", n=5, spread=0.36)
BIRCH = [(70, 66, 64, 255), (150, 146, 140, 255), (212, 210, 200, 255), (238, 236, 228, 255), (250, 250, 244, 255)]


def round_tree(name, leaf_hex, seed, bark=BARK, n=10, fruit=None, birch=False, half_w_k=0.5, trunk_w=3,
               canopy_bottom_k=0.66, extra=None):
    w, h = size_of(name)
    rng = np.random.default_rng(seed)
    img = Img(w, h)
    L = ramp(leaf_hex, n=6, spread=0.46)
    cx = w / 2
    tb = h - 2
    tx0 = int(cx - trunk_w / 2)
    ground_shadow(img, cx, h - 2, w * 0.34)
    trunk(img, tx0, tx0 + trunk_w - 1, int(h * 0.5), tb - 1, BIRCH if birch else bark, rng=rng)
    if birch:                                                  # huş: koyu kabuk yarıkları
        for y in range(int(h * 0.5), tb, 3):
            img.px(tx0 + int(rng.integers(0, trunk_w)), y, BIRCH[0])
    blobs = clamp_blobs(dome(cx, 1.5, h * canopy_bottom_k, w * half_w_k, rng, n=n, rmin=w * 0.11,
                             rmax=w * 0.2), w, h)
    canopy(img, blobs, L, rng)
    if fruit:
        for _ in range(int(rng.integers(3, 6))):
            b = blobs[int(rng.integers(len(blobs)))]
            x, y = int(b[0] + rng.integers(-2, 3)), int(b[1] + rng.integers(-1, 3))
            if img.a[y % h, x % w, 3]:
                img.px(x, y, fruit); img.px(x, y - 1, tuple(min(255, c + 60) for c in fruit[:3]) + (255,))
    if extra:
        extra(img, rng)
    return img


def conifer(name, leaf_hex, seed, snow=True):
    w, h = size_of(name)
    rng = np.random.default_rng(seed)
    img = Img(w, h)
    L = ramp(leaf_hex, n=6, spread=0.4)
    S = [(150, 170, 200, 255), (196, 212, 232, 255), (232, 240, 248, 255), (252, 253, 255, 255)]
    cx = w / 2
    ground_shadow(img, cx, h - 2, w * 0.36)
    trunk(img, int(cx) - 1, int(cx), h - 6, h - 2, BARK, rng=rng)
    tiers = 4 if h >= 38 else 3
    top, bot = 1, h - 5
    for t in range(tiers):                                      # katmanlı üçgen dallar, alttan üste
        tt = tiers - 1 - t
        y1 = top + (bot - top) * (tt + 1) / tiers
        y0 = top + (bot - top) * max(0, tt - 0.55) / tiers
        hw = (w / 2 - 1) * (0.42 + 0.58 * (tt + 1) / tiers)
        for y in range(int(y0), int(y1) + 1):
            f = (y - y0) / max(1, y1 - y0)
            half = hw * (0.25 + 0.75 * f)
            for x in range(int(cx - half), int(cx + half) + 1):
                d = (x + 0.5 - cx) / max(1, half)
                lit = -d * 0.7 + (0.4 - f) * 0.5 + (rng.random() - .5) * 0.3
                k = int(round((lit + 1) / 2 * 5))
                img.px(x, y, L[max(0, min(5, k))])
            if snow and f < 0.5:                               # kar: dalların üst yüzü
                for x in range(int(cx - half), int(cx + half) + 1):
                    if rng.random() < 0.55 + 0.4 * (1 - f) and (x < cx + 1 or rng.random() < 0.5):
                        img.px(x, y, S[2 if x < cx else 1])
        for x in range(int(cx - hw), int(cx + hw) + 1):         # alt kenar: sarkık uç + kar
            img.px(x, int(y1) + (1 if abs(x - cx) > hw * 0.7 else 0), S[1] if snow and (x % 3) else L[0])
    img.outline(tuple(int(c * 0.5) for c in L[0][:3]) + (255,))
    for _ in range(4 if snow else 0):                           # parıltı
        x, y = int(rng.integers(2, w - 2)), int(rng.integers(2, h - 6))
        if img.a[y, x, 3] and tuple(img.a[y, x]) in [tuple(c) for c in S]:
            img.px(x, y, S[3])
    return img


def palm(name, seed, fruit=None):
    """Palmiye: halkalı kavisli gövde; tepeden yay çizip aşağı sarkan, tırtıklı yapraklar."""
    w, h = size_of(name)
    rng = np.random.default_rng(seed)
    img = Img(w, h)
    L = ramp("#4f9a3e", n=6, spread=0.44)
    B = ramp("#9a7448", n=5, spread=0.34)
    cx, top = w / 2, int(h * 0.32)
    ground_shadow(img, cx, h - 2, w * 0.28)
    oc = tuple(int(c * .55) for c in B[0][:3]) + (255,)
    for y in range(top, h - 1):
        off = int(round(np.sin((y - top) / (h - top) * 2.2) * 1.5))
        x = int(cx) - 1 + off
        for i in range(3):
            img.px(x + i, y, B[3 - i] if (y - top) % 3 else B[1])
        img.px(x - 1, y, oc); img.px(x + 3, y, oc)
    fronds = [(-1.0, 0.45, 1.9), (-0.62, 0.9, 1.4), (-0.12, 1.1, 0.7), (0.3, 1.0, 1.0), (0.72, 0.8, 1.5),
              (1.0, 0.4, 2.0), (-0.45, -0.2, 1.4), (0.5, -0.25, 1.3)]
    for dx, up, droop in fronds:
        ln = w * 0.52
        last = None
        for t in np.linspace(0, 1, 60):
            x = cx + dx * ln * t
            y = top - up * ln * 0.5 * t + droop * ln * 0.5 * t * t
            thick = 1.1 * (1 - t) + 0.3
            for k in np.arange(-thick, thick + 0.01, 0.5):
                img.px(int(round(x)), int(round(y + k)), L[4] if k < 0 else L[2])
            if int(t * 60) % 5 == 0 and 0.15 < t < 0.9:        # yaprakçıklar: alta doğru kısa çizgiler
                for q in (1, 2):
                    img.px(int(round(x - dx * q * 0.5)), int(round(y + thick + q)), L[2 if q == 1 else 1])
    if fruit:
        for dx in (-2, 0, 2):
            img.px(int(cx) + dx, top + 2, fruit); img.px(int(cx) + dx, top + 3, fruit)
            img.px(int(cx) + dx, top + 4, tuple(int(c * .75) for c in fruit[:3]) + (255,))
    else:
        for dx in (-1, 1):
            img.px(int(cx) + dx, top + 2, B[1]); img.px(int(cx) + dx, top + 3, B[0])
    img.outline(tuple(int(c * 0.5) for c in L[0][:3]) + (255,))
    return img


def dead_tree(name, seed):
    w, h = size_of(name)
    rng = np.random.default_rng(seed)
    img = Img(w, h)
    B = ramp("#6e5640", n=5, spread=0.36)
    cx = w / 2
    ground_shadow(img, cx, h - 2, w * 0.3)
    trunk(img, int(cx) - 1, int(cx) + 1, int(h * 0.35), h - 2, B, rng=rng)

    def branch(x, y, ang, ln, th):
        for t in range(int(ln)):
            xx, yy = x + np.cos(ang) * t, y + np.sin(ang) * t
            for k in range(th):
                img.px(int(xx) + k, int(yy), B[3 if k == 0 else 1])
        if ln > 4:
            ex, ey = x + np.cos(ang) * ln, y + np.sin(ang) * ln
            branch(ex, ey, ang - 0.5, ln * 0.6, max(1, th - 1))
            branch(ex, ey, ang + 0.45, ln * 0.55, max(1, th - 1))
    branch(cx, h * 0.38, -np.pi / 2 - 0.5, h * 0.28, 2)
    branch(cx, h * 0.38, -np.pi / 2 + 0.55, h * 0.26, 2)
    branch(cx, h * 0.5, -np.pi / 2 - 1.1, h * 0.2, 1)
    img.outline(tuple(int(c * 0.5) for c in B[0][:3]) + (255,))
    return img


def willow(name, seed):
    img = round_tree(name, "#5f7f3e", seed, n=9, half_w_k=0.55, canopy_bottom_k=0.55)
    w, h = img.w, img.h
    rng = np.random.default_rng(seed + 5)
    L = ramp("#6e8a44", n=6, spread=0.44)
    for x in range(2, w - 2, 2):                                 # sarkan dallar
        if rng.random() < 0.75:
            y0 = int(h * 0.35 + rng.integers(0, 6))
            for y in range(y0, int(h * 0.75 + rng.integers(-3, 3))):
                if img.a[y, x, 3] == 0 or rng.random() < 0.5:
                    img.px(x, y, L[2 if y % 2 else 3])
    return img


def mushroom_tree(name, seed):
    w, h = size_of(name)
    rng = np.random.default_rng(seed)
    img = Img(w, h)
    ST = [(150, 132, 120, 255), (196, 182, 166, 255), (228, 218, 204, 255), (244, 238, 228, 255)]
    C = ramp("#a0603e", n=6, spread=0.44)
    cx = w / 2
    ground_shadow(img, cx, h - 2, w * 0.3)
    for y in range(int(h * 0.45), h - 1):
        for x in range(int(cx - 3), int(cx + 3)):
            img.px(x, y, ST[3 if x < cx - 1 else 2 if x < cx + 1 else 1])
    for y in range(2, int(h * 0.5)):                             # şapka: yarım elips
        f = (y - 2) / (h * 0.5 - 2)
        half = (w / 2 - 1) * np.sqrt(max(0, 1 - (1 - f) ** 2))
        for x in range(int(cx - half), int(cx + half) + 1):
            d = (x + .5 - cx) / max(1, half)
            lit = -d * 0.6 + (0.5 - f) * 0.8
            img.px(x, y, C[max(0, min(5, int(round((lit + 1) / 2 * 5))))])
    for x in range(int(cx - w / 2 + 2), int(cx + w / 2 - 1)):    # şapka altı
        img.px(x, int(h * 0.5), ST[0])
    for _ in range(6):                                           # benekler
        x, y = int(cx + rng.integers(-w // 3, w // 3)), int(rng.integers(4, int(h * 0.42)))
        if img.a[y, x, 3]:
            img.px(x, y, ST[3]); img.px(x + 1, y, ST[2])
    img.outline(tuple(int(c * 0.5) for c in C[0][:3]) + (255,))
    return img


def banana(name, seed):
    img = palm(name, seed, fruit=(236, 206, 70, 255))
    return img


TREES = {
    "tree": lambda: round_tree("tree", "#4f9440", 1),
    "oak": lambda: round_tree("oak", "#46853a", 2, n=13, trunk_w=4, fruit=(150, 96, 46, 255)),
    "beech": lambda: round_tree("beech", "#8a9a3a", 3, half_w_k=0.45),
    "maple_red": lambda: round_tree("maple_red", "#b8403a", 4),
    "maple_orange": lambda: round_tree("maple_orange", "#d47a2e", 5),
    "birch_yellow": lambda: round_tree("birch_yellow", "#d8b23a", 6, birch=True, half_w_k=0.45, trunk_w=3),
    "jungle_tree": lambda: round_tree("jungle_tree", "#2f8a48", 7, n=14, trunk_w=4, half_w_k=0.55),
    "vh_tree": lambda: round_tree("vh_tree", "#4f9440", 8),
    "vh_tree_2": lambda: round_tree("vh_tree_2", "#46853a", 9, fruit=(210, 60, 50, 255)),
    "pine_snow": lambda: conifer("pine_snow", "#2f5e48", 10),
    "fir_snow": lambda: conifer("fir_snow", "#2a5440", 11),
    "palm": lambda: palm("palm", 12),
    "banana_tree": lambda: banana("banana_tree", 13),
    "dead_tree": lambda: dead_tree("dead_tree", 14),
    "swamp_tree": lambda: willow("swamp_tree", 15),
    "giant_mushroom": lambda: mushroom_tree("giant_mushroom", 16),
}


# ------------------------------------------------------------------ küçük doğa
STONE = ramp("#8d8e96", n=6, spread=0.5)


def rock_shape(name, seed, R=STONE, snow=False, rounds=3):
    """Kaya: üst yüzü açık, ön yüzü koyu, çatlak ve parlak kenarlı yuvarlak kütleler."""
    w, h = size_of(name)
    rng = np.random.default_rng(seed)
    img = Img(w, h)
    ground_shadow(img, w / 2, h - 2, w * 0.45, 1.4)
    blobs = []
    for i in range(rounds):
        r = (h * 0.42) * (1.0 if i == 0 else 0.7)
        x = w / 2 + (i - (rounds - 1) / 2) * w * 0.22 + rng.uniform(-1, 1)
        blobs.append((x, h - r - 1.5, r))
    blobs = clamp_blobs(blobs, w, h)
    own = canopy(img, blobs, R, rng, highlight=False)
    ys, xs = np.nonzero(own >= 0)
    for _ in range(2):                                          # çatlak
        x, y = int(rng.choice(xs)), int(rng.integers(ys.min() + 2, ys.max()))
        for k in range(3):
            if own[min(h - 1, y + k), x] >= 0:
                img.px(x + (k % 2), y + k, R[0])
    top = ys.min()
    for x in range(w):                                          # üst kenar parlaması / kar
        col = np.nonzero(own[:, x] >= 0)[0]
        if len(col):
            y = col.min()
            img.px(x, y, (246, 250, 255, 255) if snow else R[-1])
            if snow:
                img.px(x, y + 1, (226, 234, 246, 255) if x < w * 0.7 else R[3])
    return img


def bush(name, leaf_hex, seed, fruit=None, nfruit=0, snow=False):
    w, h = size_of(name)
    rng = np.random.default_rng(seed)
    img = Img(w, h)
    ground_shadow(img, w / 2, h - 2, w * 0.45, 1.4)
    L = ramp(leaf_hex, n=6, spread=0.46)
    r = h * 0.24
    blobs = clamp_blobs([(w * 0.22, h * 0.62, r), (w * 0.4, h * 0.42, r * 1.1), (w * 0.62, h * 0.38, r),
                         (w * 0.8, h * 0.6, r * 0.95), (w * 0.38, h * 0.66, r), (w * 0.6, h * 0.64, r * 1.05),
                         (w * 0.5, h * 0.52, r)], w, h - 1)
    own = canopy(img, blobs, L, rng)
    if snow:
        for x in range(w):
            col = np.nonzero(own[:, x] >= 0)[0]
            if len(col):
                img.px(x, col.min(), (248, 251, 255, 255)); img.px(x, col.min() + 1, (220, 230, 244, 255))
    if fruit:
        ys, xs = np.nonzero(own >= 0)
        pts = rng.choice(len(xs), size=min(nfruit, len(xs)), replace=False)
        hi = tuple(min(255, c + 70) for c in fruit[:3]) + (255,)
        dk = tuple(int(c * 0.6) for c in fruit[:3]) + (255,)
        for i in pts:
            x, y = int(xs[i]), int(ys[i])
            if 1 <= y < h - 3:
                img.px(x, y, fruit); img.px(x + 1, y, fruit); img.px(x, y + 1, dk); img.px(x + 1, y + 1, dk)
                img.px(x, y, hi)
    return img


def stump(name, seed):
    w, h = size_of(name)
    img = Img(w, h)
    ground_shadow(img, w / 2, h - 2, w * 0.45, 1.4)
    B = ramp("#7a5533", n=5, spread=0.36)
    RING = [(150, 112, 72, 255), (196, 156, 104, 255), (222, 186, 132, 255)]
    x0, x1 = 3, w - 4
    for y in range(int(h * 0.35), h - 2):
        for x in range(x0, x1 + 1):
            t = (x - x0) / (x1 - x0)
            img.px(x, y, B[3 if t < 0.3 else 2 if t < 0.7 else 1])
    img.ellipse(w / 2, h * 0.35, (x1 - x0 + 1) / 2, 2.2, RING[1])
    img.ellipse(w / 2, h * 0.35, (x1 - x0 + 1) / 2 - 2, 1.2, RING[2])
    img.px(int(w / 2), int(h * 0.35), RING[0])
    img.px(x0 - 1, h - 3, B[2]); img.px(x1 + 1, h - 3, B[1])
    img.outline(tuple(int(c * .55) for c in B[0][:3]) + (255,))
    return img


def grass_tuft(name, hex_, seed, blades=7, tall=1.0):
    w, h = size_of(name)
    rng = np.random.default_rng(seed)
    img = Img(w, h)
    L = ramp(hex_, n=6, spread=0.46)
    for i in range(blades):
        x0 = w / 2 + (i - blades / 2) * (w / blades) * 0.8
        lean = (x0 - w / 2) * 0.08 + rng.uniform(-0.5, 0.5)
        ln = (h - 2) * tall * rng.uniform(0.6, 1.0)
        for t in range(int(ln)):
            x = int(round(x0 + lean * t * 0.6))
            y = h - 2 - t
            k = 2 if t < ln * 0.3 else 3 if t < ln * 0.7 else 5
            img.px(x, y, L[k if i % 2 else max(1, k - 1)])
    img.outline(L[0])
    return img


def fern(name, seed):
    """Eğrelti: dipten yay çizen 5 yaprak; her yaprakta iki yana dizili yaprakçıklar."""
    w, h = size_of(name)
    img = Img(w, h)
    L = ramp("#3f8a44", n=6, spread=0.46)
    cx, by = w / 2, h - 2
    for ang, ln in ((-2.75, 0.5), (-2.25, 0.7), (-1.57, 0.85), (-0.9, 0.7), (-0.4, 0.5)):
        pts = []
        for t in np.linspace(0, 1, 30):
            x = cx + np.cos(ang) * (w * 0.52) * ln * t * 1.3
            y = by + np.sin(ang) * (h * 0.95) * ln * t + (t * t) * 3.5 * ln
            pts.append((x, y, t))
        for x, y, t in pts:
            img.px(int(round(x)), int(round(y)), L[2])
        for i, (x, y, t) in enumerate(pts):
            if i % 3 == 0 and 0.08 < t < 0.92:
                sz = 2 if t < 0.6 else 1
                for q in range(1, sz + 1):
                    img.px(int(round(x)) - q, int(round(y)) - q + 1, L[4])
                    img.px(int(round(x)) + q, int(round(y)) - q + 1, L[3])
    img.outline(L[0])
    return img


def flowers(name, petal, seed):
    w, h = size_of(name)
    rng = np.random.default_rng(seed)
    img = Img(w, h)
    L = ramp("#4f9440", n=6, spread=0.44)
    P = ramp(petal, n=5, spread=0.4)
    heads = [(w * 0.3, h * 0.35), (w * 0.62, h * 0.22), (w * 0.72, h * 0.55)]
    for hx, hy in heads:
        for y in range(int(hy) + 1, h - 1):
            img.px(int(hx), y, L[2])
        img.px(int(hx) - 1, int((hy + h) / 2), L[4]); img.px(int(hx) + 1, int((hy + h) / 2) + 1, L[3])
    for hx, hy in heads:
        x, y = int(hx), int(hy)
        for dx, dy, k in ((0, -1, 4), (-1, 0, 3), (1, 0, 2), (0, 1, 1), (-1, -1, 3), (1, 1, 1)):
            img.px(x + dx, y + dy, P[k])
        img.px(x, y, (250, 220, 90, 255))
    img.outline(tuple(int(c * .5) for c in L[0][:3]) + (255,))
    return img


def mushroom(name, cap_hex, seed, spots=True, glow=False):
    w, h = size_of(name)
    rng = np.random.default_rng(seed)
    img = Img(w, h)
    ground_shadow(img, w / 2, h - 2, w * 0.38, 1.2)
    C = ramp(cap_hex, n=6, spread=0.46)
    ST = [(170, 150, 136, 255), (214, 200, 184, 255), (240, 232, 220, 255)]
    cx = w / 2
    for y in range(int(h * 0.5), h - 2):
        img.px(int(cx) - 1, y, ST[2]); img.px(int(cx), y, ST[1]); img.px(int(cx) + 1, y, ST[0])
    capw, top, bot = w * 0.42, 2, h * 0.55
    for y in range(int(top), int(bot) + 1):
        f = (y - top) / (bot - top)
        half = capw * np.sqrt(max(0.05, 1 - (1 - f) ** 2))
        for x in range(int(cx - half), int(cx + half) + 1):
            d = (x + .5 - cx) / max(1, half)
            lit = -d * 0.6 + (0.5 - f) * 0.9
            img.px(x, y, C[max(0, min(5, int(round((lit + 1) / 2 * 5))))])
    if spots:
        for dx, dy in ((-2, 1), (1, 0), (2, 2)):
            img.px(int(cx + dx), int(top + 1 + dy), (246, 242, 236, 255))
    img.outline(tuple(int(c * .5) for c in C[0][:3]) + (255,))
    if glow:                                                    # parlayan mantar: yumuşak hale
        a = img.a
        m = a[..., 3] == 255
        for y in range(h):
            for x in range(w):
                if not m[y, x]:
                    d = min([abs(y - yy) + abs(x - xx) for yy, xx in zip(*np.nonzero(m))] or [9])
                    if d <= 2:
                        img.px(x, y, (120, 230, 255, 70 if d == 1 else 35))
    return img


def reeds(name, seed):
    img = grass_tuft(name, "#7a8a40", seed, blades=5, tall=1.0)
    w, h = img.w, img.h
    for x in (int(w * 0.35), int(w * 0.65)):                    # saz başakları
        for y in range(1, 4):
            img.px(x, y, (120, 82, 48, 255)); img.px(x + 1, y, (92, 60, 36, 255))
    return img


def lily(name, seed):
    w, h = size_of(name)
    img = Img(w, h)
    L = ramp("#3f8a4a", n=6, spread=0.44)
    img.ellipse(w * 0.42, h * 0.55, w * 0.36, h * 0.38, L[3])
    img.ellipse(w * 0.38, h * 0.48, w * 0.24, h * 0.22, L[4])
    for t in range(4):                                         # yaprak yarığı
        img.px(int(w * 0.42) + t, int(h * 0.55), L[1])
    P = [(236, 150, 190, 255), (250, 200, 225, 255), (255, 240, 248, 255)]
    x, y = int(w * 0.68), int(h * 0.35)
    for dx, dy, c in ((0, -1, 2), (-1, 0, 1), (1, 0, 0), (0, 0, 2), (-1, -1, 1), (1, -1, 1)):
        img.px(x + dx, y + dy, P[c])
    img.px(x, y, (250, 220, 90, 255))
    img.outline(tuple(int(c * .5) for c in L[0][:3]) + (255,))
    return img


def cactus(name, seed):
    w, h = size_of(name)
    img = Img(w, h)
    ground_shadow(img, w / 2, h - 2, w * 0.36, 1.2)
    L = ramp("#4f9a52", n=6, spread=0.44)

    def col(x0, x1, y0, y1):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                t = (x - x0) / max(1, x1 - x0)
                img.px(x, y, L[4 if t < 0.34 else 3 if t < 0.67 else 1])
        for x in range(x0 + 1, x1):
            img.px(x, y0 - 1, L[3])
    cx = w // 2
    col(cx - 2, cx + 2, 3, h - 2)
    col(cx - 6, cx - 4, 9, 15); col(cx - 4, cx - 3, 14, 15)
    col(cx + 4, cx + 6, 6, 12); col(cx + 3, cx + 4, 11, 12)
    for y in range(5, h - 3, 3):
        img.px(cx, y, L[5]); img.px(cx - 1, y + 1, (240, 236, 200, 255))
    img.px(cx, 1, (236, 110, 150, 255)); img.px(cx - 1, 2, (236, 110, 150, 255)); img.px(cx + 1, 2, (250, 170, 200, 255))
    img.outline(tuple(int(c * .5) for c in L[0][:3]) + (255,))
    return img


def leaf_pile(name, seed):
    w, h = size_of(name)
    rng = np.random.default_rng(seed)
    img = Img(w, h)
    cols = [ramp("#c4622e", n=5), ramp("#d89a3a", n=5), ramp("#a8442e", n=5)]
    for _ in range(26):
        x = int(w / 2 + rng.normal(0, w * 0.2)); y = int(h * 0.6 + rng.normal(0, h * 0.18))
        R = cols[int(rng.integers(3))]
        img.px(x, y, R[3]); img.px(x + 1, y, R[2]); img.px(x, y + 1, R[1])
    img.outline(tuple(int(c * .5) for c in cols[0][0][:3]) + (255,))
    return img


def dead_bush(name, seed):
    w, h = size_of(name)
    rng = np.random.default_rng(seed)
    img = Img(w, h)
    B = ramp("#8a6a44", n=5, spread=0.4)
    for ang in np.linspace(-2.8, -0.35, 7):
        x, y = w / 2, h - 2
        for t in range(int(h * 0.9)):
            x += np.cos(ang) * 0.9 + rng.uniform(-0.3, 0.3); y += np.sin(ang) * 0.9
            img.px(int(x), int(y), B[3 if t % 3 else 1])
    img.outline(tuple(int(c * .5) for c in B[0][:3]) + (255,))
    return img


def moss_patch(name, seed):
    w, h = size_of(name)
    rng = np.random.default_rng(seed)
    img = Img(w, h)
    L = ramp("#4f8a46", n=6, spread=0.44)
    blobs = clamp_blobs([(w * 0.3, h * 0.55, h * 0.4), (w * 0.62, h * 0.5, h * 0.45), (w * 0.82, h * 0.6, h * 0.3)], w, h)
    canopy(img, blobs, L, rng)
    return img


def cave_roots(name, seed):
    w, h = size_of(name)
    rng = np.random.default_rng(seed)
    img = Img(w, h)
    B = ramp("#7a5a3e", n=5, spread=0.4)
    for i in range(5):
        x = 2 + i * (w - 4) / 4
        y = 0
        for t in range(int(h * rng.uniform(0.6, 1.0))):
            img.px(int(x), y, B[3 if t % 2 else 2])
            y += 1; x += rng.uniform(-0.6, 0.6)
    img.outline(tuple(int(c * .5) for c in B[0][:3]) + (255,))
    return img


BERRY = (206, 36, 56, 255)
SMALL = {
    "rock": lambda: rock_shape("rock", 21),
    "boulder": lambda: rock_shape("boulder", 22, rounds=4),
    "pebble": lambda: rock_shape("pebble", 23, rounds=2),
    "snow_rock": lambda: rock_shape("snow_rock", 24, snow=True),
    "stump": lambda: stump("stump", 25),
    "bush_bare": lambda: bush("bush_bare", "#4f9440", 26),
    "bush_picked": lambda: bush("bush_picked", "#4f9440", 26),
    "bush_berries": lambda: bush("bush_berries", "#4f9440", 26, BERRY, 7),
    "winter_bush_bare": lambda: bush("winter_bush_bare", "#3f7464", 27, snow=True),
    "winter_bush_picked": lambda: bush("winter_bush_picked", "#3f7464", 27, snow=True),
    "winter_bush_berries": lambda: bush("winter_bush_berries", "#3f7464", 27, (90, 110, 220, 255), 6, snow=True),
    "fruit_bush_bare": lambda: bush("fruit_bush_bare", "#2f8a48", 28),
    "fruit_bush_picked": lambda: bush("fruit_bush_picked", "#2f8a48", 28),
    "fruit_bush_berries": lambda: bush("fruit_bush_berries", "#2f8a48", 28, (240, 150, 40, 255), 6),
    "tall_grass": lambda: grass_tuft("tall_grass", "#6aa84c", 29, blades=9),
    "fern": lambda: fern("fern", 30),
    "flower_red": lambda: flowers("flower_red", "#d8434a", 31),
    "flower_yellow": lambda: flowers("flower_yellow", "#e8c23a", 32),
    "flower_blue": lambda: flowers("flower_blue", "#5a7ad8", 33),
    "mushroom": lambda: mushroom("mushroom", "#a8683e", 34, spots=False),
    "mushroom_toxic": lambda: mushroom("mushroom_toxic", "#c8343a", 35),
    "mushroom_purple": lambda: mushroom("mushroom_purple", "#8a52b0", 36),
    "glow_mushroom": lambda: mushroom("glow_mushroom", "#3ab8d8", 37, spots=False, glow=True),
    "reeds": lambda: reeds("reeds", 38),
    "lily": lambda: lily("lily", 39),
    "cactus": lambda: cactus("cactus", 40),
    "leaf_pile": lambda: leaf_pile("leaf_pile", 41),
    "dead_bush": lambda: dead_bush("dead_bush", 42),
    "moss_patch": lambda: moss_patch("moss_patch", 43),
    "cave_roots": lambda: cave_roots("cave_roots", 44),
}
TREES.update(SMALL)


def main(only=None):
    os.makedirs(OUT, exist_ok=True)
    n = 0
    for name, fn in TREES.items():
        if only and name not in only:
            continue
        if not os.path.exists(os.path.join(CLASSIC, name + ".png")):
            continue
        fn().to_pil().save(os.path.join(OUT, name + ".png"))
        n += 1
    print("%d doğa görseli çizildi" % n)


if __name__ == "__main__":
    main(sys.argv[1:] or None)
