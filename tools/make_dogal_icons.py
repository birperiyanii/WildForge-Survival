"""'Doğal' paket eşya ikonları: kullanıcının ikon çizimleri (Yeni paket) temel alınır, oyunun piksel diline
dönüştürülür: 24x24, sınırlı palet, keskin saydamlık (kesimden kalan haleler silinir), sıcak koyu dış çizgi."""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from dogal_style import OUTLINE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "source", "yeni_pack")
OUT = os.path.join(ROOT, "assets", "packs", "dogal")
N = 24


def pixel_icon(im, colors=14, peel=2):
    im = im.convert("RGBA")
    bb = im.getbbox()
    im = im.crop(bb)
    s = max(im.size)
    sq = Image.new("RGBA", (s, s))
    sq.paste(im, ((s - im.width) // 2, (s - im.height) // 2))
    small = sq.resize((N - 2, N - 2), Image.BOX)              # 1 px kenar payı (dış çizgi için)
    a = np.array(small).astype(int)
    alpha = a[..., 3]
    keep = alpha > 120
    # hale: düşük doygunluklu, arka plan grisi tonları kenarda kaldıysa at
    mx, mn = a[..., :3].max(2), a[..., :3].min(2)
    warm_gray = (mx - mn < 26) & (mx > 60) & (mx < 182) & ((a[..., 0] - a[..., 2]) > -4)
    for _ in range(peel):                                    # kenardan içeri hale soyma
        edge = np.zeros_like(keep)
        edge[1:] |= ~keep[:-1]; edge[:-1] |= ~keep[1:]; edge[:, 1:] |= ~keep[:, :-1]; edge[:, :-1] |= ~keep[:, 1:]
        keep &= ~(warm_gray & edge)
    from scipy import ndimage as nd                          # kopuk küçük lekeler
    lab, n = nd.label(keep)
    if n > 1:
        sz = nd.sum(keep, lab, range(1, n + 1))
        keep = np.isin(lab, np.nonzero(sz >= max(4, sz.max() * 0.08))[0] + 1)
    rgb = Image.fromarray(a[..., :3].astype(np.uint8))
    q = np.array(rgb.quantize(colors=colors, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGB"))
    out = np.zeros((N, N, 4), np.uint8)
    out[1:N - 1, 1:N - 1, :3] = q
    out[1:N - 1, 1:N - 1, 3] = np.where(keep, 255, 0)
    m = out[..., 3] > 0
    e = np.zeros_like(m)
    e[1:] |= m[:-1]; e[:-1] |= m[1:]; e[:, 1:] |= m[:, :-1]; e[:, :-1] |= m[:, 1:]
    e &= ~m
    out[e] = OUTLINE
    return Image.fromarray(out, "RGBA")


# kaynakta zaten temiz kesilmiş, gri gövdeli ikonlar: soyma kapalı (gövdeyi yemesin)
NO_PEEL = {"fishing_rod", "stonecutter", "furnace", "amethyst_necklace", "bedroll", "fish_trout", "porridge",
           "stone_brick", "stone_idol", "anvil", "ash", "bowl_milk", "steel_hammer", "steel_ingot", "iron_ingot",
           "silver_ingot", "explorer_amulet", "jewelry", "fine_rod", "minecart", "rail"}
# kaynak çizimi sorunlu olanlar: Doğal paketin kendi dünya görselinden ikon
PLACEABLE = ["workbench", "furnace", "anvil", "weapon_bench", "armor_bench", "leather_bench", "loom", "stonecutter",
             "jewelry", "alchemy", "mechanic", "crystal_table", "chest", "bed", "bedroll", "table", "chair", "shelf",
             "lamp", "stove", "cooking_pot", "oven", "ember_grill", "campfire", "display_case", "display_shelf",
             "aquarium", "pedestal", "flower_pot", "painting", "rug", "tent", "camp_flag", "feeder", "water_trough",
             "pet_bed", "spike_trap", "bear_trap", "pressure_plate", "wood_door", "mech_door", "wood_floor",
             "wood_roof", "wood_fence", "rail_stop", "minecart", "boat", "raft", "elevator"]
FROM_WORLD = {"stone": "rock", "tin_ore": "ore_tin_ore", "copper_ore": "ore_copper_ore", "iron_ore": "ore_iron_ore",
              "silver_ore": "ore_silver_ore", "gold_ore": "ore_gold_ore", "coal": "ore_coal"}


def draw_specials():
    """Kaynak çizimi bozuk olan birkaç ikon elle çizilir."""
    from dogal_style import Img, ramp
    W = ramp("#9a6a3e", n=6, spread=0.44)
    rod = Img(N, N)                                          # olta: çapraz kamış, misina, şamandıra
    for k in range(18):
        rod.px(3 + k, 20 - k, W[4] if k % 4 else W[2]); rod.px(4 + k, 20 - k, W[2])
    for y in range(3, 15):
        rod.px(21, y, (220, 220, 230, 255))
    rod.px(20, 15, (220, 50, 50, 255)); rod.px(21, 15, (220, 50, 50, 255)); rod.px(20, 16, (240, 240, 240, 255))
    rod.px(21, 16, (240, 240, 240, 255)); rod.px(6, 18, (60, 60, 66, 255)); rod.px(7, 18, (60, 60, 66, 255))
    rod.outline(OUTLINE)
    rod.to_pil().save(os.path.join(OUT, "icon_fishing_rod.png"))
    G = ramp("#d8a838", n=6, spread=0.44)
    neck = Img(N, N)                                         # kolye: altın zincir yayı + ametist
    for a in np.linspace(0.15, np.pi - 0.15, 26):
        x, y = 12 + np.cos(a) * 8, 4 + np.sin(a) * 9
        neck.px(int(round(x)), int(round(y)), G[4] if int(a * 10) % 2 else G[2])
    P = ramp("#9a5ad8", n=6, spread=0.5)
    for y in range(12, 20):
        half = 3 - abs(y - 15) * 0.8
        for x in range(int(12 - half), int(12 + half) + 1):
            neck.px(x, y, P[5] if x < 12 and y < 15 else P[3] if x < 13 else P[1])
    neck.px(11, 13, (255, 255, 255, 255))
    neck.outline(OUTLINE)
    neck.to_pil().save(os.path.join(OUT, "icon_amethyst_necklace.png"))


def main():
    n = 0
    for fn in sorted(os.listdir(SRC)):
        if fn.startswith("icon_") and fn.endswith(".png"):
            item = fn[5:-4]
            pixel_icon(Image.open(os.path.join(SRC, fn)), peel=0 if item in NO_PEEL else 2).save(os.path.join(OUT, fn))
            n += 1
    FROM_WORLD.update({p: p for p in PLACEABLE})
    for item, spr in FROM_WORLD.items():
        im = Image.open(os.path.join(OUT, spr + ".png")).convert("RGBA")
        a = np.array(im)
        a[(a[..., 3] > 0) & (a[..., 3] < 200)] = 0             # zemin gölgesini at
        im = Image.fromarray(a).crop(Image.fromarray(a).getbbox())
        s_ = max(im.size) + 2
        sq = Image.new("RGBA", (s_, s_))
        sq.paste(im, ((s_ - im.width) // 2, (s_ - im.height) // 2))
        k = max(1, N // s_)                                       # tam sayı ölçek: pikseller eşit kalsın
        big = sq.resize((s_ * k, s_ * k), Image.NEAREST)
        cv = Image.new("RGBA", (N, N))
        if big.width > N:
            big = sq.resize((N, N), Image.NEAREST)
        cv.paste(big, ((N - big.width) // 2, (N - big.height) // 2), big)
        cv.save(os.path.join(OUT, "icon_%s.png" % item))
    draw_specials()
    print("%d ikon dönüştürüldü" % n)


if __name__ == "__main__":
    main()


def fx_frames():
    """Efekt kareleri (Yeni paketteki animasyonlar) piksel diline: 24x24, keskin saydamlık, 10 renk, çizgisiz."""
    n = 0
    for fn in sorted(os.listdir(SRC)):
        if not (fn.startswith("fxa_") or fn == "proj_staff.png"):
            continue
        im = Image.open(os.path.join(SRC, fn)).convert("RGBA")
        size = (24, 24) if fn.startswith("fxa_") else im.size
        small = im.resize(size, Image.BOX)
        a = np.array(small).astype(int)
        keep = a[..., 3] > 90
        q = np.array(Image.fromarray(a[..., :3].astype(np.uint8)).quantize(colors=10, method=Image.MEDIANCUT,
                                                                             dither=Image.NONE).convert("RGB"))
        out = np.dstack([q, np.where(keep, 255, 0)]).astype(np.uint8)
        Image.fromarray(out, "RGBA").save(os.path.join(OUT, fn))
        n += 1
    print("%d efekt karesi dönüştürüldü" % n)


if __name__ == "__main__" and "fx" in sys.argv:
    fx_frames()


def drawn_fx():
    """Kılıç darbesi, toz ve iyileşme: net piksel animasyonları (6 kare, 24x24)."""
    from dogal_style import Img
    S = 24
    for f in range(6):                                       # kılıç darbesi: hilal büyür, sonra kopup söner
        im = Img(S, S)
        grow = min(1.0, (f + 1) / 3.0)
        fade = 1.0 if f < 3 else 1 - (f - 2) / 4.0
        for a in np.linspace(-1.9, 1.1 * grow + -1.9 * (1 - grow) + 0.0, 70):
            for r, c in ((10, (255, 255, 255)), (9, (200, 230, 255)), (8, (140, 190, 240))):
                rr = r - (1 if f >= 4 else 0)
                x, y = 12 + np.cos(a) * rr, 12 + np.sin(a) * rr
                if f >= 4 and int(a * 10) % 3 == 0:
                    continue
                im.px(int(round(x)), int(round(y)), c + (int(255 * fade),))
        im.to_pil().save(os.path.join(OUT, "fxa_slash_%d.png" % f))
    rng = np.random.default_rng(3)
    puffs = [(rng.uniform(-6, 6), rng.uniform(-2, 2), rng.uniform(2.2, 3.6)) for _ in range(6)]
    D = [(150, 128, 100), (196, 176, 146), (226, 212, 186), (246, 238, 222)]
    for f in range(6):                                       # toz: topaklar dışa açılıp küçülür
        im = Img(S, S)
        t = f / 5.0
        for dx, dy, r in puffs:
            cx, cy = 12 + dx * (0.6 + t), 15 + dy - t * 4
            rr = r * (1.0 + t * 0.6) * (1 - t * 0.55)
            a_ = int(255 * (1 - t * 0.7))
            for y in range(int(cy - rr) - 1, int(cy + rr) + 2):
                for x in range(int(cx - rr) - 1, int(cx + rr) + 2):
                    d = ((x + .5 - cx) ** 2 + (y + .5 - cy) ** 2) ** 0.5
                    if d <= rr:
                        k = 3 if (x < cx and y < cy) else 2 if d < rr * 0.6 else 1
                        im.px(x, y, D[k] + (a_,))
        im.to_pil().save(os.path.join(OUT, "fxa_dust_%d.png" % f))
    G = [(90, 200, 90), (150, 236, 120), (220, 255, 190)]
    for f in range(6):                                       # iyileşme: zemin halkası + yükselen artılar
        im = Img(S, S)
        t = f / 5.0
        a_ = int(255 * (1 - max(0, t - 0.5) * 1.6))
        r = 4 + t * 7
        for ang in np.linspace(0, 2 * np.pi, 48):
            im.px(int(round(12 + np.cos(ang) * r)), int(round(19 + np.sin(ang) * r * 0.35)), G[1] + (a_,))
        for i, (x0, ph) in enumerate(((7, 0.0), (12, 0.35), (17, 0.15))):
            y = int(round(18 - ((t + ph) % 1.0) * 16))
            c = G[2] if i == 1 else G[1]
            for dx, dy in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
                im.px(x0 + dx, y + dy, c + (a_,))
        im.to_pil().save(os.path.join(OUT, "fxa_heal_%d.png" % f))
    print("çizilen efektler: slash, dust, heal")


if __name__ == "__main__" and "fx" in sys.argv:
    drawn_fx()
