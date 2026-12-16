"""Kullanıcı varlık sayfalarından kutu içindeki nesneyi saydam arka planla çıkarır (ortak yardımcılar).
mode="gray": sıcak gri gürültülü zemin; mode="navy": koyu lacivert ızgaralı zemin."""
from collections import deque
import numpy as np
from PIL import Image
from scipy import ndimage as nd


def bg_mask(c, mode="gray", warm_min=-3, dark=False, bg_hi=182):
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    mx = c.max(2)
    sat = mx - c.min(2)
    if mode == "navy":
        bg = ((b - r) >= 12) & ((b - g) >= 6) & (mx < 84)
    else:
        bg = (sat < 40) & ((r - b) >= warm_min) & (mx > 50) & (mx < bg_hi)
    if dark:
        bg |= mx < 78
    return bg


def extract(arr, box, mode="gray", warm_min=-3, dark=False, peel=3, drop_below=True, peel_hi=182, peel_sat=40, bg_hi=182, crop=True):
    x0, y0, x1, y1 = box
    c = arr[max(0, y0):y1, max(0, x0):x1].astype(int)
    H, W, _ = c.shape
    bg = bg_mask(c, mode, warm_min, dark, bg_hi)
    seen = np.zeros((H, W), bool)
    q = deque()
    for yy in range(H):
        for xx in (0, W - 1):
            if bg[yy, xx] and not seen[yy, xx]:
                seen[yy, xx] = True; q.append((yy, xx))
    for xx in range(W):
        for yy in (0, H - 1):
            if bg[yy, xx] and not seen[yy, xx]:
                seen[yy, xx] = True; q.append((yy, xx))
    while q:
        yy, xx = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = yy + dy, xx + dx
            if 0 <= ny < H and 0 <= nx < W and not seen[ny, nx] and bg[ny, nx]:
                seen[ny, nx] = True; q.append((ny, nx))
    hole, nh = nd.label(bg & ~seen)                 # kapalı zemin boşlukları
    if nh:
        hs = nd.sum(bg & ~seen, hole, range(1, nh + 1))
        for k in range(nh):
            if hs[k] >= 30:
                seen |= hole == k + 1
    if mode == "gray" and peel:                       # gri hale soyma (koyu dış çizgide durur)
        mx = c.max(2); sat = mx - c.min(2)
        grayish = (sat < peel_sat) & (mx > 50) & (mx < peel_hi)
        for _ in range(peel):
            nb = np.zeros((H, W), bool)
            nb[1:] |= seen[:-1]; nb[:-1] |= seen[1:]; nb[:, 1:] |= seen[:, :-1]; nb[:, :-1] |= seen[:, 1:]
            seen = seen | (nb & grayish)
    fg = ~seen
    lab, n = nd.label(fg)
    if n > 1:
        sz = nd.sum(fg, lab, range(1, n + 1))
        big = int(np.argmax(sz)) + 1
        sl = nd.find_objects(lab)
        by1 = sl[big - 1][0].stop
        keep = [big]
        for k in range(1, n + 1):
            if k == big or sz[k - 1] < 8:
                continue
            ys, xs = sl[k - 1]
            if xs.start == 0 or xs.stop == W:          # komşu öğeden taşan parça
                continue
            if drop_below and ys.start >= by1 - 3:   # ana nesnenin altındaki etiket yazısı
                continue
            if sz[k - 1] >= max(8, sz.max() * 0.01):
                keep.append(k)
        fg = np.isin(lab, keep)
    im = Image.fromarray(np.dstack([c.astype(np.uint8), (fg * 255).astype(np.uint8)]), "RGBA")
    if not crop:
        return im
    bb = im.getbbox()
    return im.crop(bb) if bb else im


def fit(im, tw, th, k=3, by="both"):
    """tw x th sanat pikseline (k kat yoğunlukla) en-boy oranı korunarak sığdırır."""
    s = min(k * tw / im.width, k * th / im.height)
    return im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)


def square_icon(im, size=48):
    s = max(im.size)
    sq = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    sq.paste(im, ((s - im.width) // 2, (s - im.height) // 2))
    return sq.resize((size, size), Image.LANCZOS)
