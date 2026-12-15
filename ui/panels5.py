"""v0.5.0 arayüzü: Karakter görünümü paneli (canlı önizleme, kilitli/açık seçenekler)."""

from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from game.transport import (HAIR_STYLES, HAIR_NAMES, SHIRT_STYLES, SHIRT_NAMES, HATS, HAT_NAMES, ACCS, ACC_NAMES,
                            SKIN_TONES, HAIR_COLORS, EYE_COLORS, CLOTH_COLORS)
from .hud import flat_button, TEXT_LIGHT
from .panels import BasePanel, title_label

# satır: (anahtar, ad, seçenekler, ad sözlüğü ya da None (renk))
ROWS = (("hair", "Saç", HAIR_STYLES, HAIR_NAMES), ("hair_c", "Saç rengi", HAIR_COLORS, None),
        ("skin", "Ten", SKIN_TONES, None), ("eyes", "Göz", EYE_COLORS, None),
        ("shirt", "Üst", SHIRT_STYLES, SHIRT_NAMES), ("shirt_c", "Üst rengi", CLOTH_COLORS, None),
        ("pants_c", "Alt rengi", CLOTH_COLORS, None), ("hat", "Şapka", HATS, HAT_NAMES),
        ("hat_c", "Şapka rengi", CLOTH_COLORS, None), ("acc", "Aksesuar", ACCS, ACC_NAMES))
COSMETIC_KEYS = ("hair", "shirt", "hat", "acc")


class Preview(Widget):
    """Karakterin dört yönü, renderer ile aynı katmanlarla büyük çizilir."""

    def __init__(self, panel, **kw):
        super().__init__(**kw)
        self.panel = panel
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *a):
        g = self.panel.game
        t = self.panel.screen.sprites.tex
        look = g.look
        self.canvas.clear()
        with self.canvas:
            Color(0.18, 0.26, 0.16, 1)
            Rectangle(pos=self.pos, size=self.size)
        if "pc_body_down_0" not in t:
            return
        s = max(2, int(min(self.width / 4 / 18, self.height / 26)))
        for i, d in enumerate(("down", "right", "up", "left")):
            x0 = self.x + (i + 0.5) * self.width / 4 - 8 * s
            y0 = self.y + (self.height - 24 * s) / 2
            layers = [("pc_body_%s_0" % d, SKIN_TONES[look["skin"] % len(SKIN_TONES)]),
                      ("pc_pants_%s_0" % d, CLOTH_COLORS[look["pants_c"] % len(CLOTH_COLORS)])]
            if look["acc"] == "acc_cape" and d != "up":
                layers.insert(0, ("pc_acc_cape_%s" % d, None))
            layers += [("pc_shirt_%s_%s_0" % (look["shirt"], d), CLOTH_COLORS[look["shirt_c"] % len(CLOTH_COLORS)]),
                       ("pc_eyew_%s" % d, None), ("pc_eye_%s" % d, EYE_COLORS[look["eyes"] % len(EYE_COLORS)]),
                       ("pc_hair_%s_%s" % (look["hair"], d), HAIR_COLORS[look["hair_c"] % len(HAIR_COLORS)])]
            if look["acc"] in ("acc_scarf", "acc_monocle") or (look["acc"] == "acc_cape" and d == "up"):
                layers.append(("pc_%s_%s" % (look["acc"], d), None))
            if look["hat"] != "none":
                layers.append(("pc_hat_%s_%s" % (look["hat"], d),
                               CLOTH_COLORS[look["hat_c"] % len(CLOTH_COLORS)] if look["hat"] in ("cap", "hood")
                               else None))
            with self.canvas:
                for name, c in layers:
                    tex = t.get(name)
                    if tex is None:
                        continue
                    if c:
                        Color(c[0] / 255.0, c[1] / 255.0, c[2] / 255.0, 1)
                    else:
                        Color(1, 1, 1, 1)
                    w = tex.width * s
                    Rectangle(texture=tex, pos=(x0 + (16 * s - w) / 2, y0), size=(w, tex.height * s))


class CharacterPanel(BasePanel):
    def __init__(self, screen, **kw):
        kw.setdefault("size_hint", (0.9, 0.94))
        super().__init__(screen, **kw)
        self.root_box.add_widget(title_label("Karakter"))
        body = BoxLayout(spacing=dp(12))
        left = BoxLayout(orientation="vertical", size_hint_x=0.42, spacing=dp(6))
        self.preview = Preview(self)
        left.add_widget(self.preview)
        self.armor_btn = flat_button("", style="wood", size_hint_y=None, height=dp(44), font_size=sp(14))
        self.armor_btn.bind(on_release=lambda *a: self._armor())
        left.add_widget(self.armor_btn)
        self.info = Label(markup=True, font_size=sp(12), size_hint_y=None, height=dp(46), color=(0.85, 0.8, 0.6, 1),
                          halign="center")
        self.info.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        left.add_widget(self.info)
        body.add_widget(left)
        grid = GridLayout(cols=4, spacing=dp(4), size_hint_x=0.58)
        self.vals = {}
        self.btn_ids = {}
        self.swatch = {}
        for key, name, opts, names in ROWS:
            grid.add_widget(Label(text=name, font_size=sp(14), color=TEXT_LIGHT, size_hint_x=0.3))
            b1 = flat_button("<", style="wood", font_size=sp(16), size_hint_x=0.15)
            b1.bind(on_release=lambda btn, k=key: self.step(k, -1))
            grid.add_widget(b1)
            v = Label(text="", markup=True, font_size=sp(13), color=TEXT_LIGHT, size_hint_x=0.4)
            if names is None:                              # renk satırı: renk örneği
                with v.canvas.before:
                    ci = Color(1, 1, 1, 1)
                    rc = Rectangle()
                v.bind(pos=lambda w, a, rc=rc: self._sw(w, rc), size=lambda w, a, rc=rc: self._sw(w, rc))
                self.swatch[key] = ci
            grid.add_widget(v)
            b2 = flat_button(">", style="wood", font_size=sp(16), size_hint_x=0.15)
            b2.bind(on_release=lambda btn, k=key: self.step(k, 1))
            grid.add_widget(b2)
            self.vals[key] = v
            self.btn_ids[key] = (b1, b2)
        body.add_widget(grid)
        self.root_box.add_widget(body)
        self.root_box.add_widget(self.close_row())
        self.refresh()

    @staticmethod
    def _sw(w, rc):
        rc.pos = (w.x + dp(4), w.y + dp(6))
        rc.size = (w.width - dp(8), w.height - dp(12))

    def _opts(self, key):
        for k, name, opts, names in ROWS:
            if k == key:
                return opts, names
        return (), None

    def step(self, key, d):
        g = self.game
        opts, names = self._opts(key)
        if names is None:                                  # renk: dizin
            g.look[key] = (g.look[key] + d) % len(opts)
        else:
            i = opts.index(g.look[key]) if g.look[key] in opts else 0
            for _ in range(len(opts)):                     # kilitli seçenekler atlanır
                i = (i + d) % len(opts)
                if g.cosmetic_unlocked(opts[i]):
                    g.look[key] = opts[i]
                    break
        self.refresh()

    def _armor(self):
        self.game.look["armor"] = not self.game.look.get("armor", True)
        self.refresh()

    def refresh(self):
        g = self.game
        look = g.look
        locked = 0
        for key, name, opts, names in ROWS:
            if names is None:
                c = opts[look[key] % len(opts)]
                self.swatch[key].rgba = (c[0] / 255.0, c[1] / 255.0, c[2] / 255.0, 1)
                self.vals[key].text = "%d / %d" % (look[key] % len(opts) + 1, len(opts))
                lum = (c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11) / 255.0
                self.vals[key].color = (0, 0, 0, 1) if lum > 0.55 else (1, 1, 1, 1)
            else:
                self.vals[key].text = names.get(look[key], look[key])
                locked += sum(1 for o in opts if not g.cosmetic_unlocked(o))
        self.armor_btn.text = "Zırhı göster: %s" % ("Açık" if look.get("armor", True) else "Kapalı")
        self.info.text = "Kilitli görünüm: %d. Başarımlar ve üretilen kıyafetler (hasır şapka, kâşif ceketi, " \
                         "yün atkı) yenilerini açar." % locked if locked else "Bütün görünümler açık."
        self.preview.redraw()
