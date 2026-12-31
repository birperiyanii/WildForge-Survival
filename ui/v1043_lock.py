"""1.0.0.4.3 Kilit Sandığı şifre penceresi (onaylı görünüş: v1.0.0.4.6-ornek/sandiklar/kilit-sandigi.png)."""

from kivy.uix.label import Label

from .hud import SlotView
from .panels import GOLD_TXT
from .v1043_inv import DesignPanel, SOFT


class Digit(SlotView):
    """Şifre hanesi: eşya kutusu görünümünde rakam."""

    def show(self, t, on):
        self.set(None, on)
        self.count_lbl.text = ""
        self.lb.text = t


class CodePanel(DesignPanel):
    DW, DH = 620.0, 330.0
    FRAC = (0.62, 0.62)

    def zoom44(self, z):
        from . import v1044_zoom as Z
        f = min(z, 1.18)                                   # tuş takımı kaydırmadan sığsın
        y1, y2, y3 = 58, 66 + 68 * f, 74 + 126 * f
        for w, r, fs in list(self.items):
            x, y, ww, hh = r
            if y == 68:
                c = 310 + (x + 34 - 310) * f
                Z.move(self, w, (c - 34 * f, y1, 68 * f, 68 * f), fs and fs * f)
            elif y == 156:
                Z.move(self, w, (x, y2, ww, hh * f), fs * f)
            elif y == 236:
                Z.move(self, w, (310 + (x - 310) * f, y3, ww * f, hh * f), fs * f)

    def __init__(self, screen, oid, mode, **kw):
        super().__init__(screen, **kw)
        self.oid, self.mode, self.code = oid, mode, ""
        self.put(Label(text="Kilit Sandığı: yeni şifre" if mode == "set" else "Kilit Sandığı: şifre", bold=True, color=GOLD_TXT,
                       halign="center", valign="middle"), (70, 14, 480, 40), 25)
        self.close_at(self.DW - 58, 12)
        self.cells = []
        for i in range(4):
            x = 160 + i * 78
            c = self.put(Digit(screen.sprites, index=i), (x, 68, 68, 68))
            c.lb = self.put(Label(text="", bold=True, halign="center", valign="middle"), (x, 68, 68, 68), 36)
            self.cells.append(c)
        for i, d in enumerate("1234567890"):
            self.btn(d, (18 + i * 59, 156, 53, 58), lambda d=d: self._digit(d), "wood", 25)
        self.btn("Sil", (150, 236, 150, 54), self._del, "red", 22)
        self.ok = self.btn("Kaydet" if mode == "set" else "Aç", (320, 236, 150, 54), self._ok, "green", 22)
        self.hint = self.put(Label(text="Şifresiz bırakırsan sandığı yalnız sen açarsın." if mode == "set" else "", color=SOFT,
                                   halign="center", valign="middle"), (20, 294, 580, 26), 15)
        self.start()

    def refresh(self):
        for i, c in enumerate(self.cells):
            c.show(self.code[i] if i < len(self.code) else "•", i == len(self.code))

    def _digit(self, d):
        if len(self.code) < 4:
            self.code += d
            self.screen.app.play("click")
            self.refresh()

    def _del(self):
        self.code = self.code[:-1]
        self.refresh()

    def _ok(self):
        if len(self.code) < 4:
            self.hint.text = "4 rakam gir."
            return
        g = self.game
        r = g.do43("lock_set" if self.mode == "set" else "lock_try", self.oid, self.code)
        if g.is_client or r:
            self.dismiss()
        else:
            self.code = ""
            self.hint.text = g.messages[-1][0] if g.messages else "Şifre yanlış."
            self.refresh()
