"""v1.0.0.3.7 arayüz ikonları (kullanıcı seçimi "Hepsi B" = Icons Essential, Crusenho, CC BY 4.0).

Oyunun bütün ui_ic_* ikonları (64×64) Icons Essential paketinden alınır (16×16, 4 kat, en yakın komşu).
Pakette karşılığı olmayanlar aynı tarzda çizilir: 16×16, renkli dolgu, koyu mor-lacivert dış hat (70,64,116)
otomatik, üstte açık vurgu. Eşleme örnekleri kullanıcıya gösterilen ve onaylanan ikon-uyum.png ile aynıdır
(Ayarlar Gear, Çanta Basket, Harita MagnifyingGlass, Üretim Hammer, Kaydet FloppyDisk, Ana Menü Home,
Günlük Book, Hayvanlar CatHead, Market Coin2, Ses SpeakerOn).
Kaynak: assets/source/icons_essential/ (paketteki 16×16 ikonlar; lisans CREDITS.md'de).
Çalıştırma: python tools/make_v1037_icons.py"""

import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "source", "icons_essential")
SPR = os.path.join(ROOT, "assets", "themes", "_icons37")   # Peritick (özgün arayüz) assets/sprites'takileri kullanır
OUTLINE = (70, 64, 116, 255)

P = {'L': (215, 215, 242), 'G': (184, 184, 217), 'g': (148, 148, 175), 'h': (110, 104, 150),
     'b': (59, 173, 255), 'B': (119, 221, 255), 'c': (191, 234, 255), 'n': (73, 86, 152),
     'y': (255, 223, 64), 'Y': (255, 238, 152), 'u': (255, 182, 26), 'U': (233, 128, 64),
     'r': (222, 64, 64), 'R': (255, 128, 118), 'k': (140, 40, 56),
     'e': (84, 200, 52), 'E': (150, 240, 110), 'f': (46, 130, 52),
     'w': (155, 119, 95), 'W': (190, 158, 128), 'd': (110, 76, 60),
     'p': (150, 90, 200), 'P': (205, 165, 245), 'x': (246, 246, 250), 's': (90, 59, 72),
     'a': (240, 205, 160), 'A': (210, 160, 120), 'm': (230, 120, 150)}


def grid(rows, outline=OUTLINE):
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y, r in enumerate(rows):
        for x, ch in enumerate(r.ljust(16, '.')[:16]):
            if ch != '.':
                px[x, y] = P[ch] + (255,)
    o = im.copy()
    op = o.load()
    for y in range(16):
        for x in range(16):
            if px[x, y][3] == 0 and any(0 <= x + dx < 16 and 0 <= y + dy < 16 and px[x + dx, y + dy][3]
                                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                op[x, y] = outline
    return o


D = {}
D["anvil"] = ["", "", "", "...gLLLLLLLLLg..", ".gGLLLLLLLLLLLg.", "gGGGGGGGGGGGGGg.", "...hgGGGGGGGgh..",
              ".....hgGGGgh....", ".....hgGGGgh....", "....hgGGGGGgh...", "...hhhhhhhhhhh..", ""]
D["apple"] = ["", ".......d.ff.....", ".......dfEf.....", "....rrrdrrr.....", "...rRRrrrrrr....", "..rRRrrrrrrrr...",
              "..rRrrrrrrrrr...", "..rrrrrrrrrrr...", "..rrrrrrrrrrr...", "..rrrrrrrrrrk...", "...rrrrrrrrk....",
              "....rrkkrrk.....", ""]
D["run"] = ["", "", "", "..bbbb..........", ".bBBBb..........", ".bBcBbb.........", ".bBcBBbbb.......", ".bBBBxBxBbbb....",
            ".bBBBBxBxBBBbb..", ".bbBBBBBBBBBBBb.", ".nbbbbbbbbbbbbb.", ".xxxxxxxxxxxxxx.", ".GGGGGGGGGGGGGG.", ""]
D["heart"] = ["", "", "..rrr...rrr.....", ".rRRrr.rrrrr....", ".rRrrrrrrrrr....", ".rrrrrrrrrrr....",
              ".rrrrrrrrrrk....", "..rrrrrrrrk.....", "...rrrrrrk......", "....rrrrk.......", ".....rrk........",
              "......k.........", ""]
D["drop"] = ["", "......b.........", ".....bBb........", ".....bBb........", "....bBBbb.......", "...bBcBbbb......",
             "...bBcBbbb......", "..bBcBbbbbb.....", "..bBBbbbbbb.....", "..bbbbbbbbn.....", "...bbbbbbn......",
             "....nnnnn.......", ""]
D["bolt"] = ["", "........yyy.....", ".......yYy......", "......yYy.......", ".....yYy........", "....yYyyyyy.....",
             "....yyyyyYy.....", ".......yYy......", "......yYy.......", ".....yYy........", "....yyy.........",
             "...uu...........", ""]
D["fire"] = ["", ".......r........", "......rUr.......", "......rUUr......", ".....rUyUr..r...", "....rUyyUUrrUr..",
             "...rUyYyyUUUr...", "...rUyYYyyUUr...", "...rUyYYYyyUr...", "...rUUyYYyUUr...", "....rUUyyUUr....",
             ".....rrUUrr.....", ""]
D["sword"] = ["", ".............LL.", "............LGL.", "...........LGL..", "..........LGL...", ".........LGL....",
              "........LGL.....", "...w...LGL......", "....w.LGL.......", ".....wGL........", "....wddw........",
              "...dd..w........", "..dd............", ".ud.............", ""]
D["swords"] = ["", ".LL.........LL..", ".LGL.......LGL..", "..LGL.....LGL...", "...LGL...LGL....",
               "....LGL.LGL.....", ".....LGLGL......", "......LGL.......", ".....LGLGL......", "..w.LGL.LGL.w...",
               "...wGL...LGw....", "..dwd.....dwd...", ".dd.........dd..", ""]
D["shield"] = ["", "..nnnnnnnnnn....", "..nbBBBbbbbn....", "..nbBcBbbbbn....", "..nbBBbbbbbn....",
               "..nbbbbyybbn....", "..nbbbyYyybn....", "..nbbbbyybbn....", "...nbbbbbbn.....", "...nbbbbbbn.....",
               "....nbbbbn......", ".....nbbn.......", "......nn........", ""]
D["helmet"] = ["", "", ".....GGGGG......", "....GLLLGGG.....", "...GLLGGGGGG....", "...GLGGGGGGG....",
               "...GGhhhhhhG....", "...GGhGGhGhG....", "...GGhGGhGhG....", "...GGGGGGGGG....", "...hG.....Gh....",
               "...hh.....hh....", ""]
D["clock"] = ["", "....LLLLLL......", "...LxxxxxxL.....", "..LxxxhxxxxL....", "..LxxxhxxxxL....",
              "..LxxxhxxxxL....", "..LxxxhhhhxL....", "..LxxxxxxxxL....", "..LxxxxxxxxL....", "...LxxxxxxL.....",
              "....LLLLLL......", ""]
D["check"] = ["", "", "............e...", "...........eE...", "..........eEe...", ".........eEe....",
              "..e.....eEe.....", "..eE...eEe......", "...eE.eEe.......", "....eEEe........", ".....ee.........", ""]
D["close"] = ["", "", "..rr......rr....", "..rRr....rRr....", "...rRr..rRr.....", "....rRrrRr......",
              ".....rRRr.......", ".....rRRr.......", "....rRrrRr......", "...rRr..rRr.....", "..rRr....rRr....",
              "..rr......rr....", ""]
D["chart"] = ["", "", "...........ee...", "...........eE...", ".......yy..eE...", ".......yY..eE...",
              "...rr..yY..eE...", "...rR..yY..eE...", "...rR..yY..eE...", "...rR..yY..eE...", ".hhhhhhhhhhhhh..",
              ".hhhhhhhhhhhhh..", ""]
D["piechart"] = ["", "....bbbbb.......", "...bBBbbbb......", "..bBbbbbbbb.....", "..bbbbbbyyy.....",
                 "..bbbbbyYyy.....", "..bbbbbyyyy.....", "..bbbbbrrrr.....", "..bbbbbrRrr.....", "...bbbbrrr......",
                 "....bbbrr.......", ""]
D["chat"] = ["", "..LLLLLLLLLLL...", ".LxxxxxxxxxxxL..", ".LxxxxxxxxxxxL..", ".LxhhxhhxhhxxL..",
             ".LxxxxxxxxxxxL..", ".LxxxxxxxxxxxL..", "..LLxLLLLLLLL...", "...LxL..........", "...LL...........", ""]
D["compass"] = ["", "....LLLLLL......", "...LxxxxxxL.....", "..LxxxxxrrxL....", "..LxxxxrRrxL....",
                "..LxxxxrrxxL....", "..LxxxhhxxxL....", "..LxxhhxxxxL....", "..LxxhxxxxxL....", "...LxxxxxxL.....",
                "....LLLLLL......", ""]
D["target"] = ["", "....rrrrrr......", "...rRxxxxrr.....", "..rRxrrrrxrr....", "..rxrRxxrrxr....",
               "..rxrxrrxrxr....", "..rxrxrrxrxr....", "..rxrrxxrrxr....", "..rrxrrrrxrr....", "...rrxxxxrr.....",
               "....rrrrrr......", ""]
D["coords"] = ["", ".......h........", ".......h........", "....GGGGGG......", "...G.......G....",
               "..G...rr...G....", "hhG..rRrr..Ghh..", "..G...rr...G....", "...G.......G....", "....GGGGGG......",
               ".......h........", ".......h........", ""]
D["cube"] = ["", "......ee........", "....eeEEee......", "..eeEEEEEEee....", "..dfeeEEeefw....", "..ddffeeffWw....",
             "..ddddfWWWww....", "..ddddWWWwww....", "..ddddWWWwww....", "..ddddWWWwww....", "...dddWWwww.....",
             ".....ddWw.......", ""]
D["dash"] = ["", "", "", ".........bb.....", ".........bBb....", "..hh.bbbbbBBb...", ".....bBBBBBBBb..",
             "..hh.bbbbbBBb...", ".........bBb....", ".........bb.....", ""]
D["ffwd"] = ["", "", "", "..e....e........", "..eE...eE.......", "..eEE..eEE......", "..eEEe.eEEe.....",
             "..eEE..eEE......", "..eE...eE.......", "..e....e........", ""]
D["flag"] = ["", "..d.............", "..drrrrrrr......", "..drRRrrrrr.....", "..drRrrrrrrr....", "..drrrrrrrr.....",
             "..drrrrrrr......", "..d.............", "..d.............", "..d.............", "..d.............",
             ".ddd............", ""]
D["grid4"] = ["", "", "..GGGG..GGGG....", "..GLLG..GLLG....", "..GLLG..GLLG....", "..GGGG..GGGG....", "",
              "..GGGG..GGGG....", "..GLLG..GLLG....", "..GLLG..GLLG....", "..GGGG..GGGG....", ""]
D["leaf"] = ["", "...........ee...", ".........eeEe...", ".......eeEEEe...", "......eEEeEe....",
             ".....eEEeEEe....", "....eEEeEEe.....", "....eEeEEe......", "....eeEEe.......", "...f.eee........",
             "..f.............", ".f..............", ""]
D["pine"] = ["", ".......f........", "......fef.......", ".....feEef......", "......fef.......", ".....feEef......",
             "....feEEeef.....", ".....feeef......", "....feEEeef.....", "...feEEeeeef....", ".......d........",
             "......ddd.......", ""]
D["mushrooms"] = ["", "", ".....rrrr.......", "...rrRxrRrr.....", "..rRrrrrxrrr....", "..rrxrrRrrrr....",
                  "...kkkkkkkk.....", ".....xaax.......", ".....xaax...rr..", ".....xaax..rRrr.", "....AAAAA...xa..",
                  ".........AAAAA..", ""]
D["infinity"] = ["", "", "", "..bbb....bbb....", ".bBBBb..bBBBb...", "bB...bbbb...Bb..", "bB....bb....Bb..",
                 "bB...bbbb...Bb..", ".bBBBb..bBBBb...", "..bbb....bbb....", ""]
D["pause"] = ["", "", "...GGG..GGG.....", "...GLG..GLG.....", "...GLG..GLG.....", "...GLG..GLG.....",
              "...GLG..GLG.....", "...GLG..GLG.....", "...GLG..GLG.....", "...GLG..GLG.....", "...GGG..GGG.....", ""]
D["pickaxe"] = ["", "....GGGGGG......", "..GGLLLLLLGG....", ".GL...dd...LG...", ".G....dd....G...",
                "......dd........", "......dd........", "......dd........", "......dd........", "......dd........",
                "......dd........", "......dd........", ""]
D["pin"] = ["", "....rrrr........", "...rRRrrr.......", "...rRrrrr.......", "...rrrrrr.......", "....rrrr........",
            ".....GG.........", ".....GG.........", ".....GG.........", "......G.........", "......G.........", ""]
D["sparkle"] = ["", ".......y........", ".......y........", "......yYy.......", "...yyyYYYyyy....",
                "......yYy.......", ".......y....y...", ".......y...yYy..", "............y...", "..y.............",
                ".yYy............", "..y.............", ""]
D["thermo"] = ["", "......GG........", ".....GxxG.......", ".....GxxG.......", ".....GrrG.......", ".....GrrG.......",
               ".....GrrG.......", ".....GrrG.......", "....GrrrrG......", "....GrRrrG......", "....GrrrrG......",
               ".....GGGG.......", ""]
D["warn"] = ["", ".......yy.......", "......yYYy......", "......yssy......", ".....yYssYy.....", ".....yYssYy.....",
             "....yYYssYYy....", "....yYYYYYYy....", "...yYYYssYYYy...", "...yyyyyyyyyy...", ""]
D["wave"] = ["", "", "", "......bbbb......", "....bbBBBBb.....", "...bBBccBbb.....", "..bBcc..bb......",
             ".bBb.....bb.....", "bBb..bbb..bbb...", "bbbbbBBbbbBBbb..", "nnnnnnnnnnnnnn..", ""]
D["globe"] = ["", "....bbbbbb......", "...beebbbbbb....", "..beeeebbeebb...", "..bbeeebbeeeb...",
              "..bbbeebbbeeb...", "..bbbbbbbbbbb...", "..bbbeebbbbbb...", "..bbbeeebbbbb...", "...bbbeebbbb....",
              "....bbbbbb......", ""]
D["bluetooth"] = ["", "......bb........", "......bBb.......", "...b..bbBb......", "....b.bb.b......",
                  ".....bbbb.......", "......bb........", ".....bbbb.......", "....b.bb.b......", "...b..bbBb......",
                  "......bBb.......", "......bb........", ""]
D["cave"] = ["", "", "......gggg......", "....gGGGGGGg....", "...gGGhhhhGGg...", "..gGGhsssshGGg..",
             "..gGhssssssGGg..", ".gGGhssssssGGGg.", ".gGhsssssssshGg.", "gGGhsssssssshGGg", "gggggggggggggggg", ""]
D["meat"] = ["", "", ".....rrrrr......", "...rrRRrrrr.....", "..rRRrrrrrrr....", "..rRrrxrrrrr....",
             "..rrrrxrrrrk....", "...rrrrrrrk.....", "....rrrkkk......", "......xx........", ".......xax......",
             "........aa......", ""]
D["fish"] = ["", "", "", "......bbbb......", "....bbBBBbb..b..", "...bBxsBBbbbbBb.", "..bBBBBBBbbbbb..",
             "...bbbbbbbnn.bn.", "....nnnnnn......", ""]
D["saddle"] = ["", "", "", "..w.........w...", "..wW.......Ww...", "..wWWwwwwwwWw...", "..wWWWWWWWWWw...",
               "...wwwwwwwwww...", ".....d...d......", ".....d...d......", "....GG...GG.....", ""]
D["person"] = ["", ".....aaaa.......", "....aAAAAa......", "....aAAAAa......", ".....aaaa.......",
               "...bbbbbbbb.....", "..bBBbbbbbbb....", "..bBbbbbbbbb....", "..bbbbbbbbbb....", "...nn....nn.....",
               "...nn....nn.....", ""]
D["dove"] = ["", "", "........xx......", ".......xxGx.U...", "..xx..xxxxxUU...", ".xLLxxxxxxx.....",
             "..xLLLxxxxx.....", "...xLLxxxx......", ".....xxxx.......", "......GG........", ""]


def _center(rows):
    """Satırları 16×16'ya dikeyde ortalar (boş satırlar kısa yazılmış olabilir)."""
    rows = [r for r in rows]
    while len(rows) < 16:
        rows.append("")
    return rows[:16]


def ie(name):
    return Image.open(os.path.join(SRC, name + ".png")).convert("RGBA")


def plus_minus(base, plus=True):
    im = base.copy()
    px = im.load()
    for x in range(10, 15):
        px[x, 12] = (255, 255, 255, 255)
    if plus:
        for y in range(10, 15):
            px[12, y] = (255, 255, 255, 255)
    return im


# oyun ikonu -> (Icons Essential adı) ya da çizim anahtarı
MAP = {
    "anvil": "#anvil", "apple": "#apple", "artifact": "Necklace", "relic": "Necklace", "urn": "Bottle",
    "back": "Restart", "back2": "Restart", "reload": "Restart", "reload2": "Restart", "rotate": "Restart",
    "sync": "Restart", "bag": "Basket", "bed": "Sleep", "bluetooth": "#bluetooth", "bolt": "#bolt",
    "book": "Book", "book2": "Book", "journal": "Book", "redbook": "Book", "build": "Wrench2",
    "cave": "#cave", "chart": "#chart", "chart2": "#chart", "stats": "#chart", "quality": "#chart",
    "piechart": "#piechart", "chat": "#chat", "chat2": "#chat", "talk": "#chat", "check": "#check",
    "chest": "ChestTreasure", "clock": "#clock", "close": "#close", "cloud": "Cloud", "coin": "Coin",
    "store": "Coin2", "compass": "#compass", "coords": "#coords", "fov": "Eye", "eye": "Eye", "target": "#target",
    "copy": "Document", "quest": "Document", "scroll": "Document", "scroll2": "Document", "cube": "#cube",
    "dash": "#dash", "dodge": "#dash", "ffwd": "#ffwd", "dog": "CatHead", "pet": "CatHead", "paw": "CatHead",
    "run": "#run", "rabbit": "CatHead", "door": "Exit", "exit": "Exit", "dove": "#dove", "drop": "#drop", "edit": "Pencil",
    "pencil": "Pencil", "eraser": "PaintBrush", "palette": "PaintBrush", "fire": "#fire", "flame": "#fire",
    "fish": "#fish", "fish2": "#fish", "fish_orange": "#fish", "flag": "#flag", "food": "Cutlery",
    "meat": "#meat", "stomach": "CookingPot", "gear": "Gear", "gear2": "Gear", "settings": "Gear",
    "gears": "Gear", "globe": "#globe", "globe2": "#globe", "world": "#globe", "web": "#globe",
    "globegear": "#globe", "grid4": "#grid4", "hammer": "Hammer", "hand": "Touch", "handshake": "Team",
    "heart": "#heart", "helmet": "#helmet", "herb": "Flower2", "leaf": "#leaf", "sprout": "FlowerPot",
    "seed": "Wheat", "seeds": "Wheat", "pine": "#pine", "mushrooms": "#mushrooms", "house": "Home",
    "infinity": "#infinity", "info": "Info", "info2": "Info", "key": "Key", "keyboard": "Keyboard",
    "layout": "Monitor", "list": "Option", "lock": "Locked", "map": "MagnifyingGlass", "search": "MagnifyingGlass",
    "medal": "Trophy", "trophy": "Trophy", "trophy2": "Trophy", "trophy_silver": "Trophy", "rating": "Trophy",
    "skull": "Skull", "sparkle": "#sparkle", "sparkle2": "#sparkle", "needle": "Scissors",
    "needle_sew": "Scissors", "pause": "#pause", "person": "#person", "pick": "#pickaxe", "pickaxe": "#pickaxe",
    "pin": "#pin", "play": "Play", "play2": "Play", "ride": "#saddle", "saddle": "#saddle",
    "save": "FloppyDisk", "save2": "FloppyDisk", "shield": "#shield", "sound": "SpeakerOn", "sun": "Sun",
    "sun2": "Sun", "sunrise": "Sun", "sword": "#sword", "sword2": "#sword", "swords": "#swords",
    "thermo": "#thermo", "trash": "Trashbin", "warn": "#warn", "wave": "#wave", "zoomin": "+MagnifyingGlass",
    "zoomout": "-MagnifyingGlass",
    # mod ikonları
    "mode_apocalypse": "#fire", "mode2_apocalypse": "#fire", "mode_brutal": "Skull", "mode2_brutal": "Skull",
    "mode_creative": "#sparkle", "mode2_creative": "#sparkle", "mode2_custom": "Wrench3",
    "mode_infinite": "#infinity", "mode2_infinite": "#infinity", "mode_peaceful": "#dove",
    "mode2_peaceful": "#dove", "mode_normal": "#heart", "mode2_normal": "#heart",      # 1.0.0.4
}


def icon16(key):
    if key.startswith("#"):
        return grid(_center(D[key[1:]]))
    if key[0] in "+-":
        return plus_minus(ie(key[1:]), key[0] == "+")
    return ie(key)


def build():
    names = sorted(f[6:-4] for f in os.listdir(SPR) if f.startswith("ui_ic_") and f.endswith(".png"))
    missing = [n for n in names if n not in MAP]
    n = 0
    for name in names:
        key = MAP.get(name)
        if key is None:
            continue
        im = icon16(key).resize((64, 64), Image.NEAREST)
        im.save(os.path.join(SPR, "ui_ic_%s.png" % name), optimize=True)
        n += 1
    return n, missing


if __name__ == "__main__":
    n, miss = build()
    print(n, "ikon", "eşlenmeyen:", miss)
