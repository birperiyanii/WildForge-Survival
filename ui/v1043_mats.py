"""1.0.0.4.3 Malzeme Penceresi ve Yapı Planı arayüzü (kullanıcı kararı 2026-12-28 00:20-00:25).

* Malzeme Penceresi: İnşa çubuğundaki Malzeme düğmesi açar. Sekmeler Odun / Taş / Blok / Metal; eldekiler önce, üstte son
  kullanılan 5 malzeme. Her kutuda seçili parçanın o malzemeyle görünüşü, adı ve eldeki adet.
* Yapı Planı: İnşa çubuğundaki Plan düğmesi. Alan parmakla seçilip kaydedilir; malzeme yetince başka yere tek seferde
  kurulur. Kurulacak yer dünyada yeşil/kırmızı karolarla görünür, dokununca yer değişir."""

from kivy.graphics import Color, InstructionGroup, PopMatrix, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from game.config import TILE
from game.items import ITEMS
from game.v1043 import plans43 as PL
from .hud import SlotView, flat_button
from .theme import GOLD, IconButton
from .v1043_inv import CREAM, SOFT, DesignPanel, NameSlot

GOOD, BAD = "a8f0a0", "ff9a88"
_DONE = []


def _own(g, m):
    return sum(s[1] for s in g.inventory.slots if s and s[0] == m)


class MatSlot(NameSlot):
    """Malzeme kutusu: simge o malzemeden parçadır, sağ üstte eldeki adet."""
    mat = None

    def show(self, tex, name, n, sel):
        self.k = self.k or 1.0
        self.item = self.mat
        self._icon.texture = tex
        self._iconc.a = 1 if n or n is None else 0.45
        self.count_lbl.text = "" if n is None else str(n)
        self._bg.texture = self.sprites.ui["ui_slot_sel" if sel else "ui_slot"]
        if self.name_lbl.text != name:
            self.name_lbl.text = name
        self.name_lbl.color = CREAM if n or n is None else (0.78, 0.76, 0.72, 1)
        self._layout()


class MaterialPanel(DesignPanel):
    DW, DH = 1000.0, 660.0
    FRAC = (0.9, 0.92)
    COLS = 6

    def __init__(self, screen, piece, on_pick, **kw):
        super().__init__(screen, **kw)
        from game.v1043.blocks43 import TABS, tab_of
        g = self.game
        self.piece, self.on_pick = piece, on_pick
        cur = g.build_wood()
        self.tab = tab_of(cur) if cur else "odun"
        self.put(Label(text="Malzeme: " + ITEMS[piece]["name"], bold=True, color=GOLD, halign="left", valign="middle",
                       shorten=True), (28, 14, 420, 42), 25)
        self.close_at(942, 10)
        self.tabs = {}
        for i, (k, nm) in enumerate(TABS):
            b = self.btn(nm, (456 + i * 118, 15, 110, 40), lambda k=k: self._tab(k), fs=18)
            self.tabs[k] = b
        self.put(Label(text="Son kullanılan", color=SOFT, halign="left", valign="middle"), (28, 66, 200, 26), 16)
        self.recent = []
        self.auto = self._cell((28, 94, 150, 78), None)
        for i in range(5):
            self.recent.append(self._cell((28 + (i + 1) * 157, 94, 150, 78), None))
        self.sv = self.put(ScrollView(do_scroll_x=False, bar_width=dp(4)), (24, 190, 956, 450))
        self.grid = GridLayout(cols=self.COLS, size_hint_y=None)
        self.grid.bind(minimum_height=self.grid.setter("height"))
        self.sv.add_widget(self.grid)
        self.cells = []
        self.start()

    def zoom44(self, z):
        from . import v1044_zoom as Z
        h = 78 * z
        for c in [self.auto] + self.recent:
            r = Z.rect(self, c)
            Z.move(self, c, (r[0], r[1], r[2], h))
        Z.move(self, self.sv, (24, 94 + h + 18, 956, 640 - 112 - h))
        for b in self.tabs.values():
            Z.fit(b)

    def _cell(self, rect, mat):
        c = MatSlot(self.screen.sprites)
        c.mat = mat
        c.bind(on_release=lambda w: self._pick(w))
        return self.put(c, rect)

    def _tab(self, k):
        self.tab = k
        self.refresh()
        self.sv.scroll_y = 1

    def _pick(self, c):
        if c.opacity < 0.1:
            return
        g = self.game
        g.build_set_mat(c.mat)
        if g.is_client:
            g.do43("bmat", c.mat)
        self.on_pick()
        self.dismiss()

    def mats(self, tab):
        from game.v1043.blocks43 import all_mats, allowed, tab_of
        from game.v1043.dyes43 import color_of
        ms = [m for m in all_mats() if tab_of(m) == tab and allowed(self.piece, m)
              and (not color_of(m) or _own(self.game, m) or self.game.rules.get("creative"))]        # boyalı sıva yalnız varsa
        order = {m: i for i, m in enumerate(ms)}
        return sorted(ms, key=lambda m: (0 if _own(self.game, m) else 1, order[m]))

    def _show(self, c, m, cur):
        from .v1043_blocks import piece_icon
        c.show(piece_icon(self.screen.sprites, self.piece, m), ITEMS[m]["name"], _own(self.game, m), m == cur)

    def refresh(self):
        from .theme import kind_txt
        g = self.game
        cur = g.build_wood()
        for k, b in self.tabs.items():
            on = k == self.tab
            b.opacity = 1.0 if self.mats(k) else 0.45
            b.disabled = not self.mats(k)
            b.background_normal = b.background_normal
            style(b, "green" if on else "wood")
        self.auto.mat = None
        self.auto.show(self.screen.sprites.icon(self.piece), "Otomatik", None, cur is None)
        from game.v1043.blocks43 import allowed
        rec = [m for m in g.recent43 if allowed(self.piece, m)][:5]
        for i, c in enumerate(self.recent):
            c.opacity = 1 if i < len(rec) else 0
            if i < len(rec):
                c.mat = rec[i]
                self._show(c, rec[i], cur)
        ms = self.mats(self.tab)
        while len(self.cells) < len(ms):
            c = MatSlot(self.screen.sprites, size_hint_y=None)
            c.bind(on_release=lambda w: self._pick(w))
            self.cells.append(c)
        self.grid.clear_widgets()
        for c, m in zip(self.cells, ms):
            c.mat = m
            self.grid.add_widget(c)
            self._show(c, m, cur)
        self._fit()

    def _fit(self, *a):
        super()._fit(*a)
        k = self._k
        z = self._z44
        self.grid.spacing = 7 * k
        self.grid.cols = max(3, int(self.COLS / z + 0.3)) if z != 1.0 else self.COLS
        self.grid.padding = (4 * k, 2 * k, 10 * k, 2 * k)
        for c in self.cells:
            c.k = k * z
            c.height = 78 * k * z
            c._layout()


def style(b, kind):
    from .hud import flat_button
    ref = flat_button("", style=kind)
    b.background_normal, b.background_down, b.color = ref.background_normal, ref.background_down, ref.color


# ====================================================================== Yapı Planı
class PlanView(Widget):
    """Planın üstten küçük resmi: her parça kendi malzemesinin rengiyle bir karo."""

    def __init__(self, sprites, plan, **kw):
        super().__init__(**kw)
        self.sprites, self.plan = sprites, plan
        self.bind(pos=self.draw, size=self.draw)

    def draw(self, *a):
        from .v1043_blocks import piece_icon
        self.canvas.clear()
        p = self.plan
        if not p or self.width < 4:
            return
        s = min(self.width / float(p["w"]), self.height / float(p["h"]))
        x0, y0 = (self.x + self.width / 2.0) - s * p["w"] / 2, (self.y + self.height / 2.0) - s * p["h"] / 2
        with self.canvas:
            for dx, dy, piece, mat, _r, _s in sorted(p["parts"], key=lambda q: PL.ORDER.get(q[2], 5)):
                Color(1, 1, 1, 0.55 if piece == "wood_roof" else 1)
                Rectangle(texture=piece_icon(self.sprites, piece, mat), pos=(x0 + dx * s, y0 + dy * s), size=(s, s))


class PlanRow(ButtonBehavior, BoxLayout):
    pass


class PlanPanel(DesignPanel):
    DW, DH = 960.0, 640.0
    FRAC = (0.86, 0.9)

    def __init__(self, screen, **kw):
        super().__init__(screen, **kw)
        from .pause import Box
        self.i = 0
        self.put(Label(text="Yapı Planı", bold=True, color=GOLD, halign="left", valign="middle"), (28, 14, 300, 42), 27)
        self.btn_new = self.btn("Yeni Plan", (620, 15, 220, 42), self._new, "green", 19)
        self.close_at(902, 10)
        self.sv = self.put(ScrollView(do_scroll_x=False, bar_width=dp(4)), (24, 72, 380, 544))
        self.list = GridLayout(cols=1, size_hint_y=None)
        self.list.bind(minimum_height=self.list.setter("height"))
        self.sv.add_widget(self.list)
        self.put(Box("ui_panel_dark", border=16, disp=12), (420, 72, 516, 544))
        self.view = self.put(PlanView(screen.sprites, None), (560, 90, 236, 200))
        self.nm = self.put(Label(text="", bold=True, color=GOLD, halign="center", valign="middle", shorten=True), (440, 296, 476, 34), 23)
        self.need = self.put(Label(text="", markup=True, color=CREAM, halign="center", valign="top"), (440, 334, 476, 200), 17)
        self.b_put = self.btn("Kur", (700, 552, 216, 50), self._put, "green", 22)
        self.b_ren = self.btn("Adını Değiştir", (440, 552, 150, 50), self._name, fs=16)
        self.b_del = self.btn("Sil", (600, 552, 90, 50), self._del, "red", 17)
        self.empty = self.put(Label(text="", color=SOFT, halign="center", valign="middle"), (440, 200, 476, 200), 19)
        self.sure = False
        self.start()

    def zoom44(self, z):
        from . import v1044_zoom as Z
        y = Z.feet(self, (self.b_put, self.b_ren, self.b_del), 602, z)
        Z.wide(self, z, (432, 84, 492, y - 8 - 84), tail=self.need, skip=(self.empty,))

    def _new(self):
        self._leave_to("save", None)

    def _put(self):
        self._leave_to("put", self.i)

    def _leave_to(self, mode, i):
        scr = self.screen
        self.dismiss()
        scr.toggle_build(False)
        start_mode(scr, mode, i)

    def _name(self):
        from .v1040_nameask import NameAsk
        g, i = self.game, self.i
        if i < len(g.plans43):
            NameAsk("Planın adı", g.plans43[i]["name"], lambda t: (g.do43("plan_name", i, t), self.refresh()), limit=24).open()

    def _del(self):
        if not self.sure:
            self.sure = True
            self.b_del.text = "Emin misin?"
            return
        self.game.do43("plan_del", self.i)
        self.i = max(0, self.i - 1)
        self.refresh()

    def _sel(self, i):
        self.i = i
        self.refresh()

    def refresh(self):
        g = self.game
        ps = g.plans43
        self.sure = False
        self.b_del.text = "Sil"
        self.list.clear_widgets()
        self.rows = []
        for i, p in enumerate(ps):
            b = flat_button("%s   %d×%d" % (p["name"], p["w"], p["h"]), style="green" if i == self.i else "wood", size_hint_y=None)
            b.bind(on_release=lambda w, i=i: self._sel(i))
            self.list.add_widget(b)
            self.rows.append(b)
        ok = bool(ps)
        for w in (self.b_put, self.b_ren, self.b_del, self.view, self.nm, self.need):
            w.opacity = 1 if ok else 0
            w.disabled = not ok
        self.empty.text = "" if ok else "Henüz plan yok.\nYeni Plan'a dokun, kurduğun yapının üstünde\nparmağını sürükleyip alanı seç."
        self.view.plan = ps[min(self.i, len(ps) - 1)] if ok else None
        self.view.draw()
        if ok:
            self.i = min(self.i, len(ps) - 1)
            p = ps[self.i]
            self.nm.text = "%s · %d parça" % (p["name"], len(p["parts"]))
            lack = PL.lacking(g, p)
            rows = []
            for k, n in sorted(PL.needs(g, p).items(), key=lambda q: -q[1])[:12]:
                have = g.inventory.count(k)
                rows.append("[color=%s]%s: %d/%d[/color]" % (BAD if k in lack else GOOD, "Odun (her tür)" if k == "wood" else
                                                             ITEMS[k]["name"], have, n))
            self.need.text = "\n".join("     ".join(rows[j:j + 2]) for j in range(0, len(rows), 2))
            self.b_put.opacity = 1
        self._fit()

    def _fit(self, *a):
        super()._fit(*a)
        self.list.spacing = 8 * self._k
        for b in getattr(self, "rows", ()):
            b.height = 52 * self._k * self._z44
            b.font_size = 18 * self._k * self._z44


class PlanBar(BoxLayout):
    """Dünyada alan seçerken / plan kurarken üstte duran küçük çubuk."""

    def __init__(self, screen, mode, i, **kw):
        from .hud import panel_bg
        from kivy.core.window import Window
        super().__init__(size_hint=(None, None), size=(min(dp(470), Window.width * 0.54), dp(50)), padding=(dp(12), dp(7)),
                         spacing=dp(6), pos_hint={"center_x": 0.48, "top": 0.985}, **kw)
        panel_bg(self, "ui_plate")
        self.screen, self.mode, self.i = screen, mode, i
        self.lbl = Label(text="", markup=True, bold=True, color=CREAM, font_size=sp(13), halign="left", valign="middle")
        self.lbl.bind(size=lambda l, z: setattr(l, "text_size", z))
        self.add_widget(self.lbl)
        self.ok = None
        if mode == "put":
            self.ok = flat_button("Buraya Kur", style="green", size_hint_x=None, width=dp(98), font_size=sp(14))
            self.ok.bind(on_release=lambda *a: self._go())
            self.add_widget(self.ok)
        b = flat_button("Vazgeç", style="wood", size_hint_x=None, width=dp(72), font_size=sp(14))
        b.bind(on_release=lambda *a: stop_mode(self.screen))
        self.add_widget(b)
        self.cancel = b

    def on_touch_down(self, t):
        return super().on_touch_down(t) or self.collide_point(*t.pos)

    def _go(self):
        g, st = self.screen.game, self.screen.plan43
        if g.is_client:
            g.do43("plan_put", self.i, *st["at"])
            stop_mode(self.screen)
        elif g.do43("plan_put", self.i, *st["at"]):
            stop_mode(self.screen)


def start_mode(scr, mode, i):
    stop_mode(scr)
    g = scr.game
    px, py = int(g.player.x // TILE), int(g.player.y // TILE)
    scr.plan43 = {"mode": mode, "i": i, "at": (px + 1, py + 1), "a": None, "b": None, "uid": None, "t": 0}
    scr.planbar43 = PlanBar(scr, mode, i)
    scr.root.add_widget(scr.planbar43)


def stop_mode(scr):
    b = scr.__dict__.get("planbar43")
    if b is not None and b.parent is not None:
        b.parent.remove_widget(b)
    scr.planbar43 = scr.plan43 = None


def _tile(view, pos):
    wx, wy = view.screen_to_world(*pos)
    return int(wx // TILE), int(wy // TILE)


def _draw(view):
    scr = getattr(view, "screen_ref", None)
    st = getattr(scr, "plan43", None)
    grp = view.__dict__.get("_plan43")
    if grp is None:
        if st is None:
            return
        grp = view._plan43 = InstructionGroup()
        idx = max((i for i, c in enumerate(view.canvas.children) if isinstance(c, PopMatrix)), default=None)
        view.canvas.add(grp) if idx is None else view.canvas.insert(idx, grp)
    grp.clear()
    g = view.game
    if st is None or g is None:
        return
    T = float(TILE)

    def box(x, y, c, a=0.28, tex=None):
        grp.add(Color(c[0], c[1], c[2], a))
        grp.add(Rectangle(pos=(x * T, y * T), size=(T, T)))
        grp.add(Color(c[0], c[1], c[2], 0.95))
        for r in ((x * T, y * T, T, 1.5), (x * T, y * T + T - 1.5, T, 1.5), (x * T, y * T, 1.5, T), (x * T + T - 1.5, y * T, 1.5, T)):
            grp.add(Rectangle(pos=r[:2], size=r[2:]))
        if tex is not None:
            grp.add(Color(1, 1, 1, 0.72))
            grp.add(Rectangle(texture=tex, pos=(x * T + 2, y * T + 2), size=(T - 4, T - 4)))
    if st["mode"] == "save":
        if st["a"] is None:
            scr.planbar43.lbl.text = "Yapının üstünde parmağını sürükle (en çok 16×16)."
            return
        x0, y0, x1, y1 = PL.clip_rect(st["a"], st["b"])
        parts = PL.capture(g, x0, y0, x1, y1)
        have = {(x0 + p[0], y0 + p[1]) for p in parts}
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                box(x, y, (0.42, 1, 0.42) if (x, y) in have else (1, 1, 1), 0.28 if (x, y) in have else 0.08)
        scr.planbar43.lbl.text = "%d×%d alan · %d parça" % (x1 - x0 + 1, y1 - y0 + 1, len(parts))
        return
    if st["i"] >= len(g.plans43):
        stop_mode(scr)
        return
    from .v1043_blocks import piece_icon
    plan = g.plans43[st["i"]]
    cs = PL.cells(g, plan, *st["at"])
    for x, y, piece, mat, _r, ok in cs:
        box(x, y, (0.42, 1, 0.42) if ok else (1, 0.3, 0.3), 0.25, piece_icon(scr.app.sprites, piece, mat))
    bad = sum(1 for c in cs if not c[5])
    lack = PL.lacking(g, plan)
    scr.planbar43.lbl.text = plan["name"] + ("  [color=%s]%d karo uygun değil[/color]" % (BAD, bad) if bad else
                                             "  [color=%s]Malzeme eksik[/color]" % BAD if lack else
                                             "  [color=%s]Uygun[/color]" % GOOD)


def install():
    if _DONE:
        return
    _DONE.append(1)
    from . import build as B
    from . import renderer as R
    WV = R.WorldView
    down, move, up, render = WV.on_touch_down, WV.on_touch_move, WV.on_touch_up, WV.render

    def st_of(view):
        scr = getattr(view, "screen_ref", None)
        return getattr(scr, "plan43", None) if scr is not None and scr.panel is None else None

    def on_touch_down(self, t):
        st = st_of(self)
        if st is None or not self.collide_point(*t.pos) or self.screen_ref._over_hud(t.pos):
            return down(self, t)
        st["uid"] = t.uid
        if st["mode"] == "save":
            st["a"] = st["b"] = _tile(self, t.pos)
        else:
            x, y = _tile(self, t.pos)
            p = self.game.plans43[st["i"]]
            st["at"] = (x - p["w"] // 2, y - p["h"] // 2)
        t.grab(self)
        return True

    def on_touch_move(self, t):
        st = st_of(self)
        if st is None or st["uid"] != t.uid:
            return move(self, t)
        x, y = _tile(self, t.pos)
        if st["mode"] == "save":
            st["b"] = (x, y)
        else:
            p = self.game.plans43[st["i"]]
            st["at"] = (x - p["w"] // 2, y - p["h"] // 2)
        return True

    def on_touch_up(self, t):
        st = st_of(self)
        if st is None or st["uid"] != t.uid:
            return up(self, t)
        if t.grab_current is not self:
            return True
        t.ungrab(self)
        st["uid"] = None
        if st["mode"] == "save":
            scr, g = self.screen_ref, self.game
            x0, y0, x1, y1 = PL.clip_rect(st["a"], st["b"])
            st["a"] = None
            if g.do43("plan_save", x0, y0, x1, y1) or g.is_client:
                stop_mode(scr)
                scr.open_panel(PlanPanel(scr))
                scr.panel.i = max(0, len(g.plans43) - 1)
                scr.panel.refresh()
        return True

    def render43(self):
        render(self)
        try:
            _draw(self)
        except Exception:                                  # yalnız çizim: hata oyunu durdurmasın
            import traceback
            traceback.print_exc()

    WV.on_touch_down, WV.on_touch_move, WV.on_touch_up, WV.render = on_touch_down, on_touch_move, on_touch_up, render43

    BB = B.BuildBar
    init = BB.__init__

    def __init__(self, screen, **kw):
        init(self, screen, **kw)
        self.b_mat.unbind_uid("on_release", self._mat_uid)
        self.b_mat.bind(on_release=lambda *a: self._open_mats())
        self.b_plan = B.BarButton("grid4", "Plan")
        self.b_plan.bind(on_release=lambda *a: screen.open_panel(PlanPanel(screen)))
        self.btns = self.btns[:3] + (self.b_plan,) + self.btns[3:]
        self.add_widget(self.b_plan)
        self._lay()

    def _open_mats(self):
        g = self._game()
        if g.build is not None and not g.build["remove"]:
            self.screen.open_panel(MaterialPanel(self.screen, g.build["piece"], lambda: setattr(self, "_sig", None)))

    BB.__init__, BB._open_mats = __init__, _open_mats
