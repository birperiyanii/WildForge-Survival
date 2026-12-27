"""1.0.0.4.2 ekran görüntüleri. Kullanım: xvfb-run -s "-screen 0 1560x720x24" python tools/shots_v1042.py
WF_ONLY=yapi (WF_BIOME=green_forest,desert ; WF_KINDS=0,3) ; WF_PACK=klasik|yenitarz ; WF_THEME / WF_MODE."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ.setdefault("WF_SHOT_OUT", os.path.join(ROOT, "shots_v1042"))
import shots_v1040 as T  # noqa: E402

T.SC.clear()
scene = T.scene


def quiet(s, g):
    g.animals.animals = []
    g.animals.populate = lambda *a, **k: None
    g.rules["spawn"] = 0
    g.player.invuln = 9999
    g.msg = lambda *a, **k: None
    g._scan_markers = lambda: None
    s.game_screen.view._cam_f = None
    from kivy.clock import Clock
    Clock.unschedule(s.__dict__.get("_hid"))
    s._hid = lambda dt: hide(s)
    Clock.schedule_interval(s._hid, 0)
    g.darkness = lambda *a: 0.12 if getattr(g, "depth", 0) else 0.0
    g.view_darkness = g.darkness


def hide(s):
    v = s.game_screen.view
    while v is not None and v is not s.game_screen:
        for c in v.parent.children:
            if c is not v:
                c.opacity = 0
        v = v.parent


def stand(g, p, dx=0, dy=-1):
    """Oyuncu yapının güneyinde, boş bir karoda."""
    w = g.world
    x, y = p["c"][0] + dx, p["c"][1] + dy
    for r in range(0, 9):
        for a, b in ((0, -r), (r, -r), (-r, -r), (r, 0), (-r, 0)):
            if not w.tile_blocked(x + a, y + b):
                g.player.x, g.player.y = (x + a + 0.5) * 32, (y + b + 0.5) * 32
                g.player.facing, g.player.dir = (0, 1), "up"
                return


@scene("yapi")
def _structs(s):
    from game.v1042 import sites as S
    from game.v1042.struct_data import STRUCTS, SURFACE
    from game.v1039.cavebiomes import LAYER_BIOMES
    from game import biomes as B
    bs = os.environ.get("WF_BIOME", "green_forest").split(",")
    want = [int(q) for q in os.environ.get("WF_KINDS", "0,1,2,3,4,5,6,7").split(",")]
    st = {}

    def go(b, i):
        def a():
            if st.get("b") != b:
                surf = b in SURFACE
                g = s.world("infinite", seed=4242, **({"only_biome": b} if surf else {}))
                g.season_i = getattr(g, "season_i", 0)
                if not surf:
                    d = next((k for k, v in LAYER_BIOMES.items() if b in v), {"frozen_caverns": 5, "crystal_caverns": 5}.get(b, 3))
                    g.change_depth(d, 40, 40)
                    g.world.biome_at = lambda x, y: b
                    g.world.chunks.clear()
                    g.world.__dict__["_s42c"] = {}
                    g.world.__dict__["_s42ch"] = {}
                    g.rules["dark"] = 0
                quiet(s, g)
                st.update(b=b, g=g)
                q = {}
                for r in range(1, 14):
                    for cy in range(-r, r + 1):
                        for cx in range(-r, r + 1):
                            if max(abs(cx), abs(cy)) == r:
                                p = S.plan(g.world, "struct", cx, cy)
                                if p:
                                    q.setdefault(p["idx"], p)
                    if len(q) == 8:
                        break
                st["q"] = q
            g = st["g"]
            p = st["q"].get(i)
            if p is None:
                print("yok", b, i)
                return
            assert p["name"] == STRUCTS[b][i][0]
            stand(g, p, 0, -1)
            g.time = 0.45
            g.player.invuln = 9999
            s.game_screen.view._cam_f = None
        return a
    for b in bs:
        yield (None, go(b, want[0]), 4.5)
        for i in want:
            yield ("yapi_%s_%d" % (b, i), go(b, i), float(os.environ.get("WF_T", "1.3")))


if __name__ == "__main__":
    T.Shots().run()
