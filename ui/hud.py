"""Dokunmatik kontroller ve göstergeler."""

import math

from kivy.graphics import Color, Ellipse, Rectangle, RoundedRectangle, Line
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, NumericProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from game.items import ITEMS


class Joystick(Widget):
    """Sol alt bölgeye dokunulan yerde beliren sanal analog çubuk."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.vec = (0.0, 0.0)
        self._touch = None
        self._center = None
        with self.canvas:
            self._c_base = Color(1, 1, 1, 0.10)
            self.base = Ellipse()
            self._c_knob = Color(1, 1, 1, 0.35)
            self.knob = Ellipse()
        self.bind(pos=self._idle, size=self._idle)

    @property
    def radius(self):
        return dp(58)

    def _home(self):
        return self.x + dp(40) + self.radius, self.y + dp(30) + self.radius

    def _idle(self, *a):
        self._place(*self._home())
        self._knob(*self._home())

    def _place(self, cx, cy):
        r = self.radius
        self._center = (cx, cy)
        self.base.pos = (cx - r, cy - r)
        self.base.size = (2 * r, 2 * r)

    def _knob(self, x, y):
        k = dp(26)
        self.knob.pos = (x - k, y - k)
        self.knob.size = (2 * k, 2 * k)

    def on_touch_down(self, t):
        if self._touch is None and self.collide_point(*t.pos):
            self._touch = t.uid
            self._place(*t.pos)
            self._c_base.a = 0.18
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
            self._touch = None
            self.vec = (0.0, 0.0)
            self._c_base.a = 0.10
            self._idle()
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
    b = HoldButton(text=text, font_size=sp(15), bold=True, background_normal="",
                   background_down="", background_color=(0, 0, 0, 0), **kw)
    with b.canvas.before:
        b._bgc = Color(0.1, 0.12, 0.1, 0.55)
        b._bg = Ellipse()
        Color(1, 1, 1, 0.35)
        b._ring = Line(width=dp(1.2))

    def upd(*a):
        b._bg.pos, b._bg.size = b.pos, b.size
        b._ring.ellipse = (b.x, b.y, b.width, b.height)
    b.bind(pos=upd, size=upd, state=lambda *a: setattr(b._bgc, "a", 0.8 if b.state == "down" else 0.55))
    return b


def flat_button(text, **kw):
    b = Button(text=text, font_size=sp(15), bold=True, background_normal="",
               background_color=(0.2, 0.32, 0.2, 0.92), **kw)
    return b


class StatBars(Widget):
    """Sağlık / Açlık / Susuzluk çubukları."""
    BARS = (("health", "Sağlık", (0.85, 0.2, 0.2)),
            ("hunger", "Açlık", (0.9, 0.6, 0.15)),
            ("thirst", "Susuzluk", (0.25, 0.55, 0.95)),
            ("stamina", "Enerji", (0.95, 0.85, 0.3)),
            ("temp", "Sıcaklık", (0.5, 0.8, 0.5)))

    def __init__(self, **kw):
        super().__init__(**kw)
        self.fills = {}
        self.labels = {}
        with self.canvas:
            Color(0, 0, 0, 0.45)
            self.panel = RoundedRectangle(radius=[dp(8)])
            for key, _, col in self.BARS:
                Color(0.15, 0.15, 0.15, 0.9)
                bg = Rectangle()
                c = Color(*col)
                if key == "temp":
                    self._temp_color = c
                fill = Rectangle()
                self.fills[key] = (bg, fill)
        for key, title, _ in self.BARS:
            lbl = Label(text=title, font_size=sp(11), bold=True, halign="left")
            self.add_widget(lbl)
            self.labels[key] = (lbl, title)
        self.values = {k: 1 for k, _, _ in self.BARS}
        self.bind(pos=self._layout, size=self._layout)

    def _layout(self, *a):
        self.panel.pos, self.panel.size = self.pos, self.size
        pad = dp(8)
        row = (self.height - pad * 2) / len(self.BARS)
        for i, (key, _, _) in enumerate(self.BARS):
            y = self.top - pad - row * (i + 1)
            bg, fill = self.fills[key]
            bx = self.x + dp(78)
            bw = self.width - dp(78) - pad
            bg.pos, bg.size = (bx, y + row * 0.25), (bw, row * 0.5)
            fill.pos = bg.pos
            fill.size = (bw * self.values[key], row * 0.5)
            lbl = self.labels[key][0]
            lbl.pos, lbl.size = (self.x + pad, y), (dp(70), row)
            lbl.text_size = lbl.size
            lbl.valign = "middle"

    def update(self, p, h=None):
        vals = {"health": p.health / 100.0, "hunger": p.hunger / 100, "thirst": p.thirst / 100}
        if h is not None:
            vals["stamina"] = h.stamina / 100
            vals["temp"] = (h.body_temp - 33.0) / 7.0
            lbl = self.labels["temp"][0]
            lbl.text = "%.1f°C" % h.body_temp
            bg, fill = self.fills["temp"]
            t = h.body_temp
            col = (0.35, 0.6, 1.0) if t < 35.6 else ((1.0, 0.45, 0.2) if t > 38.3 else (0.5, 0.8, 0.5))
            self._temp_color.rgb = col
        for key, v in vals.items():
            v = max(0.0, min(1.0, v))
            if abs(v - self.values[key]) > 0.001:
                self.values[key] = v
                bg, fill = self.fills[key]
                fill.size = (bg.size[0] * v, bg.size[1])
            lbl, title = self.labels[key]
            low = v < 0.2 and key != "temp"
            lbl.color = (1, 0.4, 0.4, 1) if low else (1, 1, 1, 1)


class SlotView(ButtonBehavior, FloatLayout):
    """Tek bir eşya yuvası (ikon + miktar)."""
    index = NumericProperty(0)

    def __init__(self, sprites, index=0, **kw):
        super().__init__(**kw)
        self.sprites = sprites
        self.index = index
        self.item = None
        with self.canvas.before:
            self._bgc = Color(0, 0, 0, 0.5)
            self._bg = RoundedRectangle(radius=[dp(6)])
            self._borderc = Color(1, 1, 1, 0.25)
            self._border = Line(width=dp(1))
            self._iconc = Color(1, 1, 1, 0)
            self._icon = Rectangle()
            self._durbgc = Color(0, 0, 0, 0)
            self._durbg = Rectangle()
            self._durc = Color(0.3, 0.9, 0.3, 0)
            self._dur = Rectangle()
        self.count_lbl = Label(font_size=sp(12), bold=True, halign="right", valign="bottom",
                               outline_width=2, outline_color=(0, 0, 0, 1))
        self.add_widget(self.count_lbl)
        self.bind(pos=self._layout, size=self._layout)

    def _layout(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._border.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(6))
        m = self.width * 0.14
        self._icon.pos = (self.x + m, self.y + m)
        self._icon.size = (self.width - 2 * m, self.height - 2 * m)
        self._dur_layout()
        self.count_lbl.pos = (self.x, self.y + dp(1))
        self.count_lbl.size = (self.width - dp(4), self.height)
        self.count_lbl.text_size = self.count_lbl.size

    def _dur_layout(self):
        m = self.width * 0.14
        w = self.width - 2 * m
        self._durbg.pos = (self.x + m, self.y + dp(4))
        self._durbg.size = (w, dp(3))
        self._dur.pos = self._durbg.pos
        self._dur.size = (w * getattr(self, "_dur_ratio", 0), dp(3))

    def set(self, slot, selected=False, highlight=False):
        from game.items import max_durability
        if slot and len(slot) > 2 and max_durability(slot[0]):
            r = slot[2] / float(max_durability(slot[0]))
            self._dur_ratio = r
            self._durbgc.a = 0.7
            self._durc.rgba = (1 - r, 0.3 + 0.6 * r, 0.25, 1) if r > 0 else (0.9, 0.1, 0.1, 1)
            if r == 0:
                self._dur_ratio = 1.0
        else:
            self._dur_ratio = 0
            self._durbgc.a = 0
            self._durc.a = 0
        self._dur_layout()
        if slot:
            self.item = slot[0]
            self._icon.texture = self.sprites.icons[slot[0]]
            self._iconc.a = 1
            self.count_lbl.text = str(slot[1]) if slot[1] > 1 else ""
        else:
            self.item = None
            self._iconc.a = 0
            self.count_lbl.text = ""
        if selected:
            self._borderc.rgba = (1, 0.85, 0.3, 1)
            self._border.width = dp(2)
        elif highlight:
            self._borderc.rgba = (0.5, 0.9, 1, 1)
            self._border.width = dp(2)
        else:
            self._borderc.rgba = (1, 1, 1, 0.25)
            self._border.width = dp(1)
