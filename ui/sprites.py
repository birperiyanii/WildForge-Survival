"""Pixel art varlıklarını yükler (assets/sprites, tools/make_sprites.py ile üretilir).

0.0.6 Beta görsel kimliği: 2D üç çeyrek üstten, elle çizilmiş hissi veren pixel art.
Her sanat pikseli dünyada PS (=2) birim büyüklüğündedir; dokular en yakın komşu
filtresiyle çizilir, böylece pikseller keskin kalır."""

import json
import os

from kivy.core.image import Image as CoreImage
from kivy.graphics.texture import Texture

from game.config import CHUNK
from game.world import hash2, BUSH_KINDS
from game.biomes import (DEEP, WATER, SAND, GRASS, FOREST, ROCKY, MOUNTAIN, MEADOW, LEAVES, MOSS, SNOW, ICE,
                         DUNE, DRY, MUD, MARSH, JUNGLE, CLIFF, PEAK, ASH, LAVA, BASALT, MYCEL,
                         CAVE_FLOOR, CAVE_WALL, DIRT_FLOOR, CRYSTAL_FLOOR, ANCIENT_FLOOR, ANCIENT_WALL, SECRET_WALL,
                         GAS_FLOOR, CRACKED, RUBBLE, DEEP_FLOOR, CAVE_WALLS)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPRITE_DIR = os.path.join(ROOT, "assets", "sprites")
PACK_ROOT = os.path.join(ROOT, "assets", "packs")
# Doku paketleri: "klasik" = assets/sprites (eski görünüm); diğerleri assets/packs/<ad>/ içindeki dosyalarla
# klasik görsellerin üzerine yazar (eksik dosya klasikten gelir).
# v1.0.0: "Yeni" paketi kaldırıldı (kaynakları assets/source/yeni_pack); Gerçekçi, Retro ve Çizgi Film eklendi
# v1.0.0.2 görünüm sistemi (kullanıcı kararları): oyun içi doku = tarz × çözünürlük (her biri ayrı paket:
# <tarz> = 16×16, <tarz>_<n>); arayüz teması ayrı (assets/themes/<tema>); birleşik mod ikisini birden ayarlar.
# Paketler tools/make_appearance.py ile üretilir (CI'da, depoya eklenmez).
TEXTURE_STYLES = [("klasik", "Klasik"), ("dogal", "Doğal"), ("gercekci", "Gerçekçi"), ("retro", "Retro"),
                  ("cizgi", "Çizgi Film"), ("kiyamet", "Kıyamet"), ("pastel", "Pastel"),
                  ("minimalist", "Minimalist"), ("vahsi", "Vahşi"), ("bit8", "8 Bit"),
                  ("gunduz", "Gündüz (açık)"), ("gece", "Gece (koyu)")]
RESOLUTIONS = [(8, "8×8"), (16, "16×16"), (32, "32×32"), (48, "48×48"), (64, "64×64")]
UI_THEMES = [(k, n) for k, n in TEXTURE_STYLES if k != "dogal"]          # Klasik = mevcut arayüz
# birleşik mod: (ad, arayüz teması, doku tarzı, çözünürlük)
COMBOS = [(k, n, "klasik" if k == "dogal" else k, k, 48 if k == "gercekci" else 16) for k, n in TEXTURE_STYLES]
TEXTURE_PACKS = [(k, n) for k, n in TEXTURE_STYLES]                       # eski adlar (16×16)
THEME_ROOT = os.path.join(ROOT, "assets", "themes")
_PACK = None
_THEME = None


def pack_name(style, res):
    return style if int(res) == 16 else "%s_%d" % (style, int(res))


def split_pack(pack):
    """"dogal_32" -> ("dogal", 32); "retro" -> ("retro", 16)."""
    st, _, r = (pack or "dogal").rpartition("_")
    if st and r.isdigit():
        return st, int(r)
    return pack or "dogal", 16


def pack_dir():
    if _PACK and _PACK != "klasik":
        d = os.path.join(PACK_ROOT, _PACK)
        if os.path.isdir(d):
            return d
    return None


def _pack_chain():
    """Paket klasörü, sonra base.txt'teki paket (32 ve üstünde zemin karoları 16×16 paketinden)."""
    d = pack_dir()
    out = []
    while d and d not in out and len(out) < 3:
        out.append(d)
        try:
            with open(os.path.join(d, "base.txt")) as f:
                b = f.read().strip()
        except OSError:
            break
        d = os.path.join(PACK_ROOT, b) if b and b != "klasik" and os.path.isdir(os.path.join(PACK_ROOT, b)) else None
    return out


MOD_TEX_DIRS = []        # v1.1.1 etkin doku/canlı modlarının görsel klasörleri (paketten önce aranır)
MOD_UI_DIRS = []         # v1.1.1 etkin arayüz modlarının klasörleri (temadan önce aranır)


def set_mod_dirs(tex_dirs, ui_dirs):
    MOD_TEX_DIRS[:] = [d for d in tex_dirs if os.path.isdir(d)]
    MOD_UI_DIRS[:] = [d for d in ui_dirs if os.path.isdir(d)]


def _path(fn):
    for d in MOD_TEX_DIRS:
        p = os.path.join(d, fn)
        if os.path.exists(p):
            return p
    for d in _pack_chain():
        p = os.path.join(d, fn)
        if os.path.exists(p):
            return p
    return os.path.join(SPRITE_DIR, fn)


def set_ui_theme(theme):
    """Arayüz teması (assets/themes/<tema>/ui_*.png); "klasik" ya da eksik dosya: mevcut arayüz."""
    global _THEME
    _THEME = theme if theme and theme != "klasik" and os.path.isdir(os.path.join(THEME_ROOT, theme)) else None
    return _THEME or "klasik"


def ui_theme():
    return _THEME or "klasik"
PS = 2            # dünya birimi / sanat pikseli
TPX = 16          # karo başına sanat pikseli

TILE_NAMES = {DEEP: "deep", WATER: "water", SAND: "sand", GRASS: "grass", FOREST: "forest",
              ROCKY: "rocky", MOUNTAIN: "mountain", MEADOW: "meadow", LEAVES: "leaves", MOSS: "moss",
              SNOW: "snow", ICE: "ice", DUNE: "dune", DRY: "dry", MUD: "mud", MARSH: "marsh", JUNGLE: "jungle",
              CLIFF: "cliff", PEAK: "peak", ASH: "ash", LAVA: "lava", BASALT: "basalt", MYCEL: "mycel"}
MAP_COLORS = {DEEP: (27, 56, 100), WATER: (45, 98, 160), SAND: (220, 194, 140), GRASS: (92, 154, 68),
              FOREST: (53, 95, 49), ROCKY: (136, 144, 121), MOUNTAIN: (77, 76, 88),
              MEADOW: (128, 176, 78), LEAVES: (196, 110, 48), MOSS: (40, 92, 52), SNOW: (232, 238, 244),
              ICE: (166, 206, 232), DUNE: (226, 190, 120), DRY: (168, 132, 92), MUD: (96, 80, 56),
              MARSH: (70, 98, 82), JUNGLE: (36, 120, 60), CLIFF: (104, 92, 82), PEAK: (210, 216, 230),
              ASH: (96, 92, 92), LAVA: (230, 90, 30), BASALT: (56, 50, 52), MYCEL: (118, 82, 128)}
EDGE_OF = {WATER: "water_edge", MARSH: "marsh"}      # kıyı kenarı olan su türleri
TILE_NAMES.update({CAVE_FLOOR: "cave_floor", CAVE_WALL: "cave_wall", DIRT_FLOOR: "dirt_floor",
                   CRYSTAL_FLOOR: "crystal_floor", ANCIENT_FLOOR: "ancient_floor", ANCIENT_WALL: "ancient_wall",
                   SECRET_WALL: "secret_wall", GAS_FLOOR: "gas_floor", CRACKED: "cracked", RUBBLE: "rubble",
                   DEEP_FLOOR: "deep_floor"})
MAP_COLORS.update({CAVE_FLOOR: (92, 90, 100), CAVE_WALL: (30, 28, 34), DIRT_FLOOR: (110, 84, 58),
                   CRYSTAL_FLOOR: (90, 150, 220), ANCIENT_FLOOR: (150, 136, 110), ANCIENT_WALL: (70, 62, 50),
                   SECRET_WALL: (70, 62, 50), GAS_FLOOR: (110, 150, 60), CRACKED: (80, 76, 90), RUBBLE: (60, 58, 64),
                   DEEP_FLOOR: (66, 76, 100)})
FACED = {CAVE_WALL: "cave_wall_face", ANCIENT_WALL: "ancient_wall_face", SECRET_WALL: "secret_wall_face"}

_TILES = None


def _load_tiles():
    global _TILES
    if _TILES is None:
        with open(_path("tiles.json")) as f:
            idx = json.load(f)
        with open(_path("tiles.bin"), "rb") as f:
            blob = f.read()
        row = idx["size"] * 4
        tiles = {}
        for name, offsets in idx["tiles"].items():
            tiles[name] = [[blob[o + r * row:o + (r + 1) * row] for r in range(idx["size"])] for o in offsets]
        _TILES = tiles
    return _TILES


def _tile_name(world, tx, ty, t):
    if t == MOUNTAIN and world.tile_at(tx, ty - 1) != MOUNTAIN:
        return "mountain_face"           # üç çeyrek bakış: dağın ön yüzü görünür
    if t in (CLIFF, PEAK) and world.tile_at(tx, ty - 1) != t:
        return TILE_NAMES[t] + "_face"
    if t in FACED and world.tile_at(tx, ty - 1) not in CAVE_WALLS:
        return FACED[t]                  # mağara duvarının görünen ön yüzü
    if t == WATER and world.tile_at(tx, ty + 1) not in (WATER, DEEP):
        return "water_edge"              # kıyının ışıklı kenarı
    return TILE_NAMES.get(t, "grass")


SNOWY_TILES = ("grass", "forest", "meadow", "leaves", "moss", "rocky", "mud")   # ılıman kara karoları
_SNOW_CACHE = {}


def _snow_px(r, g, b, a, k, h):
    """Bir pikseli kar ile örter: k (0..1) örtü oranı, h piksel karması (0..1). Kar beyazı hafif mavi gölgeli."""
    if a == 0 or h > k:
        return r, g, b, a
    lum = (r * 3 + g * 6 + b) / 10.0
    shade = 226 + int(28 * min(1.0, lum / 160.0))         # karonun ışık-gölgesi karda da kalır
    return min(255, shade), min(255, shade + 4), min(255, shade + 12), a


def _ice_px(r, g, b, a):
    return min(255, (r + 170) // 2), min(255, (g + 205) // 2), min(255, (b + 228) // 2), a


def snow_tiles(level, frozen=False):
    """v1.1.1: ılıman kışta karolar gerçekten karla örtülür (önceden yalnız ince beyaz katman vardı).
    level 0..1 (kar örtüsü), frozen: göl ve dereler donar. Sonuç önbellekte tutulur."""
    key = (round(level, 2), bool(frozen), id(_load_tiles()))
    t = _SNOW_CACHE.get(key)
    if t is not None:
        return t
    base = _load_tiles()
    out = dict(base)
    if level > 0:
        for name in SNOWY_TILES:
            if name not in base:
                continue
            vs = []
            for vi, rows in enumerate(base[name]):
                new = []
                for ry, row in enumerate(rows):
                    ba = bytearray(row)
                    for px in range(len(ba) // 4):
                        h = (((px // 2) * 73856093) ^ ((ry // 2) * 19349663) ^ (vi * 83492791)) % 1000 / 1000.0
                        ba[px * 4:px * 4 + 4] = bytes(_snow_px(ba[px * 4], ba[px * 4 + 1], ba[px * 4 + 2],
                                                               ba[px * 4 + 3], level, h))
                    new.append(bytes(ba))
                vs.append(new)
            out[name] = vs
    if frozen:
        for name in ("water", "water_edge"):
            if name in base:
                out[name] = [[bytes(b for i in range(0, len(row), 4) for b in _ice_px(*row[i:i + 4]))
                              for row in rows] for rows in base[name]]
    if len(_SNOW_CACHE) > 8:
        _SNOW_CACHE.clear()
    _SNOW_CACHE[key] = out
    return out


def build_chunk_texture(world, cx, cy, snow=0.0, frozen=False):
    """Bir chunk'ın zeminini 256×256 piksellik tek dokuya dizer. v1.1.1: snow/frozen kış görünümü."""
    from .tileblend import chunk_rows       # biyomlar arası yumuşak geçiş
    tiles = snow_tiles(snow, frozen) if (snow > 0 or frozen) else _load_tiles()
    x0, y0 = cx * CHUNK, cy * CHUNK
    buf = chunk_rows(x0, y0, CHUNK, TPX, tiles, lambda tx, ty: _tile_name(world, tx, ty, world.tile_at(tx, ty)))
    size = CHUNK * TPX
    tex = Texture.create(size=(size, size), colorfmt="rgba")
    tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    tex.mag_filter = "nearest"
    tex.min_filter = "nearest"
    return tex


def _load(name):
    tex = CoreImage(_path(name + ".png")).texture
    tex.mag_filter = "nearest"
    tex.min_filter = "nearest"
    return tex


def _load_ui(name):
    tex = CoreImage(ui_path(name)).texture
    tex.mag_filter = "nearest"
    tex.min_filter = "nearest"
    return tex


def ui_path(name):
    for d in MOD_UI_DIRS:
        p = os.path.join(d, name + ".png")
        if os.path.exists(p):
            return p
    if _THEME:
        p = os.path.join(THEME_ROOT, _THEME, name + ".png")
        if os.path.exists(p):
            return p
    return _path(name + ".png")


def _hd_names():
    """Kullanıcı sayfalarından gelen yüksek yoğunluklu görseller (ad -> yoğunluk). Dünyada eski boyutta çizilir."""
    out = {}
    d = pack_dir()
    if not d:
        return out
    for fn, k in (("hd2.txt", 2), ("hd3.txt", 3), ("hd4.txt", 4)):      # v1.0.0.2: 32 / 48 / 64
        try:
            with open(os.path.join(d, fn)) as f:
                for ln in f:
                    if ln.strip():
                        out[ln.strip()] = k
        except OSError:
            pass
    return out


class Sprites:
    def __init__(self, pack="klasik"):
        self.tex = {}
        self.hd = {}                 # id(texture) -> yoğunluk (1 = normal piksel sanat)
        self.icons = {}
        self.hud = {}
        self.ui = {}
        self.load(pack)

    def load(self, pack):
        """Doku paketini (yeniden) yükler. Sözlükler yerinde güncellenir: bu nesneyi tutan tüm arayüz
        parçaları yeni dokuları görür. Zemin karoları önbelleği de sıfırlanır."""
        global _PACK, _TILES
        _PACK = pack
        _TILES = None
        self.requested = pack
        self.pack = pack if pack_dir() else "klasik"
        hd_names = _hd_names()
        for dct in (self.tex, self.hd, self.icons, self.hud, self.ui):
            dct.clear()
        names = set(os.listdir(SPRITE_DIR))
        if pack_dir():
            names |= set(os.listdir(pack_dir()))
        for d in MOD_TEX_DIRS:                             # v1.1.1 modların yeni görselleri (ör. yeni canlı)
            names |= {f for f in os.listdir(d) if f.endswith(".png")}
        for fn in sorted(names):
            if not fn.endswith(".png") or fn.startswith("ui_"):
                continue
            name = fn[:-4]
            tex = _load(name)
            if name.startswith("icon_"):
                self.icons[name[5:]] = tex
                if name in hd_names:                       # v1.0.0: Gerçekçi pakette ikonlar da 3× ayrıntılı
                    self.hd[id(tex)] = hd_names[name]
                    tex.min_filter = "linear"
            elif name.startswith("hud_"):
                self.hud[name[4:]] = tex
            else:
                self.tex[name] = tex
                if name in hd_names:
                    self.hd[id(tex)] = hd_names[name]
                    tex.min_filter = "linear"       # küçültülerek çizilir: kırpışmasın
        self.white = Texture.create(size=(1, 1))
        self.white.blit_buffer(b"\xff\xff\xff\xff", colorfmt="rgba", bufferfmt="ubyte")
        self.shadow = self.tex["shadow"]
        self.ui.update({fn[:-4]: _load_ui(fn[:-4]) for fn in names if fn.startswith("ui_") and fn.endswith(".png")})

    def reload_ui(self):
        """Arayüz teması değişince arayüz dokuları yeniden yüklenir.
        v1.0.1: eski doku -> yeni doku eşlemesini döndürür (ekrandaki öğeler ui/retheme.py ile güncellenir)."""
        tex_map = {}
        for name in list(self.ui):
            old = self.ui[name]
            self.ui[name] = _load_ui(name)
            tex_map[id(old)] = self.ui[name]
        return tex_map

    def size(self, tex):
        k = self.hd.get(id(tex), 1)
        return tex.width * PS / k, tex.height * PS / k

    def icon(self, item_id):
        return self.icons.get(item_id) or self.icons.get("stone")

    def obj_texture(self, obj, t=0.0):
        k = obj["kind"]
        if k.startswith("v_"):                       # v0.4.0 köy yapıları: görsel adı nesne verisinde
            d = obj["data"]
            spr = d.get("spr", "rock")
            if d.get("lvl", 1) >= 3 and spr.startswith("vh_"):
                return self.tex.get(spr + "_2") or self.tex.get(spr) or self.tex["rock"]
            if spr == "campfire_lit":
                return self.tex["campfire_lit2" if int(t * 6) % 2 else "campfire_lit"]
            return self.tex.get(spr) or self.tex["rock"]
        if k == "dig_site":                          # v0.5.0: kazıldıkça derinleşir
            lv = obj["data"].get("layer", 0)
            return self.tex["dig_site_%d" % min(2, lv)] if lv else self.tex["dig_site"]
        if k in ("feeder", "water_trough"):
            full = obj["data"].get("food" if k == "feeder" else "water", 0) > 0
            return self.tex[k + ("_full" if full else "")]
        if k in BUSH_KINDS:
            return self.tex.get(k + "_" + (obj["state"] or "berries")) or self.tex["bush_berries"]
        if k == "mushroom" and obj["data"].get("toxic"):
            return self.tex["mushroom_toxic"]
        if k == "campfire":
            if obj["state"] == "lit":
                return self.tex["campfire_lit2" if int(t * 6) % 2 else "campfire_lit"]
            return self.tex["campfire"]
        if k == "bed":
            return self.tex["bed_v" if obj.get("rot") else "bed"]
        if k == "cave_entrance" and obj["data"].get("v"):
            return self.tex.get("cave_entrance_" + obj["data"]["v"]) or self.tex["cave_entrance"]
        return self.tex.get(k) or self.tex["rock"]
