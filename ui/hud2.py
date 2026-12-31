"""v0.3.1 oyun içi arayüz parçaları: ikonlu durum satırları, yuvarlak gerçek zamanlı mini harita,
yön tuşlu sanal çubuk, düzenlenebilir tuş yerleşimi."""

import math

from kivy.clock import Clock
from kivy.graphics import Color, Rectangle, Triangle, Ellipse, PushMatrix, PopMatrix, Rotate
from kivy.graphics.texture import Texture
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from ui.hud import Joystick
from ui.sprites import ui_path, MAP_COLORS
from ui.theme import HUD_CREAM as CREAM, IconButton, outline_rect   # HUD yazıları temadan bağımsız

# v1.0.0.3.6: Kullan/Savun/Kaçın düğmeleri yok (tek eylem düğmesi), Günlük duraklatma menüsünde
EDITABLE = ("joy", "act", "hotbar", "msg", "pause",
            "minimap", "coords", "mp", "clock", "chat", "pets", "creative", "buildbar", "cond", "bossbar", "tags", "status", "tinfo", "caps", "fps", "goal")
EDIT_NAMES = {"joy": "Hareket", "act": "Vur / Topla", "use": "Kullan", "block": "Savun", "dodge": "Kaçın",
              "build": "İnşa Et", "bag": "Çanta", "hotbar": "Hızlı erişim + Çanta", "msg": "Mesaj kutusu",
              "equip": "Ekipman", "journal": "Günlük", "pause": "Duraklat", "minimap": "Mini harita",
              "coords": "Koordinatlar", "mp": "Çok oyunculu", "clock": "Gün / saat / biyom", "chat": "Sohbet",
              "pets": "Evcil hayvanlar", "stats": "Göstergeler", "creative": "Yaratıcı menü",
              "buildbar": "İnşa çubuğu", "cond": "Sağlık durumu", "bossbar": "Boss can barı", "target": "Hedef bilgisi",
              "quest": "Köy görevleri", "run": "Koş", "x_build": "İnşa kısayolu", "x_craft": "Üretim kısayolu",
              "x_map": "Harita kısayolu", "x_bag": "Çanta kısayolu", "x_journal": "Günlük kısayolu", "x_eat": "Ye", "x_drink": "İç",
              "x_band": "Bandaj", "x_mod": "Mod penceresi", "tags": "Etkiler ve olaylar", "status": "Durum simgeleri", "tinfo": "Kilitli hedef kartı",
              "caps": "Altyazılar", "fps": "FPS yazısı", "goal": "Mod hedefi"}
MIN_SCALE = 0.3                                     # 1.0.0.4.4 (kullanıcı): %60 yerine %30'a kadar küçülür
X_KEYS = ("x_build", "x_craft", "x_map", "x_bag", "x_journal", "x_eat", "x_drink", "x_band", "x_mod")      # 1.0.0.4.3 Tuş ekle
TOUCHED = ("joy", "act", "use", "block", "dodge", "run", "pause", "chat", "pets", "mp", "cond", "quest", "hotbar", "minimap", "buildbar") + X_KEYS
HIDEABLE = ("msg", "pause", "minimap", "coords", "mp", "clock", "chat", "pets", "creative",
            "hotbar", "act", "stats", "cond", "target", "quest",
            "use", "block", "dodge", "run", "tags", "status", "caps", "bossbar", "tinfo", "fps", "goal")     # v0.4.1: yön çubuğu dışında hepsi
BASE_SIZE = {"joy": 0.34, "act": 0.27, "use": 0.185, "block": 0.155, "dodge": 0.155, "run": 0.135,
             "build": 0.135, "bag": 0.135, **{k: 0.125 for k in X_KEYS}}       # ekran yüksekliğinin kesri (kare/yuvarlak)
BOX_SIZE = {"msg": (0.95, 0.14), "equip": (0.25, 0.085), "journal": (0.25, 0.085), "pause": (0.085, 0.085),
            "minimap": (0.3, 0.3), "coords": (0.27, 0.058), "mp": (0.5, 0.075), "clock": (0.34, 0.105),
            "chat": (0.1, 0.1), "pets": (0.1, 0.1), "creative": (0.1, 0.1),
            "cond": (0.26, 0.04875), "bossbar": (0.57, 0.142),      # 1.0.0.4.3: boss barı taşınır ve boyutlanır
            "target": (0.9, 0.05), "quest": (0.46, 0.068),
            "tags": (0.27, 0.2), "status": (0.5, 0.07), "tinfo": (0.42, 0.11), "caps": (0.62, 0.2), "fps": (0.17, 0.045), "goal": (0.62, 0.088)}   # 1.0.0.4.4: sağdaki yazılar     # v1.0.0.3.8 (cihaz notu): ortadaki hedef yazısı taşınır, boyutlanır, gizlenir   # v1.0.0.3.7: sağlık durumu düğmesi göstergelerden ayrı   # (genişlik, yükseklik), yükseklik biriminde
HOTBAR_N = 9


def default_layout(W, H, left=False):
    """Varsayılan yerleşim: kesirli merkezler (cx, cy) ve ölçek.
    Alt sıra: [İnşa Et][9 yuvalı hızlı erişim][Çanta]. Yer yetmezse (tablet, 16:10) yön çubuğu ve eylem
    tuşları bu sıranın üstüne alınır; sıra ekranın altında tam ortada kalır."""
    h = H
    L = {}

    def put(k, x_px, y_px, s=1.0):
        L[k] = [x_px / W, y_px / H, s]
    # v0.5.1: alt sıra = 9 hızlı erişim yuvası + 10. yuva Çanta (İnşa Et yalnızca çantadan)
    gap = 0.008 * h
    n = HOTBAR_N + 1
    inline_space = W - 0.40 * h - 0.56 * h
    slot = (inline_space - (n - 1) * gap) / n
    lift = 0.0
    if slot >= 0.085 * h:
        slot = min(0.115 * h, slot)
        left_edge = 0.40 * h
        space = inline_space
    else:                                       # dar ekran: alt sıra tam genişlikte, kontroller yukarıda
        slot = max(0.075 * h, min(0.11 * h, (W - 0.06 * h - (n - 1) * gap) / n))
        left_edge = 0.03 * h
        space = W - 0.06 * h
        lift = slot + 0.05 * h
    bar_w = n * slot + (n - 1) * gap
    cy_row = 0.012 * h + slot / 2 + 0.006 * h
    put("hotbar", left_edge + space / 2, cy_row)
    put("act", W - 0.17 * h, 0.17 * h + lift)
    put("use", W - 0.43 * h, 0.115 * h + lift)
    put("block", W - 0.395 * h, 0.335 * h + lift)
    put("dodge", W - 0.40 * h, 0.53 * h + lift)
    put("joy", 0.21 * h, 0.21 * h + lift)
    # 1.0.0.4: Koş düğmesi, yön çubuğunun sağ üstünde; çubuk yukarı kayınca çok oyunculu göstergesine değmez
    put("run", (0.455 if lift else 0.42) * h, min(0.44 * h + lift, 0.455 * h) if lift else 0.44 * h)
    L["_slot"] = slot / h
    # üst öğeler
    m = 0.014 * h
    mm = BOX_SIZE["minimap"][0] * h
    put("minimap", W - m - mm / 2, H - m - mm / 2)
    put("coords", W - m - mm / 2, H - m - mm - 0.04 * h)
    bh = 0.085 * h
    x = W - m - mm - 0.012 * h
    for k in ("pause", "journal"):
        w = BOX_SIZE[k][0] * h
        put(k, x - w / 2, H - m - bh / 2)
        x -= w + 0.01 * h
    put("chat", x - 0.05 * h, H - m - 0.05 * h)
    put("target", W / 2.0, H * 0.585 + BOX_SIZE["target"][1] * h / 2)    # oyuncunun başının hemen üstü
    cw, ch = BOX_SIZE["clock"][0] * h, BOX_SIZE["clock"][1] * h
    put("clock", W - m - mm - 0.012 * h - cw / 2, H - m - bh - 0.012 * h - ch / 2)
    put("mp", m + BOX_SIZE["mp"][0] * h / 2, 0.545 * h)       # köy görevlerinin altında
    put("msg", W / 2, 0.66 * h)
    put("bossbar", W * 0.46, 0.807 * h)
    # 1.0.0.4.4 (kullanıcı): sağdaki bilgi yazıları ve öbür sabit göstergeler de taşınır, boyutlanır
    put("tags", W - 0.014 * h - 0.135 * h, 0.46 * h)
    put("tinfo", *((W * 0.46 - 0.5 * h, 0.772 * h) if W > 1.9 * h else (W / 2.0, 0.80 * h)))   # boss can barının soluna: üst üste binmez
    put("caps", W / 2.0, 0.31 * h)                    # hızlı erişimin üstünde, ortada (eskiden Vur düğmesinin altında kalıyordu)
    put("fps", W / 2.0, h * 0.975)
    room = W - m - mm - 0.012 * h - BOX_SIZE["clock"][0] * h - 0.36 * h - 0.04 * h     # göstergeler ile saat arası
    put("goal", 0.38 * h + room / 2.0, 0.91 * h, max(0.6, min(1.0, room / (BOX_SIZE["goal"][0] * h))))
    from ui.v1043_keys import spots
    L.update(spots(W, h))
    put("pets", m + 0.065 * h, H - 0.545 * h)
    put("creative", x - 0.17 * h, H - m - 0.05 * h)     # üst sırada, sohbet düğmesinin solunda
    from ui.build import bar_base                       # v1.0.0: inşa çubuğu düzenlenebilir (yer + boyut)
    put("buildbar", W / 2.0, 0.012 * h + bar_base(W, H)[1] / 2.0)
    put("stats", m + 0.26 * 0.65 * h, H - m - 0.1275 * 0.65 * h)
    put("cond", m + 0.13 * h, H - m - 0.306 * 0.65 * h - 0.052 * h + 0.024 * h)   # göstergelerin hemen altı
    # v1.0.0.3.8 (kullanıcı): köy görevleri sağlık durumundan ayrı, kendi yeri ve boyutu var (varsayılan: altında)
    put("quest", m + 0.23 * h, H - m - 0.306 * 0.65 * h - 0.052 * h - 0.07 * h - 0.045 * h)
    if left:                                   # sol el: yatay ayna (yalnızca alt kontroller)
        for k in ("act", "use", "block", "dodge", "joy", "run"):
            L[k][0] = 1 - L[k][0]
    return L


# ---------------------------------------------------------------------- durum satırları
class StatIcons(Widget):
    """Kalp / but / damla / şimşek satırları (10'ar ikon, yarım değerler) ve sıcaklık çubuğu."""
    ROWS = ("health", "hunger", "thirst", "stamina", "mana")

    def __init__(self, sprites, **kw):
        super().__init__(**kw)
        self.sp = sprites
        self.vals = {k: 1.0 for k in self.ROWS}
        self.temp = 37.0
        self.temp_lbl = Label(text="37.0°", bold=True, color=CREAM, outline_width=2, outline_color=(0, 0, 0, 1),
                              halign="left", valign="middle")
        self.add_widget(self.temp_lbl)
        self.mode = "icons"           # v0.5.1: icons (simgeler) · bars (düz çubuk) · numbers (rakamla)
        self.num_lbls = []
        for _ in self.ROWS:
            lb = Label(text="", bold=True, color=CREAM, outline_width=2, outline_color=(0, 0, 0, 1),
                       halign="left", valign="middle")
            self.add_widget(lb)
            self.num_lbls.append(lb)
        self.bind(pos=self._draw, size=self._draw)

    def set(self, p, h):
        ez = getattr(getattr(h, "game", None), "mode", None) == "easy"     # Kolay Yolculuk: mana ve sıcaklık göstergesi yok
        if ez != getattr(self, "easy", False):
            self.easy = ez
            self.ROWS = StatIcons.ROWS[:4] if ez else StatIcons.ROWS
            self._q = None
        v = {"health": p.health / max(1.0, getattr(p, "max_health", 100.0)), "hunger": p.hunger / 100.0,
             "thirst": p.thirst / 100.0, "stamina": h.stamina / 100.0,
             "mana": getattr(p, "mana", 100.0) / max(1.0, getattr(p, "max_mana", 100.0))}
        q = {k: round(max(0.0, min(1.0, x)) * 20) for k, x in v.items()}
        br = getattr(p, "breath", 100.0)                 # v1.0.0.3.7: hava baloncukları (sıvıda azalır)
        q["air"] = round(max(0.0, min(1.0, br / 100.0)) * 20) if br < 99.5 else None
        t = round(h.body_temp, 1)
        if q != self.__dict__.get("_q") or t != self.temp:
            self._q = q
            self.temp = t
            self._draw()

    def _draw(self, *a):
        self.canvas.before.clear()
        q = getattr(self, "_q", None) or {k: 20 for k in self.ROWS}
        if getattr(self, "mode", "icons") != "numbers":     # v1.0.0.3.7: Bar stili (6 stil, varsayılan 3)
            return self._draw37(q)
        rows = len(StatIcons.ROWS) + 1
        for lb in self.num_lbls:
            lb.opacity = 0
        rh = self.height / rows
        s = min(rh * 0.92, self.width / 10.6)
        mode = getattr(self, "mode", "icons")
        cols = {"health": (0.86, 0.2, 0.22), "hunger": (0.92, 0.55, 0.18), "thirst": (0.25, 0.55, 0.95),
                "stamina": (1.0, 0.9, 0.12), "mana": (0.55, 0.45, 1.0)}
        with self.canvas.before:
            for r, key in enumerate(self.ROWS):
                from ui.v1037_bars import stat_texture
                tex = stat_texture(key) or self.sp.hud.get(key) or self.sp.hud["thirst"]
                y = (self.y + self.height) - (r + 1) * rh + (rh - s) / 2
                n = q[key]
                lb = self.num_lbls[r]
                if mode != "icons":
                    Color(1, 1, 1, 1)
                    Rectangle(texture=tex, pos=(self.x, y), size=(s, s))
                    bx, bw = self.x + s * 1.25, s * (6.8 if mode == "bars" else 3.0)
                    bh = s * 0.62
                    by = y + (s - bh) / 2
                    if mode == "bars":
                        Color(0.08, 0.05, 0.03, 0.9)
                        Rectangle(pos=(bx - dp(1.5), by - dp(1.5)), size=(bw + dp(3), bh + dp(3)))
                        Color(0.22, 0.16, 0.12, 1)
                        Rectangle(pos=(bx, by), size=(bw, bh))
                        Color(*cols[key])
                        Rectangle(pos=(bx, by), size=(bw * n / 20.0, bh))
                        Color(1, 1, 1, 0.22)
                        Rectangle(pos=(bx, by + bh * 0.62), size=(bw * n / 20.0, bh * 0.25))
                        lb.text = "%d" % (n * 5)
                        lb.pos, lb.size = (bx + bw + dp(5), y), (s * 2.5, s)
                    else:
                        lb.text = "%d / 100" % (n * 5)
                        lb.pos, lb.size = (bx, y), (s * 5, s)
                    lb.text_size = lb.size
                    lb.font_size = max(sp(10), s * 0.66)
                    lb.opacity = 1
                    continue
                lb.opacity = 0
                for i in range(10):
                    x = self.x + i * s * 1.05
                    full = n >= (i + 1) * 2
                    half = not full and n == i * 2 + 1
                    Color(0.12, 0.08, 0.06, 0.75)
                    Rectangle(texture=tex, pos=(x + s * 0.06, y - s * 0.06), size=(s, s))
                    Color(0.28, 0.22, 0.2, 0.9)
                    Rectangle(texture=tex, pos=(x, y), size=(s, s))
                    # v1.0.0.3.4: enerji parlak sarı (dolu/boş farkı belli olsun), diğerleri kendi rengi
                    fc = (1.0, 0.93, 0.2, 1) if key == "stamina" else (1, 1, 1, 1)
                    if full:
                        Color(*fc)
                        Rectangle(texture=tex, pos=(x, y), size=(s, s))
                    elif half:
                        u, v = tex.uvpos
                        uw, vh = tex.uvsize
                        Color(*fc)
                        Rectangle(texture=tex, pos=(x, y), size=(s / 2, s),
                                  tex_coords=(u, v, u + uw / 2, v, u + uw / 2, v + vh, u, v + vh))
            if getattr(self, "easy", False):
                self.temp_lbl.text = ""
                return
            # sıcaklık
            y = self.y + (rh - s) / 2
            Color(1, 1, 1, 1)
            Rectangle(texture=self.sp.hud["temp"], pos=(self.x, y), size=(s, s))
            bx, bw, bh = self.x + s * 1.2, s * 6.6, s * 0.55
            by = y + (s - bh) / 2
            Color(0.08, 0.05, 0.03, 0.9)
            Rectangle(pos=(bx - dp(1.5), by - dp(1.5)), size=(bw + dp(3), bh + dp(3)))
            Color(0.22, 0.16, 0.12, 1)
            Rectangle(pos=(bx, by), size=(bw, bh))
            t = self.temp
            col = (0.35, 0.6, 1.0) if t < 35.6 else ((1.0, 0.45, 0.2) if t > 38.3 else (0.45, 0.82, 0.42))
            Color(*col)
            Rectangle(pos=(bx, by), size=(bw * max(0.04, min(1, (t - 33) / 7.0)), bh))
            Color(1, 1, 1, 0.25)
            Rectangle(pos=(bx, by + bh * 0.6), size=(bw * max(0.04, min(1, (t - 33) / 7.0)), bh * 0.3))
        self.temp_lbl.text = "%.1f°" % self.temp
        self.temp_lbl.font_size = max(sp(10), s * 0.62)
        self.temp_lbl.pos = (bx + bw + dp(6), y - s * 0.1)
        self.temp_lbl.size = (s * 3, s * 1.2)
        self.temp_lbl.text_size = self.temp_lbl.size


    def _draw37(self, q):
        from kivy.app import App as _App
        from ui.v1037_bars import draw_row, draw_group, temp_color
        try:
            style = int(_App.get_running_app().settings.get("bar_style", 3))
        except Exception:
            style = 3
        for lb in self.num_lbls:
            lb.opacity = 0
        t = self.temp
        tv = max(0.04, min(1.0, (t - 33) / 7.0))
        tcol = temp_color(t)
        with self.canvas.before:
            air = q.get("air")
            rows_ = list(self.ROWS) + (["air"] if air is not None else [])
            # v1.0.0.3.9 (kullanıcı: "nefes balonu gelince arayüz boyutlandırma kötü görünüyor"): hava satırı
            # gelince öteki göstergeler küçülmez; boyut hep hava satırı yokmuş gibi hesaplanır, satır alta eklenir.
            base = len(StatIcons.ROWS) + 1
            ez = getattr(self, "easy", False)
            self.extra_h = 0.0
            if style in (4, 6):
                keys = rows_ + ([] if ez else ["temp"])
                vals = {k: q[k] / 20.0 for k in rows_}
                vals["temp"] = tv
                gh = min(self.height * 0.8, self.width / base * (2.4 if style == 4 else 1.0))
                gy = (self.y + self.height) - gh
                gw = self.width * len(keys) / float(base)
                draw_group(keys, style, vals, {"temp": tcol}, self.x, gy, gw, gh)
                lx, ly, ls = self.x, gy - self.height * 0.16, self.height * 0.14
            else:
                rh = self.height / base
                s = min(rh * 0.92, self.width / 10.6)
                for r, key in enumerate(rows_):            # hava satırı göstergelerin altına eklenir
                    y = (self.y + self.height) - (r + 1) * rh + (rh - s) / 2
                    draw_row(key, style, q[key] / 20.0, self.x, y, s * 10.6, s)
                if air is not None and not ez:
                    self.extra_h = rh
                y = (self.y + self.height) - (len(rows_) + 1) * rh + (rh - s) / 2
                if ez:
                    self.temp_lbl.text = ""
                    return
                end = draw_row("temp", 1 if style == 3 else style, tv, self.x, y, s * 7.8, s, col=tcol)
                lx, ly, ls = end + dp(6), y - s * 0.1, s
        self.temp_lbl.text = "" if ez else "%.1f°" % t
        self.temp_lbl.font_size = max(sp(10), ls * 0.62)
        self.temp_lbl.pos = (lx, ly)
        self.temp_lbl.size = (ls * 3, ls * 1.2)
        self.temp_lbl.text_size = self.temp_lbl.size


# ---------------------------------------------------------------------- mini harita
class MiniMap(ButtonBehavior, Widget):
    """Sağ üstte yuvarlak, gerçek zamanlı mini harita (oyuncu ortada, kuzey yukarıda)."""
    R = 22            # karo yarıçapı → 45×45 doku

    def __init__(self, **kw):
        super().__init__(**kw)
        self.game = None
        n = self.R * 2 + 1
        self.tex = Texture.create(size=(n, n), colorfmt="rgba")
        self.tex.mag_filter = "nearest"
        self._buf = bytearray(n * n * 4)
        self._mask = [((x - self.R) ** 2 + (y - self.R) ** 2) <= (self.R + 0.3) ** 2 for y in range(n) for x in range(n)]
        with self.canvas:
            Color(0.06, 0.05, 0.04, 1)
            self._back = Ellipse()
            Color(1, 1, 1, 1)
            self._map = Rectangle(texture=self.tex)
            self._dots_grp = Color(1, 1, 1, 1)
            PushMatrix()
            self._rot = Rotate(angle=0)
            Color(1, 1, 1, 1)
            self._me = Triangle()
            PopMatrix()
            Color(1, 1, 1, 1)
            self._ring = Rectangle(source=ui_path("ui_minimap_ring"))
        self._letters = []
        for t in ("K", "D", "G", "B"):
            lb = Label(text=t, bold=True, color=(1, 0.92, 0.7, 1), outline_width=1, outline_color=(0, 0, 0, 1))
            self.add_widget(lb)
            self._letters.append(lb)
        self.bind(pos=self._lay, size=self._lay)
        self._t = 0

    def _lay(self, *a):
        s = min(self.width, self.height)
        x, y = (self.x + self.width / 2.0) - s / 2, (self.y + self.height / 2.0) - s / 2
        self._ring.pos, self._ring.size = (x, y), (s, s)
        inner = s * (64 - 15) / 64.0
        ix, iy = (self.x + self.width / 2.0) - inner / 2, (self.y + self.height / 2.0) - inner / 2
        self._back.pos, self._back.size = (ix, iy), (inner, inner)
        self._map.pos, self._map.size = (ix, iy), (inner, inner)
        self.inner = (ix, iy, inner)
        f = s * 0.1
        for lb, (dx, dy) in zip(self._letters, ((0, 1), (1, 0), (0, -1), (-1, 0))):
            lb.font_size = f
            lb.size = (f * 1.4, f * 1.4)
            lb.center = ((self.x + self.width / 2.0) + dx * s * 0.432, (self.y + self.height / 2.0) + dy * s * 0.432)
        self._arrow()

    def _arrow(self):
        c = (self.x + self.width / 2.0, self.y + self.height / 2.0)
        k = min(self.width, self.height) * 0.05
        self._me.points = (c[0], c[1] + k * 1.3, c[0] - k, c[1] - k, c[0] + k, c[1] - k)
        self._rot.origin = c

    def update(self, g, dt):
        self.game = g
        p = g.player
        fx, fy = getattr(p, "facing", (0, 1))
        self._rot.angle = math.degrees(math.atan2(-fx, fy)) if (fx or fy) else 0
        self._t += dt
        if self._t < (0.1 if self.__dict__.get("_row44") == 0 else 0.0) or getattr(g, "world", None) is None:
            return
        if getattr(g, "shadow_blind", 0.0) > 0:         # v1.0.0.3.6 siyah gaz: harita gizlenir
            if not getattr(self, "_blind", False):
                self._blind = True
                self.opacity = 0.25
            return
        if getattr(self, "_blind", False):
            self._blind = False
            self.opacity = 1.0
        # 1.0.0.4.4: 45x45 karoyu tek karede okumak saniyede üç kez 100 ms'lik takılma yapıyordu. Zemin renkleri saklanır (sekizde biri
        # her turda tazelenir), satırlar karelere bölünür; görünüş aynıdır.
        w = g.world
        R = self.R
        n = R * 2 + 1
        if w is not self.__dict__.get("_w44"):
            self._w44, self._cache44, self._row44, self._pass44 = w, {}, 0, 0
            step = n                                       # yeni dünya ya da kat: ilk çizim beklemeden
        else:
            step = 6
        if self._row44 == 0:
            self._at44 = (int(p.x // 32), int(p.y // 32))
            self._pass44 = (self._pass44 + 1) & 7
            if len(self._cache44) > 9000:
                self._cache44 = {}
        ptx, pty = self._at44
        buf = self._buf
        mask = self._mask
        cols = MAP_COLORS
        tile_at = w.tile_at
        tobj, floors, objs = w.tile_obj, w.floors, w.objects
        from game.nature import TREE_KINDS
        from game.world import STRUCTURES
        tiles = getattr(w, "chunks", {})
        cache, turn = self._cache44, self._pass44
        last = min(n, self._row44 + step)
        i = self._row44 * n * 4
        for yy in range(self._row44, last):
            ty = pty - R + yy
            for xx in range(n):
                if mask[i // 4]:
                    tx = ptx - R + xx
                    if (tx >> 4, ty >> 4) in tiles or (tx, ty) in w.tile_over:
                        c = cache.get((tx, ty))
                        if c is None or (tx * 3 + ty) & 7 == turn:
                            c = cache[(tx, ty)] = cols.get(tile_at(tx, ty), (60, 60, 60))
                        oid = tobj.get((tx, ty)) or floors.get((tx, ty))
                        if oid:
                            o = objs.get(oid)
                            if o:
                                k = o["kind"]
                                if k in TREE_KINDS:
                                    c = (34, 74, 36)
                                elif k in STRUCTURES or k.startswith("cave_"):
                                    c = (20, 12, 10) if k.startswith("cave_") else (232, 196, 120)
                    else:
                        c = (22, 18, 16)
                    buf[i] = c[0]; buf[i + 1] = c[1]; buf[i + 2] = c[2]; buf[i + 3] = 255
                else:
                    buf[i + 3] = 0
                i += 4
        self._row44 = 0 if last >= n else last
        if self._row44:
            return                                         # kalan satırlar sonraki karelerde
        self._t = 0

        def dot(tx, ty, c):
            xx, yy = tx - ptx + R, ty - pty + R
            if 0 <= xx < n and 0 <= yy < n and mask[yy * n + xx]:
                j = (yy * n + xx) * 4
                buf[j] = c[0]; buf[j + 1] = c[1]; buf[j + 2] = c[2]
        for a in g.animals.animals:
            if a.alive and getattr(a, "spec", {}).get("ai") in ("hunter", "predator"):
                dot(int(a.x // 32), int(a.y // 32), (220, 50, 40))
        from ui.v1040_gear import map_dots
        for tx, ty, c in map_dots(g):
            dot(tx, ty, c)
        for b in getattr(g, "bosses", []):
            dot(int(b.x // 32), int(b.y // 32), (255, 30, 200))
        for rp in getattr(g, "remote_players", {}).values():
            dot(int(rp.x // 32), int(rp.y // 32), (90, 180, 255))
        target = getattr(g, "active_marker", None) or next(
            (m for m in getattr(g, "map_markers", ()) if m.get("active")), None)
        if target and target.get("layer", 0) == getattr(g, "depth", 0):
            dx, dy = target["tx"] - ptx, target["ty"] - pty
            xx, yy = max(1, min(n - 2, self.R + dx)), max(1, min(n - 2, self.R + dy))
            j = (yy * n + xx) * 4
            color = target.get("color", (255, 210, 55, 255))
            if max(abs(dx), abs(dy)) <= self.R:
                buf[j:j + 4] = bytes(int(max(0, min(255, c * 255 if c <= 1 else c))) for c in color)
            else:
                # Görüş alanı dışındaki hedefi mini harita kenarında göster.
                buf[j:j + 4] = bytes((255, 220, 55, 255))
        self.tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
        self._map.texture = self.tex


# ---------------------------------------------------------------------- yön tuşlu çubuk
class DpadJoystick(Joystick):
    """Sabit ev konumlu (ayarlanabilir) yön tuşlu sanal çubuk; dokunulan yerde de belirir."""

    def __init__(self, home=(0.15, 0.2), base=dp(56), **kw):
        self.home_frac = home
        self.base_r = base
        super().__init__(**kw)
        self.canvas.clear()
        with self.canvas:
            from ui.v1043_glass import Disc             # 1.0.0.4.3: cam temada çubuğun merceği
            Color(1, 1, 1, 0.9)
            self._disc = Disc()
            self._c_base = Color(1, 1, 1, 0.8)
            self.base = Rectangle(source=ui_path("ui_joy_base"))
            self._arrows_c = Color(0.9, 0.86, 0.74, 0.75)
            self._tri = [Triangle() for _ in range(4)]
            self._c_knob = Color(1, 1, 1, 0.95)
            self.knob = Rectangle(source=ui_path("ui_round"))

    fixed = False            # v1.0.0.3.4 "Klasik (sabit)": çubuk yerinde durur, yalnız çubuğa dokununca çalışır
    dpad = False             # v1.0.0.3.5 "Yön tuşları": sabit 4 ok + çapraz; basılan oka göre tam hızla yürür
    run_lock = False         # ortaya basılı tutunca koşu açılır/kapanır
    walk_only = False        # 1.0.0.4: Koş düğmesi görünürken True (çubukla koşu açılmaz)
    on_run_toggle = None

    @property
    def radius(self):
        return self.base_r

    def _home(self):
        from kivy.core.window import Window
        return self.home_frac[0] * Window.width, self.home_frac[1] * Window.height

    def on_touch_down(self, t):
        if self._touch is not None and self._stale():
            self.reset()
        if self._touch is None and self.collide_point(*t.pos):
            hx, hy = self._home()
            d = math.hypot(t.x - hx, t.y - hy)
            if (self.fixed or self.dpad) and d > self.radius * 1.25:
                return False                 # sabit çubuk: başka yere dokunmak hareket ettirmez
            self._touch = t.uid
            t.grab(self)
            if self.fixed or self.dpad:
                self._place(hx, hy)
            else:
                self._place(*t.pos)
            self._c_base.a = 0.95
            self._press_pos = (t.x, t.y)
            near_center = d <= self.radius * 0.4 if (self.fixed or self.dpad) else True
            self._hold_ev = Clock.schedule_once(lambda dt: self._hold_run(t.uid), 0.6) if near_center else None
            self._update(t)
            return True
        return False

    def _hold_run(self, uid):
        """Ortaya basılı tutma: koşu modu aç/kapa (parmak kımıldamadıysa)."""
        if self._touch != uid or self.walk_only:       # 1.0.0.4: Koş düğmesi ekrandayken çubuk yalnız yürütür
            return
        self.run_lock = not self.run_lock
        self._c_base.rgba = (1, 0.85, 0.35, 0.95) if self.run_lock else (1, 1, 1, 0.95)
        if self.on_run_toggle:
            self.on_run_toggle(self.run_lock)

    def on_touch_move(self, t):
        if t.uid == self._touch:
            ev = getattr(self, "_hold_ev", None)
            px, py = getattr(self, "_press_pos", (t.x, t.y))
            if ev is not None and math.hypot(t.x - px, t.y - py) > self.radius * 0.3:
                ev.cancel()
                self._hold_ev = None
            self._update(t)
            return True
        return False

    def _place(self, cx, cy):
        super()._place(cx, cy)
        r = self.radius
        self._disc.set(cx - r, cy - r, 2 * r, 2 * r)
        a, b = (r * 0.5, r * 0.3) if self.dpad else (r * 0.72, r * 0.16)    # yön tuşlarında oklar büyük
        pts = [((0, 1)), ((0, -1)), ((1, 0)), ((-1, 0))]
        for t, (dx, dy) in zip(self._tri, pts):
            tipx, tipy = cx + dx * (a + b), cy + dy * (a + b)
            bx, by = cx + dx * a, cy + dy * a
            px, py = -dy * b, dx * b
            t.points = (tipx, tipy, bx + px, by + py, bx - px, by - py)

    def _knob(self, x, y):
        k = self.radius * (0.3 if self.dpad else 0.46)
        self.knob.pos = (x - k, y - k)
        self.knob.size = (2 * k, 2 * k)

    def _update(self, t):
        if not self.dpad:
            return super()._update(t)
        cx, cy = self._center
        dx, dy = t.x - cx, t.y - cy
        r = self.radius
        if math.hypot(dx, dy) < r * 0.22:                 # orta: durur (basılı tutunca koşu aç/kapa)
            self.vec = (0.0, 0.0)
            self._knob(cx, cy)
            self._lit(None)
            return
        a = math.atan2(dy, dx)
        step = round(a / (math.pi / 4)) % 8                # 8 yön: 4 ok + çaprazlar
        ang = step * math.pi / 4
        vx, vy = math.cos(ang), math.sin(ang)
        self.vec = (round(vx, 3), round(vy, 3))
        self._knob(cx + vx * r * 0.62, cy + vy * r * 0.62)
        self._lit(step)

    def _lit(self, step):
        """Basılan ok parlar (çaprazda iki komşu ok birlikte)."""
        on = set()
        if step is not None:
            on = {0: {2}, 1: {0, 2}, 2: {0}, 3: {0, 3}, 4: {3}, 5: {1, 3}, 6: {1}, 7: {1, 2}}[step]
        self._arrows_c.rgba = (0.9, 0.86, 0.74, 0.75)
        # tek renk komutu bütün üçgenleri boyar; parlaklığı oklara göre ayrı bir katmanda gösteririz
        if not hasattr(self, "_lit_tris"):
            from kivy.graphics import Color as C_, Triangle as T_
            with self.canvas:
                self._lit_c = C_(1, 0.85, 0.35, 0.95)
                self._lit_tris = [T_() for _ in range(4)]
        for i, tr in enumerate(self._lit_tris):
            tr.points = self._tri[i].points if i in on else (0, 0, 0, 0, 0, 0)

    def reset(self):
        ev = getattr(self, "_hold_ev", None)
        if ev is not None:
            ev.cancel()
            self._hold_ev = None
        Joystick.reset(self)
        self._c_base.rgba = (1, 0.85, 0.35, 0.8) if self.run_lock else (1, 1, 1, 0.8)
        if hasattr(self, "_lit_tris"):
            self._lit(None)


# ---------------------------------------------------------------------- yerleşim düzenleyici
class BuildBarGhost(Widget):
    """v1.0.0: tuş yerleşimi düzenleyicisinde inşa çubuğunun yerini ve boyutunu gösteren yer tutucu."""

    def __init__(self, **kw):
        super().__init__(**kw)
        with self.canvas:
            Color(0.25, 0.15, 0.08, 0.75)
            self._r = Rectangle()
        self.lbl = Label(text="İnşa çubuğu", bold=True, color=CREAM, outline_width=2, outline_color=(0, 0, 0, 1))
        self.add_widget(self.lbl)
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        self._r.pos, self._r.size = self.pos, self.size
        self.lbl.pos, self.lbl.size = self.pos, self.size
        self.lbl.font_size = max(10, self.height * 0.18)


class LayoutEditor(FloatLayout):
    """Tuş yerleşimi düzenleme katmanı: sürükle, seçiliyi büyüt/küçült, sıfırla, kaydet."""

    def __init__(self, screen, widgets, on_done, **kw):
        super().__init__(**kw)
        self.screen = screen
        self.widgets = widgets            # key -> widget
        self.on_done = on_done
        self.sel = None
        self._drag = None
        self.layout = {k: (list(v) if isinstance(v, (list, tuple)) else v) for k, v in screen.layout.items()}
        with self.canvas.before:
            Color(0, 0, 0, 0.35)
            self._shade = Rectangle()
        self.bind(pos=lambda *a: setattr(self._shade, "pos", self.pos),
                  size=lambda *a: setattr(self._shade, "size", self.size))
        self.marks, self.tags = {}, {}
        for k, w in widgets.items():
            m = Widget(size_hint=(None, None))
            c, ln = outline_rect(m, (1, 0.85, 0.3, 0.9))
            tg = Label(text="", bold=True, size_hint=(None, None), size=(0, 0), opacity=0, color=(1, 0.95, 0.82, 1), font_size=sp(11))
            with tg.canvas.before:                       # 1.0.0.4.4 (kullanıcı): her öğenin adı yanında yazar
                bc = Color(0.1, 0.07, 0.04, 0.82)
                br = Rectangle()
            tg.bind(pos=lambda q, v, r=br: setattr(r, "pos", v), size=lambda q, v, r=br: setattr(r, "size", v))
            self.tags[k] = (tg, bc)
            m.add_widget(tg)
            self.marks[k] = (m, c)
            self.add_widget(m)
        # v1.0.0.3.9 tuş paneli: bütün düzenleme düğmeleri ve "Seçili" yazısı tek, taşınabilir, boyutlanabilir
        # panelde (ui/v1039_layout_panel.py); self.bar = panel, self.info = panelin yazısı
        from ui.v1039_layout_panel import attach as _attach_panel
        _attach_panel(self)
        self._bar_top = True
        Clock.schedule_once(lambda dt: self._sync(), 0)

    def _sync(self):
        from ui.v1043_keys import absent
        gone = absent(self.screen)
        for k, (m, c) in self.marks.items():
            w = self.widgets[k]
            if k == "joy":
                r = w.radius
                cx, cy = w._home()
                m.pos, m.size = (cx - r, cy - r), (2 * r, 2 * r)
            else:
                m.pos, m.size = w.pos, w.size
            from ui.v1044_show import hideable, is_on
            hidden = hideable(self.screen.app, k) and not is_on(self.screen.app, k)
            if k in gone:                                # 1.0.0.4.3: eklenmemiş tuş düzenleyicide de yok
                m.pos, m.size = (-9999, -9999), (0, 0)
                self.tags[k][0].opacity = 0
                w.opacity = 0
                continue
            w.opacity = 0.55 if hidden else 1.0          # düzenleyicide gizli öğe soluk ama tanınır
            self._tag(k, m, hidden)
            c.rgba = (0.4, 1, 0.4, 1) if k == self.sel else ((1, 0.35, 0.3, 0.9) if hidden else (1, 0.85, 0.3, 0.9))
        self._place_bar()
        self.info.text = ("Seçili: %s  ·  ölçek %%%d%s" % (EDIT_NAMES[self.sel], self.layout[self.sel][2] * 100,
                                                         "  ·  GİZLİ (oyunda görünmez)" if
                                                         self.tags[self.sel][0].text.endswith("(gizli)") else "")
                          if self.sel else "Bir öğeyi sürükle; seçip Büyüt/Küçült ya da Gizle/Göster")

    SELF_NAMED = ("act", "use", "block", "dodge", "run", "buildbar", "bossbar", "tinfo", "fps", "quest", "cond", "goal") + X_KEYS

    def _tag(self, k, m, hidden):
        """Öğenin ad etiketi: adı üstünde yazmayanlarda hep, ötekilerde yalnız seçili ya da gizliyken."""
        tg, bc = self.tags[k]
        if k in self.SELF_NAMED and not hidden and k != self.sel:
            tg.opacity, tg.size = 0, (0, 0)
            return
        tg.opacity = 1
        tg.text = EDIT_NAMES[k] + (" (gizli)" if hidden else "")
        tg.texture_update()
        w, h = tg.texture_size[0] + dp(8), tg.texture_size[1] + dp(2)
        tg.size = (w, h)
        x = min(max(m.x + (m.width - w) / 2.0, self.x), self.x + self.width - w)
        y = m.y - h + dp(3)
        if y < self.y + dp(1) or k == "hotbar":            # ekranın altına sığmıyorsa üstüne
            y = m.y + m.height - dp(3)
        tg.pos = (x, y)
        bc.rgba = (0.42, 0.1, 0.08, 0.9) if hidden else ((0.08, 0.3, 0.1, 0.9) if k == self.sel else (0.1, 0.07, 0.04, 0.82))

    def _place_bar(self):
        """Seçili öğe üstteki araç sırasının altında kalıyorsa sıra ekranın alt yarısına geçer (ve tersi)."""
        if getattr(self, "panel", None) is not None:     # v1.0.0.3.9: panel kullanıcının koyduğu yerde kalır
            return
        if self.sel is None or self._drag is not None:
            return
        m = self.marks[self.sel][0]
        H = self.height or 1
        top_zone = m.top > H * 0.80
        want_top = not top_zone
        if want_top != self._bar_top:
            self._bar_top = want_top
            t = 0.985 if want_top else 0.36
            self.bar.pos_hint = {"center_x": 0.5, "top": t}
            self.info.pos_hint = {"center_x": 0.5, "top": t - 0.075}

    def on_touch_down(self, t):
        if self.bar.collide_point(*t.pos):
            return super().on_touch_down(t)
        hits = sorted(((m.width * m.height, k, m) for k, (m, c) in self.marks.items() if m.collide_point(*t.pos)),
                      key=lambda h: h[0])
        self._cycle = None
        if hits:
            keys = [h[1] for h in hits]
            if self.sel in keys:                          # seçili öğe sürüklenebilir; yerinde tekrar dokunuş
                k = self.sel                              # alttaki öğeye geçer (üst üste binenler için)
                nxt = keys[(keys.index(k) + 1) % len(keys)]
                self._cycle = (nxt, t.pos) if nxt != k else None
            else:
                k = keys[0]                               # üst üste binenlerde önce en küçüğü (en özel olanı)
            m = self.marks[k][0]
            self.sel = k
            self._drag = (k, t.x - m.center_x, t.y - m.center_y)
            self._sync()
            if len(keys) > 1:
                self.info.text += "  ·  tekrar dokun: alttaki öğe"
        return True

    def on_touch_move(self, t):
        cyc = getattr(self, "_cycle", None)
        if cyc and (abs(t.x - cyc[1][0]) >= dp(10) or abs(t.y - cyc[1][1]) >= dp(10)):
            self._cycle = None                            # sürükleme başladı: seçim değişmez
        if self._drag:
            k, ox, oy = self._drag
            W, H = self.width or 1, self.height or 1
            cx = min(0.98, max(0.02, (t.x - ox) / W))
            cy = min(0.95, max(0.03, (t.y - oy) / H))
            self.layout[k][0], self.layout[k][1] = cx, cy
            self.screen.apply_layout(self.layout)
            self._sync()
        return True

    def on_touch_up(self, t):
        cyc = getattr(self, "_cycle", None)
        if cyc and abs(t.x - cyc[1][0]) < dp(10) and abs(t.y - cyc[1][1]) < dp(10):
            self.sel = cyc[0]                             # kıpırdamadan dokunuş: alttaki öğe seçilir
            self._sync()
        self._cycle = None
        self._drag = None
        return super().on_touch_up(t)

    def _scale(self, f):
        if not self.sel:
            return
        v = self.layout[self.sel]
        v[2] = min(1.8, max(MIN_SCALE, round(v[2] * f, 2)))
        self.screen.apply_layout(self.layout)
        Clock.schedule_once(lambda dt: self._sync(), 0)
        m = self.marks[self.sel][0]
        if f < 1 and self.sel in TOUCHED and min(m.width, m.height) * f < dp(36):
            Clock.schedule_once(lambda dt: setattr(self.info, "text", "%s %%%d: bu boyutta basmak zorlaşabilir" % (EDIT_NAMES[self.sel], v[2] * 100)), 0.02)

    def _toggle_hidden(self):
        if self.sel is None:
            self.info.text = "Önce gizlemek/göstermek istediğin öğeye dokun."
            return
        if self.sel in X_KEYS:                           # 1.0.0.4.3: eklenen kısayol kaldırılır
            from ui.v1043_keys import toggle
            toggle(self.screen, self.sel)
            self.sel = None
            self.screen.apply_layout(self.layout)
            Clock.schedule_once(lambda dt: self._sync(), 0)
            return
        from ui.v1044_show import enforce, hideable, toggle as _tog     # 1.0.0.4.4: Aç/Kapat listesiyle aynı ayar
        if not hideable(self.screen.app, self.sel):
            self.info.text = "%s gizlenemez (oyunu oynanamaz hale getirir)." % EDIT_NAMES[self.sel]
            return
        _tog(self.screen.app, self.sel)
        self.screen.apply_layout(self.layout)
        enforce(self.screen)
        Clock.schedule_once(lambda dt: self._sync(), 0)

    def _reset(self):
        self.layout = self.screen.default_layout()
        self.screen.apply_layout(self.layout)
        Clock.schedule_once(lambda dt: self._sync(), 0)

    def _done(self, keep):
        self.on_done(self.layout if keep else None)
