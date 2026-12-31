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
from kivy.uix.behaviors import ButtonBehavior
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


def _gone(win):
    """Pencere kapanıyor: kapanış canlandırması bitmeden listeden düşer, son pencereyse ölçü hemen geri döner."""
    _S["wins"] = [r for r in _S["wins"] if r() is not None and r() is not win]
    if not _S["wins"]:
        reset()


def pre():
    """Boyu dp ile verilen küçük pencerelerde (ad sorma) super().__init__'ten önce: pencere de içiyle büyür."""
    z = zk()
    if z == 1.0:
        return
    if _S["base"] is None:
        _S["base"] = Metrics.density
    _S["z"] = z
    Metrics.density = round(_S["base"] * z, 3)
    Clock.schedule_once(_alive, 0.5)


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
    win.bind(on_dismiss=_gone)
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
        self.own = ()                                      # kendi kaydırması olan öğeler (renk seçici): dokunma doğrudan onlara gider

    def on_touch_down(self, t):
        if self.own and self.collide_point(*t.pos):
            t.push()
            t.apply_transform_2d(self.to_local)
            hit = any(w.collide_point(*w.parent.to_local(*t.pos)) for w in self.own)
            r = self.inner.dispatch("on_touch_down", t) if hit else False
            t.pop()
            if hit:
                return r or True
        return super().on_touch_down(t)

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


def columns(W, cw, gx, cols, like=None):
    """Kareler iki kenara da dayansın: sütun sayısı istenen boya en yakın gelen; (sütun, kare boyu). like: yanındaki bölmenin kare boyu."""
    import math
    t = like or cw
    c = lambda n: (W - (n - 1) * gx) / float(n)
    n = min(range(1, cols + 1), key=lambda q: abs(math.log(max(1.0, c(q)) / t)))
    return n, c(n)


def grid(p, pn, ws, cell, gap, W, y, z, cols, size=None):
    """Kareleri bölmeye dizer. Geniş (adlı) kareler ve büyütülen kareler bölmenin iki kenarına dayanır; küçültülen kareler ortalı
    kalır. size: (sütun, kare boyu) önceden seçildiyse. Bitiş y'sini verir."""
    cw, ch, gx, gy = cell[0] * z, cell[1] * z, gap[0] * z, gap[1] * z
    if cell[0] > cell[1] * 1.3:
        n = max(1, min(cols, int((W + gx + 0.5) // (cw + gx))))
        cw = (W - (n - 1) * gx) / float(n)
    elif z > 1:
        n, cw = size or columns(W, cw, gx, cols)
        ch = cw
        if n > 1:
            gx = (W - n * cw) / (n - 1.0)
    else:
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
    if cell[0] > cell[1] * 1.3:                            # adlı kareler çantanın sütunlarıyla aynı hizada
        cw = (W - (n - 1) * g) / float(n)
    x = x0 + (W - n * cw - (n - 1) * g) / 2.0
    for i, w in enumerate(ws):
        move(p, w, (x + i * (cw + g), y, cw, ch))
    return ch


def row(p, ws, x1, y, z):
    """Bir düğme sırası: boy ve yazı z ile, en sığdığı kadar büyür."""
    rs = [rect(p, w) for w in ws]
    a, b = rs[0][0], max(r[0] + r[2] for r in rs)
    f = min(z, (x1 - a) / float(b - a)) if z > 1 else 1.0      # küçültünce sütunlar yerinde kalır, karelerle hizalı
    for w, r in zip(ws, rs):
        fs = next(q[2] for q in p.items if q[0] is w)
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
            m, q = w.width * 0.84, w.texture_size[0]
            if q > m > 0:
                w.font_size = max(sp(7), st["fs"] * m / q)
            top = getattr(w, "_max44", None)
            if top and w.font_size > top:
                w.font_size = top
            w.text_size = ts
        finally:
            st["in"] = False

    w._go44 = go

    def fs(_, v):
        if not st["in"]:
            st["fs"] = v
            go()
    w.bind(font_size=fs, text=go, width=go)


def box(w, fs):
    """Yazı kutusuna sığar: tek satırlık kutuda enine, çok satırlıda kat kat küçülür. Yazı değişince yeniden bakılır."""
    w._fs44 = fs
    if not getattr(w, "_box44", False):
        w._box44 = True
        w._in44 = False
        w.bind(text=_box)
        w._go44 = lambda: _box(w)
    _box(w)


def _box(w, *a):
    if w._in44 or w.width < 5:
        return
    w._in44 = True
    try:
        fs, W, H = w._fs44, w.width * (0.84 if isinstance(w, Button) else 1.0), w.height
        w.font_size = fs
        if w.text and not w.shorten:
            w.text_size = (None, None)
            w.texture_update()
            q = w.texture_size[0]
            one = H < 2.2 * fs or isinstance(w, Button) and q * 0.7 <= W or H < 3 * fs and q * 0.62 <= W      # düğmede kelime bölünmesin
            if one and "\n" not in w.text:
                f = fs
                while w.texture_size[0] > W - 2 and f > fs * 0.5:
                    f = w.font_size = int(min(f - 1, f * W / float(w.texture_size[0] + 2)))
                    w.texture_update()
            else:
                word = max((len(q) for q in w.text.split()), default=0)
                for f in (1.0, 0.93, 0.86, 0.8, 0.74, 0.68, 0.62):
                    w.font_size = fs * f
                    w.text_size = (W, None)
                    w.texture_update()
                    if w.texture_size[1] <= H + 1 and word * fs * f * 0.56 <= W:
                        break
            top = getattr(w, "_max44", None)
            if top and w.font_size > top:
                w.font_size = top
        w.text_size = w.size
    finally:
        w._in44 = False


def _tall(p, q, w, fs, W):
    """Son yazı ne kadar uzunsa bölme o kadar uzar."""
    w.font_size = fs
    w.text_size = (W, None)
    w.texture_update()
    return w.texture_size[1]


def wide(p, z, area, tail=None, skip=(), gap=8):
    """Bölgedeki öğeler kayan bölmeye geçer: en aynı, boy ve yazı z katı. tail: boyu metne göre uzayan son yazı."""
    ax, ay, aw, ah = area
    ws = [q for q in p.items if q[0] not in skip and not isinstance(q[0], Pane) and q[1][0] >= ax - 0.5 and q[1][1] >= ay - 0.5
          and q[1][0] + q[1][2] <= ax + aw + 0.5 and q[1][1] < ay + ah - 4]
    pn = pane(p, area)
    pn.tail = tail
    drop(p, [q[0] for q in ws])
    sq = [q for q in ws if abs(q[1][2] - q[1][3]) < 3 and q[1][3] >= 14]
    for w, (x, y, ww, hh), fs in ws:
        h2 = hh * z if hh > 4 else hh
        y2 = (y - ay) * z
        if (w, (x, y, ww, hh), fs) in sq and z > 1:                 # kare: sağındaki öğeye değmeyecek kadar büyür
            room = min([r[0] - 4 for v, r, _ in ws if v is not w and r[0] >= x + ww - 1 and r[1] < y + hh and r[1] + r[3] > y] +
                       [ax + aw])
            t = min(h2, max(ww, room - x))
            y2, h2, w2 = y2 + (h2 - t) / 2.0, t, t
            for v, r, _ in ws:                                      # ortasında duran yazı/simge varsa kare yerinde büyür
                if v is not w and r[0] <= x + ww / 2.0 <= r[0] + r[2] and r[1] <= y + hh / 2.0 <= r[1] + r[3] and r[2] < 400 and hh < 40:
                    x -= (t - ww) / 2.0
                    break
        elif (w, (x, y, ww, hh), fs) in sq:
            w2 = h2
            x += (ww - w2) / 2.0
        else:
            w2 = ww
            if z < 1 and isinstance(w, ButtonBehavior) and h2 < min(hh, 34):       # küçültünce de parmakla basılabilsin
                y2, h2 = y2 - (min(hh, 34) - h2) / 2.0, min(hh, 34)
        pn.add(w, (x - ax, y2, w2, h2), fs * z if fs else fs)
        pn.H = max(pn.H, y2 + h2)
    return pn


def cells(p, pn, gs, cell, W, y, z, cols, edge=None):
    """Kare + ad gibi birlikte duran öğeler: gs = [[(öğe, (dx, dy, en, boy), yazı)]]; sığan sütun kadar dizilir.
    edge: (x0, x1) ilk karenin sol, son karenin sağ kenarı bu iki çizgiye dayanır."""
    cw, ch = cell[0] * z, cell[1] * z
    n = max(1, min(cols, int((W + 0.5) // cw)))
    cw2 = W / float(n)
    for i, g in enumerate(gs):
        r, c = divmod(i, n)
        x0 = c * cw2 + (cw2 - cw) / 2.0
        if edge and n > 1:
            dx, _, sw, _ = g[0][1]
            x0 = edge[0] - dx * z + c * (edge[1] - edge[0] - sw * z) / (n - 1.0)
        for w, (dx, dy, ww, hh), fs in g:
            pn.add(w, (x0 + dx * z, y + r * ch + dy * z, ww * z, hh * z), fs * z if fs else fs)
    pn.H = max(pn.H, y + ((len(gs) + n - 1) // n) * ch)
    return pn.H


def feet(p, ws, y1, z):
    """Alttaki sabit düğmeler: alt kenarı y1'de kalır, boy ve yazı z ile büyür. Sıranın üst y'sini verir."""
    y0 = y1
    for w in ws:
        x, y, ww, hh = rect(p, w)
        fs = next(q[2] for q in p.items if q[0] is w)
        h2 = hh * z
        move(p, w, (x, y1 - h2, ww, h2), fs * z if fs else fs)
        y0 = min(y0, y1 - h2)
        if isinstance(w, Button):
            fit(w)
        elif hasattr(w, "fs"):
            w.z44 = z
    return y0


def fl_pane(root, k, ref, z, area, skip=(), tail=None, own=()):
    """pos_hint ile dizilen pencerelerin (Karakter, Yaratıcı) bir bölgesi: en aynı, boy ve yazı z katı, kayar bölmede.
    ref: (x0, y0, en, boy) pencerenin ölçü alanı; area aynı ölçüde."""
    from kivy.uix.image import Image
    x0, y0, RW, RH = ref
    ax, ay, aw, ah = area
    ws = []
    for w in reversed(root.children[:]):
        ph = w.pos_hint
        if w in skip or "x" not in ph or "top" not in ph or isinstance(w, Pane):
            continue
        r = (ph["x"] * RW + x0, (1 - ph["top"]) * RH + y0, w.width / k, w.height / k)
        if r[0] >= ax - 1 and r[0] + r[2] <= ax + aw + 1 and r[1] >= ay - 1 and r[1] < ay + ah - 4:
            ws.append((w, r))
    if not ws:
        return None
    H = max((r[1] - ay + r[3]) * z for _, r in ws)
    pn = Pane(size_hint=(None, None), size=(aw * k, ah * k))
    pn.pos_hint = {"x": (ax - x0) / float(RW), "top": 1 - (ay - y0) / float(RH)}
    pn.inner.size = (aw * k, H * k)
    for w, r in ws:
        if hasattr(w, "font_scale"):                       # simge yazının yerini almasın
            w._ic44 = w.height * 0.62 * min(1.15, z)
        root.remove_widget(w)
        ww, hh = r[2], r[3] * z if r[3] > 4 else r[3]
        w.size_hint, w.size = (None, None), (ww * k, hh * k)
        y = (r[1] - ay) * z
        w.pos_hint = {"x": (r[0] - ax) / float(aw), "top": 1 - y / float(H)}
        if hasattr(w, "font_scale"):
            pass
        elif isinstance(w, Label):
            box(w, w.font_size * z)
            w.bind(size=lambda q, *a: _box(q))
        elif hasattr(w, "fs") and hasattr(w, "k"):
            w.k = w.k * z
            w._lay()
        pn.inner.add_widget(w)
    icon_fit([(w, r) for w, r in ws if hasattr(w, "font_scale")], z)
    if isinstance(tail, Label):
        tail._in44 = True
    pn.own = tuple(own)
    root.add_widget(pn)
    return pn


def icon_fit(ws, z):
    """Simgeli düğmeler: yazı z katına kadar büyür ama tek satırda kalır; aynı sıradakiler tek boyda."""
    rows = {}
    for w, r in ws:
        fits = False
        for i in range(12):
            w.font_scale = f = z * (1 - 0.06 * i)
            w._lay()
            l = w.lbl
            ts, l.text_size = l.text_size, (None, None)
            l.texture_update()
            fits = l.texture_size[0] <= l.width - 2
            l.text_size = ts
            if fits:
                break
        rows.setdefault((round(r[1]), round(r[3])), []).append((w, f))
    for g in rows.values():
        f = min(q[1] for q in g)
        for w, _ in g:
            w.font_scale = f


def redo(p):
    """İçeriği yeniden kurulan pencere (devre, bölümler): bölmeler yeniden kurulur, kaydırma yeri kalır."""
    if p._z44 == 1.0:
        return
    old = [q.scroll_y for q in p.panes]
    p.panes = []
    p.zoom44(p._z44)
    for q, v in zip(p.panes, old):
        q.scroll_y = v


def ref_one(w, k, ts, fs, z=1.0):
    """Referans pencerelerin (Duraklat, Sağlık) öğesi."""
    from .pause import PButton
    if hasattr(w, "set_k"):
        w.set_k(k)
    if isinstance(w, PButton):
        w.pad44 = min(34 * k / z, w.width * 0.13)                                # yazı düğmenin yuvarlak kenarına değmesin
        w.ts = ts
        w.k = k
        w._lay()
        if z > 1 and w.lbl.text and w.lbl.font_size < w.fs * k * ts * 0.92:       # dar düğme: simge yazının yerini almasın
            best = (w.lbl.font_size, k)
            for i in range(1, 8):
                w.k = k * (1 - 0.07 * i)
                w._lay()
                if w.lbl.font_size > best[0] + 0.5:
                    best = (w.lbl.font_size, w.k)
            w.k = best[1]
            w._lay()
    elif hasattr(w, "k"):
        w.k = k


def lay(p, k, ts):
    """Bölmelerin içini yerleştirir (_fit sonunda)."""
    from .v1043_inv import NameSlot
    z = p._z44
    for q in p.panes:
        t = getattr(q, "tail", None)
        if t is not None:
            w, r, fs = next(v for v in q.items if v[0] is t)
            h = _tall(p, q, w, fs * k * ts, r[2] * k) / k + 6
            q.items = [(w, (r[0], r[1], r[2], h), fs) if v[0] is t else v for v in q.items]
            q.H = max([r[1] + h] + [v[1][1] + v[1][3] for v in q.items])
            if not getattr(t, "_tail44", False):
                t._tail44 = True
                t.bind(text=lambda *a, p=p: Clock.schedule_once(p._fit, 0))
        H = max(q.H * k, 1)
        q.inner.size = (q.width, H)
        for w, (x, y, ww, hh), fs in q.items:
            slot(w, k, z)
            w.size_hint = (None, None)
            w.size = (ww * k, hh * k)
            w.pos = (x * k, H - (y + hh) * k)
            if not isinstance(w, NameSlot):
                ref_one(w, k * z, ts, fs, z)
            if isinstance(w, Label) and not isinstance(w, NameSlot):
                if isinstance(w, Button):
                    w.halign, w.valign = "center", "middle"
                if w is t:
                    w.text_size = w.size
                elif fs:
                    box(w, fs * k * ts)
                else:
                    w.text_size = w.size
            elif fs and hasattr(w, "font_size"):
                w.font_size = fs * k * ts
    for w, _, _ in p.items:
        slot(w, k, z)
        if getattr(w, "z44", None):
            w.k = k * w.z44
    level_slots(getattr(p, "hot44", ()))
    even([(w, r) for w, r, _ in p.items])
    for q in p.panes:
        even([(w, r) for w, r, _ in q.items])


def even(ws):
    """Aynı sıradaki (ya da aynı sütundaki) düğmelerin yazısı tek boyda: en uzun ad hangi boyda sığıyorsa hepsi o boyda."""
    from .pause import PButton
    from .v1043_inv import NameSlot
    rows = {}
    for w, r in ws:
        if isinstance(w, NameSlot):
            continue
        if (isinstance(w, PButton) and w.lbl.text) or (isinstance(w, Button) and hasattr(w, "_go44") and w.text):
            rows.setdefault(("y", type(w), round(r[1]), round(r[3])), []).append(w)
            if isinstance(w, PButton):
                if w.lay == "row":                          # aynı boydaki düğmeler (ızgara) da tek yazı boyunda
                    rows.setdefault(("w", round(r[2]), round(r[3])), []).append(w)
            if isinstance(w, PButton) and w.align == "left":
                rows.setdefault(("x", type(w), round(r[0]), round(r[2]), round(r[3])), []).append(w)
    for g in rows.values():
        if len(g) > 1:
            level(g)


def level(g):
    """Verilen düğmeleri tek yazı boyuna getirir (PButton, IconButton ya da düz düğme)."""
    from .pause import PButton
    lay_ = lambda w: w._lay() if hasattr(w, "lbl") else w._go44()
    if isinstance(g[0], PButton):
        m = min(w.k for w in g)
        for w in g:
            w.k = m
    fs_ = lambda w: w.lbl.font_size if hasattr(w, "lbl") else w.font_size
    for w in g:
        w._max44 = None
        lay_(w)
    m = min(fs_(w) for w in g)
    for w in g:
        if fs_(w) > m + 0.01:
            w._max44 = m
            lay_(w)


def watch(col, get):
    """Bir düğme sütunu: eni belli olunca ve değişince yazılar tek boya gelir. get(): düğmeler."""
    seen = set()

    def run(dt):
        bs = list(get())
        for b in bs:                                       # sütun düğmelerin enini kendi yerleşiminde, bizden sonra verir
            if id(b) not in seen:
                seen.add(id(b))
                b.bind(width=lambda *a: go())
        if bs:
            level(bs)
    go = Clock.create_trigger(run, -1)
    col.bind(width=lambda *a: go(), height=lambda *a: go())
    go()


def level_slots(ss):
    """Bir sıradaki adlı kareler: simge ve yazı boyu hepsinde aynı (en uzun ada göre)."""
    ss = [s for s in ss if hasattr(s, "name_lbl")]
    for s in ss:
        s._same44 = None
        s._fit_name()
    q = [s for s in ss if s.name_lbl.text]
    if len(q) < 2:
        return
    m, lg = min(s.name_lbl.font_size for s in q), any(s._long for s in q)
    for s in ss:
        s._same44 = (m, lg)
        s._fit_name()


def slot(w, k, z):
    from .hud import SlotView
    from .v1043_inv import NameSlot
    if isinstance(w, NameSlot):
        if abs(w.k - k * z) > 1e-6:
            w.k = k * z
            w._layout()
    elif isinstance(w, SlotView):
        w.count_lbl.font_size = 12 * (_S["base"] or Metrics.density) * Metrics.fontscale * z
