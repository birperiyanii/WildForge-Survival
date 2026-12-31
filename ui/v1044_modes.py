"""1.0.0.4.4 oyun modu ekranları: başlangıç kartı, ekrandaki hedef göstergesi ve bölümler penceresi.
İçerik game/v1044/chapters44.py'de; hepsi view(g) verisini okur, misafirde de aynıdır."""
from kivy.graphics import BorderImage, Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from game.modes import MODES
from game.v1044 import chapters44 as C
from game.items import ITEMS

from .hud import SlotView
from .panels import GOLD_TXT
from .sprites import ui_path
from .v1043_inv import DesignPanel, SOFT
from .v1044_creative import bg

GREEN = (0.56, 0.92, 0.50, 1)
GOLD = (1, 0.86, 0.45, 1)


def _ic(name):
    from .frontend import MODE_ICON
    return ui_path("ui_ic_" + MODE_ICON.get(name, name))


class Meter(Widget):
    """İnce ilerleme çubuğu."""

    def __init__(self, v=0.0, **kw):
        super().__init__(**kw)
        self.v = v
        with self.canvas:
            Color(0, 0, 0, 0.5)
            self._a = Rectangle()
            self._c = Color(*GOLD)
            self._b = Rectangle()
        self.bind(pos=self._u, size=self._u)

    def set(self, v, col=None):
        self.v = max(0.0, min(1.0, v))
        self._c.rgba = col or (GREEN if self.v >= 1 else GOLD)
        self._u()

    def _u(self, *a):
        p = max(1.0, self.height * 0.16)
        self._a.pos, self._a.size = self.pos, self.size
        self._b.pos = (self.x + p, self.y + p)
        self._b.size = (max(0, (self.width - 2 * p) * self.v), max(0, self.height - 2 * p))


class GoalBox(ButtonBehavior, Widget):
    """Ekrandaki hedef göstergesi: bölümün adı, sıradaki hedef, ne kadar kaldığı. Dokununca bölümler açılır."""
    font_scale = 1.0

    def __init__(self, screen, **kw):
        super().__init__(size_hint=(None, None), **kw)
        self.screen, self._sig = screen, None
        with self.canvas.before:
            Color(1, 1, 1, 0.94)
            self._bi = BorderImage(source=ui_path("ui_plate"), border=(12, 12, 12, 12), display_border=[dp(8)] * 4)
        self.ic = Image(allow_stretch=True, keep_ratio=True)
        o = dict(outline_width=1, outline_color=(0, 0, 0, 1), valign="middle", bold=True)
        self.t1 = Label(color=GOLD, halign="left", **o)
        self.t2 = Label(color=(1, 1, 1, 1), halign="left", markup=True, **o)
        self.tn = Label(color=(1, 1, 1, 1), halign="right", **o)
        self.bar = Meter()
        for w in (self.ic, self.t1, self.t2, self.tn, self.bar):
            self.add_widget(w)
        self.bind(pos=self._lay, size=self._lay)

    def on_release(self):
        s = self.screen
        if s.game is not None and s.edit is None and s.panel is None and self.opacity:
            s.app.play("click")
            s.open_panel(ChapterPanel(s))

    def refresh(self, g, edit=False):
        v = C.view(g) if g is not None else None
        if v is None:
            if not edit:
                return False
            v = {"mode": "normal", "ch": 0, "name": "İlk Gün", "icon": "sunrise", "goals": [["Mod hedefi", 0, 1]], "done": ""}
        lv = C.live(g) if g is not None and not v["done"] else None
        q = [lv, 1, 1] if lv else C.line(v)
        from . import theme as T
        light = T._light_theme()
        sig = (v["mode"], v["ch"], v.get("n"), tuple(q), v["done"], self.font_scale, light, tuple(T.CREAM))
        if sig != self._sig:
            self._sig = sig
            for lb in (self.t1, self.t2, self.tn):                # açık temada koyu yazı, dış çizgisiz
                lb.outline_width = 0 if light else 1
            self.t2.color = self.tn.color = tuple(T.CREAM)
            if v["done"]:
                self.ic.source, self.t1.text, self.t2.text = _ic("check"), v["done"], "Ödülün çantanda"
                self.tn.text = ""
                self.t1.color = (0.10, 0.36, 0.12, 1) if light else GREEN
                self.bar.set(1)
            else:
                chs = C.CHAPTERS[v["mode"]]
                self.ic.source = _ic(v["icon"])
                self.t1.text = "Bölüm %d · %s" % (v["ch"] + 1, v["name"]) if v["ch"] < len(chs) else "%s %d" % (v["name"], v.get("n", 1))
                self.t1.color = (0.42, 0.26, 0.04, 1) if light else GOLD
                self.t2.text = q[0]
                self.tn.text = "%d/%d" % (q[1], q[2]) if q[2] > 1 else ""
                self.bar.set(sum(min(1.0, a / float(b)) for _t, a, b in v["goals"]) / len(v["goals"]))
            self.ic.texture.mag_filter = "nearest" if self.ic.texture else None
            self._lay()
        return True

    def _lay(self, *a):
        x, y, w, h = self.x, self.y, self.width, self.height
        self._bi.pos, self._bi.size = self.pos, self.size
        s = h * 0.66
        self.ic.pos, self.ic.size = (x + h * 0.17, y + h * 0.17), (s, s)
        x0 = x + h * 0.98
        r = w - (x0 - x) - h * 0.22
        nw = h * 1.15 if self.tn.text else 0
        for lb, yy, hh, ww, xx, fs in ((self.t1, .57, .36, r, x0, .29), (self.t2, .23, .36, r - nw, x0, .315), (self.tn, .23, .36, nw, x0 + r - nw, .315)):
            lb.pos, lb.size = (xx, y + h * yy), (ww, h * hh)
            lb.font_size = max(sp(6), h * fs * self.font_scale)
            lb.text_size = (None, None)
            lb.texture_update()
            if lb.texture_size[0] > ww > 0:                       # uzun hedef kutudan taşmaz, küçülür
                lb.font_size *= ww / float(lb.texture_size[0])
            lb.text_size = lb.size
        self.bar.pos, self.bar.size = (x0, y + h * 0.12), (r, max(3.0, h * 0.085))


def _label(p, text, rect, fs, col=(1, 1, 1, 1), bold=False, halign="left", valign="middle"):
    return p.put(Label(text=text, bold=bold, color=col, halign=halign, valign=valign), rect, fs)


def _icon(p, name, rect):
    im = Image(source=_ic(name), allow_stretch=True, keep_ratio=True)
    if im.texture:
        im.texture.mag_filter = "nearest"
    return p.put(im, rect)


class ModeCard(DesignPanel):
    """Dünyaya ilk girişte: modun amacı ve en önemli üç kuralı."""
    DW, DH = 800.0, 600.0
    FRAC = (0.80, 0.90)

    def zoom44(self, z):
        from . import v1044_zoom as Z
        y = Z.feet(self, (self.go,), 580, z)
        Z.wide(self, z, (26, 138, 748, y - 10 - 138))

    def __init__(self, screen, mode, **kw):
        super().__init__(screen, **kw)
        goal, rules = C.CARDS[mode]
        _icon(self, mode, (32, 26, 84, 84))
        _label(self, MODES[mode]["name"], (136, 24, 560, 44), 33, GOLD_TXT, True)
        _label(self, goal, (136, 68, 600, 56), 20, valign="top")
        self.close_at(self.DW - 66, 20)
        y = 144
        for ic, t in rules:
            self.put(bg(Widget()), (32, y, 736, 106))
            _icon(self, ic, (54, y + 24, 58, 58))
            _label(self, t, (136, y + 8, 612, 90), 21)
            y += 118
        self.go = self.btn("Başla", (270, 514, 260, 62), self.dismiss, "green", 25)
        self.start()

    def refresh(self, *a):
        pass


class Row(ButtonBehavior, Widget):
    pass


class ChapterPanel(DesignPanel):
    """Bölümler: solda sıra, sağda seçilen bölümün hedefleri ve ödülü."""
    DW, DH = 1070.0, 690.0

    def zoom44(self, z):
        from . import v1044_zoom as Z
        if self.items:
            Z.wide(self, z, (20, 84, 382, 590))
            Z.wide(self, z, (424, 98, 612, 560))

    def __init__(self, screen, **kw):
        super().__init__(screen, **kw)
        self.v = C.view(self.game)
        self.sel = min(self.v["ch"], len(C.CHAPTERS[self.v["mode"]]))
        self._sig = None
        self.start()
        from kivy.clock import Clock
        self._ev = Clock.schedule_interval(self.refresh, 0.5)
        self.bind(on_dismiss=lambda *a: self._ev.cancel())

    def refresh(self, *a):
        v = C.view(self.game)
        if v is None:
            return
        sig = (str(v), self.sel)
        if sig != self._sig:
            self._sig, self.v = sig, v
            self._build()

    def _pick(self, i):
        self.screen.app.play("click")
        self.sel = i
        self.refresh()

    def _build(self):
        v, mode = self.v, self.v["mode"]
        chs = C.CHAPTERS[mode]
        self.design.clear_widgets()
        self.items = []
        _icon(self, mode, (26, 16, 52, 52))
        _label(self, MODES[mode]["name"], (92, 18, 500, 46), 28, GOLD_TXT, True)
        self.btn("Kurallar", (806, 18, 180, 46), self._rules, "wood", 20)
        self.close_at(self.DW - 66, 18)
        n = len(chs) + 1
        h = min(74.0, (self.DH - 104) / n)
        for i in range(n):
            y = 88 + i * h
            row = self.put(Row(), (24, y, 372, h - 8))
            bg(row, "ui_slot_sel" if i == self.sel else "ui_slot", 12, 9)
            row.bind(on_release=lambda w, i=i: self._pick(i))
            nm, ic = (chs[i][0], chs[i][1]) if i < len(chs) else ("Yeni Hedefler", "flag")
            done, now = i < v["ch"], i == v["ch"]
            s = h - 26
            im = _icon(self, ic, (40, y + 9, s, s))
            col = (1, 1, 1, 1) if done or now else SOFT
            im.color = (1, 1, 1, 1 if done or now else 0.55)
            _label(self, "%d. %s" % (i + 1, nm) if i < len(chs) else nm, (40 + s + 14, y, 230, h - 8), 21, col, now)
            if done:
                _icon(self, "check", (348, y + (h - 8) / 2 - 15, 30, 30))
            elif not now:
                _icon(self, "lock", (350, y + (h - 8) / 2 - 13, 26, 26))
        self.put(bg(Widget()), (414, 88, 632, 578))
        self._detail(v, chs)
        from . import v1044_zoom as Z
        Z.redo(self)
        self._fit()
        from kivy.clock import Clock
        Clock.schedule_once(self._fit, 0)

    def _detail(self, v, chs):
        i = self.sel
        done, now = i < v["ch"], i == v["ch"]
        if i < len(chs):
            title = "Bölüm %d: %s" % (i + 1, chs[i][0])
            qs = v["goals"] if now else [[t, n if done else 0, n] for _k, n, t in chs[i][2]]
            rw = chs[i][3]
            state = "Bitti, ödülünü aldın." if done else "Şimdi bu bölümdesin." if now else "Önceki bölümler bitince açılır."
        else:
            title = "Yeni Hedefler"
            e = C.ENDLESS[v["mode"]]
            state = "Şimdi buradasın. Biri bitince yenisi gelir." if now else "Bölümler bitince başlar, biri bitince yenisi gelir."
            qs, rw = (v["goals"], C.reward_of(v)) if now else ([[t, 0, n] for _k, n, t, _r in e[:3]], e[0][3])
        _label(self, title, (440, 104, 580, 40), 28, GOLD_TXT, True)
        _label(self, state, (440, 144, 580, 28), 19, GREEN if done else (1, 1, 1, 1) if now else SOFT)
        _label(self, "Hedefler", (440, 192, 580, 30), 21, GOLD_TXT, True)
        y = 230
        for t, a, b in qs:
            ok = a >= b
            if ok:
                _icon(self, "check", (442, y + 2, 30, 30))
            else:
                self.put(bg(Widget(), "ui_slot", 12, 6), (442, y + 2, 30, 30))
            _label(self, t, (488, y, 420, 34), 22, GREEN if ok else (1, 1, 1, 1))
            _label(self, "%d/%d" % (a, b), (910, y, 110, 34), 21, GREEN if ok else (1, 1, 1, 1), halign="right")
            m = self.put(Meter(), (488, y + 38, 532, 10))
            m.set(a / float(b))
            y += 66
        _label(self, "Ödül", (440, 470, 580, 30), 21, GOLD_TXT, True)
        x = 442
        for k, n in rw.items():
            s = self.put(SlotView(self.screen.sprites, index=0), (x, 510, 76, 76))
            s.set([k, n], False)
            s.count_lbl.text = str(n) if n > 1 else ""
            _label(self, ITEMS[k]["name"], (x - 6, 590, 190, 60), 19, valign="top")
            x += 210

    def _rules(self):
        self.screen.open_panel(ModeCard(self.screen, self.v["mode"]))


# ====================================================================== oyun ekranına bağlama
def _seen_key(g):
    return "%s:%s" % (g.mode, g.seed)


def tick(scr, g):
    """Her karede: göstergeyi yeniler, ilk girişte başlangıç kartını açar."""
    box = scr.goal44
    edit = scr.edit is not None
    on = box.refresh(g, edit) and ("goal" not in scr.hidden_keys() or edit)
    if not edit and (box.opacity > 0) != on:
        box.opacity, box.disabled = (1, False) if on else (0, True)
    if on and not edit and box.x < -5000:
        scr.apply_layout(scr.layout)
    if edit or scr.panel is not None or getattr(g, "dead", False) or g.mode not in C.CARDS:
        return
    if getattr(g, "is_client", False):                              # misafir: kendi ayarında bir kez
        seen = list(scr.app.settings.get("cards44") or [])
        if _seen_key(g) in seen or g.__dict__.get("mode44v") is None:
            return
        scr.app.set_setting("cards44", (seen + [_seen_key(g)])[-40:])
    else:
        s = C._st(g)
        if s["card"]:
            return
        s["card"] = True
    scr.open_panel(ModeCard(scr, g.mode))
