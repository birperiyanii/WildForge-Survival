"""v1.0.0.3.5 biyom müzikleri: game/biome_music.TRACKS içindeki her parça için kısa, dikişsiz döngü üretir.

Çalıştırma: python tools/make_music.py  ->  assets/sounds/music_<parça>.wav (11025 Hz, mono, ~10 sn)
Yalnızca numpy kullanır; her parça kendi kimliğinden türetilen seed ile hep aynı çıkar."""

import os
import sys
import wave
import zlib

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from game.biome_music import TRACKS  # noqa: E402

RATE = 11025
OUT = os.path.join(ROOT, "assets", "sounds")

# ruh hali -> (gam aralıkları, temel frekans, tempo (vuruş/sn), dalga, davul, ped seviyesi)
MOODS = {
    "calm": ((0, 2, 4, 7, 9), 262.0, 1.6, "sine", 0.0, 0.25),
    "mystic": ((0, 3, 5, 6, 10), 220.0, 1.2, "tri", 0.0, 0.4),
    "warm": ((0, 2, 4, 7, 9), 247.0, 1.8, "tri", 0.15, 0.25),
    "exotic": ((0, 1, 4, 5, 7, 8, 11), 233.0, 2.0, "saw", 0.3, 0.2),
    "cold": ((0, 2, 3, 7, 10), 330.0, 1.0, "sine", 0.0, 0.45),
    "dark": ((0, 1, 3, 6, 7), 196.0, 1.2, "tri", 0.1, 0.4),
    "bright": ((0, 2, 4, 5, 7, 9), 294.0, 2.4, "tri", 0.2, 0.15),
    "epic": ((0, 2, 3, 5, 7, 8, 10), 196.0, 2.0, "saw", 0.35, 0.35),
    "lively": ((0, 2, 4, 7, 9), 262.0, 3.0, "tri", 0.45, 0.15),
    "tense": ((0, 1, 3, 6, 8), 175.0, 2.6, "saw", 0.4, 0.3),
    "cave": ((0, 3, 5, 7, 10), 165.0, 0.9, "sine", 0.0, 0.5),
    "cave_dark": ((0, 1, 5, 6, 10), 131.0, 0.7, "tri", 0.05, 0.55),
    "crystal": ((0, 4, 7, 11, 14), 392.0, 1.4, "sine", 0.0, 0.35),
    "night": ((0, 3, 5, 7, 10), 220.0, 1.1, "sine", 0.0, 0.4),
    "battle": ((0, 1, 3, 5, 7, 8, 10), 147.0, 3.6, "saw", 0.6, 0.3),
}
SECONDS = 10.0


def _wave(kind, phase):
    if kind == "sine":
        return np.sin(phase)
    if kind == "tri":
        return 2.0 / np.pi * np.arcsin(np.sin(phase))
    return 2.0 * ((phase / (2 * np.pi)) % 1.0) - 1.0      # testere (yumuşatılır)


def _note(freq, dur, kind, rng, vol=1.0):
    n = int(dur * RATE)
    t = np.arange(n) / RATE
    ph = 2 * np.pi * freq * t
    s = _wave(kind, ph) * 0.7 + 0.3 * np.sin(ph * 2.0 + rng.uniform(0, 1))
    env = np.minimum(1.0, t / 0.02) * np.exp(-2.6 * t / max(dur, 0.05))
    return s * env * vol


def _lowpass(x, k=0.25):
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += k * (x[i] - acc)
        y[i] = acc
    return y


def make_track(track_id):
    name, mood = TRACKS[track_id]
    scale, base, bps, kind, drum, pad = MOODS.get(mood, MOODS["calm"])
    seed = zlib.crc32(track_id.encode()) & 0xFFFFFFFF
    rng = np.random.default_rng(seed)
    base *= 2 ** (rng.integers(-2, 3) / 12.0)
    n = int(SECONDS * RATE)
    out = np.zeros(n)
    beat = 1.0 / bps
    beats = int(SECONDS / beat)
    step = 0
    for b in range(beats):                          # ezgi: gamda yürüyen, ara ara susan notalar
        if rng.random() < 0.18:
            continue
        step = int(np.clip(step + rng.integers(-2, 3), -3, len(scale) + 3))
        octave, deg = divmod(step, len(scale))
        f = base * 2 ** ((scale[deg] + 12 * octave) / 12.0)
        dur = beat * (2 if rng.random() < 0.25 else 1) * 1.1
        s = _note(f, dur, kind, rng, 0.55)
        at = int(b * beat * RATE)
        end = min(n, at + len(s))
        out[at:end] += s[:end - at]
    t = np.arange(n) / RATE                         # ped: kök ve beşli, yavaş nefes alan
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * t / SECONDS * 2)
    out += pad * lfo * (np.sin(2 * np.pi * base / 2 * t) + 0.6 * np.sin(2 * np.pi * base * 0.75 * t))
    if drum > 0:                                    # davul: gürültü vuruşu + düşük tok
        for b in range(beats):
            at = int(b * beat * RATE)
            ln = int(0.12 * RATE)
            if at + ln > n:
                break
            tt = np.arange(ln) / RATE
            kick = np.sin(2 * np.pi * (90 - 300 * tt) * tt) * np.exp(-tt * 28)
            hat = rng.uniform(-1, 1, ln) * np.exp(-tt * 60) * (0.5 if b % 2 else 0.25)
            out[at:at + ln] += drum * (kick * (1.0 if b % 2 == 0 else 0.5) + hat)
    out = _lowpass(out, 0.35 if kind == "saw" else 0.6)
    fade = int(0.25 * RATE)                         # dikişsiz döngü
    ramp = np.linspace(0.0, 1.0, fade)
    out[:fade] *= ramp
    out[-fade:] *= ramp[::-1]
    peak = max(1e-6, float(np.max(np.abs(out))))
    return (out / peak * 0.7 * 32767).astype("<i2")


def write(track_id, data):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "music_%s.wav" % track_id)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data.tobytes())
    return path


def main(ids=None):
    ids = ids or sorted(TRACKS)
    for tid in ids:
        p = write(tid, make_track(tid))
        print("%-16s %6.1f KB" % (tid, os.path.getsize(p) / 1024.0))


if __name__ == "__main__":
    main(sys.argv[1:] or None)
