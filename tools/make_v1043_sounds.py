"""1.0.0.4.3 sesleri (yalnız standart kütüphane, bu kodla sentezlenir). Çalıştır: python tools/make_v1043_sounds.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_sounds import write, noise_burst, mix  # noqa: E402
from make_pdf_sounds import tone, gap, seq  # noqa: E402
from make_v1040_sounds import scale  # noqa: E402


def main():
    # balçık bloğu: yaylanan iki tok ses
    write("bounce43", scale(seq(tone(0.09, 150, 330, decay=9), scale(tone(0.12, 260, 130, decay=12), 0.6)), 0.6))
    # havai fişek: ince ıslık, patlama, çıtırtı
    write("sfx_firework43", scale(seq(scale(tone(0.28, 700, 1700, decay=2), 0.25),
                                      mix(noise_burst(0.3, lp=0.4, decay=10, seed=91), scale(tone(0.25, 120, 50, decay=9), 0.7)),
                                      scale(noise_burst(0.35, lp=0.8, decay=6, seed=92), 0.3)), 0.7))
    # arı vızıltısı
    write("sfx_bees43", scale(mix(tone(0.5, 212, 228, decay=1.5), mix(scale(tone(0.5, 424, 440, decay=1.5), 0.5),
                                                                    scale(tone(0.5, 236, 220, decay=1.5), 0.6))), 0.3))
    # mekanizma: kol/düğme tıkırtısı, çan, fırlatma
    write("click", scale(mix(noise_burst(0.03, lp=0.7, decay=60, seed=93), tone(0.05, 900, 500, decay=50)), 0.5))
    write("bell", scale(mix(tone(1.1, 880, 878, decay=4), mix(scale(tone(1.0, 2210, 2205, decay=6), 0.4), scale(tone(0.9, 1330, 1328, decay=5), 0.35))), 0.45))
    write("jump", scale(seq(tone(0.06, 180, 260, decay=6), tone(0.2, 300, 760, decay=8)), 0.5))
    # balçık yaratıkları: ıslak şlop
    write("amb_slosh", scale(seq(mix(noise_burst(0.1, lp=0.25, decay=14, seed=97), tone(0.12, 190, 90, decay=10)), gap(0.04), tone(0.14, 110, 240, decay=9)), 0.6))
    # ördek: genizden üç kısa vak
    write("amb_duck", scale(seq(*[seq(tone(0.16, 430 - 25 * k, 330 - 20 * k, decay=6, harm=(.5, 1, .8, .6, .4), rough=0.25, seed=94 + k), gap(0.08)) for k in range(3)]), 0.8))


if __name__ == "__main__":
    main()
