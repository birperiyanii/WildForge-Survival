"""v0.5.1 Üretim penceresi — kullanıcının referans görseli (1280×800) birebir.

Görselde çerçeve x 55…1225, y 45…752 (1170×707): üstte "Üretim" başlığı, altında simgeli kategori sekmeleri,
solda tarif listesi, ortada ayrıntı ve Üret, sağda arama, Üretim kuyruğu ve Kapat. Tarif mantığı
CraftBrowser'dan gelir (çantadaki kısa üretimle aynı)."""

from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image

from game.items import ITEMS
from game.recipes import STATIONS
from .craftui import CraftBrowser, CATS_FULL, refresh_input
from .pause import RefPanel, Box, PButton, Deco, text_label, GOLD, CREAM


class CraftPanel(RefPanel):
    REF_W, REF_H = 1280.0, 800.0
    DW, DH = 1170.0, 707.0
    FORGE = ("anvil", "leather_bench", "crystal_table")

    def __init__(self, screen, station=None, **kw):
        super().__init__(screen, **kw)
        put = self.put
        g = self.game
        self.station = station if station in STATIONS else None
        put(Box("ui_pause_frame", border=18, disp=16), (0, 0, 1170, 707))
        put(Deco("hline"), (285, 41, 175, 3))
        put(Deco("hline"), (710, 41, 175, 3))
        self.title = put(text_label("", color=GOLD, halign="center"), (440, 16, 290, 52), 34)
        b = CraftBrowser(self, station=self.station, cats=CATS_FULL)
        self.browser = b
        for w in (b._tabs, b._lbox, b._dbox, b.search):
            if w.parent is not None:
                w.parent.remove_widget(w)
            w.size_hint = (None, None)
        n = len(CATS_FULL)
        tw_ = min(1096, n * 62 + 8)
        put(b._tabs, (37 + (1096 - tw_) / 2.0, 80, tw_, 75))
        put(b._lbox, (45, 168, 535, 512))
        put(b._dbox, (600, 168, 262, 512))
        put(b.search, (898, 168, 240, 46), 20)
        self.q_head = put(PButton("wood", "", "Üretim kuyruğu", 22, 0), (898, 226, 240, 54))
        self.q_box = put(BoxLayout(orientation="vertical", spacing=4), (898, 292, 240, 290))
        extra = []
        if g.rules.get("creative"):
            extra.append(("Malzeme Kutusu", lambda *a: (g.creative_supply(), b.refresh())))
        if self.station in self.FORGE:
            extra.append(("Geliştir / Tamir", lambda *a: self._forge()))
        for i, (txt, fn) in enumerate(extra[:1]):
            eb = put(PButton("green", "anvil", txt, 18, 26), (898, 588, 240, 36))
            eb.bind(on_release=fn)
        self.btn_close = self.put_close()
        self.btn_make = b.btn_make
        self._qsig = None
        self._queue_ids = None
        self._k_list = None
        self.start_fit()
        self._title()
        self._ev = Clock.schedule_interval(self._tick, 0.25)
        self.bind(on_dismiss=lambda *a: self._ev.cancel())

    def _title(self):
        g = self.game
        if self.station:
            here = g.near_station(self.station)
            self.title.text = "%s [size=%d][color=%s]%s[/color][/size]" % (
                STATIONS[self.station]["name"], int(self.title.font_size * 0.5) or 12,
                "88ee88" if here else "aaaaaa", "yakında" if here else "uzakta")
            self.title.markup = True
        else:
            self.title.text = "Üretim"

    def _fit(self, *a):
        super()._fit(*a)
        d = self.design
        if d.width < 10:
            return
        k = min(d.width / self.DW, d.height / self.DH)
        b = self.browser
        for t in b.tabs.values():
            t.fs = 13 * k
            t._lay()
        b.search.font_size = 20 * k
        b.search.padding = (44 * k, (46 * k - 20 * k * 1.25) / 2, 10 * k, 0)
        refresh_input(b.search)
        b._dbox.padding = (12 * k, 10 * k)
        b._dt.height = 56 * k
        b.d_icon.width = 46 * k
        b.d_title.font_size = 21 * k
        b.d_desc.font_size = 16 * k
        b.d_desc.height = 70 * k
        b.d_text.font_size = 15 * k
        b.btn_make.height = 50 * k
        b.btn_make.font_size = 22 * k
        b.count_row.height = 46 * k
        b.count_row.spacing = 6 * k
        for w_ in (b.btn_count_down, b.btn_count_up):
            w_.font_size = 22 * k
        b.count_label.font_size = 20 * k
        if self._k_list != round(k, 3):
            self._k_list = round(k, 3)
            b.row_k = k * 1.15
            b.refresh()
            self._refresh_queue(force=True)

    def _tick(self, dt):
        g = self.game
        ids = tuple(r for r, _ in g.craft_queue)
        if ids != self._queue_ids:
            self.browser.refresh()
            self._queue_ids = ids
        self._refresh_queue()

    def _refresh_queue(self, force=False):
        g = self.game
        sig = tuple((r, round(t, 1)) for r, t in g.craft_queue)
        if sig == self._qsig and not force:
            return
        self._qsig = sig
        box = self.q_box
        box.clear_widgets()
        k = self._k_list or 1.0
        if not g.craft_queue:
            box.add_widget(Label(text="Boş", color=(0.85, 0.75, 0.6, 1), font_size=28 * k))
            return
        for rid, t in g.craft_queue[:6]:
            r = g.recipe_by_id.get(rid)
            nm = ITEMS[r["out"]]["name"] if r else rid
            row = BoxLayout(size_hint_y=None, height=34 * k, spacing=5 * k)
            if r:
                row.add_widget(Image(texture=self.screen.sprites.icon(r["out"]), size_hint_x=None,
                                     width=30 * k, fit_mode="contain"))
            row.add_widget(Label(text="%s  [color=f0c860]%.1f sn[/color]" % (nm, t), markup=True, color=CREAM,
                                 font_size=15 * k, halign="left", valign="middle",
                                 text_size=(200 * k, 34 * k)))
            box.add_widget(row)
        box.add_widget(Label())

    def _forge(self):
        screen, st = self.screen, self.station
        self.dismiss()
        from .panels3 import ForgePanel
        Clock.schedule_once(lambda dt: screen.open_panel(ForgePanel(screen, st)), 0.05)

    def refresh(self):
        self.browser.refresh()

    def on_crafted(self):
        self._refresh_queue(force=True)
