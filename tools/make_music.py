"""v1.1.1 arka plan müziği: kodla üretilen sakin, döngüye uygun bir parça (lisans sorunu yok).
A minör pentatonik; yumuşak pad akorları + seyrek arp notaları + hafif yankı. 48 sn, tam döngü (son = baş).
Çıktı: assets/sounds/music.wav (22 050 Hz, mono, 16 bit)."""
import os
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "sounds", "music.wav")
SR = 22050
BPM = 70
BEAT = 60.0 / BPM
BARS = 14                        # 14 ölçü × 4 vuruş ≈ 48 sn
LEN = int(SR * BEAT * 4 * BARS)

A4 = 440.0


def hz(semi):                    # A4'ten yarım ton uzaklık
    return A4 * 2 ** (semi / 12.0)


# Am - F - C - G (pentatonik tınlı, yumuşak) iki kez, sonra Am - Em - F - Am
CHORDS = [(-12, -9, -5), (-16, -12, -9), (-21, -17, -14), (-14, -10, -7)] * 3 + [(-12, -9, -5), (-12, -9, -5)]
PENTA = [0, 3, 5, 7, 10, 12, 15]  # A minör pentatonik (A4 tabanlı)


def env(n, a, r):
    e = np.ones(n)
    ai, ri = max(1, int(a * SR)), max(1, int(r * SR))
    e[:ai] = np.linspace(0, 1, ai)
    e[-ri:] *= np.linspace(1, 0, ri)
    return e


def tone(f, dur, kind="pad"):
    n = int(dur * SR)
    t = np.arange(n) / SR
    if kind == "pad":
        w = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2.003 * t) +
             0.18 * np.sin(2 * np.pi * f * 0.5 * t))
        w *= 1 + 0.08 * np.sin(2 * np.pi * 0.25 * t)       # yavaş titreşim
        return w * env(n, 1.2, 1.4)
    w = np.sin(2 * np.pi * f * t) * np.exp(-t * 2.2) + 0.25 * np.sin(2 * np.pi * f * 3 * t) * np.exp(-t * 5)
    return w * env(n, 0.01, 0.3)


def main():
    rng = np.random.RandomState(7)
    out = np.zeros(LEN + SR * 4)
    bar = BEAT * 4
    for i, ch in enumerate(CHORDS[:BARS]):
        s = int(i * bar * SR)
        for semi in ch:
            w = tone(hz(semi), bar + 1.2, "pad") * 0.10
            out[s:s + len(w)] += w
        for b in range(8):                                    # sekizlik arp, seyrek
            if rng.rand() < 0.55:
                semi = PENTA[rng.randint(len(PENTA))] + (12 if rng.rand() < 0.2 else 0)
                w = tone(hz(semi), 1.6, "pluck") * 0.12
                p = s + int(b * BEAT / 2 * SR)
                out[p:p + len(w)] += w
    for d, g in ((0.33, 0.35), (0.71, 0.2)):                  # basit yankı
        k = int(d * SR)
        out[k:] += out[:-k] * g
    tail = out[LEN:LEN + SR * 4]                              # döngü: kuyruk başa eklenir
    out = out[:LEN]
    out[:len(tail)] += tail
    f = int(0.02 * SR)                                        # dikişte tık sesi olmasın
    out[:f] *= np.linspace(0.6, 1, f)
    out[-f:] *= np.linspace(1, 0.6, f)
    out /= max(1e-6, np.abs(out).max()) / 0.7
    data = (out * 32767).astype(np.int16)
    with wave.open(OUT, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print(OUT, "%.1f sn" % (len(data) / SR), "%d KB" % (os.path.getsize(OUT) // 1024))


if __name__ == "__main__":
    main()
