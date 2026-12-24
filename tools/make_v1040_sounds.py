"""1.0.0.4 sesleri (yalnız standart kütüphane, bu kodla sentezlenir): basamak çıkma / inme.
Çalıştır: python tools/make_v1040_sounds.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_sounds import write, noise_burst, mix  # noqa: E402
from make_pdf_sounds import tone, gap, seq  # noqa: E402


def scale(x, a):
    return [v * a for v in x]


def main():
    # çıkış: iki kısa, yükselen ayak sesi
    write("step_up", scale(seq(mix(noise_burst(0.05, lp=0.2, decay=30, seed=71), scale(tone(0.05, 110, 130, decay=24), 0.4)),
                               gap(0.05), mix(noise_burst(0.06, lp=0.26, decay=26, seed=72),
                                              scale(tone(0.06, 140, 170, decay=22), 0.45))), 0.55))
    # iniş: tek tok basış ve dökülen küçük taşlar
    write("step_down", scale(seq(mix(noise_burst(0.09, lp=0.16, decay=20, seed=73), scale(tone(0.1, 120, 70, decay=16), 0.6)),
                                 scale(noise_burst(0.12, lp=0.4, decay=14, seed=74), 0.3)), 0.6))

    # göktaşı: derin patlama ve uzayan gümbürtü
    write("meteor40", scale(seq(mix(noise_burst(0.35, lp=0.5, decay=9, seed=81), scale(tone(0.35, 90, 34, decay=7), 0.9)),
                                scale(mix(noise_burst(0.9, lp=0.07, decay=3.2, seed=82), scale(tone(0.9, 44, 30, decay=3), 0.7)), 0.8)),
                            0.95))
    # ışınlanma: yükselen iki tınılı parıltı
    write("teleport40", scale(seq(mix(scale(tone(0.22, 300, 900, decay=3), 0.6), scale(tone(0.22, 452, 1350, decay=4), 0.35)),
                                  mix(scale(tone(0.35, 1200, 1180, decay=9), 0.6), scale(tone(0.35, 1800, 1790, decay=11), 0.3))),
                              0.5))


if __name__ == "__main__":
    main()
