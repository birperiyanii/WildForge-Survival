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


def apply_palette(theme=None, mode=None, glass=False):
    """v1.0.0.3.7: seçili tema ve modun yazı renklerini uygular (dokular assets/themes/t37_*)."""
    from ui.v1037_palette import palette, DEFAULT_THEME, DEFAULT_MODE, text_on, PERITICK
    if theme == PERITICK and not glass:       # özgün görünüm: özgün yazı renkleri, tema boyaması yok
        PAL.clear()
        PAL["peritick"] = True
        for col, v in ((CREAM, (1, 0.96, 0.86, 1)), (MUTED, (0.86, 0.78, 0.62, 1)), (GOLD, (0.98, 0.84, 0.42, 1)),
                       (BTN_TXT, (1, 0.96, 0.86, 1)), (TITLE_TXT, (0.98, 0.84, 0.42, 1)),
                       (BANNER_TXT, (0.98, 0.84, 0.42, 1))):
            col[:] = list(v)
        PAL["kind_txt"] = {}
        set_regular_font(True)
        return PAL
    set_regular_font(False)
    p = palette(theme or DEFAULT_THEME, mode or DEFAULT_MODE, glass)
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
            elif not lbl.outline_width and not _is_dark(lbl.color) and _light_theme():
                lbl.outline_width, lbl.outline_color = 1, (0, 0, 0, 1)      # 1.0.0.4.4: açık temada açık yazı okunsun
        finally:
            lbl._wf_busy = False

    def __init__(self, **kw):
        orig(self, **kw)
        _fix(self)
        self.fbind("color", _fix)
        self.fbind("outline_width", _fix)
        self.fbind("outline_color", _fix)
        if "disabled_color" not in kw:
            self.disabled_color = self.color
            self.fbind("color", lambda l, c: setattr(l, "disabled_color", c))

    Label.__init__ = __init__
    _patch_inputs()


def _patch_inputs():
    """1.0.0.4.4: tek satırlık yazı kutularında yazı üste yapışmaz; kutunun boyu ne olursa olsun dikeyde ortadadır."""
    from kivy.uix.textinput import TextInput
    orig = TextInput.__init__

    def mid(t, *a):
        if t.multiline or t.height < 10:
            return
        y = max(0, (t.height - t.line_height) / 2.0)
        pl, pr = t.padding[0], t.padding[2]
        new = [max(pl, dp(10)), y, max(pr, dp(6)), y]
        if any(abs(q - w) > 0.5 for q, w in zip(new, t.padding)):
            t.padding = new

    def __init__(self, **kw):
        if "background_normal" not in kw and "background_color" not in kw:      # beyaz Kivy kutusu yerine oyunun kutusu
            from .sprites import ui_path
            kw["background_normal"] = kw["background_active"] = ui_path("ui_input")
            kw.setdefault("border", (12, 12, 12, 12))
            kw.setdefault("foreground_color", (1, 0.95, 0.85, 1))
            kw.setdefault("cursor_color", (1, 0.9, 0.6, 1))
        orig(self, **kw)
        for k in ("size", "font_size", "line_height"):
            self.fbind(k, mid)
        mid(self)

    TextInput.__init__ = __init__


# ---------------------------------------------------------------- 1.0.0.4: açık kalan ekran (oyun) yeni temaya geçer
def theme_state(sprites=None):
    """Tema değişmeden önceki yazı renkleri ve arayüz dokuları (retheme bunları yenileriyle değiştirir)."""
    cols = [("CREAM", CREAM), ("MUTED", MUTED), ("GOLD", GOLD), ("BTN_TXT", BTN_TXT), ("TITLE_TXT", TITLE_TXT),
            ("BANNER_TXT", BANNER_TXT)]
    return {"cols": [(k, tuple(round(x, 3) for x in v)) for k, v in cols],
            "tex": {id(t): (n, t) for n, t in (sprites.ui.items() if sprites is not None else ())}}


def _re_path(src):
    """Eski temanın dosya yolu -> yeni temadaki karşılığı (arayüz dokusu değilse None)."""
    if not isinstance(src, str) or not src:
        return None
    n = os.path.basename(src)
    if not (n.startswith("ui_") and n.endswith(".png")):
        return None
    new = ui_path(n[:-4])
    return new if new != src else None


def retheme(root, old, sprites=None):
    """Yeniden kurulmayan bir ekranın bütün çerçeve, düğme, simge ve yazı renklerini seçili temaya geçirir."""
    now = {"CREAM": CREAM, "MUTED": MUTED, "GOLD": GOLD, "BTN_TXT": BTN_TXT, "TITLE_TXT": TITLE_TXT,
           "BANNER_TXT": BANNER_TXT}

    from kivy.graphics.fbo import Fbo

    def instr(group):
        for ins in list(group.children):
            if hasattr(ins, "children"):
                instr(ins)
            src = getattr(ins, "source", None)
            new = _re_path(src)
            if new:
                ins.source = new
            elif not src and sprites is not None and not isinstance(ins, Fbo):
                t = getattr(ins, "texture", None)
                hit = old["tex"].get(id(t)) if t is not None else None
                if hit is not None and hit[1] is t and hit[0] in sprites.ui:
                    ins.texture = sprites.ui[hit[0]]
    for w in root.walk(restrict=True):
        for cv in (w.canvas.before, w.canvas, w.canvas.after):
            if cv is not None:
                instr(cv)
        for p in ("background_normal", "background_down", "background_disabled_normal", "background_disabled_down",
                  "background_active", "background_horizontal", "cursor_image", "cursor_disabled_image", "source"):
            new = _re_path(getattr(w, p, None))
            if new:
                setattr(w, p, new)
        lb = getattr(w, "lbl", None)
        if isinstance(lb, Label) and hasattr(w, "kind"):
            if not getattr(w, "disabled", False):
                lb.color = kind_txt(w.kind)
        elif isinstance(w, Label) and not getattr(w, "_wf_keep", False):
            c = tuple(round(x, 3) for x in w.color)
            for k, v in old["cols"]:
                if c == v:
                    w.color = list(now[k])
                    break
        if isinstance(w, Plate):
            w._adapt()
    from ui.uicolors import retint
    retint()


def set_regular_font(original):
    """Peritick: özgün yazı tipi (Fira Sans SemiBold); diğer temalar: Fira Sans Bold."""
    reg = os.path.join(FONT_DIR, "FiraSans-SemiBold.ttf" if original else "FiraSans-Bold.ttf")
    bold = os.path.join(FONT_DIR, "FiraSans-Bold.ttf")
    if os.path.exists(reg) and os.path.exists(bold):
        LabelBase.register(name="Roboto", fn_regular=reg, fn_bold=bold, fn_italic=reg, fn_bolditalic=bold)


def register_fonts():
    """Varsayılan yazı tipini (Roboto adı altında) Fira Sans yapar: bütün etiketler etkilenir."""
    global _fonts_done
    if _fonts_done:
        return
    set_regular_font(PAL.get("peritick", False))   # v1.0.0.3.7: bütün yazılar Fira Sans Bold (Peritick: özgün)
    _fonts_done = True
    patch_labels()


def brand(name):
    return os.path.join(BRAND_DIR, name + ".png")


def fit_label(l, lo=0.5):
    """Yazı kutusuna sığmazsa küçülür (en çok lo kadar). Kivy, kutudan uzun yazının yalnız sonunu gösteriyordu
    ("Koleksiyon: 3 / 400 eşya" yerine "eşya"). Yazı ya da kutu değişince yeniden hesaplanır."""
    st = {"base": l.font_size, "busy": False}

    def go(*a):
        w, h = l.size
        if st["busy"] or w < 12 or h < 6:
            return
        st["busy"] = True
        try:
            fs = st["base"]
            for _ in range(14):
                l.font_size = fs
                l.text_size = (w, None)
                l.texture_update()
                if l.texture_size[1] <= h - dp(2) or fs <= st["base"] * lo:
                    break
                fs = max(st["base"] * lo, fs * 0.94)
            l.text_size = (w, h)
        finally:
            st["busy"] = False
    l._wf_fit = go

    def set_base(fs):
        st["base"] = fs
        go()
    l.set_base = set_base
    l.fbind("size", go)
    l.fbind("text", go)
    go()
    return l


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


def _glass_disc():
    from ui.v1043_glass import Disc
    return Disc()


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
    row = False              # 1.0.0.4.4: sol menü düğmesi (simgeler alt alta hizalı); öbürlerinde simge ile yazı birlikte ortalanır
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
                self._disc = _glass_disc()           # 1.0.0.4.3: yuvarlak cam düğmenin merceği
                self._bg = Rectangle(source=ui_path(self.BG[kind][0]))
                self._disc.top()
            self._icc = Color(1, 1, 1, 1)
            self._ic = Rectangle(source=ui_path("ui_ic_" + icon) if icon else None)
        self.lbl = Label(text=text, bold=True, color=kind_txt(kind), outline_width=2,
                         outline_color=(0.12, 0.08, 0.06, 1), halign="center", valign="middle")
        self.lbl._wf_keep = True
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
        if getattr(self, "_disc", None) is not None:
            self._disc.set(self.x, self.y, w, h)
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
            s = min(h * 0.62, dp(30), getattr(self, "_ic44", 1e9))
            self._ic.size = (s, s) if self.icon else (0, 0)
            self._ic.pos = (self.x + dp(10) if has_text else (self.x + self.width / 2.0) - s / 2, (self.y + self.height / 2.0) - s / 2)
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
                    one = 0.5 if " " not in self.text or max(map(len, self.text.split())) > 0.62 * len(self.text) else 0.65
                    self.lbl.font_size = max(self.lbl.font_size * one, self.lbl.font_size * avail / tw)      # uzun kelime ortadan bölünmesin
                    self.lbl.texture_update()
                    tw = self.lbl.texture_size[0]
                top = getattr(self, "_max44", None)            # 1.0.0.4.4: aynı sütundaki düğmelerin yazısı tek boyda
                if top and self.lbl.font_size > top:
                    self.lbl.font_size = top
                    self.lbl.texture_update()
                    tw = self.lbl.texture_size[0]
                if self.icon and has_text and not self.row and tw <= avail:
                    x0 = self.x + max(dp(8), (w - s - dp(7) - tw) / 2.0)
                    self._ic.pos = (x0, self._ic.pos[1])
                    self.lbl.pos = (x0 + s + dp(5), self.y)
                    self.lbl.size = (tw + dp(4), h)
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
_MC = _re.compile(r"\[color=#?([0-9a-fA-F]{6})(?:[0-9a-fA-F]{2})?\]")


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
        # v1.0.0.3.8: telefonda plaka ilk anda dp(14)'ten dar olabiliyor; 0'a bölme oyunun açılışını kesiyordu
        if avail <= 0 or self.texture_size[0] <= 0:
            self.text_size = (max(0, self.width - dp(10)), self.height)
            return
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
        r.size = (dp(28), dp(28))

        def put(w, *a):                              # 1.0.0.4.4: boy sonradan gelince de yer yeniden hesaplanır (simge yukarıda kalıyordu)
            r.pos = (w.x, w.y + (w.height - dp(28)) / 2.0)
        ic.bind(pos=put, size=put)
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
        v = float(_A.get_running_app().settings.get("ui_scale", 0.9))
    except Exception:
        v = 0.9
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


# ---------------------------------------------------------------------- v1.0.0.3.7 açık temada okunurluk
def _darken_keep_hue(c):
    """Açık zemin için: açık bir yazı rengini aynı tonda koyu hâline çevirir; renksiz (krem, beyaz) yazı temanın
    yazı rengine (CREAM) döner."""
    import colorsys as _cs
    r, g, b = c[0], c[1], c[2]
    h, s, v = _cs.rgb_to_hsv(r, g, b)
    if s < 0.22:
        return tuple(CREAM[:3]) + (c[3] if len(c) > 3 else 1,)
    r2, g2, b2 = _cs.hsv_to_rgb(h, min(1.0, s * 1.1 + 0.1), 0.38)
    return (r2, g2, b2, c[3] if len(c) > 3 else 1)


def _btn_kind(bg):
    bg = bg or ""
    for k in ("wood", "red", "gold", "sel", "blue", "amber"):
        if "_" + k in bg:
            return k
    return "green"


def theme_label(w):
    """Bir yazıyı ya da düğmeyi açık temaya uyarlar (bir kez). Düğme yazısı düğmenin rengine göre."""
    if getattr(w, "_wf_keep", False):
        return
    from kivy.uix.button import Button
    if isinstance(w, Button):
        if w.text and not w.disabled:
            want = list(kind_txt(_btn_kind(w.background_normal)))
            if list(w.color) != want:
                w.color = want
        if getattr(w, "markup", False) and "[color" in (w.text or ""):
            t = adapt_markup(w.text, PAL.get({"wood": "btn", "red": "red", "blue": "blue"}.get(
                _btn_kind(w.background_normal), "sel")))
            if t != w.text:
                w.text = t
        return
    if not isinstance(w, Label):
        return
    if _on_dark_bg(w):                      # koyu kutu üstündeki yazı (günlük satırı, sağlık kartı) açık kalır
        if getattr(w, "_wf_orig", None) is not None:
            w.color = w._wf_orig
            w._wf_orig = None
        if getattr(w, "_wf_orig_text", None) is not None:
            w.text = w._wf_orig_text
            w._wf_orig_text = None
        elif _is_dark(tuple(w.color)) and not getattr(w, "_wf_lit", False):
            w._wf_lit = True                  # temanın koyu yazısı koyu renkli kart üstünde: açık yazı
            w.color = [0.98, 0.95, 0.88, w.color[3]]
        w._wf_darkbg = True
        return
    c = tuple(w.color)
    if not _is_dark(c) and hasattr(w.parent, "count_lbl") and _mid_theme():
        return                                # Klasik'in koyu gri yuvası: koyu hatlı açık yazı koyu yazıdan okunaklı
    if not _is_dark(c):
        w._wf_orig = c
        w.color = _darken_keep_hue(c)
    if getattr(w, "markup", False) and "[color" in (w.text or ""):
        t = adapt_markup(w.text)
        if t != w.text:
            if getattr(w, "_wf_orig_text", None) is None:
                w._wf_orig_text = w.text
            w.text = t


def _dark_rects(widget):
    """Bir widget'ın tuvalinde koyu renkle çizilmiş dikdörtgenler: [(x, y, w, h)]."""
    from kivy.graphics import Color as _C
    from kivy.graphics.vertex_instructions import Rectangle as _R, RoundedRectangle as _RR, BorderImage as _B
    out = []
    over = tuple(round(x, 3) for x in widget.overlay_color[:3]) if hasattr(widget, "overlay_color") else None
    for cv in (widget.canvas.before, widget.canvas):
        if cv is None:
            continue
        col = None
        for ins in cv.children:
            if isinstance(ins, _C):
                col = ins.rgba
            elif isinstance(ins, (_R, _RR, _B)) and col is not None and not getattr(ins, "source", None) \
                    and _plain_tex(ins):
                lum = col[0] * 0.299 + col[1] * 0.587 + col[2] * 0.114
                if over is not None and tuple(round(x, 3) for x in col[:3]) == over:
                    continue                         # pencerenin arkasını karartan örtü kutu değildir
                if col[3] > 0.55 and lum < 0.36:
                    out.append((ins.pos[0], ins.pos[1], ins.size[0], ins.size[1]))
    return out


def _plain_tex(ins):
    t = getattr(ins, "texture", None)
    return t is None or "default.png" in str(t)


_RECOL = {}          # Color.uid -> özgün rgba (tema değişince yeniden hesaplanır)


def _is_brown_dark(c):
    import colorsys as _cs
    h, sat, v = _cs.rgb_to_hsv(c[0], c[1], c[2])
    lum = c[0] * 0.299 + c[1] * 0.587 + c[2] * 0.114
    return c[3] > 0.55 and lum < 0.36 and (sat < 0.3 or 0.02 <= h <= 0.30)


def recolor_boxes(widget):
    """v1.0.0.3.7: pencerelerin kodda sabit koyu kahverengi kutuları (günlük satırı, sağlık kartı, yaratıcı ızgara)
    temanın kutu tonuna boyanır; düzen aynı kalır."""
    from kivy.graphics import Color as _C           # 1.0.0.4.4: kivy.graphics.Rectangle cam temada işleve dönüşüyor, sınıfın kendisi gerek
    from kivy.graphics.vertex_instructions import Rectangle as _R, RoundedRectangle as _RR
    sub = PAL.get("sub")
    if not sub or "Map" in type(widget).__name__ or "Minimap" in type(widget).__name__ or \
            getattr(widget, "_wf_own_colors", False):
        return                                   # harita zemini ve renk kutuları olduğu gibi kalır
    over = tuple(round(x, 3) for x in widget.overlay_color[:3]) if hasattr(widget, "overlay_color") else None
    tgt = [sub[0] / 255.0, sub[1] / 255.0, sub[2] / 255.0]
    for cv in (widget.canvas.before, widget.canvas):
        if cv is None:
            continue
        kids = cv.children
        for i, ins in enumerate(kids):
            if not isinstance(ins, _C):
                continue
            j = i + 1
            while j < len(kids) and type(kids[j]).__name__ == "BindTexture":
                j += 1
            nxt = kids[j] if j < len(kids) else None
            if not isinstance(nxt, (_R, _RR)) or getattr(nxt, "source", None) or not _plain_tex(nxt):
                continue
            if nxt.size[0] < 40 or nxt.size[1] < 22:
                continue
            key = ins.uid                            # 1.0.0.4.4: id() yeniden kullanılıyordu, başka kutunun rengi geliyordu
            orig = _RECOL.get(key)
            if orig is None:
                cur = tuple(ins.rgba)
                if over is not None and tuple(round(x, 3) for x in cur[:3]) == over:
                    continue                         # pencerenin arkasını karartan örtü (kutu değil)
                if not _is_brown_dark(cur):
                    continue
                orig = cur
                _RECOL[key] = orig
            lum = orig[0] * 0.299 + orig[1] * 0.587 + orig[2] * 0.114
            k = 0.92 if lum < 0.12 else 1.0          # en koyu katman (dış hat) biraz daha koyu kalır
            want = [tgt[0] * k, tgt[1] * k, tgt[2] * k, orig[3]]
            if [round(x, 3) for x in ins.rgba] != [round(x, 3) for x in want]:
                ins.rgba = want


def _on_dark_bg(lbl):
    try:
        cx, cy = lbl.center
        w = lbl
        for lvl in range(5):
            if w is None:
                break
            cands = [w]
            par = w.parent
            if lvl < 4 and par is not None and len(par.children) < 250:   # yanına konmuş kart (sağlık kartları)
                cands += [c for c in par.children if c is not w and c.collide_point(cx, cy)]
            for c in cands:
                for x, y, ww, hh in _dark_rects(c):
                    if ww > 8 and hh > 8 and x <= cx <= x + ww and y <= cy <= y + hh:
                        return True
            w = par
    except Exception:
        return False
    return False


def ink(light):
    """Parşömen kutu yazısı: açık temada verilen koyu mürekkep, koyu temada temanın açık yazı rengi."""
    return light if _light_theme() else tuple(CREAM)


def _light_theme():
    inner = PAL.get("inner")
    return bool(inner) and (inner[0] * 299 + inner[1] * 587 + inner[2] * 114) / 1000.0 > 150


def _mid_theme():
    inner = PAL.get("inner")
    return bool(inner) and (inner[0] * 299 + inner[1] * 587 + inner[2] * 114) / 1000.0 < 190


def theme_pass(*a):
    """Açık temada (Klasik, Gündüz ve açık temalar) açık pencere ve menü ekranlarındaki yazılar okunur hâle
    getirilir. Oyun dünyasının üstündeki yazılar (HUD) dokunulmaz."""
    light = _light_theme()
    try:
        from kivy.core.window import Window as _W
        from kivy.uix.modalview import ModalView
        from kivy.uix.textinput import TextInput as _TI
        from kivy.app import App as _A
        roots = [w for w in _W.children if isinstance(w, ModalView)]
        app = _A.get_running_app()
        sm = getattr(app, "sm", None)
        if sm is not None and sm.current != "game" and sm.current_screen is not None:
            roots.append(sm.current_screen)
        for r in roots:
            for w in r.walk(restrict=True):
                recolor_boxes(w)
            if not light:
                continue
            for w in r.walk(restrict=True):
                if isinstance(w, Label):
                    theme_label(w)
                elif isinstance(w, _TI):
                    if not _is_dark(tuple(w.foreground_color)):
                        w.foreground_color = list(CREAM)
                    if tuple(round(x, 3) for x in w.hint_text_color) != tuple(round(x, 3) for x in MUTED):
                        w.hint_text_color = list(MUTED)
    except Exception:
        import traceback, os as _os
        if _os.environ.get("WF_THEME_DEBUG"):
            traceback.print_exc()
        from game.guard import oops
        oops("tema yazıları")


def start_theme_pass():
    from kivy.clock import Clock as _C
    _C.schedule_interval(theme_pass, 0.35)
