"""1.0.0.4 Kırmızı Sıvı eşyaları: kova, iksir, boya (kırmızı + 4 karışım), Yakut Çanı bitkisi (simge, Klasik ve Yeni Tarz
gölet çizimi). Çalıştır: python tools/make_v1040_red.py"""
import json
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from game.game_state import Game   # noqa: E402,F401
import make_v1037_items as M   # noqa: E402

SPR = os.path.join(ROOT, "assets", "sprites")
YT = os.path.join(ROOT, "assets", "packs", "yenitarz")
M.LQ_TONES["vital"] = ((255, 156, 160), (236, 74, 92), (190, 30, 66), (120, 14, 50))
O, D, R, L, W = (40, 25, 47), (120, 14, 50), (206, 40, 74), (246, 104, 118), (255, 206, 206)
G1, G2, G3 = (34, 78, 50), (62, 128, 66), (118, 178, 84)
Y = (255, 226, 120)
PAL = {"#": O, "d": D, "r": R, "l": L, "w": W, "a": G1, "b": G2, "c": G3, "y": Y}
ICON = ["......cc........", ".....cbbaa......", "....cb...aa.....", "....b.....a.....", "...###...###....", "..#lrd#.#lrd#...",
        "..#lrd#.#lrd#...", ".#llrrd#lrrd#...", ".#wlrrd##rrrd#..", ".#lrrrdd#yrd##..", "#l#rdrd#d#y#d#..", ".#.#yy#.#.b.#...",
        "....yb....b.....", ".cc..b...b.cc...", "..cbbabbbabbc...", "....aaaaaaa....."]
POND = ["................", "....cc...cc.....", "...c..b.b..c....", "..###..b.###....", ".#lrd#.b#lrd#...", ".#lrd#.b#lrd#...",
        "#llrrd#b#wrrd#..", "#w#rd##b##r#d#..", ".#y#y#.b.#y#y...", ".......b........", "..cc..bb..cc....", ".cbbc.ba.cbba...",
        "..abbabbabba....", "....aaaaaa......"]


def art(rows, pal, out=False):
    im = Image.new("RGBA", (16, len(rows)))
    for y, ln in enumerate(rows):
        for x, ch in enumerate(ln):
            if ch in pal:
                im.putpixel((x, y), pal[ch] + (255,))
    return M.outline(im) if out else im


def main():
    from game.items import ITEMS
    done = []

    def save(iid, im):
        im.save(os.path.join(SPR, "icon_%s.png" % iid))
        done.append(iid)
    for g in ("vital", "mix_mr", "mix_er", "mix_sr", "mix_hr"):
        save("bucket_" + g, M.bucket_icon(g))
        for k, src, mode in (("potion_", "potion_satiety", "sat"), ("dye_", "dye_satiety", "all")):
            im = Image.open(os.path.join(SPR, "icon_%s.png" % src)).convert("RGBA")
            save(k + g, M.recolor(im, M.lq_ramp(g), mode))
    save("ruby_bell", art(ICON, PAL))
    im = art(POND, PAL)
    im = im.crop(im.getbbox())
    im.save(os.path.join(YT, "pond_ruby_bell.png"))
    kl = dict(PAL, **{"#": D, "w": L, "a": G2, "c": G2})                 # Klasik: dış hatsız, az ton
    im = art(POND, kl)
    im.crop(im.getbbox()).save(os.path.join(SPR, "pond_ruby_bell.png"))
    p = os.path.join(ROOT, "assets", "source", "item_icons_v1037.json")
    d = json.load(open(p, encoding="utf-8"))
    for i in done:
        assert i in ITEMS, i
        d[i] = "çizim" if i == "ruby_bell" or i.startswith("bucket") else "paket+boya"
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(len(done), "simge")


if __name__ == "__main__":
    main()
