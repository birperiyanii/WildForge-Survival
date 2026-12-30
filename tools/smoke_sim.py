"""tools/smoke_android.sh provası: betikteki dokunuş ve tuşları bilgisayarda, telefondaki gibi 1920x1080 ekranda, boş bir
veri klasörüyle sırayla uygular. Betiği okur, yani konumlar tek yerde durur. Görüntüler SMOKE_OUT'a (varsayılan /tmp/smoke) yazılır.
Kullanım: xvfb-run -a -s "-screen 0 1920x1080x24" python tools/smoke_sim.py"""
import os
import re
import shutil
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
OUT = os.environ.get("SMOKE_OUT", "/tmp/smoke")
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)
sys.modules.setdefault("pytest", types.ModuleType("pytest"))
from kivy.config import Config  # noqa: E402
Config.set("graphics", "width", "1920")
Config.set("graphics", "height", "1080")
Config.set("input", "mouse", "mouse")
from kivy.clock import Clock  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.tests.common import UnitTestTouch  # noqa: E402
import main  # noqa: E402

SW, SH = 1920, 1080
KEYS = {"37": (105, "i"), "31": (99, "c"), "41": (109, "m"), "39": (107, "k"), "111": (27, None)}


def steps():
    src = open(os.path.join(ROOT, "tools", "smoke_android.sh"), encoding="utf-8").read()
    v = {"SW": SW, "SH": SH, "DP": SH / 430.0}
    val = lambda s: eval(re.sub(r"\$(\w+)", lambda m: str(v[m.group(1)]), s))  # yalnız bu depodaki betik
    for line in src.splitlines():
        line = line.split(" #")[0]
        m = re.match(r'(Y|YN)=\$\(python3 -c "print\((.*)\)"\)', line)
        if m:
            v[m.group(1)] = val(m.group(2))
            continue
        if re.match(r"(\w+\(\)|\#)", line):
            continue
        for c in line.split(";"):
            c = c.strip().split()
            if not c:
                continue
            if c[0] == "waitloop":
                yield "wait", 3
            elif c[0] == "force" or c[:3] == ["adb", "shell", "am"]:
                yield "restart", 0
            elif c[0] == "tap":
                yield "tap", (val(c[1]) * SW, SH - val(c[2]) * SH)
            elif c[0] == "taph":
                yield "tap", (SW - val(c[1]) * SH, val(c[2]) * SH)
            elif c[0] == "key":
                yield "key", c[1]
            elif c[0] == "sleep":
                yield "wait", float(c[1])
            elif c[0] == "shot":
                yield "shot", c[1]


class Sim(main.WildForgeApp):
    def _get_user_data_dir(self):
        d = os.path.join(OUT, "veri")
        os.makedirs(d, exist_ok=True)
        return d

    def on_start(self):
        super().on_start()
        self._st = steps()
        Clock.schedule_once(self._next, 5)

    def _next(self, dt):
        try:
            k, a = next(self._st)
        except StopIteration:
            print("PROVA BİTTİ", flush=True)
            return self.stop()
        w = 0.05
        if k == "wait":
            w = a if a > 20 else a * 0.6
            if a > 20:
                w = 14
        elif k == "tap":
            t = UnitTestTouch(*a)
            t.touch_down()
            t.touch_up()
        elif k == "key":
            code, ch = KEYS[a]
            Window.dispatch("on_key_down", code, 0, ch, [])
            Window.dispatch("on_key_up", code, 0)
        elif k == "shot":
            Window.screenshot(name=os.path.join(OUT, a + ".png"))
            p = self.game_screen.panel
            print("GÖRÜNTÜ", a, "| ekran:", self.sm.current, "| pencere:", type(p).__name__ if p else "-",
                  "| üstte:", [type(q).__name__ for q in Window.children][:3], flush=True)
        elif k == "restart":
            self.sm.current = "menu"
            w = 1.5
        Clock.schedule_once(self._next, w)


if __name__ == "__main__":
    Sim().run()
