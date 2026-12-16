"""'Doğal' doku paketi stil rehberi (tüm Doğal görselleri bu yardımcılarla çizilir).

Kurallar
- Sanat pikseli: oyunla aynı (karo 16x16, dünya PS=2). Yüksek yoğunluk yok: her piksel görünür.
- Işık sol üstten. Renk rampaları 5-7 ton; gölgeler maviye/mora, ışıklar sarıya kayar (düz gri ton yok).
- Nesnelerde 1 piksel sıcak koyu dış çizgi (OUTLINE); zeminlerde çizgi yok.
- Zeminler düşük kontrastlı: taban dokusu periyodik (karo kendiyle ve aynı türün varyantlarıyla dikişsiz),
  detaylar seyrek ve küçük (2-4 piksel).
"""
import colorsys
import numpy as np

OUTLINE = (38, 26, 24, 255)


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ramp(base, n=6, spread=0.42, hue_dark=0.035, hue_light=-0.02, sat_dark=0.05):
    """base etrafında koyudan açığa n ton. Koyular maviye (hue+), açıklar sarıya (hue-) kayar."""
    r, g, b = [c / 255.0 for c in hexrgb(base)]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    out = []
    for i in range(n):
        t = i / (n - 1) - 0.5                      # -0.5 .. 0.5
        hh = (h + (hue_dark * -t * 2 if t < 0 else hue_light * t * 2)) % 1.0
        ll = min(0.97, max(0.04, l + t * spread))
        ss = min(1.0, max(0.0, s + (sat_dark * -t * 2 if t < 0 else -0.05 * t)))
        rr, gg, bb = colorsys.hls_to_rgb(hh, ll, ss)
        out.append((int(rr * 255), int(gg * 255), int(bb * 255), 255))
    return out


def periodic_noise(rng, size=16, cells=4):
    """size x size, kendisiyle dikişsiz (periyodik) yumuşak değer gürültüsü, 0..1."""
    g = rng.random((cells, cells))
    out = np.zeros((size, size))
    step = size / cells
    for y in range(size):
        for x in range(size):
            fx, fy = x / step, y / step
            x0, y0 = int(fx) % cells, int(fy) % cells
            x1, y1 = (x0 + 1) % cells, (y0 + 1) % cells
            tx, ty = fx - int(fx), fy - int(fy)
            tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
            a = g[y0, x0] * (1 - tx) + g[y0, x1] * tx
            b = g[y1, x0] * (1 - tx) + g[y1, x1] * tx
            out[y, x] = a * (1 - ty) + b * ty
    return out


class Img:
    """Küçük RGBA tuval (üstten alta satırlar)."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 4), np.uint8)

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h and c is not None:
            self.a[y, x] = c

    def get(self, x, y):
        return tuple(self.a[y % self.h, x % self.w])

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.px(x, y, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1.0:
                    self.px(x, y, c)

    def outline(self, c=OUTLINE):
        m = self.a[..., 3] > 0
        e = np.zeros_like(m)
        e[1:] |= m[:-1]; e[:-1] |= m[1:]; e[:, 1:] |= m[:, :-1]; e[:, :-1] |= m[:, 1:]
        e &= ~m
        self.a[e] = c

    def to_pil(self):
        from PIL import Image
        return Image.fromarray(self.a, "RGBA")


def shade_by_light(img, ramp_, mask_fn=None):
    """Doldurulmuş bir şekli sol üst ışığa göre rampadan tonlar (merkeze göre yön)."""
    m = img.a[..., 3] > 0
    ys, xs = np.nonzero(m)
    if not len(xs):
        return
    cx, cy = xs.mean(), ys.mean()
    rx, ry = max(1, xs.ptp() / 2), max(1, ys.ptp() / 2)
    n = len(ramp_)
    for y, x in zip(ys, xs):
        d = -((x - cx) / rx * 0.6 + (y - cy) / ry * 0.8)      # sol üst +
        i = int(round((d + 1) / 2 * (n - 1)))
        img.a[y, x] = ramp_[max(0, min(n - 1, i))]
