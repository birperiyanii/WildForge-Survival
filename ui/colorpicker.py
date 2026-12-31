"""v1.0.0.3.8 "Renkler" renk seçici (kullanıcının görsel analiz dokümanı, Set A ve Set B).

RenkSecici (gömülü modül, Karakter ekranında da kullanılır):
- Sekmeler: Izgara | Spektrum | Kaydırıcı (etkin sekme yeşil çerçeveli).
- Izgara (1.0.0.4.4, kullanıcı: "renk paleti çok sıkışık", sonra "Daha çok renk olsun"): kutular büyük ve aralıklı, ızgara
  kendi içinde aşağı kaydırılır. Eski ızgaranın 288 renginin hepsi vardır; önce griler, sonra ton ton koyudan açığa.
- Spektrum: doygunluk/parlaklık karesi + dikey ton şeridi; karede beyaz-siyah halka, şeritte yatay tutamaç.
- Kaydırıcı: Kırmızı / Yeşil / Mavi kaydırıcıları ve sayı kutuları (K, Y, M), altında HEX kutusu (#4080FF).
- Sağda renk önizleme kutusu (şeffaflık dama deseniyle görünür, yanında opaklık şeridi), elmas süslemeli ayraç,
  3 × 4 kayıtlı renk dairesi; son yuvadaki "+" seçili rengi kaydeder (uzun basış kayıtlı rengi siler).
- Altta OPAKLIK kaydırıcısı ve yüzde göstergesi.
Kayıtlı renkler oyuncu ayarlarında ("saved_colors") tutulur; bütün dünyalarda ve pencerelerde ortaktır.

RenklerPanel: oyun ekranının üstünde açılan tek başına pencere (başlıkta damlalık, "Renkler" plakası, kırmızı
Kapat). Damlalık: bir sonraki dokunuşta ekrandaki (oyun dahil) pikselin rengini alır.

Bütün kod çizimi renkleri ui.uicolors.tc ile seçili arayüz temasına uyar; çerçeve ve düğmeler tema görselleridir."""

import colorsys

from kivy.clock import Clock
from kivy.graphics import BorderImage, Color, Ellipse, Line, Rectangle
from kivy.graphics.texture import Texture
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.stencilview import StencilView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from .sprites import ui_path
from .v1043_glass import _RECT as Flat            # köşesi yumuşatılmayan düz dikdörtgen (dama, renk geçişi)
from .uicolors import tc

CREAM = (0xFF / 255., 0xF6 / 255., 0xE0 / 255., 1)
from .theme import ink
INK = (0x3B / 255., 0x1E / 255., 0x10 / 255., 1)
DARK = (0x1A / 255., 0x10 / 255., 0x0A / 255., 1)
WOOD = (0x9C / 255., 0x5A / 255., 0x2B / 255., 1)
WOOD_D = (0x7C / 255., 0x43 / 255., 0x1D / 255., 1)
GREEN = (0x84 / 255., 0xC9 / 255., 0x3B / 255., 1)
GOLD = (0xF5 / 255., 0xD0 / 255., 0x56 / 255., 1)
PARCH = (0xEE / 255., 0xD3 / 255., 0xA3 / 255., 1)

HUES, SHADES = 18, 15                            # eski ızgaranın tonları ve ton başına koyudan açığa basamakları
SAVED_MAX = 11                                    # 3 × 4 yuva, sonuncusu "+"
DEFAULT_SAVED = ("#000000", "#FFFFFF", "#9B3FD0", "#F06BC8", "#4B22B8", "#D8C4F4", "#F5B41E", "#F4A090",
                 "#E8282A", "#F25A55", "#2553E8")
TABS = (("grid", "Izgara"), ("spectrum", "Spektrum"), ("sliders", "Kaydırıcı"))


# ---------------------------------------------------------------- renk yardımcıları
def to_hex(rgb):
    return "#%02X%02X%02X" % tuple(int(round(max(0, min(1, c)) * 255)) for c in rgb[:3])


def from_hex(h):
    h = (h or "").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) not in (6, 8):
        return None
    try:
        v = [int(h[i:i + 2], 16) / 255.0 for i in range(0, len(h), 2)]
    except ValueError:
        return None
    return tuple(v) if len(v) == 4 else tuple(v) + (1.0,)


def _shade(hue, j):
    li = 0.1 + j * (0.84 / (SHADES - 1))
    if j >= SHADES:                                  # bloğu tamamlayan en açık ton
        li = 0.965
    sat = 0.95 if 0.18 < li < 0.82 else 0.75
    return colorsys.hls_to_rgb((0.56 + hue / float(HUES)) % 1.0, li, sat)


_CELLS = {}


def grid_cells(layout="wide"):
    """Izgaranın renkleri, satır satır (0..1). wide: 12 sütun, her ton 2 sütun x 8 satır; tall: 9 sütun, her ton 1 sütun x 16 satır."""
    if layout in _CELLS:
        return _CELLS[layout]
    cols, per = (12, 6) if layout == "wide" else (9, 9)              # sütun, bir kuşaktaki ton sayısı
    wide = cols // per                                               # tonun kapladığı sütun
    n = cols * (2 if layout == "wide" else 3)
    base = [1.0 - i / 17.0 for i in range(18)]                       # eski 18 gri + aralarına yeni griler
    mid = [(base[i] + base[i + 1]) / 2 for i in range(17)]
    greys = sorted(base + [mid[int(i * 17 / float(n - 18))] for i in range(n - 18)], reverse=True)
    rows = [[(v, v, v) for v in greys[i:i + cols]] for i in range(0, n, cols)]
    order = [(h + 8) % HUES for h in range(HUES)]                    # kırmızıdan başlar
    for b in range(0, HUES, per):
        for r in range(16 // wide):
            rows.append([_shade(h, r * wide + k) for h in order[b:b + per] for k in range(wide)])
    _CELLS[layout] = rows
    return rows


def _box(w, fill, border=DARK, width=1.4):
    """Düz dolgu + koyu çerçeve (tema renkleriyle)."""
    with w.canvas.before:
        fc = Color(*tc(fill))
        r = Rectangle()
        bc = Color(*tc(border))
        ln = Line(width=width)

    def upd(*a):
        r.pos, r.size = w.pos, w.size
        ln.rectangle = (w.x, w.y, w.width, w.height)
    w.bind(pos=upd, size=upd)
    upd()
    return fc


def _checker(canvas, x, y, w, h, n=6):
    """Şeffaflık için dama deseni."""
    s = max(2.0, h / float(n))
    with canvas:
        Color(0.86, 0.86, 0.86, 1)
        Flat(pos=(x, y), size=(w, h))
        Color(0.62, 0.62, 0.62, 1)
        j = 0
        yy = y
        while yy < y + h - 0.5:
            xx = x + (s if j % 2 else 0)
            while xx < x + w - 0.5:
                Flat(pos=(xx, yy), size=(min(s, x + w - xx), min(s, y + h - yy)))
                xx += 2 * s
            yy += s
            j += 1


class PickTab(ButtonBehavior, Label):
    """Ahşap sekme düğmesi; etkinken yeşil çerçeve."""

    def __init__(self, text, **kw):
        super().__init__(text=text, bold=True, color=CREAM, outline_width=1, outline_color=(0.12, 0.06, 0.02, 1),
                         halign="center", valign="middle", **kw)
        self.active = False
        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg = BorderImage(source=ui_path("ui_btn_wood"), border=(12, 12, 12, 12))
        with self.canvas.after:
            self._oc = Color(*tc(GREEN))
            self._ol = Line(width=2.2)
        self.bind(pos=self._lay, size=self._lay, state=self._st)

    def _st(self, *a):
        self._bg.source = ui_path("ui_btn_wood_down" if self.state == "down" or self.active else "ui_btn_wood")

    def set_active(self, on):
        self.active = on
        self._st()
        self._lay()

    def _lay(self, *a):
        d = min(dp(9), self.height * 0.3)
        self._bg.pos, self._bg.size, self._bg.display_border = self.pos, self.size, [d] * 4
        self._oc.a = 1 if self.active else 0
        self._ol.rectangle = (self.x + 1, self.y + 1, self.width - 2, self.height - 2)
        self.font_size = max(dp(10), min(self.height * 0.46, dp(20)))
        self.text_size = self.size


class _Area(Widget):
    """Seçim alanlarının ortak dokunma işleyişi (bas + sürükle)."""

    def __init__(self, picker, **kw):
        super().__init__(**kw)
        self.picker = picker
        self._trig = Clock.create_trigger(self.redraw, -1)
        self.bind(pos=self._trig, size=self._trig)

    def on_touch_down(self, t):
        if self.disabled or not self.collide_point(*t.pos):
            return super().on_touch_down(t)
        t.grab(self)
        self.pick(t.x, t.y, True)
        return True

    def on_touch_move(self, t):
        if t.grab_current is self:
            self.pick(t.x, t.y, False)
            return True
        return super().on_touch_move(t)

    def on_touch_up(self, t):
        if t.grab_current is self:
            t.ungrab(self)
            return True
        return super().on_touch_up(t)

    def pick(self, x, y, first):
        pass

    def redraw(self, *a):
        pass


def swatch_box(x, y, w, h, sel=False):
    """Tek renk kutusu (rengi çağıran seçer): cam temada yumuşak köşeli. sel: kutunun dışında altın çerçeve."""
    from kivy.graphics import RoundedRectangle
    from .v1043_glass import is_glass
    r = min(w, h) * 0.3 if is_glass() else 0
    RoundedRectangle(pos=(x, y), size=(w, h), radius=[r] * 4, segments=6)
    if sel:
        g = max(1.5, min(w, h) * 0.09)
        # koyu çizgi tam opak: Kivy yarı saydam kalın çizgiyi kalıpla çizer, kayan bölmenin kırpmasını bozar (dışarıda noktalar kalır)
        for c, d, lw in (((0.05, 0.03, 0.02, 1), g, max(2.0, g * 1.1)), (GOLD, g, max(1.2, g * 0.7))):
            Color(*c)
            if r:
                Line(rounded_rectangle=(x - d, y - d, w + 2 * d, h + 2 * d, r + d, 8), width=lw)
            else:
                Line(rectangle=(x - d, y - d, w + 2 * d, h + 2 * d), width=lw)


class GridArea(StencilView, _Area):
    """Kaydırılan renk ızgarası. Dokunuş renk seçer, sürükleme yalnız kaydırır. En altta yarım satır görünür, sağda kaydırma çubuğu."""
    GAP = 0.16                                         # kutular arası boşluk / kutu boyu
    VIEW = {"wide": 6.45, "tall": 9.45}                # aynı anda görünen satır

    def __init__(self, picker, **kw):
        self.off = 0.0                                 # yukarıdan kaydırma (satır)
        self._t0 = None
        self._focus = True                             # açılışta seçili renge git
        super().__init__(picker, **kw)

    def _view(self):
        from .v1044_zoom import zk
        if getattr(self.picker, "grow44", False):              # seçici kayan bölmede kendisi büyüdü
            return self.VIEW[self.picker.layout]
        return self.VIEW[self.picker.layout] / zk()        # 1.0.0.4.4 Pencere içi boyutu: kutular büyür, daha az satır görünür

    def _geo(self):
        rows = grid_cells(self.picker.layout)
        cols = len(rows[0])
        bar = self.width * 0.03
        return rows, cols, (self.width - bar) / cols, self.height / self._view(), bar

    def _max(self):
        return max(0.0, len(grid_cells(self.picker.layout)) - self._view() + 0.08)

    def show_sel(self):
        """Seçili rengi (ızgarada yoksa en yakınını) görünür yere getirir."""
        self._focus = True
        self._trig()

    def on_touch_down(self, t):
        if self.disabled or not self.collide_point(*t.pos):
            return False
        if getattr(t, "is_mouse_scrolling", False):
            self.off = max(0.0, min(self._max(), self.off + (1 if t.button == "scrollup" else -1)))
            self._trig()
            return True
        t.grab(self)
        self._t0 = (t.uid, t.x, t.y, self.off, False)
        return True

    def on_touch_move(self, t):
        if t.grab_current is not self:
            return False
        if self._t0 and self._t0[0] == t.uid:
            u, x, y, off, moved = self._t0
            if moved or abs(t.y - y) > dp(7):
                self._t0 = (u, x, y, off, True)
                self.off = max(0.0, min(self._max(), off + (t.y - y) / self._geo()[3]))
                self._trig()
        return True

    def on_touch_up(self, t):
        if t.grab_current is not self:
            return False
        t.ungrab(self)
        t0, self._t0 = self._t0, None
        if t0 and t0[0] == t.uid and not t0[4]:        # sürüklenmediyse: seçim
            rows, cols, cw, ch, bar = self._geo()
            c = int((t.x - self.x) / cw)
            r = int((self.y + self.height - t.y) / ch + self.off)
            if 0 <= c < cols and 0 <= r < len(rows):
                self.picker.grid_sel = (c, r)
                self.picker.set_rgb(rows[r][c], source="grid")
        return True

    def redraw(self, *a):
        self.canvas.clear()
        if self.width < 4:
            return
        rows, cols, cw, ch, bar = self._geo()
        sel = self.picker.grid_sel
        if self._focus:
            self._focus = False
            r = sel[1] if sel else self.picker.near_row()
            self.off = max(0.0, min(self._max(), r - self._view() / 2.0 + 0.5))
            if r < self._view() - 1:
                self.off = 0.0
        g = min(cw, ch) * self.GAP
        top = self.y + self.height + self.off * ch
        with self.canvas:
            for r in range(int(self.off), min(len(rows), int(self.off + self.height / ch) + 2)):
                for c in range(cols):
                    if (c, r) != sel:
                        Color(*rows[r][c])
                        swatch_box(self.x + c * cw + g / 2, top - (r + 1) * ch + g / 2, cw - g, ch - g)
            if sel is not None and self.off - 1 < sel[1] < self.off + self.height / ch + 1:
                c, r = sel
                Color(*rows[r][c])
                swatch_box(self.x + c * cw + g / 2, top - (r + 1) * ch + g / 2, cw - g, ch - g, True)
            w, x = bar * 0.55, self.x + self.width - bar * 0.55
            Color(0, 0, 0, 0.35)
            swatch_box(x, self.y, w, self.height)
            h = self.height * self.height / ch / len(rows)
            Color(*tc(CREAM)[:3])
            swatch_box(x, self.y + (self.height - h) * (1 - self.off / max(0.01, self._max())), w, h)


class SpectrumArea(_Area):
    """Kare (yatay doygunluk, dikey parlaklık) + sağda dikey ton şeridi."""
    STRIP = 0.1                                     # şerit genişliği / alan genişliği

    def _geo(self):
        sw = max(dp(12), self.width * self.STRIP)
        gap = max(dp(4), self.width * 0.03)
        return (self.x, self.y, self.width - sw - gap, self.height), (self.x + self.width - sw, self.y, sw, self.height)

    def pick(self, x, y, first):
        sq, st = self._geo()
        p = self.picker
        if first:
            self._part = "strip" if x >= st[0] - dp(2) else "square"
        if self._part == "strip":
            hue = 1.0 - max(0.0, min(1.0, (y - st[1]) / max(1.0, st[3])))
            p.set_hsv(min(hue, 0.9999), p.hsv[1], p.hsv[2])
        else:
            s = max(0.0, min(1.0, (x - sq[0]) / max(1.0, sq[2])))
            v = max(0.0, min(1.0, (y - sq[1]) / max(1.0, sq[3])))
            p.set_hsv(p.hsv[0], s, v)

    def _sq_tex(self, hue):
        key = round(hue, 3)
        if getattr(self, "_sq_key", None) == key:
            return self._sq
        n = 32
        buf = bytearray()
        for j in range(n):
            v = j / float(n - 1)
            for i in range(n):
                r, g, b = colorsys.hsv_to_rgb(hue, i / float(n - 1), v)
                buf += bytes((int(r * 255), int(g * 255), int(b * 255), 255))
        tex = Texture.create(size=(n, n), colorfmt="rgba")
        tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
        tex.mag_filter = tex.min_filter = "linear"
        self._sq, self._sq_key = tex, key
        return tex

    def _strip_tex(self):
        if getattr(self, "_st", None) is None:
            n = 96
            buf = bytearray()
            for j in range(n):
                r, g, b = colorsys.hsv_to_rgb(1.0 - j / float(n - 1) if j < n - 1 else 0.0, 1, 1)
                buf += bytes((int(r * 255), int(g * 255), int(b * 255), 255))
            tex = Texture.create(size=(1, n), colorfmt="rgba")
            tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
            tex.mag_filter = "linear"
            self._st = tex
        return self._st

    def redraw(self, *a):
        self.canvas.clear()
        if self.width < 8:
            return
        p = self.picker
        h, s, v = p.hsv
        sq, st = self._geo()
        with self.canvas:
            Color(*tc(DARK))
            Rectangle(pos=(sq[0] - 2, sq[1] - 2), size=(sq[2] + 4, sq[3] + 4))
            Rectangle(pos=(st[0] - 2, st[1] - 2), size=(st[2] + 4, st[3] + 4))
            Color(1, 1, 1, 1)
            Rectangle(texture=self._sq_tex(h), pos=sq[:2], size=sq[2:])
            Rectangle(texture=self._strip_tex(), pos=st[:2], size=st[2:])
            cx, cy = sq[0] + s * sq[2], sq[1] + v * sq[3]
            r = max(dp(6), sq[2] * 0.04)
            Color(0, 0, 0, 1)
            Line(circle=(cx, cy, r + 1.5), width=1.6)
            Color(1, 1, 1, 1)
            Line(circle=(cx, cy, r), width=1.6)
            hy = st[1] + (1.0 - h) * st[3]
            Color(*tc(DARK))
            Rectangle(pos=(st[0] - dp(4), hy - dp(4)), size=(st[2] + dp(8), dp(8)))
            Color(1, 1, 1, 1)
            Rectangle(pos=(st[0] - dp(2), hy - dp(2)), size=(st[2] + dp(4), dp(4)))


class GradientBar(_Area):
    """Yatay kaydırıcı çubuğu: renk geçişi + yuvarlak tutamaç. kind: 'r' / 'g' / 'b' / 'a'."""

    def __init__(self, picker, kind, **kw):
        self.kind = kind
        super().__init__(picker, **kw)

    def value(self):
        p = self.picker
        return p.alpha if self.kind == "a" else p.rgb["rgb".index(self.kind)]

    def pick(self, x, y, first):
        p = self.picker
        f = max(0.0, min(1.0, (x - self.x - self.height / 2.0) / max(1.0, self.width - self.height)))
        if self.kind == "a":
            p.set_alpha(f)
        else:
            rgb = list(p.rgb)
            rgb["rgb".index(self.kind)] = round(f * 255) / 255.0
            p.set_rgb(tuple(rgb), source="slider")

    def redraw(self, *a):
        self.canvas.clear()
        if self.width < 8:
            return
        p = self.picker
        bh = self.height * 0.5
        cy = self.y + self.height / 2.0
        bx, by, bw = self.x, cy - bh / 2, self.width
        n = 24
        with self.canvas:
            Color(*tc(DARK))
            Flat(pos=(bx - 1.5, by - 1.5), size=(bw + 3, bh + 3))
            if self.kind == "a":
                _checker(self.canvas, bx, by, bw, bh, n=3)
            for i in range(n):
                f = i / float(n - 1)
                if self.kind == "a":
                    Color(p.rgb[0], p.rgb[1], p.rgb[2], f)
                else:
                    c = list(p.rgb)
                    c["rgb".index(self.kind)] = f
                    Color(c[0], c[1], c[2], 1)
                Flat(pos=(bx + i * bw / n, by), size=(bw / n + 0.8, bh))
            hx = self.x + self.height / 2.0 + self.value() * (self.width - self.height)
            r = self.height * 0.42
            Color(*tc(DARK))
            Ellipse(pos=(hx - r - 1.5, cy - r - 1.5), size=(2 * r + 3, 2 * r + 3))
            Color(1, 1, 1, 1)
            Ellipse(pos=(hx - r, cy - r), size=(2 * r, 2 * r))
            Color(0.25, 0.5, 1.0, 1)
            Ellipse(pos=(hx - r * 0.62, cy - r * 0.62), size=(r * 1.24, r * 1.24))


class SliderArea(FloatLayout):
    """Kırmızı / Yeşil / Mavi kaydırıcıları + sayı kutuları + HEX kutusu."""

    def __init__(self, picker, **kw):
        super().__init__(**kw)
        self.picker = picker
        self.rows = []
        wide = picker.layout == "wide"
        rh = self.rh = 0.2 if wide else 0.12
        names = (("r", "Kırmızı", "K"), ("g", "Yeşil", "Y"), ("b", "Mavi", "M"))
        for i, (k, nm, sh) in enumerate(names):
            top = 1 - (0 if wide else 0.06) - i * (0.27 if wide else 0.2)
            lb = Label(text=nm, bold=True, color=ink(INK), halign="left", valign="middle", size_hint=(0.2, rh),
                       pos_hint={"x": 0.0, "top": top})
            lb.bind(size=lambda w, s: setattr(w, "text_size", s))
            self.add_widget(lb)
            bar = GradientBar(picker, k, size_hint=(0.5, rh), pos_hint={"x": 0.2, "top": top})
            self.add_widget(bar)
            hd = Label(text=sh, bold=True, color=ink(INK), size_hint=(0.07, rh), pos_hint={"x": 0.72, "top": top})
            self.add_widget(hd)
            ti = self._num(size_hint=(0.2, rh), pos_hint={"x": 0.8, "top": top})
            ti.bind(size=self._pad, on_text_validate=lambda w, kk=k: self._num_set(kk, w),
                    focus=lambda w, f, kk=k: (not f) and self._num_set(kk, w))
            self.add_widget(ti)
            self.rows.append((k, bar, ti, lb, hd))
        self.hex_lbl = lb = Label(text="HEX", bold=True, color=ink(INK), halign="left", valign="middle", size_hint=(0.2, rh),
                   pos_hint={"x": 0.0, "top": rh if wide else 0.33})
        lb.bind(size=lambda w, s: setattr(w, "text_size", s))
        self.add_widget(lb)
        self.hex_in = self._num(size_hint=(0.44, rh), pos_hint={"x": 0.2, "top": rh if wide else 0.33}, numeric=False)
        self.hex_in.bind(size=self._pad, on_text_validate=lambda w: self._hex_set(w),
                         focus=lambda w, f: (not f) and self._hex_set(w))
        self.add_widget(self.hex_in)
        self.bind(size=self._fs)

    def _num(self, numeric=True, **kw):
        ti = TextInput(multiline=False, halign="center", foreground_color=ink(INK),
                       background_normal=ui_path("ui_parch_inset"), background_active=ui_path("ui_parch_inset"),
                       border=(6, 6, 6, 6), cursor_color=ink(INK), write_tab=False,
                       input_filter="int" if numeric else None, **kw)
        return ti

    def _fs(self, *a):
        fs = max(dp(9), min(self.height * self.rh * 0.45, dp(17)))
        bfs = max(dp(9), min(fs, self.height * self.rh * 0.62))      # kutu yazısı kutunun içine sığar
        for k, bar, ti, lb, hd in self.rows:
            lb.font_size = fs
            hd.font_size = fs * 0.9
            ti.font_size = bfs
            self._pad(ti)
        self.hex_in.font_size = max(dp(9), min(fs, self.height * self.rh * 0.62))
        self.hex_lbl.font_size = fs
        self._pad(self.hex_in)

    @staticmethod
    def _pad(ti, *a):
        ti.padding = (dp(4), max(0, (ti.height - max(ti.line_height, ti.font_size * 1.25)) / 2.0))
        ti.scroll_y = 0                       # ilk (küçük) kutudan kalan kaydırma payı yazıyı üstten kesiyordu

    def _num_set(self, k, w):
        try:
            v = max(0, min(255, int(w.text or 0)))
        except ValueError:
            v = 0
        rgb = list(self.picker.rgb)
        rgb["rgb".index(k)] = v / 255.0
        self.picker.set_rgb(tuple(rgb), source="slider")

    def _hex_set(self, w):
        c = from_hex(w.text)
        if c is not None:
            self.picker.set_rgb(c[:3], source="slider")
        else:
            self.refresh()

    def refresh(self):
        p = self.picker
        for k, bar, ti, lb, hd in self.rows:
            if not ti.focus:
                ti.text = str(int(round(p.rgb["rgb".index(k)] * 255)))
            bar.redraw()
        if not self.hex_in.focus:
            self.hex_in.text = to_hex(p.rgb)


class PreviewBox(Widget):
    _wf_own_colors = True                 # tema kutu boyaması bu rengi (ör. koyu saç) griye çeviriyordu

    def __init__(self, picker, **kw):
        super().__init__(**kw)
        self.picker = picker
        self._trig = Clock.create_trigger(self.redraw, -1)
        self.bind(pos=self._trig, size=self._trig)

    def redraw(self, *a):
        self.canvas.clear()
        if self.width < 6:
            return
        p = self.picker
        x, y, w, h = self.x, self.y, self.width, self.height
        sw = max(dp(6), w * 0.08)
        with self.canvas:                             # çerçeve arayüz görselinden (tema / arayüz paketi)
            Color(1, 1, 1, 1)
            BorderImage(source=ui_path("ui_slot"), border=(14, 14, 14, 14), pos=(x, y), size=(w, h),
                        display_border=[min(10, h * 0.2)] * 4)
        ix, iy, iw, ih = x + 7, y + 7, w - 14 - sw - 4, h - 14
        _checker(self.canvas, ix, iy, iw, ih)
        with self.canvas:
            Color(p.rgb[0], p.rgb[1], p.rgb[2], p.alpha)
            Flat(pos=(ix, iy), size=(iw, ih))
            sx = ix + iw + 4                          # opaklık şeridi
            Color(*tc((0.35, 0.22, 0.12, 1)))
            Flat(pos=(sx, iy), size=(sw, ih))
            Color(0.85, 0.9, 1, 1)
            Flat(pos=(sx + 1, iy + ih * (1 - p.alpha)), size=(sw - 2, ih * p.alpha))


class SwatchGrid(Widget):
    """3 × 4 kayıtlı renk dairesi; son yuva "+" (seçili rengi kaydeder). Uzun basış: kayıtlı rengi siler."""
    COLS, ROWS = 3, 4

    def __init__(self, picker, cols=3, rows=4, **kw):
        super().__init__(**kw)
        self.picker = picker
        self.COLS, self.ROWS = cols, rows
        self._press = None
        self._trig = Clock.create_trigger(self.redraw, -1)
        self.bind(pos=self._trig, size=self._trig)

    def cells(self):
        cw, ch = self.width / self.COLS, self.height / self.ROWS
        r = min(cw, ch) * 0.38
        out = []
        for i in range(self.COLS * self.ROWS):
            c, rr = i % self.COLS, i // self.COLS
            out.append((self.x + (c + 0.5) * cw, self.y + self.height - (rr + 0.5) * ch, r))
        return out

    def redraw(self, *a):
        self.canvas.clear()
        if self.width < 6:
            return
        saved = self.picker.saved
        cur = to_hex(self.picker.rgb)
        with self.canvas:
            for i, (cx, cy, r) in enumerate(self.cells()):
                if i == self.COLS * self.ROWS - 1:            # "+"
                    Color(*tc(WOOD_D))
                    Line(circle=(cx, cy, r), width=1.4)
                    Color(*tc((0.4, 0.3, 0.22, 1)))
                    Rectangle(pos=(cx - r * 0.5, cy - 1), size=(r, 2.2))
                    Rectangle(pos=(cx - 1, cy - r * 0.5), size=(2.2, r))
                    continue
                if i >= len(saved):
                    Color(*tc((0.55, 0.4, 0.28, 0.45)))
                    Line(circle=(cx, cy, r), width=1.1)
                    continue
                c = from_hex(saved[i]) or (1, 1, 1, 1)
                Color(*tc(DARK))
                Ellipse(pos=(cx - r - 1.5, cy - r - 1.5), size=(2 * r + 3, 2 * r + 3))
                Color(c[0], c[1], c[2], 1)
                Ellipse(pos=(cx - r, cy - r), size=(2 * r, 2 * r))
                if saved[i].upper() == cur:
                    Color(*GOLD)
                    Line(circle=(cx, cy, r + 3), width=1.8)

    def _hit(self, t):
        for i, (cx, cy, r) in enumerate(self.cells()):
            if (t.x - cx) ** 2 + (t.y - cy) ** 2 <= (r * 1.35) ** 2:
                return i
        return None

    def on_touch_down(self, t):
        if not self.collide_point(*t.pos):
            return super().on_touch_down(t)
        i = self._hit(t)
        if i is None:
            return True
        self._press = (i, Clock.get_time())
        t.grab(self)
        return True

    def on_touch_up(self, t):
        if t.grab_current is not self:
            return super().on_touch_up(t)
        t.ungrab(self)
        if self._press is None:
            return True
        i, t0 = self._press
        self._press = None
        p = self.picker
        if i == self.COLS * self.ROWS - 1:
            p.save_current()
        elif i < len(p.saved):
            if Clock.get_time() - t0 > 0.6:
                p.remove_saved(i)
            else:
                c = from_hex(p.saved[i])
                p.set_rgb(c[:3], source="swatch")
        return True


class OpacityRow(FloatLayout):
    """stacked: yazı ve yüzde üstte, çubuk altta tam genişlikte (Karakter ekranının sağ sütunu)."""

    def __init__(self, picker, stacked=False, **kw):
        super().__init__(**kw)
        self.stacked = stacked
        self.lbl = Label(text="OPAKLIK", bold=True, color=ink(INK), halign="left", valign="middle",
                         size_hint=(0.6, 0.42) if stacked else (0.2, 1), pos_hint={"x": 0, "top": 1})
        self.lbl.bind(size=lambda w, s: setattr(w, "text_size", s))
        self.bar = GradientBar(picker, "a", size_hint=(1, 0.56) if stacked else (0.62, 0.8),
                               pos_hint={"x": 0, "y": 0} if stacked else {"x": 0.2, "center_y": 0.5})
        self.pct = Label(text="100%", bold=True, color=ink(INK), halign="right", valign="middle",
                         size_hint=(0.4, 0.42) if stacked else (0.16, 1), pos_hint={"right": 1, "top": 1})
        self.pct.bind(size=lambda w, s: setattr(w, "text_size", s))
        for w in (self.lbl, self.bar, self.pct):
            self.add_widget(w)
        self.bind(size=self._fs)

    def _fs(self, *a):
        fs = max(dp(9), min(self.height * (0.27 if self.stacked else 0.34), dp(17)))
        self.lbl.font_size = self.pct.font_size = fs


class Ornament(Widget):
    """Yatay ince çizgi + elmas / çift ok süslemesi."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self._trig = Clock.create_trigger(self.redraw, -1)
        self.bind(pos=self._trig, size=self._trig)

    def redraw(self, *a):
        self.canvas.clear()
        cy = self.y + self.height / 2.0
        cxm = self.x + self.width / 2.0
        rx = self.x + self.width
        r = min(self.height * 0.45, dp(6))
        with self.canvas:
            Color(*tc((0x9C / 255., 0x6E / 255., 0x38 / 255., 1)))
            Line(points=(self.x + r * 2, cy, cxm - r * 3, cy), width=1.3)
            Line(points=(cxm + r * 3, cy, rx - r * 2, cy), width=1.3)
            for cx in (self.x + r, cxm, rx - r):
                Line(points=(cx - r, cy, cx, cy + r, cx + r, cy, cx, cy - r, cx - r, cy), width=1.4)
            for d in (-1, 1):
                cx = cxm + d * r * 2
                Line(points=(cx + d * r * 0.6, cy + r * 0.7, cx - d * r * 0.3, cy, cx + d * r * 0.6, cy - r * 0.7),
                     width=1.2)


class RenkSecici(FloatLayout):
    """Gömülü Renkler modülü. on_change(rgba 0..1) kullanıcı rengi değiştirince çağrılır.
    layout: "tall" (tek pencere, Set A) ya da "wide" (Karakter ekranı, Set B)."""

    def __init__(self, color=(1, 1, 1, 1), on_change=None, layout="tall", app=None, **kw):
        super().__init__(**kw)
        self.on_change = on_change
        self.layout = layout
        self.app = app
        self.grid_sel = None
        c = tuple(color) + (1.0,) * (4 - len(color))
        if max(c) > 1.0:
            c = tuple(v / 255.0 for v in c)
        self.rgb = tuple(c[:3])
        self.alpha = c[3]
        self.hsv = colorsys.rgb_to_hsv(*self.rgb)
        self.saved = list(self._load_saved())
        self.tab = "grid"
        # sekmeler
        self.tabs = {}
        tab_h = 0.13 if layout == "wide" else 0.085
        for i, (k, nm) in enumerate(TABS):
            b = PickTab(nm, size_hint=(0.325, tab_h), pos_hint={"x": i * 0.3375, "top": 1})
            b.bind(on_release=lambda w, kk=k: self.show_tab(kk))
            self.add_widget(b)
            self.tabs[k] = b
        # parşömen gövde
        body_top = 1 - tab_h - (0.02 if layout == "wide" else 0.015)
        self.body = Widget(size_hint=(1, body_top), pos_hint={"x": 0, "y": 0})
        with self.body.canvas.before:
            Color(1, 1, 1, 1)
            self._parch = BorderImage(source=ui_path("ui_parchment"), border=(16, 16, 16, 16))
        self.body.bind(pos=self._lay_body, size=self._lay_body)
        self.add_widget(self.body)
        # sol: seçim alanı (gövdenin bütün boyu); sağ: önizleme, kayıtlı renkler, opaklık (gövdeye göre oranlar)
        wide = layout == "wide"
        m = 0.045 if wide else 0.035
        op_h = 0 if wide else 0.12
        left_y = m + op_h + (0.01 if op_h else 0)
        left_h = body_top - left_y - m
        lw = 0.62 if wide else 0.6
        geo = {"x": 0.025, "y": left_y}
        self.areas = {
            "grid": GridArea(self, size_hint=(lw, left_h), pos_hint=dict(geo)),
            "spectrum": SpectrumArea(self, size_hint=(lw, left_h), pos_hint=dict(geo)),
            "sliders": SliderArea(self, size_hint=(lw, left_h), pos_hint=dict(geo)),
        }
        rx = 0.025 + lw + 0.03
        rw = 1 - rx - 0.025
        prev_h = left_h * (0.2 if wide else 0.22)
        self.preview = PreviewBox(self, size_hint=(rw, prev_h), pos_hint={"x": rx, "top": left_y + left_h})
        self.add_widget(self.preview)
        op_in = left_h * 0.32 if wide else 0
        sw_top = left_y + left_h - prev_h - left_h * 0.03
        cr = (6, 2) if wide else (3, 4)       # Set B: 2 satır; Set A: 3 × 4
        self.swatches = SwatchGrid(self, cols=cr[0], rows=cr[1], size_hint=(rw, sw_top - left_y - op_in),
                                   pos_hint={"x": rx, "y": left_y + op_in})
        self.add_widget(self.swatches)
        if wide:
            self.opacity_row = OpacityRow(self, stacked=True, size_hint=(rw, op_in), pos_hint={"x": rx, "y": left_y})
        else:
            self.opacity_row = OpacityRow(self, size_hint=(0.95, op_h), pos_hint={"x": 0.025, "y": m * 0.6})
        self.add_widget(self.opacity_row)
        self.show_tab("grid")
        self._match_grid()

    # ---------------------------------------------------------------- yerleşim
    def _lay_body(self, w, *a):
        self._parch.pos, self._parch.size = w.pos, w.size
        self._parch.display_border = [min(dp(14), w.height * 0.06)] * 4

    def show_tab(self, key):
        self.tab = key
        for k, b in self.tabs.items():
            b.set_active(k == key)
        for k, a in self.areas.items():
            if k == key and a.parent is None:
                self.add_widget(a)
            elif k != key and a.parent is not None:
                self.remove_widget(a)
        self.refresh()

    # ---------------------------------------------------------------- kayıtlı renkler
    def _app(self):
        if self.app is not None:
            return self.app
        try:
            from kivy.app import App
            return App.get_running_app()
        except Exception:
            return None

    def _load_saved(self):
        app = self._app()
        s = getattr(app, "settings", None) if app is not None else None
        v = s.get("saved_colors") if isinstance(s, dict) else None
        if isinstance(v, list):
            return [h for h in v if isinstance(h, str) and from_hex(h)][:SAVED_MAX]
        return list(DEFAULT_SAVED)

    def _store_saved(self):
        app = self._app()
        if app is not None and hasattr(app, "set_setting"):
            app.set_setting("saved_colors", list(self.saved))

    def save_current(self):
        h = to_hex(self.rgb)
        if h in self.saved:
            self.saved.remove(h)
        self.saved.insert(0, h)
        del self.saved[SAVED_MAX:]
        self._store_saved()
        self.swatches.redraw()

    def remove_saved(self, i):
        if 0 <= i < len(self.saved):
            del self.saved[i]
            self._store_saved()
            self.swatches.redraw()

    # ---------------------------------------------------------------- renk
    def _match_grid(self):
        h = to_hex(self.rgb)
        self.grid_sel = next(((c, r) for r, row in enumerate(grid_cells(self.layout)) for c, v in enumerate(row) if to_hex(v) == h), None)
        if "grid" in self.areas:
            self.areas["grid"].show_sel()

    def near_row(self):
        """Seçili renge en yakın kutunun satırı."""
        best = (9.0, 0)
        for r, row in enumerate(grid_cells(self.layout)):
            for v in row:
                d = sum((p - q) ** 2 for p, q in zip(v, self.rgb))
                if d < best[0]:
                    best = (d, r)
        return best[1]

    def rgba(self):
        return (self.rgb[0], self.rgb[1], self.rgb[2], self.alpha)

    def set_color(self, rgba, notify=False):
        c = tuple(rgba) + (1.0,) * (4 - len(rgba))
        if max(c) > 1.0:
            c = tuple(v / 255.0 for v in c)
        self.rgb, self.alpha = tuple(c[:3]), c[3]
        self.hsv = colorsys.rgb_to_hsv(*self.rgb)
        self._match_grid()
        self.refresh()
        if notify:
            self._notify()

    def set_rgb(self, rgb, source=None):
        self.rgb = tuple(max(0.0, min(1.0, v)) for v in rgb[:3])
        h, s, v = colorsys.rgb_to_hsv(*self.rgb)
        if s == 0 or v == 0:                         # gri/siyahta ton korunur
            h = self.hsv[0]
        self.hsv = (h, s, v)
        if source != "grid":
            self._match_grid()
        self.refresh()
        self._notify()

    def set_hsv(self, h, s, v):
        self.hsv = (h, s, v)
        self.rgb = colorsys.hsv_to_rgb(h, s, v)
        self._match_grid()
        self.refresh()
        self._notify()

    def set_alpha(self, a):
        self.alpha = max(0.0, min(1.0, round(a * 100) / 100.0))
        self.refresh()
        self._notify()

    def _notify(self):
        if self.on_change:
            self.on_change(self.rgba())

    def refresh(self):
        a = self.areas.get(self.tab)
        if a is not None:
            if isinstance(a, SliderArea):
                a.refresh()
            else:
                a.redraw()
        self.preview.redraw()
        self.swatches.redraw()
        self.opacity_row.bar.redraw()
        self.opacity_row.pct.text = "%d%%" % int(round(self.alpha * 100))


class RenklerPanel(ModalView):
    """Tek başına Renkler penceresi (Set A): damlalık · "Renkler" plakası · Kapat; altında RenkSecici.
    on_done(rgba 0..1) Kapat'a basınca son renkle çağrılır."""
    REF_W, REF_H = 610.0, 680.0                    # 1280×720 referansta pencere boyu

    def __init__(self, color=(1, 1, 1, 1), on_change=None, on_done=None, title="Renkler", **kw):
        from kivy.core.window import Window as _W
        from .theme import TITLE_FONT, ui_k
        k = min(_W.width / 1280.0, _W.height / 720.0) * ui_k()
        self.k = k
        super().__init__(size_hint=(None, None), size=(self.REF_W * k, self.REF_H * k), auto_dismiss=False,
                         background="", background_color=(0, 0, 0, 0), overlay_color=(0, 0, 0, 0), **kw)
        self.on_done = on_done
        self.eyedrop = False
        root = FloatLayout()
        with root.canvas.before:
            Color(1, 1, 1, 1)
            self._fr = BorderImage(source=ui_path("ui_panel_wood"), border=(24, 24, 24, 24),
                                   display_border=[24 * k] * 4)
        root.bind(pos=lambda w, v: setattr(self._fr, "pos", w.pos), size=lambda w, v: setattr(self._fr, "size", w.size))
        self.add_widget(root)
        self.root_fl = root
        from .theme import IconButton
        H = self.REF_H

        def ph(x, y, w, h):
            return dict(size_hint=(w / self.REF_W, h / H), pos_hint={"x": x / self.REF_W, "top": 1 - y / H})
        self.btn_drop = IconButton("dropper", "", kind="wood", **ph(24, 22, 56, 60))
        self.btn_drop.set_show("icon")
        self.btn_drop.bind(on_release=lambda *a: self.toggle_eyedrop())
        root.add_widget(self.btn_drop)
        plate = Label(text=title, font_name=TITLE_FONT, font_size=34 * k, color=CREAM, outline_width=2,
                      outline_color=(0.2, 0.1, 0.04, 1), **ph(150, 24, 300, 56))
        with plate.canvas.before:
            pc = Color(*tc((0x3B / 255., 0x1E / 255., 0x10 / 255., 1)))
            pr = Rectangle()
            Color(*tc((0xC8 / 255., 0x96 / 255., 0x50 / 255., 1)))
            pl = Line(width=1.6)

        def upd_plate(w, *a):
            pr.pos, pr.size = (w.x + w.height * 0.4, w.y), (w.width - w.height * 0.8, w.height)
            hh = w.height / 2.0
            x0, x1, cy = w.x + w.height * 0.4, w.x + w.width - w.height * 0.4, w.y + hh
            tp = w.y + w.height
            pl.points = (x0, w.y, x0 - hh * 0.8, cy, x0, tp, x1, tp, x1 + hh * 0.8, cy, x1, w.y, x0, w.y)
        plate.bind(pos=upd_plate, size=upd_plate)
        root.add_widget(plate)
        self.btn_close = IconButton("", "Kapat", kind="red", **ph(482, 26, 104, 52))
        self.btn_close.bind(on_release=lambda *a: self.close())
        root.add_widget(self.btn_close)
        self.hint = Label(text="", bold=True, font_size=14 * k, color=GOLD, outline_width=1,
                          outline_color=(0, 0, 0, 1), **ph(24, 86, 562, 20))
        root.add_widget(self.hint)
        self.picker = RenkSecici(color=color, on_change=on_change, layout="tall", **ph(30, 104, 550, 552))
        root.add_widget(self.picker)

    def toggle_eyedrop(self):
        self.eyedrop = not self.eyedrop
        self.btn_drop.restyle("green" if self.eyedrop else "wood")
        self.hint.text = "Damlalık: rengini almak istediğin yere dokun." if self.eyedrop else ""

    def sample(self, x, y):
        """Ekrandaki pikselin rengi (0..1) ya da None."""
        try:
            from kivy.graphics.opengl import glReadPixels, GL_RGBA, GL_UNSIGNED_BYTE
            data = glReadPixels(int(x), int(y), 1, 1, GL_RGBA, GL_UNSIGNED_BYTE)
            return tuple(b / 255.0 for b in bytearray(data)[:3])
        except Exception:
            return None

    def on_touch_down(self, t):
        if self.eyedrop and not self.btn_drop.collide_point(*t.pos):
            c = self.sample(*t.pos)
            self.toggle_eyedrop()
            if c is not None:
                self.picker.set_rgb(c, source="eyedrop")
                self.hint.text = "Alınan renk: %s" % to_hex(c)
            return True
        return super().on_touch_down(t)

    def close(self):
        if self.on_done:
            self.on_done(self.picker.rgba())
        self.dismiss()
