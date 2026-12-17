"""v0.3.1 ön yüz: ana menü (Giriş · Çok Oyunculu · Ayarlar · Oyun Hakkında), Giriş ekranı
(dünya adı, seed, oyun modları + kayıtlı dünyalar), yükleme ekranı, ortak ayarlar penceresi."""

import os
import time as _t

from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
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

MODE_ICON = {"infinite": "mode_infinite", "brutal": "mode_brutal", "peaceful": "mode_peaceful",
             "apocalypse": "mode_apocalypse", "creative": "mode_creative"}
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
            items = [("tree", 0.06, 0.62), ("tree", 0.16, 0.76), ("tree", 0.88, 0.72), ("tree", 0.96, 0.56),
                     ("bush_berries", 0.27, 0.12), ("rock", 0.74, 0.1), ("tree", 0.02, 0.14), ("tree", 0.93, 0.06),
                     ("boulder", 0.1, 0.4), ("tall_grass", 0.66, 0.26), ("mushroom", 0.38, 0.06),
                     ("flower_patch" if "flower_patch" in tex else "tall_grass", 0.82, 0.4),
                     ("campfire_lit" if self.t % 2 else "campfire_lit2", 0.84, 0.26), ("deer_0", 0.7, 0.5)]
            items = [it for it in items if it[0] in tex]
            items.sort(key=lambda it: -it[2])
            for name, fx, fy in items:
                t = tex[name]
                w, h = t.width * s * 1.5, t.height * s * 1.5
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
class MenuScreen(Screen):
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
        root.add_widget(self.logo)
        box = BoxLayout(orientation="vertical", size_hint=(0.36, 0.5), pos_hint={"center_x": 0.5, "y": 0.07},
                        spacing=dp(10))
        for text, icon, fn, kind in (("Giriş", "play", lambda *a: app.goto("enter"), "green"),
                                     ("Çok Oyunculu  [size=12](Beta)[/size]", "globe", lambda *a: app.goto("mp"), "wood"),
                                     ("Ayarlar", "gear", lambda *a: app.open_settings(self), "wood"),
                                     ("Oyun Hakkında", "info", lambda *a: app.goto("about"), "wood")):
            b = IconButton(icon, text, kind=kind)
            b.lbl.markup = True
            b.bind(on_release=fn)
            box.add_widget(b)
        root.add_widget(box)
        root.add_widget(Label(text="Sürüm %s" % C.VERSION_LABEL, font_size=sp(12), color=MUTED,
                              size_hint=(None, None), size=(dp(160), dp(22)), pos_hint={"right": 0.99, "y": 0.01}))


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


class EnterScreen(Screen):
    def __init__(self, app, **kw):
        super().__init__(name="enter", **kw)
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
        self.tab_saved = IconButton("book", "Kayıtlı Dünyalar", kind="wood")
        self.tab_saved.bind(on_release=lambda *a: self.set_tab("saved"))
        top.add_widget(self.tab_new)
        top.add_widget(title("Yeni Dünya", 24, size_hint_y=1))
        top.add_widget(self.tab_saved)
        self.heading = top.children[1]
        box.add_widget(top)
        self.body = BoxLayout(orientation="vertical", spacing=dp(8))
        box.add_widget(self.body)
        # yeni dünya formu
        self.form = BoxLayout(orientation="vertical", spacing=dp(4))
        row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(12))
        self.name_in = wood_input("Dünyanın adı")
        icon_in(self.name_in, "globe")
        self.seed_in = wood_input("Seed (boşsa rastgele)")
        icon_in(self.seed_in, "seed")
        row.add_widget(self.name_in)
        row.add_widget(self.seed_in)
        self.form.add_widget(row)
        self.form.add_widget(Label(text="Oyun modunu seç", size_hint_y=None, height=dp(20),
                                   color=GOLD, bold=True, font_size=sp(15)))
        # v0.5.0: beş mod tek sırada büyük karo (ikon + ad); seçilenin açıklaması altta okunaklı yazıyla
        tiles = BoxLayout(spacing=dp(6), size_hint_y=None, height=dp(78))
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

    def set_tab(self, tab):
        self.tab = tab
        self.body.clear_widgets()
        self.heading.text = "Yeni Dünya" if tab == "new" else "Kayıtlı Dünyalar"
        for b, on in ((self.tab_new, tab == "new"), (self.tab_saved, tab == "saved")):
            b.restyle("green" if on else "wood")
        if tab == "new":
            self.body.add_widget(self.form)
            self.go.opacity, self.go.disabled = 1, False
        else:
            self.refresh()
            self.body.add_widget(self.saved)
            self.go.opacity, self.go.disabled = 0, True

    def _pick(self, m):
        self.mode = m
        for k, b in self.cards.items():
            b.restyle("sel" if k == m else "wood")
        warn = {"brutal": "  [color=ff9a88](ölüm kalıcı)[/color]"}.get(m, "")
        self.mode_desc.text = "[b][color=f0c860]%s[/color][/b]%s\n%s" % (MODES[m]["name"], warn, MODES[m]["desc"])

    def on_pre_enter(self, *a):
        self.status.text = ""
        n = len(self.app.store.list())
        self.tab_saved.text = "Kayıtlı Dünyalar (%d)" % n
        self.set_tab(self.tab)

    def refresh(self):
        self.list.clear_widgets()
        worlds = self.app.store.list()
        if not worlds:
            self.list.add_widget(Label(text="Henüz kayıtlı bir dünyan yok. 'Yeni Dünya' ile başla!",
                                       size_hint_y=None, height=dp(60), color=CREAM, font_size=sp(15)))
        for w in worlds:
            card = BoxLayout(size_hint_y=None, height=dp(70), padding=(dp(12), dp(6)), spacing=dp(8))
            panel_bg(card, "ui_panel_dark")
            ic = Widget(size_hint_x=None, width=dp(40))
            with ic.canvas:
                Color(1, 1, 1, 1)
                r = Rectangle(source=ui_path("ui_ic_" + MODE_ICON.get(w["mode"], "globe")))
            ic.bind(pos=lambda wd, v, r=r: setattr(r, "pos", (wd.x, wd.center_y - dp(18))),
                    size=lambda wd, v, r=r: setattr(r, "size", (dp(36), dp(36))))
            card.add_widget(ic)
            info = Label(text="[b]%s[/b]   [color=f0c860]%s[/color]\n[size=12][color=d8ccb0]Gün %d  ·  Seed %s  ·  "
                              "sürüm %s  ·  %s[/color][/size]" % (
                                  w["name"], MODES.get(w["mode"], MODES["infinite"])["name"], w["day"], w["seed"],
                                  w["version"], _t.strftime("%d.%m.%Y %H:%M", _t.localtime(w["saved"]))),
                         markup=True, halign="left", valign="middle", color=CREAM, font_size=sp(15))
            info.bind(size=lambda l, s: setattr(l, "text_size", s))
            card.add_widget(info)
            play = IconButton("play", "Oyna", kind="green", size_hint_x=None, width=dp(116))
            play.bind(on_release=lambda b, wid=w["id"]: self.app.play_world(wid))
            card.add_widget(play)
            dele = IconButton("", "Sil" if self._confirm != w["id"] else "Emin misin?", kind="red",
                              size_hint_x=None, width=dp(116))
            dele.bind(on_release=lambda b, wid=w["id"]: self._delete(wid))
            card.add_widget(dele)
            self.list.add_widget(card)

    def _delete(self, wid):
        if self._confirm == wid:
            self.app.store.delete(wid)
            self._confirm = None
            self.tab_saved.text = "Kayıtlı Dünyalar (%d)" % len(self.app.store.list())
        else:
            self._confirm = wid
        self.refresh()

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
        seed = self.seed_in.text.strip() or None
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
                crash = "\n\n[b][color=ff9a88]Son hata kaydı[/color][/b] (oyun kapanmadan yakalandı):\n[size=11]%s[/size]" % \
                        last.replace("[", "(").replace("]", ")")
            except OSError:
                pass
        self.txt.text = (
            "[b][size=18]WildForge Survival[/size][/b]  ·  sürüm %s\n\n"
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
