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


class MapPanel(BasePanel):
    """v0.3.2 harita: oyuncu oku (bakış yönü), diğer oyuncu, adlı işaretler, yakınlaştırma, kaydırma,
    haritaya dokunarak özel işaret koyma/silme. Yüzey ve keşfedilen yeraltı katmanları."""
    ZOOMS = (1.0, 2.0, 3.0, 4.0, 6.0, 8.0)          # ekran dp / harita pikseli

    def __init__(self, screen, **kw):
        kw.setdefault("size_hint", (0.95, 0.95))
        super().__init__(screen, **kw)
        g = self.game
        self.root_box.padding = (dp(14), dp(8))
        self.root_box.spacing = dp(5)
        self.title = title_label("Harita")
        self.root_box.add_widget(self.title)
        self.status = Label(text="", markup=True, font_size=sp(12), size_hint_y=None, height=dp(18), color=TEXT_LIGHT)
        self.root_box.add_widget(self.status)
        self.view = MapView(self)
        self.root_box.add_widget(self.view)
        row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(4))
        self.layer_btns = {}
        for d in range(0, 6):
            if d == 0 or d in g.layers or d in g._layer_saves:
                b = flat_button("Yüzey" if d == 0 else "%d. Kat" % d, style="wood", font_size=sp(12))
                b.bind(on_release=lambda btn, d=d: self._build(d))
                row.add_widget(b)
                self.layer_btns[d] = b
        for text, fn in (("−", lambda *a: self.zoom_step(-1)), ("+", lambda *a: self.zoom_step(1)),
                         ("Beni Göster", lambda *a: self.center_me())):
            b = flat_button(text, style="wood", font_size=sp(13 if len(text) > 1 else 18))
            b.bind(on_release=fn)
            row.add_widget(b)
        self.btn_mark = flat_button("İşaret Koy", font_size=sp(12))
        self.btn_mark.bind(on_release=lambda *a: self.set_mode("mark"))
        self.btn_erase = flat_button("İşaret Sil", style="wood", font_size=sp(12))
        self.btn_erase.bind(on_release=lambda *a: self.set_mode("erase"))
        close = flat_button("Kapat", style="red", font_size=sp(12))
        close.bind(on_release=lambda *a: self.dismiss())
        for b in (self.btn_mark, self.btn_erase, close):
            row.add_widget(b)
        self.root_box.add_widget(row)
        legend = Label(text="[color=ff5050]▲[/color] Sen (ok bakış yönü)  [color=60b0ff]▲[/color] Arkadaşın  "
                            "[color=ffd040]■[/color] Başlangıç  [color=60b0ff]■[/color] Yatak  "
                            "[color=c08c4c]■[/color] Mağara girişi  [color=8c66cc]■[/color] Çukur  "
                            "[color=66e6ff]■[/color] Cevher  [color=ffd94d]■[/color] Sandık  "
                            "[color=ffffff]■[/color] Senin işaretin  [color=f0a060]·[/color] Yapı",
                       markup=True, font_size=sp(11), size_hint_y=None, height=dp(18), color=TEXT_LIGHT)
        legend.text = legend.text.replace("▲", "^").replace("■", "#")
        self.root_box.add_widget(legend)
        self.mode = None
        self.zi = 2
        self.cx = self.cy = None
        self._labels = {}
        self.view.bind(pos=self._draw, size=self._draw)
        self._build(g.depth)

    # ------------------------------------------------------------ veri
    def _world(self, d):
        g = self.game
        return g.surface if d == 0 else g.get_layer(d)

    def _build(self, layer):
        g = self.game
        self.layer = layer
        world = self._world(layer)
        for d, b in self.layer_btns.items():
            b.background_normal = ui_path("ui_btn" if d == layer else "ui_btn_wood")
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
        here = "  · buradasın" if layer == g.depth else ""
        self.title.text = "Harita  [size=13][color=e8dcc0]· %s%s · %d bölge keşfedildi[/color][/size]" % (
            where, here, len(world.explored))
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

    def pan(self, dx, dy):
        sc = self._scale()
        self.cx -= dx / sc
        self.cy -= dy / sc
        self._draw()

    def set_mode(self, mode):
        self.mode = None if self.mode == mode else mode
        self.btn_mark.background_normal = ui_path("ui_btn_sel" if self.mode == "mark" else "ui_btn")
        self.btn_erase.background_normal = ui_path("ui_btn_sel" if self.mode == "erase" else "ui_btn_wood")
        self._draw()

    def tap(self, sx, sy):
        g = self.game
        tx, ty = self._to_tile(sx, sy)
        if self.mode == "mark":
            n = sum(1 for m in g.map_markers if m["kind"] == "custom") + 1
            if g.add_marker("İşaret %d" % n, "custom", tx, ty, layer=self.layer):
                g.msg("Haritaya işaret bırakıldı (X %d, Y %d)." % self._rel(tx, ty), 2)
            self.mode = None
            self.set_mode(None) if False else self._refresh_mode()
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
                g.msg("İşaret silindi.", 1.5)
            self.mode = None
            self._refresh_mode()
        else:
            self.status.text = "Dokunduğun yer: X %d, Y %d" % self._rel(tx, ty)
        self._draw()

    def _refresh_mode(self):
        self.btn_mark.background_normal = ui_path("ui_btn")
        self.btn_erase.background_normal = ui_path("ui_btn_wood")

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
                col = MARKER_COLORS.get(m["kind"], (1, 1, 1, 1))
                Color(*col)
                Rectangle(pos=(x - dp(4.5), y - dp(4.5)), size=(dp(9), dp(9)))
                if m["kind"] == "custom" or self.zi >= 3:
                    tex = self._label_tex(m.get("label", ""), (1, 1, 1, 1))
                    Color(1, 1, 1, 1)
                    Rectangle(texture=tex, pos=(x - tex.width / 2, y + dp(7)), size=tex.size)
            if self.layer == g.depth and hasattr(g, "map_points"):     # v0.4.0: köy, NPC, görev, evcil hayvan
                for tx_, ty_, name_, col_, kind_ in g.map_points():
                    x, y = self._to_screen(*self._px((tx_ + 0.5) * TILE, (ty_ + 0.5) * TILE))
                    if not (v.x - dp(40) <= x <= v.right + dp(40) and v.y - dp(20) <= y <= v.top + dp(20)):
                        continue
                    r_ = {"village": 7, "quest": 6, "pet": 5, "npc": 3.5}[kind_]
                    Color(0, 0, 0, 1)
                    Rectangle(pos=(x - dp(r_ + 1.5), y - dp(r_ + 1.5)), size=(dp(2 * r_ + 3), dp(2 * r_ + 3)))
                    Color(*col_)
                    Rectangle(pos=(x - dp(r_), y - dp(r_)), size=(dp(2 * r_), dp(2 * r_)))
                    if kind_ in ("village", "quest", "pet") or self.zi >= 3:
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
            # kuzey oku
            tex = self._label_tex("K ^", (1, 0.92, 0.7, 1))
            Color(1, 1, 1, 1)
            Rectangle(texture=tex, pos=(v.right - tex.width - dp(8), v.top - tex.height - dp(6)), size=tex.size)
        p = g.player
        fx, fy = p.facing
        dirs = ["Kuzey", "Kuzeydoğu", "Doğu", "Güneydoğu", "Güney", "Güneybatı", "Batı", "Kuzeybatı"]
        ang = (math.degrees(math.atan2(fx, fy)) + 360 + 22.5) % 360
        rx, ry = self._rel(int(p.x // TILE), int(p.y // TILE))
        if self.mode == "mark":
            hint = "[color=a8f0a0]İşaret koymak için haritada bir yere dokun.[/color]"
        elif self.mode == "erase":
            hint = "[color=ffb0a0]Silmek için beyaz işaretine dokun.[/color]"
        else:
            hint = "Sürükle: kaydır · +/−: yakınlaştır"
        if not self.status.text.startswith("Dokunduğun") or self.mode:
            self.status.text = "Sen: X %d, Y %d · %s yöne bakıyorsun · %s" % (rx, ry, dirs[int(ang // 45)], hint)


class JournalPanel(BasePanel):
    TABS = (("events", "Olaylar"), ("quests", "Görevler"), ("biomes", "Bölgeler"), ("creatures", "Canlılar"),
            ("items", "Koleksiyon"), ("plants", "Bitkiler"), ("fish", "Balıklar"), ("artifacts", "Eserler"),
            ("achievements", "Başarımlar"), ("stats", "İstatistik"))

    def __init__(self, screen, **kw):
        super().__init__(screen, **kw)
        self.tab = "events"
        self.root_box.add_widget(title_label("Keşif Günlüğü"))
        head = GridLayout(cols=5, size_hint_y=None, height=dp(80), spacing=dp(4))    # v0.5.0: iki sıra sekme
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

    def _rows(self, rows, empty):
        box = GridLayout(cols=1, size_hint_y=None, spacing=dp(3))
        box.bind(minimum_height=box.setter("height"))
        for txt, h in rows:
            lbl = Label(text=txt, markup=True, font_size=sp(14), size_hint_y=None, height=dp(h), halign="left",
                        valign="middle", color=TEXT_LIGHT)
            lbl.bind(size=lambda l, s_: setattr(l, "text_size", s_))
            box.add_widget(lbl)
        if not rows:
            box.add_widget(Label(text=empty, size_hint_y=None, height=dp(30), color=TEXT_LIGHT))
        self.sv.add_widget(box)

    def _set_v050(self, key):
        g = self.game
        j = g.journal
        sp_ = self.screen.sprites
        if key in ("plants", "fish", "artifacts"):
            grid = GridLayout(cols=6, size_hint_y=None, spacing=dp(6), padding=dp(4))
            grid.bind(minimum_height=grid.setter("height"))
            if key == "plants":
                from game.farming import CROPS
                ids = list(CROPS)
                book = j.get("plants", {})
                for cid in ids:
                    c = CROPS[cid]
                    found = cid in book
                    sub = "+".join({"spring": "İlk", "summer": "Yaz", "autumn": "Son", "winter": "Kış"}[x]
                                   for x in c["seasons"]) if found else ""
                    grid.add_widget(self._card(sp_.icon(c["yield"][0]), c["name"] if found else "???", sub, found))
                self.summary.text = "%d / %d bitki · ekim, mevsim ve hasat bilgisi" % (len(book), len(ids))
            elif key == "fish":
                from game.fishing import FISH
                book = j.get("fish", {})
                for fid, f in FISH.items():
                    e = book.get(fid)
                    sub = ("x%d · en büyük %.1f cm" % (e["n"], e["max"])) if e else ""
                    grid.add_widget(self._card(sp_.icon("fish_" + fid), f["name"] if e else "???", sub, bool(e)))
                self.summary.text = "%d / %d balık türü yakalandı" % (len(book), len(FISH))
            else:
                from game.archaeology import ARTIFACTS
                book = j.get("artifacts", {})
                for aid, a in ARTIFACTS.items():
                    found = aid in book
                    grid.add_widget(self._card(sp_.icon(aid), a[0] if found else "???", a[2] if found else "",
                                               found))
                self.summary.text = "%d / %d eser bulundu · müzede %d eşya sergileniyor" % (
                    len(book), len(ARTIFACTS), g.museum_count())
            self.sv.add_widget(grid)
            return
        if key == "achievements":
            from game.progress import ACH
            rows = []
            for aid, cat, name, desc, stat, need, rew in ACH:
                done = aid in g.achievements
                have = min(need, g.stat_value(stat))
                rows.append(("%s [b]%s[/b]  [color=a0a0a0]%s[/color]\n%s  [color=%s]%s[/color]" % (
                    "[color=f0d060]•[/color]" if done else "[color=707070]•[/color]", name, cat, desc,
                    "a8f0a0" if done else "e0c070",
                    ("Açıldı (Gün %d)" % g.achievements[aid]) if done else "%d / %d" % (have, need)), 50))
            self.summary.text = "%d / %d başarım açıldı" % (len(g.achievements), len(ACH))
            self._rows(rows, "")
            return
        from game.progress import STAT_NAMES
        rows = []
        for k, (nm, unit) in STAT_NAMES.items():
            v = g.stat_value(k)
            if k == "distance" or k == "boat_distance":
                txt = "%.1f km" % (v / 1000.0) if v >= 1000 else "%d m" % v
            elif k == "play_time":
                txt = "%d sa %d dk" % (v // 60, v % 60)
            else:
                txt = "%d%s" % (v, (" " + unit) if unit else "")
            rows.append(("%s:  [b]%s[/b]" % (nm, txt), 26))
        rows.append(("Mevsim: [b]%s[/b]  ·  Ev konforu: [b]%d/10[/b] (en iyi %d)" % (
            g.season_name, g._comfort, g._comfort_best), 26))
        self.summary.text = "Hayatta kalma istatistikleri"
        self._rows(rows, "")

    def _set(self, key):
        self.tab = key
        for k, b in self.btns.items():
            nm = "ui_btn" if k == key else "ui_btn_wood"
            b.background_normal = ui_path(nm)
        self.sv.clear_widgets()
        j = self.game.journal
        sp_ = self.screen.sprites
        if key in ("plants", "fish", "artifacts", "achievements", "stats"):
            self._set_v050(key)
            return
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
        if key == "quests":                           # v0.4.0 görevler
            box = GridLayout(cols=1, size_hint_y=None, spacing=dp(4))
            box.bind(minimum_height=box.setter("height"))
            g = self.game
            act = g.quests["active"]
            self.summary.text = "%d etkin görev (en fazla 3)  ·  %d tamamlandı  ·  %d köy" % (
                len(act), g.quests["done"], len(g.vstates))
            for q in act:
                npc = g.npcs.get(q["npc"])
                prog = g.quest_progress(q)
                done = prog >= q["n"]
                txt = "[b]%s[/b]  [color=a0a0a0](%s)[/color]\n%s\n[color=%s]İlerleme %d/%d%s[/color]   Ödül: %d Sikke" % (
                    q["title"], npc.name if npc else "?", q["desc"], "a8f0a0" if done else "e0c070", prog, q["n"],
                    " — teslim et!" if done else "", q["reward"]["coin"])
                lbl = Label(text=txt, markup=True, font_size=sp(14), size_hint_y=None, height=dp(70), halign="left",
                            valign="middle", color=TEXT_LIGHT)
                lbl.bind(size=lambda l, s_: setattr(l, "text_size", s_))
                box.add_widget(lbl)
            if not act:
                box.add_widget(Label(text="Etkin görevin yok. Köylerdeki NPC'lerle konuşup \"İş var mı?\" diye sor.",
                                     size_hint_y=None, height=dp(40), color=TEXT_LIGHT))
            self.sv.add_widget(box)
            return
        grid = GridLayout(cols=6, size_hint_y=None, spacing=dp(6), padding=dp(4))
        grid.bind(minimum_height=grid.setter("height"))
        if key == "biomes":
            from game.biomes import BIOME_REV
            live = [b for b in BIOMES if BIOMES[b].get("since") is not None and BIOMES[b]["since"] <= BIOME_REV]
            entries = [(b, BIOMES[b]["name"], None) for b in live]
            planned = [b for b in BIOMES if b not in live]
            self.summary.text = "%d / %d bölge keşfedildi  ·  [color=a0a0a0]%d bölge sonraki güncellemelerde[/color]" % (
                len([b for b in j["biomes"] if b in live]), len(entries), len(planned))
            grid.cols = 3
            for bid, name, _ in entries:
                found = bid in j["biomes"]
                grid.add_widget(self._card(None, name if found else "???",
                                           "Gün %d" % j["biomes"][bid] if found else "Keşfedilmedi", found))
        elif key == "creatures":
            self.summary.text = "%d / %d canlı türü görüldü" % (len(j["creatures"]), len(SPECS))
            from game.ecosystem import eco, CAT_NAMES, TAME_NAMES
            for kind, spec in SPECS.items():
                found = kind in j["creatures"]
                e_ = eco(kind)
                sub = ("%s · %s" % (CAT_NAMES[e_["cat"]], {"full": "Evcil", "trust": "Güven", None: "Yabani"}[e_["tame"]])) \
                    if found else ""
                grid.add_widget(self._card(sp_.tex.get("%s_0" % kind), spec["name"] if found else "???", sub, found))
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
