"""1.0.0.4.4 giriş ekranının hareketli panoramaları (kullanıcı 31 Aralık 2026). Sahneler assets/menu/<ad>/ altında:
katmanlar ayrı hızda sola kayar ve eksiz döner, hareketliler (canlılar, su, ateş, kar, duman) kodla oynar. Aynı anda yalnız
bir sahne bellektedir."""
import json
import math
import os
import random

from kivy.graphics import Color, InstructionGroup, Rectangle

DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "menu")
ORDER = ("gol", "kamp", "maden", "kiyi", "kar", "col", "volkan", "deniz", "koy", "mantar")
NAMES = {"gol": "Gün doğumunda göl", "kamp": "Gece kampı", "maden": "Yüzey ve yer altı", "kiyi": "Deniz ve tapınak", "kar": "Karlı dağlar",
         "col": "Çöl ve vaha", "volkan": "Yanardağ", "deniz": "Deniz altı", "koy": "Sonbahar köyü", "mantar": "Mantar ormanı"}
RANDOM = "random"                      # Her açılışta değişsin (varsayılan)
_PICK = [None]                         # bu açılışta seçilen
_TEX = {}


def available():
    return [k for k in ORDER if os.path.exists(os.path.join(DIR, k, "sahne.json"))]


def current(settings):
    """Gösterilecek sahnenin adı; hiç sahne yoksa None."""
    have = available()
    if not have:
        return None
    v = os.environ.get("WF_MENU") or (settings or {}).get("menu_scene", RANDOM)
    if v in have:
        return v
    if _PICK[0] not in have:
        last = (settings or {}).get("menu_last")
        _PICK[0] = random.choice([k for k in have if k != last] or have)
    return _PICK[0]


def _hal(n=64, st=6):
    t = _TEX.get("hal")
    if t is None:
        from kivy.graphics.texture import Texture
        bay = (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5)
        b, c = bytearray(), (n - 1) / 2.0
        for y in range(n):
            for x in range(n):
                v = max(0.0, 1 - math.hypot(x - c, y - c) / c) * st
                v = min(st, int(v + (bay[(y % 4) * 4 + x % 4] + .5) / 16.0)) / float(st)
                b += bytes((255, 255, 255, int(255 * v)))
        t = Texture.create(size=(n, n), colorfmt="rgba")
        t.blit_buffer(bytes(b), colorfmt="rgba", bufferfmt="ubyte")
        t.min_filter = t.mag_filter = "nearest"
        _TEX["hal"] = t
    return t


def _ring():
    t = _TEX.get("ring")
    if t is None:
        from kivy.graphics.texture import Texture
        rows = (".ooo.", "ow..o", "o...o", "o...o", ".ooo.")
        b = b"".join(bytes((255, 255, 255, {"o": 200, "w": 255, ".": 40 if 0 < x < 4 and 0 < y < 4 else 0}[c])) for y, r in enumerate(rows[::-1]) for x, c in enumerate(r))
        t = Texture.create(size=(5, 5), colorfmt="rgba")
        t.blit_buffer(b, colorfmt="rgba", bufferfmt="ubyte")
        t.min_filter = t.mag_filter = "nearest"
        _TEX["ring"] = t
    return t


def _puf():
    """Duman öbeği: tırtıklı yuvarlak."""
    t = _TEX.get("puf")
    if t is None:
        from kivy.graphics.texture import Texture
        rows = ("...www....", ".wwwwwww..", ".wwwwwwwww", "wwwwwwwwww", "wwwwwwwwww", "wwwwwwwwgg", "wwwwwwwggg", ".wwwwwggg.", "..wwgggg..", "....gg....")
        b = b"".join(bytes({"w": (255, 255, 255, 255), "g": (205, 205, 214, 255), ".": (255, 255, 255, 0)}[c]) for r in rows[::-1] for c in r)
        t = Texture.create(size=(10, 10), colorfmt="rgba")
        t.blit_buffer(b, colorfmt="rgba", bufferfmt="ubyte")
        t.min_filter = t.mag_filter = "nearest"
        _TEX["puf"] = t
    return t


class Scene(object):
    """Bir sahne: kur, sonra her karede at(t, x, y, w, h)."""

    def __init__(self, sid):
        from kivy.core.image import Image
        d = os.path.join(DIR, sid)
        with open(os.path.join(d, "sahne.json"), encoding="utf-8") as f:
            self.d = json.load(f)
        self.id, self.W, self.H = sid, self.d["w"], self.d["h"]
        self.tex, self.g = {}, InstructionGroup()
        for fn in os.listdir(d):
            if fn.endswith(".png") and fn != "kucuk.png":
                t = Image(os.path.join(d, fn), mipmap=False).texture
                t.mag_filter = "nearest"
                t.min_filter = "nearest"
                self.tex[fn[:-4]] = t
        self.lay, self.act, self.ref = [], [], {}
        by = {}
        for a in self.d["anim"]:
            by.setdefault(a.get("z", a.get("L", 99)), []).append(a)
        for a in by.get(-1, []):
            self._anim(a)
        for i, l in enumerate(self.d["layers"]):
            c = Color(1, 1, 1, 1)
            r = [Rectangle(texture=self.tex[l["f"]]) for _ in (0, 1)]
            for q in [c] + r:
                self.g.add(q)
            self.lay.append((l, c, r))
            for a in by.get(i, []):
                self._anim(a)
        for a in by.get(99, []):
            self._anim(a)

    def _anim(self, a):
        """Parçacıkların sabit rastgele değerleri ve çizim komutları bir kez kurulur."""
        rnd = random.Random(a.get("seed", 1) * 977 + len(self.act))
        k, items = a["t"], []
        tex = {"halo": _hal(), "float": _ring() if a.get("ring") else _puf() if a.get("grow") else None}.get(k)
        n = a.get("n", 1)
        for i in range(n if k in ("spark", "fall", "float", "arc") else 5 if k == "meteor" else 1):
            c = a["c"][i % len(a["c"])] if k in ("spark", "fall", "float", "arc") else a.get("c", (255, 255, 255)) if k != "sprite" else [255 * v for v in a.get("tint", (1, 1, 1))]
            col = Color(c[0] / 255.0, c[1] / 255.0, c[2] / 255.0, 0)
            if k == "sprite":
                r = Rectangle(texture=self.tex[a["n"] + "0"])
            elif k == "cone":
                r = Rectangle(texture=self._cone_tex())
            else:
                r = Rectangle(texture=tex) if tex is not None else Rectangle()
            self.g.add(col)
            self.g.add(r)
            items.append((col, r, [rnd.random() for _ in range(6)], a["s"][i % len(a["s"])] if "s" in a else None))
        self.act.append((a, items, getattr(self, "_" + k)))

    @staticmethod
    def _cone_tex():
        t = _TEX.get("cone")
        if t is None:
            from kivy.graphics.texture import Texture
            b = bytearray()
            for y in range(32):
                for x in range(64):
                    w = 2 + x * .22
                    v = max(0.0, 1 - x / 64.0) if abs(y - 15.5) < w else 0
                    v = min(6, int(v * 6 + ((x * 3 + y * 5) % 8) / 8.0)) / 6.0
                    b += bytes((255, 255, 255, int(255 * v)))
            t = Texture.create(size=(64, 32), colorfmt="rgba")
            t.blit_buffer(bytes(b), colorfmt="rgba", bufferfmt="ubyte")
            t.min_filter = t.mag_filter = "nearest"
            _TEX["cone"] = t
        return t

    # ------------------------------------------------------------ yerleştirme
    def at(self, t, x, y, w, h):
        self.t, self.k = t, h / float(self.H)
        self.x, self.y, self.w = x, y, w
        self.sw = w / self.k                                        # ekranın sanat pikseli olarak eni
        k, Wp = self.k, self.W * self.k
        self.off = []
        for l, c, r in self.lay:
            o = (l["v"] * t) % self.W
            self.off.append(o)
            a = 1.0
            if "pulse" in l:
                lo, hi, per = l["pulse"]
                a = lo + (hi - lo) * (.5 + .5 * math.sin(t * 2 * math.pi / per))
            if "frame" in l:
                f, n, fps = l["frame"]
                a = a if int(t * fps) % n == f else 0
            dy = l["bob"][0] * math.sin(t * 2 * math.pi / l["bob"][1]) if "bob" in l else 0
            if c.a != a:
                c.a = a
            y0, y1 = round(y + (l["y"] + dy) * k), round(y + (l["y"] + l["h"] + dy) * k)
            for i, q in enumerate(r):
                x0, x1 = round(x - o * k + i * Wp), round(x - o * k + (i + 1) * Wp)
                if x1 < x or x0 > x + w or a <= 0:
                    x0 = x1 = -9999
                q.pos, q.size = (x0, y0), (x1 - x0, y1 - y0)
        for a, items, fn in self.act:
            fn(a, items, t)

    def _put(self, it, sx, sy, w, h, al, L):
        """sx, sy: katmandaki sol ve üstten taban satırı (sanat pikseli). Ekranda değilse gizlenir."""
        col, r = it[0], it[1]
        o = self.off[L] if L is not None else 0
        X = (sx - o) % self.W if L is not None else sx
        if X > self.W - w - 4 and L is not None:
            X -= self.W
        if X > self.sw or X + w < 0 or al <= 0.01:
            if col.a:
                col.a = 0
                r.pos = (-9999, -9999)
            return
        k = self.k
        col.a = al
        r.pos = (round(self.x + X * k), round(self.y + (self.H - sy) * k))
        r.size = (max(1, round(w * k)), max(1, round(h * k)))

    # ------------------------------------------------------------ hareketliler
    def _sprite(self, a, items, t):
        it, ph = items[0], a.get("ph", 0)
        vx, x, fl = a.get("vx", 0), a["x"], a.get("flip", 0)
        if "run" in a:                                             # iki yer arasında gidip gelir
            x0, x1 = a["run"]
            d, L = float(x1 - x0), 2.0 * (x1 - x0)
            s = ((a["x"] - x0 if vx >= 0 else L - (a["x"] - x0)) + abs(vx) * t) % L
            fw = s < d
            x = x0 + (s if fw else L - s)
            if a.get("turn", 1):
                fl = fl ^ (0 if fw == (vx >= 0) else 1)
        else:
            x += vx * t
        y = a["y"]
        if "ground" in a:
            g = a["ground"]
            q = (x % self.W) / float(self.W) * len(g)
            i = int(q)
            y = g[i % len(g)] * (1 - q + i) + g[(i + 1) % len(g)] * (q - i)
        if "bob" in a:
            y += a["bob"][0] * math.sin((t / a["bob"][1] + ph) * 2 * math.pi)
        n = a["c"]
        tex = self.tex["%s%d" % (a["n"], int((t * a.get("fps", 0) + ph * n)) % n)]
        r = it[1]
        if r.texture is not tex:
            r.texture = tex
        r.tex_coords = (1, 1, 0, 1, 0, 0, 1, 0) if fl else (0, 1, 1, 1, 1, 0, 0, 0)
        if "id" in a:
            self.ref[a["id"]] = (x, y, a["w"], a["h"])
        self._put(it, x - a["w"] / 2.0, y, a["w"], a["h"], a.get("al", 1), a["L"])

    def _halo(self, a, items, t):
        r = a["r"] * (1 + .05 * math.sin(t * 2 * math.pi / a["per"] * 1.7))
        al = a["al"] * (.78 + .22 * math.sin(t * 2 * math.pi / a["per"] + a["x"]))
        h = r * 2 * a.get("sy", 1)
        self._put(items[0], a["x"] - r, a["y"] + h / 2.0, r * 2, h, al, a["L"])

    def _spark(self, a, items, t):
        """Yanıp sönen noktalar: yıldız, su parıltısı, ateş böceği."""
        x0, y0, x1, y1 = a["box"]
        for it in items:
            q, s = it[2], it[3]
            u = t / (a["life"] * (.7 + .6 * q[2])) + q[3]
            n, f = int(u), u % 1.0
            rx, ry = (q[0] + n * .618) % 1.0, (q[1] + n * .381) % 1.0
            d = a.get("drift", 0)
            self._put(it, x0 + rx * (x1 - x0) + d * math.sin(t * .7 + q[4] * 6), y0 + ry * (y1 - y0) + d * .5 * math.cos(t * .9 + q[5] * 6), s[0], s[1],
                      a["al"] * math.sin(math.pi * f) ** 1.5, a["L"])

    def _float(self, a, items, t):
        """Yükselen ya da süzülen parçacık: duman, kıvılcım, kabarcık, spor."""
        x0, y0, x1, y1 = a["box"]
        for it in items:
            q, s = it[2], it[3]
            life = a["life"] * (.75 + .5 * q[2])
            u = t / life + q[3]
            n, f = int(u), u % 1.0
            rx, ry = (q[0] + n * .618) % 1.0, (q[1] + n * .381) % 1.0
            g = 1 + (a.get("grow", 1) - 1) * f
            x = x0 + rx * (x1 - x0) + a["v"][0] * life * f + a["wob"] * math.sin(f * 7 + q[4] * 6) + a.get("vx", 0) * (t - life * f)
            y = y0 + ry * (y1 - y0) + a["v"][1] * life * f
            al = a["al"] * min(1.0, f * 5) * (1 - f) ** .8
            self._put(it, x - s[0] * g / 2, y, s[0] * g, s[1] * g, al, a["L"])

    def _arc(self, a, items, t):
        """Kraterden fırlayan lav taşları."""
        for it in items:
            q, s = it[2], it[3]
            life = a["life"] * (.6 + .6 * q[2])
            u = t / (life * 1.8) + q[3]
            f = (u % 1.0) * 1.8
            if f > 1:
                self._put(it, 0, 0, 1, 1, 0, a["L"])
                continue
            r = (q[0] + int(u) * .618) % 1.0
            T = f * life
            self._put(it, a["x"] + (r - .5) * 2 * a["v"][0] * T, a["y"] - a["v"][1] * (.6 + .5 * q[1]) * T + a["g"] * T * T / 2 * 1.3, s[0], s[1], min(1, (1 - f) * 3), a["L"])

    def _fall(self, a, items, t):
        """Bütün ekranda yağan: kar, yaprak, kum, kül."""
        y0, y1 = a.get("y", (0, self.H))
        w, h = self.sw + 24, float(y1 - y0) + 10
        for it in items:
            q, s = it[2], it[3]
            sp = .6 + .8 * q[2]
            x = (q[0] * w + a["v"][0] * sp * t + a["wob"] * math.sin(t * (.8 + q[4]) + q[5] * 6)) % w - 12
            y = y0 + (q[1] * h + a["v"][1] * sp * t) % h
            self._put(it, x, y, s[0], s[1], a["al"] * (.55 + .45 * q[3]), None)

    def _meteor(self, a, items, t):
        u = t / a["every"]
        f = (u % 1.0) * a["every"] / a["dur"]
        r = (int(u) * .618) % 1.0
        x0, y0, x1, y1 = a["box"]
        for i, it in enumerate(items):
            b = i * a["len"] / 5.0 / 10.0
            self._put(it, x0 + r * (x1 - x0) + a["v"][0] * (f * a["dur"] - b * .3), y0 + r * (y1 - y0) + a["v"][1] * (f * a["dur"] - b * .3), 3, 1,
                      0 if f > 1 else math.sin(math.pi * min(1, f)) * (1 - i * .19), None)

    def _cone(self, a, items, t):
        q = self.ref.get(a["follow"])
        if q is None:
            return self._put(items[0], 0, 0, 1, 1, 0, a["L"])
        x, y, w, h = q
        ln = a["len"]
        self._put(items[0], x + w * .46, y - h * .30 + 16, ln, 32, a["al"] * (.9 + .1 * math.sin(t * 2)), a["L"])


# ====================================================================== menü arka planı
_NOW = [None, None]                    # (sahne, o an çizen arka plan)


def frame(bg):
    """MenuBackground'un karesi. Sahne yoksa False döner, eski arka plan çizilir."""
    import time
    from kivy.app import App
    st = getattr(App.get_running_app(), "settings", None)
    sid = current(st)
    if sid is None:
        return False
    s = _NOW[0]
    if s is None or s.id != sid:
        if s is not None and _NOW[1] is not None:
            _NOW[1].canvas.clear()
        try:
            s = _NOW[0] = Scene(sid)
            if st.get("menu_scene", RANDOM) == RANDOM and st.get("menu_last") != sid:
                App.get_running_app().set_setting("menu_last", sid)          # sonraki açılışta başkası gelsin
        except Exception:
            from game.guard import oops
            oops("giriş arka planı")
            return False
        _NOW[1] = None
    if _NOW[1] is not bg:                                          # aynı sahne bütün menü ekranlarında kaldığı yerden sürer
        if _NOW[1] is not None:
            _NOW[1].canvas.clear()
        bg.canvas.clear()
        bg.canvas.add(s.g)
        with bg.canvas:
            Color(0.02, 0.04, 0.03, bg.shade * .6)
            bg._sh44 = Rectangle()
        _NOW[1] = bg
    s.at(float(os.environ.get("WF_MENU_T", 0)) or time.monotonic() % 86400.0, bg.x, bg.y, bg.width, bg.height)
    bg._sh44.pos, bg._sh44.size = bg.pos, bg.size
    return True


def release():
    """Oyuna girince sahnenin dokuları bellekten çıkar."""
    if _NOW[1] is not None:
        _NOW[1].canvas.clear()
    _NOW[0] = _NOW[1] = None


# ====================================================================== Ayarlar > Tema ve Doku
def picker(panel, add):
    """Küçük resimli seçim: Her açılışta değişsin + on sahne."""
    from kivy.metrics import dp, sp
    from kivy.uix.behaviors import ButtonBehavior
    from kivy.uix.gridlayout import GridLayout
    from kivy.uix.label import Label
    from kivy.uix.widget import Widget
    from ui.pause import Icon
    from ui.sprites import ui_path
    from ui.theme import setting_row
    have = available()
    if not have:
        return
    app = panel.app

    class Tile(ButtonBehavior, Widget):
        def __init__(self, sid, name):
            super().__init__(size_hint_y=None, height=dp(96))
            from kivy.graphics import BorderImage
            self.sid = sid
            with self.canvas.before:
                self._c = Color(1, 1, 1, 1)
                self._f = BorderImage(source=ui_path("ui_slot"), border=(8, 8, 8, 8))
            self.pics = []
            with self.canvas:
                Color(1, 1, 1, 1)
                for k in ([sid] if sid != RANDOM else [q for q in ("gol", "kamp", "deniz", "koy") if q in have]):
                    from kivy.core.image import Image as Im
                    t = Im(os.path.join(DIR, k, "kucuk.png")).texture
                    t.mag_filter, t.min_filter = "nearest", "linear"
                    self.pics.append(Rectangle(texture=t))
            self.lbl = Label(text=name, bold=True, halign="center", valign="middle", shorten=True, shorten_from="right")
            self.ok = Icon("check")
            self.add_widget(self.lbl)
            self.add_widget(self.ok)
            self.bind(pos=self._lay, size=self._lay)

        def _lay(self, *a):
            p, th = dp(5), dp(24)
            x, y, w, h = self.x + p, self.y + th, self.width - 2 * p, self.height - th - p
            self._f.pos, self._f.size, self._f.display_border = self.pos, self.size, [dp(6)] * 4
            if len(self.pics) == 1:
                self.pics[0].pos, self.pics[0].size = (x, y), (w, h)
            for i, r in enumerate(self.pics if len(self.pics) > 1 else ()):
                r.pos, r.size = (x + (i % 2) * w / 2, y + (1 - i // 2) * h / 2), (w / 2, h / 2)
            self.lbl.pos, self.lbl.size = (self.x + p, self.y), (w, th)
            self.lbl.text_size = self.lbl.size
            self.lbl.font_size = sp(12.5)
            self.ok.size = (dp(24), dp(24))
            self.ok.pos = (self.x + self.width - dp(30), self.y + self.height - dp(30))

        def mark(self, on):
            self._f.source = ui_path("ui_slot_sel" if on else "ui_slot")
            self.ok.opacity = 1 if on else 0

    cur = app.settings.get("menu_scene", RANDOM)
    cur = cur if cur in have else RANDOM
    tiles = {}

    def pick(sid):
        app.set_setting("menu_scene", sid)
        for k, w in tiles.items():
            w.mark(k == sid)
    cols, opts = 3, [(RANDOM, "Her açılışta değişsin")] + [(k, NAMES[k]) for k in have]
    n = (len(opts) + cols - 1) // cols
    gl = GridLayout(cols=cols, spacing=dp(6), size_hint_y=None, height=dp(96) * n + dp(6) * (n - 1))
    for sid, name in opts:
        t = tiles[sid] = Tile(sid, name)
        t.bind(on_release=lambda b: pick(b.sid))
        t.mark(sid == cur)
        gl.add_widget(t)
    head = setting_row("Giriş arka planı", Widget(size_hint_x=0.02), "palette", height=34)
    gl.search_text = head.search_text = "giriş arka planı panorama menü ana ekran " + " ".join(q for _s, q in opts).lower()
    add(head)
    add(gl)
    panel.menu_tiles = tiles
