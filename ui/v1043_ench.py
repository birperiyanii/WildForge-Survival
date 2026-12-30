"""1.0.0.4.3 Büyü Masası · Büyü Basma: solda büyü basılabilen eşyalar, sağda seçilen eşyanın büyüleri; üstte büyü XP çubuğu.
Çakışan büyü gri durur ve nedeni yazar. Açılış: Büyü Masası penceresindeki "Büyü Bas" düğmesi."""
import os

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from game.items import ITEMS
from game.v1043 import enchant as EN
from .hud import SlotView, flat_button, panel_bg, TEXT_LIGHT
from .panels import BasePanel, title_label, GOLD_TXT

_TEX = {}


def ench_tex(k):
    t = _TEX.get(k)
    if t is None:
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "sprites", "ench_%s.png" % k)
        t = _TEX[k] = CoreImage(p).texture
        t.mag_filter = t.min_filter = "nearest"
    return t


def text(t, fs=14, col=TEXT_LIGHT, **kw):
    lb = Label(text=t, font_size=sp(fs), color=col, markup=True, halign=kw.pop("halign", "left"),
               valign=kw.pop("valign", "middle"), **kw)
    lb.bind(size=lambda l, s: setattr(l, "text_size", s))
    return lb


class MagicXpBar(Widget):
    """Mor büyü XP çubuğu; ortasında büyü seviyesi."""

    def __init__(self, **kw):
        super().__init__(**kw)
        with self.canvas:
            Color(0.1, 0.07, 0.14, 0.92)
            self._f = RoundedRectangle()
            Color(0.24, 0.16, 0.34, 1)
            self._b = RoundedRectangle()
            Color(0.66, 0.36, 0.96, 1)
            self._v = RoundedRectangle()
            Color(1, 1, 1, 0.35)
            self._s = Rectangle()
            self._ic = Color(1, 1, 1, 1)
            self._g = Rectangle(texture=ench_tex("xp"))
        self.lbl = Label(bold=True, color=(0.93, 0.84, 1, 1), outline_width=2, outline_color=(0.1, 0.04, 0.16, 1))
        self.add_widget(self.lbl)
        self._q = None
        self.bind(pos=self._lay, size=self._lay)

    def set(self, q):
        k = (q["lv"], int(100 * q["xp"] / EN.lvl_need(q["lv"])))
        if k != self._q:
            self._q = k
            self.lbl.text = str(k[0])
            self._lay()

    def _lay(self, *a):
        x, y, w, h = self.x, self.y, self.width, self.height
        r = [h / 2.0]
        self._f.pos, self._f.size, self._f.radius = (x, y), (w, h), r
        p = max(1.0, h * 0.18)
        iw, ih = max(1.0, w - 2 * p), max(1.0, h - 2 * p)
        self._b.pos, self._b.size, self._b.radius = (x + p, y + p), (iw, ih), [ih / 2.0]
        v = (self._q[1] if self._q else 0) / 100.0
        self._v.pos, self._v.size, self._v.radius = (x + p, y + p), (max(ih if v > 0.02 else 0, iw * v), ih), [ih / 2.0]
        self._s.pos, self._s.size = (x + p + ih * 0.4, y + p + ih * 0.62), (max(0, iw * v - ih * 0.8), max(1.0, ih * 0.16))
        s = max(h * 1.5, dp(16))
        self._g.size, self._g.pos = (s, s), (x - s * 0.35, (self.y + self.height / 2.0) - s / 2)
        self.lbl.font_size = max(sp(11), h * 1.15)
        self.lbl.center = ((self.x + self.width / 2.0), (self.y + self.height / 2.0) + h * 0.15)


class Card(BoxLayout):
    """Yuvarlak köşeli koyu satır."""

    def __init__(self, on=False, **kw):
        super().__init__(**kw)
        with self.canvas.before:
            self._cc = Color(*((0.45, 0.3, 0.68, 0.55) if on else (0, 0, 0, 0.26)))
            self._cr = RoundedRectangle(radius=[dp(8)])
        self.bind(pos=self._cu, size=self._cu)

    def _cu(self, *a):
        self._cr.pos, self._cr.size = self.pos, self.size


class EnchantPanel(BasePanel):
    def __init__(self, screen, **kw):
        kw.setdefault("size_hint", (0.92, 0.9))
        super().__init__(screen, **kw)
        head = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(14), padding=(0, 0, dp(48), 0))
        t = title_label("Büyü Basma")
        t.size_hint_x = 0.3
        head.add_widget(t)
        box = BoxLayout(padding=(0, dp(9)))
        self.bar = MagicXpBar()
        box.add_widget(self.bar)
        head.add_widget(box)
        self.stone = text("", 15, size_hint_x=0.24, halign="right")
        head.add_widget(self.stone)
        self.root_box.add_widget(head)
        body = BoxLayout(spacing=dp(10))
        left = BoxLayout(orientation="vertical", size_hint_x=0.34, padding=dp(8), spacing=dp(4))
        panel_bg(left, "ui_panel_dark")
        left.add_widget(text("[b]Eşyaların[/b]", 15, GOLD_TXT, size_hint_y=None, height=dp(24)))
        sv = ScrollView(do_scroll_x=False, bar_width=dp(4))
        self.items = GridLayout(cols=4, spacing=dp(5), size_hint_y=None)
        self.items.bind(minimum_height=self.items.setter("height"))
        sv.add_widget(self.items)
        left.add_widget(sv)
        right = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(6))
        panel_bg(right, "ui_panel_dark")
        self.sel_lbl = text("", 15, size_hint_y=None, height=dp(44), valign="middle")
        right.add_widget(self.sel_lbl)
        self.sv = ScrollView(do_scroll_x=False, bar_width=dp(4))
        self.list = GridLayout(cols=1, spacing=dp(5), size_hint_y=None)
        self.list.bind(minimum_height=self.list.setter("height"))
        self.sv.add_widget(self.list)
        right.add_widget(self.sv)
        body.add_widget(left)
        body.add_widget(right)
        self.root_box.add_widget(body)
        self.root_box.add_widget(self.close_row([]))
        self.sel = None
        self.slots, self.btns = {}, {}
        self._sig = None
        self.refresh()
        ev = Clock.schedule_interval(lambda dt: self.refresh(), 0.4)
        self.bind(on_dismiss=lambda *a: ev.cancel())

    def refresh(self, force=False):
        g = self.game
        q = g.magic_xp()
        its = g.ench_items()
        stones = g.inventory.count(EN.STONE)
        sig = (repr([(w, s[0], s[2:]) for w, s in its]), q["lv"], int(q["xp"]), stones, self.sel)
        self.bar.set(q)
        if sig == self._sig and not force:
            return
        self._sig = sig
        self.stone.text = "%s: [b]%d[/b]" % (ITEMS[EN.STONE]["name"], stones)
        if self.sel not in [w for w, _ in its]:
            self.sel = its[0][0] if its else None
        self.items.clear_widgets()
        self.slots = {}
        for w, s in its:
            sl = SlotView(self.screen.sprites, size_hint_y=None, height=dp(52))
            sl.bind(width=lambda x, v: setattr(x, "height", v))
            sl.set(s)
            if w == self.sel:
                with sl.canvas.after:
                    Color(0.8, 0.55, 1, 0.9)
                    from kivy.graphics import Line
                    ln = Line(width=dp(1.6))
                sl.bind(pos=lambda x, *a, l_=ln: setattr(l_, "rounded_rectangle", (x.x, x.y, x.width, x.height, dp(6))),
                        size=lambda x, *a, l_=ln: setattr(l_, "rounded_rectangle", (x.x, x.y, x.width, x.height, dp(6))))
            if EN.ench_of(s):
                with sl.canvas.after:
                    Color(1, 1, 1, 1)
                    st = Rectangle(texture=ench_tex("xp"), size=(dp(15), dp(15)))
                sl.bind(pos=lambda x, *a, r_=st: setattr(r_, "pos", (x.right - dp(17), x.top - dp(17))),
                        size=lambda x, *a, r_=st: setattr(r_, "pos", (x.right - dp(17), x.top - dp(17))))
            sl.bind(on_release=lambda b, w_=w: self.pick(w_))
            self.items.add_widget(sl)
            self.slots[w] = sl
        self._spells(dict((w, s) for w, s in its).get(self.sel), q, stones)

    def pick(self, w):
        self.sel = w
        self.sv.scroll_y = 1
        self.refresh(True)

    def _spells(self, s, q, stones):
        self.list.clear_widgets()
        self.btns = {}
        if not s:
            self.sel_lbl.text = "Çantanda ya da üstünde büyü basılabilecek eşya yok."
            return
        have = EN.ench_of(s)
        on = ", ".join("[color=d8b4ff]%s %s[/color]" % (EN.E[e][0], EN.ROMAN[l] if EN.E[e][1] > 1 else "") if e in EN.E else
                       "[color=ff9a90]%s[/color]" % EN.CURSES[e][0] for e, l in have.items() if e in EN.E or e in EN.CURSES)
        self.sel_lbl.text = "[b]%s[/b]\n[size=%d]%s[/size]" % (ITEMS[s[0]]["name"], int(sp(13)), on or "Henüz büyü yok.")
        cr = self.game.rules.get("creative")
        order = {"ok": 0, "max": 1, "clash": 2}
        for eid, lv, st, bad in sorted(EN.options(s), key=lambda o: order[o[2]]):
            nm, top, _w, ds, _v = EN.E[eid]
            row = Card(on=eid in have, size_hint_y=None, height=dp(58), spacing=dp(8), padding=(dp(8), dp(5)))
            dim = 1 if st != "clash" else 0.4
            row.add_widget(Image(texture=ench_tex(eid), size_hint_x=None, width=dp(42), fit_mode="contain", color=(1, 1, 1, dim)))
            t = "[b]%s[/b]%s" % (nm, " " + EN.ROMAN[lv] if top > 1 else "")
            sub = ds if st != "clash" else "%s ile aynı eşyada olmaz." % EN.E[bad][0]
            col = BoxLayout(orientation="vertical")
            col.add_widget(text(t, 16, (1, 1, 1, 1 if st != "clash" else 0.55), valign="bottom", shorten=True))
            col.add_widget(text("[color=%s]%s[/color]" % ("d8ccb8" if st != "clash" else "ff9a88", sub), 12, valign="top"))
            row.add_widget(col)
            if st == "ok":
                c, need = EN.COST[lv]
                ok = cr or (stones >= c and q["lv"] >= need)
                row.add_widget(text("[color=%s]%d Efsun Taşı[/color]\n[color=%s]%d. seviye[/color]" % (
                    "a8f0a0" if cr or stones >= c else "ff9a88", c, "a8f0a0" if cr or q["lv"] >= need else "ff9a88", need),
                    13, size_hint_x=None, width=dp(92), halign="right"))
                b = flat_button("Yükselt" if eid in have else "Bas", style="green" if ok else "wood", size_hint=(None, 1),
                                width=dp(78), font_size=sp(14))
                b.disabled = not ok
                b.bind(on_release=lambda *a, e_=eid: self.do(e_))
                row.add_widget(b)
                self.btns[eid] = b
            elif st == "max":
                row.add_widget(text("En yüksek", 13, (0.66, 0.94, 0.62, 1), size_hint_x=None, width=dp(86), halign="right"))
            self.list.add_widget(row)

    def do(self, eid):
        self.game.do43("ench", self.sel[0], self.sel[1], eid)
        self.refresh(True)
