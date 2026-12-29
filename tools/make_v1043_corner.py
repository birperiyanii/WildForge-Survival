"""1.0.0.4.3 Köşe Duvar simgesi (16×16)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_v1043_farm import SPR, art  # noqa: E402

PAL = {"l": (240, 192, 128), "c": (224, 160, 92), "d": (150, 92, 52), "f": (196, 128, 70), "m": (134, 82, 46), "s": (92, 54, 36), "h": (252, 214, 156)}
ROWS = ("..............", "hllllllllllll.", "lmcccccccccccc", "lcmccccccccccc", "lccmcccccccccc", "lcccdddddddddd", "lcccdssssssssss"[:14],
        "lcccdffmffffmf", "lcccdffmffffmf", "lcccdmmmmmmmmm", "lcccdfffmffmff", "lcccdsssssssss", "kdddd.........".replace("k", "s"), "fmfmf.........", "fmfmf.........", "sssss.........")
LOW = ("................", "................", "................", "................", "................", "................",
       ".ll....l........", "lccl..lcl....ll.", "ccccllcccl.llccl", "dddccccccdlccddc", "ssdddddccdddddds", "fffmffsddsffmfff", "fffmfffmfffsmfff",
       "mmmmmmmmmmmmmmmm", "fmfffmffffmffffm", "ssssssssssssssss")
if __name__ == "__main__":
    art([r[:14] for r in LOW[1:15]], 16, PAL).save(os.path.join(SPR, "icon_wood_low.png"))
    im = art([r for r in ROWS[1:15]], 16, PAL)
    im.save(os.path.join(SPR, "icon_wood_corner.png"))
    if len(sys.argv) > 1:
        im.resize((256, 256), 0).save(sys.argv[1])
