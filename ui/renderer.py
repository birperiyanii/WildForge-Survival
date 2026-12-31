"""Dünya çizimi. Arazi tek doku, nesneler havuzlanmış dikdörtgenler, gece
karanlığı düşük çözünürlüklü bir ışık maskesi dokusu ile çizilir."""

import math

from game.guard import oops, safe
from kivy.core.text import Label as CoreLabel
from kivy.graphics import (Color, Rectangle, PushMatrix, PopMatrix, Scale,
                           Translate, InstructionGroup)
from kivy.graphics.texture import Texture
from kivy.uix.widget import Widget

from game.config import TILE
from game.biomes import BIOMES
from game.nature import TREE_KINDS
SWAY = {"tall_grass", "flower_red", "flower_yellow", "flower_blue", "fern", "reeds",
        # v1.0.0.3.6 bitkileri
        "mountain_grass", "mountain_flower", "desert_flower", "autumn_flower", "tropical_flower", "sky_bloom",
        "big_leaf", "vine", "edelweiss", "jungle_orchid", "heat_plant", "ash_plant", "swamp_shrub"}
from .sprites import build_chunk_texture, PS
from game.config import CHUNK

DARK_W, DARK_H = 64, 36



_WOOD_TINTS = {}


_MATS = ("stone", "brick")


def mat_tex(sp, name, obj):
    """v1.0.0.3.7: taş/tuğla parçaların kendi dokusu (ad__malzeme), yoksa ahşap doku."""
    m = (obj.get("data") or {}).get("wood") if obj else None
    if m in _MATS:
        return sp.tex.get(name + "__" + m) or sp.tex[name]
    return sp.tex[name]


from game.world import is_big as k_big  # noqa: E402  v1.0.0.3.8


class _MatTex(object):
    def __init__(self, tex, mat):
        self.tex, self.mat = tex, mat

    def __getitem__(self, k):
        if self.mat in _MATS:
            return self.tex.get(k + "__" + self.mat) or self.tex[k]
        return self.tex[k]


def wood_tint(obj):
    """v1.0.0: inşa parçasının odun türüne göre renk çarpanı (sıradan Odun = beyaz)."""
    w = (obj.get("data") or {}).get("wood")
    if not w or w == "wood" or w in _MATS:
        return (1, 1, 1, 1)
    t = _WOOD_TINTS.get(w)
    if t is None:
        from game.woods import WOODS
        hexc = WOODS.get(w, (None, None, None, "#9a6a3e"))[3]
        c = [int(hexc[i:i + 2], 16) for i in (1, 3, 5)]
        base = (0x9a, 0x6a, 0x3e)
        rel = [min(2.0, c[i] / float(base[i])) for i in range(3)]
        m = max(rel)
        t = tuple(min(1.0, v / m * min(1.0, 0.75 + 0.25 * m)) for v in rel) + (1,)
        _WOOD_TINTS[w] = t
    return t

class SpritePool:
    """Her kare yeni grafik nesnesi üretmek yerine sabit bir havuzu yeniden kullanır."""

    def __init__(self, group):
        self.group = group
        self.items = []
        self.used = 0

    def begin(self):
        self.used = 0

    def draw(self, tex, x, y, w, h, rgba=(1, 1, 1, 1), flip=False):
        if self.used >= len(self.items):
            c = Color(1, 1, 1, 1)
            r = Rectangle()
            self.group.add(c)
            self.group.add(r)
            self.items.append((c, r))
        c, r = self.items[self.used]
        self.used += 1
        c.rgba = rgba
        if r.texture is not tex:
            r.texture = tex
        if tex is not None:
            u0, v0, u1, _, _, v1 = tex.tex_coords[0], tex.tex_coords[1], tex.tex_coords[2], 0, 0, tex.tex_coords[5]
            r.tex_coords = (u1, v0, u0, v0, u0, v1, u1, v1) if flip else (u0, v0, u1, v0, u1, v1, u0, v1)
        r.pos = (x, y)
        r.size = (w, h)

    def end(self):
        for c, r in self.items[self.used:]:
            if r.size != (0, 0):
                r.size = (0, 0)


class WorldView(Widget):
    def __init__(self, sprites, **kw):
        super().__init__(**kw)
        self.sprites = sprites
        self.game = None
        self.zoom = 2.0
        self.cam_x = self.cam_y = 0.0
        self._label_cache = {}
        self._dark_buf = bytearray(DARK_W * DARK_H * 4)
        self.dark_tex = Texture.create(size=(DARK_W, DARK_H), colorfmt="rgba")
        self.dark_tex.mag_filter = "linear"
        cv = self.canvas
        cv.add(Color(0.13, 0.29, 0.47, 1))
        self.bg = Rectangle(pos=(0, 0))
        cv.add(self.bg)
        cv.add(PushMatrix())
        self.scale = Scale(1, 1, 1)
        self.trans = Translate(0, 0)
        cv.add(self.scale)
        cv.add(self.trans)
        cv.add(Color(1, 1, 1, 1))
        self.terrain_group = InstructionGroup()
        cv.add(self.terrain_group)
        self.terrain_pool = SpritePool(self.terrain_group)
        from .v1040_waves import WaveLayer
        self.waves = WaveLayer(self)                 # 1.0.0.4: kıyı dalgası (zeminin üstü, nesnelerin altı)
        self.shades = WaveLayer(self, "shadow")      # 1.0.0.4: siyah sıvıdan kıyıya uzanan gölgeler
        self.pools = WaveLayer(self, "pool")         # 1.0.0.4: Kırmızı Sıvı ve karışımların kendi hareketi
        for ly in (self.waves, self.shades, self.pools):
            if ly.rc is not None:
                cv.add(ly.rc)
        self.chunk_tex = {}
        self.floor_group = InstructionGroup()
        self.obj_group = InstructionGroup()
        self.fx_group = InstructionGroup()
        cv.add(self.floor_group)
        cv.add(self.obj_group)
        cv.add(self.fx_group)
        cv.add(PopMatrix())
        self.dark_color = Color(1, 1, 1, 0)
        self.dark_rect = Rectangle(texture=self.dark_tex)
        self.flash_color = Color(0.8, 0, 0, 0)
        self.flash_rect = Rectangle()
        self.rain_group = InstructionGroup()
        self.bright_color = Color(0, 0, 0, 0)          # v0.3.1 parlaklık ayarı
        self.bright_rect = Rectangle()
        for ins in (self.dark_color, self.dark_rect, self.rain_group, self.bright_color, self.bright_rect,
                    self.flash_color, self.flash_rect):
            cv.add(ins)
        self.fov = 1.0
        self.brightness = 1.0
        self.quality = "medium"
        self.rain_pool = SpritePool(self.rain_group)
        import random as _r
        self._fx = {}
        self._drops = [(_r.random(), _r.random(), _r.uniform(0.7, 1.3)) for _ in range(90)]
        self.floor_pool = SpritePool(self.floor_group)
        self.obj_pool = SpritePool(self.obj_group)
        self.fx_pool = SpritePool(self.fx_group)
        self._frame = 0
        self.bind(size=self._resize)

    def on_touch_down(self, touch):
        g = self.game
        if g is not None and g.build is not None and self.collide_point(*touch.pos):
            wx, wy = self.screen_to_world(*touch.pos)
            g.build_set_cursor(int(wx // TILE), int(wy // TILE))
            return True
        if g is not None and getattr(self, "link44", None) and self.collide_point(*touch.pos) and getattr(self, "screen_ref", None) is not None:
            from .v1044_dev import tap_world                    # 1.0.0.4.4: devre parçasını dokunarak bağlama
            if tap_world(self.screen_ref, *self.screen_to_world(*touch.pos)):
                return True
        if g is not None and g.rules.get("creative") and g.__dict__.get("_creative", {}).get("tool") \
                and self.collide_point(*touch.pos) and getattr(self, "screen_ref", None) is not None:
            wx, wy = self.screen_to_world(*touch.pos)            # v0.6.0: yaratıcı araç dokunulan karoya
            self.screen_ref.creative_tap(int(wx // TILE), int(wy // TILE))
            return True
        return super().on_touch_down(touch)

    def set_game(self, game):
        self.game = game
        self.chunk_tex = {}
        self._world_ref = game.world if game else None

    def _draw_terrain(self, w, vw, vh):
        """Görünen chunk dokularını çizer; eksik dokuları kare başına en fazla 2 tane üretir."""
        cs = CHUNK * TILE
        cx0, cx1 = int(self.cam_x // cs), int((self.cam_x + vw) // cs)
        cy0, cy1 = int(self.cam_y // cs), int((self.cam_y + vh) // cs)
        tp = self.terrain_pool
        tp.begin()
        built = 0
        stale = self.__dict__.setdefault("_stale_tex", set())
        g = self.game
        tint = g.season_tint() if hasattr(g, "season_tint") else (1, 1, 1)
        if getattr(g.world, "apocalypse", False) and not getattr(g, "depth", 0):   # v0.6.0 Kıyamet atmosferi
            z = getattr(g, "zone", 0)
            k = (0.9, 0.84, 0.82) if z < 2 else (0.92, 0.76, 0.72)
            tint = (tint[0] * k[0], tint[1] * k[1], tint[2] * k[2])
        m = max(tint)
        trgba = (tint[0] / m, tint[1] / m, tint[2] / m, 1)          # v0.5.0 mevsim rengi
        for cy in range(cy0, cy1 + 1):
            for cx in range(cx0, cx1 + 1):
                key = (cx, cy)
                tex = self.chunk_tex.get(key)
                if tex is None and built < 2:
                    tex = build_chunk_texture(w, cx, cy)
                    self.chunk_tex[key] = tex
                    built += 1
                elif key in stale and built < 3:
                    tex = build_chunk_texture(w, cx, cy)
                    self.chunk_tex[key] = tex
                    stale.discard(key)
                    built += 1
                if tex is not None:
                    self._trgba40 = trgba
                    tp.draw(tex, cx * cs, cy * cs, cs, cs, trgba)
                else:
                    tp.draw(self.sprites.white, cx * cs, cy * cs, cs, cs, (0.3, 0.45, 0.25, 1))
        if hasattr(g, "season") and g.climate() == "temperate" and g.season == "winter":     # kırağı/kar örtüsü
            tp.draw(self.sprites.white, cx0 * cs, cy0 * cs, (cx1 - cx0 + 1) * cs, (cy1 - cy0 + 1) * cs,
                    (0.92, 0.95, 1.0, 0.22))
        if g.__dict__.get("_heights"):                    # v0.6.0 PDF: Yaratıcı yükseklik gölgesi ve yamaç kenarı
            from game.creative_ext import height_overlay
            for hx, hy, rgba, edge in height_overlay(g, cx0 * CHUNK, cy0 * CHUNK, cx1 * CHUNK + CHUNK,
                                                     cy1 * CHUNK + CHUNK):
                if edge:
                    tp.draw(self.sprites.white, hx * TILE, hy * TILE, TILE, TILE * 0.22, rgba)
                else:
                    tp.draw(self.sprites.white, hx * TILE, hy * TILE, TILE, TILE, rgba)
        tp.end()
        ws = self.__dict__.pop("_wave_stale", ())
        for ly in (self.waves, self.shades, self.pools):
            ly.stale.update(ws)
            ly.draw(w, cx0, cx1, cy0, cy1, trgba, g.play_time, self.quality == "low", self.chunk_tex)
        if len(self.chunk_tex) > 80:      # bellek: uzaktaki dokuları bırak
            pcx, pcy = (cx0 + cx1) // 2, (cy0 + cy1) // 2
            for k in [k for k in self.chunk_tex if max(abs(k[0] - pcx), abs(k[1] - pcy)) > 4]:
                del self.chunk_tex[k]

    def _resize(self, *a):
        # Küçük ekranda da yaklaşık 13 karo yükseklik görünür
        # Piksel kaymasını önlemek için ölçek, sanat pikseli tam sayı olacak biçimde yuvarlanır
        z = max(1.0, self.height / (TILE * 12.0)) / max(0.5, self.fov)
        self.zoom = max(0.5, round(z * PS) / PS)
        self.chunk_tex = {} if getattr(self, "_last_zoom", None) not in (None, self.zoom) else self.chunk_tex
        self._last_zoom = self.zoom
        self.sync_load_radius()
        self.bg.size = self.size
        self.bright_rect.size = self.size
        self.dark_rect.size = self.size
        self.flash_rect.size = self.size

    def view_tiles(self):
        """Ekrana sığan yarı genişlik ve yükseklik (karo)."""
        return int(self.width / self.zoom / TILE / 2.0) + 2, int(self.height / self.zoom / TILE / 2.0) + 3

    def sync_load_radius(self):
        """1.0.0.4.3: görüş alanı 3x'e kadar açılır; ekranda görünen bütün bölüm yüklü tutulur. Misafir, gördüğü
        genişliği Host'a bildirir."""
        from game import config as C
        if self.width < 200:
            return
        w, h = self.view_tiles()
        need = (max(w, h) + 15) // 16
        base = getattr(C, "BASE_LOAD_R", 2)
        C.CHUNK_LOAD_R = max(base, need, getattr(C, "GUEST_LOAD_R", 0))
        C.CHUNK_KEEP_R = C.CHUNK_LOAD_R + 1
        g = getattr(self, "game", None)
        if g is not None and getattr(g, "is_client", False) and self.__dict__.get("_sent_view") != (id(g), w, h):
            self._sent_view = (id(g), w, h)
            g.do43("view43", w, h)

    show_weather = True          # v1.0.0.3.4 Erişilebilirlik: hava durumunu gizle
    show_effects = True          # v1.0.0.3.4 Erişilebilirlik: oyun içi efektler (parçacık, kare efektleri)

    def set_options(self, fov=1.0, brightness=1.0, quality="medium"):
        """Ayarlar: görüş alanı (yakınlaştırma), parlaklık, görüntü kalitesi."""
        self.fov = float(fov)
        self.brightness = float(brightness)
        self.quality = quality
        b = self.brightness
        if b < 1:
            self.bright_color.rgba = (0, 0, 0, min(0.6, (1 - b) * 1.2))
        elif b > 1:
            self.bright_color.rgba = (1, 0.97, 0.9, min(0.2, (b - 1) * 0.4))
        else:
            self.bright_color.a = 0
        self._resize()

    def screen_to_world(self, sx, sy):
        return sx / self.zoom + self.cam_x, sy / self.zoom + self.cam_y

    def _head_bubbles(self):
        try:
            from kivy.app import App
            return App.get_running_app().game_screen.stats.mode == "numbers"
        except Exception:
            return False

    def _text_tex(self, text, size=13, color=(1, 1, 1, 1)):
        key = (text, size, color)
        tex = self._label_cache.get(key)
        if tex is None:
            if len(self._label_cache) > 200:
                self._label_cache.clear()
            lbl = CoreLabel(text=text, font_size=size * 2, color=color, bold=True,
                            outline_width=2, outline_color=(0, 0, 0))
            lbl.refresh()
            tex = lbl.texture
            self._label_cache[key] = tex
        return tex

    # ------------------------------------------------------------------ çizim
    def render(self):
        if self.game is not None:                     # 1.0.0.4.3: ağaçların mevsim görünüşü
            self.sprites.season43 = self.game.season
        g = self.game
        if g is None:
            return
        p = g.player
        z = self.zoom
        vw, vh = self.width / z, self.height / z
        tx_, ty_ = p.x - vw / 2, p.y - vh / 2
        if getattr(self, "smooth_cam", False) and getattr(self, "_cam_f", None) is not None and \
                abs(self._cam_f[0] - tx_) < vw and abs(self._cam_f[1] - ty_) < vh:
            fx_, fy_ = self._cam_f                     # v1.0.0.3.4 beta: yumuşak kamera
            tx_, ty_ = fx_ + (tx_ - fx_) * 0.16, fy_ + (ty_ - fy_) * 0.16
        self._cam_f = (tx_, ty_)
        from .v1040_sky import quake as _qk               # 1.0.0.4: göktaşı sarsıntısı
        qx_, qy_ = _qk(g)
        tx_, ty_ = tx_ + qx_, ty_ + qy_
        self.cam_x = round(tx_ * z) / z
        self.cam_y = round(ty_ * z) / z
        self.scale.x = self.scale.y = z
        self.trans.x = -self.cam_x
        self.trans.y = -self.cam_y
        w = g.world
        if w is not getattr(self, "_world_ref", None):      # katman değişti: dokular yeniden
            self.chunk_tex = {}
            self._world_ref = w
        # v1.0.0.3.6: değişen chunk dokusu silinmez, eskisi çizilirken yerinde yenilenir. Eskiden bütün
        # dokular bir anda silinip kare başına 2 tane üretiliyordu; mağara çökmesi gibi toplu değişikliklerde
        # ekran yeşil karelerle yanıp sönüyor, oyun donmuş gibi görünüyordu.
        stale = self.__dict__.setdefault("_stale_tex", set())
        dirty = getattr(w, "dirty_chunks", None)
        had_dirty = bool(dirty)
        if dirty:
            stale.update(k for k in dirty if k in self.chunk_tex)
            self.__dict__.setdefault("_wave_stale", set()).update(
                (k[0] + dx, k[1] + dy) for k in dirty for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            dirty.clear()
        sp = self.sprites
        if w.tile_over and getattr(self, "_over_n", 0) != len(w.tile_over):
            self._over_n = len(w.tile_over)
            if not had_dirty:
                self._wave_stale = set(self.chunk_tex)
                stale.update(self.chunk_tex)       # set_tile dışından değişiklik: hepsi sırayla yenilenir
        safe("zemin", self._draw_terrain, w, vw, vh)
        tx0, tx1 = int(self.cam_x // TILE) - 1, int((self.cam_x + vw) // TILE) + 2
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        under_roof = w.roof_at(ptx, pty) is not None
        ty0, ty1 = int(self.cam_y // TILE) - 2, int((self.cam_y + vh) // TILE) + 2

        # 1) Zeminler
        fp = self.floor_pool
        fp.begin()
        drawables = []   # (sıralama y'si, çizim fonksiyonu argümanları)
        liquid_fx = self.quality != "low" and vw < 1900          # uzak görüşte sıvı ayrıntısı kapanır (telefon akıcılığı)
        from game.liquids import LIQUID_TILES as _LQ
        from game.biomes import GAS_FLOOR as _GAS, RUBBLE as _RUB
        gas_tiles = []
        self._air_tiles = []
        from .v1040_powder import draw_trail as _dtr
        _dtr(self, fp)                                   # 1.0.0.4: birikintide açılan oluk
        from .v1042_sites import draw_slabs as _ds42, draw_roofs as _dr42
        safe("döşeme", _ds42, self, fp, tx0, tx1, ty0, ty1)              # 1.0.0.4.2: yapıların taş döşemesi
        from .v1044_roofs import shadows as _sh44
        safe("yapı gölgesi", _sh44, self, fp, tx0, tx1, ty0, ty1)
        lt = g.play_time
        for ty in range(ty0, ty1):
            for tx in range(tx0, tx1):
                lq = w.tile_at(tx, ty)
                if lq in _LQ:                        # v1.0.0.3.6: derinlik, şeffaflık, hareket (dalga, kabarcık, akıntı)
                    self._draw_liquid_tile(fp, w, tx, ty, lq, lt, liquid_fx)
                elif lq == _GAS:
                    gas_tiles.append((tx, ty))
                elif lq == _RUB:                     # 1.0.0.4: moloz zemin gibi değil, kaya yığını gibi görünür
                    drawables.append((ty * TILE, 8, (tx, ty)))
                fl = w.floor_at(tx, ty)
                if fl and fl["kind"] == "rail":
                    l, r_, d, u = w.rail_mask(tx, ty)
                    n = l + r_ + d + u
                    if n >= 3:
                        name = "rail_x"
                    elif (l or r_) and (u or d):
                        name = "rail_" + ("n" if u else "s") + ("e" if r_ else "w")
                    elif u or d:
                        name = "rail_v"
                    else:
                        name = "rail_h"
                    fp.draw(sp.tex[name], tx * TILE, ty * TILE, TILE, TILE)
                elif fl and fl["kind"] in ("farmland", "rug"):          # v0.5.0 tarla ve halı
                    if fl["kind"] == "farmland":
                        d_ = fl["data"]
                        wet = d_.get("w", -1) > g.play_time
                        fp.draw(sp.tex["farmland_wet" if wet else "farmland"], tx * TILE, ty * TILE, TILE, TILE)
                        if d_.get("crop"):
                            drawables.append((ty * TILE + 1, 7, fl))
                    else:
                        fp.draw(sp.tex["rug"], tx * TILE, ty * TILE, TILE, TILE)
                elif fl and fl["kind"] == "conveyor43":            # 1.0.0.4.3 Yürüyen Bant ve Su Borusu
                    fp.draw(sp.mech_texture(fl, lt), tx * TILE, ty * TILE, TILE, TILE)
                elif fl and fl["kind"] == "water_pipe":
                    from .v1043_mech import pipe_mask
                    fp.draw(sp.tex["water_pipe_%d" % pipe_mask(w, tx, ty)], tx * TILE, ty * TILE, TILE, TILE)
                elif fl and fl["kind"].startswith("road_"):           # v1.0.0.3.7 ticaret yolları
                    fp.draw(sp.tex.get(fl["kind"]) or sp.tex["floor_inner"], tx * TILE, ty * TILE, TILE, TILE)
                elif fl:
                    x0, y0 = tx * TILE, ty * TILE
                    fp.draw(mat_tex(sp, "floor_inner", fl), x0, y0, TILE, TILE, wood_tint(fl))
                    edge = (0.3, 0.19, 0.1, 1)   # komşusu olmayan kenarlara çerçeve: zeminler kesintisiz birleşir
                    if not w.floor_at(tx - 1, ty): fp.draw(sp.white, x0, y0, 2, TILE, edge)
                    if not w.floor_at(tx + 1, ty): fp.draw(sp.white, x0 + TILE - 2, y0, 2, TILE, edge)
                    if not w.floor_at(tx, ty - 1): fp.draw(sp.white, x0, y0, TILE, 2, edge)
                    if not w.floor_at(tx, ty + 1): fp.draw(sp.white, x0, y0 + TILE - 2, TILE, 2, edge)
                obj = w.obj_at(tx, ty)
                if obj and (obj["tx"], obj["ty"]) == (tx, ty):     # v1.0.0.3.8: 2×2 nesne bir kez çizilir
                    drawables.append((ty * TILE, 0, obj))
        from .v1043_ever import below as _bl43              # 1.0.0.4.3: ekranın altından taşan yüksek yapılar
        _bl43(w, tx0, tx1, ty0, drawables)
        fp.end()

        mount_uid = getattr(g, "mount", None)
        for a in g.animals.animals:
            if a.uid == mount_uid:
                continue                       # binek oyuncuyla birlikte çizilir
            if self.cam_x - 40 < a.x < self.cam_x + vw + 40 and self.cam_y - 40 < a.y < self.cam_y + vh + 40:
                drawables.append((a.y - a.radius, 1, a))
        for n in getattr(g, "active_npcs", ()):           # v0.4.0 NPC'ler
            if not n.inside and self.cam_x - 40 < n.x < self.cam_x + vw + 40 and \
                    self.cam_y - 40 < n.y < self.cam_y + vh + 60:
                drawables.append((n.y - 10, 5, n))
        if g.__dict__.get("kids44"):                                # 1.0.0.4.4: köyün çocukları ve topları
            from .v1044_kids import put_all as _pk44
            safe("çocuklar", _pk44, self, drawables, self.cam_x - 40, self.cam_y - 40, self.cam_x + vw + 40, self.cam_y + vh + 60)
        for c in getattr(g.animals, "carcasses", ()):
            if self.cam_x - 30 < c[0] < self.cam_x + vw + 30 and self.cam_y - 30 < c[1] < self.cam_y + vh + 30:
                drawables.append((c[1] - 4, 6, c))
        if g.__dict__.get("corpses44"):                             # 1.0.0.4.4: yerde kalan cesetler
            from .v1044_corpse import put_all as _pc44
            safe("ceset", _pc44, self, drawables, self.cam_x - 40, self.cam_y - 40, self.cam_x + vw + 40, self.cam_y + vh + 40)
        for b in getattr(g, "bosses", []):
            if b.alive:
                drawables.append((b.y - b.radius, 3, b))
        drawables.append((-1e12 if getattr(g, "ghost", False) else p.y - p.radius, 2, p))     # hayalet hep görünür: her şeyin önünde
        if hasattr(g, "minions_view"):                              # 1.0.0.4: yardımcı canlılar
            drawables += [(q["y"], 9, q) for q in g.minions_view()]
        for rp in getattr(g, "remote_players", {}).values():        # çok oyunculu: diğer oyuncu
            if rp.layer == getattr(g, "depth", 0):
                drawables.append((rp.y - rp.radius, 4, rp))
        from .v1044_roofs import fronts as _fr44                    # 1.0.0.4.4: tapınakların ön cephesi ve kapısı
        safe("cephe", _fr44, self, drawables, tx0, tx1, ty0, ty1)
        drawables.sort(key=lambda d: -d[0])

        # 2) Nesneler, canlılar ve oyuncu (aşağıdakiler önde)
        from .v1044_see import draw_front as _front44, RoofPool as _RP44, ease as _ease44, strength as _str44
        op = self.obj_pool
        op.begin()
        riding = g.ride["oid"] if getattr(g, "ride", None) else None
        boats = {q.boat for q in getattr(g, "remote_players", {}).values() if q.boat} | \
            {q.cart for q in getattr(g, "remote_players", {}).values() if getattr(q, "cart", None)}
        for _, kind, ent in drawables:
            try:                                     # 1.0.0.4.4: çizilemeyen tek nesne kareyi durdurmasın
                if kind == 0:
                    if ent["id"] == riding or ent["id"] == getattr(g, "boat", None) or ent["id"] in boats:
                        continue                 # binilen araba/tekne oyuncuyla birlikte çizilir
                    _front44(self, op, ent, _)
                elif kind == 1:
                    self._draw_animal(op, ent)
                elif kind == 3:
                    self._draw_boss(op, ent)
                elif kind == 4:
                    self._draw_player(op, ent, remote=True)
                    if getattr(ent, "cart", None):                      # 1.0.0.4.1: öteki oyuncu maden arabasında
                        co = w.objects.get(ent.cart)
                        self._put(op, self._ride_tex(co), ent.x, ent.y - 14)
                elif kind == 5:
                    self._draw_npc(op, ent)
                elif kind == 7:
                    self._draw_crop(op, ent)
                elif kind == 10:
                    ent[0](self, op, *ent[1:])
                elif kind == 9:
                    from .v1040_gear import draw_minion
                    draw_minion(self, op, ent)
                elif kind == 8:
                    from .v1040_walls import pile_tex
                    self._put(op, pile_tex(sp, *ent), (ent[0] + 0.5) * TILE, ent[1] * TILE)
                elif kind == 6:
                    ct = sp.tex.get("carcass")
                    if ct is not None:
                        self._put(op, ct, ent[0], ent[1] - 6, (1, 1, 1, min(1.0, ent[3] / 10.0)))
                else:
                    self._draw_player(op, ent)
                    if riding:      # araba önde: oyuncu içinde oturuyor gibi
                        self._put(op, self._ride_tex(w.objects.get(riding)), ent.x, ent.y - 14)
            except Exception:
                oops("çizim:%s" % (ent.get("kind") if isinstance(ent, dict) else kind))
        safe("kervan", self._draw_caravans, op)                                  # v1.0.0.3.7 kervanlar
        from .v1042_sites import draw_over as _dov42, draw_prism as _dpr42
        safe("yapı üstü", _dov42, self, op, tx0, tx1, ty0, ty1)
        safe("prizma", _dpr42, self, op, tx0, tx1, ty0, ty1)
        safe("yapı çatısı", _dr42, self, op, tx0, tx1, ty0, ty1)                       # 1.0.0.4.2 büyük yapıların çatısı
        # Çatılar (içerideyken saydam)
        rop = _RP44(op, p, 0.0 if under_roof else _str44(self, "çatı"))       # 1.0.0.4.4: arkasındayken de açılır
        for ty in range(ty0, ty1):
            for tx in range(tx0, tx1):
                rf = w.roof_at(tx, ty)
                if rf:
                    near = under_roof and abs(tx - ptx) <= 8 and abs(ty - pty) <= 8
                    edge = any(w.roof_at(tx + i, ty + j) is None for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))      # yalnız kenar açılır, içi görünmez
                    (rop if edge else op).draw(mat_tex(sp, "wood_roof", rf), tx * TILE, ty * TILE + 8, TILE, TILE, (1, 1, 1, 0.22 if near else 1))
        _ease44(self, "çatı", rop.hit and not under_roof)
        if self._air_tiles and self.show_effects:      # 1.0.0.4: zehirli / pembe buhar, mor ışık zerreleri
            from .v1040_liquids import air as _air
            _air(op, sp, self._air_tiles, lt, not liquid_fx)
        if gas_tiles:                                  # v1.0.0.3.6: zehirli gaz yerde değil havada, yeşil bulut
            self._draw_gas(op, gas_tiles, lt)
        try:                                           # v1.0.0.3.6: renkli gaz bulutları (mor, mavi, kırmızı...)
            from game.v1036_fluids import gas_zones
            zs = gas_zones(w, self.cam_x, self.cam_y, self.cam_x + vw, self.cam_y + vh)
        except Exception:
            zs = ()
        if zs:
            self._draw_gas_zones(op, zs, lt)
        if g.__dict__.get("_gas_bombs"):              # v1.0.0.3.7: fırlatılan gaz şişesi
            from .v1037_liquids import draw_bombs
            draw_bombs(self, op)
        cst = g.__dict__.get("_creative") if g.rules.get("creative") else None
        if cst and cst.get("tool") and not g.dead:               # v0.6.0: araç alanı vurgusu
            from game.creative import TOOL_AREA
            cur = cst.get("cursor") if g.play_time - cst.get("cursor_t", -9) < 3.0 else None
            ctx, cty = cur or g.front_tile()
            r = cst["radius"] if TOOL_AREA.get(cst["tool"]) else 0
            x0, y0, n = (ctx - r) * TILE, (cty - r) * TILE, (2 * r + 1) * TILE
            op.draw(sp.white, x0, y0, n, n, (0.4, 0.9, 1, 0.16))
            for (ax, ay, aw, ah) in ((x0, y0, n, 2), (x0, y0 + n - 2, n, 2), (x0, y0, 2, n), (x0 + n - 2, y0, 2, n)):
                op.draw(sp.white, ax, ay, aw, ah, (0.4, 0.9, 1, 0.9))
        from .v1040_sky import draw_ground as _dgr
        safe("krater", _dgr, self, op, tx0, tx1, ty0, ty1)                   # 1.0.0.4: kızgın krater ve düşecek yer
        from .v1041_fx import draw_air as _da41
        safe("sıcak bölge", _da41, self, op, tx0, tx1, ty0, ty1)                  # 1.0.0.4.1: sıcak bölge ve canlı maden parıltısı
        if not g.dead:
            from .v1040_feel import draw_target as _dtg
            _dtg(self, op)                               # 1.0.0.4: kazılacak / yükseltilecek karo işareti
            if g.build is not None:
                if g.build["remove"]:
                    tx, ty = g.build_target()
                    tgt = g.build_remove_target()
                    col = (1, 0.25, 0.25, 0.45) if tgt else (1, 1, 1, 0.2)
                    op.draw(sp.white, tx * TILE, ty * TILE, TILE, TILE, col)
                    op.draw(sp.white, tx * TILE, ty * TILE, TILE, 2, (1, 0.2, 0.2, 0.9))
                    op.draw(sp.white, tx * TILE, ty * TILE + TILE - 2, TILE, 2, (1, 0.2, 0.2, 0.9))
                else:
                    prev = g.build_preview()
                    if prev:
                        k, tx, ty, ok, _, rot = prev
                        self._ghost(op, k, tx, ty, ok, rot)
            else:
                prev = g.placement_preview()
                if prev:
                    k, tx, ty, ok = prev
                    self._ghost(op, k, tx, ty, ok, 0)
            if getattr(g, "s_place", None):                     # v1.0.0.3.7 yerleşim yapısı önizlemesi
                self._settle_ghost(op)
        from .v1043_mech import draw_over as _dm43
        safe("mekanizma", _dm43, self, op)                                           # 1.0.0.4.3: bağ çizgileri, ışın, su damlaları
        op.end()

        # 3) Efektler: yerdeki eşyalar, parçacıklar, yüzen yazılar
        xp = self.fx_pool
        xp.begin()
        bob_t = g.play_time
        for d in w.drops:
            if not (self.cam_x - 20 < d["x"] < self.cam_x + vw + 20 and self.cam_y - 20 < d["y"] < self.cam_y + vh + 20):
                continue
            hop = math.sin(max(0.0, d["pop"]) / 0.35 * math.pi) * 10 if d["pop"] > 0 else 0
            bob = math.sin(bob_t * 3 + d["id"]) * 1.5
            xp.draw(sp.shadow, d["x"] - 7, d["y"] - 4, 14, 5, (1, 1, 1, 1))
            xp.draw(sp.icon(d["item"]), round(d["x"] - 10), round(d["y"] - 2 + hop + bob), 20, 20)
            if d["n"] > 1:
                tex = self._text_tex(str(d["n"]), 10)
                xp.draw(tex, d["x"] + 2, d["y"] - 6 + hop + bob, tex.width / 2 / self._dk(tex), tex.height / 2 / self._dk(tex))
        circ = sp.tex.get("zone_circle")
        for b in getattr(g, "bosses", []):            # boss saldırı uyarıları (kırmızı alanlar)
            for z in b.zones:
                k = 1 - max(0.0, z["t"]) / max(0.01, z["T"])
                col = (1, 0.85, 0.2, 0.25 + 0.35 * k) if z.get("warn") else (1, 0.15, 0.1, 0.18 + 0.45 * k)
                if z["shape"] == "circle":
                    xp.draw(circ, z["x"] - z["r"], z["y"] - z["r"], z["r"] * 2, z["r"] * 2, col)
                else:
                    n = 5
                    for i in range(n):
                        t_ = (i + 0.5) / n - 0.5
                        cx_, cy_ = z["x"] + z["fx"] * z["len"] * t_, z["y"] + z["fy"] * z["len"] * t_
                        rr = z["w"] / 2
                        xp.draw(circ, cx_ - rr, cy_ - rr, rr * 2, rr * 2, col)
        for a in g.animals.animals:                    # ağır/alan saldırısı hazırlığı
            if getattr(a, "windup", 0) > 0:
                rr = (a.radius + 22) if a.spec.get("style") == "heavy" else 72
                xp.draw(circ, a.x - rr, a.y - rr, rr * 2, rr * 2, (1, 0.2, 0.1, 0.5 - a.windup * 0.4))
        from .v1040_gear import draw_shot as _shot24, draw_over as _over24
        from .v1043_hp import draw_small as _small_hp
        for pr in getattr(g, "projectiles", []):
            if _shot24(self, xp, pr):                         # 1.0.0.4: ok, büyü, alan ve diyar silahları
                continue
            tex = sp.tex.get("proj_" + pr["kind"]) or sp.tex.get("proj_rock")
            if tex is not None:
                w_, h_ = tex.width * PS / self._dk(tex), tex.height * PS / self._dk(tex)
                xp.draw(tex, pr["x"] - w_ / 2, pr["y"] - h_ / 2, w_, h_, (1, 1, 1, 1), flip=pr["vx"] < 0)
        _over24(self, xp)
        _small_hp(self, xp)
        for x, y, _, _, life, col in (g.particles if self.show_effects else ()):
            xp.draw(sp.white, x - 1.5, y - 1.5, 3, 3, (col[0], col[1], col[2], min(1, life * 3)))
        for kind, x, y, t, sc in (getattr(g, "fx_anims", ()) if self.show_effects else ()):  # kare animasyonlu efektler
            dur = g.FX_DUR.get(kind, 0.5)
            tex = sp.tex.get("fxa_%s_%d" % (kind, min(5, int(t / dur * 6))))
            if tex is not None:
                sz = 34 * sc
                a_ = {"fog": 0.55, "wind": 0.8}.get(kind, 1.0)
                if kind == "fog":                                  # sis yavaşça belirip söner
                    a_ *= min(1.0, t / 0.6, (dur - t) / 0.8)
                xp.draw(tex, x - sz / 2, y - sz * 0.35, sz, sz, (1, 1, 1, max(0.0, a_)))
        from .v1040_feel import draw_portal_arrows as _dpa, draw_pickups as _dpk
        from .v1040_sky import draw_sky as _dsk
        safe("gökyüzü", _dsk, self, xp)                                    # 1.0.0.4: ateş topu, krater kıvılcımı
        safe("toplama", _dpk, self, xp)                                    # 1.0.0.4: çantaya giren kazı malzemesi
        safe("yön oku", _dpa, self, xp, tx0, tx1, ty0, ty1)                # 1.0.0.4: ip ve çukurun üstünde yön oku
        for x, y, text, ttl in g.floaters:
            tex = self._text_tex(text)
            tw, th = tex.width / 2 / self._dk(tex), tex.height / 2 / self._dk(tex)
            xp.draw(tex, x - tw / 2, y, tw, th, (1, 1, 1, min(1, ttl * 2)))
        xp.end()

        safe("karanlık", self._draw_darkness, g)
        safe("yağmur", self._draw_rain, g)
        # v1.0.0.3.8 (cihaz notu): sürekli etkilerde (kanama vb.) kızarma hafif ve yumuşak geçişli
        tgt = p.hurt_flash * (0.22 if getattr(p, "hurt_soft", False) else 0.8)
        cur = self.flash_color.a
        self.flash_color.a = tgt if tgt >= cur and not getattr(p, "hurt_soft", False) else cur + (tgt - cur) * 0.25

    def _draw_gas_zones(self, op, zones, t):
        """Renkli gaz bulutu: çok tonlu yumuşak kenarlı parçalar; ortası yoğun, kenara doğru şeffaflaşır."""
        from game.v1036_fluids import GASES
        from .v1040_liquids import gas_puff, drift             # 1.0.0.4: bulut ağır ağır süzülür
        puff = gas_puff(self.sprites)
        dx_, dy_ = drift(t)
        n = 4 if self.quality == "low" else 7
        for zx, zy, r, kind in zones:
            col = GASES[kind]["color"]
            dark = kind == "shadow_gas"
            thin = 0.55 if kind == "toxic_gas" else 1.0       # 1.0.0.4.1: içindeki zehirli cevher seçilsin
            h = int(zx * 7 + zy * 13) & 1023
            zx, zy = zx + dx_, zy + dy_
            for i in range(n):
                ph = h * 0.017 + i * 1.9
                ang = i * 2.39996
                dd = (0.15 + 0.5 * ((i * 37 + h) % 10) / 10.0) * r
                cx = zx + math.cos(ang) * dd + math.sin(t * 0.35 + ph) * 8
                cy = zy + math.sin(ang) * dd * 0.75 + math.cos(t * 0.3 + ph) * 6
                rr = r * (0.9 + 0.25 * math.sin(t * 0.6 + ph))
                op.draw(puff, cx - rr, cy - rr * 0.8, rr * 2, rr * 1.6,
                        (col[0], col[1], col[2], ((0.5 if dark else 0.30) + 0.06 * math.sin(t * 0.7 + ph)) * thin))
            op.draw(puff, zx - r * 0.6, zy - r * 0.45, r * 1.2, r * 0.9,
                    (col[0] * 0.8, col[1] * 0.8, col[2] * 0.8, 0.55 if dark else 0.32 * (0.3 if thin < 1 else 1)))     # yoğun öz

    def _draw_gas(self, op, tiles, t):
        """Zehirli gaz: her karoda ağır ağır dönen, kenarları yumuşak yeşil bulut parçaları. Bulutlar karo
        sınırını aşar, birbirine karışır; yoğun kısımda koyulaşır, kenarda incelir."""
        from .v1040_liquids import gas_puff, drift             # 1.0.0.4: bulut ağır ağır süzülür
        puff = gas_puff(self.sprites)                          # çok tonlu geçiş
        dx_, dy_ = drift(t)
        low = self.quality == "low"
        for tx, ty in tiles:
            h = (tx * 73856093 ^ ty * 19349663) & 1023
            n = 1 if low else 2
            for i in range(n):
                ph = h * 0.013 + i * 2.4
                sp_ = 0.35 + (h % 7) * 0.04
                ox = math.sin(t * sp_ + ph) * 9 + (i - 0.5) * 10
                oy = math.cos(t * sp_ * 0.8 + ph * 1.3) * 6 + 6 + i * 6
                r = 50 + ((h >> (3 + i)) % 5) * 5 + math.sin(t * 0.9 + ph) * 4
                a = 0.34 + 0.08 * math.sin(t * 0.7 + ph * 2)
                cx, cy = tx * TILE + TILE / 2 + ox + dx_, ty * TILE + TILE / 2 + oy + dy_
                op.draw(puff, cx - r / 2, cy - r / 2, r, r, (0.5, 0.95, 0.25, a))
            if not low and h % 3 == 0:                   # koyu öz: gazın yoğun yerleri
                r = 30
                cx = tx * TILE + TILE / 2 + math.sin(t * 0.5 + h) * 5 + dx_
                cy = ty * TILE + TILE / 2 + 10 + math.cos(t * 0.6 + h) * 4 + dy_
                op.draw(puff, cx - r / 2, cy - r / 2, r, r, (0.3, 0.62, 0.12, 0.4))

    def _draw_liquid_tile(self, fp, w, tx, ty, lq, lt, fx):
        """v1.0.0.3.6: sıvının derinliği ve şeffaflığı. Sığ su dibi (kum, çakıl) gösterir; derin su koyulaşır.
        Lav opak ve parlaktır, kenarında kabuk bağlar; zehirli su yeşil ve bulanıktır, kabarcıklar çıkarır."""
        from game import liquids as L
        sp = self.sprites
        wh = sp.white
        d = L.depth_at(w, tx, ty)
        grp = L.GROUP[lq]
        from . import v1040_liquids as LQ
        x0, y0 = tx * TILE, ty * TILE
        hh = int(L.bubble_phase(tx, ty, 0.0) * 97)
        pf = sp.puff
        # v1.0.0.3.6: derinlik tonları zemin dokusunda çok tonlu geçişle (sprites._liquid_gradient) çizilir;
        # burada yalnız dipteki küçük taşlar, kıyı köpüğü ve hareket kalır.
        waves = grp == "water" and self.waves.active((tx // CHUNK, ty // CHUNK))   # 1.0.0.4: kıyı dalgası çiziyor
        if waves:
            pass
        elif grp == "water":
            if d == 1 and hh % 3 == 0:                   # sığ: dipte çakıl görünür
                fp.draw(pf, x0 + 6 + hh % 13, y0 + 6 + hh % 11, 6, 5, (0.5, 0.46, 0.36, 0.35))
            # kıyı: kare çizgi yerine yumuşak, dalgalanan köpük
            for dx_, dy_ in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                if w.tile_at(tx + dx_, ty + dy_) not in L.LIQUID_TILES:
                    k = 0.5 + 0.5 * math.sin(lt * 1.3 + tx * 1.1 + ty * 0.7 + dx_ * 2 + dy_)
                    fw = TILE * (1.1 if dy_ else 0.45)
                    fh = TILE * (0.45 if dy_ else 1.1)
                    fxx = x0 + TILE / 2 + dx_ * TILE * 0.42 - fw / 2
                    fyy = y0 + TILE / 2 + dy_ * TILE * 0.42 - fh / 2
                    fp.draw(pf, fxx, fyy, fw, fh, (0.95, 0.98, 1.0, 0.18 + 0.12 * k))
        elif grp == "marsh":                             # 1.0.0.4: çamur kabarcıkları (v1040_liquids)
            LQ.marsh(fp, sp, tx, ty, d, lt, fx)
            return
        elif grp == "energy":                            # 1.0.0.4: ışık halkaları
            if fx:
                LQ.energy(fp, sp, tx, ty, d, lt, fx)
            return
        elif grp == "lava":                              # 1.0.0.4: yalnız kabarcıklar
            LQ.lava(fp, sp, tx, ty, d, lt, fx)
            return
        elif grp in LQ.SURF or grp in LQ.STILL:          # 1.0.0.4: karışımlar ve Kırmızı Sıvı
            if fx and grp in LQ.SURF:
                LQ.SURF[grp](fp, sp, tx, ty, d, lt, fx)
            return
        elif grp == "poison":
            if d == 1 and hh % 3 == 0:                   # sığ zehir: bulanık dip
                fp.draw(pf, x0 + 5 + hh % 11, y0 + 7 + hh % 9, 6, 5, (0.2, 0.28, 0.1, 0.4))
        if grp in LQ.AIR:                                # 1.0.0.4: havaya yükselen buhar / ışık zerreleri (render sonunda)
            self._air_tiles.append((tx, ty, d, grp))
            return
        if not fx:
            return
        if grp == "water":                               # dalga parıltısı
            ph = lt * 1.6 + tx * 0.9 + ty * 1.7
            a_ = 0.10 + 0.08 * math.sin(ph)
            off = (math.sin(ph * 0.5) * 0.5 + 0.5) * (TILE - 14)
            if not waves:
                fp.draw(sp.puff, x0 + off - 2, y0 + 7 + (tx % 3) * 6, 16, 4, (0.85, 0.95, 1.0, a_ * 1.6))
            fl = w.river_flow(tx, ty) if grp == "water" and hasattr(w, "river_flow") else None
            if fl is not None:                           # nehir: akış yönünde kayan köpük izleri
                for k in range(2):
                    u = (lt * (0.45 + abs(fl[0]) * 0.2 + abs(fl[1]) * 0.2) + (hh + k * 37) / 97.0) % 1.0
                    cx = x0 + TILE / 2 + (u - 0.5) * TILE * fl[0] * 1.6 + (k - 0.5) * 9 * fl[1]
                    cy = y0 + TILE / 2 + (u - 0.5) * TILE * fl[1] * 1.6 - (k - 0.5) * 9 * fl[0]
                    al = 0.45 * math.sin(u * math.pi)
                    fp.draw(wh, cx - 2, cy - 1, 4, 2, (0.92, 0.97, 1.0, al))
                    fp.draw(wh, cx - 2 - fl[0] * 4, cy - 1 - fl[1] * 4, 3, 2, (0.92, 0.97, 1.0, al * 0.6))

    def _draw_station_state(self, pool, obj, cx, by):
        """İstasyon çalışıyorsa ilerleme çubuğu; çıktıda ürün varsa üstünde salınan ürün simgesi."""
        g = self.game
        d = obj["data"]
        wh = self.sprites.white
        q = d.get("q") or []
        top = by + 44
        if q:
            job = q[0]
            tot = job[2] if len(job) > 2 else max(job[1], 0.01)
            frac = max(0.0, min(1.0, 1.0 - job[1] / max(0.01, tot)))
            pool.draw(wh, cx - 15, top, 30, 5, (0.12, 0.08, 0.05, 0.85))
            pool.draw(wh, cx - 14, top + 1, 28 * frac, 3, (0.5, 0.85, 0.35, 1))
        out = [s_ for s_ in (d.get("out") or []) if s_]
        if out:
            bob = math.sin(g.play_time * 3 + obj["tx"]) * 2
            pool.draw(wh, cx - 12, top + 8 + bob, 24, 22, (0.1, 0.07, 0.04, 0.75))
            pool.draw(self.sprites.icon(out[0][0]), cx - 10, top + 9 + bob, 20, 20)

    def _draw_submerged(self, pool, p, tex, body_y):
        """v1.0.0.3.6: sıvının içindeki oyuncunun alt gövdesi sıvının rengiyle örtülür (şeffaflığa göre)."""
        g = self.game
        li = g.liquid_here() if hasattr(g, "liquid_here") else None
        if not li:
            return
        grp, d, spec = li
        h = tex.height * PS / self._dk(tex)
        line = body_y + h * spec["submerge"][d]
        r, gg, b = spec["color"]
        a_ = 0.28 + 0.66 * (1.0 - spec["clarity"])
        wh = self.sprites.white
        pool.draw(wh, round(p.x - 11), round(body_y - 2), 22, round(line - body_y + 2), (r, gg, b, a_))
        hl = (1.0, 0.95, 0.75, 0.75) if grp == "lava" else (0.92, 0.97, 1.0, 0.6)
        for ww, dy, al in ((34, -2, 0.45), (26, 0, 0.9), (18, 1, 0.6)):   # sıvı yüzeyi: basık halka
            pool.draw(wh, round(p.x - ww / 2), round(line + dy), ww, 2, (r, gg, b, min(1.0, a_ + 0.1) * al))
        pool.draw(wh, round(p.x - 12), round(line + 1), 24, 1, hl)
        if p.moving:                                     # su halkaları
            circ = self.sprites.tex.get("zone_circle")
            if circ is not None:
                u = (g.play_time * 1.6) % 1.0
                rr = 12 + u * 14
                pool.draw(circ, p.x - rr, line - rr * 0.35, rr * 2, rr * 0.7, (hl[0], hl[1], hl[2], 0.35 * (1 - u)))

    # ------------------------------------------------------------ v1.0.0.3.7 yerleşim ve ticaret çizimi
    def _settle_tex(self, btype, style, lvl):
        from game.v1037.settlement import bld_sprite
        return self.sprites.tex.get(bld_sprite(btype, style, lvl)) or self.sprites.tex.get("vh_wood")

    def _draw_settle(self, pool, obj):
        k = obj["kind"]
        if k == "s_block":
            return
        sp = self.sprites
        d = obj.get("data") or {}
        cx = (obj["tx"] + 0.5) * TILE
        by = obj["ty"] * TILE
        if k == "s_center":
            tier = int(d.get("tier", 1))
            st = d.get("style", "wood")
            name = "v_banner_" + st if st in ("ash", "glow") else "v_banner"
            if tier >= 3:
                self._put(pool, sp.tex.get("v_oasis_well" if st == "oasis" else "v_well") or sp.tex["rock"],
                          cx + TILE, by + 2)
            self._put(pool, sp.tex.get(name) or sp.tex["rock"], cx, by + 2)
            return
        from game.v1037.settlement import B, COLORS
        btype = d.get("type")
        if btype not in B:
            return
        tex = self._settle_tex(btype, d.get("style", "wood"), int(d.get("lvl", 1)))
        foot = d.get("foot") or [[obj["tx"], obj["ty"]]]
        xs = [c[0] for c in foot]
        cx = (min(xs) + max(xs) + 1) / 2.0 * TILE
        g = self.game
        rec = g.settlement(d.get("sid")) if hasattr(g, "settlement") else None
        b = rec["buildings"].get(d.get("bid")) if rec else None
        rgba = COLORS.get(d.get("color", "natural"), COLORS["natural"])[1]
        if b and b.get("dmg", 0) > 25:
            v = 1.0 - min(0.4, (b["dmg"] - 25) / 160.0)
            rgba = (rgba[0] * v, rgba[1] * v * 0.92, rgba[2] * v * 0.88, 1)
        shake = g.hit_fx.get(obj["id"], 0)
        if shake:
            cx += math.sin(shake * 90) * 2
        if obj["kind"] == "cargo_wagon" and getattr(g, "ride", None):       # 1.0.0.4.1: vagon arabayı akıcı izler
            ox_, oy_ = g.wagon_offset41(obj["id"])
            cx, by = cx + ox_, by + oy_
        if B[btype]["base"] in ("fence", "wall", "gate") and len(foot) > 1:
            for c in foot:
                self._put(pool, tex, (c[0] + 0.5) * TILE, c[1] * TILE + 2, rgba)
        else:
            self._put(pool, tex, cx, by + 2, rgba)
        emb = B[btype].get("emb")
        if emb:
            ic = sp.icon(emb)
            pool.draw(ic, round(cx - 9), by + 26, 18, 18, (1, 1, 1, 0.95))
        if int(d.get("lvl", 1)) >= 3:
            bn = sp.tex.get("v_banner")
            if bn is not None:
                self._put(pool, bn, cx + TILE * 1.1, by + 2, (1, 1, 1, 1), scale=0.7)

    def _settle_ghost(self, pool):
        g = self.game
        prev = g.settle_place_preview()
        if not prev:
            return
        foot, ok, _why = prev
        sp = self.sprites
        col = (0.4, 1, 0.4, 0.3) if ok else (1, 0.3, 0.3, 0.3)
        for (x, y) in foot:
            pool.draw(sp.white, x * TILE, y * TILE, TILE, TILE, col)
        rec = g.settlement(g.s_place["sid"])
        tex = self._settle_tex(g.s_place["type"], rec["style"] if rec else "wood", 1)
        xs = [c[0] for c in foot]
        ys = [c[1] for c in foot]
        self._put(pool, tex, (min(xs) + max(xs) + 1) / 2.0 * TILE, min(ys) * TILE + 2,
                  (0.5, 1, 0.5, 0.6) if ok else (1, 0.45, 0.45, 0.6))

    def _ride_tex(self, obj):
        """1.0.0.4.3: binilen Maden Arabası ya da Yük Vagonu."""
        if obj is not None and obj["kind"] == "cargo_wagon":
            return self.sprites.obj_texture(obj)
        from .v1037_liquids import dyed_body, new_dye
        return dyed_body(self.sprites.tex["minecart"], new_dye(obj))

    def _draw_caravans(self, pool):
        g = self.game
        tr = getattr(g, "trade", None)
        if not tr or getattr(g, "depth", 0) != 0:
            return
        sp = self.sprites
        p = g.player
        from game.v1037.trade import PACK_ANIMAL
        for r in tr["routes"].values():
            pos = g.caravan_pos(r)
            if not pos:
                continue
            x, y = pos[0] * TILE, pos[1] * TILE
            if abs(x - p.x) > 900 or abs(y - p.y) > 600:
                continue
            rec = g.settlement(r["a"])
            animal = PACK_ANIMAL.get(rec.get("biome") if rec else "", "horse")
            fr = int(g.play_time * 4) % 2
            at = sp.tex.get("%s_%d" % (animal, fr)) or sp.tex.get("horse@bay_%d" % fr)
            from .v1043_npcs import look as look43
            bio = (rec.get("biome") if rec else "") or "green_forest"
            fr3 = int(g.play_time * 6) % 3
            mt = (look43(sp, bio, "merchant", False, False, "right", fr3) or (None,))[0] or \
                sp.tex.get("npc_merchant_right_%d" % fr3) or sp.tex.get("player_right_0")
            if r["method"] in ("cargo_cart", "horse_cart", "caravan_wagon", "hand_cart"):
                ct = sp.tex.get("minecart")
                if ct is not None:
                    self._put(pool, ct, x - 18, y)
            if at is not None:
                self._put(pool, at, x + 10, y)
            if mt is not None:
                self._put(pool, mt, x - 30, y)
            gt = (look43(sp, bio, "guard", False, False, "right", fr3) or (None,))[0] or sp.tex.get("npc_guard_right_%d" % fr3)
            from game.v1037.trade import CARAVANS
            for k in range(min(2, CARAVANS[r["caravan"]]["guards"])):
                if gt is not None:
                    self._put(pool, gt, x + 34 + k * 16, y - 4)

    def _ghost(self, pool, kind, tx, ty, ok, rot):
        sp = self.sprites
        rgba = (0.4, 1, 0.4, 0.65) if ok else (1, 0.3, 0.3, 0.65)
        pool.draw(sp.white, tx * TILE, ty * TILE, TILE, TILE, (rgba[0], rgba[1], rgba[2], 0.25))
        if kind == "wood_wall":                      # v0.5.1: duvarın oturacağı kenar önizlenir
            g = self.game
            self._draw_wall(pool, tx, ty, g.placement_wall_side(tx, ty, rot)[0], rot % 2, rgba, mat=g.build_wood())
            return
        tex = self._piece_tex(kind, tx, ty, rot)
        from game.world import FLIP_ROTATABLE
        self._put(pool, tex, (tx + 0.5) * TILE, ty * TILE, rgba, flip=kind in FLIP_ROTATABLE and rot % 2 == 1)

    def _draw_wall(self, pool, tx, ty, side, rot, rgba=(1, 1, 1, 1), shake=0.0, mat=None):
        """v0.5.1 duvar: ince (12 px) duvar, ya karonun bir kenarında (s/n/w/e) ya da ortasında. Ortadaki
        duvarlar komşularına kollarla bağlanır (L, T ve + köşeler); kenar duvarları köşede üst üste biner."""
        t = _MatTex(self.sprites.tex, mat)
        T, H, F = TILE, 6.0, 28.0
        x0, y0 = tx * T + shake, ty * T

        def hseg(xa, xb, y):
            pool.draw(t["wall_face"], xa, y - H - F, xb - xa, F, rgba)
            pool.draw(t["wall_cap_h"], xa, y - H, xb - xa, 2 * H, rgba)

        def vseg(x, ya, yb, face=True):
            if face:
                pool.draw(t["wall_face"], x - H, ya - F, 2 * H, F, rgba)
            pool.draw(t["wall_cap_v"], x - H, ya, 2 * H, yb - ya, rgba)
        w = self.game.world
        if side.startswith("x"):                     # v1.0.0 köşe direği (komşu kenar duvarlarını birleştirir)
            px_ = x0 + (T if "e" in side[1:] else 0)
            py_ = y0 + (T if "n" in side[1:] else 0)
            pool.draw(t["wall_face"], px_ - H, py_ - H - F, 2 * H, F, rgba)
            pool.draw(t["wall_post"], px_ - H, py_ - H, 2 * H, 2 * H, rgba)
            return
        if side != "c":                              # bir ya da birden çok kenar (köşede L)
            for c in ("n", "w", "e", "s"):           # arkadakiler önce çizilir
                if c not in side:
                    continue
                if c == "s":
                    hseg(x0 - H, x0 + T + H, y0)
                elif c == "n":
                    hseg(x0 - H, x0 + T + H, y0 + T)
                else:
                    x = x0 if c == "w" else x0 + T
                    below = w.obj_at(tx, ty - 1)
                    cont = bool(below and below["kind"] == "wood_wall" and c in w.wall_side(below)) or "s" in side
                    vseg(x, y0 - (H if not cont else 0), y0 + T + H, face=not cont)
            return
        else:
            l, r_, d, u = w.wall_mask(tx, ty)
            cx, cy = x0 + T / 2.0, y0 + T / 2.0
            if not (l or r_ or d or u):
                if rot == 1:
                    vseg(cx, y0, y0 + T)
                else:
                    hseg(x0, x0 + T, cy)
                return
            if d:
                vseg(cx, y0, cy + H, face=False)
            elif u:
                pool.draw(t["wall_face"], cx - H, cy - H - F, 2 * H, F, rgba)
            if u:
                vseg(cx, cy - H, y0 + T, face=False)
            if l:
                hseg(x0, cx + H, cy)
            if r_:
                hseg(cx - H, x0 + T, cy)
            pool.draw(t["wall_post"], cx - H, cy - H, 2 * H, 2 * H, rgba)

    def _piece_tex(self, kind, tx, ty, rot, state=""):
        """Duvar/kapı için komşulara göre yatay/dikey görünüm seçer."""
        sp = self.sprites
        if kind in ("wood_wall", "wood_door"):
            l, r, d, u = self.game.world.wall_mask(tx, ty)
            if kind == "wood_door":
                vert = (u or d) and not (l or r) if (l or r or u or d) else rot == 1
                name = "wood_door_v" if vert else "wood_door"
                return sp.tex[name + ("_open" if state == "open" else "")]
            return sp.tex["wall_v" if ((u or d) and not (l or r)) or (not (l or r or u or d) and rot == 1) else "wall_h"]
        if kind == "bed":
            return sp.tex["bed_v" if rot else "bed"]
        if kind == "rail":                           # 1.0.0.4.4: ray önizlemesi (tek adlı doku yok, oyunu durduruyordu)
            return sp.tex["rail_h"]
        t = sp.tex.get(kind)
        return t if t is not None else sp.icon(kind)

    def _dk(self, tex):
        """Dokunun yoğunluğu (Gerçekçi pakette 3× ayrıntılı görseller aynı dünya boyunda çizilir)."""
        return self.sprites.hd.get(id(tex), 1)

    def _put(self, pool, tex, cx, by, rgba=(1, 1, 1, 1), flip=False, lift=0, scale=1.0):
        """Dokuyu yatayda cx'e ortalayıp tabanı by'ye oturtarak çizer (sanat pikseline hizalı)."""
        k = self.sprites.hd.get(id(tex), 1)                 # kullanıcı sayfası görselleri yüksek yoğunluklu
        w, h = tex.width * PS * scale / k, tex.height * PS * scale / k
        x = round((cx - w / 2) / PS) * PS
        pool.draw(tex, x, by - lift, w, h, rgba, flip)

    def _draw_crop(self, pool, fl):
        from game.farming import stage_of
        d = fl["data"]
        st = stage_of(d.get("g", 0))
        tex = self.sprites.tex.get("crop_%s_%d" % (d["crop"], st))
        if tex is None:
            return
        rgba = (0.85, 0.75, 0.45, 1) if d.get("sick") else (1, 1, 1, 1)
        g = self.game
        cx = (fl["tx"] + 0.5) * TILE
        if st >= 2:
            cx += round(math.sin(g.play_time * 2.0 + fl["tx"]) * 0.6) * PS
        self._put(pool, tex, cx, fl["ty"] * TILE + 1, rgba)
        if st == 3 and int(g.play_time * 2 + fl["tx"]) % 4 == 0:      # olgun: küçük parıltı
            pool.draw(self.sprites.white, cx + 6, fl["ty"] * TILE + 34, 3, 3, (1, 1, 0.7, 0.9))

    def _draw_obj(self, pool, obj):
        if obj["kind"] in ("s_bld", "s_block", "s_center"):     # v1.0.0.3.7 yerleşim yapıları
            self._draw_settle(pool, obj)
            return
        if obj["kind"].startswith("s42_"):                      # 1.0.0.4.2 yapı parçaları
            from .v1042_sites import draw_obj as _do42
            _do42(self, pool, obj)
            return
        if obj["kind"].startswith("ev_"):                       # 1.0.0.4.3 Tarım ve Doğa
            from .v1043_ever import draw_obj as _do43
            _do43(self, pool, obj)
            return
        sp = self.sprites
        g = self.game
        tex = sp.obj_texture(obj, g.play_time)
        if obj["kind"] in ("display_case", "display_shelf", "aquarium", "pedestal", "terrarium"):    # v0.5.0 sergi
            cx = (obj["tx"] + 0.5) * TILE
            self._put(pool, tex, cx, obj["ty"] * TILE + 2)
            it = obj["data"].get("item")
            if it:
                ic = sp.icon(it)
                y = obj["ty"] * TILE + {"display_case": 18, "display_shelf": 26, "aquarium": 16,
                                        "pedestal": 22, "terrarium": 15}[obj["kind"]]
                bob = math.sin(g.play_time * 2 + obj["tx"]) * 1.5 if obj["kind"] in ("aquarium", "terrarium") else 0
                if obj["kind"] == "terrarium":           # v1.0.0.3.6 canlı sergi: canlı içeride kıpırdar
                    y += abs(math.sin(g.play_time * 3.1 + obj["ty"])) * 3
                pool.draw(ic, round(cx - 10 + bob), y, 20, 20, (1, 1, 1, 0.92 if obj["kind"] not in ("aquarium", "terrarium")
                                                                else 0.85))
            return
        cx = (obj["tx"] + 0.5) * TILE
        by = obj["ty"] * TILE
        if k_big(obj):
            cx -= TILE / 2.0                         # v1.0.0.3.8: 2×2 nesne kapladığı iki sütunun ortasında
        shake = g.hit_fx.get(obj["id"], 0)
        if shake:
            cx += math.sin(shake * 90) * 2
        k = obj["kind"]
        rgba = wood_tint(obj)                        # v1.0.0: odun türü (çam, palmiye, ...) rengi
        if k.startswith("v_"):                       # v0.4.0 köy yapısı
            if k == "v_block":
                return
            d = obj["data"]
            fw = {"v_tower": 2, "v_well": 2, "v_oasis_well": 2, "v_stall": 2}.get(k, 1)
            if fw == 2:
                cx -= TILE / 2.0
            st = getattr(g, "vstates", {}).get(d.get("vid"))
            dmg = st.get("damage", 0) if st else 0
            if dmg > 25 and k in ("v_house", "v_barn", "v_tower", "v_fence", "v_stall"):
                v = 1.0 - min(0.35, (dmg - 25) / 200.0)
                rgba = (v, v * 0.92, v * 0.88, 1)
            self._put(pool, tex, cx, by + 2, rgba)
            return
        if k == "wood_fence":
            l, r_, d_, u = g.world.fence_mask(obj["tx"], obj["ty"])
            vert = (u or d_) and not (l or r_)
            self._put(pool, mat_tex(sp, "wood_fence_v" if vert else "wood_fence", obj), cx, by + 2, rgba)
            return
        if k in TREE_KINDS or k in ("rock", "boulder", "stump") or k.endswith("_boulder"):
            from game.world import OBJ_SPECS
            r = max(0.0, obj["hp"] / OBJ_SPECS[k]["hp"])
            if r < 1:   # hasar aldıkça koyulaşır
                v = 0.6 + 0.4 * r
                rgba = (v + 0.1 * (1 - r), v, v, 1)
        if k == "wood_wall":
            self._draw_wall(pool, obj["tx"], obj["ty"], g.world.wall_side(obj), obj.get("rot", 0), rgba,
                            shake=cx - (obj["tx"] + 0.5) * TILE, mat=(obj.get("data") or {}).get("wood"))
        elif k == "wood_door":
            self._put(pool, self._piece_tex(k, obj["tx"], obj["ty"], obj.get("rot", 0), obj["state"]), cx, by, rgba)
        elif k in TREE_KINDS:
            from game.world import OBJ_SPECS
            r_ = max(0.0, min(1.0, obj["hp"] / float(OBJ_SPECS[k]["hp"] or 1)))
            # v1.0.0.3.4: ağaç vurdukça kademe kademe incelir ve eğilir (yavaş yavaş kırılma)
            sc = 1.0 if r_ >= 0.99 else (0.94 if r_ > 0.66 else (0.88 if r_ > 0.33 else 0.8))
            tilt = 0 if r_ > 0.66 else (PS if r_ > 0.33 else 2 * PS)
            self._put(pool, tex, cx + tilt, by, rgba, lift=6, scale=sc)
        elif k in SWAY:     # rüzgârda salınım (çayırda daha güçlü)
            amp = 2.0 if g.biome == "meadow" else 1.0
            off = round(math.sin(g.play_time * 2.2 + obj["tx"] * 0.9 + obj["ty"] * 0.4) * amp) * PS
            self._put(pool, tex, cx + off, by + 2, rgba)
        else:
            from game.world import FLIP_ROTATABLE
            flip = k in FLIP_ROTATABLE and obj.get("rot", 0) == 1
            d_ = obj.get("data") or {}
            # v1.0.0.3.8: büyük cevherin kendi çizimi olmayan pakette (Klasik vb.) küçük çizim büyütülür
            sc_ = 1.35 if d_.get("big") and self.sprites.tex.get("big_%s_stone" % k) is None else 1.0
            self._put(pool, tex, cx, by + 2, rgba, lift=0, flip=flip, scale=sc_)
            if k == "beehive":                            # 1.0.0.4.3: arılar uçuşur; bal hazırsa peteği damlar
                self._draw_hive(pool, obj, cx, by)
            if d_.get("q") or d_.get("out"):              # v1.0.0.3.6 istasyonun kendi üretimi: durum işareti
                self._draw_station_state(pool, obj, cx, by)
            if k in ("cave_entrance", "mine_entrance"):   # v1.0.0.3.4: giriş uzaktan anlaşılsın (salınan işaret)
                top = by + 2 + self.sprites.size(tex)[1]
                ic = self.sprites.ui.get("ui_ic_cave" if k == "cave_entrance" else "ui_ic_pickaxe")
                if ic is not None:
                    bob = math.sin(g.play_time * 3.0 + obj["tx"]) * 3
                    pool.draw(ic, cx - 11, top + 4 + bob, 22, 22, (1, 0.92, 0.6, 0.95))

    def _draw_hive(self, pool, obj, cx, by):
        g, d = self.game, obj.get("data") or {}
        t = g.play_time
        if g.season != "winter" and d.get("fl", 2) >= 2:
            for i in range(3):
                a = t * (1.6 + i * 0.5) + i * 2.1
                x, y = cx + math.cos(a) * (15 + i * 4), by + 24 + math.sin(a * 1.7) * 11
                pool.draw(self.sprites.white, x, y, 4, 3, (1, 0.8, 0.2, 1))
                pool.draw(self.sprites.white, x + 1, y + 3, 2, 2, (1, 1, 1, 0.75))
        if d.get("n", 0) > 0:
            ic = self.sprites.icon("honey")
            pool.draw(ic, cx - 11, by + 48 + math.sin(t * 3 + obj["tx"]) * 2, 22, 22)

    def _draw_body(self, pool, p, f, tex, rgba, by, remote=False):
        """v0.5.0 karakter görünümü: gri tonlu katmanlar seçilen renklerle boyanır."""
        g = self.game
        look = getattr(p if remote else g, "look", None)      # 1.0.0.4: öteki oyuncunun kendi görünümü
        t = self.sprites.tex
        if not look or "pc_body_down_0" not in t:
            self._put(pool, tex, p.x, by, rgba)
            return
        from game.transport import SKIN_TONES, HAIR_COLORS, EYE_COLORS, CLOTH_COLORS
        d = p.dir
        a = rgba[3]
        hurt = rgba[0] == 1 and rgba[1] < 0.7

        def col(c):
            r, g_, b = c[0] / 255.0, c[1] / 255.0, c[2] / 255.0
            if hurt:
                r, g_, b = min(1, r * 1.2 + 0.2), g_ * 0.6, b * 0.6
            return (r, g_, b, a)
        from game.character import player_layers, pose_offset            # v1.0.0.1 ortak katman listesi
        from . import v1043_look as L43                       # 1.0.0.4.3: kadın bedeni, zırhın altındaki saç ve kıyafet
        worn = L43.worn(p if remote else g)
        look = L43.under(look, worn)
        layers = player_layers(look, d, f, (SKIN_TONES, HAIR_COLORS, EYE_COLORS, CLOTH_COLORS))
        ox, oy = pose_offset(look, g.play_time, getattr(p, "moving", False))
        px_, by = p.x + ox * PS, by + oy * PS
        for name, c in layers:
            lt = t.get(name)
            if lt is not None:
                self._put(pool, L43.layer(name, lt, look, d, worn), px_, by, col(c) if c else (1, 1, 1, a))

    def _animal_tex(self, a, f):
        t = self.sprites.tex
        k = a.spec.get("sprite", a.kind)            # v1.0.0.3.4: mod canlısı temel türün çizimini kullanır
        if k != a.kind:
            mt = t.get("%s_%d" % (a.kind.replace(":", "_").replace(".", "_").replace("-", "_"), f))
            return mt or t.get("%s_%d" % (k, f)) or t["rabbit_0"]
        if a.state == "broken":
            return t.get(a.kind + "_broken") or t.get("%s_0" % a.kind)
        if a.variant:
            vt = t.get("%s@%s_%d" % (a.kind, a.variant, f))
            if vt is not None:
                return vt
        return t.get("%s_%d" % (a.kind, f)) or t["rabbit_0"]

    def _draw_animal(self, pool, a):
        if a.kind == "tguard":                                  # 1.0.0.4.2 Tapınak Muhafızı
            from .v1042_sites import draw_guard as _dg42
            _dg42(self, pool, a)
            return
        moving = abs(a.vx) + abs(a.vy) > 1
        f = int(a.anim * 2) % 2 if moving or a.ambient else 0
        up43 = None
        if a.spec.get("hop"):                                   # 1.0.0.4.3 balçıklar zıplayarak ilerler
            from game.v1043.ooze43 import hop as _hop43
            up43 = _hop43(a, self.game.play_time) if moving else None
            f = 0 if up43 is None else 1
        if a.state in ("graze", "eat", "drink") and int(a.anim * 2 + a.timer * 3) % 2:
            f = 1                                          # beslenme: baş aşağı/yukarı
        tex = self._animal_tex(a, f)
        rgba = (1, 0.5, 0.5, 1) if a.hurt > 0 else (1, 1, 1, 1)
        sc = (0.62 if a.age == "baby" else 1.0) * getattr(a, "size_k", 1.0)      # v1.0.0 genetik boyut
        if a.hidden > 0:
            rgba = (rgba[0], rgba[1], rgba[2], 0.45)       # çalıda saklanıyor
        pet = a.pet
        if pet and pet.get("ko"):
            rgba = (0.6, 0.6, 0.65, 0.85)
        if a.ambient and a.spec.get("habitat") == "water":     # balık: su yüzeyinin altında
            self._put(pool, tex, a.x, a.y - 4, (0.8, 0.9, 1, 0.75), flip=a.face_left)
            return
        if a.ambient:      # uçan canlı: yerde küçük gölge, kendisi havada
            h = 14 + math.sin(a.bob) * 3
            pool.draw(self.sprites.shadow, a.x - 4, a.y - 2, 8, 3, (1, 1, 1, 0.5))
            self._put(pool, tex, a.x, a.y + h, rgba, flip=a.face_left, scale=sc)
            if pet:
                self._tag(pool, a.x, a.y + h + 22, pet["name"], (0.7, 1, 0.7, 1))
            return
        lift = 0
        if a.state in ("sleep", "rest", "sit", "ko") and not moving:
            lift = 2                                       # yatıyor: biraz alçak
        if up43 is not None:
            lift = -math.sin(up43 * math.pi) * 9
            pool.draw(self.sprites.shadow, a.x - a.radius, a.y - a.radius * sc - 3, a.radius * 2, a.radius * .6, (1, 1, 1, .45))
        from .v1040_powder import sink_px, cover            # 1.0.0.4 Tozlu Kar: canlı boyuna göre batar
        snk = sink_px(self.game.world, a.x, a.y, tex.height * PS * sc / self._dk(tex))
        if snk:
            self._put(pool, tex, a.x, a.y - a.radius * sc - 3 - snk, rgba, flip=a.face_left, scale=sc)
            cover(self, pool, a.x, a.y - a.radius * sc - 3, tex.width * PS * sc / self._dk(tex) / 2 + 4, snk)
            rgba = (1, 1, 1, 0)
        self._put(pool, tex, a.x, a.y - a.radius * sc - 3 - lift, rgba, flip=a.face_left, scale=sc)
        top = a.y - a.radius * sc - 3 + tex.height * PS * sc / self._dk(tex)
        if a.state == "sleep" or (pet and pet.get("ko")):
            zt = self._text_tex("z", 11, (0.85, 0.9, 1, 1))
            bob = (self.game.play_time * 1.5 + a.uid) % 1.0
            pool.draw(zt, a.x + 6, top + bob * 8, zt.width / 2, zt.height / 2, (1, 1, 1, 1 - bob))
        if a.kind.startswith("ev_l_"):                      # 1.0.0.4.3 çiftlik hayvanı: ürünü hazır / hasta
            from .v1043_ever import ready_live as _rl43
            _rl43(self, pool, a, top)
        if pet:
            gear = pet.get("gear")
            if gear:                                       # v1.0.0: fular / tasma görünür
                from game.petgear import GEAR
                h_ = top - a.y
                for slot, k_ in (("cosmetic", 0.0), ("collar", 0.08)):
                    iid = gear.get(slot)
                    if iid:
                        col = GEAR[iid].get("color", (0.55, 0.33, 0.18))
                        if slot == "collar" and pet.get("collar_dye"):
                            from game.v1043.dyes43 import rgb
                            col = rgb(pet["collar_dye"]) or col
                        if slot == "collar":                   # 1.0.0.4.3: tasma boyunda durur (sırtta değil)
                            from .v1037_liquids import neck
                            nx, ny, nh = neck(tex)
                            k = PS * sc / self._dk(tex)
                            wd = 3 * k * self._dk(tex) / 2
                            bx = a.x + (nx - tex.width / 2.0) * k * (-1 if a.face_left else 1) - wd / 2
                            by = a.y - a.radius * sc - 3 - lift
                            pool.draw(self.sprites.white, bx, by + (ny - nh) * k, wd, nh * k, tuple(v * 0.72 for v in col) + (1,))
                            pool.draw(self.sprites.white, bx, by + (ny - nh * 0.55) * k, wd, nh * k * 0.55, col + (1,))
                            continue
                        pool.draw(self.sprites.white, a.x - 5, a.y + h_ * (0.42 - k_), 10, 3, col + (1,))
            p = self.game.player
            if (a.x - p.x) ** 2 + (a.y - p.y) ** 2 < 220 * 220:
                self._tag(pool, a.x, top + 2, pet["name"], (0.7, 1, 0.7, 1))
        elif a.tame > 0 or a.trust:
            ht = self.sprites.tex.get("fx_heart")
            n_ = 1 if a.trust else min(5, int(a.tame + 0.5))
            if ht is not None:
                w_ = ht.width * PS * 0.75 / self._dk(ht)
                for i in range(n_):
                    pool.draw(ht, a.x - n_ * w_ / 2 + i * w_, top + 2, w_, ht.height * PS * 0.75 / self._dk(ht),
                              (1, 1, 1, 1 if a.trust else 0.85))

    label_rects = ()         # ekrandaki hedef yazısı ve bildirim (HudExtras yazar)

    def label_hits(self, x, y, w, h):
        """Dünya koordinatındaki kutu ekrandaki yazılardan birine değiyor mu?"""
        z = self.zoom
        sx, sy = (x - self.cam_x) * z, (y - self.cam_y) * z
        return any(sx < q[0] + q[2] and q[0] < sx + w * z and sy < q[1] + q[3] and q[1] < sy + h * z
                   for q in self.label_rects)

    def _tag(self, pool, x, y, text, col, stack=False):
        tex_ = self._text_tex(text, 10, col)
        w_, h_ = tex_.width / 2.0, tex_.height / 2.0
        if stack:                                        # 1.0.0.4.3: yan yana köylülerin adları üst üste binmez
            from .v1043_look import TAGS
            y = TAGS.lift(x - w_ / 2, y, w_, h_)
        pool.draw(tex_, round(x - w_ / 2), round(y), w_, h_)

    def _draw_npc(self, pool, n):
        sp_ = self.sprites
        fr = (1 + int(n.anim) % 2) if n.moving else (1 if n.state in ("work", "fight") and int(n.anim) % 2 else 0)
        d = n.dir
        from .v1043_npcs import npc_look                     # 1.0.0.4.3: biyoma, mesleğe, kişiye göre görünüş
        q43 = npc_look(sp_, self.game, n, d, fr)
        tex = q43[0] if q43 else sp_.tex.get("npc_%s_%s_%d" % (n.prof, d, fr)) or sp_.tex["player_%s_%d" % (d, fr)]
        rgba = (1, 0.6, 0.6, 1) if n.hurt > 0 else (1, 1, 1, 1)
        if n.state == "ko":
            rgba = (0.6, 0.6, 0.65, 0.9)
        self._put(pool, tex, n.x, n.y - 12, rgba, bool(q43 and q43[1]))
        p = self.game.player
        if (n.x - p.x) ** 2 + (n.y - p.y) ** 2 < 200 * 200:
            from game.npcs import PROFS
            self._tag(pool, n.x, n.y + 38, "%s · %s" % (n.name, PROFS[n.prof]["name"]), (1, 0.92, 0.6, 1), stack=True)
        if n.bubble_t > 0 and n.bubble:
            bt = self._text_tex(n.bubble, 12, (1, 1, 1, 1))
            pool.draw(sp_.white, n.x - bt.width / 4 - 3, n.y + 50, bt.width / 2 + 6, bt.height / 2 + 2,
                      (0.1, 0.08, 0.06, 0.75))
            pool.draw(bt, n.x - bt.width / 4, n.y + 51, bt.width / 2, bt.height / 2)

    def _draw_player(self, pool, p, remote=False):
        """1.0.0.4: bir seviyelik basamakta gövde alçalır / yükselir ve sendeler (ui/v1040_feel.py)."""
        from .v1040_feel import step_pose, track_remote
        if remote:
            from game.v1039.ground import terrain_of
            track_remote(p, terrain_of(self.game.world), 1 / 30.0)
        dy, lean = step_pose(p)
        from .v1040_powder import sink_px, cover            # 1.0.0.4 Tozlu Kar: dizine kadar batar
        if not remote and getattr(self.game, "ghost", False):
            from .v1044_ghost import draw
            return draw(self, pool, p)
        ride = not remote and (self.game.boat is not None or getattr(self.game, "veh", None) is not None or
                               self.game.mount is not None or getattr(self.game, "fly", False))
        s = 0 if ride else sink_px(self.game.world, p.x, p.y, 48)
        if not dy and not lean and not s:
            return self._draw_player0(pool, p, remote)
        x, y = p.x, p.y
        fx, fy = p.facing
        p.x, p.y = x + fx * lean, y + dy + fy * lean * 0.5 - s
        try:
            return self._draw_player0(pool, p, remote)
        finally:
            p.x, p.y = x, y
            if s:
                cover(self, pool, x, y - p.radius - 2, 22, s)

    def _draw_player0(self, pool, p, remote=False):
        f = (1 + int(p.anim) % 2) if p.moving else 0
        tex = self.sprites.tex["player_%s_%d" % (p.dir, f)]
        blink = p.invuln > 0 and int(p.invuln * 8) % 2 == 0
        hurt_c = (1, 0.86, 0.86, 1) if getattr(p, "hurt_soft", False) else (1, 0.6, 0.6, 1)
        rgba = hurt_c if p.hurt_flash > 0 else (1, 1, 1, 0.5 if blink else 1)
        g = p if remote else self.game          # uzak oyuncu: kendi eşyası/ekipmanı (RemoteAvatar)
        if not remote and getattr(self.game, "ghost", False):
            rgba = (0.78, 0.9, 1.0, 0.42)        # v1.0.0.3.4 Acımasız hayalet seyirci
        if remote:
            rgba = (0.75, 0.88, 1.0, 0.45) if not p.connected else ((1, 0.6, 0.6, 1) if p.hurt_flash > 0
                                                                     else (0.92, 0.97, 1.0, 1))
        it = g.selected_item()
        from game.items import ITEMS as _IT
        held = it and (it in ("axe", "pickaxe", "club", "spear", "torch", "miner_lantern") or
                       _IT[it]["cat"] in ("weapon", "tool"))
        from .v1040_gear import anim_of, draw_attack, armor_layer
        an24 = anim_of(g, remote)                       # 1.0.0.4: diyar silahının kendi saldırı animasyonu
        tool_tex = self.sprites.icons.get(it) if held and an24 is None else None
        if it == "endless_lantern" and not remote:      # 1.0.0.4.4: gündüz açıkta sönük durur
            from game.v1044.lights44 import lit as _lit44
            tool_tex, fen44 = None, self.sprites.tex["ov_fener_%d" % int(_lit44(g, it))]
        else:
            fen44 = self.sprites.tex["ov_fener_%d" % int(p.light44 > 80)] if it == "endless_lantern" else None
            tool_tex = None if fen44 is not None else tool_tex
        if not remote and getattr(g, "g24", None) and g.g24["stealth"] > 0:
            rgba = (rgba[0], rgba[1], rgba[2], 0.42)    # gizlenen oyuncu saydam
        if remote and p.hidden:
            rgba = (rgba[0], rgba[1], rgba[2], 0.42)
        if an24 is not None and p.dir == "up":
            draw_attack(self, pool, p, an24)
        fx, fy = p.facing
        swing = 1.0 if p.action_cd > 0.15 else 0.0
        def tool():
            if fen44 is not None:                       # elden sarkan fener: yüzü kapatmaz
                ox = {"down": 8, "up": -22, "left": -20, "right": 6}[p.dir]
                pool.draw(fen44, round((p.x + ox) / PS) * PS, p.y - p.radius + 6 + (2 if f else 0), 7 * PS, 9 * PS, rgba)
                return
            if tool_tex is not None:
                tx = p.x + fx * (8 + swing * 6)
                ty = p.y + 4 + fy * (2 + swing * 4)
                pool.draw(tool_tex, round(tx - 12), round(ty), 24, 24, (1, 1, 1, 1),
                          flip=(p.dir == "left") != bool(_IT[it].get("metal43")))   # 1.0.0.4.3 ikonları sola bakar
        if p.dir == "up":
            tool()
        lift24 = 0.0                                    # zırh katmanı gövdeyle birlikte yükselir / batar
        mnt = None if remote else (g.mounted_pet() if hasattr(g, "mounted_pet") else None)
        bt = g.boat_obj() if getattr(g, "boat", None) else None
        if bt is not None:                     # v0.5.0 sal/tekne: araç altta, oyuncu içinde
            from .v1037_liquids import dyed_body, new_dye
            btex = dyed_body((self.sprites.obj_texture(bt) if bt.get("tx") is not None else None) or self.sprites.tex[bt["kind"]], new_dye(bt))
            bob = round(math.sin(g.play_time * 2.4) * 1.0) * PS
            self._put(pool, btex, p.x, p.y - 14 + bob, (1, 1, 1, 1), flip=(p.dir == "left"))
            self._draw_body(pool, p, f, tex, rgba, p.y - p.radius + 2 + bob, remote)
            lift24 = 4 + bob
        elif mnt is not None:                    # v0.4.0 binek: hayvan altta, oyuncu üstünde
            mf = int(mnt.anim * 2) % 2 if p.moving else 0
            mt = self._animal_tex(mnt, mf)
            self._put(pool, mt, p.x, p.y - mnt.radius - 3, (1, 1, 1, 1), flip=(p.dir == "left"))
            p_lift = mt.height * PS * 0.55 / self._dk(mt)
            self._draw_body(pool, p, f, tex, rgba, p.y - p.radius - 2 + p_lift, remote)
            lift24 = p_lift
        else:
            sink = 0.0
            li = None if remote else (g.liquid_here() if hasattr(g, "liquid_here") else None)
            if li:                               # v1.0.0.3.6: sıvıya batan gövde (derinliğe göre)
                sink = tex.height * PS / self._dk(tex) * li[2]["submerge"][li[1]] * 0.45
                if li[1] >= li[2]["swim_from"]:
                    sink += round(math.sin(g.play_time * 3.2)) * PS * 0.5
            self._draw_body(pool, p, f, tex, rgba, p.y - p.radius - 2 - sink, remote)
            lift24 = -sink
        # v0.3.0: kuşanılan zırh karakterde görünür (miğfer, göğüslük, kalkan)
        eq = getattr(g, "equipment", {})
        show_armor = (getattr(g, "look", None) or {}).get("armor", True)
        by24 = p.y - p.radius - 2 + lift24
        for slot, lift in (("legs", 0), ("chest", 0), ("head", 0)) if show_armor else ():
            it2 = eq.get(slot)
            if it2 and it2[0] == "miner_lantern":           # 1.0.0.4.4: başa takılan fener, saç açıkta kalır
                on44 = int(getattr(p, "lamp44", False))
                if not remote:
                    from game.v1044.lights44 import head_on
                    on44 = int(head_on(g))
                self._put(pool, self.sprites.tex["ov_lamp_%s_%d" % (p.dir, on44)], p.x, by24, rgba)
                continue
            if it2 and armor_layer(self, pool, slot, it2, p, f, rgba, p.x, by24):
                continue
            if it2:
                mat = _IT[it2[0]].get("material", "leather")
                ov = self.sprites.tex.get("ov_%s_%s" % (slot, mat))
                if ov is not None:
                    from .v1037_liquids import tint as _dye, _meta_dye, _grey
                    dy_ = _meta_dye(it2)
                    if slot == "chest" and (getattr(g, "look", None) or {}).get("gender") == "female":
                        from .v1043_look import fit
                        ov = fit(ov, "down")
                    self._put(pool, _grey(ov) if dy_ else ov, p.x, p.y - p.radius - 2 + lift, _dye(rgba, dy_),
                              flip=(p.dir == "left"))       # v1.0.0.3.7: boyalı kıyafet
        if show_armor and eq.get("cape"):               # 1.0.0.4.3: pelerin de görünür
            from .v1043_look import draw_cape
            draw_cape(pool, g, p, f, rgba, p.x, by24)
        if not remote and mnt is None and bt is None:
            self._draw_submerged(pool, p, tex, p.y - p.radius - 2 - sink)
        sh = eq.get("offhand")
        if sh and p.dir != "up":
            stex = self.sprites.icons.get(sh[0])
            if stex is not None:
                a_ = 1.0 if g.blocking else 0.9
                ox = -10 if p.dir != "left" else 10
                pool.draw(stex, round(p.x + ox - 9), round(p.y - 4 + (6 if g.blocking else 0)), 18, 18, (1, 1, 1, a_))
        if p.dir != "up":
            tool()
        if an24 is not None:
            if p.dir != "up":
                draw_attack(self, pool, p, an24)
        elif getattr(g, "attack_anim", 0) > 0:          # vuruş yayı
            fr = min(5, int((1.0 - g.attack_anim / 0.18) * 6))   # kullanıcının 6 karelik kılıç darbesi
            st = self.sprites.tex.get("fxa_slash_%d" % fr) or self.sprites.tex.get("fx_slash")
            if st is not None:
                pool.draw(st, round(p.x + fx * 26 - 20), round(p.y + fy * 22 - 12), 40, 40,
                          (1, 1, 1, 1), flip=(fx < 0))
        br = getattr(p, "breath", 100.0)
        if not remote and br < 99.5 and self._head_bubbles():   # v1.0.0.3.7: sol üstte; yalnız "Rakam" kipinde başta
            bt, be = self.sprites.hud.get("breath"), self.sprites.hud.get("breath_empty")
            if bt is not None:
                n = int(math.ceil(br / 10.0))
                sz = 10
                x0 = p.x - 5 * (sz + 1) + 0.5
                for i in range(10):
                    tex = bt if i < n else be
                    if tex is not None:
                        pool.draw(tex, round(x0 + i * (sz + 1)), round(p.y + 36), sz, sz,
                                  (1, 1, 1, 1) if i < n else (1, 1, 1, 0.95))
        if remote:                                     # ad etiketi ve can çubuğu
            label = p.name + ("" if p.connected else " (bağlantı koptu)")
            tex_ = self._text_tex(label, 11, (0.75, 0.9, 1, 1))
            w_, h_ = tex_.width / 2.0, tex_.height / 2.0
            top24 = p.y - p.radius + lift24 + (48 if eq.get("head") else 40)    # 1.0.0.4: başın ve miğferin üstünde
            r = max(0.0, min(1.0, p.health / max(1.0, p.max_health)))
            if self.label_hits(p.x - max(w_ / 2, 14), top24, max(w_, 28), h_ + 4):
                top24 = p.y - p.radius - h_ - 8            # hedef yazısı oradaysa ad ve can çubuğu ayağın altında
            pool.draw(self.sprites.white, round(p.x - 14), round(top24), 28, 3, (0.1, 0.05, 0.05, 0.85))
            pool.draw(self.sprites.white, round(p.x - 14), round(top24), 28 * r, 3, (0.85, 0.2, 0.25, 1))
            pool.draw(tex_, round(p.x - w_ / 2), round(top24 + 4), w_, h_)

    def _draw_boss(self, pool, b):
        f = int(b.anim * 3) % 2
        tex = self.sprites.tex.get("%s_%d" % ({"stone_golem": "boss_golem", "spider_queen": "boss_spider",
                                               "ember_wyrm": "boss_wyrm", "element_warden": "boss_warden"}.get(b.bid, b.bid), f))
        if tex is None:
            return
        rgba = (1, 0.55, 0.55, 1) if b.hurt > 0 else (1, 1, 1, 1)
        pool.draw(self.sprites.shadow, b.x - b.radius, b.y - b.radius * 0.45, b.radius * 2, b.radius * 0.7, (1, 1, 1, 0.7))
        self._put(pool, tex, b.x, b.y - b.radius * 0.5, rgba, flip=b.face[0] < 0)

    def _draw_rain(self, g):
        rp = self.rain_pool
        rp.begin()
        r0 = g.health.rain if self.show_weather else 0
        dt_ = self._fx_dt(g)
        rv = self.__dict__.get("_rain_vis", r0)          # v1.0.0.3.6: yağmur biyom sınırında birden kesilmez
        rv += (r0 - rv) * (1.0 - math.exp(-dt_ / 1.6))
        self._rain_vis = r = 0.0 if rv < 0.01 and r0 == 0 else rv
        if r > 0 and not (hasattr(g, "snowing") and g.snowing()):
            t = g.play_time
            W, H = self.width, self.height
            n = int(len(self._drops) * r * (0.4 if self.quality == "low" else 1.0))
            for i in range(n):
                fx, fy, sp_ = self._drops[i]
                x = (fx * W - t * 120 * sp_ + self.cam_x * self.zoom * 0.0) % W
                y = (fy * H - t * 700 * sp_) % H
                rp.draw(self.sprites.white, x, y, 1.5, 14 * sp_, (0.7, 0.8, 1.0, 0.35))
            rp.draw(self.sprites.white, 0, 0, W, H, (0.3, 0.35, 0.45, 0.18 * r))
        self._draw_biome_fx(g, rp)
        rp.end()

    def _fx_dt(self, g):
        t = g.play_time
        last = self.__dict__.get("_fx_t")
        self._fx_t = t
        dt = 1 / 60.0 if last is None else min(0.25, max(0.0, t - last))
        self._fx_last_dt = dt
        return dt

    def _biome_weather_mix(self, g):
        """v1.0.0.3.6: hava ve atmosfer hedefi oyuncunun çevresindeki biyomların ağırlıklı karışımı. Biyom
        sınırına yaklaştıkça komşu biyomun havası yavaş yavaş artar; sınırda ileri geri gidince titremez."""
        def one(bid):
            b = BIOMES[bid]
            wx = b["weather"]
            return {"fog": 1.0 if wx.get("fog") else 0.0, "leaves": 1.0 if wx.get("leaves") else 0.0,
                    "dark": b["effects"].get("dark", 0.0), "snow": 1.0 if wx.get("snow") else 0.0,
                    "sand": 1.0 if wx.get("sand") else 0.0, "ash": 1.0 if wx.get("ash") else 0.0,
                    "spores": 1.0 if wx.get("spores") else 0.0}
        w = g.world
        p = g.player
        if getattr(g, "depth", 0) or not hasattr(w, "biome_at") or p is None:
            return one(g.biome)
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        cache = self.__dict__.get("_bmix")
        if cache and abs(cache[0] - tx) + abs(cache[1] - ty) < 3 and cache[2] == g.biome:
            return dict(cache[3])
        acc, tot = {}, 0.0
        for dx, dy, wgt in ((0, 0, 3.0), (14, 0, 1), (-14, 0, 1), (0, 14, 1), (0, -14, 1),
                            (10, 10, 0.7), (-10, 10, 0.7), (10, -10, 0.7), (-10, -10, 0.7),
                            (7, 0, 1.5), (-7, 0, 1.5), (0, 7, 1.5), (0, -7, 1.5)):
            try:
                bid = g.biome if (dx, dy) == (0, 0) else w.biome_at(tx + dx, ty + dy)
                v = one(bid)
            except (KeyError, TypeError):
                continue
            for k, x in v.items():
                acc[k] = acc.get(k, 0.0) + x * wgt
            tot += wgt
        out = {k: x / tot for k, x in acc.items()} if tot else one(g.biome)
        self._bmix = (tx, ty, g.biome, dict(out))
        return out

    def _draw_biome_fx(self, g, rp):
        """Biyom atmosferi: sis, düşen yapraklar, gölge. Geçişler yumuşak (lerp)."""
        fx = self._fx
        tgt = self._biome_weather_mix(g)
        wid = g.weather_id() if hasattr(g, "weather_id") else None      # v0.5.0 hava olayları
        if wid:
            tgt["fog"] = max(tgt["fog"], g.fog_level() * 2.5)
            if wid == "sandstorm":
                tgt["sand"] = 0.0                             # 1.0.0.4: fırtınayı draw_storm çizer
            elif wid == "ashfall":
                tgt["ash"] = 1.6
            elif wid == "spores":
                tgt["spores"] = 1.6
        if hasattr(g, "snowing") and g.snowing():
            tgt["snow"] = 1.0
        if hasattr(g, "season") and g.season == "autumn" and g.climate() == "temperate":
            tgt["leaves"] = max(tgt["leaves"], 0.6)
        kf = 1.0 - math.exp(-self.__dict__.get("_fx_last_dt", 1 / 60.0) / 2.2)   # zamana bağlı, kare hızından bağımsız
        for k, v in tgt.items():
            fx[k] = fx.get(k, 0.0) + (v - fx.get(k, 0.0)) * kf
        W, H = self.width, self.height
        t = g.play_time
        white = self.sprites.white
        if fx["dark"] > 0.01:
            rp.draw(white, 0, 0, W, H, (0.02, 0.08, 0.04, fx["dark"]))
        if getattr(g, "depth", 0) > 0:
            from game.biomes import GAS_FLOOR
            p = g.player
            if g.world.tile_at(int(p.x // 32), int(p.y // 32)) == GAS_FLOOR:     # gazın içinde: yeşil pus
                pulse = 0.12 + 0.05 * math.sin(t * 3)
                rp.draw(white, 0, 0, W, H, (0.45, 0.7, 0.15, pulse))
        if not self.show_weather:
            return
        from .v1040_powder import draw_storm as _dst                # 1.0.0.4: tipi ve kum fırtınası
        _dst(self, rp, W, H, t, self.__dict__.get("_fx_last_dt", 1 / 60.0))
        from .v1044_fog import draw as _fog44                         # 1.0.0.4.4: görünür sis (hava, bölge, biyom)
        _fog44(self, g, rp, W, H, t, self._biome_weather_mix(g)["fog"])
        if fx["fog"] > 0.01 and wid in ("sandstorm", "ashfall", "spores", "cloudy"):
            # v1.0.0.3.6: sis keskin kenarlı yatay şeritler değil; yumuşak, ağır ağır kayan bulut parçaları.
            # Şeritler farklı hızlarda kayıp üst üste binince ekran titriyordu.
            puff = getattr(self.sprites, "puff_steps", None) or self.sprites.puff
            n = 7 if self.quality == "low" else 12
            a = min(0.16, 0.075 * fx["fog"])
            for i in range(n):
                fx_, fy_, sp_ = self._drops[i * 3]
                size = (0.55 + fy_ * 0.45) * max(W, H)
                x = (fx_ * (W + size) + t * (6 + 4 * sp_)) % (W + size) - size
                y = fy_ * (H + size * 0.5) - size * 0.5 + math.sin(t * 0.05 + i) * 20
                rp.draw(puff, x, y, size, size * 0.6, (0.86, 0.9, 0.9, a))
        if wid in ("cloudy", "rain", "storm") and not getattr(g, "depth", 0):
            # v1.0.0.3.6 (kullanıcı seçimi): ağır ağır geçen bulutlar; çok tonlu yumuşak kenar, altında hafif gölge
            puff = getattr(self.sprites, "puff_steps", None) or self.sprites.puff
            n = 3 if self.quality == "low" else 5
            dark = 0.75 if wid != "cloudy" else 1.0
            for i in range(n):
                fx_, fy_, sp_ = self._drops[i * 3 + 1]
                size = (0.35 + fy_ * 0.3) * max(W, H)
                x = (fx_ * (W + size) + t * (5 + 3 * sp_)) % (W + size) - size
                y = fy_ * (H + size * 0.3) - size * 0.3
                rp.draw(puff, x + size * 0.12, y - size * 0.16, size, size * 0.55, (0.0, 0.0, 0.0, 0.10))
                rp.draw(puff, x, y, size, size * 0.55, (dark, dark, dark * 1.02, 0.22))
        if fx["leaves"] > 0.01:
            cols = ((0.86, 0.36, 0.12), (0.93, 0.62, 0.16), (0.74, 0.2, 0.1), (0.95, 0.8, 0.3))
            n = int(28 * fx["leaves"])
            for i in range(n):
                fx_, fy_, sp_ = self._drops[i]
                x = (fx_ * W + t * 40 * sp_ + math.sin(t * 1.5 + i) * 25) % W
                y = (fy_ * H - t * 55 * sp_) % H
                c = cols[i % 4]
                s_ = 3 * self.zoom
                rp.draw(white, x, y, s_ * 1.4, s_, (c[0], c[1], c[2], 0.9))
        if fx["snow"] > 0.01:
            n = int(70 * fx["snow"])
            for i in range(n):
                fx_, fy_, sp_ = self._drops[i]
                x = (fx_ * W + math.sin(t * 0.8 + i * 1.7) * 18 - t * 12) % W
                y = (fy_ * H - t * 60 * sp_) % H
                s_ = 1.5 * self.zoom * sp_
                rp.draw(white, x, y, s_, s_, (1, 1, 1, 0.85))
        if fx["ash"] > 0.01:
            rp.draw(white, 0, 0, W, H, (0.35, 0.18, 0.1, 0.10 * fx["ash"]))
            for i in range(int(45 * fx["ash"])):
                fx_, fy_, sp_ = self._drops[i]
                x = (fx_ * W + math.sin(t * 0.6 + i) * 20 + t * 8) % W
                y = (fy_ * H - t * 25 * sp_) % H
                s_ = 1.3 * self.zoom
                rp.draw(white, x, y, s_, s_, (0.45, 0.42, 0.42, 0.8))
        if fx["spores"] > 0.01:
            for i in range(int(30 * fx["spores"])):
                fx_, fy_, sp_ = self._drops[i]
                x = (fx_ * W + math.sin(t * 0.5 + i * 2.1) * 30) % W
                y = (fy_ * H + t * 10 * sp_) % H
                s_ = 1.2 * self.zoom
                a_ = 0.5 + 0.4 * math.sin(t * 2 + i)
                rp.draw(white, x, y, s_, s_, (0.85, 0.6, 1.0, a_))
        if fx["sand"] > 0.01:
            rp.draw(white, 0, 0, W, H, (0.9, 0.7, 0.4, 0.08 * fx["sand"]))
            for i in range(int(30 * fx["sand"])):
                fx_, fy_, sp_ = self._drops[i]
                x = (fx_ * W + t * 220 * sp_) % W
                y = (fy_ * H + math.sin(t + i) * 10) % H
                rp.draw(white, x, y, 10 * sp_, 1.2, (0.95, 0.85, 0.6, 0.4))

    def _draw_darkness(self, g):
        d = g.view_darkness() if hasattr(g, "view_darkness") else g.darkness()   # 1.0.0.3.9 karanlığa uyum
        if d <= 0.01:
            self.dark_color.a = 0
            return
        self._frame += 1
        if self._frame % (3 if self.quality == "low" else 2) and self.dark_color.a > 0:
            return  # ışık maskesi her iki karede bir yenilenir
        self.dark_color.rgba = (1, 1, 1, 1)
        lights = []
        z = self.zoom
        sx = self.width / DARK_W
        sy = self.height / DARK_H
        if getattr(g, "shadow_blind", 0.0) > 0:          # siyah gaz: yalnız oyuncunun çevresi görünür
            pl = g.player
            lights.append(((pl.x - self.cam_x) * z / sx, (pl.y + 14 - self.cam_y) * z / sy, 70 * z / sx, 70 * z / sy))
        from .v1040_sky import lights as _mlt
        from .v1041_fx import lights as _l41
        for lx, ly, lr in list(g.world.light_sources()) + _mlt(g) + _l41(g):
            px, py = (lx - self.cam_x) * z / sx, (ly - self.cam_y) * z / sy
            rx, ry = lr * z / sx, lr * z / sy
            if -rx < px < DARK_W + rx and -ry < py < DARK_H + ry:
                lights.append((px, py, rx, ry))
        for rp in getattr(g, "remote_players", {}).values():        # 1.0.0.4.4: arkadaşının meşalesi, feneri
            lr = getattr(rp, "light44", 0)
            if lr and rp.layer == getattr(g, "depth", 0) and not rp.dead:
                lights.append(((rp.x - self.cam_x) * z / sx, (rp.y - self.cam_y) * z / sy, lr * z / sx, lr * z / sy))
        for a in g.animals.animals:                 # ışıl böcekler ve parlayan nadir varyantlar
            if a.spec.get("glow") or a.glow:
                px, py = (a.x - self.cam_x) * z / sx, (a.y + 14 - self.cam_y) * z / sy
                if 0 <= px < DARK_W and 0 <= py < DARK_H:
                    lights.append((px, py, 22 * z / sx, 22 * z / sy))
        if g.biome == "volcanic" or getattr(g, "depth", 0) >= 3:      # lav kendi ışığını verir
            from game.biomes import LAVA
            w = g.world
            vw, vh = self.width / z, self.height / z
            for ty in range(int(self.cam_y // 32) - 1, int((self.cam_y + vh) // 32) + 2, 2):
                for tx in range(int(self.cam_x // 32) - 1, int((self.cam_x + vw) // 32) + 2, 2):
                    if w.tile_at(tx, ty) == LAVA:
                        lights.append((((tx + 0.5) * 32 - self.cam_x) * z / sx, ((ty + 0.5) * 32 - self.cam_y) * z / sy,
                                       60 * z / sx, 60 * z / sy))
        p = g.player
        pl = g.player_light()
        pp = ((p.x - self.cam_x) * z / sx, (p.y - self.cam_y) * z / sy)
        cap = {"low": 6, "medium": 10}.get(self.quality, 14)
        if len(lights) > cap:                        # performans: yalnızca oyuncuya en yakın ışıklar
            lights.sort(key=lambda l: (l[0] - pp[0]) ** 2 + (l[1] - pp[1]) ** 2)
            lights = lights[:cap]
        lights.append((pp[0], pp[1], pl * z / sx, pl * z / sy))
        under = getattr(g, "depth", 0) > 0
        cr, cg, cb = (8, 6, 4) if under else (5, 8, 28)
        buf = self._dark_buf
        base = int(d * 255 * (1.0 - max(0.0, self.brightness - 1.0) * 1.2))
        i = 0
        for y in range(DARK_H):
            for x in range(DARK_W):
                lit = 0.0
                for lx, ly, rx, ry in lights:
                    dx = (x + 0.5 - lx) / rx
                    dy = (y + 0.5 - ly) / ry
                    q = dx * dx + dy * dy
                    if q < 1.0:
                        v = 1.0 - q
                        if v > lit:
                            lit = v
                a = int(base * (1.0 - lit))
                buf[i] = cr; buf[i + 1] = cg; buf[i + 2] = cb; buf[i + 3] = a
                i += 4
        self.dark_tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
        self.dark_rect.texture = self.dark_tex
