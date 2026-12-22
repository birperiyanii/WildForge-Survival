"""v1.0.0.3.7 gösterge çubukları (kullanıcı seçimi): 6 stil, varsayılan 3 (simge sırası, 10 simge, boşalanlar gri).
Ayarlar > Görünüm > Bar stili. Stiller: 1 klasik, 2 bölmeli, 3 simge sırası, 4 dikey tüpler, 5 ahşap çerçeve,
6 halkalar. Çizimler arayuz-secim/bar-tasarim/gen.py ile aynı (7×7 simgeler, renkler)."""

import math

from kivy.graphics import Color, Rectangle, Line, Ellipse
from kivy.graphics.texture import Texture
from kivy.metrics import dp

BAR_STYLES = [(1, "Klasik"), (2, "Bölmeli"), (3, "Simge sırası"), (4, "Dikey tüpler"), (5, "Ahşap çerçeve"),
              (6, "Halkalar")]
DEFAULT_STYLE = 3

IC = {
    "health": [".XX.XX.", "XXXXXXX", "XXXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..", "...X..."],
    "hunger": ["....XX.", "...XXXX", "..XXXXX", ".XXXXX.", "XXXX...", ".XX....", "X.X...."],
    "thirst": ["...X...", "..XXX..", ".XXXXX.", ".XXXXX.", "XXXXXXX", "XXXXXXX", ".XXXXX."],
    "stamina": ["....XX.", "...XX..", "..XX...", ".XXXXX.", "...XX..", "..XX...", ".XX...."],
    "mana": ["...X...", "..XXX..", ".XXXXX.", "XXXXXXX", ".XXXXX.", "..XXX..", "...X..."],
    "temp": ["...X...", "..X.X..", "..XXX..", "..XXX..", ".XXXXX.", ".XXXXX.", "..XXX.."],
    "air": ["..XXX..", ".X...X.", "X.....X", "X.....X", "X.....X", ".X...X.", "..XXX.."],   # hava baloncuğu
}
COL = {"health": ((222, 52, 60), (255, 120, 120), (120, 20, 30)),
       "hunger": ((214, 128, 52), (255, 190, 110), (120, 60, 20)),
       "thirst": ((52, 140, 230), (130, 200, 255), (20, 60, 120)),
       "stamina": ((240, 200, 40), (255, 240, 140), (140, 100, 10)),
       "mana": ((150, 80, 230), (210, 160, 255), (70, 30, 120)),
       "temp": ((120, 200, 120), (190, 240, 190), (40, 100, 40)),
       "air": ((150, 215, 255), (235, 250, 255), (40, 90, 140))}
FR = (58, 50, 52)
EMPTY = (70, 70, 80)
TRACK = (50, 50, 60)
_TEX = {}


def _f(c, a=1.0):
    return (c[0] / 255.0, c[1] / 255.0, c[2] / 255.0, a)


HUD37 = ("health", "hunger", "thirst", "stamina", "mana", "air")


def _hud37(key, empty):
    """v1.0.0.3.7 (kullanıcı seçimi): 11×11 elle çizilmiş, kalın koyu hatlı simgeler (can, but, damla, şimşek,
    yıldız, hava baloncuğu) assets/hud37/*.png."""
    import os
    from kivy.core.image import Image as CoreImage
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    p = os.path.join(root, "assets", "hud37", key + ("_empty" if empty else "") + ".png")
    if not os.path.exists(p):
        return None
    tex = CoreImage(p).texture
    tex.mag_filter = tex.min_filter = "nearest"
    return tex


def icon_texture(key, empty=False, col=None):
    """7×7 simge + 1 piksel koyu hat (9×9), en yakın komşu süzgeçli doku."""
    ck = (key, empty, col)
    if ck in _TEX:
        return _TEX[ck]
    if key in HUD37 and not col:
        tex = _hud37(key, empty)
        if tex is not None:
            _TEX[ck] = tex
            return tex
    m = IC[key]
    base, hi, _dk = COL[key]
    if col:
        base = col
    px = [[(0, 0, 0, 0)] * 9 for _ in range(9)]

    def inside(i, j):
        return 0 <= j < 7 and 0 <= i < 7 and m[j][i] == "X"
    for j in range(-1, 8):
        for i in range(-1, 8):
            if inside(i, j):
                px[j + 1][i + 1] = (EMPTY if empty else base) + (255,)
            elif any(inside(i + a, j + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[j + 1][i + 1] = FR + (255,)
    if not empty:
        hx, hy = (4, 0) if key == "stamina" else ((2, 2) if key == "air" else (2, 1))
        px[hy + 1][hx + 1] = hi + (255,)
    buf = bytearray()
    for row in reversed(px):                      # Kivy dokuları aşağıdan yukarı
        for p in row:
            buf += bytes(p)
    tex = Texture.create(size=(9, 9), colorfmt="rgba")
    tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    tex.mag_filter = tex.min_filter = "nearest"
    _TEX[ck] = tex
    return tex


def temp_color(t):
    return (90, 150, 255) if t < 35.6 else ((255, 115, 50) if t > 38.3 else (120, 200, 120))


def _cols(key, col):
    base, hi, dk = COL[key]
    if col:
        base = tuple(col)
        hi = tuple(min(255, c + 70) for c in base)
        dk = tuple(c // 2 for c in base)
    return base, hi, dk


def draw_row(key, style, v, x, y, w, h, col=None):
    """Yatay stiller (1, 2, 3, 5) için bir satır; çağıran `with canvas:` içinde çağırır.
    Stil 3'te simge satırın kendisidir; 1, 2, 5'te satırın solunda simge, sağında çubuk."""
    v = max(0.0, min(1.0, v))
    base, hi, dk = _cols(key, col)
    if style == 3:
        s = min(h, w / 10.6)
        full = int(round(v * 10))
        for i in range(10):
            Color(1, 1, 1, 1)
            Rectangle(texture=icon_texture(key, empty=i >= full, col=col),
                      pos=(x + i * s * 1.06, y + (h - s) / 2.0), size=(s, s))
        return x + 10 * s * 1.06
    s = h
    Color(1, 1, 1, 1)
    if style == 5:
        Color(*_f(FR))
        Ellipse(pos=(x - dp(1), y - dp(1)), size=(s + dp(2), s + dp(2)))
        Color(*_f((120, 72, 40)))
        Ellipse(pos=(x, y), size=(s, s))
        Color(1, 1, 1, 1)
        Rectangle(texture=icon_texture(key, col=col), pos=(x + s * 0.12, y + s * 0.12), size=(s * 0.76, s * 0.76))
    else:
        Rectangle(texture=icon_texture(key, col=col), pos=(x, y), size=(s, s))
    bx = x + s * 1.2
    bw = max(1.0, w - s * 1.2)
    bh = s * 0.7
    by = y + (s - bh) / 2.0
    if style == 2:
        gap = dp(2)
        sw = (bw - 9 * gap) / 10.0
        on = int(round(v * 10))
        for i in range(10):
            sx = bx + i * (sw + gap)
            Color(*_f(FR))
            Rectangle(pos=(sx, by), size=(sw, bh))
            Color(*_f(base if i < on else TRACK))
            Rectangle(pos=(sx + dp(1.5), by + dp(1.5)), size=(sw - dp(3), bh - dp(3)))
            if i < on:
                Color(*_f(hi))
                Rectangle(pos=(sx + dp(1.5), by + bh - dp(3.5)), size=(sw - dp(3), dp(2)))
        return bx + bw
    if style == 5:
        wood, woodl = (120, 72, 40), (170, 110, 60)
        Color(*_f(FR))
        Rectangle(pos=(bx, by), size=(bw, bh))
        Color(*_f(wood))
        Rectangle(pos=(bx + dp(1.5), by + dp(1.5)), size=(bw - dp(3), bh - dp(3)))
        Color(*_f(woodl))
        Rectangle(pos=(bx + dp(1.5), by + bh - dp(3)), size=(bw - dp(3), dp(1.5)))
        Color(*_f((40, 30, 25)))
        Rectangle(pos=(bx + dp(4), by + dp(4)), size=(bw - dp(8), bh - dp(8)))
        Color(*_f(base))
        Rectangle(pos=(bx + dp(4), by + dp(4)), size=((bw - dp(8)) * v, bh - dp(8)))
        Color(*_f(hi))
        Rectangle(pos=(bx + dp(4), by + bh - dp(5.5)), size=((bw - dp(8)) * v, dp(1.5)))
        return bx + bw
    Color(*_f(FR))
    Rectangle(pos=(bx, by), size=(bw, bh))
    Color(*_f(TRACK))
    Rectangle(pos=(bx + dp(2), by + dp(2)), size=(bw - dp(4), bh - dp(4)))
    fw = (bw - dp(4)) * v
    Color(*_f(base))
    Rectangle(pos=(bx + dp(2), by + dp(2)), size=(fw, bh - dp(4)))
    Color(*_f(hi))
    Rectangle(pos=(bx + dp(2), by + bh - dp(4.5)), size=(fw, dp(2)))
    Color(*_f(dk))
    Rectangle(pos=(bx + dp(2), by + dp(2)), size=(fw, dp(1.5)))
    return bx + bw


def draw_group(keys, style, vals, cols, x, y, w, h):
    """Dikey tüpler (4) ve halkalar (6): göstergeler yan yana."""
    n = len(keys)
    cw = w / float(max(1, n))
    for i, k in enumerate(keys):
        base, hi, dk = _cols(k, cols.get(k))
        v = max(0.0, min(1.0, vals.get(k, 1.0)))
        cx = x + cw * i + cw / 2.0
        if style == 4:
            ic = min(cw * 0.7, h * 0.3)
            tw = min(cw * 0.5, dp(14))
            th = h - ic - dp(3)
            tx, ty = cx - tw / 2.0, y + ic + dp(3)
            Color(*_f(FR))
            Rectangle(pos=(tx, ty), size=(tw, th))
            Color(*_f(TRACK))
            Rectangle(pos=(tx + dp(2), ty + dp(2)), size=(tw - dp(4), th - dp(4)))
            Color(*_f(base))
            Rectangle(pos=(tx + dp(2), ty + dp(2)), size=(tw - dp(4), (th - dp(4)) * v))
            Color(*_f(hi))
            Rectangle(pos=(tx + dp(3), ty + dp(2)), size=(dp(2), (th - dp(4)) * v))
            Color(1, 1, 1, 1)
            Rectangle(texture=icon_texture(k, col=cols.get(k)), pos=(cx - ic / 2.0, y), size=(ic, ic))
        else:
            r = min(cw, h) / 2.0 - dp(2)
            cy = y + h / 2.0
            Color(*_f((55, 55, 65)))
            Line(circle=(cx, cy, r - dp(2)), width=dp(2.5))
            if v > 0.001:
                Color(*_f(base))
                Line(circle=(cx, cy, r - dp(2), 0, 360 * v), width=dp(2.5))
            ic = r * 0.95
            Color(1, 1, 1, 1)
            Rectangle(texture=icon_texture(k, col=cols.get(k)), pos=(cx - ic / 2.0, cy - ic / 2.0), size=(ic, ic))


def stat_texture(key):
    """Bir değerin (can, açlık, susuzluk, enerji, mana, hava) v1.0.0.3.7 simgesi; Peritick temasında None (özgün)."""
    try:
        from ui.theme import PAL
        if PAL.get("peritick"):
            return None
    except Exception:
        pass
    return icon_texture(key) if key in HUD37 else None
