"""1.0.0.4.2 Karakter ekranı seçim pencereleri (kullanıcının onayladığı örnek): Kişilik 25'li (5 sütun), Başlangıç
Eşyası 16'lı (4 sütun); altta seçilenin açıklaması ve Seç."""

from kivy.graphics import BorderImage, Color, Line
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.widget import Widget

from game.character import TRAITS
from game.v1042.persona import START, START_BY, START_ICON
from .sprites import ui_path
from .theme import ink

INK = (0x3B / 255., 0x23 / 255., 0x11 / 255., 1)
CREAM = (0xF6 / 255., 0xEB / 255., 0xD7 / 255., 1)
GOLD = (0xF5 / 255., 0xD0 / 255., 0x56 / 255., 1)
_UI = {}


def order(kind):
    from game import character as C
    return tuple(C.TRAIT_ORDER) if kind == "trait" else tuple(s[0] for s in START)


def pick_name(kind, v):
    if kind == "trait":
        return TRAITS[v][0] if v in TRAITS else "yok"
    return START_BY[v][1] if v in START_BY else "yok"


def pick_desc(kind, v):
    if kind == "trait":
        return TRAITS[v][2] if v in TRAITS else ""
    return START_BY[v][3] + " Dünya başına bir kez verilir." if v in START_BY else ""


SHORT = {"apple": "açlık %10 yavaş", "sword": "%8 fazla hasar", "compass": "harita geniş açılır", "bread": "%15 fazla doyar",
         "potion": "can %20 hızlı dolar", "farmer": "ekin %10 hızlı", "miner": "cevher %10 hızlı", "lumber": "ağaç %10 hızlı",
         "angler": "balık çabuk vurur", "hardy": "susuzluk %10 yavaş", "rover": "yürüme %5 hızlı",
         "sleeper": "enerji %15 hızlı", "hunter": "%10 fazla et, deri", "gatherer": "bazen fazla ürün",
         "crafter": "alet %10 geç aşınır", "swimmer": "yüzme %10 hızlı", "nightowl": "gece görüşü geniş",
         "petfriend": "kolay evcilleştirir", "trader": "fiyat %5 ucuz", "builder": "%10 az malzeme",
         "quiet": "geç fark edilir", "tough": "hasar %5 az", "quickhand": "üretim %10 hızlı",
         "mason": "taş %10 hızlı", "gardener": "ağaç %15 hızlı uzar"}


def pick_texture(sprites, kind, v):
    if kind == "trait":
        ic = TRAITS[v][1] if v in TRAITS else "ui_ic_person"
    else:
        ic = START_ICON.get(v, "icon_" + v) if v in START_BY else "ui_ic_chest"
    if ic.startswith("ui_"):
        path = ui_path(ic)
        if path not in _UI:
            from kivy.core.image import Image as CI
            _UI[path] = CI(path).texture
        return _UI[path]
    t = sprites.icon(ic[5:])
    if t is not None:
        t.mag_filter = "nearest"
    return t


def mp_store(app):
    """Çok oyunculu ekranının ad deposu (aynı dosya); ekran açıksa onun nesnesi kullanılır."""
    try:
        for s in app.sm.screens:
            st = getattr(s, "store", None)
            if st is not None and hasattr(st, "data") and "name" in getattr(st, "data", {}):
                return st
    except Exception:
        pass
    from .multiplayer import MPStore
    return MPStore(app.user_data_dir)


class PickCard(ButtonBehavior, Widget):
    def __init__(self, win, v, **kw):
        super().__init__(**kw)
        self.win, self.v = win, v
        self.img = Image(texture=pick_texture(win.panel.screen.sprites, win.kind, v), allow_stretch=True)
        self.nm = Label(text=pick_name(win.kind, v), bold=True, halign="left", valign="bottom", color=ink(INK),
                        shorten=True)
        self.sb = Label(text=SHORT.get(v, "") if win.kind == "trait" else START_BY[v][2], halign="left", valign="top",
                        color=ink((0.36, 0.22, 0.11, 1)), shorten=True)
        for w in (self.img, self.nm, self.sb):
            self.add_widget(w)
        self.bind(pos=self.redraw, size=self.redraw, on_release=lambda *a: win.focus_on(None if win.cur == v else v))

    def redraw(self, *a):
        sel = self.win.cur == self.v
        k = self.win.k
        self.canvas.before.clear()
        with self.canvas.before:
            Color(1, 1, 1, 1)
            BorderImage(source=ui_path("ui_parch_inset"), border=(6, 6, 6, 6), pos=self.pos, size=self.size,
                        display_border=[6 * k] * 4)
            if sel:
                Color(GOLD[0], GOLD[1], GOLD[2], 0.4)
                BorderImage(source=ui_path("ui_parch_inset"), border=(6, 6, 6, 6), pos=self.pos, size=self.size,
                            display_border=[6 * k] * 4)
                Color(*GOLD)
                Line(rectangle=(self.x + 1, self.y + 1, self.width - 2, self.height - 2), width=2.4 * k)
        h = self.height
        m = h * 0.16
        self.img.pos, self.img.size = (self.x + m, self.y + m), (h - 2 * m, h - 2 * m)
        x = self.x + h * 0.95
        for w, y, fs in ((self.nm, 0.48, 0.235), (self.sb, 0.08, 0.175)):
            w.size = w.text_size = ((self.x + self.width) - x - 6 * k, h * 0.42)
            w.pos = (x, self.y + h * y)
            w.font_size = h * fs


class PickPanel(ModalView):
    W, H = 1000, 600

    def __init__(self, panel, kind, **kw):
        k = self.k = panel.k
        super().__init__(size_hint=(None, None), size=(self.W * k, self.H * k), auto_dismiss=False, background="",
                         background_color=(0, 0, 0, 0), overlay_color=(0, 0, 0, 0.55), **kw)
        from .sidepanel import close_button
        from .theme import IconButton, TITLE_FONT
        self.panel, self.kind = panel, kind
        opts = order(kind)
        self.cur = panel.game.look.get(kind) if panel.game.look.get(kind) in opts else None
        root = self.fl = FloatLayout()
        with root.canvas.before:
            Color(1, 1, 1, 1)
            fr = BorderImage(source=ui_path("ui_panel_wood"), border=(24, 24, 24, 24), display_border=[24 * k] * 4)
        root.bind(pos=lambda w, v: setattr(fr, "pos", w.pos), size=lambda w, v: setattr(fr, "size", w.size))
        self.add_widget(root)
        self.put(Label(text="Kişilik Seç" if kind == "trait" else "Başlangıç Eşyası Seç", font_name=TITLE_FONT,
                       font_size=30 * k, color=CREAM, outline_width=2, outline_color=(0.2, 0.1, 0.04, 1)), 200, 14, 600, 46)
        self.btn_close = self.put(close_button(self.dismiss), 936, 14, 46, 46)
        cols = 5 if kind == "trait" else 4
        cw = (self.W - 46 - (cols - 1) * 8) / float(cols)
        self.cards = {}
        for i, v in enumerate(opts):
            self.cards[v] = self.put(PickCard(self, v), 23 + (i % cols) * (cw + 8), 72 + (i // cols) * 77, cw, 70)
        box = self.put(Widget(), 23, 480, 746, 98)
        from .panels5 import _skin
        _skin(box, "ui_enter_desc", 12)
        self.d_name = self.put(self._lb(19, GOLD, "bottom"), 42, 488, 710, 34)
        self.d_text = self.put(self._lb(16, CREAM, "top"), 42, 526, 710, 46)
        self.btn_ok = self.put(IconButton("check", "Seç", kind="green"), 784, 498, 192, 62)
        self.btn_ok.bind(on_release=lambda *a: self.choose())
        self.focus_on(self.cur)
        from .v1044_zoom import zk, fl_pane
        z = zk()
        if z != 1.0:                                       # Pencere içi boyutu
            fl_pane(root, k, (0, 0, self.W, self.H), z, (21, 70, 962, 402))
            self.btn_ok.font_scale = z

    def _lb(self, fs, col, va):
        w = Label(font_size=fs * self.k, bold=True, color=col, halign="left", valign=va)
        w.bind(size=lambda q, s_: setattr(q, "text_size", s_))
        return w

    def put(self, w, x, y, ww, hh):
        k = self.k
        w.size_hint = (None, None)
        w.size = (ww * k, hh * k)
        w.pos_hint = {"x": x / float(self.W), "top": 1 - y / float(self.H)}
        self.fl.add_widget(w)
        return w

    def focus_on(self, v):
        self.cur = v
        self.d_name.text = pick_name(self.kind, v) if v else "Seçim yok"
        self.d_text.text = pick_desc(self.kind, v) if v else ("Kişilik seçmeden de oynayabilirsin, bonusun olmaz." if self.kind == "trait"
                                                              else "Eşya seçmeden de oynayabilirsin, başlangıç eşyası verilmez.")
        self.btn_ok.text = "Seç" if v else "Boş Bırak"
        for c in self.cards.values():
            c.redraw()

    def choose(self):
        self.panel.game.look[self.kind] = self.cur or ""
        self.dismiss()
        self.panel.refresh(picker=False)
