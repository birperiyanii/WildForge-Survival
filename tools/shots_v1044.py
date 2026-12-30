"""1.0.0.4.4 ekran görüntüleri. Kullanım: xvfb-run -s "-screen 0 1560x720x24" python tools/shots_v1044.py (WF_ONLY=...)"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ.setdefault("WF_SHOT_OUT", os.path.join(ROOT, "shots_v1044"))
import shots_v1043 as S43  # noqa: E402

T, give, clear, fill = S43.T, S43.give, S43.clear, S43.fill
T.SC.clear()
scene = T.scene


@scene("carpi")
def _carpi(s):
    """Çıkış düğmesi: köşeli ve cam temalarda çanta, üretim ve ayarlar (WF_THEMES virgüllü)."""
    from ui.panels import CraftPanel
    gs = s.game_screen
    for th in os.environ.get("WF_THEMES", "klasik,tas,liquid").split(","):
        def a(th=th):
            s.set_setting("ui_mode37", "klasik")
            s.set_setting("ui_glass", "off")
            s.set_setting("ui_theme37", th)
        yield (None, a, 1.0)
        yield (None, lambda: fill(s.world("infinite", seed=12345)), 2.5)
        yield ("carpi_canta_" + th, lambda: gs._open_bag(), 1.0)
        yield (None, s.close_all, 0.4)
        yield ("carpi_uretim_" + th, lambda: gs.open_panel(CraftPanel(gs)), 1.2)
        yield (None, s.close_all, 0.4)
        yield ("carpi_ayar_" + th, lambda: s.open_settings(gs), 1.2)
        yield (None, s.close_all, 0.4)


@scene("palet")
def _palet(s):
    """Karakter ekranı renk paleti: Izgara, Spektrum, Kaydırıcı; tek başına Renkler penceresi."""
    st = {}
    th = os.environ.get("WF_THEMES", "liquid")

    def tema():
        s.set_setting("ui_glass", os.environ.get("WF_GLASS", "off"))
        s.set_setting("ui_theme37", th)

    def op():
        s.goto("enter")
        s.set_setting("look", None)
        en = s.sm.get_screen("enter")
        en.set_only("new")
        en._create()
        st["p"] = en.char_panel
        st["p"].game.look.update(trait="miner", start_item="map_scrap", gender="female", hair="wavy", shirt="dress", shirt_c=1)
        st["p"].refresh()
    yield (None, tema, .8)
    yield ("palet_izgara_" + th, op, 1.5)
    yield ("palet_kiyafet_" + th, lambda: st["p"].show_tab("cloth"), .5)
    yield (None, lambda: st["p"].show_tab("head"), .2)
    yield ("palet_spektrum_" + th, lambda: st["p"].picker.show_tab("spectrum"), .5)
    yield ("palet_kaydirici_" + th, lambda: st["p"].picker.show_tab("sliders"), .5)

    def tek():
        from ui.colorpicker import RenklerPanel
        st["p"].dismiss()
        RenklerPanel(color=(.2, .4, .8, 1)).open()
    yield ("palet_tek_" + th, tek, .8)


@scene("sandik")
def _sandik(s):
    """Telefondaki hata: sandık açınca ekran donuyor, cam etkisi değişince kararıyor. Her adımda çizim hatası sayılır, süre ölçülür."""
    import gc
    import time
    gs, st = s.game_screen, {}

    def ac(kind):
        g = gs.game
        k = [q for q in g.world.structures if q.get("kind", q.get("type")) == kind] if hasattr(g.world, "structures") else []
        t0 = time.time()
        gs.open_storage_test(kind) if hasattr(gs, "open_storage_test") else None
        print("SANDIK", kind, len(k), "%.0f ms" % ((time.time() - t0) * 1000))

    yield (None, lambda: s.set_setting("ui_theme37", "liquid"), .5)
    yield (None, lambda: fill(s.world("infinite", seed=12345)), 2)
    yield (None, lambda: gc.collect(), .2)
    yield ("sandik_1", lambda: ac("chest"), 1)


if __name__ == "__main__":
    T.Shots().run()
