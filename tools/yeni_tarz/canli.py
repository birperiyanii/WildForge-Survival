"""v1.0.0.3.8 Yeni Tarz canlılar: Klasik çizimin şekli ve hareket kareleri korunur, bitki ve yapılarla aynı yeni tarza
çevrilir (4 kademeli renk rampası, ışık sol üstten, koyu mor dış çizgi)."""
import os, re, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from restyle import restyle  # noqa: E402


def files(src, kinds):
    out = []
    names = set(f[:-4] for f in os.listdir(src) if f.endswith(".png"))
    for k in kinds:
        for b in sorted(names):
            if b == k or re.match(re.escape(k) + r"(@[a-z_]+)?(_[0-9]+)$", b) or re.match(re.escape(k) + r"@[a-z_]+$", b):
                out.append(b)
    return sorted(set(out))


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    kinds = sys.argv[3].split(",")
    os.makedirs(dst, exist_ok=True)
    fl = files(src, kinds)
    for b in fl:
        restyle(Image.open(os.path.join(src, b + ".png")), shift=0.3).save(os.path.join(dst, b + ".png"))
    print(len(fl))
