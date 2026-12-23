"""1.0.0.3.9 saldırgansız biyomların oyun içi görünüşü (Mantar Ormanı, Şelale Vadisi, Mantar Mağaraları).
Kullanım: xvfb-run -s "-screen 0 1280x720x24" python tools/shots_v1039_biomes.py   (WF_PACK=klasik ile Klasik)
Görüntüler shots_v1039/ klasörüne."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ.setdefault("WF_SHOT_OUT", os.path.join(ROOT, "shots_v1039"))
import shots_v1038 as S  # noqa: E402

main = S.main


class Shots(S.V1038Shots):
    def scenario(self):
        gs = self.game_screen
        st = {}
        pk = os.environ.get("WF_PACK") or "yenitarz"

        def new_world():
            g = main.Game(seed=12345, name="Biyom", mode="creative")
            gs.start(g, None)
            self.sm.current = "game"
            st["g"] = g

        def to_biome(bid):
            def f():
                g = st["g"]
                if g.depth:
                    g.change_depth(0, int(g.player.x // 32), int(g.player.y // 32))
                w = g.surface
                hit = w.find_biome_spawn(bid, limit=6000)
                if hit:
                    g.player.x, g.player.y = (hit[0] + 0.5) * 32, (hit[1] + 0.5) * 32
                    w.ensure_chunks(g.player.x, g.player.y, 3, 5, budget=999)
                g.messages.clear()
                g.tutorial.step = 99
                g.time = 0.45
            return f

        def to_mush_caves():
            g = st["g"]
            lay = g.get_layer(3)
            p = g.player
            sx, sy = int(p.x // 32), int(p.y // 32)
            for r in range(0, 1600, 16):
                found = None
                for dx in range(-r, r + 1, 16):
                    for dy in (-r, r):
                        for a, b in ((dx, dy), (dy, dx)):
                            if lay.biome_at(sx + a, sy + b) == "mushroom_caverns":
                                found = (sx + a, sy + b)
                                break
                        if found:
                            break
                    if found:
                        break
                if found:
                    g.change_depth(3, found[0], found[1])
                    break
            g.time = 0.45
            g.messages.clear()
        yield (None, new_world, 3.0)
        for bid in ("mushroom_forest", "waterfall_valley"):
            yield ("%s_%s" % (bid, pk), to_biome(bid), 3.0)
        yield ("mushroom_caverns_%s" % pk, to_mush_caves, 3.0)


if __name__ == "__main__":
    Shots().run()
