"""1.0.0.4.4 Acımasız hayaletin ekranı: süzülen saydam gövde, "Hayalet" yazısı, sade düğmeler, geçitte İn / Çık."""
import math

from kivy.graphics import BorderImage, Color
from kivy.uix.label import Label
from kivy.uix.widget import Widget

KEEP = ("joy", "run", "pause", "minimap", "coords", "clock", "msg", "caps", "fps")
WINDOWS = ("PauseMenu", "MapPanel", "JournalPanel", "ModeCard", "SettingsPanel", "SettingsScreen", "ConfirmBox", "HistoryPanel",
           "CalendarPanel", "DeathPanel")


def allowed(panel):
    return type(panel).__name__ in WINDOWS


def hide(scr):
    """Hayaletin ekranında olmayan parçalar. Eylem düğmesi yalnız bir geçidin yanında görünür."""
    from ui.v1044_show import INFO, KEYS
    out = (set(KEYS) | set(INFO) | set(getattr(scr, "controls", {})) | {"creative", "buildbar"}) - set(KEEP)
    if getattr(scr, "_gate44", None):
        out.discard("act")
    return out


# ====================================================================== gövde
_C = {}


def body(sprites, look, d):
    """Oyuncunun kendi görünüşünden soluk mavi hayalet; ayaklar yerine dalgalı bir etek."""
    from ui.v1044_corpse import _rows
    from ui.v1043_look import layer
    k = (id(sprites.tex), d, repr(sorted((a, repr(b)) for a, b in look.items())))
    t = _C.get(k)
    if t is not None:
        return t
    from kivy.graphics.texture import Texture
    from game.character import player_layers
    from game.transport import SKIN_TONES, HAIR_COLORS, EYE_COLORS, CLOTH_COLORS
    parts = []
    for name, c in player_layers(look, d, 0, (SKIN_TONES, HAIR_COLORS, EYE_COLORS, CLOTH_COLORS)):
        x = sprites.tex.get(name)
        if x is not None:
            parts.append((layer(name, x, look, d), c, "eye" in name))
    if not parts:
        return None
    K = max(1, max(int(x.width) // 16 for x, _c, _e in parts))
    W, H = 16 * K, 24 * K
    lum = [-1.0] * (W * H)
    for x, c, eye in parts:
        w, h = int(x.width), int(x.height)
        px = _rows(x)
        r, g, b = (c[0], c[1], c[2]) if c else (255, 255, 255)
        for yy in range(H):
            s0 = yy * h // H * w
            for xx in range(W):
                i = (s0 + xx * w // W) * 4
                if px[i + 3] > 100:
                    v = (px[i] * r * .3 + px[i + 1] * g * .59 + px[i + 2] * b * .11) / 65025.0
                    lum[yy * W + xx] = 0.0 if eye else min(1.0, 0.44 + v * 0.85)
    out, foot = bytearray(W * H * 4), 20 * K                     # satır 0 üstte
    for yy in range(H):
        for xx in range(W):
            v = lum[yy * W + xx]
            wave = foot + (1, 2, 3, 2)[(xx // K) % 4] * K
            if yy >= 17 * K:                                     # bacaklar etekle dolar, ucu dalgalı biter
                up = lum[(17 * K - 1) * W + xx]
                v = up if v < 0 else max(v, up)
                if yy >= wave:
                    v = -1
            if v < 0:
                continue
            o = (yy * W + xx) * 4
            fade = 1.0 if yy < 14 * K else 1.0 - 0.45 * (yy - 14 * K) / (9.0 * K)
            out[o:o + 4] = bytes((int(40 + 205 * v), int(74 + 178 * v), int(128 + 127 * v), int(225 * fade)))
    t = Texture.create(size=(W, H), colorfmt="rgba")
    t.blit_buffer(b"".join(bytes(out[y * W * 4:(y + 1) * W * 4]) for y in range(H - 1, -1, -1)), colorfmt="rgba", bufferfmt="ubyte")
    t.min_filter = t.mag_filter = "nearest"
    if len(_C) > 40:
        _C.clear()
    _C[k] = t
    return t


def draw(r, pool, p):
    g, t = r.game, r.game.play_time
    tex = body(r.sprites, getattr(g, "look", None) or {}, p.dir) or r.sprites.tex["player_%s_0" % p.dir]
    lift = round(math.sin(t * 2.2) * 1.5) * 2
    x, y, w, h = p.x - 16, p.y - p.radius + 4 + lift, 32, 48
    if p.moving:                                                   # arkada kalan soluk izler
        fx, fy = p.facing
        for i, a in ((2, 0.14), (1, 0.3)):
            pool.draw(tex, x - fx * 9 * i, y - fy * 9 * i, w, h, (1, 1, 1, a))
    pool.draw(tex, x, y, w, h, (1, 1, 1, 0.86 + 0.1 * math.sin(t * 2.2)))


# ====================================================================== ekran yazısı
class Badge(Widget):
    def __init__(self, **kw):
        from ui.pause import Icon
        from ui.sprites import ui_path
        super().__init__(size_hint=(None, None), **kw)
        with self.canvas:
            Color(1, 1, 1, 1)
            self._bg = BorderImage(source=ui_path("ui_enter_desc"), border=(12, 12, 12, 12))
        self.icon = Icon("ghost")
        self.lbl = Label(text="Hayalet", bold=True, halign="left", valign="middle", color=(0.85, 0.95, 1, 1), outline_width=1,
                         outline_color=(0.05, 0.05, 0.1, 1))
        self._wf_own_colors = True
        self.add_widget(self.icon)
        self.add_widget(self.lbl)

    def place(self, W, H, k):
        h = 0.074 * H * k
        self.size = (h * 3.7, h)
        self.pos = (W / 2.0 - self.width / 2.0, H - h - 0.022 * H)
        self._bg.pos, self._bg.size, self._bg.display_border = self.pos, self.size, [h * .2] * 4
        self.icon.size = (h * .66, h * .66)
        self.icon.pos = (self.x + h * .3, self.y + h * .17)
        self.lbl.font_size = h * .46
        self.lbl.size = self.lbl.text_size = (h * 2.6, h)
        self.lbl.pos = (self.x + h * 1.12, self.y)


def tick(scr, g):
    b, on = scr.__dict__.get("ghost_badge44"), bool(getattr(g, "ghost", False)) and scr.edit is None
    if not on:
        if b is not None and b.parent is not None:
            b.parent.remove_widget(b)
            scr._gate44 = None
            scr.apply_layout(scr.layout)
        return
    if b is None:
        b = scr.ghost_badge44 = Badge()
    if b.parent is None:
        scr.root.add_widget(b)
        scr.apply_layout(scr.layout)
    b.place(scr.root.width, scr.root.height, scr.app.settings.get("ui_scale", 1.0) / 0.9)
    from game.v1044.ghost44 import label
    q = label(g)
    if q != getattr(scr, "_gate44", None):
        scr._gate44 = q
        scr.apply_layout(scr.layout)
    if q is not None:
        from ui.i18n import t as _t
        if scr.btn_act.icon != q[1]:
            scr.btn_act.icon = q[1]
        if scr.btn_act.text != _t(q[0]):
            scr.btn_act.text = _t(q[0])


# ====================================================================== duraklat menüsü
def pause(menu):
    """Oyuncuya ait pencereler soluk ve kapalı; kaydedilecek bir şey yok."""
    off = [getattr(menu, n, None) for n in ("btn_skills", "btn_pets", "btn_community", "btn_save", "btn_reality", "btn_cheats",
                                            "btn_invite", "btn_bt")] + list(getattr(menu, "v110_btns", {}).values())
    for b in off:
        if b is not None:
            b.disabled, b.opacity = True, 0.45
    menu.cond_lbl.text = "Hayalet"
    menu.cond_lbl.color = (0.72, 0.9, 1, 1)
    menu.btn_exit.text = menu.btn_exit.lbl.text = "Ana Menü"


# ====================================================================== kayıtlı dünya satırı
CARD_META = "Acımasız  ·  Hayalet  ·  %d gün"
