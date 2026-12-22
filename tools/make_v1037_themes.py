"""v1.0.0.3.7: 7 tema × 3 mod (Klasik, Gündüz, Gece) arayüz dokuları.

Her görünüm assets/themes/t37_<tema>_<mod>/ altına, oyunun klasik ui_* dokularıyla AYNI boyutta ve aynı 9 dilim
sınırlarıyla yazılır; böylece hiçbir pencerenin düzeni değişmez, yalnız tema giydirilir. İkonlar (ui_ic_*) temadan
bağımsızdır (Icons Essential, tools/make_v1037_icons.py).
Kurallar: saf siyah dış hat yok (dış hat = parçanın kendi renginin koyu tonu), yumuşak köşe, 1-2 piksel hafif gölge,
iki kademeli üst parlaklık, yumuşak kontrast; gündüz beyaz tonları, gece siyah tonları ve temanın rengini taşır.
Çalıştırma: python tools/make_v1037_themes.py"""

import os
import shutil
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ui.v1037_palette import THEMES, MODES, palette, mix, lum, theme_dir   # noqa: E402

SPR = os.path.join(ROOT, "assets", "sprites")
OUT = os.path.join(ROOT, "assets", "themes")
A = 3                                    # sanat pikseli = 3 doku pikseli (klasik dokularla aynı)


def dk(c, t):
    return mix(c, (0, 0, 0), t)


def lt(c, t):
    return mix(c, (255, 255, 255), t)


def rgba(c, a=255):
    return tuple(c[:3]) + (a,)


def canvas(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def rbox(d, box, fill, r=1):
    x0, y0, x1, y1 = box
    if x1 - x0 < 2 * r + 1 or y1 - y0 < 2 * r + 1:
        d.rectangle(box, fill=fill)
        return
    d.rectangle((x0 + r, y0, x1 - r, y1), fill=fill)
    d.rectangle((x0, y0 + r, x1, y1 - r), fill=fill)


def button(w, h, fill, ol=None, down=False, shadow=True, r=1, sel_ring=None):
    """Kabartmalı düğme: dış hat (kendi renginin koyusu), dolgu, alt koyu şerit, iki kademeli üst parlaklık,
    hafif gölge. Basılıyken parlaklık söner, yüz bir piksel aşağı iner."""
    im = canvas(w, h)
    d = ImageDraw.Draw(im)
    ol = ol or dk(fill, 0.5)
    b = 1 if shadow else 0
    if shadow:
        rbox(d, (1, 1, w - 1, h - 1), rgba((0, 0, 0), 60), r)
    x0, y0, x1, y1 = 0, 0, w - 1 - b, h - 1 - b
    if down:
        y0 += 1
    rbox(d, (x0, y0, x1, y1), rgba(ol), r)
    rbox(d, (x0 + 1, y0 + 1, x1 - 1, y1 - 1), rgba(dk(fill, 0.18 if not down else 0.1)), max(0, r - 1))
    if down:
        d.rectangle((x0 + 1, y0 + 2, x1 - 1, y1 - 1), fill=rgba(dk(fill, 0.08)))
    else:
        d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 3), fill=rgba(fill))
        d.line((x0 + 2, y0 + 1, x1 - 2, y0 + 1), fill=rgba(lt(fill, 0.35)))
        if y1 - y0 > 6:
            d.line((x0 + 2, y0 + 2, x1 - 2, y0 + 2), fill=rgba(lt(fill, 0.15)))
    if sel_ring:
        rbox(d, (x0, y0, x1, y1), None, r)
        d.rectangle((x0, y0, x1, y1), outline=rgba(sel_ring))
    return im


def panel(w, h, p, inner=None, band=3, banner=False, hollow=False):
    """Pencere: dış hat, temalı çerçeve (üst parlaklık, alt gölge), iç kenar çizgisi, iç zemin."""
    im = canvas(w, h)
    d = ImageDraw.Draw(im)
    fr, ol = p["fr"], p["ol"]
    inner = inner or p["inner"]
    rbox(d, (1, 1, w - 1, h - 1), rgba((0, 0, 0), 55), 1)
    rbox(d, (0, 0, w - 2, h - 2), rgba(ol), 1)
    d.rectangle((1, 1, w - 3, h - 3), fill=rgba(fr))
    d.line((2, 1, w - 4, 1), fill=rgba(lt(fr, 0.3)))
    d.line((1, 2, 1, h - 4), fill=rgba(lt(fr, 0.15)))
    d.line((2, h - 3, w - 4, h - 3), fill=rgba(dk(fr, 0.22)))
    d.line((w - 3, 2, w - 3, h - 4), fill=rgba(dk(fr, 0.12)))
    ix0, iy0, ix1, iy1 = band, band, w - 2 - band, h - 2 - band
    if hollow:
        d.rectangle((ix0, iy0, ix1, iy1), fill=(0, 0, 0, 0))
        d.rectangle((ix0, iy0, ix1, iy1), outline=rgba(mix(fr, ol, 0.6)))
        return im
    d.rectangle((ix0, iy0, ix1, iy1), fill=rgba(mix(inner, ol, 0.45)))
    d.rectangle((ix0 + 1, iy0 + 1, ix1 - 1, iy1 - 1), fill=rgba(inner))
    d.line((ix0 + 1, iy0 + 1, ix1 - 1, iy0 + 1), fill=rgba(dk(inner, 0.12) if lum(inner) > 128 else dk(inner, 0.25)))
    return im


def box(w, h, p, fill=None, edge=None, ring=None):
    """Panel içindeki alt kutu (kart, yazı kutusu, plaka): yumuşak kenarlı, iç'ten bir ton farklı."""
    im = canvas(w, h)
    d = ImageDraw.Draw(im)
    fill = fill or p["sub"]
    edge = edge or mix(fill, p["ol"], 0.55)
    rbox(d, (0, 0, w - 1, h - 1), rgba(edge), 1)
    d.rectangle((1, 1, w - 2, h - 2), fill=rgba(fill))
    d.line((2, 1, w - 3, 1), fill=rgba(dk(fill, 0.1) if lum(fill) > 128 else lt(fill, 0.08)))
    if ring:
        d.rectangle((0, 0, w - 1, h - 1), outline=rgba(ring))
        d.rectangle((1, 1, w - 2, h - 2), outline=rgba(lt(ring, 0.3)))
    return im


def slot(w, h, p, sel=False):
    """Eşya yuvası: içe gömük (üst-sol koyu, alt-sağ açık)."""
    im = canvas(w, h)
    d = ImageDraw.Draw(im)
    base = dk(p["sub"], 0.1) if lum(p["sub"]) > 128 else lt(p["sub"], 0.04)
    edge = p["sel"] if sel else mix(base, p["ol"], 0.6)
    rbox(d, (0, 0, w - 1, h - 1), rgba(edge), 1)
    d.rectangle((1, 1, w - 2, h - 2), fill=rgba(base))
    d.line((1, 1, w - 2, 1), fill=rgba(dk(base, 0.25)))
    d.line((1, 1, 1, h - 2), fill=rgba(dk(base, 0.25)))
    d.line((2, h - 2, w - 2, h - 2), fill=rgba(lt(base, 0.18)))
    d.line((w - 2, 2, w - 2, h - 2), fill=rgba(lt(base, 0.18)))
    if sel:
        d.rectangle((1, 1, w - 2, h - 2), outline=rgba(lt(p["sel"], 0.35)))
    return im


def disc(n, fill, ol, down=False, alpha=255, ring_only=False, ring_w=3, knobs=None):
    im = canvas(n, n)
    d = ImageDraw.Draw(im)
    d.ellipse((1, 2, n - 1, n - 1), fill=rgba((0, 0, 0), 55))
    o = 1 if down else 0
    d.ellipse((0, o, n - 2, n - 2 + o), fill=rgba(ol, alpha))
    if ring_only:
        d.ellipse((1, 1 + o, n - 3, n - 3 + o), fill=rgba(fill, alpha))
        d.arc((1, 1 + o, n - 3, n - 3 + o), 200, 320, fill=rgba(lt(fill, 0.3), alpha))
        d.ellipse((ring_w, ring_w + o, n - 2 - ring_w, n - 2 - ring_w + o), fill=rgba(ol, alpha))
        d.ellipse((ring_w + 1, ring_w + 1 + o, n - 3 - ring_w, n - 3 - ring_w + o), fill=(0, 0, 0, 0))
    else:
        d.ellipse((1, 1 + o, n - 3, n - 3 + o), fill=rgba(dk(fill, 0.18), alpha))
        d.ellipse((1, 1 + o, n - 3, n - 5 + o), fill=rgba(dk(fill, 0.08) if down else fill, alpha))
        if not down:
            d.arc((2, 2, n - 4, n - 5), 195, 335, fill=rgba(lt(fill, 0.38), alpha))
    if knobs:
        c = n // 2 - 1
        for kx, ky in ((c, 1), (c, n - 4), (1, c), (n - 4, c)):
            d.ellipse((kx - 2, ky - 2 + o, kx + 3, ky + 3 + o), fill=rgba(dk(knobs, 0.4)))
            d.ellipse((kx - 1, ky - 1 + o, kx + 2, ky + 2 + o), fill=rgba(knobs))
    return im


def ribbon(w, h, p):
    im = canvas(w, h)
    d = ImageDraw.Draw(im)
    c = p["btn"]
    tail = dk(c, 0.2)
    d.polygon([(0, 2), (5, 2), (5, h - 2), (0, h - 2), (3, h // 2)], fill=rgba(tail))
    d.polygon([(w - 1, 2), (w - 6, 2), (w - 6, h - 2), (w - 1, h - 2), (w - 4, h // 2)], fill=rgba(tail))
    im.alpha_composite(button(w - 8, h - 1, c, shadow=True), (4, 0))
    return im


def plank_tile(w, h, p):
    return button(w, h, p["btn"], r=1)


def build_one(theme, mode):
    p = palette(theme, mode)
    out = {}
    B = lambda n: (48 // A, 48 // A)                                    # noqa: E731
    w16 = 16
    # düğmeler (48×48, sınır 12)
    for name, c in (("btn", p["green"]), ("btn_gold", p["gold"]), ("btn_red", p["red"]), ("btn_wood", p["btn"])):
        out["ui_" + name] = button(w16, w16, c)
        out["ui_" + name + "_down"] = button(w16, w16, c, down=True)
    out["ui_btn_down"] = button(w16, w16, p["green"], down=True)
    out["ui_btn_sel"] = button(w16, w16, p["sel"], sel_ring=lt(p["sel"], 0.45))
    for name, c in (("amber", p["gold"]), ("blue", p["blue"]), ("green", p["green"]), ("red", p["red"]),
                    ("wood", p["btn"])):
        out["ui_pbtn_" + name] = button(w16, w16, c)
        out["ui_pbtn_" + name + "_down"] = button(w16, w16, c, down=True)
    out["ui_square"] = button(22, 22, p["btn"])
    # pencereler (72×72, sınır 24) ve çerçeveler
    out["ui_panel"] = panel(24, 24, p)
    out["ui_panel_wood"] = panel(24, 24, p)
    out["ui_panel_dark"] = panel(24, 24, p, inner=p["sub"])
    out["ui_pause_frame"] = panel(24, 24, p)
    out["ui_menu_frame"] = panel(24, 24, p, band=2)
    out["ui_enter_frame"] = panel(32, 32, p, band=3, hollow=True)
    out["ui_parchment"] = box(32, 32, p, fill=p["inner"])
    # alt kutular
    for name in ("ui_mode_card", "ui_world_card", "ui_menu_iconbox", "ui_enter_desc", "ui_enter_input",
                 "ui_input", "ui_plate"):
        sz = Image.open(os.path.join(SPR, name + ".png")).size
        out[name] = box(sz[0] // A, sz[1] // A, p)
    out["ui_mode_card_sel"] = box(16, 16, p, fill=mix(p["sub"], p["sel"], 0.18), ring=p["sel"])
    out["ui_parch_inset"] = box(16, 8, p)
    out["ui_pause_inset"] = box(12, 12, p)
    out["ui_pause_banner"] = box(16, 16, p, fill=p["banner"], edge=p["ol"])
    out["ui_ribbon"] = ribbon(40, 9, p)
    # tahtalar (72×60, sınır 15/18)
    for name, c in (("wood", p["btn"]), ("green", p["green"]), ("blue", p["blue"]), ("red", p["red"])):
        out["ui_plank_" + name] = button(24, 20, c)
    # v1.0.0.3.7 (kullanıcı): Yeni Dünya / Kayıtlı Dünyalar zemini tuğla gibi görünmesin: düz, dikişsiz iç renk
    out["ui_plank_tile"] = Image.new("RGBA", (48, 16), tuple(p["inner"][:3]) + (255,))
    # yuvalar
    out["ui_slot"] = slot(18, 18, p)
    out["ui_slot_sel"] = slot(18, 18, p, sel=True)
    # yuvarlak ekran düğmeleri (ana eylem her modda kendi rengini korur: temanın seçili rengi)
    out["ui_round"] = disc(32, p["btn"], p["ol"])
    out["ui_round_down"] = disc(32, p["btn"], p["ol"], down=True)
    act = p["sel"]
    out["ui_round_act"] = disc(40, act, dk(act, 0.45))
    out["ui_round_act_down"] = disc(40, act, dk(act, 0.45), down=True)
    out["ui_joy_base"] = disc(40, p["fr"], p["ol"], alpha=170, ring_only=True, ring_w=4)
    out["ui_minimap_ring"] = disc(64, p["fr"], p["ol"], ring_only=True, ring_w=5, knobs=p["btn"])
    return out


def build_all(only=None):
    n = 0
    for th, _ in THEMES:
        if th == "peritick":                       # özgün arayüz: doku üretilmez
            continue
        for md, _ in MODES:
            if only and (th, md) not in only:
                continue
            d = os.path.join(OUT, theme_dir(th, md))
            if os.path.isdir(d):
                shutil.rmtree(d)
            os.makedirs(d)
            for name, art in build_one(th, md).items():
                ref = Image.open(os.path.join(SPR, name + ".png")).size
                img = art.resize((art.width * A, art.height * A), Image.NEAREST)
                if img.size != ref:
                    img = img.resize(ref, Image.NEAREST)
                img.save(os.path.join(d, name + ".png"), optimize=True)
                n += 1
    return n


if __name__ == "__main__":
    print(build_all(), "doku")
