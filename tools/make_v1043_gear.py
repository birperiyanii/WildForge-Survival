"""1.0.0.4.3 ekipman ve maden görselleri: 98 parça + 9 özel silah ikonu, barut, saçma, uranyum, ametist ok; elde dönen
silah çizimleri (arms43.png), karakterde görünen 7 zırh takımı (armor43.png), uranyum kayası (7 biyom tabanı, büyük damar).
Çalıştır: python tools/make_v1043_gear.py"""
import json
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import art43 as A  # noqa: E402
import make_v1040_armor as M40  # noqa: E402

SPR = os.path.join(ROOT, "assets", "sprites")
YT = os.path.join(ROOT, "assets", "packs", "yenitarz")
FX = os.path.join(ROOT, "assets", "fx")
MAN = os.path.join(ROOT, "assets", "source", "item_icons_v1037.json")
WPN = [m + "_" + p for m in A.METALS for p in ("sword", "halberd", "hammer")] + list(A.SPECIAL)


def manifest(ids):
    m = json.load(open(MAN, encoding="utf8"))
    raw = open(MAN, encoding="utf8").read()
    for i in ids:
        m[i] = "yeniden çizim"
    json.dump(m, open(MAN, "w", encoding="utf8"), ensure_ascii=False, indent=(1 if "\n" in raw else None))


def swap(src, pal):
    """Baskın rengi verilen rampaya, parlaklık sırasıyla çevirir (koyu dış hat kalır)."""
    im = src.copy()
    cs = sorted({c[:3] for c in im.getdata() if c[3] > 60 and sum(c[:3]) > 130}, key=M40.lum)
    mp = {c: pal[min(4, int(i * 5 / max(1, len(cs))))] for i, c in enumerate(cs)}
    for y in range(im.height):
        for x in range(im.width):
            c = im.getpixel((x, y))
            if c[:3] in mp and c[3] > 60:
                im.putpixel((x, y), mp[c[:3]] + (c[3],))
    return im


def uranium_rocks():
    """Zümrüt kayasının yeşili yerine uranyumun sarı-yeşil ışıması; kristal ucu ve kayada fazladan ışıltı."""
    pal = A.R["uranium"]
    n = 0
    for base in (SPR, YT):
        for f in sorted(os.listdir(base)):
            if "ore_emerald" not in f:
                continue
            e = Image.open(os.path.join(base, f)).convert("RGBA")
            r = Image.open(os.path.join(base, f.replace("emerald", "ruby"))).convert("RGBA")
            o = e.copy()
            gem = {(x, y) for y in range(e.height) for x in range(e.width) if e.getpixel((x, y)) != r.getpixel((x, y))}
            for x, y in gem:
                c = e.getpixel((x, y))
                k = M40.lum(c) / 255.0
                t = 0 if k < .22 else 1 if k < .38 else 2 if k < .55 else 3 if k < .75 else 4
                o.putpixel((x, y), pal[t] + (c[3],))
            for x, y in sorted(gem)[::5]:                    # kayaya sızan ışık
                for dx, dy in ((1, 1), (-1, 2)):
                    q = (x + dx, y + dy)
                    if 0 <= q[0] < o.width and 0 <= q[1] < o.height and q not in gem and M40.lum(o.getpixel(q)) > 70 \
                            and o.getpixel(q)[3] == 255 and M40.lum(o.getpixel(q)) < 200:
                        o.putpixel(q, pal[1] + (255,))
            o.save(os.path.join(base, f.replace("emerald", "uranium")), optimize=True)
            n += 1
    return n


def small():
    S, P = A.S, A.P
    out = {}
    out["uranium"] = S(["", "", "......3", ".....342.", "....33421..3", "....32321.342", ".3..32211.3321", "342.32211.3221", "3321322112221",
                        "322132211221", ".22122111211", "aabbcbbabba", ".aabbbaaba", "..aaaaaa"], P(**{"01234": "uranium", "abcde": "stone"}), x0=1)
    out["gunpowder"] = S(["", "", "....lmml", ".....kl", "....lmnl", "...lmnnml", "..lmnbcnml", "..lmbcdcml", "..kmacbdml", "..klbabcnl",
                          "..kllmnnlk", "...kkllkk"], P(**{"abcde": "coal", "klmno": "leather"}), x0=2)
    out["shot"] = S(["", "", "", ".....34", "....2343", "....1232.34", ".34..11.2343", "2343.34.1232", "1232234311", ".1112332.34",
                     "....1112343", ".......1232", "........11"], P(**{"01234": "silver"}), x0=2)
    out["raw_uranium"] = out["uranium"]
    return out


def main():
    ids = []
    for m in A.METALS:
        for p in A.PIECES:
            iid = "%s_%s" % (m, p)
            A.piece(m, p).img().save(os.path.join(SPR, "icon_%s.png" % iid), optimize=True)
            ids.append(iid)
    for iid, fn in A.SPECIAL.items():
        fn().img().save(os.path.join(SPR, "icon_%s.png" % iid), optimize=True)
        ids.append(iid)
    for iid, ic in small().items():
        if iid.startswith("raw_"):
            continue
        im = ic if isinstance(ic, Image.Image) else ic.img()
        im.save(os.path.join(SPR, "icon_%s.png" % iid), optimize=True)
        ids.append(iid)
    am = A.R["amethyst"]
    src = os.path.join(SPR, "icon_obsidian_arrow.png")
    if os.path.exists(src):
        a = Image.open(src).convert("RGBA")
        b = a.copy()
        for y in range(b.height):
            for x in range(b.width):
                c = b.getpixel((x, y))
                if c[3] > 60 and x + (b.height - 1 - y) > b.width * 1.12 and sum(c[:3]) > 90:
                    b.putpixel((x, y), am[1 + min(3, int(M40.lum(c) / 60))] + (255,))
        b.save(os.path.join(SPR, "icon_amethyst_arrow.png"), optimize=True)
        ids.append("amethyst_arrow")
    print(uranium_rocks(), "uranyum kayası")
    # elde dönen silahlar: simge sol üste bakar
    sh = Image.new("RGBA", (24 * 16, 24 * len(WPN)))
    for j, w in enumerate(WPN):
        ic = M40.load("icon_" + w)
        up = 0 if w in ("emerald_bow",) else 90
        for a in range(16):
            sh.paste(M40.rot(ic, 24, a * 22.5 - 45 - up), (a * 24, j * 24))
    sh.save(os.path.join(FX, "arms43.png"), optimize=True)
    # karakterde 7 takım
    CW, CH = M40.CW, M40.CH
    sh = Image.new("RGBA", (CW * 36, CH * 7))
    for j, m in enumerate(A.METALS):
        for pi, part in enumerate(("helmet", "chest", "pants")):
            ic = M40.load("icon_%s_%s" % (m, part))
            r = [A.R[m][k] for k in (0, 1, 2, 3)]
            r = [A.R[m][1], A.R[m][2], A.R[m][3], A.R[m][4]] if part == "helmet" else r
            acc = A.R[A.TRIM["iron"]][3]
            for di, d in enumerate(M40.DIRS):
                for f in range(3):
                    if part == "helmet":
                        im = M40.helmet(ic, d, r, A.OUT)
                    elif part == "chest":
                        im = M40.recolor(M40.load("pc_shirt_tunic_%s_%d" % (d, f)), r, A.OUT, acc, "chest")
                    else:
                        im = M40.recolor(M40.load("pc_pants_%s_%d" % (d, f)), r, A.OUT, acc, "legs")
                    sh.paste(im, ((pi * 12 + di * 3 + f) * CW, j * CH))
    sh.save(os.path.join(FX, "armor43.png"), optimize=True)
    manifest(ids)
    print(len(ids), "ikon")


if __name__ == "__main__":
    main()
