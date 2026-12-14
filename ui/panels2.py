"""0.0.6 Beta pencereleri: harita, keşif günlüğü/koleksiyon, ayarlar."""

from kivy.graphics import Color, Rectangle
from kivy.graphics.texture import Texture
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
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
from .sprites import MAP_COLORS, ui_path

MAP_STEP = 4          # haritada 4×4 karo = 1 piksel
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


class MapPanel(BasePanel):
    """Yüzey ve yeraltı katmanlarının keşif haritası; işaretler ve özel işaret bırakma."""

    def __init__(self, screen, **kw):
        super().__init__(screen, **kw)
        g = self.game
        self.title = title_label("Harita")
        self.root_box.add_widget(self.title)
        self.view = Widget()
        self.root_box.add_widget(self.view)
        row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(4))
        self.layer_btns = {}
        for d in range(0, 6):
            if d == 0 or d in g.layers or d in g._layer_saves:
                b = flat_button("Yüzey" if d == 0 else "%d. Katman" % d, style="wood", font_size=sp(12))
                b.bind(on_release=lambda btn, d=d: self._build(d))
                row.add_widget(b)
                self.layer_btns[d] = b
        mark = flat_button("İşaret Bırak", font_size=sp(12))
        mark.bind(on_release=lambda *a: self._mark())
        row.add_widget(mark)
        self.root_box.add_widget(row)
        legend = Label(text="[color=ff5050][b]o[/b][/color] Sen  [color=ffd040][b]o[/b][/color] Başlangıç  "
                            "[color=60b0ff][b]o[/b][/color] Yatak  [color=c08c4c][b]#[/b][/color] Giriş  "
                            "[color=8c66cc][b]#[/b][/color] Çukur  [color=99d980][b]#[/b][/color] İp  "
                            "[color=66e6ff][b]#[/b][/color] Cevher  [color=ffd94d][b]#[/b][/color] Sandık  "
                            "[color=ffffff][b]#[/b][/color] İşaret", markup=True, font_size=sp(11),
                       size_hint_y=None, height=dp(20), color=TEXT_LIGHT)
        self.root_box.add_widget(legend)
        self.root_box.add_widget(self.close_row())
        self.view.bind(pos=self._draw, size=self._draw)
        self._build(g.depth)

    def _world(self, d):
        g = self.game
        return g.surface if d == 0 else g.get_layer(d)

    def _mark(self):
        g = self.game
        g.add_custom_marker()
        if self.layer != g.depth:
            self._build(g.depth)
        else:
            self._draw()

    def _build(self, layer):
        g = self.game
        self.layer = layer
        world = self._world(layer)
        for d, b in self.layer_btns.items():
            nm = "ui_btn" if d == layer else "ui_btn_wood"
            b.background_normal = ui_path(nm)
        cache = self.screen.app.map_cache.setdefault("%s%d:%d" % (g.world_name, g.seed, layer), {})
        explored = list(world.explored)
        if layer == g.depth:
            p = g.player
            pc = (int(p.x // TILE) >> 4, int(p.y // TILE) >> 4)
        else:
            pc = explored[0] if explored else (0, 0)
        explored.sort(key=lambda c: (c[0] - pc[0]) ** 2 + (c[1] - pc[1]) ** 2)
        explored = explored[:900]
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
        here = "  · buradasın" if layer == g.depth else ""
        self.title.text = "Harita  [size=13][color=e8dcc0]· %s%s · %d bölge keşfedildi[/color][/size]" % (
            where, here, len(world.explored))
        self._draw()

    def _to_map(self, wx, wy, ox, oy, sc):
        mx = (wx / TILE / MAP_STEP) - self.x0 * MAP_PX
        my = (wy / TILE / MAP_STEP) - self.y0 * MAP_PX
        return ox + mx * sc, oy + my * sc

    def _draw(self, *a):
        if not hasattr(self, "tex"):
            return
        v = self.view
        v.canvas.clear()
        sc = min(v.width / max(1, self.tw), v.height / max(1, self.th))
        sc = max(1.0, int(sc)) if sc >= 1 else sc
        dw, dh = self.tw * sc, self.th * sc
        ox, oy = v.x + (v.width - dw) / 2, v.y + (v.height - dh) / 2
        g = self.game
        world = self._world(self.layer)
        with v.canvas:
            Color(0.06, 0.05, 0.04, 1)
            Rectangle(pos=(ox - dp(3), oy - dp(3)), size=(dw + dp(6), dh + dp(6)))
            Color(1, 1, 1, 1)
            Rectangle(texture=self.tex, pos=(ox, oy), size=(dw, dh))
            Color(0.94, 0.63, 0.38, 1)
            for o in world.objects.values():
                if o["id"].startswith("p") and o["kind"] not in ("cave_up", "cave_hole"):
                    x, y = self._to_map((o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE, ox, oy, sc)
                    Rectangle(pos=(x - dp(1.5), y - dp(1.5)), size=(dp(3), dp(3)))
            for m in g.map_markers:
                if m["layer"] != self.layer:
                    continue
                x, y = self._to_map((m["tx"] + 0.5) * TILE, (m["ty"] + 0.5) * TILE, ox, oy, sc)
                Color(0, 0, 0, 1)
                Rectangle(pos=(x - dp(5), y - dp(5)), size=(dp(10), dp(10)))
                Color(*MARKER_COLORS.get(m["kind"], (1, 1, 1, 1)))
                Rectangle(pos=(x - dp(3.5), y - dp(3.5)), size=(dp(7), dp(7)))
            if self.layer == 0:
                sx, sy = self._to_map(*world.spawn_px, ox, oy, sc)
                Color(1, 0.82, 0.25, 1)
                Rectangle(pos=(sx - dp(4), sy - dp(4)), size=(dp(8), dp(8)))
                bed = world.objects.get(g.spawn_bed) if g.spawn_bed else None
                if bed:
                    bx, by = self._to_map((bed["tx"] + 0.5) * TILE, (bed["ty"] + 0.5) * TILE, ox, oy, sc)
                    Color(0.38, 0.69, 1, 1)
                    Rectangle(pos=(bx - dp(4), by - dp(4)), size=(dp(8), dp(8)))
            if self.layer == g.depth:
                px, py = self._to_map(g.player.x, g.player.y, ox, oy, sc)
                Color(0, 0, 0, 1)
                Rectangle(pos=(px - dp(6), py - dp(6)), size=(dp(12), dp(12)))
                Color(1, 0.3, 0.3, 1)
                Rectangle(pos=(px - dp(4), py - dp(4)), size=(dp(8), dp(8)))


class JournalPanel(BasePanel):
    TABS = (("events", "Olaylar"), ("biomes", "Bölgeler"), ("creatures", "Canlılar"), ("items", "Koleksiyon"))

    def __init__(self, screen, **kw):
        super().__init__(screen, **kw)
        self.tab = "events"
        head = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        head.add_widget(title_label("Keşif Günlüğü"))
        self.btns = {}
        for key, text in self.TABS:
            b = flat_button(text, style="wood", font_size=sp(13))
            b.bind(on_release=lambda btn, k=key: self._set(k))
            head.add_widget(b)
            self.btns[key] = b
        self.root_box.add_widget(head)
        self.summary = Label(markup=True, font_size=sp(13), size_hint_y=None, height=dp(22), color=TEXT_LIGHT)
        self.root_box.add_widget(self.summary)
        self.sv = ScrollView()
        self.root_box.add_widget(self.sv)
        self.root_box.add_widget(self.close_row())
        self._set("events")

    def _set(self, key):
        self.tab = key
        for k, b in self.btns.items():
            nm = "ui_btn" if k == key else "ui_btn_wood"
            b.background_normal = ui_path(nm)
        self.sv.clear_widgets()
        j = self.game.journal
        sp_ = self.screen.sprites
        if key == "events":
            box = GridLayout(cols=1, size_hint_y=None, spacing=dp(2))
            box.bind(minimum_height=box.setter("height"))
            for day, clock, text in reversed(j["events"]):
                box.add_widget(Label(text="[color=e0c070]Gün %d · %s[/color]   %s" % (day, clock, text),
                                     markup=True, font_size=sp(14), size_hint_y=None, height=dp(26),
                                     halign="left", text_size=(dp(700), None), color=TEXT_LIGHT))
            if not j["events"]:
                box.add_widget(Label(text="Henüz kayda değer bir olay yok.", size_hint_y=None, height=dp(30)))
            self.summary.text = "%d kayıt" % len(j["events"])
            self.sv.add_widget(box)
            return
        grid = GridLayout(cols=6, size_hint_y=None, spacing=dp(6), padding=dp(4))
        grid.bind(minimum_height=grid.setter("height"))
        if key == "biomes":
            entries = [(b, BIOMES[b]["name"], None) for b in BIOMES if BIOMES[b]["enabled"]]
            planned = [b for b in BIOMES if not BIOMES[b]["enabled"]]
            self.summary.text = "%d / %d bölge keşfedildi  ·  [color=a0a0a0]%d bölge sonraki güncellemelerde[/color]" % (
                len([b for b in j["biomes"] if BIOMES.get(b, {}).get("enabled")]), len(entries), len(planned))
            grid.cols = 3
            for bid, name, _ in entries:
                found = bid in j["biomes"]
                grid.add_widget(self._card(None, name if found else "???",
                                           "Gün %d" % j["biomes"][bid] if found else "Keşfedilmedi", found))
        elif key == "creatures":
            self.summary.text = "%d / %d canlı türü görüldü" % (len(j["creatures"]), len(SPECS))
            for kind, spec in SPECS.items():
                found = kind in j["creatures"]
                grid.add_widget(self._card(sp_.tex.get("%s_0" % kind), spec["name"] if found else "???",
                                           "Gün %d" % j["creatures"][kind] if found else "", found))
        else:
            items = sorted(ITEMS, key=lambda i: (CATEGORY_ORDER.index(ITEMS[i]["cat"]), ITEMS[i]["name"]))
            self.summary.text = "Koleksiyon: %d / %d eşya" % (len([i for i in items if i in j["items"]]), len(items))
            for it in items:
                found = it in j["items"]
                grid.add_widget(self._card(sp_.icon(it), ITEMS[it]["name"] if found else "???",
                                           CATEGORY_NAMES[ITEMS[it]["cat"]] if found else "", found))
        self.sv.add_widget(grid)

    def _card(self, tex, name, sub, found):
        box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(96), padding=dp(6))
        with box.canvas.before:
            Color(1, 1, 1, 1)
            bg = Rectangle(source=ui_path("ui_slot_sel" if found else "ui_slot"))
        box.bind(pos=lambda w, v: setattr(bg, "pos", w.pos), size=lambda w, v: setattr(bg, "size", w.size))
        pic = Widget()
        if tex is not None:
            with pic.canvas:
                Color(1, 1, 1, 1) if found else Color(0, 0, 0, 0.85)
                r = Rectangle(texture=tex)

            def lay(w, v, r=r, tex=tex):
                s = min(w.width / tex.width, w.height / tex.height)
                s = max(1, int(s))
                r.size = (tex.width * s, tex.height * s)
                r.pos = (w.center_x - r.size[0] / 2, w.center_y - r.size[1] / 2)
            pic.bind(pos=lay, size=lay)
        box.add_widget(pic)
        box.add_widget(Label(text=name, font_size=sp(12), bold=True, size_hint_y=None, height=dp(18),
                             color=TEXT_LIGHT if found else (0.6, 0.6, 0.6, 1)))
        if sub:
            box.add_widget(Label(text=sub, font_size=sp(10), size_hint_y=None, height=dp(14), color=(0.85, 0.75, 0.55, 1)))
        return box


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
