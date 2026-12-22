"""v1.0.0.3.5 görsel düzeltmeleri (kullanıcının v1.0.0.3.4 cihaz testi):

- Lifi toplanmış çalı (…_bare) meyvesi toplanmış çalıyla (…_picked) aynı görünüyordu. Çıplak çalı artık seyrek
  yapraklı, dalları görünen bir çalıdır. Temel çizim (assets/sprites) ve Doğal paket düzeltilir; Gerçekçi, Retro ve
  Çizgi Film paketleri Doğal'dan üretildiği için (tools/make_style_packs.py) onlara da yansır.

Kullanım: python3 tools/make_v1035_fixes.py"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIRS = [os.path.join(ROOT, "assets", "sprites"), os.path.join(ROOT, "assets", "packs", "dogal")]
BUSHES = ("bush", "fruit_bush", "winter_bush")


def _h(x, y):
    v = (x * 73856093) ^ (y * 19349663)
    return (v ^ (v >> 13)) & 0xFF


def bare_from_picked(im, snow=False):
    """Yaprakların yarısından çoğu dökülür, gövde ve dallar ortaya çıkar, renk kışa döner."""
    im = im.convert("RGBA")
    w, h = im.size
    px = im.load()
    box = im.getbbox() or (0, 0, w, h)
    x0, y0, x1, y1 = box
    cx = (x0 + x1) / 2.0
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    op = out.load()
    s = max(1, w // 18)                                   # piksel bloğu (Doğal paket 3× ayrıntılı)
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < 40:
                continue
            lum = (r * 3 + g * 6 + b) / 10.0
            edge = lum < 45                                # koyu dış çizgi
            ry = (y - y0) / float(max(1, y1 - y0))
            keep = _h(x // s, y // s) < (150 if ry > 0.55 else 105)
            if snow and lum > 200:
                keep = _h(x // s, y // s) < 120
            if not keep and not (edge and ry > 0.75):
                continue
            k = 0.78                                       # solgun, kurumaya yüz tutmuş yaprak
            gr = (r + g + b) / 3.0
            op[x, y] = (int((r * 0.6 + gr * 0.4) * k + 18), int((g * 0.6 + gr * 0.4) * k + 6),
                        int((b * 0.6 + gr * 0.4) * k), a)
    # gövde ve dallar (V biçimi + orta dal), yaprakların ÖNÜNDE
    bark, dark = (112, 76, 44, 255), (70, 46, 26, 255)
    base_y = y1 - max(1, (y1 - y0) // 6)
    top_y = y0 + max(1, (y1 - y0) // 5)
    t = max(1, s)

    def line(xa, ya, xb, yb):
        n = max(abs(xb - xa), abs(yb - ya), 1)
        for i in range(n + 1):
            xx = int(round(xa + (xb - xa) * i / float(n)))
            yy = int(round(ya + (yb - ya) * i / float(n)))
            for dx in range(t):
                for dy in range(t):
                    if 0 <= xx + dx < w and 0 <= yy + dy < h:
                        op[xx + dx, yy + dy] = bark if dx < t - 1 or t == 1 else dark
    span = (x1 - x0) * 0.34
    line(int(cx), base_y, int(cx - span), top_y + (y1 - y0) // 6)
    line(int(cx), base_y, int(cx + span), top_y + (y1 - y0) // 5)
    line(int(cx), base_y, int(cx + span * 0.1), top_y)
    line(int(cx - span * 0.55), int(top_y + (y1 - y0) * 0.35), int(cx - span * 0.9), top_y)
    return out


def main():
    n = 0
    for d in DIRS:
        for b in BUSHES:
            src = os.path.join(d, b + "_picked.png")
            if not os.path.exists(src):
                continue
            bare_from_picked(Image.open(src), snow=b.startswith("winter")).save(os.path.join(d, b + "_bare.png"))
            n += 1
    print("çıplak çalı görselleri:", n)


if __name__ == "__main__":
    main()
