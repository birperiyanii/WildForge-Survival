"""Kullanıcının 20x20 ikon sayfalarını hücrelere böler, gri gürültülü arka planı kenardan taşma doldurmayla siler.
Kullanım: python3 tools/cut_grid_sheet.py <sayfa.png> <çıkış_klasörü> [n=20]"""
import sys, os
from collections import deque
import numpy as np
from PIL import Image


def clean(cell, warm_min=-3, peel=4):
    a = np.array(cell.convert("RGB")).astype(int)
    h, w, _ = a.shape
    mx, mn = a.max(2), a.min(2)
    sat = mx - mn
    warm = (a[:, :, 0] - a[:, :, 2]) >= warm_min                # zemin sıcak gri (R>B); demir/çelik ikonlar soğuk gri
    bg = (sat < 40) & warm & (mx > 50) & (mx < 176)          # ölçülen zemin: parlaklık %99.7 < 171
    seen = np.zeros((h, w), bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if bg[y, x]:
                seen[y, x] = True; q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if bg[y, x] and not seen[y, x]:
                seen[y, x] = True; q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not seen[ny, nx] and bg[ny, nx]:
                seen[ny, nx] = True; q.append((ny, nx))
    # kapalı boşluklar (kolye halkasının içi gibi): kenara değmeyen büyük zemin renkli bölgeler de silinir
    from scipy import ndimage as _nd0
    lab0, n0 = _nd0.label(bg & ~seen)
    if n0:
        sz = _nd0.sum(bg & ~seen, lab0, range(1, n0 + 1))
        for k in range(n0):
            if sz[k] >= 40:
                seen |= lab0 == k + 1
    # hale temizliği: saydam alana değen gri piksel (renk tonundan bağımsız) koyu dış çizgiye kadar soyulur
    grayish = (sat < 40) & (mx > 50) & (mx < 176)
    for _ in range(peel):
        t = seen
        nb = np.zeros((h, w), bool)
        nb[1:] |= t[:-1]; nb[:-1] |= t[1:]; nb[:, 1:] |= t[:, :-1]; nb[:, :-1] |= t[:, 1:]
        seen = seen | (nb & grayish)
    alpha = np.where(seen, 0, 255).astype(np.uint8)
    # tek kalan gürültü pikselleri: 4 komşusunun 3'ü saydamsa sil
    t = alpha == 0
    nb = np.zeros_like(alpha, int)
    nb[1:] += t[:-1]; nb[:-1] += t[1:]; nb[:, 1:] += t[:, :-1]; nb[:, :-1] += t[:, 1:]
    alpha[(nb >= 3)] = 0
    # küçük kopuk lekeleri (zemin gürültüsü) at: en büyük parçanın %3'ünden küçük bileşenler
    from scipy import ndimage as _nd
    lab, n = _nd.label(alpha > 0)
    if n > 1:
        sizes = _nd.sum(alpha > 0, lab, range(1, n + 1))
        keep = sizes >= max(14, sizes.max() * 0.06)
        alpha[~np.isin(lab, np.nonzero(keep)[0] + 1)] = 0
    out = np.dstack([a.astype(np.uint8), alpha])
    im = Image.fromarray(out, "RGBA")
    bb = im.getbbox()
    if not bb:
        return None
    im = im.crop(bb)
    s = max(im.size)
    sq = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    sq.paste(im, ((s - im.width) // 2, (s - im.height) // 2))
    return sq.resize((48, 48), Image.NEAREST if s <= 48 else Image.LANCZOS)


def cut(path, out, n=20):
    im = Image.open(path).convert("RGB")
    W, H = im.size
    os.makedirs(out, exist_ok=True)
    for r in range(n):
        for c in range(n):
            x0, x1 = round(c * W / n), round((c + 1) * W / n)
            y0, y1 = round(r * H / n), round((r + 1) * H / n)
            ic = clean(im.crop((x0 + 1, y0 + 1, x1 - 1, y1 - 1)))
            if ic is not None:
                ic.save(os.path.join(out, "%03d.png" % (r * n + c)))


if __name__ == "__main__":
    cut(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 20)
