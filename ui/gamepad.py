"""v1.0.0.3.4 oyun kumandası (Bluetooth/USB). Kivy'nin SDL kumanda olaylarını oyun eylemlerine çevirir.

Sol çubuk ya da yön tuşları (hat) yürütür; tuşlar Ayarlar > Kumanda'dan yeniden atanabilir. Düğme numaraları SDL
standart düzenidir (Xbox: A=0, B=1, X=2, Y=3, LB=4, RB=5, Geri=6, Başlat=7)."""

from kivy.core.window import Window

PAD_ACTIONS = (("attack", "Vur / Topla"), ("use", "Kullan"), ("block", "Savun"), ("dodge", "Kaçın"),
               ("run", "Koş"), ("inventory", "Çanta"), ("build", "İnşa Et"), ("pause", "Duraklat"),
               ("map", "Harita"), ("prev", "Önceki yuva"), ("next", "Sonraki yuva"))
DEFAULT_PAD = {"attack": 0, "dodge": 1, "use": 2, "inventory": 3, "block": 4, "run": 5, "build": 6,
               "pause": 7, "map": 10, "prev": 13, "next": 14}
PAD_NAMES = {0: "A", 1: "B", 2: "X", 3: "Y", 4: "LB", 5: "RB", 6: "Geri", 7: "Başlat", 8: "Ana", 9: "Sol çubuk",
             10: "Sağ çubuk", 11: "Yukarı", 12: "Aşağı", 13: "Sol", 14: "Sağ"}
DEAD = 0.22


def pad_bindings(settings):
    b = dict(DEFAULT_PAD)
    for k, v in (settings.get("padbinds") or {}).items():
        if k in b and isinstance(v, int):
            b[k] = v
    return b


def pad_label(n):
    return "%s (%d)" % (PAD_NAMES.get(n, "Tuş"), n)


class Gamepad:
    def __init__(self, screen):
        self.screen = screen
        self.axes = {}
        self.buttons = set()
        self.hat = (0, 0)
        self.capture = None             # Ayarlar > Kumanda: bir sonraki tuşu bekler (geri çağırma)
        self.used = False
        Window.bind(on_joy_axis=self._axis, on_joy_button_down=self._down, on_joy_button_up=self._up,
                    on_joy_hat=self._hat)

    def enabled(self):
        return self.screen.app.settings.get("gamepad", True)

    # ------------------------------------------------------------ olaylar
    def _axis(self, win, stick, axis, value):
        self.axes[axis] = max(-1.0, min(1.0, value / 32767.0))
        self.used = True
        return False

    def _hat(self, win, stick, hat, value):
        self.hat = tuple(value)
        self.used = True
        return False

    def _down(self, win, stick, button):
        self.used = True
        if self.capture is not None:
            cb, self.capture = self.capture, None
            cb(button)
            return True
        if not self.enabled():
            return False
        self.buttons.add(button)
        self.screen.pad_action(self.action_of(button))
        return False

    def _up(self, win, stick, button):
        self.buttons.discard(button)
        return False

    # ------------------------------------------------------------ okuma
    def action_of(self, button):
        b = pad_bindings(self.screen.app.settings)
        return next((a for a, n in b.items() if n == button), None)

    def held(self, action):
        if not self.enabled():
            return False
        return pad_bindings(self.screen.app.settings).get(action) in self.buttons

    def move(self):
        if not self.enabled():
            return 0.0, 0.0
        x, y = self.axes.get(0, 0.0), -self.axes.get(1, 0.0)
        if x * x + y * y < DEAD * DEAD:
            x = y = 0.0
        hx, hy = self.hat
        return x + hx, y + hy
