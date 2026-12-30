"""1.0.0.4.4 devre penceresi: bir mekanizma parçasının durumu, bağları ve işleri; parçayı dünyada dokunarak bağlama."""
import math

from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label

from game.config import TILE
from game.items import ITEMS
from game.v1043 import mech43 as M
from game.v1043.mech_data import DEV
from game.v1044 import touch44 as T44

from .hud import SlotView, flat_button
from .panels import GOLD_TXT
from .theme import Plate
from .v1043_inv import DesignPanel, SOFT

TIMED = ("timer43", "delay43")
INSTANT = ("lever43", "button43")          # tek dokunuşta hemen çalışır; penceresi yanındaki Ayar düğmesinden açılır


def _cap(t):
    return ("İ" if t[:1] == "i" else t[:1].upper()) + t[1:]


def links(g, o):
    """[(öbür parça, güç buradan mı gidiyor)]"""
    w = g.world
    out = [(w.objects[i], True) for i in o["data"].get("ln") or () if i in w.objects]
    return out + [(b, False) for b in w.objects.values() if o["id"] in (b["data"].get("ln") or ())]


def candidates(g, o):
    """o ile bağlanabilecek, yeterince yakın parçalar."""
    r = []
    for b in g.world.objects.values():
        if b is o or b["kind"] not in M.KINDS or max(abs(b["tx"] - o["tx"]), abs(b["ty"] - o["ty"])) > M.LINK_R:
            continue
        if (M.can_out(o) and M.can_in(b)) or (M.can_out(b) and M.can_in(o)):
            r.append(b)
    return r


def actions(o):
    k = o["kind"]
    a = []
    if M.can_out(o) or M.can_in(o):
        a.append(("link", "Bağla", "green"))
    if DEV.get(k, (0,) * 6)[5].get("dir"):
        a.append(("turn", "Çevir", "wood"))
    if k in TIMED:
        a.append(("time", "Süre: %d sn" % M.TIMES[o["data"].get("s", 1) % len(M.TIMES)], "wood"))
    if k == "day_sensor":
        a.append(("day", "Gündüze çevir" if not o["data"].get("inv") else "Geceye çevir", "wood"))
    a.append(("off", "Sök", "red"))
    return a


class DevPanel(DesignPanel):
    DW = 600.0
    ROW = 56

    def __init__(self, screen, o, do=None, **kw):
        g = screen.game
        self.o, self.do = o, do or (lambda *a: None)
        self.ls = links(g, o)
        n = min(4, max(1, len(self.ls)))
        self.DH = 236.0 + n * self.ROW
        self.FRAC = (0.8, 0.0021 * self.DH)
        super().__init__(screen, **kw)
        k = o["kind"]
        s = self.put(SlotView(screen.sprites, index=0), (22, 18, 62, 62))
        s.set([k, 1] if k in ITEMS else None, False)
        self.put(Label(text=M.label(o), bold=True, color=GOLD_TXT, halign="left", valign="middle"), (100, 14, 420, 38), 27)
        st = T44.status(g, o)
        self.put(Label(text=_cap(st), color=SOFT, halign="left", valign="middle"), (100, 50, 420, 30), 19)
        self.close_at(self.DW - 60, 16)
        self.put(Label(text="Bağlı olduğu parçalar" if self.ls else "", bold=True, color=GOLD_TXT, halign="left", valign="middle"),
                 (24, 92, 400, 30), 18)
        if not self.ls:
            self.put(Label(text="Henüz bir parçaya bağlı değil.", color=SOFT, halign="center", valign="middle"), (24, 118, 552, 40), 19)
        y = 126
        for b, fwd in self.ls[:4]:
            q = self.put(SlotView(screen.sprites, index=0), (24, y, 48, 48))
            q.set([b["kind"], 1] if b["kind"] in ITEMS else None, False)
            d = max(abs(b["tx"] - o["tx"]), abs(b["ty"] - o["ty"]))
            self.put(Label(text="%s" % M.label(b), bold=True, color=(1, 1, 1, 1), halign="left", valign="middle"), (86, y, 214, 48), 20)
            self.put(Label(text="%s, %d kare ötede" % ("Gücü alır" if fwd else "Güç verir", d), color=SOFT, halign="left", valign="middle"),
                     (290, y, 190, 48), 17)
            self.btn("Ayır", (486, y + 2, 90, 44), lambda b=b: self.do("unlink", b), "wood", 18)
            y += self.ROW
        acts = actions(o)
        w = (552 - 12 * (len(acts) - 1)) / len(acts)
        for i, (key, text, style) in enumerate(acts):
            self.btn(text, (24 + i * (w + 12), self.DH - 76, w, 56), lambda key=key: self.do(key, None), style, 21)
        self.start()

    def refresh(self):
        pass


class LinkBar(FloatLayout):
    """Ekranın üstündeki yönerge: hangi parça bağlanıyor, Bitti."""

    def __init__(self, text, done, h, **kw):
        super().__init__(size_hint=(None, None), size=(h * 10.2, h), **kw)
        self.bg = Plate(text="", size_hint=(None, None))
        self.lb = Label(text=text, bold=True, font_size=h * 0.33, halign="center", valign="middle", size_hint=(None, None))
        self.b = flat_button("Bitti", style="green", size_hint=(None, None), font_size=h * 0.38)
        self.b.bind(on_release=lambda *a: done())
        for w in (self.bg, self.lb, self.b):
            self.add_widget(w)
        self.bind(pos=self._fit, size=self._fit)
        self._fit()

    def _fit(self, *a):
        h = self.height
        self.bg.pos, self.bg.size = self.pos, self.size
        self.b.size = (h * 2.1, h * 0.76)
        self.b.pos = (self.x + self.width - h * 2.3, self.y + h * 0.12)
        self.lb.size = self.lb.text_size = (self.width - h * 2.8, h)
        self.lb.pos = (self.x + h * 0.25, self.y)


def _frame(op, white, o, col, t, grow=0.0):
    x, y, s = o["tx"] * TILE - grow, o["ty"] * TILE - grow, TILE + 2 * grow
    for r in ((x, y, s, t), (x, y + s - t, s, t), (x, y, t, s), (x + s - t, y, t, s)):
        op.draw(white, *r, col)


def draw_link(r, op, src):
    """Bağlama sırasında: başlangıç parçası mavi, seçilebilenler sarı çerçeveli, bağlılar yeşil çizgili."""
    from .v1043_mech import _line, _mid
    g = r.game
    o = g.world.objects.get(src)
    if o is None:
        return
    white, p = r.sprites.white, 0.5 + 0.5 * math.sin(g.play_time * 5)
    done = {b["id"] for b, _f in links(g, o)}
    for b in candidates(g, o):
        if b["id"] in done:
            _line(op, white, _mid(o), _mid(b), (0.35, 1.0, 0.45, 0.95), 4)
            _frame(op, white, b, (0.35, 1.0, 0.45, 1), 3, 2)
        else:
            op.draw(white, b["tx"] * TILE, b["ty"] * TILE, TILE, TILE, (1.0, 0.85, 0.25, 0.16 + 0.12 * p))
            _frame(op, white, b, (1.0, 0.85, 0.25, 1), 3, 2 + 3 * p)
    op.draw(white, o["tx"] * TILE, o["ty"] * TILE, TILE, TILE, (0.3, 0.7, 1.0, 0.25))
    _frame(op, white, o, (0.35, 0.75, 1.0, 1), 3, 3)
