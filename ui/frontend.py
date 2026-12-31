"""v0.3.1 ön yüz: ana menü (Giriş · Çok Oyunculu · Ayarlar · Oyun Hakkında), Giriş ekranı
(dünya adı, seed, oyun modları + kayıtlı dünyalar), yükleme ekranı, ortak ayarlar penceresi."""

import os
import time as _t

from kivy.clock import Clock
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.properties import StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from game import config as C
from game.modes import MODES, MODE_ORDER
from ui.hud import panel_bg
from ui.sprites import ui_path
from ui.theme import IconButton, WoodSlider, setting_row, brand, CREAM, GOLD, MUTED
from ui.sidepanel import SidePanel, note
from ui.theme import ui_k
from ui.i18n import t

MODE_ICON = {"infinite": "mode2_infinite", "brutal": "mode2_brutal", "peaceful": "mode2_peaceful",
             "apocalypse": "mode2_apocalypse", "creative": "mode2_creative", "custom": "mode2_custom",
             "normal": "mode2_normal", "sefer": "compass", "easy": "mode2_easy", "farm": "mode2_farm",
             "colony": "mode2_colony", "kingdom": "mode2_kingdom", "living": "mode2_living", "farm": "mode2_farm"}
TIPS = ("İpucu: Ateşin yanında ısınırsın; gece soğuğuna dikkat et.",
        "İpucu: Haritayı açmak için sağ üstteki mini haritaya dokun.",
        "İpucu: Tuşların yerini Ayarlar > Kontroller'den değiştirebilirsin.",
        "İpucu: Örs ile eşyalarını geliştirip tamir edebilirsin.",
        "İpucu: Boss sunaklarına adak bırakınca savaş başlar.",
        "İpucu: Mağaralara ip ve meşale ile girmek hayat kurtarır.")


def wood_input(hint, **kw):
    return TextInput(hint_text=hint, multiline=False, font_size=sp(16), padding=(dp(14), dp(13), dp(44), dp(10)),
                     background_normal=ui_path("ui_input"), background_active=ui_path("ui_input"),
                     border=(12, 12, 12, 12), foreground_color=CREAM, hint_text_color=(0.74, 0.66, 0.52, 1),
                     cursor_color=(1, 0.85, 0.4, 1), write_tab=False, **kw)


def icon_in(widget, icon):
    """Bir metin kutusunun sağına küçük ikon."""
    with widget.canvas.after:
        Color(1, 1, 1, 1)
        r = Rectangle(source=ui_path("ui_ic_" + icon))

    def upd(*a):
        s = min(dp(26), widget.height * 0.6)
        r.size = (s, s)
        r.pos = (widget.x + widget.width - s - dp(10), widget.y + widget.height / 2.0 - s / 2)
    widget.bind(pos=upd, size=upd)


# ---------------------------------------------------------------------- arka plan


class MenuBackground(Widget):
    """Menü arka planı: pixel art çayır, ağaçlar ve yanan bir kamp ateşi."""

    def __init__(self, sprites, shade=0.35, **kw):
        super().__init__(**kw)
        self.sp = sprites
        self.shade = shade
        self.t = 0
        self.bind(pos=self._draw, size=self._draw)
        self._ev = Clock.schedule_interval(self._anim, 1 / 30.0)

    def _anim(self, dt):
        self._n = getattr(self, "_n", 0) + 1
        self.t = self._n // 8
        if self.parent and self.get_root_window():
            self._draw()

    def _draw(self, *a):
        if self.width < 10 or not self.get_root_window():
            return
        from ui.v1044_menu import frame                       # 1.0.0.4.4: hareketli panorama
        if frame(self):
            return
        from ui.sprites import _load_tiles
        from kivy.graphics.texture import Texture
        if not hasattr(self, "_grass"):
            rows = _load_tiles()["grass"]
            buf = bytearray()
            for r in range(16):
                buf += b"".join(rows[(i * 3 + r) % 4][r] for i in range(4))
            tex = Texture.create(size=(64, 16), colorfmt="rgba")
            tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
            tex.mag_filter = "nearest"
            tex.wrap = "repeat"
            self._grass = tex
        s = max(2, int(self.height / 180)) * 1.0
        self.canvas.clear()
        tex = self.sp.tex
        with self.canvas:
            Color(1, 1, 1, 1)
            Rectangle(texture=self._grass, pos=self.pos, size=self.size,
                      tex_coords=(0, 0, self.width / (64 * s), 0, self.width / (64 * s), self.height / (16 * s),
                                  0, self.height / (16 * s)))
            fire = "campfire_lit" if self.t % 2 else "campfire_lit2"
            if getattr(self, "layout", "") == "menu":     # v0.5.1: ana menü referans görseldeki yerleşim
                items = [("tree", 0.059, 0.64), ("tree", 0.16, 0.775), ("tree", 0.879, 0.74), ("tree", 0.949, 0.575),
                         ("tree", 0.02, 0.156), ("tree", 0.93, 0.11), ("boulder", 0.1, 0.42), ("rock", 0.74, 0.11),
                         ("bush_berries", 0.27, 0.13), ("tall_grass", 0.824, 0.4), (fire, 0.834, 0.26),
                         ("deer_0", 0.765, 0.56)]
            else:
                items = [("tree", 0.06, 0.62), ("tree", 0.16, 0.76), ("tree", 0.88, 0.72), ("tree", 0.96, 0.56),
                         ("bush_berries", 0.27, 0.12), ("rock", 0.74, 0.1), ("tree", 0.02, 0.14), ("tree", 0.93, 0.06),
                         ("boulder", 0.1, 0.4), ("tall_grass", 0.66, 0.26), ("mushroom", 0.38, 0.06),
                         ("flower_patch" if "flower_patch" in tex else "tall_grass", 0.82, 0.4),
                         (fire, 0.84, 0.26), ("deer_0", 0.765, 0.56)]
            items = [it for it in items if it[0] in tex]
            items.sort(key=lambda it: -it[2])
            for name, fx, fy in items:
                t = tex[name]
                dk = self.sp.hd.get(id(t), 1)                     # v1.0.0.2: yüksek çözünürlüklü paket
                w, h = t.width * s * 1.5 / dk, t.height * s * 1.5 / dk
                Rectangle(texture=t, pos=(self.x + fx * self.width - w / 2, self.y + fy * self.height), size=(w, h))
            Color(0.02, 0.04, 0.03, self.shade)
            Rectangle(pos=self.pos, size=self.size)


def menu_layer(screen, sprites, shade=0.35):
    root = FloatLayout()
    root.add_widget(MenuBackground(sprites, shade))
    from ui.v1043_glass import tap_widget
    root.add_widget(tap_widget())                    # 1.0.0.4.3: cam pencerelerin arkasındaki görüntü
    screen.add_widget(root)
    return root


def wood_box(**kw):
    box = BoxLayout(**kw)
    panel_bg(box, "ui_panel_wood")
    return box


# ---------------------------------------------------------------------- ana menü
class MenuButton(ButtonBehavior, Widget):
    """Ana menü düğmesi. v1.0.0.3.7 (kullanıcı kuralları): temanın düğmesi; simge ve yazı birlikte, düğmenin
    ortasında, aralarında küçük boşlukla tek grup; yazı simgeye binmez, düğmeden taşmaz (sığmazsa küçülür);
    istenirse kırmızı 'Beta' rozeti."""
    text = StringProperty("")

    def __init__(self, icon, text, plank, badge="", **kw):
        super().__init__(**kw)
        from kivy.graphics import BorderImage
        from ui.theme import kind_txt
        self.text = text
        self.k = 1.0
        self.plank = plank
        with self.canvas:
            Color(1, 1, 1, 1)
            self._pl = BorderImage(source=ui_path("ui_plank_" + plank), border=(15, 18, 15, 18))
            self._ic = Rectangle(source=ui_path("ui_ic_" + icon))
            self._bc = Color(0, 0, 0, 0)
            self._shade = Rectangle()
        self.lbl = Label(text=text, bold=True, color=kind_txt(plank), outline_width=2,
                         outline_color=(0.12, 0.07, 0.04, 1), halign="center", valign="middle")
        self.lbl._wf_keep = True
        self.add_widget(self.lbl)
        self.badge = None
        if badge:
            self.badge = Label(text=badge, bold=True, color=(0.97, 0.95, 0.91, 1), halign="center", valign="middle")
            with self.badge.canvas.before:
                Color(0.43, 0.09, 0.07, 1)
                self._bb = Rectangle()
                Color(0.72, 0.2, 0.15, 1)
                self._bf = Rectangle()
            self.add_widget(self.badge)
        self.bind(pos=self._lay, size=self._lay, state=self._st)

    def _st(self, *a):
        self._bc.rgba = (0, 0, 0, 0.18 if self.state == "down" else 0)
        self._pl.source = ui_path("ui_plank_" + self.plank)

    def _lay(self, *a):
        k = self.k
        x, y, w, h = self.x, self.y, self.width, self.height
        self._pl.pos, self._pl.size = (x, y), (w, h)
        self._pl.display_border = [10 * k, 12 * k, 10 * k, 12 * k]
        self._shade.pos, self._shade.size = (x, y), (w, h)
        s = h * 0.52
        gap = 10 * k
        bw = 46 * k if self.badge else 0
        self.lbl.font_size = 23 * k * getattr(self, "ts", 1.0)
        self.lbl.text_size = (None, None)
        self.lbl.texture_update()
        tw = self.lbl.texture_size[0]
        room = w - 28 * k - s - gap - bw
        if tw > room > 0:                      # yazı sığmıyorsa küçülür (taşma yok)
            self.lbl.font_size *= room / float(tw)
            self.lbl.texture_update()
            tw = self.lbl.texture_size[0]
        total = s + gap + tw + (bw + 6 * k if self.badge else 0)
        gx = x + (w - total) / 2.0
        cy = y + h / 2.0 + 1.5 * k
        self._ic.pos, self._ic.size = (gx, cy - s / 2.0), (s, s)
        self.lbl.size = (tw, h)
        self.lbl.pos = (gx + s + gap, cy - h / 2.0)
        if self.badge:
            self.badge.font_size = 13 * k
            self.badge.size = (40 * k, 21 * k)
            self.badge.pos = ((self.lbl.x + self.lbl.width) + 6 * k, cy - 10.5 * k)
            self.badge.text_size = self.badge.size
            self._bb.pos, self._bb.size = self.badge.pos, self.badge.size
            self._bf.pos = (self.badge.x + k, self.badge.y + k)
            self._bf.size = (self.badge.width - 2 * k, self.badge.height - 2 * k)


def _platform():
    from kivy.utils import platform
    return platform


def _has_plank(kind):
    import os as _os
    return _os.path.exists(ui_path("ui_plank_" + kind))


class MenuScreen(Screen):
    """v0.5.1 ana menü — referans görsel (1280×800) birebir: logo + SURVIVAL şeridi, dört perçinli ahşap
    düğme, sağ altta sürüm. Öğeler görsel pikseliyle verilir ve ekrana tek ölçekle (ortalı) sığar."""
    RW, RH = 1280.0, 800.0
    MAIN_RECTS = {"continue": (340, 412, 600, 78), "new": (340, 506, 292, 70), "mp": (648, 506, 292, 70),
                  "settings": (340, 592, 292, 70), "about": (648, 592, 292, 70)}
    # hiç dünya yokken Devam Et yok: üstte geniş Yeni Dünya Oluştur, boşluk kalmaz
    FIRST_RECTS = {"new": (340, 412, 600, 78), "mp": (340, 506, 292, 70), "settings": (648, 506, 292, 70),
                   "about": (340, 592, 600, 70)}

    def __init__(self, app, **kw):
        super().__init__(name="menu", **kw)
        self.app = app
        self.game = None
        root = menu_layer(self, app.sprites, 0.0)
        root.children[-1].layout = "menu"
        self.root_fl = root
        self.items = []
        # v1.0.0.3.7 (kullanıcı seçimi "Ortada pencere"): logo ve düğmeler ortadaki çerçeveli pencerede
        from ui.pause import Box
        self.window = Box("ui_panel", border=24, disp=18, size_hint=(None, None))
        self._put(self.window, (300, 110, 680, 580))
        self.logo = Image(source=brand("logo"), allow_stretch=True, keep_ratio=True, size_hint=(None, None))
        self.logo.texture and setattr(self.logo.texture, "mag_filter", "nearest")
        self._put(self.logo, (336, 132, 608, 262))
        # 1.0.0.4.4 (kullanıcı): "Devam et tek buton onun altında dörtlü buton olacak şekilde diğer butonlar
        # olacak"; Modlar Ayarlar'ın içinde.
        self.main_btns = {}
        for key, text, icon, fn, plank, badge in (
                ("continue", "Devam Et", "play2", lambda *a: self._continue(), "green", ""),
                ("new", "Yeni Dünya Oluştur", "sparkle", lambda *a: self._new_world(), "green", ""),
                ("mp", "Çok Oyunculu", "globe2", lambda *a: app.goto("mp"), "blue", "Beta"),
                ("settings", "Ayarlar", "gear2", lambda *a: app.open_settings(self), "wood", ""),
                ("about", "Oyun Hakkında", "info2", lambda *a: app.goto("about"), "wood", "")):
            b = MenuButton(icon, t(text), plank, badge, size_hint=(None, None))
            b.bind(on_release=fn)
            self._put(b, self.MAIN_RECTS[key])
            self.main_btns[key] = b
        self.btn_continue = self.main_btns["continue"]
        # v1.0.0.3.7 (kullanıcı isteği): sol altta Çıkış, Market ve İstatistikler; Başarımlar düğmesi kalktı
        # (başarımlar İstatistikler penceresinin Başarımlar sekmesinde).
        self.corner_btns = {}
        for text, icon, fn, plank, rect in (
                ("İstatistikler", "stats", lambda *a: self._records("stats"), "wood", (24, 578, 210, 62)),
                ("Market", "store", lambda *a: app.open_market_menu(), "wood", (24, 650, 210, 62)),
                ("Çıkış", "exit", lambda *a: self._quit(), "red", (24, 722, 210, 62))):
            if text == "Çıkış" and _platform() == "ios":
                continue                                  # iOS'ta uygulamalar kendini kapatmaz (Apple kuralı)
            b = MenuButton(icon, t(text), plank if plank != "red" or _has_plank("red") else "wood",
                           size_hint=(None, None))
            if text == "Market":                          # v1.0.0.3.8 (kullanıcı): işlev atanana kadar pasif
                b.disabled = True
                b.opacity = 0.8                         # 0.5 iken yazısı çimenin üstünde okunmuyordu
            else:
                b.bind(on_release=fn)
            self._put(b, rect)
            b._corner = True                              # v1.0.0.3.7: ekranın tam sol alt köşesine üst üste
            self.corner_btns[text] = b
        # 1.0.0.4 (kullanıcı): ekranın sağ alt köşesinde Sürüm Geçmişi
        self.btn_history = MenuButton("scroll", t("Sürüm Geçmişi"), "wood", size_hint=(None, None))
        self.btn_history.bind(on_release=lambda *a: self._history())
        self._put(self.btn_history, (1016, 722, 240, 62))
        self.ver = Label(text="Sürüm %s" % C.VERSION_LABEL, color=(1, 0.96, 0.86, 1), bold=True,
                         halign="right", valign="middle", size_hint=(None, None), outline_width=2,
                         outline_color=(0.1, 0.08, 0.04, 1))
        self.ver._wf_keep = True                      # zemin çimen: açık yazı + koyu dış hat her temada okunur
        self._put(self.ver, (1000, 14, 260, 26), 15)
        root.bind(pos=self._fit, size=self._fit)

    # ------------------------------------------------------------ v1.0.0.3.5
    def on_pre_enter(self, *a):
        try:
            worlds = self.app.store.list()
        except Exception:
            worlds = []
        self._last = worlds[0] if worlds else None
        rects = self.MAIN_RECTS if self._last else self.FIRST_RECTS
        self.btn_continue.disabled = self._last is None
        self.btn_continue.opacity = 1.0 if self._last else 0.0
        for key, b in self.main_btns.items():
            if key in rects:
                self.items = [(w, rects[key], fs) if w is b else (w, r, fs) for w, r, fs in self.items]
        self._fit()

    def _continue(self):
        """v1.0.0.3.8 (kullanıcı): kayıtlı dünyaların bulunduğu arayüz açılır, başka bir şey görünmez."""
        self._open_enter("saved")

    def _new_world(self):
        self._open_enter("new")

    def _open_enter(self, tab):
        self.app.goto("enter")
        try:
            en = self.app.sm.get_screen("enter")
            en.set_only(tab)
        except Exception:
            pass

    def _records(self, tab):
        from ui.records import RecordsPanel
        RecordsPanel(self.app, tab).open()

    def _history(self):
        from ui.v1040_history import HistoryPanel
        HistoryPanel(self.app).open()

    def _quit(self):
        self.app.stop()

    def _put(self, w, rect, fs=None):
        self.root_fl.add_widget(w)
        self.items.append((w, rect, fs))

    def _fit(self, *a):
        W, H = self.root_fl.size
        if W < 10:
            return
        k = min(W / self.RW, H / self.RH) * ui_k()
        ts = _ts()
        ox, oy = self.root_fl.x + (W - self.RW * k) / 2.0, self.root_fl.y + (H - self.RH * k) / 2.0
        corner = [it for it in self.items if getattr(it[0], "_corner", False)]
        for w, (x, y, ww, hh), fs in self.items:
            w.size = (ww * k, hh * k)
            w.pos = (ox + x * k, oy + (self.RH - y - hh) * k)
            if getattr(w, "_corner", False):           # alttan yukarı: Çıkış, Market, İstatistikler
                i = len(corner) - 1 - [c[0] for c in corner].index(w)
                m = 12 * k
                w.pos = (self.root_fl.x + m, self.root_fl.y + m + i * (hh + 10) * k)
            if w is self.btn_history:                  # 1.0.0.4: sağ alt köşe
                w.pos = ((self.root_fl.x + self.root_fl.width) - w.width - 12 * k, self.root_fl.y + 12 * k)
            if w is self.ver:                          # 1.0.0.4.4: geniş ekranda ortada kalıyordu, sağ üst köşe
                w.pos = ((self.root_fl.x + self.root_fl.width) - w.width - 16 * k, (self.root_fl.y + self.root_fl.height) - w.height - 10 * k)
            if hasattr(w, "set_k"):
                w.set_k(k)
            if isinstance(w, MenuButton):
                w.k = k
                w.ts = ts
                w._lay()
            elif fs:
                w.font_size = fs * k * ts
                w.text_size = w.size


# ---------------------------------------------------------------------- Giriş: yeni dünya + kayıtlı dünyalar
class ModeTile(IconButton):
    """Dikey mod karosu: ikon üstte, ad altta (uzun adlar iki satıra kayar)."""

    def _lay(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        w, h = self.size
        s = min(h * 0.46, w * 0.5, dp(40))
        self._ic.size = (s, s)
        self._ic.pos = ((self.x + self.width / 2.0) - s / 2.0, (self.y + self.height) - s - dp(8))
        self.lbl.size = (w - dp(10), h - s - dp(12))
        self.lbl.pos = (self.x + dp(5), self.y + dp(4))
        self.lbl.text_size = self.lbl.size
        self.lbl.halign = "center"
        self.lbl.valign = "middle"
        self.lbl.font_size = sp(13) * self.font_scale


class ModeCard(ButtonBehavior, Widget):
    """Yeni Dünya mod kartı (referans): ahşap kart, ortada büyük ikon, altta iki satırlık ad; seçili kart yeşil."""
    text = StringProperty("")

    def __init__(self, icon, text, **kw):
        super().__init__(**kw)
        from kivy.graphics import BorderImage
        self.k = 1.0
        self.sel = False
        self.text = text
        with self.canvas:
            Color(1, 1, 1, 1)
            self._bg = BorderImage(source=ui_path("ui_mode_card"), border=(15, 15, 15, 15))
            self._ic = Rectangle(source=ui_path("ui_ic_" + icon))
        self.lbl = Label(text=text, bold=True, color=CREAM, halign="center", valign="middle",
                         outline_width=1, outline_color=(0.15, 0.08, 0.03, 1))
        self.add_widget(self.lbl)
        self.bind(pos=self._lay, size=self._lay)

    def restyle(self, kind):
        self.sel = kind == "sel"
        self._bg.source = ui_path("ui_mode_card_sel" if self.sel else "ui_mode_card")

    def _lay(self, *a):
        k = self.k
        self._bg.pos, self._bg.size = self.pos, self.size
        self._bg.display_border = [12 * k] * 4
        s = min(56 * k, self.height * 0.36)            # 1.0.0.4: 3 satırda kart alçaldı; oranlar korunur
        gap = 18 * k if self.height > 150 * k else 10 * k
        self._ic.size = (s, s)
        self._ic.pos = ((self.x + self.width / 2.0) - s / 2.0, (self.y + self.height) - s - gap)
        self.lbl.size = (self.width - 16 * k, self.height - s - gap - 10 * k)
        self.lbl.pos = (self.x + 8 * k, self.y + 8 * k)
        self.lbl.text_size = self.lbl.size
        self.lbl.font_size = (19 if self.height > 150 * k else 17.5) * k * _ts()


class CardScroll(ScrollView):
    """Mod kartları: 174x126 aralıkla 3 sütun."""
    def __init__(self, **kw):
        super().__init__(do_scroll_x=False, bar_width=dp(4), bar_color=(0.95, 0.79, 0.36, 0.9), bar_inactive_color=(0.95, 0.79, 0.36, 0.45),
                         scroll_type=["bars", "content"], **kw)
        self.box = Widget(size_hint_y=None)
        self.cards = []
        self.add_widget(self.box)

    def add_card(self, c):
        c.size_hint = (None, None)
        self.cards.append(c)
        self.box.add_widget(c)

    def set_k(self, k):
        self._k0 = k
        from .v1044_zoom import zk
        z = zk()                                       # 1.0.0.4.4 Pencere içi boyutu: kartlar büyür, sığan sütun kadar dizilir
        n = 3 if z == 1.0 else max(2, min(4, int(3 / z + 0.3)))
        cw = 162.0 if z == 1.0 else (510.0 - (n - 1) * 12) / n
        ch = 120 * z
        rows = (len(self.cards) + n - 1) // n
        self.box.height = max(self.height, (rows * (ch + 6) - 6) * k)
        for i, c in enumerate(self.cards):
            r, q = divmod(i, n)
            c.k = k * z
            c.size = (cw * k, ch * k)
            c.pos = (self.box.x + q * (cw + 12) * k, self.box.y + self.box.height - (r * (ch + 6) + ch) * k)
            c._lay()
        if not self.box.__dict__.get("_b"):
            self.box._b = 1
            self.box.bind(pos=lambda *a: self.set_k(self._k0) if self.cards else None)


def _ts():
    try:
        from kivy.app import App as _A
        return _A.get_running_app().settings.get("text_scale", 1.0)
    except Exception:
        return 1.0


class WorldCard(Widget):
    """Kayıtlı dünya satırı (referans): harita önizlemesi, ad + mod, tarih, Sil / Düzenle / Oyna."""

    def __init__(self, screen, w, k, **kw):
        from kivy.graphics import BorderImage
        from .pause import PButton
        super().__init__(size_hint_y=None, height=142 * k, **kw)
        self.k = k
        self.w = w
        with self.canvas:
            Color(1, 1, 1, 1)
            self._bg = BorderImage(source=ui_path("ui_world_card"), border=(9, 9, 9, 9))
            Color(0.15, 0.08, 0.03, 1)
            self._pf = Rectangle()
            Color(0.55, 0.57, 0.6, 1)
            self._pf2 = Rectangle()
            Color(1, 1, 1, 1)
            tex = None
            if w.get("cover"):
                from kivy.core.image import Image as CoreImage
                try:
                    tex = CoreImage(w["cover"], nocache=True).texture
                    tex.mag_filter = "nearest"
                except Exception:
                    tex = None
            self._pv = Rectangle(texture=tex) if tex else \
                Rectangle(source=ui_path("ui_ic_" + MODE_ICON.get(w["mode"], "globe")))
        mname = MODES.get(w["mode"], MODES["infinite"])["name"]
        mod_count = len(w.get("mods", []))
        self.title = Label(text="%s - %s%s" % (w["name"], mname,
                          " · Modlu (%d)" % mod_count if mod_count else ""), bold=True, color=CREAM, halign="left",
                           valign="middle", shorten=True, shorten_from="right")
        self.meta = Label(text="Mod: %s  ·  Gün %d  ·  %s" % (
            mname, w["day"], _t.strftime("%d.%m.%Y %H:%M", _t.localtime(w["saved"]))),
            color=(0.85, 0.76, 0.65, 1), halign="left", valign="middle", shorten=True)
        if w.get("ghost"):                             # 1.0.0.4.4 Acımasız: ölünmüş dünya silinmez, hayalet olarak gezilir
            from .v1044_ghost import CARD_META
            self.meta.text = CARD_META % w["day"]
            self.meta.color = (0.72, 0.9, 1, 1)
            self.title.text = w["name"]
        self.add_widget(self.title)
        self.add_widget(self.meta)
        confirm = screen._confirm == w["id"]
        self.b_del = PButton("red", "trash", "Emin misin?" if confirm else "Sil", 20, 26)
        self.b_del.bind(on_release=lambda *a: screen._delete(w["id"]))
        self.b_edit = PButton("wood", "edit", "Düzenle", 20, 28)
        self.b_edit.bind(on_release=lambda *a: screen._edit(w))
        self.b_play = PButton("green", "play", "Oyna", 1, 34, show_text=False)
        self.wide = 0
        if w.get("ghost"):
            self.b_play = PButton("blue", "ghost", "Hayalet olarak gez", 20, 34)
            self.wide = 190
        self.b_play.bind(on_release=lambda *a: screen.app.play_world(w["id"]))
        for b in (self.b_del, self.b_edit, self.b_play):
            self.add_widget(b)
        self.bind(pos=self._lay, size=self._lay)

    def _lay(self, *a):
        k = self.k
        x0, top, W = self.x, (self.y + self.height), self.width / k

        def place(wd, x, y, ww, hh):
            wd.size = (ww * k, hh * k)
            wd.pos = (x0 + x * k, top - (y + hh) * k)
        self._bg.pos, self._bg.size = self.pos, self.size
        self._bg.display_border = [9 * k] * 4
        place(self._pf, 16, 14, 176, 114)
        place(self._pf2, 19, 17, 170, 108)
        place(self._pv, 22, 20, 164, 102)
        bx = W - 372 - self.wide
        place(self.title, 212, 36, bx - 230, 36)
        place(self.meta, 212, 76, bx - 230, 30)
        self.title.font_size = 24 * k * _ts()
        self.meta.font_size = 19 * k * _ts()
        self.title.text_size = self.title.size
        self.meta.text_size = self.meta.size
        for b, (x, w_) in ((self.b_del, (bx, 112)), (self.b_edit, (bx + 124, 150)), (self.b_play, (bx + 286, 70 + self.wide))):
            place(b, x, 34, w_, 74)
            b.k = k
            b.ts = _ts()
            b._lay()


class EnterScreen(Screen):
    """v0.5.1 Yeni Dünya / Kayıtlı Dünyalar — referans görseller birebir (1280×800 tasarım alanı, tek ölçek)."""
    RW, RH = 1280.0, 800.0
    XS = (115, 292, 470, 648, 825, 1003)

    def __init__(self, app, **kw):
        super().__init__(name="enter", **kw)
        from .pause import Box, PButton, Deco
        from game.modes import CUSTOM_DEFAULTS
        self.app = app
        self.game = None
        self.mode = "infinite"
        self.tab = "new"
        self._confirm = None
        self.k = 1.0
        self.options = dict(CUSTOM_DEFAULTS)
        root = menu_layer(self, app.sprites, 0.45)
        self.root_fl = root
        self.items = []
        self.groups = {"new": [], "saved": []}
        put = self._put
        from .pause import PlankFill
        put(PlankFill(), (80, 27, 1121, 746))
        put(Box("ui_enter_frame", border=21, disp=20), (68, 15, 1145, 770))
        self.tab_new = put(PButton("green", "sparkle", "Yeni Dünya", 26, 42), (115, 40, 322, 92))
        self.tab_new.bind(on_release=lambda *a: self.set_tab("new"))
        self.tab_saved = put(PButton("red", "book", "Kayıtlı Dünyalar", 23, 40), (820, 40, 300, 92))
        from .sidepanel import close_button                   # v1.0.0.3.7: Kapat sağ üstte
        self.btn_close = put(close_button(lambda: app.goto("menu")), (1140, 30, 58, 58))
        self.tab_saved.bind(on_release=lambda *a: self.set_tab("saved"))
        self.sw_l = put(Icon_("swords"), (462, 68, 36, 36))
        self.heading = put(Label(text="Yeni Dünya", bold=True, color=(0.95, 0.79, 0.36, 1), halign="center",
                                 valign="middle", outline_width=2, outline_color=(0.2, 0.1, 0.03, 1)),
                           (380, 48, 520, 76), 44)
        self.heading.bind(text=lambda *a: Clock.schedule_once(lambda dt: self._fit(), 0))
        self.sw_r = put(Icon_("swords"), (782, 68, 36, 36))
        # ---- yeni dünya formu
        g = self.groups["new"]
        # 1.0.0.3.9 (kullanıcı: "üstteki butonlar olmayacak, soldan sağa"; seçim "Bilgiler solda"): solda ad, seed,
        # karakter ve modun açıklaması; sağda 6 oyun modu 3x2. Üstteki Yeni Dünya / Kayıtlı Dünyalar düğmeleri yok.
        self.name_in = put(self._input("Dünyanın adı"), (115, 150, 500, 86), 26, g)
        icon_in(self.name_in, "globe")
        self.seed_in = put(self._input("Seed (boşsa rastgele)"), (115, 252, 360, 86), 24, g)
        icon_in(self.seed_in, "mushrooms")
        # v1.0.0.3.4: karakter özelleştirme yalnızca giriş ekranında (oyuncu profili, her dünyaya uygulanır)
        self.char_btn = put(PButton("wood", "person", "Karakter", 20, 40, lay="stack"), (490, 252, 125, 86), None, g)
        self.char_btn.bind(on_release=lambda *a: self._character())
        # v1.0.0 (kullanıcı kararı): eski görünüm; rastgele seed ve paylaşım kodu araçları Özelleştir penceresinde
        put(Deco("hline"), (650, 167, 90, 3), None, g)
        put(Deco("hline"), (1075, 167, 90, 3), None, g)
        put(Label(text="Oyun modunu seç", bold=True, color=(0.95, 0.79, 0.36, 1), halign="center", valign="middle",
                  outline_width=1, outline_color=(0.2, 0.1, 0.03, 1)), (745, 150, 325, 36), 25, g)
        self.cards = {}
        # 1.0.0.4.3: 3 sütun, ekrana 3 satır sığar, fazlası kaydırılır (kart boyu değişmedi)
        self.card_sv = put(CardScroll(), (650, 200, 522, 546), None, g)       # 1.0.0.4.4 (kullanıcı): modlar pencerenin altına kadar
        for m in MODE_ORDER:
            c = ModeCard(MODE_ICON.get(m, "sparkle"), MODES[m]["name"])
            c.bind(on_release=lambda btn, mm=m: self._pick(mm, ask=True))
            self.card_sv.add_card(c)
            self.cards[m] = c
        put(Box("ui_enter_desc", border=9, disp=9), (115, 356, 500, 216), None, g)
        self.desc_title = put(Label(text="", bold=True, color=(0.95, 0.79, 0.36, 1), halign="left", valign="middle",
                                    markup=True), (138, 364, 455, 40), 24, g)
        put(Deco("hline"), (133, 407, 465, 2), None, g)
        self.mode_desc = put(Label(text="", color=(0.92, 0.85, 0.75, 1), halign="left", valign="top",
                                   markup=True), (138, 416, 455, 150), 19, g)
        self.mode_desc._wrap = True                    # dar sütunda satır kaydırır (küçülmez)
        self.status = put(Label(text="", color=CREAM, halign="center", valign="middle"), (115, 586, 500, 66), 18, g)
        # v1.0.0.3.8 (kullanıcı): sol alttaki Geri düğmesi kalktı (sağ üstteki Kapat ana menüye döner)
        self.back = None
        self.opt_btn = put(PButton("amber", "gears", "Oynanış Ayarları", 20, 32), (115, 666, 244, 80), None, g)      # 1.0.0.4.4 (kullanıcı): sol altta
        self.opt_btn.bind(on_release=lambda *a: self._options())
        self.go = put(PButton("green", "sword", "Dünyayı Oluştur", 20, 32), (371, 666, 244, 80), None, g)
        self.go.bind(on_release=lambda *a: self._create())
        # ---- kayıtlı dünyalar
        self.saved = None
        self._new_saved()
        root.bind(pos=self._fit, size=self._fit)
        self._pick("infinite")
        self.set_tab("new")

    def _character(self):
        from .panels5 import CharacterPanel, ProfileScreen
        CharacterPanel(ProfileScreen(self.app)).open()

    def _input(self, hint):
        ti = TextInput(hint_text=hint, multiline=False, background_normal=ui_path("ui_enter_input"),
                       background_active=ui_path("ui_enter_input"), border=(9, 9, 9, 9), foreground_color=CREAM,
                       hint_text_color=(0.79, 0.70, 0.58, 1), cursor_color=(1, 0.85, 0.4, 1), write_tab=False,
                       size_hint=(None, None))
        return ti

    def _new_saved(self):
        if self.saved is not None:
            self.root_fl.remove_widget(self.saved)
            self.items = [it for it in self.items if it[0] is not self.saved]
            self.groups["saved"] = [w for w in self.groups["saved"] if w is not self.saved]
        self.saved = ScrollView(do_scroll_x=False, bar_width=dp(5), bar_color=(0.6, 0.42, 0.22, 1),
                                bar_inactive_color=(0.5, 0.34, 0.18, 0.8), size_hint=(None, None))
        self.list = GridLayout(cols=1, size_hint_y=None, spacing=14 * self.k, padding=(0, 0, 8 * self.k, 0))
        self.list.bind(minimum_height=self.list.setter("height"))
        self.saved.add_widget(self.list)
        # v1.0.0.3.8 (kullanıcı): sol alttaki Ana Menü düğmesi kalktı; liste aşağıya kadar uzar (Kapat sağ üstte)
        self._put(self.saved, (100, 148, 1080, 600), None, self.groups["saved"])

    def _put(self, w, rect, fs=None, group=None):
        self.root_fl.add_widget(w)
        self.items.append((w, rect, fs))
        if group is not None:
            group.append(w)
        return w

    def _fit(self, *a):
        W, H = self.root_fl.size
        if W < 10:
            return
        k = min(W / self.RW, H / self.RH) * ui_k()
        ox, oy = self.root_fl.x + (W - self.RW * k) / 2.0, self.root_fl.y + (H - self.RH * k) / 2.0
        ts = _ts()
        from .v1044_zoom import zk
        z = zk()
        form = set(self.groups["new"]) if z != 1.0 else ()    # 1.0.0.4.4 Pencere içi boyutu: formun yazıları
        hidden = set(self.groups["saved"] if self.tab == "new" else self.groups["new"])
        hidden |= {self.tab_new, self.tab_saved}          # 1.0.0.3.9: üstte sekme düğmeleri yok
        for w, (x, y, ww, hh), fs in self.items:
            if w in form and fs:
                fs = fs * min(z, 1.1 if w is self.seed_in else 1.3)
            w.size_hint = (None, None)
            w.size = (ww * k, hh * k)
            w.pos = (ox + x * k, oy + (self.RH - y - hh) * k)
            if w in hidden:                 # gizli sekme: ekran dışına (dokunuşları yutmasın)
                w.pos = (-20000, -20000)
            if hasattr(w, "set_k"):
                w.set_k(k)
            if hasattr(w, "_lay") and hasattr(w, "k"):
                w.k = k * (min(z, 1.25) if w in form else 1.0)
                if hasattr(w, "ts"):
                    w.ts = ts
                w._lay()
            if isinstance(w, TextInput) and fs:
                w.font_size = fs * k * ts
                w.padding = (22 * k, (hh * k - fs * k * ts * 1.25) / 2.0, 60 * k, 0)
                from .craftui import refresh_input
                refresh_input(w)
            elif isinstance(w, Label) and fs and getattr(w, "_wrap", False):
                w.font_size = fs * k * ts
                w.text_size = (w.width, None)
                w.texture_update()
                while w.texture_size[1] > w.height > 0 and w.font_size > fs * k * ts * 0.7:
                    w.font_size *= 0.95                       # uzun açıklama + uyarı kutuya sığsın
                    w.texture_update()
                w.text_size = w.size
            elif isinstance(w, Label) and fs:
                w.font_size = fs * k * ts
                w.text_size = (None, None)
                w.texture_update()
                if w.texture_size[0] > w.width > 0:          # sığmazsa küçülür (iki satıra kaymaz)
                    w.font_size *= w.width / float(w.texture_size[0] + 2)
                w.text_size = w.size
        if abs(k - self.k) > 0.01:
            self.k = k
            if self.tab == "saved":
                self.refresh()

    def on_leave(self, *a):
        if getattr(self, "only", None):
            self.only = None
            for b in (self.tab_new, self.tab_saved):
                b.opacity = 1
                b.disabled = False

    def set_only(self, tab):
        """v1.0.0.3.8 (kullanıcı): ana menüden Devam Et ile gelince yalnız kayıtlı dünyalar görünür (sekme
        düğmeleri gizli); Yeni Dünya Oluştur ile gelince yeni dünya formu açılır."""
        self.only = tab if tab == "saved" else None
        for b in (self.tab_new, self.tab_saved):
            vis = self.only is None
            b.opacity = 1 if vis else 0
            b.disabled = not vis
        self.set_tab(tab)

    def set_tab(self, tab):
        self.tab = tab
        n = len(self.app.store.list())
        self.heading.text = "Yeni Dünya" if tab == "new" else "Kayıtlı Dünyalar"
        self.tab_saved.text = self.tab_saved.lbl.text = "Kayıtlı Dünyalar (%d)" % n
        self.tab_saved.kind = "red" if tab == "new" else "green"
        self.tab_saved._state()
        self.sw_l.opacity = self.sw_r.opacity = 1 if tab == "new" else 0
        for w in self.groups["new"]:
            w.opacity = 1 if tab == "new" else 0
            w.disabled = tab != "new"                  # v1.0.0.3.5: gizli sekmenin düğmeleri dokunuş almaz
        if tab == "saved":
            self.refresh()
        for w in self.groups["saved"]:
            w.opacity = 1 if tab == "saved" else 0
            w.disabled = tab != "saved"
        self._fit()

    def _pick(self, m, ask=False):
        self.mode = m
        for k, b in self.cards.items():
            b.restyle("sel" if k == m else "wood")
        from game.modes import MODE_INFO
        from ui.panels6 import summary
        info = MODE_INFO.get(m, {})
        warn = "\n[color=ff9a88]%s[/color]" % info["warn"] if info.get("warn") else ""
        self.desc_title.text = MODES[m]["name"]
        sm_ = summary(getattr(self, "options", {}))
        on_ = [x["name"] for x in self.app.mod_store.world_mods() if x["id"] in self.options["mods_on"]] \
            if getattr(self, "options", {}).get("mods_on") else []
        if on_:
            sm_ = ("" if sm_ == "Varsayılan ayarlar" else sm_ + " · ") + "Modlar: " + ", ".join(on_)
        self.mode_desc.text = "%s\n[b]Zorluk:[/b] %s  ·  [b]Ölüm:[/b] %s%s" % (
            MODES[m]["desc"], info.get("difficulty", ""), info.get("death", ""),
            warn + ("" if sm_ == "Varsayılan ayarlar" else "\n[color=a8d0f0]%s[/color]" % sm_))
        self._fit()
        if ask and m == "custom":
            self._custom()

    def _options(self):
        from ui.panels6 import WorldOptionsPanel
        m = self.options.get("base_mode") if self.mode == "custom" else self.mode
        if m not in MODES or m == "custom":
            # v1.0.0.3.7 (kullanıcı: iki panel aynı özelliği sunamaz): Oynanış Ayarları hiçbir zaman dünya üretimi
            # penceresini açmaz; Özelleştirilmiş Dünya'da önce oyun modu seçilir.
            self.status.text = "Oynanış ayarları için önce Özelleştirilmiş Dünya'da oyun modunu seç."
            return
        WorldOptionsPanel(self.options, lambda: self._pick(self.mode), mode=m, seed_tools=self,
                          heading="Oynanış Ayarları — %s" % MODES[m]["name"]).open()

    def _custom(self):
        from ui.panels6 import WorldOptionsPanel
        WorldOptionsPanel(self.options, lambda: self._pick(self.mode), mode="custom", seed_tools=self,
                          heading="Özelleştirilmiş Dünya",
                          note="Önce 6 moddan birini seç: kurallar o moddan gelir. Bu ayarlar dünyanın üretimini "
                               "belirler ve dünya oluştuktan sonra değişmez. Oynanış ayarları ayrı: Oynanış Ayarları düğmesi.").open()

    def on_pre_enter(self, *a):
        self.status.text = ""
        self.set_tab(self.tab)

    def refresh(self):
        from .v1044_zoom import zk
        self._new_saved()
        worlds = self.app.store.list()
        if not worlds:
            self.list.add_widget(Label(text="Henüz kayıtlı bir dünyan yok. 'Yeni Dünya' ile başla!",
                                       size_hint_y=None, height=80 * self.k, color=CREAM,
                                       font_size=22 * self.k * _ts()))
        for w in worlds:
            self.list.add_widget(WorldCard(self, w, self.k * zk()))
        self._fit_saved()

    def _fit_saved(self):
        Clock.schedule_once(lambda dt: self._fit(), 0)

    def _edit(self, w):
        from ui.panels6 import WorldEditPanel
        WorldEditPanel(self.app, w, lambda: self.set_tab("saved")).open()

    def _market(self, wid):
        from ui.panels6 import MarketPanel
        MarketPanel(self.app, wid=wid).open()

    def _delete(self, wid):
        if self._confirm == wid:
            self.app.store.delete(wid)
            self._confirm = None
        else:
            self._confirm = wid
        self.set_tab("saved")

    # ---------------------------------------------------------------- v0.6.0 seed sistemi
    def random_seed(self):
        import random
        self.seed_in.text = str(random.randrange(1, 2 ** 31 - 1))
        self.status.text = "Rastgele seed üretildi."

    def copy_share(self):
        from kivy.core.clipboard import Clipboard
        from game.modes import share_code
        txt = self.seed_in.text.strip()
        if not txt or txt.upper().startswith("WF-"):
            self.random_seed()
            txt = self.seed_in.text
        from game.game_state import parse_seed
        code = share_code(parse_seed(txt), self.mode, self.options)
        self.last_share = code
        try:
            Clipboard.copy(code)
            self.status.text = "Paylaşım kodu kopyalandı (seed + mod + ayarlar)."
        except Exception:
            self.status.text = "Kod: %s" % code

    def paste_share(self):
        from kivy.core.clipboard import Clipboard
        try:
            txt = (Clipboard.paste() or "").strip()
        except Exception:
            txt = ""
        if not txt:
            self.status.text = "Panoda kod ya da seed yok."
            return
        self.seed_in.text = txt[:200]
        self.apply_share(txt)

    def apply_share(self, txt):
        """WF- kodunu çözüp seed, mod ve ayarları uygular. Düz metin/sayı ise seed olarak kalır."""
        from game.modes import parse_share_code
        res = parse_share_code(txt)
        if res is None:
            if txt.upper().startswith("WF-"):
                self.status.text = "Kod geçersiz ya da bozuk."
                return False
            return True
        seed, mode, opts = res
        self.seed_in.text = str(seed)
        self.options.clear()
        self.options.update(opts)
        self._pick(mode)
        self.status.text = "Kod uygulandı: %s, seed %s." % (MODES[mode]["name"], seed)
        return True

    def _need_character(self, go):
        """1.0.0.4.4 (kullanıcı): kişilik ve başlangıç eşyası seçmek zorunlu değil. Karakterini hiç kaydetmemiş olana Karakter
        ekranı bir kez açılır, "Kaydet ve Oyna" deyince kaldığı yerden sürer. True: ekran açıldı."""
        if self.app.settings.get("look"):
            return False
        from .panels5 import CharacterPanel, ProfileScreen
        p = CharacterPanel(ProfileScreen(self.app))
        p.bind(on_dismiss=lambda *a: go() if p.done44 else None)
        self.char_panel = p
        p.open()
        return True

    def _create(self):
        if self.tab != "new" or self._need_character(self._create):
            return
        name = self.name_in.text.strip() or None
        raw = self.seed_in.text.strip()
        if raw.upper().startswith("WF-") and not self.apply_share(raw):
            return
        seed = self.seed_in.text.strip() or None
        mode, opts = self.mode, dict(self.options)
        if mode == "custom":                              # v1.0.0: taban mod zorunlu
            base = opts.get("base_mode")
            if base not in MODES or base == "custom":
                self.status.text = "Özelleştirilmiş dünya için önce 6 moddan birini seç."
                self._custom()
                return
            mode = base
            opts["custom_world"] = True
        else:
            from game.modes import WORLDGEN_KEYS
            for k in WORLDGEN_KEYS:                       # dünya üretimi ayarları yalnız Özelleştirilmiş Dünya'da
                opts.pop(k, None)
            opts.pop("extra_modes", None)                 # çoklu mod yalnız Özelleştirilmiş Dünya'da
            opts.pop("base_mode", None)
        self.name_in.text = self.seed_in.text = ""
        if self.options.get("mods_on"):                   # 1.0.0.4.3: sonraki dünyada modlar yine kapalı başlar
            from game.v1043.modfile43 import toggle
            for m_ in self.app.mod_store.world_mods():
                if m_["id"] in self.options["mods_on"]:
                    toggle(self.options, m_, False)
        go = lambda: self.app.create_world(name, seed, mode, opts)      # noqa: E731
        st = self.app.settings
        if not st.get("tut_asked") and not self.app.store.list():
            self._ask_tutorial(go)                     # v1.0.0.3.8 (kullanıcı): ilk dünyada öğretici sorulur
            return
        go()

    def _ask_tutorial(self, go):
        from .panels6 import WoodModal
        from .theme import IconButton
        m = WoodModal(size_hint=(0.6, 0.68))
        m.root_box.add_widget(Label(text="Öğretici gösterilsin mi?", bold=True, color=(0.95, 0.79, 0.36, 1),
                                    font_size=sp(24), size_hint_y=None, height=dp(46)))
        lb = Label(text="Öğretici açıkken ekranın üstünde sırayla kısa görevler gösterilir (hareket, odun toplama, "
                        "çanta, üretim, inşa, kamp ateşi). Sonradan Ayarlar > Genel'den değiştirebilirsin.",
                   color=CREAM, font_size=sp(15), halign="center", valign="middle")
        lb.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        m.root_box.add_widget(lb)
        row = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(10))

        done = []

        def pick(on):
            if done:
                return
            done.append(on)
            print("WFTUT secim=%s" % on)
            self.app.set_setting("tutorial", bool(on))
            self.app.set_setting("tut_asked", True)
            m.dismiss()
            Clock.schedule_once(lambda dt: go(), 0.05)
        # Geri tuşu / pencere dışına dokunma: "Hayır" sayılır ve dünya yine oluşturulur (Dünyayı Oluştur'a basılmıştı)
        m.bind(on_dismiss=lambda *a: pick(False) if not done else None)
        y = IconButton("check", "Evet", kind="green")
        y.bind(on_release=lambda *a: pick(True))
        n = IconButton("close", "Hayır", kind="wood")
        n.bind(on_release=lambda *a: pick(False))
        row.add_widget(y)
        row.add_widget(n)
        m.root_box.add_widget(row)
        self.tut_modal = m
        print("WFTUT soru acildi")
        m.open()


class Icon_(Widget):
    def __init__(self, name, **kw):
        super().__init__(**kw)
        with self.canvas:
            Color(1, 1, 1, 1)
            self._r = Rectangle(source=ui_path("ui_ic_" + name))
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        self._r.pos, self._r.size = self.pos, self.size


# ---------------------------------------------------------------------- oyun hakkında
def last_crash(text, version=None):
    """Çalışan sürümün son hata kaydı ("" = yok). Eski sürümlerin kaydı dosyada kalır ama burada gösterilmez (1.0.0.4.4)."""
    tag = "(sürüm %s)" % (version or C.VERSION_LABEL)
    own = [q for q in ("\n" + text).split("\n--- ")[1:] if tag in q.split("\n", 1)[0]]
    return ("--- " + own[-1])[-1500:].strip() if own else ""


class AboutScreen(Screen):
    def __init__(self, app, **kw):
        super().__init__(name="about", **kw)
        self.app = app
        self.game = None
        root = menu_layer(self, app.sprites)
        box = wood_box(orientation="vertical", size_hint=(0.82, 0.92), pos_hint={"center_x": 0.5, "center_y": 0.5},
                       padding=(dp(28), dp(16)), spacing=dp(8))
        from kivy.uix.floatlayout import FloatLayout as _FL
        from .sidepanel import close_button
        top_ = _FL(size_hint_y=None, height=dp(96))              # v1.0.0.3.7: Kapat sağ üstte
        lg = Image(source=brand("logo"), size_hint=(1, 1), pos_hint={"x": 0, "y": 0}, allow_stretch=True,
                   keep_ratio=True)
        top_.add_widget(lg)
        xb = close_button(lambda: app.goto("menu"))
        xb.pos_hint = {"right": 1, "top": 1}
        top_.add_widget(xb)
        self.btn_close = xb
        box.add_widget(top_)
        sv = ScrollView(do_scroll_x=False)
        self.txt = Label(markup=True, color=CREAM, font_size=sp(14), halign="left", valign="top", size_hint_y=None)
        self.txt.bind(width=lambda l, w: setattr(l, "text_size", (w, None)),
                      texture_size=lambda l, s: setattr(l, "height", s[1]))
        sv.add_widget(self.txt)
        box.add_widget(sv)
        back = IconButton("back", "Ana Menü", kind="wood", size_hint_y=None, height=dp(52))
        back.bind(on_release=lambda *a: app.goto("menu"))
        box.add_widget(back)
        root.add_widget(box)

    def on_pre_enter(self, *a):
        crash = ""
        p = os.path.join(self.app.user_data_dir, "crash.log")
        if os.path.exists(p):
            try:
                with open(p, encoding="utf-8", errors="replace") as f:
                    f.seek(max(0, os.path.getsize(p) - 60000))
                    last = last_crash(f.read())
                crash = "" if not last else "\n\n[b][color=ff9a88]Son hata kaydı[/color][/b] (oyun kapanmadan yakalandı):\n[size=11sp]%s[/size]" % \
                        last.replace("[", "(").replace("]", ")")
            except OSError:
                pass
        self.txt.text = (
            "[b][size=18sp]Wildera Survival[/size][/b]  ·  sürüm %s\n\n"
            "Sonsuz, rastgele oluşturulan bir dünyada hayatta kal: kaynak topla, üret, inşa et, mağaralara in, "
            "boss'larla savaş. Her dünya kendi seed'iyle oluşur ve otomatik kaydedilir.\n\n"
            "[b][color=f0c860]Oyun modları[/color][/b]\n%s\n\n"
            "[b][color=f0c860]Kontroller[/color][/b]\n"
            "Sol alttaki yön çubuğu: hareket (sonuna kadar it = koş)  ·  Vur/Topla: saldır, topla, kaz (basılı tut)  ·  "
            "Kullan: seçili eşyayı ye/iç/yerleştir  ·  Üret: üretim  ·  Kaçın / Savun: savaş  ·  "
            "Mini haritaya dokun: büyük harita. Tuşların yerini ve boyutunu Ayarlar > Kontroller'den değiştirebilirsin.\n\n"
            "[b][color=f0c860]Emeği geçenler[/color][/b]\n"
            "Oyun kodu ile çizimlerin ve seslerin çoğu projeye özel üretildi. Kivy ile geliştirildi.\n"
            "Yazı tipleri: Bitter ve Fira Sans (SIL Open Font License 1.1).\n"
            "[b]Kullanılan paketler[/b] (oyuna uyarlandı, bazı parçaları değiştirildi):\n"
            "• [b]Icons Essential[/b], Crusenho: arayüz ikonları. crusenho.itch.io, lisansı CC BY 4.0 "
            "(creativecommons.org/licenses/by/4.0)\n"
            "• [b]16x16 Icon Pack[/b], Omar Ibrahem: eşya ikonları. omar-ibrahem.itch.io\n"
            "• [b]RPG UI pack[/b], Franuka: Fantezi arayüzü. franuka.itch.io\n"
            "• [b]Pixel-RPG Animated HUD[/b], Snoblin: Fantezi göstergeleri\n"
            "• [b]Cozy UI Sounds[/b], Spaceyyy: arayüz sesleri%s") % (
            C.VERSION_LABEL, "\n".join("• [b]%s[/b]: %s" % (MODES[m]["name"], MODES[m]["desc"]) for m in MODE_ORDER),
            crash)


# ---------------------------------------------------------------------- yükleme ekranı
class LoadingScreen(Screen):
    """1.0.0.4.4: hareketli yükleme ekranı (ui/v1044_load.py), oyun adı, yapılan iş, yüzde, çubuk ve ipucu.
    run(gen, done): gen her adımda (oran, metin) üretir. Uzun iş için (oran, metin, iş, bitince oran) üretir: iş ayrı iş
    parçacığında çalışır, sahne bu sırada oynar; işin sonucu yield'in değeridir. Sonuç Kivy nesnesi kuramaz."""

    def __init__(self, app, **kw):
        super().__init__(name="loading", **kw)
        self.app = app
        self.game = None
        root = self.box = FloatLayout()
        with root.canvas.before:
            Color(0.118, 0.204, 0.125, 1)
            self._bg = Rectangle()
        root.bind(size=self._place, pos=self._place)
        self.stage = Widget()
        root.add_widget(self.stage)
        self.logo = Image(source=brand("logo"), size_hint=(None, None), allow_stretch=True)
        root.add_widget(self.logo)
        self.plate = Widget(size_hint=(None, None))
        with self.plate.canvas:
            Color(0.05, 0.04, 0.09, 0.46)
            self._pl = RoundedRectangle()
        root.add_widget(self.plate)
        out = dict(outline_width=2, outline_color=(.08, .06, .12), size_hint=(None, None), halign="center", valign="middle")
        self.lbl = Label(text="Yükleniyor…", bold=True, color=(1, .98, .92, 1), **out)
        root.add_widget(self.lbl)
        self.bar = Widget(size_hint=(None, None))
        with self.bar.canvas:
            self._b = []
            for c in ((.15, .1, .16), (.65, .44, .27), (.23, .15, .18), (.94, .69, .24), (1, .86, .46), (1, .96, .77)):
                Color(*c)
                self._b.append(Rectangle())
        root.add_widget(self.bar)
        self.tip = Label(text="", color=(.93, .92, .88, 1), **out)
        root.add_widget(self.tip)
        self.add_widget(root)
        self.frac = self.shown = 0.0
        self.scene = None
        self._ev = None
        self.t = 0.0
        self.txt = ""

    # ------------------------------------------------------------ yerleşim
    def _place(self, *a):
        b = self.box
        x, y, w, h = b.x, b.y, b.width, b.height
        self._bg.pos, self._bg.size = b.pos, b.size
        self.stage.pos, self.stage.size = b.pos, b.size
        side = self.scene is not None and self.scene.side
        cw = min(w * (.44 if side else .74), h * (.98 if side else 1.5))              # yazı sütununun eni
        cx = x + (w * .03 + cw / 2 if side else w / 2)
        lh = h * (.36 if side else .245)
        self.logo.size = (min(cw, lh * 1152 / 496.0), lh)
        self.logo.pos = (cx - self.logo.width / 2, y + (h * .53 if side else h * .985 - lh))
        fs, ft, bh = min(h * .05, cw / 15.0), h * .037, h * .03
        tip = self.tip
        tip.font_size = ft
        lines = 2 if side else 1
        top = y + (h * .5 if side else h * .2)
        self.lbl.font_size = fs
        self.lbl.size = self.lbl.text_size = (cw, fs * 1.35)
        self.lbl.pos = (cx - cw / 2, top - fs * 1.35)
        self.bar.size = (cw * .9, bh)
        self.bar.pos = (cx - cw * .45, self.lbl.y - bh - h * .008)
        tip.size = tip.text_size = (cw, ft * 1.3 * lines)
        tip.pos = (cx - cw / 2, self.bar.y - tip.height - h * .012)
        p = h * .014
        self.plate.pos = self._pl.pos = (cx - cw / 2 - p, tip.y - p)
        self.plate.size = self._pl.size = (cw + 2 * p, top - tip.y + 2 * p)
        self._pl.radius = [h * .022]
        self._lay()

    def _lay(self, *a):
        b, q = self.bar, self._b
        u = max(1.0, round(self.box.height / 240.0))
        x, y, w, h = round(b.x), round(b.y), round(b.width), round(b.height)
        q[0].pos, q[0].size = (x - 2 * u, y - 2 * u), (w + 4 * u, h + 4 * u)
        q[1].pos, q[1].size = (x - u, y - u), (w + 2 * u, h + 2 * u)
        q[2].pos, q[2].size = (x, y), (w, h)
        f = round(w * self.shown)
        q[3].pos, q[3].size = (x, y), (f, h)
        q[4].pos, q[4].size = (x, y + round(h * .6)), (f, h - round(h * .6))
        gw = h * 1.3
        gx = x + (self.t * w * .45) % (w + 3 * gw) - gw
        x0, x1 = max(x, gx), min(x + f, gx + gw)
        q[5].pos, q[5].size = (x0, y), (max(0, x1 - x0), h)

    # ------------------------------------------------------------ sahne
    def _open(self):
        self._close()
        try:
            from ui import v1044_load as V
            self.scene = V.BY[V.current(self.app.settings)]()
            self.stage.canvas.add(self.scene.g)
        except Exception:                                    # sahne açılamazsa düz arka planla sürer
            import traceback
            self.app.log_crash(traceback.format_exc())
            self.scene = None
        self._place()

    def _close(self):
        self.stage.canvas.clear()
        self.scene = None

    def on_leave(self, *a):
        if self._ev is not None:
            self._ev.cancel()
            self._ev = None
        self._close()

    def _frame(self, dt):
        self.t += min(dt, .1)
        d = self.frac - self.shown
        self.shown = self.frac if abs(d) < .002 else self.shown + d * min(1.0, dt * (9 if self.frac < 1 else 22))
        s = "%s  %%%d" % (self.txt, round(self.shown * 100))
        if self.lbl.text != s:
            self.lbl.text = s
        self._lay()
        if self.scene is not None:
            try:
                b = self.box
                self.scene.at(self.shown, self.t, b.x, b.y, b.width, b.height)
                self.stage.canvas.ask_update()
            except Exception:
                import traceback
                self.app.log_crash(traceback.format_exc())
                self._close()
                self._place()

    # ------------------------------------------------------------ iş
    def run(self, gen, done, fail=None):
        import random
        import threading
        from game import world as GW
        self.tip.text = random.choice(TIPS)
        self.frac = self.shown = 0.0
        self.t, self.txt = 0.0, "Yükleniyor…"
        self._open()
        self._frame(0)
        self.app.sm.current = "loading"
        st = {"job": None, "end": None, "val": None, "exc": None, "f": .035}
        est = self.app.settings.get("load_t") or {}

        def start(f0, text, fn, f1):
            job = st["job"] = {"n": 0, "t": _t.time(), "f0": f0, "f1": f1, "text": text, "ok": False, "res": None, "exc": None}

            def say():
                job["n"] += 1

            def work():
                GW.ON_CHUNK[0] = say
                try:
                    job["res"] = fn()
                except BaseException as e:
                    job["exc"] = e
                finally:
                    GW.ON_CHUNK[0] = None
                    job["ok"] = True
            threading.Thread(target=work, name="wildera-yukleme", daemon=True).start()

        def advance():
            """gen'in kısa adımlarını ilerletir; uzun işte ya da süre dolunca durur."""
            t0 = _t.time()
            while _t.time() - t0 < 0.03:
                e, v = st["exc"], st["val"]
                st["exc"] = st["val"] = None
                q = gen.throw(e) if e is not None else gen.send(v)
                self.frac, self.txt = max(self.frac, min(1.0, q[0])), q[1]
                if len(q) > 2:
                    start(q[0], q[1], q[2], q[3])
                    return

        def step(dt):
            try:
                job = st["job"]
                if job is not None and job["ok"]:
                    st["job"] = None
                    st["val"], st["exc"] = job["res"], job["exc"]
                    k = "%s" % job["text"]
                    if job["exc"] is None:
                        est[k] = round(.5 * est.get(k, _t.time() - job["t"]) + .5 * (_t.time() - job["t"]), 2)
                    self.frac = max(self.frac, job["f1"])
                elif job is not None:                        # yüklenen bölge sayısı; bölge üretmeyen işte geçen süre
                    T = max(.4, est.get(job["text"], 3.0))
                    f = max(min(1.0, job["n"] / 25.0), 1 - 2.718 ** (-1.6 * (_t.time() - job["t"]) / T))
                    self.frac = max(self.frac, job["f0"] + (job["f1"] - job["f0"]) * min(.96, f))
                if st["job"] is None and st["end"] is None:
                    advance()
            except StopIteration as e:
                st["end"], st["val"] = _t.time(), e.value
                self.frac = 1.0
            except Exception as e:     # yükleme hatası oyunu kapatmasın
                import traceback
                err = e
                self.app.log_crash(traceback.format_exc())
                self._ev = None
                self.txt = "Yüklenemedi: %s" % err
                self.lbl.text = self.txt
                if fail:
                    Clock.schedule_once(lambda dt: fail(err), 2.5)
                return False
            self._frame(dt)
            if st["end"] is not None and (self.shown > .995 or _t.time() - st["end"] > .15):
                self.shown = 1.0
                self._frame(0)
                if self.app.settings.get("load_t") != est:
                    self.app.set_setting("load_t", dict(est))
                self._ev = None
                val = st["val"]
                Clock.schedule_once(lambda dt: done(val), 0)
                return False
        if self._ev is not None:
            self._ev.cancel()
        self._ev = Clock.schedule_interval(step, 1 / 25.0)


# ---------------------------------------------------------------------- ayarlar (menü ve oyunda aynı)
class OptionsPanel(SidePanel):
    """v1.0.0.3.4: Ayarlar, Çok Oyunculu ekranı gibi solda temel düğmeler, sağda içerik; sağ üstte arama ve
    küçük kırmızı Kapat."""
    TITLE = "Ayarlar"
    # v1.0.0.3.8 (kullanıcı: "ayarlardaki tüm seçenekler yeniden listelenecek"): hiçbir ayar kalkmadı, yerleri
    # değişti. Ayrıntı: docs/AYARLAR_DUZENI.md. Genel: dil, öğretici, ekrandaki bilgiler; Kontroller: kontrol türü
    # ve dokunmatik; Arayüz: göstergeler ve oyun içi çubuklar; Erişilebilirlik: boyutlar ve altyazılar.
    TABS = (("general", "Genel", "gear2"), ("controls", "Kontroller", "hand"),
            ("kbm", "Klavye / Fare", "keyboard"), ("pad", "Kumanda", "target"),
            ("video", "Görüntü", "sun"), ("perf", "Performans", "chart"), ("ui", "Arayüz", "layout"),
            ("look", "Tema ve Doku", "palette"), ("sound", "Ses", "sound"), ("access", "Erişilebilirlik", "eye"),
            ("beta", "Beta", "sparkle"), ("mods", "Modlar", "book"))
    BETA = (("smooth_cam", "Yumuşak kamera", "Kamera karakteri hafif gecikmeyle, yumuşakça izler."),
            ("magnet", "Güçlü mıknatıs", "Yerdeki eşyalar iki kat uzaktan çekilir."))

    def __init__(self, app, screen=None, **kw):
        self.app = app
        self.screen = screen
        super().__init__(**kw)
        self.show("general")

    def _combat_setup(self):
        """v1.0.0.3.5: v1.1.0 savaş düğmelerini özelleştirme (oyun içindeyse değişiklik hemen ekrana yansır)."""
        from ui.combat_controls import CombatControlsSetup
        gs = None
        try:
            gs = self.app.sm.get_screen("game")
        except Exception:
            pass
        CombatControlsSetup(getattr(gs, "combat_controls", None)).open()

    def mods_host(self):
        if getattr(self, "_mods44", None) is None:
            from ui.v1044_modset import ModSection
            self._mods44 = ModSection(self)
        return self._mods44

    def show(self, key):
        if key != "mods" and getattr(self, "_mods44", None) is not None:
            self._mods44.detach()
        super().show(key)
        b = self.tab_btns.get(key)
        if b is not None and self.parent is not None or key == "mods":       # seçili bölüm soldaki listede görünsün
            Clock.schedule_once(lambda dt: b.parent and b.parent.parent.scroll_to(b, padding=dp(6), animate=False), 0.05)

    def _apply_search(self):
        if self.query and getattr(self, "_mods44", None) is not None:
            self._mods44.detach()
        super()._apply_search()

    def build_tab(self, key, add):
        s = self.app.settings
        self.choice_btns = getattr(self, "choice_btns", {})
        if key == "general":
            from ui.i18n import LANGS
            add(self._choice("Dil", "language", LANGS, "globe"))
            add(note("Oyunun dili Türkçedir. İngilizce şimdilik ana menü, ayarlar ve oyun içi düğmelerde (beta); "
                     "yeni diller için çeviri altyapısı hazır. Dil değişince ekranlar yeniden kurulur."))
            add(self._toggle("Öğretici mod", "tutorial", "book2"))
            add(note("Öğretici mod açıkken yeni oyunculara ekranın üstünde sırayla kısa görevler gösterilir "
                     "(hareket, odun toplama, çanta, üretim, inşa, kamp ateşi)."))
            add(self._toggle("Koordinatlar", "show_coords", "coords"))
            add(self._toggle("Olay yazıları", "event_msgs", "chat"))
            add(note("Olay yazıları kapalıyken mevsim, hava ve dünya etkinliği (ör. Nadir Balık Sezonu) duyuruları "
                     "ekrana yazılmaz; etkinlikler yine olur ve Günlük'e kaydedilir."))
        elif key == "sound":
            from game.audio_map import CHANNELS
            add(self._toggle("Sesler", "sound_on", "sound"))
            add(self._slider("Genel oyun sesi", "volume", 0, 1, "sound", fmt=lambda v: "%%%d" % (v * 100)))
            icons = {"music": "sparkle", "sfx": "sound", "ambient": "leaf", "blocks": "cube", "hostile": "skull",
                     "friendly": "paw", "players": "person", "weather": "cloud"}
            for ch, name in CHANNELS:
                add(self._slider(name, "vol_" + ch, 0, 1, icons.get(ch, "sound"), fmt=lambda v: "%%%d" % (v * 100)))
            add(self._toggle("Savaş sesleri", "sfx_combat", "sword"))
            add(note("Ses efektleri; bloklar, düşman ve dost canlılar ile oyuncu seslerinin hepsini birlikte "
                     "kısar. Her kanal genel oyun sesiyle çarpılır."))
        elif key == "access":
            add(self._slider("Arayüz boyutu", "ui_scale", 0.7, 1.4, "layout", fmt=lambda v: "%%%d" % (v * 100),
                             live=False))
            add(self._slider("Yazı boyutu", "text_scale", 0.7, 1.6, "info", fmt=lambda v: "%%%d" % (v * 100),
                             live=False))
            add(self._slider("Pencere içi boyutu", "inner_scale", 0.8, 1.4, "layout", fmt=lambda v: "%%%d" % round(v * 100),
                             live=False))
            add(note("Arayüz ve yazı boyutu bütün ekranlara (menüler, dünya oluşturma, pencereler, oyun) aynı anda "
                     "uygulanır. Pencere içi boyutu pencereyi değiştirmeden içindeki kareleri, simgeleri, yazıları ve "
                     "düğmeleri büyütüp küçültür; sığmayan kısım kaydırılır."))
            add(self._toggle("Altyazılar", "subtitles", "chat"))
            add(note("Altyazılar açıkken oyundaki her ses (ayak, vuruş, yağmur, canlılar…) sağ altta kısa bir "
                     "açıklama olarak yazılır."))
        elif key == "pad":
            self._padbinds(add)
        elif key == "beta":
            add(note("Beta özellikleri erken erişimdir; denemek için aç. Sorun çıkarsa kapatman yeterli."))
            on_ = set(s.get("beta") or [])
            for bid, name, desc in self.BETA:
                b = IconButton("", "Açık" if bid in on_ else "Kapalı", kind="green" if bid in on_ else "wood",
                               size_hint_x=None, width=dp(130))
                b.bind(on_release=lambda btn, k=bid: self._toggle_beta(k, btn))
                r = setting_row(name, Widget(size_hint_x=0.02), "sparkle")
                r.add_widget(b)
                add(r)
                add(note(desc))
        elif key == "mods":
            self.mods_host().build(add, bool(self.query))   # 1.0.0.4.4 (kullanıcı): Modlar ayarların içinde
        elif key == "video":
            row = BoxLayout(spacing=dp(6))
            qbtns = {}

            def pick_q(qq):
                self.app.set_setting("quality", qq)
                for k2, b2 in qbtns.items():
                    b2.restyle("green" if k2 == qq else "wood")
            for q, name in (("low", "Düşük"), ("medium", "Orta"), ("high", "Yüksek")):
                b = IconButton("", name, kind="green" if s["quality"] == q else "wood")
                b.bind(on_release=lambda btn, qq=q: pick_q(qq))
                row.add_widget(b)
                qbtns[q] = b
            add(setting_row("Görüntü kalitesi", row, "quality"))
            add(self._slider("Parlaklık", "brightness", 0.6, 1.4, "sun", fmt=lambda v: "%%%d" % (v * 100)))
            add(self._slider("Görüş alanı (FOV)", "fov", 0.75, 3.0, "fov", fmt=lambda v: "%.2fx" % v))
            # v1.0.0.3.8 (cihaz testi hatası 9): FPS sınırı, chunk mesafesi ve FPS göstergesi yalnız Performans'ta
            add(self._toggle("Oyun içi efektler", "effects", "sparkle2"))
            add(self._toggle("Hava durumunu göster", "show_weather", "cloud"))
            add(note("Düşük kalite: daha az ışık ve parçacık. Efektler kapalıyken parçacık ve kare efektleri "
                     "çizilmez; hava durumu kapalıyken yağmur, kar, sis, kum ve kül perdesi gizlenir (oyun kuralları "
                     "değişmez). FPS ve chunk mesafesi Performans bölümündedir."))
        elif key == "perf":                         # v1.0.0.3.5 (v1.0.1 §5): ayrı Performans sekmesi
            row = BoxLayout(spacing=dp(6))
            pbtns = {}
            presets = {"battery": ("Pil Dostu", {"quality": "low", "fps_limit": 30, "chunk_radius": 1}),
                       "balanced": ("Dengeli", {"quality": "medium", "fps_limit": 60, "chunk_radius": 2}),
                       "best": ("En İyi Görüntü", {"quality": "high", "fps_limit": 60, "chunk_radius": 3})}

            def cur_preset():
                for pk, (_, vals) in presets.items():
                    if all(s.get(k_) == v_ for k_, v_ in vals.items()):
                        return pk
                return None

            def pick_p(pk):
                for k_, v_ in presets[pk][1].items():
                    self.app.set_setting(k_, v_)
                Clock.schedule_once(lambda dt: self.show("perf"), 0)      # alttaki seçimler de güncellensin
            cp = cur_preset()
            for pk, (name, _) in presets.items():
                b = IconButton("", name, kind="green" if pk == cp else "wood")
                b.bind(on_release=lambda btn, kk=pk: pick_p(kk))
                row.add_widget(b)
                pbtns[pk] = b
            add(setting_row("Hızlı ayar", row, "chart"))
            add(self._choice("FPS sınırı", "fps_limit", ((30, "30"), (60, "60"), (90, "90"), (120, "120"),
                                                          (0, "Sınırsız")), "quality"))
            add(self._choice("Chunk mesafesi", "chunk_radius", ((1, "Yakın"), (2, "Normal"), (3, "Uzak"),
                                                                (4, "Çok uzak")), "map"))
            add(self._toggle("FPS göstergesi", "show_fps", "quality"))
            add(note("Pil Dostu: düşük kalite, 30 FPS ve yakın chunk mesafesi; eski telefonlarda en akıcısı. "
                     "Dengeli çoğu cihaz için önerilir. En İyi Görüntü güçlü cihazlar içindir."))
        elif key == "ui":
            add(self._slider("Güvenli alan (kenar boşluğu)", "safe_area", 0.0, 0.08, "layout",
                             fmt=lambda v: "%%%d" % round(v * 100), live=False))
            add(note("Güvenli alan, çentikli ekranlarda düğmelerin kenara taşmasını önler. Arayüz ve yazı boyutu "
                     "Erişilebilirlik bölümündedir."))
            add(self._choice("Göstergeler", "stat_mode", (("icons", "Bar"), ("numbers", "Rakam")), "info"))
            from ui.v1037_bars import BAR_STYLES          # v1.0.0.3.7 (kullanıcı): 6 bar stili, varsayılan 3
            add(self._grid_choice("Bar stili", "bar_style", BAR_STYLES, "heart", 3,
                                  int(self.app.settings.get("bar_style", 3)),
                                  lambda v: self.app.set_setting("bar_style", v)))
            add(self._choice("Oyun içi düğmeler", "button_style", (("icon", "Simge"), ("both", "Simge + Yazı"),
                                                                    ("text", "Yazı")), "layout"))
            add(self._choice("İnşa çubuğu boyutu", "build_size", (("xsmall", "%65"), ("small", "%80"),
                                                                   ("normal", "%100"), ("large", "%120"),
                                                                   ("xlarge", "%140")), "build"))
            add(self._choice("İnşa düğmeleri", "build_buttons", (("icon", "Simge"), ("both", "Simge + Yazı"),
                                                                  ("text", "Yazı")), "hammer"))
            add(self._toggle("İnşa düğmesi", "show_build", "build"))      # v1.0.0.3.6: görünür ya da hiç yok
            add(self._choice("Yaratıcı araç çubuğu", "creative_bar", (("row", "Tek sıra"), ("grid", "2×3 ızgara")),
                             "grid4"))
        elif key == "look":
            self._appearance(add)                          # v1.0.0.2 birleşik mod + arayüz teması + doku
            from ui.v1044_menu import picker               # 1.0.0.4.4 giriş ekranının panoraması
            picker(self, add)
            from ui import v1044_icon                         # 1.0.0.4.4 uygulama simgesi
            v1044_icon.picker(self, add)
            from ui.v1044_load import picker as load_picker   # 1.0.0.4.4 yükleme ekranı
            load_picker(self, add)
        elif key == "kbm":
            self._keybinds(add)
        else:
            add(self._choice("Kontrol türü", "input_mode", (("touch", "Dokunmatik"), ("kbm", "Klavye / Fare")),
                             "keyboard", on_change=lambda v: self.refresh()))
            add(note("Klavye / Fare seçilince bütün dokunmatik düğmeler gizlenir; tuşlar Klavye / Fare "
                     "bölümünden değiştirilir."))
            # v1.0.0.3.4: dokunmatik iki seçenek: Normal (dokunulan yerde beliren) ve Klasik (sabit, düğme gibi)
            add(self._choice("Dokunmatik çubuk", "touch_style", (("normal", "Normal"), ("classic", "Klasik (sabit)"),
                                                                ("dpad", "Yön tuşları")),
                             "target"))
            add(note("Yön tuşları: sabit dört ok (ve aralarındaki çaprazlar); basılı tuttuğun yöne yürürsün. "
                     "Klasik çubuk yerinde durur ve yalnızca çubuğa dokununca çalışır. Çubuğun ortasına basılı "
                     "tutmak koşuyu açar, tekrar basılı tutmak yürümeye döner; sona kadar sürüklemek de koşturur. "
                     "Eylem düğmesi tektir: elindeki eşyaya ve öndeki hedefe göre vurur, toplar, yer, içer ya da "
                     "yerleştirir. Kalkan takılıyken saldırıları kendiliğinden karşılar. Çubuğu bir yöne hızlıca "
                     "iki kez itmek o yöne yuvarlanır. Günlük, Duraklat menüsündedir."))
            add(self._choice("Eylem düğmeleri", "button_mode", (("single", "Tek düğme"), ("split", "Ayrı düğmeler")),
                             "hand", on_change=lambda v: self.refresh()))         # 1.0.0.3.9
            add(note("Ayrı düğmeler: Vur / Topla'nın yanında Kullan, Savun ve Kaçın düğmeleri de ekranda olur; "
                     "istemediğini aşağıdaki Ekranda göster bölümünden gizleyebilirsin."))
            add(self._slider("Tuş boyutu", "button_scale", 0.3, 1.5, "layout", fmt=lambda v: "%%%d" % (v * 100)))
            add(self._toggle("Sol el düzeni", "left_handed", "hand"))
            row = BoxLayout(spacing=dp(6))
            ed = IconButton("layout", "Tuş yerleşimini düzenle", kind="green")
            ed.bind(on_release=lambda *a: self._edit())
            rs = IconButton("back", "Varsayılana dön", kind="wood")
            rs.bind(on_release=lambda *a: (self.app.set_setting("layout", None), self.refresh()))
            row.add_widget(ed)
            row.add_widget(rs)
            add(setting_row("Yerleşim", row, "layout", height=54))
            from ui.v1044_show import fill as _fill44, show as _show44, toggle as _tog44      # 1.0.0.4.4: düzenleyicideki Aç/Kapat ile aynı liste

            class _Add(object):                                     # fill bir kutuya ekler; burada satırlar sekmeye eklenir
                add_widget = staticmethod(add)
            self.hud_btns = {}
            _fill44(_Add, self.app, self.hud_btns, lambda k: (_tog44(self.app, k), _show44(self.app, self.hud_btns)))
            msg = ("Düzenleme ekranında tuşları sürükle; seçtiğin tuşu Büyüt/Küçült ile ayarla."
                   if self._in_game() else "Tuş yerleşimi oyun içinde düzenlenir (Duraklat > Ayarlar > Kontroller).")
            add(note(msg))

    def _toggle_beta(self, key, btn):
        on_ = set(self.app.settings.get("beta") or [])
        on_ ^= {key}
        self.app.set_setting("beta", sorted(on_))
        btn.text = "Açık" if key in on_ else "Kapalı"
        btn.restyle("green" if key in on_ else "wood")

    def _padbinds(self, add):
        """Kumanda: aç/kapa ve tuş atama (dokun, sonra kumandada yeni tuşa bas)."""
        from ui.gamepad import PAD_ACTIONS, pad_bindings, pad_label
        add(self._toggle("Kumanda desteği", "gamepad", "target"))
        add(note("Bluetooth ya da USB kumanda bağlanınca sol çubuk / yön tuşları yürütür. Bir eyleme dokun, "
                 "sonra kumandada yeni tuşuna bas."))
        pb = pad_bindings(self.app.settings)
        grid = GridLayout(cols=2, spacing=dp(5), size_hint_y=None, height=dp(((len(PAD_ACTIONS) + 1) // 2) * 46))
        grid.search_text = "kumanda gamepad " + " ".join(n for _, n in PAD_ACTIONS)
        self.pad_btns = {}
        for act, name in PAD_ACTIONS:
            b = IconButton("", "%s:  %s" % (name, pad_label(pb[act])), kind="wood")
            b.bind(on_release=lambda btn, a=act, n=name: self._padrebind(a, n, btn))
            grid.add_widget(b)
            self.pad_btns[act] = b
        add(grid)
        rs = IconButton("back", "Kumanda tuşlarını varsayılana döndür", kind="wood", size_hint_y=None, height=dp(46))
        rs.bind(on_release=lambda *a: (self.app.set_setting("padbinds", {}), self.refresh()))
        add(rs)

    def _padrebind(self, act, name, btn):
        gs = self.app.game_screen
        btn.text = "%s:  kumandada bir tuşa bas..." % name
        btn.restyle("green")

        def done(button):
            pb = dict(self.app.settings.get("padbinds") or {})
            for a2, b2 in list(pb.items()):
                if b2 == button:
                    pb.pop(a2)
            pb[act] = int(button)
            self.app.set_setting("padbinds", pb)
            self.refresh()
        gs.pad.capture = done

    def _grid_choice(self, label, key, opts, icon, cols, cur, on_pick):
        """Çok seçenekli ayar: başlık satırı + ızgara düğmeler (dar ekranda sığar)."""
        box = GridLayout(cols=1, size_hint_y=None, spacing=dp(4))
        rows = (len(opts) + cols - 1) // cols
        gl = GridLayout(cols=cols, spacing=dp(5), size_hint_y=None, height=dp(44) * rows + dp(5) * (rows - 1))
        btns = {}

        def pick(v):
            on_pick(v)
            self._appearance_sync()
        for v, name in opts:
            b = IconButton("", name, kind="green" if v == cur else "wood")
            b.bind(on_release=lambda btn, vv=v: pick(vv))
            gl.add_widget(b)
            btns[v] = b
        head = setting_row(label, Widget(size_hint_x=0.02), icon, height=34)
        box.add_widget(head)
        box.add_widget(gl)
        box.height = head.height + gl.height + dp(4)
        box.search_text = label + " " + " ".join(n for _, n in opts)
        self.choice_btns = getattr(self, "choice_btns", {})
        self.choice_btns[key] = btns
        return box

    def _appearance(self, add):
        """v1.0.0.2 (kullanıcı kararları): oyun içi doku (tarz × çözünürlük) ayrı seçilir.
        v1.0.0.3.7 (kullanıcı): arayüz teması 7 tema × 3 mod (Klasik, Gündüz, Gece); Bar stili 6 seçenek."""
        from ui.sprites import COMBOS, UI_THEMES, UI_MODES, TEXTURE_STYLES, RESOLUTIONS, split_pack, pack_name
        app = self.app
        st, rs = split_pack(app.settings.get("texture_pack", "dogal"))
        combo = next((c[0] for c in COMBOS if pack_name(c[3], c[4]) == pack_name(st, rs)), None)

        def set_combo(cid):
            c = next(c for c in COMBOS if c[0] == cid)
            app.set_setting("texture_pack", pack_name(c[3], c[4]))

        def set_style(v):
            app.set_setting("texture_pack", pack_name(v, split_pack(app.settings.get("texture_pack"))[1]))

        def set_res(v):
            app.set_setting("texture_pack", pack_name(split_pack(app.settings.get("texture_pack"))[0], v))
        add(self._grid_choice("Arayüz teması", "ui_theme37", UI_THEMES, "layout", 4,
                              app.settings.get("ui_theme37", "klasik"), lambda v: app.set_setting("ui_theme37", v)))
        # 1.0.0.4.4 (kullanıcı): Liquid Glass'ın da cam sürümü açılıp kapanır (kapalı: mat); cam etkisi ve bulanıklık ayrı ayrı
        add(self._grid_choice("Temanın cam sürümü", "ui_glass", [("on", "Açık"), ("off", "Kapalı")], "sparkle2", 2,
                              self._glass_now(), lambda v: app.set_setting(self._glass_key(), v)))
        add(self._onoff_slider("Cam etkisi", "glass_on", "glass_power", "sparkle"))
        add(self._onoff_slider("Bulanıklık", "blur_on", "glass_blur", "eye"))
        add(self._grid_choice("Tema modu", "ui_mode37", UI_MODES, "sun", 3,
                              app.settings.get("ui_mode37", "klasik"), lambda v: app.set_setting("ui_mode37", v)))
        add(self._grid_choice("Hazır doku seti", "combo", [(c[0], c[1]) for c in COMBOS],
                              "sparkle2", 4, combo, set_combo))
        add(self._grid_choice("Oyun içi doku (tarz)", "texture_pack", TEXTURE_STYLES, "map", 4, st, set_style))
        add(self._grid_choice("Arayüz sesleri", "ui_sounds", [("on", "Açık"), ("off", "Kapalı")], "sound", 2,
                              "on" if app.settings.get("ui_sounds", True) else "off",
                              lambda v: app.set_setting("ui_sounds", v == "on")))
        add(self._grid_choice("Doku çözünürlüğü", "texture_res", RESOLUTIONS, "grid4", 5, rs, set_res))
        add(Label(text="Doku paketi; eşyalar, canlılar, bitkiler, yapılar ve inşa ettiklerinin hepsine uygulanır. "
                       "32×32 ve üstünde zemin karoları 16×16 kalır (telefon belleği ve akıcılık).",
                  font_size=sp(12), color=MUTED, size_hint_y=None, height=dp(40), halign="center",
                  text_size=(dp(600), None)))

    def _glass_key(self):
        return "ui_glass_lq" if self.app.settings.get("ui_theme37", "liquid") == "liquid" else "ui_glass"

    def _glass_now(self):
        k = self._glass_key()
        return self.app.settings.get(k, "on" if k == "ui_glass_lq" else "off")

    def _onoff_slider(self, label, on_key, key, icon):
        """Kendi aç/kapat düğmesi olan kaydırıcı. Kapalıyken değeri saklanır; kaydırırken etki hemen görünür, bırakınca kaydedilir."""
        app = self.app
        fmt = lambda v: "%%%d" % round(v * 100)
        val = Label(text=fmt(app.settings[key]), size_hint_x=None, width=dp(58), color=GOLD, bold=True)
        sl = WoodSlider(min=0.0, max=1.0, value=max(0.0, min(1.0, app.settings[key])))
        b = IconButton("", "", size_hint_x=None, width=dp(96), kind="wood")

        def show():
            on = app.settings.get(on_key, True)
            b.text = "Açık" if on else "Kapalı"
            b.restyle("green" if on else "wood")
            sl.opacity = val.opacity = 1.0 if on else 0.4

        def ch(w, v):
            app.settings[key] = round(v, 2)
            val.text = fmt(v)
            if not app.settings.get(on_key, True):              # kapalıyken kaydırmak açar
                app.settings[on_key] = True
                show()
            app.glass_state()

        def done(w, t):
            if t.grab_current is w:
                app.set_setting(key, round(w.value, 2))
        sl.bind(value=ch, on_touch_up=done)
        b.bind(on_release=lambda *a: (app.set_setting(on_key, not app.settings.get(on_key, True)), show()))
        show()
        r = setting_row(label, sl, icon, val)
        r.add_widget(b)
        return r

    def _appearance_sync(self):
        from ui.sprites import COMBOS, split_pack, pack_name
        s = self.app.settings
        st, rs = split_pack(s.get("texture_pack", "dogal"))
        cur = {"texture_pack": st, "texture_res": rs, "ui_theme37": s.get("ui_theme37", "klasik"),
               "ui_mode37": s.get("ui_mode37", "klasik"), "ui_glass": self._glass_now(), "bar_style": int(s.get("bar_style", 3)),
               "ui_sounds": "on" if s.get("ui_sounds", True) else "off",
               "combo": next((c[0] for c in COMBOS if pack_name(c[3], c[4]) == pack_name(st, rs)), None)}
        for key, v in cur.items():
            for k2, b2 in getattr(self, "choice_btns", {}).get(key, {}).items():
                b2.restyle("green" if k2 == v else "wood")

    def _choice(self, label, key, opts, icon, on_change=None):
        row = BoxLayout(spacing=dp(5))
        btns = {}

        def pick(v):
            self.app.set_setting(key, v)
            for k2, b2 in btns.items():
                b2.restyle("green" if k2 == v else "wood")
            if on_change:
                Clock.schedule_once(lambda dt: on_change(v), 0)
        cur = self.app.settings.get(key)
        for v, name in opts:
            b = IconButton("", name, kind="green" if cur == v else "wood")
            b.bind(on_release=lambda btn, vv=v: pick(vv))
            row.add_widget(b)
            btns[v] = b
        self.choice_btns = getattr(self, "choice_btns", {})
        self.choice_btns[key] = btns
        return setting_row(label, row, icon)

    def _keybinds(self, add):
        """Klavye/fare: her eylemin tuşu; dokun ve yeni tuşa bas."""
        from ui.inputmap import ACTIONS, BAG_ACTIONS, bindings, label as klabel
        kb = bindings(self.app.settings)
        nt = Label(text="Fare: sol tık = Vur/Topla, sağ tık = Kullan, tekerlek = hızlı erişim. 1-9 yuvalar, "
                        "0 çanta, Esc duraklat.", font_size=sp(13), color=MUTED, size_hint_y=None, height=dp(40), halign="center")
        nt.bind(width=lambda l, w: setattr(l, "text_size", (w, None)),
                texture_size=lambda l, t_: setattr(l, "height", max(dp(40), t_[1] + dp(8))))
        add(nt)
        grid = GridLayout(cols=2, spacing=dp(5), size_hint_y=None, height=dp(((len(ACTIONS) + 1) // 2) * 46))
        self.key_btns = {}
        for act, name in ACTIONS:
            b = IconButton("", "%s:  %s" % (name, klabel(kb[act])), kind="wood")
            b.bind(on_release=lambda btn, a=act, n=name: self._rebind(a, n, btn))
            grid.add_widget(b)
            self.key_btns[act] = b
        grid.search_text = "klavye fare tuş " + " ".join(n for _, n in ACTIONS)
        add(grid)
        hd = Label(text="Çanta açıkken (aynı tuşlar oyundakilerle karışmaz)", font_size=sp(13), color=MUTED,
                   size_hint_y=None, height=dp(28), halign="center")
        hd.search_text = "klavye tuş çanta " + " ".join(n for _, n in BAG_ACTIONS)
        add(hd)
        bag = GridLayout(cols=2, spacing=dp(5), size_hint_y=None, height=dp(((len(BAG_ACTIONS) + 1) // 2) * 46))
        for act, name in BAG_ACTIONS:                    # 1.0.0.4 (kullanıcı): çanta düğmelerinin tuşları
            b = IconButton("", "%s:  %s" % (name, klabel(kb[act])), kind="wood")
            b.bind(on_release=lambda btn, a=act, n=name: self._rebind(a, n, btn))
            bag.add_widget(b)
            self.key_btns[act] = b
        bag.search_text = hd.search_text
        add(bag)
        rs = IconButton("back", "Tuşları varsayılana döndür", kind="wood", size_hint_y=None, height=dp(46))
        rs.bind(on_release=lambda *a: (self.app.set_setting("keybinds", {}), self.refresh()))
        add(rs)

    def _rebind(self, act, name, btn):
        gs = self.app.game_screen
        btn.text = "%s:  tuşa bas..." % name
        btn.restyle("green")
        from kivy.core.window import Window as _W

        def done(key):
            from ui.inputmap import rebind
            self.app.set_setting("keybinds", rebind(self.app.settings.get("keybinds"), act, key))
            self.refresh()

        def grab(win, key, scancode, codepoint, mods):
            from kivy.core.window import Keyboard
            from ui.inputmap import BAG_KEYS, SHIFTS
            names = {v: k for k, v in Keyboard.keycodes.items()}
            nm = names.get(key, codepoint or "")
            if act in BAG_KEYS and nm in SHIFTS:       # çanta tuşu: Shift + harf olabilir, harf beklenir
                return True
            _W.unbind(on_key_down=grab)
            if key == 27:
                self.refresh()
                return True
            done("shift+" + nm if act in BAG_KEYS and "shift" in (mods or ()) and nm else nm)
            return True
        _W.bind(on_key_down=grab)
        gs._capture = None

    def _in_game(self):
        gs = getattr(self.app, "game_screen", None)
        return self.screen is gs and gs is not None and gs.game is not None

    def _edit(self):
        if not self._in_game():
            return
        self.dismiss()
        Clock.schedule_once(lambda dt: self.app.game_screen.edit_layout(), 0.15)

    def _slider(self, label, key, lo, hi, icon, fmt, live=True):
        val = Label(text=fmt(self.app.settings[key]), size_hint_x=None, width=dp(64), color=GOLD, bold=True)
        sl = WoodSlider(min=lo, max=hi, value=self.app.settings[key])

        def ch(w, v):
            v = round(v, 2)
            val.text = fmt(v)
            if live:
                self.app.set_setting(key, v)

        def done(w, t):
            if not live and w.collide_point(*t.pos) or (not live and t.grab_current is w):
                self.app.set_setting(key, round(w.value, 2))   # parmak kalkınca uygula (sürüklerken titremesin)
        sl.bind(value=ch)
        if not live:
            sl.bind(on_touch_up=done)
        return setting_row(label, sl, icon, val)

    def _toggle(self, label, key, icon):
        on = self.app.settings[key]
        b = IconButton("", "Açık" if on else "Kapalı", kind="green" if on else "wood", size_hint_x=None, width=dp(130))

        def tap(*a):
            v = not self.app.settings[key]
            self.app.set_setting(key, v)
            b.text = "Açık" if v else "Kapalı"
            b.restyle("green" if v else "wood")
        b.bind(on_release=tap)
        r = setting_row(label, Widget(size_hint_x=0.02), icon)
        r.add_widget(b)
        return r
