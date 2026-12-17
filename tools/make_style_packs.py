"""v1.0.0 doku paketleri: Gerçekçi, Retro, Çizgi Film.

Her paket, oyundaki BÜTÜN dünya görsellerinin (zemin karoları ve 12'şer varyantı, ağaçlar, bitkiler, ürünler,
yapılar, mobilyalar, madenler, canlılar ve NPC'ler, efektler, bütün eşya ikonları) kendi üslubunda bir
karşılığını içerir: kaynak olarak Doğal paket (yoksa temel çizim) alınır ve üsluba göre yeniden işlenir.
Arayüz parçaları (ui_*) paketlere girmez. Biyom geçişleri oyunda (ui/tileblend.py) bütün paketlere uygulanır.

- Gerçekçi: 3× ayrıntı (hd3.txt), kalın piksel dış çizgisi yerine yumuşak gölgeli kenar, doğal renk tonları,
  ince doku ayrıntısı ve üstten-soldan ışık. Zeminler: çok ölçekli doğal desen ve renk çeşitliliği.
- Retro: 32 renkli sınırlı palet (Endesga 32), sıralı (Bayer) titreşim; zeminler 2× iri pikselli.
- Çizgi Film: canlı ve doygun düz renkler (posterize), kalın koyu mürekkep kenarı, parlak vurgular.

Kullanım: python3 tools/make_style_packs.py [gercekci retro cizgi]"""
import json
import os
import shutil
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")
PACKS = os.path.join(ROOT, "assets", "packs")
DOGAL = os.path.join(PACKS, "dogal")
OUTLINE = np.array([38, 26, 24])
NO_HD = ("pc_", "player_", "shadow")             # katmanlı karakter parçaları sabit boyutla çizilir

ENDESGA32 = ["be4a2f", "d77643", "ead4aa", "e4a672", "b86f50", "733e39", "3e2731", "a22633", "e43b44", "f77622",
             "feae34", "fee761", "63c74d", "3e8948", "265c42", "193c3e", "124e89", "0099db", "2ce8f5", "ffffff",
             "c0cbdc", "8b9bb4", "5a6988", "3a4466", "262b44", "181425", "ff0044", "68386c", "b55088", "f6757a",
             "e8b796", "c28569"]
PAL = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in ENDESGA32], np.float32)
BAYER4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16.0 - 0.47)


def sources():
    """ad -> kaynak dosya (Doğal öncelikli). Arayüz parçaları hariç."""
    out = {}
    for d in (SPR, DOGAL):
        for fn in os.listdir(d):
            if fn.endswith(".png") and not fn.startswith("ui_") and not fn.startswith("cube_"):
                out[fn] = os.path.join(d, fn)
    return out


def rgba(path):
    return np.array(Image.open(path).convert("RGBA"))


# ---------------------------------------------------------------- yardımcılar
def _sat(rgb, k):
    hsv = cv2.cvtColor(np.clip(rgb, 0, 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * k, 0, 255)
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32)


def _outline_mask(a):
    rgb = a[..., :3].astype(np.int32)
    m = (a[..., 3] > 0) & (np.abs(rgb - OUTLINE).sum(-1) < 40)
    dark = (a[..., 3] > 0) & (rgb.sum(-1) < 120) & _edge_inside(a[..., 3])   # siluet kenarındaki koyu pikseller
    return m | dark


def _edge_inside(alpha):
    m = alpha > 0
    e = np.zeros_like(m)
    e[1:] |= ~m[:-1]; e[:-1] |= ~m[1:]; e[:, 1:] |= ~m[:, :-1]; e[:, :-1] |= ~m[:, 1:]
    e[0, :] = e[-1, :] = True
    e[:, 0] = e[:, -1] = True
    return e & m


def _fill_from_neighbors(rgb, mask, valid):
    """mask'taki pikselleri valid komşuların ortalamasıyla doldurur (birkaç tur)."""
    rgb = rgb.copy()
    todo = mask.copy()
    ok = valid & ~mask
    for _ in range(4):
        if not todo.any():
            break
        acc = np.zeros_like(rgb)
        cnt = np.zeros(rgb.shape[:2], np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh_ok = np.roll(np.roll(ok, dy, 0), dx, 1)
            sh = np.roll(np.roll(rgb, dy, 0), dx, 1)
            acc += sh * sh_ok[..., None]
            cnt += sh_ok
        can = todo & (cnt > 0)
        rgb[can] = acc[can] / cnt[can][:, None]
        ok |= can
        todo &= ~can
    return rgb


# ---------------------------------------------------------------- Gerçekçi
def realistic_sprite(a, hd=True):
    """3× ayrıntı: biçim korunur (en yakın komşu), renkler kenar korumalı yumuşatılır; iç kenarda ortam gölgesi,
    üst-soldan ışık ve ince yüzey dokusu. Kalın piksel dış çizgisi yerine koyu, yumuşak kenar."""
    alpha = a[..., 3]
    rgb = a[..., :3].astype(np.float32)
    ol = _outline_mask(a)
    if ol.any() and (~ol & (alpha > 0)).any():
        rgb = _fill_from_neighbors(rgb, ol, alpha > 0)
        rgb[ol] *= 0.55
    rgb = _sat(rgb, 1.08)                                               # canlı ama doğal tonlar
    k = 3 if hd else 1
    h, w = alpha.shape
    if k > 1:
        rgb = cv2.resize(rgb, (w * k, h * k), interpolation=cv2.INTER_NEAREST)
        al = cv2.resize(alpha, (w * k, h * k), interpolation=cv2.INTER_NEAREST)
        rgb = cv2.resize(cv2.resize(rgb, (w, h), interpolation=cv2.INTER_AREA), (w * k, h * k),
                         interpolation=cv2.INTER_CUBIC) * 0.5 + rgb * 0.5             # yumuşak renk geçişi
        valid = al > 0
        rgb = _fill_from_neighbors(rgb, ~valid, valid)                  # siluet dışına renk taşı (kenar karışmasın)
        for _ in range(2):                                              # bölge içi yumuşak geçiş, sınırlar korunur
            rgb = cv2.bilateralFilter(rgb.astype(np.float32), 7, 42, 3.5)
        alb = cv2.GaussianBlur(al.astype(np.float32), (0, 0), 1.3)
        al = np.where(alb > 120, 255, 0).astype(np.uint8)                # yuvarlatılmış siluet
    else:
        al = alpha
    H, W = al.shape
    m = (al > 0).astype(np.uint8)
    dist = cv2.distanceTransform(m, cv2.DIST_L2, 3)
    ao = np.clip(dist / (2.2 * k), 0, 1)                                 # iç kenar gölgesi
    rng = np.random.default_rng(H * 131 + W)
    n1 = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.6 * k) * 7
    n2 = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 2.0 * k) * 6
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    light = 1.08 - 0.18 * ((xx / max(1, W - 1)) * 0.4 + (yy / max(1, H - 1)) * 0.6)
    shade = (0.72 + 0.28 * ao) * light
    rgb = rgb * shade[..., None] + (n1 + n2)[..., None]
    blur = cv2.GaussianBlur(rgb, (0, 0), 1.0 * k)
    rgb = rgb + (rgb - blur) * 0.5
    out = np.dstack([np.clip(rgb, 0, 255), al]).astype(np.uint8)
    out[al == 0] = 0
    return out


def realistic_tile(t, seed):
    rgb = t[..., :3].astype(np.float32)
    rng = np.random.default_rng(seed)
    big = rng.normal(0, 1, (16, 16)).astype(np.float32)
    big = cv2.GaussianBlur(np.tile(big, (3, 3)), (0, 0), 2.2)[16:32, 16:32] * 16
    fine = cv2.GaussianBlur(np.tile(rng.normal(0, 1, (16, 16)).astype(np.float32), (3, 3)), (0, 0), 0.6)[16:32, 16:32] * 5
    rgb = _sat(rgb, 1.1)
    warm = np.array([1.03, 1.0, 0.95], np.float32)                     # güneş ışığı tonu
    rgb = rgb * warm * (1 + big[..., None] / 120.0) + fine[..., None]
    tiled = np.tile(rgb, (3, 3, 1))
    blur = cv2.GaussianBlur(tiled, (0, 0), 1.0)[16:32, 16:32]
    rgb = rgb + (rgb - blur) * 0.45
    return np.dstack([np.clip(rgb, 0, 255), t[..., 3:]]).astype(np.uint8)


# ---------------------------------------------------------------- Retro
def _palette_map(rgb, dither=True):
    h, w = rgb.shape[:2]
    if dither:
        b = np.tile(BAYER4, (h // 4 + 1, w // 4 + 1))[:h, :w]
        rgb = rgb + b[..., None] * 28
    flat = rgb.reshape(-1, 3)
    wts = np.array([0.30, 0.59, 0.11], np.float32) * 3
    d = (((flat[:, None, :] - PAL[None]) ** 2) * wts).sum(-1)
    return PAL[d.argmin(1)].reshape(h, w, 3)


def _tint_layer(name):
    """Oyunda seçilen renkle boyanan gri tonlu katmanlar (karakter): renk paleti uygulanmaz, gri kalır."""
    return name.startswith("pc_")


def retro_gray(a):
    """Gri katmanlar: 4 gri tona indirilir (titreşimli), renk eklenmez."""
    lum = a[..., :3].astype(np.float32).mean(-1)
    h, w = lum.shape
    b = np.tile(BAYER4, (h // 4 + 1, w // 4 + 1))[:h, :w]
    q = np.clip(np.round((lum + b * 40) / 85.0) * 85.0, 0, 255)
    res = np.dstack([q, q, q, np.where(a[..., 3] > 100, 255, 0)]).astype(np.uint8)
    res[res[..., 3] == 0] = 0
    return res


def retro_sprite(a):
    alpha = a[..., 3]
    rgb = _sat(a[..., :3].astype(np.float32), 1.15)
    out = _palette_map(rgb, dither=True)
    ol = _outline_mask(a)
    out[ol] = PAL[25]                                          # en koyu renk: kenar
    res = np.dstack([out, np.where(alpha > 100, 255, 0)]).astype(np.uint8)
    res[res[..., 3] == 0] = 0
    return res


def retro_tile(t, seed):
    rgb = t[..., :3].astype(np.float32)
    small = rgb.reshape(8, 2, 8, 2, 3).mean((1, 3))            # 2× iri piksel
    small = _sat(small, 1.15)
    m = _palette_map(small, dither=True)
    big = np.repeat(np.repeat(m, 2, 0), 2, 1)
    return np.dstack([big, t[..., 3:]]).astype(np.uint8)


# ---------------------------------------------------------------- Çizgi Film
INK = np.array([24, 16, 32], np.float32)


def _poster(rgb, levels=6):
    step = 255.0 / (levels - 1)
    return np.round(rgb / step) * step


def cartoon_sprite(a):
    alpha = a[..., 3]
    rgb = a[..., :3].astype(np.float32)
    ol = _outline_mask(a)
    inner = (alpha > 0) & ~ol
    rgb = _sat(rgb, 1.38)
    if inner.sum() > 9:
        med = cv2.medianBlur(np.clip(rgb, 0, 255).astype(np.uint8), 3).astype(np.float32)
        rgb = np.where(inner[..., None], med * 0.55 + rgb * 0.45, rgb)
    rgb = _poster(np.clip(rgb, 0, 255), 9)
    if inner.any():
        lum = rgb @ np.array([0.3, 0.59, 0.11], np.float32)
        hl = inner & (lum > np.percentile(lum[inner], 92))
        rgb[hl] = np.clip(rgb[hl] * 1.06 + 4, 0, 255)          # hafif parlak vurgu
    edge = _edge_inside(alpha) | ol
    rgb[edge] = INK
    res = np.dstack([np.clip(rgb, 0, 255), np.where(alpha > 90, 255, 0)]).astype(np.uint8)
    res[res[..., 3] == 0] = 0
    return res


def cartoon_tile(t, seed):
    rgb = _sat(t[..., :3].astype(np.float32), 1.38) * 1.05 + 5
    tiled = np.tile(np.clip(rgb, 0, 255).astype(np.uint8), (3, 3, 1))
    med = cv2.medianBlur(tiled, 3)[16:32, 16:32].astype(np.float32)
    rgb = _poster(med, 7)
    return np.dstack([np.clip(rgb, 0, 255), t[..., 3:]]).astype(np.uint8)


STYLES = {
    "gercekci": ("Gerçekçi", realistic_sprite, realistic_tile, True),
    "retro": ("Retro", retro_sprite, retro_tile, False),
    "cizgi": ("Çizgi Film", cartoon_sprite, cartoon_tile, False),
}


def make_tiles(out_dir, tile_fn):
    d = json.load(open(os.path.join(DOGAL, "tiles.json")))
    blob = open(os.path.join(DOGAL, "tiles.bin"), "rb").read()
    n = d["size"]
    out = bytearray()
    idx = {}
    for name, offs in d["tiles"].items():
        idx[name] = []
        for vi, o in enumerate(offs):
            t = np.frombuffer(blob[o:o + n * n * 4], np.uint8).reshape(n, n, 4)
            nt = tile_fn(t, hash(name) % 9973 * 16 + vi)
            idx[name].append(len(out))
            out += nt.tobytes()
    with open(os.path.join(out_dir, "tiles.bin"), "wb") as f:
        f.write(bytes(out))
    with open(os.path.join(out_dir, "tiles.json"), "w") as f:
        json.dump({"size": n, "tiles": idx}, f)


def build(style):
    title, sfn, tfn, hd = STYLES[style]
    out_dir = os.path.join(PACKS, style)
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    hd_list = []
    for fn, path in sorted(sources().items()):
        a = rgba(path)
        name = fn[:-4]
        if a[..., 3].max() == 0:
            res = a
        elif style == "gercekci":
            use_hd = hd and not name.startswith(NO_HD) and max(a.shape[:2]) <= 160
            res = sfn(a, hd=use_hd)
            if use_hd:
                hd_list.append(name)
        elif style == "retro" and _tint_layer(name):
            res = retro_gray(a)
        elif style == "cizgi" and _tint_layer(name):
            res = a                                         # boyanan katman: çizgi film kenarı oyun içinde bozulur
        else:
            res = sfn(a)
        Image.fromarray(res, "RGBA").save(os.path.join(out_dir, fn))
    make_tiles(out_dir, tfn)
    if hd_list:
        with open(os.path.join(out_dir, "hd3.txt"), "w") as f:
            f.write("\n".join(hd_list) + "\n")
    print(style, len(os.listdir(out_dir)), "dosya", len(hd_list), "hd")


if __name__ == "__main__":
    for s in (sys.argv[1:] or list(STYLES)):
        build(s)
