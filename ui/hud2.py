"""v0.3.1 oyun içi arayüz parçaları: ikonlu durum satırları, yuvarlak gerçek zamanlı mini harita,
yön tuşlu sanal çubuk, düzenlenebilir tuş yerleşimi."""

import math

from kivy.clock import Clock
from kivy.graphics import Color, Rectangle, Triangle, Ellipse, Line, PushMatrix, PopMatrix, Rotate
from kivy.graphics.texture import Texture
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from ui.hud import Joystick
from ui.sprites import ui_path, MAP_COLORS
from ui.theme import CREAM, IconButton, outline_rect

EDITABLE = ("joy", "act", "use", "block", "dodge", "hotbar", "msg", "journal", "pause",
            "minimap", "coords", "mp", "clock", "chat", "pets", "creative", "buildbar", "spells", "power",
            "target")
EDIT_NAMES = {"joy": "Hareket", "act": "Vur / Topla", "use": "Kullan", "block": "Savun", "dodge": "Kaçın",
              "build": "İnşa Et", "bag": "Çanta", "hotbar": "Hızlı erişim + Çanta", "msg": "Mesaj kutusu",
              "equip": "Ekipman", "journal": "Günlük", "pause": "Duraklat", "minimap": "Mini harita",
              "coords": "Koordinatlar", "mp": "Çok oyunculu", "clock": "Gün / saat / biyom", "chat": "Sohbet",
              "pets": "Evcil hayvanlar", "stats": "Göstergeler", "creative": "Yaratıcı menü",
              "buildbar": "İnşa çubuğu", "spells": "Büyüler ve mana", "power": "Güçlü saldırı",
              "target": "Hedef seçimi"}
HIDEABLE = ("msg", "journal", "pause", "minimap", "coords", "mp", "clock", "chat", "pets", "creative",
            "use", "block", "dodge", "hotbar", "act", "stats", "spells", "power", "target")     # v0.4.1: yön çubuğu dışında hepsi
BASE_SIZE = {"joy": 0.34, "act": 0.27, "use": 0.185, "block": 0.155, "dodge": 0.155, "power": 0.14,
             "target": 0.12,
             "build": 0.135, "bag": 0.135}       # ekran yüksekliğinin kesri (kare/yuvarlak)
BOX_SIZE = {"msg": (0.95, 0.14), "equip": (0.25, 0.085), "journal": (0.25, 0.085), "pause": (0.085, 0.085),
            "minimap": (0.3, 0.3), "coords": (0.27, 0.058), "mp": (0.5, 0.075), "clock": (0.34, 0.105),
            "chat": (0.1, 0.1), "pets": (0.1, 0.1), "creative": (0.1, 0.1),
            "spells": (0.6, 0.15)}                                   # v1.1.0 büyü çubuğu   # (genişlik, yükseklik), yükseklik biriminde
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
    put("power", W - 0.13 * h, 0.41 * h + lift)                   # v1.1.0 Güçlü saldırı ve Hedef
    put("target", W - 0.20 * h, 0.555 * h + lift)
    put("joy", 0.21 * h, 0.21 * h + lift)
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
    cw, ch = BOX_SIZE["clock"][0] * h, BOX_SIZE["clock"][1] * h
    put("clock", W - m - mm - 0.012 * h - cw / 2, H - m - bh - 0.012 * h - ch / 2)
    put("mp", m + BOX_SIZE["mp"][0] * h / 2, H - 0.43 * h)
    put("msg", W / 2, 0.66 * h)
    put("pets", m + 0.065 * h, H - 0.545 * h)
    put("creative", x - 0.17 * h, H - m - 0.05 * h)     # üst sırada, sohbet düğmesinin solunda
    from ui.build import bar_base                       # v1.0.0: inşa çubuğu düzenlenebilir (yer + boyut)
    put("buildbar", W / 2.0, 0.012 * h + bar_base(W, H)[1] / 2.0)
    put("stats", m + 0.26 * 0.65 * h, H - m - 0.1275 * 0.65 * h)
    put("spells", 0.13 * h + 0.3 * h, 0.47 * h + lift)            # v1.1.0: yön çubuğunun üstü
    if left:                                   # sol el: yatay ayna (yalnızca alt kontroller)
        for k in ("act", "use", "block", "dodge", "joy", "power", "target"):
            L[k][0] = 1 - L[k][0]
    return L


# ---------------------------------------------------------------------- durum satırları
class StatIcons(Widget):
    """Kalp / but / damla / şimşek satırları (10'ar ikon, yarım değerler) ve sıcaklık çubuğu."""
    ROWS = ("health", "hunger", "thirst", "stamina")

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
        v = {"health": p.health / max(1.0, getattr(p, "max_health", 100.0)), "hunger": p.hunger / 100.0,
             "thirst": p.thirst / 100.0, "stamina": h.stamina / 100.0}
        q = {k: round(max(0.0, min(1.0, x)) * 20) for k, x in v.items()}
        t = round(h.body_temp, 1)
        if q != getattr(self, "_q", None) or t != self.temp:
            self._q = q
            self.temp = t
            self._draw()

    def _draw(self, *a):
        self.canvas.before.clear()
        q = getattr(self, "_q", {k: 20 for k in self.ROWS})
        rows = len(self.ROWS) + 1
        rh = self.height / rows
        s = min(rh * 0.92, self.width / 10.6)
        mode = getattr(self, "mode", "icons")
        cols = {"health": (0.86, 0.2, 0.22), "hunger": (0.92, 0.55, 0.18), "thirst": (0.25, 0.55, 0.95),
                "stamina": (0.95, 0.8, 0.2)}
        with self.canvas.before:
            for r, key in enumerate(self.ROWS):
                tex = self.sp.hud[key]
                y = self.top - (r + 1) * rh + (rh - s) / 2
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
                    if full:
                        Color(1, 1, 1, 1)
                        Rectangle(texture=tex, pos=(x, y), size=(s, s))
                    elif half:
                        u, v = tex.uvpos
                        uw, vh = tex.uvsize
                        Color(1, 1, 1, 1)
                        Rectangle(texture=tex, pos=(x, y), size=(s / 2, s),
                                  tex_coords=(u, v, u + uw / 2, v, u + uw / 2, v + vh, u, v + vh))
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
        if self._t < 0.35:
            return
        self._t = 0
        w = g.world
        R = self.R
        n = R * 2 + 1
        ptx, pty = int(p.x // 32), int(p.y // 32)
        buf = self._buf
        mask = self._mask
        cols = MAP_COLORS
        i = 0
        tile_at = w.tile_at
        tobj, floors, objs = w.tile_obj, w.floors, w.objects
        from game.nature import TREE_KINDS
        from game.world import STRUCTURES
        tiles = getattr(w, "chunks", {})
        for yy in range(n):
            ty = pty - R + yy
            for xx in range(n):
                if mask[i // 4]:
                    tx = ptx - R + xx
                    if (tx >> 4, ty >> 4) in tiles or (tx, ty) in w.tile_over:
                        c = cols.get(tile_at(tx, ty), (60, 60, 60))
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
        def dot(tx, ty, c):
            xx, yy = tx - ptx + R, ty - pty + R
            if 0 <= xx < n and 0 <= yy < n and mask[yy * n + xx]:
                j = (yy * n + xx) * 4
                buf[j] = c[0]; buf[j + 1] = c[1]; buf[j + 2] = c[2]
        for a in g.animals.animals:
            if a.alive and getattr(a, "spec", {}).get("ai") in ("hunter", "predator"):
                dot(int(a.x // 32), int(a.y // 32), (220, 50, 40))
        for b in getattr(g, "bosses", []):
            dot(int(b.x // 32), int(b.y // 32), (255, 30, 200))
        for rp in getattr(g, "remote_players", {}).values():
            dot(int(rp.x // 32), int(rp.y // 32), (90, 180, 255))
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
            self._c_base = Color(1, 1, 1, 0.8)
            self.base = Rectangle(source=ui_path("ui_joy_base"))
            self._arrows_c = Color(0.9, 0.86, 0.74, 0.75)
            self._tri = [Triangle() for _ in range(4)]
            self._c_knob = Color(1, 1, 1, 0.95)
            self.knob = Rectangle(source=ui_path("ui_round"))

    @property
    def radius(self):
        return self.base_r

    def _home(self):
        from kivy.core.window import Window
        return self.home_frac[0] * Window.width, self.home_frac[1] * Window.height

    def _place(self, cx, cy):
        super()._place(cx, cy)
        r = self.radius
        a, b = r * 0.72, r * 0.16
        pts = [((0, 1)), ((0, -1)), ((1, 0)), ((-1, 0))]
        for t, (dx, dy) in zip(self._tri, pts):
            tipx, tipy = cx + dx * (a + b), cy + dy * (a + b)
            bx, by = cx + dx * a, cy + dy * a
            px, py = -dy * b, dx * b
            t.points = (tipx, tipy, bx + px, by + py, bx - px, by - py)

    def _knob(self, x, y):
        k = self.radius * 0.46
        self.knob.pos = (x - k, y - k)
        self.knob.size = (2 * k, 2 * k)


class DirButtons(Widget):
    """v1.1.1 dokunmatik yön tuşları (Ayarlar > Kontroller: Joystick yerine). Joystick'in yerini ve boyutunu
    kullanır (Tuş yerleşiminde "Joystick" taşınınca bu da taşınır). Dört ayrı tuş: basılan tuşun yönü; parmak iki
    tuş arasına kayarsa çapraz (8 yön). Çıkış: vec = (x, y) her biri -1, 0 ya da 1 (çaprazda normalize)."""

    DIRS = (("up", 0, 1), ("down", 0, -1), ("left", -1, 0), ("right", 1, 0))

    def __init__(self, **kw):
        super().__init__(size_hint=(None, None), **kw)
        self.home_frac = (0.15, 0.2)
        self.base_r = dp(56)
        self.vec = (0.0, 0.0)
        self._touch = None
        self._rects, self._cols, self._tris = {}, {}, {}
        with self.canvas:
            for name, dx, dy in self.DIRS:
                self._cols[name] = Color(1, 1, 1, 0.85)
                self._rects[name] = Rectangle(source=ui_path("ui_square"))
            Color(0.95, 0.9, 0.78, 0.95)
            for name, dx, dy in self.DIRS:
                self._tris[name] = Triangle()

    def place(self, W, H):
        cx, cy = self.home_frac[0] * W, self.home_frac[1] * H
        r = self.base_r
        cx = max(r * 1.1, cx)
        cy = max(r * 1.1, cy)
        self.size = (2.4 * r, 2.4 * r)
        self.center = (cx, cy)
        k = r * 0.72                                    # tuş kenarı
        for name, dx, dy in self.DIRS:
            bx, by = cx + dx * r * 0.78, cy + dy * r * 0.78
            self._rects[name].pos = (bx - k / 2, by - k / 2)
            self._rects[name].size = (k, k)
            a = k * 0.26
            if dx == 0:
                pts = (bx, by + dy * a, bx - a, by - dy * a * 0.6, bx + a, by - dy * a * 0.6)
            else:
                pts = (bx + dx * a, by, bx - dx * a * 0.6, by - a, bx - dx * a * 0.6, by + a)
            self._tris[name].points = pts

    def _set(self, x, y):
        cx, cy = self.center
        dx, dy = x - cx, y - cy
        r = self.base_r
        if dx * dx + dy * dy < (r * 0.25) ** 2:
            vx = vy = 0.0
        else:
            import math
            ang = math.atan2(dy, dx)
            octant = int(round(ang / (math.pi / 4))) % 8      # 8 yön
            vx, vy = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))[octant]
            if vx and vy:
                vx, vy = vx * 0.7071, vy * 0.7071
        self.vec = (vx, vy)
        for name, ddx, ddy in self.DIRS:
            on = (ddx and vx * ddx > 0) or (ddy and vy * ddy > 0)
            self._cols[name].rgba = (1, 0.92, 0.6, 1) if on else (1, 1, 1, 0.85)

    def on_touch_down(self, t):
        if self.disabled or self.opacity == 0 or not self.collide_point(*t.pos):
            return False
        self._touch = t.uid
        self._set(*t.pos)
        return True

    def on_touch_move(self, t):
        if t.uid != self._touch:
            return False
        self._set(*t.pos)
        return True

    def on_touch_up(self, t):
        if t.uid != self._touch:
            return False
        self._touch = None
        self._set(*self.center)
        return True

    def reset(self):
        self._touch = None
        if self.width:
            self._set(*self.center)
        else:
            self.vec = (0.0, 0.0)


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
        self.marks = {}
        for k, w in widgets.items():
            m = Widget(size_hint=(None, None))
            c, ln = outline_rect(m, (1, 0.85, 0.3, 0.9))
            self.marks[k] = (m, c)
            self.add_widget(m)
        bar = BoxLayout(size_hint=(None, None), size=(dp(620), dp(52)), spacing=dp(6),
                        pos_hint={"center_x": 0.5, "center_y": 0.56})
        self.info = Label(text="Bir tuşu sürükle", size_hint=(None, None), size=(dp(560), dp(30)), bold=True,
                          pos_hint={"center_x": 0.5, "center_y": 0.66}, color=CREAM, outline_width=2,
                          outline_color=(0, 0, 0, 1))
        self.add_widget(self.info)
        for txt, fn, kind in (("Gizle/Göster", lambda *a: self._toggle_hidden(), "wood"),
                              ("Küçült", lambda *a: self._scale(0.9), "wood"),
                              ("Büyüt", lambda *a: self._scale(1.1), "wood"),
                              ("Sıfırla", lambda *a: self._reset(), "wood"),
                              ("Kaydet", lambda *a: self._done(True), "green"),
                              ("Vazgeç", lambda *a: self._done(False), "wood")):
            b = IconButton("", txt, kind=kind)
            b.bind(on_release=fn)
            bar.add_widget(b)
        self.add_widget(bar)
        self.bar = bar
        Clock.schedule_once(lambda dt: self._sync(), 0)

    def _sync(self):
        for k, (m, c) in self.marks.items():
            w = self.widgets[k]
            if k == "joy":
                r = w.radius
                cx, cy = w._home()
                m.pos, m.size = (cx - r, cy - r), (2 * r, 2 * r)
            else:
                m.pos, m.size = w.pos, w.size
            hidden = k in self.screen.user_hidden()
            w.opacity = 0.3 if hidden else 1.0           # düzenleyicide gizli öğe soluk görünür
            c.rgba = (0.4, 1, 0.4, 1) if k == self.sel else ((1, 0.35, 0.3, 0.9) if hidden else (1, 0.85, 0.3, 0.9))
        self.info.text = ("Seçili: %s  ·  ölçek %%%d%s" % (EDIT_NAMES[self.sel], self.layout[self.sel][2] * 100,
                                                         "  ·  GİZLİ (oyunda görünmez)" if self.sel in
                                                         self.screen.user_hidden() else "")
                          if self.sel else "Bir öğeyi sürükle; seçip Büyüt/Küçült ya da Gizle/Göster")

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
        v[2] = min(1.8, max(0.6, round(v[2] * f, 2)))
        self.screen.apply_layout(self.layout)
        Clock.schedule_once(lambda dt: self._sync(), 0)

    def _toggle_hidden(self):
        if self.sel is None:
            self.info.text = "Önce gizlemek/göstermek istediğin öğeye dokun."
            return
        if self.sel not in HIDEABLE:
            self.info.text = "%s gizlenemez (oyunu oynanamaz hale getirir)." % EDIT_NAMES[self.sel]
            return
        self.screen.toggle_hidden(self.sel)
        Clock.schedule_once(lambda dt: self._sync(), 0)

    def _reset(self):
        self.layout = self.screen.default_layout()
        self.screen.apply_layout(self.layout)
        Clock.schedule_once(lambda dt: self._sync(), 0)

    def _done(self, keep):
        self.on_done(self.layout if keep else None)
