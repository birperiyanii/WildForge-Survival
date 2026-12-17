"""v0.3.1 ön yüz: ana menü (Giriş · Çok Oyunculu · Ayarlar · Oyun Hakkında), Giriş ekranı
(dünya adı, seed, oyun modları + kayıtlı dünyalar), yükleme ekranı, ortak ayarlar penceresi."""

import os
import time as _t

from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.properties import StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from game import config as C
from game.modes import MODES, MODE_ORDER
from ui.hud import panel_bg, PANEL_BORDER
from ui.sprites import ui_path
from ui.theme import (IconButton, Plate, WoodSlider, setting_row, title, brand, CREAM, GOLD, MUTED, TITLE_FONT)

MODE_ICON = {"infinite": "mode2_infinite", "brutal": "mode2_brutal", "peaceful": "mode2_peaceful",
             "apocalypse": "mode2_apocalypse", "creative": "mode2_creative", "custom": "mode2_custom"}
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
        self._ev = Clock.schedule_interval(self._anim, 0.25)

    def _anim(self, dt):
        self.t += 1
        if self.parent and self.get_root_window():
            self._draw()

    def _draw(self, *a):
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
                         ("deer_0", 0.707, 0.5)]
            else:
                items = [("tree", 0.06, 0.62), ("tree", 0.16, 0.76), ("tree", 0.88, 0.72), ("tree", 0.96, 0.56),
                         ("bush_berries", 0.27, 0.12), ("rock", 0.74, 0.1), ("tree", 0.02, 0.14), ("tree", 0.93, 0.06),
                         ("boulder", 0.1, 0.4), ("tall_grass", 0.66, 0.26), ("mushroom", 0.38, 0.06),
                         ("flower_patch" if "flower_patch" in tex else "tall_grass", 0.82, 0.4),
                         (fire, 0.84, 0.26), ("deer_0", 0.7, 0.5)]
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
    screen.add_widget(root)
    old = getattr(screen, "_menu_bg", None)          # v0.5.0 Beta: önceki rebuild'den kalan animasyon olayını iptal et
    if old is not None and getattr(old, "_ev", None) is not None:
        old._ev.cancel()
    screen._menu_bg = root.children[0]
    return root


def wood_box(**kw):
    box = BoxLayout(**kw)
    panel_bg(box, "ui_panel_wood")
    return box


# ---------------------------------------------------------------------- ana menü
class MenuButton(ButtonBehavior, Widget):
    """Ana menü düğmesi (referans görsel): perçinli koyu ahşap çerçeve, solda ikon kutusu, sağda renkli
    damarlı levha ve ortalı yazı; istenirse kırmızı 'Beta' rozeti."""
    text = StringProperty("")

    def __init__(self, icon, text, plank, badge="", **kw):
        super().__init__(**kw)
        from kivy.graphics import BorderImage
        self.text = text
        self.k = 1.0
        with self.canvas:
            Color(1, 1, 1, 1)
            self._fr = BorderImage(source=ui_path("ui_menu_frame"), border=(15, 15, 15, 15))
            self._ib = BorderImage(source=ui_path("ui_menu_iconbox"), border=(9, 9, 9, 9))
            self._pl = BorderImage(source=ui_path("ui_plank_" + plank), border=(15, 18, 15, 18))
            self._ic = Rectangle(source=ui_path("ui_ic_" + icon))
            self._bc = Color(0, 0, 0, 0)
            self._shade = Rectangle()
        self.lbl = Label(text=text, bold=True, color=(0.97, 0.95, 0.91, 1), outline_width=2,
                         outline_color=(0.14, 0.07, 0.03, 1), halign="center", valign="middle")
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
        self._bc.rgba = (0, 0, 0, 0.22 if self.state == "down" else 0)

    def _lay(self, *a):
        k = self.k
        x, y, w, h = self.x, self.y, self.width, self.height
        self._fr.pos, self._fr.size = (x, y), (w, h)
        self._fr.display_border = [12 * k] * 4
        m = 8 * k
        ib = h - 2 * m
        self._ib.pos, self._ib.size = (x + m, y + m), (ib, ib)
        self._ib.display_border = [6 * k] * 4
        s = ib * 0.6
        self._ic.pos, self._ic.size = (x + m + (ib - s) / 2, y + m + (ib - s) / 2), (s, s)
        px = x + m + ib + 5 * k
        pw = w - (px - x) - m
        self._pl.pos, self._pl.size = (px, y + m), (pw, ib)
        self._pl.display_border = [12 * k, 14 * k, 12 * k, 14 * k]
        self._shade.pos, self._shade.size = (x, y), (w, h)
        self.lbl.font_size = 24 * k
        self.lbl.text_size = (None, None)
        self.lbl.texture_update()
        tw = self.lbl.texture_size[0]
        bw = 46 * k if self.badge else 0
        cx = px + pw / 2.0
        self.lbl.size = (tw, ib)
        self.lbl.pos = (cx - (tw + bw) / 2.0, y + m)
        if self.badge:
            self.badge.font_size = 13 * k
            self.badge.size = (40 * k, 21 * k)
            self.badge.pos = (self.lbl.right + 6 * k, self.center_y - 10.5 * k)
            self.badge.text_size = self.badge.size
            self._bb.pos, self._bb.size = self.badge.pos, self.badge.size
            self._bf.pos = (self.badge.x + k, self.badge.y + k)
            self._bf.size = (self.badge.width - 2 * k, self.badge.height - 2 * k)


class MenuScreen(Screen):
    """v0.5.1 ana menü — referans görsel (1280×800) birebir: logo + SURVIVAL şeridi, dört perçinli ahşap
    düğme, sağ altta sürüm. Öğeler görsel pikseliyle verilir ve ekrana tek ölçekle (ortalı) sığar."""
    RW, RH = 1280.0, 800.0

    def __init__(self, app, **kw):
        super().__init__(name="menu", **kw)
        self.app = app
        self.game = None
        self.rebuild()

    def rebuild(self):
        """v0.5.0 Beta (A3): Arayüz/yazı boyutu değişince menü yeni ölçülerle yeniden kurulur."""
        app = self.app
        self.clear_widgets()
        root = menu_layer(self, app.sprites, 0.25)
        self.logo = Image(source=brand("logo"), size_hint=(0.62, 0.36), pos_hint={"center_x": 0.5, "top": 0.97},
                          allow_stretch=True, keep_ratio=True)
        self.logo.texture and setattr(self.logo.texture, "mag_filter", "nearest")
        self._put(self.logo, (273, 23, 734, 288))
        for i, (text, icon, fn, plank, badge) in enumerate((
                ("Giriş", "play", lambda *a: app.goto("enter"), "green", ""),
                ("Çok Oyunculu", "globe2", lambda *a: app.goto("mp"), "blue", "Beta"),
                ("Ayarlar", "gear2", lambda *a: app.open_settings(self), "wood", ""),
                ("Oyun Hakkında", "info2", lambda *a: app.goto("about"), "wood", ""))):
            b = MenuButton(icon, text, plank, badge, size_hint=(None, None))
            b.bind(on_release=fn)
            self._put(b, (410, 345 + i * 104, 460, 86))
        # sikke marketi (v0.5.1'de onaylandı): menü sütununu bozmamak için sol alt köşede küçük düğme
        mk = MenuButton("store", "Market", "wood", size_hint=(None, None))
        mk.bind(on_release=lambda *a: app.open_market_menu())
        self._put(mk, (24, 722, 210, 62))
        self.ver = Label(text="Sürüm %s" % C.VERSION_LABEL, color=(0.85, 0.87, 0.78, 0.9), bold=True,
                         halign="right", valign="middle", size_hint=(None, None), outline_width=1,
                         outline_color=(0.1, 0.1, 0.05, 0.6))
        self._put(self.ver, (1000, 762, 260, 26), 15)
        root.bind(pos=self._fit, size=self._fit)

    def _put(self, w, rect, fs=None):
        self.root_fl.add_widget(w)
        self.items.append((w, rect, fs))

    def _fit(self, *a):
        W, H = self.root_fl.size
        if W < 10:
            return
        k = min(W / self.RW, H / self.RH)
        ox, oy = self.root_fl.x + (W - self.RW * k) / 2.0, self.root_fl.y + (H - self.RH * k) / 2.0
        for w, (x, y, ww, hh), fs in self.items:
            w.size = (ww * k, hh * k)
            w.pos = (ox + x * k, oy + (self.RH - y - hh) * k)
            if isinstance(w, MenuButton):
                w.k = k
                w._lay()
            elif fs:
                w.font_size = fs * k
                w.text_size = w.size


# ---------------------------------------------------------------------- Giriş: yeni dünya + kayıtlı dünyalar
class ModeTile(IconButton):
    """Dikey mod karosu: ikon üstte, ad altta (uzun adlar iki satıra kayar)."""

    def _lay(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        w, h = self.size
        s = min(h * 0.46, w * 0.5, dp(40))
        self._ic.size = (s, s)
        self._ic.pos = (self.center_x - s / 2.0, self.top - s - dp(8))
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
        s = 56 * k
        self._ic.size = (s, s)
        self._ic.pos = (self.center_x - s / 2.0, self.top - s - 18 * k)
        self.lbl.size = (self.width - 16 * k, self.height - s - 30 * k)
        self.lbl.pos = (self.x + 8 * k, self.y + 10 * k)
        self.lbl.text_size = self.lbl.size
        self.lbl.font_size = 19 * k * _ts()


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
        self.title = Label(text="%s - %s" % (w["name"], mname), bold=True, color=CREAM, halign="left",
                           valign="middle", shorten=True, shorten_from="right")
        self.meta = Label(text="Mod: %s  ·  Gün %d  ·  %s" % (
            mname, w["day"], _t.strftime("%d.%m.%Y %H:%M", _t.localtime(w["saved"]))),
            color=(0.85, 0.76, 0.65, 1), halign="left", valign="middle", shorten=True)
        self.add_widget(self.title)
        self.add_widget(self.meta)
        confirm = screen._confirm == w["id"]
        self.b_del = PButton("red", "trash", "Emin misin?" if confirm else "Sil", 20, 26)
        self.b_del.bind(on_release=lambda *a: screen._delete(w["id"]))
        self.b_edit = PButton("wood", "edit", "Düzenle", 20, 28)
        self.b_edit.bind(on_release=lambda *a: screen._edit(w))
        self.b_play = PButton("green", "play", "Oyna", 1, 34, show_text=False)
        self.b_play.bind(on_release=lambda *a: screen.app.play_world(w["id"]))
        for b in (self.b_del, self.b_edit, self.b_play):
            self.add_widget(b)
        self.bind(pos=self._lay, size=self._lay)

    def _lay(self, *a):
        k = self.k
        x0, top, W = self.x, self.top, self.width / k

        def place(wd, x, y, ww, hh):
            wd.size = (ww * k, hh * k)
            wd.pos = (x0 + x * k, top - (y + hh) * k)
        self._bg.pos, self._bg.size = self.pos, self.size
        self._bg.display_border = [9 * k] * 4
        place(self._pf, 16, 14, 176, 114)
        place(self._pf2, 19, 17, 170, 108)
        place(self._pv, 22, 20, 164, 102)
        bx = W - 372
        place(self.title, 212, 36, bx - 230, 36)
        place(self.meta, 212, 76, bx - 230, 30)
        self.title.font_size = 24 * k * _ts()
        self.meta.font_size = 19 * k * _ts()
        self.title.text_size = self.title.size
        self.meta.text_size = self.meta.size
        for b, (x, w_) in ((self.b_del, (bx, 112)), (self.b_edit, (bx + 124, 150)), (self.b_play, (bx + 286, 70))):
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
        self.world_options = {}
        self.rebuild()

    def rebuild(self):
        """v0.5.0 Beta (A3/A4): Arayüz/yazı boyutu değişince form ve kayıtlı dünyalar yeni ölçüyle
        yeniden kurulur; yazılan ad/seed, seçili mod, sekme ve silme onayı korunur."""
        keep = None
        if getattr(self, "name_in", None) is not None:
            keep = (self.name_in.text, self.seed_in.text, self.mode, self.tab, self._confirm)
        self.clear_widgets()
        app = self.app
        root = menu_layer(self, app.sprites)
        box = wood_box(orientation="vertical", size_hint=(0.9, 0.96), pos_hint={"center_x": 0.5, "center_y": 0.5},
                       padding=(dp(24), dp(10), dp(24), dp(12)), spacing=dp(6))
        top = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        self.tab_new = IconButton("sparkle", "Yeni Dünya", kind="green")
        self.tab_new.bind(on_release=lambda *a: self.set_tab("new"))
        self.tab_saved = put(PButton("red", "book", "Kayıtlı Dünyalar", 23, 40), (840, 40, 325, 92))
        self.tab_saved.bind(on_release=lambda *a: self.set_tab("saved"))
        self.sw_l = put(Icon_("swords"), (462, 68, 36, 36))
        self.heading = put(Label(text="Yeni Dünya", bold=True, color=(0.95, 0.79, 0.36, 1), halign="center",
                                 valign="middle", outline_width=2, outline_color=(0.2, 0.1, 0.03, 1)),
                           (500, 48, 280, 76), 44)
        self.heading.bind(text=lambda *a: Clock.schedule_once(lambda dt: self._fit(), 0))
        self.sw_r = put(Icon_("swords"), (782, 68, 36, 36))
        # ---- yeni dünya formu
        g = self.groups["new"]
        self.name_in = put(self._input("Dünyanın adı"), (115, 152, 510, 90), 26, g)
        icon_in(self.name_in, "globe")
        self.seed_in = put(self._input("Seed (boşsa rastgele)"), (655, 152, 510, 90), 26, g)
        icon_in(self.seed_in, "mushrooms")
        # v1.0.0 (kullanıcı kararı): eski görünüm; rastgele seed ve paylaşım kodu araçları Özelleştir penceresinde
        put(Deco("hline"), (330, 271, 128, 3), None, g)
        put(Deco("hline"), (822, 271, 128, 3), None, g)
        put(Label(text="Oyun modunu seç", bold=True, color=(0.95, 0.79, 0.36, 1), halign="center", valign="middle",
                  outline_width=1, outline_color=(0.2, 0.1, 0.03, 1)), (460, 254, 360, 36), 25, g)
        self.cards = {}
        for m in MODE_ORDER:
            b = ModeTile(MODE_ICON.get(m, "sparkle"), MODES[m]["name"], kind="wood")
            b.bind(on_release=lambda btn, mm=m: self._pick(mm))
            tiles.add_widget(b)
            self.cards[m] = b
        self.form.add_widget(tiles)
        dbox = BoxLayout(padding=(dp(14), dp(4)), size_hint_y=None, height=dp(58))
        panel_bg(dbox, "ui_panel_dark")
        self.mode_desc = Label(markup=True, color=CREAM, font_size=sp(14), halign="left", valign="middle")
        self.mode_desc.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        dbox.add_widget(self.mode_desc)
        self.form.add_widget(dbox)
        opt_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        self.world_opts_btn = IconButton("gear", "Dünya Seçenekleri / Hileler", kind="wood")
        self.world_opts_btn.bind(on_release=lambda *a: self._open_world_options())
        opt_row.add_widget(self.world_opts_btn)
        self.form.add_widget(opt_row)
        self.status = Label(text="", size_hint_y=None, height=dp(18), color=CREAM, font_size=sp(13))
        self.form.add_widget(self.status)
        # kayıtlı dünyalar
        self.saved = ScrollView(do_scroll_x=False)
        self.list = GridLayout(cols=1, size_hint_y=None, spacing=dp(6))
        self.list.bind(minimum_height=self.list.setter("height"))
        self.saved.add_widget(self.list)
        row2 = BoxLayout(size_hint_y=None, height=dp(54), spacing=dp(14))
        back = IconButton("back", "Geri", kind="red")
        back.bind(on_release=lambda *a: app.goto("menu"))
        setb = IconButton("gear", "Ayarlar", kind="wood")      # v0.5.0 Beta (A4): dünya ekranında ayar erişimi
        setb.bind(on_release=lambda *a: app.open_settings(self))
        self.go = IconButton("sword", "Dünyayı Oluştur", kind="green")
        self.go.bind(on_release=lambda *a: self._create())
        row2.add_widget(back)
        row2.add_widget(setb)
        row2.add_widget(self.go)
        box.add_widget(row2)
        root.add_widget(box)
        if keep:
            self.name_in.text, self.seed_in.text, self.mode, self.tab, self._confirm = keep
        self._pick(self.mode)
        self.set_tab(self.tab)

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
        self._put(self.saved, (100, 148, 1080, 620), None, self.groups["saved"])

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
        k = min(W / self.RW, H / self.RH)
        ox, oy = self.root_fl.x + (W - self.RW * k) / 2.0, self.root_fl.y + (H - self.RH * k) / 2.0
        ts = _ts()
        hidden = set(self.groups["saved"] if self.tab == "new" else self.groups["new"])
        for w, (x, y, ww, hh), fs in self.items:
            w.size_hint = (None, None)
            w.size = (ww * k, hh * k)
            w.pos = (ox + x * k, oy + (self.RH - y - hh) * k)
            if w in hidden:                 # gizli sekme: ekran dışına (dokunuşları yutmasın)
                w.pos = (-20000, -20000)
            if hasattr(w, "set_k"):
                w.set_k(k)
            if hasattr(w, "_lay") and hasattr(w, "k"):
                w.k = k
                if hasattr(w, "ts"):
                    w.ts = ts
                w._lay()
            if isinstance(w, TextInput) and fs:
                w.font_size = fs * k * ts
                w.padding = (22 * k, (hh * k - fs * k * ts * 1.25) / 2.0, 60 * k, 0)
                from .craftui import refresh_input
                refresh_input(w)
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
        if tab == "saved":
            self.refresh()
        for w in self.groups["saved"]:
            w.opacity = 1 if tab == "saved" else 0
        self._fit()

    def _pick(self, m, ask=False):
        self.mode = m
        for k, b in self.cards.items():
            b.restyle("sel" if k == m else "wood")
        from game.modes import MODE_INFO
        from ui.panels6 import summary
        info = MODE_INFO.get(m, {})
        warn = "  [color=ff9a88][size=%d]%s[/size][/color]" % (int(18 * self.k * _ts()), info["warn"]) \
            if info.get("warn") else ""
        self.desc_title.text = "%s%s" % (MODES[m]["name"], warn)
        sm_ = summary(getattr(self, "options", {}))
        self.mode_desc.text = "%s\n[b]Zorluk:[/b] %s  ·  [b]Ölüm:[/b] %s%s" % (
            MODES[m]["desc"], info.get("difficulty", ""), info.get("death", ""),
            "" if sm_ == "Varsayılan ayarlar" else "\n[color=a8d0f0]%s[/color]" % sm_)
        if ask and m == "custom":
            self._custom()

    def _options(self):
        from ui.panels6 import WorldOptionsPanel
        m = self.options.get("base_mode") if self.mode == "custom" else self.mode
        if m not in MODES or m == "custom":
            self._custom()
            return
        WorldOptionsPanel(self.options, lambda: self._pick(self.mode), mode=m, seed_tools=self,
                          heading="Özelleştir — %s" % MODES[m]["name"]).open()

    def _custom(self):
        from ui.panels6 import WorldOptionsPanel
        WorldOptionsPanel(self.options, lambda: self._pick(self.mode), mode="custom", seed_tools=self,
                          heading="Özelleştirilmiş Dünya",
                          note="Önce 5 moddan birini seç: kurallar o moddan gelir. Bu ayarlar dünyanın üretimini "
                               "belirler ve dünya oluştuktan sonra değişmez. Oynanış ayarları için Özelleştir.").open()

    def on_pre_enter(self, *a):
        self.status.text = ""
        self.set_tab(self.tab)

    def refresh(self):
        self._new_saved()
        worlds = self.app.store.list()
        if not worlds:
            self.list.add_widget(Label(text="Henüz kayıtlı bir dünyan yok. 'Yeni Dünya' ile başla!",
                                       size_hint_y=None, height=80 * self.k, color=CREAM,
                                       font_size=22 * self.k * _ts()))
        for w in worlds:
            self.list.add_widget(WorldCard(self, w, self.k))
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

    def _open_world_options(self):
        opts = self.world_options = dict(getattr(self, "world_options", {}))
        p = ModalView(size_hint=(0.78, 0.88), auto_dismiss=False, background=ui_path("ui_panel_wood"),
                      border=PANEL_BORDER, background_color=(1,1,1,1), overlay_color=(0,0,0,0.55))
        root = BoxLayout(orientation="vertical", padding=(dp(20), dp(14)), spacing=dp(8))
        root.add_widget(title("Dünya Seçenekleri / Hileler", 22))
        sv = ScrollView(do_scroll_x=False)
        body = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))
        sv.add_widget(body)
        root.add_widget(sv)

        def add_toggle(label, key, default):
            val = bool(opts.get(key, default))
            b = IconButton("", "%s: %s" % (label, "Açık" if val else "Kapalı"), kind="green" if val else "wood")
            def tap(*a):
                opts[key] = not bool(opts.get(key, default))
                v = opts[key]
                b.text = "%s: %s" % (label, "Açık" if v else "Kapalı")
                b.restyle("green" if v else "wood")
            b.bind(on_release=tap)
            body.add_widget(b)

        body.add_widget(Label(text="Dünya Seçenekleri", color=GOLD, bold=True, size_hint_y=None, height=dp(28)))
        for label, key, default in [
            ("Ateş yayılımı","fire_spread",True),
            ("TNT patlamaları","tnt_explosions",True),
            ("Mob ganimeti","mob_loot",True),
            ("Doğal yenilenme","natural_regen",True),
            ("Geceyi uyuyarak atlama","sleep_skip_night",True),
            ("Hemen yeniden doğma","immediate_respawn",False),
            ("Çok oyunculuda dost ateşi","friendly_fire",False),
        ]:
            add_toggle(label,key,default)
        body.add_widget(Label(text="Hileler", color=GOLD, bold=True, size_hint_y=None, height=dp(28)))
        for label, key, default in [
            ("Envanteri koru","keep_inventory",False),
            ("Öldüğünde cesetten eşyaları geri alma","corpse_loot",False),
        ]:
            add_toggle(label,key,default)

        close = IconButton("back", "Tamam", kind="green", size_hint_y=None, height=dp(48))
        close.bind(on_release=lambda *a: (setattr(self, "world_options", dict(opts)), p.dismiss()))
        root.add_widget(close)
        p.add_widget(root)
        p.open()

    def _create(self):
        if self.tab != "new":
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
                self.status.text = "Özelleştirilmiş dünya için önce 5 moddan birini seç."
                self._custom()
                return
            mode = base
            opts["custom_world"] = True
        else:
            from game.modes import WORLDGEN_KEYS
            for k in WORLDGEN_KEYS:                       # dünya üretimi ayarları yalnız Özelleştirilmiş Dünya'da
                opts.pop(k, None)
        self.name_in.text = self.seed_in.text = ""
        self.app.create_world(name, seed, self.mode, dict(getattr(self, "world_options", {})))


# ---------------------------------------------------------------------- oyun hakkında
class AboutScreen(Screen):
    def __init__(self, app, **kw):
        super().__init__(name="about", **kw)
        self.app = app
        self.game = None
        self.rebuild()

    def rebuild(self):
        """v0.5.0 Beta (A3): ölçek değişince hakkında ekranı yeni ölçüyle yeniden kurulur."""
        self.clear_widgets()
        app = self.app
        root = menu_layer(self, app.sprites)
        box = wood_box(orientation="vertical", size_hint=(0.82, 0.92), pos_hint={"center_x": 0.5, "center_y": 0.5},
                       padding=(dp(28), dp(16)), spacing=dp(8))
        lg = Image(source=brand("logo"), size_hint_y=None, height=dp(96), allow_stretch=True, keep_ratio=True)
        box.add_widget(lg)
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
        self.on_pre_enter()

    def on_pre_enter(self, *a):
        crash = ""
        p = os.path.join(self.app.user_data_dir, "crash.log")
        if os.path.exists(p):
            try:
                with open(p, encoding="utf-8") as f:
                    last = f.read()[-1500:]
                crash = "\n\n[b][color=ff9a88]Son hata kaydı[/color][/b] (oyun kapanmadan yakalandı):\n[size=11sp]%s[/size]" % \
                        last.replace("[", "(").replace("]", ")")
            except OSError:
                pass
        self.txt.text = (
            "[b][size=18sp]WildForge Survival[/size][/b]  ·  sürüm %s\n\n"
            "Sonsuz, rastgele oluşturulan bir dünyada hayatta kal: kaynak topla, üret, inşa et, mağaralara in, "
            "boss'larla savaş. Her dünya kendi seed'iyle oluşur ve otomatik kaydedilir.\n\n"
            "[b][color=f0c860]Oyun modları[/color][/b]\n%s\n\n"
            "[b][color=f0c860]Kontroller[/color][/b]\n"
            "Sol alttaki yön çubuğu: hareket (sonuna kadar it = koş)  ·  Vur/Topla: saldır, topla, kaz (basılı tut)  ·  "
            "Kullan: seçili eşyayı ye/iç/yerleştir  ·  Üret: üretim  ·  Kaçın / Savun: savaş  ·  "
            "Mini haritaya dokun: büyük harita. Tuşların yerini ve boyutunu Ayarlar > Kontroller'den değiştirebilirsin.\n\n"
            "[b][color=f0c860]Emeği geçenler[/color][/b]\n"
            "Oyun kodu, pixel art ve sesler projeye özel üretildi. Kivy ile geliştirildi.\n"
            "Yazı tipleri: Bitter ve Fira Sans (SIL Open Font License 1.1).%s") % (
            C.VERSION_LABEL, "\n".join("• [b]%s[/b]: %s" % (MODES[m]["name"], MODES[m]["desc"]) for m in MODE_ORDER),
            crash)


# ---------------------------------------------------------------------- yükleme ekranı
class LoadingScreen(Screen):
    """Logo + ilerleme çubuğu. run(gen, done): gen her adımda (oran, metin) üretir; kare kare çalışır."""

    def __init__(self, app, **kw):
        super().__init__(name="loading", **kw)
        self.app = app
        self.game = None
        root = FloatLayout()
        with root.canvas.before:
            Color(0.118, 0.204, 0.125, 1)
            self._bg = Rectangle()
        root.bind(size=lambda w, s: setattr(self._bg, "size", s), pos=lambda w, p: setattr(self._bg, "pos", p))
        root.add_widget(Image(source=brand("logo"), size_hint=(0.6, 0.38), pos_hint={"center_x": 0.5, "center_y": 0.6},
                              allow_stretch=True))
        self.lbl = Label(text="Yükleniyor…", font_size=sp(16), color=CREAM, size_hint=(1, None), height=dp(26),
                         pos_hint={"center_x": 0.5, "y": 0.27})
        root.add_widget(self.lbl)
        self.bar = Widget(size_hint=(0.42, None), height=dp(18), pos_hint={"center_x": 0.5, "y": 0.21})
        with self.bar.canvas:
            Color(0.08, 0.05, 0.03, 1)
            self._b0 = Rectangle()
            Color(0.24, 0.16, 0.1, 1)
            self._b1 = Rectangle()
            Color(0.95, 0.74, 0.28, 1)
            self._b2 = Rectangle()
        self.bar.bind(pos=self._lay, size=self._lay)
        root.add_widget(self.bar)
        self.tip = Label(text="", font_size=sp(13), color=MUTED, size_hint=(0.8, None), height=dp(22),
                         pos_hint={"center_x": 0.5, "y": 0.1})
        root.add_widget(self.tip)
        self.add_widget(root)
        self.frac = 0.0

    def _lay(self, *a):
        b = self.bar
        self._b0.pos, self._b0.size = (b.x - dp(2), b.y - dp(2)), (b.width + dp(4), b.height + dp(4))
        self._b1.pos, self._b1.size = b.pos, b.size
        self._b2.pos, self._b2.size = (b.x + dp(2), b.y + dp(2)), ((b.width - dp(4)) * self.frac, b.height - dp(4))

    def run(self, gen, done, fail=None):
        import random
        self.tip.text = random.choice(TIPS)
        self.frac = 0
        self._lay()
        self.app.sm.current = "loading"

        def step(dt):
            try:
                t0 = _t.time()
                while _t.time() - t0 < 0.03:
                    frac, text = next(gen)
                    self.frac = max(0.0, min(1.0, frac))
                    self.lbl.text = text
                self._lay()
                Clock.schedule_once(step, 0)
            except StopIteration as e:
                val = e.value
                self.frac = 1
                self._lay()
                Clock.schedule_once(lambda dt: done(val), 0.05)
            except Exception as e:     # yükleme hatası oyunu kapatmasın
                import traceback
                err = e
                self.app.log_crash(traceback.format_exc())
                self.lbl.text = "Yüklenemedi: %s" % err
                if fail:
                    Clock.schedule_once(lambda dt: fail(err), 2.5)
        Clock.schedule_once(step, 0.05)


# ---------------------------------------------------------------------- ayarlar (menü ve oyunda aynı)
class OptionsPanel(ModalView):
    TABS = (
        ("general", "Genel", "info"),
        ("video", "Görüntü", "sun"),
        ("audio", "Ses", "sound"),
        ("controls", "Kontroller", "layout"),
        ("access", "Erişilebilirlik", "info"),
        ("language", "Dil", "coords"),
        ("beta", "Beta", "quality"),
        ("mods", "Modlar", "craft"),
    )

    def __init__(self, app, screen=None, **kw):
        super().__init__(size_hint=(0.8, 0.92), auto_dismiss=False, background=ui_path("ui_panel_wood"),
                         border=PANEL_BORDER, background_color=(1, 1, 1, 1), overlay_color=(0, 0, 0, 0.55), **kw)
        self.app = app
        self.screen = screen
        self.current_tab = "general"
        self._build()

    def _build(self):
        """Pencere içeriği — __init__ ve rebuild() tarafından çağrılır (v0.5.0 Beta A3)."""
        root = BoxLayout(orientation="vertical", padding=(dp(24), dp(14), dp(24), dp(18)), spacing=dp(8))
        root.add_widget(title("Ayarlar", 24))
        tabs = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        self.tab_btns = {}
        for key, name, icon in self.TABS:
            b = IconButton(icon, name, kind="wood")
            b.bind(on_release=lambda btn, k=key: self.show(k))
            tabs.add_widget(b)
            self.tab_btns[key] = b
        root.add_widget(tabs)
        sv = ScrollView(do_scroll_x=False, bar_width=dp(5))
        self.body = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        self.body.bind(minimum_height=self.body.setter("height"))
        sv.add_widget(self.body)
        root.add_widget(sv)
        close = IconButton("back", "Kapat", kind="green", size_hint_y=None, height=dp(50))
        close.bind(on_release=lambda *a: self.dismiss())
        root.add_widget(close)
        self.add_widget(root)
        self.show(self.current_tab)

    def rebuild(self):
        """v0.5.0 Beta (A3): Arayüz/yazı boyutu değişince pencere tümüyle yeni ölçüyle yeniden kurulur."""
        self.clear_widgets()
        self._build()

    def show(self, key):
        self.current_tab = key
        for k, b in self.tab_btns.items():
            b.restyle("green" if k == key else "wood")
        self.body.clear_widgets()
        s = self.app.settings
        add = self.body.add_widget

        def section(title):
            add(Label(text=title, color=GOLD, bold=True, font_size=sp(16), size_hint_y=None, height=dp(28)))

        if key == "general":
            section("Genel")
            add(self._toggle("Öğretici modu", "tutorial_mode", "info"))
            add(self._toggle("Koordinatlar", "show_coords", "coords"))
            add(self._toggle("FPS göstergesi", "show_fps", "quality"))
            add(Label(text="Genel ayarlar tüm ekranlarda geçerlidir; oyun içindeyken HUD anında güncellenir.",
                      font_size=sp(12), color=MUTED, size_hint_y=None, height=dp(22)))

        elif key == "video":
            section("Görsel")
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
            add(self._slider("Görüş alanı (FOV)", "fov", 0.75, 1.5, "fov", fmt=lambda v: "%.2fx" % v))
            add(self._slider("Arayüz boyutu", "ui_scale", 0.7, 1.4, "layout", fmt=lambda v: "%%%d" % (v * 100),
                             live=False))
            add(self._slider("Yazı boyutu", "text_scale", 0.7, 1.6, "info", fmt=lambda v: "%%%d" % (v * 100),
                             live=False))
            add(Label(text="Arayüz ve yazı boyutu tüm ekranlarda anında uygulanır.",
                      font_size=sp(12), color=MUTED, size_hint_y=None, height=dp(22)))
            add(Label(text="Düşük kalite: daha az ışık/parçacık, 30 FPS sınırı (pil dostu).",
                      font_size=sp(12), color=MUTED, size_hint_y=None, height=dp(22)))

        elif key == "audio":
            section("Ses Kanalları")
            add(self._slider("Genel ses", "volume", 0, 1, "sound", fmt=lambda v: "%%%d" % (v * 100)))
            add(self._toggle("Tüm sesler", "sound_on", "sound"))
            add(self._slider("Müzik", "music_volume", 0, 1, "sound", fmt=lambda v: "%%%d" % (v * 100)))
            add(self._slider("Ses efektleri (SFX)", "sfx_volume", 0, 1, "sword", fmt=lambda v: "%%%d" % (v * 100)))
            add(self._slider("Çevresel sesler", "ambient_volume", 0, 1, "sound", fmt=lambda v: "%%%d" % (v * 100)))
            add(self._slider("Blok sesleri", "block_volume", 0, 1, "craft", fmt=lambda v: "%%%d" % (v * 100)))
            add(self._slider("Düşman moblar", "hostile_mob_volume", 0, 1, "sword", fmt=lambda v: "%%%d" % (v * 100)))
            add(self._slider("Dost canlılar", "friendly_mob_volume", 0, 1, "pet", fmt=lambda v: "%%%d" % (v * 100)))
            add(self._slider("Oyuncu sesleri", "player_volume", 0, 1, "craft", fmt=lambda v: "%%%d" % (v * 100)))
            add(self._slider("Hava durumu", "weather_volume", 0, 1, "sun", fmt=lambda v: "%%%d" % (v * 100)))
            add(self._toggle("Savaş SFX (eski uyumluluk)", "sfx_combat", "sword"))

        elif key == "controls":
            section("Dokunmatik")
            add(self._slider("Tuş boyutu", "button_scale", 0.7, 1.5, "layout", fmt=lambda v: "%%%d" % (v * 100)))
            add(self._toggle("Sol el düzeni", "left_handed", "hand"))
            add(self._toggle("Yön tuşları (D-pad) göster", "show_dpad", "layout"))
            row = BoxLayout(spacing=dp(6))
            ed = IconButton("layout", "Tuş yerleşimini düzenle", kind="green")
            ed.bind(on_release=lambda *a: self._edit())
            rs = IconButton("back", "Varsayılana dön", kind="wood")
            rs.bind(on_release=lambda *a: (self.app.set_setting("layout", None), self.show("controls")))
            row.add_widget(ed); row.add_widget(rs)
            add(setting_row("Yerleşim", row, "layout", height=54))

            section("Klavye / Fare")
            add(self._choice("Kontrol modu", "control_mode", [("touch","Dokunmatik"),("keyboard_mouse","Klavye+Fare"),("gamepad","Gamepad")], "layout"))
            add(Label(text="Klavye+Fare modunda dokunmatik kontroller gizlenebilir (oyun içi davranış). Tuş atamaları için 'Tuş yerleşimini düzenle' kullanılır.",
                      font_size=sp(12), color=MUTED, size_hint_y=None, height=dp(40)))

            section("Gamepad / Kontrolcü")
            add(self._toggle("Gamepad desteğini etkinleştir (beta)", "gamepad_enabled", "layout"))
            add(Label(text="Gamepad eşleme altyapısı hazırlanmıştır; desteklenen cihazlarda temel yön/aksiyon girdisi için genişletilebilir.",
                      font_size=sp(12), color=MUTED, size_hint_y=None, height=dp(40)))

            section("Ekranda Göster")
            from ui.hud2 import HIDEABLE, EDIT_NAMES
            rows_ = (len(HIDEABLE) + 2) // 3
            grid = GridLayout(cols=3, spacing=dp(5), size_hint_y=None, height=dp(rows_ * 47))
            hidden = set(s.get("hud_hidden") or [])
            for k in HIDEABLE:
                on = k not in hidden
                b = IconButton("", "%s: %s" % (EDIT_NAMES[k], "Açık" if on else "Kapalı"),
                               kind="green" if on else "wood")
                b.bind(on_release=lambda btn, kk=k: self._toggle_hud(kk, btn))
                grid.add_widget(b)
            add(grid)
            msg = ("Düzenleme ekranında tuşları sürükle; seçtiğin tuşu Büyüt/Küçült ile ayarla."
                   if self._in_game() else "Tuş yerleşimi oyun içinde düzenlenir (Duraklat > Ayarlar > Kontroller).")
            add(Label(text=msg, font_size=sp(12), color=MUTED, size_hint_y=None, height=dp(22)))

        elif key == "access":
            section("Erişilebilirlik")
            add(self._toggle("Açıklamalı alt yazılar", "subtitles", "info"))
            add(self._toggle("Tüm oyun içi sesler için alt yazı", "subtitles_all_sounds", "info"))
            add(self._toggle("Oyun içi görsel efektler", "visual_effects", "sun"))
            add(self._toggle("Hava durumunu gizle (görsel)", "hide_weather", "sun"))
            add(Label(text="Alt yazılar ses olayları çalındığında ekranda gösterilir. Yeni sesler için eşleme tablosu genişletilebilir.",
                      font_size=sp(12), color=MUTED, size_hint_y=None, height=dp(40)))

        elif key == "language":
            section("Dil")
            add(self._choice("Dil", "language", [("tr","Türkçe"), ("en","English (hazırlık)")], "coords"))
            add(Label(text="Dil sistemi altyapısı eklendi (varsayılan Türkçe). Çeviri anahtarları sonradan genişletilebilir.",
                      font_size=sp(12), color=MUTED, size_hint_y=None, height=dp(40)))

        elif key == "beta":
            section("Beta Özellikler")
            add(self._beta_toggle("Yeni ayar menüsü (deneysel)", "new_settings_ui"))
            add(self._beta_toggle("Gamepad eşleme (deneysel)", "gamepad_mapping"))
            add(self._beta_toggle("Mod yükleyici (deneysel)", "mod_loader"))
            add(self._beta_toggle("Alt yazı sistemi (deneysel)", "subtitles_system"))
            add(Label(text="Beta özellikler deneysel olup sonradan değiştirilebilir/geliştirilebilir.",
                      font_size=sp(12), color=MUTED, size_hint_y=None, height=dp(30)))

        elif key == "mods":
            section("Modlar")
            add(Label(text="Mod klasörü: <user_data_dir>/mods\nDesteklenen türler (iskelet): texturepack, behavior, resource, ui, creature/npc/boss.",
                      font_size=sp(12), color=MUTED, size_hint_y=None, height=dp(52)))
            mods = self._scan_mods()
            if not mods:
                add(Label(text="Mod bulunamadı. Bir mod klasörü ekleyip bu ekranı yenileyin.",
                          font_size=sp(13), color=MUTED, size_hint_y=None, height=dp(30)))
            else:
                enabled = set(self.app.settings.get("mods_enabled") or [])
                for mod in mods:
                    on = mod["id"] in enabled
                    b = IconButton("", "%s: %s" % (mod["name"], "Açık" if on else "Kapalı"),
                                   kind="green" if on else "wood")
                    b.bind(on_release=lambda btn, mid=mod["id"], mname=mod["name"]: self._toggle_mod(mid, mname, btn))
                    add(b)
            row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
            refresh = IconButton("back", "Yenile", kind="wood")
            refresh.bind(on_release=lambda *a: self.show("mods"))
            row.add_widget(refresh)
            add(row)

    def _choice(self, label, key, options, icon):
        row = BoxLayout(spacing=dp(6))
        btns = {}

        def pick(val):
            self.app.set_setting(key, val)
            for k, b in btns.items():
                b.restyle("green" if k == val else "wood")
        for val, name in options:
            b = IconButton("", name, kind="green" if self.app.settings.get(key) == val else "wood")
            b.bind(on_release=lambda btn, v=val: pick(v))
            row.add_widget(b)
            btns[val] = b
        return setting_row(label, row, icon, height=56)

    def _beta_toggle(self, label, key):
        beta = dict(self.app.settings.get("beta_features") or {})
        on = bool(beta.get(key, False))
        b = IconButton("", "Açık" if on else "Kapalı", kind="green" if on else "wood", size_hint_x=None, width=dp(130))

        def tap(*a):
            bb = dict(self.app.settings.get("beta_features") or {})
            bb[key] = not bool(bb.get(key, False))
            self.app.set_setting("beta_features", bb)
            v = bb[key]
            b.text = "Açık" if v else "Kapalı"
            b.restyle("green" if v else "wood")
        b.bind(on_release=tap)
        r = setting_row(label, Widget(), "quality")
        r.add_widget(b)
        return r

    def _scan_mods(self):
        import os, json
        mods_dir = os.path.join(self.app.user_data_dir, "mods")
        os.makedirs(mods_dir, exist_ok=True)
        out = []
        for name in sorted(os.listdir(mods_dir)):
            p = os.path.join(mods_dir, name)
            if not os.path.isdir(p):
                continue
            meta = {"id": name, "name": name, "type": "unknown"}
            mf = os.path.join(p, "mod.json")
            if os.path.isfile(mf):
                try:
                    data = json.load(open(mf, encoding="utf-8"))
                    if isinstance(data, dict):
                        meta["id"] = str(data.get("id", name))
                        meta["name"] = str(data.get("name", name))
                        meta["type"] = str(data.get("type", "unknown"))
                except Exception:
                    pass
            out.append(meta)
        return out

    def _toggle_mod(self, mod_id, mod_name, btn=None):
        enabled = list(self.app.settings.get("mods_enabled") or [])
        if mod_id in enabled:
            enabled.remove(mod_id)
            on = False
        else:
            enabled.append(mod_id)
            on = True
        self.app.set_setting("mods_enabled", enabled)
        if btn is not None:
            btn.text = "%s: %s" % (mod_name, "Açık" if on else "Kapalı")
            btn.restyle("green" if on else "wood")

    def _toggle_hud(self, key, btn=None):
        from ui.hud2 import EDIT_NAMES
        h = set(self.app.settings.get("hud_hidden") or [])
        h ^= {key}
        self.app.set_setting("hud_hidden", sorted(h))
        if btn is not None:                      # yerinde güncelle: liste başa kaymasın
            on = key not in h
            btn.text = "%s: %s" % (EDIT_NAMES[key], "Açık" if on else "Kapalı")
            btn.restyle("green" if on else "wood")

    def _in_game(self):
        gs = getattr(self.app, "game_screen", None)
        return self.screen is gs and gs is not None and gs.game is not None

    def _edit(self):
        if not self._in_game():
            return
        self.dismiss()
        Clock.schedule_once(lambda dt: self.app.game_screen.edit_layout(), 0.15)

    def _slider(self, label, key, lo, hi, icon, fmt, live=True):
        cur = self.app.settings.get(key, lo)
        try:
            cur = float(cur)
        except Exception:
            cur = lo
        val = Label(text=fmt(cur), size_hint_x=None, width=dp(64), color=GOLD, bold=True)
        sl = WoodSlider(min=lo, max=hi, value=cur)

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
        on = bool(self.app.settings.get(key, False))
        b = IconButton("", "Açık" if on else "Kapalı", kind="green" if on else "wood", size_hint_x=None, width=dp(130))

        def tap(*a):
            v = not self.app.settings[key]
            self.app.set_setting(key, v)
            b.text = "Açık" if v else "Kapalı"
            b.restyle("green" if v else "wood")
        b.bind(on_release=tap)
        r = setting_row(label, Widget(), icon)
        r.add_widget(b)
        return r
