"""1.0.0.4 Işınlanma İstasyonu penceresi (game/v1040/teleport.py): solda istasyonun adı, enerjisi ve yakıtlar, sağda
gidilecek istasyonlar. Asansör ve Vinç pencereleriyle aynı ahşap tasarım."""
from kivy.graphics import Color, Rectangle
from kivy.uix.widget import Widget

from .pause import RefPanel, Box, PButton, text_label, GOLD

SOFT = (0.93, 0.82, 0.62, 1)
PER = 5
DIRS = ("doğu", "kuzeydoğu", "kuzey", "kuzeybatı", "batı", "güneybatı", "güney", "güneydoğu")


class EnergyBar(Widget):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.v = 0.0
        with self.canvas:
            Color(0.12, 0.08, 0.1, 1)
            self.a = Rectangle()
            Color(0.24, 0.17, 0.28, 1)
            self.b = Rectangle()
            Color(0.68, 0.4, 1.0, 1)
            self.c = Rectangle()
            Color(0.88, 0.72, 1.0, 1)
            self.d = Rectangle()
        self.bind(pos=self._u, size=self._u)

    def set(self, v):
        self.v = max(0.0, min(1.0, v))
        self._u()

    def _u(self, *a):
        x, y, w, h = self.x, self.y, self.width, self.height
        k = max(1.0, h / 9.0)
        self.a.pos, self.a.size = (x, y), (w, h)
        self.b.pos, self.b.size = (x + k, y + k), (w - 2 * k, h - 2 * k)
        self.c.pos, self.c.size = (x + k, y + k), ((w - 2 * k) * self.v, h - 2 * k)
        self.d.pos, self.d.size = (x + k, y + h - 3 * k), ((w - 2 * k) * self.v, k)


class ItemIcon(Widget):
    def __init__(self, tex, **kw):
        super().__init__(**kw)
        with self.canvas:
            Color(1, 1, 1, 1)
            self.r = Rectangle(texture=tex)
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        self.r.pos, self.r.size = self.pos, self.size


class TeleportPanel(RefPanel):
    REF_W, REF_H = 1344.0, 756.0

    def zoom44(self, z):
        from . import v1044_zoom as Z
        Z.wide(self, z, (38, 84, 318, 474))
        Z.wide(self, z, (366, 84, 504, 474))

    def __init__(self, screen, obj, **kw):
        from game.items import ITEMS
        from game.v1040.teleport import FUEL
        self.DW, self.DH = 900.0, 580.0
        super().__init__(screen, **kw)
        put, g = self.put, screen.game
        self.obj = obj
        self.page = 0
        put(Box("ui_pause_frame", border=18, disp=18), (0, 24, 900, self.DH - 24))
        put(Box("ui_pause_banner", border=15, disp=12), (270, 0, 360, 70))
        put(text_label("Işınlanma İstasyonu", color=GOLD, halign="center"), (270, 0, 360, 70), 28)
        self.name_l = put(text_label("", color=GOLD), (44, 88, 230, 40), 26)
        self.btn_name = put(PButton("wood", "pencil", "Adını Değiştir", 18, 24), (44, 132, 300, 50))
        self.btn_name.bind(on_release=lambda *a: self._rename())
        self.en_l = put(text_label("", color=SOFT, bold=False), (44, 190, 300, 30), 20)
        self.bar = put(EnergyBar(), (44, 222, 300, 24))
        self.fuel = {}
        sp = screen.app.sprites
        for i, (it, e) in enumerate(FUEL.items()):
            b = put(PButton("wood", None, "", 18, 24, align="left"), (44, 256 + i * 52, 300, 47))
            b.bind(on_release=lambda btn, ii=it: self._fill(ii))
            put(ItemIcon(sp.icon(it)), (54, 261 + i * 52, 36, 36))
            self.fuel[it] = (b, ITEMS[it]["name"], e)
        self.rows = []
        for i in range(PER):
            b = put(PButton("green", "pin", "", 20, 28, align="left"), (374, 92 + i * 74, 484, 64))
            b.bind(on_release=lambda btn, ii=i: self._go(ii))
            self.rows.append(b)
        self.empty = put(text_label("", color=SOFT, halign="center", bold=False), (384, 150, 464, 160), 22)
        self.btn_prev = put(PButton("wood", None, "Önceki", 18, 24, align="center"), (374, 470, 150, 50))
        self.btn_next = put(PButton("wood", None, "Sonraki", 18, 24, align="center"), (708, 470, 150, 50))
        self.page_l = put(text_label("", color=SOFT, halign="center"), (534, 470, 164, 50), 20)
        self.btn_prev.bind(on_release=lambda *a: self._turn(-1))
        self.btn_next.bind(on_release=lambda *a: self._turn(1))
        self.put_close(size=50, margin=10)
        self.start_fit()
        g.tp_setup(obj) if not g.is_client else None
        self.refresh()
        if g.is_client:                                 # misafir: liste ve enerji Host'tan gelince yenilenir
            from kivy.clock import Clock
            ev = Clock.schedule_interval(lambda dt: self.refresh(), 0.4)
            self.bind(on_dismiss=lambda *a: ev.cancel())

    def refresh(self):
        g = self.game
        self.obj = g.world.objects.get(self.obj["id"], self.obj)
        d = self.obj.get("data", {})
        e = int(d.get("e", 0))
        free = g.tp_free()
        self.name_l.text = str(d.get("tp", "İstasyon"))
        self.en_l.text = "Enerji: sınırsız" if free else "Enerji: %d / 100" % e
        self.bar.set(1.0 if free else e / 100.0)
        for it, (b, nm, en) in self.fuel.items():
            n = g.inventory.count(it)
            b.text = b.lbl.text = "         %s +%d  (%d)" % (nm, en, n)
            b.opacity = 1.0 if n and e < 100 and not free else 0.55
        self.data = g.tp_rows(self.obj)
        pages = max(1, (len(self.data) + PER - 1) // PER)
        self.page = min(self.page, pages - 1)
        for i, b in enumerate(self.rows):
            k = self.page * PER + i
            on = k < len(self.data)
            b.opacity, b.disabled = (1.0 if on else 0.0), not on
            if on:
                key, nm, dep, dist, ang, c = self.data[k]
                where = "%s · %d karo %s" % ("Yüzey" if dep == 0 else "%d. kat" % dep, dist, DIRS[int((ang + 22.5) // 45) % 8])
                b.text = b.lbl.text = "%s  ·  %s  ·  %s" % (nm, where, "bedava" if free else "%d enerji" % c)
                if not free and e < c:
                    b.opacity = 0.6
        self.empty.text = "" if self.data else "Ağda başka istasyon yok.\nBaşka bir yere bir istasyon daha kur."
        many = pages > 1
        for b in (self.btn_prev, self.btn_next):
            b.opacity, b.disabled = (1.0 if many else 0.0), not many
        self.page_l.text = "%d / %d" % (self.page + 1, pages) if many else ""

    def _turn(self, d):
        pages = max(1, (len(self.data) + PER - 1) // PER)
        self.page = (self.page + d) % pages
        self.refresh()

    def _fill(self, it):
        self.game.tp_fill(self.obj, it, 1)
        self.refresh()

    def _go(self, i):
        k = self.page * PER + i
        if k < len(self.data) and self.game.tp_go(self.obj, self.data[k][0]):
            self.dismiss()
        else:
            self.refresh()

    def _rename(self):
        from .v1040_nameask import NameAsk
        NameAsk("İstasyonun adı", self.name_l.text, self._renamed).open()

    def _renamed(self, name):
        self.game.tp_rename(self.obj, name)
        self.refresh()
