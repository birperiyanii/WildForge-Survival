"""1.0.0.4.4 giriş panoramaları için çizim araçları: bütün katmanlar yatayda eksiz tekrar eder (genişlik W)."""
import json
import math
import os
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1040, 216
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47
YY, XX = np.mgrid[0:H, 0:W]
XS = np.arange(W)
DITH = np.tile(BAYER, (H // 4, W // 4))
A3 = lambda c: np.array(c, float)


def wx(cx):
    """cx'e olan yatay uzaklık (sarmalı)."""
    return (XX - cx + W / 2.0) % W - W / 2.0


def wx1(cx):
    return (XS - cx + W / 2.0) % W - W / 2.0


def spr(name):
    for d in ("packs/yenitarz", "sprites"):
        p = os.path.join(ROOT, "assets", d, name + ".png")
        if os.path.exists(p):
            return Image.open(p).convert("RGBA")
    raise KeyError(name)


def _smooth(f):
    return f * f * (3 - 2 * f)


def noise(seed, step):
    """W boyunca dönemli 1B gürültü."""
    m = max(2, int(round(W / float(step))))
    k = np.random.RandomState(seed).rand(m)
    x = XS * m / float(W)
    i = x.astype(int)
    f = _smooth(x - i)
    return k[i % m] * (1 - f) + k[(i + 1) % m] * f


def noise2(seed, step, sy=None):
    sy = sy or step
    m = max(2, int(round(W / float(step))))
    k = np.random.RandomState(seed).rand(H // sy + 3, m)
    y, x = np.arange(H) / float(sy), XS * m / float(W)
    i, j = y.astype(int), x.astype(int)
    fy, fx = _smooth(y - i)[:, None], _smooth(x - j)[None, :]
    a = k[i][:, j % m] * (1 - fx) + k[i][:, (j + 1) % m] * fx
    b = k[i + 1][:, j % m] * (1 - fx) + k[i + 1][:, (j + 1) % m] * fx
    return a * (1 - fy) + b * fy


def ramp(v, cols, d=.8):
    n = len(cols)
    return np.array(cols, float)[np.clip(np.floor(np.clip(v, 0, 1) * (n - 1) + .5 + DITH * d), 0, n - 1).astype(int)]


def steps(v, n=6):
    return np.clip(np.floor(np.clip(v, 0, 1) * n + .5 + DITH * .8) / n, 0, 1)


class Pic:
    def __init__(self):
        self.a = np.zeros((H, W, 3), float)
        self.m = np.zeros((H, W), float)

    def put(self, mask, col, al=1.0):
        c = A3(col)
        c = c if c.ndim == 1 else c[mask]
        if al >= 1:
            self.a[mask] = c
            self.m[mask] = 1
        else:
            m0 = self.m[mask]
            na = al + m0 * (1 - al)
            self.a[mask] = (c * al + self.a[mask] * (m0 * (1 - al))[:, None]) / np.maximum(na, 1e-6)[:, None]
            self.m[mask] = na
        return self

    def px(self, x, y, c, al=1.0):
        x, y = int(x) % W, int(y)
        if 0 <= y < H:
            if al >= 1 or self.m[y, x] == 0:
                self.a[y, x], self.m[y, x] = c, max(self.m[y, x], al)
            else:
                self.a[y, x] = self.a[y, x] * (1 - al) + A3(c) * al

    def box(self, x0, x1, y0, y1, c):
        for y in range(int(max(0, y0)), int(min(H, y1))):
            i = np.arange(int(x0), int(x1)) % W
            self.a[y, i], self.m[y, i] = c, 1

    def img(self, m, x, by, flip=False, tint=None, amt=0.0):
        if isinstance(m, str):
            m = spr(m)
        if flip:
            m = m.transpose(0)
        q = np.asarray(m, float)
        x0, y0 = int(x - m.width // 2), int(by - m.height)
        for yy, xx in zip(*np.nonzero(q[..., 3] > 20)):
            Y = y0 + yy
            if 0 <= Y < H:
                X, al, c = (x0 + xx) % W, q[yy, xx, 3] / 255.0, q[yy, xx, :3]
                if tint is not None:
                    c = c * (1 - amt) + A3(tint) * amt
                if self.m[Y, X] == 0:
                    self.a[Y, X], self.m[Y, X] = c, al
                else:
                    self.a[Y, X] = self.a[Y, X] * (1 - al) + c * al
                    self.m[Y, X] = max(self.m[Y, X], al)

    def glow(self, cx, cy, r, col, p=1.0, sy=1.0, n=6):
        """Dolu piksellere ışık ekler."""
        v = steps(1 - np.sqrt(wx(cx) ** 2 + ((YY - cy) / sy) ** 2) / r, n)
        self.a += (v * (self.m > 0))[..., None] * A3(col) * p

    def halo(self, cx, cy, r, col, al=.5, sy=1.0, n=6):
        """Boş yere de düşen saydam ışık halesi."""
        v = steps(1 - np.sqrt(wx(cx) ** 2 + ((YY - cy) / sy) ** 2) / r, n) * al
        k = v > self.m
        self.a[k], self.m[k] = col, v[k]

    def image(self):
        o = np.zeros((H, W, 4), "uint8")
        o[..., :3] = np.clip(self.a, 0, 255) // 4 * 4 + 2
        o[..., 3] = np.clip(self.m * 255, 0, 255)
        o[o[..., 3] == 0] = 0
        return Image.fromarray(o)


def ridge(seed, base, amp, step, sharp=False):
    v = noise(seed, step) * .6 + noise(seed + 1, max(2, step / 3.0)) * .28 + noise(seed + 2, max(2, step / 9.0)) * .12
    if sharp:
        v = 1 - np.abs(v * 2 - 1)
    return (base - amp * v).astype(int)


def mountain(p, seed, base, amp, step, cols, snow=None, light=-1, bottom=H, line=.55):
    h = ridge(seed, base, amp, step, True)
    n = noise2(seed + 5, 7, 11)
    q = noise(seed, step) * .6 + noise(seed + 1, max(2, step / 3.0)) * .28
    s = (np.roll(q, -1) - np.roll(q, 1)) / 2.0
    body = (YY >= h[None, :]) & (YY < bottom)
    lit = (s[None, :] * light * 60 + (n - .5) * 1.6) > 0
    p.put(body, cols[1])
    p.put(body & lit, cols[0])
    p.put(body & ~lit & (n > .66), cols[2])
    if snow:
        top = body & (YY < h[None, :] + 7 + n * 12) & (h[None, :] < base - amp * line)
        p.put(top, snow[1])
        p.put(top & lit, snow[0])
    return h


def pine(p, x, by, h, c, snow=None):
    r = np.random.RandomState(int(x * 7 + by) % 100000)
    for i in range(max(2, h // 12)):
        for q in (0, 1):
            p.px(x + q, by - 1 - i, c[3])
    top, tiers = by - h, max(3, h // 7)
    for y in range(h - max(2, h // 12)):
        t = y / float(h)
        k = (y * tiers / float(h)) % 1.0
        w = (0.09 + 0.27 * t) * h * (.55 + .45 * k)
        for dx in range(-int(w), int(w) + 1):
            if abs(dx) > w - 1.2 and r.rand() < .35:
                continue
            v = dx / max(1.0, w) + (r.rand() - .5) * .7 + (k - .5) * .5
            col = c[0] if v < -.35 else c[1] if v < .35 else c[2]
            if snow is not None and k < .42 and r.rand() < .85 - k:
                col = snow[0] if v < .1 else snow[1]
            p.px(x + dx, top + y, col)


def forest(p, seed, base, amp, step, n, h0, h1, c, snow=None, bottom=H, fill=True):
    r = np.random.RandomState(seed)
    g = ridge(seed, base, amp, step)
    if fill:
        p.put((YY >= g[None, :]) & (YY < bottom), c[1])
    for x in sorted(r.randint(0, W, n)):
        pine(p, int(x), int(g[x]) + 3, int(r.randint(h0, h1)), c, snow)
    return g


def blob(p, x, by, w, h, c, seed, trunk=None):
    """Yuvarlak taçlı yaprak döken ağaç."""
    r = np.random.RandomState(seed)
    if trunk:
        p.box(x - 1, x + 2, by - h * .45, by, trunk)
        p.box(x - 1, x, by - h * .45, by, tuple(min(255, v + 26) for v in trunk))
    n = noise2(seed % 50 + 200, 4)
    m = np.zeros((H, W), bool)
    for i in range(6):
        a = r.rand() * 6.28
        cx, cy, rr = x + math.cos(a) * w * .24, by - h * .66 + math.sin(a) * h * .16, w * (.26 + .1 * r.rand())
        m |= (wx(cx) ** 2 + ((YY - cy) * 1.1) ** 2) < rr * rr
    v = (wx(x) / (w * .5)) * .3 + (YY - (by - h * .66)) / (h * .36) * .5 + .5 + (n - .5) * .7
    p.put(m, ramp(v, c))
    e = m & ~np.roll(m, -1, 0)
    p.put(e, A3(c[-1]) * .8)


def cloud(p, x, y, w, c, seed, al=1.0):
    r = np.random.RandomState(seed)
    m = np.zeros((H, W), bool)
    for i in range(7):
        cx, rr = x + (i - 3) * w / 7.0 + r.rand() * 4, w * (.10 + .09 * r.rand()) * (1.25 - abs(i - 3) * .22)
        m |= (wx(cx) ** 2 + ((YY - (y - rr * .35)) * 1.25) ** 2) < rr * rr
    m &= YY <= y
    p.put(m, c[1], al)
    p.a[m & ~np.roll(m, 2, 0)] = c[0]
    p.a[m & (YY > y - 3)] = c[2]


def grass(p, h, cols, seed, tufts=520, blades=4):
    n = noise2(seed, 9, 5) * .6 + noise2(seed + 1, 3, 2) * .4
    d = np.clip((YY - h[None, :]) / 60.0, 0, 1)
    p.put(YY >= h[None, :], ramp(d * .75 + (n - .5) * .55 + .1, cols))
    r = np.random.RandomState(seed)
    for x in range(W):
        for k in range(int(r.randint(0, blades)) if blades else 0):
            p.px(x, h[x] - k, cols[0] if k else cols[1])
    for _ in range(tufts):
        x = r.randint(0, W)
        y0 = h[x] + 3
        if y0 >= H - 1:
            continue
        y = r.randint(y0, H)
        for dx, k in ((0, 4), (-1, 2), (1, 3)):
            for q in range(k):
                p.px(x + dx, y - q, cols[0] if q > k - 3 else cols[1])


def adam(p, x, by, flip=False, tint=None, amt=0.0):
    p.img("player_right_0", x, by, flip, tint=tint, amt=amt)


def art(rows, pal):
    m = Image.new("RGBA", (max(map(len, rows)), len(rows)))
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c != "." and c != " ":
                m.putpixel((x, y), tuple(pal[c]) + ((255,) if len(pal[c]) == 3 else ()))
    return m


class Scene:
    """Katmanlar (hız: sanat pikseli/sn) ve hareketliler; assets/menu/<ad>/ altına yazılır."""

    def __init__(self, sid, name):
        self.id, self.name, self.layers, self.anim, self.pics = sid, name, [], [], {}

    def layer(self, p, v=0.0, **kw):
        im = p.image()
        bb = im.getbbox()
        y0, y1 = bb[1], bb[3]
        f = "k%d" % len(self.layers)
        self.pics[f] = im.crop((0, y0, W, y1))
        d = {"f": f, "v": v, "y": H - y1, "h": y1 - y0}       # y: alttan
        d.update(kw)
        self.layers.append(d)
        return len(self.layers) - 1

    def sprite(self, name, frames):
        for i, m in enumerate(frames):
            self.pics["%s%d" % (name, i)] = m
        return {"t": "sprite", "n": name, "c": len(frames), "w": frames[0].width, "h": frames[0].height}

    def add(self, d, **kw):
        d = dict(d) if isinstance(d, dict) else {"t": d}
        d.update(kw)
        self.anim.append(d)

    def save(self, root):
        out = os.path.join(root, self.id)
        os.makedirs(out, exist_ok=True)
        for k, m in self.pics.items():
            m.save(os.path.join(out, k + ".png"), optimize=True)
        with open(os.path.join(out, "sahne.json"), "w", encoding="utf-8") as f:
            json.dump({"id": self.id, "name": self.name, "w": W, "h": H, "layers": self.layers, "anim": self.anim}, f, ensure_ascii=False)
