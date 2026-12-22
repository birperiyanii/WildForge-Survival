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

CREAM = (0xF6 / 255.0, 0xEB / 255.0, 0xD7 / 255.0, 1)
GOLD = (0xF4 / 255.0, 0xD0 / 255.0, 0x6F / 255.0, 1)
SUBGREEN = (0x8C / 255.0, 0xE0 / 255.0, 0x8A / 255.0, 1)
SHADOW = (0.10, 0.05, 0.02, 1)
REF_W, REF_H = 1344.0, 756.0
DW, DH = 934.0, 640.0


class Icon(Widget):
    """Tek bir pixel art ikon (tuval üzerinde; konumu ve boyutu her yerleşimde birlikte güncellenir)."""

    def __init__(self, name="", **kw):
        super().__init__(**kw)
        with self.canvas:
            Color(1, 1, 1, 1)
            self._r = Rectangle(source=ui_path("ui_ic_" + name))
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        s = min(self.width, self.height)
        self._r.size = (s, s)
        self._r.pos = (self.center_x - s / 2.0, self.center_y - s / 2.0)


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
    return Label(text=text, color=color, bold=bold, halign=halign, valign="middle", markup=True,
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
            y0 = self.center_y - total / 2.0
            if self.icon:
                self.icon.size = (ic, ic)
                self.icon.pos = (self.center_x - ic / 2.0, y0 + th + gap)
            self.lbl.size = (tw, th)
            self.lbl.pos = (self.center_x - tw / 2.0, y0)
            return
        gap = (14 if self.align == "center" else 10) * k if self.icon else 0
        sw = self.sub.texture_size[0] if self.sub else 0
        room = self.width - (14 * k if self.align == "left" else 0) - 10 * k - ic - gap
        if max(tw, sw) > room > 0:              # yazı düğmeye sığmıyorsa küçülür (taşma yok)
            f = room / float(max(tw, sw))
            self.lbl.font_size *= f
            self.lbl.texture_update()
            tw, th = self.lbl.texture_size
            if self.sub:
                self.sub.font_size *= f
                self.sub.texture_update()
                sw = self.sub.texture_size[0]
        group = ic + gap + max(tw, sw)
        x0 = self.center_x - group / 2.0 if self.align == "center" else self.x + 14 * k
        if self.icon:
            self.icon.size = (ic, ic)
            self.icon.pos = (x0, self.center_y - ic / 2.0)
        tx = x0 + ic + gap
        if self.sub:
            sh = self.sub.texture_size[1]
            total = th + sh - 2 * k
            y0 = self.center_y - total / 2.0
            self.lbl.size = (tw, th)
            self.lbl.pos = (tx, y0 + sh - 2 * k)
            self.sub.size = self.sub.texture_size
            self.sub.pos = (tx, y0)
        else:
            self.lbl.size = (tw, th)
            self.lbl.pos = (tx, self.center_y - th / 2.0)


class PSlider(Widget):
    """Referanstaki kaydırıcı: koyu kanal, altın dolgu, krem tutamaç."""
    value = NumericProperty(0.5)
    min = NumericProperty(0.0)
    max = NumericProperty(1.0)
    k = NumericProperty(1.0)

    def __init__(self, **kw):
        super().__init__(**kw)
        with self.canvas:
            Color(*SHADOW)
            self._edge = Rectangle()
            Color(0x5C / 255.0, 0x43 / 255.0, 0x28 / 255.0, 1)
            self._ch = Rectangle()
            Color(0xE6 / 255.0, 0xB8 / 255.0, 0x3A / 255.0, 1)
            self._fill = Rectangle()
            Color(1, 0.93, 0.6, 1)
            self._fl = Rectangle()
            Color(0x3A / 255.0, 0x25 / 255.0, 0x12 / 255.0, 1)
            self._hb = Rectangle()
            Color(0xEF / 255.0, 0xE6 / 255.0, 0xD5 / 255.0, 1)
            self._h = Rectangle()
            Color(0.72, 0.66, 0.58, 1)
            self._hs = Rectangle()
        self.bind(pos=self._u, size=self._u, value=self._u, k=self._u)

    def frac(self):
        r = (self.max - self.min) or 1.0
        return max(0.0, min(1.0, (self.value - self.min) / r))

    def _u(self, *a):
        k = self.k
        th = 14 * k
        cy = self.center_y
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
        if self.x - 10 * self.k <= t.x <= self.right + 10 * self.k and self.y <= t.y <= self.top:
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
            if self.kind == "vline":
                Color(0.17, 0.08, 0.03, 1)
                Rectangle(pos=(x, y), size=(w / 2.0, h))
                Color(0.55, 0.37, 0.2, 1)
                Rectangle(pos=(x + w / 2.0, y), size=(w / 2.0, h))
            elif self.kind == "hline":
                Color(0.62, 0.45, 0.27, 1)
                Rectangle(pos=(x, y), size=(w, h))
            else:
                left = self.kind == "tip_l"
                tipx = x if left else x + w
                base = x + w if left else x
                Color(0.10, 0.05, 0.02, 1)
                Triangle(points=[tipx, y + h / 2.0, base, y, base, y + h])
                Color(0xE2 / 255.0, 0xB2 / 255.0, 0x5F / 255.0, 1)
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
        self.design = FloatLayout()
        self.add_widget(self.design)

    def put(self, w, rect, fs=None):
        self.design.add_widget(w)
        self.items.append((w, rect, fs))
        return w

    def start_fit(self):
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


class PauseMenu(RefPanel):
    def __init__(self, screen, **kw):
        super().__init__(screen, **kw)
        g = self.game
        put = self.put
        later = lambda f: (lambda: Clock.schedule_once(lambda dt: f(), 0.15))
        sess = getattr(screen, "session", None)
        client = getattr(g, "is_client", False)

        # ---- çerçeve ve başlık
        put(Box("ui_pause_frame", border=18, disp=18), (0, 37, 934, 603))
        put(Deco("tip_l"), (200, 24, 30, 38))
        put(Deco("tip_r"), (704, 24, 30, 38))
        put(Box("ui_pause_banner", border=15, disp=12), (228, 0, 478, 86))
        put(text_label("Oyun Duraklatıldı", color=GOLD, halign="center"), (228, 0, 478, 86), 40)

        # ---- bilgi şeridi: Seed · Keşfedilen bölge · Bölge
        put(Box("ui_pause_inset", border=12, disp=6), (38, 110, 857, 52))
        seed = put(text_label("Seed: [color=ffffff]%d[/color]" % g.seed, halign="right"), (48, 116, 236, 40), 22)
        self.seed_lbl = seed
        cp = put(_TapIcon(name="copy"), (290, 124, 24, 24))
        cp.bind(on_release=lambda *a: self._copy_seed())
        put(text_label("•", halign="center"), (318, 116, 20, 40), 22)
        put(text_label("Keşfedilen bölge: [color=ffffff]%d Chunk[/color]" % len(g.world.explored),
                       halign="center"), (338, 116, 312, 40), 22)
        put(text_label("•", halign="center"), (650, 116, 20, 40), 22)
        put(Icon("pine"), (676, 124, 24, 24))
        put(text_label("Bölge: [color=ffffff]%s[/color]" % g.biome_name()), (706, 116, 186, 40), 22)

        # ---- sol: Dünya & Karakter kutusu
        put(Box("ui_pause_inset", border=12, disp=6), (38, 188, 406, 133))
        put(text_label("Dünya & Karakter", color=(0.93, 0.82, 0.62, 1), halign="center"), (38, 194, 406, 36), 23)
        if not client:                                     # v1.0.0.3.4 Yetenek Ağacı
            pts = g.skill_points()
            sk = put(PButton("amber" if pts > 0 else "wood", "sparkle", "Yetenekler", 10, 26, show_text=False),
                     (392, 194, 44, 36))
            sk.bind(on_release=lambda *a: self._run(lambda: screen.open_panel(__import__(
                "ui.skills", fromlist=["SkillPanel"]).SkillPanel(screen))))
            self.btn_skills = sk
            # v1.0.0.3.5: v1.1.0 Büyü Kitabı, Savaş Uzmanlığı ve Ekipman Tezgâhı
            self.v110_btns = {}
            for icon, mod, cls, rect in (("book", "ui.spellbook", "SpellBookPanel", (344, 194, 44, 36)),
                                         ("swords", "ui.mastery_panel", "MasteryPanel", (46, 194, 44, 36)),
                                         ("anvil", "ui.gear_bench", "GearBenchPanel", (94, 194, 44, 36))):
                b = put(PButton("wood", icon, "", 10, 26, show_text=False), rect)
                b.bind(on_release=lambda *a, m=mod, c=cls: self._run(lambda: screen.open_panel(
                    getattr(__import__(m, fromlist=[c]), c)(screen))))
                self.v110_btns[cls] = b
        put(Deco("hline"), (56, 233, 370, 2))
        p = g.player
        put(Icon("clock"), (58, 249, 22, 22))
        put(text_label(g.clock_text().split()[-1]), (88, 244, 86, 32), 21)
        put(Icon("coords"), (178, 249, 22, 22))
        put(text_label("X: %d, Y: %d" % (int(p.x // 32), -int(p.y // 32))), (208, 244, 220, 32), 21)
        st = screen.cond_btn.text if hasattr(screen, "cond_btn") else "Sağlıklı"
        put(Icon("heart"), (58, 285, 22, 22))
        cond = put(text_label(st or "Sağlıklı"), (88, 280, 200, 32), 21)
        cond.shorten = True
        if g.mode == "creative":            # Yaratıcı mod anahtarları (önceden onaylı) kutunun sağ alt köşesinde
            for i, (key, label) in enumerate((("needs", "Açlık"), ("hostile", "Tehdit"))):
                on = g.rules[key]
                t = put(PButton("green" if on else "wood", "", "%s: %s" % (label, "Açık" if on else "Kapalı"), 15, 0),
                        (234 + i * 104, 280, 100, 34))
                t.bind(on_release=lambda btn, kk=key, lb=label: self._toggle(btn, kk, lb))

        # ---- sol: Evcil Hayvanlar (+ Karakter, Market)
        if not client:
            # v1.0.0.3.4: Karakter yalnızca giriş ekranında; burada Evcil Hayvanlar ve Market
            ev = put(PButton("wood", "dog", "Evcil Hayvanlar", 22, 34, align="left"), (38, 331, 200, 60))
            ev.bind(on_release=lambda *a: self._run(later(screen.open_pets)))
            # v1.0.0.3.7 Topluluk: yerleşimler, ticaret yolları, meslekler ve loncalar
            cm = put(PButton("wood", "house", "Topluluk", 22, 34, align="left"), (244, 331, 134, 60))
            cm.bind(on_release=lambda *a: self._run(later(lambda: __import__(
                "ui.v1037", fromlist=["open_community"]).open_community(screen))))
            self.btn_community = cm
            mk = put(PButton("wood", "store", "Market", 10, 34, show_text=False), (384, 331, 60, 60))
            mk.bind(on_release=lambda *a: self._run(later(screen.open_market)))
            self.btn_pets = ev
        # v1.0.0.3.6 (kullanıcı): Günlük düğmesi oyun ekranından duraklatma menüsüne taşındı
        jr = put(PButton("wood", "book", "Günlük", 10, 34, show_text=False),
                 (318, 331, 60, 60) if not client else (384, 331, 60, 60))
        jr.bind(on_release=lambda *a: self._run(later(lambda: screen.open_panel(
            __import__("ui.journal", fromlist=["JournalPanel"]).JournalPanel(screen)))))
        self.btn_journal = jr
        # ---- sol: Arkadaşını Davet Et (Wi-Fi) [+ Bluetooth / Sohbet]
        from game.net.session import mp_allowed
        if client:                       # misafir: boşluk kalmasın, iki satır da dolu
            b = put(PButton("wood", "chat", "Sohbet", 25, 38, align="left"), (38, 331, 340, 60))
            b.bind(on_release=lambda *a: self._run(later(screen.open_chat)))
            sess_ = getattr(g, "session", None)
            host = ((getattr(sess_, "welcome", None) or {}).get("host") or "Host")
            kind = getattr(getattr(sess_, "conn", None), "label", "") or ""
            via = "Bluetooth" if kind == "bluetooth" else ("İnternet" if kind == "relay" else "Wi-Fi")
            put(PButton("blue", "handshake", "Bağlı: %s" % host, 21, 46, align="left",
                        sub="%s · Misafir" % via, sub_fs=18), (38, 402, 406, 72))
        elif sess is not None:
            n = len(getattr(sess, "players", {}) or {})
            b = put(PButton("blue", "handshake", "Çok Oyunculu (Host)", 21, 46, align="left",
                            sub="Açık · %d oyuncu" % n, sub_fs=18), (38, 402, 326, 72))
            b.bind(on_release=lambda *a: self._run(later(screen.open_host_panel)))
            c = put(PButton("blue", "chat", "Sohbet", 10, 40, show_text=False), (372, 402, 72, 72))
            c.bind(on_release=lambda *a: self._run(later(screen.open_chat)))
        else:
            ok = mp_allowed(g.mode)
            bt = hasattr(screen, "invite_bt") and ok
            b = put(PButton("blue", "handshake", "Arkadaşını Davet Et (Wi-Fi)", 21, 40 if bt else 46, align="left",
                            sub="Açık" if ok else "Bu modda kapalı", sub_fs=18), (38, 402, 326 if bt else 406, 72))
            b.bind(on_release=lambda *a: self._run(screen.invite_lan))
            self.btn_invite = b
            if bt:
                c = put(PButton("blue", "bluetooth", "Bluetooth", 10, 40, show_text=False), (372, 402, 72, 72))
                c.bind(on_release=lambda *a: self._run(screen.invite_bt))
                self.btn_bt = c

        # ---- sol: Müzik & Ses, Parlaklık
        app = screen.app
        put(Box("ui_pause_inset", border=12, disp=6), (38, 485, 406, 127))
        self.sliders = {}
        for i, (name, key, lo, hi, ic) in enumerate((("Müzik & Ses", "volume", 0, 1, "sound"),
                                                       ("Parlaklık", "brightness", 0.6, 1.4, "sun"))):
            y = 489 + i * 60
            put(text_label(name, color=(0.93, 0.82, 0.62, 1)), (52, y, 240, 28), 19)
            put(Icon(ic), (52, y + 31, 26, 26))
            sl = put(PSlider(min=lo, max=hi, value=app.settings[key]), (102, y + 30, 325, 28))
            sl.bind(value=lambda w, v, kk=key: app.set_setting(kk, round(v, 2)))
            self.sliders[key] = sl

        # ---- sütun ayırıcı
        put(Deco("vline"), (465, 188, 4, 424))

        # ---- sağ sütun
        cont = put(PButton("green", "play2", "Devam Et", 34, 44),
                   (491, 186, 406, 155) if client else (491, 186, 406, 122))
        cont.bind(on_release=lambda *a: self.dismiss())
        self.btn_continue = cont
        real = not client and g.reality_allowed()          # v1.0.0.3.4 Gerçekliği Değiştir
        st_ = put(PButton("wood", "gear2", "Ayarlar", 27, 34),
                  (491, 357, 406, 115) if client else (491, 324, 199 if real else 406, 72))
        st_.bind(on_release=lambda *a: self._run(lambda: screen.app.open_settings_panel(screen)))
        if real:
            rb = put(PButton("blue", "globegear", "Gerçekliği Değiştir", 18, 30, lay="stack"), (698, 324, 199, 72))
            rb.bind(on_release=lambda *a: self._run(lambda: screen.open_panel(__import__(
                "ui.reality", fromlist=["RealityPanel"]).RealityPanel(screen))))
            self.btn_reality = rb
        if not client:
            can_load = g.mode != "brutal" and sess is None
            sv = put(PButton("wood", "save2", "Kaydet", 21, 36, lay="stack"),
                     (491, 416, 193 if can_load else 406, 96))
            sv.bind(on_release=lambda *a: self._run(screen.save_game))
            if can_load:
                ld = put(PButton("wood", "reload2", "Son Kaydı Yükle", 21, 36, lay="stack"), (701, 416, 196, 96))
                ld.bind(on_release=lambda *a: self._run(screen.load_game))
        ex = put(PButton("red", "door", "Kaydet ve Ana Menü" if not client else "Dünyadan Ayrıl", 26, 36),
                 (491, 488, 406, 115) if client else (491, 527, 406, 76))
        ex.bind(on_release=lambda *a: self._run(screen.to_menu))
        self.start_fit()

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

    def _run(self, fn):
        if fn is not self.dismiss:
            self.dismiss()
        fn()


class _TapIcon(ButtonBehavior, Icon):
    pass


class ElevatorPanel(RefPanel):
    """v0.5.1 asansör: keşfedilmiş katmanlar arasında seçim (Duraklat menüsüyle aynı ahşap tasarım)."""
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
