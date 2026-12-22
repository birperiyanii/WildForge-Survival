"""Karakter ekranı. v1.0.0.1: kullanıcı görseli + ölçü belgesi (1280×720 referans) ile baştan kuruldu.

Yerleşim (referans koordinatları, pencere 30,14 – 1250,706):
- Üst: Kapat (kırmızı) · "Karakter" başlığı (süslemeli) · Kaydet ve Oyna (yeşil)
- Sol: Önizleme (orman zemini, taş platform, 4 yön) · Zırhı Göster / Rastgele / Sıfırla · kilitli görünüm
  parşömeni · Kişilik / Özellik (5 slot, seçili altın çerçeve)
- Sağ: 5 sekme (Kafa / Saç, Yüz / Göz, Kıyafet / Zırh, Aksesuarlar, Renk Paleti) · seçici satırlar (< değer >),
  renk şeritleri, mini saç ikonları · Başlangıç Eşyası + Varsayılan + Ses Test Et + bilgi notu.
Dokunma: küçük ok düğmelerine ek olarak değer kutusunun sol yarısı "önceki", sağ yarısı "sonraki"dir; renk
şeridinde dokunulan kutu seçilir (telefonda küçük hedefler için)."""

import copy

from kivy.clock import Clock
from kivy.graphics import Color, Ellipse, Line, Rectangle
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.stencilview import StencilView
from kivy.uix.widget import Widget

from game.character import (BEARDS, BEARD_NAMES, EYE_TYPES, EYE_TYPE_NAMES, PANTS_STYLES, PANTS_NAMES, POSES,
                            POSE_NAMES, VOICES, VOICE_NAMES, TRAITS, TRAIT_ORDER, START_ITEMS, NEW_LOOK_DEFAULTS,
                            player_layers, voice_clip)
from game.items import ITEMS
from game.transport import (HAIR_STYLES, HAIR_NAMES, SHIRT_STYLES, SHIRT_NAMES, HATS, HAT_NAMES, ACCS, ACC_NAMES,
                            SKIN_TONES, HAIR_COLORS, EYE_COLORS, CLOTH_COLORS, DEFAULT_LOOK)
from .sprites import ui_path

CREAM = (0xF6 / 255., 0xEB / 255., 0xD7 / 255., 1)
INK = (0x3B / 255., 0x23 / 255., 0x11 / 255., 1)
GOLD = (0xF5 / 255., 0xD0 / 255., 0x56 / 255., 1)
COLS = (SKIN_TONES, HAIR_COLORS, EYE_COLORS, CLOTH_COLORS)
START_NAMES = {iid: "%s%s" % (ITEMS[iid]["name"] if iid in ITEMS else iid, " ×%d" % n if n > 1 else "")
               for iid, n in START_ITEMS}

# satır: (anahtar, etiket, ikon, seçenekler, adlar, renk anahtarı, renk listesi, sekme)
ROWS = (
    ("hair", "Saç Stili", "person", HAIR_STYLES, HAIR_NAMES, None, None, "head"),
    ("hair_c", "Saç Rengi", "pencil", None, None, "hair_c", HAIR_COLORS, "head"),
    ("beard", "Yüz Kılları / Sakal", "person", BEARDS, BEARD_NAMES, None, None, "face"),
    ("skin", "Ten Rengi", "palette", None, None, "skin", SKIN_TONES, "face"),
    ("eye_t", "Göz Tipi & Rengi", "eye", EYE_TYPES, EYE_TYPE_NAMES, "eyes", EYE_COLORS, "face"),
    ("shirt", "Üst Giyim (Tunik/Yelek)", "needle_sew", SHIRT_STYLES, SHIRT_NAMES, None, None, "cloth"),
    ("shirt_c", "Üst Renk", "palette", None, None, "shirt_c", CLOTH_COLORS, "cloth"),
    ("pants", "Alt Giyim / Pantolon", "needle", PANTS_STYLES, PANTS_NAMES, None, None, "cloth"),
    ("pants_c", "Alt Renk", "pencil", None, None, "pants_c", CLOTH_COLORS, "cloth"),
    ("hat", "Şapka / Başlık", "helmet", HATS, HAT_NAMES, "hat_c", CLOTH_COLORS, "head"),
    ("acc", "Aksesuar", "sparkle", ACCS, ACC_NAMES, None, None, "acc"),
    ("pose", "Duruş / Poz", "person", POSES, POSE_NAMES, None, None, "acc"),
    ("voice", "Ses / Ton", "talk", VOICES, VOICE_NAMES, None, None, "acc"),
)
TABS = (("head", "Kafa / Saç", "person"), ("face", "Yüz / Göz", "eye"), ("cloth", "Kıyafet / Zırh", "helmet"),
        ("acc", "Aksesuarlar", "sparkle"), ("colors", "Renk Paleti", "palette"))
TAB_X = ((538, 128), (674, 128), (810, 134), (952, 134), (1094, 124))
COSMETIC_KEYS = ("hair", "shirt", "hat", "acc")
MINI_HAIR = ("short", "messy", "long", "braid", "spiky", "tied")


def _tc(r, g, b, a=1.0):
    """v1.0.0.3.7: kodda sabit kahverengi tonlar seçili temanın rengine çevrilir; açıklık aynı kalır."""
    import colorsys
    try:
        from ui.theme import PAL
        t = PAL.get("btn")
    except Exception:
        t = None
    h0, l0, s0 = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    if not t:
        return (r / 255.0, g / 255.0, b / 255.0, a)
    ht, lt, st = colorsys.rgb_to_hls(t[0] / 255.0, t[1] / 255.0, t[2] / 255.0)
    rr, gg, bb = colorsys.hls_to_rgb(ht, l0, min(1.0, st * 0.9))
    return (rr, gg, bb, a)


def _rgba(c, a=1.0):
    return (c[0] / 255.0, c[1] / 255.0, c[2] / 255.0, a)


def _frame(w, fill, border, width=1.4, inset=None):
    """Düz dolgu + çerçeve (boyut değişince güncellenir)."""
    with w.canvas.before:
        fc = Color(*fill)
        r = Rectangle()
        bc = Color(*border)
        ln = Line(width=width)
        if inset:
            Color(*inset)
            ln2 = Line(width=1)

    def upd(*a):
        r.pos, r.size = w.pos, w.size
        ln.rectangle = (w.x + 1, w.y + 1, w.width - 2, w.height - 2)
        if inset:
            ln2.rectangle = (w.x + 4, w.y + 4, w.width - 8, w.height - 8)
    w.bind(pos=upd, size=upd)
    upd()
    w._fc, w._bc, w._ln = fc, bc, ln
    return w


def draw_look(canvas, sprites, look, d, x, y, s, head_only=False, f=0):
    """Karakteri (x, y) sol alt köşesine s ölçeğiyle çizer. head_only: yalnız baş (üst 13 satır)."""
    t = sprites.tex
    with canvas:
        for name, c in player_layers(look, d, f, COLS):
            tex = t.get(name)
            if tex is None:
                continue
            Color(*(_rgba(c) if c else (1, 1, 1, 1)))
            k = getattr(sprites, "hd", {}).get(id(tex), 1)
            if head_only:
                reg = tex.get_region(0, 11 * k, 16 * k, 13 * k)
                reg.mag_filter = "nearest"
                Rectangle(texture=reg, pos=(x, y), size=(16 * s, 13 * s))
            else:
                tex.mag_filter = "nearest"
                Rectangle(texture=tex, pos=(x, y), size=(16 * s, 24 * s))


class Preview(StencilView):
    """Orman zemini + taş platform + 4 yön (ön, sağ, arka, sol)."""

    def __init__(self, panel, **kw):
        super().__init__(**kw)
        self.panel = panel
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *a):
        p = self.panel
        t = p.screen.sprites.tex
        self.canvas.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        with self.canvas:
            for i in range(8):                                   # orman: koyudan açığa yeşil katmanlar
                c = 0.16 + i * 0.03
                Color(c * 0.55, c * 1.15, c * 0.5, 1)
                Rectangle(pos=(x, y + h * (0.25 + i * 0.094)), size=(w, h * 0.094 + 1))
            Color(0.24, 0.42, 0.18, 1)
            Rectangle(pos=(x, y), size=(w, h * 0.27))
            for i, (tn, fx, fs) in enumerate((("oak", -0.04, 0.62), ("pine", 0.16, 0.55), ("tree", 0.70, 0.6),
                                              ("oak", 0.86, 0.66), ("bush_berries", 0.07, 0.18),
                                              ("bush", 0.82, 0.16))):
                tex = t.get(tn)
                if tex is None:
                    continue
                th = h * fs
                tw = th * tex.width / max(1, tex.height)
                tex.mag_filter = "nearest"
                Color(0.78, 0.85, 0.75, 1)
                Rectangle(texture=tex, pos=(x + w * fx, y + h * 0.26), size=(tw, th))
            Color(0.38, 0.36, 0.32, 1)                           # taş platform
            Ellipse(pos=(x + w * 0.05, y + h * 0.06), size=(w * 0.9, h * 0.34))
            Color(0x9C / 255., 0x96 / 255., 0x89 / 255., 1)
            Ellipse(pos=(x + w * 0.06, y + h * 0.10), size=(w * 0.88, h * 0.30))
            Color(0x6E / 255., 0x69 / 255., 0x5E / 255., 1)
            Line(ellipse=(x + w * 0.2, y + h * 0.16, w * 0.6, h * 0.18), width=1.2)
        s = min(w * 0.165 / 16, h * 0.43 / 24)
        gap = (w - 4 * 16 * s) / 5.0
        for i, d in enumerate(("down", "right", "up", "left")):
            draw_look(self.canvas, p.screen.sprites, p.game.look, d, x + gap + i * (16 * s + gap), y + h * 0.17, s)


class HeadIcon(ButtonBehavior, Widget):
    """Mini saç stili ikonu (baş + saç, ad yazısı); seçili: altın çerçeve; kilitli: soluk."""

    def __init__(self, panel, style, **kw):
        super().__init__(**kw)
        self.panel, self.style = panel, style
        self.lbl = Label(text=HAIR_NAMES.get(style, style), bold=True, color=CREAM, halign="center",
                         outline_width=1, outline_color=(0.1, 0.05, 0.02, 1))
        self.add_widget(self.lbl)
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *a):
        p = self.panel
        g = p.game
        look = dict(g.look, hair=self.style, hat="none", beard="none")
        sel = g.look["hair"] == self.style
        ok = g.cosmetic_unlocked(self.style)
        self.canvas.before.clear()                   # çocuk etiket ana tuvalde: yalnız before/after temizlenir
        self.canvas.after.clear()
        with self.canvas.before:
            Color(*_tc(0x3A, 0x21, 0x10, 0.9))
            Rectangle(pos=self.pos, size=self.size)
            Color(*(GOLD if sel else _tc(0x9E, 0x6E, 0x38, 1)))
            Line(rectangle=(self.x + 1, self.y + 1, self.width - 2, self.height - 2), width=2.2 if sel else 1.1)
        s = min(self.width * 0.62 / 16, self.height * 0.62 / 13)
        draw_look(self.canvas.before, p.screen.sprites, look, "down", self.center_x - 8 * s,
                  self.y + self.height * 0.3, s, head_only=True)
        if not ok:
            with self.canvas.after:
                Color(0, 0, 0, 0.45)
                Rectangle(pos=self.pos, size=self.size)
        self.lbl.font_size = self.height * 0.2
        self.lbl.pos, self.lbl.size = (self.x, self.y + 1), (self.width, self.height * 0.28)
        self.lbl.text_size = self.lbl.size


class Swatches(Widget):
    """Renk şeridi: dokunulan kutu seçilir; seçili kutu altın çerçeveli."""

    def __init__(self, panel, key, colors, **kw):
        super().__init__(**kw)
        self.panel, self.key, self.colors = panel, key, colors
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *a):
        n = len(self.colors)
        cur = self.panel.game.look[self.key] % n
        bw = self.width / n
        self.canvas.clear()
        with self.canvas:
            Color(*_tc(0x2B, 0x14, 0x08, 1))
            Rectangle(pos=self.pos, size=self.size)
            for i, c in enumerate(self.colors):
                Color(*_rgba(c))
                Rectangle(pos=(self.x + i * bw + 1.5, self.y + 2), size=(bw - 3, self.height - 4))
            Color(*GOLD)
            Line(rectangle=(self.x + cur * bw + 0.5, self.y + 0.5, bw - 1, self.height - 1), width=1.8)

    def on_touch_down(self, t):
        if self.collide_point(*t.pos):
            i = int((t.x - self.x) / max(1, self.width) * len(self.colors))
            self.panel.set_val(self.key, max(0, min(len(self.colors) - 1, i)))
            return True
        return super().on_touch_down(t)


class ValueBox(ButtonBehavior, Label):
    """Değer kutusu: sol yarıya dokunmak önceki, sağ yarıya dokunmak sonraki seçenek."""

    def __init__(self, panel, key, **kw):
        super().__init__(**kw)
        self.panel, self.key = panel, key

    def on_touch_down(self, t):
        if self.collide_point(*t.pos):
            self.panel.step(self.key, -1 if t.x < self.center_x else 1)
            return True
        return super().on_touch_down(t)


class TraitSlot(ButtonBehavior, Widget):
    def __init__(self, panel, tid, **kw):
        super().__init__(**kw)
        self.panel, self.tid = panel, tid
        name, icon = TRAITS[tid][0], TRAITS[tid][1]
        if icon.startswith("ui_"):
            self.img = Image(source=ui_path(icon), allow_stretch=True)
        else:
            self.img = Image(texture=panel.screen.sprites.icon(icon[5:]), allow_stretch=True)
            if self.img.texture is not None:
                self.img.texture.mag_filter = "nearest"
        self.add_widget(self.img)
        self.bind(pos=self.redraw, size=self.redraw, on_release=lambda *a: panel.set_val("trait", tid))

    def redraw(self, *a):
        sel = self.panel.game.look.get("trait") == self.tid
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*_tc(0x9E, 0x68, 0x34, 1))
            Rectangle(pos=self.pos, size=self.size)
            Color(*_tc(0x5A, 0x34, 0x16, 1))
            Rectangle(pos=(self.x + 4, self.y + 4), size=(self.width - 8, self.height - 8))
            Color(*(GOLD if sel else _tc(0x3B, 0x20, 0x0B, 1)))
            Line(rectangle=(self.x + 1, self.y + 1, self.width - 2, self.height - 2), width=2.6 if sel else 1.3)
        m = self.width * 0.16
        self.img.pos, self.img.size = (self.x + m, self.y + m), (self.width - 2 * m, self.height - 2 * m)


class TabTile(ButtonBehavior, Widget):
    def __init__(self, text, icon, **kw):
        super().__init__(**kw)
        self.active = False
        self.img = Image(source=ui_path("ui_ic_" + icon), allow_stretch=True)
        self.lbl = Label(text=text, bold=True, color=CREAM, halign="center", valign="middle",
                         outline_width=1, outline_color=(0.1, 0.05, 0.02, 1))
        self.add_widget(self.img)
        self.add_widget(self.lbl)
        self.bind(pos=self.redraw, size=self.redraw)

    def set_active(self, on):
        self.active = on
        self.redraw()

    def redraw(self, *a):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*(_tc(0xC8, 0x8D, 0x52, 1) if self.active else _tc(0x8A, 0x58, 0x2C, 1)))
            Rectangle(pos=self.pos, size=self.size)
            Color(*(_tc(0xF0, 0xC8, 0x78, 1) if self.active else _tc(0x4A, 0x25, 0x11, 1)))
            Line(rectangle=(self.x + 1, self.y + 1, self.width - 2, self.height - 2), width=1.8 if self.active else 1.2)
        ih = self.height * 0.46
        self.img.size = (ih, ih)
        self.img.pos = (self.center_x - ih / 2, self.y + self.height * 0.44)
        self.lbl.pos, self.lbl.size = (self.x, self.y + self.height * 0.04), (self.width, self.height * 0.38)
        self.lbl.text_size = self.lbl.size
        self.lbl.font_size = self.height * 0.25


class LookProfile:
    """v1.0.0.3.4: karakter yalnızca giriş ekranında özelleştirilir. Görünüm oyuncu profilinde (ayarlar) tutulur ve
    her dünyaya oyuna girerken uygulanır. CharacterPanel, dünya yerine bu profille çalışır."""

    def __init__(self, app):
        from game.transport import DEFAULT_LOOK
        self.app = app
        look = dict(DEFAULT_LOOK)
        look.update({k: v for k, v in (app.settings.get("look") or {}).items() if k in DEFAULT_LOOK})
        self.look = look
        self.cosmetics = set(app.settings.get("cosmetics_unlocked") or [])
        self.start_item_given = True          # başlangıç eşyası dünyaya girerken verilir

    def cosmetic_unlocked(self, key):
        from game.transport import FREE_COSMETICS
        return key in FREE_COSMETICS or key in self.cosmetics

    def random_look(self, rng=None):
        from game.character import CharacterMixin
        CharacterMixin.random_look(self, rng)

    def give_start_item(self):
        return False

    def msg(self, *a, **k):
        pass

    def save(self):
        self.app.set_setting("look", dict(self.look))


class ProfileScreen:
    """CharacterPanel'in beklediği ekran arayüzü (app + sprites + game) giriş ekranından."""

    def __init__(self, app):
        self.app = app
        self.sprites = app.sprites
        self.game = LookProfile(app)


class CharacterPanel(ModalView):
    REF = (30, 14, 1220, 692)

    def __init__(self, screen, **kw):
        from kivy.core.window import Window as _W
        from kivy.graphics import BorderImage
        from .theme import IconButton, TITLE_FONT
        from .theme import ui_k
        k = min(_W.width / 1280.0, _W.height / 720.0) * ui_k()
        self.k = k
        super().__init__(size_hint=(None, None), size=(1220 * k, 692 * k), auto_dismiss=False, background="",
                         background_color=(0, 0, 0, 0), overlay_color=(0, 0, 0, 0.5), **kw)
        self.screen = screen
        self.game = screen.game
        self.saved = copy.deepcopy(self.game.look)          # Kapat: değişiklikler geri alınır
        root = FloatLayout()
        with root.canvas.before:
            Color(1, 1, 1, 1)
            fr = BorderImage(source=ui_path("ui_panel_wood"), border=(24, 24, 24, 24), display_border=[24 * k] * 4)
        root.bind(pos=lambda w, v: setattr(fr, "pos", w.pos), size=lambda w, v: setattr(fr, "size", w.size))
        self.add_widget(root)
        self.root_fl = root
        IB = IconButton
        # ---------------------------------------------------- üst
        from ui.sidepanel import close_button
        self.btn_close = self.place(close_button(self.cancel), 1182, 30, 52, 52)
        orn = self.place(Widget(), 380, 44, 520, 56)
        with orn.canvas:
            Color(*_tc(0xC8, 0x96, 0x50, 1))
            ln1, ln2 = Line(width=1.4), Line(width=1.4)
            Color(*_tc(0xE0, 0x70, 0x30, 1))
            dm1, dm2 = Line(width=2), Line(width=2)

        def upd_orn(w, *a):
            cy = w.center_y
            ln1.points = (w.x, cy, w.x + w.width * 0.2, cy)
            ln2.points = (w.right - w.width * 0.2, cy, w.right, cy)
            for dm, cx in ((dm1, w.x + w.width * 0.23), (dm2, w.right - w.width * 0.23)):
                r = 7 * k
                dm.points = (cx - r, cy, cx, cy + r, cx + r, cy, cx, cy - r, cx - r, cy)
        orn.bind(pos=upd_orn, size=upd_orn)
        upd_orn(orn)
        self.place(Label(text="Karakter", font_name=TITLE_FONT, font_size=40 * k, color=CREAM, outline_width=2,
                         outline_color=(0.2, 0.1, 0.04, 1)), 510, 44, 260, 56)
        self.btn_save = self.place(IB("play", "Kaydet ve Oyna", kind="green"), 922, 46, 248, 50)
        self.btn_save.bind(on_release=lambda *a: self.save_and_play())
        # ---------------------------------------------------- sol: önizleme
        _frame(self.place(Widget(), 64, 112, 462, 332), _tc(0x4A, 0x25, 0x11, 1),
               _tc(0x2B, 0x14, 0x08, 1), 2.2, inset=_tc(0x9E, 0x6E, 0x38, 1))
        self.preview = self.place(Preview(self), 72, 126, 446, 262)
        tag = _frame(self.place(Label(text="Önizleme", bold=True, font_size=18 * k, color=CREAM), 232, 104, 126, 28),
                     _tc(0x6D, 0x3A, 0x1B, 1), _tc(0x2B, 0x14, 0x08, 1), 1.6)
        self.armor_btn = self.place(IB("check", "", kind="green"), 74, 396, 188, 40)
        self.armor_btn.bind(on_release=lambda *a: self._armor())
        b = self.place(IB("cube", "Rastgele", kind="wood"), 270, 396, 124, 40)
        b.bind(on_release=lambda *a: self.randomize())
        self.btn_random = b
        b = self.place(IB("reload", "Sıfırla", kind="wood"), 402, 396, 114, 40)
        b.bind(on_release=lambda *a: self.reset_all())
        self.btn_reset = b
        # kilitli görünüm parşömeni
        _frame(self.place(Widget(), 64, 454, 462, 118), _tc(0x5A, 0x34, 0x18, 1),
               _tc(0x2B, 0x14, 0x08, 1), 2, inset=_tc(0xC8, 0x8D, 0x52, 1))
        self.place(Image(source=ui_path("ui_ic_lock"), allow_stretch=True), 80, 494, 30, 34)
        self.info = self.place(self._lbl("", 16, CREAM), 120, 462, 396, 102)
        # kişilik / özellik
        self.place(self._lbl("Kişilik /\nÖzellik", 17, CREAM), 70, 592, 100, 58)
        self.trait_slots = {}
        for i, tid in enumerate(TRAIT_ORDER):
            self.trait_slots[tid] = self.place(TraitSlot(self, tid), 178 + i * 68, 588, 62, 62)
        self.trait_lbl = self.place(self._lbl("", 13, GOLD), 66, 654, 460, 24)
        # ---------------------------------------------------- sağ: sekmeler
        self.tab_btns = {}
        for (tid, nm, ic), (tx, tw) in zip(TABS, TAB_X):
            tb = self.place(TabTile(nm, ic), tx, 112, tw, 66)
            tb.bind(on_release=lambda w, t_=tid: self.show_tab(t_))
            self.tab_btns[tid] = tb
        _frame(self.place(Widget(), 538, 182, 680, 492), _tc(0x8A, 0x55, 0x28, 0.55),
               _tc(0x4A, 0x25, 0x11, 1), 1.8)
        self.rows = {}
        self.vals = {}
        self.btn_ids = {}
        self.swatch = {}
        self.row_bg = {}
        y = 190
        for key, label, icon, opts, names, ckey, colors, tab in ROWS:
            h = 25
            bg = self.place(Widget(), 546, y, 664, h + 2)
            with bg.canvas.before:
                bgc = Color(0, 0, 0, 0)
                bgr = Rectangle()
                Color(*_tc(0x4A, 0x25, 0x11, 0.35))
                bgl = Line(width=1)
            def upd_bg(w, *a, r=bgr, l=bgl):
                r.pos, r.size = w.pos, w.size
                l.points = (w.x, w.y, w.right, w.y)
            bg.bind(pos=upd_bg, size=upd_bg)
            upd_bg(bg)
            self.row_bg[key] = (bgc, tab)
            self.place(Image(source=ui_path("ui_ic_" + icon), allow_stretch=True), 552, y + 2, 22, 22)
            self.place(self._lbl(label, 15.5, CREAM), 582, y, 232, h)
            sel_key = key if opts is not None else None
            if sel_key:
                b1 = self.place(IB("", "<", kind="wood"), 818, y + 1, 24, h - 2)
                vb = self.place(ValueBox(self, key, text="", bold=True, font_size=14.5 * k, color=INK,
                                         halign="center", valign="middle", shorten=True), 844, y + 1, 174, h - 2)
                vb.bind(size=lambda w, s_: setattr(w, "text_size", s_))
                _frame(vb, _tc(0xE5, 0xCF, 0xA3, 1), _tc(0x4A, 0x25, 0x11, 1), 1.1)
                b2 = self.place(IB("", ">", kind="wood"), 1020, y + 1, 24, h - 2)
                b1.bind(on_release=lambda w, kk=key: self.step(kk, -1))
                b2.bind(on_release=lambda w, kk=key: self.step(kk, 1))
                self.vals[key] = vb
                self.btn_ids[key] = (b1, b2)
            else:                                            # yalnız renk: değer kutusu renk adı/sırası
                b1 = self.place(IB("", "<", kind="wood"), 818, y + 1, 24, h - 2)
                vb = self.place(ValueBox(self, ckey, text="", bold=True, font_size=14.5 * k, color=INK,
                                         halign="center", valign="middle"), 844, y + 1, 174, h - 2)
                vb.bind(size=lambda w, s_: setattr(w, "text_size", s_))
                _frame(vb, _tc(0xE5, 0xCF, 0xA3, 1), _tc(0x4A, 0x25, 0x11, 1), 1.1)
                b2 = self.place(IB("", ">", kind="wood"), 1020, y + 1, 24, h - 2)
                b1.bind(on_release=lambda w, kk=ckey: self.step(kk, -1))
                b2.bind(on_release=lambda w, kk=ckey: self.step(kk, 1))
                self.vals[ckey] = vb
                self.btn_ids[ckey] = (b1, b2)
            if ckey:
                sw_x = 1050
                sw_w = 154 if key != "eye_t" else 128
                self.swatch[ckey] = self.place(Swatches(self, ckey, colors), sw_x, y + 4, sw_w, h - 6)
                if key == "eye_t":
                    self.place(Image(source=ui_path("ui_ic_eye"), allow_stretch=True), 1182, y + 2, 24, 22)
            y += h + 2
            if key == "hair":                                # mini saç ikonları
                self.mini = []
                for i, st in enumerate(MINI_HAIR):
                    hi = self.place(HeadIcon(self, st), 848 + i * 60, y, 54, 50)
                    hi.bind(on_release=lambda w, s_=st: self.pick_hair(s_))
                    self.mini.append(hi)
                y += 52
        # ---------------------------------------------------- alt: başlangıç eşyası
        line = self.place(Widget(), 546, 612, 664, 2)
        with line.canvas:
            Color(*_tc(0x4A, 0x25, 0x11, 1))
            lr = Rectangle()
        line.bind(pos=lambda w, v: setattr(lr, "pos", w.pos), size=lambda w, v: setattr(lr, "size", w.size))
        lr.pos, lr.size = line.pos, line.size
        self.place(Image(source=ui_path("ui_ic_chest"), allow_stretch=True), 552, 620, 24, 24)
        self.place(self._lbl("Başlangıç Eşyası", 16, CREAM), 582, 618, 232, 28)
        b1 = self.place(IB("", "<", kind="wood"), 818, 619, 24, 26)
        vb = self.place(ValueBox(self, "start_item", text="", bold=True, font_size=14.5 * k, color=INK,
                                 halign="center", valign="middle", shorten=True), 844, 619, 174, 26)
        vb.bind(size=lambda w, s_: setattr(w, "text_size", s_))
        _frame(vb, _tc(0xE5, 0xCF, 0xA3, 1), _tc(0x4A, 0x25, 0x11, 1), 1.1)
        b2 = self.place(IB("", ">", kind="wood"), 1020, 619, 24, 26)
        b1.bind(on_release=lambda w: self.step("start_item", -1))
        b2.bind(on_release=lambda w: self.step("start_item", 1))
        self.vals["start_item"] = vb
        self.btn_ids["start_item"] = (b1, b2)
        self.btn_default = self.place(IB("back", "Varsayılan", kind="wood"), 548, 650, 116, 30)
        self.btn_default.bind(on_release=lambda *a: self.reset_tab())
        self.btn_voice = self.place(IB("sound", "Ses Test Et", kind="wood"), 672, 650, 134, 30)
        self.btn_voice.bind(on_release=lambda *a: self.test_voice())
        self.place(Image(source=ui_path("ui_ic_info"), allow_stretch=True), 818, 654, 20, 20)
        self.start_note = self.place(self._lbl("", 14, CREAM), 844, 648, 366, 32)
        self.tab = "head"
        self.show_tab("head")
        self.refresh()

    # ------------------------------------------------------------ yerleşim
    def place(self, w, x, y, ww, hh):
        k = self.k
        w.size_hint = (None, None)
        w.size = (ww * k, hh * k)
        w.pos_hint = {"x": (x - self.REF[0]) / float(self.REF[2]), "top": 1 - (y - self.REF[1]) / float(self.REF[3])}
        self.root_fl.add_widget(w)
        return w

    def _lbl(self, text, fs, color, halign="left"):
        l = Label(text=text, markup=True, bold=True, font_size=fs * self.k, color=color, halign=halign,
                  valign="middle", outline_width=1 if color != INK else 0, outline_color=(0.15, 0.07, 0.02, 1))
        l.bind(size=lambda w, s_: setattr(w, "text_size", s_))
        return l

    # ------------------------------------------------------------ işlemler
    def _opts(self, key):
        if key == "start_item":
            return tuple(i for i, _ in START_ITEMS), START_NAMES
        for k_, label, icon, opts, names, ckey, colors, tab in ROWS:
            if k_ == key and opts is not None:
                return opts, names
            if ckey == key:
                return colors, None
        return (), None

    def step(self, key, d):
        g = self.game
        opts, names = self._opts(key)
        if not opts:
            return
        if names is None:                                  # renk: dizin
            g.look[key] = (g.look[key] + d) % len(opts)
        else:
            i = opts.index(g.look.get(key)) if g.look.get(key) in opts else 0
            for _ in range(len(opts)):                     # kilitli seçenekler atlanır
                i = (i + d) % len(opts)
                if key not in COSMETIC_KEYS or g.cosmetic_unlocked(opts[i]):
                    g.look[key] = opts[i]
                    break
        self.refresh()

    def set_val(self, key, v):
        self.game.look[key] = v
        self.refresh()

    def pick_hair(self, st):
        if self.game.cosmetic_unlocked(st):
            self.set_val("hair", st)

    def _armor(self):
        self.game.look["armor"] = not self.game.look.get("armor", True)
        self.refresh()

    def randomize(self):
        self.game.random_look()
        self.refresh()

    def reset_all(self):
        """Sıfırla: görünüm varsayılana döner (kişilik, başlangıç eşyası ve zırh tercihi korunur)."""
        lk = self.game.look
        keep = {k: lk.get(k) for k in ("trait", "start_item", "armor")}
        lk.clear()
        lk.update(copy.deepcopy(DEFAULT_LOOK))
        lk.update(keep)
        self.refresh()

    def reset_tab(self):
        """Varsayılan: açık sekmenin satırları (Renk Paleti: bütün renkler) ve başlangıç eşyası varsayılana döner."""
        lk = self.game.look
        for key, label, icon, opts, names, ckey, colors, tab in ROWS:
            if tab == self.tab or self.tab == "colors":
                if opts is not None and self.tab != "colors":
                    lk[key] = DEFAULT_LOOK[key]
                if ckey:
                    lk[ckey] = DEFAULT_LOOK[ckey]
        lk["start_item"] = NEW_LOOK_DEFAULTS["start_item"]
        self.refresh()

    def test_voice(self):
        app = self.screen.app
        lk = self.game.look
        for i in range(3):
            Clock.schedule_once(lambda dt, n=i: app.play(voice_clip(lk, n)), i * 0.14)
        self.last_voice = voice_clip(lk, 0)

    def show_tab(self, tid):
        self.tab = tid
        for t_, b in self.tab_btns.items():
            b.set_active(t_ == tid)
        for key, (c, tab) in self.row_bg.items():
            on = tab == tid or (tid == "colors" and any(r[0] == key and r[5] for r in ROWS))
            c.rgba = _tc(0xF5, 0xD0, 0x56, 0.16) if on else (0, 0, 0, 0)

    def cancel(self):
        lk = self.game.look
        lk.clear()
        lk.update(self.saved)
        self.dismiss()

    def save_and_play(self):
        g = self.game
        if isinstance(g, LookProfile):
            g.save()
        elif not getattr(g, "start_item_given", False):
            g.give_start_item()
        self.dismiss()

    def refresh(self):
        g = self.game
        look = g.look
        locked = 0
        for key, label, icon, opts, names, ckey, colors, tab in ROWS:
            if opts is not None:
                v = look.get(key)
                self.vals[key].text = names.get(v, str(v))
                if key in COSMETIC_KEYS:
                    locked += sum(1 for o in opts if not g.cosmetic_unlocked(o))
            else:
                self.vals[ckey].text = "Ton %d / %d" % (look[ckey] % len(colors) + 1, len(colors))
            if ckey and ckey in self.swatch:
                self.swatch[ckey].redraw()
        si = look.get("start_item")
        given = getattr(g, "start_item_given", False)
        self.vals["start_item"].text = START_NAMES.get(si, si)
        self.start_note.text = ("Bu dünyada verildi (dünya başına bir kez)." if given else
                                "Seçilen başlangıç eşyası envanterinize eklenir.")
        self.armor_btn.text = "Zırhı Göster: %s" % ("Açık" if look.get("armor", True) else "Kapalı")
        self.armor_btn.restyle("green" if look.get("armor", True) else "wood")
        self.info.text = ("Kilitli görünüm: %d. Başarımlar ve üretilen kıyafetler (hasır şapka, kâşif ceketi, "
                          "yün atkı) yenilerini açar." % locked) if locked else "Bütün görünümler açık."
        tr = TRAITS.get(look.get("trait"))
        self.trait_lbl.text = "%s: %s" % (tr[0], tr[2]) if tr else ""
        for s_ in self.trait_slots.values():
            s_.redraw()
        for hi in getattr(self, "mini", ()):
            hi.redraw()
        self.preview.redraw()
