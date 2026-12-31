"""v1.0.0.3.7 araçlar: binilen aracın çizimi ve aracın penceresi (depo, yedek yakıt, Çantayı Aç, İn, Topla).

Pencere Çanta düğmesiyle açılır (araçtayken). Sol: çanta, sağ: aracın deposu; eşyaya dokununca öbür tarafa geçer
(yakıt eşyası yakıt yuvasına). Tema sistemine uyar (BasePanel)."""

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
from .v1044_zoom import based

_DONE = []


def install():
    if _DONE:
        return
    _DONE.append(True)
    from .renderer import WorldView
    _dp = WorldView._draw_player

    def _draw_player(self, pool, p, remote=False):
        g = p if remote else self.game                 # 1.0.0.4: öteki oyuncu da aracında görünür
        o = getattr(g, "veh", None)
        if o is None:
            return _dp(self, pool, p, remote)
        from .v1037_liquids import dyed_body, new_dye
        col = new_dye(o)
        tex = dyed_body(self.sprites.tex.get(o["kind"]), col)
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
            front = dyed_body(self.sprites.tex.get("veh_balloon_front"), col)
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


class _Line(Widget):
    """Çanta ile depo arasındaki ince dikey çizgi."""

    def __init__(self, **kw):
        super().__init__(size_hint_x=None, width=dp(9), **kw)
        from kivy.graphics import Color, Rectangle
        with self.canvas:
            self._c = Color(0, 0, 0, 0.22)
            self._r = Rectangle()
        self.bind(pos=self._upd, size=self._upd)

    def _upd(self, *a):
        self._r.pos = ((self.x + self.width / 2.0) - dp(0.75), self.y)
        self._r.size = (dp(1.5), self.height)


class _FuelBar(Widget):
    def __init__(self, **kw):
        super().__init__(size_hint_y=None, height=dp(10), **kw)
        from kivy.graphics import Color, Rectangle
        with self.canvas:
            Color(0, 0, 0, 0.28)
            self._bg = Rectangle()
            Color(0.93, 0.66, 0.2, 1)
            self._fg = Rectangle()
        self.frac = 0.0
        self.bind(pos=self._upd, size=self._upd)

    def set(self, frac):
        self.frac = max(0.0, min(1.0, frac))
        self._upd()

    def _upd(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._fg.pos, self._fg.size = self.pos, (self.width * self.frac, self.height)


def g44(g):
    if not hasattr(g, "_n44"):
        g._n44 = g.cols
    return g._n44


class VehiclePanel(BasePanel):
    """v1.0.0.3.7 (kullanıcı, onaylı sade taslak): orta boy pencere. Solda Çanta, sağda Depo (araca göre 6x6 /
    5x5 / 4x4), aynı yuva boyu, aralarında ince çizgi. Yakıtlı araçta deponun altında Yakıt + 4 yuva, çantanın
    altında Kalan yakıt ve ince çubuk. Eşyaya dokununca öbür tarafa geçer (yakıt eşyası yakıt yuvasına).
    Altta ortalı küçük düğmeler: Çantayı Aç, İn, Topla."""

    BAG_COLS = 6
    STORE_CAP = "Depo (%dx%d)"
    STORE_COLS = 0
    BTN_W = 108
    spec = None
    ZOOM44 = False                      # 1.0.0.4.4 Pencere içi boyutu: pencere aynı, yuvalar büyür ve kendi bölmesinde kayar
    FUEL_FULL = 120.0                   # çubuk: 2 dk ve üstü dolu görünür

    @based
    def __init__(self, screen, **kw):
        kw.setdefault("size_hint", (None, None))
        super().__init__(screen, **kw)
        g = self.game
        o = self._store_obj()
        self.o = o
        self.boat = g.veh is None                 # v1.0.0.3.8: teknenin 3x3 deposu da bu pencereyle açılır
        if self.spec is not None:                 # 1.0.0.4.1: yük platformu / vagonu (ui/v1041_cargo.py)
            self.v = self.spec
        elif self.boat:
            from game.transport import BOATS, BOAT_STORE
            self.v = {"name": BOATS[o["kind"]]["name"], "fuel": False, "store": BOAT_STORE[o["kind"]]}
        else:
            self.v = VEH[o["kind"]]
        self.cols = self.STORE_COLS or int(round(math.sqrt(self.v["store"])))
        from .v1044_zoom import zk
        self._z = zk()
        rb = self.root_box
        rb.padding = (dp(16), dp(8), dp(16), dp(10))
        rb.spacing = dp(4)
        head = BoxLayout(size_hint_y=None, height=dp(34), padding=(dp(46), 0, dp(46), 0))
        head.add_widget(title_label(self.v["name"]))
        rb.add_widget(head)
        body = BoxLayout(spacing=dp(6))
        left = BoxLayout(orientation="vertical", spacing=dp(3))
        left.add_widget(self._cap("Çanta"))
        self.psv = ScrollView(do_scroll_x=False, bar_width=dp(3), size_hint_y=None)
        self.pgrid = GridLayout(cols=self.BAG_COLS, spacing=dp(4), size_hint=(None, None))
        self.psv.add_widget(self.pgrid)
        left.add_widget(self.psv)
        left.add_widget(Widget())
        if self.v["fuel"]:
            self.fuel_lbl = self._cap("")
            left.add_widget(self.fuel_lbl)
            self.fbar = _FuelBar()
            left.add_widget(self.fbar)
        self.lcol = left
        body.add_widget(left)
        body.add_widget(_Line())
        right = BoxLayout(orientation="vertical", spacing=dp(3))
        right.add_widget(self._cap(self.STORE_CAP % (self.cols, -(-self.v["store"] // self.cols))))
        self.sgrid = GridLayout(cols=self.cols, spacing=dp(4), size_hint=(None, None))
        self.ssv = None
        if self._z != 1.0:
            self.ssv = ScrollView(do_scroll_x=False, bar_width=dp(3), size_hint_y=None)
            self.ssv.add_widget(self.sgrid)
        right.add_widget(self.ssv or self.sgrid)
        right.add_widget(Widget())
        if self.v["fuel"]:
            frow = BoxLayout(size_hint_y=None, spacing=dp(8))
            self.frow = frow
            lb = self._cap("Yakıt")
            lb.size_hint = (None, 1)
            lb.width = dp(42)
            frow.add_widget(lb)
            self.fgrid = GridLayout(cols=FUEL_SLOTS, spacing=dp(4), size_hint=(None, None))
            frow.add_widget(self.fgrid)
            frow.add_widget(Widget())
            right.add_widget(frow)
        self.rcol = right
        body.add_widget(right)
        rb.add_widget(body)
        from .v1043_slots import add_name_line
        add_name_line(self, rb)
        bot = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(10))
        bot.add_widget(Widget())
        btns = (("Çantayı Aç", "wood", self._open_bag), ("İn", "green", self._leave), ("Topla", "red", self._pick))
        self.btns = {}
        for text, style, fn in self._buttons(btns[:1] if self.boat else btns):
            b = flat_button(text, style=style, font_size=sp(13), size_hint_x=None, width=dp(self.BTN_W))
            b.bind(on_release=lambda *a, f=fn: f())
            bot.add_widget(b)
            self.btns[text] = b
        bot.add_widget(Widget())
        self.bot = bot
        rb.add_widget(bot)
        self.corner_close()
        self.pslots = [self._slot(i, self._from_bag) for i in range(g.inventory.size)]
        for s in self.pslots:
            self.pgrid.add_widget(s)
        self.sslots = [self._slot(i, self._from_store) for i in range(self.v["store"])]
        for s in self.sslots:
            self.sgrid.add_widget(s)
        self.fslots = [self._slot(i, self._from_fuel) for i in range(FUEL_SLOTS if self.v["fuel"] else 0)]
        for s in self.fslots:
            self.fgrid.add_widget(s)
        if self._z != 1.0:
            zt = min(1.25, self._z)
            for w in self.walk(restrict=True):
                if isinstance(w, Label) and not isinstance(w.parent, SlotView) and w.font_size < sp(17):
                    w.font_size *= zt
            for b in self.btns.values():
                b.width *= zt
            for q in self.pslots + self.sslots + self.fslots:
                q.count_lbl.font_size *= self._z
        from kivy.core.window import Window
        Window.bind(size=self._fit)
        self.bind(on_dismiss=lambda *a: Window.unbind(size=self._fit))
        self._fit()
        self.refresh()

    def _store_obj(self):
        g = self.game
        return g.veh if g.veh is not None else g.boat_store_obj()

    def _buttons(self, btns):
        return btns

    @staticmethod
    def _cap(text):
        lb = Label(text=text, font_size=sp(13), size_hint_y=None, height=dp(20), halign="left", valign="middle",
                   color=TEXT_LIGHT)
        lb.bind(size=lambda l, z: setattr(l, "text_size", z))
        return lb

    def _slot(self, i, fn):
        s = SlotView(self.screen.sprites, index=i, size_hint=(None, None))
        # 1.0.0.4.3 (kullanıcı 22:12: "Yalnız sürükle bırak"): tek dokunuş taşımaz, adını gösterir
        return s

    @based
    def _fit(self, *a):
        """Yuva boyu (30–44 dp) depoya göre; çanta aynı boyda 6 sütun, sığmayan satırlar kayar. Pencere içeriğe
        göre boyutlanır ve ekranı geçmez."""
        from kivy.core.window import Window
        W, H = Window.size
        sp_ = dp(4)
        fuel = self.v["fuel"]
        fixed_h = dp(8 + 10 + 34 + 4 + 20 + 3 + 3 + 4 + 34 + 32) + (dp(3 + 34) if fuel else 0)
        rows = self.cols + (1 if fuel else 0)
        by_h = (H * 0.9 - fixed_h - self.cols * sp_) / rows
        by_w = (W * 0.86 - dp(32 + 6 + 9 + 6)) / (self.BAG_COLS + self.cols) - sp_
        s = max(dp(30), min(dp(44), by_h, by_w))
        gw = self.cols * s + (self.cols - 1) * sp_
        gh = self.cols * s + (self.cols - 1) * sp_
        bw = self.BAG_COLS * s + (self.BAG_COLS - 1) * sp_
        nrows = -(-len(self.pslots) // self.BAG_COLS)
        for c in self.pslots + self.sslots + self.fslots:
            c.size = (s, s)
        self.sgrid.size = (gw, gh)
        self.pgrid.size = (bw, nrows * s + (nrows - 1) * sp_)
        self.psv.size = (bw + dp(5), gh)
        self.lcol.size_hint_x = None
        self.lcol.width = bw + dp(5)
        self.rcol.size_hint_x = None
        self.rcol.width = max(gw, (dp(50) + FUEL_SLOTS * (s + sp_)) if fuel else gw)
        if fuel:
            self.fgrid.size = (FUEL_SLOTS * s + (FUEL_SLOTS - 1) * sp_, s)
            self.frow.height = s
        if self._z != 1.0:
            self._fit44(s, gw, gh, bw, sp_)
        body_h = dp(20 + 3) + gh + ((dp(3) + s) if fuel else 0)
        self.width = min(W * 0.96, self.lcol.width + self.rcol.width + dp(6 + 9 + 6 + 32))
        self.height = min(H * 0.96, body_h + dp(8 + 10 + 34 + 4 + 4 + 34 + 6 + 32))

    def _fit44(self, s, gw, gh, bw, gap):
        """Yuvalar ölçekli, sığan sütun kadar; iki bölme de kendi içinde kayar."""
        t = s * self._z
        for g, sv, ws, W in ((self.pgrid, self.psv, self.pslots, bw), (self.sgrid, self.ssv, self.sslots, gw)):
            n = max(1, min(g44(g), int((W + gap + 1) // (t + gap))))
            t2 = min(t, W)
            if self._z > 1:                                # büyütülen kareler bölmenin iki kenarına dayanır
                from .v1044_zoom import columns
                n, t2 = columns(W, t, gap, g44(g))
            g.cols = n
            rows = -(-len(ws) // n)
            for c in ws:
                c.size = (t2, t2)
            gx = (W - n * t2) / (n - 1.0) if n > 1 and self._z < 1 else gap      # küçülen kareler de iki kenara dayanır
            g.spacing = gx
            g.size = (n * t2 + (n - 1) * gx, rows * t2 + (rows - 1) * gx)
            sv.size_hint_x = None
            sv.size = (W + dp(5), gh)
        if self.v["fuel"] and self._z < 1:
            for c in self.fslots:
                c.size = (t, t)

    # --------------------------------------------------------------- işlemler: dokununca öbür tarafa
    def _from_bag(self, s):
        g = self.game
        sl = g.inventory.slots[s.index]
        if not sl:
            return
        if self.v["fuel"] and fuel_value(sl[0]) > 0 and any(f is None or (f[0] == sl[0] and sl[0] != "bucket_energy")
                                                            for f in self.o["data"]["fuel"]):
            g.veh_put_fuel(s.index)
        else:
            inv = self._inv()
            if g.inventory.transfer_slot_to(s.index, inv) == 0 and g.inventory.slots[s.index]:
                g.msg("Depo dolu.", 1.5)
            self._store(inv)
        self.refresh()

    def _inv(self):
        from game.inventory import Inventory
        inv = Inventory(self.v["store"])
        inv.load_list(self.o["data"].get("items", []))
        return inv

    def _store(self, inv):
        self.o["data"]["items"] = inv.to_list()
        if self.game.is_client:                        # misafir: Host doğrular ve uygular
            self.game._depot_send(inv.to_list())
        elif self.boat:
            self.game.world.mark_changed(self.o)

    def _from_store(self, s):
        g = self.game
        inv = self._inv()
        if inv.transfer_slot_to(s.index, g.inventory) == 0 and inv.slots[s.index]:
            g.msg("Envanter dolu.", 1.5)
        self._store(inv)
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
        scr.open_panel(InventoryPanel(scr))

    def refresh(self):
        g = self.game
        if (g.veh is None and not self.boat) or (self.boat and g.boat_obj() is None):
            return
        if g.is_client:                                # Host'tan gelen durum aracı yeniden kurar
            self.o = g.boat_store_obj() if self.boat else g.veh
        for s in self.pslots:
            s.set(g.inventory.slots[s.index])
        inv = self._inv()
        for s in self.sslots:
            s.set(inv.slots[s.index])
        if self.v["fuel"]:
            fl = g.veh_fuel_inv()
            for s in self.fslots:
                s.set(fl.slots[s.index])
            left = g.veh_fuel_left() or 0.0
            self.fuel_lbl.text = "Kalan yakıt  [b]%s[/b]" % _fmt(left) if left else "Yakıt yok"
            self.fuel_lbl.markup = True
            self.fbar.set(left / self.FUEL_FULL)


def open_vehicle_panel(screen):
    g = screen.game
    if getattr(g, "veh", None) is None and (getattr(g, "boat", None) is None or g.boat_store_obj() is None):
        return False
    screen.open_panel(VehiclePanel(screen))
    return True
