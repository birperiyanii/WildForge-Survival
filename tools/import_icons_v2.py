"""v0.5.1: kullanıcının gönderdiği arayüz ikon sayfasını (assets/source/ui_icons_sheet1.png, 10×10 + 5) keser.

Her hücre saydam arka planla kırpılır, kareye ortalanır ve 64×64 ui_ic_<ad>.png olarak yazılır. Eski piksel
ikonların yerini alır; aynı anlamdaki eski adlara da kopyalanır (ALIAS)."""

import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "assets", "source", "ui_icons_sheet1.png")
OUT = os.path.join(HERE, "..", "assets", "sprites")

NAMES = [
    "anvil apple back bag bed bluetooth bolt book book2 build",
    "cave chart piechart chat check chest clock coin compass coords",
    "copy dodge dog door dove drop edit eraser exit fish",
    "fish_orange flag fire food eye gear gears globe web grid4",
    "hammer hand handshake heart helmet house info quest keyboard layout",
    "leaf list lock map meat medal mode_apocalypse mode_brutal palette infinity",
    "herb needle_sew pause paw person pickaxe pin pine play ffwd",
    "rating rabbit relic reload sync saddle rotate save cloud scroll",
    "scroll2 search seeds shield skull sound sparkle sprout stomach store",
    "sun sunrise sword swords chat2 target thermo trophy trophy_silver urn",
    "warn wave zoomin zoomout key",
]
# yeni ikonun eski adlarla da kullanılması (aynı anlam)
ALIAS = {
    "play": ["play2"], "gear": ["gear2", "settings"], "save": ["save2"], "reload": ["reload2"],
    "globe": ["globe2", "world"], "info": ["info2"], "sparkle": ["sparkle2", "mode2_creative", "mode_creative"],
    "chart": ["chart2", "stats"], "fish": ["fish2"], "sword": ["sword2"], "sun": ["sun2"], "edit": ["pencil"],
    "book": ["redbook", "journal"], "skull": ["mode2_brutal"], "dove": ["mode2_peaceful", "mode_peaceful"],
    "fire": ["mode2_apocalypse"], "mode_apocalypse": [], "infinity": [], "exit": [],
    "door": [], "dog": ["pet"], "chest": [], "relic": ["artifact"], "quest": [], "bag": [],
    "coords": [], "zoomin": [], "zoomout": [], "back": ["back2"], "seeds": ["seed"], "web": [],
    "trophy": ["trophy2"], "trophy_silver": [], "cave": [], "bed": [], "check": [],
}


def rows_of(mask, gap=3):
    out, s, last = [], None, None
    for i, x in enumerate(mask):
        if x:
            if s is None:
                s = i
            last = i
        elif s is not None and i - last > gap:
            out.append((s, last + 1))
            s = None
    if s is not None:
        out.append((s, last + 1))
    return out


def main(size=64):
    im = Image.open(SRC).convert("RGBA")
    a = np.asarray(im)
    alpha = a[..., 3] > 40
    rows = rows_of(alpha.any(axis=1))
    assert len(rows) == len(NAMES), rows
    pitch = im.width / 10.0
    written = []
    for (y0, y1), names in zip(rows, NAMES):
        for j, name in enumerate(names.split()):
            x0, x1 = int(j * pitch), int((j + 1) * pitch)
            if len(names.split()) == 5:                       # son satır ortalı (5 ikon)
                off = (im.width - 5 * pitch) / 2.0
                x0, x1 = int(off + j * pitch), int(off + (j + 1) * pitch)
            cell = im.crop((x0, y0, x1, y1))
            ca = np.asarray(cell)[..., 3] > 40
            cr = rows_of(ca.any(axis=0), gap=12)            # komşu ikondan taşan kırıntıları at
            rr = rows_of(ca.any(axis=1), gap=12)
            if not cr or not rr:
                continue
            cx0, cx1 = max(cr, key=lambda r: r[1] - r[0])
            cy0, cy1 = max(rr, key=lambda r: r[1] - r[0])
            cell = cell.crop((cx0, cy0, cx1, cy1))
            w, h = cell.size
            side = int(max(w, h) * 1.06)
            sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
            sq.paste(cell, ((side - w) // 2, (side - h) // 2), cell)
            sq = sq.resize((size, size), Image.LANCZOS)
            for nm in [name] + ALIAS.get(name, []):
                sq.save(os.path.join(OUT, "ui_ic_%s.png" % nm))
                written.append(nm)
    return written


if __name__ == "__main__":
    print(len(main()), "ikon yazıldı")
