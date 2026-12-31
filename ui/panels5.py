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
from kivy.graphics import BorderImage, Color, Ellipse, Line, Rectangle
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.stencilview import StencilView
from kivy.uix.widget import Widget

import game.v1043.look43 as LK43                       # yeni saç ve kıyafet seçenekleri (satırlardan önce)
from game.character import (BEARDS, BEARD_NAMES, EYE_TYPES, EYE_TYPE_NAMES, PANTS_STYLES, PANTS_NAMES, POSES,
                            POSE_NAMES, VOICES, VOICE_NAMES, TRAITS,
                            player_layers, voice_clip)
from game.items import ITEMS
from game.transport import (HAIR_STYLES, HAIR_NAMES, SHIRT_STYLES, SHIRT_NAMES, HATS, HAT_NAMES, ACCS, ACC_NAMES,
                            SKIN_TONES, HAIR_COLORS, EYE_COLORS, CLOTH_COLORS, DEFAULT_LOOK)
from .sprites import ui_path
from .uicolors import tc

CREAM = (0xF6 / 255., 0xEB / 255., 0xD7 / 255., 1)
from .theme import ink
INK = (0x3B / 255., 0x23 / 255., 0x11 / 255., 1)
GOLD = (0xF5 / 255., 0xD0 / 255., 0x56 / 255., 1)
COLS = (SKIN_TONES, HAIR_COLORS, EYE_COLORS, CLOTH_COLORS)

# satır: (anahtar, etiket, ikon, seçenekler, adlar, renk anahtarı, renk listesi, sekme)
# v1.0.0.3.8 (kullanıcının görsel dokümanı, Set B): üç dikey sekme Kafa / Kıyafet / Aksesuar; renkli satırların
# rengi alttaki gömülü Renkler seçicisiyle de değiştirilir.
ROWS = (
    ("hair", "Saç Stili", "person", HAIR_STYLES, HAIR_NAMES, None, None, "head"),
    ("hair_c", "Saç Rengi", "pencil", None, None, "hair_c", HAIR_COLORS, "head"),
    ("hat", "Şapka / Başlık", "helmet", HATS, HAT_NAMES, "hat_c", CLOTH_COLORS, "head"),
    ("beard", "Yüz Kılları / Sakal", "person", BEARDS, BEARD_NAMES, None, None, "head"),
    ("skin", "Ten Rengi", "palette", None, None, "skin", SKIN_TONES, "head"),
    ("eye_t", "Göz Tipi & Rengi", "eye", EYE_TYPES, EYE_TYPE_NAMES, "eyes", EYE_COLORS, "head"),
    ("shirt", "Üst Giyim (Tunik/Yelek)", "needle_sew", SHIRT_STYLES, SHIRT_NAMES, None, None, "cloth"),
    ("shirt_c", "Üst Renk", "palette", None, None, "shirt_c", CLOTH_COLORS, "cloth"),
    ("pants", "Alt Giyim / Pantolon", "needle", PANTS_STYLES, PANTS_NAMES, None, None, "cloth"),
    ("pants_c", "Alt Renk", "pencil", None, None, "pants_c", CLOTH_COLORS, "cloth"),
    ("acc", "Aksesuar", "sparkle", ACCS, ACC_NAMES, None, None, "acc"),
    ("pose", "Duruş / Poz", "person", POSES, POSE_NAMES, None, None, "acc"),
    ("voice", "Ses / Ton", "talk", VOICES, VOICE_NAMES, None, None, "acc"),
)
TABS = (("head", "Kafa", "person"), ("cloth", "Kıyafet", "helmet"), ("acc", "Aksesuar", "sparkle"))
COSMETIC_KEYS = ("hair", "shirt", "hat", "acc")
COLOR_NAMES = {"hair_c": "Saç Rengi", "hat_c": "Şapka Rengi", "skin": "Ten Rengi", "eyes": "Göz Rengi",
               "shirt_c": "Üst Renk", "pants_c": "Alt Renk"}


def _rgba(c, a=1.0):
    return (c[0] / 255.0, c[1] / 255.0, c[2] / 255.0, (c[3] / 255.0 if len(c) > 3 else 1.0) * a)


def _skin(w, name, border=12, disp=None):
    """v1.0.0.3.8: çerçeve/zemin arayüz görselinden (BorderImage); arayüz teması ve 3.6'nın yeni arayüz paketleri
    bu görselleri değiştirince pencere de onlara uyar."""
    from kivy.graphics import BorderImage
    with w.canvas.before:
        Color(1, 1, 1, 1)
        bi = BorderImage(source=ui_path(name), border=(border,) * 4)

    def upd(*a):
        bi.pos, bi.size = w.pos, w.size
        d = disp if disp is not None else min(border, w.height * 0.3)
        bi.display_border = [d] * 4
    w.bind(pos=upd, size=upd)
    upd()
    return w


def _frame(w, fill, border, width=1.4, inset=None):
    """Düz dolgu + çerçeve (boyut değişince güncellenir)."""
    with w.canvas.before:                       # v1.0.0.3.8: renkler arayüz temasına uyar
        fc = Color(*tc(fill))
        r = Rectangle()
        bc = Color(*tc(border))
        ln = Line(width=width)
        if inset:
            Color(*tc(inset))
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
    from .v1043_look import layer
    with canvas:
        for name, c in player_layers(look, d, f, COLS):
            tex = t.get(name)
            if tex is None:
                continue
            tex = layer(name, tex, look, d)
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
    _wf_own_colors = True                            # 1.0.0.4.4: çimen pencere kutusu sanılıp temaya boyanıyordu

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


class Swatches(Widget):
    """Renk şeridi: dokunulan kutu seçilir; seçili kutu altın çerçeveli."""

    def __init__(self, panel, key, colors, **kw):
        super().__init__(**kw)
        self.panel, self.key, self.colors = panel, key, colors
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *a):
        n = len(self.colors)
        look = self.panel.game.look
        cur = None if look.get(self.key + "_rgb") else look[self.key] % n      # özel renk: hazır ton seçili değil
        from .colorpicker import swatch_box
        bw = self.width / n
        s = min(bw * 0.78, self.height * 0.84)            # 1.0.0.4.4: kutular kare ve aralıklı
        self.canvas.clear()
        with self.canvas:
            for i, c in enumerate(self.colors):
                Color(*_rgba(c))
                swatch_box(self.x + (i + 0.5) * bw - s / 2, self.y + (self.height - s) / 2.0, s, s, i == cur)

    def on_touch_down(self, t):
        if self.collide_point(*t.pos):
            i = int((t.x - self.x) / max(1, self.width) * len(self.colors))
            self.panel.set_target(self.key)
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


class PickButton(ButtonBehavior, Widget):
    """1.0.0.4.2: Kişilik / Başlangıç Eşyası düğmesi (parşömen kart; altında seçili olan)."""

    def __init__(self, panel, kind, **kw):
        super().__init__(**kw)
        self.panel, self.kind = panel, kind
        self.img = Image(allow_stretch=True)
        self.head = Label(text="Kişilik" if kind == "trait" else "Başlangıç Eşyası", bold=True, halign="left",
                          valign="bottom", color=ink(INK))
        self.sub = Label(text="", halign="left", valign="top", color=ink((0.42, 0.26, 0.13, 1)), shorten=True)
        for w in (self.img, self.head, self.sub):
            self.add_widget(w)
        self.bind(pos=self.redraw, size=self.redraw, on_release=lambda *a: panel.open_pick(kind))

    def redraw(self, *a):
        from .v1042_character import pick_texture, pick_name
        v = self.panel.game.look.get(self.kind)
        self.canvas.before.clear()
        with self.canvas.before:
            Color(1, 1, 1, 1)
            BorderImage(source=ui_path("ui_parch_inset"), border=(6, 6, 6, 6), pos=self.pos, size=self.size,
                        display_border=[6 * self.panel.k] * 4)
        h, m = self.height, self.height * 0.17
        tex = pick_texture(self.panel.screen.sprites, self.kind, v)
        self.img.texture = tex
        self.img.pos, self.img.size = (self.x + m, self.y + m), (h - 2 * m, h - 2 * m)
        x = self.x + h * 0.98
        self.head.size = self.sub.size = ((self.x + self.width) - x - m * 0.5, h * 0.42)
        self.head.pos, self.sub.pos = (x, self.y + h * 0.48), (x, self.y + h * 0.08)
        self.head.text_size, self.sub.text_size = self.head.size, self.sub.size
        self.head.font_size, self.sub.font_size = h * 0.26, h * 0.215
        self.sub.text = "Seçili: %s" % pick_name(self.kind, v)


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
            Color(1, 1, 1, 1)
            BorderImage(source=ui_path("ui_btn_wood_down" if self.active else "ui_btn_wood"), border=(12, 12, 12, 12),
                        pos=self.pos, size=self.size, display_border=[min(12, self.height * 0.2)] * 4)
            if self.active:
                Color(*GOLD)
                Line(rectangle=(self.x + 1, self.y + 1, self.width - 2, self.height - 2), width=1.8)
        ih = self.height * 0.46
        self.img.size = (ih, ih)
        self.img.pos = ((self.x + self.width / 2.0) - ih / 2, self.y + self.height * 0.44)
        self.lbl.pos, self.lbl.size = (self.x, self.y + self.height * 0.04), (self.width, self.height * 0.38)
        self.lbl.text_size = self.lbl.size
        self.lbl.font_size = min(self.height * 0.25, self.width * 1.42 / max(6, len(self.lbl.text)))     # yazı sekmeye sığar


class LookProfile:
    """v1.0.0.3.4: karakter yalnızca giriş ekranında özelleştirilir. Görünüm oyuncu profilinde (ayarlar) tutulur ve
    her dünyaya oyuna girerken uygulanır. CharacterPanel, dünya yerine bu profille çalışır."""

    def __init__(self, app):
        from game.transport import DEFAULT_LOOK
        self.app = app
        look = dict(DEFAULT_LOOK)
        look.update({k: v for k, v in (app.settings.get("look") or {}).items() if k in DEFAULT_LOOK})
        from game.v1042.persona import fix_look
        fix_look(look)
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


class RowBg(ButtonBehavior, Widget):
    """Renkli satırın zemini: dokununca satırın rengi alttaki Renkler seçicisine bağlanır (seçili: altın vurgu)."""

    def __init__(self, panel, ckey, **kw):
        super().__init__(**kw)
        self.panel, self.ckey = panel, ckey
        with self.canvas.before:
            self.bgc = Color(0, 0, 0, 0)
            self.bgr = Rectangle()
            Color(*tc((0x4A / 255., 0x25 / 255., 0x11 / 255., 0.35)))
            self.bgl = Line(width=1)
        self.bind(pos=self._u, size=self._u)
        if ckey:
            self.bind(on_release=lambda *a: panel.set_target(ckey))

    def _u(self, *a):
        self.bgr.pos, self.bgr.size = self.pos, self.size
        self.bgl.points = (self.x, self.y, self.x + self.width, self.y)


class CharacterPanel(ModalView):
    """v1.0.0.3.8 Karakter ekranı (kullanıcının görsel dokümanı, Set B): sol üstte Kapat, ortada başlık, sağ üstte
    Kaydet ve Oyna; solda Önizleme / Kilitli görünüm / Kişilik; sağda dikey Kafa / Kıyafet / Aksesuar sekmeleri,
    sekmenin özellik satırları, gömülü Renkler seçicisi ve Başlangıç Eşyası şeridi."""
    REF = (30, 14, 1220, 692)
    ROW_H = 34
    ROW_Y = 114

    def __init__(self, screen, **kw):
        from kivy.core.window import Window as _W
        from kivy.graphics import BorderImage
        from .theme import IconButton, TITLE_FONT
        from .theme import ui_k
        from .colorpicker import RenkSecici
        k = min(_W.width / 1280.0, _W.height / 720.0) * ui_k()
        self.k = k
        super().__init__(size_hint=(None, None), size=(1220 * k, 692 * k), auto_dismiss=False, background="",
                         background_color=(0, 0, 0, 0), overlay_color=(0, 0, 0, 0.5), **kw)
        self.screen = screen
        self.game = screen.game
        self.done44 = False
        self.saved = copy.deepcopy(self.game.look)          # Kapat: değişiklikler geri alınır
        root = FloatLayout()
        with root.canvas.before:
            Color(1, 1, 1, 1)
            fr = BorderImage(source=ui_path("ui_panel_wood"), border=(24, 24, 24, 24), display_border=[24 * k] * 4)
        root.bind(pos=lambda w, v: setattr(fr, "pos", w.pos), size=lambda w, v: setattr(fr, "size", w.size))
        self.add_widget(root)
        self.root_fl = root
        IB = IconButton
        # ---------------------------------------------------- üst: Kapat · Karakter · Kaydet ve Oyna
        self.btn_close = self.place(IB("exit", "Kapat", kind="red"), 64, 44, 176, 52)
        self.btn_close.bind(on_release=lambda *a: self.cancel())
        orn = self.place(Widget(), 380, 44, 520, 56)
        with orn.canvas:
            Color(*tc((0xC8 / 255., 0x96 / 255., 0x50 / 255., 1)))
            ln1, ln2 = Line(width=1.4), Line(width=1.4)
            Color(*tc((0xE0 / 255., 0x70 / 255., 0x30 / 255., 1)))
            dm1, dm2 = Line(width=2), Line(width=2)

        def upd_orn(w, *a):
            cy = w.y + w.height / 2.0
            ln1.points = (w.x, cy, w.x + w.width * 0.2, cy)
            ln2.points = (w.x + w.width * 0.8, cy, w.x + w.width, cy)
            for dm, cx in ((dm1, w.x + w.width * 0.23), (dm2, w.x + w.width * 0.77)):
                r = 7 * k
                dm.points = (cx - r, cy, cx, cy + r, cx + r, cy, cx, cy - r, cx - r, cy)
        orn.bind(pos=upd_orn, size=upd_orn)
        upd_orn(orn)
        self.place(Label(text="Karakter", font_name=TITLE_FONT, font_size=40 * k, color=CREAM, outline_width=2,
                         outline_color=(0.2, 0.1, 0.04, 1)), 510, 44, 260, 56)
        self.btn_save = self.place(IB("play", "Kaydet ve Oyna", kind="green"), 952, 44, 258, 52)
        self.btn_save.bind(on_release=lambda *a: self.save_and_play())
        # ---------------------------------------------------- sol: önizleme
        self.frame44 = self.place(Widget(), 64, 112, 462, 332)
        _skin(self.frame44, "ui_pause_inset", 12)
        self.preview = self.place(Preview(self), 72, 126, 446, 262)
        _skin(self.place(Label(text="Önizleme", bold=True, font_size=18 * k, color=CREAM), 232, 100, 126, 32),
              "ui_plate", 12)
        # 1.0.0.4.3: Kadın / Erkek, önizlemenin iki üst köşesinde
        self.gender_btns = {}
        for gid, x in (("female", 80), ("male", 412)):
            gb = self.place(IB("", LK43.GENDER_NAMES[gid], kind="wood"), x, 132, 98, 36)
            gb.bind(on_release=lambda w, g_=gid: self.set_gender(g_))
            self.gender_btns[gid] = gb
        self.armor_btn = self.place(IB("check", "", kind="green"), 74, 396, 188, 40)
        self.armor_btn.bind(on_release=lambda *a: self._armor())
        b = self.place(IB("cube", "Rastgele", kind="wood"), 270, 396, 124, 40)
        b.bind(on_release=lambda *a: self.randomize())
        self.btn_random = b
        b = self.place(IB("reload", "Sıfırla", kind="wood"), 402, 396, 114, 40)
        b.bind(on_release=lambda *a: self.reset_all())
        self.btn_reset = b
        # kilitli görünüm parşömeni
        _skin(self.place(Widget(), 64, 454, 462, 118), "ui_enter_desc", 12)
        self.place(Image(source=ui_path("ui_ic_lock"), allow_stretch=True), 80, 494, 30, 34)
        self.info = self.place(self._lbl("", 16, CREAM), 120, 462, 396, 102)
        # 1.0.0.4.2 (kullanıcı onaylı örnek): Kişilik ve Başlangıç Eşyası düğmeleri, seçim penceresi açar
        self.btn_trait = self.place(PickButton(self, "trait"), 66, 588, 224, 66)
        self.btn_start = self.place(PickButton(self, "start_item"), 296, 588, 224, 66)
        self.trait_lbl = self.place(self._lbl("", 13, GOLD), 66, 656, 460, 24)
        # ---------------------------------------------------- sağ: dikey sekmeler + satırlar
        self.tab_btns = {}
        for i, (tid, nm, ic) in enumerate(TABS):
            tb = self.place(TabTile(nm, ic), 538, 112 + i * 70, 98, 64)
            tb.bind(on_release=lambda w, t_=tid: self.show_tab(t_))
            self.tab_btns[tid] = tb
        _skin(self.place(Widget(), 642, 112, 576, 6 * self.ROW_H + 8), "ui_pause_inset", 12)
        self.rows = {}                                      # sekme -> [widget]
        self.vals = {}
        self.btn_ids = {}
        self.swatch = {}
        self.row_bg = {}                                    # renk anahtarı -> RowBg
        y_by_tab = {}
        for key, label, icon, opts, names, ckey, colors, tab in ROWS:
            y = y_by_tab.get(tab, self.ROW_Y + 4)
            y_by_tab[tab] = y + self.ROW_H
            h = self.ROW_H - 4
            ws = self.rows.setdefault(tab, [])
            bg = self._mk(RowBg(self, ckey), 646, y - 2, 568, h + 4)
            ws.append(bg)
            if ckey:
                self.row_bg[ckey] = bg
            ws.append(self._mk(Image(source=ui_path("ui_ic_" + icon), allow_stretch=True), 652, y + 4, 22, 22))
            ws.append(self._fit1(self._mk(self._lbl(label, 15.5, CREAM), 680, y, 150, h), 15.5))
            vkey = key if opts is not None else ckey
            b1 = self._mk(IB("", "<", kind="wood"), 834, y + 2, 24, h - 4)
            vb = self._mk(ValueBox(self, vkey, text="", bold=True, font_size=14.5 * k, color=ink(INK),
                                   halign="center", valign="middle", shorten=True), 860, y + 2, 122, h - 4)
            self._fit1(vb, 14.5)
            vb.bind(size=lambda w, s_: setattr(w, "text_size", s_))
            _skin(vb, "ui_parch_inset", 6)
            b2 = self._mk(IB("", ">", kind="wood"), 984, y + 2, 24, h - 4)
            b1.bind(on_release=lambda w, kk=vkey, ck=ckey: self.step(kk, -1, ck))
            b2.bind(on_release=lambda w, kk=vkey, ck=ckey: self.step(kk, 1, ck))
            ws += [b1, vb, b2]
            self.vals[vkey] = vb
            self.btn_ids[vkey] = (b1, b2)
            if ckey:
                sw_w = 200 if key != "eye_t" else 172
                self.swatch[ckey] = self._mk(Swatches(self, ckey, colors), 1012, y, sw_w, h)
                ws.append(self.swatch[ckey])
                if key == "eye_t":
                    ws.append(self._mk(Image(source=ui_path("ui_ic_eye"), allow_stretch=True), 1186, y + 4, 24, 22))
        # ---------------------------------------------------- gömülü Renkler seçicisi
        self.target_lbl = self.place(self._lbl("", 14, GOLD), 548, 328, 420, 22)
        self.picker = self.place(RenkSecici(color=(1, 1, 1, 1), on_change=self._picked, layout="wide",
                                            app=getattr(screen, "app", None)), 548, 351, 666, 256)
        # ---------------------------------------------------- alt: başlangıç eşyası
        line = self.place(Widget(), 546, 612, 664, 2)
        with line.canvas:
            Color(*tc((0x4A / 255., 0x25 / 255., 0x11 / 255., 1)))
            lr = Rectangle()
        line.bind(pos=lambda w, v: setattr(lr, "pos", w.pos), size=lambda w, v: setattr(lr, "size", w.size))
        lr.pos, lr.size = line.pos, line.size
        # 1.0.0.4.2: eski Başlangıç Eşyası satırının yerinde Kullanıcı Adı (en fazla 16 harf)
        self.place(self._lbl("Kullanıcı Adı", 16, CREAM), 556, 617, 130, 32)
        self.name_box = self.place(Label(text="", bold=True, font_size=15 * k, color=ink(INK), halign="left",
                                         valign="middle", shorten=True), 692, 618, 306, 30)
        self.name_box.bind(size=lambda w, s_: setattr(w, "text_size", (max(1, w.width - 20 * k), w.height)))
        _skin(self.name_box, "ui_parch_inset", 6)
        self.btn_name = self.place(IB("edit", "Değiştir", kind="green"), 1008, 618, 114, 30)
        self.btn_name.bind(on_release=lambda *a: self.ask_name())
        self.place(self._lbl("en fazla 16 harf", 12, GOLD), 1130, 618, 90, 30)
        self.btn_default = self.place(IB("back", "Varsayılan", kind="wood"), 548, 650, 116, 30)
        self.btn_default.bind(on_release=lambda *a: self.reset_tab())
        self.btn_voice = self.place(IB("sound", "Ses Test Et", kind="wood"), 672, 650, 134, 30)
        self.btn_voice.bind(on_release=lambda *a: self.test_voice())
        self.tab = None
        self.target = None
        self.rows_host = self.root_fl
        from .v1044_zoom import zk
        z = self._z44 = zk()
        if z != 1.0:
            self._zoom44(max(0.9, z))                      # satırlar zaten alçak: %90 altında dokunulamıyor
        self.show_tab("head")
        self.refresh()

    def _zoom44(self, z):
        """Pencere içi boyutu: önizlemenin altı, görünüm satırları ve ad satırı büyür, kendi bölmesinde kayar."""
        from . import v1044_zoom as Z
        root, k, ref = self.root_fl, self.k, self.REF
        self.name_box.halign = "center"
        self.picker.grow44 = True
        self.frame44.height = 282 * k                       # çerçeve yalnız önizlemeyi sarar, düğmeler altındaki bölmede
        Z.fl_pane(root, k, ref, z, (62, 395, 470, 293))
        ax, ay, aw, ah = 536, 108, 688, 582                 # sağ sütunun tamamı tek bölmede: sekmeler, satırlar, renkler, ad
        pn = Z.fl_pane(root, k, ref, z, (ax, ay, aw, ah), own=(self.picker,))
        H = pn.inner.height / k
        for ws in self.rows.values():
            for w in ws:
                x = w.pos_hint["x"] * ref[2] + ref[0]
                y = (1 - w.pos_hint["top"]) * ref[3] + ref[1]
                w.height *= z
                w.pos_hint = {"x": (x - ax) / float(aw), "top": 1 - (y - ay) * z / float(H)}
                if hasattr(w, "font_scale"):
                    w.font_scale = z
                elif isinstance(w, Label):
                    w.z44 = z
                    w.text = w.text + " "
        self.rows_host, self.rows_pane = pn.inner, pn

    # ------------------------------------------------------------ yerleşim
    def _mk(self, w, x, y, ww, hh):
        """Sekme satırı parçası: konumlanır ama sekme açılınca eklenir."""
        k = self.k
        w.size_hint = (None, None)
        w.size = (ww * k, hh * k)
        w.pos_hint = {"x": (x - self.REF[0]) / float(self.REF[2]), "top": 1 - (y - self.REF[1]) / float(self.REF[3])}
        return w

    def place(self, w, x, y, ww, hh):
        self._mk(w, x, y, ww, hh)
        self.root_fl.add_widget(w)
        return w

    def _fit1(self, l, fs):
        """Tek satırlık yazı kutusuna sığmıyorsa küçülür (satıra kaymaz, yandaki düğmeye taşmaz)."""
        def fit(*a):
            from kivy.core.text import Label as CL
            fs_ = fs * getattr(l, "z44", 1.0)
            c = CL(text=l.text, font_size=fs_ * self.k, bold=True, font_name=l.font_name)
            c.refresh()
            l.font_size = fs_ * self.k * min(1.0, max(0.5, (l.width - 6 * self.k) / max(1.0, c.texture.width)))
        l.bind(text=fit, size=fit)
        fit()
        return l

    def _lbl(self, text, fs, color, halign="left"):
        l = Label(text=text, markup=True, bold=True, font_size=fs * self.k, color=color, halign=halign,
                  valign="middle", outline_width=1 if tuple(color) != tuple(ink(INK)) else 0,
                  outline_color=(0.15, 0.07, 0.02, 1))
        l.bind(size=lambda w, s_: setattr(w, "text_size", s_))
        return l

    # ------------------------------------------------------------ renk seçici bağlantısı
    def color_of(self, ckey):
        from game.character import look_color
        for k_, label, icon, opts, names, ck, colors, tab in ROWS:
            if ck == ckey:
                c = look_color(self.game.look, ckey, colors)
                return tuple(v / 255.0 for v in c[:3]) + ((c[3] / 255.0) if len(c) > 3 else 1.0,)
        return (1, 1, 1, 1)

    def set_target(self, ckey):
        """Renkler seçicisi bu rengi düzenler (satır vurgulanır)."""
        if ckey is None:
            return
        self.target = ckey
        for ck, bg in self.row_bg.items():
            bg.bgc.rgba = (0xF5 / 255., 0xD0 / 255., 0x56 / 255., 0.2) if ck == ckey else (0, 0, 0, 0)
        self.target_lbl.text = "Renkler: %s" % COLOR_NAMES.get(ckey, ckey)
        self.picker.set_color(self.color_of(ckey))

    def _picked(self, rgba):
        if not self.target:
            return
        from .colorpicker import to_hex
        self.game.look[self.target + "_rgb"] = to_hex(rgba[:3]) + "%02X" % int(round(rgba[3] * 255))
        self.refresh(picker=False)

    # ------------------------------------------------------------ işlemler
    def _opts(self, key):
        for k_, label, icon, opts, names, ckey, colors, tab in ROWS:
            if k_ == key and opts is not None:
                return LK43.ordered(key, opts, self.game.look), names
            if ckey == key:
                return colors, None
        return (), None

    def step(self, key, d, ckey=None):
        g = self.game
        opts, names = self._opts(key)
        if not opts:
            return
        if names is None:                                  # renk: dizin (hazır ton; özel renk bırakılır)
            if g.look.get(key + "_rgb"):
                g.look[key + "_rgb"] = ""
            else:
                g.look[key] = (g.look[key] + d) % len(opts)
            self.set_target(key)
        else:
            i = opts.index(g.look.get(key)) if g.look.get(key) in opts else 0
            for _ in range(len(opts)):                     # kilitli seçenekler atlanır
                i = (i + d) % len(opts)
                if key not in COSMETIC_KEYS or g.cosmetic_unlocked(opts[i]):
                    g.look[key] = opts[i]
                    break
            if ckey:
                self.set_target(ckey)
        self.refresh()

    def set_val(self, key, v):
        self.game.look[key] = v
        if key + "_rgb" in self.game.look:                 # hazır ton seçildi: özel renk kalkar
            self.game.look[key + "_rgb"] = ""
        self.refresh()

    def set_gender(self, gid):
        self.game.look["gender"] = gid
        self.refresh()

    def _armor(self):
        self.game.look["armor"] = not self.game.look.get("armor", True)
        self.refresh()

    def randomize(self):
        self.game.random_look()
        self.refresh()

    def reset_all(self):
        """Sıfırla: görünüm varsayılana döner (kişilik, başlangıç eşyası ve zırh tercihi korunur)."""
        lk = self.game.look
        keep = {k: lk.get(k) for k in ("trait", "start_item", "armor", "gender")}
        lk.clear()
        lk.update(copy.deepcopy(DEFAULT_LOOK))
        lk.update(keep)
        self.refresh()

    def reset_tab(self):
        """Varsayılan: açık sekmenin satırları (özel renkler dahil) varsayılana döner."""
        lk = self.game.look
        for key, label, icon, opts, names, ckey, colors, tab in ROWS:
            if tab == self.tab:
                if opts is not None:
                    lk[key] = DEFAULT_LOOK[key]
                if ckey:
                    lk[ckey] = DEFAULT_LOOK[ckey]
                    lk[ckey + "_rgb"] = ""
        self.refresh()

    def test_voice(self):
        app = self.screen.app
        lk = self.game.look
        for i in range(3):
            Clock.schedule_once(lambda dt, n=i: app.play(voice_clip(lk, n)), i * 0.14)
        self.last_voice = voice_clip(lk, 0)

    def show_tab(self, tid):
        if tid == self.tab:
            return
        for t_, ws in self.rows.items():
            for w in ws:
                if t_ == tid and w.parent is None:
                    self.rows_host.add_widget(w)
                elif t_ != tid and w.parent is not None:
                    self.rows_host.remove_widget(w)
        self.tab = tid
        for t_, b in self.tab_btns.items():
            b.set_active(t_ == tid)
        first = next((r[5] for r in ROWS if r[7] == tid and r[5]), None)
        if first is not None and (self.target is None or
                                  not any(r[5] == self.target and r[7] == tid for r in ROWS)):
            self.set_target(first)
        elif first is None:
            self.target_lbl.text = "Renkler: bu sekmede renk yok (Kafa ya da Kıyafet sekmesini seç)"

    def cancel(self):
        lk = self.game.look
        lk.clear()
        lk.update(self.saved)
        self.dismiss()

    # ------------------------------------------------------------ 1.0.0.4.2 seçimler ve ad
    def open_pick(self, kind):
        from .v1042_character import PickPanel
        self.pick = PickPanel(self, kind)
        self.pick.open()

    def ask_name(self):
        from .v1040_nameask import NameAsk
        self.name_ask = NameAsk("Kullanıcı Adı", self.user_name(), self.set_name, limit=16)
        self.name_ask.open()

    def _mp(self):
        app = self.screen.app
        if app is None or not hasattr(app, "user_data_dir"):
            return None
        from .v1042_character import mp_store
        return mp_store(app)

    def user_name(self):
        st = self._mp()
        return st.data["name"] if st is not None else ""

    def set_name(self, text):
        from game.net.protocol import clean_name
        name = clean_name(text, "")[:16].strip()
        st = self._mp()
        if name and st is not None:
            st.data["name"] = name
            st.save()
        self.refresh(picker=False)

    def save_and_play(self):
        g = self.game
        self.done44 = True
        if isinstance(g, LookProfile):
            g.save()
        elif not getattr(g, "start_item_given", False):
            g.give_start_item()
        self.dismiss()

    def refresh(self, picker=True):
        g = self.game
        look = g.look
        locked = 0
        for key, label, icon, opts, names, ckey, colors, tab in ROWS:
            if opts is not None:
                v = look.get(key)
                self.vals[key].text = names.get(v, str(v))
                if key in COSMETIC_KEYS:
                    locked += sum(1 for o in opts if not g.cosmetic_unlocked(o))
            elif look.get(ckey + "_rgb"):
                self.vals[ckey].text = "Özel %s" % look[ckey + "_rgb"][:7]
            else:
                self.vals[ckey].text = "Ton %d / %d" % (look[ckey] % len(colors) + 1, len(colors))
            if ckey and ckey in self.swatch:
                self.swatch[ckey].redraw()
        for gid, gb in self.gender_btns.items():
            gb.restyle("green" if look.get("gender", "male") == gid else "wood")
        self.armor_btn.text = "Zırhı Göster: %s" % ("Açık" if look.get("armor", True) else "Kapalı")
        self.armor_btn.restyle("green" if look.get("armor", True) else "wood")
        self.info.text = ("Kilitli görünüm: %d. Başarımlar ve üretilen kıyafetler (hasır şapka, kâşif ceketi, "
                          "yün atkı) yenilerini açar." % locked) if locked else "Bütün görünümler açık."
        tr = TRAITS.get(look.get("trait"))                 # 1.0.0.4.4 (kullanıcı): ikisi de isteğe bağlı
        self.trait_lbl.text = "%s: %s" % (tr[0], tr[2]) if tr else "Kişilik seçmedin: bonus yok, yine de oynayabilirsin."
        self.btn_trait.redraw()
        self.btn_start.redraw()
        self.name_box.text = self.user_name() or "Oyuncu"
        self.preview.redraw()
        if picker and self.target:
            self.picker.set_color(self.color_of(self.target))
