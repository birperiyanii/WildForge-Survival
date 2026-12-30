"""1.0.0.4.3 boyalar (kullanıcı 2026-12-30 04:29): boya sıvıdan değil, doğadan toplanan malzemeden Boya Kazanı'nda yapılır.
8 ana renk + 8 karışım. Eski sıvı boyaları kayıt açılınca en yakın renge döner; boyalı duran yapı ve eşya rengini korur."""
VAT = "dye_vat"
# renk -> (ad, rgb, tarif); ana renk 1 malzemeden 2, karışım iki boyadan 2 tane
DYES = {
    "red": ("Kırmızı", (208, 56, 50), {"poppy": 1}),
    "yellow": ("Sarı", (246, 206, 62), {"buttercup": 1}),
    "blue": ("Mavi", (54, 104, 214), {"cornflower": 1}),
    "green": ("Yeşil", (62, 146, 62), {"moss": 1}),
    "purple": ("Mor", (142, 74, 194), {"berry": 1}),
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
MAIN = tuple(DYES)[:8]
VAT_NEEDS = {"stone": 4, "iron_ingot": 2, "wood": 2}
# eski sıvı boyası -> en yakın yeni renk
OLD = {"mana": "purple", "energy": "yellow", "satiety": "pink", "shadow": "black", "vital": "red",
       "mix_me": "orange", "mix_ms": "pink", "mix_mh": "purple", "mix_es": "orange", "mix_eh": "lime", "mix_sh": "purple",
       "mix_mr": "maroon", "mix_er": "orange", "mix_sr": "pink", "mix_hr": "maroon"}


def rgb(grp):
    """Yeni boyanın rengi (0..1); eski sıvı boyasıysa None."""
    d = DYES.get(grp)
    return tuple(v / 255.0 for v in d[1]) if d else None


def register():
    from .. import equipment as EQ, world as W
    from ..items import ITEMS
    from ..recipes import STATIONS
    from .metals import SWAP, RECIPE_SWAP
    if VAT in ITEMS:
        return
    desc = "Çiçek, yosun, meyve ve kömür gibi malzemelerden boya yapar; iki boyayı karıştırıp yeni renk çıkarır."
    STATIONS[VAT] = {"name": "Boya Kazanı", "object": VAT, "range": 2.5}
    EQ.STATION_DEFS.setdefault(VAT, ("Boya Kazanı", desc))
    EQ._reg_item(VAT, {"name": "Boya Kazanı", "cat": "placeable", "sub": "station", "stack": 2, "place": VAT, "desc": desc, "value": 14})
    EQ._reg_recipe("st_" + VAT, VAT, dict(VAT_NEEDS), "workbench", 4.0)
    W.OBJ_SPECS.setdefault(VAT, {"hp": 8, "block": True})
    W.STRUCTURES.add(VAT)
    if isinstance(W.FLIP_ROTATABLE, set):
        W.FLIP_ROTATABLE.add(VAT)
    for k, (nm, _c, needs) in DYES.items():
        did = "dye_" + k
        EQ._reg_item(did, {"name": nm + " Boya", "cat": "tool", "stack": 20, "use": "dye", "dye": k, "value": 6,
                           "desc": "Öndeki yapıyı boyar. Önünde yapı yoksa boyama penceresi açılır: çantandaki eşyayı ya da "
                                   "giydiğin kıyafeti bu renge boyarsın."})
        EQ._reg_recipe(did, did, dict(needs), VAT, 2.0, n=2)
    for a, b in OLD.items():
        SWAP["dye_" + a] = ("dye_" + b, 1, 1)
        RECIPE_SWAP["lq_dye_" + a] = "dye_" + b


def install(Game):
    register()
