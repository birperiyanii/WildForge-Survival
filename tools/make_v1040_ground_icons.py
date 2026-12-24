"""1.0.0.4 beş zemin eşyasının 16x16 simgesi (onaylı eşya simgesi tarzı: koyu dış çizgi, 4-5 ton, sol üst ışık).
Çalıştır: python tools/make_v1040_ground_icons.py"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from make_v1037_items import outline  # noqa: E402

ART = {
    "snow": ({"w": (255, 255, 255), "a": (222, 238, 250), "b": (182, 212, 238), "c": (138, 176, 216), "d": (104, 140, 188)},
             ["", "", "", "......www", ".....wwwaa", "....wwwaaab.www", "....wwaaabbwwaa", "..wwwaaabbwwaabb",
              ".wwwwaaabbbwaabbc", ".wwaaaawwaabbabbc", ".waaaabwaaabbbbcc", ".aaabbbaabbbbccc", "..bbbbcbbbccccd",
              "...ccccccccddd"]),
    "powder_snow": ({"w": (255, 255, 255), "a": (232, 240, 252), "b": (204, 218, 244), "c": (164, 180, 222), "d": (122, 136, 188)},
                    ["", "..w......w", "......w......w", "...w......w", ".......w....w", "....w.www..w", ".....waaaw", "...wwaaabaa.w",
                     "..waaabaaabaa", ".waabaaabaabaab", ".aabaabaaabaabc", ".abaabaababaabc", "..cbacbacbacbc", "...ddcddcddcd"]),
    "salt": ({"w": (255, 252, 250), "a": (240, 226, 228), "b": (216, 194, 202), "c": (182, 154, 170), "d": (146, 118, 140)},
             ["", "", "......www", ".....wwwac", ".....waaacc", ".....aabcc", "..www.abcwwww", ".wwwac..wwwwac",
              ".waaaccwwaaaacc", ".waabcwwwaaabcc", ".aabcwwacabbbcd", "..bcwaaacbbccd", "...cabbcddccd", "....ccd..dd"]),
    "rust_dirt": ({"w": (236, 160, 92), "a": (206, 118, 56), "b": (170, 84, 40), "c": (126, 56, 32), "d": (86, 38, 28),
                   "g": (150, 146, 156), "G": (204, 202, 210)},
                  ["", "", "", "", "......www", "....wwaaaGG", "...waaabagGg", "..waabaaabgb.w", ".waaaabcaabbaab",
                   ".wabaaaabaaGgabb", ".aabbcaabbagbbbc", ".babbbbcbbbbbbcc", "..cbbccbbbcbccd", "....cddcccddd"]),
    "shadow_dirt": ({"w": (166, 134, 214), "a": (112, 84, 164), "b": (76, 54, 122), "c": (50, 36, 86), "d": (34, 24, 58),
                     "v": (206, 178, 250)},
                    ["", "....v", "...v......v", "...w.....v", "....w.ww..w", "....waaa.w", "...waabaaa", "..waabbbaba.w",
                     ".waabbcbbabaab", ".wabbbbbcbbbabb", ".abbcbbbbbbcbbc", ".bbbbbcbbcbbccc", "..cccbccccccd", "....dddcddd"]),
    "stardust": ({"w": (255, 252, 210), "y": (255, 222, 110), "a": (146, 170, 240), "b": (96, 112, 208), "c": (66, 72, 164),
                  "d": (46, 46, 116)},
                 ["", ".......y", "......ywy", ".......y...y", "...w..aa..ywy", "......abb..y", "....aabbbaa",
                  "..y.abywybbab", ".aaabbbybbcbba.w", ".abybbbbbcbybbc", ".bbbbcwbbbbbbcc", ".bcbbbbbybcbccd", "..cccbwccbccdd",
                  "....ddccdddd"]),
}


def icon(name):
    pal, rows = ART[name]
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, r in enumerate(rows):
        for x, c in enumerate(r[:15]):
            if c in pal and y < 15:
                im.putpixel((x, y), pal[c] + (255,))
    return outline(im)


if __name__ == "__main__":
    for n in ART:
        icon(n).save(os.path.join(ROOT, "assets", "sprites", "icon_%s.png" % n))
