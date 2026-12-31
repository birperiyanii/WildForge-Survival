"""1.0.0.4.4 çıkış düğmesi (kullanıcı 2026-12-30 23:25: "Sadece liquid glass ta değişiklik yapılacak o da eskisi ile ahnı
olacak sadece köşelerle arasında biraz mesafe olacak").

Çizimi ve boyu eski kırmızı Kapat düğmesi. Liquid Glass'ta ve temaların cam sürümünde yalnız yeri kayar: pencerenin üst ve sağ kenarına eşit boşluk."""
from kivy.clock import Clock
from kivy.metrics import dp

from ui.theme import IconButton

GAP, WIDE = 10, 15                # dp: en az boşluk; zaten daha uzakta duran düğmede en çok
from .v1044_zoom import based                              # çıkış düğmesi Pencere içi boyutundan etkilenmez


def liquid():
    """Liquid Glass ve öbür temaların cam sürümü ("Ve liquid glass esintili varyasonlarda olacak")."""
    from ui.theme import PAL
    from ui.v1043_glass import is_glass
    return PAL.get("theme") == "liquid" or is_glass()


class CloseButton(IconButton):
    def __init__(self, on_close, size=46, **kw):
        self._off, self._frame = (0, 0), None
        super().__init__("close", "Kapat", kind="red", size_hint=(None, None), size=(dp(size), dp(size)), **kw)
        self.set_show("icon")
        self.bind(on_release=lambda *a: on_close(), parent=self._hook)

    def _hook(self, *a):
        self._frame = None
        for t in (-1, .05, .35):
            Clock.schedule_once(self._again, t)

    def _again(self, *a):
        self._frame = None
        self._lay()

    @based
    def frame(self):
        """Düğmenin durduğu pencerenin görünen çerçevesi: pencerenin kendisi ya da içindeki en büyük kutu."""
        if self._frame is not None:
            return self._frame
        from kivy.uix.modalview import ModalView
        from kivy.uix.screenmanager import Screen
        from ui.pause import Box
        root, w = None, self.parent
        while w is not None and w is not getattr(w, "parent", None):
            if isinstance(w, (ModalView, Screen)):
                root = w
                break
            w = w.parent
        if root is None:
            return None
        cx, cy, e = self.x + self.width / 2.0, self.y + self.height / 2.0, self.height
        best = None
        for b in root.walk(restrict=True):
            if isinstance(b, Box) and b.width > root.width * (.3 if isinstance(root, Screen) else .8) and b.height > root.height * .4 \
                    and b.x - e < cx < b.x + b.width + e and b.y - e < cy < b.y + b.height + e:
                if best is None or b.width * b.height > best.width * best.height:
                    best = b
        if best is None and isinstance(root, Screen):
            return None
        self._frame = best or root
        self._frame.bind(pos=self._lay, size=self._lay)
        return self._frame

    @based
    def _shift(self):
        if not liquid():
            return 0, 0
        f = self.frame()
        if f is None:
            return 0, 0
        right, top = f.x + f.width - (self.x + self.width), f.y + f.height - (self.y + self.height)
        g = min(max(dp(getattr(self, "gap", GAP)), top if top < dp(WIDE) * 1.6 else right), dp(WIDE))
        return right - g, top - g

    @based
    def _lay(self, *a):
        super()._lay()
        if not hasattr(self, "_off"):
            return
        dx, dy = self._off = self._shift()
        if dx or dy:
            for q in (self._bg, self._ic):
                q.pos = (q.pos[0] + dx, q.pos[1] + dy)

    @based
    def collide_point(self, px, py):
        e = max(0, (dp(48) - self.width) / 2.0)                       # dokunma alanı en az 48 dp
        dx, dy = self._off
        return self.x + dx - e <= px <= self.x + dx + self.width + e and self.y + dy - e <= py <= self.y + dy + self.height + e
