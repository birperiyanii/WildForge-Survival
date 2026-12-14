"""Pixel art varlıklarını yükler (assets/sprites, tools/make_sprites.py ile üretilir).

0.0.6 Beta görsel kimliği: 2D üç çeyrek üstten, elle çizilmiş hissi veren pixel art.
Her sanat pikseli dünyada PS (=2) birim büyüklüğündedir; dokular en yakın komşu
filtresiyle çizilir, böylece pikseller keskin kalır."""

import json
import os

from kivy.core.image import Image as CoreImage
from kivy.graphics.texture import Texture

from game.config import CHUNK
from game.world import DEEP, WATER, SAND, GRASS, FOREST, ROCKY, MOUNTAIN, hash2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPRITE_DIR = os.path.join(ROOT, "assets", "sprites")
PS = 2            # dünya birimi / sanat pikseli
TPX = 16          # karo başına sanat pikseli

TILE_NAMES = {DEEP: "deep", WATER: "water", SAND: "sand", GRASS: "grass", FOREST: "forest",
              ROCKY: "rocky", MOUNTAIN: "mountain"}
MAP_COLORS = {DEEP: (27, 56, 100), WATER: (45, 98, 160), SAND: (220, 194, 140), GRASS: (92, 154, 68),
              FOREST: (53, 95, 49), ROCKY: (136, 144, 121), MOUNTAIN: (77, 76, 88)}

_TILES = None


def _load_tiles():
    global _TILES
    if _TILES is None:
        with open(os.path.join(SPRITE_DIR, "tiles.json")) as f:
            idx = json.load(f)
        with open(os.path.join(SPRITE_DIR, "tiles.bin"), "rb") as f:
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
    if t == WATER and world.tile_at(tx, ty + 1) not in (WATER, DEEP):
        return "water_edge"              # kıyının ışıklı kenarı
    return TILE_NAMES.get(t, "grass")


def build_chunk_texture(world, cx, cy):
    """Bir chunk'ın zeminini 256×256 piksellik tek dokuya dizer."""
    tiles = _load_tiles()
    x0, y0 = cx * CHUNK, cy * CHUNK
    buf = bytearray()
    for ly in range(CHUNK):            # alttan üste (GL dokusu)
        ty = y0 + ly
        sel = []
        for lx in range(CHUNK):
            tx = x0 + lx
            name = _tile_name(world, tx, ty, world.tile_at(tx, ty))
            variants = tiles.get(name) or tiles["grass"]
            sel.append(variants[int(hash2(7, tx, ty) * len(variants)) % len(variants)])
        for r in range(TPX):
            buf += b"".join(s[r] for s in sel)
    size = CHUNK * TPX
    tex = Texture.create(size=(size, size), colorfmt="rgba")
    tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    tex.mag_filter = "nearest"
    tex.min_filter = "nearest"
    return tex


def _load(name):
    tex = CoreImage(os.path.join(SPRITE_DIR, name + ".png")).texture
    tex.mag_filter = "nearest"
    tex.min_filter = "nearest"
    return tex


def ui_path(name):
    return os.path.join(SPRITE_DIR, name + ".png")


class Sprites:
    def __init__(self):
        self.tex = {}
        self.icons = {}
        self.hud = {}
        for fn in sorted(os.listdir(SPRITE_DIR)):
            if not fn.endswith(".png") or fn.startswith("ui_"):
                continue
            name = fn[:-4]
            tex = _load(name)
            if name.startswith("icon_"):
                self.icons[name[5:]] = tex
            elif name.startswith("hud_"):
                self.hud[name[4:]] = tex
            else:
                self.tex[name] = tex
        self.white = Texture.create(size=(1, 1))
        self.white.blit_buffer(b"\xff\xff\xff\xff", colorfmt="rgba", bufferfmt="ubyte")
        self.shadow = self.tex["shadow"]
        self.ui = {fn[:-4]: _load(fn[:-4]) for fn in os.listdir(SPRITE_DIR) if fn.startswith("ui_")}

    @staticmethod
    def size(tex):
        return tex.width * PS, tex.height * PS

    def icon(self, item_id):
        return self.icons.get(item_id) or self.icons.get("stone")

    def obj_texture(self, obj, t=0.0):
        k = obj["kind"]
        if k == "bush":
            return self.tex["bush_" + (obj["state"] or "berries")]
        if k == "mushroom" and obj["data"].get("toxic"):
            return self.tex["mushroom_toxic"]
        if k == "campfire":
            if obj["state"] == "lit":
                return self.tex["campfire_lit2" if int(t * 6) % 2 else "campfire_lit"]
            return self.tex["campfire"]
        if k == "bed":
            return self.tex["bed_v" if obj.get("rot") else "bed"]
        return self.tex.get(k) or self.tex["rock"]
