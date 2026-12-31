"""v0.5.1 üretim tarayıcısı: arama kutusu, kategori sekmeleri, tarif listesi ve ayrıntı kutusu.
Çantanın sağ tarafında (kısa hâli) ve ayrıntılı Üretim penceresinde (kuyruk + istasyon süzgeci) kullanılır."""

from .i18n import fold
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from game.v1037.fixes import need_name
from game.items import ITEMS
from game.recipes import STATIONS, MAX_QUEUE
from .hud import flat_button, panel_bg, TEXT_LIGHT
from .sprites import ui_path

GOLD = (1.0, 0.86, 0.45, 1)
CATS = (("all", "Tümü", "list"), ("tool", "Aletler", "pick"), ("weapon", "Silah", "sword"),
        ("armor", "Zırh", "helmet"), ("build", "Yapı", "house"), ("material", "Malzeme", "leaf"))


# v0.5.1 ayrıntılı Üretim penceresi (referans görsel): daha çok sekme
STRUCT = {"wood_floor", "wood_wall", "wood_door", "wood_roof", "wood_fence", "stone_floor", "stone_wall",
          "mech_door", "rail", "rail_stop", "pressure_plate", "spike_trap", "bear_trap", "elevator", "tp_station", "farmland",
          "cargo_platform", "cargo_wagon",
          "crane", "moss_filter", "reed_filter", "charcoal_filter", "block_wall", "wood_window", "wood_pillar", "wood_step",
          "garden_gate", "support_beam", "ladder"}
from game.v1043.mech_data import DEV as _MECH43  # noqa: E402

from game.v1043.ruins43 import RB as _RB43  # noqa: E402
STRUCT |= {i for i, (p, _b) in _RB43.items() if p in ("wall", "corner", "low", "floor", "pillar", "pillar_low", "barkwall", "stemwall",
                                                    "rockwall", "crystwall", "columns", "arch", "spire")}
STRUCT |= {k for k, v in _MECH43.items() if v[5]["g"] != "home"} | {"blast_door", "beehive", "scarecrow"}
CATS_FULL = (("all", "Tümü", "list"), ("tool", "Aletler", "pickaxe"), ("weapon", "Silah", "sword"),
             ("armor", "Zırh", "helmet"), ("accessory", "Aksesuar", "medal"), ("build", "Yapı", "house"),
             ("furniture", "Mobilya", "chair"), ("station", "İstasyon", "anvil"), ("food", "Yiyecek", "food"),
             ("medical", "Şifa", "heart"), ("material", "Malzeme", "leaf"), ("other", "Diğer", "grid4"))


# 1.0.0.4.3 Marangoz Tezgâhı: yapı, mobilya, sandık ve araç
CATS_CARP = (("all", "Tümü", "list"), ("build", "Yapı", "house"), ("furniture", "Mobilya", "chair"),
             ("chest", "Sandık", "chest"), ("vehicle", "Araç", "ride"))


def recipe_cat_carp(r):
    b = r["out"].partition("__")[0]
    if b == "chest" or b.endswith("_chest"):
        return "chest"
    if b in ("raft", "boat", "minecart", "cargo_wagon", "hand_cart", "cargo_cart", "horse_cart", "caravan_wagon") or \
            b.startswith("veh_"):
        return "vehicle"
    return "build" if b in STRUCT else "furniture"


def recipe_cat_full(r):
    it = r["out"]
    c = ITEMS[it].get("cat")
    if c == "tool":
        return "tool"
    if c == "weapon":
        return "weapon"
    if c == "armor":
        return "armor"
    if c == "accessory":
        return "accessory"
    if c == "placeable":
        if it in STATIONS:
            return "station"
        return "build" if it in STRUCT or ITEMS[it].get("place") in STRUCT else "furniture"
    if c in ("food", "drink"):
        return "food"
    if c == "medical":
        return "medical"
    if c in ("resource", "material"):
        return "material"
    return "other"


def recipe_cat(r):
    c = ITEMS[r["out"]]["cat"]
    if c == "tool":
        return "tool"
    if c == "weapon":
        return "weapon"
    if c in ("armor", "accessory"):
        return "armor"
    if c == "placeable":
        return "build"
    return "material"                      # malzeme, yiyecek, iksir ve diğerleri


def search_input(hint="Ara..."):
    ti = TextInput(hint_text=hint, multiline=False, font_size=sp(15), padding=(dp(36), dp(9), dp(10), dp(6)),
                   background_normal=ui_path("ui_input"), background_active=ui_path("ui_input"),
                   border=(12, 12, 12, 12), foreground_color=(0.96, 0.91, 0.8, 1),
                   hint_text_color=(0.74, 0.66, 0.52, 1), cursor_color=(1, 0.85, 0.4, 1), write_tab=False,
                   size_hint_y=None, height=dp(40))
    with ti.canvas.after:
        Color(1, 1, 1, 0.9)
        r = Rectangle(source=ui_path("ui_ic_search"))

    def upd(*a):
        s = min(dp(22), ti.height * 0.5)
        r.size = (s, s)
        r.pos = (ti.x + ti.height * 0.3, (ti.y + ti.height / 2.0) - s / 2)
    ti.bind(pos=upd, size=upd)
    return ti


def own_hint(ti):
    """Kivy TextInput'un ipucu yazısı bazı boyut değişimlerinden sonra kutunun dışına kayıyor. İpucu kendimiz
    çizilir: kutunun solunda, dikeyde ortalı; yazı girilince gizlenir."""
    from kivy.core.text import Label as CoreLabel
    hint = ti.hint_text
    if not hint or getattr(ti, "_own_hint", False):
        return
    ti._own_hint = True
    ti.hint_text = ""
    with ti.canvas.after:
        c = Color(0.79, 0.70, 0.58, 1)
        r = Rectangle()

    def upd(*a):
        fs = max(6, ti.font_size)
        lab = CoreLabel(text=hint, font_size=fs)
        lab.refresh()
        tex = lab.texture
        from .theme import MUTED
        c.rgb = MUTED[:3]
        r.texture = tex
        r.size = tex.size
        r.pos = (ti.x + ti.padding[0], (ti.y + ti.height / 2.0) - tex.size[1] / 2.0)
        c.a = 0 if ti.text else 1
    ti.bind(pos=upd, size=upd, text=upd, font_size=upd, padding=upd)
    upd()


def refresh_input(ti):
    """Kivy TextInput boyut/dolgu değişince ipucu yazısını eski yerinde bırakabiliyor (kutunun üstünde görünür):
    ipucu kendimiz çizilir ve kaydırma payı sıfırlanır."""
    from kivy.clock import Clock as _Ck
    own_hint(ti)

    def go(dt):
        for name in ("_trigger_refresh_text", "_trigger_update_graphics"):
            f = getattr(ti, name, None)
            if f:
                f()
        ti.scroll_y = 0                     # yükseklik küçülünce eski kaydırma payı yazıyı kutunun üstüne itiyordu
        ti.scroll_x = 0
    _Ck.schedule_once(go, 0)
    _Ck.schedule_once(go, 0.3)


class IconTab(ButtonBehavior, Widget):
    """Simgeli sekme: üstte simge, altta yazı (görsel 1'deki üretim sekmeleri)."""

    def __init__(self, icon, text, **kw):
        super().__init__(**kw)
        from kivy.graphics import BorderImage
        with self.canvas:
            Color(1, 1, 1, 1)
            self._bg = BorderImage(source=ui_path("ui_btn_wood"), border=(12, 12, 12, 12),
                                   display_border=[dp(7)] * 4)
            Color(1, 1, 1, 1)
            self._ic = Rectangle(source=ui_path("ui_ic_" + icon))
        self.lbl = Label(text=text, bold=True, color=TEXT_LIGHT, outline_width=1, outline_color=(0, 0, 0, 1),
                         halign="center", valign="middle")
        self.add_widget(self.lbl)
        self.bind(pos=self._lay, size=self._lay)

    def set_on(self, on):
        self._bg.source = ui_path("ui_btn" if on else "ui_btn_wood")

    def _lay(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        if getattr(self, "side", False):                 # v1.0.0.3.8 sol sütun: simge solda, yazı sağında
            s = min(self.height * 0.62, dp(30))
            self._ic.size = (s, s)
            self._ic.pos = (self.x + s * 0.35, (self.y + self.height / 2.0) - s / 2)
            self.lbl.pos = (self.x + s * 1.6, self.y)
            self.lbl.size = (self.width - s * 1.8, self.height)
            self.lbl.halign = "left"
            self.lbl.text_size = self.lbl.size
            fs = getattr(self, "fs", None)
            self.lbl.font_size = fs if fs else sp(13)
            return
        s = min(self.height * 0.42, self.width * 0.5, dp(26))
        self._ic.size = (s, s)
        self._ic.pos = ((self.x + self.width / 2.0) - s / 2, (self.y + self.height) - s - dp(5))
        self.lbl.pos = (self.x, self.y + dp(2))
        self.lbl.size = (self.width, self.height - s - dp(6))
        self.lbl.text_size = self.lbl.size
        fs = getattr(self, "fs", None)
        self.lbl.font_size = fs if fs else max(sp(10), min(sp(13), self.width / 6.0))


class AltButton(ButtonBehavior, Widget):
    """Tarif seçme düğmesi: malzemelerin simgeleri yan yana."""

    def __init__(self, sprites, needs, on, ok, **kw):
        super().__init__(**kw)
        from kivy.graphics import BorderImage
        with self.canvas:
            Color(1, 1, 1, 1)
            self._bg = BorderImage(source=ui_path("ui_btn" if on else "ui_btn_wood"), border=(12, 12, 12, 12),
                                   display_border=[dp(6)] * 4)
            Color(1, 1, 1, 1 if ok else 0.6)
            self._ic = [Rectangle(texture=sprites.icon(i)) for i in needs]
        self.bind(pos=self._lay, size=self._lay)

    def _lay(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        n = len(self._ic)
        s = min(self.height * 0.68, (self.width - dp(8)) / max(1, n))
        x = (self.x + self.width / 2.0) - s * n / 2.0
        for r in self._ic:
            r.size, r.pos = (s, s), (x, (self.y + self.height / 2.0) - s / 2.0)
            x += s


def gkey(r):
    """Listede tek satırda toplanan tarifler: aynı ürün ya da aynı yapı parçasının biyom çeşitleri."""
    return r.get("grp") or r["out"]


def row_name(r):
    n = ITEMS[r["out"]]["name"]
    return n[:-len(r["grp_b"]) - 3] if r.get("grp") else n


ROWS_NOW = 14


class RecipeRow(ButtonBehavior, BoxLayout):
    def __init__(self, browser, r, status, **kw):
        k = getattr(browser, "row_k", None)
        super().__init__(size_hint_y=None, height=54 * k if k else dp(48), spacing=dp(6), padding=(dp(4), dp(3)),
                         **kw)
        self.r = r
        self.browser = browser
        with self.canvas.before:
            self._c = Color(1, 1, 1, 0)
            self._bgr = Rectangle()
        self.bind(pos=self._u, size=self._u)
        isz = 40 * k if k else dp(32)
        tex = browser.sprites.icon(r["out"])
        ic = Image(texture=tex, size_hint_x=None, width=isz + dp(8), fit_mode="contain",
                   color=(1, 1, 1, 1 if status == "ok" else 0.55))
        self.add_widget(ic)
        info = ITEMS[r["out"]]
        g = browser.game
        parts = []
        for it, n in list(r["needs"].items())[:2]:
            have = g.inventory.count(it)
            parts.append("[color=%s]%s: %d/%d[/color]" % ("bfe8a8" if have >= n else "ffa090", need_name(it),
                                                          have, n))
        more = "…" if len(r["needs"]) > 2 else ""
        col = BoxLayout(orientation="vertical", padding=(0, dp(2)))
        nm = Label(text="[b]%s[/b]%s" % (row_name(r), (" x%d" % r["n"]) if r["n"] > 1 else ""), markup=True,
                   font_size=18 * k if k else sp(15), halign="left", valign="bottom", shorten=True,
                   color=TEXT_LIGHT if status == "ok" else (0.8, 0.76, 0.68, 1))
        nm.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        sb = Label(text=", ".join(parts) + more, markup=True, font_size=14 * k if k else sp(12), halign="left",
                   valign="top", shorten=True, shorten_from="right", color=(0.86, 0.8, 0.68, 1))
        sb.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        col.add_widget(nm)
        col.add_widget(sb)
        self.add_widget(col)

    def add_alts(self, n):
        k = getattr(self.browser, "row_k", None)
        self.add_widget(Label(text="%d biyom" % n if self.r.get("grp") else "%d tarif" % n, font_size=13 * k if k else sp(11), size_hint_x=None,
                              width=56 * k if k else dp(48), color=(0.86, 0.8, 0.68, 1)))

    def _u(self, *a):
        self._bgr.pos, self._bgr.size = self.pos, self.size

    def mark(self, on):
        self._c.rgba = (1, 0.85, 0.45, 0.22) if on else (1, 1, 1, 0)

    def on_release(self):
        self.browser.select(self.r["id"])


class CraftBrowser(BoxLayout):
    """Arama + kategori + liste + ayrıntı. extra_filter: (ad, işlev) çifti listesi (ör. istasyon)."""

    def __init__(self, panel, compact=False, station=None, cats=None, **kw):
        super().__init__(orientation="vertical", spacing=dp(5), **kw)
        self.cats = cats or CATS
        self.cat_fn = recipe_cat_full if cats is not None else recipe_cat
        self.panel = panel
        self.game = panel.game
        self.sprites = panel.screen.sprites
        self.station = station
        self.compact = compact
        self.craft_count = 1
        self.cat = "all"
        self.only_ok = False
        self.sel = None
        self.search = search_input("Ara...")
        self.search.bind(text=lambda *a: self.refresh())
        top = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
        top.add_widget(self.search)
        self.ok_btn = flat_button("Yapılabilir", style="wood", font_size=sp(12), size_hint_x=None, width=dp(96))
        self.ok_btn.bind(on_release=lambda *a: self._toggle_ok())
        if not compact:
            top.add_widget(self.ok_btn)
        self.add_widget(top)
        self._top = top
        self._gap = Widget(size_hint_y=None, height=dp(6))
        self.add_widget(self._gap)
        tabs = GridLayout(rows=1, spacing=dp(3), size_hint_y=None, height=dp(52))
        self._tabs = tabs
        self.tabs = {}
        for key, name, icon in self.cats:
            t = IconTab(icon, name)
            t.bind(on_release=lambda b, k=key: self.set_cat(k))
            tabs.add_widget(t)
            self.tabs[key] = t
        self.add_widget(tabs)
        body = BoxLayout(spacing=dp(6))
        self._body = body
        self._k = None
        lbox = BoxLayout(padding=(0, dp(5)))      # kayan satırlar kutunun çizgisine binmesin
        self._lbox = lbox
        panel_bg(lbox, "ui_panel_dark")
        sv = self._sv = ScrollView(do_scroll_x=False, bar_width=dp(4))
        self.list = GridLayout(cols=1, spacing=dp(2), size_hint_y=None, padding=(dp(6), dp(1)))
        self.list.bind(minimum_height=self.list.setter("height"))
        sv.add_widget(self.list)
        lbox.add_widget(sv)
        body.add_widget(lbox)
        dbox = BoxLayout(orientation="vertical", size_hint_x=0.46, padding=(dp(10), dp(8)), spacing=dp(4))
        panel_bg(dbox, "ui_panel_dark")
        self._dbox = dbox
        dt = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
        self._dt = dt
        self.d_icon = Image(size_hint_x=None, width=dp(40), fit_mode="contain")
        dt.add_widget(self.d_icon)
        self._title_fs = sp(16)
        self.d_title = Label(markup=True, font_size=sp(16), color=TEXT_LIGHT, halign="left", valign="middle")
        self.d_title.bind(size=lambda l, s_: setattr(l, "text_size", (s_[0], None)))
        self.d_title.bind(texture_size=self._fit_title)      # uzun ad üç satıra taşınca ilk satırı kesiliyordu
        dt.add_widget(self.d_title)
        dbox.add_widget(dt)
        self.d_desc = Label(markup=True, font_size=sp(13), color=(0.86, 0.8, 0.68, 1), halign="left",
                            valign="top", size_hint_y=None, height=dp(48))
        self.d_desc.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        dbox.add_widget(self.d_desc)
        self.alts, self.alt_btns = {}, {}
        self.alt_box = GridLayout(cols=3, spacing=dp(4), size_hint_y=None, height=0)
        dbox.add_widget(self.alt_box)
        self.d_needs = GridLayout(cols=1, spacing=dp(2), size_hint_y=None)
        self.d_needs.bind(minimum_height=self.d_needs.setter("height"))
        dbox.add_widget(self.d_needs)
        self.d_text = Label(markup=True, font_size=sp(12), color=TEXT_LIGHT, halign="left", valign="top")
        self.d_text.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        dbox.add_widget(self.d_text)
        self.btn_make = flat_button("Üret", font_size=sp(16), size_hint_y=None, height=dp(42))
        self.btn_make.bind(on_release=lambda *a: self.make())
        # v1.0.0.3.4: adet satırı kendi satırında, Üret v1.0.0.3'teki gibi tam genişlikte altında.
        # (Sabit dp genişlikler dar ayrıntı kutusunda Üret düğmesini kutunun dışına itiyordu.)
        # v1.0.0.3.4: çantada üretim kuyruğu kartın içinde (simgeler + kalan süre)
        self.q_row = BoxLayout(size_hint_y=None, height=dp(28), spacing=dp(3))
        if compact:
            dbox.add_widget(self.q_row)
        self.count_row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        self.btn_count_down = flat_button("−", style="green", size_hint_x=0.26)   # referans: yeşil −/+
        self.count_label = Label(text="1x", color=TEXT_LIGHT, bold=True, size_hint_x=0.48)
        with self.count_label.canvas.before:
            from ui.v1043_glass import is_glass
            Color(*((0, 0, 0, 0.32) if is_glass() else (0.16, 0.09, 0.04, 0.9)))
            self._cnt_bg = Rectangle()
        self.count_label.bind(pos=lambda w, v: setattr(self._cnt_bg, "pos", (w.x + dp(3), w.y)),
                              size=lambda w, v: setattr(self._cnt_bg, "size", (w.width - dp(6), w.height)))
        self.btn_count_up = flat_button("+", style="green", size_hint_x=0.26)
        self.btn_count_down.bind(on_release=lambda *a: self._set_count(self.craft_count - 1))
        self.btn_count_up.bind(on_release=lambda *a: self._set_count(self.craft_count + 1))
        self.count_row.add_widget(self.btn_count_down)
        self.count_row.add_widget(self.count_label)
        self.count_row.add_widget(self.btn_count_up)
        dbox.add_widget(self.count_row)
        dbox.add_widget(self.btn_make)
        body.add_widget(dbox)
        self.add_widget(body)
        self.rows = {}
        self.refresh()

    def _fit_title(self, l, ts):
        if l.height > 1 and ts[1] > l.height * 1.08 and l.font_size > sp(9):
            l.font_size = max(sp(9), l.font_size * 0.88)

    # ------------------------------------------------------------------
    def apply_scale(self, k):
        """Çantadaki tasarım ölçüsü (görsel 1, 463×468 piksel): arama 44, boşluk 18, sekmeler 72, liste 230 +
        ayrıntı 218 genişlik; yazılar aynı ölçekle."""
        if self._k == round(k, 3):
            return
        self._k = round(k, 3)
        self.spacing = 6 * k
        self._top.height = 44 * k
        self.search.height = 44 * k
        self._gap.height = 6 * k
        self._tabs.height = 70 * k
        self.search.font_size = 18 * k
        self.search.padding = (44 * k, (44 * k - 18 * k * 1.25) / 2, 10 * k, 0)
        refresh_input(self.search)
        for t in self.tabs.values():
            t.fs = 15 * k
            t._lay()
        self._body.spacing = 7 * k
        self._lbox.size_hint_x = 230 / 455.0
        self._dbox.size_hint_x = 218 / 455.0
        self._dbox.padding = (12 * k, 10 * k)
        self._dt.height = 52 * k
        self.d_icon.width = 44 * k
        self.d_title.font_size = self._title_fs = 19 * k
        self.d_desc.font_size = 15 * k
        self.d_desc.height = 52 * k
        self.d_desc.padding = (4 * k, 0)
        self.d_text.font_size = 14 * k
        self.btn_make.height = 44 * k
        self.btn_make.font_size = 20 * k
        self.count_row.height = 44 * k
        self.count_row.spacing = 6 * k
        self.q_row.height = 28 * k
        for w_ in (self.btn_count_down, self.btn_count_up):
            w_.font_size = 20 * k
        self.count_label.font_size = 18 * k
        self.row_k = k
        self.refresh()

    # v1.0.0.3.6: istasyon penceresi kendi durum/üretim/kuyruk işlevlerini verebilir
    def status_of(self, rid):
        fn = getattr(self.panel, "status_fn", None)
        return fn(rid) if fn else self.game.craft_status(rid)

    def queue_len(self):
        fn = getattr(self.panel, "queue_len", None)
        return fn() if fn else len(self.game.craft_queue)

    def _toggle_ok(self):
        self.only_ok = not self.only_ok
        self.refresh()

    def set_cat(self, k):
        self.cat = k
        self.refresh()

    def recipes(self):
        g = self.game
        q = fold(self.search.text.strip())
        out = []
        order = {"ok": 0, "queue": 1, "materials": 2, "station": 3}
        status = self.status_of
        g._ns43 = {}                                      # istasyon yakınlığı bu tazelemede bir kez aranır (2300 tarif)
        for r in g.recipes:
            if self.station and r["station"] != self.station and not (self.station == "workbench" and not r["station"]):
                continue
            st = status(r["id"])
            if st == "locked":
                continue
            # v1.0.0.3.4: çalışma masası el (envanter) tariflerini de gösterir
            if self.station and r["station"] != self.station and not (self.station == "workbench"
                                                                     and not r["station"]):
                continue
            if self.compact and not self.station and r["station"]:
                continue
            if self.cat != "all" and self.cat_fn(r) != self.cat:
                continue
            if self.only_ok and st != "ok":
                continue
            name = fold(ITEMS[r["out"]]["name"])
            if q and q not in name and not any(q in fold(ITEMS[i]["name"]) for i in r["needs"]):
                continue
            out.append((order.get(st, 5), name, r, st))
        g._ns43 = None
        out.sort(key=lambda x: (x[0], x[1]))
        # 1.0.0.4.3 (kullanıcı): her ürün listede tek satır; tarifleri ayrıntı kutusunda seçilir
        self.alts, one = {}, []
        for q_ in out:
            a = self.alts.setdefault(gkey(q_[2]), [])
            a.append(q_[2]["id"])
            if len(a) == 1:
                one.append(q_)
        if self.sel is not None:                          # seçili tarif satırın yüzü olur
            for i, (o_, n_, r_, s_) in enumerate(one):
                if self.sel in self.alts[gkey(r_)] and r_["id"] != self.sel:
                    one[i] = next(q_ for q_ in out if q_[2]["id"] == self.sel)
        return one

    def refresh(self):
        for k, t in self.tabs.items():
            t.set_on(k == self.cat)
        self.ok_btn.background_normal = ui_path("ui_btn" if self.only_ok else "ui_btn_wood")
        rs = self.recipes()
        # 1.0.0.4: liste aynıysa satırlar yeniden kurulmaz (pencere açılınca ve kuyruk değişince kuruluyordu;
        # o anda basılan satırın dokunuşu boşa gidiyordu)
        inv = self.game.inventory
        sig = (getattr(self, "row_k", None), tuple(
            (r["id"], st, tuple(inv.count(i) for i in list(r["needs"])[:2])) for _, _, r, st in rs[:80]))
        if rs and sig == getattr(self, "_sig", None):
            self._select_first(rs)
            return
        self._sig = sig if rs else None
        self.list.clear_widgets()
        self.rows = {}
        # 1.0.0.4.3: önce ekrana sığan satırlar kurulur, kalanı sonraki karelerde alta eklenir (pencere bekletmeden açılır);
        # liste kaydırılmışsa yeri oynamasın diye hepsi birden kurulur
        todo = [(r, st) for _, _, r, st in rs[:80]]  # mobil bellek/performans sınırı
        self._more = todo[ROWS_NOW:] if self._sv.scroll_y > 0.98 else []
        for r, st in todo[:len(todo) - len(self._more)]:
            self._add_row(r, st)
        if self._more:
            Clock.unschedule(self._add_more)
            Clock.schedule_interval(self._add_more, 0)
        if not rs:
            msg = "Sonuç yok. Aramayı ya da sekmeyi değiştir."
            g = self.game
            if self.station and not self.search.text.strip() and any(
                    r["station"] == self.station for r in g.recipes) and all(
                    self.status_of(r["id"]) == "locked" for r in g.recipes if r["station"] == self.station):
                # v1.0.0.3.8: tariflerin hepsi kilitliyse liste boş görünmesin, nasıl açılacağı yazsın
                msg = ("Bu tezgâhın tarifleri büyü öğrendikçe açılır. Bir büyüyü öğrenince onun asası burada "
                       "yapılır; bir okulun usta asası için o okulun bütün büyülerini öğren."
                       if self.station == "staff_bench" else "Bu istasyonun tarifleri henüz açılmadı.")
                if not g.rules.get("t_magic", True):
                    msg = "Bu dünyada büyücülük kapalı; bu istasyonun tarifleri kullanılmıyor."
            lb_ = Label(text=msg, font_size=sp(13), size_hint_y=None, height=dp(90), color=(0.8, 0.78, 0.7, 1),
                        halign="center", valign="middle")
            lb_.bind(width=lambda l_, w_: setattr(l_, "text_size", (w_ - dp(12), None)))
            self.list.add_widget(lb_)
        self._select_first(rs)

    def _add_row(self, r, st):
        row = RecipeRow(self, r, st)
        self.list.add_widget(row)
        self.rows[r["id"]] = row
        if len(self.alts.get(gkey(r), ())) > 1:
            row.add_alts(len(self.alts[gkey(r)]))
        return row

    def _add_more(self, dt):
        for r, st in self._more[:6]:
            self._add_row(r, st).mark(r["id"] == self.sel or self.sel in self.alts.get(gkey(r), ()))
        del self._more[:6]
        return bool(self._more)

    def _select_first(self, rs):
        if self.sel not in self.rows and not any(self.sel in a for a in self.alts.values()):
            self.sel = rs[0][2]["id"] if rs else None
        self._detail()

    def select(self, rid):
        self.sel = rid
        self._detail()

    def _detail(self):
        for k, row in self.rows.items():
            row.mark(k == self.sel or self.sel in self.alts.get(gkey(row.r), ()))
        g = self.game
        self.d_needs.clear_widgets()
        self._alt_row()
        if self.sel is None:
            self.d_title.text = ""
            self.d_desc.text = ""
            self.d_text.text = ""
            self.d_icon.texture = None
            self.d_icon.opacity = 0                        # v1.0.0.3.8: seçim yokken beyaz kare görünmesin
            self.btn_make.disabled = True
            return
        r = g.recipe_by_id[self.sel]
        info = ITEMS[r["out"]]
        st = self.status_of(r["id"])
        self.d_icon.texture = self.sprites.icon(r["out"])
        self.d_icon.opacity = 1
        self.d_title.font_size = getattr(self, "_title_fs", self.d_title.font_size)
        self.d_title.text = "[b]%s[/b]\n[color=d8ccb0]%dx[/color]" % (info["name"], r["n"])
        self.d_desc.text = info.get("desc", "")[:110]
        for it, n in r["needs"].items():
            have = g.inventory.count(it)
            k = getattr(self, "row_k", None)
            row = BoxLayout(size_hint_y=None, height=30 * k if k else dp(24), spacing=dp(6))
            isz = 24 * k if k else dp(20)
            ic = Image(texture=self.sprites.icon(it), size_hint_x=None, width=isz, fit_mode="contain")
            row.add_widget(ic)
            lb = Label(text="[color=%s]%s: %d/%d[/color]" % ("8fe08f" if have >= n else "ff8f80", need_name(it),
                                                            have, n), markup=True,
                       font_size=17 * k if k else sp(14),
                       halign="left", valign="middle", shorten=True)
            if getattr(self.panel, "_z44", 1.0) > 1.0:            # 1.0.0.4.4: büyütülmüş yazı kısaltılmaz, sarar
                lb.shorten = False
                lb.bind(width=lambda l, w_: setattr(l, "text_size", (w_, None)),
                        texture_size=lambda l, v, q=row, h=row.height: setattr(q, "height", max(h, v[1])))
            else:
                lb.bind(size=lambda l, s_: setattr(l, "text_size", s_))
            row.add_widget(lb)
            self.d_needs.add_widget(row)
        stn = ""
        if r["station"] and not getattr(self.panel, "status_fn", None):
            here = g.near_station(r["station"])
            stn = "[color=%s]%s %s[/color]" % ("8fe08f" if here else "ffb070", STATIONS[r["station"]]["name"],
                                               "yakında" if here else "gerekli")
        why = {"materials": "Malzemeler yetersiz.", "station": "İstasyonun yanına git.",
               "queue": "Üretim kuyruğu dolu."}.get(st, "")
        secs = g.craft_time(r) if hasattr(g, "craft_time") else float(r.get("time", 1.0))
        tline = "[color=f0c860]Süre: %.1f sn[/color]" % (secs * self.craft_count)
        self.d_text.text = ((stn + "  ") if stn else "") + tline + (
            ("\n[color=ffb070]%s[/color]" % why) if why and st != "station" else "")
        self.count_label.text = "%dx" % self.craft_count
        enough = g.rules.get("creative") or g.inventory.has_all(
            {item_id: n * self.craft_count for item_id, n in r["needs"].items()})
        room = self.queue_len() + self.craft_count <= MAX_QUEUE
        self.btn_make.disabled = st not in ("ok", "materials", "queue") or not enough or not room
        self.btn_count_down.disabled = self.craft_count <= 1
        self.btn_count_up.disabled = (self.craft_count >= MAX_QUEUE
                                      or self.queue_len() + self.craft_count >= MAX_QUEUE)

    def _alt_row(self):
        """Aynı ürünün tarifleri: her düğmede o tarifin malzeme simgeleri; seçili olan yeşil."""
        box = self.alt_box
        box.clear_widgets()
        self.alt_btns = {}
        r = self.game.recipe_by_id.get(self.sel) if self.sel else None
        ids = self.alts.get(gkey(r), []) if r else []
        k = getattr(self, "row_k", None)
        box.height = 0 if len(ids) < 2 else (40 * k if k else dp(34)) * (1 if len(ids) <= 3 else 2)
        if len(ids) < 2:
            return
        if r.get("grp"):                                 # yapı parçası: tarif yerine biyom seçilir
            box.height, box.cols = 40 * k if k else dp(34), 1
            b = flat_button("Biyom: %s" % r["grp_b"], style="green", font_size=16 * k if k else sp(13))
            b.bind(on_release=lambda *a: self._pick_biome(ids))
            box.add_widget(b)
            self.alt_btns["biome"] = b
            return
        box.cols = 3 if len(ids) > 3 else len(ids)
        for rid in sorted(ids):
            b = AltButton(self.sprites, list(self.game.recipe_by_id[rid]["needs"])[:3], rid == self.sel,
                          self.status_of(rid) == "ok")
            b.bind(on_release=lambda *a, i=rid: self.select(i))
            box.add_widget(b)
            self.alt_btns[rid] = b

    def _pick_biome(self, ids):
        from .v1043_biomepick import BiomePick
        self.panel.screen.open_over(BiomePick(self.panel.screen, self, ids))

    def _set_count(self, count):
        self.craft_count = max(1, min(MAX_QUEUE, int(count)))
        self._detail()

    def make(self):
        if self.sel is None:
            return
        fn = getattr(self.panel, "craft_fn", None) or self.game.craft
        if fn(self.sel, self.craft_count):
            self.panel.screen.app.play("craft")
        self.refresh()
        if hasattr(self.panel, "on_crafted"):
            self.panel.on_crafted()
