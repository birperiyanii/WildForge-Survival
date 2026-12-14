"""WildForge Survival pixel art üreticisi.  Çalıştırma: python tools/make_sprites.py

Çıktılar (assets/sprites/):
  <ad>.png          nesne, karakter, ikon ve arayüz parçaları
  tiles.bin/.json   zemin karoları (16×16, alttan üste RGBA) — chunk dokuları için
Bütün görseller özgündür ve bu dosyadaki kodla üretilir (lisans sorunu yoktur)."""

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixelart import (Canvas, ramp, hexc, bytes_bottom_up, LEAF, LEAF_DARK, BARK, STONE, WOOD,  # noqa: E402
                      BERRY, FIRE, SKIN, HAIR, SHIRT, PANTS, CLOTH, BLUE, GOLD, FUR_GREY, FUR_BROWN,
                      FUR_ORANGE, FUR_TAN, MUSH_BROWN, MUSH_RED, WHITE, GRASS_BLADE)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "sprites")
SPRITES = {}     # ad -> Canvas
TILES = {}       # ad -> [Canvas, ...] (varyantlar)


def sprite(name, w, h, seed=None):
    def deco(fn):
        c = Canvas(w, h, seed if seed is not None else (hash(name) & 0xFFFF))
        fn(c)
        SPRITES[name] = c
        return fn
    return deco


def put_sprite(name, c):
    SPRITES[name] = c


# =====================================================================  ZEMİN KAROLARI
def ground(c, r, base, spread, clumps=0, clump_r=None, specks=()):
    for y in range(16):
        for x in range(16):
            v = base + (c.rng.random() - 0.5) * spread
            c.put(x, y, c._shade(r, x, y, v))
    for _ in range(clumps):
        cx, cy = c.rng.randint(0, 15), c.rng.randint(0, 15)
        rr = clump_r or r
        for dy in range(-1, 2):
            for dx in range(-2, 3):
                if abs(dx) + abs(dy) <= 2 and c.rng.random() < 0.8:
                    c.put((cx + dx) % 16, (cy + dy) % 16, rr[c.rng.randint(1, len(rr) - 2)])
    for col, n in specks:
        for _ in range(n):
            c.put(c.rng.randint(0, 15), c.rng.randint(0, 15), col)


GRASS_G = ramp("2c5a2a", "3a7034", "4a863c", "5c9a44", "74b04e", "90c45c")
FOREST_G = ramp("1f3d22", "2a4e2a", "355f31", "426f37", "54833f", "6a9648")
SAND_G = ramp("9c7f52", "b89a66", "cdb07a", "dcc28c", "e9d4a2", "f4e4bc")
ROCK_G = ramp("4e5244", "616756", "747b67", "889079", "9ca48c", "b4bba2")
MOUNT_G = ramp("2c2b33", "3c3b45", "4d4c58", "605f6c", "777684", "908f9c")
WATER_G = ramp("1d3f6e", "24508a", "2d62a0", "3a76b4", "5a95cc", "8ab8e2")
DEEP_G = ramp("10233f", "152d52", "1b3864", "234677", "2d578c", "3e6ba2")


def make_tiles():
    for v in range(4):
        def grass(c, v=v):
            ground(c, GRASS_G, 0.55, 0.35, clumps=3, specks=[(GRASS_G[5], 3), (GRASS_G[1], 4)])
            if v == 1:
                c.put(4, 5, hexc("f2e27a")); c.put(11, 11, hexc("f2f2f2"))
            if v == 2:
                for x, y in ((3, 10), (12, 4)):
                    c.put(x, y, GRASS_G[5]); c.put(x, y - 1, GRASS_G[4])
        TILES.setdefault("grass", []).append(tile(grass, 10 + v))

        def forest(c, v=v):
            ground(c, FOREST_G, 0.5, 0.4, clumps=4, clump_r=LEAF_DARK,
                   specks=[(hexc("6b4a2a"), 3), (hexc("8a6a32"), 2)])
        TILES.setdefault("forest", []).append(tile(forest, 20 + v))

        def sand(c, v=v):
            ground(c, SAND_G, 0.58, 0.3, specks=[(SAND_G[1], 5), (SAND_G[5], 4)])
            if v == 3:
                c.hline(3, 7, 9, SAND_G[2]); c.hline(8, 12, 10, SAND_G[2])
        TILES.setdefault("sand", []).append(tile(sand, 30 + v))

        def rocky(c, v=v):
            ground(c, ROCK_G, 0.5, 0.45, clumps=3, clump_r=STONE, specks=[(STONE[1], 4), (GRASS_G[2], 3)])
        TILES.setdefault("rocky", []).append(tile(rocky, 40 + v))

        def mountain(c, v=v):
            ground(c, MOUNT_G, 0.6, 0.35, specks=[(MOUNT_G[5], 4), (MOUNT_G[0], 3)])
            x = c.rng.randint(3, 12)
            for y in range(3, 12):
                c.put(x + (1 if y % 3 == 0 else 0), y, MOUNT_G[0])
        TILES.setdefault("mountain", []).append(tile(mountain, 50 + v))

        def face(c, v=v):
            # dağ ön yüzü (güneyinde dağ olmayan karolar): dikey katmanlar
            for y in range(16):
                for x in range(16):
                    t = y / 15.0
                    base = 0.5 - 0.35 * t + (0.08 if (x + v) % 5 == 0 else 0)
                    c.put(x, y, c._shade(MOUNT_G, x, y, base + (c.rng.random() - 0.5) * 0.12))
            c.hline(0, 15, 0, MOUNT_G[5]); c.hline(0, 15, 1, MOUNT_G[4])
            for x in range(0, 16, 4):
                c.vline(x + (v % 2), 3, 14, MOUNT_G[0])
        TILES.setdefault("mountain_face", []).append(tile(face, 60 + v))

        def water(c, v=v):
            ground(c, WATER_G, 0.45, 0.12)
            for _ in range(2):
                x, y = c.rng.randint(1, 11), c.rng.randint(1, 14)
                c.hline(x, x + 3, y, WATER_G[4]); c.put(x + 1, y - 1, WATER_G[5])
        TILES.setdefault("water", []).append(tile(water, 70 + v))

        def water_edge(c, v=v):
            water(c, v)
            for x in range(16):
                c.put(x, 0, WATER_G[5]); c.put(x, 1, WATER_G[4] if (x + v) % 3 else WATER_G[5])
                if (x + v) % 4 == 0:
                    c.put(x, 2, WATER_G[4])
        TILES.setdefault("water_edge", []).append(tile(water_edge, 80 + v))

        def deep(c, v=v):
            ground(c, DEEP_G, 0.45, 0.12)
            x, y = c.rng.randint(2, 10), c.rng.randint(2, 13)
            c.hline(x, x + 2, y, DEEP_G[4])
        TILES.setdefault("deep", []).append(tile(deep, 90 + v))


def tile(fn, seed):
    c = Canvas(16, 16, seed)
    fn(c)
    return c


# =====================================================================  DOĞA
@sprite("tree", 26, 38)
def _tree(c):
    c.shadow(13, 34, 10, 3, 80)
    # gövde ve kökler
    c.box(10, 22, 15, 35, BARK, top=0.6, front=0.45, top_h=0)
    for x in range(10, 16):
        c.put(x, 22 + (x % 2), BARK[2])
    c.put(9, 35, BARK[2]); c.put(16, 35, BARK[2]); c.put(9, 34, BARK[3])
    c.vline(11, 24, 34, BARK[4]); c.vline(14, 25, 34, BARK[1])
    # taç: birkaç hacimli küme
    c.blob(13, 16, 11.5, 9, LEAF, light=0.3)
    c.blob(8, 12, 7, 6, LEAF, light=0.46)
    c.blob(18, 12, 6.5, 6, LEAF, light=0.4)
    c.blob(12, 7, 7, 5, LEAF, light=0.6)
    c.speckle(3, 4, 22, 20, [LEAF[5], LEAF[4]], 14)
    c.speckle(4, 14, 22, 23, [LEAF[0], LEAF[1]], 10)
    c.outline(0.55)


@sprite("stump", 16, 12)
def _stump(c):
    c.shadow(8, 9, 7, 2.5)
    c.box(3, 3, 12, 10, BARK, top=0.7, front=0.4, top_h=3)
    c.blob(7.5, 4, 4.5, 2, WOOD, light=0.8, noise=0)
    c.put(7, 4, WOOD[2]); c.put(8, 4, WOOD[2])
    c.outline(0.55)


@sprite("rock", 18, 14)
def _rock(c):
    c.shadow(9, 11, 8, 2.5)
    c.blob(9, 7.5, 8, 5.5, STONE, light=0.45)
    c.blob(7, 5.5, 4.5, 2.5, STONE, light=0.8, noise=0.05)
    c.line(11, 6, 13, 9, STONE[1])
    c.outline(0.55)


@sprite("boulder", 26, 20)
def _boulder(c):
    c.shadow(13, 17, 12, 3, 85)
    c.blob(13, 10, 12, 8.5, STONE, light=0.38)
    c.blob(9, 7, 7, 4, STONE, light=0.72)
    c.blob(18, 8, 4, 3, STONE, light=0.55)
    c.line(15, 10, 19, 15, STONE[0]); c.line(6, 12, 9, 14, STONE[1])
    c.speckle(3, 3, 23, 16, [hexc("6a8a4a"), hexc("7d9b55")], 6)   # yosun
    c.outline(0.5)


@sprite("pebble", 12, 8)
def _pebble(c):
    c.shadow(6, 6, 5, 1.5, 60)
    c.blob(4.5, 4.5, 3, 2.2, STONE, light=0.6)
    c.blob(8.5, 4, 2.4, 1.8, STONE, light=0.7)
    c.outline(0.6)


def bush(state):
    def fn(c):
        c.shadow(9, 13, 8, 2.5)
        r = LEAF if state != "bare" else LEAF_DARK
        c.blob(9, 8.5, 8, 5.5, r, light=0.45)
        c.blob(6, 6.5, 4.5, 3.5, r, light=0.62)
        c.blob(12, 6, 4, 3.2, r, light=0.58)
        if state == "berries":
            for x, y in ((4, 8), (8, 5), (12, 9), (14, 6), (9, 10), (6, 11)):
                c.put(x, y, BERRY[3]); c.put(x + 1, y, BERRY[2]); c.put(x, y + 1, BERRY[1])
                c.put(x, y - 1 if y > 1 else y, BERRY[4])
        if state == "bare":
            c.line(9, 12, 6, 5, BARK[2]); c.line(9, 12, 13, 6, BARK[2])
        c.outline(0.55)
    return fn


for _st in ("berries", "picked", "bare"):
    _c = Canvas(18, 15, 77 + len(_st))
    bush(_st)(_c)
    put_sprite("bush_" + _st, _c)


@sprite("tall_grass", 16, 14)
def _tall(c):
    for i, (x, h) in enumerate(((2, 8), (4, 11), (6, 9), (8, 13), (10, 10), (12, 12), (14, 7))):
        for y in range(h):
            shade = GRASS_BLADE[min(4, 1 + y * 4 // h)]
            c.put(x + (1 if y > h * 0.7 and i % 2 else 0), 13 - y, shade)
        c.put(x, 13, GRASS_BLADE[0])


def mush(r, spots):
    def fn(c):
        c.shadow(6, 10, 5, 1.6)
        c.box(4, 5, 7, 10, CLOTH, top=0.8, front=0.6, top_h=0)
        c.blob(5.5, 4.5, 5, 3.3, r, light=0.55, flat_bottom=6)
        for x, y in spots:
            c.put(x, y, WHITE[3])
        c.outline(0.55)
    return fn


_c = Canvas(12, 12, 5); mush(MUSH_BROWN, [])(_c); put_sprite("mushroom", _c)
_c = Canvas(12, 12, 6); mush(MUSH_RED, [(3, 3), (6, 2), (8, 4), (5, 5)])(_c); put_sprite("mushroom_toxic", _c)


# =====================================================================  YAPILAR
def campfire(lit, frame=0):
    def fn(c):
        c.shadow(9, 14, 8, 2.5)
        for i in range(9):
            a = i / 9 * math.tau
            x, y = 9 + math.cos(a) * 6.2, 12 + math.sin(a) * 3.2
            c.blob(x, y, 1.8, 1.5, STONE, light=0.6, noise=0)
        c.line(4, 13, 14, 10, WOOD[1]); c.line(4, 10, 14, 13, WOOD[2]); c.line(5, 12, 13, 11, WOOD[3])
        if lit:
            sway = (-1, 1)[frame]
            for y in range(0, 10):
                w = int((10 - y) * 0.45) + 1
                for x in range(-w, w + 1):
                    v = 1.0 - y / 11 - abs(x) / (w + 2) * 0.6
                    c.put(9 + x + (sway if y > 5 else 0), 11 - y, c._shade(FIRE, 9 + x, 11 - y, v))
            c.put(7, 2, FIRE[3]); c.put(11 + sway, 1, FIRE[4])
        else:
            c.speckle(6, 10, 12, 12, [hexc("3a3a3a"), hexc("555555")], 6)
        c.outline(0.6)
    return fn


for _lit, _f, _n in ((False, 0, "campfire"), (True, 0, "campfire_lit"), (True, 1, "campfire_lit2")):
    _c = Canvas(18, 16, 9); campfire(_lit, _f)(_c); put_sprite(_n, _c)


def planks(c, x0, y0, x1, y1, r, horizontal=True):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            k = (y - y0) if horizontal else (x - x0)
            v = 0.55 + (0.1 if k % 4 == 1 else 0) - (0.25 if k % 4 == 3 else 0)
            c.put(x, y, c._shade(r, x, y, v + (c.rng.random() - 0.5) * 0.1))
    for i in range(3):
        if horizontal:
            yy = y0 + i * 4 + 1
            c.put(x0 + 3 + i * 5 % (x1 - x0), yy, r[1])
        else:
            c.put(x0 + i * 4 + 1, y0 + 3 + i * 5 % (y1 - y0), r[1])


@sprite("floor_inner", 16, 16)
def _floor(c):
    planks(c, 0, 0, 15, 15, WOOD)
    for x in (5, 11):
        c.put(x, 2, WOOD[1]); c.put(x, 10, WOOD[1])


@sprite("wood_floor", 16, 16)
def _floor2(c):
    _floor(c)


@sprite("wall_h", 16, 22)
def _wall_h(c):
    c.shadow(8, 21, 8, 1.5, 60)
    c.box(0, 0, 15, 5, WOOD, top=0.85, front=0.85, top_h=6)
    planks(c, 0, 6, 15, 20, WOOD)
    c.hline(0, 15, 6, WOOD[0]); c.hline(0, 15, 20, WOOD[0])
    for x in (0, 15):
        c.vline(x, 6, 20, BARK[1])
    c.vline(7, 6, 20, BARK[2])


@sprite("wall_v", 16, 22)
def _wall_v(c):
    c.box(5, 0, 10, 21, WOOD, top=0.82, front=0.82, top_h=16)
    planks(c, 5, 16, 10, 21, WOOD)
    c.vline(5, 0, 21, WOOD[1]); c.vline(10, 0, 21, WOOD[0])
    c.hline(5, 10, 21, WOOD[0])


def door(open_, vert):
    def fn(c):
        if not vert:
            c.box(0, 0, 15, 5, WOOD, top=0.85, front=0.85, top_h=6)
            c.rect(0, 6, 1, 20, BARK[1]); c.rect(14, 6, 15, 20, BARK[1])
            if open_:
                c.rect(2, 6, 3, 20, WOOD[1])
                c.rect(4, 6, 13, 20, (20, 14, 10, 120))
            else:
                planks(c, 2, 6, 13, 20, WOOD, horizontal=False)
                c.hline(2, 13, 9, BARK[2]); c.hline(2, 13, 17, BARK[2])
                c.put(11, 13, GOLD[3]); c.put(11, 14, GOLD[2])
        else:
            c.box(5, 0, 10, 5, WOOD, top=0.82, front=0.82, top_h=6)
            c.box(5, 16, 10, 21, WOOD, top=0.82, front=0.5, top_h=3)
            if open_:
                c.rect(10, 6, 15, 7, WOOD[2])
            else:
                c.rect(6, 6, 9, 15, WOOD[3]); c.vline(6, 6, 15, WOOD[1]); c.put(8, 11, GOLD[3])
        c.outline(0.6)
    return fn


for _o in (False, True):
    for _v in (False, True):
        _c = Canvas(16, 22, 3)
        door(_o, _v)(_c)
        put_sprite("wood_door" + ("_v" if _v else "") + ("_open" if _o else ""), _c)


@sprite("wood_roof", 16, 16)
def _roof(c):
    R = ramp("3a1810", "5a2618", "7c3822", "9c4c2c", "bb6538", "d8864e")
    for y in range(16):
        for x in range(16):
            row = y // 4
            off = 4 if row % 2 else 0
            v = 0.62 - (y % 4) * 0.1 + (0.05 if (x + off) % 8 < 1 else 0)
            c.put(x, y, c._shade(R, x, y, v))
            if (x + off) % 8 == 0:
                c.put(x, y, R[1])
        c.put(0, y, R[2])
    for y in range(0, 16, 4):
        c.hline(0, 15, y + 3, R[1])


@sprite("chest", 16, 14)
def _chest(c):
    c.shadow(8, 12, 7, 2)
    c.box(1, 2, 14, 12, WOOD, top=0.75, front=0.45, top_h=4)
    c.hline(1, 14, 6, GOLD[1]); c.vline(3, 2, 12, GOLD[1]); c.vline(12, 2, 12, GOLD[1])
    c.rect(7, 6, 8, 8, GOLD[3]); c.put(7, 8, GOLD[1])
    c.outline(0.55)


@sprite("workbench", 18, 16)
def _bench(c):
    c.shadow(9, 14, 8, 2)
    c.rect(2, 8, 3, 14, WOOD[1]); c.rect(14, 8, 15, 14, WOOD[1])
    c.box(0, 3, 17, 9, WOOD, top=0.8, front=0.45, top_h=4)
    c.rect(3, 2, 7, 3, STONE[3]); c.hline(3, 7, 2, STONE[4])   # testere
    c.rect(11, 0, 12, 3, WOOD[1]); c.rect(9, 0, 14, 1, STONE[2])  # çekiç
    c.outline(0.55)


def bed(rot):
    def fn(c):
        c.shadow(8, 14, 8, 2)
        if rot == 0:
            c.box(0, 3, 15, 13, WOOD, top=0.7, front=0.4, top_h=7)
            c.rect(1, 3, 14, 9, CLOTH[2])
            c.rect(5, 3, 14, 9, BLUE[2]); c.hline(5, 14, 3, BLUE[3]); c.hline(5, 14, 9, BLUE[1])
            c.rect(1, 4, 3, 8, CLOTH[3])
        else:
            c.box(3, 0, 12, 14, WOOD, top=0.7, front=0.4, top_h=11)
            c.rect(4, 1, 11, 10, CLOTH[2])
            c.rect(4, 4, 11, 10, BLUE[2]); c.vline(4, 4, 10, BLUE[1]); c.hline(4, 11, 4, BLUE[3])
            c.rect(5, 1, 10, 2, CLOTH[3])
        c.outline(0.55)
    return fn


_c = Canvas(16, 16, 4); bed(0)(_c); put_sprite("bed", _c)
_c = Canvas(16, 16, 4); bed(1)(_c); put_sprite("bed_v", _c)


@sprite("table", 16, 14)
def _table(c):
    c.shadow(8, 12, 7, 2)
    c.rect(2, 7, 3, 13, WOOD[1]); c.rect(12, 7, 13, 13, WOOD[1])
    c.box(0, 2, 15, 8, WOOD, top=0.82, front=0.45, top_h=4)
    c.outline(0.55)


@sprite("chair", 12, 16)
def _chair(c):
    c.shadow(6, 14, 5, 1.6)
    c.rect(2, 10, 2, 15, WOOD[1]); c.rect(9, 10, 9, 15, WOOD[1])
    c.box(1, 8, 10, 11, WOOD, top=0.8, front=0.45, top_h=2)
    c.rect(1, 1, 10, 7, WOOD[3]); c.hline(1, 10, 3, WOOD[1]); c.hline(1, 10, 1, WOOD[4])
    c.outline(0.55)


@sprite("shelf", 16, 18)
def _shelf(c):
    c.shadow(8, 16, 7, 2)
    c.rect(1, 1, 14, 16, WOOD[1])
    for y in (5, 10, 15):
        c.box(1, y, 14, y + 1, WOOD, top=0.8, front=0.5, top_h=1)
    c.rect(3, 2, 5, 4, BERRY[2]); c.rect(9, 7, 12, 9, STONE[3]); c.rect(5, 12, 7, 14, GOLD[2])
    c.vline(1, 1, 16, WOOD[0]); c.vline(14, 1, 16, WOOD[0])
    c.outline(0.55)


@sprite("lamp", 10, 24)
def _lamp(c):
    c.shadow(5, 22, 4, 1.4)
    c.rect(3, 20, 6, 22, STONE[2]); c.hline(3, 6, 20, STONE[4])
    c.rect(4, 7, 5, 20, WOOD[1]); c.vline(4, 7, 20, WOOD[3])
    c.rect(2, 1, 7, 7, STONE[1])
    c.rect(3, 2, 6, 6, FIRE[4]); c.rect(4, 3, 5, 5, FIRE[5])
    c.hline(1, 8, 0, STONE[2]); c.hline(2, 7, 7, STONE[2])
    c.outline(0.6)


@sprite("shadow", 12, 4)
def _shadow(c):
    c.shadow(6, 2, 6, 2, 90)


# =====================================================================  KARAKTER
def player(direction, frame):
    """16×24 sevimli 3/4 karakter. frame: 0 duruş, 1 ve 2 adım."""
    def fn(c):
        c.shadow(8, 22, 6, 1.8, 80)
        step = (0, 1, -1)[frame]
        # bacaklar
        if direction in ("down", "up"):
            c.rect(5, 17, 7, 21 - max(0, step), PANTS[2]); c.rect(9, 17, 11, 21 - max(0, -step), PANTS[2])
            c.rect(5, 21 - max(0, step), 7, 21 - max(0, step), hexc("3a2a20"))
            c.rect(9, 21 - max(0, -step), 11, 21 - max(0, -step), hexc("3a2a20"))
        else:
            c.rect(6 + step, 17, 8 + step, 21, PANTS[2]); c.rect(8 - step, 17, 10 - step, 21, PANTS[1])
            c.hline(6 + step, 9 + step, 21, hexc("3a2a20")); c.hline(8 - step, 11 - step, 21, hexc("2a1e18"))
        # gövde
        c.box(4, 11, 11, 17, SHIRT, top=0.65, front=0.55, top_h=2)
        c.hline(4, 11, 16, PANTS[3])
        # kollar
        swing = step
        if direction in ("down", "up"):
            c.rect(3, 12 + swing, 3, 15 + swing, SKIN[3]); c.rect(12, 12 - swing, 12, 15 - swing, SKIN[3])
            c.rect(3, 11 + swing, 3, 12 + swing, SHIRT[2]); c.rect(12, 11 - swing, 12, 12 - swing, SHIRT[2])
        else:
            ax = 7 + swing
            c.rect(ax, 12, ax + 1, 15, SHIRT[1]); c.put(ax, 16, SKIN[3])
        # baş
        c.blob(8, 7, 5.2, 5, SKIN, light=0.62, noise=0.02)
        # saç
        if direction == "up":
            c.blob(8, 6.5, 5.4, 5, HAIR, light=0.5, noise=0.05)
        elif direction == "down":
            c.blob(8, 4.2, 5.4, 3.2, HAIR, light=0.55, noise=0.05)
            c.put(3, 6, HAIR[2]); c.put(13, 6, HAIR[2]); c.put(4, 7, HAIR[1]); c.put(12, 7, HAIR[1])
            c.put(6, 8, hexc("1c1c28")); c.put(10, 8, hexc("1c1c28"))
            c.put(6, 7, hexc("ffffff")); c.put(10, 7, hexc("ffffff"))
            c.put(8, 10, SKIN[1])
        else:
            right = direction == "right"
            c.blob(8 - (1 if right else -1), 4.6, 5.2, 3.6, HAIR, light=0.55, noise=0.05)
            bx = 4 if right else 12
            c.rect(bx - 1 if right else bx, 5, bx if right else bx + 1, 8, HAIR[1])
            ex = 10 if right else 6
            c.put(ex, 8, hexc("1c1c28")); c.put(ex, 7, hexc("ffffff"))
        c.outline(0.5)
        if direction == "left":
            c.img = c.img.transpose(0)  # FLIP_LEFT_RIGHT (simetrik çizimi aynala)
    return fn


for _d in ("down", "up", "right"):
    for _f in range(3):
        _c = Canvas(16, 24, 1)
        player(_d, _f)(_c)
        put_sprite("player_%s_%d" % (_d, _f), _c)
        if _d == "right":
            _l = Canvas(16, 24, 1)
            _l.img = _c.img.transpose(0)
            put_sprite("player_left_%d" % _f, _l)


# =====================================================================  HAYVANLAR (sağa bakan, yan görünüm)
def quad(c, r, body, head, legs, leg_len, frame, tail=None, ears=None, extra=None):
    bx, by, brx, bry = body
    hx, hy, hr = head
    c.shadow(bx, by + bry + leg_len - 0.5, brx + 1, 1.6, 75)
    for i, lx in enumerate(legs):
        off = (1 if (i % 2) ^ frame else -1)
        c.rect(lx + off * 0.5, by + bry - 2, lx + off * 0.5 + 1, by + bry + leg_len - 1, r[1])
        c.put(lx + off * 0.5, by + bry + leg_len - 1, r[0])
    if tail:
        tail(c)
    c.blob(bx, by, brx, bry, r, light=0.55)
    c.blob(hx, hy, hr, hr * 0.85, r, light=0.62)
    if ears:
        ears(c)
    if extra:
        extra(c)
    c.outline(0.5)


def animal(kind, frame):
    if kind == "rabbit":
        c = Canvas(14, 12, 2)
        quad(c, FUR_TAN, (6, 6.5, 4.2, 3), (10, 5, 2.6), (4, 8), 2, frame,
             tail=lambda c: c.blob(2, 5.5, 1.5, 1.5, WHITE, light=0.8, noise=0),
             ears=lambda c: (c.rect(9, 0, 9, 3, FUR_TAN[3]), c.rect(11, 0, 11, 3, FUR_TAN[2]), c.put(9, 1, BERRY[4])),
             extra=lambda c: c.put(11, 4, hexc("15151c")))
    elif kind == "deer":
        c = Canvas(24, 22, 3)
        quad(c, FUR_BROWN, (11, 11.5, 7, 4), (19, 7.5, 3), (6, 8, 14, 16), 7, frame,
             tail=lambda c: c.blob(4, 10, 1.5, 1.5, WHITE, light=0.8, noise=0),
             ears=lambda c: (c.line(18, 4, 16, 0, BARK[2]), c.line(20, 4, 22, 0, BARK[2]), c.put(15, 1, BARK[2]),
                             c.put(23, 1, BARK[2])),
             extra=lambda c: (c.put(21, 7, hexc("15151c")), c.put(22, 9, hexc("2a1a14")),
                              [c.put(x, 10, CLOTH[3]) for x in (9, 12, 14)]))
    elif kind == "fox":
        c = Canvas(20, 13, 4)
        quad(c, FUR_ORANGE, (9, 7, 5, 3), (15, 5.5, 2.8), (6, 8, 11, 13), 3, frame,
             tail=lambda c: (c.blob(3, 6, 3.5, 2.2, FUR_ORANGE, light=0.6), c.blob(1, 6, 1.5, 1.6, WHITE, light=0.9, noise=0)),
             ears=lambda c: (c.put(14, 2, FUR_ORANGE[2]), c.put(14, 1, FUR_ORANGE[1]), c.put(16, 2, FUR_ORANGE[2]),
                             c.put(16, 1, FUR_ORANGE[1])),
             extra=lambda c: (c.put(18, 6, WHITE[3]), c.put(17, 7, WHITE[2]), c.put(16, 5, hexc("15151c")),
                              c.put(19, 6, hexc("15151c"))))
    elif kind == "wolf":
        c = Canvas(24, 15, 5)
        quad(c, FUR_GREY, (11, 7.5, 6.5, 3.6), (18.5, 5.5, 3.2), (6, 8, 14, 16), 4, frame,
             tail=lambda c: c.line(5, 6, 1, 9, FUR_GREY[2]),
             ears=lambda c: (c.put(17, 2, FUR_GREY[2]), c.put(17, 1, FUR_GREY[1]), c.put(19, 2, FUR_GREY[2]),
                             c.put(19, 1, FUR_GREY[1])),
             extra=lambda c: (c.rect(21, 5, 23, 6, FUR_GREY[3]), c.put(23, 6, hexc("15151c")),
                              c.put(20, 4, GOLD[4]), c.hline(8, 15, 5, FUR_GREY[4])))
    return c


for _k in ("rabbit", "deer", "fox", "wolf"):
    for _f in (0, 1):
        put_sprite("%s_%d" % (_k, _f), animal(_k, _f))


# =====================================================================  İKONLAR (16×16)
def icon(name):
    def deco(fn):
        c = Canvas(16, 16, hash(name) & 0xFF)
        fn(c)
        c.outline(0.5)
        SPRITES["icon_" + name] = c
        return fn
    return deco


@icon("wood")
def _(c):
    for i, y in enumerate((9, 5)):
        c.box(2 + i, y, 13 + i, y + 4, BARK, top=0.7, front=0.5, top_h=1)
        c.blob(2.5 + i, y + 2, 1.6, 2, WOOD, light=0.85, noise=0)


@icon("stone")
def _(c):
    c.blob(6, 9, 5, 4, STONE, light=0.5); c.blob(10.5, 7, 4, 3.5, STONE, light=0.65)


@icon("fiber")
def _(c):
    for x in (4, 6, 8, 10, 12):
        c.line(x, 14, x + 1, 2, GRASS_BLADE[2 + x % 3])
    c.rect(3, 8, 13, 9, hexc("b08a4a"))


@icon("rope")
def _(c):
    R = ramp("5a4020", "8a6a3a", "b4945a", "d8bc80")
    for i in range(3):
        c.blob(8, 8, 6 - i * 1.6, 5 - i * 1.4, R, light=0.7 - i * 0.12, noise=0)
        c.blob(8, 8, 4.4 - i * 1.6, 3.4 - i * 1.4, R, light=0.3, noise=0)
    c.line(12, 11, 15, 14, R[2])


@icon("berry")
def _(c):
    c.blob(8, 3.5, 3, 1.8, LEAF, light=0.6, noise=0)
    for x, y in ((5, 9), (10, 9), (7.5, 12), (8, 6.5)):
        c.blob(x, y, 2.6, 2.6, BERRY, light=0.6, noise=0)
        c.put(int(x) - 1, int(y) - 1, BERRY[4])


@icon("mushroom")
def _(c):
    mush(MUSH_BROWN, [])(c)


@icon("toxic_mushroom")
def _(c):
    mush(MUSH_RED, [(3, 3), (6, 2), (8, 4), (5, 5)])(c)


def meat(c, r):
    c.blob(7, 8, 5.5, 4.5, r, light=0.55)
    c.rect(11, 6, 14, 7, WHITE[2]); c.blob(14.5, 5.5, 1.3, 1.3, WHITE, light=0.8, noise=0)
    c.blob(14.5, 8, 1.3, 1.3, WHITE, light=0.8, noise=0)


@icon("raw_meat")
def _(c):
    meat(c, ramp("5a1418", "8e2430", "c4404a", "e87478", "ffb0b0"))


@icon("cooked_meat")
def _(c):
    meat(c, ramp("3a1a0c", "6a3418", "945024", "bb7438", "d89a5c"))


def bowl(c, inner):
    c.blob(8, 9.5, 6.5, 4, WOOD, light=0.45)
    c.blob(8, 8, 6, 2.4, inner, light=0.55, noise=0)


@icon("wooden_bowl")
def _(c):
    bowl(c, WOOD[:3])


@icon("bowl_water")
def _(c):
    bowl(c, WATER_G)


@icon("boiled_water")
def _(c):
    bowl(c, WATER_G)
    for x in (5, 8, 11):
        c.put(x, 4, WHITE[2]); c.put(x + 1, 2, WHITE[1]); c.put(x, 0, WHITE[1])


def tool(c, head):
    c.line(3, 14, 12, 3, WOOD[2]); c.line(4, 14, 13, 3, WOOD[1])
    head(c)


@icon("axe")
def _(c):
    tool(c, lambda c: (c.blob(12, 4.5, 3, 3.5, STONE, light=0.6), c.line(14, 2, 15, 7, STONE[4])))


@icon("pickaxe")
def _(c):
    tool(c, lambda c: (c.line(6, 1, 15, 6, STONE[2]), c.line(7, 1, 15, 5, STONE[4]), c.put(5, 1, STONE[3])))


@icon("club")
def _(c):
    c.line(3, 14, 10, 6, WOOD[2]); c.blob(11.5, 4.5, 3.5, 3.5, WOOD, light=0.55)


@icon("spear")
def _(c):
    c.line(2, 14, 12, 4, WOOD[2]); c.line(3, 14, 13, 4, WOOD[1])
    for i in range(4):
        c.line(12 + i * 0.5, 4 - i, 15 - i, 1 + i * 0.2, STONE[3 + (i % 2)])
    c.put(11, 5, hexc("b08a4a")); c.put(12, 5, hexc("b08a4a"))


@icon("campfire")
def _(c):
    s = Canvas(18, 16, 9); campfire(True)(s)
    c.img.paste(s.img.resize((16, 14)), (0, 1), s.img.resize((16, 14)))


def shrink(src_name, size=(16, 16), off=(0, 0)):
    def fn(c):
        im = SPRITES[src_name].img
        w, h = im.size
        sc = min(16 / w, 16 / h)
        im = im.resize((max(1, int(w * sc)), max(1, int(h * sc))), 0)
        c.img.paste(im, ((16 - im.size[0]) // 2, 16 - im.size[1]), im)
    return fn


for _it, _src in (("workbench", "workbench"), ("wood_floor", "floor_inner"), ("wood_wall", "wall_h"),
                  ("wood_door", "wood_door"), ("chest", "chest"), ("wood_roof", "wood_roof"), ("bed", "bed"),
                  ("table", "table"), ("chair", "chair"), ("shelf", "shelf"), ("lamp", "lamp")):
    _c = Canvas(16, 16, 1)
    shrink(_src)(_c)
    SPRITES["icon_" + _it] = _c


@icon("bandage")
def _(c):
    c.blob(7, 9, 5.5, 4.5, CLOTH, light=0.7); c.blob(7, 9, 2, 1.6, CLOTH, light=0.3, noise=0)
    c.rect(10, 10, 15, 12, CLOTH[2]); c.hline(10, 15, 10, CLOTH[3])


@icon("herbal_remedy")
def _(c):
    c.blob(8, 11, 6, 3.5, WOOD, light=0.45); c.blob(8, 9.5, 5, 2, LEAF, light=0.6, noise=0)
    c.line(6, 9, 4, 3, LEAF[3]); c.line(9, 9, 11, 2, LEAF[4]); c.line(8, 9, 8, 4, LEAF[2])


def potion(c, liquid, cork=WOOD):
    c.rect(6, 1, 9, 3, cork[3]); c.rect(7, 4, 8, 5, BLUE[4])
    c.blob(7.5, 10, 5, 5, ramp("8ab0c8", "b8d4e4", "e0f0f8"), light=0.6, noise=0)
    c.blob(7.5, 11, 4, 3.4, liquid, light=0.55, noise=0)
    c.put(5, 8, WHITE[3])


@icon("medicine")
def _(c):
    c.box(3, 2, 12, 14, CLOTH, top=0.9, front=0.75, top_h=3)
    c.rect(6, 6, 9, 13, BERRY[2]); c.rect(4, 8, 11, 11, BERRY[2])


@icon("antidote")
def _(c):
    potion(c, ramp("1a5a3a", "2a8a52", "44b872", "7ee0a2"))


# =====================================================================  ARAYÜZ (9 dilimli çerçeveler)
@sprite("ui_panel", 24, 24)
def _panel(c):
    F = ramp("2a1a10", "4a3020", "6b4a2e", "8e6a42", "b08a5a")
    P = ramp("c8b088", "dcc8a2", "e9dab8", "f3e8cc")
    c.rect(0, 0, 23, 23, F[1])
    c.rect(1, 1, 22, 22, F[3]); c.hline(1, 22, 1, F[4]); c.vline(1, 1, 22, F[4])
    c.rect(3, 3, 20, 20, F[1])
    for y in range(4, 20):
        for x in range(4, 20):
            c.put(x, y, c._shade(P, x, y, 0.6 + (c.rng.random() - 0.5) * 0.25))
    for p in ((0, 0), (23, 0), (0, 23), (23, 23)):
        c.put(*p, (0, 0, 0, 0))
    for p in ((2, 2), (21, 2), (2, 21), (21, 21)):
        c.put(*p, GOLD[3])


@sprite("ui_panel_wood", 24, 24)
def _panel_w(c):
    F = ramp("1e120a", "3a2414", "5c3a20", "7e532f", "a06e40", "c08d58")
    c.rect(0, 0, 23, 23, F[0])
    c.rect(1, 1, 22, 22, F[3]); c.hline(1, 22, 1, F[5]); c.vline(1, 1, 22, F[4]); c.hline(1, 22, 22, F[1])
    for y in range(2, 22, 3):
        c.put(1, y, F[2])
    c.rect(3, 3, 20, 20, F[1])
    for y in range(4, 20):
        for x in range(4, 20):
            c.put(x, y, (34 + (x * 7 + y * 3) % 4, 24, 17, 246))
    for p in ((0, 0), (23, 0), (0, 23), (23, 23)):
        c.put(*p, (0, 0, 0, 0))
    for p in ((2, 2), (21, 2), (2, 21), (21, 21)):
        c.put(*p, GOLD[2])


@sprite("ui_panel_dark", 24, 24)
def _panel_d(c):
    F = ramp("101418", "1c2228", "2a333c", "3c4855", "56667a")
    c.rect(0, 0, 23, 23, F[0])
    c.rect(1, 1, 22, 22, F[3]); c.hline(1, 22, 1, F[4])
    c.rect(3, 3, 20, 20, (18, 24, 30, 235))
    for p in ((0, 0), (23, 0), (0, 23), (23, 23)):
        c.put(*p, (0, 0, 0, 0))


def button(c, F, pressed=False):
    c.rect(0, 0, 15, 15, F[0])
    c.rect(1, 1, 14, 14, F[2] if not pressed else F[1])
    if not pressed:
        c.hline(1, 14, 1, F[4]); c.vline(1, 1, 14, F[3]); c.hline(1, 14, 14, F[1])
    else:
        c.hline(1, 14, 14, F[3])
    for p in ((0, 0), (15, 0), (0, 15), (15, 15)):
        c.put(*p, (0, 0, 0, 0))


BTN_G = ramp("142614", "2a4a24", "3e6a32", "56893f", "7aab58")
BTN_R = ramp("2a1010", "5a2020", "7e2e2a", "a04038", "c4644e")
BTN_W = ramp("2a1a10", "5c3a20", "7e532f", "a06e40", "c79a68")
for _n, _r in (("ui_btn", BTN_G), ("ui_btn_red", BTN_R), ("ui_btn_wood", BTN_W)):
    _c = Canvas(16, 16, 1); button(_c, _r); put_sprite(_n, _c)
    _c = Canvas(16, 16, 1); button(_c, _r, True); put_sprite(_n + "_down", _c)


@sprite("ui_slot", 18, 18)
def _slot(c):
    S = ramp("1a1410", "2e241a", "4a3a2a", "6b5a44")
    c.rect(0, 0, 17, 17, S[0]); c.rect(1, 1, 16, 16, S[2]); c.rect(2, 2, 15, 15, (30, 24, 18, 220))
    c.hline(1, 16, 16, S[3]); c.vline(16, 1, 16, S[3])
    for p in ((0, 0), (17, 0), (0, 17), (17, 17)):
        c.put(*p, (0, 0, 0, 0))


@sprite("ui_slot_sel", 18, 18)
def _slot_sel(c):
    _slot(c)
    for i in range(18):
        for (x, y) in ((i, 0), (i, 17), (0, i), (17, i)):
            c.put(x, y, GOLD[3])
    for p in ((1, 1), (16, 1), (1, 16), (16, 16)):
        c.put(*p, GOLD[4])


@sprite("ui_round", 20, 20)
def _round(c):
    R = ramp("0c1410", "1a2a20", "2a4030", "3e5a44", "5a7a5e")
    c.blob(10, 10, 9.6, 9.6, R, light=0.45, noise=0)
    for y in range(20):
        for x in range(20):
            dx, dy = x + 0.5 - 10, y + 0.5 - 10
            d = math.hypot(dx, dy)
            if 8.6 < d <= 9.7:
                c.put(x, y, R[4] if dy < 0 else R[1])


# =====================================================================  HUD ikonları (10×10)
def hud_icon(name):
    def deco(fn):
        c = Canvas(10, 10, 3)
        fn(c)
        c.outline(0.45)
        SPRITES["hud_" + name] = c
        return fn
    return deco


@hud_icon("health")
def _(c):
    R = ramp("5a0c14", "9a1a28", "d8303c", "f06a6a", "ffb0b0")
    c.blob(3.2, 3.6, 2.6, 2.4, R, light=0.7, noise=0); c.blob(6.8, 3.6, 2.6, 2.4, R, light=0.6, noise=0)
    for y in range(4, 9):
        w = 9 - y
        c.hline(5 - w, 4 + w, y, R[2])


@hud_icon("hunger")
def _(c):
    c.blob(4, 5, 3.4, 3, ramp("6a3418", "945024", "bb7438", "d89a5c"), light=0.6, noise=0)
    c.line(6, 6, 9, 9, WHITE[2])


@hud_icon("thirst")
def _(c):
    for y in range(1, 9):
        w = 0 if y < 3 else (1 if y < 5 else 3 - (y - 6 if y > 6 else 0))
        c.hline(5 - w, 4 + w, y, BLUE[3 if y < 6 else 2])
    c.put(4, 5, BLUE[4])


@hud_icon("stamina")
def _(c):
    for x, y in ((6, 0), (5, 1), (5, 2), (4, 3), (3, 4), (4, 4), (5, 4), (6, 4), (5, 5), (4, 6), (4, 7), (3, 8)):
        c.put(x, y, GOLD[3])
    c.put(5, 1, GOLD[4])


@hud_icon("temp")
def _(c):
    c.rect(4, 1, 5, 6, CLOTH[2]); c.blob(4.5, 7.5, 2, 1.8, BERRY, light=0.6, noise=0); c.vline(4, 3, 6, BERRY[2])


# =====================================================================  YAZMA

# =====================================================================  v0.1.1 BİYOMLARI
MEADOW_G = ramp("36622a", "487c32", "5a943a", "6fa842", "88bc50", "a6cc66")
LEAVES_G = ramp("5a2c14", "7e3e18", "a4561e", "c47428", "dc9634", "ecbc5a")
MOSS_G = ramp("17301c", "1f4222", "2a5628", "37692e", "4a7e36", "64983e")
LEAF_OAK = ramp("16301e", "214526", "2e5c2c", "3f7432", "568c3a", "73a64a")
LEAF_BEECH = ramp("1f4424", "2e6230", "43823a", "5ea044", "80bc52", "a8d468")
LEAF_RED = ramp("3e0e0e", "6c1812", "9c2618", "c63c1e", "e2602a", "f49048")
LEAF_ORANGE = ramp("4a1e08", "7e3410", "b05418", "d87822", "f09c34", "fcc45a")
LEAF_YELLOW = ramp("5a420c", "8a6a14", "b8961e", "dcba32", "f0d650", "fcec8a")
BARK_GREY = ramp("2a2a2c", "45444a", "64626a", "85838a", "a9a6ac", "cfccd0")
BIRCH = ramp("3a3634", "8e8a84", "c8c4bc", "e8e4dc", "f8f6f0")
FERN_G = ramp("173a1c", "22562a", "317434", "48923e", "6cb04e")
FLOWER_RED = ramp("5a0a10", "a0141c", "d8262c", "f25a4a", "ff9a86")
FLOWER_YEL = ramp("6a4a06", "b08a10", "e8c21c", "f8e050", "fff2a0")
FLOWER_BLU = ramp("1a1e5a", "2c3a96", "4a62cc", "78a0ee", "b4d4ff")
BOAR = ramp("1e1410", "33241a", "4a3424", "644630", "7e5a3e", "9a7452")
SQUIRREL = ramp("3a1808", "6a2e10", "9c481a", "c46a2a", "e0924a", "f4be7e")
OWL = ramp("2a1c12", "4a3220", "6e4c30", "927048", "b89468", "dcc09a")


def more_tiles():
    for v in range(4):
        def meadow(c, v=v):
            ground(c, MEADOW_G, 0.6, 0.35, clumps=3, specks=[(MEADOW_G[5], 4), (MEADOW_G[1], 3)])
            cols = (FLOWER_YEL[3], hexc("f4f4f0"), FLOWER_RED[3], FLOWER_BLU[3])
            for k in range(2 + v % 2):
                c.put(c.rng.randint(1, 14), c.rng.randint(1, 14), cols[(k + v) % 4])
        TILES.setdefault("meadow", []).append(tile(meadow, 110 + v))

        def leaves(c, v=v):
            ground(c, LEAVES_G, 0.55, 0.45, clumps=4, clump_r=LEAF_RED,
                   specks=[(LEAF_YELLOW[3], 5), (LEAVES_G[0], 4), (LEAF_ORANGE[4], 3)])
            for _ in range(3):
                x, y = c.rng.randint(1, 13), c.rng.randint(1, 14)
                c.put(x, y, LEAF_RED[3]); c.put(x + 1, y, LEAF_RED[2])
        TILES.setdefault("leaves", []).append(tile(leaves, 120 + v))

        def moss(c, v=v):
            ground(c, MOSS_G, 0.5, 0.4, clumps=5, clump_r=MOSS_G,
                   specks=[(MOSS_G[5], 6), (hexc("6b4a2a"), 2), (MOSS_G[0], 4)])
        TILES.setdefault("moss", []).append(tile(moss, 130 + v))


def leafy_tree(c, leaves, bark=BARK, trunk_w=5, crown=(13, 16, 11.5, 9), tall=0, birch=False):
    W = c.w
    cx = W // 2
    c.shadow(cx, c.h - 4, crown[2] - 1, 3, 80)
    x0 = cx - trunk_w // 2
    c.box(x0, 22 + tall, x0 + trunk_w, c.h - 3, bark, top=0.6, front=0.5 if not birch else 0.8, top_h=0)
    if birch:
        for y in range(23 + tall, c.h - 3, 3):
            c.hline(x0 + (y % 2), x0 + 2 + (y % 2), y, hexc("2a2624"))
    c.put(x0 - 1, c.h - 3, bark[2]); c.put(x0 + trunk_w + 1, c.h - 3, bark[2])
    ccx, ccy, rx, ry = crown
    c.blob(ccx, ccy, rx, ry, leaves, light=0.3)
    c.blob(ccx - rx * 0.45, ccy - ry * 0.4, rx * 0.6, ry * 0.65, leaves, light=0.46)
    c.blob(ccx + rx * 0.45, ccy - ry * 0.4, rx * 0.55, ry * 0.65, leaves, light=0.4)
    c.blob(ccx - 1, ccy - ry * 0.95, rx * 0.6, ry * 0.55, leaves, light=0.6)
    c.speckle(ccx - rx, ccy - ry * 1.3, ccx + rx, ccy + ry * 0.3, [leaves[5], leaves[4]], 14)
    c.speckle(ccx - rx, ccy, ccx + rx, ccy + ry, [leaves[0], leaves[1]], 10)
    c.outline(0.55)


_c = Canvas(30, 42, 201); leafy_tree(_c, LEAF_OAK, BARK, 6, (15, 17, 13.5, 10.5)); put_sprite("oak", _c)
_c = Canvas(24, 42, 202); leafy_tree(_c, LEAF_BEECH, BARK_GREY, 4, (12, 14, 10, 11), tall=2); put_sprite("beech", _c)
_c = Canvas(26, 38, 203); leafy_tree(_c, LEAF_RED, BARK, 5, (13, 16, 11.5, 9)); put_sprite("maple_red", _c)
_c = Canvas(26, 38, 204); leafy_tree(_c, LEAF_ORANGE, BARK, 5, (13, 16, 11.5, 9)); put_sprite("maple_orange", _c)
_c = Canvas(22, 40, 205); leafy_tree(_c, LEAF_YELLOW, BIRCH, 3, (11, 15, 9, 9.5), tall=1, birch=True)
put_sprite("birch_yellow", _c)


@sprite("fern", 18, 15)
def _fern(c):
    c.shadow(9, 13, 7, 1.6)
    for k, (ex, ey) in enumerate(((1, 6), (4, 2), (9, 0), (14, 2), (17, 6), (6, 5), (12, 5))):
        n = 9
        for i in range(n + 1):
            t = i / n
            x = 9 + (ex - 9) * t
            y = 13 + (ey - 13) * t - math.sin(t * 3.1) * 1.5
            col = FERN_G[min(4, 1 + int(t * 4))]
            c.put(int(x), int(y), col)
            if 0.2 < t < 0.9 and i % 2 == 0:       # yaprakçıklar
                c.put(int(x) + 1, int(y) - 1, FERN_G[min(4, 2 + int(t * 3))])
                c.put(int(x) - 1, int(y) - 1, FERN_G[min(4, 1 + int(t * 3))])
    c.outline(0.6)


@sprite("moss_patch", 16, 9)
def _moss(c):
    c.blob(8, 5, 7, 3.4, MOSS_G, light=0.55)
    c.blob(5, 4, 3.5, 2.2, MOSS_G, light=0.75)
    c.speckle(2, 2, 14, 7, [MOSS_G[5], hexc("9cc860")], 8)
    c.outline(0.55)


def flower(r):
    def fn(c):
        for x, y, h in ((3, 10, 5), (8, 11, 7), (12, 10, 5)):
            c.vline(x, y - h, y, GRASS_BLADE[2])
            c.put(x + 1, y - 2, GRASS_BLADE[3])
            c.blob(x + 0.5, y - h - 0.5, 1.8, 1.6, r, light=0.7, noise=0)
            c.put(x, y - h - 1, FLOWER_YEL[4] if r is not FLOWER_YEL else hexc("8a5a14"))
        c.outline(0.6)
    return fn


for _n, _r in (("flower_red", FLOWER_RED), ("flower_yellow", FLOWER_YEL), ("flower_blue", FLOWER_BLU)):
    _c = Canvas(16, 12, len(_n)); flower(_r)(_c); put_sprite(_n, _c)


@sprite("fallen_log", 26, 13)
def _log(c):
    c.shadow(13, 11, 12, 2)
    c.box(2, 3, 22, 10, BARK, top=0.65, front=0.4, top_h=3)
    c.blob(22.5, 6.5, 3, 3.6, WOOD, light=0.75, noise=0)
    c.blob(22.5, 6.5, 1.5, 1.8, WOOD, light=0.45, noise=0)
    c.speckle(3, 3, 18, 5, [MOSS_G[4], MOSS_G[3]], 9)
    c.outline(0.5)


@sprite("leaf_pile", 18, 10)
def _lpile(c):
    c.shadow(9, 8, 8, 1.6)
    c.blob(9, 5.5, 8, 3.8, LEAF_ORANGE, light=0.5)
    c.blob(6, 4.5, 4, 2.5, LEAF_RED, light=0.6)
    c.speckle(2, 2, 16, 8, [LEAF_YELLOW[3], LEAF_RED[3], LEAF_ORANGE[4]], 16)
    c.outline(0.55)


def critter(kind, frame):
    if kind == "boar":
        c = Canvas(24, 15, 11)
        quad(c, BOAR, (11, 7.5, 7, 4), (18.5, 7.5, 3.4), (6, 8, 14, 16), 3, frame,
             tail=lambda c: c.line(4, 6, 2, 8, BOAR[2]),
             ears=lambda c: (c.put(17, 3, BOAR[1]), c.put(19, 3, BOAR[1])),
             extra=lambda c: (c.rect(21, 7, 23, 9, hexc("8a6250")), c.put(23, 8, hexc("15151c")),
                              c.put(21, 10, WHITE[3]), c.put(22, 10, WHITE[2]), c.put(20, 6, hexc("15151c")),
                              c.hline(7, 15, 4, BOAR[0])))
    elif kind == "squirrel":
        c = Canvas(14, 13, 12)
        quad(c, SQUIRREL, (7, 8.5, 3.2, 2.4), (10.5, 7, 2.2), (6, 8), 2, frame,
             tail=lambda c: (c.blob(3, 5, 2.6, 4.2, SQUIRREL, light=0.65), c.blob(3.5, 2.5, 2, 2, SQUIRREL, light=0.8)),
             ears=lambda c: (c.put(10, 4, SQUIRREL[2]), c.put(11, 4, SQUIRREL[3])),
             extra=lambda c: (c.put(11, 6, hexc("15151c")), c.put(12, 8, WHITE[2])))
    elif kind == "butterfly":
        c = Canvas(10, 8, 13 + frame)
        cols = (FLOWER_BLU, FLOWER_YEL, FLOWER_RED)
        r = cols[frame % 3]
        if frame == 0:
            c.blob(3, 3, 2.6, 2.6, r, light=0.7, noise=0); c.blob(7, 3, 2.6, 2.6, r, light=0.7, noise=0)
            c.blob(3.5, 6, 1.6, 1.5, r, light=0.5, noise=0); c.blob(6.5, 6, 1.6, 1.5, r, light=0.5, noise=0)
        else:
            c.blob(4, 3.5, 1.6, 3, r, light=0.6, noise=0); c.blob(6, 3.5, 1.6, 3, r, light=0.6, noise=0)
        c.vline(5, 2, 6, hexc("1a1410"))
        c.outline(0.5)
    elif kind == "bee":
        c = Canvas(8, 6, 15)
        c.blob(4, 3.5, 3, 2, FLOWER_YEL, light=0.65, noise=0)
        c.vline(3, 2, 5, hexc("1a1410")); c.vline(5, 2, 5, hexc("1a1410"))
        wing = WHITE[3] if frame == 0 else WHITE[2]
        c.put(3, 0 + frame, wing); c.put(4, 0 + frame, wing); c.put(5, 1, wing)
        c.put(7, 3, hexc("1a1410"))
        c.outline(0.6)
    elif kind == "owl":
        c = Canvas(14, 12, 16)
        c.blob(7, 6.5, 3.4, 4, OWL, light=0.6)
        if frame == 0:
            c.blob(2.5, 5, 2.5, 3.5, OWL, light=0.4); c.blob(11.5, 5, 2.5, 3.5, OWL, light=0.4)
        else:
            c.blob(3, 8, 2.5, 2, OWL, light=0.4); c.blob(11, 8, 2.5, 2, OWL, light=0.4)
        c.put(6, 5, GOLD[3]); c.put(8, 5, GOLD[3]); c.put(7, 6, hexc("3a2a10"))
        c.put(5, 2, OWL[1]); c.put(9, 2, OWL[1])
        c.outline(0.5)
    return c


for _k in ("boar", "squirrel", "butterfly", "bee", "owl"):
    for _f in (0, 1):
        put_sprite("%s_%d" % (_k, _f), critter(_k, _f))


@icon("flower")
def _(c):
    flower(FLOWER_RED)(c)


@icon("moss")
def _(c):
    c.blob(8, 9, 6.5, 4.5, MOSS_G, light=0.55); c.blob(6, 7, 3.5, 2.5, MOSS_G, light=0.8)
    c.speckle(3, 5, 13, 12, [MOSS_G[5], hexc("9cc860")], 7)


@icon("acorn")
def _(c):
    for ox, oy in ((5, 9), (11, 7)):
        c.blob(ox, oy + 1.5, 2.6, 3.2, ramp("5a3a14", "8a5a20", "b47e34", "d8a650", "f0c878"), light=0.6, noise=0)
        c.rect(ox - 3, oy - 2, ox + 3, oy - 1, BARK[2]); c.hline(ox - 2, ox + 2, oy - 3, BARK[3])
        c.put(ox, oy - 4, BARK[1])



# =====================================================================  v0.1.2 BİYOMLARI
SNOW_G = ramp("8c9cb4", "a8b8cc", "c4d2e2", "dce6f0", "eef4fa", "ffffff")
ICE_G = ramp("4a7ea8", "6a9cc4", "8cbad8", "aed2e8", "cce4f2", "eaf6fc")
DUNE_G = ramp("a8804a", "c49a5c", "d8b270", "e6c482", "f0d496", "f8e4b4")
DRY_G = ramp("5e3e26", "7a5434", "946c44", "ac8456", "c49e6e", "dab88a")
PEAK_G = ramp("4a4e5e", "666c7e", "8a90a2", "b0b6c6", "d4dae6", "f2f6fa")
CACTUS = ramp("173a1e", "22542a", "2f6e34", "438a40", "64a850", "8cc46a")
PINE = ramp("0e2a22", "163c2e", "1e5038", "2a6644", "3a7c50", "54965e")
SAND_FUR = ramp("5a4024", "84603a", "ac8452", "cca66e", "e4c690", "f6e2b8")
SNOW_FUR = ramp("8a92a4", "a8b0c0", "c8cfdc", "e2e8f0", "f4f8fc", "ffffff")
SNAKE = ramp("1e2a10", "34461a", "4c6424", "688230", "88a044", "acc066")
SCORP = ramp("2a1408", "4a2410", "6e3a18", "92521e", "b4702c", "d4964a")
GOAT = ramp("6a645a", "8e887c", "b0aa9c", "ccc6b8", "e4dfd2", "f6f2e8")
BEAR = ramp("1a100a", "2e1c12", "44281a", "5c3824", "764a30", "925f40")
EAGLE = ramp("1e140c", "3a2616", "583a20", "7a522e", "9c6e40", "c49464")


def snow_tiles():
    for v in range(4):
        def snow(c, v=v):
            ground(c, SNOW_G, 0.72, 0.2, specks=[(SNOW_G[2], 6), (SNOW_G[5], 5)])
            if v == 2:
                c.hline(3, 8, 10, SNOW_G[2]); c.hline(9, 13, 4, SNOW_G[2])
        TILES.setdefault("snow", []).append(tile(snow, 140 + v))

        def ice(c, v=v):
            ground(c, ICE_G, 0.62, 0.14)
            x = c.rng.randint(2, 10)
            c.line(x, 2, x + 4, 9, ICE_G[5]); c.line(x + 4, 9, x + 2, 14, ICE_G[4])
            c.put(c.rng.randint(1, 14), c.rng.randint(1, 14), ICE_G[5])
        TILES.setdefault("ice", []).append(tile(ice, 150 + v))

        def dune(c, v=v):
            ground(c, DUNE_G, 0.55, 0.2, specks=[(DUNE_G[1], 4), (DUNE_G[5], 4)])
            for k in range(2):
                y = 3 + k * 7 + v % 3
                for x in range(16):
                    yy = y + int(math.sin((x + v * 3) * 0.6) * 1.2)
                    c.put(x, yy, DUNE_G[1]); c.put(x, yy - 1, DUNE_G[4])
        TILES.setdefault("dune", []).append(tile(dune, 160 + v))

        def dry(c, v=v):
            ground(c, DRY_G, 0.55, 0.25, specks=[(DRY_G[5], 4)])
            for _ in range(3):
                x, y = c.rng.randint(1, 13), c.rng.randint(1, 13)
                c.line(x, y, x + c.rng.randint(-2, 3), y + 3, DRY_G[0])
        TILES.setdefault("dry", []).append(tile(dry, 170 + v))

        def peak(c, v=v):
            ground(c, PEAK_G, 0.7, 0.25, specks=[(PEAK_G[5], 6), (PEAK_G[1], 3)])
        TILES.setdefault("peak", []).append(tile(peak, 180 + v))

        def peak_face(c, v=v):
            for y in range(16):
                for x in range(16):
                    t = y / 15.0
                    base = 0.62 - 0.4 * t + (0.08 if (x + v) % 5 == 0 else 0)
                    c.put(x, y, c._shade(PEAK_G, x, y, base + (c.rng.random() - 0.5) * 0.12))
            c.hline(0, 15, 0, SNOW_G[5]); c.hline(0, 15, 1, SNOW_G[4])
            for x in range(0, 16, 4):
                c.vline(x + (v % 2), 3, 14, PEAK_G[0])
        TILES.setdefault("peak_face", []).append(tile(peak_face, 190 + v))


def conifer(c, r, snow=True, layers=4):
    W = c.w
    cx = W / 2
    c.shadow(cx, c.h - 3, W / 2 - 2, 2.5, 80)
    c.box(cx - 2, c.h - 9, cx + 1, c.h - 3, BARK, top=0.6, front=0.45, top_h=0)
    top = 2
    bottom = c.h - 8
    for k in range(layers):
        y0 = top + (bottom - top) * k / layers
        y1 = top + (bottom - top) * (k + 1.4) / layers
        for y in range(int(y0), int(min(bottom, y1)) + 1):
            half = (y - y0 + 2) * (0.55 + 0.12 * k)
            for x in range(int(cx - half), int(cx + half) + 1):
                v = 0.35 + 0.35 * (1 - (x - (cx - half)) / max(1, 2 * half)) - 0.15 * (y - y0) / max(1, y1 - y0)
                c.put(x, y, c._shade(r, x, y, v + (c.rng.random() - 0.5) * 0.1))
            if snow and y < y0 + 2:
                for x in range(int(cx - half), int(cx + half) + 1):
                    if c.rng.random() < 0.8:
                        c.put(x, y, SNOW_G[4] if c.rng.random() < 0.6 else SNOW_G[5])
    c.outline(0.55)


_c = Canvas(22, 40, 301); conifer(_c, PINE, True, 4); put_sprite("pine_snow", _c)
_c = Canvas(26, 42, 302); conifer(_c, ramp("0c2620", "123428", "1a4430", "245a3c", "306e48", "448456"), True, 5)
put_sprite("fir_snow", _c)


@sprite("cactus", 16, 26)
def _cactus(c):
    c.shadow(8, 24, 6, 1.6)
    c.box(6, 4, 10, 24, CACTUS, top=0.7, front=0.5, top_h=2)
    c.box(1, 10, 4, 15, CACTUS, top=0.7, front=0.45, top_h=1); c.rect(3, 14, 6, 16, CACTUS[2])
    c.box(12, 7, 15, 12, CACTUS, top=0.7, front=0.45, top_h=1); c.rect(10, 11, 13, 13, CACTUS[2])
    for y in range(6, 23, 3):
        c.put(7, y, CACTUS[5]); c.put(9, y + 1, CACTUS[1])
    c.put(8, 3, FLOWER_RED[3])
    c.outline(0.5)


@sprite("dead_bush", 16, 11)
def _dbush(c):
    c.shadow(8, 9, 6, 1.4)
    for ex, ey in ((2, 3), (5, 1), (9, 0), (13, 2), (15, 5), (7, 4)):
        c.line(8, 9, ex, ey, DRY_G[1 + (ex % 3)])
    c.outline(0.6)


@sprite("dead_tree", 22, 34)
def _dtree(c):
    c.shadow(11, 31, 7, 2)
    c.box(9, 8, 13, 31, ramp("2a1e16", "463224", "62483a", "7e6450", "9a806a", "b49e88"), top=0.6, front=0.5, top_h=0)
    for (x0, y0, x1, y1) in ((10, 14, 3, 6), (12, 11, 19, 3), (11, 20, 18, 15), (10, 9, 8, 1), (4, 8, 2, 4)):
        c.line(x0, y0, x1, y1, ramp("2a1e16", "463224", "62483a", "7e6450")[2])
    c.outline(0.6)


@sprite("palm", 32, 42)
def _palm(c):
    c.shadow(15, 39, 8, 2.2)
    for y in range(12, 39):
        x = 15 + int(math.sin(y * 0.12) * 2)
        c.rect(x - 1, y, x + 1, y, BARK[2 + (y % 3 == 0)])
        if y % 3 == 0:
            c.put(x - 1, y, BARK[1])
    for ang in (-3.0, -2.5, -1.95, -1.15, -0.6, -0.1):
        for k in range(1, 15):
            x = 16 + math.cos(ang) * k
            y = 11 + math.sin(ang) * k * 0.5 + (k * k) * 0.06
            w = 1.6 * math.sin(min(1.0, k / 13) * 3.0) + 0.5
            c.blob(x, y, w, w * 0.7, LEAF, light=0.3 + k / 15 * 0.45, noise=0.03)
    c.blob(15, 13, 2, 1.6, BARK, light=0.4); c.blob(17, 13.5, 1.6, 1.4, BARK, light=0.5)
    c.outline(0.55)


@sprite("desert_rock", 18, 13)
def _drock(c):
    c.shadow(9, 11, 8, 2)
    R = ramp("6a4a2c", "8a6440", "a88054", "c49c6c", "dcb888", "eed4a8")
    c.blob(9, 7, 7.5, 4.6, R, light=0.55, flat_bottom=10)
    c.hline(3, 14, 6, R[2]); c.hline(4, 12, 8, R[1])
    c.outline(0.5)


@sprite("snow_rock", 16, 13)
def _srock(c):
    c.shadow(8, 11, 7, 2)
    c.blob(8, 7, 6.5, 4.5, STONE, light=0.5, flat_bottom=10)
    c.blob(7, 4.5, 5, 2.2, SNOW_G, light=0.85, noise=0.04)
    c.outline(0.5)


def wbush(state):
    def fn(c):
        c.shadow(9, 13, 8, 2.5)
        r = PINE
        c.blob(9, 8.5, 8, 5.5, r, light=0.45)
        c.blob(6, 6.5, 4.5, 3.5, r, light=0.62)
        c.blob(8, 4.5, 6, 2, SNOW_G, light=0.85, noise=0.04)
        if state == "berries":
            for x, y in ((4, 9), (8, 7), (12, 10), (14, 7), (10, 11)):
                c.put(x, y, BLUE[3]); c.put(x + 1, y, BLUE[2]); c.put(x, y - 1, BLUE[4])
        if state == "bare":
            c.line(9, 12, 6, 5, BARK[2]); c.line(9, 12, 13, 6, BARK[2])
        c.outline(0.55)
    return fn


for _st in ("berries", "picked", "bare"):
    _c = Canvas(18, 15, 90 + len(_st)); wbush(_st)(_c); put_sprite("winter_bush_" + _st, _c)


@sprite("cave_entrance", 30, 22)
def _cave(c):
    c.blob(15, 13, 14, 9, STONE, light=0.5, flat_bottom=20)
    c.blob(15, 16, 8, 6, ramp("05050a", "0c0c14", "16161e"), light=0.2, noise=0.02, flat_bottom=21)
    c.blob(14, 5, 10, 3, SNOW_G, light=0.85, noise=0.04)
    c.speckle(3, 8, 27, 18, [STONE[4], STONE[1]], 10)
    c.outline(0.5)


def critter2(kind, frame):
    if kind == "desert_fox":
        c = Canvas(20, 14, 21)
        quad(c, SAND_FUR, (9, 8, 5, 3), (15, 6.5, 2.8), (6, 8, 11, 13), 3, frame,
             tail=lambda c: c.blob(3, 7, 3.4, 2, SAND_FUR, light=0.65),
             ears=lambda c: (c.rect(13, 1, 14, 4, SAND_FUR[2]), c.rect(16, 1, 17, 4, SAND_FUR[3])),
             extra=lambda c: (c.put(16, 6, hexc("15151c")), c.put(19, 7, hexc("15151c"))))
    elif kind == "arctic_fox":
        c = Canvas(20, 13, 22)
        quad(c, SNOW_FUR, (9, 7, 5, 3), (15, 5.5, 2.8), (6, 8, 11, 13), 3, frame,
             tail=lambda c: c.blob(3, 6, 3.6, 2.4, SNOW_FUR, light=0.75),
             ears=lambda c: (c.put(14, 2, SNOW_FUR[2]), c.put(16, 2, SNOW_FUR[2])),
             extra=lambda c: (c.put(16, 5, hexc("15151c")), c.put(19, 6, hexc("15151c"))))
    elif kind in ("desert_hare", "snow_hare"):
        r = SAND_FUR if kind == "desert_hare" else SNOW_FUR
        c = Canvas(14, 13, 23)
        quad(c, r, (6, 7.5, 4.2, 3), (10, 6, 2.6), (4, 8), 2, frame,
             tail=lambda c: c.blob(2, 6.5, 1.5, 1.5, WHITE, light=0.9, noise=0),
             ears=lambda c: (c.rect(9, 0, 9, 4, r[3]), c.rect(11, 0, 11, 4, r[2])),
             extra=lambda c: c.put(11, 5, hexc("15151c")))
    elif kind == "lizard":
        c = Canvas(16, 8, 24)
        c.shadow(8, 6, 6, 1)
        c.blob(8, 4, 4, 1.8, SNAKE, light=0.65); c.blob(13, 3.6, 2, 1.5, SNAKE, light=0.7)
        c.line(4, 4, 0, 5 + frame, SNAKE[2])
        for lx in (6, 10):
            c.put(lx - frame, 6, SNAKE[1]); c.put(lx + frame, 2, SNAKE[1])
        c.put(14, 3, hexc("15151c"))
        c.outline(0.55)
    elif kind == "snake":
        c = Canvas(18, 8, 25)
        c.shadow(9, 6, 8, 1)
        for x in range(1, 15):
            y = 4 + math.sin(x * 0.8 + frame * 1.6) * 1.6
            c.blob(x, y, 1.3, 1.3, SNAKE, light=0.6, noise=0)
            if x % 3 == 0:
                c.put(x, int(y) - 1, SNAKE[4])
        c.blob(15.5, 3.5, 1.8, 1.5, SNAKE, light=0.7, noise=0)
        c.put(16, 3, hexc("e8d060")); c.put(17, 4, BERRY[2])
        c.outline(0.55)
    elif kind == "scorpion":
        c = Canvas(14, 11, 26)
        c.shadow(7, 9, 5, 1)
        c.blob(6, 7, 3.4, 2, SCORP, light=0.6)
        for x in (4, 6, 8):
            c.put(x - frame, 9, SCORP[1]); c.put(x + frame, 9, SCORP[1])
        c.line(3, 6, 1, 3, SCORP[3]); c.line(1, 3, 3, 1, SCORP[3]); c.put(4, 1, SCORP[5])
        c.blob(10.5, 6, 1.8, 1.4, SCORP, light=0.6); c.put(12, 5, SCORP[2]); c.put(12, 7, SCORP[2])
        c.outline(0.55)
    elif kind == "mountain_goat":
        c = Canvas(22, 20, 27)
        quad(c, GOAT, (10, 10.5, 6.5, 4), (17, 7, 2.8), (6, 8, 13, 15), 6, frame,
             tail=lambda c: c.put(4, 9, GOAT[3]),
             ears=lambda c: (c.line(16, 4, 14, 0, STONE[2]), c.line(18, 4, 17, 0, STONE[3])),
             extra=lambda c: (c.put(18, 7, hexc("15151c")), c.rect(17, 9, 18, 11, GOAT[4])))
    elif kind == "bear":
        c = Canvas(28, 20, 28)
        quad(c, BEAR, (13, 10, 9, 5.5), (22, 8.5, 4), (7, 10, 17, 20), 5, frame,
             ears=lambda c: (c.put(20, 4, BEAR[2]), c.put(24, 4, BEAR[2])),
             extra=lambda c: (c.rect(25, 9, 27, 10, BEAR[4]), c.put(27, 9, hexc("15151c")), c.put(23, 7, hexc("15151c"))))
    elif kind == "eagle":
        c = Canvas(22, 10, 29)
        c.blob(11, 5, 3, 2, EAGLE, light=0.55)
        if frame == 0:
            c.line(1, 2, 9, 5, EAGLE[2]); c.line(2, 3, 9, 6, EAGLE[1])
            c.line(21, 2, 13, 5, EAGLE[2]); c.line(20, 3, 13, 6, EAGLE[1])
        else:
            c.line(1, 7, 9, 5, EAGLE[2]); c.line(21, 7, 13, 5, EAGLE[2])
        c.blob(14, 4, 1.6, 1.4, WHITE, light=0.9, noise=0); c.put(16, 4, GOLD[3])
        c.outline(0.5)
    return c


for _k in ("desert_fox", "arctic_fox", "desert_hare", "snow_hare", "lizard", "snake", "scorpion",
           "mountain_goat", "bear", "eagle"):
    for _f in (0, 1):
        put_sprite("%s_%d" % (_k, _f), critter2(_k, _f))


@icon("sand")
def _(c):
    c.blob(8, 10, 6.5, 4, DUNE_G, light=0.6); c.speckle(3, 7, 13, 13, [DUNE_G[1], DUNE_G[5]], 10)


@icon("cactus_flesh")
def _(c):
    c.blob(8, 8, 5, 5.5, CACTUS, light=0.55); c.blob(8, 8, 3, 3.5, ramp("6aa860", "9cd08a", "c8eab0"), light=0.6, noise=0)


@icon("winter_berry")
def _(c):
    for x, y in ((5, 9), (9, 7), (11, 11), (7, 12)):
        c.blob(x, y, 2.4, 2.4, BLUE, light=0.65, noise=0)
    c.line(8, 2, 9, 6, PINE[3]); c.put(10, 2, PINE[4])


@icon("coconut")
def _(c):
    c.blob(8, 9, 5.5, 5, BARK, light=0.5)
    c.put(6, 7, BARK[0]); c.put(8, 6, BARK[0]); c.put(7, 9, BARK[0])



# =====================================================================  v0.1.3 BİYOMLARI
MUD_G = ramp("2e2216", "40301e", "544028", "665034", "7a6242", "927a56")
MARSH_G = ramp("1c2e26", "26403a", "30524a", "3c6458", "4e7866", "6a9282")
JUNGLE_G = ramp("10301a", "174222", "1e562a", "286a32", "36803c", "4c984a")
CLIFF_G = ramp("3a3028", "524438", "6a5a4a", "84725e", "9e8c76", "b8a890")
PALM_L = ramp("1a4a1e", "246628", "308434", "44a040", "62ba50", "8ad068")
CROC = ramp("18220e", "263618", "364a22", "48602e", "5e783c", "7a9250")
FROG = ramp("163a12", "22561a", "307224", "44922e", "64b03e", "90cc5a")
MONKEY = ramp("2a180c", "442818", "603a24", "7e5032", "9c6a44", "bc8c62")
JAGUAR = ramp("5a3a0c", "8a5a14", "b47c20", "d49c34", "ecbc54", "f8da84")
COPPER = ramp("4a1e0c", "7a3414", "a8521e", "cc7430", "e89a4c", "f6c07a")


def swamp_tiles():
    for v in range(4):
        def mud(c, v=v):
            ground(c, MUD_G, 0.5, 0.35, clumps=3, clump_r=MUD_G, specks=[(MUD_G[5], 4), (MUD_G[0], 5)])
            for _ in range(2):
                x, y = c.rng.randint(2, 12), c.rng.randint(2, 13)
                c.hline(x, x + 2, y, MARSH_G[2]); c.put(x + 1, y - 1, MARSH_G[4])
        TILES.setdefault("mud", []).append(tile(mud, 200 + v))

        def marsh(c, v=v):
            ground(c, MARSH_G, 0.5, 0.18)
            for _ in range(3):
                x, y = c.rng.randint(1, 12), c.rng.randint(1, 14)
                c.hline(x, x + 2, y, MARSH_G[5])
            for _ in range(2):
                x, y = c.rng.randint(0, 15), c.rng.randint(0, 15)
                c.put(x, y, FERN_G[3]); c.put(x, y - 1 if y else y, FERN_G[4])
        TILES.setdefault("marsh", []).append(tile(marsh, 210 + v))

        def jungle(c, v=v):
            ground(c, JUNGLE_G, 0.5, 0.4, clumps=5, clump_r=FERN_G, specks=[(JUNGLE_G[5], 5), (hexc("5a3a1a"), 3)])
        TILES.setdefault("jungle", []).append(tile(jungle, 220 + v))

        def cliff(c, v=v):
            ground(c, CLIFF_G, 0.62, 0.3, specks=[(CLIFF_G[5], 5), (CLIFF_G[0], 4)])
            x = c.rng.randint(3, 12)
            c.line(x, 2, x + 2, 13, CLIFF_G[0])
        TILES.setdefault("cliff", []).append(tile(cliff, 230 + v))

        def cliff_face(c, v=v):
            for y in range(16):
                for x in range(16):
                    t = y / 15.0
                    base = 0.55 - 0.4 * t + (0.1 if (x + v * 2) % 6 == 0 else 0)
                    c.put(x, y, c._shade(CLIFF_G, x, y, base + (c.rng.random() - 0.5) * 0.14))
            c.hline(0, 15, 0, CLIFF_G[5]); c.hline(0, 15, 1, CLIFF_G[4])
            for x in range(1, 16, 5):
                c.vline(x + (v % 3), 2, 15, CLIFF_G[0])
        TILES.setdefault("cliff_face", []).append(tile(cliff_face, 240 + v))


@sprite("reeds", 14, 18)
def _reeds(c):
    for i, (x, h) in enumerate(((2, 12), (4, 15), (6, 11), (8, 16), (10, 13), (12, 10))):
        for y in range(h):
            c.put(x, 17 - y, ramp("4a5a1c", "6a7a2a", "8a9a3a", "aab84c")[min(3, y * 4 // h)])
        if i % 2 == 0:
            c.rect(x, 17 - h, x, 17 - h + 2, BARK[2])
    c.outline(0.6)


@sprite("lily", 16, 9)
def _lily(c):
    c.blob(7, 5, 6, 3.4, FROG, light=0.55, noise=0.04)
    c.line(7, 5, 12, 3, MARSH_G[2])
    c.blob(9, 3, 2.2, 1.8, ramp("a04a7a", "d070a0", "f0a0c8", "ffd8ec"), light=0.7, noise=0)
    c.outline(0.55)


@sprite("swamp_tree", 28, 40)
def _swtree(c):
    leafy_tree(c, ramp("1a2e1a", "253f22", "33522a", "456634", "5a7a40", "748f50"), ramp("1e1810", "302618", "443624", "5a4a32", "726044", "8e7c5c"),
               5, (14, 15, 12.5, 9))
    for x in (6, 10, 18, 22):
        c.vline(x, 20, 28 + (x % 3), ramp("3a5a2a", "5a7a3a", "7a9a4a")[x % 3])


@sprite("clay_deposit", 16, 10)
def _clay(c):
    R = ramp("6a3a2a", "8e5038", "b06848", "c8805a", "dca078")
    c.blob(8, 6, 7, 3.6, R, light=0.55, flat_bottom=9)
    c.speckle(2, 3, 14, 8, [R[4], R[1]], 8)
    c.outline(0.5)


@sprite("mineral_rock", 18, 15)
def _mrock(c):
    c.shadow(9, 13, 8, 2)
    c.blob(9, 8, 7.5, 5.5, STONE, light=0.5, flat_bottom=12)
    for x, y in ((5, 6), (10, 5), (12, 9), (7, 10)):
        c.put(x, y, COPPER[4]); c.put(x + 1, y, COPPER[3]); c.put(x, y + 1, COPPER[2])
    c.outline(0.5)


_c = Canvas(30, 44, 401); leafy_tree(_c, JUNGLE_G, BARK, 6, (15, 17, 13.5, 11)); put_sprite("jungle_tree", _c)


@sprite("banana_tree", 26, 34)
def _banana(c):
    c.shadow(13, 32, 7, 2)
    c.box(11, 13, 14, 32, ramp("2a3a14", "3e5420", "56702c", "6e8a3a", "8aa44c"), top=0.5, front=0.55, top_h=0)
    for ang, ln in ((-2.9, 11), (-2.3, 12), (-1.6, 10), (-0.8, 12), (-0.25, 11)):
        for k in range(2, ln):
            x = 13 + math.cos(ang) * k
            y = 13 + math.sin(ang) * k * 0.8 + k * k * 0.05
            w = 1.8 * math.sin(k / ln * 3.1) + 0.6
            c.blob(x, y, w, w * 0.8, PALM_L, light=0.35 + k / ln * 0.4, noise=0.02)
    for x, y in ((11, 15), (13, 16), (12, 17), (14, 15)):
        c.rect(x, y, x + 1, y + 1, FLOWER_YEL[3]); c.put(x, y + 2, FLOWER_YEL[1])
    c.outline(0.55)


def fbush(state):
    def fn(c):
        c.shadow(9, 13, 8, 2.5)
        c.blob(9, 8.5, 8, 5.5, JUNGLE_G, light=0.5)
        c.blob(6, 6.5, 4.5, 3.5, JUNGLE_G, light=0.65)
        if state == "berries":
            for x, y in ((4, 8), (9, 5), (13, 9), (8, 10)):
                c.blob(x, y, 1.5, 1.5, LEAF_ORANGE, light=0.75, noise=0)
        if state == "bare":
            c.line(9, 12, 6, 5, BARK[2]); c.line(9, 12, 13, 6, BARK[2])
        c.outline(0.55)
    return fn


for _st in ("berries", "picked", "bare"):
    _c = Canvas(18, 15, 60 + len(_st)); fbush(_st)(_c); put_sprite("fruit_bush_" + _st, _c)


@sprite("poison_plant", 14, 14)
def _poison(c):
    c.shadow(7, 12, 5, 1.4)
    for ex, ey in ((1, 4), (4, 1), (9, 1), (13, 4), (7, 0)):
        c.line(7, 12, ex, ey, ramp("2a1a3a", "4a2a6a", "6a3a8a", "8a5aaa")[(ex % 3) + 1])
    c.put(4, 1, FLOWER_YEL[3]); c.put(9, 1, FLOWER_YEL[3]); c.put(7, 0, BERRY[3])
    c.outline(0.6)


@sprite("coconut", 10, 8)
def _coconut_obj(c):
    c.shadow(5, 6, 4, 1)
    c.blob(4, 4, 3, 2.6, BARK, light=0.5); c.blob(7, 5, 2.4, 2, BARK, light=0.6)
    c.outline(0.5)


def critter3(kind, frame):
    if kind == "frog":
        c = Canvas(10, 8, 31)
        c.shadow(5, 7, 4, 1)
        c.blob(5, 4.5 - frame, 3.6, 2.6, FROG, light=0.6)
        c.put(3, 2 - frame, hexc("15151c")); c.put(7, 2 - frame, hexc("15151c"))
        c.put(1, 6, FROG[2]); c.put(9, 6, FROG[2])
        c.outline(0.55)
    elif kind == "crocodile":
        c = Canvas(34, 11, 32)
        c.shadow(17, 9, 16, 1.6)
        c.blob(15, 6, 9, 3, CROC, light=0.55)
        c.blob(27, 6, 5, 2, CROC, light=0.6)
        c.line(6, 6, 0, 7 + frame, CROC[2]); c.line(6, 7, 1, 8 + frame, CROC[1])
        for x in range(9, 22, 3):
            c.put(x, 3, CROC[4])
        for lx in (10, 19):
            c.put(lx - frame, 9, CROC[1]); c.put(lx + frame, 9, CROC[1])
        c.put(28, 5, GOLD[3]); c.hline(28, 32, 7, WHITE[2])
        c.outline(0.5)
    elif kind == "mosquito":
        c = Canvas(6, 5, 33)
        c.put(2, 3, hexc("2a2420")); c.put(3, 3, hexc("2a2420")); c.put(4, 2, hexc("2a2420"))
        c.put(2, 1 + frame, WHITE[2]); c.put(3, 1 + frame, WHITE[2]); c.put(5, 2, hexc("6a1a1a"))
    elif kind == "heron":
        c = Canvas(20, 12, 34)
        c.blob(10, 6, 3.4, 2.2, WHITE, light=0.6)
        if frame == 0:
            c.line(1, 3, 8, 5, WHITE[2]); c.line(19, 3, 12, 5, WHITE[2])
        else:
            c.line(1, 8, 8, 6, WHITE[2]); c.line(19, 8, 12, 6, WHITE[2])
        c.line(12, 5, 15, 3, WHITE[2]); c.line(15, 3, 18, 3, GOLD[3])
        c.outline(0.5)
    elif kind == "swamp_fish":
        c = Canvas(10, 5, 35)
        c.blob(5, 2.5, 3.6, 1.6, ramp("2a3a3a", "4a6a5a", "6a9078", "90b498"), light=0.6, noise=0)
        c.put(0, 1 + frame, MARSH_G[4]); c.put(0, 3 - frame, MARSH_G[4]); c.put(7, 2, hexc("15151c"))
    elif kind == "monkey":
        c = Canvas(16, 15, 36)
        quad(c, MONKEY, (7, 8, 3.6, 3.4), (11, 5, 2.6), (5, 9), 4, frame,
             tail=lambda c: (c.line(4, 7, 1, 3, MONKEY[2]), c.put(2, 2, MONKEY[2])),
             ears=lambda c: (c.put(9, 4, MONKEY[4]), c.put(13, 4, MONKEY[4])),
             extra=lambda c: (c.blob(12, 5.5, 1.5, 1.4, SKIN, light=0.7, noise=0), c.put(12, 5, hexc("15151c"))))
    elif kind in ("parrot", "toucan"):
        c = Canvas(14, 9, 37)
        body = BERRY if kind == "parrot" else ramp("0a0a10", "16161e", "24242e", "34343e")
        c.blob(7, 5, 3, 2, body, light=0.6)
        wing = BLUE if kind == "parrot" else body
        if frame == 0:
            c.line(1, 2, 6, 4, wing[3]); c.line(13, 2, 8, 4, wing[3])
        else:
            c.line(1, 7, 6, 5, wing[3]); c.line(13, 7, 8, 5, wing[3])
        if kind == "toucan":
            c.rect(10, 4, 13, 5, LEAF_ORANGE[4]); c.put(8, 4, WHITE[3])
        else:
            c.put(10, 4, FLOWER_YEL[3]); c.put(11, 5, hexc("2a2a2a"))
        c.outline(0.5)
    elif kind == "jaguar":
        c = Canvas(26, 15, 38)
        quad(c, JAGUAR, (12, 7.5, 7.5, 3.6), (20, 6, 3.2), (7, 9, 15, 17), 4, frame,
             tail=lambda c: c.line(5, 6, 1, 10, JAGUAR[2]),
             ears=lambda c: (c.put(19, 2, JAGUAR[2]), c.put(21, 2, JAGUAR[2])),
             extra=lambda c: ([c.put(x, y, hexc("2a1a0a")) for x, y in ((8, 6), (11, 5), (14, 7), (10, 8), (16, 6), (13, 9))],
                              c.put(22, 5, hexc("15151c"))))
    return c


for _k in ("frog", "crocodile", "mosquito", "heron", "swamp_fish", "monkey", "parrot", "toucan", "jaguar"):
    for _f in (0, 1):
        put_sprite("%s_%d" % (_k, _f), critter3(_k, _f))


@icon("clay")
def _(c):
    _clay(c)


@icon("copper_ore")
def _(c):
    c.blob(8, 9, 6, 5, STONE, light=0.5)
    for x, y in ((5, 8), (9, 6), (10, 10), (7, 11)):
        c.put(x, y, COPPER[4]); c.put(x + 1, y, COPPER[3]); c.put(x, y + 1, COPPER[2])


@icon("banana")
def _(c):
    Y = ramp("6a5008", "a8820e", "dcb622", "f4d84a", "fff09a")
    for k in range(2):
        for t in range(13):
            a_ = math.pi * (0.12 + 0.76 * t / 12)
            x = 8 + math.cos(a_) * (6 - k * 2)
            y = 4 + math.sin(a_) * (7 - k * 2) + k
            c.blob(x, y, 1.4, 1.4, Y, light=0.5 + k * 0.15, noise=0)
    c.put(14, 5, BARK[1]); c.put(1, 5, BARK[1])


@icon("tropical_fruit")
def _(c):
    c.blob(8, 9, 5, 5, LEAF_ORANGE, light=0.6); c.blob(6, 7, 2, 2, BERRY, light=0.8, noise=0)
    c.line(8, 4, 10, 1, JUNGLE_G[4])


@icon("poison_herb")
def _(c):
    _poison(c)



# =====================================================================  v0.1.4 ÖZEL BİYOMLAR
ASH_G = ramp("2e2a2a", "403a3a", "524c4c", "666060", "7c7676", "948e8e")
LAVA_G = ramp("6a0e04", "a8200a", "d8400e", "f47018", "ffa830", "ffe070")
BASALT_G = ramp("16121a", "221c24", "2e2730", "3c343e", "4c434e", "5e5560")
MYCEL_G = ramp("2e1e36", "3e2a48", "523a5c", "664a70", "7c5e84", "947698")
OBSID = ramp("08060e", "141022", "221a36", "32284c", "483a66", "6a5a8c")
CRYSTAL = ramp("1a3a6a", "2a5a9a", "3e82c8", "62a8e8", "9acaf8", "dcf0ff")
GLOW = ramp("0e3a3a", "146060", "1e9090", "3cc4b8", "80ecd8", "d0fff0")
PURP = ramp("2a0a3a", "4a1462", "6a2088", "8c34aa", "b05ac8", "d494e4")
GIANT = ramp("4a1a1a", "7a2a24", "a8402e", "cc5e3c", "e8865a", "f8b08a")


def special_tiles():
    for v in range(4):
        def ash(c, v=v):
            ground(c, ASH_G, 0.55, 0.3, specks=[(ASH_G[5], 6), (ASH_G[0], 5), (LAVA_G[2], 1)])
        TILES.setdefault("ash", []).append(tile(ash, 250 + v))

        def lava(c, v=v):
            ground(c, LAVA_G, 0.55, 0.3, specks=[(LAVA_G[5], 6), (LAVA_G[1], 6)])
            for _ in range(3):
                x, y = c.rng.randint(1, 12), c.rng.randint(1, 14)
                c.hline(x, x + 3, y, LAVA_G[0]); c.put(x + 1, y - 1, LAVA_G[5])
        TILES.setdefault("lava", []).append(tile(lava, 260 + v))

        def basalt(c, v=v):
            ground(c, BASALT_G, 0.55, 0.35, clumps=3, clump_r=BASALT_G, specks=[(BASALT_G[5], 5), (OBSID[3], 2)])
            x = c.rng.randint(2, 12)
            c.line(x, 1, x + 3, 7, BASALT_G[0]); c.line(x + 3, 7, x + 1, 14, BASALT_G[0])
        TILES.setdefault("basalt", []).append(tile(basalt, 270 + v))

        def mycel(c, v=v):
            ground(c, MYCEL_G, 0.5, 0.35, clumps=4, clump_r=PURP, specks=[(GLOW[3], 2), (MYCEL_G[5], 5)])
        TILES.setdefault("mycel", []).append(tile(mycel, 280 + v))


@sprite("obsidian_rock", 18, 16)
def _obs(c):
    c.shadow(9, 14, 8, 2)
    pts = [(9, 1), (15, 6), (16, 12), (10, 14), (3, 13), (2, 7)]
    for y in range(16):
        for x in range(18):
            inside = True
            for k in range(len(pts)):
                x0, y0 = pts[k]
                x1, y1 = pts[(k + 1) % len(pts)]
                if (x1 - x0) * (y - y0) - (y1 - y0) * (x - x0) < 0:
                    inside = False
                    break
            if inside:
                v = 0.3 + 0.5 * (1 - (x + y) / 30) + (0.25 if x - y > 3 and x - y < 6 else 0)
                c.put(x, y, c._shade(OBSID, x, y, v))
    c.outline(0.5)


@sprite("crystal_rock", 18, 20)
def _crys(c):
    c.shadow(9, 18, 8, 2)
    c.blob(9, 15, 7, 3, BASALT_G, light=0.5, flat_bottom=17)
    for bx, h, w in ((6, 12, 2), (10, 15, 3), (13, 9, 2), (8, 8, 1)):
        for y in range(h):
            for x in range(bx - w, bx + w + 1):
                if abs(x - bx) <= w * (1 - y / (h + 1)) + 0.3:
                    c.put(x, 16 - y, CRYSTAL[min(5, 2 + (x < bx) * 2 + (y > h * 0.7))])
    c.outline(0.5)


@sprite("ash_pile", 16, 9)
def _ashp(c):
    c.blob(8, 5.5, 7, 3.2, ASH_G, light=0.55, flat_bottom=8)
    c.speckle(2, 3, 14, 7, [ASH_G[5], LAVA_G[3]], 6)
    c.outline(0.5)


@sprite("giant_mushroom", 30, 38)
def _giant(c):
    c.shadow(15, 35, 9, 2.5, 80)
    c.box(12, 18, 17, 35, CLOTH, top=0.8, front=0.55, top_h=0)
    c.blob(15, 13, 14, 9, GIANT, light=0.5, flat_bottom=18)
    for x, y in ((8, 10), (14, 6), (20, 9), (11, 14), (22, 14), (17, 12)):
        c.blob(x, y, 1.6, 1.3, WHITE, light=0.9, noise=0)
    c.hline(3, 27, 18, GIANT[0])
    c.outline(0.5)


@sprite("glow_mushroom", 12, 14)
def _glowm(c):
    for x, h in ((3, 6), (7, 9), (10, 5)):
        c.vline(x, 13 - h, 13, GLOW[4])
        c.blob(x, 13 - h, 2.2, 1.6, GLOW, light=0.8, noise=0, flat_bottom=13 - h + 1)
    c.outline(0.6)


@sprite("mushroom_purple", 12, 12)
def _purpm(c):
    mush(PURP, [(3, 3), (7, 2), (5, 5)])(c)


def critter4(kind, frame):
    if kind == "ember_lizard":
        c = Canvas(18, 9, 41)
        c.shadow(9, 7, 7, 1)
        c.blob(9, 4.5, 4.5, 2, BASALT_G, light=0.6); c.blob(14, 4, 2.2, 1.6, BASALT_G, light=0.7)
        c.line(5, 5, 0, 6 + frame, BASALT_G[3])
        for x in range(6, 13, 2):
            c.put(x, 3, LAVA_G[4]); c.put(x + 1, 5, LAVA_G[3])
        for lx in (7, 11):
            c.put(lx - frame, 7, BASALT_G[1]); c.put(lx + frame, 2, BASALT_G[1])
        c.put(15, 3, LAVA_G[5])
        c.outline(0.55)
    else:  # glow_bug
        c = Canvas(6, 6, 42)
        c.blob(3, 3, 2.4 if frame == 0 else 2, 2.4 if frame == 0 else 2, GLOW, light=0.95, noise=0)
        c.put(3, 3, hexc("ffffff"))
    return c


for _k in ("ember_lizard", "glow_bug"):
    for _f in (0, 1):
        put_sprite("%s_%d" % (_k, _f), critter4(_k, _f))


@icon("obsidian")
def _(c):
    _obs(c)


@icon("crystal_shard")
def _(c):
    for bx, h, w in ((6, 11, 2), (10, 13, 3)):
        for y in range(h):
            for x in range(bx - w, bx + w + 1):
                if abs(x - bx) <= w * (1 - y / (h + 1)) + 0.3:
                    c.put(x, 14 - y, CRYSTAL[min(5, 2 + (x < bx) * 2 + (y > h * 0.7))])


@icon("ash")
def _(c):
    c.blob(8, 10, 6.5, 4, ASH_G, light=0.6); c.speckle(3, 7, 13, 13, [ASH_G[5], LAVA_G[3]], 8)


@icon("glow_mushroom")
def _(c):
    _glowm(c)


@icon("purple_mushroom")
def _(c):
    mush(PURP, [(3, 3), (7, 2), (5, 5)])(c)



# =====================================================================  v0.2.0 YERALTI
CAVE_G = ramp("1e1c22", "2c2a32", "3c3a44", "4e4c56", "64626c", "7e7c86")
DIRT_G = ramp("2a1c12", "3c2a1a", "503a24", "644a30", "7a5c3e", "927254")
DEEPF_G = ramp("141824", "1c2232", "262e42", "323c52", "424e64", "566278")
ANC_G = ramp("3a3226", "524636", "6a5c48", "84745c", "9c8c72", "b8a88c")
ROCKW = ramp("15141a", "201f26", "2e2c35", "3e3c46", "504e58", "66646e")
GAS_G = ramp("1e2a14", "2c3c1c", "3e5226", "526a30", "6c8a3e", "8eaa54")
ORE_COL = {"copper_ore": ("e8904c", "a8521e"), "tin_ore": ("d8dce0", "8a9096"), "coal": ("1a1a1e", "0a0a0c"),
           "iron_ore": ("d89a78", "8a5a44"), "silver_ore": ("eef2f6", "a8b0bc"), "gold_ore": ("ffd84a", "c8981c"),
           "diamond": ("c8f6ff", "6ad0e8"), "emerald": ("5ef09a", "1c9a50"), "ruby": ("ff5a6a", "b01c30"),
           "sapphire": ("6a8aff", "2236b8"), "amethyst": ("c88aff", "7a3ac8"), "obsidian": ("6a5a8c", "221a36"),
           "crystal_ore": ("a8e8ff", "3e82c8"), "starstone": ("fff6b0", "e0a0ff")}


def cave_tiles():
    for v in range(4):
        def cfloor(c, v=v):
            ground(c, CAVE_G, 0.55, 0.3, clumps=2, clump_r=CAVE_G, specks=[(CAVE_G[5], 4), (CAVE_G[0], 5)])
        TILES.setdefault("cave_floor", []).append(tile(cfloor, 300 + v))

        def dirt(c, v=v):
            ground(c, DIRT_G, 0.55, 0.35, clumps=3, clump_r=DIRT_G, specks=[(DIRT_G[5], 4), (CAVE_G[3], 3)])
            if v == 1:
                c.line(2, 12, 7, 10, ramp("3a2a14", "5a4020", "7a5a30")[1])
        TILES.setdefault("dirt_floor", []).append(tile(dirt, 310 + v))

        def deepf(c, v=v):
            ground(c, DEEPF_G, 0.5, 0.3, clumps=2, clump_r=DEEPF_G, specks=[(DEEPF_G[5], 4), (DEEPF_G[0], 4)])
        TILES.setdefault("deep_floor", []).append(tile(deepf, 320 + v))

        def wall(c, v=v):
            ground(c, ROCKW, 0.45, 0.35, specks=[(ROCKW[5], 4), (ROCKW[0], 6)])
        TILES.setdefault("cave_wall", []).append(tile(wall, 330 + v))

        def wall_face(c, v=v, R=ROCKW):
            for y in range(16):
                for x in range(16):
                    t = y / 15.0
                    base = 0.7 - 0.45 * t + (0.1 if (x + v * 3) % 7 == 0 else 0)
                    c.put(x, y, c._shade(R, x, y, base + (c.rng.random() - 0.5) * 0.16))
            c.hline(0, 15, 0, R[5])
            for x in range(2, 16, 6):
                c.vline(x + v % 3, 3, 15, R[0])
        TILES.setdefault("cave_wall_face", []).append(tile(wall_face, 340 + v))

        def crys(c, v=v):
            ground(c, ramp("142a48", "1c3a62", "26507e", "326898", "4a86b4", "6aa8d0"), 0.5, 0.3,
                   specks=[(hexc("bfefff"), 5), (hexc("0c1a30"), 4)])
        TILES.setdefault("crystal_floor", []).append(tile(crys, 350 + v))

        def anc(c, v=v):
            for y in range(16):
                for x in range(16):
                    edge = x % 8 == 0 or (y % 8 == 0)
                    val = 0.25 if edge else 0.55 + (c.rng.random() - 0.5) * 0.15 + 0.05 * ((x // 8 + y // 8) % 2)
                    c.put(x, y, c._shade(ANC_G, x, y, val))
            if v == 2:
                c.line(3, 3, 6, 9, ANC_G[0])
        TILES.setdefault("ancient_floor", []).append(tile(anc, 360 + v))

        def awall(c, v=v):
            for y in range(16):
                for x in range(16):
                    row = y // 4
                    edge = y % 4 == 0 or (x + row * 4) % 8 == 0
                    c.put(x, y, c._shade(ANC_G, x, y, 0.2 if edge else 0.42 + (c.rng.random() - 0.5) * 0.1))
        TILES.setdefault("ancient_wall", []).append(tile(awall, 370 + v))

        def awall_face(c, v=v):
            for y in range(16):
                for x in range(16):
                    row = y // 4
                    edge = y % 4 == 0 or (x + row * 4) % 8 == 0
                    t = y / 15.0
                    c.put(x, y, c._shade(ANC_G, x, y, (0.18 if edge else 0.62 - 0.3 * t) + (c.rng.random() - 0.5) * 0.08))
        TILES.setdefault("ancient_wall_face", []).append(tile(awall_face, 380 + v))

        def secret(c, v=v):
            awall(c)
            c.line(4, 2, 7, 8, ANC_G[0]); c.line(7, 8, 5, 14, ANC_G[0]); c.line(7, 8, 11, 10, ANC_G[0])
        TILES.setdefault("secret_wall", []).append(tile(secret, 390 + v))

        def secret_face(c, v=v):
            awall_face(c)
            c.line(4, 2, 7, 8, ANC_G[0]); c.line(7, 8, 5, 14, ANC_G[0]); c.line(7, 8, 11, 10, ANC_G[0])
        TILES.setdefault("secret_wall_face", []).append(tile(secret_face, 400 + v))

        def gas(c, v=v):
            ground(c, GAS_G, 0.5, 0.3, specks=[(GAS_G[5], 6), (hexc("c8e86a"), 2)])
            for _ in range(2):
                x, y = c.rng.randint(2, 12), c.rng.randint(2, 12)
                c.blob(x + 1, y + 1, 1.5, 1.5, GAS_G, light=0.9, noise=0)
        TILES.setdefault("gas_floor", []).append(tile(gas, 410 + v))

        def cracked(c, v=v):
            ground(c, DEEPF_G, 0.52, 0.3, specks=[(DEEPF_G[5], 3)])
            x, y = 3 + v, 2
            for _ in range(5):
                nx, ny = x + c.rng.randint(-2, 3), y + c.rng.randint(2, 4)
                c.line(x, y, nx, ny, hexc("05060a"))
                x, y = nx, ny
            c.line(2, 8, 13, 6, hexc("05060a"))
        TILES.setdefault("cracked", []).append(tile(cracked, 420 + v))

        def rubble(c, v=v):
            ground(c, CAVE_G, 0.35, 0.2)
            for _ in range(6):
                c.blob(c.rng.randint(2, 13), c.rng.randint(2, 13), c.rng.uniform(1.5, 3), c.rng.uniform(1.2, 2.4),
                       STONE, light=0.55)
        TILES.setdefault("rubble", []).append(tile(rubble, 430 + v))


def entrance(style):
    pal = {"rock": STONE, "snow": STONE, "sand": ramp("6a4a2c", "8a6440", "a88054", "c49c6c", "dcb888", "eed4a8"),
           "swamp": ramp("1e2418", "2e3624", "3e4a32", "52603e", "68784c", "829460"),
           "volcanic": ramp("16121a", "221c24", "2e2730", "3c343e", "4c434e", "5e5560"),
           "mushroom": ramp("2e1e36", "3e2a48", "523a5c", "664a70", "7c5e84", "947698"),
           "forest": ramp("2a2420", "3e3630", "564c42", "6e6456", "887e6e", "a49a88")}[style]

    def fn(c):
        c.blob(15, 13, 14, 9, pal, light=0.5, flat_bottom=20)
        c.blob(15, 16, 8, 6, ramp("05050a", "0c0c14", "16161e"), light=0.2, noise=0.02, flat_bottom=21)
        c.speckle(3, 8, 27, 18, [pal[4], pal[1]], 10)
        if style == "snow":
            c.blob(14, 5, 10, 3, ramp("8c9cb4", "c4d2e2", "eef4fa", "ffffff"), light=0.85, noise=0.04)
        elif style == "forest":
            for x in (5, 9, 21, 25):
                c.line(x, 6, x + 1, 12, LEAF[2]); c.put(x, 5, LEAF[4])
        elif style == "swamp":
            c.speckle(4, 4, 26, 10, [hexc("4e7a3a"), hexc("6a9a4a")], 14)
        elif style == "volcanic":
            c.speckle(9, 14, 21, 20, [hexc("f47018"), hexc("ffa830")], 6)
        elif style == "mushroom":
            c.blob(6, 6, 3, 2, ramp("2a0a3a", "6a2088", "b05ac8", "d494e4"), light=0.6)
            c.blob(24, 7, 2.5, 1.8, ramp("0e3a3a", "1e9090", "80ecd8"), light=0.7)
        c.outline(0.5)
    return fn


for _st in ("rock", "snow", "sand", "swamp", "volcanic", "mushroom", "forest"):
    _c = Canvas(30, 22, 500 + len(_st)); entrance(_st)(_c)
    put_sprite("cave_entrance" if _st == "rock" else "cave_entrance_" + _st, _c)


@sprite("cave_hole", 24, 16)
def _hole(c):
    c.blob(12, 8, 11, 7, ROCKW, light=0.45)
    c.blob(12, 8.5, 8, 5, ramp("000000", "050508", "0a0a10"), light=0.2, noise=0)
    c.speckle(2, 2, 22, 14, [ROCKW[5], ROCKW[4]], 8)
    c.outline(0.5)


@sprite("cave_up", 14, 30)
def _rope(c):
    c.blob(7, 26, 6, 3, ROCKW, light=0.5)
    for y in range(0, 25):
        x = 7 + int(math.sin(y * 0.5) * 1)
        c.put(x, y, WOOD[3 + (y % 3 == 0)]); c.put(x + 1, y, WOOD[2])
    for y in range(4, 24, 5):
        c.hline(5, 9, y, WOOD[1])
    c.outline(0.6)


@sprite("stalagmite", 12, 18)
def _stal(c):
    c.shadow(6, 16, 5, 1.4)
    for y in range(17):
        hw = 1 + y * 0.28
        for x in range(int(6 - hw), int(6 + hw) + 1):
            c.put(x, y, c._shade(STONE, x, y, 0.35 + 0.4 * (1 - (x - (6 - hw)) / (2 * hw + 0.01))))
    c.outline(0.55)


@sprite("cave_roots", 16, 10)
def _roots(c):
    for x0 in (3, 7, 11):
        x = x0
        for y in range(10):
            c.put(x, y, WOOD[1 + (y % 2)])
            if y % 3 == 2:
                x += c.rng.choice((-1, 1))
    c.outline(0.6)


@sprite("toxic_shroom", 12, 12)
def _tox(c):
    mush(ramp("2a3a0a", "4a6a14", "7aa020", "a8cc3c", "d4ec78"), [(3, 3), (7, 2), (5, 5)])(c)


@sprite("supply_crate", 18, 16)
def _crate(c):
    c.shadow(9, 15, 8, 1.6)
    c.box(2, 3, 15, 14, WOOD, top=0.75, front=0.5, top_h=4)
    c.line(3, 7, 14, 13, WOOD[1]); c.hline(2, 15, 10, WOOD[1])
    c.outline(0.5)


@sprite("mine_support", 22, 26)
def _support(c):
    c.box(2, 3, 5, 25, WOOD, top=0.7, front=0.5, top_h=0)
    c.box(16, 3, 19, 25, WOOD, top=0.7, front=0.5, top_h=0)
    c.box(1, 1, 20, 5, WOOD, top=0.75, front=0.55, top_h=2)
    c.outline(0.5)


@sprite("ancient_pillar", 14, 30)
def _pillar(c):
    c.shadow(7, 28, 6, 1.6)
    c.box(3, 4, 10, 28, ANC_G, top=0.7, front=0.5, top_h=0)
    c.box(1, 1, 12, 5, ANC_G, top=0.8, front=0.6, top_h=2)
    c.box(1, 26, 12, 29, ANC_G, top=0.7, front=0.5, top_h=1)
    for y in range(8, 26, 4):
        c.put(5, y, ANC_G[1]); c.put(8, y + 2, ANC_G[1])
    c.outline(0.5)


@sprite("ruin_statue", 16, 30)
def _statue(c):
    c.shadow(8, 28, 6, 1.6)
    c.box(3, 22, 12, 29, ANC_G, top=0.7, front=0.5, top_h=2)
    c.blob(8, 15, 4, 7, ANC_G, light=0.55)
    c.blob(8, 6, 3, 3, ANC_G, light=0.6)
    c.line(5, 12, 3, 17, ANC_G[2]); c.line(11, 12, 13, 17, ANC_G[2])
    c.outline(0.5)


@sprite("artifact_pile", 16, 10)
def _artp(c):
    c.blob(8, 6, 7, 3.4, ANC_G, light=0.5, flat_bottom=9)
    for x, y in ((4, 4), (9, 3), (12, 5), (6, 6)):
        c.put(x, y, GOLD[4]); c.put(x + 1, y, GOLD[3])
    c.outline(0.5)


@sprite("crystal_cluster", 24, 30)
def _ccl(c):
    R = ramp("1a3a6a", "2a5a9a", "3e82c8", "62a8e8", "9acaf8", "dcf0ff")
    c.shadow(12, 28, 10, 2)
    for bx, h, w in ((6, 18, 3), (12, 26, 4), (18, 16, 3), (9, 12, 2), (16, 10, 2)):
        for y in range(h):
            for x in range(bx - w, bx + w + 1):
                if abs(x - bx) <= w * (1 - y / (h + 1)) + 0.3:
                    c.put(x, 27 - y, R[min(5, 2 + (x < bx) * 2 + (y > h * 0.7))])
    c.outline(0.5)


@sprite("ice_pillar", 12, 26)
def _icep(c):
    R = ramp("4a7ea8", "6a9cc4", "8cbad8", "aed2e8", "cce4f2", "eaf6fc")
    c.shadow(6, 24, 5, 1.4)
    c.box(3, 2, 8, 24, R, top=0.85, front=0.55, top_h=2)
    c.vline(4, 4, 22, R[5])
    c.outline(0.5)


@sprite("ice_crystal", 12, 12)
def _icec(c):
    R = ramp("4a7ea8", "8cbad8", "cce4f2", "ffffff")
    for bx, h in ((4, 8), (7, 10), (9, 6)):
        c.vline(bx, 11 - h, 11, R[2]); c.put(bx, 11 - h, R[3]); c.put(bx - 1, 11 - h // 2, R[1])
    c.outline(0.6)


@sprite("old_chest", 18, 15)
def _ochest(c):
    c.shadow(9, 14, 8, 1.6)
    R = ramp("2a1a10", "40281a", "5a3a24", "744e30", "8e6440", "a87c52")
    c.box(2, 4, 15, 13, R, top=0.7, front=0.5, top_h=4)
    c.hline(2, 15, 8, GOLD[1]); c.rect(8, 7, 9, 10, GOLD[3])
    c.speckle(2, 4, 15, 13, [MOSS_G[3]], 4)
    c.outline(0.5)


def ore_sprite(oid):
    hi, lo = ORE_COL[oid]

    def fn(c):
        c.shadow(9, 13, 8, 2)
        c.blob(9, 8, 7.5, 5.5, CAVE_G, light=0.55, flat_bottom=12)
        pts = ((5, 6), (10, 5), (12, 9), (7, 10), (9, 8), (4, 9))
        n = {"diamond": 3, "emerald": 3, "ruby": 3, "sapphire": 3, "starstone": 2, "crystal_ore": 4}.get(oid, 6)
        for x, y in pts[:n]:
            c.put(x, y, hexc(hi)); c.put(x + 1, y, hexc(lo)); c.put(x, y + 1, hexc(lo))
            if n <= 4:
                c.put(x - 1, y, hexc(hi)); c.put(x, y - 1, hexc("ffffff"))
        c.outline(0.5)
    return fn


for _o in ORE_COL:
    _c = Canvas(18, 15, 600 + len(_o)); ore_sprite(_o)(_c); put_sprite("ore_" + _o, _c)


def rail_piece(name):
    def fn(c):
        tie = WOOD
        steel = ramp("2a2a30", "55555e", "8a8a94", "c0c0c8")
        conn = {"h": "lr", "v": "ud", "ne": "ur", "nw": "ul", "se": "dr", "sw": "dl", "x": "lrud"}[name]
        for k in ("l", "r", "u", "d"):
            if k not in conn:
                continue
            if k in "lr":
                x0, x1 = (0, 8) if k == "l" else (8, 16)
                for x in range(x0, x1, 4):
                    c.rect(x, 4, x + 1, 11, tie[2])
                c.hline(x0, x1 - 1, 5, steel[3]); c.hline(x0, x1 - 1, 10, steel[3])
                c.hline(x0, x1 - 1, 6, steel[1]); c.hline(x0, x1 - 1, 11, steel[1])
            else:
                y0, y1 = (0, 8) if k == "u" else (8, 16)          # PNG yukarıdan aşağı: üst = dünyada kuzey
                for y in range(y0, y1, 4):
                    c.rect(4, y, 11, y + 1, tie[2])
                c.vline(5, y0, y1 - 1, steel[3]); c.vline(10, y0, y1 - 1, steel[3])
    return fn


for _r in ("h", "v", "ne", "nw", "se", "sw", "x"):
    _c = Canvas(16, 16, 700); rail_piece(_r)(_c)
    # Canvas y aşağı; dünya y yukarı: "u" üst kenar → kaydederken ters çevrilir (put_sprite yukarıdan aşağı)
    put_sprite("rail_" + _r, _c)


@sprite("minecart", 18, 14)
def _cart(c):
    c.shadow(9, 13, 8, 1.4)
    c.box(2, 2, 15, 10, STONE, top=0.6, front=0.45, top_h=3)
    c.hline(2, 15, 5, ramp("4a2a14", "6a3a1c")[1])
    for x in (4, 13):
        c.blob(x, 11, 1.6, 1.6, ramp("15151c", "2a2a32", "4a4a52"), light=0.5, noise=0)
    c.outline(0.5)


@sprite("rail_stop", 16, 12)
def _rstop(c):
    c.box(3, 2, 12, 10, WOOD, top=0.7, front=0.5, top_h=3)
    c.rect(4, 5, 11, 6, BERRY[3])
    c.outline(0.5)


def critter5(kind, frame):
    if kind == "bat":
        c = Canvas(16, 8, 51)
        R = ramp("140e14", "241a26", "362838", "4a3a4e")
        c.blob(8, 4, 2, 2, R, light=0.5, noise=0)
        if frame == 0:
            c.line(1, 1, 6, 4, R[2]); c.line(15, 1, 10, 4, R[2]); c.line(1, 1, 4, 5, R[1]); c.line(15, 1, 12, 5, R[1])
        else:
            c.line(1, 6, 6, 4, R[2]); c.line(15, 6, 10, 4, R[2])
        c.put(7, 3, BERRY[3]); c.put(9, 3, BERRY[3])
        c.outline(0.5)
    elif kind in ("cave_beetle", "ice_beetle"):
        R = ramp("101418", "1c242c", "2a3640", "3a4a56", "50626e") if kind == "cave_beetle" else \
            ramp("2a4a6a", "4a7ea8", "8cbad8", "cce4f2", "eaf6fc")
        c = Canvas(12 if kind == "cave_beetle" else 16, 9, 52)
        w = c.w
        c.shadow(w / 2, 8, w / 2 - 1, 1)
        c.blob(w / 2, 4.5, w / 2 - 2, 2.8, R, light=0.65)
        c.vline(int(w / 2), 2, 7, R[0])
        for x in range(2, w - 2, 3):
            c.put(x - frame, 8, R[0]); c.put(x + frame, 1, R[0])
        c.outline(0.55)
    elif kind == "cave_rat":
        c = Canvas(14, 9, 53)
        R = ramp("2a2420", "443a32", "5e5248", "786a5e", "948678")
        c.shadow(7, 8, 5, 1)
        c.blob(6, 5, 4, 2.4, R, light=0.6); c.blob(10.5, 4.5, 2, 1.8, R, light=0.7)
        c.line(2, 5, 0, 7 - frame, hexc("c8a0a0")); c.put(11, 3, hexc("15151c")); c.put(12, 2, R[4])
        c.outline(0.55)
    elif kind == "blind_salamander":
        c = Canvas(16, 7, 54)
        R = ramp("8a6a6a", "b48e8a", "d8b0aa", "f0d0c8", "fff0ea")
        c.blob(8, 3.5, 4.5, 1.6, R, light=0.65); c.blob(13, 3.2, 2, 1.4, R, light=0.7)
        c.line(4, 4, 0, 4 + frame, R[2])
        for lx in (6, 10):
            c.put(lx - frame, 6, R[1]); c.put(lx + frame, 1, R[1])
        c.outline(0.55)
    elif kind == "cave_spider":
        c = Canvas(16, 12, 55)
        R = ramp("0e0a0e", "1e1620", "2e2232", "403246", "56465e")
        c.shadow(8, 11, 6, 1)
        c.blob(8, 6, 3.5, 3, R, light=0.55); c.blob(8, 3, 2, 1.6, R, light=0.6)
        for k, (ex, ey) in enumerate(((1, 2), (0, 7), (2, 11), (15, 2), (16, 7), (14, 11))):
            c.line(8, 6, ex + (frame if k % 2 else -frame), ey, R[1])
        c.put(7, 2, BERRY[4]); c.put(9, 2, BERRY[4])
        c.outline(0.5)
    elif kind == "cave_lurker":
        c = Canvas(28, 22, 56)
        R = ramp("140e1e", "22182e", "322444", "44345a", "5a4872", "74608e")
        quad(c, R, (13, 11, 9, 6), (22, 9, 4.5), (7, 10, 17, 19), 4, frame,
             tail=lambda c: c.line(4, 9, 0, 14, R[2]),
             extra=lambda c: (c.put(22, 8, hexc("80ecd8")), c.put(24, 8, hexc("80ecd8")),
                              [c.put(x, 5, R[5]) for x in range(8, 18, 2)]))
    elif kind == "crystal_crawler":
        c = Canvas(20, 13, 57)
        R = ramp("1a3a6a", "2a5a9a", "3e82c8", "62a8e8", "9acaf8", "dcf0ff")
        c.shadow(10, 12, 8, 1.2)
        c.blob(10, 7.5, 7, 3, CAVE_G, light=0.55)
        for x in range(5, 16, 3):
            c.vline(x, 2, 6, R[3]); c.put(x, 1, R[5])
        for x in range(4, 17, 4):
            c.put(x - frame, 11, CAVE_G[1]); c.put(x + frame, 11, CAVE_G[1])
        c.put(17, 7, hexc("80ecd8"))
        c.outline(0.5)
    return c


for _k in ("bat", "cave_beetle", "ice_beetle", "cave_rat", "blind_salamander", "cave_spider", "cave_lurker",
           "crystal_crawler"):
    for _f in (0, 1):
        put_sprite("%s_%d" % (_k, _f), critter5(_k, _f))


def ore_icon(oid):
    hi, lo = ORE_COL[oid]
    gem = oid in ("diamond", "emerald", "ruby", "sapphire", "amethyst", "starstone", "crystal_ore")

    def fn(c):
        if gem:
            R = ramp("101010", lo, lo, hi, hi, "ffffff")
            for y in range(12):
                hw = 5 - abs(y - 4) * (5 / 8 if y > 4 else 1.2)
                for x in range(int(8 - hw), int(8 + hw) + 1):
                    c.put(x, y + 2, R[2 + (x < 8) + (y < 4)])
            c.put(6, 4, hexc("ffffff"))
        else:
            c.blob(8, 9, 6, 5, STONE, light=0.5)
            for x, y in ((5, 8), (9, 6), (10, 10), (7, 11), (6, 6)):
                c.put(x, y, hexc(hi)); c.put(x + 1, y, hexc(lo)); c.put(x, y + 1, hexc(lo))
    return fn


for _o in ORE_COL:
    if _o in ("copper_ore", "obsidian"):
        continue                     # bu ikonlar önceki sürümlerden
    _c = Canvas(16, 16, 800 + len(_o)); ore_icon(_o)(_c); _c.outline(0.5); put_sprite("icon_" + _o, _c)


@icon("torch")
def _(c):
    c.line(5, 14, 10, 5, WOOD[3]); c.line(6, 14, 11, 5, WOOD[2])
    c.blob(11, 4, 2.6, 3, ramp("6a0e04", "d8400e", "f47018", "ffa830", "ffe070"), light=0.8, noise=0)


@icon("miner_lantern")
def _(c):
    c.box(4, 5, 11, 14, ramp("2a2a30", "55555e", "8a8a94", "c0c0c8"), top=0.6, front=0.5, top_h=2)
    c.rect(6, 8, 9, 12, ramp("d8400e", "ffa830", "ffe070")[2]); c.hline(6, 9, 3, STONE[2]); c.put(5, 4, STONE[2])


@icon("recipe_scroll")
def _(c):
    c.box(3, 4, 12, 12, CLOTH, top=0.9, front=0.7, top_h=0)
    c.blob(3, 8, 1.5, 4.5, CLOTH, light=0.5, noise=0); c.blob(12, 8, 1.5, 4.5, CLOTH, light=0.5, noise=0)
    for y in (6, 8, 10):
        c.hline(5, 10, y, WOOD[1])
    c.put(10, 11, BERRY[3])


@icon("rail")
def _(c):
    rail_piece("h")(c)


@icon("minecart")
def _(c):
    _cart(c)


@icon("rail_stop")
def _(c):
    _rstop(c)


@icon("ancient_coin")
def _(c):
    c.blob(7, 9, 5, 5, GOLD, light=0.65, noise=0); c.blob(7, 9, 3, 3, GOLD, light=0.4, noise=0)
    c.put(7, 9, GOLD[4])


@icon("relic")
def _(c):
    c.blob(8, 10, 4, 5, ANC_G, light=0.55); c.blob(8, 4, 2.5, 2.5, ANC_G, light=0.6)
    c.put(7, 4, GOLD[4]); c.put(9, 4, GOLD[4]); c.hline(5, 11, 10, GOLD[2])



# =====================================================================  v0.3.0 ÜRETİM, EKİPMAN, BOSS
MAT_R = {
    "bronze": ramp("4a2a10", "7a4a1c", "a8702c", "cc9440", "e8b860", "f8d890"),
    "steel": ramp("2a2e38", "4a505e", "707888", "98a0b0", "c0c8d4", "e4e8f0"),
    "silver": ramp("4a4e58", "7a808c", "a8aeb8", "cdd2da", "e8ecf0", "ffffff"),
    "gold": ramp("5a3b0c", "8e6214", "c79a2a", "f0cc52", "fff0a0", "fffbe0"),
    "crystal": ramp("1a3a6a", "2a5a9a", "3e82c8", "62a8e8", "9acaf8", "dcf0ff"),
    "star": ramp("3a1a5a", "6a3a9a", "a070d8", "d0a8f8", "f0d8ff", "fff8ff"),
    "leather": ramp("2e1a0e", "4a2c18", "6a4024", "8a5834", "a87448", "c8966a"),
    "wood": WOOD,
    "obsidian": ramp("08060e", "141022", "221a36", "32284c", "483a66", "6a5a8c"),
    "copper": ramp("4a1e0c", "7a3414", "a8521e", "cc7430", "e89a4c", "f6c07a"),
    "tin": ramp("4a4e52", "74787e", "a0a4aa", "c4c8cc", "dee2e6", "f4f6f8"),
    "iron": ramp("2e2a2a", "4e4848", "706a68", "948c88", "b8b0aa", "d8d0ca"),
}


def ingot(c, R):
    for y in range(6, 13):
        inset = (12 - y) // 2
        for x in range(2 + inset, 14 - inset):
            v = 0.75 if y < 8 else 0.45 + 0.2 * (x < 8)
            c.put(x, y, c._shade(R, x, y, v))
    c.hline(4, 11, 6, R[5])


def wpn(c, kind, R, handle=WOOD):
    """16×16 silah ikonları: kabza sol altta, uç sağ üstte."""
    if kind == "sword":
        c.line(2, 14, 4, 12, handle[2]); c.line(3, 14, 5, 12, handle[1])
        c.line(3, 10, 7, 14, R[2]); c.line(4, 10, 7, 13, R[3])
        for k in range(8):
            c.put(5 + k, 10 - k, R[4]); c.put(6 + k, 10 - k, R[2]); c.put(5 + k, 9 - k, R[5] if k % 2 else R[4])
    elif kind == "war_axe":
        c.line(2, 14, 11, 5, handle[2]); c.line(3, 14, 12, 5, handle[1])
        c.blob(11, 4.5, 3.8, 3.4, R, light=0.6, noise=0)
        c.line(13, 2, 14, 7, R[5])
    elif kind == "dagger":
        c.line(3, 13, 5, 11, handle[2]); c.hline(4, 7, 11, R[1])
        for k in range(5):
            c.put(6 + k, 10 - k, R[4]); c.put(7 + k, 10 - k, R[2])
    elif kind == "spear":
        c.line(1, 15, 11, 5, handle[2]); c.line(2, 15, 12, 5, handle[1])
        c.blob(12.5, 3.5, 2.2, 2.2, R, light=0.7, noise=0); c.put(14, 1, R[5])
    elif kind == "hammer":
        c.line(2, 14, 9, 7, handle[2]); c.line(3, 14, 10, 7, handle[1])
        c.box(8, 2, 14, 8, R, top=0.75, front=0.5, top_h=2)
    elif kind == "bow":
        for k in range(13):
            a = k / 12 * 3.1
            c.put(int(3 + math.sin(a) * 6), 2 + k, handle[2 + (k % 2)])
        c.vline(3, 2, 14, CLOTH[2])
    elif kind == "crossbow":
        c.line(2, 13, 12, 3, handle[2]); c.line(3, 13, 13, 3, handle[1])
        c.line(5, 4, 11, 10, R[3]); c.line(5, 5, 10, 10, R[2])
        c.line(5, 4, 11, 10, R[4])
    elif kind == "staff":
        c.line(2, 15, 10, 5, handle[2]); c.line(3, 15, 11, 5, handle[1])
        c.blob(11.5, 3.5, 2.8, 2.8, R, light=0.8, noise=0); c.put(11, 2, hexc("ffffff"))
    elif kind in ("pickaxe", "axe"):
        c.line(3, 14, 11, 6, handle[2]); c.line(4, 14, 12, 6, handle[1])
        if kind == "pickaxe":
            for k in range(-5, 6):
                y = int(5 - (25 - k * k) * 0.12)
                c.put(11 + k // 2 + k // 3, y + abs(k) // 2, R[3 + (k < 0)])
            c.line(6, 3, 15, 9, R[3]); c.line(6, 4, 14, 9, R[2])
        else:
            c.blob(12, 5, 3.2, 3, R, light=0.6, noise=0)


def armor_icon(c, piece, R):
    if piece == "helmet":
        c.blob(8, 8, 6, 5.5, R, light=0.6, noise=0, flat_bottom=11)
        c.hline(2, 13, 11, R[1]); c.hline(5, 10, 9, R[0])
    elif piece == "chest":
        c.box(3, 3, 12, 14, R, top=0.75, front=0.55, top_h=2)
        c.rect(1, 4, 2, 9, R[2]); c.rect(13, 4, 14, 9, R[2]); c.vline(7, 5, 13, R[1])
    elif piece == "gloves":
        for ox in (2, 9):
            c.box(ox, 5, ox + 4, 13, R, top=0.7, front=0.5, top_h=1)
            c.rect(ox, 3, ox + 1, 5, R[3])
    elif piece == "pants":
        c.box(3, 2, 12, 5, R, top=0.7, front=0.5, top_h=1)
        c.box(3, 5, 6, 14, R, top=0.6, front=0.45, top_h=0); c.box(9, 5, 12, 14, R, top=0.6, front=0.45, top_h=0)
    elif piece == "boots":
        for ox in (2, 9):
            c.box(ox, 4, ox + 3, 12, R, top=0.6, front=0.5, top_h=0)
            c.box(ox, 11, ox + 5, 14, R, top=0.65, front=0.5, top_h=1)
    elif piece == "shield":
        c.blob(8, 8, 6.2, 6.6, R, light=0.6, noise=0)
        c.blob(8, 8, 2, 2, GOLD, light=0.7, noise=0)


def potion(c, col):
    L = ramp(*col)
    c.box(6, 1, 9, 4, CLOTH, top=0.8, front=0.6, top_h=0)
    c.rect(6, 1, 9, 2, WOOD[2])
    c.blob(8, 10, 5.2, 4.8, ramp("a8c8d8", "d0e4ee", "eef6fa"), light=0.8, noise=0)
    c.blob(8, 11, 4.2, 3.6, L, light=0.6, noise=0)
    c.put(6, 8, hexc("ffffff"))


def acc(c, kind, R, gem=None):
    if kind == "ring":
        for k in range(20):
            a = k / 20 * 6.283
            c.put(int(8 + math.cos(a) * 4.5), int(10 + math.sin(a) * 3.5), R[3 if math.sin(a) < 0 else 2])
        if gem:
            c.blob(8, 5.5, 2.2, 2, ramp(*gem), light=0.7, noise=0); c.put(7, 5, hexc("ffffff"))
    elif kind == "neck":
        for k in range(16):
            a = 3.14 * k / 15
            c.put(int(8 + math.cos(a) * 6), int(3 + math.sin(a) * 6), R[3])
        c.blob(8, 11, 2.6, 2.8, ramp(*gem) if gem else R, light=0.7, noise=0)
    elif kind == "wrist":
        c.blob(8, 8, 6, 4, R, light=0.6, noise=0); c.blob(8, 8, 4, 2.2, ramp("000000", "101010"), light=0.1, noise=0)
        c.blob(8, 8, 4, 2.2, (0, 0, 0, 0)) if False else None
    elif kind == "charm":
        c.line(8, 1, 8, 5, CLOTH[2])
        c.blob(8, 10, 4.2, 4.6, R, light=0.6, noise=0)
        if gem:
            c.blob(8, 10, 1.8, 2, ramp(*gem), light=0.8, noise=0)


GEMS = {"ruby": ("6a0a14", "b01c30", "ff5a6a", "ffb0b8"), "sapphire": ("101a6a", "2236b8", "6a8aff", "c0d0ff"),
        "emerald": ("0a4a28", "1c9a50", "5ef09a", "b8ffd8"), "diamond": ("3a8aa8", "6ad0e8", "c8f6ff", "ffffff"),
        "amethyst": ("3a1a6a", "7a3ac8", "c88aff", "ecd8ff"), "crystal": ("2a5a9a", "62a8e8", "dcf0ff", "ffffff"),
        "star": ("6a3a9a", "d0a8f8", "fff6b0", "ffffff")}


def station_draw(kind, c):
    W, H = c.w, c.h
    sx = W / 24.0
    sy = H / 24.0

    def X(v):
        return int(round(v * sx))

    def Y(v):
        return int(round(v * sy))
    big = W > 16
    if big:
        c.shadow(W / 2, H - 2, W / 2 - 1, 2)
    st = STONE
    if kind == "stonecutter":
        c.box(X(2), Y(9), X(21), Y(21), WOOD, top=0.7, front=0.5, top_h=Y(4))
        c.blob(X(12), Y(8), X(5), Y(5), st, light=0.6, noise=0)
        c.put(X(12), Y(4), hexc("ffffff"))
    elif kind == "furnace":
        c.box(X(3), Y(4), X(20), Y(22), st, top=0.6, front=0.5, top_h=Y(4))
        c.blob(X(11.5), Y(16), X(4), Y(3.4), ramp("6a0e04", "d8400e", "f47018", "ffa830", "ffe070"), light=0.7, noise=0.05)
        c.rect(X(8), Y(1), X(11), Y(4), st[1])
    elif kind == "anvil":
        R = MAT_R["iron"]
        c.box(X(8), Y(14), X(15), Y(21), R, top=0.6, front=0.4, top_h=0)
        c.box(X(3), Y(9), X(20), Y(14), R, top=0.8, front=0.55, top_h=Y(3))
        c.rect(X(1), Y(10), X(3), Y(12), R[3])
    elif kind in ("weapon_bench", "armor_bench", "leather_bench", "jewelry", "mechanic", "crystal_table", "alchemy", "loom"):
        top_col = {"weapon_bench": WOOD, "armor_bench": WOOD, "leather_bench": MAT_R["leather"], "jewelry": WOOD,
                   "mechanic": MAT_R["iron"], "crystal_table": ramp("2a2a3a", "4a4a62", "6a6a8a", "9a9ab8", "c8c8e0"),
                   "alchemy": WOOD, "loom": WOOD}[kind]
        c.box(X(2), Y(10), X(21), Y(21), top_col, top=0.75, front=0.5, top_h=Y(4))
        if kind == "weapon_bench":
            wpn_c = Canvas(16, 16, 3)
            c.line(X(5), Y(9), X(14), Y(3), MAT_R["steel"][4]); c.line(X(6), Y(9), X(15), Y(3), MAT_R["steel"][2])
            c.rect(X(15), Y(6), X(18), Y(9), MAT_R["steel"][3])
        elif kind == "armor_bench":
            c.blob(X(12), Y(6), X(4), Y(4), MAT_R["steel"], light=0.6, noise=0)
        elif kind == "leather_bench":
            c.blob(X(12), Y(9), X(6), Y(2.5), MAT_R["leather"], light=0.6, noise=0)
        elif kind == "jewelry":
            c.blob(X(8), Y(8), X(2), Y(2), ramp(*GEMS["ruby"]), light=0.8, noise=0)
            c.blob(X(15), Y(8), X(2), Y(2), ramp(*GEMS["sapphire"]), light=0.8, noise=0)
        elif kind == "mechanic":
            for gx in (8, 15):
                c.blob(X(gx), Y(7), X(3), Y(3), MAT_R["iron"], light=0.6, noise=0)
                c.put(X(gx), Y(7), MAT_R["iron"][0])
        elif kind == "crystal_table":
            for bx, h in ((9, 7), (12, 9), (15, 6)):
                c.vline(X(bx), Y(10) - Y(h), Y(10), MAT_R["crystal"][4]); c.put(X(bx), Y(10) - Y(h), hexc("ffffff"))
        elif kind == "alchemy":
            c.blob(X(8), Y(7), X(2.5), Y(3), ramp("2a6a2a", "4ac04a", "a0ffa0"), light=0.7, noise=0)
            c.blob(X(15), Y(7), X(2.5), Y(3), ramp("6a0a3a", "c04a8a", "ffa0d0"), light=0.7, noise=0)
        elif kind == "loom":
            for x in range(X(5), X(19), 2):
                c.vline(x, Y(2), Y(10), CLOTH[1 + (x % 3 == 0)])
            c.hline(X(4), X(19), Y(2), WOOD[1])
    if big:
        c.outline(0.5)


for _k in ("stonecutter", "furnace", "anvil", "weapon_bench", "armor_bench", "loom", "leather_bench", "alchemy",
           "jewelry", "mechanic", "crystal_table"):
    _c = Canvas(26, 26, 900 + len(_k)); station_draw(_k, _c); put_sprite(_k, _c)
    _c = Canvas(16, 16, 950 + len(_k)); station_draw(_k, _c); _c.outline(0.5); put_sprite("icon_" + _k, _c)


@sprite("golem_altar", 28, 26)
def _altar(c):
    c.shadow(14, 24, 12, 2)
    c.box(3, 12, 24, 24, ANC_G, top=0.75, front=0.5, top_h=4)
    c.box(8, 4, 19, 12, ANC_G, top=0.8, front=0.55, top_h=3)
    for x in (10, 13, 16):
        c.put(x, 8, hexc("ffa830")); c.put(x, 18, hexc("ffa830"))
    c.outline(0.5)


@sprite("spider_nest", 32, 22)
def _nest(c):
    c.blob(16, 13, 15, 8, ramp("1a1418", "2e2430", "463a48", "5e5262"), light=0.5)
    for k in range(9):
        a = k / 9 * 3.14
        c.line(16, 12, int(16 + math.cos(a) * 15), int(12 - math.sin(a) * 8), CLOTH[2])
    c.blob(16, 14, 4, 3, ramp("000000", "0a0a0e"), light=0.2, noise=0)
    c.outline(0.5)


@sprite("fire_shrine", 22, 34)
def _fshr(c):
    c.shadow(11, 32, 9, 2)
    c.box(5, 12, 16, 32, MAT_R["obsidian"], top=0.7, front=0.5, top_h=3)
    c.blob(10.5, 7, 4, 6, ramp("6a0e04", "d8400e", "f47018", "ffa830", "ffe070"), light=0.75, noise=0.05)
    c.speckle(5, 14, 16, 30, [hexc("f47018")], 6)
    c.outline(0.5)


@sprite("spike_trap", 16, 12)
def _spike(c):
    c.box(1, 5, 14, 11, MAT_R["iron"], top=0.6, front=0.45, top_h=2)
    for x in range(2, 14, 3):
        c.vline(x, 1, 5, MAT_R["steel"][4]); c.put(x, 0, hexc("ffffff"))


@sprite("bear_trap", 16, 10)
def _btrap(c):
    c.blob(8, 6, 7, 3.4, MAT_R["iron"], light=0.55, noise=0)
    for x in range(3, 14, 2):
        c.put(x, 3, MAT_R["steel"][5]); c.put(x, 8, MAT_R["steel"][4])
    c.blob(8, 6, 2, 1.4, MAT_R["iron"], light=0.3, noise=0)


@sprite("pressure_plate", 16, 8)
def _plate(c):
    c.box(1, 2, 14, 7, STONE, top=0.7, front=0.45, top_h=2)
    c.hline(3, 12, 3, MAT_R["iron"][3])


def mech_door(open_):
    def fn(c):
        R = MAT_R["iron"]
        if open_:
            c.box(0, 2, 3, 22, WOOD, top=0.6, front=0.5, top_h=0)
            c.box(13, 2, 16, 22, WOOD, top=0.6, front=0.5, top_h=0)
        else:
            c.box(0, 2, 16, 22, WOOD, top=0.7, front=0.5, top_h=2)
            c.blob(8, 12, 3, 3, R, light=0.6, noise=0); c.put(8, 12, R[0])
            c.hline(0, 16, 6, R[2]); c.hline(0, 16, 18, R[2])
        c.outline(0.5)
    return fn


for _o in (False, True):
    _c = Canvas(17, 23, 960); mech_door(_o)(_c); put_sprite("mech_door_open" if _o else "mech_door", _c)


def boss_golem(frame):
    c = Canvas(44, 50, 970)
    c.shadow(22, 48, 18, 3)
    st = ramp("2a2622", "403a34", "5a524a", "766c62", "948a7e", "b4aa9c")
    c.blob(14, 41 + frame, 5, 6, st, light=0.5); c.blob(30, 41 - frame, 5, 6, st, light=0.5)
    c.blob(22, 26, 14, 13, st, light=0.55)
    c.blob(5, 25 - frame, 5, 9, st, light=0.5); c.blob(39, 25 + frame, 5, 9, st, light=0.5)
    c.blob(22, 10, 8, 7, st, light=0.6)
    c.put(19, 10, hexc("ffa830")); c.put(25, 10, hexc("ffa830")); c.put(20, 10, hexc("ffe070")); c.put(24, 10, hexc("ffe070"))
    c.blob(22, 26, 3.5, 3.5, ramp("6a0e04", "d8400e", "f47018", "ffa830", "ffe070"), light=0.8, noise=0)
    for x, y in ((12, 20), (30, 22), (18, 32), (28, 33)):
        c.line(x, y, x + 3, y + 3, st[0])
    c.speckle(8, 14, 36, 38, [MOSS_G[3]], 8)
    c.outline(0.5)
    return c


def boss_spider(frame):
    c = Canvas(52, 34, 971)
    c.shadow(26, 30, 22, 3)
    R = ramp("0e0a10", "1e1622", "2e2236", "44344e", "5e4a6a", "7a6488")
    for k, (ex, ey) in enumerate(((2, 6), (0, 16), (2, 28), (6, 33), (50, 6), (52, 16), (50, 28), (46, 33))):
        off = frame * (1 if k % 2 else -1)
        c.line(26, 18, ex, ey + off, R[1]); c.line(26, 19, ex, ey + 1 + off, R[2])
    c.blob(26, 13, 11, 9, R, light=0.5)
    c.blob(26, 24, 7, 5.5, R, light=0.55)
    for x in (22, 25, 28, 31):
        c.put(x - 1, 24, BERRY[3]); c.put(x, 23, BERRY[4])
    c.hline(20, 32, 10, hexc("6a0a3a")); c.line(26, 5, 26, 18, hexc("6a0a3a"))
    c.outline(0.5)
    return c


def boss_wyrm(frame):
    c = Canvas(60, 38, 972)
    c.shadow(30, 35, 26, 3)
    R = ramp("3a0a06", "6a160a", "a02a10", "d04a18", "f07a2a", "ffb060")
    for k in range(9):
        x = 6 + k * 5
        y = 26 + int(math.sin(k * 0.9 + frame * 1.2) * 3)
        c.blob(x, y, 5 - k * 0.15, 4.5 - k * 0.1, R, light=0.55, noise=0.03)
        c.put(x, y - 4, R[5])
    c.blob(50, 16, 7, 6, R, light=0.6)
    c.line(48, 10, 44, 3, MAT_R["obsidian"][3]); c.line(52, 10, 54, 2, MAT_R["obsidian"][3])
    c.put(53, 15, hexc("ffe070")); c.put(54, 15, hexc("ffffff"))
    c.hline(52, 57, 19, hexc("2a0a06"))
    c.speckle(4, 20, 50, 32, [hexc("ffe070"), hexc("f47018")], 10)
    c.outline(0.5)
    return c


for _f in (0, 1):
    put_sprite("boss_golem_%d" % _f, boss_golem(_f))
    put_sprite("boss_spider_%d" % _f, boss_spider(_f))
    put_sprite("boss_wyrm_%d" % _f, boss_wyrm(_f))


@sprite("proj_bow", 11, 3)
def _(c):
    c.hline(0, 8, 1, WOOD[3]); c.put(9, 1, STONE[4]); c.put(10, 1, STONE[5]); c.put(0, 0, CLOTH[3]); c.put(0, 2, CLOTH[3])


@sprite("proj_crossbow", 10, 3)
def _(c):
    c.hline(0, 7, 1, MAT_R["iron"][3]); c.rect(7, 0, 9, 2, MAT_R["steel"][4])


@sprite("proj_staff", 8, 8)
def _(c):
    c.blob(4, 4, 3.5, 3.5, MAT_R["crystal"], light=0.9, noise=0); c.put(3, 3, hexc("ffffff"))


@sprite("proj_web", 8, 8)
def _(c):
    c.blob(4, 4, 3.6, 3.6, CLOTH, light=0.8, noise=0.1)
    c.line(0, 4, 7, 4, CLOTH[0]); c.line(4, 0, 4, 7, CLOTH[0])


@sprite("proj_rock_throw", 9, 9)
def _(c):
    c.blob(4.5, 4.5, 4, 3.6, STONE, light=0.55)
    c.outline(0.5)


@sprite("proj_poison_spit", 6, 6)
def _(c):
    c.blob(3, 3, 2.6, 2.6, ramp("2a5a0a", "5aa01c", "a8e83c", "e0ff90"), light=0.8, noise=0)


@sprite("zone_circle", 32, 32)
def _(c):
    for y in range(32):
        for x in range(32):
            d = math.hypot(x - 15.5, y - 15.5) / 16.0
            if d < 1:
                a = int(255 * (0.35 + 0.65 * d ** 3))
                c.px[x, y] = (255, 255, 255, a)


@sprite("fx_slash", 14, 14)
def _(c):
    for k in range(18):
        a = -0.4 + k / 17 * 2.2
        for rr in (5, 6):
            x, y = 7 + math.cos(a) * rr, 7 - math.sin(a) * rr
            c.px[int(x), int(y)] = (255, 255, 255, 220 if rr == 6 else 140)


def overlay(slot, mat):
    R = MAT_R[mat]
    c = Canvas(16, 24, 980)
    if slot == "head":
        c.blob(8, 4.3, 5.6, 3.6, R, light=0.65, noise=0)
        c.hline(3, 13, 6, R[1])
        if mat in ("steel", "bronze", "crystal", "star"):
            c.vline(8, 1, 5, R[5])
    else:
        c.box(4, 11, 11, 16, R, top=0.7, front=0.55, top_h=2)
        c.vline(7, 12, 15, R[1])
    return c


for _m in ("leather", "bronze", "steel", "crystal", "star"):
    for _s in ("head", "chest"):
        put_sprite("ov_%s_%s" % (_s, _m), overlay(_s, _m))


def _icon_any(name, fn):
    c = Canvas(16, 16, 990 + len(name))
    fn(c)
    c.outline(0.5)
    put_sprite("icon_" + name, c)


# --- işlenmiş malzemeler
for _n, _r in (("copper_ingot", "copper"), ("tin_ingot", "tin"), ("iron_ingot", "iron"), ("silver_ingot", "silver"),
               ("gold_ingot", "gold"), ("bronze_ingot", "bronze"), ("steel_ingot", "steel"), ("silver_alloy", "silver"),
               ("gold_alloy", "gold"), ("crystal_alloy", "crystal"), ("star_alloy", "star")):
    _icon_any(_n, lambda c, r=MAT_R[_r], alloy=("alloy" in _n): (ingot(c, r), c.speckle(4, 7, 11, 11, [r[5]], 4) if alloy else None))
_icon_any("stone_brick", lambda c: (c.box(2, 4, 13, 12, STONE, top=0.7, front=0.5, top_h=2), c.hline(2, 13, 8, STONE[1])))
_icon_any("polished_obsidian", lambda c: c.blob(8, 8, 5, 6, MAT_R["obsidian"], light=0.75, noise=0))
_icon_any("refined_crystal", lambda c: [c.put(x, y, MAT_R["crystal"][min(5, 2 + (x < 8) + (y < 6))])
                                       for y in range(2, 15) for x in range(16) if abs(x - 8) <= 5 - abs(y - 7) * 0.6])
_icon_any("cloth", lambda c: (c.box(2, 5, 13, 12, CLOTH, top=0.85, front=0.6, top_h=2), c.hline(2, 13, 8, CLOTH[1])))
_icon_any("hide", lambda c: (c.blob(8, 8, 6.5, 5.5, FUR_BROWN if "FUR_BROWN" in globals() else MAT_R["leather"], light=0.55),
                             c.speckle(3, 4, 13, 12, [MAT_R["leather"][4]], 6)))
_icon_any("leather", lambda c: (c.box(2, 4, 13, 12, MAT_R["leather"], top=0.75, front=0.55, top_h=1),
                                c.hline(3, 12, 7, MAT_R["leather"][1])))
_icon_any("golem_core", lambda c: (c.blob(8, 8, 6, 6, STONE, light=0.5),
                                   c.blob(8, 8, 3, 3, ramp("6a0e04", "f47018", "ffe070"), light=0.8, noise=0)))
_icon_any("venom_gland", lambda c: c.blob(8, 9, 5, 5.5, ramp("1a3a0a", "3a7a14", "7ac02a", "c0f070"), light=0.7, noise=0))
_icon_any("spider_silk", lambda c: (c.blob(8, 8, 5, 6, CLOTH, light=0.8, noise=0),
                                    [c.hline(3, 12, y, CLOTH[1]) for y in (5, 8, 11)]))
_icon_any("wyrm_scale", lambda c: [c.put(x, y, ramp("3a0a06", "a02a10", "f07a2a", "ffb060")[min(3, (16 - y) // 4)])
                                   for y in range(2, 15) for x in range(16) if abs(x - 8) <= (y - 2) * 0.5 + 1 and y < 14])
_icon_any("arrow", lambda c: (c.line(2, 13, 12, 3, WOOD[3]), c.put(13, 2, STONE[5]), c.put(12, 2, STONE[4]),
                              c.put(2, 12, CLOTH[3]), c.put(3, 14, CLOTH[3])))
_icon_any("bolt", lambda c: (c.line(3, 12, 11, 4, MAT_R["iron"][3]), c.rect(11, 2, 13, 4, MAT_R["steel"][4])))
_icon_any("gear", lambda c: ([c.put(int(8 + math.cos(k / 12 * 6.283) * 6.5), int(8 + math.sin(k / 12 * 6.283) * 6.5),
                                    MAT_R["iron"][3]) for k in range(12)],
                             c.blob(8, 8, 5, 5, MAT_R["iron"], light=0.6, noise=0), c.blob(8, 8, 1.6, 1.6, MAT_R["iron"], light=0.1, noise=0)))
_icon_any("spring", lambda c: [c.put(int(8 + math.cos(k * 0.8) * 4), 2 + k // 2, MAT_R["steel"][3 + (k % 2)]) for k in range(24)])
_icon_any("spike_trap", lambda c: _spike(c))
_icon_any("bear_trap", lambda c: _btrap(c))
_icon_any("pressure_plate", lambda c: _plate(c))
_icon_any("mech_door", lambda c: (c.box(3, 1, 12, 14, WOOD, top=0.7, front=0.5, top_h=1),
                                  c.blob(8, 8, 2.4, 2.4, MAT_R["iron"], light=0.6, noise=0)))

# --- silahlar
_mats = {"bronze": "bronze", "steel": "steel", "silver": "silver", "crystal": "crystal", "star": "star"}
for _m in _mats:
    for _w in ("sword", "war_axe", "dagger", "spear", "hammer"):
        _icon_any("%s_%s" % (_m, _w), lambda c, w=_w, m=_m: wpn(c, w, MAT_R[m],
                                                                 MAT_R["leather"] if m in ("crystal", "star") else WOOD))
_icon_any("obsidian_dagger", lambda c: wpn(c, "dagger", MAT_R["obsidian"], MAT_R["leather"]))
_icon_any("wood_bow", lambda c: wpn(c, "bow", WOOD))
_icon_any("composite_bow", lambda c: wpn(c, "bow", MAT_R["steel"], MAT_R["steel"]))
_icon_any("steel_crossbow", lambda c: wpn(c, "crossbow", MAT_R["steel"]))
_icon_any("crystal_staff", lambda c: wpn(c, "staff", MAT_R["crystal"]))
_icon_any("star_staff", lambda c: wpn(c, "staff", MAT_R["star"], MAT_R["gold"]))
_icon_any("golem_hammer", lambda c: (wpn(c, "hammer", ramp("2a2622", "403a34", "5a524a", "766c62", "948a7e", "b4aa9c")),
                                     c.put(11, 5, hexc("ffa830"))))
_icon_any("venom_dagger", lambda c: wpn(c, "dagger", ramp("1a3a0a", "3a7a14", "7ac02a", "a8e050", "c0f070", "e8ffc0"),
                                        MAT_R["silver"]))
for _m in ("bronze", "steel"):
    for _t in ("pickaxe", "axe"):
        _icon_any("%s_%s" % (_m, _t), lambda c, t=_t, m=_m: wpn(c, t, MAT_R[m]))

# --- zırhlar
for _m in ("leather", "bronze", "steel", "crystal", "star"):
    for _p in ("helmet", "chest", "gloves", "pants", "boots"):
        _icon_any("%s_%s" % (_m, _p), lambda c, p=_p, m=_m: armor_icon(c, p, MAT_R[m]))
for _n, _m in (("wood_shield", "wood"), ("bronze_shield", "bronze"), ("steel_shield", "steel"),
               ("crystal_shield", "crystal")):
    _icon_any(_n, lambda c, m=_m: armor_icon(c, "shield", MAT_R[m]))
_icon_any("wyrm_scale_chest", lambda c: armor_icon(c, "chest", ramp("3a0a06", "6a160a", "a02a10", "d04a18", "f07a2a", "ffb060")))

# --- takılar
_icon_any("copper_ring", lambda c: acc(c, "ring", MAT_R["copper"]))
_icon_any("ruby_ring", lambda c: acc(c, "ring", MAT_R["gold"], GEMS["ruby"]))
_icon_any("sapphire_ring", lambda c: acc(c, "ring", MAT_R["silver"], GEMS["sapphire"]))
_icon_any("emerald_ring", lambda c: acc(c, "ring", MAT_R["gold"], GEMS["emerald"]))
_icon_any("diamond_ring", lambda c: acc(c, "ring", MAT_R["gold"], GEMS["diamond"]))
_icon_any("amethyst_necklace", lambda c: acc(c, "neck", MAT_R["silver"], GEMS["amethyst"]))
_icon_any("explorer_amulet", lambda c: acc(c, "neck", MAT_R["gold"], GEMS["crystal"]))
_icon_any("silver_bracelet", lambda c: acc(c, "wrist", MAT_R["silver"]))
_icon_any("star_charm", lambda c: acc(c, "charm", MAT_R["star"], GEMS["star"]))
_icon_any("bone_charm", lambda c: acc(c, "charm", CLOTH))

# --- iksirler
for _n, _col in (("health_potion", ("5a0a10", "a0141c", "e8302c", "ff8a7a")),
                 ("stamina_tonic", ("6a5008", "b08a10", "f0d040", "fff0a0")),
                 ("strong_antidote", ("0a4a28", "1c9a50", "5ef09a", "c0ffe0")),
                 ("cure_potion", ("2a5a8a", "5a9ac8", "a8d8f8", "ffffff")),
                 ("warmth_potion", ("6a2a06", "c05a10", "f09030", "ffd090")),
                 ("cooling_potion", ("0a4a5a", "1c8aa0", "5ad8ec", "c8f8ff")),
                 ("ironskin_potion", ("2e2a2a", "5e5858", "9a9490", "d8d0ca")),
                 ("strength_potion", ("3a0606", "7a0c0c", "c01a1a", "ff6050")),
                 ("vision_potion", ("3a1a6a", "7a3ac8", "c88aff", "ecd8ff"))):
    _icon_any(_n, lambda c, col=_col: potion(c, col))


def write_all():
    os.makedirs(OUT, exist_ok=True)
    for name, c in SPRITES.items():
        im = c.img
        if name.startswith("ui_"):
            im = im.resize((im.size[0] * 3, im.size[1] * 3), 0)   # 9 dilim için keskin büyütme
        im.save(os.path.join(OUT, name + ".png"))
    index = {}
    blob = bytearray()
    for name, variants in TILES.items():
        index[name] = []
        for c in variants:
            index[name].append(len(blob))
            blob += bytes_bottom_up(c.img)
    with open(os.path.join(OUT, "tiles.bin"), "wb") as f:
        f.write(bytes(blob))
    with open(os.path.join(OUT, "tiles.json"), "w") as f:
        json.dump({"size": 16, "tiles": index}, f)
    print("%d sprite, %d karo türü yazıldı" % (len(SPRITES), len(TILES)))


def preview(path, scale=4):
    """Bütün sprite ve karoları büyütülmüş tek bir sayfada gösterir (kontrol için)."""
    from PIL import Image, ImageDraw
    items = list(SPRITES.items())
    cols = 10
    cell = 40 * scale // 2
    rows = (len(items) + cols - 1) // cols
    tile_rows = len(TILES)
    sheet = Image.new("RGBA", (cols * cell, rows * cell + tile_rows * 16 * scale + 20), (70, 110, 60, 255))
    for i, (name, c) in enumerate(items):
        im = c.img.resize((c.w * scale // 2 * 2 // 2 * 1, c.h * scale // 2 * 2 // 2 * 1), 0) if False else \
            c.img.resize((c.w * scale // 2, c.h * scale // 2), 0)
        x, y = (i % cols) * cell, (i // cols) * cell
        sheet.paste(im, (x + (cell - im.size[0]) // 2, y + (cell - im.size[1]) // 2), im)
    y0 = rows * cell + 10
    for r, (name, variants) in enumerate(TILES.items()):
        for v, c in enumerate(variants):
            for k in range(2):
                im = c.img.resize((16 * scale, 16 * scale), 0)
                sheet.paste(im, ((v * 2 + k) * 16 * scale, y0 + r * 16 * scale))
    sheet.save(path)


if __name__ == "__main__":
    make_tiles()
    more_tiles()
    snow_tiles()
    swamp_tiles()
    special_tiles()
    cave_tiles()
    write_all()
    if len(sys.argv) > 1:
        preview(sys.argv[1])
