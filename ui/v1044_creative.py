"""1.0.0.4.4 Yaratıcı penceresinin düzeni (kullanıcı 2026-12-30: "Yaratıcı moddayken arayüzler daha düzenli tasarlanmalı").

Aynı pencere, aynı beş bölüm solda. Değişenler: başlık bandı kısaldı, kategoriler kaydırmadan görünen iki sıra simgeli kutu,
yuvalar boşluk bırakmadan dizilir, araçların hepsi bir arada ve altında yalnız seçili aracın ayarları, zaman ve hava simgeli,
canlılar resimli satır. Boş duran bildirim şeritleri kalktı: sonuç başlığın yanında yazar."""
from kivy.clock import Clock
from kivy.graphics import BorderImage, Color, Rectangle
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.slider import Slider
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from game import creative as CR
from game.config import TILE
from game.items import ITEMS
from game.npcs import PROFS
from . import creative as C
from .sprites import ui_path
from .theme import ink, IconButton as IB

X0, X1, Y0, Y1 = 284, 1226, 100, 680                  # içerik alanı (1280x720 ölçüsünde)
TOOL_TIP = {"place": "Envanter'de seçtiğini dokunduğun yere koyar.", "delete": "Dokunduğun nesneyi siler.",
            "fill": "Alanın zeminini seçtiğin blokla doldurur.", "clear": "Alandaki bütün nesneleri siler.",
            "raise": "Alanı bir kat yükseltir.", "lower": "Alanı bir kat alçaltır.", "flatten": "Alanı aynı yüksekliğe getirir.",
            "paint": "Zemini fırçayla boyar.", "biome": "Alanı seçtiğin biyoma çevirir.", "water_add": "Alana su ekler.",
            "water_del": "Alandaki suyu kaldırır.", "plant": "Alana seçtiğin bitkiyi diker.",
            "move": "Önce nesneye, sonra yeni yerine dokun.", "copy": "Önce nesneye, sonra kopyanın yerine dokun."}
OPTS = {"fill": "paint", "paint": "paint", "biome": "biome", "plant": "plant"}
TIMES = (("morning", "Sabah", "morning"), ("noon", "Öğlen", "sun"), ("evening", "Akşam", "sunset"), ("night", "Gece", "moon"),
         ("freeze", "Zamanı Durdur", "pause"), ("normal", "Normal Akış", "play"))
WX = {"": "sun2", "cloudy": "cloud", "rain": "rain", "storm": "bolt", "fog": "fog", "snow": "snow", "blizzard": "blizzard",
      "sandstorm": "sandstorm", "ashfall": "ashfall", "spores": "mushrooms", None: "leaf"}


def bg(w, src="ui_enter_desc", border=9, disp=8):
    """Temanın kendi kutusu (camda cam olur): eski düz kahverengi kutuların yerine."""
    with w.canvas.before:
        Color(1, 1, 1, 1)
        b = BorderImage(source=ui_path(src), border=(border,) * 4, display_border=[dp(disp)] * 4)

    def upd(q, *a):
        b.pos, b.size = q.pos, q.size
    w.bind(pos=upd, size=upd)
    upd(w)
    w._bg44 = b
    return w


class Slot(ButtonBehavior, Widget):
    """Yaratıcı yuvası: Çanta'nın yuvasıyla aynı kutu; uzun ad kısaltılmaz, iki satıra iner."""

    def __init__(self, sprites, e, k, w, h=98, **kw):
        super().__init__(size_hint=(None, None), size=(w * k, h * k), **kw)
        self.entry, self.k = e, k
        key, name, kind, icon = e
        bg(self, "ui_slot", 12, 9)
        if kind == "tile":
            self.im = C.block_image(icon)
        else:
            tex = C.entry_texture(sprites, kind, icon)
            if tex is not None:
                tex.mag_filter = "nearest"
            self.im = Image(texture=tex, allow_stretch=True, keep_ratio=True)
        self.add_widget(self.im)
        self.two = len(name) > 11 and " " in name
        one = max(name.split() or [""], key=len) if self.two else name
        self.lb = Label(text=name, font_size=min(13.5, 13.5 * 10.5 / max(1, len(one))) * k, bold=True, color=(1, 1, 1, 1), halign="center",
                        valign="middle", line_height=.9, outline_width=2, outline_color=(0.08, 0.05, 0.04, 1))
        self._fs = self.lb.font_size
        self.count_lbl = self.lb                       # tema, Çanta yuvasındaki yazı kuralını uygular
        self.add_widget(self.lb)
        self.bind(pos=self._lay, size=self._lay)
        self._lay()

    def _lay(self, *a):
        k, lh = self.k, 34 * self.k if self.two else 22 * self.k
        self.lb.size = (self.width - 6 * k, lh)
        self.lb.pos = (self.x + 3 * k, self.y + 5 * k)
        key = (round(self.width), round(self.height))
        if key != getattr(self, "_lk", None):
            self._lk = key
            self._fit(lh)
        self.lb.text_size = self.lb.size
        h = self.height - lh - 13 * k
        self.im.size = (self.width - 14 * k, h)
        self.im.pos = (self.x + 7 * k, self.y + lh + 6 * k)

    def _fit(self, lh):
        k = self.k
        self.lb.font_size = self._fs
        if len(self.entry[1]) < (17 if self.two else 11):
            return
        for _ in range(8):                             # iki satıra sığana kadar küçülür
            self.lb.text_size = (self.lb.width, None)
            self.lb.texture_update()
            if self.lb.texture_size[1] <= lh + 2 * k:
                break
            self.lb.font_size *= .94

    def set_selected(self, on):
        self._bg44.source = ui_path("ui_slot_sel" if on else "ui_slot")


def entry(sprites, e, k, w, h=98):
    return Slot(sprites, e, k, w, h)


class Tile(ButtonBehavior, Widget):
    """Simgesi üstte, adı altta kare düğme (kategori, zaman, hava). Seçili olan renkli."""

    def __init__(self, icon, text, on=False, k=1.0, fs=13.0, **kw):
        super().__init__(**kw)
        self.k, self.fs, self.on = k, fs, on
        with self.canvas:
            Color(1, 1, 1, 1)
            self._bg = BorderImage(source=ui_path("ui_btn" if on else "ui_btn_wood"), border=(12, 12, 12, 12), display_border=[dp(8)] * 4)
            Color(1, 1, 1, 1)
            self._ic = Rectangle(source=ui_path("ui_ic_" + icon))
        from .theme import kind_txt
        self.lbl = Label(text=text, bold=True, halign="center", valign="middle", outline_width=2, outline_color=(0.12, 0.08, 0.06, 1),
                         color=kind_txt("green" if on else "wood"))
        self.lbl._wf_keep = True
        self.add_widget(self.lbl)
        self.bind(pos=self._lay, size=self._lay)
        self._lay()

    def restyle(self, kind):
        self.on = kind == "green"
        self._bg.source = ui_path("ui_btn" if self.on else "ui_btn_wood")
        from .theme import kind_txt
        self.lbl.color = kind_txt(kind)

    def on_state(self, w, v):
        if hasattr(self, "_bg"):
            self._bg.source = ui_path(("ui_btn_down" if self.on else "ui_btn_wood_down") if v == "down" else ("ui_btn" if self.on else "ui_btn_wood"))

    def on_release(self):
        from .theme import _ui_click
        _ui_click()

    def _lay(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        lh = 18 * self.k if "\n" not in self.lbl.text else 34 * self.k
        s = min(44 * self.k, self.height - lh - 9 * self.k)
        e = max(0, (self.height - lh - s - 9 * self.k) / 2.0)            # simge ile yazı birlikte ortada
        self._ic.size = (s, s)
        self._ic.pos = (self.x + (self.width - s) / 2.0, self.y + self.height - s - 4 * self.k - e)
        self.lbl.size = (self.width - 6 * self.k, lh)
        self.lbl.pos = (self.x + 3 * self.k, self.y + 5 * self.k + e)
        self.lbl.font_size = self.fs * self.k
        self.lbl.text_size = (None, None)
        self.lbl.texture_update()
        tw = self.lbl.texture_size[0]
        if tw > self.lbl.width > 10:
            self.lbl.font_size *= max(0.72, self.lbl.width / tw)
        self.lbl.text_size = self.lbl.size


class CreativePanel44(C.CreativePanel):
    # ------------------------------------------------------------ çerçeve
    def __init__(self, screen, tab="inv", **kw):
        from .v1044_zoom import zk
        self._z44 = zk()
        self._fh = 52 * self._z44                          # alttaki düğmelerin boyu
        super().__init__(screen, tab=tab, **kw)

    def _pan44(self, x, y, w, h):
        """Pencere içi boyutu: bölgedeki öğeler büyür ve kendi bölmesinde kayar."""
        if self._z44 != 1.0:
            from . import v1044_zoom as Z
            n = len(self.root_fl.children)
            pn = Z.fl_pane(self.root_fl, self.k, self.REF, self._z44, (x, y, w, h), skip=[q for q in self.root_fl.children if q not in self._dyn])
            if pn is not None:
                self._dyn.append(pn)
            return pn

    def _foot44(self, *bs):
        if self._z44 != 1.0:
            from . import v1044_zoom as Z
            Z.icon_fit([(b, (0, 0, 0, 0)) for b in bs], self._z44)

    def _header44(self):
        """Eski büyük başlık levhası ve boş köşe simgesi yerine tek satır: ad solda, bölümün bilgisi yanında."""
        if getattr(self, "_h44", None) is not None:
            return
        keep = set(self.tab_btns.values()) | {self.btn_close}
        for w in list(self.root_fl.children):
            if w not in keep:
                self.root_fl.remove_widget(w)
        from .theme import TITLE_FONT
        k = self.k
        self.place(Image(source=ui_path("ui_ic_sparkle"), allow_stretch=True), 56, 40, 36, 36)
        t = Label(text="Yaratıcı Mod", font_name=TITLE_FONT, font_size=27 * k, color=(0xF4 / 255., 0xD0 / 255., 0x6F / 255., 1), halign="left",
                  valign="middle", outline_width=2, outline_color=(0.15, 0.08, 0.03, 1))
        t.bind(size=lambda w, s: setattr(w, "text_size", s))
        self.place(t, 98, 34, 180, 48)
        self._h44 = t
        z = self._z44
        for n, (tid, nm) in enumerate(C.TABS):
            b = self.tab_btns[tid]
            self.root_fl.remove_widget(b)
            b.row = True
            self.place(b, 54, Y0 + n * (54 * z + 8), 214, 54 * z)
        from . import v1044_zoom as Z
        if z != 1.0:
            Z.icon_fit([(b, (0, 0, 0, 0)) for b in self.tab_btns.values()], z)
        else:
            Z.watch(self.root_fl, lambda: self.tab_btns.values())

    def show(self, tab):
        self._header44()
        self.tab = tab
        for t, b in self.tab_btns.items():
            b.restyle("green" if t == tab else "wood")
        for w in self._dyn:
            if w.parent is not None:
                w.parent.remove_widget(w)
        self._dyn = []
        self.body = None
        # sonuç yazısı: başlık satırının sağında, iş yapılınca görünür
        self.msg = self.d(self._lbl_k("", 16, color=(1.0, 0.92, 0.62, 1), halign="right"), 742, 36, 430, 46)
        getattr(self, "_tab_" + tab)()

    def d(self, w, x, y, ww, hh):
        return self.place(w, x, y, ww, hh, dyn=True)

    def _say(self):
        g = self.game
        if g.messages and self.msg is not None:
            self.msg.text = g.messages[-1][0]
            Clock.unschedule(self._hush)
            Clock.schedule_once(self._hush, 3.5)

    def _hush(self, *a):
        if self.msg is not None:
            self.msg.text = ""

    def _head(self, text):
        """Bölümün başlık satırındaki bilgisi."""
        return self.d(self._lbl_k(text, 19), X0 + 2, 36, 450, 46)

    def _box(self, x, y, w, h, title="", icon=None):
        self.d(bg(Widget()), x, y, w, h)
        if icon:
            self.d(Image(source=ui_path("ui_ic_" + icon), allow_stretch=True), x + 12, y + 9, 26, 26)
        if title:
            self.d(self._lbl_k(title, 18), x + (46 if icon else 14), y + 6, w - 60, 32)

    # ------------------------------------------------------------ envanter
    def _tab_inv(self):
        k = self.k
        self.d(bg(Widget(), "ui_input"), X0, 36, 440, 46)
        self.d(Image(source=ui_path("ui_ic_search"), allow_stretch=True), X0 + 10, 46, 26, 26)
        fs = 19 * k
        self.search = self.d(TextInput(text=self.query, hint_text="Ara...", multiline=False, font_size=fs, background_color=(0, 0, 0, 0),
                                       foreground_color=ink(C.INK_T), cursor_color=ink(C.INK_T),
                                       hint_text_color=ink((0x5C / 255., 0x43 / 255., 0x28 / 255., 1)),
                                       padding=(6 * k, max(0, (46 * k - fs * 1.36) / 2.0))), X0 + 42, 36, 394, 46)
        self.search.bind(text=self._on_search)
        for t in (0, .1, .5):
            Clock.schedule_once(self._hint, t)
        self.cat_btns = {}
        gap = 6
        w = (X1 - X0 - 9 * gap) / 10.0
        for n, (cid, nm) in enumerate(CR.CATEGORIES):
            b = Tile(C.CAT_ICONS.get(cid, "list"), {"furniture": "Mobilya", "farm": "Tarım", "nature": "Doğa", "structures": "Yapılar"}.get(cid, nm),
                     on=cid == self.cat and not self.query, k=k)
            b.bind(on_release=lambda btn, c=cid: self._pick_cat(c))
            if self._z44 == 1.0:
                self.d(b, X0 + (n % 10) * (w + gap), Y0 + (n // 10) * 62, w, 56)
            self.cat_btns[cid] = b
        y = Y0 + 2 * 62 + 4
        if self._z44 != 1.0:                               # Pencere içi boyutu: kategoriler sığan sütun kadar, kendi bölmesinde
            z = self._z44
            n = max(6, min(12, int(10 / z + 0.5)))
            w = (X1 - X0 - 10 - (n - 1) * gap) / float(n)
            gl = GridLayout(cols=n, size_hint_y=None, spacing=gap * k)
            gl.bind(minimum_height=gl.setter("height"))
            for b in self.cat_btns.values():
                b.size_hint, b.size = (None, None), (w * k, 56 * k * z)
                b.k = k * z
                b._lay()
                gl.add_widget(b)
            sv = ScrollView(bar_width=dp(5), do_scroll_x=False)
            sv.add_widget(gl)
            h = min(150, (len(self.cat_btns) + n - 1) // n * (56 * z + gap) - gap)
            self.d(sv, X0, Y0, X1 - X0, h)
            y = Y0 + h + 8
        from kivy.uix.boxlayout import BoxLayout
        self.grid_holder = self.d(bg(BoxLayout(padding=10 * k)), X0, y, 690, Y1 - y)
        self.preview = self.d(bg(BoxLayout(orientation="vertical", padding=(12 * k, 12 * k), spacing=6 * k)), X0 + 700, y, X1 - X0 - 700, Y1 - y)
        # çantayı boşaltan düğme Yerleştir'in yanından ayrıldı: sol sütunun en altında
        self.btn_clear_all = self.d(IB("trash", "Çantayı Boşalt", kind="red"), 54, Y1 - 50 * self._z44, 214, 50 * self._z44)
        self._foot44(self.btn_clear_all)
        self.btn_clear_all.bind(on_release=lambda *a: self._clear_all())
        self._fill_grid()

    def _hint(self, *a):
        """Pencere ilk açılırken "Ara..." yazısı kırpık çiziliyordu; yerleşince yeniden çizilir."""
        self.search.scroll_y = 0
        self.search._refresh_hint_text()
        self.search._trigger_update_graphics()

    def _fill_grid(self):
        k = self.k
        self.grid_holder.clear_widgets()
        ents = CR.entries(self.cat, self.query)
        self.tiles = []
        sv = ScrollView(bar_width=dp(5), do_scroll_x=False)
        cols, sp_ = 7, 8
        z = self._z44
        if z != 1.0:
            cols = max(4, int(7 / z + 0.35))
        cw = (690 - 20 - 10 - (cols - 1) * sp_) / float(cols) / z                 # yuvalar alanı boşluk bırakmadan doldurur
        gl = GridLayout(cols=cols, size_hint_y=None, spacing=sp_ * k, padding=(0, 0, 10 * k, 0))
        gl.bind(minimum_height=gl.setter("height"))
        todo = list(ents[:240])

        def some(n):
            for e in todo[:n]:
                t = entry(self.screen.app.sprites, e, k * z, cw)
                t.bind(on_release=self._select)
                gl.add_widget(t)
                self.tiles.append(t)
            del todo[:n]

        def more(dt):
            """Görünen yuvalar hemen, kalanı her karede birkaç tane: pencere takılmadan açılır."""
            if not todo or gl.get_root_window() is None and gl.parent is None:
                return False
            some(14)
            return bool(todo)
        some(28)
        Clock.unschedule(getattr(self, "_more44", None) or more)
        self._more44 = more
        Clock.schedule_interval(more, 0)
        if not ents:
            q = self._lbl_k("Sonuç yok. Başka bir ad dene.", 18, size_hint=(None, None))
            q.size = (500 * k, 40 * k)
            gl.cols = 1
            gl.add_widget(q)
        sv.add_widget(gl)
        self.grid_holder.add_widget(sv)
        self.sel = None
        if self.tiles:
            self._select(self.tiles[0], quiet=True)
        else:
            self._fill_preview()

    def _fill_preview(self):
        m, k0 = self.msg, self.k
        self.k = k0 * self._z44
        try:
            super()._fill_preview()
        finally:
            self.k = k0
        if self._z44 != 1.0:                               # açıklama büyüyünce kendi içinde kayar, düğme yerinde kalır
            for w in self.preview.children[:]:
                if isinstance(w, Label) and w.size_hint_y is not None:
                    i = self.preview.children.index(w)
                    self.preview.remove_widget(w)
                    sv = ScrollView(bar_width=dp(4), do_scroll_x=False)
                    w.size_hint_y = None
                    w.bind(size=lambda l, s: setattr(l, "text_size", (l.width, None)), texture_size=lambda l, s: setattr(l, "height", s[1]))
                    sv.add_widget(w)
                    self.preview.add_widget(sv, index=i)
        for w in list(self.preview.children):
            if w is self.msg and w is not m or w is getattr(self, "_old_clr", None) or getattr(w, "text", "") == "Hepsini Sil":
                self.preview.remove_widget(w)
        self.msg = m

    # ------------------------------------------------------------ araçlar
    def _tab_tools(self):
        st = self.game._cr()
        self.pending_tool = self.__dict__.get("pending_tool") or st["tool"] or "place"
        self._head("Araç seç, ayarla, dünyaya dokun.")
        gap, cols = 8, 5
        w = (X1 - X0 - (cols - 1) * gap) / float(cols)
        self.tool_btns = {}
        for n, (tid, nm, ic, area) in enumerate(CR.TOOLS):
            b = IB(ic, nm, kind="green" if tid == self.pending_tool else "wood")
            b.bind(on_release=lambda btn, t=tid: self._pick_tool(t))
            self.d(b, X0 + (n % cols) * (w + gap), Y0 + (n // cols) * 60, w, 52)
            self.tool_btns[tid] = b
        self._pan44(X0, Y0, X1 - X0, 178)
        self._tool_area()

    def _tool_area(self):
        """Yalnız seçili aracın ayarları: alan ve fırça (alan araçlarında), zemin / biyom / bitki (kullananlarda)."""
        for w in self.__dict__.get("_ta", ()):
            if w.parent is not None:
                w.parent.remove_widget(w)
            if w in self._dyn:
                self._dyn.remove(w)
        n0 = len(self._dyn)
        k, st = self.k, self.game._cr()
        info = {t[0]: t for t in CR.TOOLS}[self.pending_tool]
        y = Y0 + 184
        pick = info[0] == "place"
        self._box(X0, y, X1 - X0, Y1 - y - self._fh - 10 if OPTS.get(info[0]) else 112 if info[3] else 150 if pick else 48, info[1], info[2])
        self.d(self._lbl_k(TOOL_TIP.get(info[0], ""), 16, halign="right"), X0 + 330, y + 6, X1 - X0 - 346, 32)
        self.radius_val = self.hard_val = self.slider = None
        cy = y + 48
        if info[3]:
            self.d(self._lbl_k("Alan", 17), X0 + 14, cy, 60, 46)
            self._pm(X0 + 74, cy, lambda d: self._radius(d), "radius_val", 118)
            self.d(self._lbl_k("Fırça sertliği", 17), X0 + 356, cy, 130, 46)
            self.slider = self.d(Slider(min=10, max=100, step=5, value=st.get("hardness", 100), value_track=True,
                                        value_track_color=(0xE6 / 255., 0xB8 / 255., 0x3A / 255., 1), cursor_size=(24 * k, 24 * k)),
                                 X0 + 486, cy, 236, 46)
            self.slider.bind(value=lambda s_, v: self._hard(int(v), from_slider=True))
            self._pm(X0 + 730, cy, lambda d: self._hard(self.game._cr().get("hardness", 100) + d * 10), "hard_val", 82)
            cy += 56
        self.opt_btns = {}
        if pick:                                           # Yerleştir: envanterde seçili olan ne, buradan görünür
            key = st.get("pick")
            e = next((q for q in CR.entries("", CR.entry_name(key)) if q[0] == key), None) if key else None
            if e is not None:
                self.d(entry(self.screen.app.sprites, e, k, 92, 94), X0 + 14, cy, 92, 94)
            self.d(self._lbl_k("Seçili: %s" % CR.entry_name(key) if key else "Henüz bir şey seçmedin.", 18), X0 + (120 if e else 14), cy + 20, 480, 50)
            b = self.d(IB("bag", "Envanterden Seç", kind="wood"), X1 - 274, cy + 20, 260, 52)
            b.bind(on_release=lambda *a: self.show("inv"))
        kn = OPTS.get(info[0])
        if kn:
            if kn == "paint":
                es = [(v, nm, "tile", v) for v, nm in CR.PAINT_TILES]
            elif kn == "biome":
                es = [(v, nm, "tile", CR.BIOME_GROUND.get(v, 3)) for v, nm in CR.PAINT_BIOMES]
            else:
                es = [(v, CR.nature_name(v), "obj", v) for v in CR.NATURE_KINDS]
            sv = ScrollView(bar_width=dp(5), do_scroll_x=False)
            z = self._z44
            cols, sp_ = 9 if z == 1.0 else max(5, int(9 / z + 0.35)), 8
            cw = (X1 - X0 - 28 - 10 - (cols - 1) * sp_) / float(cols) / z
            gl = GridLayout(cols=cols, size_hint_y=None, spacing=sp_ * k, padding=(0, 0, 10 * k, 0))
            gl.bind(minimum_height=gl.setter("height"))
            for e in es:
                t = entry(self.screen.app.sprites, e, k * z, cw)
                t.set_selected(st[kn] == e[0])
                t.bind(on_release=lambda b, v=e[0]: self._opt(kn, v))
                gl.add_widget(t)
                self.opt_btns[(kn, e[0])] = t
            sv.add_widget(gl)
            self.d(sv, X0 + 14, cy, X1 - X0 - 28, Y1 - self._fh - 10 - cy - 10)
        if self._z44 != 1.0 and not kn:
            self._pan44(X0, y, X1 - X0, Y1 - y - self._fh - 10)
        self.btn_defaults = self.d(IB("reload", "Varsayılana Dön", kind="wood"), X0, Y1 - self._fh, 240, self._fh)
        self.btn_defaults.bind(on_release=lambda *a: self._defaults())
        self.btn_confirm = self.d(IB("check", "Seçimi Onayla", kind="green"), X1 - 260, Y1 - self._fh, 260, self._fh)
        self.btn_confirm.bind(on_release=lambda *a: self._use_tool(self.pending_tool))
        self._foot44(self.btn_defaults, self.btn_confirm)
        self._ta = self._dyn[n0:]
        self._refresh_tools()

    def _pm(self, x, y, fn, name, w):
        b = self.d(IB("", "−", kind="wood"), x, y, 48, 46)
        b.bind(on_release=lambda *a: fn(-1))
        v = self.d(bg(self._lbl_k("", 18, halign="center"), "ui_input"), x + 54, y, w, 46)
        setattr(self, name, v)
        b = self.d(IB("", "+", kind="wood"), x + 60 + w, y, 48, 46)
        b.bind(on_release=lambda *a: fn(1))

    def _refresh_tools(self):
        st = self.game._cr()
        r, h = st["radius"], st.get("hardness", 100)
        if self.radius_val is not None:
            self.radius_val.text = "%dx%d" % (2 * r + 1, 2 * r + 1)
            self.hard_val.text = "%%%d" % h
        for tid, b in self.tool_btns.items():
            b.restyle("green" if tid == self.pending_tool else "wood")
        for (kk, v), b in self.opt_btns.items():
            b.set_selected(st[kk] == v)

    def _pick_tool(self, t):
        self.pending_tool = t
        self._tool_area()

    def _hard(self, v, from_slider=False):
        st = self.game.creative_set_tool(self.game._cr()["tool"], hardness=v)
        if not from_slider and self.slider is not None and abs(self.slider.value - st["hardness"]) > 0.5:
            self.slider.value = st["hardness"]
        self._refresh_tools()

    def _defaults(self):
        self.game.creative_defaults()
        self.pending_tool = "place"
        self._tool_area()
        self._say()

    # ------------------------------------------------------------ zaman ve hava
    def _tab_time(self):
        g, k = self.game, self.k
        fr = getattr(g, "time_frozen", False)
        self._head("Saat %02d:%02d%s" % (int(g.time * 24), int(g.time * 1440) % 60, ", zaman durdu" if fr else ""))
        self._box(X0, Y0, X1 - X0, 152, "Zaman", "sun")
        w = (X1 - X0 - 28 - 5 * 8) / 6.0
        for n, (kk, nm, ic) in enumerate(TIMES):
            b = Tile(ic, nm, on=(kk == "freeze" and fr) or (kk == "normal" and not fr), k=k, fs=15)
            b.bind(on_release=lambda btn, q=kk: (g.creative_set_time(q), self.show("time"), self._say()))
            self.d(b, X0 + 14 + n * (w + 8), Y0 + 46, w, 92)
        y = Y0 + 164
        cur = getattr(g, "weather_override", None)
        self._box(X0, y, X1 - X0, 256, "Hava", "cloud")
        for n, (wid, nm) in enumerate(CR.WEATHER_PRESETS):
            b = Tile(WX.get(wid, "cloud"), nm, on=cur == wid, k=k, fs=15)
            b.bind(on_release=lambda btn, q=wid: (g.creative_set_weather(q), self.show("time"), self._say()))
            self.d(b, X0 + 14 + (n % 6) * (w + 8), y + 46 + (n // 6) * 100, w, 92)
        self._pan44(X0, Y0, X1 - X0, Y1 - Y0)

    # ------------------------------------------------------------ canlılar ve NPC'ler
    def _tab_life(self):
        g, k = self.game, self.k
        p = g.player
        an, npcs = self._nearby()
        self._head("Yakındakiler: %d canlı, %d NPC" % (len(an), len(npcs)))
        gl = GridLayout(cols=1, size_hint_y=None, spacing=8 * k, padding=(0, 0, 10 * k, 0))
        gl.bind(minimum_height=gl.setter("height"))
        near = lambda e: (g.creative_move_entity(e, p.x + TILE, p.y), self._say())
        for a in an:
            tex = C.entry_texture(self.screen.app.sprites, "creature", a.kind)
            gl.add_widget(self._row(tex, a.spec.get("name", a.kind), "Evcil" if a.pet else "Yabani", (
                ("pet", "Evcilleştir", "wood", lambda a=a: (g.creative_tame(a), self.show("life"), self._say()), not a.pet),
                ("hand", "Yanıma Getir", "wood", lambda a=a: near(a), True),
                ("trash", "Kaldır", "red", lambda a=a: (g.creative_remove_creature(a), self.show("life"), self._say()), True))))
        for n in npcs:
            tex = C.entry_texture(self.screen.app.sprites, "npc", n.d.get("prof"))
            gl.add_widget(self._row(tex, n.d.get("name", "NPC"), PROFS.get(n.d.get("prof"), {}).get("name", "Köylü"), (
                ("person", "Meslek", "wood", lambda n=n: self._prof_menu(n), True),
                ("hand", "Yanıma Getir", "wood", lambda n=n: near(n), True),
                ("trash", "Kaldır", "red", lambda n=n: (g.creative_remove_npc(n), self.show("life"), self._say()), True))))
        if not an and not npcs:
            self._box(X0, Y0, X1 - X0, 84)
            self.d(self._lbl_k("Yakında canlı ya da NPC yok.", 18), X0 + 16, Y0 + 18, 600, 46)
        sv = ScrollView(bar_width=dp(5), do_scroll_x=False)
        sv.add_widget(gl)
        self.d(sv, X0, Y0 + (96 if not gl.children else 0), X1 - X0, Y1 - Y0 - self._fh - 10)
        b = self.d(IB("rabbit", "Yeni Canlı Ekle", kind="green"), X0, Y1 - self._fh, 260, self._fh)
        b1 = b
        b.bind(on_release=lambda *a: (setattr(self, "cat", "creatures"), setattr(self, "query", ""), self.show("inv")))
        b = self.d(IB("person", "Yeni NPC Ekle", kind="green"), X0 + 270, Y1 - self._fh, 260, self._fh)
        self._foot44(b1, b)
        b.bind(on_release=lambda *a: (setattr(self, "cat", "npcs"), setattr(self, "query", ""), self.show("inv")))

    def _row(self, tex, name, sub, btns):
        """Resim, ad, durum ve düğmeler: tek sıra."""
        from kivy.uix.floatlayout import FloatLayout
        k, W, H, z = self.k, X1 - X0 - 10, 68, self._z44
        r = bg(FloatLayout(size_hint_y=None, height=H * k * z))

        def put(w, x, y, ww, hh):
            w.size_hint, w.size = (None, None), (ww * k, hh * k * z)
            if z != 1.0 and hasattr(w, "font_scale"):
                w.font_scale = z
            elif z != 1.0 and isinstance(w, Label):
                w.font_size *= z
            w.pos_hint = {"x": x / float(W), "top": 1 - y / float(H)}
            r.add_widget(w)
        if tex is not None:
            tex.mag_filter = "nearest"
            put(Image(texture=tex, allow_stretch=True), 10, 7, 54, 54)
        put(self._lbl_k(name, 18, shorten=True), 76, 8, 330, 28)
        put(self._lbl_k(sub, 15, color=(0.86, 0.82, 0.68, 1)), 76, 36, 330, 24)
        x = W - 10 - sum((156, 166, 130)) - 16
        for (ic, tx, kind, fn, on), w in zip(btns, (156, 166, 130)):
            b = IB(ic, tx, kind=kind)
            b.disabled = not on
            b.bind(on_release=lambda btn, f=fn: f())
            put(b, x, 11, w, 46)
            x += w + 8
        return r

    def _prof_menu(self, npc):
        g = self.game
        self.show("life")
        for w in self._dyn[1:]:
            if w.parent is not None:
                w.parent.remove_widget(w)
        self._dyn = self._dyn[:1]
        self._head("%s için yeni meslek seç" % npc.d.get("name", "NPC"))
        gl = GridLayout(cols=4, size_hint_y=None, spacing=8 * self.k, padding=(0, 0, 10 * self.k, 0))
        gl.bind(minimum_height=gl.setter("height"))
        for kk, p in PROFS.items():
            b = IB("", p.get("name", kk), kind="green" if kk == npc.d.get("prof") else "wood", size_hint_y=None, height=54 * self.k * self._z44)
            b.bind(on_release=lambda btn, q=kk: (g.creative_set_profession(npc, q), self.show("life"), self._say()))
            gl.add_widget(b)
        sv = ScrollView(bar_width=dp(5), do_scroll_x=False)
        sv.add_widget(gl)
        self.d(sv, X0, Y0, X1 - X0, Y1 - Y0 - self._fh - 10)
        b = self.d(IB("back", "Geri", kind="wood"), X0, Y1 - self._fh, 200, self._fh)
        self._foot44(b)
        b.bind(on_release=lambda *a: self.show("life"))

    # ------------------------------------------------------------ uçuş ve geçmiş
    def _tab_gen(self):
        g = self.game
        st = g._cr()
        fly = getattr(g, "fly", False)
        self._head("Uçuş %s" % ("açık" if fly else "kapalı"))
        W = X1 - X0
        self._box(X0, Y0, W, 132, "Uçuş", "dove")
        self.d(self._lbl_k("Uçarken engellerin ve suyun üstünden 2,2 kat hızla geçersin.", 17), X0 + 14, Y0 + 58, 600, 56)
        b = self.d(IB("dove", "Uçuşu Kapat" if fly else "Uçuşu Aç", kind="green" if fly else "wood"), X1 - 254, Y0 + 60, 240, 54)
        b.bind(on_release=lambda *a: (g.creative_toggle_fly(), self.show("gen"), self._say()))
        y = Y0 + 144
        nu, nr = len(st["undo"]), len(st["redo"])
        self._box(X0, y, W, 132, "Geçmiş", "scroll")
        self.d(self._lbl_k("Geri alınabilir %d işlem, yinelenebilir %d işlem. En fazla %d işlem saklanır." % (nu, nr, CR.HISTORY_LIMIT), 17),
               X0 + 14, y + 58, 500, 56)
        for x, ic, tx, fn, on in ((X1 - 424, "back", "Geri Al", g.creative_undo, nu), (X1 - 214, "redo", "Yinele", g.creative_redo, nr)):
            b = self.d(IB(ic, tx, kind="wood"), x, y + 60, 200, 54)
            b.disabled = not on
            b.bind(on_release=lambda btn, f=fn: (f(), self.show("gen"), self._say()))
        self._pan44(X0, Y0, X1 - X0, Y1 - Y0)
