"""1.0.0.4.3 boya çizimleri: 16 boya kabı simgesi ve Boya Kazanı (dünyada + simge).
Çalıştır: python tools/make_v1043_dyes.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from make_v1043_farm import art, save  # noqa: E402
from game.v1043.dye_data import DYES, VAT  # noqa: E402


def ramp(c):
    """boya rengi -> parlak, açık, asıl, koyu"""
    mix = lambda a, b, t: tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)
    return {"1": mix(c, (255, 255, 255), 0.62), "2": mix(c, (255, 255, 255), 0.26), "3": tuple(c) + (255,), "4": mix(c, (18, 10, 40), 0.36)}


# geniş ağızlı toprak çömlek: ağzında boya, önünden akan damla
POT = ("...33333333...|.332211222333.|32211222333344|"
       "E43322333344EE|zE4433333444EU|zeEE34EE4EEEUU|zeee34ee4eeEUU|ezee34ee4eeEU.|"
       "ezeE3EeeeeeEU.|.ezeeeeeeeEU..|.eeeeeeeeEEU..|..EEEEEEEUU...|...UUUUUUU....")
KAZAN = ("......................|....222222222222......|..2211122222333322....|.3221122233333333344..|.t43332222333334444T..|"
         "tTt44433333344444TTTd.|tTTTtt4444444TTTTTTdd.|dtTTTTTTTTTTTTTTTTddd.|.tTTTTTTT34TTTTTTddd..|TtTTiTTTT34TTTTTTdddT.|"
         "TdtTiTTTT34TTTTTTddTT.|.dtTTTTTTT4TTTTTTddd..|..tTTTTTTTTTTTTTTddd..|..dtTTTTTTTTTTTTdddd..|...ddTTTTTTTTTTdddd...|"
         ".vvv.dddddddddddd.vvv.|vWvvd.yo.yYo.oy..vWvvd|vvvddByooyooyoyBBvvvdd|dvddBbBnrBbBnrBbBdvdd.|.ddnnnnnnnnnnnnnnndd..")
KAZAN_IC = ("..22222222....|.2211223332...|3221223333344.|t43333333444T.|tTt4444444TTd.|dtTTT34TTTTdd.|TtiTT23TTTTddT|"
            ".tiTT24TTTddd.|.dtTTT4TTTddd.|..dtTTTTTddd..|vv.dddddddd.vv|vvdyo.yo.oyvvd|dBbByoobByoBdd|.nnnnnnnnnnnn.")


def make():
    for k, v in DYES.items():
        save(art(POT, pal=ramp(v[1])), "icon_dye_" + k)
    p = ramp(DYES["purple"][1])
    im = art(KAZAN, (24, 24), pal=p)
    save(im.crop(im.getbbox()), VAT, True)
    save(art(KAZAN_IC, pal=p), "icon_" + VAT)


if __name__ == "__main__":
    make()
