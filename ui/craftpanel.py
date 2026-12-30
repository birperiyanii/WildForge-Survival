"""v0.5.1 Üretim penceresi — kullanıcının referans görseli (1280×800) birebir.

Görselde çerçeve x 55…1225, y 45…752 (1170×707): üstte "Üretim" başlığı, altında simgeli kategori sekmeleri,
solda tarif listesi, ortada ayrıntı ve Üret, sağda arama, Üretim kuyruğu ve Kapat. Tarif mantığı
CraftBrowser'dan gelir (çantadaki kısa üretimle aynı)."""

from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.image import Image

from game.items import ITEMS
from game.recipes import STATIONS
from .craftui import CraftBrowser, CATS_FULL, CATS_CARP, refresh_input, recipe_cat_full, recipe_cat_carp
from .pause import RefPanel, Box, PButton, Deco, text_label, GOLD, CREAM


class CraftPanel(RefPanel):
    REF_W, REF_H = 1280.0, 800.0
    DW, DH = 1170.0, 707.0
    FORGE = ("anvil", "leather_bench", "crystal_table")
    SIDE_TABS = False
    HEADER_TABS = True         # v1.0.0.3.8 (onaylı): ad sol üstte, kategoriler yanında; ≤3 kategoride düğme yok

    ZOOM = 0.94                # 1.0.0.4.4: çantadan açılan Üretim penceresi biraz küçük; istasyon pencereleri aynı

    def __init__(self, screen, station=None, **kw):
        if station is None:
            from kivy.core.window import Window as _W
            from .theme import ui_k
            k0 = min(_W.width / self.REF_W, _W.height / self.REF_H) * ui_k() * self.ZOOM
            kw.setdefault("size", (self.DW * k0, self.DH * k0))
        super().__init__(screen, **kw)
        put = self.put
        g = self.game
        self.station = station if station in STATIONS else None
        # v1.0.0.3.6: her istasyonun KENDİ üretimi: yanındaki istasyon nesnesinin kendi kuyruğu ve çıktısı
        self.sobj = g.nearest_station_obj(self.station) if self.station and hasattr(g, "nearest_station_obj") \
            else None
        cats = CATS_FULL
        if self.sobj is not None:
            o = self.sobj
            self.status_fn = lambda rid: g.station_status(o, rid)
            self.craft_fn = lambda rid, n: g.station_craft(o, rid, n)
            self.queue_len = lambda: len(g.station_queue(o))
            have = {recipe_cat_full(r) for r in g.recipes if g.station_accepts(o, r)}
            cats = tuple(c for c in CATS_FULL if c[0] == "all" or c[0] in have)
        if self.station == "carpenter":
            cats = CATS_CARP
        put(Box("ui_pause_frame", border=18, disp=16), (0, 0, 1170, 707))
        HT = self.HEADER_TABS
        if HT:
            # v1.0.0.3.8 örnek: ad sol üstte, kategoriler aynı sırada adın yanından kapatma düğmesine kadar
            # eşit yayılır; açıklama yok, durum yazısı adın altında; boşalan alanı tarif listesi doldurur
            ico = self.sobj["kind"] if self.sobj is not None else (self.station or "workbench")
            put(Image(texture=screen.sprites.icon(ico), fit_mode="contain"), (40, 15, 46, 46))
            if self.sobj is not None:
                nm_ = STATIONS[self.station]["name"]
            elif self.station:
                nm_ = STATIONS[self.station]["name"]
            else:
                nm_ = "Üretim"
            ml_ = text_label(nm_, font_size=28)
            ml_.texture_update()
            self._hdr_w = min(300.0, ml_.texture_size[0] + 6)
            self.title = put(text_label("", color=GOLD, halign="left", shorten=True, shorten_from="right"),
                             (94, 18, self._hdr_w, 40), 28)
            self.state_lbl = put(text_label("", color=CREAM, halign="left", bold=False), (94, 44, 200, 24), 14)
        elif self.sobj is None:
            put(Deco("hline"), (285, 41, 175, 3))
            put(Deco("hline"), (710, 41, 175, 3))
            self.title = put(text_label("", color=GOLD, halign="center"), (440, 16, 290, 52), 34)
        else:
            from .pause import Icon
            from game.equipment import STATION_DEFS
            ic = Image(texture=screen.sprites.icon(self.sobj["kind"]), fit_mode="contain")
            put(ic, (330, 12, 52, 52))
            self.title = put(text_label("", color=GOLD, halign="left"), (392, 8, 460, 44), 32)
            desc = STATION_DEFS.get(self.sobj["kind"], (None, ""))[1] or "Bu istasyonun kendi üretimi."
            put(text_label(desc + "  ·  Bu istasyonun kendi kuyruğu ve çıktısı var.", color=CREAM,
                           halign="left", bold=False), (392, 48, 700, 26), 15)
        b = CraftBrowser(self, station=self.station, cats=cats)
        self.browser = b
        if cats is CATS_CARP:
            b.cat_fn = recipe_cat_carp
        for w in (b._tabs, b._lbox, b._dbox, b.search):
            if w.parent is not None:
                w.parent.remove_widget(w)
            w.size_hint = (None, None)
        n = len(cats)
        self._tabsv = None
        if HT and n - 1 <= 3:
            # v1.0.0.3.8: 3 ya da daha az kategorisi olan istasyonda kategori düğmesi yok, tek liste
            b._tabs.opacity, b._tabs.disabled = 0, True
            b.set_cat("all")
            put(b._lbox, (45, 80, 535, 600))
            put(b._dbox, (600, 80, 262, 600))
            put(b._tabs, (0, 0, 1, 1))
        elif HT:
            x0_ = 94 + self._hdr_w + 14
            tw_ = min(62.0, (1090 - x0_ - 8) / max(1, n))      # standart düğme boyu; sığmazsa biraz daralır
            put(b._tabs, (x0_, 6, n * tw_ + 8, 70))
            put(b._lbox, (45, 80, 535, 600))
            put(b._dbox, (600, 80, 262, 600))
        elif self.SIDE_TABS:
            b._tabs.rows, b._tabs.cols = None, 1
            th_ = min(46.0, (600.0 - (n - 1) * 3) / max(1, n))
            for t_ in b.tabs.values():
                t_.side = True
            put(b._tabs, (45, 80, 168, n * th_ + (n - 1) * 3))
            put(b._lbox, (226, 80, 380, 600))
            put(b._dbox, (620, 80, 262, 600))
        else:
            tw_ = min(1096, n * 62 + 8)
            put(b._tabs, (37 + (1096 - tw_) / 2.0, 80, tw_, 75))
            put(b._lbox, (45, 168, 535, 512))
            put(b._dbox, (600, 168, 262, 512))
        up = 88 if HT else 0
        put(b.search, (898, 168 - up, 240, 46), 20)
        if self.sobj is None:
            self.q_head = put(PButton("wood", "", "Üretim kuyruğu", 22, 0), (898, 226 - up, 240, 54))
            self.q_box = put(BoxLayout(orientation="vertical", spacing=4), (898, 292 - up, 240, 290 + up))
        else:
            self.q_head = put(PButton("wood", "", "İstasyon kuyruğu", 20, 0), (898, 222 - up, 240, 44))
            self.q_box = put(BoxLayout(orientation="vertical", spacing=3), (898, 270 - up, 240, 196 + up))
            put(text_label("Çıktı", color=GOLD, halign="left"), (902, 470, 120, 30), 20)
            self.out_box = put(BoxLayout(orientation="vertical", spacing=4), (898, 502, 240, 92))
            self.btn_take = put(PButton("green", "", "Hepsini Al", 20, 0), (898, 598, 240, 44))
            self.btn_take.bind(on_release=lambda *a: self._take())
            self._osig = None
        extra = []
        if g.rules.get("creative"):
            extra.append(("Malzeme Kutusu", lambda *a: (g.creative_supply(), b.refresh())))
        if self.station in self.FORGE:
            extra.append(("Geliştir / Tamir", lambda *a: self._forge()))
        if self.station == "staff_bench":                     # v1.0.0.3.6 Usta Asa'nın büyüsü
            extra.append(("Usta Asa Büyüsü", lambda *a: self._master_staff()))
        if self.station == "arcane_desk":                     # 1.0.0.3.9 kitaba büyü yazma
            extra.append(("Kitaba Büyü Yaz", lambda *a: self._write_book()))
            extra.append(("Büyü Bas", lambda *a: self._enchant()))      # 1.0.0.4.3
        self.btn_extra = None
        two = self.station == "arcane_desk"                       # 1.0.0.4.3: iki iş yan yana
        for i, (txt, fn) in enumerate(extra[-2:] if two else extra[-1:]):
            y_ = 588 if self.sobj is None else 648
            rect = (898 + i * 122, y_, 118, 36) if two else (898, y_, 240, 36)
            txt = {"Kitaba Büyü Yaz": "Kitap Yaz"}.get(txt, txt) if two else txt
            eb = put(PButton("green", "anvil" if self.station not in ("staff_bench", "arcane_desk") else "sparkle", txt,
                             18 if not two else 16, 26 if not two else 20), rect)
            eb.bind(on_release=fn)
            if two:
                self.__dict__.setdefault("btns_extra", []).append(eb)
            self.btn_extra = eb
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
        if self.HEADER_TABS:
            self.title.markup = False
            if self.sobj is not None:
                q = g.station_queue(self.sobj)
                self.title.text = STATIONS[self.station]["name"]
                self.state_lbl.text = ("çalışıyor (%d iş)" % len(q)) if q else "boşta"
                self.state_lbl.color = (0.53, 0.93, 0.53, 1) if q else (0.8, 0.8, 0.8, 1)
            elif self.station:
                here = g.near_station(self.station)
                self.title.text = STATIONS[self.station]["name"]
                self.state_lbl.text = "yakında" if here else "uzakta"
            else:
                self.title.text = "Üretim"
                self.state_lbl.text = ""
            return
        if self.sobj is not None:
            q = g.station_queue(self.sobj)
            self.title.text = "%s [size=%d][color=%s]%s[/color][/size]" % (
                STATIONS[self.station]["name"], int(self.title.font_size * 0.55) or 12,
                "88ee88" if q else "cccccc", ("çalışıyor (%d iş)" % len(q)) if q else "boşta")
            self.title.markup = True
        elif self.station:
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
        if getattr(self, "_tabsv", None):
            b._tabs.size_hint = (None, None)
            b._tabs.size = (self._tabsv[1] * k, 66 * k)
        for t in b.tabs.values():
            t.fs = (17 if self.SIDE_TABS else 13) * k
            t._lay()
        b.search.font_size = 20 * k
        b.search.padding = (44 * k, (46 * k - 20 * k * 1.25) / 2, 10 * k, 0)
        refresh_input(b.search)
        b._dbox.padding = (12 * k, 10 * k)
        b._dt.height = 56 * k
        b.d_icon.width = 46 * k
        b.d_title.font_size = b._title_fs = 21 * k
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
            if self.sobj is not None:
                self._refresh_out(force=True)

    def _tick(self, dt):
        g = self.game
        if self.sobj is not None:
            q = g.station_queue(self.sobj)
            ids = tuple(j[0] for j in q)
            if ids != self._queue_ids:
                self.browser.refresh()
                self._queue_ids = ids
            self._refresh_queue()
            self._refresh_out()
            self._title()
            return
        ids = tuple(r for r, _ in g.craft_queue)
        if ids != self._queue_ids:
            self.browser.refresh()
            self._queue_ids = ids
        self._refresh_queue()

    def _refresh_queue(self, force=False):
        g = self.game
        if self.sobj is not None:
            return self._refresh_station_queue(force)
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

    # ---------------------------------------------------------------- v1.0.0.3.6 istasyon kuyruğu ve çıktı
    def _refresh_station_queue(self, force=False):
        g = self.game
        q = g.station_queue(self.sobj)
        sig = tuple((j[0], round(j[1], 1)) for j in q)
        if sig == self._qsig and not force:
            return
        self._qsig = sig
        box = self.q_box
        box.clear_widgets()
        k = self._k_list or 1.0
        if not q:
            box.add_widget(Label(text="Boş", color=(0.85, 0.75, 0.6, 1), font_size=26 * k))
            return
        from kivy.graphics import Color as _C, Rectangle as _R
        for i, job in enumerate(q[:5]):
            rid, t = job[0], job[1]
            tot = job[2] if len(job) > 2 else max(t, 0.01)
            r = g.recipe_by_id.get(rid)
            row = BoxLayout(size_hint_y=None, height=34 * k, spacing=4 * k)
            if r:
                row.add_widget(Image(texture=self.screen.sprites.icon(r["out"]), size_hint_x=None,
                                     width=28 * k, fit_mode="contain"))
            nm = ITEMS[r["out"]]["name"] if r else rid
            lb = Label(text="%s  [color=f0c860]%.1f sn[/color]" % (nm, max(0.0, t)), markup=True, color=CREAM,
                       font_size=14 * k, halign="left", valign="middle", text_size=(150 * k, 34 * k), shorten=True)
            if i == 0:                                      # ilk işin ilerleme çubuğu
                frac = 1.0 - max(0.0, t) / max(0.01, tot)
                with lb.canvas.before:
                    _C(0.2, 0.12, 0.06, 0.9)
                    bg = _R()
                    _C(0.45, 0.78, 0.35, 0.85)
                    fg = _R()

                def _u(w, *a, bg=bg, fg=fg, frac=frac):
                    bg.pos, bg.size = (w.x, w.y + 1), (w.width, 4 * k)
                    fg.pos, fg.size = (w.x, w.y + 1), (w.width * frac, 4 * k)
                lb.bind(pos=_u, size=_u)
            row.add_widget(lb)
            from .hud import flat_button
            xb = flat_button("X", style="red", font_size=15 * k, size_hint_x=None, width=30 * k)
            xb.bind(on_release=lambda *a, i=i: (g.station_cancel(self.sobj, i), self.browser.refresh(),
                                               self._refresh_station_queue(True)))
            row.add_widget(xb)
            box.add_widget(row)
        box.add_widget(Label())

    def _refresh_out(self, force=False):
        g = self.game
        out = g.station_output(self.sobj)
        sig = tuple(tuple(s_[:2]) if s_ else None for s_ in out.slots)
        if sig == self._osig and not force:
            return
        self._osig = sig
        box = self.out_box
        box.clear_widgets()
        k = self._k_list or 1.0
        from kivy.uix.gridlayout import GridLayout
        grid = GridLayout(cols=4, spacing=4 * k)
        n = 0
        for s_ in out.slots:
            cell = BoxLayout(orientation="vertical")
            if s_:
                n += 1
                cell.add_widget(Image(texture=self.screen.sprites.icon(s_[0]), fit_mode="contain"))
                cell.add_widget(Label(text="x%d" % s_[1], font_size=13 * k, color=CREAM, size_hint_y=0.4))
            else:
                cell.add_widget(Label(text="·", color=(0.6, 0.5, 0.4, 1), font_size=18 * k))
            grid.add_widget(cell)
        box.add_widget(grid)
        self.btn_take.disabled = n == 0

    def _take(self):
        self.game.station_collect(self.sobj)
        self._refresh_out(force=True)
        self.browser.refresh()

    def _forge(self):
        screen, st = self.screen, self.station
        from .panels3 import ForgePanel
        Clock.schedule_once(lambda dt: screen.open_panel(ForgePanel(screen, st)), 0.05)

    def _write_book(self):
        from .v1039_books import SpellWritePanel
        SpellWritePanel(self.screen).open()

    def _enchant(self):
        from .v1043_ench import EnchantPanel
        EnchantPanel(self.screen).open()

    def _master_staff(self):
        from .staffui import MasterStaffPanel
        MasterStaffPanel(self.screen).open()

    def refresh(self):
        self.browser.refresh()

    def on_crafted(self):
        self._refresh_queue(force=True)
