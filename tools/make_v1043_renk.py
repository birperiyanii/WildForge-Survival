"""1.0.0.4.3 eski ekipmanların renk taraması (kullanıcı 2026-12-27 23:17: "Her ekipman yapıldığı malzemeye yakın renge sahip
olacak"): şekil aynı kalır, renk tarifteki ana malzemeye çevrilir. Eski çizimler tools/renk43_eski'de durur.
python tools/make_v1043_renk.py [önizleme.png]"""
import colorsys
import os
import shutil
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")
OLD = os.path.join(ROOT, "tools", "renk43_eski")
R = {k: [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in v.split()] for k, v in {
    "wood": "5e3a24 8a5a34 b07c48 d8a86c", "leather": "5a3018 8a4e26 b46e38 dc9c5e", "iron": "4e5666 7c8698 aab4c4 e2e8f0",
    "steel": "3e485e 64748e 94a6c0 dce8f4", "silver": "78809a a6b0c4 d4dce8 ffffff", "gold": "a06010 d89020 f8c840 fff0a0",
    "copper": "8a3e1c c0622c e88e4e ffc48e", "stone": "5e5e68 8a8a92 b4b4bc e2e2e6", "clay": "86402a b25e3e d6845c f2b08a",
    "fiber": "66722a 90a044 bcc870 e4eaa8", "rope": "8a6a3c b8945a dcbc84 f6e4ba", "ruby": "7a1024 b01c34 e03e50 ff9094",
    "sapphire": "1c3c94 2c62cc 5a94f0 acd4ff", "amethyst": "4a2088 7438c0 a468e8 dcb4ff", "moss": "2e5a20 4c8630 78b048 b4de7c",
    "poison": "3e8a1c 6cc42c a8ec50 e0ffa8", "pearl": "b4acc8 dcd6e8 f6f0fc ffffff", "sand": "9a7434 c89c4c e8c474 fff0b8",
    "hide": "6a4a30 947048 ba9468 e0c498", "tooth": "a89a78 d2c6a0 f2eaca fffdf0", "lily": "b0508a dc7cb0 f8acd0 ffdcec",
    "glass": "4a8ab0 7cbcdc b4e4f4 f0ffff", "glow": "c05010 f08c28 ffc850 fff0b0", "dark": "2c2838 443e54 625a74 8a829c",
    "spark": "2a3a8c 4c68d0 86a4f4 d0e0ff", "tide": "14606e 2496a4 58c8d0 b4f2f0",
}.items()}


def cls(p):
    r, g, b = p[:3]
    h, l_, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    h *= 360
    if max(r, g, b) < 62:
        return "out"
    if s < 0.17:
        return "gray"
    if h < 12 or h >= 335:
        return "red" if s > 0.5 else "brown"
    if h < 48:
        return "brown" if (s < 0.5 or l_ < 0.36) else "orange"
    if h < 72:
        return "yellow"
    if h < 165:
        return "green"
    if h < 200:
        return "cyan"
    return "blue" if h < 258 else "purple"


ALL = ("gray", "red", "orange", "yellow", "green", "cyan", "blue", "purple", "brown")


def m(base, **kw):
    """Bütün renkler base; kw ile ayrılanlar kendi malzemesine."""
    d = {k: base for k in ALL}
    d.update(kw)
    return d


PLAN = {
    "wood_shield": m("wood", gray="rope"), "watering_can": m("clay", blue="wood", cyan="wood"),
    "fishing_rod": m("wood", gray="rope", blue="rope", red="fiber"), "fine_rod": m("wood", orange="rope", gray="rope", red="copper"),
    "slingshot": m("wood", red="leather"), "brush": m("wood", gray="fiber", orange="fiber", yellow="fiber"),
    "light_crossbow": m("wood"), "mace": m("iron"), "miner_lantern": m("copper", orange="glow", yellow="glow"),
    "pruning_shears": m("stone"), "obsidian_dagger": m("amethyst", brown="leather"),
    "venom_dagger": m("silver", brown="leather", yellow="poison", green="poison"),
    "silver_bracelet": m("silver", cyan="sapphire", blue="sapphire"), "sapphire_ring": m("silver", cyan="sapphire", blue="sapphire"),
    "leather_belt": m("leather", gray="iron"), "leather_satchel": m("leather", orange="rope", yellow="rope"),
    "explorer_compass": m("iron", gray="pearl"), "rune_shield": m("silver"), "storm_shield": m("steel", orange="gold", yellow="gold"),
    "fire_shield": m("ruby", orange="ruby", yellow="steel"), "desert_shield": m("wood"), "jungle_shield": m("wood"),
    "desert_scimitar": m("steel", brown="leather"), "jungle_machete": m("iron", brown="wood"),
    "volcanic_maul": m("ruby", brown="dark"), "swamp_trident": m("moss"),
    "satiety_belt": m("leather", gray="gold"), "dew_necklace": m("silver", cyan="sapphire", blue="sapphire"),
    "pearl_necklace": m("silver", green="pearl"), "fang_necklace": m("rope", red="tooth"),
    "sea_breath_bracelet": m("silver", green="lily"), "big_backpack": m("leather", gray="iron"),
    "claw_gloves": m("leather"), "gas_mask": m("leather", cyan="glass", blue="glass"),
}
for _p in ("helmet", "chest", "gloves", "pants", "boots"):
    PLAN["storm_" + _p] = m("gold", blue="gold", orange="spark", yellow="spark", gray="gold")
    PLAN["tide_" + _p] = m("silver", orange="tide", yellow="tide")
    PLAN["jungle_" + _p] = m("leather", brown="moss")
PLAN["storm_pants"]["brown"] = "spark"
PLAN["tide_pants"]["brown"] = "tide"
# nokta düzeltmeleri: (x, y): (malzeme, ton 0-3)
def _d(mat, i, *pts):
    return {q: (mat, i) for q in pts}


DOT = {
    # gümüş kalkanda mavi rün
    "rune_shield": {**_d("sapphire", 2, (7, 6), (6, 7), (8, 7), (7, 8), (7, 9)), **_d("sapphire", 3, (7, 7))},
    # demir yay kolu, ahşap gövde
    "light_crossbow": {**_d("iron", 1, (5, 3), (6, 3), (7, 3), (8, 4), (9, 5), (10, 5), (10, 6), (11, 6), (11, 7), (12, 8), (12, 9), (12, 10), (12, 11)),
                       **_d("iron", 3, (9, 4), (12, 9))},
    "explorer_compass": {**_d("gold", 2, (6, 4), (5, 5), (4, 6), (4, 7), (4, 8), (4, 9), (5, 10), (6, 11), (7, 11), (8, 11), (9, 11)),
                         **_d("gold", 3, (7, 4), (8, 4), (9, 4), (10, 5), (11, 6), (11, 7), (11, 8), (11, 9), (10, 10)),
                         **_d("ruby", 2, (8, 7), (9, 6))},
    "swamp_trident": {**_d("iron", 3, (2, 2), (4, 3), (5, 4), (6, 4)), **_d("iron", 1, (3, 3), (3, 4), (4, 4), (4, 5), (5, 5), (4, 6), (6, 6))},
    "claw_gloves": {**_d("tooth", 2, (6, 4), (8, 4), (10, 4), (12, 4)), **_d("tooth", 3, (6, 6), (8, 6), (10, 6), (12, 5))},
    "jungle_machete": _d("moss", 2, (3, 3), (4, 5), (7, 6), (6, 7), (9, 8), (8, 9)),
    "desert_scimitar": _d("sand", 2, (3, 4), (5, 6), (7, 8)),
    "desert_shield": {**_d("hide", 3, (5, 6), (6, 7), (7, 8), (8, 9)), **_d("hide", 2, (4, 7), (5, 8), (6, 9), (7, 10))},
    "jungle_shield": {**_d("moss", 2, (5, 6), (5, 7), (6, 8), (7, 9), (9, 7), (8, 8)), **_d("moss", 3, (6, 6), (4, 8), (8, 10), (9, 6))},
    "jungle_helmet": _d("moss", 2, (6, 4), (8, 4), (10, 4), (4, 9), (12, 9)),
    "jungle_chest": _d("moss", 2, (4, 3), (5, 4), (11, 3), (10, 4), (7, 6), (8, 7), (5, 11), (10, 12)),
    "jungle_gloves": _d("moss", 2, (6, 4), (10, 4), (4, 9), (6, 8), (8, 10)),
    "jungle_boots": _d("moss", 2, (5, 3), (4, 5), (7, 9), (11, 9)),
    "storm_shield": _d("spark", 1, (7, 7), (6, 8), (8, 8), (7, 9)),
}


def recolor(im, plan, dots=None):
    im = im.convert("RGBA")
    px = im.load()
    grp = {}
    for y in range(im.height):
        for x in range(im.width):
            p = px[x, y]
            if p[3] < 40:
                continue
            c = cls(p)
            if c != "out" and c in plan:
                grp.setdefault(plan[c], []).append((0.3 * p[0] + 0.59 * p[1] + 0.11 * p[2], x, y))
    for mat, pts in grp.items():
        vs = sorted({round(q[0]) for q in pts})
        lo, hi = vs[0], vs[-1]
        for v, x, y in pts:
            t = (v - lo) / float(hi - lo) if hi > lo else 0.6
            if len(vs) == 1:
                i = 2
            elif len(vs) == 2:
                i = 1 if t < 0.5 else 3
            else:
                i = min(3, int(t * 3.999))
            px[x, y] = R[mat][i] + (255,)
    for (x, y), (mat, i) in (dots or {}).items():
        px[x, y] = R[mat][i] + (255,)
    return im


def main():
    os.makedirs(OLD, exist_ok=True)
    out = []
    for k, plan in PLAN.items():
        f = "icon_%s.png" % k
        if not os.path.exists(os.path.join(OLD, f)):
            shutil.copy(os.path.join(SPR, f), os.path.join(OLD, f))
        a = Image.open(os.path.join(OLD, f)).convert("RGBA")
        b = recolor(a, plan, DOT.get(k))
        b.save(os.path.join(SPR, f))
        out.append((k, a, b))
    if len(sys.argv) > 1:
        S, n = 6, 9
        W = Image.new("RGBA", (n * 215, (len(out) + n - 1) // n * 118), (60, 64, 70, 255))
        for i, (k, a, b) in enumerate(out):
            for j, q in enumerate((a, b)):
                q = q.resize((q.width * S, q.height * S), 0)
                W.alpha_composite(q, (i % n * 215 + j * 102 + 4, i // n * 118 + 8))
        W.convert("RGB").save(sys.argv[1])


if __name__ == "__main__":
    main()
