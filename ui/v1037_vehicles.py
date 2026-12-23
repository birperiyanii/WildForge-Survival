"""v1.0.0.3.7 araçlar: binilen aracın çizimi ve aracın penceresi (depo, yedek yakıt, İn, Aracı Topla).

Pencere Çanta düğmesiyle açılır (araçtayken). Sol: çantan; bir eşyaya dokun, sonra "Depoya Koy" ya da "Yakıta Koy".
Sağ: aracın deposu (dokununca çantana döner) ve yedek yakıt yuvaları. Tema sistemine uyar (BasePanel)."""

import math

from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from game.v1037.vehicles37 import VEH, FUEL_SLOTS, fuel_value
from .hud import SlotView, flat_button, TEXT_LIGHT
from .panels import BasePanel, title_label

_DONE = []


def install():
    if _DONE:
        return
    _DONE.append(True)
    from .renderer import WorldView
    _dp = WorldView._draw_player

    def _draw_player(self, pool, p, remote=False):
        g = self.game
        o = None if remote else getattr(g, "veh", None)
        if o is None:
            return _dp(self, pool, p, remote)
        tex = self.sprites.tex.get(o["kind"])
        if tex is None:
            return _dp(self, pool, p, remote)
        if o["kind"] == "veh_balloon":
            # balon: sepet ayak hizasında, kumaş başın üstünde; uçarken hafifçe salınır ve yerde gölge
            lift = 22.0 if g._veh_air else 0.0
            if g._veh_land > 0:
                lift = 22.0 * max(0.0, g._veh_land / 2.5)
            bob = math.sin(g.play_time * 1.8) * 2.0 if g._veh_air else 0.0
            sh = self.sprites.tex.get("shadow")
            if sh is not None:
                self._put(pool, sh, p.x, p.y - 10, (1, 1, 1, 0.35), scale=1.6)
            by = p.y - 14 + lift + bob
            self._put(pool, tex, p.x, by, (1, 1, 1, 1))
            sy, p.y = p.y, p.y + lift + bob
            try:
                _dp(self, pool, p, remote)
            finally:
                p.y = sy
            front = self.sprites.tex.get("veh_balloon_front")
            if front is not None:
                self._put(pool, front, p.x, by, (1, 1, 1, 1))
            return
        # yer araçları: araç altta, sürücü üstünde
        self._put(pool, tex, p.x, p.y - 14, (1, 1, 1, 1), flip=(p.dir == "left"))
        sy, p.y = p.y, p.y + 6
        try:
            _dp(self, pool, p, remote)
        finally:
            p.y = sy
    WorldView._draw_player = _draw_player


def _fmt(t):
    t = int(round(t or 0))
    return ("%d dk %02d sn" % (t // 60, t % 60)) if t >= 60 else ("%d sn" % t)


class VehiclePanel(BasePanel):
    """Aracın penceresi: çanta | depo + yedek yakıt; alt satırda İn ve Aracı Topla."""

    def __init__(self, screen, **kw):
        super().__init__(screen, **kw)
        g = self.game
        o = g.veh
        self.v = VEH[o["kind"]]
        self.sel = None
        self.root_box.padding = (dp(18), dp(10), dp(18), dp(12))
        self.root_box.spacing = dp(6)
        head = BoxLayout(size_hint_y=None, height=dp(34), padding=(0, 0, dp(46), 0))
        head.add_widget(title_label(self.v["name"]))
        self.root_box.add_widget(head)
        self.info = Label(markup=True, font_size=sp(13), size_hint_y=None, height=dp(20), color=TEXT_LIGHT)
        self.root_box.add_widget(self.info)
        body = BoxLayout(spacing=dp(14))
        left = BoxLayout(orientation="vertical", spacing=dp(4))
        left.add_widget(Label(text="[b]Çantan[/b] (dokun: seç)", markup=True, size_hint_y=None, height=dp(20),
                              font_size=sp(13), color=TEXT_LIGHT))
        sv = ScrollView(do_scroll_x=False, bar_width=dp(4))
        self.pgrid = GridLayout(cols=9, spacing=dp(4), size_hint_y=None)
        self.pgrid.bind(minimum_height=self.pgrid.setter("height"))
        sv.add_widget(self.pgrid)
        left.add_widget(sv)
        row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        self.btn_store = flat_button("Depoya Koy", style="green", font_size=sp(14))
        self.btn_store.bind(on_release=lambda *a: self._to_store())
        row.add_widget(self.btn_store)
        if self.v["fuel"]:
            self.btn_fuel = flat_button("Yakıta Koy", style="wood", font_size=sp(14))
            self.btn_fuel.bind(on_release=lambda *a: self._to_fuel())
            row.add_widget(self.btn_fuel)
        left.add_widget(row)
        body.add_widget(left)
        right = BoxLayout(orientation="vertical", spacing=dp(4), size_hint_x=None)
        self.rcol = right
        cols = int(round(math.sqrt(self.v["store"])))
        self.cols = cols
        right.add_widget(Label(text="[b]Depo[/b] (%dx%d, dokun: çantana)" % (cols, cols), markup=True,
                               size_hint_y=None, height=dp(20), font_size=sp(13), color=TEXT_LIGHT))
        self.sgrid = GridLayout(cols=cols, spacing=dp(4), size_hint=(None, None))
        right.add_widget(self.sgrid)
        if self.v["fuel"]:
            right.add_widget(Label(text="[b]Yedek yakıt[/b] (dokun: çantana)", markup=True, size_hint_y=None,
                                   height=dp(20), font_size=sp(13), color=TEXT_LIGHT))
            self.fgrid = GridLayout(cols=FUEL_SLOTS, spacing=dp(4), size_hint=(None, None))
            right.add_widget(self.fgrid)
        right.add_widget(Widget())
        body.add_widget(right)
        self.root_box.add_widget(body)
        bot = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        b_bag = flat_button("Çantayı Aç", style="wood", font_size=sp(14))
        b_bag.bind(on_release=lambda *a: self._open_bag())
        b_out = flat_button("İn", style="green", font_size=sp(14))
        b_out.bind(on_release=lambda *a: self._leave())
        b_pick = flat_button("Aracı Topla", style="red", font_size=sp(14))
        b_pick.bind(on_release=lambda *a: self._pick())
        for b in (b_bag, b_out, b_pick):
            bot.add_widget(b)
        self.root_box.add_widget(bot)
        self.corner_close()
        self.pslots = []
        for i in range(g.inventory.size):
            s = SlotView(screen.sprites, index=i, size_hint=(None, None))
            s.bind(on_release=self._pick_slot)
            self.pgrid.add_widget(s)
            self.pslots.append(s)
        self.sslots = []
        for i in range(self.v["store"]):
            s = SlotView(screen.sprites, index=i, size_hint=(None, None))
            s.bind(on_release=self._from_store)
            self.sgrid.add_widget(s)
            self.sslots.append(s)
        self.fslots = []
        for i in range(FUEL_SLOTS if self.v["fuel"] else 0):
            s = SlotView(screen.sprites, index=i, size_hint=(None, None))
            s.bind(on_release=self._from_fuel)
            self.fgrid.add_widget(s)
            self.fslots.append(s)
        from kivy.core.window import Window
        Window.bind(size=self._fit)
        self.bind(on_dismiss=lambda *a: Window.unbind(size=self._fit))
        self._fit()
        self.refresh()

    def _fit(self, *a):
        """Yuvalar ekrana göre (28–56 dp); depo sağda kendi boyunda, çanta kalan yerde kayar."""
        from kivy.core.window import Window
        W, H = Window.size
        pw, ph = W * self.size_hint_x, H * self.size_hint_y
        avail_h = ph - dp(10 + 12 + 34 + 20 + 42 + 24 + 20) - (dp(44) if self.v["fuel"] else 0)
        rows = self.cols + (1 if self.v["fuel"] else 0)
        s = max(dp(28), min(dp(56), (avail_h - rows * dp(4)) / rows, (pw * 0.42) / self.cols - dp(4)))
        gw = self.cols * s + (self.cols - 1) * dp(4)
        self.rcol.width = max(gw, dp(220) if self.v["fuel"] else gw)
        self.sgrid.size = (gw, self.cols * s + (self.cols - 1) * dp(4))
        for c in self.sslots:
            c.size = (s, s)
        if self.v["fuel"]:
            self.fgrid.size = (FUEL_SLOTS * s + (FUEL_SLOTS - 1) * dp(4), s)
            for c in self.fslots:
                c.size = (s, s)
        lw = pw - self.rcol.width - dp(14 + 36)
        ps = max(dp(28), min(dp(52), (lw - 8 * dp(4)) / 9))
        for c in self.pslots:
            c.size = (ps, ps)

    # --------------------------------------------------------------- işlemler
    def _pick_slot(self, s):
        self.sel = s.index if self.game.inventory.slots[s.index] else None
        self.refresh()

    def _to_store(self):
        g = self.game
        if self.sel is None or not g.inventory.slots[self.sel]:
            g.msg("Önce çantandan bir eşya seç.", 1.8)
            return
        inv = g.veh_inv()
        if g.inventory.transfer_slot_to(self.sel, inv) == 0 and g.inventory.slots[self.sel]:
            g.msg("Depo dolu.", 1.5)
        g.veh_store(inv)
        if not g.inventory.slots[self.sel]:
            self.sel = None
        self.refresh()

    def _to_fuel(self):
        g = self.game
        if self.sel is None or not g.inventory.slots[self.sel]:
            g.msg("Önce çantandan odun, kömür ya da sarı sıvı kovası seç.", 2)
            return
        g.veh_put_fuel(self.sel)
        if not g.inventory.slots[self.sel]:
            self.sel = None
        self.refresh()

    def _from_store(self, s):
        g = self.game
        inv = g.veh_inv()
        if inv.transfer_slot_to(s.index, g.inventory) == 0 and inv.slots[s.index]:
            g.msg("Envanter dolu.", 1.5)
        g.veh_store(inv)
        self.refresh()

    def _from_fuel(self, s):
        self.game.veh_take_fuel(s.index)
        self.refresh()

    def _leave(self):
        if self.game.leave_vehicle():
            self.dismiss()

    def _pick(self):
        if self.game.pick_up_vehicle():
            self.dismiss()

    def _open_bag(self):
        from .panels import InventoryPanel
        scr = self.screen
        self.dismiss()
        scr.open_panel(InventoryPanel(scr))

    def refresh(self):
        g = self.game
        if g.veh is None:
            return
        for s in self.pslots:
            s.set(g.inventory.slots[s.index], selected=(s.index == self.sel))
        inv = g.veh_inv()
        for s in self.sslots:
            s.set(inv.slots[s.index])
        if self.v["fuel"]:
            fl = g.veh_fuel_inv()
            for s in self.fslots:
                s.set(fl.slots[s.index])
            left = g.veh_fuel_left()
            burn = g.veh["data"].get("fuel_t", 0.0)
            self.info.text = ("Yakıt: [b]%s[/b] (yanan %s)  ·  odun 5 sn, kömür 20 sn, sarı sıvı kovası 3 dk" % (
                _fmt(left), _fmt(burn))) if left else \
                "[color=ff9a7a]Yakıt yok:[/color] çantandan odun, kömür ya da sarı sıvı kovası seç, Yakıta Koy."
            sel = g.inventory.slots[self.sel] if self.sel is not None else None
            self.btn_fuel.disabled = not (sel and fuel_value(sel[0]) > 0)
        else:
            used = sum(1 for x in inv.slots if x)
            self.info.text = "Yakıtsız araç  ·  Depo: %d / %d yuva dolu" % (used, len(inv.slots))
        self.btn_store.disabled = self.sel is None


def open_vehicle_panel(screen):
    if getattr(screen.game, "veh", None) is None:
        return False
    screen.open_panel(VehiclePanel(screen))
    return True
