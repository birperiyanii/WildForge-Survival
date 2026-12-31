"""1.0.0.4.4 devre penceresi: bir mekanizma parçasının durumu, bağları ve işleri; parçayı dünyada dokunarak bağlama."""
import math

from kivy.clock import Clock
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label

from game.config import TILE
from game.items import ITEMS
from game.v1043 import mech43 as M
from game.v1044 import dev44 as D44, touch44 as T44

from .hud import SlotView, flat_button
from .panels import GOLD_TXT
from .theme import Plate
from .v1043_inv import DesignPanel, SOFT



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
    if D44.turnable(k):
        a.append(("turn", "Çevir", "wood"))
    if k in D44.TIMED:
        a.append(("time", "Süre: %d sn" % M.TIMES[o["data"].get("s", 1) % len(M.TIMES)], "wood"))
    if k == "day_sensor":
        a.append(("day", "Gündüze çevir" if not o["data"].get("inv") else "Geceye çevir", "wood"))
    a.append(("off", "Sök", "red"))
    return a


class DevPanel(DesignPanel):
    """Parçanın adı, ne işe yaradığı, durumu, bağları ve işleri. İçerik değişince kendini yeniden kurar (misafirde de)."""
    DW = 600.0
    ROW, SHOW = 56, 4

    def zoom44(self, z):
        from . import v1044_zoom as Z
        if self.items:
            y = Z.feet(self, self.acts, self.DH - 20, z)
            Z.wide(self, z, (12, 100, 576, y - 6 - 100))

    def __init__(self, screen, oid, **kw):
        self.oid = oid
        self.page = 0
        self.sig = None
        self._size_for(screen, 1)
        super().__init__(screen, **kw)
        self.start()
        self._ev = Clock.schedule_interval(self.refresh, 0.25)
        self.bind(on_dismiss=lambda *a: self._ev.cancel())

    def _size_for(self, screen, n):
        self.DH = 262.0 + n * self.ROW
        self.FRAC = (0.8, 0.0020 * self.DH)

    def _sig(self, o):
        g = self.game
        return (self.page, D44.turnable(o["kind"]) and o["data"].get("d"), o["data"].get("s"), o["data"].get("inv"), T44.status(g, o),
                tuple((b["id"], f) for b, f in links(g, o)))

    def refresh(self, *a):
        g = self.game
        o = g.world.objects.get(self.oid) if g is not None else None
        if o is None or not D44.reach(g, o, 4):          # söküldü ya da uzaklaşıldı
            self.dismiss()
            return
        q = self._sig(o)
        if q != self.sig:
            self.sig = q
            self._build(o)

    def _build(self, o):
        g, s_ = self.game, self.screen
        self.design.clear_widgets()
        self.items = []
        ls = links(g, o)
        pages = max(1, (len(ls) + self.SHOW - 1) // self.SHOW)
        self.page %= pages
        part = ls[self.page * self.SHOW:(self.page + 1) * self.SHOW]
        n = min(self.SHOW, max(1, len(ls)))
        self._size_for(s_, n)
        from kivy.core.window import Window as _W
        from .theme import ui_k
        h = min(_W.height * self.FRAC[1], _W.width * self.FRAC[0] * self.DH / self.DW) * min(1.0, ui_k())
        self.size = (h * self.DW / self.DH, h)
        k = o["kind"]
        s = self.put(SlotView(s_.sprites, index=0), (22, 18, 62, 62))
        s.set([k, 1] if k in ITEMS else None, False)
        self.put(Label(text=M.label(o), bold=True, color=GOLD_TXT, halign="left", valign="middle"), (100, 10, 420, 36), 27)
        self.put(Label(text=D44.WHAT.get(k, ""), color=(1, 1, 1, 1), halign="left", valign="middle"),
                 (100, 44, 436, 24), min(17, 17 * 50.0 / max(1, len(D44.WHAT.get(k, "")))))
        self.put(Label(text=_cap(T44.status(g, o)), color=SOFT, halign="left", valign="middle"), (100, 68, 436, 24), 17)
        self.close_at(self.DW - 60, 16)
        con = M.can_out(o) or M.can_in(o)
        if con:
            self.put(Label(text="Bağlı olduğu parçalar" + (" (%d)" % len(ls) if len(ls) > self.SHOW else "") if ls else "", bold=True,
                           color=GOLD_TXT, halign="left", valign="middle"), (24, 112, 330, 30), 18)
            if pages > 1:
                self.btn("Diğerleri", (446, 108, 130, 38), self._next, "wood", 16)
        if not ls:
            self.put(Label(text="Henüz bir parçaya bağlı değil." if con else "Bu parça kendi başına çalışır.", color=SOFT, halign="center",
                           valign="middle"), (24, 134, 552, 40), 19)
        y = 148
        for b, fwd in part:
            q = self.put(SlotView(s_.sprites, index=0), (24, y, 48, 48))
            q.set([b["kind"], 1] if b["kind"] in ITEMS else None, False)
            d = max(abs(b["tx"] - o["tx"]), abs(b["ty"] - o["ty"]))
            self.put(Label(text=M.label(b), bold=True, color=(1, 1, 1, 1), halign="left", valign="middle"), (86, y, 204, 48), 20)
            self.put(Label(text="%s, %d kare ötede" % ("Gücü alır" if fwd else "Güç verir", d), color=SOFT, halign="left", valign="middle"),
                     (290, y, 190, 48), 17)
            self.btn("Ayır", (486, y + 2, 90, 44), lambda b=b: self._cmd("dev_link", self.oid, b["id"]), "wood", 18)
            y += self.ROW
        acts = actions(o)
        w = (552 - 12 * (len(acts) - 1)) / len(acts)
        self.acts = []
        for i, (key, text, style) in enumerate(acts):
            self.acts.append(self.btn(text, (24 + i * (w + 12), self.DH - 76, w, 56), lambda key=key: self._act(key), style, 21))
        from . import v1044_zoom as Z
        Z.redo(self)
        self._fit()
        Clock.schedule_once(self._fit, 0)

    def _next(self):
        self.page += 1
        self.refresh()

    def _cmd(self, *a):
        self.screen.app.play("click")
        self.game.do43(*a)
        if not getattr(self.game, "is_client", False):
            self.refresh()

    def _act(self, key):
        if key == "link":
            s, oid = self.screen, self.oid
            self.dismiss()
            begin_link(s, oid)
        elif key == "off":
            self._cmd("dev_off", self.oid)
        else:
            self._cmd("dev_set", self.oid, key)


def begin_link(screen, oid):
    """Pencere kapanır; dünyada dokunulan uygun parça bağlanır ya da bağı çözülür. Bitti'ye kadar sürer."""
    end_link(screen)
    g = screen.game
    o = g.world.objects.get(oid)
    if o is None:
        return
    screen.view.link44 = oid
    bar = LinkBar("%s: bağlanacak parçaya dokun" % M.label(o), lambda: end_link(screen), screen.height * 0.085)
    bar.pos = ((screen.width - bar.width) / 2.0, screen.height * 0.985 - bar.height)
    screen._linkbar44 = bar
    screen.root.add_widget(bar)


def end_link(screen):
    b = getattr(screen, "_linkbar44", None)
    if b is not None and b.parent is not None:
        b.parent.remove_widget(b)
    screen._linkbar44 = None
    screen.view.link44 = None


def tick_link(screen):
    """Her karede: parça sökülürse, uzaklaşılırsa ya da pencere açılırsa bağlama biter."""
    oid = getattr(screen.view, "link44", None)
    if oid is None:
        return
    g = screen.game
    o = g.world.objects.get(oid) if g is not None else None
    if o is None or g.dead or screen.panel is not None or g.build is not None or not D44.reach(g, o, 14):
        end_link(screen)


def tap_world(screen, wx, wy):
    """Bağlama sırasında dünyaya dokunuş. True: bir parça seçildi."""
    g = screen.game
    o = g.world.objects.get(screen.view.link44)
    if o is None:
        return False
    best, bd = None, 1.15 * TILE                         # parmak bir karo kaçsa da en yakın uygun parça
    for b in candidates(g, o):
        d = math.hypot((b["tx"] + .5) * TILE - wx, (b["ty"] + .5) * TILE - wy)
        if d < bd:
            best, bd = b, d
    if best is None:
        return False
    screen.app.play("click")
    g.do43("dev_link", o["id"], best["id"])
    return True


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
