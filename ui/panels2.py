"""0.0.6 Beta pencereleri: harita, keşif günlüğü/koleksiyon, ayarlar."""

import os

from kivy.graphics import Rectangle
from ui.uicolors import ThemedColor as Color   # v1.0.0.3.8: çerçeve renkleri temaya uyar
from kivy.graphics.texture import Texture
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.modalview import ModalView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.widget import Widget

from game.config import TILE
from .pause import RefPanel
from .sprites import MAP_COLORS, ui_path

MAP_STEP = 2          # haritada 2×2 karo = 1 piksel (v0.3.2: daha ayrıntılı)
MAP_PX = 16 // MAP_STEP


_PACK_COLORS = {}


def map_colors():
    """v1.0.0.3.8: harita renkleri seçili doku paketine uyar (paketteki zemin karosunun ortalama rengi).
    Varsayılan paketlerde (Klasik, Doğal) tasarlanmış harita renkleri kullanılır."""
    from . import sprites as S
    pack = getattr(S, "_PACK", None) or "klasik"
    if pack.split("_")[0] in ("klasik", "dogal"):
        return MAP_COLORS
    if pack not in _PACK_COLORS:
        out = dict(MAP_COLORS)
        try:
            tiles = S._load_tiles()
            for t, name in S.TILE_NAMES.items():
                var = tiles.get(name)
                if not var:
                    continue
                n = r = g = b = 0
                for row in var[0]:
                    for i in range(0, len(row), 4):
                        if row[i + 3] > 128:
                            r, g, b, n = r + row[i], g + row[i + 1], b + row[i + 2], n + 1
                if n:
                    out[t] = (r // n, g // n, b // n)
        except Exception:
            pass
        _PACK_COLORS[pack] = out
    return _PACK_COLORS[pack]


def chunk_map_pixels(world, cx, cy, colors=None):
    """Bir chunk'ın harita pikselleri (alttan üste RGBA)."""
    colors = colors or map_colors()
    if (cx, cy) not in world.chunks and not world.__dict__.get("_s42_raw"):    # 1.0.0.4.2: uzak parça doğal zeminiyle (hızlı)
        from game.v1042.sites import raw
        with raw(world):
            return chunk_map_pixels(world, cx, cy, colors)
    out = bytearray()
    for ly in range(MAP_PX):
        for lx in range(MAP_PX):
            t = world.tile_at(cx * 16 + lx * MAP_STEP + 2, cy * 16 + ly * MAP_STEP + 2)
            r, g, b = colors.get(t, (80, 80, 80))
            out += bytes((r, g, b, 255))
    return bytes(out)


MARKER_COLORS = {"cave_entrance": (0.75, 0.55, 0.3, 1), "mine_entrance": (0.85, 0.62, 0.3, 1), "cave_hole": (0.55, 0.4, 0.8, 1), "cave_up": (0.6, 0.85, 0.5, 1),
                 "ore": (0.4, 0.9, 1, 1), "chest": (1, 0.85, 0.3, 1), "secret": (1, 0.5, 0.9, 1), "corpse": (1.0, 0.72, 0.4, 1),
                 "map43": (1.0, 0.86, 0.45, 1), "treasure43": (1.0, 0.35, 0.3, 1), "vein43": (0.4, 0.9, 1, 1),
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
        from ui.v1044_zoom import enter, pre
        pre()
        super().__init__(size_hint=(None, None), size=(dp(560), dp(330)), auto_dismiss=False, overlay_color=(0, 0, 0, 0.55),
                         background=ui_path("ui_panel_wood"), border=(24, 24, 24, 24), **kw)
        enter(self)                                        # 1.0.0.4.4 Pencere içi boyutu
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
            b = Button(background_normal="", background_color=c, text="Seçili" if list(c) == list(marker.get("color", ()))
                       else "", color=(0, 0, 0, 1), bold=True)
            b.bind(on_release=lambda btn, cc=c: self._color(cc))
            crow.add_widget(b)
            self.col_btns.append((b, c))
        self.btn_colors = IconButton("palette", "", kind="wood", size_hint_x=None, width=dp(52))   # v1.0.0.3.8
        self.btn_colors.set_show("icon")
        self.btn_colors.bind(on_release=lambda *a: self._renkler())
        crow.add_widget(self.btn_colors)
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
            b.text = "Seçili" if tuple(cc) == tuple(c) else ""

    def _renkler(self):
        """v1.0.0.3.8: Renkler penceresi; işarete herhangi bir renk verilir (Kapat'a basınca uygulanır)."""
        from .colorpicker import RenklerPanel
        c = self.marker.get("color") or (1, 1, 1, 1)
        self.renkler = RenklerPanel(color=tuple(c), title="Renkler", on_done=lambda rgba: self._color(tuple(rgba)))
        self.renkler.open()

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
    """Kaydırılabilir, yakınlaştırılabilir harita yüzeyi. Tek parmak: sürükle = kaydır, dokun = işaret koy/sil.
    v1.0.0.3.6: iki parmakla kıstırma ve fare tekerleği yakınlaştırır."""

    PINCH_STEP = 1.35                 # parmak arası bu oranda açılınca/kapanınca bir kademe

    def __init__(self, panel, **kw):
        super().__init__(**kw)
        self.panel = panel
        self._t = None
        self._touches = {}
        self._pinch = None

    def on_touch_down(self, t):
        if not self.collide_point(*t.pos):
            return False
        if getattr(t, "is_mouse_scrolling", False):
            btn = getattr(t, "button", "")
            self.panel.zoom_step(1 if btn in ("scrollup", "scrollleft") else -1)
            return True
        t.grab(self)
        self._touches[t.uid] = (t.x, t.y)
        if len(self._touches) >= 2:
            (x1, y1), (x2, y2) = list(self._touches.values())[:2]
            self._pinch = max(1.0, ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5)
            self._t = None
        else:
            self._t = (t.uid, t.x, t.y, t.x, t.y, False)
        return True

    def on_touch_move(self, t):
        if t.uid in self._touches:
            self._touches[t.uid] = (t.x, t.y)
        if self._pinch and len(self._touches) >= 2:
            (x1, y1), (x2, y2) = list(self._touches.values())[:2]
            d = max(1.0, ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5)
            if d >= self._pinch * self.PINCH_STEP:
                self.panel.zoom_step(1)
                self._pinch = d
            elif d <= self._pinch / self.PINCH_STEP:
                self.panel.zoom_step(-1)
                self._pinch = d
            return True
        if self._t and t.uid == self._t[0]:
            uid, x0, y0, lx, ly, moved = self._t
            if moved or abs(t.x - x0) + abs(t.y - y0) > dp(8):
                self.panel.pan(t.x - lx, t.y - ly)
                moved = True
            self._t = (uid, x0, y0, t.x, t.y, moved)
            return True
        return False

    def on_touch_up(self, t):
        if t.grab_current is self:
            t.ungrab(self)
        was = self._touches.pop(t.uid, None)
        if len(self._touches) < 2:
            self._pinch = None
        if self._t and t.uid == self._t[0]:
            moved = self._t[5]
            self._t = None
            if not moved:
                self.panel.tap(t.x, t.y)
            else:
                self.panel.pan_done()
            return True
        return was is not None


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
    ZOOMS = (0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0)     # ekran dp / harita pikseli (0.5: geniş bakış)
    REF_W, REF_H = 1280.0, 800.0
    DW, DH = 1210.0, 755.0

    def zoom44(self, z):
        from . import v1044_zoom as Z
        sx, sy, sw, sh = self.R_SIDE
        inset = [q[0] for q in self.items if q[1][:2] == (sx, sy + 180)]
        for w in inset:                                    # liste kutusu yerine bütün sütun kayar
            w.opacity = 0
        Z.wide(self, z, (sx, sy - 6, sw, sh + 6), skip=inset)
        bx, by, bw, bh = self.R_BOTTOM
        for w, r, fs in list(self.items):
            if r[1] == 96 and fs:                          # konum, yön ve ipucu satırı
                Z.move(self, w, r, fs * min(1.25, z))
            if abs(r[1] - by) < 1 and abs(r[3] - bh) < 1:
                Z.move(self, w, (r[0], by, r[2], min(84, bh * z)))
                w.z44 = min(z, 1.35)

    def __init__(self, screen, **kw):
        super().__init__(screen, **kw)
        from .pause import Box, Icon, PButton, text_label, Deco
        put = self.put
        g = self.game
        # v1.0.0.3.6 kalıcı düzen (kullanıcı isteği): solda büyük harita, sağda pusula, yakınlaştırma ve işaretler
        # (lejant aynı zamanda dokunulabilir liste), altta tek sıra düğme. Bölgeler test_v1036'da çakışmasız
        # olduğu denetlenir: bu düzen bir sonraki sürümde bozulursa test kırılır.
        put(Box("ui_pause_frame", border=18, disp=18), (0, 23, 1210, 732))
        put(Deco("tip_l"), (403, 17, 30, 36))
        put(Deco("tip_r"), (777, 17, 30, 36))
        put(Box("ui_pause_banner", border=15, disp=12), (430, 0, 350, 70))
        self.title = put(text_label("Harita", color=(0.96, 0.82, 0.44, 1), halign="center"), (430, 4, 350, 50), 34)
        put(Box("ui_pause_inset", border=12, disp=5), (452, 52, 306, 31))
        put(Icon("compass"), (462, 59, 17, 17))
        self.sub_lbl = put(text_label("", halign="center", bold=False), (482, 53, 270, 29), 15)
        put(Icon("pin"), (25, 99, 22, 22))
        self.pos_lbl = put(text_label(""), (52, 96, 200, 28), 19)
        put(Icon("needle"), (262, 99, 22, 22))
        self.dir_lbl = put(text_label(""), (290, 96, 230, 28), 19)
        self.ctrl_lbl = put(text_label("", halign="right"), (530, 96, 455, 28), 16)
        self.status = self.ctrl_lbl
        self.REGIONS = {"view": self.R_VIEW, "side": self.R_SIDE, "bottom": self.R_BOTTOM}
        put(Box("ui_pause_inset", border=12, disp=6), self.R_VIEW)
        vx, vy, vw, vh = self.R_VIEW
        self.view = put(MapView(self), (vx + 4, vy + 4, vw - 8, vh - 8))
        self.coord_lbl = put(text_label("", color=(0.85, 0.8, 0.7, 1), bold=False), (vx + 14, vy + vh - 34, 220, 24), 16)
        # ---- sağ sütun: pusula, yakınlaştırma, işaretler
        sx, sy, sw, sh = self.R_SIDE
        put(Compass(), (sx + 51, sy + 12, 84, 84))
        for t, xy in (("K", (sx + 84, sy - 4)), ("B", (sx + 28, sy + 45)), ("D", (sx + 140, sy + 45)),
                      ("G", (sx + 84, sy + 96))):
            put(text_label(t, color=(0.96, 0.86, 0.62, 1), halign="center"), (xy[0], xy[1], 18, 20), 16)
        self.btn_zoom_out = put(PButton("wood", "zoomout", "−", 1, 26, show_text=False), (sx + 4, sy + 124, 52, 46))
        self.btn_zoom_out.bind(on_release=lambda *a: self.zoom_step(-1))
        self.zoom_lbl = put(text_label("", halign="center"), (sx + 58, sy + 124, 71, 46), 18)
        self.btn_zoom_in = put(PButton("wood", "zoomin", "+", 1, 26, show_text=False), (sx + 131, sy + 124, 52, 46))
        self.btn_zoom_in.bind(on_release=lambda *a: self.zoom_step(1))
        put(Box("ui_pause_inset", border=12, disp=5), (sx, sy + 180, sw, sh - 180))
        put(text_label("İşaretler", color=(0.91, 0.72, 0.29, 1), halign="center"), (sx, sy + 186, sw, 26), 17)
        put(Deco("hline"), (sx + 10, sy + 214, sw - 20, 2))
        self.quick = {}
        for i, (ic, name, kind) in enumerate(self.LEGEND):
            y = sy + 220 + i * 29
            b = put(PButton("wood", "", name, 1, 0, show_text=False), (sx + 6, y, sw - 12, 27))
            b.opacity = 0                       # satır düz yazı görünür; dokunma alanı görünmez
            b.bind(on_release=lambda btn, k=kind, n=name: self._goto(k, n))
            self.quick[name] = b
            put(Icon(ic), (sx + 12, y + 3, 21, 21))
            put(text_label(name, bold=False), (sx + 40, y, sw - 44, 27), 15)
        # ---- alt sıra
        bx, by, bw, bh = self.R_BOTTOM
        names = ["layer", "me", "mark", "erase"] + (["tp"] if g.rules.get("creative") and
                                                   not getattr(g, "is_client", False) else [])
        cw = (bw - 12 * (len(names) - 1)) / float(len(names))
        xs = {k: bx + i * (cw + 12) for i, k in enumerate(names)}
        self.btn_layer = put(PButton("green", "globe2", "Yüzey", 19, 26), (xs["layer"], by, cw, bh))
        self.btn_layer.bind(on_release=lambda *a: self._next_layer())
        self.layer_btns = {}
        me = put(PButton("wood", "target", "Beni Göster", 19, 24), (xs["me"], by, cw, bh))
        me.bind(on_release=lambda *a: self.center_me())
        self.btn_me = me
        self.btn_mark = put(PButton("green", "flag", "İşaret Koy", 19, 26), (xs["mark"], by, cw, bh))
        self.marker_color_index = 0
        self.btn_mark.bind(on_release=lambda *a: self._mark_button())
        self.btn_erase = put(PButton("wood", "eraser", "İşaret Sil", 19, 26), (xs["erase"], by, cw, bh))
        self.btn_erase.bind(on_release=lambda *a: self.set_mode("erase"))
        if "tp" in xs:
            self.btn_tp = put(PButton("blue", "dash", "Işınlan", 19, 26), (xs["tp"], by, cw, bh))
            self.btn_tp.bind(on_release=lambda *a: self.set_mode("tp"))   # v1.0.0.3.4 Yaratıcı ışınlanma
        self.put_close()
        self.mode = None
        self.zi = 3
        self.cx = self.cy = None
        self._labels = {}
        self.view.bind(pos=self._draw, size=self._draw)
        self.start_fit()
        self._build(g.depth)

    # kalıcı yerleşim bölgeleri (tasarım alanı 1210×755)
    R_VIEW = (25, 133, 960, 507)
    R_SIDE = (1000, 133, 187, 507)
    R_BOTTOM = (25, 654, 1162, 56)
    LEGEND = (("person", "Sen", "me"), ("bed", "Yatak", "bed"), ("flag", "Başlangıç", "spawn"),
              ("cave", "Mağara", "cave_entrance"), ("warn", "Çukur", "cave_hole"), ("pickaxe", "Cevher", "ore"),
              ("chest", "Sandık", "chest"), ("house", "Yapı / Köy", "build"), ("pin", "Senin İşaretin", "custom"))
    # haritadaki otomatik işaretlerin simgeleri
    KIND_ICONS = {"cave_entrance": "cave", "mine_entrance": "pickaxe", "old_mine": "pickaxe", "meteor": "sparkle",
                  "teleport": "dash", "cave_hole": "warn", "cave_up": "sprout", "ore": "pickaxe",
                  "chest": "chest", "secret": "key", "sefer": "flag", "skull": "skull", "corpse": "ceset1", "custom": "pin", "camp": "flag",
                  "village": "house", "quest": "quest", "pet": "paw", "npc": "person", "player": "person",
                  "boss": "skull", "boss_done": "skull", "wild_camp": "fire", "map43": "map", "treasure43": "chest", "vein43": "pickaxe", "spawn": "pin", "bed": "bed",
                  "build": "build"}           # v1.0.0.3.8: boss ve kamp işaretleri de simgeli

    def _layers(self):
        g = self.game
        if g.rules.get("creative") and not getattr(g, "is_client", False):
            return list(range(0, 6))              # 1.0.0.4: Yaratıcı'da her kata bakılır ve ışınlanılır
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
        if kind == "me":
            self.center_me()
            return
        if kind == "spawn":
            pts.append(tuple(int(v) for v in g.surface.spawn_tile))
        elif kind == "bed":
            bed = world.objects.get(g.spawn_bed) if g.spawn_bed else None
            if bed:
                pts.append((bed["tx"], bed["ty"]))
        elif kind == "build":
            pts = [(o["tx"], o["ty"]) for o in world.objects.values() if o["id"].startswith("p")]
            if self.layer == g.depth and hasattr(g, "map_points"):
                pts += [(t[0], t[1]) for t in g.map_points() if t[4] == "village"]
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

    RANGE = 80          # v1.0.0.3.6: merkezden en çok bu kadar parça (≈1300 karo) tek dokuda; sayı sınırı yok

    def _build(self, layer, around=None):
        """Keşfedilen bütün parçalar haritada kalır (eski sürümlerde en yakın 500 parça çiziliyordu, uzaklaşınca
        eski yerler siliniyordu). Doku boyutu telefonda güvenli kalsın diye merkezin çevresindeki RANGE parça
        çizilir; harita kaydırılıp kenara gelince yeni merkezde yeniden çizilir."""
        g = self.game
        self.layer = layer
        world = self._world(layer)
        self.btn_layer.text = self.btn_layer.lbl.text = "Yüzey" if layer == 0 else "%d. Kat" % layer
        self.btn_layer._lay()
        from . import sprites as _S
        cache = self.screen.app.map_cache.setdefault("v3:%s%d:%d:%s" % (g.world_name, g.seed, layer,
                                                                         getattr(_S, "_PACK", "")), {})
        if layer != g.depth and not world.explored and g.rules.get("creative") and not getattr(g, "is_client", False):
            p = g.player                               # 1.0.0.4: Yaratıcı'da hiç gidilmemiş kat boş görünmesin
            world.ensure_chunks(p.x, p.y, 2, 3, budget=99)
        if around is not None:
            pc = around
        elif layer == g.depth:
            p = g.player
            pc = (int(p.x // TILE) >> 4, int(p.y // TILE) >> 4)
        else:
            ex = list(world.explored)
            p = g.player
            pc = (int(p.x // TILE) >> 4, int(p.y // TILE) >> 4)
            if ex and pc not in world.explored:        # keşfedilmiş en yakın parça
                pc = min(ex, key=lambda c: (c[0] - pc[0]) ** 2 + (c[1] - pc[1]) ** 2)
        R = self.RANGE
        explored = [c for c in world.explored if abs(c[0] - pc[0]) <= R and abs(c[1] - pc[1]) <= R]
        self.origin = pc
        for c in explored:
            if c not in cache:
                cache[c] = chunk_map_pixels(world, *c)
        xs = [c[0] for c in explored] or [pc[0]]
        ys = [c[1] for c in explored] or [pc[1]]
        self.x0, self.y0 = min(xs), min(ys)
        nx, ny = max(xs) - self.x0 + 1, max(ys) - self.y0 + 1
        w, h = nx * MAP_PX, ny * MAP_PX
        buf = bytearray(w * h * 4)
        for c in explored:
            pix = cache[c]
            ox, oy = (c[0] - self.x0) * MAP_PX, (c[1] - self.y0) * MAP_PX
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
        if around is None:
            self.center_me()

    def pan_done(self):
        """Kaydırma bitince görünen merkez çizilen alanın kenarına yaklaştıysa orada yeniden çizer."""
        if self.cx is None:
            return
        ccx = int((self.cx / MAP_PX) + self.x0)
        ccy = int((self.cy / MAP_PX) + self.y0)
        if max(abs(ccx - self.origin[0]), abs(ccy - self.origin[1])) > self.RANGE * 0.6:
            wx, wy = self.cx + self.x0 * MAP_PX, self.cy + self.y0 * MAP_PX
            self._build(self.layer, around=(ccx, ccy))
            self.cx, self.cy = wx - self.x0 * MAP_PX, wy - self.y0 * MAP_PX
            self._draw()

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

    def zoom_text(self):
        return "%d×" % self.ZOOMS[self.zi] if self.ZOOMS[self.zi] >= 1 else "%.1f×" % self.ZOOMS[self.zi]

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
                self.status.text = "Işınlanmak istediğin yere dokun: %s." % (
                    "Yüzey" if self.layer == 0 else "%d. Kat" % self.layer)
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
            self._refresh_mode()
        elif self.mode == "tp":                      # v1.0.0.3.4 Yaratıcı: haritadan ışınlan
            self.mode = None
            self._refresh_mode()
            if g.reality_teleport(tx, ty, layer=self.layer):      # 1.0.0.4: haritada açık olan kata ışınlanır
                self.dismiss()
                return
            self.status.text = "Orada duracak boş yer yok."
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
            StencilUnUse, StencilPop, Ellipse, Line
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
            placed = []                                  # etiketler üst üste binmesin

            def label(text, col, x, y):
                tex = self._label_tex(text, col)
                r = (x - tex.width / 2, y, tex.width, tex.height)
                if any(r[0] < q[0] + q[2] and q[0] < r[0] + r[2] and r[1] < q[1] + q[3] and q[1] < r[1] + r[3]
                       for q in placed):
                    return
                placed.append(r)
                Color(1, 1, 1, 1)
                Rectangle(texture=tex, pos=(r[0], r[1]), size=tex.size)

            def badge(x, y, icon, ring, big=False):
                """Otomatik ve elle konan işaretler: koyu yuvarlak zemin, renkli halka, simge."""
                r_ = dp(13 if big else 11)
                Color(0, 0, 0, 0.85)
                Ellipse(pos=(x - r_, y - r_), size=(2 * r_, 2 * r_))
                Color(*ring)
                Line(circle=(x, y, r_ - dp(1.5)), width=dp(1.4))
                Color(1, 1, 1, 1)
                k = r_ * 1.25
                Rectangle(source=ui_path("ui_ic_" + icon), pos=(x - k / 2, y - k / 2), size=(k, k))
                return r_

            Color(0.94, 0.63, 0.38, 1)
            for o in world.objects.values():             # yapıların küçük noktaları
                if o["id"].startswith("p") and o["kind"] not in ("cave_up", "cave_hole"):
                    x, y = self._to_screen(*self._px((o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE))
                    if v.x <= x <= v.right and v.y <= y <= v.top:
                        Rectangle(pos=(x - dp(1.5), y - dp(1.5)), size=(dp(3), dp(3)))
            if self.layer == 0:
                sx_, sy_ = self._to_screen(*self._px(*world.spawn_px))
                rr = badge(sx_, sy_, "flag", (1, 0.82, 0.25, 1))
                label("Başlangıç", (1, 0.9, 0.5, 1), sx_, sy_ - rr - dp(14))
                bed = world.objects.get(g.spawn_bed) if g.spawn_bed else None
                if bed:
                    bx, by_ = self._to_screen(*self._px((bed["tx"] + 0.5) * TILE, (bed["ty"] + 0.5) * TILE))
                    rr = badge(bx, by_, "bed", (0.38, 0.69, 1, 1))
                    label("Yatak", (0.7, 0.85, 1, 1), bx, by_ + rr + dp(2))
            for m in g.map_markers:
                if m["layer"] != self.layer:
                    continue
                x, y = self._to_screen(*self._px((m["tx"] + 0.5) * TILE, (m["ty"] + 0.5) * TILE))
                if not (v.x - dp(40) <= x <= v.right + dp(40) and v.y - dp(20) <= y <= v.top + dp(20)):
                    continue
                col = tuple(m.get("color", MARKER_COLORS.get(m["kind"], (1, 1, 1, 1))))
                ic = m.get("icon") or self.KIND_ICONS.get(m["kind"], "pin")
                if not os.path.exists(ui_path("ui_ic_" + ic)):     # v1.0.0.3.8: eksik simgede iğne
                    ic = "pin"
                rr = badge(x, y, ic, col, big=bool(m.get("active")))
                if m["kind"] == "custom" or m.get("active") or self.zi >= 4:
                    label(m.get("label", ""), (1, 1, 1, 1), x, y + rr + dp(2))
            if self.layer == g.depth and hasattr(g, "map_points"):     # v0.4.0: köy, NPC, görev, evcil hayvan
                for tx_, ty_, name_, col_, kind_ in g.map_points():
                    x, y = self._to_screen(*self._px((tx_ + 0.5) * TILE, (ty_ + 0.5) * TILE))
                    if not (v.x - dp(40) <= x <= v.right + dp(40) and v.y - dp(20) <= y <= v.top + dp(20)):
                        continue
                    if kind_ == "npc":
                        Color(0, 0, 0, 1)
                        Ellipse(pos=(x - dp(4), y - dp(4)), size=(dp(8), dp(8)))
                        Color(*col_)
                        Ellipse(pos=(x - dp(3), y - dp(3)), size=(dp(6), dp(6)))
                        if self.zi >= 5:
                            label(name_, col_, x, y + dp(5))
                        continue
                    rr = badge(x, y, self.KIND_ICONS.get(kind_, "pin"), col_, big=(kind_ == "village"))
                    label(name_, col_, x, y + rr + dp(2))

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
            if self.layer == g.depth and g.rules.get("t_mappos", True):     # 1.0.0.4.2 Haritada konumum
                px, py = self._to_screen(*self._px(g.player.x, g.player.y))
                fx, fy = g.compass_facing() if hasattr(g, "compass_facing") else g.player.facing   # 1.0.0.3.9
                arrow(px, py, fx, fy, (1, 0.35, 0.3, 1), "Sen")
            StencilUnUse()
            Rectangle(pos=v.pos, size=v.size)
            StencilPop()
        p = g.player
        fx, fy = g.compass_facing() if hasattr(g, "compass_facing") else p.facing     # 1.0.0.3.9 manyetik bölge
        dirs = ["Kuzey", "Kuzeydoğu", "Doğu", "Güneydoğu", "Güney", "Güneybatı", "Batı", "Kuzeybatı"]
        ang = (math.degrees(math.atan2(fx, fy)) + 360 + 22.5) % 360
        rx, ry = self._rel(int(p.x // TILE), int(p.y // TILE))
        if self.mode == "mark":
            hint = "[color=a8f0a0]İşaret koymak için haritada bir yere dokun.[/color]"
        elif self.mode == "erase":
            hint = "[color=ffb0a0]Silmek için işaretine dokun.[/color]"
        else:
            hint = "[color=e8b84b]Kaydır:[/color] sürükle · [color=e8b84b]Yakınlaştır:[/color] iki parmak ya da +/−"
        self.pos_lbl.text = "[color=e8b84b]Konum:[/color] X %d, Y %d" % (rx, ry)
        self.dir_lbl.text = "[color=e8b84b]Bakış Yönü:[/color] %s" % dirs[int(ang // 45)]
        self.coord_lbl.text = "X: %d, Y: %d" % (rx, ry)
        if not g.rules.get("t_mappos", True):
            self.pos_lbl.text = "[color=e8b84b]Konum:[/color] kapalı"
            self.coord_lbl.text = ""
        self.zoom_lbl.text = self.zoom_text()
        if not self.ctrl_lbl.text.startswith("Dokunduğun") or self.mode:
            self.ctrl_lbl.text = hint


from .journal import JournalPanel  # noqa: E402,F401  (v0.5.1: yeni günlük ui/journal.py)



