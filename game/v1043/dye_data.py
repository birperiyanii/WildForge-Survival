"""1.0.0.4.3 boya renkleri (veri; çizim araçları da okur)."""
VAT = "dye_vat"
# renk -> (ad, rgb, tarif); ana renk 1 malzemeden 2, karışım iki boyadan 2 tane
DYES = {
    "red": ("Kırmızı", (208, 56, 50), {"poppy": 1}),
    "yellow": ("Sarı", (246, 206, 62), {"buttercup": 1}),
    "blue": ("Mavi", (54, 104, 214), {"cornflower": 1}),
    "green": ("Yeşil", (62, 146, 62), {"moss": 1}),
    "purple": ("Mor", (142, 74, 194), {"purple_mushroom": 1}),
    "black": ("Siyah", (54, 50, 62), {"coal": 1}),
    "white": ("Beyaz", (248, 248, 244), {"bone": 1}),
    "brown": ("Kahverengi", (134, 86, 50), {"dirt": 1}),
    "orange": ("Turuncu", (240, 132, 42), {"dye_red": 1, "dye_yellow": 1}),
    "pink": ("Pembe", (246, 146, 188), {"dye_red": 1, "dye_white": 1}),
    "gray": ("Gri", (142, 144, 152), {"dye_black": 1, "dye_white": 1}),
    "sky": ("Açık Mavi", (134, 198, 246), {"dye_blue": 1, "dye_white": 1}),
    "navy": ("Lacivert", (38, 52, 122), {"dye_blue": 1, "dye_black": 1}),
    "lime": ("Açık Yeşil", (166, 220, 80), {"dye_green": 1, "dye_white": 1}),
    "teal": ("Turkuaz", (44, 184, 176), {"dye_blue": 1, "dye_green": 1}),
    "maroon": ("Bordo", (126, 28, 50), {"dye_red": 1, "dye_black": 1}),
}
PLASTER = "blk_plaster"                              # boyanabilen tek yapı bloğu (kullanıcı 2026-12-30 04:34)


def tones(c):
    """Renk -> karo tonları (koyudan açığa)."""
    return [tuple(int(v * 0.74) for v in c), tuple(int(v * 0.9) for v in c), tuple(c), tuple(int(v + (255 - v) * 0.3) for v in c)]
