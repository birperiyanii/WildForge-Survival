"""v1.0.0.3.5: yeni yeraltı canlıları, vinç ve kirlilik filtreleri için temel paket görselleri.

Canlılar, aynı biçimdeki mevcut bir canlının iki karesinden renk dönüşümüyle türetilir (oyunun piksel stiliyle uyumlu
kalsın diye). Vinç ve filtreler küçük piksel çizimlerdir. Diğer doku paketleri bu adları bulamazsa temel pakete düşer.
Çalıştırma: python tools/make_v1035_sprites.py"""

import colorsys
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "sprites")

# yeni tür -> (temel tür, ton kaydırma 0..1, doygunluk çarpanı, parlaklık çarpanı, ölçek)
CREATURES = {
    "glow_moth": ("glow_bug", 0.10, 1.1, 1.25, 1.0),
    "frost_moth": ("glow_bug", 0.52, 0.7, 1.2, 1.0),
    "prism_wisp": ("glow_bug", 0.78, 1.3, 1.35, 1.1),
    "crystal_snail": ("ice_beetle", 0.70, 1.2, 1.15, 0.9),
    "cave_crayfish": ("lava_crab", 0.55, 0.6, 0.85, 0.85),
    "magma_slug": ("blind_salamander", 0.02, 1.4, 1.05, 1.0),
    "spore_shambler": ("spore_toad", 0.20, 0.9, 0.95, 1.5),
    "lava_salamander": ("ember_lizard", 0.98, 1.3, 1.1, 1.15),
    "ruin_sentinel": ("clockwork_beetle", 0.08, 0.5, 0.8, 1.7),
    "shadow_stalker": ("cave_lurker", 0.75, 0.6, 0.55, 1.15),
    "cave_eel": ("snake", 0.55, 0.9, 0.9, 1.0),
    "golden_beetle": ("cave_beetle", 0.12, 1.6, 1.35, 0.9),
    "ghost_fish": ("swamp_fish", 0.50, 0.25, 1.5, 1.0),
    "echo_bat": ("bat", 0.62, 0.8, 1.1, 1.0),
}


def _recolor(im, dh, ks, kv):
    im = im.convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            h = (h + dh) % 1.0
            s = max(0.0, min(1.0, s * ks))
            v = max(0.0, min(1.0, v * kv))
            rr, gg, bb = colorsys.hsv_to_rgb(h, s, v)
            px[x, y] = (int(rr * 255), int(gg * 255), int(bb * 255), a)
    return im


def make_creatures():
    made = []
    for kind, (base, dh, ks, kv, sc) in CREATURES.items():
        for f in (0, 1):
            src = os.path.join(OUT, "%s_%d.png" % (base, f))
            if not os.path.exists(src):
                continue
            im = _recolor(Image.open(src), dh, ks, kv)
            if sc != 1.0:
                im = im.resize((max(4, int(im.width * sc)), max(4, int(im.height * sc))), Image.NEAREST)
            im.save(os.path.join(OUT, "%s_%d.png" % (kind, f)))
            made.append(kind)
    return sorted(set(made))


def _px(draw, pts, col):
    for x, y in pts:
        draw.point((x, y), fill=col)


def crane(size=(22, 26)):
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    wood, dark, rope, iron = (150, 104, 58, 255), (92, 60, 32, 255), (214, 190, 140, 255), (110, 112, 120, 255)
    d.rectangle((3, 22, 18, 25), fill=dark)                 # taban
    d.rectangle((4, 21, 17, 22), fill=wood)
    d.rectangle((6, 4, 8, 21), fill=wood)                   # direk
    d.line((7, 4, 7, 21), fill=dark)
    d.rectangle((6, 3, 20, 5), fill=wood)                   # kol
    d.line((6, 5, 20, 5), fill=dark)
    d.line((8, 8, 14, 5), fill=dark)                        # destek
    d.line((19, 6, 19, 15), fill=rope)                      # halat
    d.rectangle((16, 15, 21, 18), fill=iron)                # sepet / kanca
    d.rectangle((17, 16, 20, 17), fill=(80, 82, 90, 255))
    d.ellipse((2, 13, 6, 17), outline=iron)                 # çıkrık
    d.point((4, 15), fill=dark)
    return im


def filter_obj(kind):
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    frame, dark = (120, 84, 48, 255), (72, 48, 26, 255)
    body = {"moss_filter": (78, 132, 64, 255), "reed_filter": (176, 160, 92, 255),
            "charcoal_filter": (52, 52, 58, 255)}[kind]
    hi = {"moss_filter": (120, 178, 92, 255), "reed_filter": (214, 198, 128, 255),
          "charcoal_filter": (96, 96, 104, 255)}[kind]
    d.rectangle((2, 3, 13, 14), fill=frame)
    d.rectangle((3, 4, 12, 13), fill=body)
    for y in range(5, 13, 2):
        d.line((4, y, 11, y), fill=hi)
    d.rectangle((2, 14, 13, 15), fill=dark)
    d.rectangle((5, 1, 10, 3), fill=dark)
    if kind == "reed_filter":
        d.line((7, 0, 7, 4), fill=(80, 150, 210, 255))
    return im


def icon_of(im):
    """16×16 ikon: nesneyi sığdırır."""
    w, h = im.size
    k = min(16.0 / w, 16.0 / h)
    small = im.resize((max(1, int(w * k)), max(1, int(h * k))), Image.NEAREST)
    out = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    out.paste(small, ((16 - small.width) // 2, (16 - small.height) // 2), small)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    made = make_creatures()
    c = crane()
    c.save(os.path.join(OUT, "crane.png"))
    icon_of(c).save(os.path.join(OUT, "icon_crane.png"))
    for k in ("moss_filter", "reed_filter", "charcoal_filter"):
        f = filter_obj(k)
        f.save(os.path.join(OUT, k + ".png"))
        icon_of(f).save(os.path.join(OUT, "icon_%s.png" % k))
    src = os.path.join(OUT, "ui_plank_green.png")          # ana menü Çıkış düğmesi için kırmızı levha
    if os.path.exists(src):
        _recolor(Image.open(src), -0.30, 1.05, 0.95).save(os.path.join(OUT, "ui_plank_red.png"))
    print("canlılar:", ", ".join(made))
    print("nesneler: crane, moss_filter, reed_filter, charcoal_filter (+ ikonlar)")


if __name__ == "__main__":
    main()
