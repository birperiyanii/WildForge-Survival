"""1.0.0.4.3 dört mana iksiri (16×16): küçük, orta ve büyük şişe, fıçı. Boyları gerçekten farklı: raftaki gibi alta oturur."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_v1043_farm import SPR, art, edge, h  # noqa: E402
from PIL import Image  # noqa: E402

PAL = {"1": h("2abbd0"), "2": h("1487b5"), "3": h("73dff2"), "4": h("dceef2"), "5": h("8dcbf2"), "6": h("845750"), "7": h("d49577"),
       "8": h("ffffff"), "9": h("0f6a94"), "0": h("aedff2")}
ART = {
    "small_mana_potion": "..67..|..66..|..04..|.0134.|011134|511114|521114|.5005.",
    "mana_potion": "...67...|...66...|...04...|..0114..|.011134.|01111334|51111184|52111114|52211114|.522114.|..5005..",
    "greater_mana_potion": "....67....|...6677...|...6666...|....04....|..001144..|.01111334.|0111113384|5111111384|5211111114|5211111114|"
                           "5221111114|5922111114|.59221144.|..555005..",
    "mana_barrel": "...CCCCCC...|..C311118B..|.C31111112B.|.bCBBBBBBBn.|tttttttttttT|bCbbBbbBbbBn|bCbbB3bBbbBn|bCbb311BbbBn|"
                   "bCb31111BbBn|bCb11112BbBn|bCbB112BbbBn|tttttttttttT|.CbbBbbBbbn.",
}


def main():
    for k, rows in ART.items():
        im = art(rows, pal=PAL, outline=False)
        b = im.getbbox()
        o = Image.new("RGBA", (16, 16))
        c = im.crop(b)
        o.paste(c, ((16 - c.width) // 2, 15 - c.height))       # hepsi aynı tabana oturur
        edge(o).save(os.path.join(SPR, "icon_%s.png" % k))


if __name__ == "__main__":
    main()
