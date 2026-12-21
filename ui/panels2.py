"""0.0.6 Beta pencereleri: harita, keşif günlüğü/koleksiyon, ayarlar."""

from kivy.graphics import Color, Rectangle
from kivy.graphics.texture import Texture
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.modalview import ModalView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.slider import Slider
from kivy.uix.widget import Widget

from game.biomes import BIOMES
from game.config import TILE
from game.entities import SPECS
from game.items import ITEMS, CATEGORY_NAMES, CATEGORY_ORDER
from .hud import flat_button, TEXT_LIGHT
from .panels import BasePanel, title_label
from .pause import RefPanel
from .sprites import MAP_COLORS, ui_path

MAP_STEP = 2          # haritada 2×2 karo = 1 piksel (v0.3.2: daha ayrıntılı)
MAP_PX = 16 // MAP_STEP


def chunk_map_pixels(world, cx, cy):
    """Bir chunk'ın harita pikselleri (alttan üste RGBA)."""
    out = bytearray()
    for ly in range(MAP_PX):
        for lx in range(MAP_PX):
            t = world.tile_at(cx * 16 + lx * MAP_STEP + 2, cy * 16 + ly * MAP_STEP + 2)
            r, g, b = MAP_COLORS.get(t, (80, 80, 80))
            out += bytes((r, g, b, 255))
    return bytes(out)


MARKER_COLORS = {"cave_entrance": (0.75, 0.55, 0.3, 1), "cave_hole": (0.55, 0.4, 0.8, 1), "cave_up": (0.6, 0.85, 0.5, 1),
                 "ore": (0.4, 0.9, 1, 1), "chest": (1, 0.85, 0.3, 1), "secret": (1, 0.5, 0.9, 1),
                 "custom": (1, 1, 1, 1)}
CUSTOM_MARKER_COLORS = ((1.0, 1.0, 1.0, 1), (1.0, 0.3, 0.25, 1), (0.3, 0.75, 1.0, 1),
                        (0.35, 0.95, 0.45, 1), (1.0, 0.75, 0.2, 1), (0.85, 0.45, 1.0, 1))


MARKER_ICONS = ("flag", "house", "pin", "chest", "cave", "skull", "heart", "sparkle", "pickaxe", "fish")


class MarkerEditPopup(ModalView):
    """v1.0.0.3.4: haritadaki işarete ad, renk ve simge verilir."""

    def __init__(self, marker, on_done, **kw):
        from ui.theme import IconButton, title
        from kivy.uix.textinput import TextInput
        from ui.sidepanel import close_button
        super().__init__(size_hint=(None, None), size=(dp(560), dp(330)), auto_dismiss=False,
                         background=ui_path("ui_panel_wood"), border=(24, 24, 24, 24), **kw)
        self.marker, self.on_done = marker, on_done
        box = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(8))
        head = BoxLayout(size_hint_y=None, height=dp(46))
        head.add_widget(title("İşareti Düzenle", 20))
        head.add_widget(close_button(self._save))
        box.add_widget(head)
        self.name_in = TextInput(text=marker.get("label", ""), multiline=False, size_hint_y=None, height=dp(42),
                                 font_size=sp(16), background_normal=ui_path("ui_input"),
                                 background_active=ui_path("ui_input"), foreground_color=(1, 0.95, 0.85, 1))
        box.add_widget(self.name_in)
        crow = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
        self.col_btns = []
        for i, c in enumerate(CUSTOM_MARKER_COLORS):
            b = Button(background_normal="", background_color=c, text="✓" if list(c) == list(marker.get("color", ()))
                       else "", color=(0, 0, 0, 1), bold=True)
            b.bind(on_release=lambda btn, cc=c: self._color(cc))
            crow.add_widget(b)
            self.col_btns.append((b, c))
        box.add_widget(crow)
        grid = GridLayout(cols=5, spacing=dp(6), size_hint_y=None, height=dp(100))
        self.ic_btns = {}
        for ic in MARKER_ICONS:
            b = IconButton(ic, "", kind="green" if marker.get("icon") == ic else "wood")
            b.set_show("icon")
            b.bind(on_release=lambda btn, ii=ic: self._icon(ii))
            grid.add_widget(b)
            self.ic_btns[ic] = b
        box.add_widget(grid)
        ok = IconButton("check", "Kaydet", kind="green", size_hint_y=None, height=dp(46))
        ok.bind(on_release=lambda *a: self._save())
        box.add_widget(ok)
        self.add_widget(box)

    def _color(self, c):
        self.marker["color"] = list(c)
        for b, cc in self.col_btns:
            b.text = "✓" if cc == c else ""

    def _icon(self, ic):
        self.marker["icon"] = ic
        for k, b in self.ic_btns.items():
            b.restyle("green" if k == ic else "wood")

    def _save(self):
        name = "".join(ch for ch in self.name_in.text if ch.isprintable()).strip()[:24]
        if name:
            self.marker["label"] = name
        self.dismiss()
        self.on_done()


class MapView(Widget):
    """Kaydırılabilir, yakınlaştırılabilir harita yüzeyi. Dokunuş: sürükle = kaydır, dokun = işaret koy/sil."""

    def __init__(self, panel, **kw):
        super().__init__(**kw)
        self.panel = panel
        self._t = None

    def on_touch_down(self, t):
        if not self.collide_point(*t.pos):
            return False
        self._t = (t.uid, t.x, t.y, t.x, t.y, False)
        t.grab(self)
        return True

    def on_touch_move(self, t):
        if self._t and t.uid == self._t[0]:
            uid, x0, y0, lx, ly, moved = self._t
            if moved or abs(t.x - x0) + abs(t.y - y0) > dp(8):
                self.panel.pan(t.x - lx, t.y - ly)
                moved = True
            self._t = (uid, x0, y0, t.x, t.y, moved)
            return True
        return False

    def on_touch_up(self, t):
        if self._t and t.uid == self._t[0]:
            if t.grab_current is self:
                t.ungrab(self)
            moved = self._t[5]
            self._t = None
            if not moved:
                self.panel.tap(t.x, t.y)
            return True
        return False


class Swatch(Widget):
    """Lejant işareti: kare ya da üçgen (koyu kenarlı)."""

    def __init__(self, col, tri=False, **kw):
        super().__init__(**kw)
        self.col, self.tri = col, tri
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        from kivy.graphics import Triangle
        self.canvas.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        with self.canvas:
            if self.tri:
                Color(0, 0, 0, 1)
                Triangle(points=(x + w / 2.0, y + h, x, y, x + w, y))
                Color(*self.col)
                Triangle(points=(x + w / 2.0, y + h * 0.78, x + w * 0.2, y + h * 0.12, x + w * 0.8, y + h * 0.12))
            else:
                Color(0, 0, 0, 1)
                Rectangle(pos=(x, y), size=(w, h))
                Color(*self.col)
                Rectangle(pos=(x + w * 0.14, y + h * 0.14), size=(w * 0.72, h * 0.72))


class Compass(Widget):
    """Pusula gülü (referans görsel 5): dört uçlu yıldız, kuzey ucu kırmızı."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        from kivy.graphics import Triangle, Line
        self.canvas.clear()
        cx, cy = self.center
        r = min(self.width, self.height) / 2.0
        with self.canvas:
            Color(0.1, 0.05, 0.02, 1)
            Line(circle=(cx, cy, r * 0.62), width=max(1.0, r * 0.06))
            Color(0.85, 0.62, 0.3, 1)
            Line(circle=(cx, cy, r * 0.58), width=max(1.0, r * 0.03))
            q = r * 0.22
            for (dx, dy), col in (((0, 1), (0.88, 0.25, 0.2, 1)), ((0, -1), (0.9, 0.75, 0.5, 1)),
                                  ((1, 0), (0.9, 0.75, 0.5, 1)), ((-1, 0), (0.9, 0.75, 0.5, 1))):
                tip = (cx + dx * r, cy + dy * r)
                a1 = (cx - dy * q, cy + dx * q)
                a2 = (cx + dy * q, cy - dx * q)
                Color(0.1, 0.05, 0.02, 1)
                Triangle(points=(tip[0], tip[1], a1[0], a1[1], a2[0], a2[1]))
                Color(*col)
                Triangle(points=(tip[0] - dx * r * 0.08, tip[1] - dy * r * 0.08, cx, cy, a1[0], a1[1]))
                Color(col[0] * 0.7, col[1] * 0.7, col[2] * 0.7, 1)
                Triangle(points=(tip[0] - dx * r * 0.08, tip[1] - dy * r * 0.08, cx, cy, a2[0], a2[1]))
            Color(0.95, 0.8, 0.45, 1)
            Rectangle(pos=(cx - q * 0.35, cy - q * 0.35), size=(q * 0.7, q * 0.7))


class MapPanel(RefPanel):
    """v0.5.1 harita — referans görsel 5 (1280×800) birebir. Tasarım alanı: çerçeve x 35…1245, y 15…770
    (başlık bandı dahil) → 1210×755. İşlevler v0.3.2'den: oyuncu oku, diğer oyuncu, adlı işaretler,
    yakınlaştırma, kaydırma, işaret koy/sil, yüzey ve keşfedilen yeraltı katmanları."""
    ZOOMS = (1.0, 2.0, 3.0, 4.0, 6.0, 8.0)          # ekran dp / harita pikseli
    REF_W, REF_H = 1280.0, 800.0
    DW, DH = 1210.0, 755.0

    def __init__(self, screen, **kw):
        super().__init__(screen, **kw)
        from .pause import Box, Icon, PButton, text_label, Deco
        put = self.put
        g = self.game
        put(Box("ui_pause_frame", border=18, disp=18), (0, 23, 1210, 732))
        put(Deco("tip_l"), (403, 17, 30, 36))
        put(Deco("tip_r"), (777, 17, 30, 36))
        put(Box("ui_pause_banner", border=15, disp=12), (430, 0, 350, 70))
        self.title = put(text_label("Harita", color=(0.96, 0.82, 0.44, 1), halign="center"), (430, 4, 350, 50), 34)
        put(Box("ui_pause_inset", border=12, disp=5), (462, 52, 286, 31))
        put(Icon("compass"), (472, 59, 17, 17))
        self.sub_lbl = put(text_label("", halign="center", bold=False), (492, 53, 250, 29), 15)
        put(Icon("pin"), (25, 99, 22, 22))
        self.pos_lbl = put(text_label(""), (52, 96, 190, 28), 19)
        put(Icon("needle"), (233, 99, 22, 22))
        self.dir_lbl = put(text_label(""), (262, 96, 220, 28), 19)
        self.ctrl_lbl = put(text_label("", halign="right"), (520, 96, 667, 28), 19)
        self.status = self.ctrl_lbl
        put(Box("ui_pause_inset", border=12, disp=6), (25, 133, 1162, 494))
        self.view = put(MapView(self), (29, 137, 1154, 486))
        self.coord_lbl = put(text_label("", color=(0.85, 0.8, 0.7, 1), bold=False), (40, 594, 220, 24), 16)
        put(Compass(), (1072, 150, 84, 84))
        for t, xy in (("K", (1105, 132)), ("B", (1050, 182)), ("D", (1160, 182)), ("G", (1105, 232))):
            put(text_label(t, color=(0.96, 0.86, 0.62, 1), halign="center"), (xy[0], xy[1], 18, 20), 16)
        put(Box("ui_pause_inset", border=12, disp=5), (1040, 285, 128, 252))
        put(text_label("Hızlı İşaretler", color=(0.91, 0.72, 0.29, 1), halign="center"), (1040, 292, 128, 26), 16)
        put(Deco("hline"), (1050, 320, 108, 2))
        self.quick = {}
        for i, (ic, name, kind) in enumerate((("bed", "Yatak", "bed"), ("cave", "Mağara", "cave_entrance"),
                                              ("chest", "Sandık", "chest"), ("house", "Yapı", "build"),
                                              ("warn", "Tehlike", "cave_hole"), ("sprout", "Kaynak", "ore"))):
            y = 327 + i * 34
            b = put(PButton("wood", "", name, 1, 0, show_text=False), (1046, y, 116, 30))
            b.opacity = 0                       # görselde satırlar düz yazı: dokunma alanı görünmez
            b.bind(on_release=lambda btn, k=kind, n=name: self._goto(k, n))
            self.quick[name] = b
            put(Icon(ic), (1052, y + 5, 20, 20))
            put(text_label(name, bold=False), (1080, y, 84, 30), 16)
        zi = put(PButton("wood", "zoomin", "+", 1, 24, show_text=False), (1086, 580, 36, 36))
        zi.bind(on_release=lambda *a: self.zoom_step(1))
        zo = put(PButton("wood", "zoomout", "−", 1, 24, show_text=False), (1128, 580, 36, 36))
        zo.bind(on_release=lambda *a: self.zoom_step(-1))
        xs = (23, 191, 359, 527, 695, 863, 1031)
        self.btn_layer = put(PButton("green", "globe2", "Yüzey", 19, 26), (xs[0], 645, 157, 53))
        self.btn_layer.bind(on_release=lambda *a: self._next_layer())
        self.layer_btns = {}
        self.btn_zoom_out = put(PButton("wood", "", "−  Yakınlaştır  −", 19, 0), (xs[1], 645, 157, 53))
        self.btn_zoom_out.bind(on_release=lambda *a: self.zoom_step(-1))
        self.btn_zoom_in = put(PButton("wood", "", "+  Yakınlaştır  +", 19, 0), (xs[2], 645, 157, 53))
        self.btn_zoom_in.bind(on_release=lambda *a: self.zoom_step(1))
        me = put(PButton("wood", "target", "Beni Göster", 19, 24), (xs[3], 645, 157, 53))
        me.bind(on_release=lambda *a: self.center_me())
        self.btn_mark = put(PButton("green", "flag", "İşaret Koy", 19, 26), (xs[4], 645, 157, 53))
        self.marker_color_index = 0
        self.btn_mark.bind(on_release=lambda *a: self._mark_button())
        self.btn_erase = put(PButton("wood", "eraser", "İşaret Sil", 19, 26), (xs[5], 645, 157, 53))
        self.btn_erase.bind(on_release=lambda *a: self.set_mode("erase"))
        if self.game.rules.get("creative") and not getattr(self.game, "is_client", False):
            self.btn_tp = put(PButton("blue", "dash", "Işınlan", 19, 26), (xs[6], 645, 157, 53))
            self.btn_tp.bind(on_release=lambda *a: self.set_mode("tp"))   # v1.0.0.3.4 Yaratıcı ışınlanma
        self.put_close()
        # lejant: renkli işaret + ad, aralarında nokta (görseldeki sıra ve renkler)
        items = (((0.91, 0.35, 0.31, 1), "Sen", True), ((0.96, 0.75, 0.3, 1), "Arkadaşın", True),
                 ((1, 0.82, 0.25, 1), "Başlangıç", False), ((0.38, 0.69, 1, 1), "Yatak", False),
                 ((0.62, 0.5, 0.36, 1), "Mağara Girişi", False), ((0.55, 0.4, 0.8, 1), "Çukur", False),
                 ((0.62, 0.66, 0.7, 1), "Cevher", False), ((0.94, 0.6, 0.25, 1), "Sandık", False),
                 ((1, 0.4, 0.7, 1), "Senin İşaretin", False), ((0.85, 0.72, 0.45, 1), "Yapı", False))
        cw = 9.4                                       # okunur boyut (referanstaki gibi)
        widths = [14 + 6 + len(n) * cw for _, n, _ in items]
        sep = 20
        total = sum(widths) + sep * (len(items) - 1)
        x = 25 + max(0, (1162 - total) / 2.0)
        for i, ((col, name, tri), w) in enumerate(zip(items, widths)):
            put(Swatch(col, tri), (x, 731, 13, 13))
            put(text_label(name, color=(0.91, 0.84, 0.71, 1), bold=False), (x + 19, 722, w - 17, 30), 18)
            x += w
            if i < len(items) - 1:
                put(text_label("•", color=(0.91, 0.84, 0.71, 1), halign="center"), (x, 722, sep, 30), 18)
                x += sep
        self.mode = None
        self.zi = 2
        self.cx = self.cy = None
        self._labels = {}
        self.view.bind(pos=self._draw, size=self._draw)
        self.start_fit()
        self._build(g.depth)

    def _layers(self):
        g = self.game
        return [d for d in range(0, 6) if d == 0 or d in g.layers or d in g._layer_saves]

    def _next_layer(self):
        ls = self._layers()
        i = ls.index(self.layer) if self.layer in ls else 0
        self._build(ls[(i + 1) % len(ls)])

    def _goto(self, kind, name):
        """Hızlı İşaretler: o türden en yakın işarete haritayı ortalar."""
        g = self.game
        world = self._world(self.layer)
        p = g.player
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        pts = []
        if kind == "bed":
            bed = world.objects.get(g.spawn_bed) if g.spawn_bed else None
            if bed:
                pts.append((bed["tx"], bed["ty"]))
        elif kind == "build":
            pts = [(o["tx"], o["ty"]) for o in world.objects.values() if o["id"].startswith("p")]
        else:
            pts = [(m["tx"], m["ty"]) for m in g.map_markers if m["layer"] == self.layer and m["kind"] == kind]
        if not pts:
            self.ctrl_lbl.text = "[color=ffb0a0]Haritada henüz %s işareti yok.[/color]" % name.lower()
            return
        tx, ty = min(pts, key=lambda t: (t[0] - ptx) ** 2 + (t[1] - pty) ** 2)
        self.cx, self.cy = self._px((tx + 0.5) * TILE, (ty + 0.5) * TILE)
        self.ctrl_lbl.text = "Dokunduğun yer: %s (X %d, Y %d)" % ((name,) + self._rel(tx, ty))
        self._draw()

    # ------------------------------------------------------------ veri
    def _world(self, d):
        g = self.game
        return g.surface if d == 0 else g.get_layer(d)

    def _build(self, layer):
        g = self.game
        self.layer = layer
        world = self._world(layer)
        self.btn_layer.text = self.btn_layer.lbl.text = "Yüzey" if layer == 0 else "%d. Kat" % layer
        self.btn_layer._lay()
        cache = self.screen.app.map_cache.setdefault("v2:%s%d:%d" % (g.world_name, g.seed, layer), {})
        explored = list(world.explored)
        if layer == g.depth:
            p = g.player
            pc = (int(p.x // TILE) >> 4, int(p.y // TILE) >> 4)
        else:
            pc = explored[0] if explored else (0, 0)
        explored.sort(key=lambda c: (c[0] - pc[0]) ** 2 + (c[1] - pc[1]) ** 2)
        explored = explored[:500]
        for c in explored:
            if c not in cache:
                cache[c] = chunk_map_pixels(world, *c)
        xs = [c[0] for c in explored] or [pc[0]]
        ys = [c[1] for c in explored] or [pc[1]]
        self.x0, self.y0 = min(xs), min(ys)
        nx, ny = max(xs) - self.x0 + 1, max(ys) - self.y0 + 1
        w, h = nx * MAP_PX, ny * MAP_PX
        buf = bytearray(w * h * 4)
        for (cx, cy), pix in cache.items():
            if not (self.x0 <= cx < self.x0 + nx and self.y0 <= cy < self.y0 + ny):
                continue
            ox, oy = (cx - self.x0) * MAP_PX, (cy - self.y0) * MAP_PX
            for ly in range(MAP_PX):
                i = ((oy + ly) * w + ox) * 4
                buf[i:i + MAP_PX * 4] = pix[ly * MAP_PX * 4:(ly + 1) * MAP_PX * 4]
        self.tex = Texture.create(size=(w, h), colorfmt="rgba")
        self.tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
        self.tex.mag_filter = "nearest"
        self.tw, self.th = w, h
        where = "Yüzey" if layer == 0 else "%d. Katman" % layer
        here = " · Buradasın" if layer == g.depth else ""
        self.sub_lbl.text = "%s%s · %d Bölge Keşfedildi" % (where, here, len(world.explored))
        self.center_me()

    # ------------------------------------------------------------ dönüşümler (harita pikseli)
    def _px(self, wx, wy):
        return (wx / TILE / MAP_STEP) - self.x0 * MAP_PX, (wy / TILE / MAP_STEP) - self.y0 * MAP_PX

    def _scale(self):
        return dp(self.ZOOMS[self.zi])

    def _to_screen(self, mx, my):
        v = self.view
        sc = self._scale()
        return v.center_x + (mx - self.cx) * sc, v.center_y + (my - self.cy) * sc

    def _to_tile(self, sx, sy):
        v = self.view
        sc = self._scale()
        mx = self.cx + (sx - v.center_x) / sc
        my = self.cy + (sy - v.center_y) / sc
        return int((mx + self.x0 * MAP_PX) * MAP_STEP), int((my + self.y0 * MAP_PX) * MAP_STEP)

    def center_me(self, *a):
        g = self.game
        if self.layer == g.depth:
            self.cx, self.cy = self._px(g.player.x, g.player.y)
        else:
            self.cx, self.cy = self.tw / 2.0, self.th / 2.0
        self._draw()

    def zoom_step(self, d):
        self.zi = max(0, min(len(self.ZOOMS) - 1, self.zi + d))
        self._draw()

    def focus_tile(self, tx, ty, layer=0):
        """v0.5.0 PDF: haritayı bir karoya ortalar (keşif günlüğündeki 'Harita' bağlantısı)."""
        try:
            if layer != self.layer:
                self._build(layer)
        except Exception:
            pass
        self.cx, self.cy = self._px((tx + 0.5) * TILE, (ty + 0.5) * TILE)
        self.ctrl_lbl.text = "Günlük kaydı: X %d, Y %d" % self._rel(tx, ty)
        self._draw()

    def pan(self, dx, dy):
        sc = self._scale()
        self.cx -= dx / sc
        self.cy -= dy / sc
        self._draw()

    @staticmethod
    def _style(b, kind):
        b.kind = kind
        b._state()

    def set_mode(self, mode):
        self.mode = None if self.mode == mode else mode
        self._style(self.btn_mark, "blue" if self.mode == "mark" else "green")
        self._style(self.btn_erase, "blue" if self.mode == "erase" else "wood")
        if hasattr(self, "btn_tp"):
            self._style(self.btn_tp, "green" if self.mode == "tp" else "blue")
            if self.mode == "tp":
                self.status.text = "Işınlanmak istediğin yere dokun."
        self._draw()

    def _mark_button(self):
        if self.mode == "mark":
            self.marker_color_index = (self.marker_color_index + 1) % len(CUSTOM_MARKER_COLORS)
            col = CUSTOM_MARKER_COLORS[self.marker_color_index]
            self.btn_mark.text = self.btn_mark.lbl.text = "Renk %d • Koy" % (self.marker_color_index + 1)
            self.btn_mark.lbl.color = col
            self.btn_mark._lay()
            return
        self.btn_mark.text = self.btn_mark.lbl.text = "İşaret Koy"
        self.btn_mark.lbl.color = (0.96, 0.86, 0.72, 1)
        self.set_mode("mark")

    def tap(self, sx, sy):
        g = self.game
        tx, ty = self._to_tile(sx, sy)
        if self.mode == "mark":
            n = sum(1 for m in g.map_markers if m["kind"] == "custom") + 1
            label = "İşaret %d" % n
            placed = (g.place_marker(tx, ty, self.layer, label, self.marker_color_index)
                      if getattr(g, "is_client", False) else g.add_marker(label, "custom", tx, ty, layer=self.layer))
            if placed:
                if getattr(g, "is_client", False):
                    self.status.text = "İşaret arkadaşınla paylaşıldı."
                    self.mode = None
                    self._refresh_mode()
                    self._draw()
                    return
                for old in g.map_markers:
                    old.pop("active", None)
                marker = g.map_markers[-1]
                marker["color"] = list(CUSTOM_MARKER_COLORS[self.marker_color_index])
                marker["active"] = True
                g.active_marker = marker
                g.msg("Haritaya işaret bırakıldı (X %d, Y %d)." % self._rel(tx, ty), 2)
                MarkerEditPopup(marker, self._draw).open()     # v1.0.0.3.4: ad, renk, simge
            self.mode = None
            self.btn_mark.text = self.btn_mark.lbl.text = "İşaret Koy"
            self.btn_mark.lbl.color = (0.96, 0.86, 0.72, 1)
            self.set_mode(None) if False else self._refresh_mode()
        elif self.mode == "tp":                      # v1.0.0.3.4 Yaratıcı: haritadan ışınlan
            self.mode = None
            self._refresh_mode()
            if self.layer == getattr(g, "depth", 0) and g.reality_teleport(tx, ty):
                self.dismiss()
                return
            self.status.text = "Yalnızca bulunduğun katmanda ışınlanabilirsin."
        elif self.mode == "erase":
            best, bd = None, None
            for m in g.map_markers:
                if m["layer"] != self.layer or m["kind"] != "custom":
                    continue
                x, y = self._to_screen(*self._px((m["tx"] + 0.5) * TILE, (m["ty"] + 0.5) * TILE))
                d = (x - sx) ** 2 + (y - sy) ** 2
                if d < dp(26) ** 2 and (bd is None or d < bd):
                    best, bd = m, d
            if best is not None:
                g.map_markers.remove(best)
                if best.get("active"):
                    g.active_marker = None
                g.msg("İşaret silindi.", 1.5)
            self.mode = None
            self._refresh_mode()
        else:
            best, bd = None, None
            for marker in g.map_markers:
                if marker.get("layer", 0) != self.layer:
                    continue
                mx, my = self._to_screen(*self._px((marker["tx"] + 0.5) * TILE,
                                                    (marker["ty"] + 0.5) * TILE))
                dist = (mx - sx) ** 2 + (my - sy) ** 2
                if dist < dp(18) ** 2 and (bd is None or dist < bd):
                    best, bd = marker, dist
            if best:
                for marker in g.map_markers:
                    marker.pop("active", None)
                best["active"] = True
                g.active_marker = best
                self.status.text = "Takip ediliyor: %s" % best.get("label", "İşaret")
                if best.get("kind") == "custom":
                    MarkerEditPopup(best, self._draw).open()
            else:
                self.status.text = "Dokunduğun yer: X %d, Y %d" % self._rel(tx, ty)
        self._draw()

    def _refresh_mode(self):
        self._style(self.btn_mark, "green")
        self._style(self.btn_erase, "wood")

    def _rel(self, tx, ty):
        sx, sy = self.game.surface.spawn_tile
        return tx - sx, ty - sy

    def _label_tex(self, text, color):
        key = (text, color)
        tex = self._labels.get(key)
        if tex is None:
            from kivy.core.text import Label as CoreLabel
            lb = CoreLabel(text=text, font_size=sp(11), bold=True, color=color, outline_width=1,
                           outline_color=(0, 0, 0, 1))
            lb.refresh()
            tex = lb.texture
            self._labels[key] = tex
        return tex

    # ------------------------------------------------------------ çizim
    def _draw(self, *a):
        if not hasattr(self, "tex") or self.cx is None:
            return
        from kivy.graphics import Triangle, PushMatrix, PopMatrix, Rotate, StencilPush, StencilUse, \
            StencilUnUse, StencilPop
        import math
        v = self.view
        v.canvas.clear()
        g = self.game
        world = self._world(self.layer)
        sc = self._scale()
        ox, oy = self._to_screen(0, 0)
        with v.canvas:
            Color(0.06, 0.05, 0.04, 1)
            Rectangle(pos=v.pos, size=v.size)
            StencilPush()
            Rectangle(pos=v.pos, size=v.size)
            StencilUse()
            Color(1, 1, 1, 1)
            Rectangle(texture=self.tex, pos=(ox, oy), size=(self.tw * sc, self.th * sc))
            Color(0.94, 0.63, 0.38, 1)
            for o in world.objects.values():
                if o["id"].startswith("p") and o["kind"] not in ("cave_up", "cave_hole"):
                    x, y = self._to_screen(*self._px((o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE))
                    if v.x <= x <= v.right and v.y <= y <= v.top:
                        Rectangle(pos=(x - dp(1.5), y - dp(1.5)), size=(dp(3), dp(3)))
            for m in g.map_markers:
                if m["layer"] != self.layer:
                    continue
                x, y = self._to_screen(*self._px((m["tx"] + 0.5) * TILE, (m["ty"] + 0.5) * TILE))
                if not (v.x - dp(40) <= x <= v.right + dp(40) and v.y - dp(20) <= y <= v.top + dp(20)):
                    continue
                Color(0, 0, 0, 1)
                Rectangle(pos=(x - dp(6), y - dp(6)), size=(dp(12), dp(12)))
                col = tuple(m.get("color", MARKER_COLORS.get(m["kind"], (1, 1, 1, 1))))
                Color(*col)
                Rectangle(pos=(x - dp(4.5), y - dp(4.5)), size=(dp(9), dp(9)))
                ic = m.get("icon")
                if ic:                                   # v1.0.0.3.4: işaretin seçilen simgesi
                    Color(*col)
                    Rectangle(source=ui_path("ui_ic_" + ic), pos=(x - dp(9), y - dp(9)), size=(dp(18), dp(18)))
                if m["kind"] == "custom" or self.zi >= 3:
                    tex = self._label_tex(m.get("label", ""), (1, 1, 1, 1))
                    Color(1, 1, 1, 1)
                    Rectangle(texture=tex, pos=(x - tex.width / 2, y + dp(7)), size=tex.size)
            if self.layer == g.depth and hasattr(g, "map_points"):     # v0.4.0: köy, NPC, görev, evcil hayvan
                for tx_, ty_, name_, col_, kind_ in g.map_points():
                    x, y = self._to_screen(*self._px((tx_ + 0.5) * TILE, (ty_ + 0.5) * TILE))
                    if not (v.x - dp(40) <= x <= v.right + dp(40) and v.y - dp(20) <= y <= v.top + dp(20)):
                        continue
                    r_ = {"village": 7, "quest": 6, "pet": 5, "npc": 3.5, "player": 6}[kind_]
                    Color(0, 0, 0, 1)
                    Rectangle(pos=(x - dp(r_ + 1.5), y - dp(r_ + 1.5)), size=(dp(2 * r_ + 3), dp(2 * r_ + 3)))
                    Color(*col_)
                    Rectangle(pos=(x - dp(r_), y - dp(r_)), size=(dp(2 * r_), dp(2 * r_)))
                    if kind_ in ("village", "quest", "pet", "player") or self.zi >= 3:
                        tex = self._label_tex(name_, col_)
                        Color(1, 1, 1, 1)
                        Rectangle(texture=tex, pos=(x - tex.width / 2, y + dp(r_ + 2)), size=tex.size)
            if self.layer == 0:
                sx_, sy_ = self._to_screen(*self._px(*world.spawn_px))
                Color(0, 0, 0, 1)
                Rectangle(pos=(sx_ - dp(6), sy_ - dp(6)), size=(dp(12), dp(12)))
                Color(1, 0.82, 0.25, 1)
                Rectangle(pos=(sx_ - dp(4.5), sy_ - dp(4.5)), size=(dp(9), dp(9)))
                tex = self._label_tex("Başlangıç", (1, 0.9, 0.5, 1))
                Color(1, 1, 1, 1)
                Rectangle(texture=tex, pos=(sx_ - tex.width / 2, sy_ - dp(8) - tex.height), size=tex.size)
                bed = world.objects.get(g.spawn_bed) if g.spawn_bed else None
                if bed:
                    bx, by = self._to_screen(*self._px((bed["tx"] + 0.5) * TILE, (bed["ty"] + 0.5) * TILE))
                    Color(0.38, 0.69, 1, 1)
                    Rectangle(pos=(bx - dp(4.5), by - dp(4.5)), size=(dp(9), dp(9)))

            def arrow(px, py, fx, fy, col, name):
                ang = math.degrees(math.atan2(-fx, fy)) if (fx or fy) else 0
                k = dp(9)
                PushMatrix()
                Rotate(angle=ang, origin=(px, py))
                Color(0, 0, 0, 1)
                Triangle(points=(px, py + k * 1.6, px - k * 1.15, py - k * 1.05, px + k * 1.15, py - k * 1.05))
                Color(*col)
                Triangle(points=(px, py + k * 1.15, px - k * 0.75, py - k * 0.7, px + k * 0.75, py - k * 0.7))
                PopMatrix()
                tex = self._label_tex(name, col)
                Color(1, 1, 1, 1)
                Rectangle(texture=tex, pos=(px - tex.width / 2, py + k * 1.8), size=tex.size)
            for rp in getattr(g, "remote_players", {}).values():
                if getattr(rp, "layer", 0) == self.layer:
                    px, py = self._to_screen(*self._px(rp.x, rp.y))
                    arrow(px, py, rp.facing[0], rp.facing[1], (0.4, 0.72, 1, 1), rp.name)
            if self.layer == g.depth:
                px, py = self._to_screen(*self._px(g.player.x, g.player.y))
                fx, fy = g.player.facing
                arrow(px, py, fx, fy, (1, 0.35, 0.3, 1), "Sen")
            StencilUnUse()
            Rectangle(pos=v.pos, size=v.size)
            StencilPop()
        p = g.player
        fx, fy = p.facing
        dirs = ["Kuzey", "Kuzeydoğu", "Doğu", "Güneydoğu", "Güney", "Güneybatı", "Batı", "Kuzeybatı"]
        ang = (math.degrees(math.atan2(fx, fy)) + 360 + 22.5) % 360
        rx, ry = self._rel(int(p.x // TILE), int(p.y // TILE))
        if self.mode == "mark":
            hint = "[color=a8f0a0]İşaret koymak için haritada bir yere dokun.[/color]"
        elif self.mode == "erase":
            hint = "[color=ffb0a0]Silmek için işaretine dokun.[/color]"
        else:
            hint = "[color=e8b84b]Kontroller:[/color] Sürükle (Kaydır) · Tekerlek / Tuşlar (Yakınlaştır)"
        self.pos_lbl.text = "[color=e8b84b]Konum:[/color] X %d, Y %d" % (rx, ry)
        self.dir_lbl.text = "[color=e8b84b]Bakış Yönü:[/color] %s" % dirs[int(ang // 45)]
        self.coord_lbl.text = "X: %d, Y: %d" % (rx, ry)
        if not self.ctrl_lbl.text.startswith("Dokunduğun") or self.mode:
            self.ctrl_lbl.text = hint


from .journal import JournalPanel  # noqa: E402,F401  (v0.5.1: yeni günlük ui/journal.py)


class GameSettingsPanel(BasePanel):
    def __init__(self, screen, app, **kw):
        kw.setdefault("size_hint", (0.6, 0.8))
        self.app = app
        super().__init__(screen, **kw)
        s = app.settings
        self.root_box.add_widget(title_label("Ayarlar"))
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(10))
        row.add_widget(Label(text="Ses düzeyi", size_hint_x=0.35, color=TEXT_LIGHT, font_size=sp(15)))
        sl = Slider(min=0, max=1, value=s["volume"])
        sl.bind(value=lambda w, v: app.set_setting("volume", round(v, 2)))
        row.add_widget(sl)
        self.root_box.add_widget(row)
        for key, label in (("show_fps", "FPS göstergesi"), ("big_buttons", "Büyük dokunmatik düğmeler"),
                           ("left_handed", "Sol el düzeni (butonlar solda)")):
            b = flat_button("", style="wood", size_hint_y=None, height=dp(46))
            self._label(b, key, label)
            b.bind(on_release=lambda btn, k=key, lb=label: (app.set_setting(k, not app.settings[k]), self._label(btn, k, lb)))
            self.root_box.add_widget(b)
        self.root_box.add_widget(Label(text="Düğme ayarları oyuna dönünce uygulanır.", font_size=sp(12),
                                       size_hint_y=None, height=dp(20), color=(0.8, 0.75, 0.6, 1)))
        self.root_box.add_widget(Widget())
        self.root_box.add_widget(self.close_row())

    def _label(self, b, key, label):
        on = self.app.settings[key]
        b.text = "%s: %s" % (label, "Açık" if on else "Kapalı")
        nm = "ui_btn" if on else "ui_btn_wood"
        b.background_normal = ui_path(nm)
