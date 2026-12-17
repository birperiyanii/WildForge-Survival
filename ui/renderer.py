"""Dünya çizimi. Arazi tek doku, nesneler havuzlanmış dikdörtgenler, gece
karanlığı düşük çözünürlüklü bir ışık maskesi dokusu ile çizilir."""

import math

from kivy.core.text import Label as CoreLabel
from kivy.graphics import (Color, Rectangle, PushMatrix, PopMatrix, Scale,
                           Translate, InstructionGroup)
from kivy.graphics.texture import Texture
from kivy.uix.widget import Widget

from game.config import TILE, CAMPFIRE_LIGHT
from game.entities import SPECS
from game.world import STRUCTURES
from game.biomes import BIOMES
from game.nature import TREE_KINDS
SWAY = {"tall_grass", "flower_red", "flower_yellow", "flower_blue", "fern", "reeds"}
from .sprites import build_chunk_texture, PS
from game.config import CHUNK

DARK_W, DARK_H = 64, 36



_WOOD_TINTS = {}


def wood_tint(obj):
    """v1.0.0: inşa parçasının odun türüne göre renk çarpanı (sıradan Odun = beyaz)."""
    w = (obj.get("data") or {}).get("wood")
    if not w or w == "wood":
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
        g = self.game
        tint = g.season_tint() if hasattr(g, "season_tint") else (1, 1, 1)
        if getattr(g.world, "apocalypse", False) and not getattr(g, "depth", 0):   # v0.6.0 Kıyamet atmosferi
            z = getattr(g, "zone", 0)
            k = (0.9, 0.84, 0.82) if z < 2 else (0.92, 0.76, 0.72)
            tint = (tint[0] * k[0], tint[1] * k[1], tint[2] * k[2])
        m = max(tint)
        trgba = (tint[0] / m, tint[1] / m, tint[2] / m, 1)          # v0.5.0 mevsim rengi
        snow = g.snow_level() if hasattr(g, "snow_level") else 0.0    # v1.1.1 zeminde gerçek kar
        snow = round(snow * 3) / 3.0                                   # 4 kademe: doku önbelleği az yenilensin
        frozen = bool(hasattr(g, "frozen_water") and g.frozen_water() and not getattr(g, "depth", 0))
        if (snow, frozen) != getattr(self, "_snow_key", (0.0, False)):
            self._snow_key = (snow, frozen)
            self.chunk_tex = {}
        if snow > 0:
            trgba = (1, 1, 1, 1)                                       # karda mevsim tonu karı boyamasın
        for cy in range(cy0, cy1 + 1):
            for cx in range(cx0, cx1 + 1):
                key = (cx, cy)
                tex = self.chunk_tex.get(key)
                if tex is None and built < 2:
                    tex = build_chunk_texture(w, cx, cy, snow, frozen)
                    self.chunk_tex[key] = tex
                    built += 1
                if tex is not None:
                    tp.draw(tex, cx * cs, cy * cs, cs, cs, trgba)
                else:
                    tp.draw(self.sprites.white, cx * cs, cy * cs, cs, cs, (0.3, 0.45, 0.25, 1))
        if hasattr(g, "season") and g.climate() == "temperate" and g.season == "winter":     # kırağı (hafif)
            tp.draw(self.sprites.white, cx0 * cs, cy0 * cs, (cx1 - cx0 + 1) * cs, (cy1 - cy0 + 1) * cs,
                    (0.92, 0.95, 1.0, 0.08))
        tp.end()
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
        self.bg.size = self.size
        self.bright_rect.size = self.size
        self.dark_rect.size = self.size
        self.flash_rect.size = self.size

    def set_options(self, fov=1.0, brightness=1.0, quality="medium", effects=True, hide_weather=False):
        """Ayarlar: görüş alanı (yakınlaştırma), parlaklık, görüntü kalitesi.
        v1.1.1 Erişilebilirlik: effects=False parçacık ve kare animasyonlu efektleri çizmez, hasar parlamasını
        yumuşatır; hide_weather=True yağmur, kar, sis, kum, kül, spor ve yaprak katmanlarını çizmez."""
        self.effects = bool(effects)
        self.hide_weather = bool(hide_weather)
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
        g = self.game
        if g is None:
            return
        p = g.player
        z = self.zoom
        vw, vh = self.width / z, self.height / z
        self.cam_x = round((p.x - vw / 2) * z) / z
        self.cam_y = round((p.y - vh / 2) * z) / z
        self.scale.x = self.scale.y = z
        self.trans.x = -self.cam_x
        self.trans.y = -self.cam_y
        w = g.world
        if w is not getattr(self, "_world_ref", None):      # katman değişti: dokular yeniden
            self.chunk_tex = {}
            self._world_ref = w
        dirty = getattr(w, "dirty_chunks", None)
        if dirty:
            for k in dirty:
                self.chunk_tex.pop(k, None)
            dirty.clear()
        sp = self.sprites
        if w.tile_over and getattr(self, "_over_n", 0) != len(w.tile_over):
            self._over_n = len(w.tile_over)
            self.chunk_tex.clear()       # arazi değiştiyse dokuları yenile
        self._draw_terrain(w, vw, vh)
        tx0, tx1 = int(self.cam_x // TILE) - 1, int((self.cam_x + vw) // TILE) + 2
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        under_roof = w.roof_at(ptx, pty) is not None
        ty0, ty1 = int(self.cam_y // TILE) - 2, int((self.cam_y + vh) // TILE) + 2

        # 1) Zeminler
        fp = self.floor_pool
        fp.begin()
        drawables = []   # (sıralama y'si, çizim fonksiyonu argümanları)
        for ty in range(ty0, ty1):
            for tx in range(tx0, tx1):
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
                elif fl:
                    x0, y0 = tx * TILE, ty * TILE
                    fp.draw(sp.tex["floor_inner"], x0, y0, TILE, TILE, wood_tint(fl))
                    edge = (0.3, 0.19, 0.1, 1)   # komşusu olmayan kenarlara çerçeve: zeminler kesintisiz birleşir
                    if not w.floor_at(tx - 1, ty): fp.draw(sp.white, x0, y0, 2, TILE, edge)
                    if not w.floor_at(tx + 1, ty): fp.draw(sp.white, x0 + TILE - 2, y0, 2, TILE, edge)
                    if not w.floor_at(tx, ty - 1): fp.draw(sp.white, x0, y0, TILE, 2, edge)
                    if not w.floor_at(tx, ty + 1): fp.draw(sp.white, x0, y0 + TILE - 2, TILE, 2, edge)
                obj = w.obj_at(tx, ty)
                if obj:
                    drawables.append((self._wall_key(obj) if obj["kind"] == "wood_wall" else ty * TILE, 0, obj))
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
        for c in getattr(g.animals, "carcasses", ()):
            if self.cam_x - 30 < c[0] < self.cam_x + vw + 30 and self.cam_y - 30 < c[1] < self.cam_y + vh + 30:
                drawables.append((c[1] - 4, 6, c))
        for b in getattr(g, "bosses", []):
            if b.alive:
                drawables.append((b.y - b.radius, 3, b))
        drawables.append((p.y - p.radius, 2, p))
        for rp in getattr(g, "remote_players", {}).values():        # çok oyunculu: diğer oyuncu
            if rp.layer == getattr(g, "depth", 0) and not getattr(rp, "ghost", False):    # v1.1.1 hayalet görünmez
                drawables.append((rp.y - rp.radius, 4, rp))
        drawables.sort(key=lambda d: -d[0])

        # 2) Nesneler, canlılar ve oyuncu (aşağıdakiler önde)
        op = self.obj_pool
        op.begin()
        riding = g.ride["oid"] if getattr(g, "ride", None) else None
        for _, kind, ent in drawables:
            if kind == 0:
                if ent["id"] == riding or ent["id"] == getattr(g, "boat", None):
                    continue                 # binilen araba/tekne oyuncuyla birlikte çizilir
                self._draw_obj(op, ent)
            elif kind == 1:
                self._draw_animal(op, ent)
            elif kind == 3:
                self._draw_boss(op, ent)
            elif kind == 4:
                self._draw_player(op, ent, remote=True)
            elif kind == 5:
                self._draw_npc(op, ent)
            elif kind == 7:
                self._draw_crop(op, ent)
            elif kind == 6:
                ct = sp.tex.get("carcass")
                if ct is not None:
                    self._put(op, ct, ent[0], ent[1] - 6, (1, 1, 1, min(1.0, ent[3] / 10.0)))
            else:
                self._draw_player(op, ent)
                if riding:      # araba önde: oyuncu içinde oturuyor gibi
                    self._put(op, sp.tex["minecart"], ent.x, ent.y - 14)
        # Çatılar (içerideyken saydam)
        for ty in range(ty0, ty1):
            for tx in range(tx0, tx1):
                rf = w.roof_at(tx, ty)
                if rf:
                    near = under_roof and abs(tx - ptx) <= 8 and abs(ty - pty) <= 8
                    op.draw(sp.tex["wood_roof"], tx * TILE, ty * TILE + 8, TILE, TILE, (1, 1, 1, 0.22 if near else 1))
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
        if not g.dead:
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
        for z in getattr(g, "spell_zones", ()):                 # v1.1.0 kalıcı büyü alanları
            from game.magic import ELEMENTS as _EL
            c_ = _EL[z["el"]][1]
            pul = 0.22 + 0.08 * math.sin(g.play_time * 6 + z["x"])
            xp.draw(circ, z["x"] - z["r"], z["y"] - z["r"], z["r"] * 2, z["r"] * 2, (c_[0], c_[1], c_[2], pul))
        for pr in getattr(g, "projectiles", []):
            kind_ = "staff" if pr["kind"] == "spell" else pr["kind"]
            if pr.get("thrown"):                                     # fırlatılan bıçak/balta: kendi ikonu
                tex = sp.icon(pr["thrown"])
            else:
                tex = sp.tex.get("proj_" + kind_) or sp.tex.get("proj_rock")
            if tex is not None:
                w_, h_ = tex.width * PS / self._dk(tex), tex.height * PS / self._dk(tex)
                if pr.get("thrown"):
                    w_ = h_ = 18
                tint = pr.get("tint")
                col_ = (tint[0], tint[1], tint[2], 1) if tint else (1, 1, 1, 1)
                if tint:                                             # büyü: renkli parıltı
                    xp.draw(circ, pr["x"] - 10, pr["y"] - 10, 20, 20, (tint[0], tint[1], tint[2], 0.45))
                xp.draw(tex, pr["x"] - w_ / 2, pr["y"] - h_ / 2, w_, h_, col_, flip=pr["vx"] < 0)
        for x, y, _, _, life, col in (g.particles if getattr(self, "effects", True) else ()):
            xp.draw(sp.white, x - 1.5, y - 1.5, 3, 3, (col[0], col[1], col[2], min(1, life * 3)))
        for kind, x, y, t, sc in (getattr(g, "fx_anims", ()) if getattr(self, "effects", True) else ()):
            dur = g.FX_DUR.get(kind, 0.5)
            tex = sp.tex.get("fxa_%s_%d" % (kind, min(5, int(t / dur * 6))))
            if tex is not None:
                sz = 34 * sc
                a_ = {"fog": 0.55, "wind": 0.8}.get(kind, 1.0)
                if kind == "fog":                                  # sis yavaşça belirip söner
                    a_ *= min(1.0, t / 0.6, (dur - t) / 0.8)
                xp.draw(tex, x - sz / 2, y - sz * 0.35, sz, sz, (1, 1, 1, max(0.0, a_)))
        for x, y, text, ttl in g.floaters:
            tex = self._text_tex(text)
            tw, th = tex.width / 2 / self._dk(tex), tex.height / 2 / self._dk(tex)
            xp.draw(tex, x - tw / 2, y, tw, th, (1, 1, 1, min(1, ttl * 2)))
        tt = getattr(self, "tut_target", None)                     # v1.1.1 öğretici oku (hedefin üstünde zıplar)
        arr = self.sprites.tex.get("tut_arrow") if tt is not None else None
        if arr is not None:
            bob = abs(math.sin(g.play_time * 4.0)) * 8
            xp.draw(arr, tt[0] - 9, tt[1] + 26 + bob, 18, 22, (1, 1, 1, 0.95))
        xp.end()

        self._draw_darkness(g)
        self._draw_rain(g)
        self.flash_color.a = p.hurt_flash * (0.8 if getattr(self, "effects", True) else 0.25)

    def _ghost(self, pool, kind, tx, ty, ok, rot):
        sp = self.sprites
        rgba = (0.4, 1, 0.4, 0.65) if ok else (1, 0.3, 0.3, 0.65)
        pool.draw(sp.white, tx * TILE, ty * TILE, TILE, TILE, (rgba[0], rgba[1], rgba[2], 0.25))
        if kind == "wood_wall":                      # v0.5.1: duvarın oturacağı kenar önizlenir
            g = self.game
            self._draw_wall(pool, tx, ty, g.wall_side_for(tx, ty, rot), rot % 2, rgba)
            return
        tex = self._piece_tex(kind, tx, ty, rot)
        self._put(pool, tex, (tx + 0.5) * TILE, ty * TILE, rgba)

    def _wall_key(self, obj):
        """v1.1.0: duvarın çizim sırası, karonun alt kenarına göre değil, duvarın gerçekten durduğu çizgiye göre.
        Üst kenar (n) duvarı önünde duran oyuncunun üstüne çizilmez; köşe direği ve orta duvar kendi çizgisinde."""
        y0 = obj["ty"] * TILE
        side = self.game.world.wall_side(obj)
        if side.startswith("x"):
            return y0 + (TILE if "n" in side[1:] else 0)
        if side == "c":
            return y0 + TILE / 2.0
        return y0 + TILE if ("n" in side and "s" not in side) else y0

    def _draw_wall(self, pool, tx, ty, side, rot, rgba=(1, 1, 1, 1), shake=0.0):
        """v0.5.1 duvar: ince (12 px) duvar, ya karonun bir kenarında (s/n/w/e) ya da ortasında. Ortadaki
        duvarlar komşularına kollarla bağlanır (L, T ve + köşeler); kenar duvarları köşede üst üste biner."""
        t = self.sprites.tex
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
        return sp.tex[kind]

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
        sp = self.sprites
        g = self.game
        tex = sp.obj_texture(obj, g.play_time)
        if obj["kind"] in ("display_case", "display_shelf", "aquarium", "pedestal"):    # v0.5.0 sergi
            cx = (obj["tx"] + 0.5) * TILE
            self._put(pool, tex, cx, obj["ty"] * TILE + 2)
            it = obj["data"].get("item")
            if it:
                ic = sp.icon(it)
                y = obj["ty"] * TILE + {"display_case": 18, "display_shelf": 26, "aquarium": 16,
                                        "pedestal": 22}[obj["kind"]]
                bob = math.sin(g.play_time * 2 + obj["tx"]) * 1.5 if obj["kind"] == "aquarium" else 0
                pool.draw(ic, round(cx - 10 + bob), y, 20, 20, (1, 1, 1, 0.92 if obj["kind"] != "aquarium" else 0.8))
            return
        cx = (obj["tx"] + 0.5) * TILE
        by = obj["ty"] * TILE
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
            self._put(pool, sp.tex["wood_fence_v" if vert else "wood_fence"], cx, by + 2, rgba)
            return
        if k in TREE_KINDS or k in ("rock", "boulder", "stump"):
            from game.world import OBJ_SPECS
            r = max(0.0, obj["hp"] / OBJ_SPECS[k]["hp"])
            if r < 1:   # hasar aldıkça koyulaşır
                v = 0.6 + 0.4 * r
                rgba = (v + 0.1 * (1 - r), v, v, 1)
        if k == "tnt" and obj["data"].get("fuse"):         # v1.1.1 yanan fitil: yanıp söner
            if int(g.play_time * (4 + 8 * max(0.0, 1 - (obj["data"]["fuse"] - g.play_time) / 3.0))) % 2:
                rgba = (1.6, 1.6, 1.6, 1)
        if k == "wood_wall":
            self._draw_wall(pool, obj["tx"], obj["ty"], g.world.wall_side(obj), obj.get("rot", 0), rgba,
                            shake=cx - (obj["tx"] + 0.5) * TILE)
        elif k == "wood_door":
            self._put(pool, self._piece_tex(k, obj["tx"], obj["ty"], obj.get("rot", 0), obj["state"]), cx, by, rgba)
        elif k in TREE_KINDS:
            self._put(pool, tex, cx, by, rgba, lift=6)
        elif k in SWAY:     # rüzgârda salınım (çayırda daha güçlü)
            amp = 2.0 if g.biome == "meadow" else 1.0
            off = round(math.sin(g.play_time * 2.2 + obj["tx"] * 0.9 + obj["ty"] * 0.4) * amp) * PS
            self._put(pool, tex, cx + off, by + 2, rgba)
        else:
            self._put(pool, tex, cx, by + 2, rgba, lift=0)

    def _draw_body(self, pool, p, f, tex, rgba, by, remote=False):
        """v0.5.0 karakter görünümü: gri tonlu katmanlar seçilen renklerle boyanır. Uzak oyuncu eski görünümü
        kullanır (görünüm henüz ağ üzerinden gönderilmiyor)."""
        g = self.game
        look = getattr(p, "look", None) if remote else getattr(g, "look", None)    # v1.1.1 uzak oyuncu da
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
        layers = player_layers(look, d, f, (SKIN_TONES, HAIR_COLORS, EYE_COLORS, CLOTH_COLORS))
        ox, oy = pose_offset(look, g.play_time, getattr(p, "moving", False))
        px_, by = p.x + ox * PS, by + oy * PS
        for name, c in layers:
            lt = t.get(name)
            if lt is not None:
                self._put(pool, lt, px_, by, col(c) if c else (1, 1, 1, a))

    def _animal_tex(self, a, f):
        t = self.sprites.tex
        if a.state == "broken":
            return t.get(a.kind + "_broken") or t.get("%s_0" % a.kind)
        if a.variant:
            vt = t.get("%s@%s_%d" % (a.kind, a.variant, f))
            if vt is not None:
                return vt
        tx_ = t.get("%s_%d" % (a.kind, f))
        if tx_ is None:                                    # v1.1.1 mod canlısı: kendi görseli yoksa temel canlının
            base = a.spec.get("sprite_base") if isinstance(getattr(a, "spec", None), dict) else None
            tx_ = t.get("%s_%d" % (base, f)) if base else None
        return tx_ or t["rabbit_0"]

    def _draw_animal(self, pool, a):
        moving = abs(a.vx) + abs(a.vy) > 1
        f = int(a.anim * 2) % 2 if moving or a.ambient else 0
        if a.state in ("graze", "eat", "drink") and int(a.anim * 2 + a.timer * 3) % 2:
            f = 1                                          # beslenme: baş aşağı/yukarı
        tex = self._animal_tex(a, f)
        rgba = (1, 0.5, 0.5, 1) if a.hurt > 0 else (1, 1, 1, 1)
        tint_ = a.spec.get("tint") if isinstance(getattr(a, "spec", None), dict) else None
        if tint_ and a.hurt <= 0:                          # v1.1.1 mod canlısı renk tonu
            rgba = (min(1.0, tint_[0]), min(1.0, tint_[1]), min(1.0, tint_[2]), 1)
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
        self._put(pool, tex, a.x, a.y - a.radius * sc - 3 - lift, rgba, flip=a.face_left, scale=sc)
        top = a.y - a.radius * sc - 3 + tex.height * PS * sc / self._dk(tex)
        if a.state == "sleep" or (pet and pet.get("ko")):
            zt = self._text_tex("z", 11, (0.85, 0.9, 1, 1))
            bob = (self.game.play_time * 1.5 + a.uid) % 1.0
            pool.draw(zt, a.x + 6, top + bob * 8, zt.width / 2, zt.height / 2, (1, 1, 1, 1 - bob))
        if pet:
            gear = pet.get("gear")
            if gear:                                       # v1.0.0: fular / tasma görünür
                from game.petgear import GEAR
                h_ = top - a.y
                for slot, k_ in (("cosmetic", 0.0), ("collar", 0.08)):
                    iid = gear.get(slot)
                    if iid:
                        col = GEAR[iid].get("color", (0.55, 0.33, 0.18))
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

    def _tag(self, pool, x, y, text, col):
        tex_ = self._text_tex(text, 10, col)
        w_, h_ = tex_.width / 2.0, tex_.height / 2.0
        pool.draw(tex_, round(x - w_ / 2), round(y), w_, h_)

    def _draw_npc(self, pool, n):
        sp_ = self.sprites
        fr = (1 + int(n.anim) % 2) if n.moving else (1 if n.state in ("work", "fight") and int(n.anim) % 2 else 0)
        d = n.dir
        tex = sp_.tex.get("npc_%s_%s_%d" % (n.prof, d, fr))
        if tex is None:                                    # v1.1.1 mod NPC'si: temel mesleğin görseli
            from game.npcs import PROFS as _PR
            b_ = _PR.get(n.prof, {}).get("sprite_base")
            tex = sp_.tex.get("npc_%s_%s_%d" % (b_, d, fr)) if b_ else None
        tex = tex or sp_.tex["player_%s_%d" % (d, fr)]
        rgba = (1, 0.6, 0.6, 1) if n.hurt > 0 else (1, 1, 1, 1)
        if n.state == "ko":
            rgba = (0.6, 0.6, 0.65, 0.9)
        self._put(pool, tex, n.x, n.y - 12, rgba)
        p = self.game.player
        if (n.x - p.x) ** 2 + (n.y - p.y) ** 2 < 200 * 200:
            from game.npcs import PROFS
            self._tag(pool, n.x, n.y + 38, "%s · %s" % (n.name, PROFS[n.prof]["name"]), (1, 0.92, 0.6, 1))
        if n.bubble_t > 0 and n.bubble:
            bt = self._text_tex(n.bubble, 12, (1, 1, 1, 1))
            pool.draw(sp_.white, n.x - bt.width / 4 - 3, n.y + 50, bt.width / 2 + 6, bt.height / 2 + 2,
                      (0.1, 0.08, 0.06, 0.75))
            pool.draw(bt, n.x - bt.width / 4, n.y + 51, bt.width / 2, bt.height / 2)

    def _draw_player(self, pool, p, remote=False):
        f = (1 + int(p.anim) % 2) if p.moving else 0
        tex = self.sprites.tex["player_%s_%d" % (p.dir, f)]
        blink = p.invuln > 0 and int(p.invuln * 8) % 2 == 0
        rgba = (1, 0.6, 0.6, 1) if p.hurt_flash > 0 else (1, 1, 1, 0.5 if blink else 1)
        if getattr(p, "ghost", False):                    # v1.1.1 hayalet / seyirci: yarı saydam, mavimsi
            rgba = (0.75, 0.85, 1.0, 0.42)
        g = p if remote else self.game          # uzak oyuncu: kendi eşyası/ekipmanı (RemoteAvatar)
        if remote:
            rgba = (0.75, 0.88, 1.0, 0.45) if not p.connected else ((1, 0.6, 0.6, 1) if p.hurt_flash > 0
                                                                     else (0.92, 0.97, 1.0, 1))
        it = g.selected_item()
        from game.items import ITEMS as _IT
        held = it and (it in ("axe", "pickaxe", "club", "spear", "torch", "miner_lantern") or
                       _IT[it]["cat"] in ("weapon", "tool"))
        tool_tex = self.sprites.icons.get(it) if held else None
        fx, fy = p.facing
        swing = 1.0 if p.action_cd > 0.15 else 0.0
        def tool():
            if tool_tex is not None:
                tx = p.x + fx * (8 + swing * 6)
                ty = p.y + 4 + fy * (2 + swing * 4)
                pool.draw(tool_tex, round(tx - 12), round(ty), 24, 24, (1, 1, 1, 1), flip=(p.dir == "left"))
        if p.dir == "up":
            tool()
        mnt = None if remote else (g.mounted_pet() if hasattr(g, "mounted_pet") else None)
        bt = None if remote else (g.boat_obj() if getattr(g, "boat", None) else None)
        if bt is not None:                     # v0.5.0 sal/tekne: araç altta, oyuncu içinde
            btex = self.sprites.tex[bt["kind"]]
            bob = round(math.sin(g.play_time * 2.4) * 1.0) * PS
            self._put(pool, btex, p.x, p.y - 14 + bob, (1, 1, 1, 1), flip=(p.dir == "left"))
            self._draw_body(pool, p, f, tex, rgba, p.y - p.radius + 2 + bob, remote)
        elif mnt is not None:                    # v0.4.0 binek: hayvan altta, oyuncu üstünde
            mf = int(mnt.anim * 2) % 2 if p.moving else 0
            mt = self._animal_tex(mnt, mf)
            self._put(pool, mt, p.x, p.y - mnt.radius - 3, (1, 1, 1, 1), flip=(p.dir == "left"))
            p_lift = mt.height * PS * 0.55 / self._dk(mt)
            self._draw_body(pool, p, f, tex, rgba, p.y - p.radius - 2 + p_lift, remote)
        else:
            self._draw_body(pool, p, f, tex, rgba, p.y - p.radius - 2, remote)
        # v0.3.0: kuşanılan zırh karakterde görünür (miğfer, göğüslük, kalkan)
        eq = getattr(g, "equipment", {})
        show_armor = remote or getattr(g, "look", {}).get("armor", True)
        for slot, lift in (("chest", 0), ("head", 0)) if show_armor else ():
            it2 = eq.get(slot)
            if it2:
                mat = _IT[it2[0]].get("material", "leather")
                ov = self.sprites.tex.get("ov_%s_%s" % (slot, mat))
                if ov is not None:
                    self._put(pool, ov, p.x, p.y - p.radius - 2 + lift, rgba, flip=(p.dir == "left"))
        sh = eq.get("offhand")
        if sh and p.dir != "up":
            stex = self.sprites.icons.get(sh[0])
            if stex is not None:
                a_ = 1.0 if g.blocking else 0.9
                ox = -10 if p.dir != "left" else 10
                pool.draw(stex, round(p.x + ox - 9), round(p.y - 4 + (6 if g.blocking else 0)), 18, 18, (1, 1, 1, a_))
        if p.dir != "up":
            tool()
        if getattr(g, "attack_anim", 0) > 0:          # vuruş yayı
            fr = min(5, int((1.0 - g.attack_anim / 0.18) * 6))   # kullanıcının 6 karelik kılıç darbesi
            st = self.sprites.tex.get("fxa_slash_%d" % fr) or self.sprites.tex.get("fx_slash")
            if st is not None:
                pool.draw(st, round(p.x + fx * 26 - 20), round(p.y + fy * 22 - 12), 40, 40,
                          (1, 1, 1, 1), flip=(fx < 0))
        if remote:                                     # ad etiketi ve can çubuğu
            label = p.name + ("" if p.connected else " (bağlantı koptu)")
            tex_ = self._text_tex(label, 11, (0.75, 0.9, 1, 1))
            w_, h_ = tex_.width / 2.0, tex_.height / 2.0
            pool.draw(tex_, round(p.x - w_ / 2), round(p.y + 30), w_, h_)
            r = max(0.0, min(1.0, p.health / max(1.0, p.max_health)))
            pool.draw(self.sprites.white, round(p.x - 14), round(p.y + 27), 28, 3, (0.1, 0.05, 0.05, 0.85))
            pool.draw(self.sprites.white, round(p.x - 14), round(p.y + 27), 28 * r, 3, (0.85, 0.2, 0.25, 1))

    def _draw_boss(self, pool, b):
        f = int(b.anim * 3) % 2
        tex = self.sprites.tex.get("%s_%d" % ({"stone_golem": "boss_golem", "spider_queen": "boss_spider",
                                               "ember_wyrm": "boss_wyrm"}[b.bid], f))
        if tex is None:
            return
        rgba = (1, 0.55, 0.55, 1) if b.hurt > 0 else (1, 1, 1, 1)
        pool.draw(self.sprites.shadow, b.x - b.radius, b.y - b.radius * 0.45, b.radius * 2, b.radius * 0.7, (1, 1, 1, 0.7))
        self._put(pool, tex, b.x, b.y - b.radius * 0.5, rgba, flip=b.face[0] < 0)

    def _draw_rain(self, g):
        rp = self.rain_pool
        rp.begin()
        r = 0.0 if getattr(self, "hide_weather", False) else g.health.rain      # v1.1.1 havayı gizle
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

    def _draw_biome_fx(self, g, rp):
        """Biyom atmosferi: sis, düşen yapraklar, gölge. Geçişler yumuşak (lerp)."""
        b = BIOMES[g.biome]
        wx = b["weather"]
        fx = self._fx
        tgt = {"fog": 1.0 if wx.get("fog") else 0.0, "leaves": 1.0 if wx.get("leaves") else 0.0,
               "dark": b["effects"].get("dark", 0.0), "snow": 1.0 if wx.get("snow") else 0.0,
               "sand": 1.0 if wx.get("sand") else 0.0, "ash": 1.0 if wx.get("ash") else 0.0,
               "spores": 1.0 if wx.get("spores") else 0.0}
        wid = g.weather_id() if hasattr(g, "weather_id") else None      # v0.5.0 hava olayları
        if wid:
            tgt["fog"] = max(tgt["fog"], g.fog_level() * 2.5)
            if wid == "sandstorm":
                tgt["sand"] = 2.5
            elif wid == "ashfall":
                tgt["ash"] = 1.6
            elif wid == "spores":
                tgt["spores"] = 1.6
        if hasattr(g, "snowing") and g.snowing():
            tgt["snow"] = 1.0
        if hasattr(g, "season") and g.season == "autumn" and g.climate() == "temperate":
            tgt["leaves"] = max(tgt["leaves"], 0.6)
        if getattr(self, "hide_weather", False):                      # v1.1.1: yalnız biyom karanlığı kalır
            tgt = {k: (v if k == "dark" else 0.0) for k, v in tgt.items()}
        for k, v in tgt.items():
            fx[k] = fx.get(k, 0.0) + (v - fx.get(k, 0.0)) * (0.2 if getattr(self, "hide_weather", False) else 0.02)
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
        if fx["fog"] > 1.0:                                           # v0.5.0 sis olayı: görüş azalır
            rp.draw(white, 0, 0, W, H, (0.82, 0.86, 0.86, min(0.45, 0.2 * (fx["fog"] - 1.0))))
        if fx["fog"] > 0.01:
            for i in range(4):
                y = ((i * 0.27 + t * 0.006 * (i + 1)) % 1.2 - 0.1) * H
                rp.draw(white, -W * 0.1, y, W * 1.2, H * 0.16, (0.85, 0.9, 0.88, 0.07 * fx["fog"]))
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

    def _dark_fill(self, cr, cg, cb, base):
        key = (cr, cg, cb, base)
        if getattr(self, "_dark_fill_key", None) != key:
            self._dark_fill_key = key
            self._dark_fill_buf = bytes((cr, cg, cb, max(0, min(255, base)))) * (DARK_W * DARK_H)
        if not hasattr(self, "_dark_lit"):
            self._dark_lit = [0.0] * (DARK_W * DARK_H)
        return self._dark_fill_buf

    def _draw_darkness(self, g):
        d = g.darkness()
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
        for lx, ly, lr in g.world.light_sources():
            px, py = (lx - self.cam_x) * z / sx, (ly - self.cam_y) * z / sy
            rx, ry = lr * z / sx, lr * z / sy
            if -rx < px < DARK_W + rx and -ry < py < DARK_H + ry:
                lights.append((px, py, rx, ry))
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
        buf[:] = self._dark_fill(cr, cg, cb, base)           # v1.0.1 hızlandırma: önce tüm maske karanlık,
        lit = self._dark_lit                                   # sonra her ışık yalnız kendi kutusunu gezer
        for k in range(len(lit)):                              # (önceden her piksel × her ışık: yer altında
            lit[k] = 0.0                                       # 64×36×(ışık) iç döngü, telefonda yavaştı)
        for lx, ly, rx, ry in lights:
            if rx <= 0 or ry <= 0:
                continue
            x0, x1 = max(0, int(lx - rx)), min(DARK_W - 1, int(lx + rx) + 1)
            y0, y1 = max(0, int(ly - ry)), min(DARK_H - 1, int(ly + ry) + 1)
            irx, iry = 1.0 / rx, 1.0 / ry
            for y in range(y0, y1 + 1):
                dy = (y + 0.5 - ly) * iry
                dy2 = dy * dy
                if dy2 >= 1.0:
                    continue
                row = y * DARK_W
                for x in range(x0, x1 + 1):
                    dx = (x + 0.5 - lx) * irx
                    v = 1.0 - dx * dx - dy2
                    if v > lit[row + x]:
                        lit[row + x] = v
        for k in range(len(lit)):
            v = lit[k]
            if v > 0.0:
                buf[k * 4 + 3] = int(base * (1.0 - v))
        self.dark_tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
        self.dark_rect.texture = self.dark_tex
