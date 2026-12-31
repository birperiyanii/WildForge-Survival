"""Yükleme sahnelerinin önizlemesi: python tools/load_preview.py <çıktı> <ad,ad> <p:t,p:t...>   K büyütme, SW en, THUMB=1 küçük resim yazar."""
import os
import sys
import time
os.environ.setdefault("KIVY_NO_ARGS", "1")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kivy.config import Config                                              # noqa: E402
Config.set("graphics", "width", "520")
Config.set("graphics", "height", "216")
from kivy.core.window import Window                                         # noqa: E402,F401
from kivy.graphics import Fbo, ClearColor, ClearBuffers                     # noqa: E402
from PIL import Image                                                       # noqa: E402
from ui.v1044_load import BY                                                # noqa: E402
out, names = sys.argv[1], sys.argv[2].split(",")
if sys.argv[3].startswith("gif"):
    n, sec = [float(v) for v in sys.argv[3][3:].split(":")]
    pts = [(min(1, i / (n * .88)), i * sec / n) for i in range(int(n))]
else:
    pts = [tuple(float(v) for v in q.split(":")) for q in sys.argv[3].split(",")]
K, WW = int(os.environ.get("K", 1)), int(os.environ.get("SW", 468))
os.makedirs(out, exist_ok=True)
for sid in names:
    a = time.perf_counter()
    s = BY[sid]()
    ms = (time.perf_counter() - a) * 1000
    mb = sum(t.width * t.height * 4 for t in s._t.values()) / 1e6
    fbo = Fbo(size=(WW * K, 216 * K))
    with fbo:
        ClearColor(0, 0, 0, 1)
        ClearBuffers()
    fbo.add(s.g)
    c = 0.0
    for i, (p, t) in enumerate(pts):
        a = time.perf_counter()
        s.at(p, t, 0, 0, WW * K, 216 * K)
        c += time.perf_counter() - a
        fbo.ask_update()
        fbo.draw()
        im = Image.frombytes("RGBA", fbo.size, fbo.pixels).transpose(1).convert("RGB")
        im.save(os.path.join(out, "%s_%03d.png" % (sid, i)))
    if os.environ.get("THUMB"):
        u = {"yol": .5, "ev": .97, "yumurta": 1, "demirci": .62}.get(sid, .7)
        s.at(u, 5.2, 0, 0, WW * K, 216 * K)
        fbo.ask_update()
        fbo.draw()
        im = Image.frombytes("RGBA", fbo.size, fbo.pixels).transpose(1).convert("RGB")
        x = 90 if s.side else 45
        im.crop((x, 6, x + 378, 210)).resize((189, 102), 3).save(os.path.join("assets", "yukleme", sid, "kucuk.png"), optimize=True)
    print("%-10s yukleme %5.1f ms  bellek %.1f MB  kare %.2f ms" % (sid, ms, mb, c / len(pts) * 1000), flush=True)
