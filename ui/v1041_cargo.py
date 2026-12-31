"""1.0.0.4.1 Yük Platformu ve Yük Vagonu pencereleri (game/v1041/cargo.py).

Depo penceresi araçlarla aynı düzende (solda Çanta, sağda Depo; eşyaya dokununca öbür tarafa geçer). Altta: Cevher
Yükle, yakında vagon/platform varsa aktarma, platformda Kat Seç. Kat penceresi asansörle aynı tasarımda."""

from game.v1041.cargo import PLATFORM, SLOTS, load_frac
from .pause import RefPanel, Box, PButton, text_label, GOLD
from .v1037_vehicles import VehiclePanel
from .v1044_zoom import based

SOFT = (0.93, 0.82, 0.62, 1)


class CargoPanel(VehiclePanel):
    BTN_W = 132

    @based
    def __init__(self, screen, obj, **kw):
        self.cargo = obj
        from game.items import ITEMS
        from game.world import STORAGE
        self.spec = {"name": ITEMS[obj["kind"]]["name"], "fuel": False, "store": STORAGE[obj["kind"]]}
        super().__init__(screen, **kw)
        g = self.game
        g.open_chest = obj
        self.bind(on_dismiss=lambda *a: (g.close_ui() if g.is_client else setattr(g, "open_chest", None)))
        if g.is_client:                                  # misafir: depo Host'tan gelince yenilenir
            from kivy.clock import Clock
            ev = Clock.schedule_interval(lambda dt: self.refresh(), 0.4)
            self.bind(on_dismiss=lambda *a: ev.cancel())

    @based
    def _fit(self, *a):
        super()._fit(*a)
        bs = list(self.btns.values())
        from kivy.metrics import dp
        w = (self.width - dp(32) - dp(10) * (len(bs) + 1)) / max(1, len(bs))      # düğmeler pencereye sığar
        for b in bs:
            b.width = min(dp(self.BTN_W), w)

    def _store_obj(self):
        return self.cargo

    def _buttons(self, btns):
        g = self.game
        if getattr(g, "ride", None) and self.cargo["kind"] != PLATFORM:       # 1.0.0.4.3: binilen araçta
            self.BTN_W = 100
            out = [("Çantayı Aç", "wood", self._open_bag), ("Yükle", "green", self._load)]
            if self.cargo["kind"] != "minecart" and g.cargo_link(self.cargo) is not None:
                out.append(("Platforma Aktar", "wood", self._move))
            boxes = [g.ride["oid"]] + list(g.ride.get("cars") or ())
            for i, oid in enumerate(boxes):
                if oid != self.cargo["id"]:
                    out.append(("Araç" if i == 0 else "Vagon %d" % i, "wood", lambda i=i: self._box(i - 1)))
            out.append(("İn", "green", lambda: self._ride_do("ride_leave")))
            if self.cargo["id"] == boxes[0]:
                out.append(("Topla", "red", lambda: self._ride_do("ride_pick")))
            return out
        out = [("Cevher Yükle", "green", self._load)]
        if self.game.cargo_link(self.cargo) is not None:
            out.append(("Vagonu Boşalt" if self.cargo["kind"] == PLATFORM else "Platforma Aktar", "wood", self._move))
        if self.cargo["kind"] == PLATFORM:
            out.append(("Kat Seç", "wood", self._floors))
        return out

    def _store(self, inv):
        g = self.game
        g.open_chest = self.cargo
        g.store_chest(self.cargo, inv)

    def _box(self, i):
        scr, g = self.screen, self.game
        self.dismiss()
        g.do43("ride_box", i)

    def _ride_do(self, name):
        g = self.game
        self.dismiss()
        g.do43(name)

    def _load(self):
        self.game.cargo_load(self.cargo)
        self.refresh()

    def _move(self):
        self.game.cargo_move(self.cargo)
        self.refresh()

    def _floors(self):
        scr, o = self.screen, self.cargo
        scr.open_panel(CargoLiftPanel(scr, o))

    def refresh(self):
        g = self.game
        o = g.world.objects.get(self.cargo["id"])
        if o is None:                                    # yıkıldı
            self.dismiss()
            return
        self.cargo = self.o = o
        for s in self.pslots:
            s.set(g.inventory.slots[s.index])
        inv = self._inv()
        for s in self.sslots:
            s.set(inv.slots[s.index])


class CargoLiftPanel(RefPanel):
    """Yükün gideceği kat: her satırda Yükü Gönder ve Birlikte Git."""
    from .pause import _all44 as zoom44
    REF_W, REF_H = 1344.0, 756.0

    def __init__(self, screen, obj, **kw):
        from game.underground import DEPTH_NAMES
        g = screen.game
        self.obj = obj
        floors = [d for d in g.elevator_floors() if d != g.depth]
        n = max(1, len(floors))
        self.DW, self.DH = 860.0, 150.0 + n * 70 + 40
        super().__init__(screen, **kw)
        put = self.put
        put(Box("ui_pause_frame", border=18, disp=18), (0, 24, 860, self.DH - 24))
        put(Box("ui_pause_banner", border=15, disp=12), (250, 0, 360, 70))
        put(text_label("Yük Platformu", color=GOLD, halign="center"), (250, 0, 360, 70), 32)
        k = int(round(load_frac(obj) * SLOTS[PLATFORM]))
        put(text_label("Yük: %d / %d yuva" % (k, SLOTS[PLATFORM]) if floors else
                       "Başka katman yok: önce bir mağaradan aşağı in.", color=SOFT, halign="center", bold=False),
            (40, 88, 780, 34), 20)
        self.btns = {}
        for i, d in enumerate(floors):
            y = 134 + i * 70
            put(text_label("Yüzey" if d == 0 else "%d. Katman · %s" % (d, DEPTH_NAMES[d]), color=GOLD),
                (48, y, 330, 60), 22)
            a = put(PButton("wood", None, "Yükü Gönder", 20, 26), (390, y, 208, 60))
            a.opacity = 1.0 if k else 0.55
            a.bind(on_release=lambda btn, dd=d: self._go(dd, False))
            b = put(PButton("green", None, "Birlikte Git", 20, 26), (608, y, 208, 60))
            b.bind(on_release=lambda btn, dd=d: self._go(dd, True))
            self.btns[d] = (a, b)
        self.put_close(size=50, margin=10)
        self.start_fit()

    def _go(self, d, ride):
        g = self.game
        self.dismiss()
        g.cargo_send(g.world.objects.get(self.obj["id"], self.obj), d, ride)
