"""v1.0.0.1 Ses / Ton: karakterin kısa konuşma heceleri (kodla üretilir, lisans gerektirmez).
assets/sounds/voice_<ton>_<0..3>.wav — her ton 4 hece (farklı ünlü renkleri)."""
import os
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "sounds")
SR = 22050
# ton: (temel frekans Hz, perde kayması (son/ilk), titreşim derinliği, süre s)
TONES = {"young": (250, 1.05, 0.0, 0.11), "deep": (118, 0.96, 0.0, 0.13), "high": (390, 1.08, 0.0, 0.09),
         "elder": (165, 0.92, 0.035, 0.14), "cheer": (300, 1.22, 0.0, 0.10)}
VOWELS = ((730, 1090), (530, 1840), (300, 2200), (570, 840))      # a, e, i, o yaklaşık formantlar


def syllable(f0, glide, vib, dur, formants, seed):
    n = int(SR * dur)
    t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    f = f0 * (1 + (glide - 1) * t / dur) * (1 + vib * np.sin(2 * np.pi * 6.0 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    sig = np.zeros(n)
    for h in range(1, 14):                               # harmonikler, formant zarfıyla ağırlıklı
        hf = f0 * h
        w = sum(np.exp(-((hf - F) / (90 + F * 0.08)) ** 2) for F in formants) + 0.15 / h
        sig += w * np.sin(h * ph)
    sig += rng.normal(0, 0.02, n)                        # hafif nefes
    env = np.minimum(1, t / 0.012) * np.exp(-np.maximum(0, t - dur * 0.45) / (dur * 0.22))
    sig = sig * env
    return (sig / (np.abs(sig).max() + 1e-6) * 0.55 * 32767).astype(np.int16)


def main():
    for tone, (f0, gl, vib, dur) in TONES.items():
        for i, fm in enumerate(VOWELS):
            data = syllable(f0, gl, vib, dur, fm, i * 7 + len(tone))
            with wave.open(os.path.join(OUT, "voice_%s_%d.wav" % (tone, i)), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(SR)
                w.writeframes(data.tobytes())
    print("tamam")


if __name__ == "__main__":
    main()
