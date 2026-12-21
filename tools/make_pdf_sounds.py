"""v0.4.0–v0.6.0 PDF ses paketi: türe özgü hayvan sesleri, böcek sesleri, mevsim ortam sesleri,
yemek pişirme, tekne/sal ve Kıyamet modu sesleri. Yalnızca standart kütüphane; bütün sesler bu dosyadaki
kodla sentezlenir (lisans sorunu yoktur).
Çalıştırma: python tools/make_pdf_sounds.py   ->  assets/sounds/amb_*.wav, sfx_*.wav

Adlandırma: amb_*  = ortam/canlı sesleri (ses ayarlarında "Ortam" kanalına bağlanmalı)
            sfx_*  = eylem sesleri (ses ayarlarında "Efekt" kanalına bağlanmalı)"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_sounds import RATE, env, write, noise_burst, sweep, mix  # noqa: E402


def tone(dur, f0, f1=None, decay=3.0, vib=0.0, vib_hz=6.0, harm=(1.0,), attack=0.02, seed=0, rough=0.0):
    """Perde kayan, titreşimli, harmonikli ton (hayvan sesleri için temel yapı taşı)."""
    f1 = f0 if f1 is None else f1
    rng = random.Random(seed)
    n = int(dur * RATE)
    out, ph = [], 0.0
    for i in range(n):
        t = i / n
        f = f0 + (f1 - f0) * t
        f *= 1.0 + vib * math.sin(2 * math.pi * vib_hz * i / RATE)
        ph += 2 * math.pi * f / RATE
        s = sum(a * math.sin(ph * (k + 1)) for k, a in enumerate(harm))
        if rough:
            s += rough * rng.uniform(-1, 1)
        out.append(s * env(i, n, attack, decay))
    return out


def arch(dur, f0, fpk, f1, **kw):
    """Önce yükselip sonra alçalan perde (uluma, kişneme)."""
    kw2 = dict(kw)
    kw2["decay"] = 0.3
    a = tone(dur * 0.45, f0, fpk, **kw2)
    kw3 = dict(kw)
    kw3["attack"] = 0.001
    b = tone(dur * 0.55, fpk, f1, **kw3)
    return a + b


def gap(sec):
    return [0.0] * int(sec * RATE)


def seq(*parts):
    out = []
    for p in parts:
        out.extend(p)
    return out


def pulses(dur, freq, rate_hz, duty=0.5, decay=2.0, harm=(1.0,), seed=0, rough=0.0):
    """Darbe dizisi: cırcır böceği, kurbağa vıraklaması, tavuk gıdaklaması."""
    rng = random.Random(seed)
    n = int(dur * RATE)
    out, ph = [], 0.0
    for i in range(n):
        ph += 2 * math.pi * freq / RATE
        cyc = (i * rate_hz / RATE) % 1.0
        gate = 1.0 if cyc < duty else 0.0
        g2 = math.sin(math.pi * cyc / duty) if cyc < duty else 0.0
        s = sum(a * math.sin(ph * (k + 1)) for k, a in enumerate(harm)) + rough * rng.uniform(-1, 1)
        out.append(s * gate * g2 * env(i, n, 0.01, decay))
    return out


def buzz(dur, freq, am_hz=0.0, am=0.0, decay=1.5, harm=(1.0, 0.6, 0.4, 0.25), seed=0):
    n = int(dur * RATE)
    out, ph = [], 0.0
    rng = random.Random(seed)
    drift = 0.0
    for i in range(n):
        drift += (rng.uniform(-1, 1) - drift) * 0.001
        ph += 2 * math.pi * freq * (1 + 0.03 * drift) / RATE
        s = sum(a * math.sin(ph * (k + 1)) for k, a in enumerate(harm))
        m = 1.0 - am + am * (0.5 + 0.5 * math.sin(2 * math.pi * am_hz * i / RATE))
        out.append(s * m * env(i, n, 0.08, decay))
    return out


def hiss(dur, hp=0.85, decay=2.0, seed=1):
    """Yüksek geçiren gürültü: yılan tıslaması, buhar, rüzgâr."""
    rng = random.Random(seed)
    n = int(dur * RATE)
    out, prev = [], 0.0
    for i in range(n):
        x = rng.uniform(-1, 1)
        y = x - prev * hp
        prev = x
        out.append(y * env(i, n, 0.05, decay))
    return out


def lowpass(samples, a=0.2):
    out, prev = [], 0.0
    for s in samples:
        prev += a * (s - prev)
        out.append(prev)
    return out


def scale(samples, k):
    return [s * k for s in samples]


# ----------------------------------------------------------------------------------- v0.4.0 hayvanlar
def animals():
    write("amb_deer", seq(tone(0.22, 900, 600, decay=4, harm=(1, .5, .2), rough=0.15, seed=1), gap(0.12),
                          tone(0.18, 850, 560, decay=5, harm=(1, .5, .2), rough=0.15, seed=2)))
    write("amb_wolf", arch(2.2, 380, 620, 420, decay=1.2, vib=0.012, vib_hz=5, harm=(1, .35, .1), attack=0.25))
    write("amb_fox", seq(tone(0.12, 1400, 900, decay=6, harm=(1, .4), rough=0.2), gap(0.08),
                         tone(0.12, 1350, 850, decay=6, harm=(1, .4), rough=0.2, seed=3)))
    write("amb_boar", seq(*[seq(mix(lowpass(noise_burst(0.16, 0.3, 6, 10 + k), 0.4), tone(0.16, 95, 80, decay=6,
                                                                                         harm=(1, .7, .5))),
                                gap(0.07)) for k in range(3)]))
    write("amb_bear", mix(tone(1.0, 110, 85, decay=2.2, harm=(1, .8, .6, .4), rough=0.35, seed=4, attack=0.1),
                          lowpass(noise_burst(1.0, 0.2, 2.5, 5), 0.3)))
    write("amb_goat", tone(0.6, 520, 470, decay=2.5, vib=0.06, vib_hz=13, harm=(1, .6, .3, .2), attack=0.03))
    write("amb_sheep", tone(0.7, 330, 300, decay=2.0, vib=0.07, vib_hz=11, harm=(1, .7, .4, .2), attack=0.04))
    write("amb_cow", tone(1.3, 150, 120, decay=1.4, harm=(1, .8, .6, .3), vib=0.01, vib_hz=4, attack=0.2))
    write("amb_horse", arch(1.0, 700, 950, 380, decay=2.2, vib=0.08, vib_hz=16, harm=(1, .5, .25), attack=0.04))
    write("amb_chicken", seq(*[seq(tone(0.07, 700 + 60 * k, 600, decay=8, harm=(1, .6, .3), rough=0.2, seed=k),
                                   gap(0.06)) for k in range(4)], tone(0.25, 900, 700, decay=3, harm=(1, .5))))
    write("amb_camel", mix(tone(0.8, 120, 95, decay=2.5, harm=(1, .9, .7, .5), rough=0.4, seed=6),
                           lowpass(noise_burst(0.8, 0.25, 3, 7), 0.3)))
    write("amb_frog", pulses(0.55, 210, 18, duty=0.45, decay=1.5, harm=(1, .7, .5, .3)))
    write("amb_toad", pulses(0.7, 140, 12, duty=0.5, decay=1.3, harm=(1, .8, .6), rough=0.1))
    write("amb_owl", seq(tone(0.35, 400, 370, decay=3, harm=(1, .2), attack=0.05), gap(0.18),
                         tone(0.55, 390, 350, decay=2.2, harm=(1, .2), attack=0.05)))
    write("amb_crow", seq(*[seq(mix(tone(0.2, 780, 560, decay=4, harm=(1, .6, .5), rough=0.45, seed=20 + k)),
                                gap(0.14)) for k in range(3)]))
    write("amb_eagle", tone(0.9, 2400, 1600, decay=2.5, vib=0.03, vib_hz=22, harm=(1, .3), attack=0.03))
    write("amb_parrot", seq(tone(0.18, 1800, 1100, decay=5, harm=(1, .6, .4), rough=0.3, seed=8), gap(0.09),
                            tone(0.22, 1500, 2100, decay=4, harm=(1, .6, .4), rough=0.3, seed=9)))
    write("amb_monkey", seq(*[tone(0.16, 450 + 120 * k, 900 + 120 * k, decay=3, harm=(1, .5)) + gap(0.05)
                              for k in range(4)]))
    write("amb_jaguar", mix(tone(0.9, 160, 110, decay=2.4, harm=(1, .8, .6, .5), rough=0.5, seed=11, attack=0.05),
                            lowpass(noise_burst(0.9, 0.35, 2.5, 12), 0.35)))
    write("amb_snake", hiss(0.9, 0.95, 1.6, 13))
    write("amb_croc", mix(tone(1.1, 70, 60, decay=1.8, harm=(1, .9, .7), rough=0.3, seed=14), hiss(1.1, 0.5, 2, 15)))
    write("amb_heron", tone(0.35, 520, 380, decay=4, harm=(1, .8, .6), rough=0.5, seed=16))
    write("amb_squeak", seq(tone(0.06, 2600, 3200, decay=6), gap(0.05), tone(0.05, 2800, 3300, decay=7)))
    write("amb_bat", seq(*[tone(0.03, 5200, 4300, decay=8) + gap(0.04) for _ in range(5)]))
    write("amb_lava_hiss", mix(hiss(0.8, 0.7, 2, 17), tone(0.8, 60, 50, decay=2, harm=(1, .6), rough=0.2)))
    write("amb_clockwork", seq(*[noise_burst(0.02, 0.95, 20, 30 + k) + gap(0.07) for k in range(7)]))
    write("amb_vulture", mix(hiss(0.5, 0.6, 3, 18), tone(0.5, 300, 240, decay=3, rough=0.4, seed=19)))


# ----------------------------------------------------------------------------------- v0.4.0 böcekler
def insects():
    write("amb_cricket", seq(*[seq(pulses(0.22, 4400, 42, duty=0.4, decay=0.5, harm=(1, .2)), gap(0.28))
                               for _ in range(4)]))
    write("amb_cicada", buzz(2.4, 5200, am_hz=9, am=0.6, decay=0.8, harm=(1, .4, .2)))
    write("amb_bee", buzz(1.4, 210, am_hz=3, am=0.3, decay=1.2, seed=3))
    write("amb_mosquito", buzz(1.2, 620, am_hz=2, am=0.5, decay=1.0, harm=(1, .5, .3), seed=4))
    write("amb_glowbug", seq(*[tone(0.12, 2600 + 300 * k, 2900 + 300 * k, decay=5, harm=(1,)) + gap(0.1)
                               for k in range(3)]))
    write("amb_beetle", seq(*[noise_burst(0.015, 0.9, 25, 40 + k) + gap(0.05) for k in range(10)]))


# ----------------------------------------------------------------------------------- v0.5.0
def v050():
    # yemek pişirme: cızırdama + kaynama
    sizzle = hiss(1.4, 0.92, 0.9, 50)
    write("sfx_cook_sizzle", [s * (0.6 + 0.4 * math.sin(i / 900.0)) for i, s in enumerate(sizzle)])
    rng = random.Random(51)
    bub = gap(1.2)
    for _ in range(14):
        st = rng.randrange(0, len(bub) - 2000)
        b = tone(0.06, rng.uniform(300, 600), rng.uniform(700, 1100), decay=6)
        for i, s in enumerate(b):
            bub[st + i] += s
    write("sfx_cook_boil", bub)
    write("sfx_cook_done", seq(tone(0.12, 880, 880, decay=5), tone(0.2, 1175, 1175, decay=4)))
    # tekne ve sal
    write("sfx_boat_paddle", seq(lowpass(noise_burst(0.35, 0.3, 4, 52), 0.25), gap(0.25),
                                 lowpass(noise_burst(0.35, 0.3, 4, 53), 0.25)))
    write("sfx_boat_launch", mix(lowpass(noise_burst(0.8, 0.35, 3, 54), 0.3), tone(0.8, 90, 60, decay=3)))
    write("sfx_boat_creak", tone(0.6, 180, 140, decay=2.5, vib=0.08, vib_hz=7, harm=(1, .7, .5, .4), rough=0.25,
                                 seed=55))
    write("sfx_boat_dock", mix(noise_burst(0.2, 0.5, 9, 56), tone(0.25, 140, 90, decay=6, harm=(1, .6))))
    # mevsim ortam sesleri
    write("amb_spring", seq(tone(0.15, 2200, 2600, decay=5), gap(0.1), tone(0.15, 2500, 2100, decay=5), gap(0.3),
                            tone(0.25, 2000, 2800, decay=4)))
    wind = lowpass(noise_burst(3.0, 0.08, 0.8, 57), 0.5)
    write("amb_wind_cold", [s * (0.5 + 0.5 * math.sin(i / 6000.0)) for i, s in enumerate(wind)])
    leaves = gap(2.0)
    rng = random.Random(58)
    for _ in range(24):
        st = rng.randrange(0, len(leaves) - 1500)
        for i, s in enumerate(noise_burst(0.05, 0.8, 9, rng.randrange(9999))):
            leaves[st + i] += s * 0.6
    write("amb_autumn_leaves", leaves)
    write("amb_summer_heat", buzz(2.0, 5600, am_hz=6, am=0.7, decay=0.6, harm=(1, .3)))
    write("sfx_ice_crack", seq(noise_burst(0.05, 0.95, 18, 59), gap(0.04), noise_burst(0.12, 0.9, 10, 60),
                               tone(0.3, 1900, 600, decay=6)))
    write("sfx_ice_step", noise_burst(0.08, 0.9, 14, 61))
    write("sfx_event_start", seq(tone(0.15, 523, 523, decay=4), tone(0.15, 659, 659, decay=4),
                                 tone(0.3, 784, 784, decay=3)))


# ----------------------------------------------------------------------------------- v0.6.0 Kıyamet
def v060():
    drone = mix(tone(4.0, 55, 52, decay=0.5, harm=(1, .7, .5, .3), attack=0.8),
                scale(lowpass(noise_burst(4.0, 0.05, 0.5, 70), 0.2), 0.6))
    write("amb_apoc_drone", drone)
    write("amb_apoc_wind", [s * (0.4 + 0.6 * abs(math.sin(i / 9000.0)))
                            for i, s in enumerate(lowpass(noise_burst(3.0, 0.12, 0.6, 71), 0.35))])
    write("amb_apoc_siren", arch(3.0, 300, 640, 300, decay=0.8, harm=(1, .3, .15), attack=0.4))
    write("amb_apoc_creak", seq(tone(0.7, 160, 110, decay=2, vib=0.1, vib_hz=5, harm=(1, .8, .6), rough=0.3, seed=72),
                                gap(0.4), noise_burst(0.15, 0.5, 8, 73)))
    write("amb_apoc_horde", mix(*[tone(1.6, 120 + 23 * k, 90 + 17 * k, decay=1.4, harm=(1, .7, .4), rough=0.4,
                                       seed=74 + k, attack=0.2) for k in range(4)]))
    write("sfx_apoc_danger", seq(tone(0.25, 220, 220, decay=3, harm=(1, .5, .3)), gap(0.08),
                                 tone(0.35, 185, 185, decay=2.5, harm=(1, .5, .3))))


def main():
    animals()
    insects()
    v050()
    v060()


if __name__ == "__main__":
    main()
