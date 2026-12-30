"""v1.1.0 savaş göstergeleri (HUD'a eklenecek bağımsız widget'lar; ortak HUD dosyalarına dokunulmadı):
  StatusStrip  — oyuncunun durum etkileri (ikon + kalan süre + kat)
  TargetInfo   — kilitli hedef: ad, can, zayıflık/direnç, durum etkileri, boss aşaması
  GuardBar     — kalkan blok kapasitesi (yalnızca kalkan kuşanılıyken)
Mana göstergesi v1.0.0.3.4 HUD'daki mana barıdır (ui/hud2.py StatIcons 'mana')."""
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from game.v110 import elements as E
from ui.sprites import ui_path


def _hexc(h, a=1.0):
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0, a)


class StatusStrip(BoxLayout):
    """Sağ üstte ya da can barının altında küçük ikon şeridi (en çok 8)."""

    def __init__(self, game_ref, **kw):
        kw.setdefault("size_hint", (None, None))
        kw.setdefault("height", dp(34))
        super().__init__(orientation="horizontal", spacing=dp(4), **kw)
        self.game_ref = game_ref                 # callable -> game (ekran oyunu değiştirebilir)
        self._last = None
        Clock.schedule_interval(self._tick, 0.25)

    def _tick(self, dt):
        g = self.game_ref()
        st = getattr(g, "st110", None) if g is not None else None
        rows = st.icons() if st else []
        key = tuple((r[0], int(r[4]), r[5]) for r in rows)
        if key == self._last:
            return
        self._last = key
        self.clear_widgets()
        for sid, name, icon, color, left, stacks in rows[:8]:
            w = Widget(size_hint=(None, None), size=(dp(30), dp(30)))
            with w.canvas:
                Color(*_hexc(color, 0.55))
                Rectangle(pos=w.pos, size=w.size)
                Color(1, 1, 1, 1)
                ic = Rectangle(source=ui_path("ui_ic_" + icon), pos=w.pos, size=w.size)
            w.bind(pos=lambda o, p_, r_=ic: setattr(r_, "pos", p_))
            lb = Label(text="%d%s" % (left + 0.99, ("x%d" % stacks) if stacks > 1 else ""), font_size=sp(10),
                       bold=True, outline_width=1, outline_color=(0, 0, 0, 1), size_hint=(None, None),
                       size=(dp(30), dp(12)))
            w.add_widget(lb)
            w.bind(pos=lambda o, p_, l_=lb: setattr(l_, "pos", (p_[0], p_[1] - dp(2))))
            self.add_widget(w)
        self.width = max(dp(1), len(self.children) * dp(34))


class TargetInfo(BoxLayout):
    """Kilitli hedefin özeti. Hedef yoksa görünmez."""

    def __init__(self, game_ref, **kw):
        kw.setdefault("size_hint", (None, None))
        kw.setdefault("size", (dp(260), dp(70)))
        super().__init__(orientation="vertical", padding=(dp(8), dp(4)), **kw)
        self.game_ref = game_ref
        with self.canvas.before:
            Color(0.08, 0.05, 0.03, 0.75)
            self._bg = Rectangle(pos=self.pos, size=self.size)
            Color(0.8, 0.15, 0.15, 1)
            self._hp = Rectangle(pos=self.pos, size=(0, dp(6)))
        self.bind(pos=self._lay, size=self._lay)
        self.lbl = Label(markup=True, font_size=sp(13), halign="left", valign="top")
        self.lbl.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        self.add_widget(self.lbl)
        self._frac = 0.0
        Clock.schedule_interval(self._tick, 0.2)

    def _lay(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._hp.pos = (self.x + dp(4), self.y + dp(3))
        self._hp.size = ((self.width - dp(8)) * self._frac, dp(6))

    def _tick(self, dt):
        g = self.game_ref()
        info = g.target_info() if g is not None and hasattr(g, "target_info") else None
        scr = self.screen_ref() if getattr(self, "screen_ref", None) else None
        if scr is not None and scr.edit is not None:             # 1.0.0.4.4: düzenleyicide örnek kart görünür
            self.opacity, self._frac = 1.0, 0.7
            self.lbl.text = "[b]Kilitli hedef[/b]\n[color=80e080]Zayıf: Ateş[/color]"
            self._lay()
            return
        self.opacity = 1.0 if info else 0.0
        if not info:
            return
        self._frac = max(0.0, min(1.0, info["hp"]))
        weak = [E.TYPE_NAMES[k] for k, v in info["res"].items() if v < 0]
        strong = [E.TYPE_NAMES[k] for k, v in info["res"].items() if v > 0.25]
        txt = "[b]%s[/b]%s" % (info["name"], ("  · %s" % info["phase"]) if info.get("phase") else "")
        if weak:
            txt += "\n[color=80e080]Zayıf: %s[/color]" % ", ".join(weak[:3])
        if strong:
            txt += "  [color=e08080]Dirençli: %s[/color]" % ", ".join(strong[:3])
        if info["status"]:
            txt += "\n" + " ".join(r[1] for r in info["status"][:3])
        self.lbl.text = txt
        self._lay()


class GuardBar(Widget):
    def __init__(self, game_ref, **kw):
        kw.setdefault("size_hint", (None, None))
        kw.setdefault("size", (dp(120), dp(8)))
        super().__init__(**kw)
        self.game_ref = game_ref
        with self.canvas:
            self._c0 = Color(0.1, 0.08, 0.05, 0.8)
            self._r0 = Rectangle(pos=self.pos, size=self.size)
            self._c1 = Color(0.75, 0.8, 0.9, 1)
            self._r1 = Rectangle(pos=self.pos, size=self.size)
        Clock.schedule_interval(self._tick, 0.1)

    def _tick(self, dt):
        g = self.game_ref()
        if g is None or not getattr(g, "def110", None) or not g.equipment.get("offhand"):
            self.opacity = 0
            return
        gm = max(1.0, g.guard_max())
        f = max(0.0, min(1.0, g.def110["guard"] / gm))
        self.opacity = 1
        self._r0.pos, self._r0.size = self.pos, self.size
        self._r1.pos, self._r1.size = self.pos, (self.width * f, self.height)
        self._c1.rgba = (0.9, 0.35, 0.3, 1) if g.def110.get("broken_t", 0) > 0 else (0.75, 0.8, 0.9, 1)
