"""Oyunun özgün ses efektlerini sentezler (yalnızca standart kütüphane).
Çalıştırma: python tools/make_sounds.py  ->  assets/sounds/*.wav"""

import math
import os
import random
import struct
import wave

RATE = 22050
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "sounds")


def env(i, n, attack=0.01, decay=6.0):
    t = i / RATE
    a = min(1.0, t / attack) if attack > 0 else 1.0
    return a * math.exp(-decay * t / (n / RATE))


def write(name, samples):
    os.makedirs(OUT, exist_ok=True)
    peak = max(1e-6, max(abs(x) for x in samples))
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(x / peak * 0.8 * 32767)) for x in samples))


def noise_burst(dur, lp=0.5, decay=8, seed=1, tone=0.0, freq=0):
    rng = random.Random(seed)
    n = int(dur * RATE)
    out, prev = [], 0.0
    for i in range(n):
        prev = prev + lp * (rng.uniform(-1, 1) - prev)
        s = prev + tone * math.sin(2 * math.pi * freq * i / RATE)
        out.append(s * env(i, n, 0.002, decay))
    return out


def sweep(dur, f0, f1, decay=5, wave_="sine"):
    n = int(dur * RATE)
    out, ph = [], 0.0
    for i in range(n):
        f = f0 + (f1 - f0) * i / n
        ph += 2 * math.pi * f / RATE
        v = math.sin(ph) if wave_ == "sine" else (1 if math.sin(ph) > 0 else -1) * 0.5
        out.append(v * env(i, n, 0.004, decay))
    return out


def mix(*parts):
    n = max(len(p) for p in parts)
    return [sum(p[i] for p in parts if i < len(p)) for i in range(n)]


def main():
    write("chop", mix(noise_burst(0.16, 0.35, 9, 1), sweep(0.12, 180, 90, 7)))
    write("mine", mix(noise_burst(0.14, 0.9, 10, 2), sweep(0.1, 1200, 900, 9)))
    write("crumble", noise_burst(0.45, 0.25, 4, 3))
    write("fall", mix(noise_burst(0.6, 0.15, 3, 4), sweep(0.5, 120, 50, 3)))
    write("gather", noise_burst(0.18, 0.7, 7, 5))
    write("pickup", sweep(0.09, 600, 1100, 4))
    write("hit", mix(noise_burst(0.12, 0.5, 9, 6), sweep(0.1, 220, 120, 8)))
    write("drink", mix(sweep(0.08, 400, 700, 5), [0] * 1800 + sweep(0.08, 450, 800, 5)))
    write("eat", mix(noise_burst(0.07, 0.6, 8, 7), [0] * 2400 + noise_burst(0.07, 0.6, 8, 8)))
    write("craft", mix(sweep(0.1, 500, 500, 5, "square"), [0] * 2000 + sweep(0.12, 750, 750, 5, "square")))
    write("place", mix(noise_burst(0.1, 0.3, 10, 9), sweep(0.08, 160, 120, 9)))
    write("open", sweep(0.15, 260, 200, 5, "square"))
    write("fire", noise_burst(0.5, 0.8, 3, 10))
    write("break", mix(noise_burst(0.25, 0.9, 6, 11), sweep(0.2, 900, 300, 5)))
    # v0.2.0 yeraltı
    drip = sweep(0.12, 1800, 900, 9)
    write("drip", mix(drip, [0] * 1200 + [x * 0.35 for x in drip], [0] * 2600 + [x * 0.15 for x in drip]))   # yankılı damla
    write("rumble", mix(noise_burst(1.0, 0.05, 2.5, 12), sweep(0.9, 60, 35, 2.5)))
    write("gas", noise_burst(0.7, 0.95, 2, 13))
    write("cave", mix(sweep(0.6, 220, 140, 3), [0] * 3000 + [x * 0.4 for x in sweep(0.6, 220, 140, 3)]))
    write("cart", mix(noise_burst(0.35, 0.6, 4, 14), sweep(0.3, 300, 340, 4, "square")))
    write("crystal", mix(sweep(0.5, 1500, 1500, 4), sweep(0.5, 2250, 2250, 5)))
    # v0.3.0 savaş ve üretim
    write("swing", noise_burst(0.12, 0.85, 10, 20))
    write("crit", mix(noise_burst(0.15, 0.5, 8, 21), sweep(0.15, 900, 400, 6), sweep(0.1, 1400, 1400, 8)))
    write("block", mix(sweep(0.15, 700, 650, 8, "square"), noise_burst(0.1, 0.9, 12, 22)))
    write("dodge", noise_burst(0.18, 0.3, 6, 23))
    write("shoot", mix(sweep(0.12, 300, 180, 8), noise_burst(0.08, 0.95, 14, 24)))
    write("zap", mix(sweep(0.25, 1600, 600, 5), sweep(0.25, 800, 300, 5)))
    write("anvil", mix(sweep(0.4, 1800, 1780, 6), sweep(0.4, 2700, 2650, 7), noise_burst(0.05, 0.9, 20, 25)))
    write("warn", sweep(0.25, 500, 500, 3, "square"))
    write("roar", mix(noise_burst(1.0, 0.12, 2.2, 26), sweep(1.0, 120, 70, 2.2, "square")))
    write("slam", mix(noise_burst(0.5, 0.08, 3.5, 27), sweep(0.4, 80, 40, 3)))
    write("victory", mix(sweep(0.2, 523, 523, 3, "square"), [0] * 4400 + sweep(0.2, 659, 659, 3, "square"),
                         [0] * 8800 + sweep(0.4, 784, 784, 2.5, "square")))
    write("trap", mix(sweep(0.1, 900, 300, 9, "square"), noise_burst(0.15, 0.8, 9, 28)))
    # v0.4.0 canlılar, NPC'ler, köyler
    write("talk", mix(sweep(0.06, 420, 520, 6, "square"), [0] * 1500 + sweep(0.06, 380, 460, 6, "square"),
                      [0] * 3000 + sweep(0.07, 470, 400, 6, "square")))
    write("coin", mix(sweep(0.12, 2000, 2000, 6), [0] * 1400 + sweep(0.18, 2600, 2600, 5)))
    write("pet", mix(sweep(0.12, 600, 900, 5), [0] * 2200 + sweep(0.14, 700, 1000, 5)))
    write("village", mix(sweep(0.5, 392, 392, 3), [0] * 3300 + sweep(0.5, 494, 494, 3),
                         [0] * 6600 + sweep(0.7, 587, 587, 2.5)))
    write("bird", mix(sweep(0.08, 2400, 3200, 6), [0] * 2600 + sweep(0.07, 2600, 3400, 6),
                      [0] * 5000 + sweep(0.1, 3000, 2200, 6)))

    # v0.5.0 tarım, balıkçılık, arkeoloji, başarımlar, yağmur
    write("hoe", mix(noise_burst(0.18, 0.3, 7, 40), sweep(0.1, 140, 80, 8)))
    write("pour", noise_burst(0.6, 0.55, 2.5, 41, 0.15, 700))
    write("harvest", mix(noise_burst(0.12, 0.6, 9, 42), [0] * 1800 + sweep(0.12, 700, 1000, 6)))
    write("splash", mix(noise_burst(0.45, 0.7, 4, 43), sweep(0.2, 500, 200, 6)))
    write("bite", mix(sweep(0.08, 900, 600, 8), [0] * 1600 + sweep(0.08, 900, 600, 8),
                      noise_burst(0.15, 0.7, 10, 44)))
    write("dig", mix(noise_burst(0.22, 0.25, 6, 45), sweep(0.15, 120, 70, 7)))
    write("discover", mix(sweep(0.25, 660, 660, 3), [0] * 2700 + sweep(0.25, 880, 880, 3),
                          [0] * 5400 + sweep(0.45, 1320, 1320, 2.5)))
    write("achievement", mix(sweep(0.15, 523, 523, 3, "square"), [0] * 3000 + sweep(0.15, 659, 659, 3, "square"),
                             [0] * 6000 + sweep(0.15, 784, 784, 3, "square"),
                             [0] * 9000 + sweep(0.5, 1046, 1046, 2, "square")))
    rain = []
    rng = random.Random(46)
    prev = 0.0
    n = int(3.0 * RATE)
    for i in range(n):                   # döngüye uygun yağmur: düz gürültü + seyrek damlalar, uçlar yumuşatılmış
        prev = prev + 0.35 * (rng.uniform(-1, 1) - prev)
        v = prev * 0.6
        if rng.random() < 0.0009:
            v += rng.uniform(-0.8, 0.8)
        edge = min(1.0, i / 2000.0, (n - i) / 2000.0)
        rain.append(v * (0.75 + 0.25 * edge))
    write("rain", rain)


def v1034():
    """v1.0.0.3.4: gök gürültüsü, iyileşme, ambiyans döngüleri ve sakin arka plan müziği."""
    th = noise_burst(2.2, 0.06, 2.2, 61)
    crack = noise_burst(0.25, 0.8, 9, 62)
    write("thunder", mix(crack, [0] * 1500 + th))
    write("heal", mix(sweep(0.35, 520, 780, 3), [0] * 2200 + sweep(0.35, 660, 990, 3),
                      [0] * 4400 + sweep(0.5, 880, 1320, 2.5)))
    rng = random.Random(70)

    def loop(seconds, fn):
        n = int(seconds * RATE)
        out = [fn(i, n) for i in range(n)]
        for i in range(2000):                     # dikişsiz döngü için uçlar yumuşatılır
            k = i / 2000.0
            out[i] *= k
            out[n - 1 - i] *= k
        return out
    st = {"p": 0.0}

    def wind(i, n):
        st["p"] += 0.02 * (rng.uniform(-1, 1) - st["p"])
        return st["p"] * (0.6 + 0.4 * math.sin(2 * math.pi * i / n * 2))
    day = loop(6.0, wind)
    for k in range(9):                            # seyrek kuş cıvıltıları
        at = int(rng.uniform(0.3, 5.5) * RATE)
        chirp = sweep(0.12, rng.uniform(2200, 3200), rng.uniform(3000, 4200), 6)
        for j, v in enumerate(chirp):
            if at + j < len(day):
                day[at + j] += v * 0.35
    write("ambient_day", day)
    night = loop(6.0, lambda i, n: 0.15 * (rng.uniform(-1, 1)) * 0.2)
    for k in range(40):                           # cırcır böcekleri
        at = int(rng.uniform(0.2, 5.7) * RATE)
        c = sweep(0.05, 4300, 4300, 9, "square")
        for j, v in enumerate(c):
            if at + j < len(night):
                night[at + j] += v * 0.2
    write("ambient_night", night)
    st["p"] = 0.0

    def cave(i, n):
        st["p"] += 0.005 * (rng.uniform(-1, 1) - st["p"])
        return st["p"] * 2.0 + 0.05 * math.sin(2 * math.pi * 55 * i / RATE)
    write("ambient_cave", loop(6.0, cave))
    notes = [262, 294, 330, 392, 440, 523, 440, 392, 330, 294, 330, 392, 262, 330, 392, 440]
    music = []
    for f in notes:                                # sakin pentatonik arpej (16 vuruş, ~12 sn döngü)
        a = sweep(0.75, f, f, 2.5)
        b = sweep(0.75, f / 2.0, f / 2.0, 1.5)
        music += [x * 0.6 + y * 0.35 for x, y in zip(a, b)]
    write("music_calm", music)


if __name__ == "__main__":
    import sys as _s
    if len(_s.argv) > 1 and _s.argv[1] == "v1034":
        v1034()
        raise SystemExit(0)
    if len(_s.argv) > 1 and _s.argv[1] == "v040":
        _only = True
    main()
