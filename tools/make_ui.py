"""Arayüz görselleri (v0.3.1 arayüz yenilemesi): ahşap paneller, düğmeler, yuvarlak tuşlar, mini harita
çerçevesi, düğme ikonları, logo, uygulama ikonu ve açılış (presplash) görseli.

Hepsi burada pixel art olarak çizilir (dış kaynak kullanılmaz). Çalıştır: python tools/make_ui.py
Yazı tipleri: assets/fonts (SIL Open Font License; OFL-*.txt)."""

import os

from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SP = os.path.join(ROOT, "assets", "sprites")
BR = os.path.join(ROOT, "assets", "branding")
FONTS = os.path.join(ROOT, "assets", "fonts")
os.makedirs(BR, exist_ok=True)

K = (26, 16, 8, 255)            # dış çizgi
W1, W2, W3, W4 = (59, 36, 20, 255), (107, 66, 38, 255), (128, 82, 46, 255), (160, 110, 62, 255)
GOLD, GOLD_D, GOLD_L = (224, 176, 72, 255), (150, 104, 36, 255), (250, 222, 130, 255)
MET, MET_L, MET_D = (140, 136, 124, 255), (204, 198, 180, 255), (86, 82, 74, 255)
GR1, GR2, GR3 = (44, 96, 34, 255), (68, 130, 46, 255), (110, 172, 70, 255)
RD1, RD2, RD3 = (120, 40, 26, 255), (168, 66, 40, 255), (206, 104, 66, 255)
T = (0, 0, 0, 0)


def up(im, s):
    return im.resize((im.width * s, im.height * s), Image.NEAREST)


def save(im, name, folder=SP):
    im.save(os.path.join(folder, name + ".png"))


# ------------------------------------------------------------------ paneller
def wood_fill(d, x0, y0, x1, y1, base=W2, alt=W3, grain=W1, plank=6):
    for y in range(y0, y1 + 1):
        row = (y - y0) // plank
        col = base if row % 2 == 0 else alt
        for x in range(x0, x1 + 1):
            c = col
            if (y - y0) % plank == plank - 1:
                c = grain
            elif (x * 7 + y * 13 + row * 5) % 23 == 0:
                c = (col[0] - 14, col[1] - 10, col[2] - 6, 255)
            d.point((x, y), c)


def corner_bracket(d, x, y, fx, fy):
    """4×4 metal köşe plakası ve perçin (fx, fy: yön)."""
    for i in range(5):
        for j in range(5):
            if i < 2 or j < 2:
                px, py = x + i * fx, y + j * fy
                d.point((px, py), MET_L if (i == 0 or j == 0) else MET)
    d.point((x + 1 * fx, y + 1 * fy), MET_D)


def panel(name, size=24, b=8, fill=(W2, W3), trim=GOLD_D, dark=False):
    im = Image.new("RGBA", (size, size), T)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, size - 1, size - 1), fill=K)
    d.rectangle((1, 1, size - 2, size - 2), fill=W1)
    d.line((2, 2, size - 3, 2), fill=W4)
    d.line((2, 2, 2, size - 3), fill=W4)
    if dark:
        d.rectangle((3, 3, size - 4, size - 4), fill=(44, 30, 20, 255))
        d.rectangle((4, 4, size - 5, size - 5), fill=(36, 24, 16, 240))
        d.rectangle((b, b, size - 1 - b, size - 1 - b), fill=(36, 24, 16, 240))
    else:
        wood_fill(d, 3, 3, size - 4, size - 4, fill[0], fill[1])
        # orta bölge 9 dilimde esner: düz renk (çizgiler bant gibi büyümesin)
        d.rectangle((b, b, size - 1 - b, size - 1 - b), fill=fill[0])
    d.rectangle((3, 3, size - 4, size - 4), outline=trim)
    corner_bracket(d, 1, 1, 1, 1)
    corner_bracket(d, size - 2, 1, -1, 1)
    corner_bracket(d, 1, size - 2, 1, -1)
    corner_bracket(d, size - 2, size - 2, -1, -1)
    save(up(im, 3), name)


def button(name, top, mid, bot, rim=GOLD_D, pressed=False):
    im = Image.new("RGBA", (16, 16), T)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 15, 15), radius=2, fill=K)
    off = 1 if pressed else 0
    d.rectangle((1, 1 + off, 14, 14), fill=bot)
    d.rectangle((1, 1 + off, 14, 10), fill=mid)
    d.line((2, 2 + off, 13, 2 + off), fill=top)
    d.line((2, 2 + off, 2, 9), fill=top)
    if not pressed:
        d.line((1, 14, 14, 14), fill=(max(0, bot[0] - 30), max(0, bot[1] - 30), max(0, bot[2] - 20), 255))
    d.rectangle((1, 1 + off, 14, 14), outline=rim)
    for x, y in ((2, 2 + off), (13, 2 + off), (2, 13), (13, 13)):
        d.point((x, y), GOLD_L)
    save(up(im, 3), name)


def slot(name, rim, inner=(40, 28, 18, 255)):
    im = Image.new("RGBA", (18, 18), T)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 17, 17), fill=K)
    d.rectangle((1, 1, 16, 16), fill=rim)
    d.rectangle((2, 2, 15, 15), fill=K)
    d.rectangle((3, 3, 14, 14), fill=inner)
    d.line((3, 3, 14, 3), fill=(28, 18, 10, 255))
    d.line((3, 3, 3, 14), fill=(28, 18, 10, 255))
    save(up(im, 3), name)


def circle_button(name, inner, inner_hi, ring=W3, size=32, pressed=False):
    im = Image.new("RGBA", (size, size), T)
    d = ImageDraw.Draw(im)
    c = size / 2 - 0.5
    for y in range(size):
        for x in range(size):
            r = ((x - c) ** 2 + (y - c) ** 2) ** 0.5
            R = size / 2
            if r <= R - 0.2:
                col = K
                if r <= R - 1.2:
                    col = ring if (x + y) % 5 else W2
                    if r > R - 2.4 and y < c:
                        col = W4
                if r <= R - 3.6:
                    col = GOLD_D
                if r <= R - 4.6:
                    col = K
                if r <= R - 5.4:
                    col = inner
                    if not pressed and y < c * 0.8 and r > R - 8:
                        col = inner_hi
                d.point((x, y), col)
    save(up(im, 3), name)


def square_button(name, size=22):
    im = Image.new("RGBA", (size, size), T)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, size - 1, size - 1), radius=3, fill=K)
    wood_fill(d, 1, 1, size - 2, size - 2, W3, W2, W1, plank=5)
    d.rectangle((3, 3, size - 4, size - 4), fill=K)
    d.rectangle((4, 4, size - 5, size - 5), fill=(52, 36, 24, 230))
    for x, y in ((1, 1), (size - 2, 1), (1, size - 2), (size - 2, size - 2)):
        d.point((x, y), GOLD)
    save(up(im, 3), name)


def minimap_ring(name, size=64):
    im = Image.new("RGBA", (size, size), T)
    d = ImageDraw.Draw(im)
    c = size / 2 - 0.5
    R = size / 2
    for y in range(size):
        for x in range(size):
            r = ((x - c) ** 2 + (y - c) ** 2) ** 0.5
            if R - 7.5 < r <= R - 0.2:
                col = K
                if R - 6.6 < r <= R - 1.2:
                    col = W3 if (x * 3 + y) % 7 else W2
                    if r > R - 2.2:
                        col = W4 if y < c else W1
                if R - 7.5 < r <= R - 6.0:
                    col = GOLD_D
                d.point((x, y), col)
    # yön plakaları (harfler kodda yazılır)
    for px, py in ((c, 3.5), (c, size - 4.5), (3.5, c), (size - 4.5, c)):
        d.ellipse((px - 4.5, py - 4.5, px + 4.5, py + 4.5), fill=K)
        d.ellipse((px - 3.5, py - 3.5, px + 3.5, py + 3.5), fill=GOLD_D)
        d.ellipse((px - 2.5, py - 2.5, px + 2.5, py + 2.5), fill=(70, 46, 24, 255))
    save(up(im, 3), name)


# ------------------------------------------------------------------ ikonlar (16×16)
PAL = {".": T, "k": K, "w": (236, 240, 244, 255), "s": (168, 180, 192, 255), "d": (100, 112, 124, 255),
       "g": GOLD, "o": GOLD_D, "b": (138, 90, 51, 255), "n": (90, 58, 30, 255), "r": (214, 60, 60, 255),
       "R": (142, 30, 30, 255), "p": (244, 200, 160, 255), "P": (206, 150, 108, 255), "e": (255, 255, 255, 255),
       "l": (200, 214, 230, 255), "G": (90, 176, 64, 255), "H": (46, 122, 40, 255), "y": (248, 224, 112, 255),
       "f": (240, 128, 48, 255), "B": (60, 120, 208, 255), "c": (154, 208, 240, 255), "Y": (232, 206, 140, 255)}

ICONS = {
    "bag": """
................
.....kkkkkk.....
....kn....nk....
....kn....nk....
..kkkkkkkkkkkk..
.kbbbbbbbbbbbbk.
.kbbbbbbbbbbbbk.
.knnnnnnnnnnnnk.
.kbbbbkggkbbbbk.
.kbbbbkgokbbbbk.
.kbbbbbkkbbbbbk.
.kbbbbbbbbbbbbk.
.kbbbbbbbbbbbbk.
.knbbbbbbbbbbnk.
..kkkkkkkkkkkk..
................""",
    "hand": """
................
......kk........
.....kppk.......
.....kppk.......
.....kppkkk.....
.....kppkppkk...
...kkkppkppkpk..
..kppkppkppkppk.
..kppppppppppPk.
..kpppppppppppk.
...kppppppppPk..
...kPppppppPPk..
....kPpppppPk...
.....kPPPPPk....
.....kkkkkkk....
................""",
    "hammer": """
................
...kkkkkkkkk....
..kwsssssssdk...
..kwsssssssdk...
..kddddddddddk..
...kkkkkkkkkk...
.......kbnk.....
.......kbnk.....
.......kbnk.....
.......kbnk.....
.......kbnk.....
.......kbnk.....
.......kbnk.....
.......knnk.....
.......kkkk.....
................""",
    "build": """
................
.........kkkk...
........kwsssk..
.......kwssssdk.
........kdddsk..
.......kbkkkk...
......kbnk......
.....kbnk.......
....kbnk........
...kbnk.........
..kkkkkkkkkkkkk.
..kYYYYYYYYYYYk.
..kbbbbbbbbbbbk.
..knnnnnnnnnnnk.
..kkkkkkkkkkkkk.
................""",
    "book": """
................
..kkkkkkkkkkk...
..kRrrrrrrrrkk..
..kRrrrrrrrrkek.
..kRrggggggrkek.
..kRrrrrrrrrkek.
..kRrrgggrrrkek.
..kRrrrrrrrrkek.
..kRrrrrrrrrkek.
..kRrrrrrrrrkek.
..kRrrrrrrrrkek.
..kRrrrrrrrrkek.
..kRkkkkkkkkkek.
..kRkeeeeeeeeek.
...kkkkkkkkkkk..
................""",
    "skull": """
................
.....kkkkkkk....
....keeeeeeek...
...keeeeeeeeek..
...keeeeeeeeek..
...kekkkekkkek..
...kekkkekkkek..
...keeeekeeeek..
....keeekeeek...
.....keeeeek....
.....kekekek....
.....kkkkkkk....
...k........k...
..kek......kek..
...kekk..kkek...
....kk....kk....""",
    "dove": """
................
................
..........kkk...
.........keeek..
....kk..keekffk.
...keekkeeeek...
..keeeeeeeek....
.keeeleeeeek....
.kkeeeeeeeek....
...kkeeeeeekGk..
.....kkkkkkGHk..
..........kGk...
...........k....
................
................
................""",
    "flame": """
................
.......k........
......kfk.......
......kfk.......
.....kffk..k....
....kffyfk.kk...
....kfyyfkkfk...
...kffyyyffffk..
...kfyyyyyyffk..
..kffyyeeyyyffk.
..kfyyeeeeyyfk..
..kfyyeeeeyyfk..
...kfyyeeyyfk...
....kffffffk....
.....kkkkkk.....
................""",
    "map": """
................
..kkkkkkkkkkkk..
.kYYYYYYYYYYYYk.
.kYGGYYYYYYBYYk.
.kYGGGYYYYBBYYk.
.kYYGYYrYYYBYYk.
.kYYYYYYrYYYYYk.
.kYYBBYYYrYYGGk.
.kYBBYYYYYrYGGk.
.kYYYYYYYYYrYYk.
.kYYYYYYYYkYrYk.
.kYYGGYYYkYkYYk.
.kYYGGYYYYkYYYk.
.kYYYYYYYYYYYYk.
..kkkkkkkkkkkk..
................""",
    "sword": """
................
............kkk.
...........kwwk.
..........kwwsk.
.........kwwsk..
........kwwsk...
.......kwwsk....
..kk..kwwsk.....
..kgkkwwsk......
...kgkwsk.......
....kgok........
...kbkkgk.......
..kbnk.kgk......
.kbnk...kk......
.kkk............
................""",
    "pick": """
................
...kkkkkk.......
..kwsssssk......
.kskkkkkwsk.....
.kk....kbkwk....
......kbnk.kk...
.....kbnk.......
....kbnk........
...kbnk.........
..kbnk..........
.kbnk...........
.kkk............
................
................
................
................""",
    "house": """
................
.......kk.......
......kRRk......
.....kRrRRk.....
....kRrRRRRk....
...kRrRRRRRRk...
..kkkkkkkkkkkk..
...kYYYYYYYYk...
...kYkkkYYYYk...
...kYkckYkkYk...
...kYkkkYkbYk...
...kYYYYYkbYk...
...kYYYYYkbYk...
...kkkkkkkkkk...
................
................""",
    "chat": """
................
..kkkkkkkkkkkk..
.keeeeeeeeeeeek.
.keeeeeeeeeeeek.
.kekkkekkkekkek.
.keeeeeeeeeeeek.
.kekkkkkkkekeek.
.keeeeeeeeeeeek.
.keeeeeeeeeeeek.
..kkkkkeekkkkk..
......keek......
......kek.......
......kk........
................
................
................""",
    "dash": """
................
................
................
..........kk....
.kkkk.....kek...
..........keek..
...kkkkkkkkeeek.
...keeeeeeeeeeek
...kkkkkkkkeeek.
..........keek..
.kkkk.....kek...
..........kk....
................
................
................
................""",
}


def grid_icon(name, art):
    rows = [r for r in art.strip("\n").split("\n")]
    im = Image.new("RGBA", (16, 16), T)
    for y, row in enumerate(rows[:16]):
        for x, ch in enumerate(row[:16]):
            im.putpixel((x, y), PAL.get(ch, T))
    return im


def outline(im):
    """Şekle 1 pikselik koyu dış hat."""
    a = im.split()[3]
    grown = a.filter(ImageFilter.MaxFilter(3))
    base = Image.new("RGBA", im.size, K)
    out = Image.new("RGBA", im.size, T)
    out.paste(base, (0, 0), grown)
    out.alpha_composite(im)
    return out


def geo_icons():
    res = {}
    im = Image.new("RGBA", (16, 16), T)
    d = ImageDraw.Draw(im)
    d.rectangle((4, 3, 6, 12), fill=PAL["e"])
    d.rectangle((9, 3, 11, 12), fill=PAL["e"])
    res["pause"] = outline(im)
    im = Image.new("RGBA", (16, 16), T)
    d = ImageDraw.Draw(im)
    d.polygon([(5, 3), (5, 12), (12, 7)], fill=PAL["e"])
    res["play"] = outline(im)
    im = Image.new("RGBA", (16, 16), T)
    d = ImageDraw.Draw(im)
    d.polygon([(2, 7), (7, 2), (7, 5), (13, 5), (13, 10), (7, 10), (7, 13), (2, 8)], fill=PAL["e"])
    res["back"] = outline(im)
    im = Image.new("RGBA", (16, 16), T)
    d = ImageDraw.Draw(im)
    d.ellipse((1, 1, 14, 14), fill=PAL["B"])
    d.rectangle((7, 6, 8, 11), fill=PAL["e"])
    d.rectangle((7, 3, 8, 4), fill=PAL["e"])
    res["info"] = outline(im)
    im = Image.new("RGBA", (16, 16), T)
    d = ImageDraw.Draw(im)
    d.ellipse((1, 1, 14, 14), fill=PAL["B"])
    for x, y in ((4, 4), (5, 4), (4, 5), (5, 5), (6, 5), (5, 6), (9, 8), (10, 8), (9, 9), (10, 9), (11, 9),
                 (10, 10), (4, 10), (5, 11), (9, 3), (10, 3)):
        im.putpixel((x, y), PAL["G"])
    d.arc((1, 1, 14, 14), 200, 300, fill=PAL["c"])
    res["globe"] = outline(im)
    im = Image.new("RGBA", (16, 16), T)
    d = ImageDraw.Draw(im)
    d.polygon([(8, 1), (10, 6), (15, 8), (10, 10), (8, 15), (6, 10), (1, 8), (6, 6)], fill=PAL["y"])
    d.polygon([(8, 4), (9, 7), (12, 8), (9, 9), (8, 12), (7, 9), (4, 8), (7, 7)], fill=PAL["e"])
    res["sparkle"] = outline(im)
    im = Image.new("RGBA", (16, 16), T)
    d = ImageDraw.Draw(im)
    for i, h in enumerate((5, 9, 12)):
        d.rectangle((2 + i * 4, 14 - h, 4 + i * 4, 13), fill=PAL["G"] if i < 2 else PAL["y"])
    res["quality"] = outline(im)
    im = Image.new("RGBA", (16, 16), T)
    d = ImageDraw.Draw(im)
    d.ellipse((4, 4, 11, 11), fill=PAL["y"])
    for a, b, c_, e in ((7, 0, 8, 2), (7, 13, 8, 15), (0, 7, 2, 8), (13, 7, 15, 8)):
        d.rectangle((a, b, c_, e), fill=PAL["y"])
    for x, y in ((2, 2), (13, 2), (2, 13), (13, 13), (3, 3), (12, 3), (3, 12), (12, 12)):
        im.putpixel((x, y), PAL["y"])
    res["sun"] = outline(im)
    im = Image.new("RGBA", (16, 16), T)
    d = ImageDraw.Draw(im)
    d.polygon([(2, 6), (5, 6), (9, 2), (9, 13), (5, 9), (2, 9)], fill=PAL["e"])
    d.arc((8, 4, 13, 11), 300, 60, fill=PAL["e"])
    d.arc((8, 2, 15, 13), 300, 60, fill=PAL["e"])
    res["sound"] = outline(im)
    im = Image.new("RGBA", (16, 16), T)
    d = ImageDraw.Draw(im)
    d.rectangle((1, 1, 6, 6), fill=PAL["G"])
    d.rectangle((9, 1, 14, 6), fill=PAL["e"])
    d.rectangle((1, 9, 6, 14), fill=PAL["e"])
    d.rectangle((9, 9, 14, 14), fill=PAL["G"])
    res["layout"] = outline(im)
    im = Image.new("RGBA", (16, 16), T)
    d = ImageDraw.Draw(im)
    d.ellipse((3, 3, 12, 12), outline=PAL["e"])
    d.ellipse((6, 6, 9, 9), fill=PAL["e"])
    d.line((0, 7, 3, 7), fill=PAL["e"])
    d.line((12, 7, 15, 7), fill=PAL["e"])
    res["fov"] = outline(im)
    im = Image.new("RGBA", (16, 16), T)
    d = ImageDraw.Draw(im)
    d.line((8, 1, 8, 14), fill=PAL["e"])
    d.line((1, 8, 14, 8), fill=PAL["e"])
    d.polygon([(8, 0), (6, 3), (10, 3)], fill=PAL["r"])
    res["coords"] = outline(im)
    return res


def mode_icons():
    sp = lambda n: Image.open(os.path.join(SP, n + ".png")).convert("RGBA")
    heart = sp("hud_health").resize((10, 10), Image.NEAREST)
    im = Image.new("RGBA", (16, 16), T)
    sw = grid_icon("sword", ICONS["sword"])
    im.alpha_composite(sw.resize((14, 14), Image.NEAREST), (1, 1))
    im.alpha_composite(sw.transpose(Image.FLIP_LEFT_RIGHT).resize((14, 14), Image.NEAREST), (1, 1))
    im.alpha_composite(heart, (3, 3))
    return {"mode_infinite": im, "mode_brutal": grid_icon("skull", ICONS["skull"]),
            "mode_peaceful": grid_icon("dove", ICONS["dove"]), "mode_apocalypse": grid_icon("flame", ICONS["flame"])}


def icons():
    out = {k: grid_icon(k, v) for k, v in ICONS.items()}
    out.update(geo_icons())
    out.update(mode_icons())
    out["mode_creative"] = out["sparkle"]
    sp = lambda n: Image.open(os.path.join(SP, n + ".png")).convert("RGBA")
    out["build"] = out["house"]
    for k, src in (("shield", "icon_steel_shield"), ("helmet", "icon_steel_helmet"),
                   ("gear", "icon_gear"), ("seed", "icon_acorn")):
        out[k] = sp(src)
    for k, im in out.items():
        save(up(im, 4), "ui_ic_" + k)
    return out


# ------------------------------------------------------------------ logo, ikon, açılış
def pixel_text(text, font_path, px, fill_top, fill_bot, border=K, shadow=True):
    font = ImageFont.truetype(font_path, px)
    bbox = font.getbbox(text)
    w, h = bbox[2] - bbox[0] + 8, bbox[3] - bbox[1] + 8
    mask = Image.new("L", (w, h), 0)
    dm = ImageDraw.Draw(mask)
    dm.fontmode = "1"
    dm.text((4 - bbox[0], 4 - bbox[1]), text, font=font, fill=255)
    grad = Image.new("RGBA", (w, h))
    for y in range(h):
        t = y / max(1, h - 1)
        col = tuple(int(fill_top[i] * (1 - t) + fill_bot[i] * t) for i in range(3)) + (255,)
        ImageDraw.Draw(grad).line((0, y, w, y), fill=col)
    txt = Image.new("RGBA", (w, h), T)
    txt.paste(grad, (0, 0), mask)
    # üst parlaklık şeridi
    hl = Image.new("RGBA", (w, h), T)
    for y in range(h):
        for x in range(w):
            if mask.getpixel((x, y)) and y > 0 and not mask.getpixel((x, y - 1)):
                hl.putpixel((x, y), (255, 244, 200, 255))
    txt.alpha_composite(hl)
    big = Image.new("RGBA", (w + 6, h + 8), T)
    m2 = mask.filter(ImageFilter.MaxFilter(5))
    ol = Image.new("RGBA", (w, h), border)
    if shadow:
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 150))
        big.paste(sh, (3, 5), m2)
    big.paste(ol, (3, 3), m2)
    big.alpha_composite(txt, (3, 3))
    return big


def logo():
    head = pixel_text("WildForge", os.path.join(FONTS, "Bitter-ExtraBold.ttf"), 46, (255, 226, 120), (214, 122, 30))
    sub = pixel_text("SURVIVAL", os.path.join(FONTS, "FiraSans-Bold.ttf"), 15, (240, 248, 230), (186, 214, 170))
    W = head.width + 24
    banner_w = sub.width + 34
    H = head.height + sub.height + 10
    im = Image.new("RGBA", (W, H + 4), T)
    # şerit (banner)
    bx0 = (W - banner_w) // 2
    by0 = head.height - 6
    d = ImageDraw.Draw(im)
    d.polygon([(bx0 - 8, by0 + 3), (bx0 + 2, by0 + 3), (bx0 + 2, by0 + sub.height + 3), (bx0 - 8, by0 + sub.height + 3),
               (bx0 - 3, by0 + sub.height // 2 + 3)], fill=GR1, outline=K)
    d.polygon([(bx0 + banner_w + 8, by0 + 3), (bx0 + banner_w - 2, by0 + 3), (bx0 + banner_w - 2, by0 + sub.height + 3),
               (bx0 + banner_w + 8, by0 + sub.height + 3), (bx0 + banner_w + 3, by0 + sub.height // 2 + 3)],
              fill=GR1, outline=K)
    d.rectangle((bx0, by0, bx0 + banner_w, by0 + sub.height + 1), fill=K)
    d.rectangle((bx0 + 1, by0 + 1, bx0 + banner_w - 1, by0 + sub.height), fill=GR2)
    d.line((bx0 + 2, by0 + 2, bx0 + banner_w - 2, by0 + 2), fill=GR3)
    d.rectangle((bx0 + 1, by0 + 1, bx0 + banner_w - 1, by0 + sub.height), outline=GOLD_D)
    im.alpha_composite(sub, ((W - sub.width) // 2, by0 + 1))
    im.alpha_composite(head, ((W - head.width) // 2, 0))
    # yapraklar ve kıvılcım
    for x, y, c in ((12, 14, GR3), (14, 12, GR2), (W - 14, 14, GR3), (W - 16, 12, GR2), (W // 2 + 64, 6, GOLD_L)):
        d.point((x, y), c)
    big = up(im, 4)
    save(big, "logo", BR)
    return im


def app_icon(logo_small):
    N = 64
    im = Image.new("RGBA", (N, N), T)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, N - 1, N - 1), radius=10, fill=K)
    d.rounded_rectangle((2, 2, N - 3, N - 3), radius=9, fill=W2)
    d.rounded_rectangle((5, 5, N - 6, N - 6), radius=7, fill=(40, 86, 40, 255))
    for y in range(6, N - 6):
        for x in range(6, N - 6):
            if (x * 5 + y * 3) % 17 == 0:
                im.putpixel((x, y), (58, 112, 50, 255))
    sp = lambda n: Image.open(os.path.join(SP, n + ".png")).convert("RGBA")
    sw = up(grid_icon("sword", ICONS["sword"]), 2)
    pk = up(grid_icon("pick", ICONS["pick"]), 2).transpose(Image.FLIP_LEFT_RIGHT)
    im.alpha_composite(outline(pk), (16, 12))
    im.alpha_composite(outline(sw), (16, 12))
    f = ImageFont.truetype(os.path.join(FONTS, "Bitter-ExtraBold.ttf"), 14)
    t = Image.new("L", (N, 20), 0)
    td = ImageDraw.Draw(t)
    td.fontmode = "1"
    td.text((N // 2, 2), "WF", font=f, fill=255, anchor="mt")
    ol = t.filter(ImageFilter.MaxFilter(3))
    im.paste(Image.new("RGBA", (N, 20), K), (0, 44), ol)
    im.paste(Image.new("RGBA", (N, 20), GOLD), (0, 44), t)
    save(up(im, 8), "icon", BR)


def presplash(logo_im):
    W, H = 640, 360
    im = Image.new("RGBA", (W, H), (30, 52, 32, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, H, 2):
        for x in range((y * 7) % 11, W, 11):
            d.point((x, y), (36, 62, 38, 255))
    lg = up(logo_im, 2)
    im.alpha_composite(lg, ((W - lg.width) // 2, (H - lg.height) // 2 - 30))
    f = ImageFont.truetype(os.path.join(FONTS, "FiraSans-SemiBold.ttf"), 16)
    d.text((W // 2, H - 70), "Yükleniyor…", font=f, fill=(232, 220, 180, 255), anchor="mm")
    d.rectangle((W // 2 - 90, H - 52, W // 2 + 90, H - 44), outline=(20, 12, 6, 255), fill=(52, 36, 22, 255))
    d.rectangle((W // 2 - 88, H - 50, W // 2 - 30, H - 46), fill=GOLD)
    save(up(im, 2).convert("RGB"), "presplash", BR)


if __name__ == "__main__":
    panel("ui_panel_wood")
    panel("ui_panel", fill=((90, 58, 34, 255), (98, 64, 38, 255)))
    panel("ui_panel_dark", dark=True)
    button("ui_btn", GR3, GR2, GR1)
    button("ui_btn_down", GR2, GR1, GR1, pressed=True)
    button("ui_btn_wood", W4, W3, W2)
    button("ui_btn_wood_down", W3, W2, W1, pressed=True)
    button("ui_btn_red", RD3, RD2, RD1)
    button("ui_btn_red_down", RD2, RD1, RD1, pressed=True)
    button("ui_btn_sel", GR3, GR2, GR1, rim=GOLD_L)
    button("ui_input", (30, 20, 12, 255), (36, 24, 14, 255), (40, 28, 18, 255))
    slot("ui_slot", W3)
    slot("ui_slot_sel", GOLD_L, inner=(64, 48, 26, 255))
    circle_button("ui_round", (40, 74, 40, 255), (58, 98, 52, 255))
    circle_button("ui_round_down", (30, 58, 30, 255), (30, 58, 30, 255), pressed=True)
    circle_button("ui_round_act", (54, 92, 44, 255), (78, 124, 58, 255), size=40)
    circle_button("ui_round_act_down", (38, 70, 32, 255), (38, 70, 32, 255), size=40, pressed=True)
    circle_button("ui_joy_base", (36, 46, 40, 200), (44, 56, 48, 200), ring=MET, size=40)
    square_button("ui_square")
    panel("ui_plate", size=12, b=4, dark=True)
    minimap_ring("ui_minimap_ring")
    icons()
    lg = logo()
    app_icon(lg)
    presplash(lg)
    print("ui tamam")
