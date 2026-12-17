"""v1.1.0 Aşama B ikonları: 48 büyü simgesi (tür biçimi × element rengi), 8 element büyü kitabı, Eski Büyü
Parşömeni, Kadim Büyü Cildi, Kâğıt ve mana iksirleri. Kod ile çizilir (lisans gerektirmez).
Çıktı: assets/sprites (16 px) ve assets/packs/dogal (24 px)."""
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from game.magic import SPELLS, ELEMENTS                     # noqa: E402

SPR = os.path.join(ROOT, "assets", "sprites")
DOGAL = os.path.join(ROOT, "assets", "packs", "dogal")
OUTLINE = (38, 26, 24, 255)


def col(el, k=1.0):
    c = ELEMENTS[el][1]
    return tuple(int(max(0, min(255, v * 255 * k))) for v in c) + (255,)


def glyph(typ, el, S=96):
    """Büyü türüne göre simge (S px'te çizilir, sonra küçültülür)."""
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c, cd, cl = col(el), col(el, 0.55), col(el, 1.25)
    m = S * 0.08
    w = int(S * 0.07)
    d.ellipse((m, m, S - m, S - m), fill=(40, 28, 40, 230), outline=cd, width=w)       # taban madalyon
    cx = cy = S / 2
    if typ in ("bolt", "drain"):
        d.polygon([(S * .22, S * .70), (S * .60, S * .32), (S * .52, S * .24), (S * .80, S * .20),
                   (S * .76, S * .48), (S * .68, S * .40), (S * .30, S * .78)], fill=c, outline=OUTLINE)
        if typ == "drain":
            d.arc((S * .25, S * .25, S * .75, S * .75), 200, 340, fill=cl, width=w)
    elif typ == "cone":
        for i, r in enumerate((0.18, 0.28, 0.38)):
            d.arc((cx - S * r, cy - S * r, cx + S * r, cy + S * r), -60, 60, fill=c if i % 2 == 0 else cl,
                  width=int(w * 1.3))
        d.ellipse((S * .18, cy - S * .08, S * .34, cy + S * .08), fill=c)
    elif typ == "ring":
        d.ellipse((S * .22, S * .22, S * .78, S * .78), outline=c, width=int(w * 1.6))
        d.ellipse((S * .40, S * .40, S * .60, S * .60), fill=cl)
    elif typ == "area":
        pts = []
        for i in range(16):
            r = S * (0.34 if i % 2 == 0 else 0.16)
            a = math.pi * 2 * i / 16
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
        d.polygon(pts, fill=c, outline=OUTLINE)
    elif typ == "zone":
        for i in range(12):
            a = math.pi * 2 * i / 12
            r = S * 0.3
            x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
            d.ellipse((x - S * .05, y - S * .05, x + S * .05, y + S * .05), fill=c)
        d.ellipse((S * .40, S * .40, S * .60, S * .60), fill=cd)
    elif typ == "heal":
        d.rectangle((S * .42, S * .24, S * .58, S * .76), fill=c, outline=OUTLINE)
        d.rectangle((S * .24, S * .42, S * .76, S * .58), fill=c, outline=OUTLINE)
    elif typ == "ward":
        d.polygon([(cx, S * .2), (S * .76, S * .3), (S * .7, S * .62), (cx, S * .8), (S * .3, S * .62),
                   (S * .24, S * .3)], fill=c, outline=OUTLINE)
        d.line((cx, S * .28, cx, S * .7), fill=cl, width=w)
    elif typ == "buff":
        d.polygon([(cx, S * .18), (S * .74, S * .5), (S * .6, S * .5), (S * .6, S * .78), (S * .4, S * .78),
                   (S * .4, S * .5), (S * .26, S * .5)], fill=c, outline=OUTLINE)
    elif typ == "cleanse":
        for a in range(0, 360, 45):
            r = S * (0.32 if a % 90 == 0 else 0.2)
            d.line((cx, cy, cx + math.cos(math.radians(a)) * r, cy + math.sin(math.radians(a)) * r), fill=c,
                   width=int(w * 1.2))
        d.ellipse((S * .42, S * .42, S * .58, S * .58), fill=cl)
    elif typ == "chain":
        d.line([(S * .2, S * .3), (S * .45, S * .45), (S * .35, S * .55), (S * .62, S * .7), (S * .55, S * .5),
                (S * .8, S * .62)], fill=c, width=int(w * 1.4))
    return im


def book(el, S=96):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c, cd = col(el, 0.85), col(el, 0.45)
    d.rectangle((S * .2, S * .14, S * .8, S * .86), fill=cd, outline=OUTLINE, width=4)
    d.rectangle((S * .26, S * .14, S * .8, S * .80), fill=c, outline=OUTLINE, width=3)
    d.rectangle((S * .2, S * .80, S * .8, S * .86), fill=(235, 225, 200, 255))
    g = glyph("area" if el != "light" else "cleanse", el, 40)
    im.alpha_composite(g, (int(S * .34), int(S * .28)))
    return im


def scroll(tint=(225, 205, 160), S=96, seal=(170, 50, 50)):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((S * .22, S * .2, S * .78, S * .8), fill=tint + (255,), outline=OUTLINE, width=4)
    d.ellipse((S * .14, S * .12, S * .3, S * .3), fill=tuple(int(v * .8) for v in tint) + (255,), outline=OUTLINE,
              width=3)
    d.ellipse((S * .7, S * .7, S * .86, S * .86), fill=tuple(int(v * .8) for v in tint) + (255,), outline=OUTLINE,
              width=3)
    for i in range(4):
        y = S * (.32 + i * .1)
        d.line((S * .3, y, S * .7, y), fill=(110, 80, 60, 255), width=3)
    if seal:
        d.ellipse((S * .46, S * .62, S * .62, S * .78), fill=seal + (255,), outline=OUTLINE, width=2)
    return im


def potion(c, S=96):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((S * .42, S * .14, S * .58, S * .34), fill=(200, 200, 210, 255), outline=OUTLINE, width=3)
    d.rectangle((S * .4, S * .1, S * .6, S * .18), fill=(140, 90, 50, 255), outline=OUTLINE, width=3)
    d.ellipse((S * .22, S * .3, S * .78, S * .86), fill=c + (255,), outline=OUTLINE, width=4)
    d.ellipse((S * .32, S * .4, S * .44, S * .52), fill=(255, 255, 255, 170))
    return im


def rune(colr, lvl, S=96):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(S * .5, S * .08), (S * .84, S * .3), (S * .78, S * .8), (S * .5, S * .92), (S * .22, S * .8),
               (S * .16, S * .3)], fill=(120, 116, 128, 255), outline=OUTLINE)
    d.polygon([(S * .5, S * .16), (S * .76, S * .34), (S * .7, S * .74), (S * .5, S * .84), (S * .3, S * .74),
               (S * .24, S * .34)], fill=(150, 146, 160, 255))
    c = tuple(int(v * 255) for v in colr) + (255,)
    d.line([(S * .5, S * .26), (S * .5, S * .66)], fill=c, width=8)
    d.line([(S * .36, S * .38), (S * .64, S * .54)], fill=c, width=7)
    d.line([(S * .64, S * .38), (S * .36, S * .54)], fill=c, width=7)
    for i in range(lvl):
        x = S * (0.5 + (i - (lvl - 1) / 2) * 0.14)
        d.ellipse((x - 6, S * .72 - 6, x + 6, S * .72 + 6), fill=(250, 220, 90, 255), outline=OUTLINE)
    return im


def down(im, n):
    a = np.array(im)
    rgb = a[..., :3].astype(np.float32) * (a[..., 3:] / 255.0)
    al = a[..., 3].astype(np.float32)
    rgb = cv2.resize(rgb, (n, n), interpolation=cv2.INTER_AREA)
    al = cv2.resize(al, (n, n), interpolation=cv2.INTER_AREA)
    rgb = np.where(al[..., None] > 1, rgb / np.maximum(al[..., None] / 255.0, 1e-3), 0)
    out = np.dstack([np.clip(rgb, 0, 255), np.where(al > 90, 255, 0)]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def save(im, name):
    for d, n in ((SPR, 16), (DOGAL, 24)):
        down(im, n).save(os.path.join(d, "icon_%s.png" % name))


def main():
    k = 0
    for sid, (el, nm, typ, d) in SPELLS.items():
        save(glyph(typ, el), "spell_" + sid)
        k += 1
    for el in ELEMENTS:
        save(book(el), "spellbook_" + el)
        k += 1
    save(scroll(), "spell_scroll")
    save(book("crystal"), "arcane_tome")
    save(scroll((240, 236, 225), seal=None), "paper")
    save(potion((60, 110, 230)), "mana_potion")
    save(potion((90, 60, 210)), "greater_mana_potion")
    save(potion((170, 80, 220)), "arcane_potion")
    from game.combat_adv import RUNES, rune_id, COMBAT_POTIONS
    for kind, (nm, colr, _w, _a) in RUNES.items():
        for lvl in (1, 2, 3):
            save(rune(colr, lvl), rune_id(kind, lvl))
            k += 1
    pc = {"swift_potion": (90, 220, 200), "fire_resist_potion": (240, 120, 40), "frost_resist_potion": (140, 210, 250),
          "storm_resist_potion": (240, 220, 60), "shadow_resist_potion": (110, 60, 140),
          "purify_potion": (240, 240, 230), "endurance_potion": (230, 180, 60)}
    for iid in COMBAT_POTIONS:
        save(potion(pc[iid]), iid)
        k += 1
    print(k + 6, "ikon")


if __name__ == "__main__":
    main()
