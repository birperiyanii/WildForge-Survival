"""v1.1.1 oyun kumandası (kullanıcı kararı 2026-12-17): sol çubukla hareket, düğmelere eylem atanır ve
Ayarlar > Kontroller > Oyun kumandası'ndan değiştirilir. Kivy (SDL2) kumanda olaylarıyla çalışır; Android'de
Bluetooth/USB kumandalar SDL2 üzerinden gelir.

DİKKAT: Gerçek bir kumandayla denenmedi (geliştirme ortamında kumanda yok). Düğme numaraları SDL2'nin standart
(Xbox benzeri) düzenine göre: 0 A, 1 B, 2 X, 3 Y, 4 LB, 5 RB, 6 Back, 7 Start, 8 sol çubuk, 9 sağ çubuk.
Yön tuşları (d-pad) 'hat' olayıyla "hat_up/down/left/right" adıyla gelir. Tetikler eksen 2 (LT) ve 5 (RT)."""

PAD_ACTIONS = (("attack", "Vur / Topla (basılı)"), ("use", "Kullan"), ("dodge", "Kaçın"), ("block", "Savun (basılı)"),
               ("run", "Koş (basılı)"), ("inventory", "Çanta"), ("craft", "Üretim"), ("map", "Harita"),
               ("pause", "Duraklat"), ("power", "Güçlü saldırı"), ("target", "Hedef seç"),
               ("hot_prev", "Önceki yuva"), ("hot_next", "Sonraki yuva"), ("spellbook", "Büyü Kitabı"),
               ("build", "İnşa Et"), ("journal", "Günlük"))
DEFAULT_PAD = {"attack": "b0", "dodge": "b1", "use": "b2", "inventory": "b3", "block": "b4", "power": "b5",
               "map": "b6", "pause": "b7", "run": "b8", "target": "b9", "hot_prev": "hat_left",
               "hot_next": "hat_right", "spellbook": "hat_up", "build": "hat_down", "craft": "lt", "journal": "rt"}
HELD = {"attack", "block", "run"}
BUTTON_NAMES = {"b0": "A", "b1": "B", "b2": "X", "b3": "Y", "b4": "LB", "b5": "RB", "b6": "Back", "b7": "Start",
                "b8": "Sol çubuk", "b9": "Sağ çubuk", "hat_up": "Yön ↑", "hat_down": "Yön ↓", "hat_left": "Yön ←",
                "hat_right": "Yön →", "lt": "LT", "rt": "RT"}
DEAD = 0.25
AX_MAX = 32767.0


def pad_bindings(settings):
    b = dict(DEFAULT_PAD)
    for k, v in (settings.get("pad_binds") or {}).items():
        if k in b and isinstance(v, str) and v:
            b[k] = v
    return b


def button_label(code):
    if code in BUTTON_NAMES:
        return BUTTON_NAMES[code]
    if code.startswith("b") and code[1:].isdigit():
        return "Düğme %s" % code[1:]
    return code


class Pad:
    """Kumandanın anlık durumu. Ekran olayları buraya yazar; oyun döngüsü move()/held() okur."""

    def __init__(self):
        self.axes = {}
        self.down = set()
        self.connected = False
        self.capture = None            # tuş atama: bir sonraki düğme bu işleve gider
        self.on_press = None           # (kod) -> None  basılınca bir kez

    def axis(self, axisid, value):
        self.connected = True
        self.axes[axisid] = value / AX_MAX
        for ax, code in ((2, "lt"), (5, "rt")):             # tetikler düğme gibi
            if axisid == ax:
                on = self.axes[ax] > 0.5
                if on and code not in self.down:
                    self._press(code)
                elif not on:
                    self.down.discard(code)

    def hat(self, value):
        self.connected = True
        x, y = value
        want = set()
        if x < 0:
            want.add("hat_left")
        elif x > 0:
            want.add("hat_right")
        if y > 0:
            want.add("hat_up")
        elif y < 0:
            want.add("hat_down")
        for c in want - self.down:
            self._press(c)
        for c in {"hat_left", "hat_right", "hat_up", "hat_down"} - want:
            self.down.discard(c)

    def button(self, bid, pressed):
        self.connected = True
        code = "b%d" % bid
        if pressed:
            self._press(code)
        else:
            self.down.discard(code)

    def _press(self, code):
        self.down.add(code)
        if self.capture is not None:
            cb, self.capture = self.capture, None
            cb(code)
            return
        if self.on_press:
            self.on_press(code)

    def move(self):
        """Sol çubuk (eksen 0, 1): (-1..1, -1..1); y yukarı pozitif. Ölü bölge altı 0."""
        x, y = self.axes.get(0, 0.0), -self.axes.get(1, 0.0)
        if x * x + y * y < DEAD * DEAD:
            return 0.0, 0.0
        return max(-1.0, min(1.0, x)), max(-1.0, min(1.0, y))

    def held(self, code):
        return code in self.down
