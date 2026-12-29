"""1.0.0.4.3 cam tema görselleri: assets/themes/c43_<tema>_<mod>/ui_*.png. Kenar parıltısı (sol üst ve sağ alt parlak),
iç ışıma, hafif renk kayması, yarı saydam renk tonu, yumuşak gölge ve ince gren. Bütün parçalar yuvarlak köşeli.
Boyut 96×96, köşe yarıçapı 40 px, 9 dilim kenarı 45 px (ui/v1043_glass.py ile aynı). python tools/make_v1043_glass.py"""
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ui.v1037_palette import THEMES, MODES, palette, mix, lum, glass_dir  # noqa: E402

OUT = os.path.join(ROOT, "assets", "themes")
N, R, M = 96, 40.0, 2.0
rng = np.random.default_rng(4)


def sdf(w, h, r, m=M):
    """Yuvarlak köşeli kutunun işaretli uzaklığı (içeride negatif) ve dışa bakan normal."""
    y, x = np.mgrid[0:h, 0:w] + 0.5
    cx, cy = w / 2.0, h / 2.0
    qx, qy = np.abs(x - cx) - (cx - m - r), np.abs(y - cy) - (cy - m - r)
    ox, oy = np.maximum(qx, 0), np.maximum(qy, 0)
    d = np.hypot(ox, oy) + np.minimum(np.maximum(qx, qy), 0) - r
    nx = np.where((qx > 0) | (qx >= qy), np.maximum(qx, 0.001), 0) * np.sign(x - cx)
    ny = np.where((qy > 0) | (qy > qx), np.maximum(qy, 0.001), 0) * np.sign(y - cy)
    ln = np.maximum(np.hypot(nx, ny), 1e-6)
    return d, nx / ln, ny / ln


def over(base, col, a):
    """base (h,w,4 float 0..1, düz alfa) üstüne renk."""
    a = np.clip(a, 0, 1)
    ba = base[..., 3]
    oa = a + ba * (1 - a)
    for c in range(3):
        v = col[c] if np.isscalar(col[c]) or isinstance(col[c], float) else col[c]
        base[..., c] = np.where(oa > 1e-6, (v * a + base[..., c] * ba * (1 - a)) / np.maximum(oa, 1e-6), 0)
    base[..., 3] = oa


def glass(w, h, r, fill, alpha, rim=0.85, glow=0.22, shade=0.0, ring=None, shadow=True, sheen=True, gradient=0.0, m=M, grain=False):
    """Bir cam parçası. fill 0..255 renk, alpha ton gücü."""
    im = np.zeros((h, w, 4))
    d, nx, ny = sdf(w, h, r, m)
    f = [c / 255.0 for c in fill]
    inside = np.clip(0.5 - d, 0, 1)
    if shadow:
        over(im, (0.0, 0.0, 0.0), np.clip(0.30 * np.exp(-np.maximum(d, 0) / 1.1), 0, 0.3) * (d > -0.5))
    yy = np.linspace(0, 1, h)[:, None] * np.ones((1, w))
    over(im, f, inside * np.clip(alpha + gradient * (yy - 0.5), 0, 1))
    if shade:                                                     # içe gömük: üstte koyu
        over(im, (0.0, 0.0, 0.0), inside * shade * np.exp(d / 7.0) * np.clip(0.55 - 0.45 * (-ny), 0, 1))
    if glow:                                                      # içe dönük yumuşak ışık
        over(im, (1.0, 1.0, 1.0), inside * glow * np.exp(d / 7.0))
    if sheen:                                                     # üstte geniş, yumuşak parlaklık
        over(im, (1.0, 1.0, 1.0), inside * 0.10 * np.clip(1 - yy * 2.2, 0, 1))
    diag = np.clip(-(nx + ny) / 1.4142, -1, 1)                    # sol üst +1, sağ alt -1 (y aşağı)
    k = 0.20 + 0.80 * np.abs(diag) ** 1.6 * np.where(diag > 0, 1.0, 0.72)
    line = np.exp(-((d + 1.6) / 1.05) ** 2)
    over(im, (1.0, 0.93, 0.86), inside * rim * 0.55 * k * np.exp(-((d + 0.9) / 0.9) ** 2))     # hafif renk kayması: dışta sıcak
    over(im, (0.80, 0.93, 1.0), inside * rim * 0.45 * k * np.exp(-((d + 2.9) / 1.1) ** 2))     # içte serin
    over(im, (1.0, 1.0, 1.0), inside * rim * k * line)
    if ring:
        over(im, [c / 255.0 for c in ring], inside * np.exp(-((d + 3.0) / 2.2) ** 2) * 0.95)
    if grain:                                                     # ince gren yalnız pencerede
        g = rng.normal(0, 1, (h // 2 + 1, w // 2 + 1)).repeat(2, 0).repeat(2, 1)[:h, :w] * 0.010
        im[..., :3] = np.clip(im[..., :3] + g[..., None], 0, 1)
    return Image.fromarray((np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8))


def hollow(w, h, r, band, fill, alpha):
    a = np.asarray(glass(w, h, r, fill, alpha)).astype(float) / 255
    d, _, _ = sdf(w, h, r)
    k = np.clip((d + band) + 0.5, 0, 1)
    a[..., 3] *= k
    im = a
    over(im, (1.0, 1.0, 1.0), 0.6 * np.exp(-((d + band) / 1.0) ** 2) * (d < 0))
    return Image.fromarray((np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8))


def build(theme, mode):
    p = palette(theme, mode, glass=True)
    g = p["glass"]
    out = {}
    B = lambda c, a, **k: glass(N, N, R, c, a, **k)               # noqa: E731
    pan, pa = g["panel"], g["pa"]
    for n in ("panel", "panel_wood", "menu_frame", "pause_frame"):
        out[n] = B(pan, pa, gradient=0.06, grain=n == "panel_wood")
    out["parchment"] = B(pan, pa * 0.55, rim=0.6)
    out["enter_frame"] = hollow(N, N, R, 14, pan, pa)
    out["panel_dark"] = B(g["sub"], g["sa"], rim=0.35, glow=0.06, shadow=False, sheen=False)
    for n in ("mode_card", "world_card", "pause_inset", "enter_desc", "menu_iconbox"):
        out[n] = B(g["sub"], g["sa"], rim=0.40, glow=0.07, shadow=False, sheen=False)
    out["mode_card_sel"] = B(mix(g["sub"], p["sel"], 0.55), min(1, g["sa"] + 0.22), rim=0.7, ring=mix(p["sel"], (255, 255, 255), 0.35),
                             shadow=False)
    out["parch_inset"] = B(g["sub"], g["sa"], rim=0.35, glow=0.05, shadow=False, sheen=False)
    out["enter_input"] = out["input"] = B(g["well"], g["wa"], rim=0.35, glow=0.03, shade=0.35, shadow=False, sheen=False)
    out["plate"] = B(pan, pa * 0.9, rim=0.7, shadow=False)
    out["pause_banner"] = B(p["banner_g"], 0.62, rim=0.8)
    for n, c, a in (("btn_wood", g["btn"], g["ba"]), ("btn", p["sel"], 0.78), ("btn_gold", p["sel"], 0.78), ("btn_red", p["red"], 0.80),
                    ("btn_sel", p["sel"], 0.82)):
        out[n] = B(c, a, rim=0.95, glow=0.20, gradient=-0.10, ring=(255, 255, 255) if n == "btn_sel" else None)
        if n != "btn_sel":
            out[n + "_down"] = B(mix(c, (0, 0, 0), 0.22), min(1, a + 0.12), rim=0.5, glow=0.05, shade=0.4, sheen=False)
    for n, c, a in (("wood", g["btn"], g["ba"]), ("green", p["sel"], 0.78), ("amber", p["sel"], 0.78), ("red", p["red"], 0.80),
                    ("blue", p["blue"], 0.80)):
        out["pbtn_" + n] = B(c, a, rim=0.95, glow=0.20, gradient=-0.10)
        out["pbtn_%s_down" % n] = B(mix(c, (0, 0, 0), 0.22), min(1, a + 0.12), rim=0.5, glow=0.05, shade=0.4, sheen=False)
        if n != "amber":
            out["plank_" + n] = B(c, a, rim=0.95, glow=0.20, gradient=-0.10)
    out["slot"] = glass(N, N, 24, g["well"], g["wa"], rim=0.42, glow=0.04, shade=0.30, shadow=False, sheen=False, m=1.5)
    out["slot_sel"] = glass(N, N, 24, mix(g["well"], p["sel"], 0.5), min(1, g["wa"] + 0.15), rim=0.6, glow=0.15,
                            ring=mix(p["sel"], (255, 255, 255), 0.4), shadow=False, m=1.5)
    out["square"] = glass(N, N, R, g["btn"], g["ba"], rim=0.95, glow=0.2, gradient=-0.1)
    D = 192
    for n, c, a, dn in (("round", g["btn"], g["ra"], 0), ("round_down", mix(g["btn"], (0, 0, 0), 0.25), g["ra"] + 0.15, 1),
                        ("round_act", p["sel"], 0.55, 0), ("round_act_down", mix(p["sel"], (0, 0, 0), 0.25), 0.7, 1)):
        out[n] = glass(D, D, D / 2.0 - 4, c, a, rim=0.95 if not dn else 0.5, glow=0.22 if not dn else 0.06, gradient=-0.08,
                       shade=0.3 if dn else 0, m=4)
    out["joy_base"] = hollow(D, D, D / 2.0 - 4, 30, g["btn"], g["ra"])
    out["minimap_ring"] = hollow(D, D, D / 2.0 - 4, 17, pan, min(1, pa + 0.1))
    out["plank_tile"] = glass(144, 48, 22, g["sub"], g["sa"], rim=0.4, shadow=False)
    out["ribbon"] = glass(240, 56, 26, p["banner_g"], 0.66, rim=0.8)
    d = os.path.join(OUT, glass_dir(theme, mode))
    os.makedirs(d, exist_ok=True)
    for n, im in out.items():
        im.save(os.path.join(d, "ui_%s.png" % n), optimize=True)
    return len(out)


if __name__ == "__main__":
    k = 0
    for t, _n in THEMES:
        for m, _m in MODES:
            k += build(t, m)
    print(k, "görsel")
