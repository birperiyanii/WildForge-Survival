"""1.0.0.3.9 yeni eşya ikonları (kesin kural: her yeni eşyaya onaylı 16x16 tarzda ikon, 2026-12-22).

Onaylı tarz: 16x16 Icon Pack (A) tabanı, gerekirse okul rengine boyanır (tools/make_v1037_items.py yardımcıları).
- blank_spellbook   : paketteki beyaz kitap (Book_13), olduğu gibi — boş kitap
- wbook_<büyü>      : aynı beyaz kitap, kapağı okulun açık tonuna boyanır, sağ altta parşömenlerdeki gibi her büyüye
                      özgü küçük işaret (aynı okulun büyüleri birbirinden ayrılır)
Paket: WF_ICONPACK ortam değişkeni ya da /tmp/ip/16x16 Icon Pack/Individual Icons.
Çalıştırma: python tools/make_v1039_icons.py [--sheet çıktı.png]"""

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from make_v1037_items import pk, recolor, mark, mix, R, G, outline   # noqa: E402

SPR = os.path.join(ROOT, "assets", "sprites")
BASE = "Book_13"


def written(sid):
    from game.v110 import spells as SP
    el = SP.SPELLS[sid]["school"]
    pale = [mix(c, (250, 244, 232), 0.12) for c in R[el]]
    idx = SP.spells_of(el).index(sid)
    return mark(recolor(pk(BASE), pale, "all"), el, idx)


def _spr(iid):
    return Image.open(os.path.join(SPR, "icon_%s.png" % iid)).convert("RGBA")


def ground_icons():
    """Kazı eşyaları (1.0.0.3.9 karo yükseklik): onaylı tarzdaki mevcut ikonlardan boyanır ya da ızgarayla çizilir."""
    W_ = R["wood"]
    pal = {"a": W_[0], "b": W_[1], "c": W_[2], "d": W_[3], "o": (40, 25, 47)}
    ladder = G(["....a......a....",
                "...ab.....ab....",
                "...ac.....ac....",
                "...acddddddc....",
                "...acbbbbbbc....",
                "...ac.....ac....",
                "...ac.....ac....",
                "...acddddddc....",
                "...acbbbbbbc....",
                "...ac.....ac....",
                "...ac.....ac....",
                "...acddddddc....",
                "...acbbbbbbc....",
                "...ac.....ac....",
                "...ab.....ab....",
                "................"], pal)
    beam = G(["................",
              "..dddddddddddd..",
              "..cccccccccccc..",
              "..bbbbbbbbbbbb..",
              "..a..cdc..a.....",
              ".....cdc........",
              ".....cdc........",
              ".....cdb........",
              ".....cdb........",
              ".....cdb........",
              ".....cdb........",
              ".....cdb........",
              ".....cdb........",
              "....bcdbb.......",
              "...aaaaaaa......",
              "................"], pal)
    grav = recolor(_spr("sand"), "stone", "all")
    gp = grav.load()
    for (x, y, c) in ((5, 7, 0), (8, 8, 0), (11, 7, 0), (7, 9, 3), (10, 9, 0), (6, 8, 3), (9, 7, 3)):
        if gp[x, y][3] and gp[x, y][:3] != (40, 25, 47):
            gp[x, y] = R["stone"][c] + (255,)
    soil = recolor(_spr("clay"), "brown", "all")
    sp_ = soil.load()
    for (x, y) in ((6, 8), (10, 7), (8, 9)):
        if sp_[x, y][3] and sp_[x, y][:3] != (40, 25, 47):
            sp_[x, y] = R["brown"][0] + (255,)
    return {
        "dirt": (soil, "boya (Kil)"),
        "gravel": (grav, "boya (Kum)"),
        "root": (recolor(pk("Tree_Branch"), "rust", "all"), "paket+boya"),
        "support_beam": (beam, "çizim"),
        "ladder": (ladder, "çizim"),
    }


def build():
    from game.game_state import Game
    from game.items import ITEMS
    Game(seed=1)
    out = []
    im = pk(BASE)
    im.save(os.path.join(SPR, "icon_blank_spellbook.png"), optimize=True)
    out.append(("blank_spellbook", ITEMS["blank_spellbook"]["name"], im, "paket"))
    for iid, (im, how) in ground_icons().items():
        im.save(os.path.join(SPR, "icon_%s.png" % iid), optimize=True)
        out.append((iid, ITEMS[iid]["name"], im, how))
    for iid, d in ITEMS.items():
        if d.get("written_spell"):
            im = written(d["written_spell"])
            im.save(os.path.join(SPR, "icon_%s.png" % iid), optimize=True)
            out.append((iid, d["name"], im, "paket+boya"))
    mp = os.path.join(ROOT, "assets", "source", "item_icons_v1037.json")
    data = json.load(open(mp, encoding="utf-8"))
    for iid, _n, _im, how in out:
        data[iid] = how
    with open(mp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=0)
    return out


def sheet(res, path, s=5, cols=10):
    from game.items import ITEMS
    F = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "FiraSans-Bold.ttf"), 13)
    cell = 16 * s + 70
    extra = ["spellbook_fire", "grimoire_fire", "scroll_fireball"]          # karşılaştırma: mevcut kitaplar
    items = [(i, ITEMS[i]["name"], Image.open(os.path.join(SPR, "icon_%s.png" % i)).convert("RGBA"), "")
             for i in extra] + list(res)
    rows = (len(items) + cols - 1) // cols
    im = Image.new("RGB", (cols * cell + 10, rows * (16 * s + 46) + 10), (52, 60, 78))
    d = ImageDraw.Draw(im)
    for n, (iid, name, ic, _h) in enumerate(items):
        x = 10 + (n % cols) * cell
        y = 10 + (n // cols) * (16 * s + 46)
        d.rounded_rectangle((x, y, x + 16 * s + 12, y + 16 * s + 12), 8, fill=(70, 82, 106), outline=(40, 46, 60),
                            width=2)
        b = ic.resize((16 * s, 16 * s), Image.NEAREST)
        im.paste(b, (x + 6, y + 6), b)
        nm = name.replace("Kitap: ", "")
        d.text((x + (16 * s + 12) // 2, y + 16 * s + 16), nm[:20], font=F, fill=(235, 240, 248), anchor="mt")
    im.save(path)


if __name__ == "__main__":
    res = build()
    if "--sheet" in sys.argv:
        sheet(res, sys.argv[sys.argv.index("--sheet") + 1])
    print(len(res), "ikon")
