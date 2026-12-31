"""1.0.0.4.4 Pencere içi boyutu (kullanıcı 2026-12-31: "Pencerelerin içinde bulunanları yeniden boyutlandırabilmeliyiz", "Her
arayüzde bu uygulanmalı", "Hepsi bir olmalı", "Kaydırarak ayarlanan bar olmalı diğerleri gibi").

Tek ayar bütün pencerelerin içindeki kareleri, simgeleri, yazıları ve düğmeleri birlikte büyütüp küçültür. Pencerenin dış boyutu,
başlığı ve çıkış düğmesi aynı kalır; sığmayan kısım kaydırılır. %100'de hiçbir şey değişmez (eski yol çalışır).

İki tür pencere var:
- dp/sp ile kurulanlar (Ayarlar gibi listeler): pencere açıkken ölçü birimi büyür (enter), oyun ekranı kendi ölçüsünde kalır (base).
- Tasarım koordinatlılar (Çanta, Sandık): zoom44() öğelerin yerini yeniden hesaplar, kareler kayan bölmelere (Pane) alınır."""

import weakref
from contextlib import contextmanager

from kivy.clock import Clock
from kivy.metrics import Metrics, dp, sp
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

KEY, LO, HI = "inner_scale", 0.8, 1.4      # %80 altında kareler telefonda 5 mm'den küçük kalıyor, dokunmak zorlaşıyor


def zk():
    from kivy.app import App
    a = App.get_running_app()
    try:
        v = float(a.settings.get(KEY, 1.0))
    except Exception:
        return 1.0
    v = max(LO, min(HI, v))
    return 1.0 if abs(v - 1.0) < 0.011 else v


# ---------------------------------------------------------------------- ölçü birimi (dp/sp)
_S = {"base": None, "wins": [], "z": 1.0, "in": 0}


def reset():
    """Arayüz boyutu değişmeden önce: ölçü birimi eski hâline döner."""
    if _S["base"] is not None:
        Metrics.density, _S["base"] = _S["base"], None


@contextmanager
def base():
    """Oyun ekranı, pencere çerçevesi, başlık ve çıkış düğmesi bu ölçüyle kurulur."""
    b = _S["base"]
    if b is None:
        yield
        return
    _S["in"] += 1
    Metrics.density = b
    try:
        yield
    finally:
        _S["in"] -= 1
        if _S["base"] is not None and not _S["in"]:
            Metrics.density = round(_S["base"] * _S["z"], 3)


def based(fn):
    def f(*a, **kw):
        if _S["base"] is None:
            return fn(*a, **kw)
        with base():
            return fn(*a, **kw)
    f.__name__ = getattr(fn, "__name__", "based")
    return f


def _alive(*a):
    w = [r for r in _S["wins"] if r() is not None and r().parent is not None]
    _S["wins"] = w
    if not w:
        reset()


def enter(win):
    """Pencere bundan sonra büyütülmüş/küçültülmüş ölçüyle kurulur; kapanınca ölçü geri döner."""
    z = zk()
    if z == 1.0:
        return
    if _S["base"] is None:
        _S["base"] = Metrics.density
    _S["z"] = z
    Metrics.density = round(_S["base"] * z, 3)
    _S["wins"].append(weakref.ref(win))
    win.bind(on_dismiss=lambda *a: Clock.schedule_once(_alive, 0))
    Clock.schedule_once(_alive, 0.5)


# ---------------------------------------------------------------------- tasarım koordinatlı pencereler
class Pane(ScrollView):
    """Tasarım koordinatlı kayan bölme. H: içeriğin tasarım boyu; items: (öğe, (x, y, en, boy), yazı)."""

    def __init__(self, **kw):
        kw.setdefault("do_scroll_x", False)
        super().__init__(bar_width=dp(4), scroll_type=["bars", "content"], **kw)
        self.inner = FloatLayout(size_hint=(None, None))
        self.add_widget(self.inner)
        self.items, self.H = [], 1.0

    def add(self, w, rect, fs=None):
        if w.parent is not None:
            w.parent.remove_widget(w)
        self.inner.add_widget(w)
        self.items.append((w, rect, fs))


def pane(p, rect):
    q = Pane()
    p.put(q, rect)
    p.panes.append(q)
    return q


def drop(p, ws):
    """Öğeleri tasarım listesinden çıkarır (yeri bölmede ya da yeni yerinde verilecek)."""
    s = set(id(w) for w in ws)
    p.items = [q for q in p.items if id(q[0]) not in s]


def move(p, w, rect, fs=None):
    """Tasarımdaki öğenin yeni yeri ve yazısı."""
    for i, q in enumerate(p.items):
        if q[0] is w:
            p.items[i] = (w, rect, fs if fs is not None else q[2])
            return


def rect(p, w):
    return next(q[1] for q in p.items if q[0] is w)


def grid(p, pn, ws, cell, gap, W, y, z, cols):
    """Kareleri bölmeye dizer: sığan sütun sayısı en çok cols; ortalanır. Bitiş y'sini verir."""
    cw, ch, gx, gy = cell[0] * z, cell[1] * z, gap[0] * z, gap[1] * z
    n = max(1, min(cols, int((W + gx + 0.5) // (cw + gx))))
    x0 = (W - n * cw - (n - 1) * gx) / 2.0
    for i, w in enumerate(ws):
        r, c = divmod(i, n)
        pn.add(w, (x0 + c * (cw + gx), y + r * (ch + gy), cw, ch))
    pn.H = max(pn.H, y + ((len(ws) + n - 1) // n) * (ch + gy) - gy)
    return pn.H


def strip(p, ws, cell, gap, x0, W, y, z):
    """Hızlı erişim çubuğu: tek sıra, hep görünür. Boy tam ölçekte; en sığdığı kadar."""
    n = len(ws)
    f = min(z, (W - (n - 1) * gap) / float(n * cell[0]))
    cw, g = cell[0] * f, gap * min(1.0, z)
    ch = cell[1] * (z if cell[0] > cell[1] * 1.3 else f)
    x = x0 + (W - n * cw - (n - 1) * g) / 2.0
    for i, w in enumerate(ws):
        move(p, w, (x + i * (cw + g), y, cw, ch))
    return ch


def row(p, ws, x1, y, z, left=True):
    """Bir düğme sırası: boy ve yazı z ile, en sığdığı kadar büyür."""
    rs = [rect(p, w) for w in ws]
    a, b = rs[0][0], max(r[0] + r[2] for r in rs)
    f = min(z, (x1 - a) / float(b - a))
    for w, r in zip(ws, rs):
        fs = next(q[2] for q in p.items if q[0] is w)
        if z < 1 and not left:
            rr = (r[0] + r[2] * (1 - z) / 2.0, y, r[2] * z, r[3] * z)
        else:
            rr = (a + (r[0] - a) * f, y, r[2] * f, r[3] * z)
        move(p, w, rr, (fs or 18) * z)
        fit(w)


def fit(w):
    """Düğme yazısı enine sığmazsa küçülür (yazı değişince yeniden)."""
    if getattr(w, "_fit44", False):
        return
    w._fit44 = True
    st = {"fs": None, "in": False}

    def go(*a):
        if st["in"] or w.width < 5:
            return
        st["in"] = True
        try:
            if st["fs"] is None:
                st["fs"] = w.font_size
            ts, w.text_size = w.text_size, (None, None)
            w.font_size = st["fs"]
            w.texture_update()
            m, q = w.width * 0.9, w.texture_size[0]
            if q > m > 0:
                w.font_size = max(sp(7), st["fs"] * m / q)
            w.text_size = ts
        finally:
            st["in"] = False

    def fs(_, v):
        if not st["in"]:
            st["fs"] = v
            go()
    w.bind(font_size=fs, text=go, width=go)


def lay(p, k, ts):
    """Bölmelerin içini yerleştirir (DesignPanel._fit sonunda)."""
    from .v1043_inv import NameSlot
    z = p._z44
    for q in p.panes:
        H = max(q.H * k, 1)
        q.inner.size = (q.width, H)
        for w, (x, y, ww, hh), fs in q.items:
            slot(w, k, z)
            w.size_hint = (None, None)
            w.size = (ww * k, hh * k)
            w.pos = (x * k, H - (y + hh) * k)
            if fs and hasattr(w, "font_size"):
                w.font_size = fs * k * ts
            if isinstance(w, Label) and not isinstance(w, NameSlot):
                w.text_size = w.size
                if isinstance(w, Button):
                    w.halign, w.valign = "center", "middle"
    for w, _, _ in p.items:
        slot(w, k, z)


def slot(w, k, z):
    from .hud import SlotView
    from .v1043_inv import NameSlot
    if isinstance(w, NameSlot):
        if abs(w.k - k * z) > 1e-6:
            w.k = k * z
            w._layout()
    elif isinstance(w, SlotView):
        w.count_lbl.font_size = 12 * (_S["base"] or Metrics.density) * Metrics.fontscale * z
