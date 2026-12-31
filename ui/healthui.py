"""v0.5.1 Sağlık Durumu penceresi — referans görsel 4 (1280×800) birebir.

Tasarım alanı görseldeki çerçevenin dış sınırıdır: x 163…1117, y 50…750 → 954×700. Bütün ölçüler bu
alana göre görsel pikselidir; pencere ekrana tek ölçekle sığdırılır."""

from kivy.graphics import Rectangle
from ui.uicolors import ThemedColor as Color   # v1.0.0.3.8: çerçeve renkleri temaya uyar
from kivy.properties import NumericProperty
from kivy.uix.widget import Widget

from game.items import ITEMS
from .pause import RefPanel, Box, Icon, text_label, Deco


def hx(x, a=1.0):
    x = x.lstrip("#")
    return (int(x[0:2], 16) / 255.0, int(x[2:4], 16) / 255.0, int(x[4:6], 16) / 255.0, a)


GOLDH = hx("E8B84B")
GREEN_T = hx("5EE072")
SUB_OK = hx("A8DFB0")
SUB_N = hx("D6C2A5")
SUB_W = hx("F0B070")


def raw(x):
    """Temanın griye çevirmediği renk: Açlık turuncu, Enerji sarı kalır (öbür değerler gibi)."""
    from kivy.graphics.context_instructions import Color as C
    return C(*hx(x))


class Card(Widget):
    """Renkli kenarlı kart (kenar kalınlığı tasarımda 3 px, koyu dış çizgi 1 px)."""
    k = NumericProperty(1.0)

    def __init__(self, fill, edge, own=False, **kw):
        super().__init__(**kw)
        with self.canvas:
            Color(*hx("1a0c04"))
            self._o = Rectangle()
            self._ec = raw(edge) if own else Color(*hx(edge))
            self._e = Rectangle()
            self._fc = raw(fill) if own else Color(*hx(fill))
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
            raw(col)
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


from game.v1036 import armor_durability   # noqa: E402  (v1.0.0.3.6 zırh barı ile ortak)


class HealthPanel(RefPanel):
    REF_W, REF_H = 1280.0, 800.0
    DW, DH = 954.0, 700.0

    def zoom44(self, z):
        from . import v1044_zoom as Z
        Z.wide(self, z, (16, 104, 922, 580))

    def __init__(self, screen, **kw):
        super().__init__(screen, **kw)
        from game.health import CONDITIONS, DERIVED, CONTAMINATION_LIMIT
        put = self.put
        g = self.game
        h = g.health
        p = g.player
        put(Box("ui_pause_frame", border=18, disp=18), (0, 0, 954, 700))
        put(text_label("Sağlık Durumu", color=hx("F4D06F"), halign="center"), (0, 20, 954, 66), 36)
        put(Box("ui_pause_inset", border=12, disp=6), (20, 100, 914, 580))        # 1.0.0.4.4: iki yanda ve altta eşit boşluk

        def section(text, y, line_x):
            put(text_label(text, color=GOLDH), (37, y, line_x - 45, 30), 21)
            put(Deco("hline"), (line_x, y + 14, 917 - line_x, 2))

        # ---- TEMEL DEĞERLER
        section("TEMEL DEĞERLER", 126, 229)
        # v1.0.0.3.6 (ek istek): mana ve zırh dayanıklılığı da burada
        arm, arm_mx = armor_durability(g)
        core = (("heart", "Sağlık", p.health, p.max_health, "7e231c", "D9534F", "d83a3a"),
                ("meat", "Açlık", p.hunger, 100, "6e3818", "E08A3C", "e8862e"),
                ("drop", "Susuzluk", p.thirst, 100, "1f4f7e", "4A90D9", "3d8ee0"),
                ("bolt", "Enerji", h.stamina, 100, "6e4c14", "E0B038", "f2c53a"),
                ("sparkle", "Mana", getattr(p, "mana", 0), getattr(p, "max_mana", 100), "2e1f5e", "8A6AE0",
                 "7b5cf0"),
                ("shield", "Zırh", arm, arm_mx, "33363c", "A8B0BC", "b8c2d0"))
        self.cards = {}
        for i, (ic, name, v, mx, fill, edge, col) in enumerate(core):
            x = 36 + i * 147.5
            c_ = put(Card(fill, edge, own=True), (x, 165, 138, 85))
            c_._wf_own_colors = True                 # 1.0.0.4.4: Açlık ve Enerji kartı kahverengi diye griye boyanıyordu
            put(Icon(ic, stat={"heart": "health", "meat": "hunger", "drop": "thirst", "bolt": "stamina",
                               "sparkle": "mana"}.get(ic)), (x + 10, 177, 24, 24))
            put(text_label(name), (x + 38, 175, 98, 30), 18)
            put(Bar(col, v / float(mx or 1) if mx else 0.0), (x + 10, 210, 118, 28))
            lb = put(text_label(("%d / %d" % (v, mx)) if mx else "Zırh yok", halign="center"),
                     (x + 10, 210, 118, 28), 15)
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
        put(text_label("Sağlık Durumu & Etkiler"), (131, 492, 400, 30), 20)
        nt = g.heal_note43() if hasattr(g, "heal_note43") else None        # 1.0.0.4.3: can neden yenilenmiyor
        if nt:
            put(text_label(nt[0], color=GREEN_T if nt[1] else SUB_W, halign="right", bold=False), (380, 492, 525, 30), 17)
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
        if hasattr(g, "adapt_rows"):                      # 1.0.0.3.9 bedensel uyarlanma (boş alt şeritte)
            self._adapt_section(section)
        if hasattr(g, "auto_eat_at"):                     # 1.0.0.3.9 otomatik yeme/içme yüzdesi (kullanıcı 17:27)
            self._auto_eat_row()
        self.btn_close = self.put_close()
        self.start_fit()

    def _auto_eat_row(self):
        """DURUM başlık çizgisinin sağında: Alet ve İhtiyaç'taki yemek/su bu yüzdenin altında kendiliğinden yenir."""
        from .pause import PButton
        put = self.put
        g = self.game
        put(Card("3e2412", "8A582C"), (586, 424, 331, 44))
        put(Icon("apple"), (596, 432, 26, 26))
        put(text_label("Otomatik ye / iç", bold=False), (628, 430, 140, 32), 17)
        self.btn_auto_minus = put(PButton("wood", "", "-", 22, 0), (772, 428, 40, 36))
        self.lbl_auto = put(text_label("%%%d" % g.auto_eat_at(), halign="center"), (814, 430, 52, 32), 19)
        self.btn_auto_plus = put(PButton("wood", "", "+", 22, 0), (868, 428, 40, 36))

        def step(d):
            v = g.set_auto_eat_at(g.auto_eat_at() + d)
            self.lbl_auto.text = "%%%d" % v
        self.btn_auto_minus.bind(on_release=lambda *_: step(-5))
        self.btn_auto_plus.bind(on_release=lambda *_: step(5))

    def _adapt_section(self, section):
        from game.v1039.adapt import ICONS, SHORT
        put = self.put
        section("BEDENSEL UYUM", 590, 233)
        self.adapt_cards = {}
        for i, (k, name, v, eff) in enumerate(self.game.adapt_rows()):
            x = 36 + i * 147.5
            on = v >= 0.995
            put(Card("2c3a1a" if on else "3e2412", "49B65A" if on else "8A582C"), (x, 626, 138, 54))
            put(Icon(ICONS[k]), (x + 8, 633, 20, 20))
            put(text_label(SHORT[k], bold=False), (x + 32, 630, 70, 24), 15)
            put(text_label("%%%d" % int(v * 100 + 0.5), color=GREEN_T if on else SUB_N, halign="right"),
                (x + 90, 630, 42, 24), 15)
            put(Bar("49B65A" if on else "E0B038", v), (x + 8, 658, 122, 14))
            self.adapt_cards[k] = eff

    def _chips(self, chips, x, y, fill, edge, col):
        for c in chips:
            w = 34 + len(c) * 9.6
            self.put(Card(fill, edge), (x, y, w, 30))
            self.put(Icon("check"), (x + 7, y + 7, 16, 16))
            self.put(text_label(c, color=col, bold=False, halign="center"), (x + 22, y + 2, w - 26, 26), 16)
            x += w + 10
