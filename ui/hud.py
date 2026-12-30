"""Dokunmatik kontroller ve göstergeler (0.0.6 Beta pixel art teması)."""

import math

from kivy.graphics import Color, Rectangle, BorderImage, Line
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, NumericProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from .sprites import ui_path

PANEL_BORDER = (24, 24, 24, 24)      # 3× büyütülmüş 9 dilim kenarı (kaynak pikseli)
BTN_BORDER = (12, 12, 12, 12)
TEXT_DARK = (0.22, 0.14, 0.08, 1)
TEXT_LIGHT = (1, 0.97, 0.88, 1)


def panel_bg(widget, name="ui_panel", border=PANEL_BORDER):
    """Bir widget'ın arkasına pixel çerçeve çizer."""
    with widget.canvas.before:
        Color(1, 1, 1, 1)
        bi = BorderImage(source=ui_path(name), border=border, display_border=[dp(16)] * 4)

    def upd(*a):
        bi.pos, bi.size = widget.pos, widget.size
    widget.bind(pos=upd, size=upd)
    upd()
    return bi


class Joystick(Widget):
    """Sol alt bölgeye dokunulan yerde beliren sanal analog çubuk."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.vec = (0.0, 0.0)
        self._touch = None
        self._center = None
        with self.canvas:
            self._c_base = Color(1, 1, 1, 0.45)
            self.base = Rectangle(source=ui_path("ui_round"))
            self._c_knob = Color(1, 1, 1, 0.85)
            self.knob = Rectangle(source=ui_path("ui_round"))
        self.bind(pos=self._idle, size=self._idle)

    @property
    def radius(self):
        return dp(56)

    def _home(self):
        return self.x + dp(36) + self.radius, self.y + dp(24) + self.radius

    def _idle(self, *a):
        self._place(*self._home())
        self._knob(*self._home())

    def _place(self, cx, cy):
        r = self.radius
        self._center = (cx, cy)
        self.base.pos = (cx - r, cy - r)
        self.base.size = (2 * r, 2 * r)

    def _knob(self, x, y):
        k = dp(24)
        self.knob.pos = (x - k, y - k)
        self.knob.size = (2 * k, 2 * k)

    def _stale(self):
        """Takip edilen parmak artık ekranda değilse (dokunuş başka pencereye gitti) bırak."""
        if self._touch is None:
            return False
        from kivy.base import EventLoop
        return not any(getattr(t, "uid", None) == self._touch for t in EventLoop.touches)

    def reset(self):
        """Çubuğu bırak: pencere açılınca ya da dokunuş kaybolunca takılı kalmasın."""
        self._touch = None
        self.vec = (0.0, 0.0)
        self._c_base.a = 0.45
        self._idle()

    def on_touch_down(self, t):
        if self._touch is not None and self._stale():
            self.reset()
        if self._touch is None and self.collide_point(*t.pos):
            self._touch = t.uid
            t.grab(self)                      # parmak kalkınca pencere açık olsa bile haber al
            self._place(*t.pos)
            self._c_base.a = 0.7
            self._update(t)
            return True
        return False

    def on_touch_move(self, t):
        if t.uid == self._touch:
            self._update(t)
            return True
        return False

    def on_touch_up(self, t):
        if t.uid == self._touch:
            if t.grab_current is self:
                t.ungrab(self)
            self.reset()
            return True
        return False

    def _update(self, t):
        cx, cy = self._center
        dx, dy = t.x - cx, t.y - cy
        d = math.hypot(dx, dy)
        r = self.radius
        if d > r:
            dx, dy = dx / d * r, dy / d * r
        self._knob(cx + dx, cy + dy)
        self.vec = (dx / r, dy / r)


class HoldButton(Button):
    held = BooleanProperty(False)

    def on_press(self):
        self.held = True

    def on_release(self):
        self.held = False


def round_button(text, **kw):
    opts = dict(font_size=sp(13), bold=True, background_normal=ui_path("ui_round"),
                background_down=ui_path("ui_round"), border=(0, 0, 0, 0), color=TEXT_LIGHT,
                outline_width=1, outline_color=(0, 0, 0, 1), halign="center")
    opts.update(kw)
    b = HoldButton(text=text, **opts)
    b.bind(state=lambda inst, st: setattr(inst, "background_color", (0.7, 0.95, 0.7, 1) if st == "down" else (1, 1, 1, 1)))
    return b


def flat_button(text, style="green", **kw):
    name = {"green": "ui_btn", "red": "ui_btn_red", "wood": "ui_btn_wood"}.get(style, "ui_btn")
    opts = dict(font_size=sp(15), bold=True, background_normal=ui_path(name),
                background_down=ui_path(name + "_down"), background_disabled_normal=ui_path(name + "_down"),
                border=BTN_BORDER, color=TEXT_LIGHT, outline_width=1, outline_color=(0, 0, 0, 1),
                halign="center")
    opts.update(kw)
    b = Button(text=text, **opts)
    b.bind(disabled=lambda inst, v: setattr(inst, "color", (0.7, 0.7, 0.7, 1) if v else TEXT_LIGHT))
    return b


class Bar(Widget):
    """Tek bir pixel çerçeveli gösterge çubuğu."""
    value = NumericProperty(1.0)

    def __init__(self, color, **kw):
        super().__init__(**kw)
        from .sprites import _theme_file
        fr = _theme_file("ui_bar_frame")           # v1.0.0.3.6 Fantezi teması: Pixel UI pack 3 çerçevesi
        self._themed = bool(fr)
        with self.canvas:
            Color(0.08, 0.06, 0.05, 0 if fr else 1)
            self._frame = Rectangle()
            Color(0.2, 0.16, 0.13, 1)
            self._bg = Rectangle()
            self._fc = Color(*color)
            self._fill = Rectangle()
            Color(1, 1, 1, 0.22)
            self._shine = Rectangle()
            if fr:
                Color(1, 1, 1, 1)
                self._bframe = BorderImage(source=fr, border=(3, 7, 3, 7))
        self.bind(pos=self._lay, size=self._lay, value=self._lay)

    def set_color(self, rgb):
        self._fc.rgb = rgb

    def _lay(self, *a):
        p = dp(2)
        self._frame.pos, self._frame.size = self.pos, self.size
        if self._themed:
            self._bframe.pos, self._bframe.size = self.pos, self.size
            p = dp(3)
            ix = dp(7)
            self._bg.pos = (self.x + ix, self.y + p)
            self._bg.size = (max(0, self.width - 2 * ix), self.height - 2 * p)
            w = max(0.0, min(1.0, self.value)) * max(0, self.width - 2 * ix)
            self._fill.pos = self._bg.pos
            self._fill.size = (w, self.height - 2 * p)
            self._shine.pos = (self.x + ix, (self.y + self.height) - p - dp(2))
            self._shine.size = (w, dp(2))
            return
        self._bg.pos = (self.x + p, self.y + p)
        self._bg.size = (self.width - 2 * p, self.height - 2 * p)
        w = max(0.0, min(1.0, self.value)) * (self.width - 2 * p)
        self._fill.pos = self._bg.pos
        self._fill.size = (w, self.height - 2 * p)
        self._shine.pos = (self.x + p, (self.y + self.height) - p - dp(2))
        self._shine.size = (w, dp(2))


class StatBars(BoxLayout):
    """Sağlık / Açlık / Susuzluk / Enerji / Sıcaklık (ikonlu satırlar)."""
    ROWS = (("health", (0.86, 0.2, 0.24)), ("hunger", (0.92, 0.58, 0.2)),
            ("thirst", (0.26, 0.56, 0.96)), ("stamina", (0.95, 0.82, 0.25)), ("temp", (0.5, 0.8, 0.5)))

    def __init__(self, sprites, **kw):
        super().__init__(orientation="vertical", padding=(dp(12), dp(10)), spacing=dp(3), **kw)
        panel_bg(self, "ui_panel_dark")
        self.bars = {}
        self.temp_lbl = None
        for key, col in self.ROWS:
            row = BoxLayout(spacing=dp(6))
            ic = Widget(size_hint_x=None, width=dp(18))
            with ic.canvas:
                Color(1, 1, 1, 1)
                from ui.v1037_bars import stat_texture
                r = Rectangle(texture=stat_texture(key) or sprites.hud[key])
            r.size = (dp(18), dp(18))

            def put(w, *a, r=r):
                r.pos = (w.x, w.y + (w.height - dp(18)) / 2.0)
            ic.bind(pos=put, size=put)
            row.add_widget(ic)
            bar = Bar(col)
            row.add_widget(bar)
            if key == "temp":
                self.temp_lbl = Label(text="37.0°", font_size=sp(11), bold=True, size_hint_x=None, width=dp(42),
                                      color=TEXT_LIGHT)
                row.add_widget(self.temp_lbl)
            self.bars[key] = bar
            self.add_widget(row)

    def update(self, p, h=None):
        b = self.bars
        b["health"].value = p.health / 100.0
        b["hunger"].value = p.hunger / 100.0
        b["thirst"].value = p.thirst / 100.0
        if h is not None:
            b["stamina"].value = h.stamina / 100.0
            b["temp"].value = (h.body_temp - 33.0) / 7.0
            t = h.body_temp
            b["temp"].set_color((0.35, 0.6, 1.0) if t < 35.6 else ((1.0, 0.45, 0.2) if t > 38.3 else (0.5, 0.8, 0.5)))
            self.temp_lbl.text = "%.1f°" % t


class BagSlot(ButtonBehavior, Widget):
    """v0.5.1 düzeltme: hızlı erişim çubuğunun 10. yuvası (Çanta). Diğer yuvalarla aynı yuva zemini, ortada
    büyük çanta simgesi, altta yuvanın içine sığan "Çanta" yazısı (çerçeveye taşmaz)."""

    def __init__(self, sprites, icon="bag", text="Çanta", **kw):
        super().__init__(**kw)
        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg = Rectangle(texture=sprites.ui["ui_slot"])
            self._ic = Rectangle(source=ui_path("ui_ic_" + icon))
            self._ac = Color(1, 0.85, 0.3, 0)               # etkin (ör. inşa modu açık) çerçevesi
            self._act = Line(width=1.6)
            self._dc = Color(0, 0, 0, 0)
            self._dn = Rectangle()
        self.lbl = Label(text=text, bold=True, color=(0.96, 0.92, 0.84, 1), halign="center", valign="middle",
                         outline_width=1, outline_color=(0, 0, 0, 1))
        self.add_widget(self.lbl)
        self.text = text
        self.bind(pos=self._lay, size=self._lay, state=self._st)

    def set_active(self, on):
        self._ac.a = 1 if on else 0

    def _st(self, *a):
        self._dc.rgba = (0, 0, 0, 0.25 if self.state == "down" else 0)

    def _lay(self, *a):
        w, h = self.size
        self._bg.pos, self._bg.size = self.pos, self.size
        self._dn.pos, self._dn.size = self.pos, self.size
        # v1.0.0.3.4: simge yuvanın üst kısmında tam ortada, yazı altta yuvanın içinde (taşmaz)
        s = min(w, h) * 0.5
        self._ic.size = (s, s)
        self._ic.pos = ((self.x + self.width / 2.0) - s / 2.0, self.y + h * 0.34)
        self._act.rectangle = (self.x + 2, self.y + 2, w - 4, h - 4)
        self.lbl.size = (w * 0.9, h * 0.26)
        self.lbl.pos = ((self.x + self.width / 2.0) - w * 0.45, self.y + h * 0.07)
        self.lbl.font_size = max(1, min(h * 0.19, w * 0.9 / 4.4))
        self.lbl.text_size = self.lbl.size


class SlotView(ButtonBehavior, FloatLayout):
    """Tek bir eşya yuvası (ikon + miktar + dayanıklılık)."""
    index = NumericProperty(0)

    def __init__(self, sprites, index=0, **kw):
        super().__init__(**kw)
        self.sprites = sprites
        self.index = index
        self.item = None
        self._dur_ratio = 0
        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg = Rectangle(texture=sprites.ui["ui_slot"])
            self._iconc = Color(1, 1, 1, 0)
            self._icon = Rectangle()
            self._durbgc = Color(0, 0, 0, 0)
            self._durbg = Rectangle()
            self._durc = Color(0.3, 0.9, 0.3, 0)
            self._dur = Rectangle()
            self._rarc = Color(1, 1, 1, 0)        # v0.3.0: nadirlik şeridi
            self._rar = Rectangle()
        with self.canvas.after:                   # 1.0.0.4.3: ürün kalitesi yıldızı
            self._qc = Color(1, 1, 1, 0)
            self._qr = Rectangle()
            Color(1, 1, 1, 1)
        self.count_lbl = Label(font_size=sp(12), bold=True, halign="right", valign="bottom",
                               outline_width=2, outline_color=(0, 0, 0, 1))
        self.add_widget(self.count_lbl)
        self.bind(pos=self._layout, size=self._layout)
        self.bind(pos=self._q_layout, size=self._q_layout)

    def _q_layout(self, *a):
        s = self.height * 0.3
        self._qr.pos, self._qr.size = (self.x + s * 0.2, (self.y + self.height) - s * 1.2), (s, s)

    def _layout(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        m = self.width * 0.16
        s = self.width - 2 * m
        self._icon.pos = (self.x + m, self.y + m)
        self._icon.size = (s, s)
        self._dur_layout()
        self.count_lbl.pos = (self.x, self.y + dp(2))
        self.count_lbl.size = (self.width - dp(5), self.height)
        self.count_lbl.text_size = self.count_lbl.size

    def _dur_layout(self):
        m = self.width * 0.16
        w = self.width - 2 * m
        self._rar.pos = (self.x + m, self.y + self.height - m * 0.8)
        self._rar.size = (self.width - 2 * m, dp(3))
        self._durbg.pos = (self.x + m, self.y + dp(5))
        self._durbg.size = (w, dp(3))
        self._dur.pos = self._durbg.pos
        self._dur.size = (w * self._dur_ratio, dp(3))

    def set(self, slot, selected=False, highlight=False):
        from game.items import ITEMS, max_durability
        meta = slot[3] if slot and len(slot) > 3 and isinstance(slot[3], dict) else {}
        rar = meta.get("r", 0)
        if rar >= 1:
            from game.equipment import RARITY
            c = RARITY[rar]["color"]
            self._rarc.rgba = (c[0], c[1], c[2], 1)
        else:
            self._rarc.a = 0
        if slot and len(slot) > 2 and max_durability(slot[0]) and not ITEMS[slot[0]].get("nobar"):
            r = min(1.0, slot[2] / float(meta.get("md") or max_durability(slot[0])))
            self._dur_ratio = r if r > 0 else 1.0
            self._durbgc.a = 0.8
            self._durc.rgba = (1 - r, 0.3 + 0.6 * r, 0.25, 1) if r > 0 else (0.9, 0.1, 0.1, 1)
        else:
            self._dur_ratio = 0
            self._durbgc.a = 0
            self._durc.a = 0
        q = meta.get("q")
        self._qc.a = 1 if q else 0
        if q:
            self._qr.texture = self.sprites.tex.get("ev_q%d" % q)
        self._dur_layout()
        if slot:
            self.item = slot[0]
            self._icon.texture = self.sprites.icon(slot[0])
            self._iconc.a = 1
            self.count_lbl.text = str(slot[1]) if slot[1] > 1 else ("dolu" if slot[0] == "saddle_chest" and any(
                meta.get("storage") or ()) else "")
        else:
            self.item = None
            self._iconc.a = 0
            self.count_lbl.text = ""
        self._bg.texture = self.sprites.ui["ui_slot_sel" if (selected or highlight) else "ui_slot"]
