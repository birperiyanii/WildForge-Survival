"""1.0.0.4.3 can göstergeleri (kullanıcı, 2026-12-29 01:03-01:04): saldırgan canlının başının üstünde küçük can barı
(sayısız) ve her boss için kendi görünüşünde ayrı üst çubuk. Çerçeveler: tools/make_v1043_bars.py."""
from kivy.graphics import Color, Rectangle
from kivy.uix.widget import Widget

from game.entities import HOSTILE_AI

FW, FH, X0, Y0, CW, CH = 160.0, 32.0, 24.0, 13.0, 112.0, 8.0


def is_hostile(a):
    """Yırtıcı ya da oyuncuya kızmış canlı; evcil ve güveni kazanılmış canlıda bar çıkmaz."""
    if not a.alive or a.pet or a.trust or a.age != "adult":
        return False
    ai = a.spec["ai"]
    return ai == "predator" or (ai in HOSTILE_AI or ai == "hunter") and a.angry > 0


def draw_small(r, pool):
    """Kare başına bir kez: görünen saldırgan canlıların can barı (2 birim çerçeve, kırmızı dolgu)."""
    g = r.game
    if not g.rules.get("hostile", True):
        return
    from .renderer import PS
    wh = r.sprites.white
    x0, y0 = r.cam_x - 60, r.cam_y - 60
    x1, y1 = r.cam_x + r.width / r.zoom + 60, r.cam_y + r.height / r.zoom + 60
    for a in g.animals.animals:
        if not (x0 < a.x < x1 and y0 < a.y < y1) or not is_hostile(a):
            continue
        tex = r._animal_tex(a, 0)
        sc = getattr(a, "size_k", 1.0)
        top = a.y - a.radius + tex.height * PS * sc / r._dk(tex) - 3
        w = max(24, min(52, int(a.radius * 2.6) // 2 * 2))
        full = max(float(getattr(a, "max_hp", 0) or 0), float(a.spec["hp"]), getattr(a, "_hp43", 0.0), a.hp)
        a._hp43 = full                                   # seçkin/büyük canlının ilk canı tam sayılır
        h = max(0.0, min(1.0, a.hp / full))
        x, y = round(a.x - w / 2.0), round(top)
        pool.draw(wh, x, y + 1, w, 5, (0.13, 0.09, 0.14, 0.95))
        pool.draw(wh, x + 1, y, w - 2, 7, (0.13, 0.09, 0.14, 0.95))
        pool.draw(wh, x + 1, y + 1, w - 2, 5, (0.33, 0.1, 0.13, 1))
        if h > 0:
            f = max(1, round((w - 2) * h))
            pool.draw(wh, x + 1, y + 1, f, 5, (0.72, 0.13, 0.16, 1))
            pool.draw(wh, x + 1, y + 3, f, 3, (0.92, 0.25, 0.24, 1))
            pool.draw(wh, x + 1, y + 5, f, 1, (1.0, 0.62, 0.55, 1))


class BossBar(Widget):
    """Boss'un kendi çerçevesi; tanınmayan (mod) boss'ta düz çubuk."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.bid, self.frac, self.sprites = None, 1.0, None
        self._sig = None
        self.bind(pos=lambda *a: self._draw(), size=lambda *a: self._draw())

    def show(self, sprites, bid, frac):
        self.sprites = sprites
        sig = (bid, round(frac, 3), id(sprites.tex.get("bossbar_%s" % bid)))
        if sig != self._sig:
            self._sig = sig
            self.bid, self.frac = bid, max(0.0, min(1.0, frac))
            self._draw()

    def _draw(self):
        self.canvas.clear()
        if self.sprites is None or self.width < 20:
            return
        t = self.sprites.tex
        fr, fi = t.get("bossbar_%s" % self.bid), t.get("bossfill_%s" % self.bid)
        k = min(self.width / FW, self.height / FH)
        w, h = FW * k, FH * k
        x, y = (self.x + self.width / 2.0) - w / 2.0, self.y + (self.height - h) / 2.0
        cx, cy = x + X0 * k, y + (FH - Y0 - CH) * k
        with self.canvas:
            Color(0.1, 0.06, 0.1, 0.95)
            Rectangle(pos=(cx, cy), size=(CW * k, CH * k))
            if fi is None or fr is None:
                Color(0.85, 0.15, 0.2, 1)
                Rectangle(pos=(cx, cy), size=(CW * k * self.frac, CH * k))
                return
            Color(1, 1, 1, 1)
            if self.frac > 0:
                Rectangle(texture=fi.get_region(0, 0, max(1, fi.width * self.frac), fi.height), pos=(cx, cy),
                          size=(max(1, CW * k * self.frac), CH * k))
            Rectangle(texture=fr, pos=(x, y), size=(w, h))
