"""v1.0.0 evcil hayvan aksesuarı ikonları (24x24, Doğal paket dili; aynı ikon diğer paketlere de yazılır)."""
import os, sys, math
sys.path.insert(0, os.path.dirname(__file__))
from dogal_style import Img, ramp, OUTLINE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTS = [os.path.join(ROOT, "assets", "packs", "dogal"), os.path.join(ROOT, "assets", "packs", "yeni"),
        os.path.join(ROOT, "assets", "sprites")]
N = 24
L = ramp("#8a5a32", n=6, spread=0.45)          # deri
R = ramp("#c8a868", n=6, spread=0.4)           # ip
M = ramp("#b8b8c0", n=6, spread=0.45)          # metal


def ring(im, cx, cy, r, th, col, gap=None):
    for a in range(0, 360, 4):
        if gap and gap[0] <= a <= gap[1]:
            continue
        for t in range(th):
            x = cx + math.cos(math.radians(a)) * (r - t)
            y = cy + math.sin(math.radians(a)) * (r - t) * 0.8
            im.px(int(round(x)), int(round(y)), col[3 if a < 180 else 2] if t == 0 else col[4])


def collar():
    im = Img(N, N)
    ring(im, 12, 11, 9, 3, L, gap=(80, 100))
    im.rect(10, 17, 14, 21, M[3]); im.px(11, 18, M[5]); im.px(12, 20, M[1])   # künye
    im.rect(4, 9, 6, 12, M[4])                                                # toka
    im.outline(OUTLINE); return im


def leash():
    im = Img(N, N)
    for k in range(17):
        x, y = 4 + k, 19 - int(k * 0.9 + math.sin(k * 0.7) * 1.5)
        im.px(x, y, R[4] if k % 3 else R[2]); im.px(x, y + 1, R[2])
    ring(im, 6, 18, 3, 1, L)
    im.rect(19, 3, 21, 6, M[3]); im.px(20, 4, M[5])                          # kanca
    im.outline(OUTLINE); return im


def harness():
    im = Img(N, N)
    im.rect(3, 9, 20, 12, L[3]); im.rect(3, 9, 20, 9, L[5])
    im.rect(7, 4, 9, 19, L[2]); im.rect(15, 4, 17, 19, L[2])
    for x, y in ((8, 10), (16, 10)):
        im.rect(x - 1, y, x + 1, y + 2, M[4])
    im.outline(OUTLINE); return im


def saddlebag():
    im = Img(N, N)
    im.rect(2, 5, 21, 7, L[4])
    for x0 in (2, 13):
        im.rect(x0, 8, x0 + 8, 19, L[3]); im.rect(x0, 8, x0 + 8, 9, L[1])
        im.rect(x0 + 1, 10, x0 + 7, 13, L[4]); im.px(x0 + 4, 12, M[4])
    im.outline(OUTLINE); return im


def bandana(hexc):
    C = ramp(hexc, n=6, spread=0.45)
    im = Img(N, N)
    for y in range(6, 20):
        half = int((20 - y) * 0.75)
        for x in range(12 - half, 12 + half + 1):
            im.px(x, y, C[4] if (x + y) % 5 else C[2])
    im.rect(2, 5, 21, 7, C[3])
    for x, y in ((9, 10), (14, 12), (11, 15)):
        im.px(x, y, (250, 245, 230, 255))
    im.outline(OUTLINE); return im


ICONS = {"pet_collar": collar, "pet_leash": leash, "pet_harness": harness, "pet_saddlebag": saddlebag,
         "pet_bandana_red": lambda: bandana("#c83a30"), "pet_bandana_blue": lambda: bandana("#3a68c8"),
         "pet_bandana_gold": lambda: bandana("#d8a830")}

if __name__ == "__main__":
    for k, fn in ICONS.items():
        pil = fn().to_pil()
        for o in OUTS:
            if os.path.isdir(o):
                pil.save(os.path.join(o, "icon_%s.png" % k))
    print(len(ICONS), "ikon")


def wood_icons():
    """Odun türleri: Odun ikonunun her paketteki çizimi, türün rengine kaydırılır (aynı biçim, farklı renk)."""
    import numpy as np
    from PIL import Image
    sys.path.insert(0, ROOT)
    from game.woods import WOODS
    for o in OUTS:
        src = os.path.join(o, "icon_wood.png")
        if not os.path.exists(src):
            continue
        a = np.array(Image.open(src).convert("RGBA")).astype(float)
        lum = (a[..., :3] @ np.array([0.3, 0.59, 0.11])) / 255.0
        for iid, (_n, _d, _p, hexc) in WOODS.items():
            c = np.array([int(hexc[i:i + 2], 16) for i in (1, 3, 5)], float)
            out = a.copy()
            body = (a[..., 3] > 0) & (lum > 0.16)          # dış çizgi korunur
            k = np.clip(lum / 0.55, 0.35, 1.6)[..., None]
            out[..., :3] = np.where(body[..., None], np.clip(c * k, 0, 255), a[..., :3])
            Image.fromarray(out.astype(np.uint8), "RGBA").save(os.path.join(o, "icon_%s.png" % iid))


if __name__ == "__main__":
    wood_icons()
