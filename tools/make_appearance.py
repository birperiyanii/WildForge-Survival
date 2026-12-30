"""v1.0.0.2 Görünüm sistemi: oyun içi doku paketleri (tarz × çözünürlük) ve arayüz temaları.

Kullanıcı kararları (soru kartı):
- Ayarlar'da 3 seçim: Birleşik mod (ikisini birden ayarlar) + Arayüz teması + Oyun içi doku paketi.
- 8×8 / 16×16 / 32×32 / 48×48 / 64×64: her biri AYRI paket.
- Gece / Gündüz: koyu ve açık iki sabit tema.
- Bütün tarzlar ilk turda.

Paketler depoya eklenmez: bu araç CI'da (APK derleme ve dokunuş testi) ve yerelde çalıştırılır. Kaynak: Doğal
paketi (yoksa temel çizim; Klasik için yalnız temel çizim). Paket adı: <tarz> (16×16) ya da <tarz>_<çözünürlük>.

Çözünürlük: 8×8 = görseller yarı çözünürlükte (iri piksel); 32/48/64 = 2/3/4 kat yoğunluk (piksel tarzlarında
Scale2x/Scale3x kenar koruyan büyütme, boyalı tarzlarda yumuşak büyütme + ayrıntı). Dünyada aynı boyutta çizilir
(hdN.txt). Zemin karoları 32 ve üstünde 16×16 kalır (telefonda bellek ve kare hızı: büyük karolar bölge başına
4–16 kat bellek ve harmanlama süresi ister); 8×8'de zemin de iri pikseldir.

Arayüz temaları: assets/themes/<tema>/ui_*.png (çerçeveler, düğmeler, simgeler). Klasik = mevcut arayüz.

Kullanım: python3 tools/make_appearance.py [--only tarz,...] [--res 8,16,...] [--no-ui] [--jobs 4]"""
import json
import multiprocessing
import os
import shutil
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ui"))
import packsheet                                     # noqa: E402  (Kivy gerektirmez)
import make_style_packs as MSP                       # noqa: E402  (Gerçekçi / Retro / Çizgi Film işlevleri)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")
PACKS = os.path.join(ROOT, "assets", "packs")
THEMES = os.path.join(ROOT, "assets", "themes")
DOGAL = os.path.join(PACKS, "dogal")
YENI = os.path.join(PACKS, "yenitarz")                 # v1.0.0.3.8: onaylı yeni tarz çizimler (kaya, maden, giriş)
RESOLUTIONS = (8, 16, 32, 48, 64)

NES = ["7c7c7c", "0000fc", "0000bc", "4428bc", "940084", "a80020", "a81000", "881400", "503000", "007800",
       "006800", "005800", "004058", "000000", "bcbcbc", "0078f8", "0058f8", "6844fc", "d800cc", "e40058",
       "f83800", "e45c10", "ac7c00", "00b800", "00a800", "00a844", "008888", "f8f8f8", "3cbcfc", "6888fc",
       "9878f8", "f878f8", "f85898", "f87858", "fca044", "f8b800", "b8f818", "58d854", "58f898", "00e8d8",
       "787878", "fcfcfc", "a4e4fc", "b8b8f8", "d8b8f8", "f8b8f8", "f8a4c0", "f0d0b0", "fce0a8", "f8d878",
       "d8f878", "b8f8b8", "b8f8d8", "00fcfc", "f8d8f8"]
NES_PAL = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in NES], np.float32)


# ================================================================ yardımcılar
def lum(rgb):
    return rgb[..., 0] * 0.3 + rgb[..., 1] * 0.59 + rgb[..., 2] * 0.11


def sat(rgb, k):
    return MSP._sat(rgb, k)


def pack_out(rgb, alpha):
    out = np.dstack([np.clip(rgb, 0, 255), alpha]).astype(np.uint8)
    out[out[..., 3] == 0] = 0
    return out


def kmeans_colors(rgb, mask, k):
    px = rgb[mask].reshape(-1, 3).astype(np.float32)
    if len(px) <= k:
        return rgb
    k = min(k, len(np.unique(px.astype(np.int32), axis=0)))
    if k < 2:
        return rgb
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 12, 1.0)
    _, lab, cen = cv2.kmeans(px, k, None, crit, 2, cv2.KMEANS_PP_CENTERS)
    out = rgb.copy()
    out[mask] = cen[lab.flatten()]
    return out


def _lab(rgb):
    x = np.clip(rgb.reshape(-1, 1, 3), 0, 255).astype(np.float32) / 255.0
    return cv2.cvtColor(x, cv2.COLOR_RGB2LAB).reshape(-1, 3)


def nearest_pal(rgb, pal):
    """Algısal (Lab) en yakın palet rengi."""
    a, b = _lab(rgb), _lab(pal)
    d = ((a[:, None, :] - b[None]) ** 2).sum(-1)
    return pal[d.argmin(1)].reshape(rgb.shape)


# ================================================================ tarzlar (16×16 temel)
def st_klasik(a, name):
    return a


def st_dogal(a, name):
    return a


def st_gercekci(a, name):
    return MSP.realistic_sprite(a, hd=False)


def st_retro(a, name):
    return MSP.retro_sprite(a)


def st_cizgi(a, name):
    return MSP.cartoon_sprite(a)


def st_kiyamet(a, name):
    """Kıyamet: küllü, pas ve kor tonları; ateş ve kor parlak kalır."""
    rgb = a[..., :3].astype(np.float32)
    hot = (rgb[..., 0] > 200) & (rgb[..., 1] > 90) & (rgb[..., 2] < 120)       # alev/kor korunur
    g = sat(rgb, 0.5) * np.array([1.07, 0.9, 0.76], np.float32) * 0.84
    rng = np.random.default_rng(a.shape[0] * 7 + a.shape[1])
    g += rng.normal(0, 6, g.shape[:2])[..., None]
    g = np.where(hot[..., None], rgb * np.array([1.05, 0.85, 0.7]), g)
    return pack_out(g, a[..., 3])


def st_pastel(a, name):
    rgb = sat(a[..., :3].astype(np.float32), 0.78)
    L = lum(rgb)
    rgb = np.where((L < 70)[..., None], rgb * 0.75 + 40, rgb)                    # dış çizgi yumuşar
    rgb = rgb * 0.8 + np.array([255, 246, 250], np.float32) * 0.2
    return pack_out(rgb, a[..., 3])


def st_minimalist(a, name):
    """Minimalist: dış çizgi yok, az sayıda düz renk."""
    al = a[..., 3]
    rgb = a[..., :3].astype(np.float32)
    ol = MSP._outline_mask(a)
    mask = al > 0
    if ol.any() and (mask & ~ol).sum() > 4:
        rgb = MSP._fill_from_neighbors(rgb, ol, mask)
    rgb = kmeans_colors(rgb, mask, 3 if mask.sum() < 120 else 4)
    return pack_out(sat(rgb, 0.9), np.where(al > 100, 255, 0))


def st_vahsi(a, name):
    """Vahşi: doygun toprak ve orman tonları, sert gölgeler, kumlu doku."""
    rgb = sat(a[..., :3].astype(np.float32), 1.28)
    L = lum(rgb) / 255.0
    curve = np.clip((L - 0.5) * 1.25 + 0.5, 0, 1) / np.maximum(L, 1e-3)          # kontrast
    rgb = rgb * curve[..., None] * np.array([1.02, 1.0, 0.9], np.float32)
    rgb = np.where((L < 0.35)[..., None], rgb * 0.8, rgb)
    rng = np.random.default_rng(a.shape[0] * 13 + a.shape[1])
    rgb += rng.normal(0, 7, rgb.shape[:2])[..., None]
    return pack_out(rgb, a[..., 3])


def st_bit8(a, name):
    """8 bit: NES paleti, görsel başına en çok 4 renk, titreşimsiz."""
    al = a[..., 3]
    mask = al > 100
    rgb = kmeans_colors(a[..., :3].astype(np.float32), mask, 5)
    rgb = nearest_pal(sat(rgb, 1.15), NES_PAL)
    return pack_out(rgb, np.where(mask, 255, 0))


def st_gunduz(a, name):
    rgb = sat(a[..., :3].astype(np.float32), 1.18) * np.array([1.1, 1.06, 0.94], np.float32) + 14
    return pack_out(rgb, a[..., 3])


def st_gece(a, name):
    """Gece: serin mavi tonlar ve karanlık; parlak ışıklar (ateş, kristal, meşale) parlak kalır."""
    rgb = a[..., :3].astype(np.float32)
    hsv = cv2.cvtColor(np.clip(rgb, 0, 255).astype(np.uint8), cv2.COLOR_RGB2HSV)
    glow = (hsv[..., 2] > 215) & (hsv[..., 1] > 110)
    g = sat(rgb, 0.78) * np.array([0.66, 0.76, 1.02], np.float32) * 0.8 + np.array([4, 6, 14], np.float32)
    g = np.where(glow[..., None], rgb, g)
    return pack_out(g, a[..., 3])


# zemin karoları: (karo, tohum) -> karo
def tl_same(fn):
    def f(t, seed):
        return fn(t, "tile")
    return f


def tl_minimal(t, seed):
    rgb = t[..., :3].astype(np.float32)
    out = kmeans_colors(rgb, np.ones(rgb.shape[:2], bool), 2)
    return pack_out(sat(out, 0.9), t[..., 3])


def tl_bit8(t, seed):
    """8 bit zemin: karonun ortalama rengi + en çok bir NES tonu farkı (gürültüsüz)."""
    rgb = t[..., :3].astype(np.float32)
    m = rgb.reshape(-1, 3).mean(0)
    base = nearest_pal(m.reshape(1, 1, 3), NES_PAL).reshape(3)
    L = lum(rgb)
    dark = L < np.percentile(L, 22)                    # en koyu %22: tek bir gölge tonu
    sh = nearest_pal((m * 0.72).reshape(1, 1, 3), NES_PAL).reshape(3)
    if np.allclose(sh, base):
        sh = base * 0.8
    out = np.where(dark[..., None], sh, base)
    return pack_out(out, t[..., 3])


# id: (ad, görsel işlevi, karo işlevi, büyütme türü: "pixel" | "smooth" | "real", kaynak: "dogal" | "base")
STYLES = {
    "klasik": ("Klasik", st_klasik, None, "pixel", "base"),
    "dogal": ("Doğal", st_dogal, None, "smooth", "dogal"),
    "gercekci": ("Gerçekçi", st_gercekci, MSP.realistic_tile, "real", "dogal"),
    "retro": ("Retro", st_retro, MSP.retro_tile, "pixel", "dogal"),
    "cizgi": ("Çizgi Film", st_cizgi, MSP.cartoon_tile, "pixel", "dogal"),
    "kiyamet": ("Kıyamet", st_kiyamet, tl_same(st_kiyamet), "smooth", "dogal"),
    "pastel": ("Pastel", st_pastel, tl_same(st_pastel), "smooth", "dogal"),
    "minimalist": ("Minimalist", st_minimalist, tl_minimal, "pixel", "dogal"),
    "vahsi": ("Vahşi", st_vahsi, tl_same(st_vahsi), "smooth", "dogal"),
    "bit8": ("8 Bit", st_bit8, tl_bit8, "pixel", "dogal"),
    "gunduz": ("Gündüz (açık)", st_gunduz, tl_same(st_gunduz), "smooth", "dogal"),
    "gece": ("Gece (koyu)", st_gece, tl_same(st_gece), "smooth", "dogal"),
}


# ================================================================ çözünürlük
def _eq(p, q):
    return np.all(p == q, axis=-1)


def scale2x(a):
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode="edge")
    E = p[1:-1, 1:-1]
    A, B, C, D = p[:-2, 1:-1], p[1:-1, 2:], p[1:-1, :-2], p[2:, 1:-1]       # üst, sağ, sol, alt
    e0 = np.where((_eq(C, A) & ~_eq(C, D) & ~_eq(A, B))[..., None], A, E)
    e1 = np.where((_eq(A, B) & ~_eq(A, C) & ~_eq(B, D))[..., None], B, E)
    e2 = np.where((_eq(D, C) & ~_eq(D, B) & ~_eq(C, A))[..., None], C, E)
    e3 = np.where((_eq(B, D) & ~_eq(B, A) & ~_eq(D, C))[..., None], D, E)
    h, w = E.shape[:2]
    out = np.zeros((h * 2, w * 2, a.shape[2]), a.dtype)
    out[0::2, 0::2], out[0::2, 1::2], out[1::2, 0::2], out[1::2, 1::2] = e0, e1, e2, e3
    return out


def scale3x(a):
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode="edge")
    A, B, C = p[:-2, :-2], p[:-2, 1:-1], p[:-2, 2:]
    D, E, F = p[1:-1, :-2], p[1:-1, 1:-1], p[1:-1, 2:]
    G, H, I = p[2:, :-2], p[2:, 1:-1], p[2:, 2:]
    db, bf, dh, hf = _eq(D, B), _eq(B, F), _eq(D, H), _eq(H, F)
    c1 = db & ~dh & ~bf
    c2 = bf & ~db & ~hf
    c3 = dh & ~db & ~hf
    c4 = hf & ~dh & ~bf
    m = lambda c: c[..., None]                                                  # noqa: E731
    e = [np.where(m(c1), D, E),
         np.where(m((c1 & ~_eq(E, C)) | (c2 & ~_eq(E, A))), B, E),
         np.where(m(c2), F, E),
         np.where(m((c1 & ~_eq(E, G)) | (c3 & ~_eq(E, A))), D, E),
         E,
         np.where(m((c2 & ~_eq(E, I)) | (c4 & ~_eq(E, C))), F, E),
         np.where(m(c3), D, E),
         np.where(m((c3 & ~_eq(E, I)) | (c4 & ~_eq(E, G))), H, E),
         np.where(m(c4), F, E)]
    h, w = E.shape[:2]
    out = np.zeros((h * 3, w * 3, a.shape[2]), a.dtype)
    for i in range(9):
        out[i // 3::3, i % 3::3] = e[i]
    return out


def smooth_up(a, k):
    alpha = a[..., 3].astype(np.float32)
    rgb = a[..., :3].astype(np.float32)
    h, w = alpha.shape
    valid = alpha > 0
    if valid.any() and (~valid).any():
        rgb = MSP._fill_from_neighbors(rgb, ~valid, valid)
    big = cv2.resize(rgb, (w * k, h * k), interpolation=cv2.INTER_CUBIC)
    near = cv2.resize(rgb, (w * k, h * k), interpolation=cv2.INTER_NEAREST)
    big = big * 0.6 + near * 0.4
    big = cv2.bilateralFilter(np.clip(big, 0, 255).astype(np.float32), 5, 30, 2.0 * k / 2)
    al = cv2.GaussianBlur(cv2.resize(alpha, (w * k, h * k), interpolation=cv2.INTER_NEAREST), (0, 0), 0.45 * k)
    al = np.where(al > 120, 255, 0)
    blur = cv2.GaussianBlur(big, (0, 0), 0.8 * k)
    big = big + (big - blur) * 0.35
    return pack_out(big, al)


def pixel_up(a, k):
    if k == 2:
        return scale2x(a)
    if k == 3:
        return scale3x(a)
    return scale2x(scale2x(a))


def half_res(a):
    """8×8: yarı çözünürlük, aynı boyutta iri piksel."""
    h, w = a.shape[:2]
    if h < 4 or w < 4:
        return a
    hh, ww = (h + 1) // 2, (w + 1) // 2
    pad = np.pad(a, ((0, hh * 2 - h), (0, ww * 2 - w), (0, 0)), mode="edge").astype(np.float32)
    blk = pad.reshape(hh, 2, ww, 2, 4)
    al = blk[..., 3]
    wsum = al.sum((1, 3))
    rgb = (blk[..., :3] * al[..., None]).sum((1, 3)) / np.maximum(wsum, 1)[..., None]
    alpha = np.where(wsum / 4 > 110, 255, 0)
    small = np.dstack([rgb, alpha]).astype(np.uint8)
    big = np.repeat(np.repeat(small, 2, 0), 2, 1)[:h, :w]
    big[big[..., 3] == 0] = 0
    return big


TINT_PREFIX = ("pc_",)                                 # oyunda boyanan gri katmanlar


def to_gray(a):
    L = lum(a[..., :3].astype(np.float32))
    return pack_out(np.dstack([L, L, L]), a[..., 3])


def render_sprite(a, name, style, res):
    title, sfn, tfn, up, src = STYLES[style]
    if a[..., 3].max() == 0:
        return a, 1
    tint = name.startswith(TINT_PREFIX)
    if style == "gercekci" and res >= 32:
        b = MSP.realistic_sprite(a, hd=False)
        k = res // 16
        b = smooth_up(b, k)
    else:
        b = sfn(a, name)
        if tint and style not in ("klasik", "dogal"):
            b = to_gray(b) if style not in ("retro",) else MSP.retro_gray(a)
        k = 1
        if res == 8:
            b = half_res(b)
        elif res > 16:
            k = res // 16
            b = pixel_up(b, k) if up == "pixel" else smooth_up(b, k)
    return b, k


# ================================================================ kaynaklar
def sources(style):
    src = STYLES[style][4]
    out = {}
    # v1.0.0.3.8 (kullanıcı): Klasik bugünkü görünümü korur; diğer paketler yeni tarz çizimler üzerine üretilir
    dirs = (SPR,) if src == "base" else (SPR, DOGAL, YENI)
    for d in dirs:
        for fn in os.listdir(d):
            if fn.endswith(".png") and not fn.startswith(("ui_", "cube_")):
                out[fn] = os.path.join(d, fn)
    return out


def load_tiles(base):
    d = json.load(open(os.path.join(base, "tiles.json")))
    blob = open(os.path.join(base, "tiles.bin"), "rb").read()
    return d, blob


def write_tiles(out_dir, tfn, base, chunky=False):
    d, blob = load_tiles(base)
    n = d["size"]
    out = bytearray()
    idx = {}
    for name, offs in d["tiles"].items():
        idx[name] = []
        for vi, o in enumerate(offs):
            t = np.frombuffer(blob[o:o + n * n * 4], np.uint8).reshape(n, n, 4)
            nt = tfn(t, hash(name) % 9973 * 16 + vi) if tfn else t
            if chunky:
                nt = np.repeat(np.repeat(nt.reshape(n // 2, 2, n // 2, 2, 4).mean((1, 3)).astype(np.uint8), 2, 0),
                               2, 1)
            idx[name].append(len(out))
            out += np.ascontiguousarray(nt).tobytes()
    with open(os.path.join(out_dir, "tiles.bin"), "wb") as f:
        f.write(bytes(out))
    with open(os.path.join(out_dir, "tiles.json"), "w") as f:
        json.dump({"size": n, "tiles": idx}, f)


def pack_name(style, res):
    return style if res == 16 else "%s_%d" % (style, res)


COLORS = {32: 160, 48: 128, 64: 96}                   # 1.0.0.4.3.0: yumuşak büyütmede çizim başına en çok renk


def few_colors(b, n):
    """Yumuşak büyütmenin binlerce ara tonunu n renge indirir (kanal başına ortalama fark 255'te 1-2, gözle görünmez;
    paket dörtte birine iner). Renkler açıklığa göre sıralanır: sıra düzgün akar, daha iyi sıkışır."""
    m = b[..., 3] > 0
    if not m.any() or (b[..., 3][m] < 255).any():
        return b                                       # yarı saydam çizim olduğu gibi kalır
    im = Image.fromarray(b[m][None, :, :3].copy()).quantize(n, method=Image.Quantize.MEDIANCUT, kmeans=2, dither=0)
    pal = np.array(im.getpalette()[:n * 3], np.uint8).reshape(-1, 3)
    out = np.zeros_like(b)
    out[m] = np.concatenate([pal[np.array(im)[0]], np.full((int(m.sum()), 1), 255, np.uint8)], 1)
    return out


def sheet_item(name, b, res=16):
    b = np.ascontiguousarray(b, np.uint8)
    h, w = b.shape[:2]
    u, i = np.unique(b.reshape(-1, 4).view(np.uint32).ravel(), return_inverse=True)
    if len(u) > 256 and res in COLORS:
        b = np.ascontiguousarray(few_colors(b, COLORS[res]))
        u, i = np.unique(b.reshape(-1, 4).view(np.uint32).ravel(), return_inverse=True)
    if len(u) > 256:
        return name, w, h, b"", b.tobytes()
    c = u.astype(np.uint32).view(np.uint8).reshape(-1, 4).astype(int)
    o = np.lexsort((c[:, 0] * 3 + c[:, 1] * 6 + c[:, 2], c[:, 3]))
    inv = np.empty_like(o)
    inv[o] = np.arange(len(o))
    u, i = u[o], inv[i.ravel()]
    return name, w, h, u.astype(np.uint32).tobytes(), i.astype(np.uint8).tobytes()


def build_pack(style, res):
    name = pack_name(style, res)
    if name == "klasik" or (name == "dogal"):
        return 0                                       # temel çizim / kaynak paket: değişmez
    out_dir = os.path.join(PACKS, name)
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    hd, items = {}, []
    for fn, path in sorted(sources(style).items()):
        a = np.array(Image.open(path).convert("RGBA"))
        b, k = render_sprite(a, fn[:-4], style, res)
        items.append(sheet_item(fn[:-4], b, res))
        if k > 1:
            hd.setdefault(k, []).append(fn[:-4])
    packsheet.write(out_dir, items)                    # 1.0.0.4.3.0: bütün çizimler tek dosyada (doku.bin)
    for k, names in hd.items():
        with open(os.path.join(out_dir, "hd%d.txt" % k), "w") as f:
            f.write("\n".join(names) + "\n")
    base_tiles = SPR if STYLES[style][4] == "base" else DOGAL
    tfn = STYLES[style][2]
    if res == 16 or res == 8:
        write_tiles(out_dir, tfn, base_tiles, chunky=(res == 8))
    else:                                              # 32+: zemin 16×16 paketinden (base.txt)
        with open(os.path.join(out_dir, "base.txt"), "w") as f:
            f.write(pack_name(style, 16) + "\n")
    return len(items)


# ================================================================ arayüz temaları
TEXT_ON = ("ui_panel", "ui_btn", "ui_pbtn", "ui_plank", "ui_menu_frame", "ui_pause_frame", "ui_world_card",
           "ui_mode_card", "ui_round", "ui_square", "ui_slot", "ui_enter_", "ui_plate", "ui_input",
           "ui_pause_banner", "ui_ribbon", "ui_joy_base")
UI_THEMES = [s for s in STYLES if s not in ("klasik", "dogal")]       # Klasik = mevcut arayüz


def ui_image(a, name, style):
    if style == "dogal":
        b = a
    elif style == "gercekci":
        b = MSP.realistic_sprite(a, hd=False)
    elif style == "pastel":                            # arayüzde hafif: krem yazı okunur kalsın
        rgb = sat(a[..., :3].astype(np.float32), 0.8) * 0.82 + 255 * 0.18
        b = pack_out(rgb, a[..., 3])
    else:
        b = STYLES[style][1](a, name)
    if name.startswith(TEXT_ON) and not name.startswith("ui_ic_"):
        rgb = b[..., :3].astype(np.float32)            # krem yazının okunurluğu: açık zemin koyulaştırılır
        L = lum(rgb)
        cap = 150.0 if style != "gunduz" else 165.0
        k = np.where(L > cap, cap / np.maximum(L, 1), 1.0)
        b = pack_out(rgb * k[..., None], b[..., 3])
    if style == "gece" and not name.startswith("ui_ic_"):
        b = pack_out(b[..., :3].astype(np.float32) * 0.85, b[..., 3])
    return b


def build_theme(style):
    out = os.path.join(THEMES, style)
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)
    n = 0
    for fn in os.listdir(SPR):
        if fn.startswith("ui_") and fn.endswith(".png"):
            a = np.array(Image.open(os.path.join(SPR, fn)).convert("RGBA"))
            Image.fromarray(ui_image(a, fn[:-4], style), "RGBA").save(os.path.join(out, fn))
            n += 1
    return n


def main(argv):
    only = list(STYLES)
    res = list(RESOLUTIONS)
    ui = True
    jobs = 1
    i = 0
    while i < len(argv):
        if argv[i] == "--only":
            only = argv[i + 1].split(",")
            i += 1
        elif argv[i] == "--res":
            res = [int(x) for x in argv[i + 1].split(",")]
            i += 1
        elif argv[i] == "--jobs":                      # tarzları aynı anda üret (CI)
            jobs = int(argv[i + 1])
            i += 1
        elif argv[i] == "--no-ui":
            ui = False
        i += 1
    work = [(st, r) for r in sorted(res, reverse=True) for st in only] + [(st, None) for st in only if ui and st in UI_THEMES]
    if jobs > 1:
        cv2.setNumThreads(1)
        with multiprocessing.Pool(jobs) as pool:
            pool.map(_one, work, chunksize=1)
    else:
        for w in work:
            _one(w)


def _one(w):
    st, r = w
    if r is None:
        print("tema %-9s %d" % (st, build_theme(st)), flush=True)
    else:
        print("%-14s %s çizim" % (pack_name(st, r), build_pack(st, r)), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
