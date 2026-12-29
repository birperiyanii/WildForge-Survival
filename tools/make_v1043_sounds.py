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


if __name__ == "__main__":
    main()
