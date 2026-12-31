"""Giriş panoramalarının önizlemesi (oyunun kendi çizicisiyle): python tools/menu_preview.py <çıktı> <ad,ad> <kare> <aralık sn> [başlangıç sn]"""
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
from ui.v1044_menu import Scene                                             # noqa: E402
out, names, n, dt = sys.argv[1], sys.argv[2].split(","), int(sys.argv[3]), float(sys.argv[4])
t0 = float(sys.argv[5]) if len(sys.argv) > 5 else 0
K = int(os.environ.get("K", 1))
WW = int(os.environ.get("SW", 468))
os.makedirs(out, exist_ok=True)
for sid in names:
    s = Scene(sid)
    fbo = Fbo(size=(WW * K, 216 * K))
    with fbo:
        ClearColor(0, 0, 0, 1)
        ClearBuffers()
    fbo.add(s.g)
    c = 0.0
    for i in range(n):
        a = time.perf_counter()
        s.at(t0 + i * dt, 0, 0, WW * K, 216 * K)
        c += time.perf_counter() - a
        fbo.ask_update()
        fbo.draw()
        Image.frombytes("RGBA", fbo.size, fbo.pixels).transpose(1).convert("RGB").save(os.path.join(out, "%s_%03d.png" % (sid, i)))
        if os.environ.get("THUMB"):                                         # Ayarlar'daki küçük resim
            im = Image.open(os.path.join(out, "%s_%03d.png" % (sid, i)))
            im.crop((60, 12, 60 + 378, 12 + 204)).resize((189, 102), 3).save(os.path.join("assets", "menu", sid, "kucuk.png"), optimize=True)
    print(sid, "hesap ms/kare %.2f" % (c / n * 1000), flush=True)
