"""1.0.0.4 ekran görüntüleri. Kullanım: xvfb-run -s "-screen 0 1560x720x24" python tools/shots_v1040.py
WF_ONLY=menu,yeni,hud ... ; WF_PACK=klasik|yenitarz. Çıktı shots_v1040/ (WF_SHOT_OUT ile değişir)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ.setdefault("WF_SHOT_OUT", os.path.join(ROOT, "shots_v1040"))
import shots_v1038 as S  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.uix.modalview import ModalView  # noqa: E402

main = S.main
ONLY = set(filter(None, os.environ.get("WF_ONLY", "").split(",")))
SC = {}


def scene(name):
    def d(f):
        SC[name] = f
        return f
    return d


class Shots(S.V1038Shots):
    def close_all(self):
        for w in list(Window.children):
            if isinstance(w, ModalView):
                w.dismiss()

    def world(self, mode="infinite", seed=12345, **opts):
        g = main.Game(seed=seed, name="Ekran", mode=mode, options=opts or None)
        self.game_screen.start(g, None)
        self.sm.current = "game"
        g.messages.clear()
        g.tutorial.step = 99
        g.time = 0.45
        return g

    def scenario(self):
        for n, f in SC.items():
            if not ONLY or n in ONLY:
                yield from f(self)


@scene("menu")
def _menu(s):
    yield ("menu", lambda: s.goto("menu"), 1.0)
    yield ("gecmis", lambda: s.sm.get_screen("menu")._history(), 1.2)
    yield (None, s.close_all, 0.5)


@scene("yeni")
def _new(s):
    yield ("yeni_dunya", lambda: s.sm.get_screen("menu")._new_world(), 1.0)
    yield ("yd_normal", lambda: s.sm.get_screen("enter")._pick("normal"), 0.6)


@scene("hud")
def _hud(s):
    yield ("hud_kos", lambda: s.world("normal"), 3.0)
    yield ("kosu_acik", lambda: s.game_screen.toggle_run(True), 0.6)


if __name__ == "__main__":
    Shots().run()
