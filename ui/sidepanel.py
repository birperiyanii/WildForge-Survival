"""v1.0.0.3.4 ortak pencere düzeni (Çok Oyunculu ekranı örnek alındı).

Üstte başlık; sağ üst köşede küçük kırmızı Kapat (X) ve hemen solunda arama kutusu.
Solda temel düğmeler (sekmeler), sağda seçilen düğmenin içeriği. Ayarlar, Market, Günlük ve Modlar
bu düzeni kullanır. Alt sınıf `TABS` ve `build_tab(key, add)` tanımlar; arama, bütün sekmelerdeki
`search_text` taşıyan satırları süzer."""

from .i18n import fold
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from ui.hud import panel_bg, PANEL_BORDER
from ui.sprites import ui_path
from ui.theme import IconButton, title, CREAM, MUTED
from ui.i18n import t
from ui.v1044_zoom import based                        # başlık ve Kapat, Pencere içi boyutundan etkilenmez

CLOSE_SIZE = 46          # dp: küçük kare Kapat düğmesi (ekranda yer kaplamasın)


@based
def close_button(on_close, size=CLOSE_SIZE):
    """Bütün pencerelerde aynı küçük kırmızı Kapat düğmesi (X)."""
    from ui.v1044_close import CloseButton
    return CloseButton(lambda: leave(on_close), size)


EXITING = False


def leave(fn):
    """1.0.0.4.3 (kullanıcı): çarpı ve geri tuşu bir önceki pencereye döner. fn çalışırken kapanan pencere 'çıkış' sayılır."""
    global EXITING
    EXITING = True
    try:
        fn()
    finally:
        EXITING = False


def search_input(hint="Ara…", on_text=None, **kw):
    kw.setdefault("size_hint", (None, None))
    kw.setdefault("size", (dp(240), dp(CLOSE_SIZE)))
    ti = TextInput(hint_text=hint, multiline=False, font_size=sp(15), padding=(dp(40), dp(12), dp(10), dp(8)),
                   background_normal=ui_path("ui_input"), background_active=ui_path("ui_input"),
                   border=(12, 12, 12, 12), foreground_color=CREAM, hint_text_color=(0.74, 0.66, 0.52, 1),
                   cursor_color=(1, 0.85, 0.4, 1), write_tab=False, **kw)
    from kivy.graphics import Color, Rectangle
    from kivy.metrics import Metrics
    d0 = Metrics.density                                   # kurulduğu ölçü (başlıktaki arama Pencere içi boyutundan etkilenmez)
    ti._dp44 = lambda v: v * d0
    with ti.canvas.after:
        Color(1, 1, 1, 1)
        r = Rectangle(source=ui_path("ui_ic_search"))

    def upd(*a):
        dp = ti._dp44
        s = min(dp(24), ti.height * 0.55)
        r.size = (s, s)
        r.pos = (ti.x + dp(10), ti.y + ti.height / 2.0 - s / 2)
    ti.bind(pos=upd, size=upd)
    if on_text:
        ti.bind(text=lambda w, t: on_text(t))
    return ti


@based
def header_row(text, on_close, on_search=None, hint="Ara…", size=24):
    """Başlık + (arama) + Kapat. Arama yoksa yalnızca Kapat."""
    row = BoxLayout(size_hint_y=None, height=dp(CLOSE_SIZE + 4), spacing=dp(8))
    lbl = title(text, size, size_hint_y=1, halign="left", valign="middle")
    lbl.bind(size=lambda l, s: setattr(l, "text_size", s))
    row.add_widget(lbl)
    search = None
    if on_search is not None:
        search = search_input(hint, on_search)
        row.add_widget(search)
    row.add_widget(close_button(on_close))
    row.search, row.title_lbl = search, lbl
    return row


class SidePanel(ModalView):
    """Sol menü + sağ içerik penceresi."""
    TABS = ()                 # (anahtar, ad, ikon)
    TITLE = ""
    SEARCH = True
    MENU_W = 0.27             # sol sütunun genişlik oranı

    def __init__(self, **kw):
        from ui.theme import ui_k
        u = ui_k()
        kw.setdefault("size_hint", (0.92 * u, 0.94 * u))
        super().__init__(auto_dismiss=False, background=ui_path("ui_panel_wood"), border=PANEL_BORDER,
                         background_color=(1, 1, 1, 1), overlay_color=(0, 0, 0, 0.55), **kw)
        self.query = ""
        self._search_ev = None
        from ui import v1044_zoom as Z
        with Z.base():                                     # 1.0.0.4.4: çerçeve, başlık ve çıkış düğmesi hep aynı boyda
            root = BoxLayout(orientation="vertical", padding=(dp(22), dp(12), dp(22), dp(16)), spacing=dp(8))
            self.head = header_row(t(self.TITLE), self.dismiss, self._on_search if self.SEARCH else None, t("Ara…"))
        Z.enter(self)
        root.add_widget(self.head)
        body = BoxLayout(spacing=dp(4))
        menu_sv = ScrollView(do_scroll_x=False, bar_width=dp(4), size_hint_x=self.MENU_W)
        self.menu = GridLayout(cols=1, spacing=dp(6), size_hint_y=None, padding=(0, dp(2), dp(7), dp(2)))      # çubuk düğmenin üstüne binmesin
        self.menu.bind(minimum_height=self.menu.setter("height"))
        menu_sv.add_widget(self.menu)
        body.add_widget(menu_sv)
        right = BoxLayout(orientation="vertical", padding=(dp(12), dp(10)), spacing=dp(6))
        panel_bg(right, "ui_panel_dark")
        self.sub = Label(text="", markup=True, color=(1, 0.86, 0.45, 1), bold=True, font_size=sp(18),
                         size_hint_y=None, height=dp(30), halign="left", valign="middle")
        self.sub.bind(size=lambda l, s: setattr(l, "text_size", s))
        right.add_widget(self.sub)
        sv = ScrollView(do_scroll_x=False, bar_width=dp(5))
        self.body = GridLayout(cols=1, spacing=dp(4), size_hint_y=None, padding=(0, 0, dp(10), 0))
        self.body.bind(minimum_height=self.body.setter("height"))
        sv.add_widget(self.body)
        self.scroll = sv
        right.add_widget(sv)
        body.add_widget(right)
        root.add_widget(body)
        self.add_widget(root)
        self.tab_btns = {}
        for key, name, icon in self.TABS:
            b = IconButton(icon, t(name), kind="wood", size_hint_y=None, height=dp(48))
            b.row = True
            b.bind(on_release=lambda btn, k=key: self.show(k))
            self.menu.add_widget(b)
            self.tab_btns[key] = b
        self.tab = None
        if self.tab_btns:                                  # 1.0.0.4.4: sol menünün yazıları tek boyda
            Z.watch(self.menu, lambda: self.tab_btns.values())

    # ------------------------------------------------------------------ alt sınıf
    def build_tab(self, key, add):
        raise NotImplementedError

    # ------------------------------------------------------------------
    def show(self, key):
        self.tab = key
        if self.head.search is not None and self.head.search.text:
            self.head.search.text = ""          # sekme değişince arama temizlenir
        for k, b in self.tab_btns.items():
            b.restyle("green" if k == key else "wood")
        self.sub.text = t(next((n for k, n, _ in self.TABS if k == key), ""))
        self.body.clear_widgets()
        self.build_tab(key, self.body.add_widget)
        self.scroll.scroll_y = 1

    def refresh(self):
        if self.query:
            self._apply_search()
        elif self.tab:
            self.show(self.tab)

    def _on_search(self, text):
        self.query = fold(text.strip())
        if self._search_ev:
            self._search_ev.cancel()
        self._search_ev = Clock.schedule_once(lambda dt: self._apply_search(), 0.2)

    def _apply_search(self):
        q = self.query
        if not q:
            if self.tab:
                self.show(self.tab)
            return
        self.body.clear_widgets()
        found = 0
        for key, name, _ in self.TABS:
            rows = []
            self.build_tab(key, rows.append)
            hits = [r for r in rows if q in fold(getattr(r, "search_text", "") or "")]
            if not hits:
                continue
            hd = Label(text="[b]%s[/b]" % t(name), markup=True, color=(1, 0.86, 0.45, 1),
                       size_hint_y=None, height=dp(26), halign="left", valign="middle")
            hd.bind(size=lambda l, s_: setattr(l, "text_size", s_))
            self.body.add_widget(hd)
            for r in hits:
                self.body.add_widget(r)
                found += 1
        self.sub.text = "Arama: %s  ·  %d sonuç" % (self.query, found)
        for b in self.tab_btns.values():
            b.restyle("wood")
        if not found:
            self.body.add_widget(Label(text="Sonuç yok.", color=MUTED, size_hint_y=None, height=dp(40)))


def note(text, height=None):
    """Açıklama metni: okunaklı, satıra sığar (uzunsa sarar)."""
    lb = Label(text=text, font_size=sp(13), color=(0.86, 0.8, 0.68, 1), size_hint_y=None, halign="left",
               valign="top", markup=True)

    def fit(l, w):
        l.text_size = (w, None)
    lb.bind(width=fit, texture_size=lambda l, s: setattr(l, "height", max(dp(20), s[1] + dp(6))))
    return lb


def spacer(h=8):
    return Widget(size_hint_y=None, height=dp(h))


@based
def title_row(text, on_close, size=22):
    """v1.0.0.3.7 (kullanıcı): başlık ortada, kırmızı Kapat (X) her pencerede sağ üst köşede."""
    from kivy.uix.floatlayout import FloatLayout
    from ui.theme import title as _title
    row = FloatLayout(size_hint_y=None, height=dp(max(size * 1.7, 40)))
    lb = _title(text, size, size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
    row.add_widget(lb)
    b = close_button(on_close, size=40)
    b.pos_hint = {"right": 1, "top": 1}
    row.add_widget(b)
    row.close_btn = b
    row.title_lbl = lb
    return row


def side_tabs(items, on_pick, width=190):
    """v1.0.0.3.7: diğer pencerelerdeki gibi solda simgeli bölüm düğmeleri. items: [(anahtar, ad, simge)]."""
    from kivy.uix.boxlayout import BoxLayout as _BL
    from kivy.uix.widget import Widget as _W
    col = _BL(orientation="vertical", size_hint_x=None, width=dp(width), spacing=dp(6))
    btns = {}
    for key, name, icon in items:
        b = IconButton(icon, name, kind="wood", size_hint_y=None, height=dp(46))
        b.row = True
        b.bind(on_release=lambda btn, k=key: on_pick(k))
        col.add_widget(b)
        btns[key] = b
    col.add_widget(_W())
    n = len(btns)

    def fit(*a):                                       # 1.0.0.4.2: bölüm sayısı artınca düğmeler başlığa taşmasın
        h = max(dp(26), min(dp(46), (col.height - dp(6) * n) / float(max(1, n))))
        for b_ in btns.values():
            b_.height = h
        from ui.v1044_zoom import level
        level(list(btns.values()))
    col.bind(height=fit)
    col.btns = btns
    return col
