"""1.0.0.3.8: maden/mağara girişinin üstüne çizilen ahşap kapı çerçevesi (ikon tarzında, koyu dış hat)."""
import sys
from PIL import Image
OUT = (38, 26, 38, 255)
PAL = {'d': (84, 52, 34), 'w': (120, 78, 48), 'W': (160, 108, 64), 'y': (252, 206, 80), 'Y': (255, 244, 180),
       'o': (214, 150, 48), 'k': (70, 60, 80), 'g': (96, 96, 110)}
ROWS = [
    "..............................",
    "..dddddddddddddddddddddddddd..",
    "..wWWWWWWWWWWWWWWWWWWWWWWWWw..",
    "..wwwwwwwwwwwwwwwwwwwwwwwwww..",
    "...dWd.......kk.......dWd.....",
    "...wWw.......kk.......wWw.....",
    "...wWw......oyyo......wWw.....",
    "...wWw......yYYy......wWw.....",
    "...wWw......yYYy......wWw.....",
    "...wWw......oyyo......wWw.....",
    "...wWw................wWw.....",
    "...wWw................wWw.....",
    "...wWw................wWw.....",
    "...wWw................wWw.....",
    "...wWw................wWw.....",
    "...wWw................wWw.....",
    "...dWd................dWd.....",
    "...ddd................ddd.....",
]
H = 34
def make():
    im = Image.new("RGBA", (30, H), (0, 0, 0, 0)); px = im.load()
    for y, r in enumerate(ROWS):
        for x, ch in enumerate(r.ljust(30, '.')):
            if ch != '.':
                px[x, y] = PAL[ch] + (255,)
    o = im.copy(); op = o.load()
    for y in range(H):
        for x in range(30):
            if px[x, y][3] == 0 and any(0 <= x + dx < 30 and 0 <= y + dy < H and px[x + dx, y + dy][3]
                                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                op[x, y] = OUT
    return o
make().save(sys.argv[1])
