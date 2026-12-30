"""v0.6.0 Yaratıcı Mod arayüzü: yaratıcı envanter (kategoriler, arama, önizleme), düzenleme araçları,
zaman ve hava kontrolü, canlı/NPC yönetimi, uçuş ve geri al / yinele. Bütün düğmeler tek dokunuşla çalışır."""

from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.uix.modalview import ModalView
from kivy.uix.behaviors import ButtonBehavior

from game import creative as CR
from game.config import TILE
from game.items import ITEMS
from game.npcs import PROFS
from .hud import flat_button, TEXT_LIGHT
from .panels import BasePanel
from .sprites import ui_path


_CUBES = {}


def block_texture(tile_id):
    """v1.0.0.3.8: zemin bloğunun izometrik küpü seçili doku paketindeki karodan çizilir (Klasik / Doğal dışındaki
    paketlerde; onlarda hazır küp görseli kullanılır). Dönüş: Kivy dokusu ya da None."""
    from kivy.graphics.texture import Texture
    from . import sprites as S
    pack = S._PACK or "klasik"
    if pack.split("_")[0] in ("klasik", "dogal"):
        return None
    name = S.TILE_NAMES.get(tile_id)
    key = (pack, name)
    if key in _CUBES:
        return _CUBES[key]
    tex = None
    try:
        var = S._load_tiles().get(name)
        if var:
            rows = var[0]
            n = len(rows)
            W = 64
            buf = bytearray(W * W * 4)

            def put(px, py, u, v, shade):
                ti = min(n - 1, max(0, int(v * n)))
                tj = min(n - 1, max(0, int(u * n)))
                row = rows[ti]
                r_, g_, b_, a_ = row[tj * 4], row[tj * 4 + 1], row[tj * 4 + 2], row[tj * 4 + 3]
                o = ((W - 1 - py) * W + px) * 4             # Kivy dokusu alttan üste
                buf[o:o + 4] = bytes((int(r_ * shade), int(g_ * shade), int(b_ * shade), 255 if a_ else 0))

            faces = (((2.0, 17.0), (30.0, -15.0), (30.0, 15.0), 1.0),      # üst: A, u yönü, v yönü, gölge
                     ((2.0, 17.0), (30.0, 15.0), (0.0, 30.0), 0.78),
                     ((32.0, 32.0), (30.0, -15.0), (0.0, 30.0), 0.6))
            for py in range(W):
                for px in range(W):
                    for (ax, ay), (ux, uy), (vx, vy), sh in faces:
                        det = ux * vy - uy * vx
                        dx, dy = px + 0.5 - ax, py + 0.5 - ay
                        u = (dx * vy - dy * vx) / det
                        v = (ux * dy - uy * dx) / det
                        if 0 <= u < 1 and 0 <= v < 1:
                            put(px, py, u, v, sh)
                            break
            tex = Texture.create(size=(W, W), colorfmt="rgba")
            tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
            tex.mag_filter = "nearest"
    except Exception:
        tex = None
    _CUBES[key] = tex
    return tex


def block_image(icon, **kw):
    tex = block_texture(icon)
    if tex is not None:
        return Image(texture=tex, allow_stretch=True, keep_ratio=True, **kw)
    return Image(source=ui_path("cube_%s" % CR.BLOCK_NAMES.get(icon, "grass")), allow_stretch=True, keep_ratio=True,
                 **kw)


TABS = (("inv", "Envanter"), ("tools", "Araçlar"), ("time", "Zaman ve Hava"), ("life", "Canlılar ve NPC"),
        ("gen", "Uçuş ve Geçmiş"))


def _lbl(text, fs=14, h=None, **kw):
    l = Label(text=text, markup=True, font_size=sp(fs), color=TEXT_LIGHT, halign="left", valign="middle", **kw)
    if h is not None:
        l.size_hint_y = None
        l.height = h
    l.bind(size=lambda w, s: setattr(w, "text_size", s))
    return l


def entry_texture(sprites, kind, icon):
    """Yaratıcı envanter girdisinin görseli (eşya ikonu, canlı karesi, NPC, nesne)."""
    t = sprites.tex
    if kind == "item":
        return sprites.icon(icon)
    if kind == "creature":
        return t.get("%s_0" % icon) or t.get(icon)
    if kind == "npc":
        from .v1043_npcs import look
        q = look(sprites, "green_forest", icon)
        return q[0] if q else t.get("npc_%s_down_0" % icon) or t.get("player_down_0")
    if kind == "obj":
        return t.get(icon) or t.get(icon + "_berries") or t.get("rock")
    return None


TAB_ICONS = {"inv": "bag", "tools": "hammer", "time": "sun2", "life": "paw", "gen": "dove"}
CAT_ICONS = {"blocks": "cube", "build": "house", "furniture": "chair", "tools": "pickaxe", "weapons": "sword",
             "armor": "helmet", "resources": "leaf", "minerals": "relic", "plants": "sprout", "farm": "seeds",
             "food": "apple", "potions": "urn", "vehicles": "wave", "special": "sparkle", "creatures": "rabbit",
             "mounts": "saddle", "npcs": "person", "nature": "pine", "structures": "flag"}
CREAM_T = (0xF6 / 255., 0xEB / 255., 0xD7 / 255., 1)
from .theme import ink as _tink  # noqa: E402  (cam ve koyu temada açık yazı)
INK_T = (0x2E / 255., 0x1C / 255., 0x0E / 255., 1)


def _glass(rgba, a=0.34):
    """Cam temada düz kahverengi kutular koyu saydam olur."""
    from .v1043_glass import is_glass
    return (0.04, 0.07, 0.12, a) if is_glass() else rgba


def _edge(rgba):
    from .v1043_glass import is_glass
    return (1, 1, 1, 0.26) if is_glass() else rgba


def _rect_bg(w, rgba, border=None):
    rgba, border = _glass(rgba), border and _edge(border)
    with w.canvas.before:
        Color(*rgba)
        r = Rectangle()
        if border:
            Color(*border)
            from kivy.graphics import Line
            ln = Line(width=1.2)
    def upd(*a):
        r.pos, r.size = w.pos, w.size
        if border:
            ln.rectangle = (w.x, w.y, w.width, w.height)
    w.bind(pos=upd, size=upd)
    upd()
    return w


class EntryTile(ButtonBehavior, BoxLayout):
    """Yaratıcı envanter yuvası (84×100 ref.): simge (zemin bloğunda izometrik küp) + alt yazı; seçili: altın çerçeve."""

    def __init__(self, sprites, entry, k=1.0, **kw):
        super().__init__(orientation="vertical", size_hint=(None, None), size=(84 * k, 100 * k),
                         padding=(4 * k, 6 * k, 4 * k, 2 * k), **kw)
        self.entry = entry
        key, name, kind, icon = entry
        from kivy.graphics import Line
        with self.canvas.before:
            Color(*_glass((0x3A / 255., 0x21 / 255., 0x10 / 255., 0.92), 0.42))
            self._bg = Rectangle()
            self._lc = Color(*_edge((0x9E / 255., 0x6E / 255., 0x38 / 255., 1)))
            self._ln = Line(width=1.3)
        self.bind(pos=self._upd, size=self._upd)
        if kind == "tile":
            im = block_image(icon, size_hint=(1, None), height=62 * k)
        else:
            tex = entry_texture(sprites, kind, icon)
            im = Image(texture=tex, size_hint=(1, None), height=62 * k, allow_stretch=True, keep_ratio=True)
            if tex is not None:
                tex.mag_filter = "nearest"
        self.add_widget(im)
        lb = Label(text=name, font_size=max(sp(8), (14.5 if len(name) <= 8 else 12.5) * k), bold=True, color=CREAM_T, halign="center",
                   valign="middle", shorten=True, outline_width=1, outline_color=(0.1, 0.05, 0.02, 1))
        lb.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        self.add_widget(lb)

    def set_selected(self, on):
        self._lc.rgba = (0xF5 / 255., 0xD0 / 255., 0x56 / 255., 1) if on else _edge((0x9E / 255., 0x6E / 255., 0x38 / 255., 1))
        self._ln.width = 2.4 if on else 1.3

    def _upd(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._ln.rectangle = (self.x + 1, self.y + 1, self.width - 2, self.height - 2)


class CreativePanel(ModalView):
    """v1.0.0 kullanıcı görseli + ölçü belgesi (1280×720 referans): pencere 1216×680, başlık bandı, 5 simgeli sekme;
    Envanter: arama + kategoriler | 6 sütunlu yuva ızgarası | parşömen önizleme. Araçlar: 4 sütun araç kartı,
    yarıçap satırı, 3 seçim kutusu, bildirim şeridi, fırça sertliği + Varsayılana Dön + Seçimi Onayla."""
    REF = (32, 20, 1216, 680)

    def __init__(self, screen, tab="inv", **kw):
        from kivy.core.window import Window as _W
        from kivy.graphics import BorderImage
        from kivy.uix.floatlayout import FloatLayout
        from .theme import IconButton, TITLE_FONT
        from .theme import ui_k
        k = min(_W.width / 1280.0, _W.height / 720.0) * ui_k()
        self.k = k
        super().__init__(size_hint=(None, None), size=(1216 * k, 680 * k), auto_dismiss=False, background="",
                         background_color=(0, 0, 0, 0), overlay_color=(0, 0, 0, 0.45), **kw)
        self.screen = screen
        self.game = screen.game
        root = FloatLayout()
        with root.canvas.before:
            Color(1, 1, 1, 1)
            fr = BorderImage(source=ui_path("ui_panel_wood"), border=(24, 24, 24, 24), display_border=[24 * k] * 4)
        root.bind(pos=lambda w, v: setattr(fr, "pos", w.pos), size=lambda w, v: setattr(fr, "size", w.size))
        self.add_widget(root)
        self.root_fl = root
        self._IB = IconButton
        self.place(Image(source=ui_path("ui_ic_sparkle"), allow_stretch=True), 66, 54, 48, 48)
        ban = Widget()
        self.place(ban, 434, 50, 412, 60)
        with ban.canvas:                                   # başlık levhası: koyu ahşap + bronz kenar + perçinler
            gl_ = _glass(None, 0) is not None
            Color(*((1, 1, 1, 0.0) if gl_ else (0x9E / 255., 0x6E / 255., 0x38 / 255., 1)))
            b_out = Rectangle()
            Color(*_glass((0x2E / 255., 0x1B / 255., 0x0E / 255., 1)))
            b_in = Rectangle()
            Color(*((1, 1, 1, 0.0) if gl_ else (0xC8 / 255., 0xA0 / 255., 0x60 / 255., 1)))
            rivets = [Rectangle() for _ in range(4)]

        def upd_ban(w, *a):
            b_out.pos, b_out.size = w.pos, w.size
            e = 4 * k
            b_in.pos, b_in.size = (w.x + e, w.y + e), (w.width - 2 * e, w.height - 2 * e)
            for i_, r_ in enumerate(rivets):
                r_.size = (5 * k, 5 * k)
                r_.pos = (w.x + (8 * k if i_ % 2 == 0 else w.width - 13 * k), w.y + (8 * k if i_ < 2 else w.height - 13 * k))
        ban.bind(pos=upd_ban, size=upd_ban)
        upd_ban(ban)
        self.place(Label(text="Yaratıcı Mod", font_name=TITLE_FONT, font_size=32 * k, color=(0xF4 / 255., 0xD0 / 255., 0x6F / 255., 1),
                         outline_width=2, outline_color=(0.15, 0.08, 0.03, 1)), 434, 50, 412, 60)
        from ui.sidepanel import close_button
        self.btn_close = self.place(close_button(self.dismiss), 1186, 34, 52, 52)
        self.tab_btns = {}
        for n, (tid, nm) in enumerate(TABS):              # v1.0.0.3.7 (kullanıcı): sekmeler solda, içerik sağda
            b = self.place(IconButton(TAB_ICONS[tid], nm, kind="wood"), 54, 126 + n * 66, 226, 58)
            b.bind(on_release=lambda btn, t=tid: self.show(t))
            self.tab_btns[tid] = b
        self._dyn = []
        self.cat = "blocks"
        self.query = ""
        self.sel = None
        self.msg = None
        self.show(tab)

    # ------------------------------------------------------------ yerleşim yardımcıları
    def place(self, w, x, y, ww, hh, dyn=False):
        k = self.k
        w.size_hint = (None, None)
        w.size = (ww * k, hh * k)
        w.pos_hint = {"x": (x - self.REF[0]) / float(self.REF[2]), "top": 1 - (y - self.REF[1]) / float(self.REF[3])}
        self.root_fl.add_widget(w)
        if dyn:
            self._dyn.append(w)
        return w

    # v1.0.0.3.7: içerik alanı (eskiden 54..1214 × 200..660) sağdaki sütuna taşınır: 296..1214 × 126..660
    CX0, CX1, CY0, CY1 = 54.0, 1214.0, 200.0, 660.0
    NX0, NX1, NY0, NY1 = 296.0, 1214.0, 126.0, 660.0

    def dplace(self, w, x, y, ww, hh):
        fx = (self.NX1 - self.NX0) / (self.CX1 - self.CX0)
        fy = (self.NY1 - self.NY0) / (self.CY1 - self.CY0)
        x2 = self.NX0 + (x - self.CX0) * fx
        y2 = self.NY0 + (y - self.CY0) * fy
        return self.place(w, x2, y2, ww * fx, hh * fy, dyn=True)

    def _lbl_k(self, text, fs, color=CREAM_T, halign="left", **kw):
        l = Label(text=text, markup=True, bold=True, font_size=fs * self.k, color=color, halign=halign,
                  valign="middle", **kw)
        l.bind(size=lambda w, s_: setattr(w, "text_size", s_))
        return l

    def _say(self):
        g = self.game
        if g.messages and self.msg is not None:
            self.msg.text = g.messages[-1][0]

    def show(self, tab):
        self.tab = tab
        for t, b in self.tab_btns.items():
            b.restyle("green" if t == tab else "wood")
        for w in self._dyn:
            if w.parent is not None:
                w.parent.remove_widget(w)
        self._dyn = []
        self.msg = None
        if tab in ("time", "life", "gen"):
            self.body = BoxLayout(spacing=dp(8))
            self.dplace(self.body, 66, 200, 1148, 400)
            self.msg = self.dplace(_rect_bg(self._lbl_k("", 18), (0x4A / 255., 0x2B / 255., 0x14 / 255., 0.9)),
                                   66, 612, 1148, 46)
            self.msg.padding = (dp(10), 0)
        getattr(self, "_tab_" + tab)()

    def _grid_sv(self, cols, widgets, row_h=dp(46)):
        sv = ScrollView(bar_width=dp(4))
        gl = GridLayout(cols=cols, size_hint_y=None, spacing=dp(5), padding=dp(2))
        gl.bind(minimum_height=gl.setter("height"))
        for w in widgets:
            if w.size_hint_y is not None:
                w.size_hint_y = None
                w.height = row_h
            gl.add_widget(w)
        sv.add_widget(gl)
        return sv

    def _btn(self, text, fn, style="wood", fs=13, **kw):
        b = flat_button(text, style=style, font_size=sp(fs), **kw)
        b.bind(on_release=lambda *a: (fn(), self._say()))
        return b

    # ------------------------------------------------------------ envanter
    def _tab_inv(self):
        k = self.k
        IB = self._IB
        sb = self.dplace(_rect_bg(Widget(), (0xEF / 255., 0xE3 / 255., 0xCA / 255., 1), (0x5C / 255., 0x3B / 255., 0x1E / 255., 1)),
                         62, 204, 266, 52)
        self.dplace(Image(source=ui_path("ui_ic_search"), allow_stretch=True), 72, 216, 28, 28)
        self.search = self.dplace(TextInput(text=self.query, hint_text="Ara...", multiline=False, font_size=20 * k,
                                            background_color=(0, 0, 0, 0), foreground_color=_tink(INK_T), cursor_color=_tink(INK_T),
                                            hint_text_color=_tink((0x5C / 255., 0x43 / 255., 0x28 / 255., 1)),
                                            padding=(6 * k, 12 * k)), 104, 204, 222, 52)
        self.search.bind(text=self._on_search)
        sv = ScrollView(bar_width=dp(4), do_scroll_x=False)
        gl = GridLayout(cols=1, size_hint_y=None, spacing=10 * k)
        gl.bind(minimum_height=gl.setter("height"))
        self.cat_btns = {}
        for cid, nm in CR.CATEGORIES:
            b = IB(CAT_ICONS.get(cid, "list"), nm, kind="green" if cid == self.cat and not self.query else "wood",
                   size_hint_y=None, height=66 * k)
            b.bind(on_release=lambda btn, c=cid: self._pick_cat(c))
            gl.add_widget(b)
            self.cat_btns[cid] = b
        sv.add_widget(gl)
        self.dplace(sv, 62, 272, 266, 390)
        self.grid_holder = self.dplace(_rect_bg(BoxLayout(padding=12 * k), (0x2B / 255., 0x16 / 255., 0x08 / 255., 0.55),
                                                (0x6E / 255., 0x44 / 255., 0x1E / 255., 1)), 348, 196, 606, 466)
        self.preview = self.dplace(BoxLayout(orientation="vertical", padding=(14 * k, 14 * k), spacing=6 * k),
                                   966, 196, 260, 466)
        from kivy.graphics import BorderImage
        with self.preview.canvas.before:
            Color(1, 1, 1, 1)
            pb = BorderImage(source=ui_path("ui_parchment"), border=(10, 10, 10, 10), display_border=[12 * k] * 4)
        def upd_pb(w, *a):
            pb.pos, pb.size = w.pos, w.size
        self.preview.bind(pos=upd_pb, size=upd_pb)
        upd_pb(self.preview)
        self._fill_grid()

    def _on_search(self, ti, text):
        self.query = text
        for cid, b in self.cat_btns.items():
            b.restyle("green" if cid == self.cat and not text else "wood")
        self._fill_grid()

    def _pick_cat(self, c):
        self.cat = c
        self.query = ""
        if hasattr(self, "search"):
            self.search.text = ""
        for cid, b in self.cat_btns.items():
            b.restyle("green" if cid == c else "wood")
        self._fill_grid()

    def _fill_grid(self):
        k = self.k
        self.grid_holder.clear_widgets()
        ents = CR.entries(self.cat, self.query)
        sp_ = self.screen.app.sprites
        self.tiles = []
        sv = ScrollView(bar_width=dp(4), do_scroll_x=False)
        gl = GridLayout(cols=6, size_hint_y=None, spacing=12 * k, padding=(6 * k, 4 * k))
        gl.bind(minimum_height=gl.setter("height"))
        # v1.0.0.3.8 (kullanıcı): yuvalar sıkışmasın; sütun sayısı alanın genişliğine göre (yuva 84 + aralık 12)
        gl.bind(width=lambda w_, v: setattr(w_, "cols", max(1, int((v - 12 * k + 12 * k) // (96 * k)))))
        for e in ents[:240]:
            t = EntryTile(sp_, e, k=k)
            t.bind(on_release=self._select)
            gl.add_widget(t)
            self.tiles.append(t)
        if not ents:
            gl.add_widget(self._lbl_k("Sonuç yok.", 18))
        sv.add_widget(gl)
        self.grid_holder.add_widget(sv)
        self.sel = None
        if self.tiles:
            self._select(self.tiles[0], quiet=True)
        else:
            self._fill_preview()

    def _select(self, tile, quiet=False):
        for t in self.tiles:
            t.set_selected(t is tile)
        self.sel = tile.entry
        self._fill_preview()

    def _fill_preview(self):
        k = self.k
        p = self.preview
        p.clear_widgets()
        if self.sel is None:
            p.add_widget(self._lbl_k("Bir girdi seç: önizleme burada görünür.", 16, _tink(INK_T)))
            return
        key, name, kind, icon = self.sel
        if kind == "tile":
            im = block_image(icon, size_hint_y=None, height=116 * k)
        else:
            tex = entry_texture(self.screen.app.sprites, kind, icon)
            if tex is not None:
                tex.mag_filter = "nearest"
            im = Image(texture=tex, allow_stretch=True, size_hint_y=None, height=116 * k)
        p.add_widget(im)
        p.add_widget(self._lbl_k(name, 22, _tink(INK_T), halign="center", size_hint_y=None, height=32 * k, shorten=True))
        desc = ""
        if kind == "item":
            desc = ITEMS[icon].get("desc", "")
        elif kind == "npc":
            desc = "Köy yapay zekâsını kullanır: en yakın köye kayıtlı olur, evi yerleştirdiğin yerdir."
        elif kind == "creature":
            desc = "Yerleştirdiğin canlı doğal davranışıyla yaşar."
        elif kind == "tile":
            desc = "Zemin bloğu: Alan Doldur aracıyla seçili yarıçapta uygulanır."
        else:
            desc = "Dokunduğun yere yerleştirilir."
        d = Label(text=desc, font_size=16 * k, color=_tink((0x3B / 255., 0x24 / 255., 0x12 / 255., 1)), halign="left",
                  valign="top")
        d.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        p.add_widget(d)
        self.msg = Label(text="", font_size=13 * k, color=_tink((0.45, 0.2, 0.1, 1)), size_hint_y=None, height=22 * k,
                         halign="center", valign="middle")
        self.msg.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        p.add_widget(self.msg)
        g = self.game
        IB = self._IB
        if kind == "item":
            row = BoxLayout(size_hint_y=None, height=46 * k, spacing=6 * k)
            b1 = IB("", "1 Adet Al", kind="green")
            b1.bind(on_release=lambda *a: (g.creative_take(key, 1), self._say()))
            b2 = IB("", "Yığın Al", kind="green")
            b2.bind(on_release=lambda *a: (g.creative_take(key), self._say()))
            row.add_widget(b1)
            row.add_widget(b2)
            p.add_widget(row)
        else:
            b = IB("build", "Yerleştir", kind="green", size_hint_y=None, height=46 * k)
            b.bind(on_release=lambda *a: (g.creative_take(key), self.dismiss()))
            p.add_widget(b)
        # v1.0.0.3.8 (kullanıcı): Yaratıcı envanterde çantayı ve hızlı erişimi tek dokunuşla boşaltan düğme
        clr = IB("trash", "Hepsini Sil", kind="red", size_hint_y=None, height=42 * k)
        clr.bind(on_release=lambda *a: self._clear_all())
        self.btn_clear_all = clr
        p.add_widget(clr)

    def _clear_all(self):
        g = self.game
        n = g.creative_clear_inventory()
        g.msg("Envanter boşaltıldı (%d yuva)." % n if n else "Envanter zaten boş.", 2)
        self._say()

    # ------------------------------------------------------------ araçlar
    def _tab_tools(self):
        k = self.k
        g = self.game
        IB = self._IB
        st = g._cr()
        self.pending_tool = self.__dict__.get("pending_tool") or st["tool"] or "place"
        sv = ScrollView(bar_width=dp(4), do_scroll_x=False)
        gl = GridLayout(cols=4, size_hint_y=None, spacing=(12 * k, 10 * k), padding=(0, 0, 4 * k, 0))
        gl.bind(minimum_height=gl.setter("height"))
        self.tool_btns = {}
        for tid, nm, ic, area in CR.TOOLS:
            b = IB(ic, nm, kind="green" if tid == self.pending_tool else "wood", size_hint_y=None, height=70 * k)
            b.font_scale = 1.15
            b.bind(on_release=lambda btn, t=tid: self._pick_tool(t))
            gl.add_widget(b)
            self.tool_btns[tid] = b
        sv.add_widget(gl)
        self.dplace(sv, 66, 204, 1150, 150)
        # yarıçap satırı
        self.dplace(_rect_bg(Widget(), (0x5A / 255., 0x34 / 255., 0x18 / 255., 0.45)), 66, 362, 1148, 62)
        self.radius_lbl = self.dplace(self._lbl_k("", 20), 78, 368, 300, 54)
        self.dplace(Image(source=ui_path("ui_ic_grid4"), allow_stretch=True), 330, 378, 36, 36)
        bm = self.dplace(IB("", "−", kind="wood"), 914, 370, 50, 48)
        bm.bind(on_release=lambda *a: self._radius(-1))
        self.radius_val = self.dplace(_rect_bg(self._lbl_k("", 20, halign="center"), (0x2E / 255., 0x1B / 255., 0x0E / 255., 1)),
                                      972, 370, 184, 48)
        bp = self.dplace(IB("", "+", kind="wood"), 1164, 370, 50, 48)
        bp.bind(on_release=lambda *a: self._radius(1))
        # seçim kutuları
        self.opt_btns = {}
        plants = tuple((kk, CR.nature_name(kk)) for kk in CR.NATURE_KINDS[:14])
        for n, (title, icon, items, keyname) in enumerate((("Boya / doldur zemini", "palette", CR.PAINT_TILES, "paint"),
                                                           ("Biyom", "globe", CR.PAINT_BIOMES, "biome"),
                                                           ("Bitki", "sprout", plants, "plant"))):
            x0 = 66 + n * 388
            self.dplace(_rect_bg(Widget(), (0x5A / 255., 0x34 / 255., 0x18 / 255., 0.45), (0x3B / 255., 0x20 / 255., 0x0B / 255., 1)),
                        x0, 434, 374, 106)
            self.dplace(Image(source=ui_path("ui_ic_" + icon), allow_stretch=True), x0 + 10, 440, 24, 24)
            self.dplace(self._lbl_k(title, 17), x0 + 40, 438, 320, 30)
            osv = ScrollView(do_scroll_y=False, bar_width=dp(3))
            row = GridLayout(rows=1, size_hint_x=None, spacing=10 * k)
            row.bind(minimum_width=row.setter("width"))
            for v, nm in items:
                b = IB("", nm, kind="green" if st[keyname] == v else "wood", size_hint_x=None, width=170 * k)
                b.bind(on_release=lambda btn, kk=keyname, val=v: self._opt(kk, val))
                row.add_widget(b)
                self.opt_btns[(keyname, v)] = b
            osv.add_widget(row)
            self.dplace(osv, x0 + 12, 472, 352, 58)
        # bildirim şeridi
        self.msg = self.dplace(_rect_bg(self._lbl_k("", 18), (0x4A / 255., 0x2B / 255., 0x14 / 255., 0.9)), 66, 550, 1148, 46)
        self.msg.padding = (12 * k, 0)
        self._say()
        # alt çubuk: fırça sertliği
        from kivy.uix.slider import Slider
        self.hard_lbl = self.dplace(self._lbl_k("", 18), 66, 620, 190, 40)
        self.slider = self.dplace(Slider(min=10, max=100, step=5, value=st.get("hardness", 100),
                                         value_track=True, value_track_color=(0xE6 / 255., 0xB8 / 255., 0x3A / 255., 1),
                                         cursor_size=(22 * k, 22 * k)), 262, 620, 250, 40)
        self.slider.bind(value=lambda s_, v: self._hard(int(v), from_slider=True))
        hm = self.dplace(IB("", "−", kind="wood"), 526, 616, 48, 48)
        hm.bind(on_release=lambda *a: self._hard(self.game._cr().get("hardness", 100) - 10))
        self.hard_val = self.dplace(_rect_bg(self._lbl_k("", 18, halign="center"), (0x2E / 255., 0x1B / 255., 0x0E / 255., 1)),
                                    582, 616, 86, 48)
        hp = self.dplace(IB("", "+", kind="wood"), 676, 616, 48, 48)
        hp.bind(on_release=lambda *a: self._hard(self.game._cr().get("hardness", 100) + 10))
        self.btn_defaults = self.dplace(IB("reload", "Varsayılana Dön", kind="wood"), 812, 616, 196, 48)
        self.btn_defaults.bind(on_release=lambda *a: self._defaults())
        self.btn_confirm = self.dplace(IB("check", "Seçimi Onayla", kind="green"), 1020, 616, 194, 48)
        self.btn_confirm.bind(on_release=lambda *a: self._use_tool(self.pending_tool))
        self._refresh_tools()

    def _refresh_tools(self):
        st = self.game._cr()
        r = st["radius"]
        self.radius_lbl.text = "Alan yarıçapı: %d (%d×%d)" % (r, 2 * r + 1, 2 * r + 1)
        self.radius_val.text = "%d (%d×%d)" % (r, 2 * r + 1, 2 * r + 1)
        h = st.get("hardness", 100)
        self.hard_lbl.text = "Fırça Sertliği: %%%d" % h
        self.hard_val.text = "%%%d" % h
        for tid, b in self.tool_btns.items():
            b.restyle("green" if tid == self.pending_tool else "wood")
        for (kk, v), b in self.opt_btns.items():
            b.restyle("green" if st[kk] == v else "wood")

    def _pick_tool(self, t):
        self.pending_tool = t
        self._refresh_tools()

    def _radius(self, d):
        st = self.game._cr()
        self.game.creative_set_tool(st["tool"], radius=st["radius"] + d)
        self._refresh_tools()

    def _hard(self, v, from_slider=False):
        st = self.game.creative_set_tool(self.game._cr()["tool"], hardness=v)
        if not from_slider and abs(self.slider.value - st["hardness"]) > 0.5:
            self.slider.value = st["hardness"]
        self._refresh_tools()

    def _opt(self, key, val):
        self.game.creative_set_tool(self.game._cr()["tool"], **{key: val})
        self._refresh_tools()

    def _defaults(self):
        self.game.creative_defaults()
        self.slider.value = 100
        self.pending_tool = "place"
        self._refresh_tools()

    def _use_tool(self, t):
        g = self.game
        g.creative_set_tool(t)
        g._cr()["clip"] = None
        if t != "place":
            g._cr()["pick"] = None
        self.screen.close_all43()

    def _tab_time(self):
        g = self.game
        col = BoxLayout(orientation="vertical", spacing=dp(6))
        col.add_widget(_lbl("[b]Zaman[/b]  (şimdi: %02d:%02d%s)" % (int(g.time * 24), int(g.time * 1440) % 60,
                                                                  ", durdurulmuş" if getattr(g, "time_frozen", False)
                                                                  else ""), 14, dp(26)))
        tb = [self._btn(nm, lambda k=k: (g.creative_set_time(k), self.show("time")))
              for k, nm in (("morning", "Sabah"), ("noon", "Öğlen"), ("evening", "Akşam"), ("night", "Gece"),
                            ("freeze", "Zamanı Durdur"), ("normal", "Normal Akış"))]
        col.add_widget(self._grid_sv(3, tb, dp(46)))
        cur = getattr(g, "weather_override", None)
        col.add_widget(_lbl("[b]Hava[/b]  (seçili: %s)" % dict(CR.WEATHER_PRESETS).get(cur, "?"), 14, dp(26)))
        wb = []
        for wid, nm in CR.WEATHER_PRESETS:
            b = flat_button(nm, style="green" if cur == wid else "wood", font_size=sp(13))
            b.bind(on_release=lambda btn, w=wid: (g.creative_set_weather(w), self.show("time")))
            wb.append(b)
        col.add_widget(self._grid_sv(4, wb, dp(46)))
        self.body.add_widget(col)

    # ------------------------------------------------------------ canlılar ve NPC'ler
    def _nearby(self):
        g = self.game
        p = g.player
        r2 = (14 * TILE) ** 2
        an = [a for a in g.animals.animals if (a.x - p.x) ** 2 + (a.y - p.y) ** 2 < r2]
        npcs = [n for n in g.npcs.values() if (n.x - p.x) ** 2 + (n.y - p.y) ** 2 < r2]
        an.sort(key=lambda a: (a.x - p.x) ** 2 + (a.y - p.y) ** 2)
        npcs.sort(key=lambda a: (a.x - p.x) ** 2 + (a.y - p.y) ** 2)
        return an[:20], npcs[:12]

    def _tab_life(self):
        g = self.game
        p = g.player
        an, npcs = self._nearby()
        rows = []
        for a in an:
            row = BoxLayout(spacing=dp(4))
            row.add_widget(_lbl("%s%s" % (a.spec.get("name", a.kind), " (evcil)" if a.pet else ""), 13))
            row.add_widget(self._btn("Evcilleştir", lambda a=a: (g.creative_tame(a), self.show("life")),
                                     size_hint_x=0.5))
            row.add_widget(self._btn("Yanıma Getir", lambda a=a: g.creative_move_entity(a, p.x + TILE, p.y),
                                     size_hint_x=0.5))
            row.add_widget(self._btn("Kaldır", lambda a=a: (g.creative_remove_creature(a), self.show("life")),
                                     style="red", size_hint_x=0.4))
            rows.append(row)
        for n in npcs:
            row = BoxLayout(spacing=dp(4))
            pr = PROFS.get(n.d.get("prof"), {})
            row.add_widget(_lbl("%s — %s" % (n.d.get("name", "NPC"), pr.get("name", n.d.get("prof"))), 13))
            row.add_widget(self._btn("Meslek", lambda n=n: self._prof_menu(n), size_hint_x=0.5))
            row.add_widget(self._btn("Yanıma Getir", lambda n=n: g.creative_move_entity(n, p.x + TILE, p.y),
                                     size_hint_x=0.5))
            row.add_widget(self._btn("Kaldır", lambda n=n: (g.creative_remove_npc(n), self.show("life")),
                                     style="red", size_hint_x=0.4))
            rows.append(row)
        col = BoxLayout(orientation="vertical", spacing=dp(4))
        col.add_widget(_lbl("Yakındaki canlılar ve NPC'ler. Yeni canlı ya da NPC eklemek için Envanter > Canlılar / "
                            "Binekler / NPC'ler.", 12, dp(36)))
        if not rows:
            rows.append(_lbl("Yakında canlı ya da NPC yok.", 14))
        col.add_widget(self._grid_sv(1, rows, dp(44)))
        self.body.add_widget(col)

    def _prof_menu(self, npc):
        g = self.game
        self.body.clear_widgets()
        col = BoxLayout(orientation="vertical", spacing=dp(4))
        col.add_widget(_lbl("[b]%s[/b] için yeni meslek seç:" % npc.d.get("name", "NPC"), 14, dp(26)))
        bs = [self._btn(p.get("name", k), lambda k=k: (g.creative_set_profession(npc, k), self.show("life")))
              for k, p in PROFS.items()]
        bs.append(self._btn("Geri", lambda: self.show("life"), style="red"))
        col.add_widget(self._grid_sv(3, bs, dp(46)))
        self.body.add_widget(col)

    # ------------------------------------------------------------ uçuş ve geçmiş
    def _tab_gen(self):
        g = self.game
        st = g._cr()
        col = BoxLayout(orientation="vertical", spacing=dp(8), padding=(dp(40), dp(10)))
        col.add_widget(self._btn("Uçuşu Kapat" if getattr(g, "fly", False) else "Uçuşu Aç (hızlı hareket)",
                                 lambda: (g.creative_toggle_fly(), self.show("gen")),
                                 style="green" if getattr(g, "fly", False) else "wood", size_hint_y=None,
                                 height=dp(50)))
        col.add_widget(_lbl("Uçarken engellerin ve suyun üstünden 2,2 kat hızla geçersin.", 12, dp(24)))
        col.add_widget(_lbl("[b]Geçmiş[/b]: geri alınabilir %d işlem, yinelenebilir %d işlem (en fazla %d)."
                            % (len(st["undo"]), len(st["redo"]), CR.HISTORY_LIMIT), 14, dp(30)))
        r = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        r.add_widget(self._btn("Geri Al", lambda: (g.creative_undo(), self.show("gen"))))
        r.add_widget(self._btn("Yinele", lambda: (g.creative_redo(), self.show("gen"))))
        col.add_widget(r)
        col.add_widget(Widget())
        self.body.add_widget(col)


class ConfirmBox(BasePanel):
    def __init__(self, screen, text, on_yes, **kw):
        kw.setdefault("size_hint", (0.5, 0.42))
        super().__init__(screen, **kw)
        self.root_box.add_widget(_lbl(text, 15))
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        y = flat_button("Evet", style="green")
        y.bind(on_release=lambda *a: (self.dismiss(), on_yes()))
        n = flat_button("Vazgeç", style="red")
        n.bind(on_release=lambda *a: self.dismiss())
        row.add_widget(y)
        row.add_widget(n)
        self.root_box.add_widget(row)


class CreativeToolBar(FloatLayout):
    """v1.0.0 (kullanıcı görseli): hızlı erişim çubuğunun hemen üstünde küçük araç çubuğu; hızlı erişim görünür kalır.
    Düzen Ayarlar'dan: tek sıra ya da 2×3 ızgara. Düğmeler oyun içi düğme gösterimine uyar (simge / simge+yazı / yazı).
    Dünyaya dokunmak ya da Vur aracı uygular."""
    KEYS = ("tool", "minus", "plus", "undo", "redo", "done")
    GRID = (("redo", "done", "minus"), ("undo", "tool", "plus"))      # görseldeki 2×3 düzen (üst, alt sıra)

    def __init__(self, screen, **kw):
        super().__init__(size_hint=(None, None), **kw)
        from .hud import panel_bg
        from .theme import IconButton
        self.screen = screen
        panel_bg(self, "ui_panel_dark", border=(24, 24, 24, 24))
        self.btns = {}
        for k, icon, txt, kind in (("tool", "drop", "", "wood"), ("minus", "zoomout", "−", "wood"),
                                   ("plus", "zoomin", "+", "wood"), ("undo", "back", "Geri Al", "wood"),
                                   ("redo", "reload", "Yinele", "wood"), ("done", "check", "Bitir", "red")):
            b = IconButton(icon, txt, kind=kind, size_hint=(None, None))
            b.bind(on_release=lambda btn, k_=k: self._do(k_))
            self.add_widget(b)
            self.btns[k] = b
        self.lbl = self.btns["tool"].lbl
        self.layout = None

    def _do(self, k):
        g = self.screen.game
        if g is None:
            return
        st = g._cr()
        if k == "minus":
            g.creative_set_tool(st["tool"], radius=st["radius"] - 1)
        elif k == "plus":
            g.creative_set_tool(st["tool"], radius=st["radius"] + 1)
        elif k == "undo":
            g.creative_undo()
        elif k == "redo":
            g.creative_redo()
        elif k == "done":
            st["tool"] = None
            st["pick"] = None
            st["clip"] = None
        elif k == "tool":
            self.screen.open_creative("tools")
        self.refresh()

    def refresh(self):
        g = self.screen.game
        if g is None:
            return
        st = g._cr()
        tool = st["tool"]
        tinfo = {t[0]: t for t in CR.TOOLS}.get(tool)
        nm = tinfo[1] if tinfo else ""
        if tool == "place" and st.get("pick"):
            if st.get("_pick_name", (None,))[0] != st["pick"]:
                st["_pick_name"] = (st["pick"], CR.entry_name(st["pick"]))
            nm = st["_pick_name"][1]
        if tool in ("move", "copy"):
            nm += ": hedef" if st.get("clip") else ": nesne seç"
        area = CR.TOOL_AREA.get(tool)
        b = self.btns["tool"]
        b.icon = tinfo[2] if tinfo else "build"
        b.text = "%s%s" % (nm, (" r=%d" % st["radius"]) if area else "")
        for k in ("minus", "plus"):
            self.btns[k].disabled = not area
            self.btns[k].opacity = 1 if area else 0.45
        style = self.screen.app.settings.get("button_style", "both")
        for k, w in self.btns.items():
            w.set_show("both" if k == "tool" and style == "icon" else style)

    # v1.0.0 kullanıcının ölçü belgesi (1280×720 referans): tek sıra 592×66 çerçeve, düğmeler 134/52/52/102/102/90 ×
    # 50, aralık 8, hızlı erişimle arası ~30; ızgara 388×118, sütunlar 116/172/64, satır 46, aralık 8, arası ~12.
    ROW_W = {"tool": 134, "minus": 52, "plus": 52, "undo": 102, "redo": 102, "done": 90}
    GRID_W = (116, 172, 64)

    def place_on(self, W, H, hotbar=None):
        """Hızlı erişim çubuğunun üstünde, ekranın ortasında (ölçüler ekran yüksekliğiyle orantılı)."""
        self.layout = self.screen.app.settings.get("creative_bar", "row")
        k = H / 720.0
        hb_top = hotbar.top if hotbar is not None and hotbar.height > 10 else H * 0.1
        gap, pad = 8 * k, 8 * k
        if self.layout == "grid":
            bh = 46 * k
            fw = sum(self.GRID_W) * k + 2 * gap + 2 * pad
            fw = min(fw, W - dp(8))
            sc = (fw - 2 * gap - 2 * pad) / (sum(self.GRID_W) * k)
            self.size = (fw, 2 * bh + gap + 2 * pad)
            self.pos = (W / 2.0 - fw / 2.0, hb_top + 12 * k)
            use = getattr(self.screen, "controls", {}).get("use")
            if use is not None and use.opacity > 0 and use.x > W * 0.4 and (self.x + self.width) > use.x - 8 * k:
                self.x = max(dp(4), use.x - 8 * k - self.width)
            for r, row in enumerate(self.GRID):
                x = self.x + pad
                for c, key in enumerate(row):
                    b = self.btns[key]
                    b.size = (self.GRID_W[c] * k * sc, bh)
                    b.pos = (x, (self.y + self.height) - pad - (r + 1) * bh - r * gap)
                    x += b.width + gap
        else:
            bh = 50 * k
            fw = sum(self.ROW_W.values()) * k + 5 * gap + 2 * pad
            fw = min(fw, W - dp(8))
            sc = (fw - 5 * gap - 2 * pad) / (sum(self.ROW_W.values()) * k)
            self.size = (fw, bh + 2 * pad)
            self.pos = (W / 2.0 - fw / 2.0, hb_top + 30 * k)
            use = getattr(self.screen, "controls", {}).get("use")
            if use is not None and use.opacity > 0 and use.x > W * 0.4 and (self.x + self.width) > use.x - 8 * k:
                self.x = max(dp(4), use.x - 8 * k - self.width)        # "Kullan" düğmesinin üstüne binmez
            x = self.x + pad
            for key in self.KEYS:
                b = self.btns[key]
                b.size = (self.ROW_W[key] * k * sc, bh)
                b.pos = (x, self.y + pad)
                x += b.width + gap
