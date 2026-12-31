"""v0.5.1 Duraklat menüsü — referans görsel 2 (1344×756) birebir.

Bütün ölçüler referans görselde ölçülen piksellerdir; tasarım alanı modalin dış sınırıdır (başlık bandı dahil):
görselde x 205…1139, y 71…711 → 934×640. Pencere ekrana, görseldeki ekran oranını koruyarak tek ölçekle
(k) sığdırılır: her ekranda oranlar aynı kalır, hiçbir öğe dışarı taşmaz.

Referansta olmayan ama oyunda daha önce onaylanmış işlevler (Karakter, Market, Bluetooth, sohbet, Yaratıcı
mod anahtarları) kaldırılmadı: görselin düzenini bozmadan aynı satırlara küçük kare düğmeler olarak yerleşti."""

from kivy.clock import Clock
from kivy.graphics import BorderImage, Color, Rectangle, Triangle
from kivy.properties import NumericProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from .theme import ui_path
from .panels import BasePanel

from ui.theme import CREAM, GOLD, PAL, MUTED, TITLE_FONT    # noqa: E402  v1.0.0.3.7: yazı renkleri temaya göre
SUBGREEN = (0x8C / 255.0, 0xE0 / 255.0, 0x8A / 255.0, 1)
SHADOW = (0.10, 0.05, 0.02, 1)
REF_W, REF_H = 1344.0, 756.0
DW, DH = 934.0, 640.0


class Icon(Widget):
    """Tek bir pixel art ikon (tuval üzerinde; konumu ve boyutu her yerleşimde birlikte güncellenir)."""

    def __init__(self, name="", stat=None, **kw):
        super().__init__(**kw)
        tex = None
        if stat:                                    # v1.0.0.3.7: değer simgeleri sol üst göstergelerle aynı
            from ui.v1037_bars import stat_texture
            tex = stat_texture(stat)
        with self.canvas:
            Color(1, 1, 1, 1)
            self._r = Rectangle(texture=tex) if tex is not None else Rectangle(source=ui_path("ui_ic_" + name))
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        s = min(self.width, self.height)
        self._r.size = (s, s)
        self._r.pos = ((self.x + self.width / 2.0) - s / 2.0, (self.y + self.height / 2.0) - s / 2.0)


class Box(Widget):
    """Dokulu 9 dilimli arka plan (çerçeve, gömme kutu, başlık bandı)."""

    def __init__(self, src, border=12, disp=9, **kw):
        super().__init__(**kw)
        self.disp = disp
        with self.canvas:
            Color(1, 1, 1, 1)
            self._b = BorderImage(source=ui_path(src), border=(border,) * 4, display_border=[disp] * 4)
        self.bind(pos=self._u, size=self._u)

    def set_k(self, k):
        self._b.display_border = [self.disp * k] * 4
        self._u()

    def _u(self, *a):
        self._b.pos, self._b.size = self.pos, self.size


class PlankFill(Widget):
    """Tahta zemin: ui_plank_tile tekrarlanarak döşenir (gerilip bantlaşmaz)."""

    def __init__(self, src="ui_plank_tile", px=48, py=16, **kw):
        super().__init__(**kw)
        from kivy.core.image import Image as CoreImage
        self.tex = CoreImage(ui_path(src)).texture
        self.tex.wrap = "repeat"
        self.tex.mag_filter = "nearest"
        self.px, self.py = px, py
        self.k = 1.0
        with self.canvas:
            Color(1, 1, 1, 1)
            self._r = Rectangle(texture=self.tex)
        self.bind(pos=self._u, size=self._u)

    def set_k(self, k):
        self.k = k
        self._u()

    def _u(self, *a):
        tw, th = self.px * 3 * self.k * 0.9, self.py * 3 * self.k * 0.9
        self._r.pos, self._r.size = self.pos, self.size
        u, v = self.width / max(1, tw), self.height / max(1, th)
        self._r.tex_coords = (0, v, u, v, u, 0, 0, 0)


def text_label(text, color=CREAM, halign="left", bold=True, **kw):
    from ui.theme import adapt_markup
    return Label(text=adapt_markup(text), color=color, bold=bold, halign=halign, valign="middle", markup=True,
                 outline_width=1, outline_color=SHADOW, **kw)


class PButton(ButtonBehavior, Widget):
    """Referanstaki ahşap düğmeler. lay: 'row' (ikon + yazı yan yana), 'stack' (ikon üstte, yazı altta)."""
    text = StringProperty("")
    k = NumericProperty(1.0)

    BG = {"green": "ui_pbtn_green", "wood": "ui_pbtn_wood", "blue": "ui_pbtn_blue", "red": "ui_pbtn_red",
          "amber": "ui_pbtn_amber"}

    def __init__(self, kind, icon, text, fs, ic, lay="row", align="center", sub="", sub_fs=0, show_text=True,
                 **kw):
        super().__init__(**kw)
        self.kind, self.lay, self.align = kind, lay, align
        self.fs, self.ic, self.sub_fs = fs, ic, sub_fs
        self.ts = 1.0
        self.text = text
        with self.canvas:
            Color(1, 1, 1, 1)
            self._bg = BorderImage(source=ui_path(self.BG[kind]), border=(12, 12, 12, 12))
        self.icon = Icon(icon) if icon else None
        if self.icon:
            self.add_widget(self.icon)
        from ui.theme import kind_txt
        self.lbl = text_label(text if show_text else "", halign="left", color=kind_txt(kind))
        self.lbl._wf_keep = True
        self.lbl.outline_width = 2
        self.add_widget(self.lbl)
        self.sub = text_label(sub, color=SUBGREEN, halign="left") if sub else None
        if self.sub:
            self.add_widget(self.sub)
        self.bind(pos=self._lay, size=self._lay, k=self._lay, state=self._state)

    def _state(self, *a):
        self._bg.source = ui_path(self.BG[self.kind] + ("_down" if self.state == "down" else ""))

    def _lay(self, *a):
        k = self.k
        self._bg.pos, self._bg.size = self.pos, self.size
        self._bg.display_border = [9 * k] * 4
        ic = self.ic * k if self.icon else 0
        self.lbl.font_size = self.fs * k * self.ts
        self.lbl.text_size = (None, None)
        self.lbl.texture_update()
        tw, th = self.lbl.texture_size
        if self.sub:
            self.sub.font_size = self.sub_fs * k * self.ts
            self.sub.text_size = (None, None)
            self.sub.texture_update()
        if self.lay == "stack":
            gap = 6 * k
            total = ic + gap + th
            y0 = (self.y + self.height / 2.0) - total / 2.0
            if self.icon:
                self.icon.size = (ic, ic)
                self.icon.pos = ((self.x + self.width / 2.0) - ic / 2.0, y0 + th + gap)
            self.lbl.size = (tw, th)
            self.lbl.pos = ((self.x + self.width / 2.0) - tw / 2.0, y0)
            return
        gap = (14 if self.align == "center" else 10) * k if self.icon else 0
        sw = self.sub.texture_size[0] if self.sub else 0
        if self.icon and not tw and not sw:                 # 1.0.0.4.4: yalnız simge varsa tam ortada, düğmeden taşmaz
            gap, ic = 0, min(ic, self.width * 0.72, self.height * 0.72)
        room = self.width - (14 * k if self.align == "left" else 0) - max(10 * k, getattr(self, "pad44", 0)) - ic - gap
        if max(tw, sw) > room > 0:              # yazı düğmeye sığmıyorsa küçülür (taşma yok)
            f = room / float(max(tw, sw))
            self.lbl.font_size *= f
            self.lbl.texture_update()
            tw, th = self.lbl.texture_size
            if self.sub:
                self.sub.font_size *= f
                self.sub.texture_update()
                sw = self.sub.texture_size[0]
        top = getattr(self, "_max44", None)     # 1.0.0.4.4: sıradaki düğmelerin yazısı tek boyda
        if top and self.lbl.font_size > top:
            self.lbl.font_size = top
            self.lbl.texture_update()
            tw, th = self.lbl.texture_size
        group = ic + gap + max(tw, sw)
        x0 = (self.x + self.width / 2.0) - group / 2.0 if self.align == "center" else self.x + 14 * k
        if self.icon:
            self.icon.size = (ic, ic)
            self.icon.pos = (x0, (self.y + self.height / 2.0) - ic / 2.0)
        tx = x0 + ic + gap
        if self.sub:
            sh = self.sub.texture_size[1]
            total = th + sh - 2 * k
            y0 = (self.y + self.height / 2.0) - total / 2.0
            self.lbl.size = (tw, th)
            self.lbl.pos = (tx, y0 + sh - 2 * k)
            self.sub.size = self.sub.texture_size
            self.sub.pos = (tx, y0)
        else:
            self.lbl.size = (tw, th)
            self.lbl.pos = (tx, (self.y + self.height / 2.0) - th / 2.0)


class PSlider(Widget):
    """Referanstaki kaydırıcı: koyu kanal, altın dolgu, krem tutamaç."""
    value = NumericProperty(0.5)
    min = NumericProperty(0.0)
    max = NumericProperty(1.0)
    k = NumericProperty(1.0)

    def __init__(self, **kw):
        super().__init__(**kw)
        # v1.0.0.3.7 (kullanıcı kuralı): dolgu temanın vurgu rengi, tutamaç temanın düğme rengi, boş kısım
        # zeminin bir tonu (gündüzde beyaz, gecede siyah tonu); dış hat renklerin koyu tonu
        sel, btn, sub, ol = (PAL.get(k) for k in ("sel", "btn", "sub", "ol"))
        f = lambda c, t=0.0: ((c[0] * (1 - t)) / 255.0, (c[1] * (1 - t)) / 255.0, (c[2] * (1 - t)) / 255.0, 1)  # noqa
        lt = lambda c, t: tuple((c[i] + (255 - c[i]) * t) / 255.0 for i in range(3)) + (1,)               # noqa
        if not sel:
            sel, btn, sub, ol = (230, 184, 58), (239, 230, 213), (92, 67, 40), (26, 13, 5)
        track = tuple(int(c * 0.72) for c in sub) if sum(sub) > 380 else tuple(min(255, int(c * 1.0 + 30)) for c in sub)
        with self.canvas:
            Color(*f(ol))
            self._edge = Rectangle()
            Color(*f(track))
            self._ch = Rectangle()
            Color(*f(sel))
            self._fill = Rectangle()
            Color(*lt(sel, 0.35))
            self._fl = Rectangle()
            Color(*f(btn, 0.5))
            self._hb = Rectangle()
            Color(*f(btn))
            self._h = Rectangle()
            Color(*f(btn, 0.18))
            self._hs = Rectangle()
        self.bind(pos=self._u, size=self._u, value=self._u, k=self._u)

    def frac(self):
        r = (self.max - self.min) or 1.0
        return max(0.0, min(1.0, (self.value - self.min) / r))

    def _u(self, *a):
        k = self.k
        th = 14 * k
        cy = (self.y + self.height / 2.0)
        x, w = self.x, self.width
        self._edge.pos, self._edge.size = (x, cy - th / 2.0), (w, th)
        b = 2 * k
        self._ch.pos, self._ch.size = (x + b, cy - th / 2.0 + b), (w - 2 * b, th - 2 * b)
        fw = (w - 2 * b) * self.frac()
        self._fill.pos, self._fill.size = (x + b, cy - th / 2.0 + b), (fw, th - 2 * b)
        self._fl.pos, self._fl.size = (x + b, cy + th / 2.0 - b - 2 * k), (fw, 2 * k)
        hw, hh = 26 * k, 30 * k
        hx = x + b + fw - hw / 2.0
        self._hb.pos, self._hb.size = (hx, cy - hh / 2.0), (hw, hh)
        self._h.pos, self._h.size = (hx + b, cy - hh / 2.0 + b), (hw - 2 * b, hh - 2 * b)
        self._hs.pos, self._hs.size = (hx + b, cy - hh / 2.0 + b), (hw - 2 * b, 4 * k)

    def _set(self, t):
        f = (t.x - self.x) / float(max(1, self.width))
        self.value = self.min + max(0.0, min(1.0, f)) * (self.max - self.min)

    def on_touch_down(self, t):
        if self.x - 10 * self.k <= t.x <= (self.x + self.width) + 10 * self.k and self.y <= t.y <= (self.y + self.height):
            t.grab(self)
            self._set(t)
            return True
        return super().on_touch_down(t)

    def on_touch_move(self, t):
        if t.grab_current is self:
            self._set(t)
            return True
        return super().on_touch_move(t)

    def on_touch_up(self, t):
        if t.grab_current is self:
            t.ungrab(self)
            return True
        return super().on_touch_up(t)


class Deco(Widget):
    """Başlık bandının yan sivri uçları ve sütunları ayıran dikey çizgi (referanstaki süsler)."""

    def __init__(self, kind, **kw):
        super().__init__(**kw)
        self.kind = kind
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        self.canvas.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        with self.canvas:
            sub = PAL.get("sub", (110, 80, 50))
            ol = PAL.get("ol", (26, 13, 5))
            fr = PAL.get("fr", (226, 178, 95))
            dkc = tuple(c * 0.7 / 255.0 for c in sub) + (1,)
            ltc = tuple(min(1.0, c * 1.12 / 255.0) for c in sub) + (1,)
            if self.kind == "vline":
                Color(*dkc)
                Rectangle(pos=(x, y), size=(w / 2.0, h))
                Color(*ltc)
                Rectangle(pos=(x + w / 2.0, y), size=(w / 2.0, h))
            elif self.kind == "hline":
                Color(*dkc)
                Rectangle(pos=(x, y), size=(w, h))
            else:
                left = self.kind == "tip_l"
                tipx = x if left else x + w
                base = x + w if left else x
                Color(*(tuple(c / 255.0 for c in ol) + (1,)))
                Triangle(points=[tipx, y + h / 2.0, base, y, base, y + h])
                Color(*(tuple(c / 255.0 for c in fr) + (1,)))
                ins = w * 0.28
                Triangle(points=[tipx + (ins if left else -ins), y + h / 2.0, base, y + h * 0.2, base, y + h * 0.8])


class RefPanel(BasePanel):
    """Referans görsele birebir pencere: öğeler tasarım koordinatlarında (görsel pikseli) verilir ve pencereye tek
    ölçekle sığdırılır. Yazılar kutusuna sığmazsa küçülür (hiçbir yazı kutusundan taşmaz)."""
    REF_W, REF_H = REF_W, REF_H
    DW, DH = DW, DH

    def __init__(self, screen, **kw):
        from kivy.core.window import Window as _W
        from .theme import ui_k
        k0 = min(_W.width / self.REF_W, _W.height / self.REF_H) * ui_k()
        kw.setdefault("size_hint", (None, None))
        kw.setdefault("size", (self.DW * k0, self.DH * k0))
        super().__init__(screen, **kw)
        self.background_color = (1, 1, 1, 0)
        self.remove_widget(self.root_box)
        self.items = []
        self.panes, self._z44 = [], 1.0                    # 1.0.0.4.4 Pencere içi boyutu
        self.design = FloatLayout()
        self.add_widget(self.design)

    def zoom44(self, z):
        """Pencere içi boyutu %100 değilken öğelerin yeni yerleri (ui/v1044_zoom.py)."""

    def put(self, w, rect, fs=None):
        self.design.add_widget(w)
        self.items.append((w, rect, fs))
        return w

    def start_fit(self):
        from . import v1044_zoom as Z
        z = Z.zk()
        if z != 1.0:
            self._z44 = z
            self.zoom44(z)
        self.design.bind(pos=self._fit, size=self._fit)

    def put_close(self, size=58, margin=14, on_close=None):
        """v1.0.0.3.4: bütün pencerelerde aynı küçük kırmızı Kapat (X), sağ üst köşe."""
        from ui.sidepanel import close_button
        b = close_button(on_close or self.dismiss)
        return self.put(b, (self.DW - size - margin, margin, size, size))

    def _fit(self, *a):
        d = self.design
        if d.width < 10:
            return
        DW, DH = self.DW, self.DH
        k = min(d.width / DW, d.height / DH)
        ox = d.x + (d.width - DW * k) / 2.0
        oy = d.y + (d.height - DH * k) / 2.0
        try:
            ts = self.screen.app.settings.get("text_scale", 1.0)
        except Exception:
            ts = 1.0
        for w, (x, y, ww, hh), fs in self.items:
            w.size_hint = (None, None)
            w.size = (ww * k, hh * k)
            w.pos = (ox + x * k, oy + (DH - y - hh) * k)
            if hasattr(w, "set_k"):
                w.set_k(k)
            if isinstance(w, PButton):
                w.ts = ts
                w.k = k
                w._lay()
            elif hasattr(w, "k"):
                w.k = k
            elif isinstance(w, Label) and fs:
                w.font_size = fs * k * ts
                w.text_size = (None, None)
                w.texture_update()
                if w.texture_size[0] > w.width > 0:
                    w.font_size *= w.width / float(w.texture_size[0] + 2)
                w.text_size = w.size
        if self.panes or self._z44 != 1.0:
            from . import v1044_zoom as Z
            Z.lay(self, k, ts)


class PauseMenu(RefPanel):
    """v1.0.0.3.7 (kullanıcı onayı, pause2): orijinal akış korunur, tema uygulanır. Başlık şeridi, üstte Seed
    satırı; solda Dünya & Karakter, Hayvanlar/Topluluk/Günlük, Arkadaşını Davet Et + Bluetooth, ses ve parlaklık;
    sağda büyük Devam Et, 2×3 simgeli düğmeler (Ayarlar/Gerçeklik, Kaydet/Son Kaydı Yükle, Market/Hileler) ve
    normal boyda Kaydet ve Ana Menü. Simgeli düğmeler, okunur yazı, boşluk yok."""
    DW, DH = 934.0, 560.0

    def zoom44(self, z):
        from . import v1044_zoom as Z
        Z.wide(self, z, (34, 97, 866, 449))

    def __init__(self, screen, **kw):
        super().__init__(screen, **kw)
        from ui.theme import BANNER_TXT
        g = self.game
        put = self.put
        later = lambda f: (lambda: Clock.schedule_once(lambda dt: f(), 0.15))   # noqa: E731
        sess = getattr(screen, "session", None)
        client = getattr(g, "is_client", False)
        L, LW = 40, 406            # sol sütun
        R, RW = 488, 406           # sağ sütun
        hw = (RW - 8) / 2.0

        # ---- çerçeve ve başlık
        put(Box("ui_pause_frame", border=18, disp=18), (0, 40, 934, 520))
        put(Deco("tip_l"), (258, 26, 26, 36))
        put(Deco("tip_r"), (650, 26, 26, 36))
        put(Box("ui_pause_banner", border=15, disp=12), (282, 2, 370, 80))
        put(text_label("Oyun Duraklatıldı", color=BANNER_TXT, halign="center", font_name=TITLE_FONT),
            (282, 2, 370, 80), 38)

        from ui.sidepanel import close_button                  # v1.0.0.3.7: Kapat (devam) sağ üstte
        self.btn_close = put(close_button(lambda: self.dismiss()), (874, 50, 46, 46))
        self.btn_close.gap = 7                        # başlık bandı dar

        # ---- Seed satırı: Seed · Keşfedilen bölge · Bölge
        put(Box("ui_pause_inset", border=12, disp=6), (L, 98, 854, 46))
        info = put(text_label("Seed: %d   •   Keşfedilen bölge: %d Chunk   •   Bölge: %s" % (
            g.seed, len(g.world.explored), g.biome_name()), halign="center"), (L + 10, 102, 800, 38), 21)
        self.seed_lbl = info
        cp = put(_TapIcon(name="copy"), (L + 818, 110, 24, 24))
        cp.bind(on_release=lambda *a: self._copy_seed())

        # ---- sol: Dünya & Karakter
        creative = g.mode == "creative"
        bh = 132 if creative else 96
        put(Box("ui_pause_inset", border=12, disp=6), (L, 158, LW, bh))
        put(text_label("Dünya & Karakter", halign="center"), (L + 96, 162, LW - 192, 34), 23)
        if not client:                                     # v1.0.0.3.4 Yetenek Ağacı, v1.1.0 pencereleri
            pts = g.skill_points()
            self.v110_btns = {}
            for icon, mod, cls, rect in (("swords", "ui.mastery_panel", "MasteryPanel", (L + 6, 164, 42, 34)),
                                         ("anvil", "ui.gear_bench", "GearBenchPanel", (L + 52, 164, 42, 34)),
                                         ("book", "ui.spellbook", "SpellBookPanel", (L + LW - 94, 164, 42, 34))):
                b = put(PButton("wood", icon, "", 10, 24, show_text=False), rect)
                b.bind(on_release=lambda *a, m=mod, c=cls: self._over(lambda: screen.open_panel(
                    getattr(__import__(m, fromlist=[c]), c)(screen))))
                self.v110_btns[cls] = b
            sk = put(PButton("amber" if pts > 0 else "wood", "sparkle", "Yetenekler", 10, 24, show_text=False),
                     (L + LW - 48, 164, 42, 34))
            sk.bind(on_release=lambda *a: self._over(lambda: screen.open_panel(__import__(
                "ui.skills", fromlist=["SkillPanel"]).SkillPanel(screen))))
            self.btn_skills = sk
        p = g.player
        st = screen.cond_btn.text if hasattr(screen, "cond_btn") else "Sağlıklı"
        y2 = 206
        put(Icon("clock"), (L + 14, y2 + 6, 22, 22))
        put(text_label(g.clock_text().split()[-1]), (L + 40, y2, 70, 34), 20)
        put(Icon("coords"), (L + 114, y2 + 6, 22, 22))
        sx, sy = getattr(g, "surface", g.world).spawn_tile          # ekrandaki ve haritadaki konumla aynı sayı
        put(text_label("X: %d, Y: %d" % (int(p.x // 32) - sx, int(p.y // 32) - sy)), (L + 140, y2, 130, 34), 20)
        put(Icon("heart", stat="health"), (L + 274, y2 + 6, 22, 22))
        cond = put(text_label(st or "Sağlıklı"), (L + 300, y2, 100, 34), 20)
        cond.shorten = True
        self.cond_lbl = cond
        if creative:                     # Yaratıcı mod anahtarları (önceden onaylı)
            for i, (key, label) in enumerate((("needs", "Açlık"), ("hostile", "Tehdit"))):
                on = g.rules[key]
                tb = put(PButton("green" if on else "wood", "", "%s: %s" % (label, "Açık" if on else "Kapalı"),
                                 16, 0), (L + 10 + i * 196, 246, 190, 36))
                tb.bind(on_release=lambda btn, kk=key, lb=label: self._toggle(btn, kk, lb))
        y = 158 + bh + 12

        # ---- sol: Hayvanlar · Topluluk · Günlük
        cw = (LW - 16) / 3.0
        if not client:
            ev = put(PButton("wood", "dog", "Hayvanlar", 19, 28), (L, y, cw, 52))
            ev.bind(on_release=lambda *a: self._over(screen.open_pets))
            self.btn_pets = ev
            # v1.0.0.3.7 Topluluk: yerleşimler, ticaret yolları, meslekler ve loncalar
            cm = put(PButton("wood", "house", "Topluluk", 19, 28), (L + cw + 8, y, cw, 52))
            cm.bind(on_release=lambda *a: self._over(lambda: (__import__(
                "ui.v1037", fromlist=["open_community"]).open_community(screen))))
            self.btn_community = cm
        # v1.0.0.3.6 (kullanıcı): Günlük duraklatma menüsünde
        jr = put(PButton("wood", "book", "Günlük", 19, 28), (L + 2 * (cw + 8), y, cw, 52) if not client
                 else (L, y, LW, 52))
        jr.bind(on_release=lambda *a: self._over(lambda: (screen.open_panel(
            __import__("ui.journal", fromlist=["JournalPanel"]).JournalPanel(screen)))))
        self.btn_journal = jr
        y += 62

        # ---- sol: Arkadaşını Davet Et (Wi-Fi) [+ Bluetooth / Sohbet]
        from game.net.session import mp_allowed
        if client:
            sess_ = getattr(g, "session", None)
            host = ((getattr(sess_, "welcome", None) or {}).get("host") or "Host")
            kind = getattr(getattr(sess_, "conn", None), "label", "") or ""
            via = "Bluetooth" if kind == "bluetooth" else ("İnternet" if kind == "relay" else "Wi-Fi")
            put(PButton("blue", "handshake", "Bağlı: %s · %s" % (host, via), 19, 30), (L, y, LW - 70, 56))
            c = put(PButton("blue", "chat", "Sohbet", 10, 32, show_text=False), (L + LW - 62, y, 62, 56))
            c.bind(on_release=lambda *a: self._run(later(screen.open_chat)))
        elif sess is not None:
            n = len(getattr(sess, "players", {}) or {})
            b = put(PButton("blue", "handshake", "Çok Oyunculu (Host) · %d" % n, 19, 30), (L, y, LW - 70, 56))
            b.bind(on_release=lambda *a: self._run(later(screen.open_host_panel)))
            c = put(PButton("blue", "chat", "Sohbet", 10, 32, show_text=False), (L + LW - 62, y, 62, 56))
            c.bind(on_release=lambda *a: self._run(later(screen.open_chat)))
        else:
            ok = mp_allowed(g.mode)
            bt = hasattr(screen, "invite_bt") and ok
            b = put(PButton("blue", "handshake", "Arkadaşını Davet Et (Wi-Fi)" if ok else "Davet bu modda kapalı",
                            19, 30), (L, y, LW - 70 if bt else LW, 56))
            b.bind(on_release=lambda *a: self._run(screen.invite_lan))
            self.btn_invite = b
            if bt:
                c = put(PButton("blue", "bluetooth", "Bluetooth", 10, 32, show_text=False), (L + LW - 62, y, 62, 56))
                c.bind(on_release=lambda *a: self._run(screen.invite_bt))
                self.btn_bt = c
        y += 66

        # ---- sol: Müzik & Ses, Parlaklık
        app = screen.app
        sh = 512 - y
        put(Box("ui_pause_inset", border=12, disp=6), (L, y, LW, sh))
        self.sliders = {}
        rows = (("Müzik & Ses", "volume", 0, 1, "sound"), ("Parlaklık", "brightness", 0.6, 1.4, "sun"))
        rh = sh / 2.0
        for i, (name, key, lo, hi, ic) in enumerate(rows):
            yy = y + i * rh
            if rh >= 58:
                put(text_label(name), (L + 14, yy + 4, 240, 26), 18)
                put(Icon(ic), (L + 14, yy + rh - 32, 24, 24))
                rect = (L + 50, yy + rh - 34, LW - 70, 28)
            else:                          # Yaratıcı'da kutu alçak: ad ile kaydırıcı yan yana (üst üste binmez)
                ym = yy + rh / 2.0
                put(Icon(ic), (L + 14, ym - 12, 24, 24))
                put(text_label(name), (L + 46, ym - 14, 112, 28), 17)
                rect = (L + 162, ym - 14, LW - 180, 28)
            sl = put(PSlider(min=lo, max=hi, value=app.settings[key]), rect)
            sl.bind(value=lambda w, v, kk=key: app.set_setting(kk, round(v, 2)))
            self.sliders[key] = sl

        # ---- sütun ayırıcı
        put(Deco("vline"), (L + LW + 19, 158, 4, 354))

        # ---- sağ sütun
        cont = put(PButton("green", "play2", "Devam Et", 34, 44), (R, 158, RW, 96))
        cont.bind(on_release=lambda *a: self.dismiss())
        self.btn_continue = cont
        real = not client and g.reality_allowed()          # Gerçekliği Değiştir / Hileler: Yaratıcı ya da hile açık
        grid = [("Ayarlar", "gear2", "wood", lambda *a: self._over(lambda: screen.app.open_settings_panel(screen)),
                 "btn_settings")]
        # v1.0.0.3.8 (kullanıcı): Gerçeklik ve Hileler yalnız dünya oluşturmada "Hileler aktif" seçildiyse çalışır;
        # yoksa pasif görünür. Market işlev atanana kadar pasif.
        passive = set()
        if not client:
            grid.append(("Gerçeklik", "globegear", "blue", lambda *a: self._over(lambda: screen.open_panel(
                __import__("ui.reality", fromlist=["RealityPanel"]).RealityPanel(screen))), "btn_reality"))
            if not real:
                passive.add("btn_reality")
        if not client:
            can_load = g.mode != "brutal" and sess is None
            grid.append(("Kaydet", "save2", "wood", lambda *a: self._run(screen.save_game), "btn_save"))
            if can_load:
                grid.append(("Son Kaydı Yükle", "reload2", "wood", lambda *a: self._run(screen.load_game), "btn_load"))
            grid.append(("Market", "store", "wood", lambda *a: None, "btn_market"))
            passive.add("btn_market")
            grid.append(("Hileler", "sparkle", "wood", lambda *a: self._over(self._cheats), "btn_cheats"))
            if not real:
                passive.add("btn_cheats")
        # 2 sütunlu ızgara; tek kalan satırın düğmesi tam genişlik (boşluk kalmaz)
        rows_ = []
        i = 0
        pair_ok = {("Ayarlar", "Gerçeklik"), ("Kaydet", "Son Kaydı Yükle"), ("Market", "Hileler")}
        while i < len(grid):
            if i + 1 < len(grid) and (grid[i][0], grid[i + 1][0]) in pair_ok:
                rows_.append([grid[i], grid[i + 1]])
                i += 2
            else:
                rows_.append([grid[i]])
                i += 1
        n_rows = len(rows_) + 1
        gy = 266
        rh_ = (512 - gy - 8 * (n_rows - 1)) / float(n_rows)
        rh_ = min(rh_, 58)
        for r, row in enumerate(rows_):
            yy = gy + r * (rh_ + 8)
            for c_, (text, icon, kind, fn, attr) in enumerate(row):
                x = R + c_ * (hw + 8)
                w = hw if len(row) == 2 else RW
                fs = 21 if len(text) < 12 else 17
                b = put(PButton(kind, icon, text, fs, 28), (x, yy, w, rh_))
                if attr in passive:
                    b.disabled = True                  # pasif: soluk görünür, dokunuş almaz
                    b.opacity = 0.45
                else:
                    b.bind(on_release=fn)
                setattr(self, attr, b)
        ex = put(PButton("red", "door", "Kaydet ve Ana Menü" if not client else "Dünyadan Ayrıl", 22, 30),
                 (R, 512 - rh_, RW, rh_))
        ex.bind(on_release=lambda *a: self._run(screen.to_menu))
        self.btn_exit = ex
        if getattr(g, "ghost", False):                 # 1.0.0.4.4 Acımasız hayalet
            from ui.v1044_ghost import pause
            pause(self)
        self.start_fit()

    def _cheats(self):
        """v1.0.0.3.8 Hileler penceresi: solda bölümler (Genel ve ölüm sebebi grupları), sağda satırlar; her ölüm
        sebebi ve durum için 5 kademe. Yaratıcı modda Genel'de Yaratıcı Araçlar düğmesi."""
        from ui.cheats38 import CheatsPanel
        self.screen.open_panel(CheatsPanel(self.screen))

    def _copy_seed(self):
        try:
            from kivy.core.clipboard import Clipboard
            Clipboard.copy(str(self.game.seed))
            self.game.msg("Seed kopyalandı: %d" % self.game.seed, 3)
        except Exception:
            pass

    def _toggle(self, btn, key, label):
        g = self.game
        g.set_option(key, not g.rules[key])
        on = g.rules[key]
        btn.text = btn.lbl.text = "%s: %s" % (label, "Açık" if on else "Kapalı")
        btn.kind = "green" if on else "wood"
        from ui.theme import kind_txt
        btn.lbl.color = kind_txt(btn.kind)
        btn._state()
        btn._lay()

    def _over(self, fn):
        """1.0.0.4.3: pencereyi menünün üzerine açar; menü altta açık kalır."""
        fn()

    def _run(self, fn):
        if fn is not self.dismiss:
            self.dismiss()
        fn()


class _TapIcon(ButtonBehavior, Icon):
    pass


def _all44(self, z):
    """Başlığın altındaki her şey tek bölmede."""
    from . import v1044_zoom as Z
    Z.wide(self, z, (24, 82, self.DW - 48, self.DH - 82 - 22))


class ElevatorPanel(RefPanel):
    """v0.5.1 asansör: keşfedilmiş katmanlar arasında seçim (Duraklat menüsüyle aynı ahşap tasarım)."""
    zoom44 = _all44
    REF_W, REF_H = 1344.0, 756.0

    def __init__(self, screen, obj, **kw):
        from game.underground import DEPTH_NAMES
        g = screen.game
        floors = g.elevator_floors()
        n = len(floors)
        self.DW = 560.0
        self.DH = 150.0 + n * 70 + 80
        super().__init__(screen, **kw)
        put = self.put
        self.obj = obj
        put(Box("ui_pause_frame", border=18, disp=18), (0, 24, 560, self.DH - 24))
        put(Box("ui_pause_banner", border=15, disp=12), (120, 0, 320, 70))
        put(text_label("Asansör", color=GOLD, halign="center"), (120, 0, 320, 70), 34)
        put(text_label("Gitmek istediğin katmanı seç:", color=(0.93, 0.82, 0.62, 1), halign="center", bold=False),
            (40, 90, 480, 34), 20)
        self.btns = {}
        for i, d in enumerate(floors):
            name = "Yüzey" if d == 0 else "%d. Katman · %s" % (d, DEPTH_NAMES[d])
            here = d == g.depth
            b = put(PButton("blue" if here else ("green" if d == 0 else "wood"), "globe2" if d == 0 else "pin",
                            name + ("  (buradasın)" if here else ""), 22, 30), (50, 140 + i * 70, 460, 60))
            b.bind(on_release=lambda btn, dd=d: self._go(dd))
            self.btns[d] = b
        self.put_close(size=50, margin=10)
        self.start_fit()

    def _go(self, d):
        g = self.game
        self.dismiss()
        g.use_elevator(self.obj, d)


class CranePanel(RefPanel):
    """v1.0.0.3.5 vinç: bir üst/alt katmana in-çık, engel üstünden aktar, halatı onar (asansörle aynı tasarım)."""
    zoom44 = _all44
    REF_W, REF_H = 1344.0, 756.0

    def __init__(self, screen, obj, **kw):
        g = screen.game
        opts = g.crane_options(obj)
        from game import crane as CR
        n = len(opts)
        self.DW = 600.0
        self.DH = 190.0 + n * 70 + 60
        super().__init__(screen, **kw)
        put = self.put
        self.obj = obj
        put(Box("ui_pause_frame", border=18, disp=18), (0, 24, 600, self.DH - 24))
        put(Box("ui_pause_banner", border=15, disp=12), (140, 0, 320, 70))
        put(text_label("Vinç", color=GOLD, halign="center"), (140, 0, 320, 70), 34)
        wear = int(CR.wear_frac(obj) * 100)
        put(text_label("Halat aşınması: %%%d · Sepet: %d istif" % (wear, CR.basket_count(obj)),
                       color=(0.93, 0.82, 0.62, 1), halign="center", bold=False), (40, 90, 520, 34), 20)
        self.hint = put(text_label("", color=(1.0, 0.75, 0.6, 1), halign="center", bold=False),
                        (40, 128, 520, 30), 18)
        self.btns = {}
        for i, (oid, label, ok, why) in enumerate(opts):
            icon = "pin" if oid.startswith("layer") else ("hammer" if oid == "repair" else "globe2")
            b = put(PButton("green" if ok else "wood", icon, label, 22, 30), (60, 170 + i * 70, 480, 60))
            b.opacity = 1.0 if ok else 0.55
            b.bind(on_release=lambda btn, o=oid, good=ok, w=why: self._go(o, good, w))
            self.btns[oid] = b
        self.put_close(size=50, margin=10)
        self.start_fit()

    def _go(self, opt, ok, why):
        if not ok:
            self.hint.text = why or "Şu an kullanılamaz."
            return
        g = self.game
        self.dismiss()
        g.crane_use(self.obj, opt)
