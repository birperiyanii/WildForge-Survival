"""1.0.0.4.4 uygulama simgesi örnekleri (kullanıcı 2026-12-31 01:06: "Yeni oyun logosu da yapalım"): dört özgün piksel çizim,
128x128 sanat pikseli, 512x512 kayıt. python tools/make_v1044_icon.py <çıktı klasörü> -> simge44_1..4.png"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np                                                          # noqa: E402
from PIL import Image, ImageDraw, ImageFilter                               # noqa: E402
import menu44_lib as M                                                      # noqa: E402
N = 128
M.W = M.H = N
M.YY, M.XX = np.mgrid[0:N, 0:N]
M.XS = np.arange(N)
M.DITH = np.tile(M.BAYER, (N // 4, N // 4))
from menu44_lib import Pic, ramp, wx, noise, noise2, pine, mountain, A3, steps      # noqa: E402
YY, XX = M.YY, M.XX


S = [1.0]                                                                   # çizimin ortaya doğru küçültülmesi (daire maskede kesilmesin)


def at(x, y):
    return 64 + (x - 64) * S[0], 64 + (y - 64) * S[0]


def mask(draw):
    m = Image.new("L", (N * 4, N * 4), 0)
    draw(ImageDraw.Draw(m), lambda pts: [(at(x, y)[0] * 4, at(x, y)[1] * 4) for x, y in pts])
    return np.asarray(m.resize((N, N), 4)) > 127


def grow(m, r=1):
    im = Image.fromarray((m * 255).astype("uint8"))
    for _ in range(r):
        im = im.filter(ImageFilter.MaxFilter(3))
    a = np.asarray(im) > 127
    return a


def outline(p, m, c, r=2):
    p.put(grow(m, r) & ~m, c)


def rays(p, cx, cy, c, n=16, al=.16):
    a = np.arctan2(YY - cy, XX - cx)
    k = (np.floor(a / math.pi * n) % 2 == 0)
    p.a[k] = p.a[k] * (1 - al) + A3(c) * al


# ---------------------------------------------------------------- 1. W harfi, içinde doğa
def harf():
    p = Pic()
    p.put(YY >= 0, ramp(YY / 127.0, [(255, 226, 138), (255, 178, 98), (238, 116, 96), (170, 72, 116), (96, 48, 112)]))
    rays(p, 64, 128, (255, 244, 200), 18, .14)
    W_ = [(16, 26), (41, 26), (47, 74), (57, 44), (71, 44), (81, 74), (87, 26), (112, 26), (97, 104), (73, 104), (64, 78), (55, 104), (31, 104)]
    m = mask(lambda d, s: d.polygon(s(W_), fill=255))
    sh = np.zeros_like(m)
    for i in range(1, 8):
        sh |= np.roll(np.roll(m, i, 0), i // 2, 1)
    dark = grow(m | sh, 3)
    p.put(dark, (44, 24, 62))
    p.put(grow(sh, 1), (92, 44, 92))
    p.put(grow(m, 2), (255, 250, 232))
    q = Pic()
    q.put(YY >= 0, ramp((YY - 24) / 46.0, [(56, 132, 222), (92, 172, 238), (154, 214, 246), (222, 242, 236)]))
    d = np.hypot(XX - 99, YY - 40)
    q.put(d < 9, (255, 214, 92))
    q.put(d < 7, (255, 240, 160))
    for x0, y0, w in ((36, 40, 30), (64, 52, 26), (92, 50, 30)):
        h = y0 + np.abs(M.XS - x0) * 1.12 + (noise(5 + x0, 5) - .5) * 5
        b = YY >= h[None, :]
        q.put(b, (92, 104, 168))
        q.put(b & (XX < x0 + (noise2(3, 5) - .5) * 8), (134, 150, 206))
        sn = b & (YY < h[None, :] + 6 + noise(9, 4)[None, :] * 7) & (np.abs(XX - x0) < 13)
        q.put(sn, (246, 250, 255))
        q.put(sn & (XX > x0 + 1), (200, 214, 240))
    g = (82 - noise(4, 20) * 5).astype(int)
    q.put(YY >= g[None, :], (34, 104, 84))
    for x, h in ((24, 26), (34, 20), (44, 30), (55, 22), (66, 28), (76, 20), (86, 30), (97, 22), (106, 28)):
        pine(q, x, int(g[x]) + 9, h, ((104, 200, 112), (56, 152, 96), (30, 106, 86), (92, 60, 52)))
    q.put(YY >= 91, ramp((YY - 91) / 14.0 + (noise2(8, 4) - .5) * .5, [(168, 222, 92), (106, 184, 78), (62, 140, 74)]))
    p.a[m] = q.a[m]
    e = m & ~np.roll(m, 1, 0)
    p.a[e] = p.a[e] * .4 + A3((255, 255, 255)) * .6
    p.mono = m
    return p


# ---------------------------------------------------------------- 2. gece kampı
def kamp():
    p = Pic()
    p.put(YY >= 0, ramp(YY / 96.0, [(18, 18, 58), (28, 34, 88), (38, 62, 122), (56, 104, 150), (96, 156, 170)]))
    r = np.random.RandomState(4)
    for _ in range(60):
        x, y = r.randint(0, N), r.randint(0, 66)
        p.px(x, y, (255, 255, 255), .4 + .6 * r.rand())
        if r.rand() < .25:
            for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                p.px(x + a, y + b, (200, 220, 255), .6)
    p.glow(88, 36, 44, (70, 70, 80))
    d = np.hypot(XX - 88, YY - 36)
    p.put(d < 19, (255, 246, 214))
    p.put((d < 19) & (np.hypot(XX - 82, YY - 31) > 19), (232, 208, 176))
    for a, b, q in ((-6, -4, 4), (6, 5, 3), (3, -9, 2.4), (-4, 8, 2.6)):
        p.put(np.hypot(XX - 88 - a, YY - 36 - b) < q, (240, 222, 184))
    for x, h, by in ((8, 50, 92), (24, 40, 90), (118, 54, 92), (104, 40, 90), (42, 30, 88), (90, 28, 88), (64, 26, 86)):
        pine(p, x, by, h, ((44, 104, 108), (26, 74, 92), (16, 50, 74), (30, 26, 48)))
    p.put(YY >= 86 - noise(3, 30)[None, :] * 3, ramp((YY - 84) / 44.0 + (noise2(6, 6, 3) - .5) * .5, [(110, 178, 88), (66, 134, 82), (38, 96, 80), (24, 64, 72)]))
    p.glow(82, 104, 54, (150, 74, 10), 1, .7)
    ap, bl, br = (46, 42), (12, 104), (80, 104)                                # çadır
    t = mask(lambda d, s: d.polygon(s([ap, bl, br]), fill=255))
    lf = mask(lambda d, s: d.polygon(s([ap, bl, (56, 104)]), fill=255))
    p.put(grow(t, 2), (52, 24, 44))
    p.put(t, (190, 88, 58))
    p.put(lf, (246, 152, 72))
    st = (((XX + YY // 2) // 6) % 3 == 0)
    p.put(lf & st, (255, 190, 104))
    dr = mask(lambda d, s: d.polygon(s([(48, 58), (34, 104), (60, 104)]), fill=255))
    p.put(dr, (66, 30, 50))
    p.put(mask(lambda d, s: d.polygon(s([(48, 58), (52, 104), (60, 104)]), fill=255)), (142, 62, 56))
    p.box(44, 48, 36, 44, (110, 66, 52))
    mono = t & ~dr
    fx, fy = 92, 110                                                         # ateş
    for a, b in ((-1, 1), (1, -1)):
        lg = mask(lambda d, s: d.line(s([(fx - 13, fy + 4 * a), (fx + 13, fy + 4 * b)]), fill=255, width=22))
        p.put(grow(lg, 1), (52, 24, 44))
        p.put(lg, (156, 92, 58))
        p.put(lg & ~np.roll(lg, 1, 0), (206, 134, 82))
        mono |= lg
    fl = [(fx - 12, fy - 2), (fx - 14, fy - 14), (fx - 8, fy - 22), (fx - 7, fy - 15), (fx - 1, fy - 36), (fx + 5, fy - 20), (fx + 9, fy - 27), (fx + 13, fy - 12), (fx + 11, fy - 2)]
    for k, c in ((1, (222, 74, 44)), (.74, (255, 144, 48)), (.46, (255, 220, 96)), (.22, (255, 252, 214))):
        m = mask(lambda d, s: d.polygon(s([(fx + (x - fx) * k, fy - 1 + (y - fy + 1) * k) for x, y in fl]), fill=255))
        if k == 1:
            p.put(grow(m, 1), (110, 30, 40))
            mono = (mono & ~grow(m, 2)) | m
        p.put(m, c)
    p.mono = mono | (d < 15)
    return p


# ---------------------------------------------------------------- 3. kalkan, kılıç ve balta
def kalkan():
    p = Pic()
    p.put(YY >= 0, ramp(np.hypot(XX - 64, YY - 58) / 86.0, [(96, 206, 196), (52, 158, 172), (34, 106, 142), (30, 62, 104)]))
    rays(p, 64, 60, (214, 255, 240), 12, .13)

    mono = np.zeros((N, N), bool)

    def tool(sgn):
        nonlocal mono
        c = lambda x, y: (64 + sgn * x, y)
        o = (38, 26, 44)
        if sgn > 0:                                                          # kılıç: sol alttan sağ üste
            bl = mask(lambda d, s: d.polygon(s([c(-22, 84), c(-30, 76), c(36, 10), c(48, 6), c(44, 18)]), fill=255))
            ed = mask(lambda d, s: d.polygon(s([c(-26, 80), c(-30, 76), c(36, 10), c(48, 6)]), fill=255))
            gd = mask(lambda d, s: d.line(s([c(-38, 72), c(-18, 92)]), fill=255, width=26))
            hd = mask(lambda d, s: d.line(s([c(-28, 82), c(-43, 97)]), fill=255, width=24))
            pm = mask(lambda d, s: d.ellipse([v * 4 for v in at(14, 96) + at(23, 105)], fill=255))
            mono = (mono & ~grow(bl | hd, 2)) | bl | gd | hd | pm
            for m in (bl, gd, hd, pm):
                p.put(grow(m, 2), o)
            p.put(bl, (186, 200, 226))
            p.put(ed, (246, 251, 255))
            p.put(hd, (150, 84, 54))
            p.put(gd, (255, 206, 88))
            p.put(pm, (255, 206, 88))
        else:                                                                # balta: sağ alttan sol üste
            hd = mask(lambda d, s: d.line(s([c(-42, 102), c(34, 20)]), fill=255, width=26))
            ax = mask(lambda d, s: d.polygon(s([c(22, 20), c(30, 8), c(46, 4), c(56, 14), c(58, 34), c(48, 48), c(44, 38), c(34, 34)]), fill=255))
            e = mask(lambda d, s: d.polygon(s([c(46, 4), c(56, 14), c(58, 34), c(48, 48), c(50, 32), c(48, 16)]), fill=255))
            mono |= hd | ax
            for m in (hd, ax):
                p.put(grow(m, 2), o)
            p.put(hd, (176, 106, 62))
            p.put(hd & ~np.roll(np.roll(hd, 2, 0), 2, 1), (222, 150, 90))
            p.put(ax, (142, 156, 188))
            p.put(e, (232, 242, 252))
    tool(-1)
    tool(1)
    sh = [(64, 24), (80, 30), (98, 32), (97, 64), (88, 86), (64, 106), (40, 86), (31, 64), (30, 32), (48, 30)]
    m = mask(lambda d, s: d.polygon(s(sh), fill=255))
    inn = mask(lambda d, s: d.polygon(s([(64 + (x - 64) * .80, 64 + (y - 64) * .80) for x, y in sh]), fill=255))
    mono = (mono & ~grow(m, 3)) | (m & ~grow(inn, 1))
    p.put(grow(m, 3), (38, 26, 44))
    p.put(m, ramp((XX - 30) / 68.0 + (YY - 24) / 160.0, [(255, 226, 130), (246, 186, 76), (208, 138, 60), (156, 92, 54)]))
    p.put(grow(inn, 1), (92, 50, 44))
    pl = ((XX - 38) // 9) % 2
    p.put(inn, np.where(pl[..., None] == 0, A3((160, 98, 62)), A3((140, 82, 56))) + ((noise2(7, 3, 12) - .5) * 26)[..., None])
    p.put(inn & ((XX - 38) % 9 == 0), (104, 60, 48))
    for x, y in ((64, 29), (91, 38), (37, 38), (84, 84), (44, 84), (64, 101)):
        x, y = at(x, y)
        p.put(np.hypot(XX - x, YY - y) < 2.3, (255, 246, 196))
    lf = [(64, 38), (72, 50), (84, 52), (78, 62), (82, 74), (70, 74), (64, 84), (58, 74), (46, 74), (50, 62), (44, 52), (56, 50)]      # yaprak
    m = mask(lambda d, s: d.polygon(s(lf), fill=255))
    p.mono = mono | m
    p.put(grow(m, 2), (30, 60, 52))
    p.put(m, ramp((XX - 44) / 40.0 + (YY - 40) / 90.0, [(190, 246, 120), (108, 208, 92), (52, 158, 84), (32, 118, 80)]))
    for a, b in (((64, 42), (64, 90)), ((64, 66), (54, 57)), ((64, 66), (74, 57)), ((64, 74), (56, 70)), ((64, 74), (72, 70))):
        p.put(mask(lambda d, s: d.line(s([a, b]), fill=255, width=6)), (226, 255, 178))
    return p


# ---------------------------------------------------------------- 4. dev ağaç ve kökündeki kristal
def agac():
    p = Pic()
    p.put(YY >= 0, ramp(YY / 70.0, [(62, 176, 228), (108, 208, 236), (170, 232, 232), (232, 246, 204)]))
    p.glow(64, 40, 64, (60, 50, 20))
    for x, y, w in ((14, 34, 30), (116, 24, 34), (112, 56, 24)):
        M.cloud(p, x, y, w, ((255, 255, 255), (236, 248, 252), (188, 222, 236)), 9 + x)
    n = noise2(3, 7, 5) * .6 + noise2(4, 3) * .4
    gr = 74 - 5 * np.sin(M.XS / 127.0 * math.pi)
    dep = YY - gr[None, :]
    p.put(dep >= 0, ramp(dep / 54.0 + (n - .5) * .55, [(150, 96, 64), (116, 70, 60), (78, 52, 74), (50, 38, 74), (34, 28, 60)]))
    cv = np.hypot((XX - 64) / 34.0, (YY - 104) / 19.0) + (noise2(9, 9) - .5) * .18
    p.put(cv < 1.08, (30, 22, 48))
    p.put(cv < 1, ramp(cv, [(74, 96, 170), (48, 52, 116), (34, 30, 74)]))
    p.glow(64, 104, 40, (40, 110, 150), .9, .7)
    mono = np.zeros((N, N), bool)
    bark = ((196, 128, 78), (152, 90, 62), (108, 60, 54))

    def root(pts, w0):
        nonlocal mono
        for (x0, y0), (x1, y1), w in pts:
            m = mask(lambda d, s: (d.line(s([(x0, y0), (x1, y1)]), fill=255, width=int(w * 4)),
                                   [d.ellipse([(x - w / 2) * 4, (y - w / 2) * 4, (x + w / 2) * 4, (y + w / 2) * 4], fill=255) for x, y in (at(x0, y0), at(x1, y1))]))
            p.put(grow(m, 1), (54, 28, 44))
        for (x0, y0), (x1, y1), w in pts:
            m = mask(lambda d, s: (d.line(s([(x0, y0), (x1, y1)]), fill=255, width=int(w * 4)),
                                   [d.ellipse([(x - w / 2) * 4, (y - w / 2) * 4, (x + w / 2) * 4, (y + w / 2) * 4], fill=255) for x, y in (at(x0, y0), at(x1, y1))]))
            p.put(m, bark[1])
            mono |= m
            p.put(m & ~np.roll(np.roll(m, 1, 0), 1, 1), bark[0])
    root([((60, 74), (40, 86), 7), ((40, 86), (26, 104), 5), ((26, 104), (24, 118), 3), ((40, 86), (22, 88), 3), ((68, 74), (88, 86), 7), ((88, 86), (102, 104), 5), ((102, 104), (104, 118), 3),
          ((88, 86), (108, 86), 3), ((34, 94), (42, 108), 3), ((94, 94), (86, 110), 3)], 7)
    tr = mask(lambda d, s: d.polygon(s([(55, 40), (73, 40), (74, 62), (84, 79), (44, 79), (54, 62)]), fill=255))
    p.put(grow(tr, 2), (54, 28, 44))
    p.put(tr, ramp((XX - 46) / 36.0 + (noise2(12, 3, 14) - .5) * .5, [bark[0], bark[1], bark[2]]))
    cr = np.zeros((N, N), bool)
    for x, y, r in ((64, 24, 21), (42, 32, 17), (86, 32, 17), (30, 44, 12), (98, 44, 12), (52, 44, 14), (76, 44, 14)):
        cr |= np.hypot(XX - x, YY - y) < r
    mono = ((mono | tr) & ~grow(cr, 2)) | cr
    p.put(grow(cr, 2), (20, 58, 58))
    v = (YY - 6) / 52.0 * .75 + (XX - 64) / 150.0 + (noise2(14, 6) - .5) * .7
    p.put(cr, ramp(v, [(206, 246, 112), (132, 214, 88), (68, 168, 84), (34, 118, 80), (24, 86, 74)]))
    p.put((dep >= 0) & (dep < 3 + noise(15, 4)[None, :] * 4) & ~tr, (126, 204, 84))
    p.put((dep >= 0) & (dep < 1.4) & ~tr, (194, 238, 112))
    for x, y in ((42, 28), (60, 14), (82, 26), (70, 38), (94, 42), (34, 44)):       # meyveler
        p.put(np.hypot(XX - x, YY - y) < 3.2, (124, 30, 48))
        p.put(np.hypot(XX - x, YY - y) < 2.4, (248, 92, 80))
        p.px(x - 1, y - 1, (255, 220, 200))
    for cx, by, h, w, a in ((64, 120, 34, 8, 0), (51, 119, 22, 6, -.35), (77, 119, 24, 6, .32)):       # kristal
        t = lambda x, y: (cx + x * math.cos(a) - y * math.sin(a), by + x * math.sin(a) + y * math.cos(a))
        full = [t(-w, 0), t(-w, -h * .68), t(0, -h), t(w, -h * .68), t(w, 0)]
        m = mask(lambda d, s: d.polygon(s(full), fill=255))
        mono = (mono & ~grow(m, 2)) | m
        p.put(grow(m, 1), (22, 40, 92))
        p.put(m, (84, 214, 240))
        p.put(mask(lambda d, s: d.polygon(s([t(-w, 0), t(-w, -h * .68), t(0, -h), t(-w * .2, -h * .62), t(-w * .2, 0)]), fill=255)), (206, 252, 255))
        p.put(mask(lambda d, s: d.polygon(s([t(w * .35, 0), t(w * .35, -h * .6), t(0, -h), t(w, -h * .68), t(w, 0)]), fill=255)), (44, 146, 214))
    p.mono = mono
    p.put((np.hypot((XX - 64) / 30.0, (YY - 121) / 5.0) < 1), (66, 60, 110))
    for x, y in ((14, 96), (18, 112), (112, 100), (118, 116), (10, 84), (116, 88)):
        for a, b in ((0, 0), (1, 0), (0, 1), (2, 1), (1, 2)):
            p.px(x + a, y + b, (255, 204, 92) if x % 4 else (232, 130, 232))
    return p


# id, ad, çizim, ortaya küçültme. İlk sıradaki varsayılandır. Yayımlanan id değişmez, listeden çıkmaz (bkz. WilderaActivity).
LIST = [("harf", "W harfi", harf, .92), ("kamp", "Gece kampı", kamp, .86), ("kalkan", "Kalkan, kılıç ve balta", kalkan, .84), ("agac", "Dev ağaç ve kristal", agac, .92)]


def hepsi():
    import icon44_more
    return LIST + icon44_more.LIST


def ciz(i):
    S[0] = ALL[i][3]
    return ALL[i][2]()


def paket(i, out):
    """Android (uyarlanır zemin 108dp = 192 sanat pikseli, tek renk katmanı, eski yuvarlak köşeli simge) ve oyun içi küçük resim."""
    k = ALL[i][0]
    p = ciz(i)
    im = np.asarray(p.image().convert("RGB"))
    Image.fromarray(np.pad(im, ((32, 32), (32, 32), (0, 0)), mode="edge")).resize((576, 576), 0).save(os.path.join(out, k + "_zemin.png"), optimize=True)
    ys, xs = np.nonzero(p.mono)
    m = Image.fromarray((p.mono * 255).astype("uint8")).crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    q = min(4.0, 4 * 112 / math.hypot(*m.size))
    m = m.resize((int(m.width * q), int(m.height * q)), 0 if q == 4.0 else 1)
    o = Image.new("RGBA", (768, 768), (255, 255, 255, 0))
    o.paste(Image.new("RGBA", m.size, (255, 255, 255, 255)), ((768 - m.width) // 2, (768 - m.height) // 2), m)
    o.resize((432, 432), 1).save(os.path.join(out, k + "_tek.png"), optimize=True)
    r = Image.new("L", (768, 768), 0)
    ImageDraw.Draw(r).rounded_rectangle((16, 16, 751, 751), 150, fill=255)
    e = Image.fromarray(im).resize((768, 768), 0).convert("RGBA")
    e.putalpha(r)
    e.resize((192, 192), 1).save(os.path.join(out, k + "_eski.png"), optimize=True)
    return Image.fromarray(im), e


ALL = LIST


if __name__ == "__main__":
    import make_v1044_icon as _I                                             # icon44_more ile aynı modül (S ortak)
    ALL = _I.ALL = _I.hepsi()
    ciz, paket = _I.ciz, _I.paket
    if len(sys.argv) > 1:                                                   # örnek resimler
        os.makedirs(sys.argv[1], exist_ok=True)
        for i in range(len(ALL)):
            ciz(i).image().convert("RGB").resize((512, 512), 0).save(os.path.join(sys.argv[1], "simge44_%d.png" % (i + 1)), optimize=True)
    else:
        import json
        a, g = os.path.join(M.ROOT, "android", "simge"), os.path.join(M.ROOT, "assets", "simge")
        os.makedirs(a, exist_ok=True)
        os.makedirs(g, exist_ok=True)
        for i in range(len(ALL)):
            im, e = paket(i, a)
            im.save(os.path.join(g, ALL[i][0] + ".png"), optimize=True)
            if not i:
                im.resize((512, 512), 0).save(os.path.join(M.ROOT, "assets", "branding", "icon.png"), optimize=True)
        for y in (a, g):
            with open(os.path.join(y, "simgeler.json"), "w", encoding="utf-8") as f:
                json.dump([{"id": x[0], "ad": x[1]} for x in ALL], f, ensure_ascii=False)
