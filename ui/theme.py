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


class _Col(list):
    """v1.0.0.3.7: temaya göre yerinde değişen renk. Bütün modüller aynı nesneyi kullandığı için tema değişince
    sonradan kurulan her yazı yeni rengi alır (Kivy rengi kopyalar)."""


GOLD = _Col((0.98, 0.84, 0.42, 1))
CREAM = _Col((1, 0.96, 0.86, 1))
MUTED = _Col((0.86, 0.78, 0.62, 1))
BTN_TXT = _Col((1, 0.96, 0.86, 1))         # düğme üstündeki yazı (temanın düğme rengine göre)
TITLE_TXT = _Col((0.98, 0.84, 0.42, 1))    # çerçeve üstündeki başlık
BANNER_TXT = _Col((0.98, 0.84, 0.42, 1))   # başlık bandının yazısı
HUD_CREAM = (1, 0.96, 0.86, 1)             # oyun dünyasının üstündeki yazılar temadan bağımsız (açık + koyu gölge)
PAL = {}
_fonts_done = False


def _f(c):
    return (c[0] / 255.0, c[1] / 255.0, c[2] / 255.0, 1)


def apply_palette(theme=None, mode=None):
    """v1.0.0.3.7: seçili tema ve modun yazı renklerini uygular (dokular assets/themes/t37_*)."""
    from ui.v1037_palette import palette, DEFAULT_THEME, DEFAULT_MODE, text_on
    p = palette(theme or DEFAULT_THEME, mode or DEFAULT_MODE)
    PAL.clear()
    PAL.update(p)
    CREAM[:] = _f(p["txt"])
    MUTED[:] = _f(p["muted"])
    GOLD[:] = _f(p["accent_txt"])
    BTN_TXT[:] = _f(p["btn_txt"])
    TITLE_TXT[:] = _f(p["title"])
    BANNER_TXT[:] = _f(p["banner_txt"])
    PAL["kind_txt"] = {k: _f(text_on(p[c])) for k, c in (
        ("wood", "btn"), ("green", "green"), ("red", "red"), ("blue", "blue"), ("amber", "gold"),
        ("gold", "gold"), ("sel", "sel"), ("round", "btn"), ("square", "btn"), ("act", "sel"))}
    return p


def kind_txt(kind):
    """Düğme türünün yazı rengi (zemin açıksa koyu, koyuysa açık)."""
    return PAL.get("kind_txt", {}).get(kind, BTN_TXT)


def _is_dark(c):
    try:
        return (c[0] * 0.299 + c[1] * 0.587 + c[2] * 0.114) < 0.5
    except Exception:
        return False


_LABEL_PATCHED = [False]


def patch_labels():
    """v1.0.0.3.7 yazı kuralı: koyu yazıya koyu dış hat çizilmez (bulanık durur); açık yazı koyu gölgesini korur."""
    if _LABEL_PATCHED[0]:
        return
    _LABEL_PATCHED[0] = True
    orig = Label.__init__

    def _fix(lbl, *a):
        if getattr(lbl, "_wf_busy", False):
            return
        lbl._wf_busy = True
        try:
            if _is_dark(lbl.color) and lbl.outline_width and _is_dark(lbl.outline_color):
                lbl._wf_ow = lbl.outline_width
                lbl.outline_width = 0
            elif getattr(lbl, "_wf_ow", None) and not _is_dark(lbl.color):
                lbl.outline_width = lbl._wf_ow
                lbl._wf_ow = None
        finally:
            lbl._wf_busy = False

    def __init__(self, **kw):
        orig(self, **kw)
        _fix(self)
        self.fbind("color", _fix)
        self.fbind("outline_width", _fix)
        self.fbind("outline_color", _fix)

    Label.__init__ = __init__


def register_fonts():
    """Varsayılan yazı tipini (Roboto adı altında) Fira Sans yapar: bütün etiketler etkilenir."""
    global _fonts_done
    if _fonts_done:
        return
    reg = os.path.join(FONT_DIR, "FiraSans-Bold.ttf")             # v1.0.0.3.7: bütün yazılar Fira Sans Bold
    bold = os.path.join(FONT_DIR, "FiraSans-Bold.ttf")
    if os.path.exists(reg) and os.path.exists(bold):
        LabelBase.register(name="Roboto", fn_regular=reg, fn_bold=bold, fn_italic=reg, fn_bolditalic=bold)
    _fonts_done = True
    patch_labels()


def brand(name):
    return os.path.join(BRAND_DIR, name + ".png")


def _ui_click(kind="click"):
    """v1.0.0.3.6: düğme sesi (uygulama yoksa ya da test ortamında sessiz)."""
    try:
        from kivy.app import App
        app = App.get_running_app()
        if app is not None and hasattr(app, "play_ui"):
            app.play_ui(kind)
    except Exception:
        pass


def title(text, size=26, **kw):
    kw.setdefault("size_hint_y", None)
    kw.setdefault("height", dp(size * 1.7))
    return Label(text=text, font_name=TITLE_FONT, font_size=sp(size), color=GOLD, outline_width=2,
                 outline_color=(0.16, 0.08, 0.03, 1), **kw)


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
        self.kind = kind
        self.icon = icon
        self.text = text
        from kivy.graphics import BorderImage
        with self.canvas:
            self._bgc = Color(1, 1, 1, 1)
            if kind in self.FLAT or kind == "square":
                self._bg = BorderImage(source=ui_path(self.BG[kind][0]), border=(12, 12, 12, 12),
                                       display_border=[dp(9)] * 4)
            else:
                self._bg = Rectangle(source=ui_path(self.BG[kind][0]))
            self._icc = Color(1, 1, 1, 1)
            self._ic = Rectangle(source=ui_path("ui_ic_" + icon) if icon else None)
        self.lbl = Label(text=text, bold=True, color=kind_txt(kind), outline_width=2,
                         outline_color=(0.12, 0.08, 0.06, 1), halign="center", valign="middle")
        self.add_widget(self.lbl)
        self.bind(pos=self._lay, size=self._lay, font_scale=self._lay, state=self._state, text=self._text, icon=self._seticon)
        self.bind(disabled=self._on_disabled)
        _register_hover(self)

    # ------------------------------------------------------------ v1.0.0.3.5 (v1.0.1 §7) düğme durumları
    def _tint(self, rgba):
        self._bgc.rgba = rgba

    def _on_disabled(self, *a):
        self._tint((0.55, 0.55, 0.55, 0.6) if self.disabled else (1, 1, 1, 1))
        self.lbl.color = (0.75, 0.72, 0.66, 0.8) if self.disabled else kind_txt(self.kind)

    def set_hover(self, on):
        if self.disabled or self.state == "down":
            return
        self._tint((1.12, 1.08, 0.95, 1) if on else (1, 1, 1, 1))

    def flash(self, kind="success", dur=0.45):
        """Başarılı (yeşil) ya da hatalı (kırmızı) işlem geri bildirimi; kısa süre sonra normale döner."""
        from kivy.clock import Clock as _Clock
        self._tint((0.65, 1.0, 0.65, 1) if kind == "success" else (1.0, 0.55, 0.5, 1))
        _Clock.schedule_once(lambda dt: self._on_disabled(), dur)

    def _text(self, *a):
        from ui.v1037_palette import text_on
        bgk = {"wood": "btn", "round": "btn", "square": "btn", "green": "sel", "sel": "sel", "gold": "sel",
               "act": "sel", "red": "red"}.get(self.kind, "btn")
        self.lbl.text = adapt_markup(self.text, PAL.get(bgk))
        self._lay()

    def restyle(self, kind):
        if (kind in self.FLAT) != (self.kind in self.FLAT):
            return
        self.kind = kind
        self._bg.source = ui_path(self.BG[kind][0])
        if not self.disabled:
            self.lbl.color = kind_txt(kind)

    def _seticon(self, *a):
        self._ic.source = ui_path("ui_ic_" + self.icon) if self.icon else None
        self._lay()

    def _state(self, inst, st):
        self._bg.source = ui_path(self.BG[self.kind][1 if st == "down" else 0])
        a = 0 if (self.show == "text" and self.icon and self.text) else 1
        self._icc.rgba = (0.85, 0.95, 0.85, a) if st == "down" else (1, 1, 1, a)

    def on_press(self):
        self.held = True

    def on_release(self):
        self.held = False
        _ui_click()

    def on_touch_up(self, t):
        if t.grab_current is self:
            self.held = False
        return super().on_touch_up(t)

    def _lay(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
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


import re as _re
_MC = _re.compile(r"\[color=#?([0-9a-fA-F]{6})\]")


def adapt_markup(text, bg=None):
    """v1.0.0.3.7: açık temada (Klasik, Gündüz) koyu zemin için seçilmiş açık [color] renkleri koyulaştırılır,
    böylece plaka ve düğme yazıları okunur kalır. bg: zeminin rengi (verilmezse temanın iç rengi)."""
    bg = bg or PAL.get("inner")
    if not bg or not text or "[color" not in text:
        return text
    light_bg = (bg[0] * 299 + bg[1] * 587 + bg[2] * 114) / 1000.0 > 150
    if not light_bg:
        return text

    def fix(m):
        h = m.group(1)
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        if (r * 299 + g * 587 + b * 114) / 1000.0 < 120:
            return m.group(0)
        mx = max(r, g, b) or 1
        k = 0.42 * 255.0 / mx
        return "[color=%02x%02x%02x]" % (int(r * k * 0.95), int(g * k * 0.95), int(b * k * 0.95))
    return _MC.sub(fix, text)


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
        self.bind(pos=self._u, size=self._u, text=self._adapt)
        self._adapt()

    def _adapt(self, *a):
        t = adapt_markup(self.text, PAL.get("sub"))
        if t != self.text:
            self.text = t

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
    row = BoxLayout(size_hint_y=None, height=dp(height), spacing=dp(10), padding=(dp(6), 0))
    from ui.i18n import t as _t
    row.search_text = label + " " + _t(label)    # v1.0.0.3.4: Ayarlar araması (her iki dilde)
    label = _t(label)
    if icon:
        ic = Widget(size_hint_x=None, width=dp(30))
        with ic.canvas:
            Color(1, 1, 1, 1)
            r = Rectangle(source=ui_path("ui_ic_" + icon))
        ic.bind(pos=lambda w, v, r=r: setattr(r, "pos", (w.x, (w.y + w.height / 2.0) - dp(14))),
                size=lambda w, v, r=r: setattr(r, "size", (dp(28), dp(28))))
        row.add_widget(ic)
    lb = Label(text=label, size_hint_x=0.42, halign="left", valign="middle", color=CREAM, font_size=sp(15))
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


def ui_k():
    """v1.0.0.3.4: Arayüz boyutu ayarı tam ekran tasarımlarda (menüler, dünya oluşturma, pencereler) pencereyi
    küçültür; %100 üstü ekrana sığan en büyük boyutta kalır. Bütün ekranlar aynı değeri kullanır."""
    try:
        from kivy.app import App as _A
        v = float(_A.get_running_app().settings.get("ui_scale", 1.0))
    except Exception:
        v = 1.0
    return max(0.6, min(1.0, v))


def text_k():
    try:
        from kivy.app import App as _A
        return float(_A.get_running_app().settings.get("text_scale", 1.0))
    except Exception:
        return 1.0



def install_tap_focus():
    """v1.0.0.3.4: yazı kutusuna TEK dokunuş klavyeyi açar.
    Android'de dokunuş kaydırılabilir listede gecikmeli iletildiğinde ya da ikinci (yinelenen) dokunuş kalkarken
    odak bazen hemen düşüyordu; kutuya basılı tutmak gerekiyordu. Kutunun üstünde başlayıp üstünde biten,
    kaydırma olmayan her dokunuşta kutu odaklanır (klavye açılır)."""
    from kivy.clock import Clock
    from kivy.metrics import dp as _dp
    from kivy.uix.textinput import TextInput
    if getattr(TextInput, "_wf_tap_focus", False):
        return
    TextInput._wf_tap_focus = True
    orig_down, orig_up = TextInput.on_touch_down, TextInput.on_touch_up

    def on_touch_down(self, touch):
        if not self.disabled and self.collide_point(*touch.pos):
            touch.ud["wf_tap_ti"] = self
        return orig_down(self, touch)

    def on_touch_up(self, touch):
        r = orig_up(self, touch)
        if (touch.ud.get("wf_tap_ti") is self and not self.disabled and self.collide_point(*touch.pos)
                and abs(touch.x - touch.ox) < _dp(24) and abs(touch.y - touch.oy) < _dp(24)):
            def _focus(dt, ti=self):
                if not ti.focus and ti.get_root_window() is not None and not ti.disabled:
                    ti.focus = True
            Clock.schedule_once(_focus, 0.05)
            return True
        return r

    TextInput.on_touch_down = on_touch_down
    TextInput.on_touch_up = on_touch_up


# ---------------------------------------------------------------------- v1.0.0.3.5 masaüstü: fare üstündeyken vurgu
import weakref as _weakref
_HOVER = _weakref.WeakSet()
_HOVER_ON = {"bound": False, "last": None}


def _register_hover(btn):
    from kivy.utils import platform as _pf
    if _pf in ("android", "ios"):
        return
    _HOVER.add(btn)
    if not _HOVER_ON["bound"]:
        from kivy.core.window import Window as _W
        _W.bind(mouse_pos=_on_mouse)
        _HOVER_ON["bound"] = True


def _on_mouse(win, pos):
    last = _HOVER_ON["last"]
    last = last() if last is not None else None
    if last is not None and last.get_root_window() is not None and last.collide_point(*last.to_widget(*pos)):
        return
    if last is not None:
        last.set_hover(False)
        _HOVER_ON["last"] = None
    for b in list(_HOVER):
        try:
            if b.get_root_window() is None or b.opacity <= 0:
                continue
            if b.collide_point(*b.to_widget(*pos)):
                b.set_hover(True)
                _HOVER_ON["last"] = _weakref.ref(b)
                return
        except Exception:
            continue
