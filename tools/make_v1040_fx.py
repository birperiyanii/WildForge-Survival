"""1.0.0.4 kıyı dalgası gürültü dokusu (assets/fx/wave_noise.png, 128×128, kenarları kesintisiz).
R: kıyı boyunca gecikme, G: varış uzaklığı, B: köpük danteli; ikinci resim
wave_grain.png R: ince dantel, G: tane. Kullanım: python tools/make_v1040_fx.py (numpy + Pillow; yalnız geliştirme)."""
import os

import numpy as np
from PIL import Image

N = 128
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fx")


def noise(cells, seed):
    g = np.random.RandomState(seed).rand(cells, cells)
    p = np.arange(N) * cells / float(N)
    i = p.astype(int)
    f = p - i
    f = f * f * (3 - 2 * f)
    j = (i + 1) % cells
    fy, fx = f[:, None], f[None, :]
    return (g[np.ix_(i, i)] * (1 - fx) * (1 - fy) + g[np.ix_(i, j)] * fx * (1 - fy) +
            g[np.ix_(j, i)] * (1 - fx) * fy + g[np.ix_(j, j)] * fx * fy)


def main():
    os.makedirs(OUT, exist_ok=True)
    grain = np.random.RandomState(23).rand(N, N)
    a = np.dstack([noise(6, 3), noise(7, 5), noise(42, 11)])
    b = np.dstack([noise(64, 17), grain, np.random.RandomState(29).rand(N, N)])
    for n, im in (("wave_noise", a), ("wave_grain", b)):
        Image.fromarray(np.clip(im * 255, 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT, n + ".png"))


if __name__ == "__main__":
    main()
