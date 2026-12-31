"""1.0.0.4.3 bütün eşya kutulu pencerelerde (kullanıcı isteği): sürükle-bırak ve basılı tutunca yığın listesi.

Pencere drag_groups() ile bölümlerini bildirir: [Group]. Taşıma kuralları game/v1043/slots43.py'dedir; dokunarak
aktarma eskisi gibi çalışır. Kayan listede: dikey hızlı hareket listeyi kaydırır, kısa basılı tutup çekmek ya da yana
çekmek eşyayı taşır."""

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from game.v1043.maps43 import map_title
from game.items import ITEMS, stack_size
from game.v1043 import slots43 as S

HOLD, ARM = 0.45, 0.16


class Group(object):
    """Bir bölüm: views (SlotView listesi), inv() -> Inventory, save(inv) -> kaydet."""
    first = 0                                      # bölünen yığın önce bu yuvadan sonrasına konur

    def __init__(self, panel, views, inv=None, save=None, first=0):
        self.panel, self.views, self._inv, self._save, self.first = panel, views, inv, save, first

    def index(self, v):
        return v.index

    def inv(self):
        return self._inv()

    def save(self, inv):
        if self._save:
            self._save(inv)

    def slot(self, i):
        inv = self.inv()
        return inv.slots[i] if inv is not None and 0 <= i < len(inv.slots) else None

    def put(self, src, i, j, n):
        """Başka bölümden buraya; None: genel kural geçerli."""
        return None

    def take(self, i, dst, j, n):
        return None

    def part(self, i, n):
        inv = self.inv()
        ok = S.part(inv, i, n, self.first) is not None
        if ok:
            self.save(inv)
        else:
            self.panel.game.msg("Bölmek için boş bir yuva gerekli.", 1.8)
        return ok

    def gather(self, i):
        inv = self.inv()
        got = S.gather(inv, i)
        if got:
            self.save(inv)
        else:
            self.panel.game.msg("Birleşecek başka yığın yok.", 1.8)
        return got > 0


def bag_group(panel, views):
    """Oyuncunun envanteri (hızlı erişim dahil)."""
    from game.game_state import HOTBAR
    return Group(panel, views, lambda: panel.game.inventory, None, HOTBAR)


class KitGroup(Group):
    def index(self, v):
        return v.eq[4:]

    def slot(self, k):
        return self.panel.game.kit_get(k)

    def put(self, src, i, k, n):
        g = self.panel.game
        if isinstance(src, KitGroup):
            return bool(g.kit_swap(i, k))
        return bool(g.kit_put(i, k)) if is_player(src) else False

    def take(self, k, dst, j, n):
        return bool(self.panel.game.kit_take(k, j)) if is_player(dst) else False

    part = gather = lambda self, *a: False


class EquipGroup(Group):
    def index(self, v):
        return v.eq

    def slot(self, k):
        return self.panel.game.equipment.get(k)

    def put(self, src, i, k, n):
        g = self.panel.game
        if not is_player(src):
            return False
        s = g.inventory.slots[i]
        if s and g.equip_slot_for(s[0], k) is None:
            g.msg("%s bu yuvaya takılamaz." % ITEMS[s[0]]["name"], 1.8)
            return False
        g.equip(i, k)
        return True

    def take(self, k, dst, j, n):
        if not is_player(dst):
            return False
        self.panel.game.unequip(k)
        return True

    part = gather = lambda self, *a: False


class SatchelGroup(Group):
    """Kese penceresinin iki yanı; istek Host'ta da aynı kuralla çalışır. side 0: envanter, 1: kese."""

    def __init__(self, panel, views, side):
        Group.__init__(self, panel, views)
        self.side = side

    def slot(self, i):
        inv = self.panel.game.inventory if self.side == 0 else self.panel.bag_inv
        return inv.slots[i] if 0 <= i < inv.size else None

    def _do(self, *a):
        self.panel.game.do43("bag43", self.panel.ref, *a)
        return True

    def put(self, src, i, j, n):
        if isinstance(src, SatchelGroup):
            return self._do("move", src.side, i, self.side, j, n)
        return False

    def part(self, i, n):
        return self._do("part", self.side, i, 0, 0, n)

    def gather(self, i):
        return self._do("gather", self.side, i)


class TapGroup(Group):
    """Yeri seçilmeyen bölüm (hayvan çantası, Depo): karşı tarafa bırakmak dokunmakla aynı işi yapar."""

    def __init__(self, panel, views, slots, send):
        Group.__init__(self, panel, views)
        self.slots, self.send = slots, send

    def slot(self, i):
        s = self.slots()
        return s[i] if 0 <= i < len(s) else None

    def put(self, src, i, j, n):
        if src is self or not isinstance(src, TapGroup):
            return False
        src.send(i)
        return True

    part = gather = lambda self, *a: False


def is_player(gr):
    return type(gr) is Group and gr._inv is not None and gr.inv() is gr.panel.game.inventory


def transfer(src, i, dst, j, n=None):
    """Bölümler arasında taşıma. Özel bölüm kendi kuralını uygular."""
    r = dst.put(src, i, j, n)
    if r is None:
        r = src.take(i, dst, j, n)
    if r is not None:
        return r
    a = src.inv()
    b = a if dst is src else dst.inv()
    if a is None or b is None:
        return False
    if a is not b and b is not src.panel.game.inventory and a.slots[i] and S.is_bag(a.slots[i][0]) and getattr(dst, "nobag", False):
        return False
    if not S.move(a, i, b, j, n):
        return False
    if a is not src.panel.game.inventory:
        src.save(a)
    if b is not a:
        dst.save(b)
    elif a is src.panel.game.inventory:
        pass
    return True


# ====================================================================== sürükleme
def groups_of(panel):
    f = getattr(panel, "drag_groups", None)
    try:
        return f() if f else ()
    except (AttributeError, KeyError, TypeError):
        return ()


def shown(v, x, y):
    """Nokta bu yuvada mı (kayan listede kırpılmışsa hayır)."""
    if v.get_root_window() is None or not v.collide_point(*v.to_widget(x, y)):
        return False
    p = v.parent
    while p is not None and p is not Window:
        if isinstance(p, ScrollView) and not p.collide_point(*p.parent.to_widget(x, y)):   # kendi to_widget'ı kaydırma payını ekler
            return False
        if p.parent is p:
            break
        p = p.parent
    return True


def in_scroll(v):
    p = v.parent
    while p is not None and p is not Window:
        if isinstance(p, ScrollView):
            return p.viewport_size[1] > p.height + dp(2)
        if p.parent is p:
            break
        p = p.parent
    return False


def find(panel, x, y):
    for gr in groups_of(panel):
        for v in gr.views:
            if shown(v, x, y):
                return gr, v
    return None


def under(panel):
    """Üst üste açılmış pencerelerde alttaki (Ekipman altındaki envanter)."""
    return getattr(panel, "under43", None)


def hit(panel, x, y):
    if panel.collide_point(x, y) or under(panel) is None:
        return find(panel, x, y)
    return find(under(panel), x, y)


LIVE = []                                          # ekranda gölgesi olan sürükleme (en çok bir tane)


def drop_all():
    """1.0.0.4.4: yarıda kalan sürüklemenin gölgesi ekranda kalmasın (ikinci parmak, kapanan pencere, çağrı gelmesi)."""
    for d in list(LIVE):
        d.clear()


class Drag(object):
    def __init__(self, panel, t, gr, v):
        self.panel, self.uid, self.gr, self.v, self.i = panel, t.uid, gr, v, gr.index(v)
        self.t = t
        self.x, self.y, self.t0 = t.x, t.y, Clock.get_time()
        self.on = False
        self.dead = False
        self.menu = False
        self.scroll = in_scroll(v)
        self.ghost = self.mark = None
        self.ev = Clock.schedule_once(self._hold, HOLD)

    def _free(self):
        """Dokunmayı düğmeden ve kayan listeden alır (bırakınca dokunma sayılmasın, liste kaymasın)."""
        for r in list(self.t.grab_list):
            w = r()
            if w is None:
                continue
            if isinstance(w, ScrollView):
                w._touch = None
            if hasattr(w, "state"):
                w.state = "normal"
            self.t.ungrab(w)
        self.v.state = "normal"

    def _hold(self, dt):
        if self.on or self.dead or not self.gr.slot(self.i):
            return
        self.menu = True
        self._free()
        self.panel._sup43 = True
        StackMenu(self.panel, self.gr, self.i, self.v).open()

    def start(self, t):
        self.on = True
        self.ev.cancel()
        self._free()
        s = min(self.v.width, self.v.height) * 0.95
        gh = Widget(size_hint=(None, None), size=(s, s))
        with gh.canvas:
            Color(0, 0, 0, 0.28)
            sh = Rectangle(texture=self.v._icon.texture, size=(s, s))
            Color(1, 1, 1, 0.96)
            ic = Rectangle(texture=self.v._icon.texture, size=(s, s))
        gh.bind(pos=lambda w, p: (setattr(ic, "pos", p), setattr(sh, "pos", (p[0] + dp(2), p[1] - dp(4)))))
        if self.v.count_lbl.text:
            lb = Label(text=self.v.count_lbl.text, font_size=sp(13), bold=True, outline_width=2,
                       outline_color=(0, 0, 0, 1), size=(s, s), halign="right", valign="bottom", text_size=(s, s))
            gh.add_widget(lb)
            gh.bind(pos=lambda w, p: setattr(lb, "pos", p))
        drop_all()
        self.ghost = gh
        self.old = self.v._iconc.a
        self.v._iconc.a = 0.3
        LIVE.append(self)
        Window.add_widget(gh)
        self.watch = Clock.schedule_interval(self._watch, 0.25)

    def _watch(self, dt):
        """Dokunma bittiyse ya da pencere kapandıysa gölge silinir."""
        from kivy.base import EventLoop
        if self not in LIVE:
            return False
        if self.panel.get_root_window() is None or (self.t not in EventLoop.touches and not getattr(self.t, "fake43", False)):
            self.dead = True
            self.clear()
            return False

    def clear(self):
        """Gölgeyi ve işaretleri kaldırır; kaç kez çağrılırsa çağrılsın zararsızdır."""
        self.ev.cancel()
        if self in LIVE:
            LIVE.remove(self)
        if not self.on:
            return
        self.on = False
        self.watch.cancel()
        gh, self.ghost = self.ghost, None
        if gh is not None and gh.parent is not None:
            gh.parent.remove_widget(gh)
        try:
            self._mark(False)
        finally:
            self.mark = None
            self.v._iconc.a = self.old

    def move(self, t):
        d = abs(t.x - self.x) + abs(t.y - self.y)
        if not self.on and not self.dead and not self.menu and d > dp(12):
            held = Clock.get_time() - self.t0
            if self.scroll and held < ARM and abs(t.y - self.y) > abs(t.x - self.x) * 0.8:
                self.dead = True                       # liste kaydırılıyor
                self.ev.cancel()
                return False
            self.start(t)
        if self.on:
            s = self.ghost.width
            self.ghost.pos = (t.x - s / 2, t.y - s / 2 + dp(10))
            h = hit(self.panel, t.x, t.y)
            v = h[1] if h else None
            if v is not self.mark:
                self._mark(False)
                self.mark = v
                self._mark(True)
            return True
        return self.menu

    def _mark(self, on):
        v = self.mark
        if v is not None and v is not self.v:
            if on:
                self._mt = v._bg.texture
                v._bg.texture = v.sprites.ui["ui_slot_sel"]
            else:
                v._bg.texture = self._mt

    def end(self, t):
        self.ev.cancel()
        was = self.on
        self.clear()
        if was:
            h = hit(self.panel, t.x, t.y)
            ok = bool(h) and h[1] is not self.v and transfer(self.gr, self.i, h[0], h[0].index(h[1]))
            scr = self.panel.screen
            if ok:
                scr.app.play("place")
            refresh_all(self.panel)
        return was or self.menu


def refresh_all(panel):
    p = panel
    while p is not None:
        p.sel = None if hasattr(p, "eq_slots") or hasattr(p, "cells43") else getattr(p, "sel", None)
        if hasattr(p, "refresh"):
            p.refresh()
        p = under(p)


def add_name_line(panel, box, hint="Taşımak için sürükle. Adını görmek için dokun."):
    """Pencerenin altına dokunulan eşyanın adını yazan satır (kullanıcı 2026-12-29 21:53: kese, sandık, araç)."""
    lb = Label(text=hint, markup=True, bold=True, font_size=sp(17), size_hint_y=None, height=dp(28), halign="center",
               valign="middle", color=(1, 0.95, 0.82, 1), outline_width=1, outline_color=(0, 0, 0, 1), shorten=True)
    lb.bind(size=lambda l, z: setattr(l, "text_size", z))
    box.add_widget(lb)
    panel.name43 = lb


def name_line(panel, s):
    lb = getattr(panel, "name43", None)
    if lb is not None and s:
        lb.text = map_title(s) + ("  ×%d" % s[1] if s[1] > 1 else "")


def attach(cls):
    """Pencere sınıfına sürükleme ve basılı tutma ekler."""
    if cls.__dict__.get("_drag43"):
        return cls
    down, move, up = cls.on_touch_down, cls.on_touch_move, cls.on_touch_up

    def on_touch_down(self, t):
        d = getattr(self, "_d43", None)
        if d is not None and d.on and d in LIVE:
            return True                                 # sürüklerken ikinci parmak: ilk sürükleme bozulmaz
        if d is not None:
            d.clear()
        self._d43 = None
        if getattr(t, "is_mouse_scrolling", False):
            return down(self, t)
        h = hit(self, t.x, t.y)
        if h is not None and h[0].slot(h[0].index(h[1])):
            self._d43 = Drag(self, t, *h)
            name_line(self, h[0].slot(h[0].index(h[1])))
        if not self.collide_point(t.x, t.y) and under(self) is not None and h is not None:
            t.ud["under43"] = h[1]                      # alttaki pencerenin yuvasına dokunuldu
            return True
        return down(self, t)

    def on_touch_move(self, t):
        d = getattr(self, "_d43", None)
        if d is not None and d.uid == t.uid and d.move(t):
            return True
        return move(self, t)

    def on_touch_up(self, t):
        d = getattr(self, "_d43", None)
        if d is not None and d.uid == t.uid:
            self._d43 = None
            if d.end(t):
                self._suppress = self._sup43 = True
                Clock.schedule_once(lambda dt: (setattr(self, "_suppress", False), setattr(self, "_sup43", False)), 0)
                return True
        v = t.ud.get("under43")
        if v is not None:
            if v.collide_point(*v.to_widget(t.x, t.y)):
                v.dispatch("on_release")
                self.refresh()
            return True
        return up(self, t)

    cls.on_touch_down, cls.on_touch_move, cls.on_touch_up = on_touch_down, on_touch_move, on_touch_up
    cls._drag43 = True
    return cls


# ====================================================================== yığın listesi
class StackMenu(ModalView):
    """Basılı tutunca eşyanın yanında açılan küçük liste."""
    OVER43 = True

    def __init__(self, panel, gr, i, v, **kw):
        from .hud import PANEL_BORDER
        from .sprites import ui_path
        s = gr.slot(i)
        self.panel, self.gr, self.i, self.n = panel, gr, i, s[1]
        self.info = ITEMS[s[0]]
        many = s[1] > 1 and S.plain(s) and not isinstance(gr, (KitGroup, EquipGroup, TapGroup))
        stackable = stack_size(s[0]) > 1 and S.plain(s) and not isinstance(gr, (KitGroup, EquipGroup, TapGroup))
        rows = []
        if many:
            rows += [("Yarısını böl", lambda: self._part(self.n // 2)), ("Bir tane ayır", lambda: self._part(1))]
            if s[1] > 2:
                rows.append(("Miktar seç", self._ask))
        if stackable:
            rows.append(("Aynıları birleştir", self._gather))
        self.w0 = dp(212)
        h = dp(14 + 44 + 12) + len(rows) * dp(46)
        super().__init__(size_hint=(None, None), size=(self.w0, h), background=ui_path("ui_panel_wood"),
                         border=PANEL_BORDER, background_color=(1, 1, 1, 1), overlay_color=(0, 0, 0, 0.18), auto_dismiss=True, **kw)
        self.box = BoxLayout(orientation="vertical", padding=(dp(14), dp(10), dp(14), dp(14)), spacing=dp(6))
        self.head = Label(text="[b]%s[/b]%s" % (self.info["name"], "  ×%d" % s[1] if s[1] > 1 else ""), markup=True,
                          font_size=sp(15), size_hint_y=None, height=dp(40), halign="center", valign="middle", color=(1, 0.95, 0.82, 1))
        self.head.bind(size=lambda l, z: setattr(l, "text_size", z))
        self.box.add_widget(self.head)
        self.btns = {}
        for t, fn in rows:
            self._btn(t, fn)
        self.add_widget(self.box)
        x, y = v.to_window(v.right, v.center_y)
        left = v.to_window(v.x, v.y)[0]
        px = x + dp(6) if x + dp(6) + self.w0 < Window.width - dp(6) else left - dp(6) - self.w0
        py = max(dp(6), min(Window.height - h - dp(6), y - h / 2))
        self.pos_hint = {"x": px / float(Window.width), "y": py / float(Window.height)}

    def _btn(self, t, fn, style="wood"):
        from .hud import flat_button
        b = flat_button(t, style=style, size_hint_y=None, height=dp(40), font_size=sp(14))
        b.bind(on_release=lambda *a: fn())
        self.box.add_widget(b)
        self.btns[t] = b
        return b

    def _end(self):
        self.dismiss()
        refresh_all(self.panel)

    def _part(self, n):
        self.gr.part(self.i, n)
        self._end()

    def _gather(self):
        self.gr.gather(self.i)
        self._end()

    def _ask(self):
        """Miktar seç: çubukla ya da − + ile sayı, sonra Ayır."""
        from kivy.uix.slider import Slider
        from .hud import flat_button
        self.box.clear_widgets()
        self.box.add_widget(self.head)
        self.q = max(1, self.n // 2)
        row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
        a = flat_button("−", style="wood", size_hint_x=None, width=dp(44))
        self.num = Label(text=str(self.q), bold=True, font_size=sp(18), color=(1, 0.95, 0.82, 1))
        b = flat_button("+", style="wood", size_hint_x=None, width=dp(44))
        for w in (a, self.num, b):
            row.add_widget(w)
        self.sl = Slider(min=1, max=self.n - 1, step=1, value=self.q, size_hint_y=None, height=dp(40), cursor_size=(dp(22), dp(22)))

        def put(v):
            self.q = max(1, min(self.n - 1, int(v)))
            self.num.text = str(self.q)
            self.sl.value = self.q
        a.bind(on_release=lambda *x: put(self.q - 1))
        b.bind(on_release=lambda *x: put(self.q + 1))
        self.sl.bind(value=lambda w, v: put(v))
        self.box.add_widget(self.sl)
        self.box.add_widget(row)
        self.btns = {"−": a, "+": b}
        self._btn("Ayır", lambda: self._part(self.q), "green")
        self.height = dp(14 + 44 + 12) + 3 * dp(46)
