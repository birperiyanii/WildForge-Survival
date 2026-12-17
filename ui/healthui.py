"""v0.5.1 Sağlık Durumu penceresi — referans görsel 4 (1280×800) birebir.

Tasarım alanı görseldeki çerçevenin dış sınırıdır: x 163…1117, y 50…750 → 954×700. Bütün ölçüler bu
alana göre görsel pikselidir; pencere ekrana tek ölçekle sığdırılır."""

from kivy.graphics import Color, Rectangle
from kivy.properties import NumericProperty
from kivy.uix.widget import Widget

from game.items import ITEMS
from .pause import RefPanel, Box, Icon, PButton, text_label, Deco, CREAM


def hx(x, a=1.0):
    x = x.lstrip("#")
    return (int(x[0:2], 16) / 255.0, int(x[2:4], 16) / 255.0, int(x[4:6], 16) / 255.0, a)


GOLDH = hx("E8B84B")
GREEN_T = hx("5EE072")
SUB_OK = hx("A8DFB0")
SUB_N = hx("D6C2A5")
SUB_W = hx("F0B070")


class Card(Widget):
    """Renkli kenarlı kart (kenar kalınlığı tasarımda 3 px, koyu dış çizgi 1 px)."""
    k = NumericProperty(1.0)

    def __init__(self, fill, edge, **kw):
        super().__init__(**kw)
        with self.canvas:
            Color(*hx("1a0c04"))
            self._o = Rectangle()
            self._ec = Color(*hx(edge))
            self._e = Rectangle()
            self._fc = Color(*hx(fill))
            self._f = Rectangle()
            Color(1, 1, 1, 0.07)
            self._hl = Rectangle()
        self.bind(pos=self._u, size=self._u, k=self._u)

    def _u(self, *a):
        k = self.k
        x, y, w, h = self.x, self.y, self.width, self.height
        self._o.pos, self._o.size = (x, y), (w, h)
        self._e.pos, self._e.size = (x + k, y + k), (w - 2 * k, h - 2 * k)
        b = 4 * k
        self._f.pos, self._f.size = (x + b, y + b), (w - 2 * b, h - 2 * b)
        self._hl.pos, self._hl.size = (x + b, y + h - b - 3 * k), (w - 2 * b, 3 * k)


class Bar(Widget):
    """Değer çubuğu: koyu kanal, renkli dolgu, üstte açık şerit."""
    k = NumericProperty(1.0)

    def __init__(self, col, frac, **kw):
        super().__init__(**kw)
        self.frac = max(0.0, min(1.0, frac))
        with self.canvas:
            Color(*hx("1a0c04"))
            self._o = Rectangle()
            Color(*hx("3a2214"))
            self._c = Rectangle()
            Color(*hx(col))
            self._f = Rectangle()
            Color(1, 1, 1, 0.28)
            self._l = Rectangle()
        self.bind(pos=self._u, size=self._u, k=self._u)

    def _u(self, *a):
        k = self.k
        x, y, w, h = self.x, self.y, self.width, self.height
        self._o.pos, self._o.size = (x, y), (w, h)
        b = 2 * k
        self._c.pos, self._c.size = (x + b, y + b), (w - 2 * b, h - 2 * b)
        fw = (w - 2 * b) * self.frac
        self._f.pos, self._f.size = (x + b, y + b), (fw, h - 2 * b)
        self._l.pos, self._l.size = (x + b, y + h - b - 4 * k), (fw, 4 * k)


class HealthPanel(RefPanel):
    REF_W, REF_H = 1280.0, 800.0
    DW, DH = 954.0, 700.0

    def __init__(self, screen, **kw):
        super().__init__(screen, **kw)
        from game.health import CONDITIONS, DERIVED, CONTAMINATION_LIMIT
        put = self.put
        g = self.game
        h = g.health
        p = g.player
        put(Box("ui_pause_frame", border=18, disp=18), (0, 0, 954, 700))
        put(text_label("Sağlık Durumu", color=hx("F4D06F"), halign="center"), (0, 20, 954, 66), 36)
        put(Box("ui_pause_inset", border=12, disp=6), (12, 100, 930, 588))

        def section(text, y, line_x):
            put(text_label(text, color=GOLDH), (37, y, line_x - 45, 30), 21)
            put(Deco("hline"), (line_x, y + 14, 917 - line_x, 2))

        # ---- TEMEL DEĞERLER
        section("TEMEL DEĞERLER", 126, 229)
        core = (("heart", "Sağlık", p.health, p.max_health, "7e231c", "D9534F", "d83a3a"),
                ("meat", "Açlık", p.hunger, 100, "6e3818", "E08A3C", "e8862e"),
                ("drop", "Susuzluk", p.thirst, 100, "1f4f7e", "4A90D9", "3d8ee0"),
                ("bolt", "Enerji", h.stamina, 100, "6e4c14", "E0B038", "f2c53a"))
        self.cards = {}
        for i, (ic, name, v, mx, fill, edge, col) in enumerate(core):
            x = 36 + i * 224
            put(Card(fill, edge), (x, 165, 209, 85))
            put(Icon(ic), (x + 14, 177, 26, 26))
            put(text_label(name), (x + 46, 175, 150, 30), 21)
            put(Bar(col, v / float(mx or 1)), (x + 14, 210, 181, 28))
            lb = put(text_label("%d / %d" % (v, mx), halign="center"), (x + 14, 210, 181, 28), 17)
            self.cards[name] = lb

        # ---- VÜCUT VE ORTAM
        section("VÜCUT VE ORTAM", 271, 227)
        bt = h.body_temp
        bt_s = "Üşüyor" if bt < 35.6 else ("Fazla sıcak" if bt > 38.3 else "Normal")
        am = h.ambient
        am_s = "Soğuk" if am < 8 else ("Serin/Normal" if am < 16 else ("Ilık" if am < 27 else "Sıcak"))
        if h.rain > 0:
            am_s += " · Yağmur"
        risk = h.contamination
        low = risk < CONTAMINATION_LIMIT * 0.5
        body = (("thermo", "Vücut Isısı", "%.1f°C" % bt, bt_s, "ok" if bt_s == "Normal" else "warn"),
                ("sun2", "Ortam Isısı", "%d°C" % am, am_s, "n"),
                ("wave", "Islaklık", "%%%d" % h.wet, "Kuru" if h.wet < 10 else "Islak", "n"),
                ("apple", "Beslenme", "%d / 100" % h.nutrition, "", "n" if h.nutrition >= 40 else "warn"),
                ("stomach", "Mide Riski", "%d / %d" % (risk, CONTAMINATION_LIMIT),
                 "Düşük risk" if low else "Yüksek risk", "ok" if low else "warn"))
        styles = {"ok": ("2c3a1a", "49B65A", SUB_OK), "n": ("4D2E16", "8C5A2B", SUB_N),
                  "warn": ("4a2410", "E08A3C", SUB_W)}
        for i, (ic, name, val, sub, st) in enumerate(body):
            x = 36 + i * 179.25
            fill, edge, subc = styles[st]
            put(Card(fill, edge), (x, 310, 164, 105))
            put(Icon(ic), (x + 12, 320, 26, 26))
            put(text_label(name), (x + 42, 318, 116, 30), 19)
            put(text_label(val, halign="center"), (x + 6, 350, 152, 34), 24)
            if not sub and name == "Beslenme":
                sub = "İyi" if h.nutrition >= 40 else "Zayıf"
            put(text_label(sub, color=subc, halign="center", bold=False), (x + 6, 382, 152, 24), 16)

        # ---- DURUM & RAHATSIZLIKLAR
        section("DURUM & RAHATSIZLIKLAR", 435, 329)
        put(Card("3e2412", "8A582C"), (38, 475, 879, 105))
        conds = []
        for cid, stt in h.conditions.items():
            spec = CONDITIONS[cid]
            cure = ", ".join(ITEMS[c]["name"] for c in spec["cure"]) or "Dinlenmek"
            conds.append((spec["name"] + (" (sarıldı)" if stt.get("treated") else ""), "Tedavi: " + cure))
        for d in h.derived():
            conds.append((DERIVED[d], ""))
        pf = self.game.pollution_factor(self.game.player.x, self.game.player.y) \
            if hasattr(self.game, "pollution_factor") else 0.0
        if pf > 0:                                                 # v1.1.1 kirlilik
            conds.append(("Kirli bölge (%%%d)" % int(self.game.pollution_at(self.game.player.x, self.game.player.y)),
                          "Ekinler yavaş büyür, ham su daha kirli. Fidan dik ya da uzak dur."))
        if getattr(self.game, "ds_on", False):                    # v1.1.0 derin uyku
            conds.append(("Derin uyku", "Açlık ve susuzluk durdu; hareket edince uyanırsın."))
        from game.combat_ext import STATUS as _ST                 # v1.1.0 savaş durum etkileri
        for sid, v in getattr(self.game, "pstatus", {}).items():
            sp_ = _ST[sid]
            cure = ", ".join(ITEMS[c]["name"] for c in sp_.get("cure", ()) if c in ITEMS)
            conds.append(("%s%s (%d sn)" % (sp_["name"], " ×%d" % v[2] if v[2] > 1 else "", v[0] + 0.99),
                          ("Tedavi: " + cure) if cure else ""))
        put(text_label("Sağlık Durumu & Etkiler"), (131, 492, 400, 30), 20)
        if not conds:
            put(Icon("check"), (64, 501, 52, 52))
            put(text_label("Hiçbir rahatsızlığın yok.", color=GREEN_T), (131, 525, 268, 34), 23)
            chips = []
            if p.health >= p.max_health * 0.95:
                chips.append("Tam Sağlıklı")
            if h.stamina > 70:
                chips.append("Dinç")
            if p.hunger > 70:
                chips.append("Tok")
            self._chips(chips, 406, 529, "2c3a1a", "49B65A", hx("D8F3DC"))
        else:
            put(Icon("stomach" if any("Mide" in c[0] or "zehir" in c[0].lower() for c in conds) else "heart"),
                (64, 501, 52, 52))
            put(text_label("%d rahatsızlık: %s" % (len(conds), ", ".join(c[0] for c in conds)), color=SUB_W),
                (131, 525, 770, 30), 21)
            cures = [c[1] for c in conds if c[1]]
            put(text_label("  ·  ".join(cures) if cures else "Dinlen, ısın ve düzenli beslen.", color=SUB_N,
                           bold=False), (131, 553, 770, 24), 16)
        close = put(PButton("red", "door", "Kapat", 25, 32), (374, 603, 206, 64))
        close.bind(on_release=lambda *a: self.dismiss())
        self.btn_close = close
        self.start_fit()

    def _chips(self, chips, x, y, fill, edge, col):
        for c in chips:
            w = 34 + len(c) * 9.6
            self.put(Card(fill, edge), (x, y, w, 30))
            self.put(Icon("check"), (x + 7, y + 7, 16, 16))
            self.put(text_label(c, color=col, bold=False, halign="center"), (x + 22, y + 2, w - 26, 26), 16)
            x += w + 10
