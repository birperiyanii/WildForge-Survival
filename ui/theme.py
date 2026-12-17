"""v0.3.1 arayüz teması: yazı tipleri, ikonlu yuvarlak/kare düğmeler, plakalar, ayar denetimleri.

Bütün ekranlar (menü, oyun içi HUD, pencereler) aynı ahşap/altın pixel art temayı kullanır;
ui_* görselleri tools/make_ui.py ile üretilir."""

import os

from kivy.core.text import LabelBase
from kivy.graphics import Color, Rectangle, Line
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, StringProperty, NumericProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.slider import Slider
from kivy.uix.widget import Widget

from ui.sprites import ui_path, ROOT

FONT_DIR = os.path.join(ROOT, "assets", "fonts")
TITLE_FONT = os.path.join(FONT_DIR, "Bitter-ExtraBold.ttf")
BRAND_DIR = os.path.join(ROOT, "assets", "branding")
GOLD = (0.98, 0.84, 0.42, 1)
CREAM = (1, 0.96, 0.86, 1)
MUTED = (0.86, 0.78, 0.62, 1)
_fonts_done = False


def register_fonts():
    """Varsayılan yazı tipini (Roboto adı altında) Fira Sans yapar: bütün etiketler etkilenir."""
    global _fonts_done
    if _fonts_done:
        return
    reg = os.path.join(FONT_DIR, "FiraSans-SemiBold.ttf")
    bold = os.path.join(FONT_DIR, "FiraSans-Bold.ttf")
    if os.path.exists(reg) and os.path.exists(bold):
        LabelBase.register(name="Roboto", fn_regular=reg, fn_bold=bold, fn_italic=reg, fn_bolditalic=bold)
    _fonts_done = True


def brand(name):
    return os.path.join(BRAND_DIR, name + ".png")


def title(text, size=26, **kw):
    from ui.i18n import T
    text = T(text)
    kw.setdefault("size_hint_y", None)
    kw.setdefault("height", dp(size * 1.7))
    return Label(text=text, font_name=TITLE_FONT, font_size=sp(size), color=GOLD, outline_width=2,
                 outline_color=(0.16, 0.08, 0.03, 1), **kw)


SHADOW_A = 0.38          # v1.1.1 arayüz gölgesi yoğunluğu (düğmeler ve pencereler)


def add_modal_shadow(mv):
    """v1.1.1: pencerenin (ModalView) arkasına, karartma katmanıyla pencere arasına pencere biçiminde gölge.
    Kivy ModalView tuvali: karartma rengi + dikdörtgen, sonra arka plan rengi + BorderImage. Gölge, arka planın
    rengi ile BorderImage'ın önüne eklenir. Bir kez eklenir; konum/boyut değişince izler."""
    if getattr(mv, "_wf_shadow", None) is not None:
        return
    from kivy.graphics import BorderImage as _BI
    kids = list(mv.canvas.children)
    idx = next((i for i, c in enumerate(kids) if isinstance(c, _BI)), None)
    if idx is None or idx < 1:
        return
    col = Color(0, 0, 0, 0.5)
    sh = _BI(source=mv.background, border=mv.border)
    mv.canvas.insert(idx - 1, sh)
    mv.canvas.insert(idx - 1, col)

    def upd(*a):
        sh.pos = (mv.x + dp(7), mv.y - dp(9))
        sh.size = mv.size
        sh.source = mv.background
    mv.bind(pos=upd, size=upd, background=upd)
    upd()
    mv._wf_shadow = sh


def install_modal_shadows():
    """Bütün pencerelere gölge: ModalView.open ilk açılışta gölgeyi ekler."""
    from kivy.uix.modalview import ModalView
    if getattr(ModalView, "_wf_shadow_patch", False):
        return
    orig = ModalView.open

    def open_(self, *a, **kw):
        try:
            add_modal_shadow(self)
        except Exception:
            pass
        return orig(self, *a, **kw)
    ModalView.open = open_
    ModalView._wf_shadow_patch = True


class IconButton(ButtonBehavior, Widget):
    """İkonlu düğme. kind: round (yuvarlak), act (büyük yuvarlak), square (kare), wood (yatay ahşap)."""
    held = BooleanProperty(False)
    text = StringProperty("")
    icon = StringProperty("")
    font_scale = NumericProperty(1.0)

    BG = {"round": ("ui_round", "ui_round_down"), "act": ("ui_round_act", "ui_round_act_down"),
          "square": ("ui_square", "ui_square"), "wood": ("ui_btn_wood", "ui_btn_wood_down"),
          "green": ("ui_btn", "ui_btn_down"), "red": ("ui_btn_red", "ui_btn_red_down"),
          "sel": ("ui_btn_sel", "ui_btn_down"), "gold": ("ui_btn_gold", "ui_btn_gold_down")}
    FLAT = ("wood", "green", "red", "sel", "gold")
    show = "both"            # v1.0.0: "icon" / "both" / "text" (Ayarlar > Düğme gösterimi; oyun içi düğmeler)

    def set_show(self, mode):
        if mode in ("icon", "both", "text") and mode != self.show:
            self.show = mode
            self._lay()

    def __init__(self, icon="", text="", kind="round", **kw):
        super().__init__(**kw)
        from ui.i18n import T
        text = T(text)                               # v1.1.1 dil (çevirisi yoksa aynen)
        self.kind = kind
        self.icon = icon
        self.text = text
        from kivy.graphics import BorderImage
        with self.canvas.before:                     # v1.1.1 gölge: düğme zeminden ayrışsın
            self._shc = Color(0, 0, 0, SHADOW_A)
            if kind in self.FLAT or kind == "square":
                self._sh = BorderImage(source=ui_path(self.BG[kind][0]), border=(12, 12, 12, 12),
                                       display_border=[dp(9)] * 4)
            else:
                self._sh = Rectangle(source=ui_path(self.BG[kind][0]))
        with self.canvas:
            self._bgc = Color(1, 1, 1, 1)
            if kind in self.FLAT or kind == "square":
                self._bg = BorderImage(source=ui_path(self.BG[kind][0]), border=(12, 12, 12, 12),
                                       display_border=[dp(9)] * 4)
            else:
                self._bg = Rectangle(source=ui_path(self.BG[kind][0]))
            self._icc = Color(1, 1, 1, 1)
            self._ic = Rectangle(source=ui_path("ui_ic_" + icon) if icon else None)
        self.lbl = Label(text=text, bold=True, color=CREAM, outline_width=2, outline_color=(0, 0, 0, 1),
                         halign="center", valign="middle")
        self.add_widget(self.lbl)
        self.bind(pos=self._lay, size=self._lay, font_scale=self._lay, state=self._state, text=self._text, icon=self._seticon)

    def _text(self, *a):
        self.lbl.text = self.text
        self._lay()

    def restyle(self, kind):
        if (kind in self.FLAT) != (self.kind in self.FLAT):
            return
        self.kind = kind
        self._bg.source = ui_path(self.BG[kind][0])
        self._sh.source = self._bg.source

    def _seticon(self, *a):
        self._ic.source = ui_path("ui_ic_" + self.icon) if self.icon else None
        self._lay()

    def _state(self, inst, st):
        self._bg.source = ui_path(self.BG[self.kind][1 if st == "down" else 0])
        self._shadow()
        a = 0 if (self.show == "text" and self.icon and self.text) else 1
        self._icc.rgba = (0.85, 0.95, 0.85, a) if st == "down" else (1, 1, 1, a)

    def on_press(self):
        self.held = True

    def on_release(self):
        self.held = False

    def on_touch_up(self, t):
        if t.grab_current is self:
            self.held = False
        return super().on_touch_up(t)

    def _shadow(self):
        down = self.state == "down"
        off = (dp(1), -dp(1)) if down else (dp(2), -dp(3.5))
        self._sh.pos = (self.x + off[0], self.y + off[1])
        self._sh.size = self.size

    def _lay(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._shadow()
        w, h = self.size
        show = self.show if (self.icon and self.text) else "both"
        self.lbl.opacity = 0 if show == "icon" else 1
        self._icc.a = 0 if show == "text" else 1
        has_text = bool(self.text) and show != "icon"
        if show == "text":                           # yalnız yazı: ortada, büyük
            self._ic.size = (0, 0)
            self.lbl.pos, self.lbl.size = (self.x + dp(4), self.y)
            self.lbl.size = (w - dp(8), h)
            self.lbl.font_size = max(sp(10), min(h * (0.24 if self.kind not in self.FLAT else 0.4), sp(18))) * \
                self.font_scale
            self.lbl.text_size = self.lbl.size
            return
        if self.kind in self.FLAT:
            s = min(h * 0.62, dp(30))
            self._ic.size = (s, s) if self.icon else (0, 0)
            self._ic.pos = (self.x + dp(10) if has_text else self.center_x - s / 2, (self.y + self.height / 2.0) - s / 2)
            self.lbl.pos = (self.x + (s + dp(14) if self.icon else 0), self.y)
            self.lbl.size = (w - (s + dp(18) if self.icon else 0), h)
            self.lbl.font_size = max(sp(11), min(h * 0.36, sp(17))) * self.font_scale
            # v0.5.1: yazı tek satıra sığmıyorsa önce küçülür (en çok %35); yine sığmazsa iki satıra kayar
            if self.text and self.lbl.width > 10:
                self.lbl.text_size = (None, None)
                self.lbl.texture_update()
                avail = self.lbl.width - dp(10)
                tw = self.lbl.texture_size[0]
                if tw > avail > 0:
                    self.lbl.font_size = max(self.lbl.font_size * 0.65, self.lbl.font_size * avail / tw)
        else:
            s = min(w, h) * (0.42 if has_text else 0.52)
            iy = self.y + h * (0.42 if has_text else 0.5) - (0 if has_text else s / 2)
            self._ic.size = (s, s) if self.icon else (0, 0)
            self._ic.pos = ((self.x + self.width / 2.0) - s / 2, iy if has_text else iy)
            self.lbl.font_size = max(sp(9), h * (0.135 if self.kind != "act" else 0.12)) * self.font_scale
            self.lbl.size = (w, h * 0.3)
            self.lbl.pos = (self.x, self.y + h * (0.14 if self.kind != "square" else 0.04))
        self.lbl.text_size = self.lbl.size


class Plate(Label):
    """Koyu ahşap plaka üzerinde yazı (gün/saat, koordinat, durum)."""

    def __init__(self, **kw):
        kw.setdefault("markup", True)
        kw.setdefault("color", CREAM)
        kw.setdefault("halign", "center")
        kw.setdefault("valign", "middle")
        kw.setdefault("outline_width", 1)
        kw.setdefault("outline_color", (0, 0, 0, 1))
        super().__init__(**kw)
        from kivy.graphics import BorderImage
        with self.canvas.before:
            Color(1, 1, 1, 0.94)
            self._bi = BorderImage(source=ui_path("ui_plate"), border=(12, 12, 12, 12), display_border=[dp(8)] * 4)
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        self._bi.pos, self._bi.size = self.pos, self.size
        self.text_size = (self.width - dp(10), self.height)
        if getattr(self, "base_fs", None):
            self.fit()

    def fit(self):
        """v0.5.0: en uzun satır plakaya sığmıyorsa yazı küçültülür (satır kaydırılıp kesilmesin)."""
        base = getattr(self, "base_fs", None)
        if not base or self.width < 10:
            return
        self.font_size = base
        self.text_size = (None, None)
        self.texture_update()
        avail = self.width - dp(14)
        if self.texture_size[0] > avail:
            self.font_size = max(base * 0.6, base * avail / float(self.texture_size[0]))
        self.text_size = (self.width - dp(10), self.height)


class WoodSlider(Slider):
    def __init__(self, **kw):
        kw.setdefault("cursor_image", ui_path("ui_round"))
        kw.setdefault("cursor_disabled_image", ui_path("ui_round_down"))
        kw.setdefault("background_horizontal", ui_path("ui_input"))
        kw.setdefault("cursor_size", (dp(30), dp(30)))
        kw.setdefault("background_width", dp(22))
        kw.setdefault("border_horizontal", (0, 12, 0, 12))
        super().__init__(**kw)


def setting_row(label, widget, icon=None, value_text=None, height=50):
    """Ayar satırı: [ikon] Etiket ............ denetim [değer]"""
    from ui.i18n import T
    label = T(label)
    row = BoxLayout(size_hint_y=None, height=dp(height), spacing=dp(10), padding=(dp(6), 0))
    if icon:
        ic = Widget(size_hint_x=None, width=dp(30))
        with ic.canvas:
            Color(1, 1, 1, 1)
            r = Rectangle(source=ui_path("ui_ic_" + icon))
        ic.bind(pos=lambda w, v, r=r: setattr(r, "pos", (w.x, (w.y + w.height / 2.0) - dp(14))),
                size=lambda w, v, r=r: setattr(r, "size", (dp(28), dp(28))))
        row.add_widget(ic)
    lb = Label(text=label, size_hint_x=0.36, halign="left", valign="middle", color=CREAM, font_size=sp(15))
    lb.bind(size=lambda l, s: setattr(l, "text_size", s))
    row.add_widget(lb)
    row.add_widget(widget)
    if value_text is not None:
        row.add_widget(value_text)
    return row


def outline_rect(widget, rgba=(1, 0.85, 0.3, 1), width=1.6):
    with widget.canvas.after:
        c = Color(*rgba)
        ln = Line(rectangle=(0, 0, 0, 0), width=width, dash_length=dp(6), dash_offset=dp(4))

    def upd(*a):
        ln.rectangle = (widget.x, widget.y, widget.width, widget.height)
    widget.bind(pos=upd, size=upd)
    upd()
    return c, ln
