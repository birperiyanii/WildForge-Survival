"""v1.0.0.3.6 sesleri: köy meslek iş sesleri, sıvı sesleri (yüzme, su içinde yürüme, lav ve zehir fokurtusu,
nehir), Böcek Ağı ve Magma Tazısı. Yalnızca standart kütüphane; bütün sesler bu dosyadaki kodla sentezlenir.
Çalıştır: python tools/make_v1036_sounds.py  ->  assets/sounds/sfx_*.wav, amb_magma_hound.wav"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_sounds import RATE, env, write, noise_burst, sweep, mix  # noqa: E402
from make_pdf_sounds import tone, gap, seq  # noqa: E402


def lowpass(x, k):
    out, p = [], 0.0
    for v in x:
        p += k * (v - p)
        out.append(p)
    return out


def scale(x, a):
    return [v * a for v in x]


def saw_stroke(seed):
    """Testere: tırtıklı gürültü, ileri-geri iki çekiş."""
    rng = random.Random(seed)
    n = int(0.22 * RATE)
    out = []
    for i in range(n):
        t = i / RATE
        rasp = (rng.uniform(-1, 1)) * (0.6 + 0.4 * math.sin(2 * math.pi * 95 * t))
        out.append(rasp * env(i, n, 0.02, 2.5))
    return lowpass(out, 0.45)


def bubbles(dur, f_lo, f_hi, n_b, seed, thick=1.0):
    rng = random.Random(seed)
    total = [0.0] * int(dur * RATE)
    for _ in range(n_b):
        st = rng.randint(0, len(total) - int(0.12 * RATE))
        f = rng.uniform(f_lo, f_hi)
        b = sweep(rng.uniform(0.05, 0.11), f, f * 1.7, decay=6)
        for i, v in enumerate(b):
            if st + i < len(total):
                total[st + i] += v * thick
    return total


def main():
    # ---- köy meslekleri
    write("sfx_work_saw", seq(saw_stroke(1), gap(0.05), saw_stroke(2)))
    write("sfx_work_net", mix(noise_burst(0.35, lp=0.25, decay=5, seed=3), scale(sweep(0.25, 600, 220, decay=6), 0.3)))
    write("sfx_work_mortar", seq(*(mix(noise_burst(0.06, lp=0.6, decay=30, seed=5 + k),
                                       scale(tone(0.08, 180, 140, decay=12), 0.6)) + gap(0.12) for k in range(3))))
    loom = []
    for k in range(2):
        loom += mix(noise_burst(0.05, lp=0.7, decay=40, seed=9 + k), scale(tone(0.06, 320, 300, decay=20), 0.5))
        loom += gap(0.09)
        loom += scale(noise_burst(0.18, lp=0.15, decay=6, seed=19 + k), 0.6)
    write("sfx_work_loom", loom)
    write("sfx_work_bow", mix(tone(0.32, 140, 110, decay=5, harm=(1.0, 0.5, 0.25)), scale(noise_burst(0.05, 0.8, 40, 7), 0.5)))
    write("sfx_work_armor", seq(mix(noise_burst(0.08, 0.9, 25, 11), scale(tone(0.12, 1800, 1750, decay=14), 0.5)),
                                gap(0.07), mix(noise_burst(0.06, 0.9, 30, 12), scale(tone(0.1, 2200, 2150, decay=16), 0.4))))
    # ---- sıvılar
    write("sfx_swim", seq(lowpass(noise_burst(0.28, lp=0.35, decay=4, seed=21), 0.5), gap(0.06),
                          scale(lowpass(noise_burst(0.2, lp=0.3, decay=5, seed=22), 0.5), 0.7)))
    write("sfx_wade", mix(lowpass(noise_burst(0.22, lp=0.25, decay=6, seed=23), 0.4), scale(bubbles(0.22, 300, 600, 3, 24), 0.25)))
    write("sfx_lava_bubble", mix(scale(bubbles(0.9, 70, 160, 6, 31, 1.4), 0.9),
                                 scale(lowpass(noise_burst(0.9, lp=0.08, decay=1.5, seed=32), 0.2), 0.7)))
    write("sfx_poison_bubble", mix(bubbles(0.8, 180, 420, 9, 41), scale(lowpass(noise_burst(0.8, lp=0.1, decay=2, seed=42), 0.3), 0.4)))
    write("sfx_river", lowpass(noise_burst(1.6, lp=0.2, decay=0.4, seed=51), 0.35))
    write("sfx_net_catch", seq(scale(noise_burst(0.12, 0.3, 10, 61), 0.8), gap(0.03), tone(0.18, 880, 1320, decay=6)))
    # ---- Magma Tazısı: derin hırıltı + cızırtı
    growl = tone(0.75, 85, 70, decay=2.5, vib=0.08, vib_hz=28, harm=(1.0, 0.6, 0.35), rough=0.35, seed=71)
    write("amb_magma_hound", mix(growl, scale(lowpass(noise_burst(0.75, lp=0.5, decay=3, seed=72), 0.6), 0.35)))
    print("v1.0.0.3.6 sesleri yazıldı")


if __name__ == "__main__":
    main()
