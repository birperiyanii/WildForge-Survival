"""1.0.0.4.3 yapı parçasının biyomunu seçme penceresi (üretimde parça tek satır, biyomu içinden seçilir)."""

from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from .hud import flat_button
from .theme import GOLD as GOLD_TXT
from .v1043_inv import CREAM, DesignPanel


class BiomePick(DesignPanel):
    """Biyom başına simge ve ad; dokununca seçilir ve pencere kapanır."""
    DW, DH = 900.0, 640.0
    FRAC = (0.8, 0.92)
    COLS, CW, CH = 4, 206.0, 84.0

    def __init__(self, screen, browser, ids, **kw):
        super().__init__(screen, **kw)
        from .craftui import row_name
        self.browser = browser
        by = self.game.recipe_by_id
        self.rs = sorted((by[i] for i in ids), key=lambda r: (browser.status_of(r["id"]) != "ok", r["grp_b"]))
        self.put(Label(text=row_name(self.rs[0]) + ": biyom seç", bold=True, color=GOLD_TXT, halign="center", valign="middle"),
                 (100, 10, 700, 44), 25)
        self.close_at(842, 10)
        self.sv = self.put(ScrollView(do_scroll_x=False), (24, 66, 852, 550))
        self.grid = GridLayout(cols=self.COLS, size_hint_y=None)
        self.grid.bind(minimum_height=self.grid.setter("height"))
        self.sv.add_widget(self.grid)
        self.cells = {}
        for r in self.rs:
            ok = browser.status_of(r["id"]) == "ok"
            b = flat_button("", style="green" if r["id"] == browser.sel else "wood", size_hint=(None, None))
            b.ic = Image(texture=screen.sprites.icon(r["out"]), fit_mode="contain", size_hint=(None, None), opacity=1 if ok else 0.6)
            b.lb = Label(text=r["grp_b"], bold=True, color=CREAM if ok else (0.93, 0.88, 0.8, 1), halign="left", valign="middle",
                         size_hint=(None, None))
            b.add_widget(b.ic)
            b.add_widget(b.lb)
            b.bind(pos=self._cell, size=self._cell)
            b.bind(on_release=lambda w, i=r["id"]: self._pick(i))
            self.grid.add_widget(b)
            self.cells[r["id"]] = b
        self.start()

    def _cell(self, b, *a):
        k = self._k * self._z44
        b.ic.size = (48 * k, 48 * k)
        b.ic.pos = (b.x + 10 * k, (b.y + b.height / 2.0) - 24 * k)
        b.lb.size = b.lb.text_size = (b.width - 72 * k, b.height)
        b.lb.pos = (b.x + 64 * k, b.y)
        b.lb.font_size = 17 * k

    def _fit(self, *a):
        super()._fit()
        k, z = self._k, self._z44
        self.grid.spacing = 8 * k
        cw = self.CW
        if z != 1.0:                                       # Pencere içi boyutu
            n = self.grid.cols = max(2, min(5, int(self.COLS / z + 0.15)))
            cw = (848 - 8 * (n - 1)) / float(n)
        for b in self.cells.values():
            b.size = (cw * k, self.CH * k * z)

    def _pick(self, rid):
        self.browser.select(rid)
        self.dismiss()

    def refresh(self):
        pass
