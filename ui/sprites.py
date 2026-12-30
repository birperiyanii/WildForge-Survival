"""Pixel art varlıklarını yükler (assets/sprites, tools/make_sprites.py ile üretilir).

0.0.6 Beta görsel kimliği: 2D üç çeyrek üstten, elle çizilmiş hissi veren pixel art.
Her sanat pikseli dünyada PS (=2) birim büyüklüğündedir; dokular en yakın komşu
filtresiyle çizilir, böylece pikseller keskin kalır."""

import json
import os

from kivy.core.image import Image as CoreImage
from kivy.graphics.texture import Texture

from game.config import CHUNK
from game.world import BUSH_KINDS
from game.biomes import (DEEP, WATER, SAND, GRASS, FOREST, ROCKY, MOUNTAIN, MEADOW, LEAVES, MOSS, SNOW, ICE,
                         DUNE, DRY, MUD, MARSH, JUNGLE, CLIFF, PEAK, ASH, LAVA, BASALT, MYCEL,
                         CAVE_FLOOR, CAVE_WALL, DIRT_FLOOR, CRYSTAL_FLOOR, ANCIENT_FLOOR, ANCIENT_WALL, SECRET_WALL,
                         GAS_FLOOR, CRACKED, RUBBLE, DEEP_FLOOR, CAVE_WALLS, POISON, BASALT_PATH, CRATER_RIM)

from . import packsheet

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPRITE_DIR = os.path.join(ROOT, "assets", "sprites")
PACK_ROOT = os.path.join(ROOT, "assets", "packs")
# Doku paketleri: "klasik" = assets/sprites (eski görünüm); diğerleri assets/packs/<ad>/ içindeki dosyalarla
# klasik görsellerin üzerine yazar (eksik dosya klasikten gelir).
# v1.0.0: "Yeni" paketi kaldırıldı (kaynakları assets/source/yeni_pack); Gerçekçi, Retro ve Çizgi Film eklendi
# v1.0.0.2 görünüm sistemi (kullanıcı kararları): oyun içi doku = tarz × çözünürlük (her biri ayrı paket:
# <tarz> = 16×16, <tarz>_<n>); arayüz teması ayrı (assets/themes/<tema>); birleşik mod ikisini birden ayarlar.
# Paketler tools/make_appearance.py ile üretilir (CI'da, depoya eklenmez).
TEXTURE_STYLES = [("yenitarz", "Yeni Tarz"),       # v1.0.0.3.8 (kullanıcı): varsayılan, eşya simgeleri tarzında dünya
                  ("klasik", "Klasik"), ("dogal", "Doğal"), ("gercekci", "Gerçekçi"), ("retro", "Retro"),
                  ("cizgi", "Çizgi Film"), ("kiyamet", "Kıyamet"), ("pastel", "Pastel"),
                  ("minimalist", "Minimalist"), ("vahsi", "Vahşi"), ("bit8", "8 Bit"),
                  ("gunduz", "Gündüz (açık)"), ("gece", "Gece (koyu)"),
                  ("fantezi", "Fantezi")]          # v1.0.0.3.6: kullanıcının gönderdiği paketlerden (depoda hazır)
RESOLUTIONS = [(8, "8×8"), (16, "16×16"), (32, "32×32"), (48, "48×48"), (64, "64×64")]
# v1.0.0.3.7 (kullanıcı): arayüz teması 7 tema × 3 mod (ui/v1037_palette.py, assets/themes/t37_<tema>_<mod>);
# eski doku tarzına bağlı arayüz temaları kaldırıldı. Ayarlarda "Arayüz teması" ve "Tema modu" ayrı seçilir.
from ui.v1037_palette import THEMES as UI_THEMES, MODES as UI_MODES          # noqa: E402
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
        base = _PACK.rsplit("_", 1)[0]               # v1.0.0.3.6: Fantezi'nin tek çözünürlüğü var (16)
        d = os.path.join(PACK_ROOT, base)
        if base in ("fantezi", "yenitarz") and os.path.isdir(d):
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


def _path(fn):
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


def set_ui_theme37(theme, mode, glass=False):
    """v1.0.0.3.7: tema + mod (t37_<tema>_<mod>) dokuları ve yazı renkleri birlikte uygulanır."""
    from ui.v1037_palette import theme_dir, THEMES, MODES, DEFAULT_THEME, DEFAULT_MODE, LIQUID
    theme = theme if theme in dict(THEMES) else DEFAULT_THEME
    mode = mode if mode in dict(MODES) else DEFAULT_MODE
    glass = bool(glass) or theme == LIQUID                 # 1.0.0.4.3: Liquid Glass ve öteki temaların cam sürümü
    set_ui_theme(theme_dir(theme, mode, glass))
    try:
        from ui.theme import apply_palette
        apply_palette(theme, mode, glass)
    except Exception:
        pass
    return ui_theme()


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
# v1.0.0.3.6: zehirli su, soğumuş lav yolu, krater kenarı (dokuları her pakette yüklemede türetilir)
TILE_NAMES.update({POISON: "poison", BASALT_PATH: "basalt_path", CRATER_RIM: "crater_rim"})
MAP_COLORS.update({POISON: (96, 176, 52), BASALT_PATH: (92, 80, 74), CRATER_RIM: (74, 40, 34)})
from game.biomes import MANA_POOL, ENERGY_POOL, SATIETY_POOL, SHADOW_POOL, VITAL_POOL  # noqa: E402  renkli göletler
TILE_NAMES.update({MANA_POOL: "mana_pool", ENERGY_POOL: "energy_pool", SATIETY_POOL: "satiety_pool",
                   SHADOW_POOL: "shadow_pool", VITAL_POOL: "vital_pool"})
MAP_COLORS.update({MANA_POOL: (150, 90, 220), ENERGY_POOL: (236, 200, 60), SATIETY_POOL: (236, 130, 180),
                   SHADOW_POOL: (30, 30, 40), VITAL_POOL: (214, 48, 78)})
TILE_NAMES[57] = "powder_snow"                      # 1.0.0.4 Tozlu Kar (game/v1040/powder.py)
MAP_COLORS[57] = (246, 250, 255)


def _recolor(rows, fn):
    out = []
    for y, r in enumerate(rows):
        b = bytearray(r)
        for i in range(0, len(b), 4):
            b[i], b[i + 1], b[i + 2] = fn(b[i], b[i + 1], b[i + 2], i // 4, y)
        out.append(bytes(b))
    return out


def _clamp(v):
    return 0 if v < 0 else (255 if v > 255 else int(v))


def _derive_tiles(tiles):
    """Pakette olmayan v1.0.0.3.6 zemin dokularını mevcut dokulardan üretir (her doku paketinde tutarlı)."""
    def poison(r, g, b, x, y):
        lum = (r * 0.3 + g * 0.59 + b * 0.11)
        lum = 120 + (lum - 120) * 0.55                      # pürüzsüz, yağlı yüzey (çimenden ayrılsın)
        return _clamp(lum * 0.42 + 28), _clamp(lum * 0.72 + 44), _clamp(lum * 0.18 + 6)

    def path(r, g, b, x, y):
        k = 1.28 if (x % 5 and y % 4) else 0.78          # yassı taş döşeme izi
        return _clamp(r * k + 10), _clamp(g * k + 6), _clamp(b * k + 2)

    def rim(r, g, b, x, y):
        lum = (r * 0.3 + g * 0.59 + b * 0.11)
        return _clamp(lum * 0.95 + 30), _clamp(lum * 0.48 + 8), _clamp(lum * 0.4 + 6)

    def hot(r, g, b, x, y):
        lum = (r * 0.3 + g * 0.59 + b * 0.11)
        if lum < 62:                                       # çatlakların içi kor gibi parlar
            return 235, _clamp(80 + lum * 1.4), 24
        return _clamp(lum * 0.72 + 14), _clamp(lum * 0.6 + 8), _clamp(lum * 0.58 + 8)

    def gas_ground(r, g, b, x, y):                         # gazlı zemin: mağara tabanı, hafif yosunlu
        return _clamp(r * 0.86 + 4), _clamp(g * 0.92 + 12), _clamp(b * 0.8)

    plan = (("gas_ground", "cave_floor", gas_ground), ("poison", "water", poison), ("poison_edge", "water_edge", poison),
            ("basalt_path", "basalt", path), ("crater_rim", "mountain", rim),
            ("crater_rim_face", "mountain_face", rim), ("cracked_hot", "cracked", hot))
    for name, src, fn in plan:
        if name not in tiles and src in tiles:
            tiles[name] = [_recolor(v, fn) for v in tiles[src]]

    def grey(r, g, b, x, y):                               # renkli göletler: su dokusunun açık gri hâli
        lum = (r * 0.3 + g * 0.59 + b * 0.11)              # (renk, sıvı ton geçişinde verilir)
        return _clamp(lum * 1.1 + 60), _clamp(lum * 1.1 + 60), _clamp(lum * 1.1 + 60)
    for name in ("mana_pool", "energy_pool", "satiety_pool", "shadow_pool", "vital_pool"):
        if name not in tiles and "water" in tiles:
            tiles[name] = [_recolor(v, grey) for v in tiles["water"]]
    return tiles

_TILES = None


def _make_puff(n=32):
    """Ortası dolu, kenarı sıfıra inen yuvarlak bulut dokusu (beyaz; renk çizimde verilir)."""
    import math as _m
    buf = bytearray()
    c = (n - 1) / 2.0
    for y in range(n):
        for x in range(n):
            d = _m.hypot(x - c, y - c) / c
            a = 0 if d >= 1 else int(255 * (1 - d * d) ** 1.6)
            buf += bytes((255, 255, 255, a))
    t = Texture.create(size=(n, n), colorfmt="rgba")
    t.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    t.min_filter = t.mag_filter = "linear"
    return t


def _make_puff_steps(n=24, steps=5):
    """v1.0.0.3.6 (kullanıcı seçimi): çok tonlu yumuşak geçişli bulut parçası. Ortası yoğun, kenara doğru basamak
    basamak şeffaflaşır (piksel sanatına uygun, keskin kenar yok). Gaz, sis ve bulutta kullanılır."""
    import math as _m
    buf = bytearray()
    c = (n - 1) / 2.0
    for y in range(n):
        for x in range(n):
            d = _m.hypot(x - c, y - c) / c
            v = 0.0 if d >= 1 else (1 - d * d) ** 1.2
            v = round(v * steps) / steps
            buf += bytes((255, 255, 255, int(255 * v)))
    t = Texture.create(size=(n, n), colorfmt="rgba")
    t.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    t.min_filter = t.mag_filter = "nearest"
    return t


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
        _TILES = _derive_tiles(tiles)
    return _TILES


def _tile_name(world, tx, ty, t):
    if t == MOUNTAIN and world.tile_at(tx, ty - 1) != MOUNTAIN:
        return "mountain_face"           # üç çeyrek bakış: dağın ön yüzü görünür
    if t in (CLIFF, PEAK) and world.tile_at(tx, ty - 1) != t:
        return TILE_NAMES[t] + "_face"
    if t in FACED and world.tile_at(tx, ty - 1) not in CAVE_WALLS:
        return FACED[t]                  # mağara duvarının görünen ön yüzü
    # v1.0.0.3.6 (cihaz testi: "suyun dokuları bozuk"): kıyıdaki düz, kesik ışık çizgisi (water_edge) kaldırıldı;
    # kıyı köpüğü artık çizimde yumuşak ve dalgalı (renderer._draw_liquid_tile).
    if t == CRATER_RIM and world.tile_at(tx, ty - 1) != CRATER_RIM:
        return "crater_rim_face"         # krater kenarının dışa bakan yüzü
    if t == GAS_FLOOR and "gas_ground" in (_TILES or {}):
        return "gas_ground"              # v1.0.0.3.6: gaz zemine değil üstünde yeşil bulut olarak çizilir
    if t == CRACKED and not getattr(world, "depth", 0):
        return "cracked_hot"             # v1.0.0.3.6 volkanik yüzeyde kor çatlaklar
    return TILE_NAMES.get(t, "grass")


# v1.0.0.3.6 (kullanıcı seçimi "B, çok tonlu geçiş"): sıvının derinlik bölgeleri keskin sınırla değil, kıyıdan
# ortaya doğru basamaklı tonlarla geçer. Renkler onaylanan örnekten (arayuz-secim/ikonlar/sivi-gecis.png).
LIQ_TONES = {"water": ((120, 200, 230), (60, 150, 210), (32, 100, 180), (18, 60, 130)),
             "mana": ((200, 156, 250), (150, 88, 234), (104, 42, 198), (58, 16, 124)),
             "energy": ((255, 238, 122), (248, 204, 44), (220, 156, 14), (150, 92, 0)),
             "satiety": ((255, 188, 220), (240, 124, 182), (210, 74, 144), (132, 30, 90)),
             "vital": ((255, 156, 160), (236, 74, 92), (190, 30, 66), (120, 14, 50)),      # 1.0.0.4 yakut
             "shadow": ((104, 104, 124), (60, 60, 78), (32, 32, 46), (10, 10, 16)),
             "lava": ((255, 210, 80), (250, 140, 40), (220, 70, 30), (140, 30, 20)),
             "poison": ((190, 240, 120), (120, 200, 70), (70, 150, 60), (40, 90, 50))}
LIQ_MIX = 0.62           # tonun ağırlığı: doku (dalga, kabarcık izleri) altta görünmeye devam eder
LIQ_BLOCK = 2            # 2×2 sanat pikseli bloklar: piksel sanatına uygun basamaklar


_LIQ_MARK = {"water": (255, 0, 254), "deep": (255, 0, 254), "lava": (254, 0, 255), "poison": (253, 1, 255),
             "mana_pool": (252, 2, 255), "energy_pool": (251, 3, 255), "satiety_pool": (250, 4, 255),
             "shadow_pool": (249, 5, 255), "vital_pool": (230, 24, 255)}
_MARK_GRP = {(255, 0, 254): "water", (254, 0, 255): "lava", (253, 1, 255): "poison", (252, 2, 255): "mana",
             (251, 3, 255): "energy", (250, 4, 255): "satiety", (249, 5, 255): "shadow",
             (230, 24, 255): "vital"}
LIQ_MIX_GRP = {"vital": 0.93, "mana": 0.93, "energy": 0.93, "satiety": 0.93, "shadow": 0.95}
LIQ_DEPTH_GAIN = {"vital": 1.75, "mana": 1.75, "energy": 1.75, "satiety": 1.75, "shadow": 1.75}   # küçük göletler: derin öz belirgin


LAST_MASK = None


def _liquid_gradient(world, x0, y0, n, tpx, buf, tiles, name_at):
    """Sıvı piksellerinde derinliği karo merkezleri arasında yumuşatır, üçte birlik basamaklarla tonlar. Hangi pikselin
    sıvı olduğunu, sıvı karolarını tek renkli işaretle değiştirip aynı organik kıyı geçişiyle yeniden dizerek bulur
    (kıyının kıvrımlı biçimi bozulmaz)."""
    from game import liquids as L
    from .tileblend import chunk_rows
    grp_of = L.GROUP
    gx = {}
    dep = {}
    any_liq = False
    for ty in range(y0 - 1, y0 + n + 1):
        for tx in range(x0 - 1, x0 + n + 1):
            g_ = grp_of.get(world.tile_at(tx, ty))
            gx[(tx, ty)] = g_
            dep[(tx, ty)] = L.depth_f(world, tx, ty) if g_ in LIQ_TONES else 0     # 1.0.0.3.9: yuvarlak geçiş
            if g_ in LIQ_TONES:
                any_liq = True
    if not any_liq:
        return buf
    mt = dict(tiles)
    for nm, col in _LIQ_MARK.items():
        if nm in tiles:
            rw = bytes(col + (255,)) * tpx
            mt[nm] = [[rw] * tpx]
    from . import tileblend as _tb
    saved = _tb._wcache
    _tb._wcache = {}                        # işaret dizimi gerçek dokunun önbelleğini kullanmasın
    try:
        mask = chunk_rows(x0, y0, n, tpx, mt, name_at)
    finally:
        _tb._wcache = saved
    global LAST_MASK
    LAST_MASK = ((x0, y0, n, tpx), mask)    # 1.0.0.4.3: yükseklik çizimi su piksellerini buradan tanır
    out = bytearray(buf)
    row = n * tpx * 4
    b = LIQ_BLOCK
    k = LIQ_MIX
    size = n * tpx

    def d_(a, c, g_):
        return dep[(a, c)] if gx.get((a, c)) == g_ else 0

    for py in range(0, size, b):
        v_ = y0 + (py + b / 2.0) / tpx - 0.5
        j = int(v_ // 1)
        fy = v_ - j
        for px in range(0, size, b):
            o = py * row + px * 4
            g_ = _MARK_GRP.get((mask[o], mask[o + 1], mask[o + 2]))
            if g_ is None:                      # 1.0.0.4.3: bloğun yalnız bir köşesi sudaysa da tonlansın (kıyıda koyu nokta)
                for q in (o + (b - 1) * 4, o + (b - 1) * row, o + (b - 1) * (row + 4)):
                    g_ = g_ or _MARK_GRP.get((mask[q], mask[q + 1], mask[q + 2]))
                if g_ is None:
                    continue
            u_ = x0 + (px + b / 2.0) / tpx - 0.5
            i = int(u_ // 1)
            fx = u_ - i
            v = (d_(i, j, g_) * (1 - fx) * (1 - fy) + d_(i + 1, j, g_) * fx * (1 - fy) +
                 d_(i, j + 1, g_) * (1 - fx) * fy + d_(i + 1, j + 1, g_) * fx * fy)
            gain = LIQ_DEPTH_GAIN.get(g_)
            t = max(0.0, min(3.0, (v - 0.35) * gain if gain else (v - 0.5) * 1.2))   # kıyı açık, derin koyu
            ii = min(2, int(t))
            f = round((t - ii) * 3) / 3.0                   # üçte birlik basamaklar
            tones = LIQ_TONES[g_]
            k = LIQ_MIX_GRP.get(g_, LIQ_MIX)
            a_, c_ = tones[ii], tones[ii + 1]
            col = (a_[0] + (c_[0] - a_[0]) * f, a_[1] + (c_[1] - a_[1]) * f, a_[2] + (c_[2] - a_[2]) * f)
            for yy in range(b):
                for xx in range(b):
                    q = o + yy * row + xx * 4
                    if _MARK_GRP.get((mask[q], mask[q + 1], mask[q + 2])) != g_:
                        continue
                    out[q] = int(out[q] * (1 - k) + col[0] * k)
                    out[q + 1] = int(out[q + 1] * (1 - k) + col[1] * k)
                    out[q + 2] = int(out[q + 2] * (1 - k) + col[2] * k)
    return bytes(out)


def build_chunk_texture(world, cx, cy):
    """Bir chunk'ın zeminini 256×256 piksellik tek dokuya dizer."""
    from .tileblend import chunk_rows       # biyomlar arası yumuşak geçiş
    tiles = _load_tiles()
    x0, y0 = cx * CHUNK, cy * CHUNK
    name_at = lambda tx, ty: _tile_name(world, tx, ty, world.tile_at(tx, ty))      # noqa: E731
    buf = chunk_rows(x0, y0, CHUNK, TPX, tiles, name_at)
    try:
        buf = _liquid_gradient(world, x0, y0, CHUNK, TPX, buf, tiles, name_at)
    except Exception:                       # görsel iyileştirme: hata zemin çizimini durdurmasın
        pass
    from .v1040_powder import paint         # 1.0.0.4: Tozlu Kar ve Kum Birikintisi tümsekleri
    buf = paint(world, x0, y0, CHUNK, TPX, buf)
    size = CHUNK * TPX
    tex = Texture.create(size=(size, size), colorfmt="rgba")
    tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    tex.mag_filter = "nearest"
    tex.min_filter = "nearest"
    return tex


def _sheet_tex(s, name):
    """Tek dosyalı paketteki çizim (ui/packsheet.py). Dosyadan yüklenen dokuyla aynı yönde durur."""
    w, h, data = s.rgba(name)
    tex = Texture.create(size=(w, h), colorfmt="rgba")
    tex.blit_buffer(data, colorfmt="rgba", bufferfmt="ubyte")
    tex.flip_vertical()

    def again(t):                              # ekran bağlamı yenilenince (Android) içerik yeniden yazılır
        t.blit_buffer(s.rgba(name)[2], colorfmt="rgba", bufferfmt="ubyte")
    tex.add_reload_observer(again)
    return tex


def _load(name):
    tex = None
    for d in _pack_chain():
        if os.path.exists(os.path.join(d, name + ".png")):
            break
        s = packsheet.sheet(d)
        if s and name in s.index:
            tex = _sheet_tex(s, name)
            break
    if tex is None:
        tex = CoreImage(_path(name + ".png")).texture
    tex.mag_filter = "nearest"
    tex.min_filter = "nearest"
    return tex


def _theme_file(name):
    if _THEME:
        p = os.path.join(THEME_ROOT, _THEME, name + ".png")
        if os.path.exists(p):
            return p
    return None


def _load_ui(name):
    tex = CoreImage(ui_path(name)).texture
    glass = (_THEME or "").startswith("c43_") and name not in _UI_OVERRIDE and not name.startswith("ui_ic_")
    tex.mag_filter = tex.min_filter = "linear" if glass else "nearest"      # 1.0.0.4.3: cam görselleri yumuşak kenarlı
    return tex


_UI_OVERRIDE = {}          # v1.0.0.3.4: arayüz paketi modları (ui_ adı -> PNG yolu)


def ui_path(name):
    if name in _UI_OVERRIDE:
        return _UI_OVERRIDE[name]
    if _THEME:
        p = os.path.join(THEME_ROOT, _THEME, name + ".png")
        if os.path.exists(p):
            return p
        if name.startswith("ui_ic_"):                 # v1.0.0.3.7: yeni arayüz ikonları (Peritick: özgün ikonlar)
            p = os.path.join(THEME_ROOT, "_icons37", name + ".png")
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


from game.v1043.mech_data import DEV as MECH43  # noqa: E402


from game.nature import TREE_KINDS as TREE_SET  # noqa: E402
from game.v1043.woods_data import SAPLINGS as _SAPS  # noqa: E402

SAP43 = {iid: k for k, (iid, _n) in _SAPS.items()}     # fidan -> ağacı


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
        for d in _pack_chain():                            # v1.0.0.3.6: temel paketteki dosyalar da (efektler)
            names |= set(os.listdir(d))
            s = packsheet.sheet(d)
            if s:
                names |= {n + ".png" for n in s.names()}
        for fn in sorted(names):
            if not fn.endswith(".png") or fn.startswith("ui_"):
                continue
            name = fn[:-4]
            tex = _load(name)
            if name.startswith("hud_"):
                tp = _theme_file(name)                     # v1.0.0.3.6: arayüz teması HUD ikonlarını da değiştirir
                if tp:
                    tex = CoreImage(tp).texture
                    tex.mag_filter = tex.min_filter = "nearest"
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
        for d in _pack_chain():
            s = packsheet.sheet(d)
            if s:
                s.release()
        self.white = Texture.create(size=(1, 1))
        self.white.blit_buffer(b"\xff\xff\xff\xff", colorfmt="rgba", bufferfmt="ubyte")
        self.puff = _make_puff()                  # v1.0.0.3.6: yumuşak kenarlı bulut parçası (gaz, buhar)
        self.puff_steps = _make_puff_steps()      # v1.0.0.3.6: çok tonlu geçişli gaz / sis / bulut
        self.shadow = self.tex["shadow"]
        self.ui.update({fn[:-4]: _load_ui(fn[:-4]) for fn in names if fn.startswith("ui_") and fn.endswith(".png")})
        self._apply_mods()

    def reload_ui(self):
        """Arayüz teması değişince arayüz dokuları (ve temanın HUD ikonları) yeniden yüklenir."""
        for name in list(self.ui):
            self.ui[name] = _load_ui(name)
        for key in list(self.hud):
            tp = _theme_file("hud_" + key)
            tex = CoreImage(tp).texture if tp else _load("hud_" + key)
            tex.mag_filter = tex.min_filter = "nearest"
            self.hud[key] = tex

    def size(self, tex):
        k = self.hd.get(id(tex), 1)
        return tex.width * PS / k, tex.height * PS / k

    def icon(self, item_id):
        return self.icons.get(item_id) or self.icons.get("stone")

    def load_mod_icons(self, mod_store):
        """Load only validated PNG icon paths from enabled installed content mods; v1.0.0.3.4: doku ve arayüz
        paketi modlarının dokuları da uygulanır. Doku paketi değişince (load) yeniden uygulanır."""
        self._mod_store = mod_store
        self._apply_mods()

    def _apply_mods(self):
        store = getattr(self, "_mod_store", None)
        if store is None:
            return
        pairs = list(store.item_icons())
        try:
            pairs += [(n, p) for n, p in store.texture_overrides()]
        except Exception:
            pass
        _UI_OVERRIDE.clear()
        for name, path in pairs:
            if name.startswith("ui_"):
                _UI_OVERRIDE[name] = path
            try:
                tex = CoreImage(path).texture
                tex.mag_filter = "nearest"
            except Exception:
                continue                  # bozuk isteğe bağlı mod dokusu: oyunun kendi dokusu kalır
            if ":" in name:               # mod eşyası ikonu
                self.icons[name] = tex
            elif name.startswith("icon_"):
                self.icons[name[5:]] = tex
            elif name.startswith("hud_"):
                self.hud[name[4:]] = tex
            elif name.startswith("ui_"):
                self.ui[name] = tex
            else:
                self.tex[name] = tex
        self.add_mod_art(store.installed())

    def add_mod_art(self, manifests):
        """1.0.0.4.3: mod dosyasının içindeki çizimler (dünya açılırken o dünyanın modları için de çağrılır)."""
        from .v1043_mods import apply_manifests
        apply_manifests(self, manifests)

    def mech_texture(self, obj, t=0.0):
        k, d = obj["kind"], obj.get("data") or {}
        T = self.tex
        if k == "conveyor43":
            run = not d.get("wired") or d.get("sig")
            return T["conveyor43_%s_%d" % (d.get("d", "right"), int(t * 7) % 4 if run else 0)]
        if k == "blast_door":
            return T["blast_door_open" if obj["state"] == "open" else "blast_door"]
        n = k + "_" + d.get("d", "right") if (k + "_right") in T else k
        on = d.get("sig") if k == "electric_fence" else d.get("on")
        return (T.get(n + "_on") if on else None) or T.get(n) or T["rock"]

    season43 = "summer"                               # oyun ekranı her karede güncel mevsimi yazar

    def tree_texture(self, obj, k):
        """Ağacın duruma göre çizimi; doku paketinde o hâl yoksa sade çizimine düşer."""
        T, d = self.tex, obj.get("data") or {}
        if k == "stump":
            return T.get("stump_%s" % d["was"]) or T["stump"] if d.get("was") else T["stump"]
        n = k
        if k in SAP43:
            if not d.get("mid"):
                return T.get(k) or T["rock"]
            n = SAP43[k]
            if n + "_mid" not in T:
                return T.get(k) or T["rock"]
            n += "_mid"
        elif obj["state"] == "bare" and k + "_bare" in T:
            n = k + "_bare"
        return T.get("%s_%s" % (n, self.season43)) or T.get(n) or T["rock"]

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
        if k in MECH43:                                   # 1.0.0.4.3 devre parçaları: yön, açık/kapalı
            return self.mech_texture(obj, t)
        if k in TREE_SET or k in SAP43 or k == "stump":           # 1.0.0.4.3: mevsim, orta boy, kütük, toplanmış meyve
            return self.tree_texture(obj, k)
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
        if k == "tp_station":                        # 1.0.0.4: istasyonun ışığı döner (enerji yoksa durur)
            d_ = obj.get("data") or {}
            f_ = int(t * 6) % 4 if d_.get("e", 1) else 0
            return self.tex.get("tp_station_%d" % f_ if f_ else "tp_station") or self.tex["rock"]
        if k == "cargo_wagon":      # 1.0.0.4.1 duruma göre görünüm
            n_ = sum(1 for q in (obj.get("data") or {}).get("items") or () if q)
            return self.tex["cargo_wagon" + ("_2" if n_ > 12 else "_1" if n_ else "")]
        if k == "tnt":                               # v1.0.0.3.4: yanan fitil yanıp söner
            return self.tex["tnt_lit" if obj.get("state") == "lit" and int(t * 8) % 2 else "tnt"]
        if k == "campfire":
            if obj["state"] == "lit":
                return self.tex["campfire_lit2" if int(t * 6) % 2 else "campfire_lit"]
            return self.tex["campfire"]
        if k == "bed":
            return self.tex["bed_v" if obj.get("rot") else "bed"]
        if k == "cave_entrance" and obj["data"].get("v"):
            d_ = obj["data"]
            return (self.tex.get("cave_entrance_" + d_.get("b", "-")) or self.tex.get("cave_entrance_" + d_["v"])
                    or self.tex["cave_entrance"])
        ob = obj["data"].get("ob")                   # v1.0.0.3.8: cevher kayası bulunduğu biyomun tabanıyla
        if ob and obj["data"].get("big"):
            t_ = self.tex.get("big_%s_%s" % (k, ob)) or self.tex.get("big_%s_stone" % k)
            if t_ is not None:
                return t_
        if ob:
            t_ = self.tex.get("%s_%s" % (k, ob))
            if t_ is not None:
                return t_
        return self.tex.get(k) or self.tex["rock"]
