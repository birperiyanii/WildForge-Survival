"""1.0.0.4.3 yönetim penceresi (Koloni, Krallık, Yaşayan Koloni, Tarım ve Doğa): game/v1043/modeview.py'nin tarifini çizer."""
import re

from kivy.clock import Clock
from kivy.graphics import Color, Rectangle, Line
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from game.v1043 import modeview as MV
from .sidepanel import SidePanel, note
from .theme import IconButton
from .sprites import ui_path

GOLD = (1, 0.86, 0.45, 1)


def _lbl(text, h=None, fs=14, color=(0.96, 0.93, 0.86, 1), **kw):
    text = re.sub(r"\[size=(\d+)\]", lambda m: "[size=%d]" % int(sp(int(m.group(1)))), text)
    lb = Label(text=text, markup=True, font_size=sp(fs), color=color, halign=kw.pop("halign", "left"), valign="middle", **kw)
    if h:
        lb.size_hint_y, lb.height = None, dp(h)
    lb.bind(size=lambda l, s: setattr(l, "text_size", s))
    return lb


def texture(sprites, ic):
    """'item:odun' 'npc:farmer' 'bld:depot:wood' 'ui:heart' 'spr:ad'"""
    if not ic:
        return None
    k, _s, v = ic.partition(":")
    if k == "ui":
        from kivy.core.image import Image as CI
        t = CI(ui_path("ui_ic_" + v)).texture
    elif k == "item":
        t = sprites.icon(v) if hasattr(sprites, "icon") else sprites.tex.get("icon_" + v)
    elif k == "npc":
        from .v1043_npcs import look                         # "npc:meslek" ya da "npc:meslek:biyom:k:yaşlı"
        q = (v.split(":") + ["", "", ""])[:4]
        v = q[0]
        r = look(sprites, q[1] or "green_forest", v, q[2] == "1", q[3] == "1")
        t = r[0] if r else sprites.tex.get("npc_%s_down_0" % v) or sprites.tex.get("player_down_0")
    elif k == "bld":
        from game.v1037.settlement import bld_sprite
        bt, _q, st = v.partition(":")
        t = sprites.tex.get(bld_sprite(bt, st or "wood", 1))
    else:
        t = sprites.tex.get(v)
    if t is not None:
        t.mag_filter = "nearest"
    return t


class Bar(Widget):
    """İnce doluluk çubuğu: az kırmızı, orta sarı, çok yeşil."""

    def __init__(self, v, **kw):
        super().__init__(**kw)
        v = max(0.0, min(1.0, v))
        col = (0.86, 0.32, 0.28, 1) if v < 0.3 else (0.95, 0.76, 0.28, 1) if v < 0.6 else (0.42, 0.8, 0.4, 1)
        with self.canvas:
            Color(0, 0, 0, 0.45)
            a = Rectangle()
            Color(*col)
            c = Rectangle()

        def upd(*_a):
            a.pos, a.size = self.pos, self.size
            c.pos, c.size = self.pos, (self.width * v, self.height)
        self.bind(pos=upd, size=upd)
        upd()


class MapRow(Widget):
    """Bölge haritası: cells [[x, y, r, g, b, yazı, seçili, değer]] ; dokununca istek gider."""

    def __init__(self, row, cb, **kw):
        super().__init__(size_hint_y=None, height=dp(row.get("h", 260)), **kw)
        self.row, self.cb = row, cb
        self.bind(pos=lambda *a: self._tr(), size=lambda *a: self._tr())
        self._tr = Clock.create_trigger(lambda dt: self.redraw(), 0)
        self._tr()

    def geo(self):
        w, h = self.row["w"], self.row["n"]
        s = min(self.width / w, self.height / h)
        return s, (self.x + self.width / 2.0) - s * w / 2.0, (self.y + self.height / 2.0) - s * h / 2.0

    def redraw(self):
        self.canvas.clear()
        self.clear_widgets()
        s, x0, y0 = self.geo()
        fs = max(sp(9), min(sp(13), s * 0.2))
        with self.canvas:
            for c in self.row["cells"]:
                x, y = x0 + c[0] * s, y0 + c[1] * s
                Color(c[2], c[3], c[4], 1)
                Rectangle(pos=(x + 1, y + 1), size=(s - 2, s - 2))
                if c[8] is not None:                                     # sahibinin rengi: kalın çerçeve
                    Color(*(c[8] + [1]))
                    Line(rectangle=(x + dp(2), y + dp(2), s - dp(4), s - dp(4)), width=dp(1.8))
                if c[6]:
                    Color(1, 1, 1, 1)
                    Line(rectangle=(x + 1, y + 1, s - 2, s - 2), width=dp(2.2))
        for c in self.row["cells"]:
            if c[5]:
                lb = Label(text=c[5], font_size=fs, bold=True, markup=True, outline_width=2, outline_color=(0, 0, 0, 1), halign="center",
                           size=(s, s), pos=(x0 + c[0] * s, y0 + c[1] * s), text_size=(s * 0.96, s), valign="middle")
                self.add_widget(lb)

    def on_touch_up(self, t):
        if self.collide_point(*t.pos) and abs(t.x - t.ox) + abs(t.y - t.oy) < dp(12):
            s, x0, y0 = self.geo()
            cx, cy = int((t.x - x0) // s), int((t.y - y0) // s)
            for c in self.row["cells"]:
                if (c[0], c[1]) == (cx, cy):
                    self.cb(self.row["act"], [c[7]])
                    return True
        return super().on_touch_up(t)


class ViewPanel(SidePanel):
    SEARCH = False
    MENU_W = 0.24

    def __init__(self, screen, kind, tab="", sel=None, **kw):
        self.screen, self.game, self.kind, self.sel = screen, screen.game, kind, sel
        self.client = bool(getattr(self.game, "is_client", False))
        self.v = None
        v = {"title": "…", "tabs": [], "tab": tab, "rows": [MV.p("Yükleniyor…")]} if self.client else MV.build(self.game, kind, tab, sel)
        self.TITLE = v["title"]
        self.TABS = tuple(tuple(q) for q in v["tabs"])
        super().__init__(**kw)
        if self.client:
            self.game.mv43_listener = self._got
            self.game.do43("mv_open", kind, tab, sel)
        else:
            self._ev = Clock.schedule_interval(lambda dt: self._live(), 1.0)
        self.apply(v)

    # ---- veri
    def _got(self, v):
        if v and v.get("title"):
            self.apply(v)

    def _live(self):
        if self._touching():
            return
        v = MV.build(self.game, self.kind, self.tab, self.sel)
        if v != self.v:
            self.apply(v, keep=True)

    def _touching(self):
        from kivy.core.window import Window
        return bool(getattr(Window, "mouse_pos", None)) and any(t.grab_current is not None for t in
                                                                __import__("kivy.base", fromlist=["EventLoop"]).EventLoop.touches)

    def reload(self, tab=None, sel="keep"):
        if tab is not None:
            self.tab = tab
        if sel != "keep":
            self.sel = sel
        if self.client:
            self.game.do43("mv_open", self.kind, self.tab, self.sel)
        else:
            self.apply(MV.build(self.game, self.kind, self.tab, self.sel), keep=tab is None and sel == "keep")

    def show(self, key):
        self.reload(tab=key, sel=None)

    def refresh(self):
        self.reload()

    def on_dismiss(self):
        if self.client:
            self.game.mv43_listener = None
            self.game.do43("mv_close")
        elif getattr(self, "_ev", None):
            self._ev.cancel()
        return super().on_dismiss() if hasattr(super(), "on_dismiss") else None

    # ---- çizim
    def apply(self, v, keep=False):
        same_tab = self.v is not None and self.v["tab"] == v["tab"]
        self.v, self.tab = v, v["tab"]
        tabs = tuple(tuple(q) for q in v["tabs"])
        if tabs != tuple(self.TABS) or not self.tab_btns:
            self.TABS = tabs
            self.menu.clear_widgets()
            self.tab_btns = {}
            for key, name, icon in tabs:
                bt = IconButton(icon, name, kind="wood", size_hint_y=None, height=dp(48))
                bt.row = True
                bt.bind(on_release=lambda w, k=key: self.show(k))
                self.menu.add_widget(bt)
                self.tab_btns[key] = bt
            from ui.v1044_zoom import watch
            watch(self.menu, lambda: self.tab_btns.values())
        for k, bt in self.tab_btns.items():
            bt.restyle("green" if k == self.tab else "wood")
        tl = getattr(self.head, "title_lbl", None)
        if tl is not None:
            tl.text = v["title"]
        self.sub.text = next((q[1] for q in tabs if q[0] == self.tab), "")
        y = self.scroll.scroll_y
        hh = self.body.height
        self.body.clear_widgets()
        for r in v["rows"]:
            self.body.add_widget(self._row(r))
        if not (keep or same_tab):
            self.scroll.scroll_y = 1
        elif y < 1 and self.body.height > self.scroll.height:
            off = (1 - y) * max(1, hh - self.scroll.height)
            self.scroll.scroll_y = max(0.0, min(1.0, 1 - off / max(1, self.body.height - self.scroll.height)))

    def _btn(self, q, w=None, h=42):
        text, icon, name, args, kind = q
        bt = IconButton(icon or "", text, kind=kind, size_hint=(None if w else 1, None), height=dp(h))
        if w:
            bt.width = dp(w)
        bt.bind(on_release=lambda *_a: self.fire(name, args))
        return bt

    def fire(self, name, args):
        if name == "tab":                                      # pencere içi gezinme
            return self.reload(tab=args[0], sel=args[1] if len(args) > 1 else None)
        if name == "sel":
            return self.reload(sel=args[0] if args else None)
        if name == "close":
            return self.dismiss()
        if name == "ask":                                      # yazı ister: [istek, başlık, ilk değer]
            return self._ask(*args)
        r = self.game.do43("mv", self.kind, name, *args)
        if r == "close!":
            return self.dismiss()
        if isinstance(r, list) and r and r[0] == "place":      # yapı yerleştirme: pencere kapanır
            return self.dismiss()
        self.reload()

    def _ask(self, name, title, val=""):
        from .panels import BasePanel  # noqa: F401
        from kivy.uix.modalview import ModalView
        from kivy.uix.textinput import TextInput
        m = ModalView(size_hint=(None, None), size=(dp(420), dp(170)), background=ui_path("ui_panel_wood"), border=(24, 24, 24, 24))
        bx = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))
        bx.add_widget(_lbl("[b]%s[/b]" % title, 28, 16, GOLD))
        ti = TextInput(text=val, multiline=False, font_size=sp(17), size_hint_y=None, height=dp(44))
        bx.add_widget(ti)
        ok = IconButton("check", "Tamam", kind="green", size_hint_y=None, height=dp(44))
        ok.bind(on_release=lambda *a: (m.dismiss(), self.game.do43("mv", self.kind, name, ti.text.strip()[:24]), self.reload()))
        bx.add_widget(ok)
        m.add_widget(bx)
        m.open()

    def _row(self, r):
        t = r["t"]
        if t == "h":
            return _lbl("[b]%s[/b]" % r["s"], 32, 16, GOLD)
        if t == "p":
            return note(r["s"])
        if t == "map":
            return MapRow(r, self.fire)
        if t == "btns":
            bx = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(6))
            for q in r["b"]:
                bx.add_widget(self._btn(q, None, 46))
            return bx
        if t == "kv":
            n = 3 if len(r["c"]) != 4 else 2
            gl = GridLayout(cols=n, size_hint_y=None, spacing=dp(6), height=dp(58) * ((len(r["c"]) + n - 1) // n))
            for k, v, bar in r["c"]:
                bx = BoxLayout(orientation="vertical", padding=(dp(10), dp(5)), spacing=dp(3))
                with bx.canvas.before:
                    Color(0, 0, 0, 0.26)
                    rc = Rectangle()
                bx.bind(pos=lambda w, p_, q=rc: setattr(q, "pos", p_), size=lambda w, s_, q=rc: setattr(q, "size", s_))
                bx.add_widget(_lbl("[size=12][color=d8ccb0]%s[/color][/size]\n[b]%s[/b]" % (k, v), None, 15))
                if bar is not None:
                    bx.add_widget(Bar(bar, size_hint_y=None, height=dp(5)))
                gl.add_widget(bx)
            return gl
        # row
        lines = r["s"].count("\n") + 1
        hh = max(50, 20 * lines + 14)
        if len(r["b"]) > 2:
            hh = max(hh, 92)
        bx = BoxLayout(size_hint_y=None, height=dp(hh), spacing=dp(8), padding=(dp(6), dp(3)))
        with bx.canvas.before:
            Color(0, 0, 0, 0.2)
            rc = Rectangle()
        bx.bind(pos=lambda w, p_: setattr(rc, "pos", p_), size=lambda w, s_: setattr(rc, "size", s_))
        tex = texture(self.screen.sprites, r.get("ic"))
        if tex is not None:
            bx.add_widget(Image(texture=tex, size_hint=(None, 1), width=dp(44), fit_mode="contain"))
        mid = BoxLayout(orientation="vertical", spacing=dp(2))
        lb = _lbl(r["s"], None, 13.5)
        lb.bind(size=lambda l, z: setattr(l, "text_size", (z[0], None)),
                texture_size=lambda l, z: setattr(bx, "height", max(dp(hh), z[1] + dp(18))))        # uzun yazı satırı büyütür
        mid.add_widget(lb)
        if r.get("bar") is not None:
            mid.add_widget(Bar(r["bar"], size_hint_y=None, height=dp(5)))
        bx.add_widget(mid)
        bs = r["b"]
        for i in range(0, len(bs), 2) if len(bs) > 2 else (0,):
            part = bs[i:i + 2] if len(bs) > 2 else bs
            if len(bs) > 2:
                col = BoxLayout(orientation="vertical", size_hint_x=None, width=dp(128), spacing=dp(3))
                for q in part:
                    col.add_widget(self._btn(q, 128, 40))
                bx.add_widget(col)
            else:
                for q in part:
                    c = BoxLayout(orientation="vertical", size_hint_x=None, width=dp(136))
                    c.add_widget(Widget())
                    c.add_widget(self._btn(q, 136, 42))
                    c.add_widget(Widget())
                    bx.add_widget(c)
        return bx


def open_view(screen, kind, tab="", sel=None):
    screen.open_panel(ViewPanel(screen, kind, tab, sel))
