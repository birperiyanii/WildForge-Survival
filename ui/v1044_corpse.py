"""1.0.0.4.4 cesedin çizimi: oyuncunun kendi görünüşüyle sırtüstü, gözleri kapalı yatar; çantası yanında (kansız)."""
import math
from kivy.clock import Clock
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from game.items import ITEMS
from game.v1044.corpse44 import items_of, left, mine, order, rows, stage
from game.game_state import HOTBAR
from .hud import SlotView
from .panels import GOLD_TXT
from .v1043_inv import DesignPanel
from .v1043_look import _rows, _back, layer

_C = {}


def body_tex(sprites, look):
    """Karakterin önden görünüşü tek dokuda birleşir, gözleri kapanır ve yana yatırılır (24x16)."""
    k = (id(sprites.tex), repr(sorted((a, repr(b)) for a, b in look.items())))
    t = _C.get(k)
    if t is not None:
        return t
    from game.character import player_layers
    from game.transport import SKIN_TONES, HAIR_COLORS, EYE_COLORS, CLOTH_COLORS
    parts = []
    for name, c in player_layers(look, "down", 0, (SKIN_TONES, HAIR_COLORS, EYE_COLORS, CLOTH_COLORS)):
        x = sprites.tex.get(name)
        if x is not None:
            parts.append((layer(name, x, look, "down"), c, "eye" in name))
    if not parts:
        return None
    K = max(1, max(int(x.width) // 16 for x, _c, _e in parts))
    W, H = 16 * K, 24 * K
    out = bytearray(W * H * 4)
    for x, c, eye in parts:
        w, h = int(x.width), int(x.height)
        px = _rows(x)
        r, g, b = (c[0], c[1], c[2]) if c else (255, 255, 255)
        if eye:                                           # kapalı göz: yalnız alt satır, koyu ten
            on = [i for i in range(w * h) if px[i * 4 + 3] > 100]
            if on:
                last = max(on) // w
                u = max(1, w // 16)
                for i in on:
                    X, Y = i % w, i // w
                    if Y > last - u:
                        for yy in range(Y * H // h, (Y + 1) * H // h):
                            for xx in range(X * W // w, (X + 1) * W // w):
                                out[(yy * W + xx) * 4:(yy * W + xx) * 4 + 4] = bytes((78, 44, 44, 255))
            continue
        for yy in range(H):
            s0 = yy * h // H * w
            for xx in range(W):
                i = (s0 + xx * w // W) * 4
                a = px[i + 3]
                if a > 100:
                    o = (yy * W + xx) * 4
                    out[o:o + 4] = bytes((px[i] * r // 255, px[i + 1] * g // 255, px[i + 2] * b // 255, 255))
    rot = bytearray(W * H * 4)                            # baş sağda: (x, y) -> (H - 1 - y, x)
    for yy in range(H):
        for xx in range(W):
            i, o = (yy * W + xx) * 4, (xx * H + H - 1 - yy) * 4
            rot[o:o + 4] = out[i:i + 4]
    t = _C[k] = (_back(rot, H, W, None), K)
    if len(_C) > 40:
        _C.pop(next(iter(_C)))
    return t


def put_all(r, drawables, x0, y0, x1, y1):
    g = r.game
    d = getattr(g, "depth", 0)
    for c in rows(g):
        if c["layer"] == d and x0 < c["x"] < x1 and y0 < c["y"] < y1:
            drawables.append((c["y"] - 2, 10, (draw, c)))


def draw(r, pool, c):
    from .renderer import PS
    g, sp = r.game, r.sprites
    x, y, st = round(c["x"] / PS) * PS, round(c["y"] / PS) * PS, stage(g, c)
    from game.world import DEEP, WATER
    wet = g.world.tile_at(int(x // 32), int(y // 32)) in (WATER, DEEP) and not g.world.is_shallow(int(x // 32), int(y // 32))
    if wet:
        y += round(math.sin(g.play_time * 2.0 + c["id"]) * 1.2) * PS / 2
    sh = sp.shadow

    def shadow(cx, by, w, h):
        if sh is not None and not wet:
            pool.draw(sh, cx - w / 2, by - h / 2, w, h, (1, 1, 1, .8))
    fl = c.get("flip")
    if st == 3:
        t = sp.tex["ceset_mezar"]
        if wet:                                              # denizde sal üstünde durur
            r._put(pool, sp.tex["ceset_sal"], x, y - 15)
        shadow(x, y - 8, 46, 14)
        r._put(pool, t, x, y - 12)
        n = r._text_tex(c["name"], 10, (.98, .96, .9, 1))
        k = min(.24, 31.0 / max(1, n.width))
        pool.draw(n, x - 1 - n.width * k / 2, y + 7, n.width * k, n.height * k)
        return
    bx = x + (-36 if fl else 36)                          # çanta başın yanında
    if st == 2:
        shadow(x, y - 12, 58, 9)
        r._put(pool, sp.tex["ceset_iskelet"], x, y - 12, flip=not fl)
    else:
        q = body_tex(sp, c["look"])
        if q is None:
            return
        t, K = q
        shadow(x, y - 15, 52, 9)
        pool.draw(t, x - 24, y - 16, 48, 32, (1, 1, 1, 1), bool(fl))
    if left(c) or not mine(g, c):
        shadow(bx, y - 15, 26, 8)
        r._put(pool, sp.tex["ceset_canta"], bx, y - 15)


class CorpsePanel(DesignPanel):
    """Cesedin içi: sandık penceresinin düzeni. Solda çantan, sağda cesettekiler; dokunulan eşya alınır, Hepsini Al hepsini verir."""
    DW, DH = 1001.0, 640.0

    def __init__(self, screen, cid, **kw):
        super().__init__(screen, **kw)
        g = self.game
        self.cid, self._sig = cid, None
        c, p = 66, 71
        self.put(Label(text="Cesedin", bold=True, color=GOLD_TXT, halign="center", valign="middle"), (150, 8, 701, 44), 25)
        self.close_at(945, 10)
        cap = lambda t, r: self.put(Label(text=t, bold=True, halign="center", valign="middle"), r, 17)
        self.cap_l = cap("Envanterin", (24, 54, 634, 26))
        self.cap_r = cap("", (698, 54, 279, 26))
        self.pslots, self.cslots = [], []
        for i in range(g.inventory.size):
            if i < HOTBAR:
                x, y = 24 + i * p, 84 + 6 * p + 8
            else:
                r, q = divmod(i - HOTBAR, 9)
                x, y = 24 + q * p, 84 + r * p
            self.pslots.append(self.put(SlotView(screen.sprites, index=i), (x, y, c, c)))
        self.sv = self.put(ScrollView(do_scroll_x=False, bar_width=4), (698, 84, 290, 421))
        self.gl = GridLayout(cols=4, size_hint_y=None)
        self.gl.bind(minimum_height=self.gl.setter("height"))
        self.sv.add_widget(self.gl)
        self.b_all = self.btn("Hepsini Al", (698, 518, 279, 58), self._all, "green", 21)
        self.info = self.put(Label(text="Almak için eşyaya dokun. Parlak kutular öldüğünde takılı olanlar.", bold=True, halign="center", valign="middle",
                                   color=(1, 0.95, 0.82, 1), shorten=True), (24, 592, 953, 34), 18)
        ev = Clock.schedule_interval(lambda dt: self.refresh(), 0.25)
        self.bind(on_dismiss=lambda *a: ev.cancel())
        self.start()

    def zoom44(self, z):
        from .v1043_inv import two_panes
        from . import v1044_zoom as Z
        b = two_panes(self, z, self.pslots, None, (self.cap_l, self.cap_r), self.info, self.b_all)
        r = Z.rect(self, b)
        self.panes.remove(b)
        Z.drop(self, [b])
        self.design.remove_widget(b)
        Z.move(self, self.sv, r)

    def _all(self):
        self.game.do43("corpse_take", self.cid, -1, "")
        self.refresh()

    def _one(self, s):
        if s.item:
            self.game.do43("corpse_take", self.cid, s.index, s.item)
            self.info.text = ITEMS[s.item]["name"]
        self.refresh()

    def _fit(self, *a):
        super()._fit(*a)
        self._size()

    def _size(self):
        k, z = self._k, self._z44
        self.gl.spacing = 5 * k * z
        if z != 1.0:                                       # Pencere içi boyutu
            self.gl.cols = max(1, min(4, int(284.5 // (71 * z))))
        for s in self.cslots:
            s.size = (66 * k * z, 66 * k * z)

    def refresh(self):
        g = self.game
        for s in self.pslots:
            s.set(g.inventory.slots[s.index] if s.index < g.inventory.size else None)
        its = items_of(g, self.cid)
        if its is None or g.dead:
            self.dismiss()
            return
        sig = repr(its)
        if sig == self._sig:
            return
        self._sig = sig
        q = order(its)
        n = max(24, (len(q) + 3) // 4 * 4)
        while len(self.cslots) < n:
            s = SlotView(self.screen.sprites, index=-1, size_hint=(None, None))
            s.bind(on_release=self._one)
            self.gl.add_widget(s)
            self.cslots.append(s)
        while len(self.cslots) > n:
            self.gl.remove_widget(self.cslots.pop())
        for j, s in enumerate(self.cslots):
            i, e, it = q[j] if j < len(q) else (-1, "", None)
            s.index = i
            s.set(it, highlight=bool(e))
        self._size()
        self.cap_r.text = "Cesetteki eşyalar (%d)" % len(q)
