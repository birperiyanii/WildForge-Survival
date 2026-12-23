"""1.0.0.3.9 kazı sesleri: toprak, kum, kil ve taş (zemin malzemesine göre ayrı). Yalnızca standart kütüphane;
sesler bu dosyadaki kodla sentezlenir. Çalıştır: python tools/make_v1039_sounds.py -> assets/sounds/dig_*.wav"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_sounds import write, noise_burst, mix  # noqa: E402
from make_pdf_sounds import tone, gap, seq  # noqa: E402


def scale(x, a):
    return [v * a for v in x]


def main():
    # toprak: boğuk, yumuşak kürek darbesi + dökülen toprak hışırtısı
    write("dig_soil", seq(mix(noise_burst(0.09, lp=0.18, decay=18, seed=31), scale(tone(0.1, 110, 80, decay=14), 0.5)),
                          scale(noise_burst(0.16, lp=0.3, decay=9, seed=32), 0.45)))
    # kum: kısa, kuru ve parlak hışırtı
    write("dig_sand", seq(scale(noise_burst(0.07, lp=0.55, decay=22, seed=41), 0.8),
                          scale(noise_burst(0.2, lp=0.65, decay=11, seed=42), 0.4)))
    # kil: yapışkan, alçak "şlap"
    write("dig_clay", mix(scale(tone(0.14, 150, 70, decay=11), 0.65), noise_burst(0.12, lp=0.12, decay=14, seed=51)))
    # taş: sert metal-taş vuruşu ve çınlama
    write("dig_stone", seq(mix(noise_burst(0.05, lp=0.85, decay=40, seed=61), scale(tone(0.12, 880, 760, decay=20), 0.5),
                               scale(tone(0.15, 1320, 1240, decay=26), 0.25)), gap(0.02),
                           scale(noise_burst(0.1, lp=0.5, decay=16, seed=62), 0.35)))


if __name__ == "__main__":
    main()
