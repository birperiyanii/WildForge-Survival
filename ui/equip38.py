"""v1.0.0.3.8 Ekipman penceresi (kullanıcının onayladığı taslak: ekipman-ornek-6.png).

Orta boy pencere, envanterle aynı çerçeve, yuva ve yazı tipi. Solda 5x5 yuva (adları altta: 18 ekipman yuvası ve
7 adsız yedek), sağda küçük karakter ile değerler (savunma, hasar, hız, dirençler, kritik, set) ve Çıkar / Kuşan.
Sol üstte "Envantere dön", sağ üstte Kapat. Yuvaya dokun: seç. Kuşan: seçili yuvaya uyan çantadaki eşyalardan
birini seçtirir. Taşı: seçili yuvadakini çantaya alır."""

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from game.items import ITEMS
from .hud import SlotView, flat_button
from .panels import BasePanel

from .theme import GOLD as GOLD_TXT                       # başlık temanın kendi başlık rengi
LABEL = (0.92, 0.84, 0.66, 1)


class LookView(Widget):
    """Oyuncunun kendi karakteri: ten, saç, göz, kıyafet ve şapka seçimleriyle (Karakter ekranındaki çizim)."""

    def __init__(self, screen, **kw):
        super().__init__(**kw)
        self.screen = screen
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *a):
        from .panels5 import draw_look
        self.canvas.clear()
        s = min(self.width / 16.0, self.height / 24.0)
        if s <= 0:
            return
        s = max(1, int(s)) if s >= 1 else s
        draw_look(self.canvas, self.screen.sprites, self.screen.game.look, "down",
                  round((self.x + self.width / 2.0) - 8 * s), round((self.y + self.height / 2.0) - 12 * s), s)


class EquipmentWindow(BasePanel):
    OVER43 = True                          # 1.0.0.4.3: envanterin üstüne, ekranın tam ortasına açılır
    DW, DH = 660.0, 556.0
    SLOT, PITCH, X0, Y0, ROWP = 62, 74, 24, 62, 96

    def __init__(self, screen, **kw):
        from kivy.core.window import Window as _W
        from .theme import ui_k
        h = min(_W.height * 0.86, _W.width * 0.54 * self.DH / self.DW) * ui_k()
        kw.setdefault("pos_hint", {"center_x": 0.5, "center_y": 0.5})
        kw.setdefault("size_hint", (None, None))
        kw.setdefault("size", (h * self.DW / self.DH, h))
        super().__init__(screen, **kw)
        from game.equipment import EQUIP_SLOTS, SLOT_NAMES
        self.remove_widget(self.root_box)
        self.root_box = BoxLayout()
        self.sel = None
        self.design = FloatLayout()
        self.add_widget(self.design)
        self.items = []
        self.panes, self._z44 = [], 1.0                    # 1.0.0.4.4 Pencere içi boyutu

        def put(w, rect, fs=None):
            self.design.add_widget(w)
            self.items.append((w, rect, fs))
            return w
        self.put = put
        self.btn_back = flat_button("Envantere dön", style="wood")
        self.btn_back.bind(on_release=lambda *a: self._back())
        put(self.btn_back, (24, 16, 166, 34), 16)           # 1.0.0.4.4: yuvarlak köşeden uzak, karelerle aynı sol çizgide
        put(Label(text="[b]Ekipman[/b]", markup=True, color=GOLD_TXT, halign="center", valign="middle"),
            (230, 11, 200, 44), 26)
        from ui.sidepanel import close_button
        self.btn_close = close_button(self.dismiss)
        put(self.btn_close, (604, 11, 44, 44))
        self.slots = {}
        from game.equipment import EXTRA_SPARES
        order = ("head", "chest", "hands", "legs", "feet", "offhand", "cape", "belt", "neck", "wrist",
                 "ring1", "ring2", "charm", "brooch", "accessory", "bag", "sleepbag", "spare1") + EXTRA_SPARES
        order = tuple(k for k in order if k in EQUIP_SLOTS)        # onaylı taslaktaki sıra
        gs = []
        for i, k in enumerate(order[:25]):
            r, c = divmod(i, 5)
            sv = SlotView(screen.sprites)
            sv.eq = k
            sv.bind(on_release=lambda w: self._tap(w.eq))
            y = self.Y0 + r * self.ROWP
            put(sv, (self.X0 + c * self.PITCH, y, self.SLOT, self.SLOT))
            lb = put(Label(text=SLOT_NAMES.get(k, ""), color=LABEL, halign="center", valign="middle", shorten=True,
                      shorten_from="right"), (self.X0 + c * self.PITCH - 6, y + self.SLOT + 2, self.SLOT + 12, 20), 13)
            gs.append([(sv, (6, 0, 62, 62), None), (lb, (0, 64, 74, 20), 13)])
            self.slots[k] = sv
        self.preview = put(LookView(screen), (411, 62, 220, 168))          # 1.0.0.4: oyuncunun kendi görünümü
        self.stat_lbls = []
        for j in range(8):
            a = put(Label(text="", color=LABEL, halign="left", valign="middle", bold=True), (402, 238 + j * 29, 140, 26), 14)
            b = put(Label(text="", color=(0.55, 0.85, 0.45, 1), halign="right", valign="middle", bold=True),
                    (540, 238 + j * 29, 100, 26), 14)
            self.stat_lbls.append((a, b))
        self.btn_off = flat_button("Taşı", style="wood")            # 1.0.0.4.4 (kullanıcı): seçili ekipman çantaya döner
        self.btn_off.bind(on_release=lambda *a: self._unequip())
        put(self.btn_off, (402, 486, 114, 42), 17)
        self.btn_on = flat_button("Kuşan")
        self.btn_on.bind(on_release=lambda *a: self._equip_menu())
        put(self.btn_on, (526, 486, 114, 42), 17)
        self.status = Label(text="", markup=True)
        from . import v1044_zoom as Z
        z = Z.zk()
        if z != 1.0:
            self._z44 = z
            y = Z.feet(self, (self.btn_off, self.btn_on), 532, z)
            Z.wide(self, z, (398, 234, 246, y - 6 - 234 + 200))
            Z.move(self, self.panes[0], (398, 234, 252, y - 6 - 234))
            pn = Z.pane(self, (14, 58, 380, 484))
            Z.drop(self, [w for g in gs for w, _, _ in g])
            Z.cells(self, pn, gs, (74, 96), 374, 4, z, 5, edge=(10, 366))
        self.design.bind(pos=self._fit, size=self._fit)
        Clock.schedule_once(self._fit, 0)
        self.refresh()

    def _fit(self, *a):
        d = self.design
        if d.width < 10:
            return
        k = min(d.width / self.DW, d.height / self.DH)
        ox = d.x + (d.width - self.DW * k) / 2
        oy = d.y + (d.height - self.DH * k) / 2
        ts = 1.0
        try:
            ts = self.screen.app.settings.get("text_scale", 1.0)
        except Exception:
            pass
        for w, (x, y, ww, hh), fs in self.items:
            w.size_hint = (None, None)
            w.size = (ww * k, hh * k)
            w.pos = (ox + x * k, oy + (self.DH - y - hh) * k)
            if fs and hasattr(w, "font_size"):
                w.font_size = fs * k * ts
            if isinstance(w, Label):
                w.text_size = w.size
                from kivy.uix.button import Button
                if isinstance(w, Button):
                    w.halign, w.valign = "center", "middle"
        if self._z44 != 1.0:
            from . import v1044_zoom as Z
            Z.lay(self, k, ts)

    # ------------------------------------------------------------------ işlemler
    def _back(self):
        from .panels import InventoryPanel
        scr = self.screen
        if getattr(self, "under43", None) is not None:
            return self.dismiss()
        scr.open_panel(InventoryPanel(scr))

    def _tap(self, k):
        u = getattr(self, "under43", None)                 # 1.0.0.4.3: envanterde seçili eşya bu yuvaya kuşanılır
        i = getattr(u, "sel", None)
        if i is not None and self.game.inventory.slots[i]:
            it = self.game.inventory.slots[i][0]
            if self.game.equip_slot_for(it, k) is None:
                self.game.msg("%s bu yuvaya takılamaz." % ITEMS[it]["name"], 1.8)
            else:
                self.game.equip(i, k)
            u.sel = None
            u.refresh()
            return self.refresh()
        self.sel = None if self.sel == k else k
        self.refresh()

    def _unequip(self):
        g = self.game
        if self.sel and g.equipment.get(self.sel):
            g.unequip(self.sel)
        elif self.sel:
            g.msg("Bu yuva zaten boş.", 1.5)
        else:
            g.msg("Önce bir ekipman yuvasına dokun.", 1.8)
        self.refresh()

    def candidates(self, k):
        g = self.game
        out = []
        for i, s in enumerate(g.inventory.slots):
            if s and g.equip_slot_for(s[0], k) is not None:
                out.append(i)
        return out

    def _holds(self):
        """1.0.0.4.3: seçili yuvadaki kesenin ya da Gizli Cepli pantolonun başvurusu (-1, -2)."""
        ref = {"bag": -1, "legs": -2}.get(self.sel)
        if ref is None:
            return None
        from game.v1043.slots43 import bag_slot
        return ref if bag_slot(self.game, ref) else None

    def _equip_menu(self):
        g = self.game
        ref = self._holds()
        if ref is not None:
            from .v1043_inv import KesePanel
            return self.screen.open_over(KesePanel(self.screen, ref))
        k = self.sel
        if not k:
            g.msg("Önce kuşanacağın yuvaya dokun.", 1.8)
            return
        cands = self.candidates(k)
        if not cands:
            g.msg("Çantada bu yuvaya uyan eşya yok.", 2)
            return
        if len(cands) == 1:
            g.equip(cands[0], k)
            self.refresh()
            return
        from .hud import PANEL_BORDER
        from .sidepanel import title_row
        from .sprites import ui_path
        m = ModalView(size_hint=(0.42, 0.6), auto_dismiss=True, background=ui_path("ui_panel_wood"),
                      border=PANEL_BORDER, background_color=(1, 1, 1, 1), overlay_color=(0, 0, 0, 0.45))
        box = BoxLayout(orientation="vertical", padding=(dp(18), dp(12), dp(18), dp(14)), spacing=dp(6))
        box.add_widget(title_row("Ne kuşanılsın?", m.dismiss, 18))
        sv = ScrollView()
        gl = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        gl.bind(minimum_height=gl.setter("height"))
        for i in cands:
            it = g.inventory.slots[i][0]
            b = flat_button(ITEMS[it]["name"], style="wood", size_hint_y=None, height=dp(44))
            b.bind(on_release=lambda w, ii=i: (g.equip(ii, k), m.dismiss(), self.refresh()))
            gl.add_widget(b)
        sv.add_widget(gl)
        box.add_widget(sv)
        m.add_widget(box)
        self.chooser = m
        m.open()

    def refresh(self):
        g = self.game
        for k, sv in self.slots.items():
            sv.set(g.equipment.get(k), selected=(k == self.sel))
        self.btn_on.text = "Aç" if self._holds() is not None else "Kuşan"
        st = g.attack_stats()
        sets = ""
        try:
            sets = ", ".join(n for n, _ in g.active_sets()) if hasattr(g, "active_sets") else ""
        except Exception:
            sets = ""
        spd = 100
        try:
            spd = int(round(g.health.effects.get("speed", 1.0) * (1 + g.move_bonus()) * 100))
        except Exception:
            pass
        rows = (("Savunma", "%.1f" % g.defense()), ("Hasar", "%.0f" % st["damage"]), ("Hız", "%%%d" % spd),
                ("Sıcak dir.", "%%%d" % (g.resist("res_heat") * 100)),
                ("Soğuk dir.", "%%%d" % (g.resist("res_cold") * 100)),
                ("Zehir dir.", "%%%d" % (g.resist("res_poison") * 100)),
                ("Kritik", "%%%d" % (st["crit"] * 100)), ("Set", sets or "Yok"))
        for (a, b), (n, v) in zip(self.stat_lbls, rows):
            a.text, b.text = n, v
