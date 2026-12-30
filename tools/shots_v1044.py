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
        s.settings.update(glass_power=0.7, glass_blur=0.6, glass_on=True, blur_on=True, ui_glass_lq="on")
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
    def kaydir():
        a = st["p"].picker.areas["grid"]
        a.off = 11.0
        a.redraw()
    yield ("palet_kaydir_" + th, kaydir, .4)
    yield ("palet_kiyafet_" + th, lambda: st["p"].show_tab("cloth"), .5)
    yield (None, lambda: st["p"].show_tab("head"), .2)
    yield ("palet_spektrum_" + th, lambda: st["p"].picker.show_tab("spectrum"), .5)
    yield ("palet_kaydirici_" + th, lambda: st["p"].picker.show_tab("sliders"), .5)

    def tek():
        from ui.colorpicker import RenklerPanel
        st["p"].dismiss()
        RenklerPanel(color=(.2, .4, .8, 1)).open()
    yield ("palet_tek_" + th, tek, .8)


@scene("cam")
def _cam(s):
    """Cam ayarları: her değer, aç/kapat, tema ve kalite değişimi; her adımda kopya sayısı ve çizim hatası yazılır."""
    from ui.v1043_glass import Shot, STATE
    from ui.frontend import OptionsPanel
    gs, n = s.game_screen, {"g": 0, "e": 0}
    og, lc = Shot.grab, s.log_crash
    Shot.grab = lambda q, now: (n.__setitem__("g", n["g"] + 1), og(q, now))[1]
    s.log_crash = lambda t: (n.__setitem__("e", n["e"] + 1), lc(t))

    def bas():
        for k, v in dict(glass_power=0.7, glass_blur=0.6, glass_on=True, blur_on=True, ui_glass_lq="on", ui_glass="off", ui_mode37="klasik").items():
            s.set_setting(k, v)
        s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
        fill(s.world("infinite", seed=12345))
    yield (None, bas, 2.5)

    def ac():
        p = OptionsPanel(s, gs)
        p.show("look")
        p.open()
        p.scroll.scroll_y = 0.77
        n["p"] = p
    tabs = [t[0] for t in OptionsPanel.TABS]
    print("SEKMELER", tabs)
    yield ("cam_oyun", lambda: None, .3)
    adim = [("ayar", {}), ("guc100", {"glass_power": 1.0}), ("guc100_blur0", {"blur_on": False}), ("guc20_blur0", {"glass_power": 0.2}),
            ("ikisi_kapali", {"glass_on": False}), ("yalniz_blur", {"blur_on": True, "glass_blur": 0.6}), ("blur100", {"glass_blur": 1.0}), ("blur20", {"glass_blur": 0.2}),
            ("mat", {"ui_glass_lq": "off"}), ("geri", {"ui_glass_lq": "on", "glass_on": True, "glass_power": 0.7, "glass_blur": 0.6})]
    yield ("cam_canta", lambda: gs._open_bag(), .8)
    yield (None, s.close_all, .3)
    yield (None, ac, .8)
    for nm, kv in adim:
        yield ("cam_" + nm, lambda kv=kv: [s.set_setting(k, v) for k, v in kv.items()], .5)
        yield (None, lambda nm=nm: print("CAM", nm, "kopya", n["g"], "hata", n["e"], {k: STATE[k] for k in ("on", "power", "blur", "hud", "mat", "failed")}), .05)


if __name__ == "__main__":
    T.Shots().run()
