"""1.0.0.4.3 Takvim penceresi: yılın 12 ayı bir arada; bugün, mevsim geçişleri ve şenlikler. Sağ üstteki tarih kutusuna
dokununca açılır."""

from kivy.clock import Clock
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from game import seasons as S
from game.v1043.calendar43 import FESTS, MONTHS, mid
from .panels import GOLD_TXT
from .theme import CREAM
from .v1043_inv import DesignPanel, SOFT

SEASON_COL = {"spring": (0.45, 0.78, 0.38), "summer": (0.95, 0.76, 0.26), "autumn": (0.88, 0.5, 0.24), "winter": (0.5, 0.74, 0.95)}
FEST_COL = (1.0, 0.36, 0.52)


class MonthCells(Widget):
    """Bir ayın günleri; bugünün çevresi parlak, şenlik günü renkli."""

    def __init__(self, days, col, today=0, fest=0, passed=0, **kw):
        super().__init__(**kw)
        self.days, self.col, self.today, self.fest, self.passed = days, col, today, fest, passed
        self.nums = []
        if days <= 5:
            for i in range(days):
                lb = Label(text=str(i + 1), bold=True, halign="center", valign="middle", outline_width=1, outline_color=(0, 0, 0, 1))
                self.add_widget(lb)
                self.nums.append(lb)
        self.bind(pos=self._draw, size=self._draw)

    def _draw(self, *a):
        self.canvas.before.clear()
        cols = 5 if self.days <= 5 else 10
        rows = -(-self.days // cols)
        g = self.width * (0.03 if cols == 5 else 0.014)
        w = (self.width - g * (cols - 1)) / cols
        h = (self.height - g * (rows - 1)) / rows
        with self.canvas.before:
            for i in range(self.days):
                r, c = divmod(i, cols)
                x, y = self.x + c * (w + g), (self.y + self.height) - (r + 1) * h - r * g
                d = i + 1
                col = FEST_COL if d == self.fest else self.col
                Color(col[0], col[1], col[2], 0.32 if d <= self.passed else 0.85)
                RoundedRectangle(pos=(x, y), size=(w, h), radius=[min(w, h) * 0.26])
                if d == self.today:
                    Color(1, 1, 1, 1)
                    Line(rounded_rectangle=(x, y, w, h, min(w, h) * 0.26), width=max(1.4, h * 0.05))
                if self.nums:
                    lb = self.nums[i]
                    lb.pos, lb.size, lb.text_size, lb.font_size = (x, y), (w, h), (w, h), h * 0.46


class CalendarPanel(DesignPanel):
    DW, DH = 1100.0, 650.0

    def zoom44(self, z):
        from . import v1044_zoom as Z
        Z.wide(self, z, (26, 66, 706, 572))
        Z.wide(self, z, (744, 66, 338, 572))

    def __init__(self, screen, **kw):
        super().__init__(screen, **kw)
        g = self.game
        n = g.rules.get("season_days", 15)
        y, m, d, _q = g.date()
        ml = n // 3
        T = lambda t, rect, fs, col=CREAM, al="left", b=False, **k: self.put(
            Label(text=t, color=col, halign=al, valign="middle", bold=b, markup=True, **k), rect, fs)
        T("Takvim · %d. yıl" % y, (28, 14, 500, 44), 28, GOLD_TXT, b=True)
        self.close_at(self.DW - 60, 12)
        for i in range(12):
            r, c = divmod(i, 3)
            x0, y0 = 28 + c * 232, 72 + r * 141
            col = SEASON_COL[S.SEASONS[r]]
            now = i == m
            T("%s (%d)" % (MONTHS[i], i + 1), (x0, y0, 218, 28), 18, (1, 1, 1, 1) if now else SOFT, b=now)
            e = FESTS.get(i)
            self.put(MonthCells(ml, col, d if now else 0, (1 if e == "new_year" else mid(n)) if e else 0,
                                ml if i < m else (d - 1 if now else 0)), (x0, y0 + 31, 218, 48 if ml <= 5 else 66))
            if e:
                T(S.EVENTS[e]["name"], (x0, y0 + (80 if ml <= 5 else 98), 218, 24), 15, (1.0, 0.72, 0.8, 1))
        x = 746
        self.now = T("", (x, 72, 330, 96), 20, (1, 1, 1, 1))
        T("Mevsimler", (x, 178, 330, 30), 20, GOLD_TXT, b=True)
        for i, (nm, left) in enumerate(g.next_seasons()):
            c = SEASON_COL[S.SEASONS[(S.SEASONS.index(g.season) + i + 1) % 4]]
            T("[color=%02x%02x%02x]%s[/color]" % (tuple(int(q * 255) for q in c) + (nm,)), (x, 210 + i * 30, 160, 28), 18, b=True)
            T(self._left(left), (x + 160, 210 + i * 30, 170, 28), 17, SOFT)
        T("Şenlikler", (x, 342, 330, 30), 20, GOLD_TXT, b=True)
        for i, (e, mm, md, left) in enumerate(g.next_fests()):
            yy = 374 + i * 50
            T("[b]%s[/b]" % S.EVENTS[e]["name"], (x, yy, 200, 26), 18, (1.0, 0.72, 0.8, 1))
            T(self._left(left), (x + 190, yy, 140, 26), 16, SOFT, "right")
            T("%d %s (%d)" % (md, MONTHS[mm], mm + 1), (x, yy + 22, 330, 22), 15, SOFT)
        self.start()
        self._ev = Clock.schedule_interval(lambda dt: self.refresh(), 1.0)
        self.bind(on_dismiss=lambda *a: self._ev.cancel())

    @staticmethod
    def _left(n):
        return "bugün" if n == 0 else "yarın" if n == 1 else "%d gün sonra" % n

    def refresh(self):
        g = self.game
        ev = g.event_id()
        c = SEASON_COL[g.season]
        from .theme import adapt_markup
        self.now.text = adapt_markup("[b]%s[/b]  ·  %s\n[color=%02x%02x%02x]%s[/color], mevsimin %d. günü\nDünyada %d. gün%s" % (
            (g.date_text(), g.hour_text()) + tuple(int(q * 255) for q in c) + (g.season_name, g.season_day(), g.day,
            ("\n[color=ffb8cc]Bugün: %s[/color]" % S.EVENTS[ev]["name"]) if ev else "")))
