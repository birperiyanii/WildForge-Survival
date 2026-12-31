"""v0.5.1 Keşif Günlüğü (görsel 6-12): simgeli iki sıra sekme; Olaylar (kategori etiketi, arama, sıralama),
Görevler (iki bölme, boş durum), Bölgeler (resimli kartlar), Canlılar (resimli kartlar + süzgeç),
Koleksiyon (kategori süzgeci + ilerleme), Bitkiler/Balıklar/Eserler, Başarımlar (ilerleme çubuğu + durum),
İstatistik."""

from .i18n import fold
from kivy.graphics import Rectangle, Line
from ui.uicolors import ThemedColor as Color   # v1.0.0.3.8: çerçeve renkleri temaya uyar
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from game.biomes import BIOMES
from game.entities import SPECS as ALL_SPECS
from game.items import ITEMS, CATEGORY_ORDER
from .craftui import search_input
from .hud import flat_button, panel_bg, TEXT_LIGHT
from .pause import RefPanel
from .sprites import ui_path
from .theme import fit_label

GOLD = (1.0, 0.86, 0.45, 1)
SUB = (0.86, 0.8, 0.66, 1)
TABS = (("events", "Olaylar", "scroll"), ("quests", "Görevler", "sword"), ("biomes", "Bölgeler", "globe"),
        ("creatures", "Canlılar", "paw"), ("items", "Koleksiyon", "trophy"), ("plants", "Bitkiler", "leaf"),
        ("fish", "Balıklar", "fish"), ("artifacts", "Eserler", "relic"), ("achievements", "Başarımlar", "trophy"),
        ("stats", "İstatistik", "chart"))
# olay kategorisi: (eşleşme, ad, renk, simge)
EV_CATS = (("Macera başladı", "Başlangıç", (0.85, 0.7, 0.3), "sparkle"),
           ("Nadir", "Nadir Keşif", (0.65, 0.4, 0.9), "sparkle"),
           ("canlı", "Canlı", (0.35, 0.6, 0.95), "paw"),
           ("bölge", "Bölge", (0.4, 0.75, 0.4), "globe"),
           ("Başarım", "Başarım", (0.95, 0.75, 0.25), "trophy"),
           ("güne", "Sistem", (0.4, 0.75, 0.4), "sun"),
           ("Köy", "Köy", (0.85, 0.55, 0.3), "house"),
           ("Görev", "Görev", (0.85, 0.55, 0.3), "sword"),
           ("boss", "Savaş", (0.9, 0.35, 0.3), "skull"))


def ev_cat(text):
    t = text.lower()
    for key, name, col, icon in EV_CATS:
        if key.lower() in t:
            return name, col, icon
    return "Olay", (0.7, 0.62, 0.5), "book"


def chip(text, col, **kw):
    """Renkli çerçeveli küçük etiket."""
    lb = Label(text=text, font_size=sp(13), bold=True, color=(1, 1, 1, 1), size_hint=(None, None),
               height=dp(26), **kw)
    lb.bind(texture_size=lambda l, ts: setattr(l, "width", ts[0] + dp(18)))
    kw.get("pos_hint") or setattr(lb, "pos_hint", {"center_y": 0.5})
    with lb.canvas.before:
        Color(col[0] * 0.45, col[1] * 0.45, col[2] * 0.45, 0.95)
        bg = Rectangle()
        Color(col[0], col[1], col[2], 1)
        ln = Line(width=dp(1.2))
    lb.bind(pos=lambda l, v: (setattr(bg, "pos", l.pos), setattr(ln, "rectangle", (l.x, l.y, l.width, l.height))),
            size=lambda l, v: (setattr(bg, "size", l.size), setattr(ln, "rectangle", (l.x, l.y, l.width, l.height))))
    return lb


def icon_w(src, size=dp(30), tex=None, rgba=(1, 1, 1, 1)):
    """v1.0.0.3.7: simge kendi kutusunda ortalı bir Image (eski tuval dikdörtgeni bazen kutunun üstüne kayıyordu)."""
    from kivy.uix.anchorlayout import AnchorLayout
    from kivy.uix.image import Image
    w = AnchorLayout(size_hint_x=None, width=size + dp(6), anchor_x="center", anchor_y="center")
    if tex is not None:
        k = min(size / max(1, tex.width), size / max(1, tex.height))
        im = Image(texture=tex, size_hint=(None, None), size=(tex.width * k, tex.height * k), color=rgba,
                   allow_stretch=True, keep_ratio=True)
        tex.mag_filter = "nearest"
    else:
        im = Image(source=ui_path("ui_ic_" + src), size_hint=(None, None), size=(size, size), color=rgba,
                   allow_stretch=True, keep_ratio=True)
    w.add_widget(im)
    return w


class Card(BoxLayout):
    """Resimli kart: çerçeveli resim alanı, ad, alt yazı; keşfedilmediyse siluet + kilit."""

    def __init__(self, tex, name, sub, found, thumb_col=None, gold=False, height=dp(150), **kw):
        super().__init__(orientation="vertical", size_hint_y=None, height=height, padding=dp(6), spacing=dp(2), **kw)
        with self.canvas.before:
            Color(0.16, 0.1, 0.06, 1)
            self._bg = Rectangle()
            Color(*(GOLD[:3] if gold and found else (0.55, 0.42, 0.28)), 1)
            self._ln = Line(width=dp(1.6 if gold and found else 1.1))
        self.bind(pos=self._u, size=self._u)
        pic = Widget()
        with pic.canvas:
            if thumb_col is not None:
                c = thumb_col if found else (40, 30, 24)
                Color(c[0] / 255.0, c[1] / 255.0, c[2] / 255.0, 1)
                bg = Rectangle()
            else:
                Color(0.24, 0.17, 0.1, 1)
                bg = Rectangle()
            if tex is not None:
                Color(1, 1, 1, 1) if found else Color(0.05, 0.03, 0.02, 0.9)
                r = Rectangle(texture=tex)
            else:
                r = None
            if not found:
                Color(0.8, 0.65, 0.45, 0.95)
                lock = Rectangle(source=ui_path("ui_ic_skull" if False else "ui_ic_info"))
            else:
                lock = None

        def lay(w, v):
            bg.pos, bg.size = (w.x + dp(2), w.y + dp(2)), (w.width - dp(4), w.height - dp(4))
            if r is not None:
                k = min((w.width - dp(10)) / tex.width, (w.height - dp(10)) / tex.height)
                k = max(1, int(k)) if k >= 1 else k          # yüksek çözünürlüklü paket: sığacak kadar küçült
                r.size = (tex.width * k, tex.height * k)
                r.pos = ((w.x + w.width / 2.0) - r.size[0] / 2, (w.y + w.height / 2.0) - r.size[1] / 2)
            if lock is not None:
                s = min(dp(26), w.height * 0.4)
                lock.size = (s, s)
                lock.pos = ((w.x + w.width / 2.0) - s / 2, (w.y + w.height / 2.0) - s / 2)
        pic.bind(pos=lay, size=lay)
        self.add_widget(pic)
        self.add_widget(fit_label(Label(text=name if found else "???", font_size=sp(15), bold=True, size_hint_y=None,
                                        height=dp(20), color=TEXT_LIGHT if found else (0.7, 0.66, 0.6, 1),
                                        halign="center", valign="middle"), 0.55))
        self.add_widget(fit_label(Label(text=sub if found else "Keşfedilmedi", font_size=sp(12), size_hint_y=None,
                                        height=dp(30 if found and len(sub) > 20 else 16), color=SUB if found else (0.6, 0.56, 0.5, 1), markup=True,
                                        halign="center", valign="middle"), 0.55))

    def _u(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._ln.rectangle = (self.x + dp(1), self.y + dp(1), self.width - dp(2), self.height - dp(2))


class Bar(Widget):
    def __init__(self, frac, col=(0.3, 0.75, 0.95), **kw):
        super().__init__(**kw)
        with self.canvas:
            Color(0.08, 0.05, 0.03, 1)
            self._b = Rectangle()
            Color(*col, 1)
            self._f = Rectangle()
        self.frac = max(0.0, min(1.0, frac))
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        h = min(self.height, dp(10))
        y = (self.y + self.height / 2.0) - h / 2
        self._b.pos, self._b.size = (self.x, y), (self.width, h)
        self._f.pos, self._f.size = (self.x, y), (self.width * self.frac, h)


class Row(BoxLayout):
    def __init__(self, height=dp(52), **kw):
        super().__init__(size_hint_y=None, height=height, spacing=dp(10), padding=(dp(10), dp(4)), **kw)
        with self.canvas.before:
            Color(0.2, 0.13, 0.08, 1)
            self._bg = Rectangle()
            Color(0.5, 0.36, 0.22, 1)
            self._ln = Line(width=dp(1))
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._ln.rectangle = (self.x, self.y, self.width, self.height)


def lbl(text, fs=15, col=TEXT_LIGHT, **kw):
    kw.setdefault("halign", "left")
    kw.setdefault("valign", "middle")
    l_ = Label(text=text, markup=True, font_size=sp(fs), color=col, **kw)
    l_.bind(size=lambda w, s_: setattr(w, "text_size", s_))
    return l_


class ButtonBehaviorLabel(ButtonBehavior, Label):
    pass


class Filter(GridLayout):
    """Yatay süzgeç düğmeleri."""

    def __init__(self, opts, cur, on_pick, **kw):
        super().__init__(rows=1, spacing=dp(4), size_hint=(None, None), height=dp(36), **kw)
        self.btns = {}
        w = 0
        for key, name in opts:
            b = flat_button(name, style="green" if key == cur else "wood", font_size=sp(13), size_hint_x=None,
                            width=dp(14 + 8.6 * len(name)))
            w += b.width + dp(4)
            b.bind(on_release=lambda btn, k=key: on_pick(k))
            self.add_widget(b)
            self.btns[key] = b
        self.width = w


class GradBar(Widget):
    """İlerleme çubuğu: koyu kanal, maviden yeşile geçen dolgu (referans görsel 12)."""

    def __init__(self, frac, cols=((0.24, 0.56, 0.88), (0.27, 0.72, 0.33)), **kw):
        super().__init__(**kw)
        self.frac = max(0.0, min(1.0, frac))
        self.cols = cols
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        self.canvas.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        with self.canvas:
            Color(0.1, 0.06, 0.03, 1)
            Rectangle(pos=(x, y), size=(w, h))
            Color(0.17, 0.1, 0.05, 1)
            Rectangle(pos=(x + 1, y + 1), size=(w - 2, h - 2))
            fw = (w - 2) * self.frac
            n = max(1, int(fw / 3))
            cs = self.cols
            for i in range(n):
                t = i / float(max(1, n - 1)) * self.frac
                seg = t * (len(cs) - 1)
                j = min(len(cs) - 2, int(seg))
                f = seg - j
                c = [cs[j][q] + (cs[j + 1][q] - cs[j][q]) * f for q in range(3)]
                Color(*c, 1)
                Rectangle(pos=(x + 1 + fw * i / n, y + 1), size=(fw / n + 0.5, h - 2))
            Color(1, 1, 1, 0.25)
            Rectangle(pos=(x + 1, y + h - 1 - max(1, h * 0.25)), size=(fw, max(1, h * 0.25)))


class AchCard(Widget):
    """Başarım kartı (referans görsel 12): simge kutusu, başlık + kategori rozeti, açıklama, sayı, çubuk,
    durum düğmesi. Bütün ölçüler görsel pikseli × k."""

    CHIP = {"Keşif": ("2E7D3A", "4FB85E"), "Savaş": ("9E2A22", "D9534F")}

    def __init__(self, k, icon, name, cat, desc, have, need, done, **kw):
        from .healthui import Card as HCard
        from .pause import Icon, text_label
        super().__init__(size_hint_y=None, height=95 * k, **kw)
        self.k = k
        self.bg = HCard("4E2F16", "8A582C")
        self.add_widget(self.bg)
        self.ibox = HCard("3a2210", "8A582C")
        self.add_widget(self.ibox)
        self.icon = Icon(icon)
        if not (done or have):
            self.icon.opacity = 0.55
        self.add_widget(self.icon)
        self.title = text_label(name, color=(0.97, 0.82, 0.44, 1) if done else (0.96, 0.92, 0.84, 1))
        self.add_widget(self.title)
        fill, edge = self.CHIP.get(cat, ("2c4a6e", "5a8ac8"))
        self.chip_bg = HCard(fill, edge)
        self.add_widget(self.chip_bg)
        self.chip = text_label(cat, halign="center", bold=False)
        self.add_widget(self.chip)
        self.desc = text_label(desc, color=(0.85, 0.76, 0.65, 1), bold=False)
        self.add_widget(self.desc)
        self.count = text_label("%d / %d" % (have, need), halign="right")
        self.add_widget(self.count)
        self.bar = GradBar(have / float(need or 1))
        self.add_widget(self.bar)
        st, (sf, se, sc) = (("Açıldı", ("2E7D3A", "4FB85E", (0.85, 1, 0.85, 1))) if done else
                            (("Devam Ediyor", ("9E6A28", "D49B3E", (1, 0.86, 0.5, 1))) if have else
                             ("Kilitli", ("4A433C", "6E655B", (0.81, 0.78, 0.73, 1)))))
        self.status = st
        self.st_bg = HCard(sf, se)
        self.add_widget(self.st_bg)
        self.st = text_label(st, color=sc, halign="center")
        self.add_widget(self.st)
        self.bind(pos=self._lay, size=self._lay)

    def _lay(self, *a):
        k = self.k
        x0, top = self.x, self.top

        def place(w, x, y, ww, hh, fs=None):
            w.size = (ww * k, hh * k)
            w.pos = (x0 + x * k, top - (y + hh) * k)
            if hasattr(w, "k"):
                w.k = k
            if fs:
                w.font_size = fs * k
                w.text_size = w.size
        W = self.width / k
        place(self.bg, 0, 0, W, 95)
        place(self.ibox, 7, 5, 88, 85)
        place(self.icon, 16, 13, 70, 70)
        self.title.font_size = 35 * k
        self.title.text_size = (None, None)
        self.title.texture_update()
        tw = self.title.texture_size[0] / k
        place(self.title, 122, 10, tw + 4, 46)
        self.title.text_size = (None, None)
        cw = 22 + len(self.chip.text) * 12
        place(self.chip_bg, 122 + tw + 14, 16, cw, 36)
        place(self.chip, 122 + tw + 14, 16, cw, 36, 24)
        place(self.desc, 122, 52, 640, 36, 28)
        bx = W - 595
        place(self.count, bx, 13, 370, 40, 33)
        place(self.bar, bx, 58, 370, 14)
        sw = 178 if self.status != "Kilitli" else 88
        place(self.st_bg, W - 20 - sw, 24, sw, 46)
        place(self.st, W - 20 - sw, 24, sw, 46, 23)


from contextlib import nullcontext
from .v1044_zoom import base


def _w44(n):
    """Çubuktaki kutuların eni Pencere içi boyutuyla değişmez, yazı da sığsın."""
    from .v1044_zoom import base
    with base():
        return dp(n)


class JournalPanel(RefPanel):
    """v0.5.1 Keşif Günlüğü — referans görsel 12 (1672×941) birebir: iki sıra simgeli sekme, özet/süzgeç
    şeridi, liste, altta Keşif Günlüğü ve Kapat. Tasarım alanı çerçevenin dış sınırı: x 58…1612, y 38…900."""
    TABS = tuple((k, n) for k, n, _ in TABS)
    REF_W, REF_H = 1672.0, 941.0
    DW, DH = 1554.0, 862.0
    ICONS = {"events": "scroll2", "quests": "sword2", "biomes": "globe2", "creatures": "rabbit",
             "items": "trophy2", "plants": "sprout", "fish": "fish2", "artifacts": "urn",
             "achievements": "medal", "stats": "chart2"}

    def zoom44(self, z):
        from . import v1044_zoom as Z
        Z.wide(self, z, (30, 30, 308, 808))
        d = 85 * (z - 1)
        for w, r, fs in list(self.items):
            if r[1] in (104, 108):
                Z.move(self, w, (r[0], r[1], r[2], r[3] + d))
            elif r[1] in (200, 210):
                Z.move(self, w, (r[0], r[1] + d, r[2], r[3] - d))

    def __init__(self, screen, **kw):
        super().__init__(screen, **kw)
        from .pause import Box, PButton
        put = self.put
        self.k = 1.0
        self.tab = "events"
        self.q = ""
        self.newest = True
        self.filt = "all"
        put(Box("ui_pause_frame", border=18, disp=18), (0, 0, 1554, 862))
        # v1.0.0.3.4: Çok Oyunculu ekranı düzeni: solda temel düğmeler (sekmeler), sağda içerik,
        # sağ üstte küçük Kapat. Arama ve süzgeç içerik şeridinde.
        from .pause import text_label
        put(text_label("Keşif Günlüğü", color=(0.96, 0.82, 0.44, 1)), (360, 26, 800, 64), 40)
        self.btns = {}
        for i, (key, name, icon) in enumerate(TABS):
            t = put(PButton("wood", self.ICONS.get(key, icon), name, 24, 36, align="left"),
                    (34, 34 + i * 80, 300, 72))
            t.bind(on_release=lambda b, k=key: self._set(k))
            t.set_on = (lambda on, t=t: (setattr(t, "kind", "green" if on else "wood"), t._state()))
            self.btns[key] = t
        put(Box("ui_pause_inset", border=12, disp=6), (352, 104, 1168, 85))
        self.bar = put(BoxLayout(spacing=dp(8), padding=(dp(10), dp(4))), (362, 108, 1148, 77))
        self.summary = Label()                    # eski adla uyumluluk (metin özet çubuğunda)
        put(Box("ui_pause_inset", border=12, disp=6), (352, 200, 1168, 634))
        self.sv = put(self._new_sv(), (362, 210, 1148, 614))
        self.put_close(size=70, margin=18)
        self.start_fit()
        self._set("events")

    def _fit(self, *a):
        super()._fit(*a)
        d = self.design
        if d.width < 10:
            return
        k = min(d.width / self.DW, d.height / self.DH)
        if abs(k - self.k) > 0.01:
            self.k = k
            self._fill(keep_bar=False)


    # ------------------------------------------------------------------ çubuk
    def _bar(self, icon, text, frac=None, extra=None):
        self.bar.clear_widgets()
        self.bar.padding = (dp(10), dp(4))
        self.bar.add_widget(icon_w(icon, dp(26)))
        col = BoxLayout(orientation="vertical")
        col.add_widget(fit_label(lbl(text, 15)))
        if frac is not None:
            col.add_widget(Bar(frac, size_hint_y=None, height=dp(10)))
        self.bar.add_widget(col)
        self.summary.text = text
        for w in (extra or ()):
            if w.size_hint_y is None:                  # sabit boylu kutu satırın ortasında durur
                w.pos_hint = {"center_y": 0.5}
            self.bar.add_widget(w)

    def _search(self):
        s_ = search_input("Ara / süz")
        s_.size_hint_x = None
        s_.width = _w44(180)
        s_.text = self.q
        s_.bind(on_text_validate=lambda w: self._q(w.text))
        s_.bind(text=lambda w, t: self._q(t) if len(t) != 1 else None)
        return s_

    def _q(self, t):
        if t != self.q:
            self.q = t
            self._fill(keep_bar=True)

    def _set(self, key):
        self.tab = key
        self.q = ""
        self.filt = "all"
        for k, b in self.btns.items():
            b.set_on(k == key)
        self._fill()

    def _pickf(self, k):
        self.filt = k
        self._fill()

    # ------------------------------------------------------------------ içerik
    def _new_sv(self):
        return ScrollView(do_scroll_x=False, bar_width=dp(5), bar_color=(0.55, 0.38, 0.22, 1),
                          bar_inactive_color=(0.45, 0.3, 0.18, 0.8))

    def _fill(self, keep_bar=False):
        # v0.5.1: her sekmede yeni bir ScrollView (eskisinin kaydırma/konum durumu bazı ekran oranlarında
        # yeni listeyi görünmez bırakıyordu)
        old = self.sv
        new = self._new_sv()
        for i, (w, rect, fs) in enumerate(self.items):
            if w is old:
                self.items[i] = (new, rect, fs)
                break
        idx = self.design.children.index(old) if old in self.design.children else 0
        self.design.remove_widget(old)
        self.design.add_widget(new, index=idx)
        self.sv = new
        getattr(self, "_t_" + self.tab)(keep_bar)
        self._place_sv()
        from kivy.clock import Clock as _Ck
        _Ck.schedule_once(lambda dt: self._place_sv(), 0)

    def _place_sv(self):
        d = self.design
        if d.width < 10:
            return
        k = min(d.width / self.DW, d.height / self.DH)
        ox = d.x + (d.width - self.DW * k) / 2.0
        oy = d.y + (d.height - self.DH * k) / 2.0
        for w, (x, y, ww, hh), fs in self.items:
            if w is self.sv:
                w.size_hint = (None, None)
                w.size = (ww * k, hh * k)
                w.pos = (ox + x * k, oy + (self.DH - y - hh) * k)
        self.sv.scroll_y = 1

    def _grid(self, cols):
        g_ = GridLayout(cols=cols, spacing=dp(8), size_hint_y=None, padding=dp(4))
        g_.bind(minimum_height=g_.setter("height"))
        return g_

    def _list(self):
        g_ = GridLayout(cols=1, spacing=dp(5), size_hint_y=None, padding=dp(2))
        g_.bind(minimum_height=g_.setter("height"))
        return g_

    def _t_events(self, keep):
        j = self.game.journal
        evs = list(j["events"])
        if not self.newest:
            pass
        else:
            evs.reverse()
        q = fold(self.q)
        evs = [e for e in evs if not q or q in fold(e[2])]
        if not keep:
            srt = flat_button("En Yeni" if self.newest else "En Eski", style="wood",
                              font_size=sp(13), size_hint_x=None, width=_w44(110))
            srt.bind(on_release=lambda *a: (setattr(self, "newest", not self.newest), self._fill()))
            self._bar("scroll", "%d kayıt listeleniyor" % len(evs), extra=(self._search(), srt))
        else:
            self.summary.text = "%d kayıt listeleniyor" % len(evs)
        box = self._list()
        for day, clock, text in evs[:150]:
            name, col, icon = ev_cat(text)
            r = Row(height=dp(50))
            r.add_widget(icon_w(icon, dp(28)))
            r.add_widget(lbl("[color=f0c860][b]Gün %d · %s[/b][/color]" % (day, clock), 14, size_hint_x=None,
                             width=dp(98) if self._z44 <= 1 else _w44(112)))
            if self._z44 > 1:                                  # büyütülünce satır dar: olay yazısı iki satıra sığsın
                fit_label(r.children[0])
            r.add_widget(lbl("[b]%s[/b]" % text, 14))
            if self._z44 > 1:
                fit_label(r.children[0], 0.7)
            with base() if self._z44 > 1 else nullcontext():
                r.add_widget(chip(name, col))
            from game.journal_places import where_event          # v0.5.0 PDF: kayıt konumu → harita
            loc = where_event(self.game, (day, clock, text))
            if loc:
                mb = flat_button("Harita", style="wood", font_size=sp(13), size_hint_x=None, width=dp(78) if self._z44 <= 1 else _w44(84))
                mb.bind(on_release=lambda *a, l=loc, t=text: self._show_on_map(l, t))
                r.add_widget(mb)
            box.add_widget(r)
        if not evs:
            box.add_widget(lbl("Henüz kayda değer bir olay yok." if not q else "Aramaya uyan kayıt yok.", 15,
                               size_hint_y=None, height=dp(40)))
        self.sv.add_widget(box)

    def _show_on_map(self, loc, text):
        """v0.5.0 PDF: günlük kaydının yerini haritada gösterir (günlük kapanır, harita o noktada açılır)."""
        from kivy.clock import Clock
        from game.journal_places import show_on_map
        g = self.game
        show_on_map(g, loc, text.split(": ")[-1])
        scr = self.screen

        def _open(*_a):
            from .panels2 import MapPanel
            if scr.panel is not self:
                return
            mp = MapPanel(scr)
            scr.open_panel(mp)
            mp.focus_tile(loc[0], loc[1], loc[2])
        Clock.schedule_once(_open, 0.05)

    def _t_quests(self, keep):
        g = self.game
        act = g.quests["active"]
        done = g.quests["done"]
        self._bar("scroll", "[b]%d[/b] etkin görev (en fazla 3)   ·   [b]%d[/b] tamamlandı   ·   [b]%d[/b] köy" % (
            len(act), done, len(g.vstates)))
        body = BoxLayout(size_hint_y=None, spacing=dp(10))
        left = BoxLayout(orientation="vertical", size_hint_x=0.42, spacing=dp(6), padding=dp(8))
        panel_bg(left, "ui_panel_dark")
        left.add_widget(lbl("[b]Görev Listesi[/b]   [color=d8ccb0]%d/3[/color]" % len(act), 16, size_hint_y=None,
                            height=dp(26)))
        for q in act:
            prog = g.quest_progress(q)
            r = Row(height=dp(62))
            col = BoxLayout(orientation="vertical")
            col.add_widget(lbl("[b]%s[/b]" % q["title"], 15))
            col.add_widget(Bar(prog / float(max(1, q["n"])), col=(0.4, 0.8, 0.4) if prog >= q["n"] else
                               (0.95, 0.7, 0.25), size_hint_y=None, height=dp(10)))
            col.add_widget(lbl("[color=d8ccb0]%d/%d · Ödül %d Sikke[/color]" % (prog, q["n"], q["reward"]["coin"]),
                               12))
            r.add_widget(col)
            left.add_widget(r)
        for _ in range(3 - len(act)):
            r = Row(height=dp(44))
            r.add_widget(lbl("[color=a89a80]Boş görev yuvası[/color]", 14, halign="center"))
            left.add_widget(r)
        left.add_widget(Widget())
        right = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(6))
        panel_bg(right, "ui_panel_dark")
        if act:
            q = act[0]
            npc = g.npcs.get(q["npc"])
            prog = g.quest_progress(q)
            right.add_widget(lbl("[b][color=f0c860]%s[/color][/b]" % q["title"], 18, size_hint_y=None,
                                 height=dp(30)))
            right.add_widget(lbl("[color=d8ccb0]Veren: %s[/color]" % (npc.name if npc else "?"), 14,
                                 size_hint_y=None, height=dp(22)))
            right.add_widget(lbl(q["desc"], 15))
            right.add_widget(lbl("[color=%s]İlerleme %d/%d%s[/color]   Ödül: %d Sikke" % (
                "a8f0a0" if prog >= q["n"] else "e0c070", prog, q["n"], " — teslim et!" if prog >= q["n"] else "",
                q["reward"]["coin"]), 15, size_hint_y=None, height=dp(26)))
        else:
            tex = self.screen.sprites.tex.get("npc_elder_down_0") or self.screen.sprites.tex.get("vh_wood")
            right.add_widget(icon_w("talk", dp(64), tex=tex))
            right.add_widget(Label(text="[b]Henüz Etkin Görevin Yok[/b]", markup=True, font_size=sp(20), color=GOLD,
                                   size_hint_y=None, height=dp(30)))
            right.add_widget(Label(text="Köylerdeki NPC'lerle konuşup \"İş var mı?\" diye sor.", font_size=sp(15),
                                   color=TEXT_LIGHT, size_hint_y=None, height=dp(24)))
            tip = Row(height=dp(52))
            tip.add_widget(icon_w("scroll", dp(26)))
            tip.add_widget(lbl("İpucu: köy meydanındaki ilan panosunu ya da köylüleri kontrol et!", 14))
            right.add_widget(tip)
        body.add_widget(left)
        body.add_widget(right)
        self.sv.bind(height=lambda w, h: setattr(body, "height", max(h - dp(4), dp(260))))
        body.height = max(self.sv.height - dp(4), dp(260))
        self.sv.add_widget(body)

    def _t_biomes(self, keep):
        from game.biomes import BIOME_REV
        j = self.game.journal
        sp_ = self.screen.sprites
        live = [b for b in BIOMES if BIOMES[b].get("since") is not None and BIOMES[b]["since"] <= BIOME_REV]
        planned = [b for b in BIOMES if b not in live]
        n = len([b for b in j["biomes"] if b in live])
        self._bar("compass", "Keşfedilen: [b]%d / %d[/b] bölge  (%%%d)   ·   [color=d8ccb0]%d bölge sonraki "
                  "güncellemelerde[/color]" % (n, len(live), 100 * n // max(1, len(live)), len(planned)),
                  frac=n / float(max(1, len(live))))
        grid = self._grid(3)
        from .panels2 import map_colors                  # v1.0.0.3.8: doku paketine uyan harita renkleri
        mc = map_colors()
        for bid in live + planned:
            b = BIOMES[bid]
            found = bid in j["biomes"]
            col = mc.get((b.get("ground") or [None])[0], (80, 120, 60))
            tex = sp_.tex.get(b["trees"][0]) if b.get("trees") else None
            if bid in planned:
                grid.add_widget(Card(None, "???", "", False, thumb_col=(40, 30, 24), height=dp(150)))
                continue
            grid.add_widget(Card(tex, b["name"], "Gün %d  ·  [color=8fe08f]Keşfedildi[/color]" % j["biomes"][bid]
                                 if found else "", found, thumb_col=col, gold=True, height=dp(150)))
        self.sv.add_widget(grid)

    def _t_creatures(self, keep):
        from game.ecosystem import eco
        j = self.game.journal
        sp_ = self.screen.sprites
        from game.v1043.ever43 import MODE as _FM               # 1.0.0.4.3: moda özgü canlılar yalnız o modda listelenir
        SPECS = {k: s for k, s in ALL_SPECS.items() if self.game.mode == _FM or not k.startswith("ev_")}
        n = sum(1 for k in j["creatures"] if k in SPECS)
        filt = Filter((("all", "Tümü"), ("passive", "Pasif"), ("neutral", "Nötr"), ("aggressive", "Agresif")),
                      self.filt, self._pickf)
        self._bar("paw", "Görülen canlılar: [b]%d / %d[/b] tür  (%%%d)" % (n, len(SPECS), 100 * n // len(SPECS)),
                  frac=n / float(len(SPECS)), extra=(filt,))
        grid = self._grid(6)
        for kind, spec in SPECS.items():
            e_ = eco(kind)
            if self.filt != "all" and e_["cat"] != self.filt:
                continue
            found = kind in j["creatures"]
            from game.v1040.temper import WORDS, mode              # 1.0.0.4: kim ne zaman saldırır
            sub = "%s%s%s" % (WORDS[mode(kind)], " · " if len(WORDS[mode(kind)]) < 13 else "\n", {"full": "Evcil", "trust": "Güven", None: "Yabani"}[e_["tame"]])
            grid.add_widget(Card(sp_.tex.get("%s_0" % kind), spec["name"], sub, found, thumb_col=(70, 110, 60),
                                 gold=True, height=dp(140)))
        self.sv.add_widget(grid)

    def _t_items(self, keep):
        j = self.game.journal
        sp_ = self.screen.sprites
        cats = (("all", "Tümü"), ("tools", "Aletler"), ("weapons", "Silahlar"), ("materials", "Malzemeler"),
                ("special", "Özel"))
        filt = Filter(cats, self.filt, self._pickf)
        items = sorted((i for i in ITEMS if not ITEMS[i].get("hidden")),
                       key=lambda i: (CATEGORY_ORDER.index(ITEMS[i]["cat"]) if ITEMS[i]["cat"] in CATEGORY_ORDER
                                      else 99, ITEMS[i]["name"]))
        n = len([i for i in items if i in j["items"]])

        def ok(i):
            c = ITEMS[i]["cat"]
            f = self.filt
            return f == "all" or f == "tools" and c == "tool" or f == "weapons" and c in ("weapon", "armor") or \
                f == "materials" and c in ("resource", "material") or \
                f == "special" and (ITEMS[i].get("artifact_v5") or c in ("accessory", "potion"))
        self._bar("trophy", "[b]%d / %d[/b] eşya" % (n, len(items)), frac=n / float(len(items)),
                  extra=(filt,))
        grid = self._grid(6)
        from game.equipment import RARITY
        for it in [i for i in items if ok(i)][:240]:
            found = it in j["items"]
            r = RARITY[ITEMS[it].get("rarity", 0)]
            grid.add_widget(Card(sp_.icon(it), ITEMS[it]["name"], "[color=%02x%02x%02x]%s[/color]" % (
                tuple(int(c * 255) for c in r["color"]) + (r["name"],)), found, gold=True, height=dp(130)))
        self.sv.add_widget(grid)

    def _t_plants(self, keep):
        from game.farming import CROPS
        book = self.game.journal.get("plants", {})
        self._bar("leaf", "Bitkiler: [b]%d / %d[/b]  ·  ekim mevsimi ve hasat bilgisi" % (len(book), len(CROPS)),
                  frac=len(book) / float(len(CROPS)))
        grid = self._grid(6)
        sp_ = self.screen.sprites
        for cid, c in CROPS.items():
            found = cid in book
            sub = "+".join({"spring": "İlk", "summer": "Yaz", "autumn": "Son", "winter": "Kış"}[x]
                           for x in c["seasons"])
            grid.add_widget(Card(sp_.icon(c["yield"][0]), c["name"], sub, found, gold=True, height=dp(130)))
        self.sv.add_widget(grid)

    def _t_fish(self, keep):
        from game.fishing import FISH
        book = self.game.journal.get("fish", {})
        self._bar("fish", "Balıklar: [b]%d / %d[/b] tür yakalandı" % (len(book), len(FISH)),
                  frac=len(book) / float(len(FISH)))
        grid = self._grid(6)
        sp_ = self.screen.sprites
        for fid, f in FISH.items():
            e = book.get(fid)
            sub = ("x%d · %.1f cm" % (e["n"], e["max"])) if e else ""
            grid.add_widget(Card(sp_.icon("fish_" + fid), f["name"], sub, bool(e), thumb_col=(40, 80, 130),
                                 gold=True, height=dp(130)))
        self.sv.add_widget(grid)

    def _t_artifacts(self, keep):
        from game.archaeology import ARTIFACTS
        g = self.game
        book = g.journal.get("artifacts", {})
        self._bar("relic", "Eserler: [b]%d / %d[/b] bulundu  ·  müzede %d eşya" % (
            len(book), len(ARTIFACTS), g.museum_count()), frac=len(book) / float(len(ARTIFACTS)))
        grid = self._grid(6)
        sp_ = self.screen.sprites
        for aid, a in ARTIFACTS.items():
            grid.add_widget(Card(sp_.icon(aid), a[0], a[2], aid in book, gold=True, height=dp(130)))
        self.sv.add_widget(grid)

    def _t_achievements(self, keep):
        """Referans görsel 12: özet (kupa, 'Açılan Başarımlar', renkli çubuk, yüzde), süzgeçler, kartlar."""
        from game.progress import ACH
        from kivy.uix.relativelayout import RelativeLayout
        from .pause import Icon, text_label
        from .healthui import Card as HCard
        g = self.game
        k = self.k
        cats = sorted({a[1] for a in ACH})
        pref = [c for c in ("Keşif", "Savaş", "Üretim") if c in cats] or cats[:3]
        n = len(g.achievements)
        pct = 100 * n // max(1, len(ACH))
        self.summary.text = "Açılan Başarımlar: %d / %d" % (n, len(ACH))
        self.bar.clear_widgets()
        self.bar.padding = 0
        fl = RelativeLayout()
        self.bar.add_widget(fl)

        def put(w, x, y, ww, hh, fs=None):          # şerit içi tasarım konumu (görsel: x 52, y 224, yük. 77)
            w.size_hint = (None, None)
            w.size = (ww * k, hh * k)
            w.pos = ((x - 52) * k, (77 - (y - 224 + hh)) * k)
            if hasattr(w, "k"):
                w.k = k
            if fs:
                w.font_size = fs * k
                w.text_size = w.size
            fl.add_widget(w)
            return w
        put(Icon("trophy2"), 64, 237, 56, 50)
        put(text_label("Açılan Başarımlar:  [color=ffffff]%d / %d[/color]" % (n, len(ACH))), 134, 228, 400, 40, 27)
        put(GradBar(n / float(len(ACH)), cols=((0.85, 0.3, 0.25), (0.95, 0.77, 0.22), (0.27, 0.72, 0.33),
                                               (0.24, 0.56, 0.88))), 134, 274, 366, 14)
        put(HCard("4a2a12", "8A582C"), 512, 266, 52, 30)
        put(text_label("%d%%" % pct, halign="center", bold=False), 512, 266, 52, 30, 20)
        chips = ["Tümü"] + list(pref)
        total = sum(54 + len(n_) * 13 + 30 for n_ in chips) - 10
        right = 52 + self.bar.width / float(k) - 8 if k and self.bar.width > 50 else 52 + 1146
        fx = min(879, max(576, right - total))            # süzgeçler şeridin içinde biter
        for key, name, ic in [("all", "Tümü", "grid4")] + [(c, c, {"Keşif": "compass", "Savaş": "sword2",
                                                                    "Üretim": "anvil"}.get(c, "trophy2"))
                                                           for c in pref]:
            w = 54 + len(name) * 13
            if key == self.filt:
                put(HCard("2e1a0c", "6a4424"), fx, 237, w + 20, 51)
            put(Icon(ic), fx + 12, 246, 32, 32)
            b = put(ButtonBehaviorLabel(text=name, color=(0.97, 0.9, 0.74, 1) if key == self.filt else
                                        (0.97, 0.82, 0.44, 1), bold=True, halign="left", valign="middle",
                                        outline_width=1, outline_color=(0.1, 0.05, 0.02, 1)),
                    fx + 50, 237, w - 30, 51, 25)
            b.bind(on_release=lambda btn, kk=key: self._pickf(kk))
            fx += w + 30
        box = GridLayout(cols=1, spacing=15.5 * k, size_hint_y=None, padding=(6 * k, 4 * k, 14 * k, 4 * k))
        box.bind(minimum_height=box.setter("height"))
        icon_of = {"Keşif": "compass", "Tarım": "sprout", "Balıkçılık": "fish2", "Avcılık": "sword2",
                   "Koleksiyon": "trophy2", "Arkeoloji": "urn", "Üretim": "anvil", "İnşa": "house",
                   "Canlılar": "rabbit", "Köy": "house", "Savaş": "sword2", "Hayatta kalma": "sun2"}
        ach_icon = {   # referans: her başarımın kendi ikonu
            "explore_1": "compass", "explore_2": "bag", "explore_3": "globe", "walk_1": "map", "walk_2": "dash",
            "farm_1": "seeds", "farm_2": "sprout", "farm_3": "leaf", "ranch_1": "paw", "fish_1": "fish2",
            "fish_2": "fish_orange", "fish_c": "book", "hunt_1": "target", "hunt_2": "skull", "col_1": "chest",
            "col_2": "medal", "arch_1": "relic", "arch_2": "urn", "craft_1": "hammer", "cook_1": "food",
            "cook_2": "meat", "build_1": "house", "comfort_1": "bed", "pet_1": "dog", "pet_2": "rabbit",
            "village_1": "handshake", "village_2": "store", "quest_1": "quest", "fight_1": "sword2",
            "fight_2": "trophy2", "survive_1": "sun2", "survive_2": "sunrise", "event_1": "sparkle", "dig_1": "pick",
            "camp_1": "fire", "boat_1": "wave"}
        for aid, cat, name, desc, stat, need, rew in ACH:
            if self.filt != "all" and cat != self.filt:
                continue
            done = aid in g.achievements
            have = min(need, g.stat_value(stat))
            ic = ach_icon.get(aid) or icon_of.get(cat, "trophy2")
            if not (done or have):
                ic = "lock"
            box.add_widget(AchCard(k * self._z44, ic, name, cat, desc, have, need, done))
        self.sv.add_widget(box)

    def _t_stats(self, keep):
        from game.progress import STAT_NAMES
        g = self.game
        self._bar("chart", "Hayatta kalma istatistikleri  ·  Mevsim: [b]%s[/b]  ·  Ev konforu: [b]%d/10[/b]" % (
            g.season_name, g._comfort))
        grid = self._grid(2)
        for k, (nm, unit) in STAT_NAMES.items():
            v = g.stat_value(k)
            if k in ("distance", "boat_distance"):
                txt = "%.1f km" % (v / 1000.0) if v >= 1000 else "%d m" % v
            elif k == "play_time":
                txt = "%d sa %d dk" % (v // 60, v % 60)
            else:
                txt = "%d%s" % (v, (" " + unit) if unit else "")
            r = Row(height=dp(44))
            r.add_widget(fit_label(lbl(nm, 15)))
            r.add_widget(lbl("[b][color=f0c860]%s[/color][/b]" % txt, 16, halign="right", size_hint_x=0.4))
            grid.add_widget(r)
        self.sv.add_widget(grid)
