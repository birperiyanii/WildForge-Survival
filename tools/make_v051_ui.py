"""v0.5.1 Duraklat menüsü (görsel 2) için pixel art arayüz parçaları.

Renkler referans görselin analiz notlarından (hex) alınmıştır. Hepsi 3× büyütülmüş piksel ızgarasıdır
(diğer ui_* parçalarıyla aynı piksel boyu). Çalıştır: python3 tools/make_v051_ui.py"""

import os
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "sprites")
S = 3


def h(x, a=255):
    x = x.lstrip("#")
    return (int(x[0:2], 16), int(x[2:4], 16), int(x[4:6], 16), a)


def save(name, im):
    im.resize((im.width * S, im.height * S), Image.NEAREST).save(os.path.join(OUT, name + ".png"))


def rect(im, x0, y0, x1, y1, c):
    for y in range(y0, y1):
        for x in range(x0, x1):
            im.putpixel((x, y), c)


def button(name, frame, rim, light, main, shade, down=False):
    """16×16: koyu dış çizgi, altın kenar, üst/sol ışık, ana yüzey, alt gölge (basılıyken ters)."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    rect(im, 0, 0, 16, 16, frame)
    rect(im, 1, 1, 15, 15, rim)
    rect(im, 2, 2, 14, 14, main)
    if down:
        rect(im, 2, 2, 14, 4, shade)
        rect(im, 2, 12, 14, 14, light)
    else:
        rect(im, 2, 2, 14, 3, light)
        rect(im, 2, 2, 3, 12, light)
        rect(im, 2, 11, 14, 14, shade)
    for x, y in ((2, 2), (13, 2), (2, 13), (13, 13)):
        im.putpixel((x, y), h("f4d06f"))
    save(name + ("_down" if down else ""), im)


def inset(name, fill, edge, dark):
    """Gömme koyu ahşap kutu (bilgi şeridi, dünya kutusu, ses kutusu)."""
    im = Image.new("RGBA", (12, 12), (0, 0, 0, 0))
    rect(im, 0, 0, 12, 12, dark)
    rect(im, 1, 1, 11, 11, edge)
    rect(im, 2, 2, 11, 11, fill)
    rect(im, 1, 11, 12, 12, h("7a5130"))
    rect(im, 11, 1, 12, 12, h("7a5130"))
    save(name, im)


def banner():
    """Başlık bandı: koyu zemin, kalın altın/bronz kenar."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    rect(im, 0, 0, 16, 16, h("1a0d04"))
    rect(im, 1, 1, 15, 15, h("e2b25f"))
    rect(im, 2, 2, 14, 14, h("a8793a"))
    rect(im, 3, 3, 13, 13, h("1a0d04"))
    rect(im, 4, 4, 12, 12, h("3b210e"))
    rect(im, 4, 4, 12, 5, h("4e2d14"))
    save("ui_pause_banner", im)


def frame():
    """Ana çerçeve: koyu ceviz dış kenar, altın iç çizgi, orta kahve yüzey, altın köşe süsleri."""
    n = 24
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    rect(im, 0, 0, n, n, h("1e0e04"))
    rect(im, 1, 1, n - 1, n - 1, h("4a2511"))
    rect(im, 1, 1, n - 1, 2, h("6d3a1b"))
    rect(im, 1, 1, 2, n - 1, h("6d3a1b"))
    rect(im, 1, n - 2, n - 1, n - 1, h("2b1408"))
    rect(im, 4, 4, n - 4, n - 4, h("c99a4a"))
    rect(im, 5, 5, n - 5, n - 5, h("2b1408"))
    rect(im, 6, 6, n - 6, n - 6, h("7a4f2a"))
    rect(im, 6, 6, n - 6, 7, h("8a5d33"))
    gold, gl = h("e2b25f"), h("a8793a")
    for cx, cy in ((0, 0), (n - 5, 0), (0, n - 5), (n - 5, n - 5)):
        rect(im, cx, cy, cx + 5, cy + 5, h("1e0e04"))
        rect(im, cx + 1, cy + 1, cx + 4, cy + 4, gold)
        im.putpixel((cx + 2, cy + 2), gl)
    save("ui_pause_frame", im)


def icon(name, rows, pal):
    """rows: 16 satırlık karakter ızgarası; pal: karakter → renk."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in pal:
                im.putpixel((x, y), pal[ch])
    im.resize((64, 64), Image.NEAREST).save(os.path.join(OUT, "ui_ic_" + name + ".png"))


K = h("2a170b")
ICONS = {
    "clock": ([
        "................",
        ".....KKKKKK.....",
        "...KKwwwwwwKK...",
        "..KwwwwKwwwwwK..",
        "..KwwwwKwwwwwK..",
        ".KwwwwwKwwwwwwK.",
        ".KwwwwwKwwwwwwK.",
        ".KwwwwwKKKKwwwK.",
        ".KwwwwwwwwwwwwK.",
        ".KwwwwwwwwwwwwK.",
        "..KwwwwwwwwwwK..",
        "..KwwwwwwwwwwK..",
        "...KKwwwwwwKK...",
        ".....KKKKKK.....",
        "................",
        "................"], {"K": K, "w": h("f6ebd7")}),
    "heart": ([
        "................",
        "................",
        "..KKKK...KKKK...",
        ".KrrllK.KrrrrK..",
        "KrrlllrKrrrrrrK.",
        "KrrllrrrrrrrrrK.",
        "KrrrrrrrrrrrrrK.",
        "KrrrrrrrrrrrrdK.",
        ".KrrrrrrrrrrdK..",
        "..KrrrrrrrrdK...",
        "...KrrrrrrdK....",
        "....KrrrrdK.....",
        ".....KrrdK......",
        "......KdK.......",
        ".......K........",
        "................"], {"K": K, "r": h("e0353d"), "l": h("ff8a8a"), "d": h("9e1c22")}),
    "pine": ([
        ".......K........",
        "......KgK.......",
        ".....KgggK......",
        "....KgggggK.....",
        ".....KgggK......",
        "....KgggggK.....",
        "...KgggggggK....",
        "....KgggggK.....",
        "...KgggggggK....",
        "..KgggggggggK...",
        ".KgggggggggggK..",
        "..KKKKKbKKKKK...",
        "......KbK.......",
        "......KbK.......",
        "......KKK.......",
        "................"], {"K": K, "g": h("45a84a"), "b": h("7a4a22")}),
    "copy": ([
        "................",
        "....KKKKKKKK....",
        "....KwwwwwwK....",
        "....KwwwwwwK....",
        ".KKKKKKKKwwK....",
        ".KwwwwwwKwwK....",
        ".KwwwwwwKwwK....",
        ".KwwwwwwKwwK....",
        ".KwwwwwwKwwK....",
        ".KwwwwwwKKKK....",
        ".KwwwwwwK.......",
        ".KwwwwwwK.......",
        ".KKKKKKKK.......",
        "................",
        "................",
        "................"], {"K": K, "w": h("e9dcc2")}),
    "play2": ([
        "................",
        "..KK............",
        "..KyKK..........",
        "..KyyyKK........",
        "..KyyyyyKK......",
        "..KyyyyyyyKK....",
        "..KyyyyyyyyyKK..",
        "..KyyyyyyyyyyyK.",
        "..KoooooooooooK.",
        "..KoooooooooKK..",
        "..KoooooooKK....",
        "..KoooooKK......",
        "..KoooKK........",
        "..KoKK..........",
        "..KK............",
        "................"], {"K": h("5a3a05"), "y": h("f7d24a"), "o": h("d9a520")}),
    "dog": ([
        "................",
        ".KKK......KKK...",
        "KbbbK....KbbbK..",
        "KbbbKKKKKKbbbK..",
        "KbbKttttttKbbK..",
        ".KKttttttttKK...",
        "..KtKKttKKtK....",
        "..KtKwttKwtK....",
        "..KttttttttK....",
        "..KtccKKcctK....",
        "..KtcKKKKctK....",
        "...KccKKccK.....",
        "...KcccrccK.....",
        "....KKKKKK......",
        "................",
        "................"], {"K": K, "b": h("8a4a1e"), "t": h("d9944a"), "c": h("f6e3c4"),
                             "w": h("ffffff"), "r": h("e0606a")}),
    "handshake": ([
        "......KKKK......",
        ".....K....K.....",
        "....K.KKKK.K....",
        "......K..K......",
        ".......KK.......",
        "................",
        "KK...........KK.",
        "KsK.KKKKKK..KsK.",
        "KsKKccccccK.KsK.",
        "KsKccKccKccKKsK.",
        "KsKcKccKccKcKsK.",
        "KsKccccccccccsK.",
        "KsK.KccccccK.sK.",
        "KK...KKKKKK..KK.",
        "................",
        "................"], {"K": h("15293e"), "s": h("5b92c7"), "c": h("f0c58a")}),
}

ICONS.update({
    "meat": ([
        "................",
        "..........KK....",
        ".........KwwK...",
        "....KKKKKKwwK...",
        "...KrrrrrKKK....",
        "..KrllrrrrK.....",
        ".KrllrrrrrrK....",
        ".KrlrrrrrrrK....",
        ".KrrrrrrrrdK....",
        ".KrrrrrrrddK....",
        "..KrrrrrddK.....",
        "...KKddddK......",
        ".....KKKK.......",
        "................",
        "................",
        "................"], {"K": K, "r": h("c8643a"), "l": h("e89a6a"), "d": h("8a3a1e"), "w": h("f6ebd7")}),
    "drop": ([
        ".......K........",
        "......KbK.......",
        "......KbK.......",
        ".....KbbbK......",
        ".....KbbbK......",
        "....KbbbbbK.....",
        "...KblbbbbbK....",
        "...KblbbbbbK....",
        "..KbllbbbbbbK...",
        "..KblbbbbbbbK...",
        "..KbbbbbbbbdK...",
        "...KbbbbbbdK....",
        "....KbbbbdK.....",
        ".....KKKKK......",
        "................",
        "................"], {"K": h("10304e"), "b": h("3d8ee0"), "l": h("a8d8ff"), "d": h("24609e")}),
    "bolt": ([
        "........KKKK....",
        ".......KyyyK....",
        "......KyyyK.....",
        ".....KyyyK......",
        "....KyyyK.......",
        "...KyyyyKKKK....",
        "..KyyyyyyyyK....",
        "..KKKKyyyyK.....",
        ".....KyyyK......",
        "....KyyyK.......",
        "...KyyK.........",
        "..KyyK..........",
        "..KyK...........",
        "..KK............",
        "................",
        "................"], {"K": h("5a3a05"), "y": h("f7d24a")}),
    "thermo": ([
        "......KKK.......",
        ".....KwwwK......",
        ".....KwrwK......",
        ".....KwrwK.K....",
        ".....KwrwK......",
        ".....KwrwK.K....",
        ".....KwrwK......",
        ".....KwrwK.K....",
        ".....KwrwK......",
        "....KrrrrrK.....",
        "...KrrlrrrrK....",
        "...KrrrrrrrK....",
        "...KrrrrrrrK....",
        "....KrrrrrK.....",
        ".....KKKKK......",
        "................"], {"K": K, "w": h("e8e8e8"), "r": h("e0353d"), "l": h("ff9a9a")}),
    "sun2": ([
        "......y.........",
        "..y...y...y.....",
        "...y.KKK.y......",
        "....KyyyK.......",
        "yy.KyyyyyK.yy...",
        "...KyyyyyKKKK...",
        "....KyyyKwwwwK..",
        "...y.KKKwwwwwwK.",
        "..y....KwwwwwwwK",
        "......KwwwwwwwwK",
        ".....KwwwwwwwwwK",
        ".....KKKKKKKKKK.",
        "................",
        "................",
        "................",
        "................"], {"K": h("5a4a3a"), "y": h("f7c83a"), "w": h("e8eef4")}),
    "wave": ([
        "......K.........",
        ".....KbK........",
        "....KblbK.......",
        "....KbbbK.......",
        ".....KKK........",
        "................",
        ".KK...KK...KK...",
        "KbbK.KbbK.KbbK..",
        "K..KKK..KKK..K..",
        "................",
        ".KK...KK...KK...",
        "KbbK.KbbK.KbbK..",
        "K..KKK..KKK..K..",
        "................",
        "................",
        "................"], {"K": h("10304e"), "b": h("5ca4d6"), "l": h("cfe8ff")}),
    "apple": ([
        ".........K......",
        "........KgK.....",
        "......KKgKK.....",
        "...KKKrrKrKKK...",
        "..KrrllrrrrrrK..",
        ".KrrllrrrrrrrrK.",
        ".KrllrrrrrrrrrK.",
        ".KrlrrrrrrrrrrK.",
        ".KrrrrrrrrrrrdK.",
        ".KrrrrrrrrrrrdK.",
        "..KrrrrrrrrrdK..",
        "..KrrrrrrrrddK..",
        "...KKrrKKrrKK...",
        ".....KK..KK.....",
        "................",
        "................"], {"K": K, "r": h("d8312e"), "l": h("ff8a7a"), "d": h("8e1a18"), "g": h("45a84a")}),
    "stomach": ([
        "...KK...........",
        "...KpK..........",
        "...KpK..........",
        "...KppKKKK......",
        "....KppppppK....",
        "...KppllppppK...",
        "..KpplpppppppK..",
        "..KppppppppppK..",
        "..KppppKKKpppK..",
        "...KKKK...KppK..",
        "...........KppK.",
        "..KK........KpK.",
        ".KyyK........K..",
        "KyKKyK..........",
        "KyyyyK..........",
        "KKKKKK.........."], {"K": K, "p": h("e07a80"), "l": h("ffb0b8"), "y": h("f7c83a")}),
    "check": ([
        "................",
        "............KK..",
        "...........KggK.",
        "..........KggK..",
        ".........KggK...",
        ".KK.....KggK....",
        "KggK...KggK.....",
        ".KggK.KggK......",
        "..KggKggK.......",
        "...KgggK........",
        "....KgK.........",
        ".....K..........",
        "................",
        "................",
        "................",
        "................"], {"K": h("12501a"), "g": h("4ad85a")}),
    "door": ([
        "..KKKKKKKK......",
        "..KbbbbbbK......",
        "..KbddddbK......",
        "..KbdbbdbK......",
        "..KbdbbdbK..K...",
        "..KbdbbdbK..KK..",
        "..KbbbbyyKKKKrK.",
        "..KbdbbyyrrrrrrK",
        "..KbdbbdbKKKKrK.",
        "..KbdbbdbK..KK..",
        "..KbddddbK..K...",
        "..KbbbbbbK......",
        "..KKKKKKKK......",
        "................",
        "................",
        "................"], {"K": h("2a1206"), "b": h("b8743a"), "d": h("8a5226"), "y": h("f4d06f"),
                             "r": h("e0353d")}),
    "gear2": ([
        "......KKK.......",
        "...KK.KgK.KK....",
        "..KggKKgKKggK...",
        "...KgggggggK....",
        ".KKKggKKKggKKK..",
        "KgggKK...KKgggK.",
        "KgggK.....KgggK.",
        ".KKgK.....KgKK..",
        "KgggK.....KgggK.",
        "KgggKK...KKgggK.",
        ".KKKggKKKggKKK..",
        "...KgggggggK....",
        "..KggKKgKKggK...",
        "...KK.KgK.KK....",
        "......KKK.......",
        "................"], {"K": h("2a2a2a"), "g": h("b8bcc0")}),
    "save2": ([
        "KKKKKKKKKKKKKK..",
        "KbbKwwwwwwKbbbK.",
        "KbbKwwwwwwKbbbbK",
        "KbbKwwwwKwKbbbbK",
        "KbbKwwwwKwKbbbbK",
        "KbbKKKKKKKKbbbbK",
        "KbbbbbbbbbbbbbbK",
        "KbbKKKKKKKKKKbbK",
        "KbbKwwwwwwwwKbbK",
        "KbbKwwwwwwwwKbbK",
        "KbbKwwwwwwwwKbbK",
        "KbbKwwwwwwwwKbbK",
        "KKKKKKKKKKKKKKKK",
        "................",
        "................",
        "................"], {"K": h("1c2a3a"), "b": h("5a7ea6"), "w": h("e8eef4")}),
    "reload2": ([
        "....KKKKKK..K...",
        "..KKooooooKKoK..",
        ".KooKKKKKKoooK..",
        ".KoK.....KooooK.",
        "KoK......KKKKKK.",
        "KoK.............",
        "KKK.........KKK.",
        ".............KoK",
        ".KKKKKK......KoK",
        ".KooooK.....KoK.",
        "..KoooKKKKKKooK.",
        "..KoKKooooooKK..",
        "...K..KKKKKK....",
        "................",
        "................",
        "................"], {"K": h("4a2a06"), "o": h("f0a030")}),
})

ICONS.update({
    "pin": ([
        "....KKKKK.......",
        "...KoooooK......",
        "..KooKKKooK.....",
        "..KoK...KoK.....",
        "..KooKKKooK.....",
        "..KoooooooK.....",
        "...KoooooK......",
        "...KoooooK......",
        "....KoooK.......",
        "....KoooK.......",
        ".....KoK........",
        ".....KoK........",
        "......K.........",
        "................",
        "................",
        "................"], {"K": h("4a2a06"), "o": h("e8b84b")}),
    "needle": ([
        "...........KK...",
        "..........KrrK..",
        ".........KrrrK..",
        "........KrrrK...",
        ".......KrrrK....",
        "......KrrrK.....",
        ".....KwwwK......",
        "....KwwwK.......",
        "...KwwwK........",
        "..KwwwK.........",
        "..KwwK..........",
        "...KK...........",
        "................",
        "................",
        "................",
        "................"], {"K": K, "r": h("e0353d"), "w": h("d8d8d8")}),
    "globe2": ([
        ".....KKKKK......",
        "...KKbbggbKK....",
        "..KbbbgggbbbK...",
        ".KbggbbgbbbbbK..",
        ".KggggbbbbggbK..",
        "KbgggbbbbbgggbK.",
        "KbbggbbbbbbggbK.",
        "KbbbgbbbbbbbbbK.",
        "KbbbbbbggbbbbbK.",
        "KbbbbbgggggbbbK.",
        ".KbbbbggggbbbK..",
        ".KbbbbbgggbbbK..",
        "..KbbbbbgbbbK...",
        "...KKbbbbbKK....",
        ".....KKKKK......",
        "................"], {"K": h("10304e"), "b": h("3d8ee0"), "g": h("4ab84a")}),
    "target": ([
        ".......K........",
        ".....KKKKK......",
        "...KK..K..KK....",
        "..K....K....K...",
        "..K...KKK...K...",
        ".K...K...K...K..",
        ".K..K.....K..K..",
        "KKKKK..K..KKKKK.",
        ".K..K.....K..K..",
        ".K...K...K...K..",
        "..K...KKK...K...",
        "..K....K....K...",
        "...KK..K..KK....",
        ".....KKKKK......",
        ".......K........",
        "................"], {"K": h("f6ebd7")}),
    "flag": ([
        "..KK............",
        "..KwKKKKK.......",
        "..KwKrrrrKK.....",
        "..KwKrrrrrrKK...",
        "..KwKrrlrrrrrK..",
        "..KwKrrrrrrKK...",
        "..KwKrrrrKK.....",
        "..KwKKKKK.......",
        "..KwK...........",
        "..KwK...........",
        "..KwK...........",
        "..KwK...........",
        ".KKKKK..........",
        "................",
        "................",
        "................"], {"K": K, "w": h("e8e8e8"), "r": h("e0353d"), "l": h("ff8a8a")}),
    "eraser": ([
        "................",
        "........KKK.....",
        ".......KpppK....",
        "......KpppppK...",
        ".....KpppppppK..",
        "....KwKpppppK...",
        "...KwwwKpppK....",
        "..KwwwwwKpK.....",
        ".KwwwwwwwK......",
        "..KwwwwwK.......",
        "...KwwwK........",
        "....KKK.........",
        "................",
        "................",
        "................",
        "................"], {"K": K, "p": h("e07a90"), "w": h("f0f0f0")}),
    "bed": ([
        "................",
        "................",
        "KK..............",
        "KbK.............",
        "KbKwwKKKKKKKKK..",
        "KbKwwKrrrrrrrrK.",
        "KbKKKKrrrrrrrrK.",
        "KbbbbbbbbbbbbbK.",
        "KbKKKKKKKKKKKbK.",
        "KbK.........KbK.",
        "KK...........KK.",
        "................",
        "................",
        "................",
        "................",
        "................"], {"K": K, "b": h("b8743a"), "w": h("f0f0f0"), "r": h("5ca4d6")}),
    "cave": ([
        "................",
        "................",
        ".....KKKKK......",
        "...KKsssssKK....",
        "..KssslssssK....",
        ".KssssKKKsssK...",
        ".KsssKdddKssK...",
        "KsssKdddddKssK..",
        "KssKdddddddKsK..",
        "KssKdddddddKsK..",
        "KsKddddddddKssK.",
        "KKKKKKKKKKKKKKK.",
        "................",
        "................",
        "................",
        "................"], {"K": K, "s": h("8a8a8a"), "l": h("bcbcbc"), "d": h("1a1210")}),
    "chest": ([
        "................",
        "................",
        "..KKKKKKKKKKKK..",
        ".KbbbbbbbbbbbbK.",
        ".KbbbbbbbbbbbbK.",
        ".KyyyyyKKyyyyyK.",
        ".KbbbbKyyKbbbbK.",
        ".KbbbbbKKbbbbbK.",
        ".KbbbbbbbbbbbbK.",
        ".KyyyyyyyyyyyyK.",
        ".KKKKKKKKKKKKKK.",
        "................",
        "................",
        "................",
        "................",
        "................"], {"K": K, "b": h("b8743a"), "y": h("e8b84b")}),
    "house": ([
        "................",
        ".......KK.......",
        "......KrrK......",
        ".....KrrrrK.....",
        "....KrrrrrrK....",
        "...KrrrrrrrrK...",
        "..KKKKKKKKKKKK..",
        "...KwwwwwwwwK...",
        "...KwKKwwKKwK...",
        "...KwKbbwwwwK...",
        "...KwKbbwwwwK...",
        "...KKKKKKKKKK...",
        "................",
        "................",
        "................",
        "................"], {"K": K, "r": h("d8542e"), "w": h("e8d0a0"), "b": h("8a5226")}),
    "warn": ([
        ".......KK.......",
        "......KrrK......",
        "......KrrK......",
        ".....KrrrrK.....",
        ".....KrwwrK.....",
        "....KrrwwrrK....",
        "....KrrwwrrK....",
        "...KrrrwwrrrK...",
        "...KrrrrrrrrK...",
        "..KrrrrwwrrrrK..",
        "..KrrrrwwrrrrK..",
        ".KrrrrrrrrrrrrK.",
        ".KKKKKKKKKKKKKK.",
        "................",
        "................",
        "................"], {"K": K, "r": h("e0353d"), "w": h("ffffff")}),
    "sprout": ([
        "................",
        "..KKK.....KKK...",
        ".KgggK...KgggK..",
        ".KggggK.KggggK..",
        "..KgggKKKgggK...",
        "...KKKKgKKKK....",
        ".......gK.......",
        ".......gK.......",
        ".......gK.......",
        ".......gK.......",
        "......KgK.......",
        "................",
        "................",
        "................",
        "................",
        "................"], {"K": h("12501a"), "g": h("4ad85a")}),
    "zoomin": ([
        "...KKKKK........",
        "..KwwwwwK.......",
        ".KwwwKwwwK......",
        "KwwwwKwwwwK.....",
        "KwwKKKKKwwK.....",
        "KwwwwKwwwwK.....",
        ".KwwwKwwwK......",
        "..KwwwwwKK......",
        "...KKKKKKKK.....",
        ".........KKK....",
        "..........KKK...",
        "...........KKK..",
        "............KK..",
        "................",
        "................",
        "................"], {"K": h("f6ebd7"), "w": h("3b2410")}),
    "zoomout": ([
        "...KKKKK........",
        "..KwwwwwK.......",
        ".KwwwwwwwK......",
        "KwwwwwwwwwK.....",
        "KwwKKKKKwwK.....",
        "KwwwwwwwwwK.....",
        ".KwwwwwwwK......",
        "..KwwwwwKK......",
        "...KKKKKKKK.....",
        ".........KKK....",
        "..........KKK...",
        "...........KKK..",
        "............KK..",
        "................",
        "................",
        "................"], {"K": h("f6ebd7"), "w": h("3b2410")}),
})

ICONS.update({
    "scroll2": ([
        "................",
        "..KKKKKKKKKK....",
        ".KppppppppppK...",
        ".KpKKKKKKKKpK...",
        "..KpppppppppK...",
        "..KpKKKKKKppK...",
        "..KpppppppppK...",
        "..KpKKKKKpppK...",
        "..KpppppppppK...",
        "..KpKKKKKKppK...",
        "..KpppppppppK...",
        "...KppppppppKK..",
        "..KKKKKKKKKKKpK.",
        "..KppppppppppK..",
        "...KKKKKKKKKK...",
        "................"], {"K": h("4a2a06"), "p": h("f0d8a8")}),
    "sword2": ([
        "............KKK.",
        "...........KwwK.",
        "..........KwwK..",
        ".........KwwK...",
        "........KwwK....",
        ".......KwwK.....",
        "......KwwK......",
        "..KK.KwwK.......",
        "..KyKwwK........",
        "...KyyK.........",
        "...KbKyK........",
        "..KbK.KyK.......",
        ".KbK...KK.......",
        ".KK.............",
        "................",
        "................"], {"K": K, "w": h("d8dce0"), "y": h("e8b84b"), "b": h("8a5226")}),
    "rabbit": ([
        "...KK..KK.......",
        "..KwwKKwwK......",
        "..KwpKKwpK......",
        "..KwpKKwpK......",
        "..KwwKKwwK......",
        "..KwwwwwwK......",
        ".KwwwwwwwwK.....",
        ".KwKwwwwKwwK....",
        ".KwwwppwwwwwKK..",
        "..KwwwwwwwwwwwK.",
        "...KwwwwwwwwwwK.",
        "...KwwwwwwwwwwK.",
        "....KwwKKKwwwK..",
        "....KKK...KKK...",
        "................",
        "................"], {"K": h("5a4a4a"), "w": h("f4e4e8"), "p": h("f0a0b0")}),
    "trophy2": ([
        "................",
        "..KKKKKKKKKKKK..",
        ".KyKyyyyyyyyKyK.",
        ".KyKyyllyyyyKyK.",
        ".KyKyyllyyyyKyK.",
        "..KKyylyyyyyKK..",
        "....KyyyyyyK....",
        ".....KyyyyK.....",
        "......KyyK......",
        "......KyyK......",
        ".....KyyyyK.....",
        "....KKKKKKKK....",
        "....KbbbbbbK....",
        "....KKKKKKKK....",
        "................",
        "................"], {"K": h("5a3a05"), "y": h("f2c53a"), "l": h("fff0a0"), "b": h("8a5226")}),
    "fish2": ([
        "................",
        "................",
        ".....KKKKK......",
        "...KKbbbbbKK..KK",
        "..KblbbbbbbbKKbK",
        ".KbKbbbbbbbbbbbK",
        "KbbbbbbbbbbbbbK.",
        "KbbbbbbbbbbbbbK.",
        ".KbbbbbbbbbbbbbK",
        "..KbbbbbbbbbKKbK",
        "...KKbbbbbKK..KK",
        ".....KKKKK......",
        "................",
        "................",
        "................",
        "................"], {"K": h("10304e"), "b": h("4aa0e8"), "l": h("cfe8ff")}),
    "urn": ([
        "................",
        ".....KKKKKK.....",
        ".....KccccK.....",
        "......KccK......",
        "....KKccccKK....",
        "...KcccccccccK..",
        "..KccKKKKKKccK..",
        "..KccKyyyyKccK..",
        "..KccKKKKKKccK..",
        "..KccccccccccK..",
        "...KccccccccK...",
        "....KccccccK....",
        ".....KKKKKK.....",
        "................",
        "................",
        "................"], {"K": K, "c": h("c8864a"), "y": h("e8b84b")}),
    "medal": ([
        "..KKK....KKK....",
        "..KrrK..KbbK....",
        "...KrrKKbbK.....",
        "....KrrbbK......",
        ".....KKKK.......",
        "....KyyyyK......",
        "...KyyllyyK.....",
        "..KyylyyyyyK....",
        "..KyyyyyyyyK....",
        "..KyyyyyyyyK....",
        "...KyyyyyyK.....",
        "....KyyyyK......",
        ".....KKKK.......",
        "................",
        "................",
        "................"], {"K": h("5a3a05"), "y": h("f2c53a"), "l": h("fff0a0"), "r": h("e0353d"),
                             "b": h("3d8ee0")}),
    "chart2": ([
        "................",
        "...........KKK..",
        "...........KgK..",
        ".......KKK.KgK..",
        ".......KyK.KgK..",
        "...KKK.KyK.KgK..",
        "...KrK.KyK.KgK..",
        "...KrK.KyK.KgK..",
        "...KrK.KyK.KgK..",
        "...KrK.KyK.KgK..",
        ".KKKKKKKKKKKKKK.",
        "................",
        "................",
        "................",
        "................",
        "................"], {"K": K, "r": h("e0353d"), "y": h("f2c53a"), "g": h("4ad85a")}),
    "book2": ([
        "................",
        ".KKKKKK.KKKKKK..",
        "KwwwwwwKwwwwwwK.",
        "KwKKKKwKwKKKKwK.",
        "KwwwwwwKwwwwwwK.",
        "KwKKKKwKwKKKKwK.",
        "KwwwwwwKwwwwwwK.",
        "KwKKKwwKwwKKKwK.",
        "KwwwwwwKwwwwwwK.",
        "KbbbbbbKbbbbbbK.",
        ".KKKKKKKKKKKKK..",
        "................",
        "................",
        "................",
        "................",
        "................"], {"K": h("4a2a06"), "w": h("f6ebd7"), "b": h("b8743a")}),
    "grid4": ([
        "................",
        ".KKKKKK.KKKKKK..",
        ".KwwwwK.KwwwwK..",
        ".KwwwwK.KwwwwK..",
        ".KwwwwK.KwwwwK..",
        ".KKKKKK.KKKKKK..",
        "................",
        ".KKKKKK.KKKKKK..",
        ".KwwwwK.KwwwwK..",
        ".KwwwwK.KwwwwK..",
        ".KwwwwK.KwwwwK..",
        ".KKKKKK.KKKKKK..",
        "................",
        "................",
        "................",
        "................"], {"K": h("3a2410"), "w": h("f0d8a8")}),
    "lock": ([
        "................",
        ".....KKKKK......",
        "....KwwwwwK.....",
        "...KwK...KwK....",
        "...KwK...KwK....",
        "..KKKKKKKKKKK...",
        "..KyyyyyyyyyK...",
        "..KyyyyKyyyyK...",
        "..KyyyKKKyyyK...",
        "..KyyyyKyyyyK...",
        "..KyyyyyyyyyK...",
        "..KKKKKKKKKKK...",
        "................",
        "................",
        "................",
        "................"], {"K": K, "w": h("b8bcc0"), "y": h("c0a060")}),
})

ICONS.update({
    "info2": ([
        ".....KKKKKK.....",
        "...KKbbbbbbKK...",
        "..KbbbbwwbbbbK..",
        ".KbbbbbwwbbbbbK.",
        ".KbbbbbbbbbbbbK.",
        "KbbbbbwwwbbbbbbK",
        "KbbbbbbwwbbbbbbK",
        "KbbbbbbwwbbbbbbK",
        "KbbbbbbwwbbbbbbK",
        "KbbbbbbwwbbbbbbK",
        ".KbbbbbwwbbbbbK.",
        ".KbbbbwwwwbbbbK.",
        "..KbbbbbbbbbbK..",
        "...KKbbbbbbKK...",
        ".....KKKKKK.....",
        "................"], {"K": h("0e2a4a"), "b": h("2f79d0"), "w": h("ffffff")}),
})


def menu_parts():
    """Ana menü (görsel: ana menü): perçinli koyu ahşap çerçeve, ikon kutusu, damarlı renkli levhalar."""
    n = 24
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    rect(im, 0, 0, n, n, h("241106"))
    rect(im, 1, 1, n - 1, n - 1, h("5c3416"))
    rect(im, 1, 1, n - 1, 2, h("8c5629"))
    rect(im, 1, n - 2, n - 1, n - 1, h("3b200c"))
    rect(im, 3, 3, n - 3, n - 3, h("3b200c"))
    for cx, cy in ((2, 2), (n - 4, 2), (2, n - 4), (n - 4, n - 4)):
        rect(im, cx, cy, cx + 2, cy + 2, h("d8a060"))
        im.putpixel((cx + 1, cy + 1), h("8c5629"))
    save("ui_menu_frame", im)
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    rect(im, 0, 0, 16, 16, h("241106"))
    rect(im, 1, 1, 15, 15, h("8c5629"))
    rect(im, 2, 2, 14, 14, h("4a2a10"))
    rect(im, 2, 2, 14, 3, h("2e1806"))
    save("ui_menu_iconbox", im)
    planks = {"green": ("1c4218", "58b34c", "3b8e34", "266321", "34802e"),
              "blue": ("142d47", "4b88c4", "2f679e", "1e446b", "2a5d90"),
              "wood": ("3b210b", "bd7c3e", "9e632b", "6e421b", "8e5826")}
    for name, (fr, hi, mid, sh, gr) in planks.items():
        w, hh = 24, 20
        im = Image.new("RGBA", (w, hh), (0, 0, 0, 0))
        rect(im, 0, 0, w, hh, h(fr))
        rect(im, 1, 1, w - 1, hh - 1, h(mid))
        rect(im, 1, 1, w - 1, 3, h(hi))
        rect(im, 1, hh - 4, w - 1, hh - 1, h(sh))
        for y, x0, x1 in ((6, 3, 14), (9, 8, 21), (12, 2, 10), (14, 12, 22)):
            rect(im, x0, y, x1, y + 1, h(gr))
        save("ui_plank_" + name, im)


def elevator_sprites():
    """Asansör: ahşap çerçeve, halat, makara ve platform (dünya nesnesi 16×24, simge 16×16)."""
    W_, D_, G_, R_, M_ = h("b8743a"), h("6e421b"), h("e8b84b"), h("d8c090"), h("8a8a8a")
    im = Image.new("RGBA", (16, 24), (0, 0, 0, 0))
    rect(im, 1, 2, 3, 24, D_)
    rect(im, 13, 2, 15, 24, D_)
    rect(im, 1, 1, 15, 3, W_)
    rect(im, 6, 0, 10, 3, M_)
    rect(im, 7, 3, 8, 15, R_)
    rect(im, 8, 3, 9, 15, R_)
    rect(im, 3, 15, 13, 17, W_)
    rect(im, 3, 17, 13, 18, D_)
    rect(im, 3, 21, 13, 23, D_)
    for x in (4, 7, 10):
        im.putpixel((x, 16), G_)
    im.save(os.path.join(OUT, "elevator.png"))
    ic = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    rect(ic, 1, 1, 3, 16, D_)
    rect(ic, 13, 1, 15, 16, D_)
    rect(ic, 1, 0, 15, 2, W_)
    rect(ic, 7, 2, 9, 9, R_)
    rect(ic, 3, 9, 13, 11, W_)
    rect(ic, 6, 12, 10, 13, G_)
    rect(ic, 7, 13, 9, 15, G_)
    ic.save(os.path.join(OUT, "icon_elevator.png"))


def metal_corners(im, n, size=4):
    """Köşelere gri metal L plaka + perçin."""
    M, D, L = h("6e747a"), h("3f444a"), h("a8aeb4")
    for cx, cy, fx, fy in ((0, 0, 1, 1), (n - size, 0, -1, 1), (0, n - size, 1, -1), (n - size, n - size, -1, -1)):
        rect(im, cx, cy, cx + size, cy + size, D)
        rect(im, cx + 1 if fx > 0 else cx, cy + 1 if fy > 0 else cy, cx + size - (0 if fx > 0 else 1),
             cy + size - (0 if fy > 0 else 1), M)
        im.putpixel((cx + (1 if fx > 0 else size - 2), cy + (1 if fy > 0 else size - 2)), L)


def enter_parts():
    """Yeni Dünya / Kayıtlı Dünyalar ekranı parçaları (referans görseller)."""
    n = 32
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    rect(im, 0, 0, n, n, h("291307"))
    rect(im, 1, 1, n - 1, n - 1, h("4a2511"))
    rect(im, 1, 1, n - 1, 2, h("6d3a1b"))
    rect(im, 3, 3, n - 3, n - 3, h("291307"))
    rect(im, 4, 4, n - 4, n - 4, (0, 0, 0, 0))          # iç kısım ayrı döşenir (ui_plank_tile)
    metal_corners(im, n, 6)
    save("ui_enter_frame", im)
    t = Image.new("RGBA", (48, 16), h("b57a42"))
    rect(t, 0, 0, 48, 1, h("c88d52"))
    rect(t, 0, 14, 48, 15, h("9a6230"))
    rect(t, 0, 15, 48, 16, h("7a4a22"))
    for x0, x1, y in ((3, 17, 5), (22, 40, 9), (8, 20, 11), (30, 46, 4)):
        rect(t, x0, y, x1, y + 1, h("a86e3a"))
    rect(t, 31, 1, 32, 14, h("8a5226"))
    t.resize((48 * S, 16 * S), Image.NEAREST).save(os.path.join(OUT, "ui_plank_tile.png"))
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    rect(im, 0, 0, 16, 16, h("2a1406"))
    rect(im, 1, 1, 15, 15, h("8f5e2e"))
    rect(im, 2, 2, 14, 14, h("4d2e16"))
    rect(im, 2, 2, 14, 3, h("331d0c"))
    save("ui_enter_input", im)
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    rect(im, 0, 0, 16, 16, h("2a1406"))
    rect(im, 1, 1, 15, 15, h("9e6b34"))
    rect(im, 2, 2, 14, 14, h("4a2b14"))
    metal_corners(im, 16, 3)
    save("ui_enter_desc", im)
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    rect(im, 0, 0, 16, 16, h("2a1406"))
    rect(im, 1, 1, 15, 15, h("8f5e2e"))
    rect(im, 2, 2, 14, 14, h("4d2e16"))
    rect(im, 2, 13, 14, 14, h("3a200c"))
    metal_corners(im, 16, 3)
    save("ui_world_card", im)
    for name, fill, hi, sh, rim in (("ui_mode_card", "8a5628", "a66c37", "5c3615", "4a2a10"),
                                    ("ui_mode_card_sel", "368a38", "58b85c", "226126", "7ce068")):
        im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        rect(im, 0, 0, 16, 16, h("2a1406"))
        rect(im, 1, 1, 15, 15, h(rim))
        rect(im, 2, 2, 14, 14, h("d4a843") if name.endswith("sel") else h("6a3e18"))
        rect(im, 3, 3, 13, 13, h(fill))
        rect(im, 3, 3, 13, 4, h(hi))
        rect(im, 3, 12, 13, 13, h(sh))
        for cx, cy in ((2, 2), (12, 2), (2, 12), (12, 12)):
            rect(im, cx, cy, cx + 2, cy + 2, h("d4a843"))
        save(name, im)
    c = [h(x) for x in ("4d2b08", "c99a4a", "e8a43c", "c98224", "8c5412")]
    button("ui_pbtn_amber", *c)
    button("ui_pbtn_amber", *c, down=True)


ICONS.update({
    "mode2_infinite": ([
        "K..............K",
        "KwK..........KwK",
        ".KwK..KK.KK.KwK.",
        "..KwKKrrKrrKwK..",
        "...KwKrrrrKwK...",
        "..KrrKwrrKwKrK..",
        "..KrrrKwwKrrrK..",
        "..KrrrKwwKrrrK..",
        "...KrKwrrKwKK...",
        "....KwKrrrKwK...",
        "...KwK.KrK.KwK..",
        "..KwK...K...KwK.",
        ".KbK.........KbK",
        ".KK...........KK",
        "................",
        "................"], {"K": K, "w": h("d8dce0"), "r": h("e0353d"), "b": h("8a5226")}),
    "mode2_brutal": ([
        "....KKKKKKK.....",
        "...KwwwwwwwK....",
        "..KwwwwwwwwwK...",
        "..KwwwwwwwwwK...",
        "..KwKKKwKKKwK...",
        "..KwKKKwKKKwK...",
        "..KwwwwKwwwwK...",
        "...KwwwwwwwK....",
        "....KwKwKwK.....",
        "....KwwwwwK.....",
        ".....KKKKK......",
        "................",
        "................",
        "................",
        "................",
        "................"], {"K": h("1a1a1a"), "w": h("f4f4f0")}),
    "mode2_peaceful": ([
        "......KKK.......",
        ".....KwwwKyy....",
        ".....KwKwKyyy...",
        ".....KwwwK......",
        "......KwK.......",
        "......KwK.......",
        "..KK..KwwK......",
        ".KwwKKwwwwKK....",
        "KwwwwwwwwwwwK...",
        "KwwwwwwwwwwwK...",
        ".KwwwwwwwwwK..g.",
        "..KwwwwwwwK..gg.",
        "...KKKKKKK..g...",
        "....yy..yy......",
        "................",
        "................"], {"K": h("3a3a3a"), "w": h("f4f4f0"), "y": h("f0a030"), "g": h("4ad85a")}),
    "mode2_apocalypse": ([
        ".......K........",
        "......KrK.......",
        ".....KrrK..K....",
        ".....KrorK.KK...",
        "..K..KroorKrK...",
        "..KK.KrooorrK...",
        ".KrrKrooyoorrK..",
        ".KrrrooyyyoorK..",
        ".KrroooyyyyorK..",
        ".KrrooyyyyyorK..",
        "..KrooyyyyyorK..",
        "..KrroyyyyorK...",
        "...KrrooooorK...",
        "....KKKKKKKK....",
        "................",
        "................"], {"K": h("5a1a06"), "r": h("e0402a"), "o": h("f08a28"), "y": h("ffd147")}),
    "mode2_creative": ([
        ".......K........",
        ".......y........",
        "......KyK.......",
        "..y...yyy...y...",
        "......yyy.......",
        ".....yyyyy......",
        "KyyyyyylyyyyyyK.",
        ".....yyyyy......",
        "......yyy.......",
        "..y...yyy...y...",
        "......KyK.......",
        ".......y........",
        ".......K........",
        "................",
        "................",
        "................"], {"K": h("a87a10"), "y": h("f7d24a"), "l": h("ffffff")}),
    "mode2_custom": ([
        "..........KKK...",
        ".....KKKKKwwwK..",
        "...KKbbggKwKKK..",
        "..KbbbgggKwK....",
        ".KbggbbgbKwwK...",
        ".KggggbbKwwK....",
        "KbgggbbKwwK.....",
        "KbbggbKwwKbbK...",
        "KbbbgKwwKbbbK...",
        "KbbbKwwKbbbbK...",
        ".KKwwwKbbbbK....",
        ".KwwwKbbbbbK....",
        "..KKKbbbbbK.....",
        "...KKbbbbKK.....",
        ".....KKKKK......",
        "................"], {"K": h("10304e"), "b": h("3d8ee0"), "g": h("4ab84a"), "w": h("c8ccd0")}),
    "sparkle2": ([
        ".......K........",
        ".......y........",
        "......yyy.......",
        "......yly.......",
        ".....yyyyy......",
        "KyyyyylllyyyyyK.",
        ".....yyyyy......",
        "......yly.......",
        "......yyy.......",
        ".......y........",
        ".......K........",
        "................",
        "................",
        "................",
        "................",
        "................"], {"K": h("a87a10"), "y": h("f7d24a"), "l": h("ffffff")}),
    "swords": ([
        "KK..........KK..",
        "KwK........KwK..",
        ".KwK......KwK...",
        "..KwK....KwK....",
        "...KwK..KwK.....",
        "....KwKKwK......",
        ".....KwwK.......",
        ".....KwwK.......",
        "....KwKKwK......",
        "..KKwK..KwKK....",
        "..KyK....KyK....",
        ".KyKK....KKyK...",
        "KyK........KyK..",
        "KK..........KK..",
        "................",
        "................"], {"K": h("2a1406"), "w": h("d8c090"), "y": h("e8b84b")}),
    "redbook": ([
        "..KKKKKKKKKK....",
        ".KrrrrrrrrrrK...",
        ".KrllrrrrrrrK...",
        ".KrlrrKKKKrrK...",
        ".KrlrrKyyKrrK...",
        ".KrlrrKKKKrrK...",
        ".KrlrrrrrrrrK...",
        ".KrlrrrrrrrrK...",
        ".KrlrrrrrrrrK...",
        ".KrlrrrrrrrrK...",
        ".KrwwwwwwwwwK...",
        ".KKKKKKKKKKKK...",
        "................",
        "................",
        "................",
        "................"], {"K": h("3a0a06"), "r": h("d8312e"), "l": h("ff7a6a"), "y": h("f4d06f"),
                             "w": h("f6ebd7")}),
    "mushrooms": ([
        "................",
        "................",
        "......KKKK......",
        ".....KbbbbK.....",
        "....KbwbbbbK....",
        "....KKKKKKKK.KK.",
        "......KcK...KbbK",
        "......KcK..KKKKK",
        "......KcK....KcK",
        ".....KccK....KcK",
        "..gg.KKKKgg.KKKg",
        ".gggggggggggggg.",
        "................",
        "................",
        "................",
        "................"], {"K": h("3a1e0a"), "b": h("b8743a"), "w": h("f0d8a8"), "c": h("e8d0a8"),
                             "g": h("4a9a3a")}),
    "trash": ([
        "......KKKK......",
        "..KKKKwwwwKKKK..",
        "..KwwwwwwwwwwK..",
        "..KKKKKKKKKKKK..",
        "...KwKwKwKwKK...",
        "...KwKwKwKwKK...",
        "...KwKwKwKwKK...",
        "...KwKwKwKwKK...",
        "...KwKwKwKwKK...",
        "...KwKwKwKwKK...",
        "...KwwwwwwwwK...",
        "....KKKKKKKK....",
        "................",
        "................",
        "................",
        "................"], {"K": h("4a1008"), "w": h("f0d8d0")}),
    "pencil": ([
        "...........KK...",
        "..........KppK..",
        ".........KppK...",
        "........KyyK....",
        ".......KyyK.....",
        "......KyyK......",
        ".....KyyK.......",
        "....KyyK........",
        "...KyyK.........",
        "..KwwK..........",
        "..KwK...........",
        "..KK............",
        "................",
        "................",
        "................",
        "................"], {"K": h("3a1e0a"), "p": h("e07a90"), "y": h("e8b84b"), "w": h("f0d8a8")}),
    "back2": ([
        "................",
        ".....KK.........",
        "....KwK.........",
        "...KwwK.........",
        "..KwwwKKKKKKKK..",
        ".KwwwwwwwwwwwK..",
        "KwwwwwwwwwwwwK..",
        ".KwwwwwwwwwwwK..",
        "..KwwwKKKKKKKK..",
        "...KwwK.........",
        "....KwK.........",
        ".....KK.........",
        "................",
        "................",
        "................",
        "................"], {"K": h("3a1206"), "w": h("f0e0c8")}),
    "globegear": ([
        "................",
        "......KKKKK.....",
        "....KKbbggbKK...",
        "...KbbbgggbbbK..",
        "..KbggbbgbbbbbK.",
        "..KggggbbbbggbK.",
        ".KbgggbbbbbgggbK",
        ".KbbggbbbKKbggbK",
        ".KbbbgbbKssKbbbK",
        ".KbbbbbKsKKsKbbK",
        "..KbbbbKsKKsKbK.",
        "..KbbbbbKssKbbK.",
        "...KbbbbbKKbbK..",
        "....KKbbbbbKK...",
        "......KKKKK.....",
        "................"], {"K": h("10304e"), "b": h("3d8ee0"), "g": h("4ab84a"), "s": h("c8ccd0")}),
})


def wall_parts():
    """v0.5.1 kenar duvarları: üst kapak (tahta uçları) ve ön yüz parçaları; köşelerde birleşen ince duvarlar."""
    L, M, D, X, Y = h("dcb07a"), h("c08d58"), h("a06e40"), h("7e532f"), h("4a2c1b")
    cap = Image.new("RGBA", (16, 6), M)
    rect(cap, 0, 0, 16, 1, L)
    rect(cap, 0, 5, 16, 6, X)
    for x in (4, 9, 13):
        rect(cap, x, 1, x + 1, 5, D)
    cap.save(os.path.join(OUT, "wall_cap_h.png"))
    capv = cap.rotate(90, expand=True)
    capv.save(os.path.join(OUT, "wall_cap_v.png"))
    face = Image.new("RGBA", (16, 14), M)
    for y in (0, 4, 8, 12):
        rect(face, 0, y, 16, y + 1, L if y == 0 else D)
    rect(face, 0, 13, 16, 14, Y)
    for x, y0 in ((5, 1), (11, 5), (3, 9), (12, 9)):
        rect(face, x, y0, x + 1, y0 + 3, X)
    face.save(os.path.join(OUT, "wall_face.png"))
    post = Image.new("RGBA", (6, 6), D)
    rect(post, 1, 1, 5, 5, M)
    post.putpixel((2, 2), L)
    post.save(os.path.join(OUT, "wall_post.png"))


def main():
    pal = {
        "ui_pbtn_green": ("163f1a", "c99a4a", "5ec468", "389e44", "236b2c"),
        "ui_pbtn_wood": ("3e220c", "c99a4a", "d2985c", "b67b42", "7d4e22"),
        "ui_pbtn_blue": ("15293e", "7fa9d4", "5b92c7", "3a6fa3", "24496e"),
        "ui_pbtn_red": ("470e09", "c99a4a", "e35b4e", "c4382b", "851f16"),
    }
    for name, cols in pal.items():
        c = [h(x) for x in cols]
        button(name, *c)
        button(name, *c, down=True)
    inset("ui_pause_inset", h("4a2a12"), h("2f1808"), h("1e0e04"))
    banner()
    frame()
    menu_parts()
    elevator_sprites()
    enter_parts()
    wall_parts()
    for name, (rows, p) in ICONS.items():
        icon(name, rows, p)


if __name__ == "__main__":
    main()
