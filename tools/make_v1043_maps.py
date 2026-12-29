"""1.0.0.4.3 harita simgeleri ve gömülü hazine işareti (16×16, onaylı tarz)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_v1043_farm import SPR, YT, art, sheet  # noqa: E402

PAL = {"p": (238, 214, 162), "q": (214, 178, 120), "r": (176, 132, 82), "s": (122, 82, 54), "R": (208, 52, 48), "D": (142, 28, 38),
       "b": (96, 66, 46), "g": (98, 158, 78), "G": (62, 112, 62), "w": (92, 160, 210), "t": (150, 144, 160), "T": (108, 98, 120),
       "y": (250, 206, 88), "o": (214, 146, 48), "c": (232, 146, 92), "C": (176, 88, 54), "k": (66, 60, 82), "K": (44, 38, 56),
       "a": (120, 226, 226), "A": (66, 156, 176), "e": (112, 74, 46), "E": (82, 52, 36), "h": (252, 240, 206)}
ROWS = {
    "treasure_map": ("................", ".hh.......hh....", ".phhppphhpppqr..", ".pppppppppppqr..", ".pgGppppppppqr..", ".pGgpbppppRpDr..", ".ppppppbppDRRq..",
                     ".pwwppppbpRRDr..", ".pwwwppppbDpRr..", ".ppwwpppppppqr..", ".pppppppppppqr..", ".qqpppqqpppqrr..", ".rrqqqrrqqqrrs..", "..ssrrrssrrrs...", "................", "................"),
    "temple_map": ("................", ".hh.......hh....", ".phhppphhpppqr..", ".ppppphhppppqr..", ".pppphttTpppqr..", ".ppphttttTppqr..", ".pphttttttTpqr..",
                   ".pppTTTTTTppqr..", ".ppptTptTppTqr..", ".pppthptTppqqr..", ".pppthptTpppqr..", ".qphttttttTqrr..", ".rrqqqrrqqqrrs..", "..ssrrrssrrrs...", "................", "................"),
    "ore_map": ("................", ".tt.......tt....", ".kttkkkttkkkkK..", ".kkkkkkkkkkkkK..", ".kkaAkkkkkkkkK..", ".kaaAkkkckkkkK..", ".kkAkkkccCkkkK..",
                ".kkkkkkkCkyokK..", ".kkckkkkkkyokK..", ".kcCkkkaAkkkkK..", ".kkkkkkAAkkkkK..", ".kkkkkKKkkkkKK..", ".KKkkkKKkkkKKK..", "..KKKKKKKKKKK...", "................", "................"),
    "site_map43": ("................", ".hh.......hh....", ".phhppphhpppqr..", ".pppppRppppppr..", ".ppppRRRppppqr..", ".pppRRDRRpppqr..", ".ppRRDDDRRppqr..",
                   ".ppprhhhrpgpqr..", ".pppqhbhqggGqr..", ".pppqhbhqpGpqr..", ".pppppbppppppr..", ".qqpppbqpppqrr..", ".rrqqqbrqqqrrs..", "..ssrrrssrrrs...", "................", "................"),
    "treasure_x43": ("................", "................", "................", "....eeeeee......", "..eeEeeeEeee....", ".eRDeeeeeDReee..", ".eDRReeeRRDeEe..",
                     "eeeDRReRRDeeee..", "eEeeDRRRDeeeeee.", "eeeeeRRReeeEeee.", "eeeeRRDRReeeee..", ".eeRRDeDRReee...", ".eRRDeeeDRRee...", "..DDeeEeeDDe....", "...eeeeeeee.....", "................"),
}


def make():
    out = {}
    for k, rows in ROWS.items():
        im = art(rows, 16, PAL)
        out[k] = im
        im.save(os.path.join(SPR, "icon_%s.png" % k))
        if k == "treasure_x43":
            for d in (SPR, YT):
                im.save(os.path.join(d, k + ".png"))
    return out


if __name__ == "__main__":
    q = make()
    print(len(q))
    if len(sys.argv) > 1:
        sheet(q, sys.argv[1], 5, 8)
