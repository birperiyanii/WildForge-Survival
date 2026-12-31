"""1.0.0.4.4 hareketli yükleme ekranları (kullanıcı 2026-12-31: "Dördü de olsun", "1 olan sabit olsun", "Ekstra 6 tane daha eklensin
değiştirilebilir"). On sahne; p gerçek yükleme oranıdır (0-1), t saniye. Çizimler assets/yukleme/<id>/ (tools/make_v1044_load.py).
Yalnız seçilen sahnenin resimleri yüklenir. Sahne 468x216 sanat pikselidir; ekranı doldurur, taşan yanlar odak noktasına göre kırpılır."""
import math
import os
import random

from kivy.graphics import Color, InstructionGroup, Mesh, PopMatrix, PushMatrix, Rectangle, Rotate

DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "yukleme")
W, H = 468, 216
RANDOM = "random"
KEY = "load_scene"
_PICK = [None]
sin, cos, pi = math.sin, math.cos, math.pi


def _ease(v):
    v = max(0.0, min(1.0, v))
    return v * v * (3 - 2 * v)


class Pic(object):
    """Bir dikdörtgen: sanat pikseliyle, sol üst köşeden yerleşir."""
    __slots__ = ("s", "c", "r", "tex", "n")

    def __init__(self, s, name=None, n=1, col=(1, 1, 1), g=None):
        self.s, self.n = s, n
        self.tex = s.tex(name) if isinstance(name, str) else name
        self.c = Color(col[0], col[1], col[2], 1)
        self.r = Rectangle(texture=self.tex) if self.tex is not None else Rectangle()
        g = g or s.g
        g.add(self.c)
        g.add(self.r)

    def at(self, x, y, w=None, h=None, a=1.0, f=0, flip=False):
        """x, y sol üst; f şeritteki kare. w, h verilmezse resmin kendi boyu."""
        s, t = self.s, self.tex
        if a <= 0.004:
            if self.c.a:
                self.c.a = 0
            return
        if w is None:
            w, h = t.width / float(self.n), t.height
        if self.c.a != a:
            self.c.a = a
        x0, y0 = round(s.x0 + x * s.k), round(s.y1 - (y + h) * s.k)
        self.r.pos = (x0, y0)
        self.r.size = (max(1, round(s.x0 + (x + w) * s.k) - x0), max(1, round(s.y1 - y * s.k) - y0))
        if t is not None and (self.n > 1 or flip):
            u0, u1 = f / float(self.n), (f + 1) / float(self.n)
            if flip:
                u0, u1 = u1, u0
            self.r.tex_coords = (u0, 1, u1, 1, u1, 0, u0, 0)

    def foot(self, x, y, **kw):
        """Alt ortasından."""
        t = self.tex
        self.at(x - t.width / float(self.n) / 2.0, y - t.height, **kw)

    def mid(self, x, y, w, h=None, **kw):
        h = h or w
        self.at(x - w / 2.0, y - h / 2.0, w, h, **kw)


class Adam(object):
    """Oyuncunun kendi görünüşüyle karakter (Karakter ekranındaki seçim)."""
    WALK = (1, 0, 2, 0)

    def __init__(self, s, d):
        self.s, self.fr = s, []
        from kivy.app import App
        app = App.get_running_app()
        try:
            from game.character import player_layers
            from game.transport import DEFAULT_LOOK, SKIN_TONES, HAIR_COLORS, EYE_COLORS, CLOTH_COLORS
            from ui.v1043_look import layer
            look = dict(DEFAULT_LOOK)
            look.update({k: v for k, v in ((app.settings.get("look") if app else None) or {}).items() if k in look})
            tex = app.sprites.tex
            for i in range(3):
                q = []
                for name, c in player_layers(look, d, i, (SKIN_TONES, HAIR_COLORS, EYE_COLORS, CLOTH_COLORS)):
                    if name in tex:
                        q.append((layer(name, tex[name], look, d), c))
                self.fr.append(q)
        except Exception:
            self.fr = []
        if not self.fr or not self.fr[0]:                    # sprite yoksa hazır karakter
            self.fr = [[(s.tex("adam_%s%d" % (d, i)), None)] for i in range(3)]
        self.p = [Pic(s, self.fr[0][0][0]) for _ in range(max(len(q) for q in self.fr))]

    def foot(self, x, y, t=None, a=1.0, fps=7):
        """t verilirse yürür."""
        q = self.fr[self.WALK[int(t * fps) % 4] if t is not None else 0]
        for i, p in enumerate(self.p):
            if i >= len(q):
                p.c.a = 0
                continue
            tx, c = q[i]
            if p.tex is not tx:
                p.tex = p.r.texture = tx
                p.r.tex_coords = tx.tex_coords
            p.c.rgb = (c[0] / 255.0, c[1] / 255.0, c[2] / 255.0) if c else (1, 1, 1)
            p.at(x - 8, y - 24, 16, 24, a)


class Sahne(object):
    id, name, side = "", "", False                           # side: yazılar solda, sahnenin konusu sağda
    focus = (234, .5)                                        # sanat x'i, ekranda durduğu oran

    def __init__(self):
        self.g, self._t = InstructionGroup(), {}
        self.rnd = random.Random(7)
        self.k, self.x0, self.y1, self.sw, self.ox = 1.0, 0, 0, W, 0
        self.build()

    def tex(self, name):
        t = self._t.get(name)
        if t is None:
            from kivy.core.image import Image
            p = os.path.join(DIR, self.id, name + ".png")
            if name.startswith("adam_"):
                p = os.path.join(DIR, "ortak", name + ".png")
            elif name.startswith("menu/"):
                p = os.path.join(os.path.dirname(DIR), name + ".png")
            t = Image(p, mipmap=False).texture
            t.min_filter = t.mag_filter = "nearest"
            self._t[name] = t
        return t

    def halo(self, col):
        from ui.v1044_menu import _hal
        return Pic(self, _hal(), col=[c / 255.0 for c in col])

    def rects(self, n, col=(1, 1, 1), name=None):
        return [Pic(self, name, col=col) for _ in range(n)]

    def at(self, p, t, x, y, w, h):
        k = self.k = max(h / float(H), w / float(W))
        self.sw = w / k                                      # ekranda görünen sanat eni
        fx, u = self.focus
        self.ox = max(0.0, min(W - self.sw, fx - u * self.sw))
        self.x0, self.y1 = x - self.ox * k, y + h + (H * k - h) / 2.0
        self.draw(max(0.0, min(1.0, p)), t)

    def X(self, u):
        """Görünen alanın içindeki oran -> sanat x'i (dar ekranda da görünür)."""
        return self.ox + u * self.sw


# ---------------------------------------------------------------------- 1
class Yol(Sahne):
    id, name = "yol", "Yolculuk"

    def build(self):
        import json
        with open(os.path.join(os.path.dirname(DIR), "menu", "gol", "sahne.json"), encoding="utf-8") as f:
            self.lay = [(l, self.rects(2, name="menu/gol/" + l["f"])) for l in json.load(f)["layers"]]
        self.birds = [self.rects(2, (.17, .2, .35)) for _ in range(3)]
        self.yol = Pic(self, "yol")
        self.st = [(Pic(self, "tas0"), Pic(self, "tas1")) for _ in range(9)]
        self.cad = Pic(self, "cadir")
        self.isi = self.halo((255, 170, 70))
        self.ates = [Pic(self, "ates0"), Pic(self, "ates1")]
        self.gol = Pic(self, col=(.45, .32, .24))
        self.kurt = [Pic(self, "kurt0"), Pic(self, "kurt1")]
        self.adam = Adam(self, "right")

    def draw(self, p, t):
        for l, r in self.lay:
            x = -((l["v"] * t * 1.6) % 1040)
            for q in (0, 1):
                r[q].at(x + q * 1040, H - l["y"] - l["h"], 1040, l["h"], 1 if x + q * 1040 < W else 0)
        for i, b in enumerate(self.birds):
            x, y, up = (t * 14 + i * 170) % (W + 40) - 20, 78 + 14 * i + 3 * sin(t + i * 2), int(t * 5 + i) % 2
            b[0].at(x - 3, y - up, 3, 1)
            b[1].at(x + 1, y - up, 3, 1)
        self.yol.at(0, 0)
        x0, x1 = self.X(.13), self.X(.76)
        yy = lambda x: 166 + 3 * sin(x / 60.0)
        for i, (a, b) in enumerate(self.st):
            x = x0 + (x1 - x0) * i / 8.0
            on = p * 8 >= i - .02
            a.at(x - 5, yy(x) - 19, a=0 if on else 1)
            b.at(x - 5, yy(x) - 19, a=1 if on else 0)
        fx = self.X(.81)
        self.cad.foot(self.X(.875), 162)
        self.isi.mid(fx, 154, 104 + 5 * sin(t * 9), a=.42)
        for i, q in enumerate(self.ates):
            q.foot(fx, 165, a=1 if int(t * 5) % 2 == i else 0)
        x = x0 + (x1 - x0) * p
        wk = t if p < .995 else None
        self.gol.at(x - 7, yy(x) - 2, 14, 3, .5)
        for i, q in enumerate(self.kurt):
            q.foot(x - 25, yy(x) + 2, a=1 if (int(t * 6) % 2 if wk else 0) == i else 0)
        self.adam.foot(x, yy(x), wk)


# ---------------------------------------------------------------------- 2
class Agac(Sahne):
    id, name, side, focus = "agac", "Büyüyen ağaç", True, (330, .72)

    def build(self):
        self.bg = Pic(self, "tepe")
        self.los = Pic(self, col=(.16, .09, .28))
        self.hal = self.halo((255, 226, 140))
        self.sun = [self.halo((255, 244, 180)) for _ in range(3)]
        self.bul = [Pic(self, "bulut%d" % i) for i in range(3)]
        self.tr = Pic(self, "agac", 17)
        self.lf = [Pic(self, col=c) for c in ((.84, .94, .43), (.5, .8, .36), (.98, .7, .35)) * 4]
        self.tav = [Pic(self, "tavsan0"), Pic(self, "tavsan1")]
        self.adam = Adam(self, "right")

    def draw(self, p, t):
        self.bg.at(0, 0)
        self.los.at(0, 0, W, H, .34 * (1 - p))
        sx, sy = self.X(.44) - 40 * (1 - p), 112 - 84 * sin(p * 1.57)
        self.hal.mid(sx, sy, 96, a=.6)
        for i, q in enumerate(self.sun):
            q.mid(sx, sy, 30 - i * 5, a=1)
        for i, q in enumerate(self.bul):
            q.at((i * 190 + 60 + t * (5, 8, 3.4)[i]) % (W + 90) - 80, (14, 42, 0)[i])
        self.tr.at(330 - 75, 161 - 150, 151, 154, f=int(round(p * 16)))
        for i, q in enumerate(self.lf):
            u = (t * .2 + i * .137) % 1
            q.at(330 + (i * 37 % 110 - 55) * (.4 + .6 * p) + 9 * sin(t * 1.7 + i) - u * 18, 70 + u * 100, 3, 2, min(1, (p - .3) * 4) if p > .3 else 0)
        for i, q in enumerate(self.tav):
            q.foot(262 + 8 * sin(t * .5), 178, a=1 if int(t * 3) % 2 == i else 0)
        self.adam.foot(286, 173)


# ---------------------------------------------------------------------- 3
class Inis(Sahne):
    id, name, side, focus = "inis", "Yerin altına iniş", True, (317, .7)

    def build(self):
        self.bg = Pic(self, "kuyu")
        self.ip = self.rects(2, (.8, .66, .46))
        self.ip[1].c.rgb = (.5, .36, .27)
        self.parla = [(Pic(self), Pic(self), self.rnd.randint(4, W), self.rnd.randint(150, 890), self.rnd.random() * 6) for _ in range(34)]
        self.yar = [[Pic(self, "yarasa0"), Pic(self, "yarasa1")] for _ in range(4)]
        self.kar = Pic(self, "karanlik")
        self.fen = self.halo((255, 190, 90))
        self.ln = Pic(self, "asansor")
        self.san = Pic(self, "sandik")
        self.adam = Adam(self, "down")

    def draw(self, p, t):
        y = 104 + 726 * _ease(p) if p < 1 else 830
        cam = max(0, min(900 - H, y - 118))
        self.bg.at(0, -cam)
        ly = y - cam + .8 * sin(t * 5)
        for i, q in enumerate(self.ip):
            q.at(317 + i, max(-2, 78 - cam), 1, ly - 32 - max(-2, 78 - cam))
        for a, b, x, yy, f in self.parla:
            yy -= cam
            on = 1 if 0 < yy < H and not 284 < x < 350 and sin(t * 2.4 + f) > .86 else 0
            a.at(x - 2, yy, 5, 1, on)
            b.at(x, yy - 2, 1, 5, on)
        for i, q in enumerate(self.yar):
            bx, by = 120 + 60 * sin(t * (.6 + .1 * i) + i * 2), 330 + 6 * sin(t * 3 + i) - cam
            for j in (0, 1):
                q[j].foot(bx, by, a=1 if -10 < by < H + 10 and int(t * 8 + i) % 2 == j else 0)
        dk = min(1, max(0, (cam - 60) / 160.0))
        self.kar.at(317 - 480, ly - 14 - 220, a=dk)
        self.fen.mid(317, ly - 20, 150 + 5 * sin(t * 7), a=.34 * dk + .08)
        self.ln.at(291, ly - 34)
        self.adam.foot(311, ly)
        self.san.foot(331, ly)


# ---------------------------------------------------------------------- 4
class Harita(Sahne):
    id, name = "harita", "Çizilen harita"
    PT = ((118, 158), (140, 140), (134, 120), (160, 104), (190, 112), (206, 134), (232, 142), (254, 124), (250, 104), (278, 92), (306, 100), (322, 124), (346, 132))

    def build(self):
        self.bg = Pic(self, "masa")
        self.g.add(Color(1, 1, 1, 1))
        self.n = 67
        self.mesh = Mesh(mode="triangles", texture=self.tex("harita"), indices=[i * 4 + j for i in range(self.n) for j in (0, 1, 2, 0, 2, 3)])
        self.g.add(self.mesh)
        r = random.Random(5)
        a, b = [r.random() for _ in range(18)], [r.random() for _ in range(80)]
        self.kiy = []
        for i in range(self.n):
            q = i * 17.0 / self.n
            j = int(q)
            f = _ease(q - j)
            self.kiy.append(((a[j] * (1 - f) + a[min(17, j + 1)] * f) - .5) * 38 + (b[i] - .5) * 7)
        self.yl = []
        for (x0, y0), (x1, y1) in zip(self.PT, self.PT[1:]):
            m = max(1, int(math.hypot(x1 - x0, y1 - y0)))
            self.yl += [(x0 + (x1 - x0) * i / float(m), y0 + (y1 - y0) * i / float(m)) for i in range(m)]
        self.yl.append(self.PT[-1])
        self.nok = self.rects(len(self.yl) // 6 + 1, (.8, .22, .2))
        self.car = self.rects(18, (.8, .16, .17))
        self.pus = Pic(self, "pusula")
        self.g.add(PushMatrix())
        self.rot = Rotate(angle=0, axis=(0, 0, 1), origin=(0, 0))
        self.g.add(self.rot)
        self.ib = Pic(self, "ibre")
        self.g.add(PopMatrix())
        self.isi = self.halo((255, 180, 80))
        self.mum = Pic(self, "mum")
        self.al = Pic(self, "alev", 4)
        self.tuy = Pic(self, "tuy")

    def draw(self, p, t):
        self.bg.at(0, 0)
        tx = self.tex("harita")
        fr, vs, k = -24 + (tx.width + 48) * p, [], self.k
        u0, v0, u1, v1 = tx.tex_coords[0], tx.tex_coords[1], tx.tex_coords[2], tx.tex_coords[5]
        for i in range(self.n):                              # soldan sağa, tırtıklı kenarla boyanır
            w = max(0.0, min(float(tx.width), fr + self.kiy[i])) if p < 1 else tx.width
            y0, y1 = i / float(self.n), (i + 1) / float(self.n)
            X0, X1 = self.x0 + 76 * k, self.x0 + (76 + w) * k
            Y0, Y1 = self.y1 - (56 + y0 * tx.height) * k, self.y1 - (56 + y1 * tx.height) * k
            uw = u0 + (u1 - u0) * w / tx.width
            a, b = v1 + (v0 - v1) * y0, v1 + (v0 - v1) * y1
            a, b = v0 + (v1 - v0) * (1 - y0), v0 + (v1 - v0) * (1 - y1)
            vs += [X0, Y0, u0, a, X1, Y0, uw, a, X1, Y1, uw, b, X0, Y1, u0, b]
        self.mesh.vertices = vs
        n = int(p * (len(self.yl) - 1))
        for i, q in enumerate(self.nok):
            j = i * 6
            q.at(self.yl[min(j, len(self.yl) - 1)][0] - 1, self.yl[min(j, len(self.yl) - 1)][1] - 1, 3, 3, 1 if j < n else 0)
        x, y = self.PT[-1]
        for i, q in enumerate(self.car):
            j = i // 2 - 4
            q.at(x + j - 1, y + (j if i % 2 else -j), 3, 2, 1 if p > .975 else 0)
        x, y = self.yl[n]
        cx = self.X(.905)
        self.pus.at(cx - 25, 99)
        q = self.yl[min(len(self.yl) - 1, n + 14)]
        self.rot.origin = (self.x0 + cx * self.k, self.y1 - 124 * self.k)
        self.rot.angle = -math.degrees(math.atan2(q[1] - y, q[0] - x)) + 9 * sin(t * 5)
        self.ib.at(cx - 16, 118)
        mx = self.X(.095)
        self.isi.mid(mx, 112, 150 + 8 * sin(t * 9) + 5 * sin(t * 15), a=.34)
        self.mum.at(mx - 19, 121)
        self.al.at(mx - 6, 105, f=(0, 1, 2, 1, 3, 1)[int(t * 9) % 6])
        j = 1.2 * sin(t * 13) if p < .995 else 0
        self.tuy.at(x + j - 1, y + j * .6 - 47)


# ---------------------------------------------------------------------- 5
class Denizalti(Sahne):
    id, name = "denizalti", "Denizaltı"
    #        resim, derinlik, hız, kaç kare, büyüklük
    BAL = (("sari", 70, 13, 5), ("mavi", 130, -10, 4), ("sari", 210, -15, 5), ("mavi", 290, 12, 5), ("kopek", 330, -20, 1), ("kopek", 460, 16, 1), ("ana", 420, 3, 3),
           ("ana", 560, -4, 4), ("ana", 660, 3, 3), ("fener", 640, -8, 1), ("fener", 760, 9, 2), ("fener", 850, -7, 1))

    def build(self):
        self.bg = Pic(self, "deniz")
        self.fish = []
        for ad, y, v, n in self.BAL:
            for i in range(n):
                ha = self.halo((150, 255, 220) if ad == "fener" else (200, 140, 255)) if ad in ("ana", "fener") else None
                self.fish.append((ad, [Pic(self, ad + "0"), Pic(self, ad + "1")], y + self.rnd.randint(-26, 26), v * (.8 + .4 * self.rnd.random()), self.rnd.random() * 500, ha))
        self.kon = []
        from ui.v1044_menu import Scene
        self.kon = Pic(self, Scene._cone_tex(), col=(1, .96, .7))
        self.kab = [(Pic(self, self.ring()), self.rnd.random(), self.rnd.random(), self.rnd.randint(3, 6)) for _ in range(22)]
        self.alt = [Pic(self, "alti0"), Pic(self, "alti1")]
        self.cik = [(Pic(self), self.rnd.random(), self.rnd.random()) for _ in range(14)]

    @staticmethod
    def ring():
        from ui.v1044_menu import _ring
        return _ring()

    def draw(self, p, t):
        cam = (900 - H) * _ease(p)
        self.bg.at(0, -cam)
        for ad, q, y, v, x, ha in self.fish:
            w, h = q[0].tex.width, q[0].tex.height
            X = (x + v * t) % (W + 80) - 40
            Y = y - cam + 3 * sin(t * 1.3 + x) + (6 * sin(t * 1.1 + x) if ad == "ana" else 0)
            on = -40 < Y < H + 40
            if ha:
                d = 1 if v > 0 else -1
                ha.mid(X + (d * (w / 2 - 3) if ad == "fener" else 0), Y - h * (.82 if ad == "fener" else .7), 34 if ad == "fener" else 46, a=(.55 + .15 * sin(t * 3 + x)) if on else 0)
            fl = (v > 0) == (ad in ("kopek", "fener"))       # bu resimler sola bakar, küçük balıklar sağa
            f = int(t * (3 if ad == "ana" else 5) + x) % 2
            for i in (0, 1):
                q[i].foot(X, Y, a=1 if on and f == i else 0, flip=fl and ad != "ana")
        x, y = 234, 112 + 3 * sin(t * 1.4)
        dk = _ease((p - .25) / .4)
        self.kon.at(x + 25, y - 15, 150, 62, .75 * dk)
        for q, a, b, r in self.kab:
            u = (t * (.16 + .1 * a) + b) % 1
            q.at(x - 30 - u * 34 + 6 * sin(t * 2 + a * 9), y - 6 - u * 90, r, r, .9 * (1 - u))
        for i, q in enumerate(self.alt):
            q.foot(x, y + 18, a=1 if int(t * 10) % 2 == i else 0)
        for q, a, b in self.cik:                             # dipteki sıcak bacaların dumanı
            u = (t * .3 + b) % 1
            Y = 848 - cam - u * 60
            q.at((120, 136, 154)[int(a * 3)] + 5 * sin(u * 8 + a * 6), Y, 2 + 3 * u, 2 + 3 * u, .5 * (1 - u) if Y < H else 0)
            q.c.rgb = (.55, .5, .62)


# ---------------------------------------------------------------------- 6
class Ev(Sahne):
    id, name, side, focus = "ev", "Ev yapımı", True, (338, .72)

    def build(self):
        self.bg = Pic(self, "arsa")
        self.tav = [Pic(self, "tavuk0"), Pic(self, "tavuk1")]
        self.gec = Pic(self, col=(.07, .07, .26))
        self.yil = [(Pic(self), self.rnd.randint(0, W), self.rnd.randint(2, 84), self.rnd.random() * 6) for _ in range(40)]
        self.ev = Pic(self, "ev", 29)
        self.hal = [self.halo((255, 200, 100)) for _ in range(2)]
        self.isk = Pic(self, "isik")
        self.tas = Pic(self, "tas")
        self.toz = [self.halo((226, 206, 180)) for _ in range(5)]
        from ui.v1044_menu import _puf
        self.dum = [(Pic(self, _puf()), i / 6.0) for i in range(6)]
        self.adam = Adam(self, "right")

    def draw(self, p, t):
        self.bg.at(0, 0)
        n = _ease((p - .55) / .4)
        for i, q in enumerate(self.tav):
            q.foot(214 + 14 * sin(t * .4), 200, a=1 if int(t * 4) % 2 == i else 0, flip=cos(t * .4) < 0)
        self.gec.at(0, 0, W, H, .52 * n)
        for q, x, y, f in self.yil:
            q.at(x, y, 1, 1, n * (.5 + .5 * sin(t * 2 + f)))
        ex, ey = 338 - 74, 186 - 126
        k = p * 28
        self.ev.at(ex, ey, 148, 132, f=int(k + 1e-6))
        u = k % 1                                            # sıradaki taş yerine iner
        r = random.Random(int(k))
        if p < .985 and k >= .2:
            tx = ex + 30 + r.random() * 88
            ty = ey + (126 - 54 * min(1, p / .48) if p < .5 else 62 if p < .7 else 96 if p < .8 else 40)
            self.tas.at(tx, ty - 60 * (1 - u) ** 2 - 6, a=1 if p < .5 else 0)
        for i, q in enumerate(self.toz):
            v = (t * 1.4 + i * .2) % 1
            q.mid(ex + 20 + i * 27 + 5 * sin(i * 9), 184 - v * 8, 10 + 16 * v, a=.4 * (1 - v) if p < .97 else 0)
        L = _ease((p - .95) / .05)
        self.isk.at(ex, ey, a=L)
        for i, q in enumerate(self.hal):
            q.mid(ex + (43, 105)[i], ey + 97, 62 + 3 * sin(t * 6 + i), a=.45 * L)
        for q, o in self.dum:
            v = (t * .22 + o) % 1
            q.mid(ex + 105 + v * 16 + 3 * sin(t + o * 9), ey + 24 - v * 46, 7 + 12 * v, a=.75 * (1 - v) * L)
        w = p < .985
        self.adam.foot(ex + 6 + (3 * sin(t * 2) if w else 0), 197, t if w else None, fps=4)


# ---------------------------------------------------------------------- 7
class Mevsim(Sahne):
    id, name = "mevsim", "Dört mevsim"

    def build(self):
        self.m = [Pic(self, "m%d" % i) for i in range(4)]
        self.p = [[(Pic(self, "p%d" % i), [self.rnd.random() for _ in range(4)]) for _ in range((34, 7, 40, 80)[i])] for i in range(4)]
        from ui.v1044_menu import _puf
        self.dum = [(Pic(self, _puf()), i / 5.0) for i in range(5)]

    def draw(self, p, t):
        q = p * 3.6 - .3                                     # her mevsim biraz durur, sonra öbürüne geçer
        s = max(0, min(3, int(q)))
        f = _ease((q - s - .55) / .45) if q > 0 and s < 3 else 0
        al = [0, 0, 0, 0]
        for i in range(4):
            self.m[i].at(0, 0, a=1 if i == s else f if i == s + 1 else 0)
            al[i] = 1 - f if i == s else f if i == s + 1 else 0
        for i, ps in enumerate(self.p):
            for r, (a, b, c, d) in ps:
                if al[i] <= 0:
                    r.at(0, 0, a=0)
                elif i == 1:                                 # kelebek
                    x, y = 60 + a * 340 + 26 * sin(t * (.5 + b) + c * 6), 128 + b * 50 + 12 * sin(t * (1 + a) + d * 6)
                    w = 7 if int(t * 8 + c * 5) % 2 else 3
                    r.at(x + (7 - w) / 2.0, y, w, 7, al[i])
                else:
                    v = ((16, 0, 22, 26)[i]) * (.7 + .6 * c)
                    y = (b * 240 + v * t) % 240 - 12
                    x = (a * (W + 40) + (12, 0, 22, 8)[i] * t * (.6 + d) + 9 * sin(t * 1.3 + d * 6)) % (W + 40) - 20
                    z = (5, 7, 6, 2 + int(c * 3))[i]
                    r.at(x, y, z, z, al[i] * (.7 + .3 * d))
        k = max(al[2], al[3], .5 * al[0])
        for r, o in self.dum:
            v = (t * .2 + o) % 1
            r.mid(375 + v * 18 + 3 * sin(t + o * 9), 84 - v * 44, 6 + 11 * v, a=.7 * (1 - v) * k)


# ---------------------------------------------------------------------- 8
class Kervan(Sahne):
    id, name = "kervan", "Kervan"

    def build(self):
        self.bg = Pic(self, "col")
        self.hal = self.halo((255, 220, 130))
        self.gun = [self.halo((255, 240, 176)) for _ in range(3)]
        self.akb = [Pic(self, "akbaba0"), Pic(self, "akbaba1")]
        self.kiz = Pic(self, col=(.86, .3, .22))
        self.gec = Pic(self, col=(.1, .08, .3))
        self.yil = [(Pic(self), self.rnd.randint(0, W), self.rnd.randint(2, 96), self.rnd.random() * 6) for _ in range(46)]
        self.isk = Pic(self, "isik")
        self.ph = [self.halo((255, 190, 90)) for _ in range(3)]
        self.iz = self.rects(44, (.62, .42, .28))
        self.dev = [[Pic(self, "deve0"), Pic(self, "deve1")] for _ in range(3)]
        self.adam = Adam(self, "right")
        self.kum = [(Pic(self, col=(1, .9, .66)), [self.rnd.random() for _ in range(3)]) for _ in range(26)]

    def draw(self, p, t):
        self.bg.at(0, 0)
        n = _ease((p - .5) / .5)
        sx, sy = self.X(.62) + 30 * p, 34 + 96 * p
        self.hal.mid(sx, sy, 110, a=.5 * (1 - n))
        for i, q in enumerate(self.gun):
            q.mid(sx, sy, 32 - 5 * i, a=1 - n * n)
        for i, q in enumerate(self.akb):
            q.foot(self.X(.4) + 60 * cos(t * .5), 64 + 14 * sin(t * .5), a=1 if int(t * 3) % 2 == i else 0, flip=sin(t * .5) > 0)
        self.kiz.at(0, 0, W, H, .26 * sin(pi * _ease((p - .3) / .7)))
        self.gec.at(0, 0, W, H, .55 * n)
        for q, x, y, f in self.yil:
            q.at(x, y, 1, 1, n * (.5 + .5 * sin(t * 2 + f)))
        self.isk.at(339, 123, a=n)
        for i, q in enumerate(self.ph):
            q.mid((352, 388, 424)[i], 162, 56 + 3 * sin(t * 5 + i), a=.42 * n)
        x = self.X(.08) + (min(self.X(.93), 392) - self.X(.08)) * p
        w = t if p < .995 else None
        y = lambda v: 163 + 2 * sin(v / 40.0)
        for i, q in enumerate(self.iz):                      # ayak izleri
            v = i * 9 + (i % 2) * 3
            q.at(v, y(v) + 2 + (i % 2) * 3, 3, 1, .55 if v < x - 116 or (v < x - 20 and v < x) else 0)
        for i, d in enumerate(self.dev):
            v = x - 30 - i * 36
            for j, q in enumerate(d):
                q.foot(v, y(v) + 4 + (.8 * sin(t * 7 + i) if w else 0), a=1 if (int(t * 5 + i) % 2 if w else 0) == j else 0)
        self.adam.foot(x, y(x) + 4, w)
        for q, (a, b, c) in self.kum:
            q.at((a * W + (34 + 40 * c) * t) % W, 150 + b * 64 + 3 * sin(t * 2 + a * 9), 2 + 3 * c, 1, .5)


# ---------------------------------------------------------------------- 9
class Demirci(Sahne):
    id, name, side, focus = "demirci", "Demirci ocağı", True, (344, .74)

    def build(self):
        self.bg = Pic(self, "ocak")
        self.koz = self.halo((255, 150, 50))
        self.alv = [(Pic(self, col=c), i) for i, c in enumerate(((1, .82, .4), (1, .6, .22), (.92, .36, .16)) * 7)]
        self.isi = self.halo((255, 190, 90))
        self.kil = Pic(self, "kilic", 12)
        self.kiv = [(Pic(self, col=c), [self.rnd.random() for _ in range(3)]) for c in ((1, .95, .66), (1, .78, .3), (1, .55, .2)) * 9]
        self.g.add(PushMatrix())
        self.rot = Rotate(angle=0, axis=(0, 0, 1), origin=(0, 0))
        self.g.add(self.rot)
        self.cek = Pic(self, "cekic")
        self.g.add(PopMatrix())
        self.par = self.rects(2)
        self.vur = self.halo((255, 240, 180))

    def draw(self, p, t):
        self.bg.at(0, 0)
        self.koz.mid(418, 142, 150 + 8 * sin(t * 6) + 5 * sin(t * 11), a=.4)
        for q, i in self.alv:
            u = (t * (.9 + .1 * (i % 4)) + i * .29) % 1
            s = 7 * (1 - u) + 1
            q.at(396 + (i * 17 % 44) - s / 2 + 3 * sin(t * 4 + i), 164 - u * 46 - s, s, s, .9 * (1 - u))
        hot = max(0, 1 - max(0, p - .45) / .3)
        x0, y0 = 258, 105
        self.isi.mid(x0 + 34 + 30 + 33 * min(1, p / .55), y0 + 13, 150, 74, a=.55 * hot)
        self.kil.at(x0, y0, 128, 26, f=int(round(p * 11)))
        wk = p < .93
        u = (t * 1.15) % 1                                   # vuruş: kalk, bekle, in
        a = -34 * (_ease(u / .55) if u < .62 else 1 - _ease((u - .62) / .14) if u < .76 else 0)
        if not wk:
            a = -34
        hx = x0 + 52 + 40 * min(1, p / .55) * (.5 + .5 * sin(int(t * 1.15) * 2.1))
        self.rot.origin = (self.x0 + (hx + 80) * self.k, self.y1 - (y0 - 6) * self.k)
        self.rot.angle = a
        self.cek.at(hx - 13, y0 - 33)
        v = (u - .76) / .24 if u >= .76 else -1
        self.vur.mid(hx, y0 + 5, 40, a=.8 * (1 - v) ** 2 if wk and v >= 0 else 0)
        for q, (b, c, d) in self.kiv:
            v2 = ((u - .76) % 1) / (.5 + .3 * d)
            if not wk or v2 > 1:
                q.at(0, 0, 1, 1, 0)
                continue
            q.at(hx + (b - .5) * 110 * v2, y0 + 6 - 46 * c * v2 + 70 * v2 * v2, 2, 2, 1 - v2)
        g = (p - .93) / .07
        x = x0 + 40 + 84 * (t * .7 % 1)
        on = sin(pi * (t * .7 % 1)) if g > 0 else 0
        self.par[0].at(x - 5, y0 + 9, 11, 1, on)
        self.par[1].at(x, y0 + 4, 1, 11, on)


# ---------------------------------------------------------------------- 10
class Yumurta(Sahne):
    id, name, side, focus = "yumurta", "Ejderha yumurtası", True, (334, .72)

    def build(self):
        self.bg = Pic(self, "magara")
        self.lav = [self.halo((255, 150, 60)) for _ in range(3)]
        self.kiv = [(Pic(self, col=(1, .72, .3)), [self.rnd.random() for _ in range(4)]) for _ in range(30)]
        self.hal = self.halo((255, 190, 110))
        self.yav = Pic(self, "yavru", 3)
        self.alt = Pic(self, "alt")
        self.g.add(PushMatrix())
        self.rot = Rotate(angle=0, axis=(0, 0, 1), origin=(0, 0))
        self.g.add(self.rot)
        self.yum = Pic(self, "yumurta", 10)
        self.ust = Pic(self, "ust")
        self.g.add(PopMatrix())
        self.yuv = Pic(self, "yuva")
        self.par = [(Pic(self), Pic(self), self.rnd.randint(268, 402), self.rnd.randint(172, 194), self.rnd.random() * 6) for _ in range(12)]

    def draw(self, p, t):
        self.bg.at(0, 0)
        for i, q in enumerate(self.lav):
            q.mid((70, 160, 452)[i], 204, 120 + 8 * sin(t * 2 + i * 2), 50, a=.4)
        for q, (a, b, c, d) in self.kiv:
            u = (t * (.12 + .1 * c) + b) % 1
            q.at(a * W + 8 * sin(t + d * 6), 206 - u * 190, 2 if d > .5 else 1, 2 if d > .5 else 1, (1 - u) * .9)
        cx, by = 334, 186
        h = _ease((p - .93) / .06)                           # kabuk açılır
        self.hal.mid(cx, 132, 130 + 40 * p + 6 * sin(t * 4), a=.16 + .4 * p)
        sh = 0 if h > 0 else (.8 + 5 * p) * sin(t * 16) * max(0, sin(t * 2.2)) ** 3
        self.rot.origin = (self.x0 + cx * self.k, self.y1 - (by - 6) * self.k)
        self.rot.angle = sh if h <= 0 else -24 * h
        self.yum.at(cx - 42, by - 100, a=1 if h <= 0 else 0, f=min(9, int(p / .93 * 9.99)))
        self.ust.at(cx - 42 + 30 * h, by - 100 - 34 * h, a=1 - _ease((p - .975) / .025) if h > 0 else 0)
        bob = 1.5 * abs(sin(t * 5))
        f = 1 if t % 2.4 < .14 else 2 if t % 3.1 > 2.3 else 0
        self.yav.at(cx - 44, by - 62 - 34 * h - bob * h, a=1 if h > 0 else 0, f=f)
        self.alt.at(cx - 42, by - 100, a=1 if h > 0 else 0)
        self.yuv.at(cx - 60, by - 16)
        for a, b, x, y, f in self.par:
            on = 1 if sin(t * 2 + f) > .9 else 0
            a.at(x - 2, y, 5, 1, on)
            b.at(x, y - 2, 1, 5, on)


LIST = (Yol, Agac, Inis, Harita, Denizalti, Ev, Mevsim, Kervan, Demirci, Yumurta)
BY = {c.id: c for c in LIST}


def current(settings):
    v = os.environ.get("WF_LOAD") or (settings or {}).get(KEY, "yol")
    if v == RANDOM:
        _PICK[0] = random.choice([k for k in BY if k != _PICK[0]])
        return _PICK[0]
    return v if v in BY else "yol"


def picker(panel, add):
    from ui.v1044_pick import grid
    pic = lambda k: os.path.join(DIR, k, "kucuk.png")
    cur = panel.app.settings.get(KEY, "yol")
    ops = [(c.id, c.name, [pic(c.id)]) for c in LIST if os.path.exists(pic(c.id))]
    panel.load_tiles = grid(panel, add, "Yükleme ekranı", "gear2", "yükleme ekranı bekleme sahne", ops + [(RANDOM, "Her seferinde değişsin", [pic(k) for k in ("yol", "agac", "denizalti", "yumurta")])],
                            cur if cur in BY or cur == RANDOM else "yol", KEY)
