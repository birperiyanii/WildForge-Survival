"""1.0.0.4.4 çıkış düğmesi (kullanıcı, 30 Aralık 2026: "Köşeli arayüzlerde çıkış butonları çok kötü duruyor").

STYLE: 1 köşeye oturan (pencerenin köşe biçimini izler), 2 başlık sırasına hizalı kare, 3 kutusuz çarpı.
Dokunma alanı her biçimde en az TOUCH dp; çizim bundan küçük olabilir."""
from kivy.clock import Clock
from kivy.graphics import Color, InstructionGroup, Line
from kivy.graphics.vertex_instructions import RoundedRectangle
from kivy.graphics.texture import Texture
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.widget import Widget

import os
STYLE = int(os.environ.get("WF_CLOSE", "2"))          # kullanıcının seçimi (30 Aralık 2026): "Pencere renginde"
TOUCH = 48
_X = ("XX.....XX", "XXX...XXX", ".XXX.XXX.", "..XXXXX..", "...XXX...", "..XXXXX..", ".XXX.XXX.", "XXX...XXX", "XX.....XX")
_TEX = {}


def x_tex():
    """Piksel çarpı: 11x11, beyaz; koyu kenarı ile."""
    if "x" not in _TEX:
        n = 11
        on = {(x + 1, y + 1) for y, r in enumerate(_X) for x, c in enumerate(r) if c == "X"}
        b = bytearray()
        for y in range(n):
            for x in range(n):
                if (x, y) in on:
                    b += bytes((255, 255, 255, 255))
                elif any((x + i, y + j) in on for i in (-1, 0, 1) for j in (-1, 0, 1)):
                    b += bytes((30, 18, 22, 230))
                else:
                    b += bytes(4)
        t = Texture.create(size=(n, n), colorfmt="rgba")
        t.mag_filter = t.min_filter = "nearest"
        t.blit_buffer(bytes(b), colorfmt="rgba", bufferfmt="ubyte")
        _TEX["x"] = t
    return _TEX["x"]


class CloseButton(ButtonBehavior, Widget):
    """Bütün pencerelerin çıkış düğmesi. Düzende yerini tutar, çizimi pencerenin köşesine ya da başlık sırasına oturur."""

    def __init__(self, on_close, size=46, **kw):
        super().__init__(size_hint=(None, None), size=(dp(size), dp(size)), **kw)
        self.box = (0, 0, 0, 0)
        self._g = InstructionGroup()
        self.canvas.add(self._g)
        self._win = None
        self._t = Clock.create_trigger(self._draw, -1)      # aynı karede: pencere ilk karede çarpısız görünmesin
        self.bind(pos=self._t, size=self._t, state=self._t, parent=self._hook)
        self.bind(on_release=lambda *a: on_close())

    def _hook(self, *a):
        self._t()
        Clock.schedule_once(self._draw, .05)
        Clock.schedule_once(self._draw, .35)

    def window(self):
        from kivy.uix.modalview import ModalView
        w = self.parent
        while w is not None and w is not getattr(w, "parent", None):
            if isinstance(w, ModalView):
                return w
            w = w.parent
        return None

    def _row(self, m):
        """Pencerenin üst sırasındaki düğmelerin ortası ve boyu (yoksa kendi yeri)."""
        from ui.theme import IconButton
        best = []
        for w in m.walk(restrict=True):
            if isinstance(w, IconButton) and w is not self and w.height < dp(60) and abs((w.y + w.height / 2.0) - (self.y + self.height / 2.0)) < dp(14) and w.get_root_window():
                best.append(((w.y + w.height / 2.0), min(w.height, dp(40))))
        if best:
            best.sort()
            return best[len(best) // 2]
        return (self.y + self.height / 2.0), min(self.height, dp(40))

    def _place(self):
        """(x, y, w, h, pencerenin köşe yarıçapı)"""
        from ui.v1043_glass import STATE, radius_of
        m = self.window()
        if m is not None and m is not self._win:
            self._win = m
            m.bind(pos=self._t, size=self._t)
        if m is None or STYLE != 1 and STYLE != 2:
            return self.x, self.y, self.width, self.height, 0
        if STYLE == 1:
            s = min(dp(38), max(dp(28), m.top - self.y))       # başlık sırasının içinde kalır, içeriğe taşmaz
            f = dp(2.2) if STATE["on"] else dp(3.4)          # görselin gölge payı
            r = max(0, radius_of("ui_panel_wood", m.width, m.height) - f) if STATE["on"] else 0
            w = s * (1.25 if STATE["on"] else 1.12)
            return m.right - f - w, m.top - f - s, w, s, r
        cy, h = self._row(m)
        h = max(h, dp(28))
        return m.right - dp(12) - h, cy - h / 2., h, h, 0

    def _draw(self, *a):
        from ui.v1043_glass import STATE
        x, y, w, h, r = self.box = self._place()
        g, down, gl = self._g, self.state == "down", STATE["on"]
        g.clear()
        if STYLE == 1:
            rad = [(3, 3), (r, r), (3, 3), (dp(14), dp(14))] if gl else [(0, 0)] * 4
            if not gl:
                g.add(Color(.16, .07, .08, 1))
                g.add(RoundedRectangle(pos=(x - dp(2), y - dp(2)), size=(w + dp(3), h + dp(3)), radius=rad))
            g.add(Color(.62, .16, .15, 1) if down else Color(.80, .24, .22, .82 if gl else 1))
            g.add(RoundedRectangle(pos=(x, y), size=(w, h), radius=rad, segments=16))
            if not gl:
                g.add(Color(.93, .42, .37, 1))
                g.add(RoundedRectangle(pos=(x, y + h - dp(3)), size=(w, dp(3)), radius=rad))
                g.add(Color(.60, .15, .15, 1))
                g.add(RoundedRectangle(pos=(x, y), size=(w, dp(3)), radius=rad))
            else:
                g.add(Color(1, 1, 1, .5))
                g.add(Line(rounded_rectangle=(x, y, w, h, 3, r, 3, dp(16), 16), width=1.05))
        elif STYLE == 2:
            from kivy.graphics import BorderImage
            from ui.sprites import ui_path
            g.add(Color(1, 1, 1, 1))
            g.add(BorderImage(source=ui_path("ui_btn_wood_down" if down else "ui_btn_wood"), pos=(x, y), size=(w, h), border=(12, 12, 12, 12),
                              display_border=[dp(9)] * 4))
        cx, cy = x + w / 2., y + h / 2.
        k = {1: h * .60, 2: h * .62, 3: min(dp(30), h * .8)}[STYLE]
        col = (1, 1, 1, 1) if STYLE == 1 else (1, .42, .38, 1) if STYLE == 2 else (1, .93, .84, 1) if not down else (1, .5, .45, 1)
        if gl:
            q = k * .34
            for c, lw in (((.1, .05, .06, .55), dp(3.1)), (col, dp(1.9))):
                g.add(Color(*c))
                g.add(Line(points=[cx - q, cy - q, cx + q, cy + q], width=lw, cap="round"))
                g.add(Line(points=[cx - q, cy + q, cx + q, cy - q], width=lw, cap="round"))
        else:
            from kivy.graphics.vertex_instructions import Rectangle
            p = max(2, round(k / 11.))
            g.add(Color(*col))
            g.add(Rectangle(texture=x_tex(), pos=(round(cx - p * 5.5), round(cy - p * 5.5)), size=(p * 11, p * 11)))

        self.canvas.ask_update()

    def collide_point(self, px, py):
        x, y, w, h = self.box[:4]
        e = max(0, (dp(TOUCH) - w) / 2.), max(0, (dp(TOUCH) - h) / 2.)
        return x - e[0] <= px <= x + w + e[0] and y - e[1] <= py <= y + h + e[1]
