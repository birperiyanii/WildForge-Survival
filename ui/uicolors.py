"""v1.0.0.3.8 tema renkleri: koddan çizilen (görsel dosyası olmayan) panel renkleri seçili arayüz temasına uyar.

Kullanıcı hatası (v1.0.0.3.4 cihaz testi): "Arayüzde yapılan her değişiklik Tema ve doku ayarlarına uymalı."
Temalar (assets/themes/<tema>/ui_*.png) klasik arayüz görsellerinin renk dönüşümüyle üretilir. Bu modül klasik ve
temalı görsellerin aynı piksellerini karşılaştırıp her tema için bir renk dönüşümü (3×4, en küçük kareler) çıkarır;
koddan çizilen bütün çerçeve, dolgu ve yazı renkleri `tc()` ile bu dönüşümden geçer. Klasik temada renkler aynen
kalır. Yalnız Kivy kullanır (telefonda numpy/PIL yok); sonuç tema başına bir kez hesaplanır."""

import os

from ui.sprites import SPRITE_DIR, THEME_ROOT, ui_theme

SAMPLES = ("ui_panel_wood", "ui_parchment", "ui_btn_wood", "ui_btn", "ui_btn_red", "ui_plate", "ui_pause_frame",
           "ui_pause_inset", "ui_slot", "ui_input", "ui_panel_dark")
_CACHE = {}


def _pixels(path):
    from kivy.core.image import Image as CoreImage
    tex = CoreImage(path).texture
    return tex.width, tex.height, tex.pixels


def _solve(a, b):
    """4×4 doğrusal sistem (Gauss, kısmi pivot)."""
    n = len(b)
    m = [list(a[i]) + [b[i]] for i in range(n)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        if abs(m[c][c]) < 1e-12:
            return None
        for r in range(n):
            if r != c:
                f = m[r][c] / m[c][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return [m[i][n] / m[i][i] for i in range(n)]


def fit(theme):
    """Klasik -> tema renk dönüşümü: 3 satır [kr, kg, kb, sabit] (0..1 renk uzayında). Bulunamazsa None."""
    xs, ys = [], []
    for name in SAMPLES:
        pa = os.path.join(SPRITE_DIR, name + ".png")
        pb = os.path.join(THEME_ROOT, theme, name + ".png")
        if not (os.path.exists(pa) and os.path.exists(pb)):
            continue
        try:
            wa, ha, da = _pixels(pa)
            wb, hb, db = _pixels(pb)
        except Exception:
            continue
        if (wa, ha) != (wb, hb):
            continue
        step = max(1, (wa * ha) // 900)
        for i in range(0, wa * ha, step):
            j = i * 4
            if da[j + 3] < 200 or db[j + 3] < 200:
                continue
            xs.append((da[j] / 255.0, da[j + 1] / 255.0, da[j + 2] / 255.0, 1.0))
            ys.append((db[j] / 255.0, db[j + 1] / 255.0, db[j + 2] / 255.0))
    if len(xs) < 30:
        return None
    ata = [[sum(x[i] * x[k] for x in xs) + (1e-4 if i == k else 0) for k in range(4)] for i in range(4)]
    rows = []
    for c in range(3):
        atb = [sum(x[i] * y[c] for x, y in zip(xs, ys)) for i in range(4)]
        r = _solve(ata, atb)
        if r is None:
            return None
        rows.append(r)
    return rows


def matrix(theme=None):
    theme = theme or ui_theme()
    if theme == "klasik":
        return None
    if theme not in _CACHE:
        try:
            _CACHE[theme] = fit(theme)
        except Exception:
            _CACHE[theme] = None
    return _CACHE[theme]


def tc(rgba, theme=None):
    """Klasik temaya göre yazılmış rengi (0..1, 3 ya da 4 bileşen) seçili temaya çevirir."""
    a = rgba[3] if len(rgba) > 3 else 1.0
    if theme is None:
        from ui.v1043_glass import is_glass
        if is_glass():                                     # 1.0.0.4.3 cam: koyu zemin saydam, çerçeve ışıklı ince çizgi
            v = max(rgba[0], rgba[1], rgba[2])
            return (0.05, 0.07, 0.1, 0.34 * a) if v < 0.34 else (1.0, 1.0, 1.0, (0.18 + 0.25 * v) * a)
    m = matrix(theme)
    if m is None:
        return (rgba[0], rgba[1], rgba[2], a)
    x = (rgba[0], rgba[1], rgba[2], 1.0)
    out = [max(0.0, min(1.0, sum(k * v for k, v in zip(row, x)))) for row in m]
    return (out[0], out[1], out[2], a)


def hexc(h, a=1.0):
    """'#RRGGBB' -> temaya uyan renk."""
    h = h.lstrip("#")
    return tc((int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0, a))


def is_frame_color(rgba):
    """Arayüz çerçeve/ahşap/parşömen ailesinden mi (kahve, bej, koyu sıcak tonlar)? Eşya, biyom, can/mana gibi
    anlamlı renkler ve beyaz/gri doku tonlamaları değişmez."""
    import colorsys
    r, g, b = rgba[0], rgba[1], rgba[2]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    return 0.02 <= h <= 0.14 and s >= 0.18 and v <= 0.97


def tcf(rgba):
    """Yalnız çerçeve ailesindeki renkleri temaya çevirir."""
    if len(rgba) >= 3 and is_frame_color(rgba):
        return tc(rgba)
    return tuple(rgba) if len(rgba) > 3 else (rgba[0], rgba[1], rgba[2], 1.0)


_LIVE = []          # [(Color, özgün bileşenler)]: tema değişince açık ekrandaki renkler yeniden hesaplanır


def retint():
    """Ekranda duran çerçeve renklerini seçili temaya çevirir."""
    keep = []
    for ref, args in _LIVE:
        c = ref()
        if c is not None:
            c.rgba = tcf(args)
            keep.append((ref, args))
    _LIVE[:] = keep


def ThemedColor(*args, **kw):
    """kivy Color yerine kullanılır (modülde `from ui.uicolors import ThemedColor as Color`): çerçeve ailesindeki
    renkler seçili arayüz temasına uyar."""
    from kivy.graphics import Color as _C
    if len(args) in (3, 4) and not kw and all(isinstance(a, (int, float)) for a in args):
        c = _C(*tcf(args))
        if is_frame_color(args):
            import weakref
            try:
                _LIVE.append((weakref.ref(c), args))
            except TypeError:
                pass
            if len(_LIVE) > 4000:
                _LIVE[:] = [x for x in _LIVE if x[0]() is not None]
        return c
    return _C(*args, **kw)
