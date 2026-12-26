"""v1.0.0.3.4 "Gerçekliği Değiştir" penceresi (oyun içinden): doğma noktası, ışınlanma, saat, hava ve
gündüz/gece kilidi. Acımasız modda ve misafirde açılmaz."""
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout

from game.config import TILE
from ui.sidepanel import SidePanel, note
from ui.theme import IconButton, setting_row


class RealityPanel(SidePanel):
    TITLE = "Gerçekliği Değiştir"
    TABS = (("spawn", "Doğma Noktası", "flag"), ("tp", "Işınlanma", "pin"), ("time", "Saat", "clock"),
            ("weather", "Hava Durumu", "cloud"), ("cycle", "Gündüz / Gece", "sun"))
    SEARCH = False

    def __init__(self, screen, **kw):
        self.screen = screen
        self.game = screen.game
        super().__init__(**kw)
        self.show("spawn")

    def _btns(self, items, cols=2):
        grid = GridLayout(cols=cols, spacing=dp(6), size_hint_y=None,
                          height=dp(52) * ((len(items) + cols - 1) // cols) + dp(6) * ((len(items) - 1) // cols))
        for icon, text, fn, on in items:
            b = IconButton(icon, text, kind="green" if on else "wood")
            b.bind(on_release=lambda btn, f=fn: (f(), self.refresh()))
            grid.add_widget(b)
        return grid

    def build_tab(self, key, add):
        g = self.game
        if key == "spawn":
            cs = getattr(g, "custom_spawn", None)
            st = getattr(g, "surface", g.world).spawn_tile       # ekrandaki konumla aynı sayı
            where = "X %d, Y %d" % (int(cs[0] // TILE) - st[0], int(cs[1] // TILE) - st[1]) if cs else "Dünyanın başlangıç noktası"
            add(note("Şu anki doğma noktası: [b]%s[/b]%s" % (where, " (yatağın önce gelir)" if g.spawn_bed else "")))
            add(self._btns([("flag", "Doğma noktasını buraya taşı", g.reality_set_spawn, False)], cols=1))
        elif key == "tp":
            items = [("house", "Başlangıç noktası", lambda: self._tp_px(*g.world.spawn_px), False)]
            if getattr(g, "custom_spawn", None):
                items.append(("flag", "Doğma noktası", lambda: self._tp_px(*g.custom_spawn), False))
            for m in [m for m in g.map_markers if m.get("layer", 0) == getattr(g, "depth", 0)][:24]:
                items.append(("pin", m.get("label") or "İşaret", lambda m_=m: g.reality_teleport(m_["tx"], m_["ty"]),
                              False))
            add(note("Haritadaki işaretlere ve doğma noktalarına ışınlan. Yeni işaret haritadan eklenir."))
            add(self._btns(items))
        elif key == "time":
            items = [("sunrise", "Sabah", lambda: g.reality_set_time("morning"), False),
                     ("sun", "Öğle", lambda: g.reality_set_time("noon"), False),
                     ("sun2", "Akşam", lambda: g.reality_set_time("evening"), False),
                     ("clock", "Gece", lambda: g.reality_set_time("night"), False)]
            add(note("Saat: [b]%s[/b]" % g.clock_text()))
            add(self._btns(items))
        elif key == "weather":
            ov = getattr(g, "weather_override", None)
            items = [("reload", "Doğal akış", lambda: g.reality_set_weather(None), ov is None),
                     ("sun", "Açık hava", lambda: g.reality_set_weather(""), ov == ""),
                     ("drop", "Yağmur", lambda: g.reality_set_weather("rain"), ov == "rain"),
                     ("cloud", "Bulutlu", lambda: g.reality_set_weather("cloudy"), ov == "cloudy"),
                     ("bolt", "Fırtına", lambda: g.reality_set_weather("storm"), ov == "storm"),
                     ("sparkle", "Kar", lambda: g.reality_set_weather("snow"), ov == "snow"),
                     ("eye", "Sis", lambda: g.reality_set_weather("fog"), ov == "fog")]
            add(note("Doğal akış dünyanın kendi hava düzenine döner."))
            add(self._btns(items))
        elif key == "cycle":
            on = bool(getattr(g, "time_frozen", False))
            row = BoxLayout(size_hint_y=None, height=dp(52))
            b = IconButton("lock", "Kilitli" if on else "Açık", kind="green" if on else "wood")
            b.bind(on_release=lambda *a: (g.reality_lock_day(not getattr(g, "time_frozen", False)), self.refresh()))
            row.add_widget(b)
            add(setting_row("Gündüz/gece döngüsünü kilitle", row, "lock", height=56))
            add(note("Kilitliyken saat olduğu yerde durur; kilidi açınca gün normal akar."))

    def _tp_px(self, x, y):
        g = self.game
        return g.reality_teleport(int(x // TILE), int(y // TILE))
