"""Sayfalarda karşılığı olmayan eşya ikonlarını, aynı paketteki benzer ikonlardan renk/biçim türeterek üretir
("Yeni" doku paketi). Kaynaklar kullanıcının kendi ikonları; yalnız renk tonu değiştirilir."""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from cut_grid_sheet import clean

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, "assets", "source", "yeni_pack")
ITEMS_SHEET = os.path.join(ROOT, "assets", "source", "items_sheet400.png")

TINT = {"gold": (255, 205, 70), "steel": (178, 186, 198), "copper": (222, 120, 70), "sand": (214, 180, 120),
        "leather": (150, 96, 56), "pale_gold": (250, 232, 150), "silver": (205, 214, 228)}
DERIVE = {  # yeni ikon: (kaynak ikon, ton)
    "star_hammer": ("steel_hammer", "gold"), "star_war_axe": ("steel_war_axe", "gold"),
    "steel_boots": ("crystal_boots", "steel"), "steel_chest": ("crystal_chest", "steel"),
    "copper_brooch": ("bronze_brooch", "copper"), "desert_cloak": ("wool_cape", "sand"),
    "leather_belt": ("silver_bracelet", "leather"), "star_alloy": ("gold_alloy", "pale_gold"),
    "silver_alloy": ("steel_ingot", "silver"),
}


def tint(im, col):
    a = np.array(im.convert("RGBA")).astype(float)
    lum = a[..., :3] @ [0.3, 0.59, 0.11]
    keep = lum < 45                                   # koyu dış çizgi korunur
    k = lum / max(1.0, np.percentile(lum[a[..., 3] > 0], 70))
    for i in range(3):
        a[..., i] = np.where(keep, a[..., i], np.clip(col[i] * k, 0, 255))
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def cell(i, n=20):
    im = Image.open(ITEMS_SHEET).convert("RGB")
    W, H = im.size
    r, c = divmod(i, n)
    return clean(im.crop((round(c * W / n) + 1, round(r * H / n) + 1, round((c + 1) * W / n) - 1,
                          round((r + 1) * H / n) - 1)))


def main():
    for name, (src, t) in DERIVE.items():
        tint(Image.open(os.path.join(PACK, "icon_%s.png" % src)), TINT[t]).save(os.path.join(PACK, "icon_%s.png" % name))
    cell(28).save(os.path.join(PACK, "icon_pet_treat.png"))              # sayfadaki kemik
    om = Image.open(os.path.join(PACK, "icon_old_map.png")).copy()      # cevher haritası: haritaya cevher noktaları
    a = np.array(om)
    for (y, x, c) in ((16, 18, (230, 120, 60)), (26, 30, (240, 200, 70)), (32, 16, (90, 200, 230))):
        a[y - 2:y + 2, x - 2:x + 2] = c + (255,)
    Image.fromarray(a).save(os.path.join(PACK, "icon_ore_map.png"))
    rs = Image.open(os.path.join(PACK, "rail_stop.png"))                 # ray durağı: yapı görselinden ikon
    s = max(rs.size)
    sq = Image.new("RGBA", (s, s))
    sq.paste(rs, ((s - rs.width) // 2, (s - rs.height) // 2))
    sq.resize((48, 48), Image.LANCZOS).save(os.path.join(PACK, "icon_rail_stop.png"))
    print("%d ikon türetildi" % (len(DERIVE) + 3))


if __name__ == "__main__":
    main()
