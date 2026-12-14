"""Bütün oyun grafikleri açılışta kod ile (Fbo) bir kez çizilir ve doku olarak
saklanır. Harici görsel dosyası gerekmez; her kare yalnızca dokulu dikdörtgen çizilir."""

import math

from kivy.graphics import (Fbo, Color, Rectangle, Ellipse, Line, ClearColor,
                           ClearBuffers, Triangle, Scale)
from kivy.graphics.texture import Texture

from game.world import DEEP, WATER, SAND, GRASS, FOREST, ROCKY, MOUNTAIN, hash2
from game.config import CHUNK

RES = 2          # dokular dünya boyutunun 2 katı çözünürlükte çizilir
_KEEP = []       # Fbo referansları (Android'de bağlam kaybında yeniden çizim için)


def make(w, h, fn):
    fbo = Fbo(size=(w * RES, h * RES))
    with fbo:
        ClearColor(0, 0, 0, 0)
        ClearBuffers()
        Scale(RES, RES, 1)
        fn()
    fbo.draw()
    _KEEP.append(fbo)
    tex = fbo.texture
    tex.mag_filter = "linear"
    return tex


def C(r, g, b, a=1.0):
    Color(r, g, b, a)


def circle(cx, cy, r):
    Ellipse(pos=(cx - r, cy - r), size=(2 * r, 2 * r))


def oval(cx, cy, rx, ry):
    Ellipse(pos=(cx - rx, cy - ry), size=(2 * rx, 2 * ry))


# ------------------------------------------------------------------ doğa
def _tree():
    C(0, 0, 0, 0.25); oval(16, 7, 12, 5)
    C(0.36, 0.24, 0.13); Rectangle(pos=(13, 4), size=(6, 16))
    C(0.12, 0.36, 0.14); circle(16, 28, 14)
    C(0.16, 0.45, 0.17); circle(11, 31, 9); circle(21, 30, 9); circle(16, 37, 9)
    C(0.24, 0.56, 0.22); circle(13, 35, 5); circle(20, 36, 4)


def _stump():
    C(0, 0, 0, 0.2); oval(16, 12, 10, 5)
    C(0.36, 0.24, 0.13); oval(16, 15, 9, 6)
    C(0.66, 0.5, 0.32); oval(16, 17, 7, 4)
    C(0.5, 0.36, 0.22); Line(ellipse=(12, 15, 8, 4), width=0.8)


def _rock():
    C(0, 0, 0, 0.25); oval(16, 9, 13, 5)
    C(0.42, 0.42, 0.45); oval(16, 15, 13, 10)
    C(0.55, 0.55, 0.58); oval(14, 17, 10, 7)
    C(0.68, 0.68, 0.7); oval(11, 20, 5, 3)
    C(0.35, 0.35, 0.38); Line(points=[19, 12, 23, 18], width=0.8)


def _boulder():
    C(0, 0, 0, 0.28); oval(16, 7, 15, 5)
    C(0.38, 0.38, 0.41); oval(16, 16, 15, 13)
    C(0.5, 0.5, 0.53); oval(13, 19, 11, 9)
    C(0.62, 0.62, 0.65); oval(10, 23, 5, 3.5)
    C(0.3, 0.3, 0.33); Line(points=[20, 9, 24, 16, 22, 22], width=0.9)


def _pebble():
    C(0, 0, 0, 0.2); oval(15, 10, 7, 2.5)
    C(0.52, 0.52, 0.55); oval(13, 12, 5, 3.5)
    C(0.62, 0.62, 0.65); oval(19, 11, 4, 3)


def _bush(state):
    def fn():
        C(0, 0, 0, 0.2); oval(16, 9, 12, 5)
        g = 0.32 if state != "bare" else 0.26
        C(0.15, g + 0.1, 0.12); circle(10, 15, 7); circle(22, 15, 7); circle(16, 20, 8)
        C(0.2, g + 0.2, 0.16); circle(13, 19, 4); circle(20, 18, 3)
        if state == "berries":
            C(0.85, 0.12, 0.28)
            for x, y in ((9, 14), (14, 22), (20, 13), (23, 19), (17, 16)):
                circle(x, y, 2.2)
        if state == "bare":
            C(0.4, 0.3, 0.18)
            Line(points=[16, 10, 12, 20], width=0.8); Line(points=[16, 10, 21, 21], width=0.8)
    return fn


def _tall_grass():
    for x, h, c in ((8, 16, 0.55), (13, 21, 0.62), (17, 18, 0.5), (22, 15, 0.58), (25, 12, 0.52)):
        C(0.2, c, 0.18)
        Triangle(points=[x - 2.5, 6, x + 2.5, 6, x + 1, 6 + h])


def _mushroom():
    C(0, 0, 0, 0.2); oval(16, 9, 7, 3)
    C(0.92, 0.88, 0.78); Rectangle(pos=(14, 8), size=(4, 8))
    C(0.55, 0.38, 0.22); oval(16, 17, 8, 5)
    C(0.68, 0.5, 0.32); oval(14, 19, 4, 2)


def _toxic_mushroom():
    C(0, 0, 0, 0.2); oval(16, 9, 7, 3)
    C(0.92, 0.88, 0.78); Rectangle(pos=(14, 8), size=(4, 8))
    C(0.85, 0.12, 0.1); oval(16, 17, 8, 5)
    C(0.98, 0.96, 0.9); circle(12, 18, 1.4); circle(17, 20, 1.2); circle(20, 17, 1.1)


# ------------------------------------------------------------------ yapılar
def _campfire(lit):
    def fn():
        C(0.45, 0.45, 0.47)
        for i in range(8):
            a = i / 8 * math.tau
            circle(16 + math.cos(a) * 10, 14 + math.sin(a) * 7, 3)
        C(0.38, 0.25, 0.13)
        Line(points=[9, 11, 23, 17], width=2); Line(points=[9, 17, 23, 11], width=2)
        if lit:
            C(1.0, 0.45, 0.05); Triangle(points=[9, 13, 23, 13, 16, 32])
            C(1.0, 0.75, 0.15); Triangle(points=[11, 13, 21, 13, 16, 26])
            C(1.0, 0.95, 0.6); Triangle(points=[13, 13, 19, 13, 16, 20])
    return fn


def _floor():
    C(0.62, 0.46, 0.28); Rectangle(pos=(0, 0), size=(32, 32))
    C(0.5, 0.36, 0.21)
    for y in (8, 16, 24):
        Line(points=[0, y, 32, y], width=0.7)
    for x, y in ((12, 0), (24, 8), (6, 16), (20, 24)):
        Line(points=[x, y, x, y + 8], width=0.6)
    Line(rectangle=(0.3, 0.3, 31.4, 31.4), width=0.6)


def _floor_inner():
    C(0.62, 0.46, 0.28); Rectangle(pos=(0, 0), size=(32, 32))
    C(0.5, 0.36, 0.21)
    for y in (0, 8, 16, 24):
        Line(points=[0, y, 32, y], width=0.7)
    for x, y in ((12, 0), (24, 8), (6, 16), (20, 24)):
        Line(points=[x, y, x, y + 8], width=0.6)


def _wall():
    C(0.28, 0.18, 0.1); Rectangle(pos=(0, 0), size=(32, 40))
    C(0.48, 0.32, 0.18); Rectangle(pos=(1, 10), size=(30, 29))
    C(0.6, 0.42, 0.24); Rectangle(pos=(1, 28), size=(30, 11))
    C(0.36, 0.23, 0.12)
    for x in (8, 16, 24):
        Line(points=[x, 10, x, 28], width=0.7)
    Line(points=[1, 28, 31, 28], width=0.8)


def _door(open_):
    def fn():
        C(0.28, 0.18, 0.1); Rectangle(pos=(0, 0), size=(4, 40)); Rectangle(pos=(28, 0), size=(4, 40))
        C(0.6, 0.42, 0.24); Rectangle(pos=(0, 34), size=(32, 6))
        if open_:
            C(0.42, 0.28, 0.15); Rectangle(pos=(4, 4), size=(5, 30))
        else:
            C(0.5, 0.34, 0.19); Rectangle(pos=(4, 2), size=(24, 32))
            C(0.38, 0.25, 0.13)
            Line(points=[10, 2, 10, 34], width=0.7); Line(points=[16, 2, 16, 34], width=0.7)
            Line(points=[22, 2, 22, 34], width=0.7)
            C(0.85, 0.75, 0.3); circle(24, 18, 1.6)
    return fn


def _chest():
    C(0, 0, 0, 0.25); oval(16, 6, 14, 4)
    C(0.42, 0.27, 0.13); Rectangle(pos=(4, 5), size=(24, 16))
    C(0.55, 0.36, 0.18); Rectangle(pos=(4, 18), size=(24, 8))
    C(0.3, 0.3, 0.32); Rectangle(pos=(4, 17), size=(24, 2))
    Rectangle(pos=(6, 5), size=(2, 21)); Rectangle(pos=(24, 5), size=(2, 21))
    C(0.9, 0.78, 0.3); Rectangle(pos=(14, 14), size=(4, 5))


def _workbench():
    C(0, 0, 0, 0.25); oval(16, 5, 15, 4)
    C(0.36, 0.23, 0.12)
    Rectangle(pos=(3, 3), size=(3, 14)); Rectangle(pos=(26, 3), size=(3, 14))
    C(0.62, 0.45, 0.26); Rectangle(pos=(1, 15), size=(30, 9))
    C(0.72, 0.55, 0.33); Rectangle(pos=(1, 21), size=(30, 3))
    C(0.6, 0.6, 0.64); Rectangle(pos=(6, 24), size=(9, 2))       # testere
    C(0.45, 0.3, 0.15); Rectangle(pos=(19, 24), size=(2, 6))      # çekiç sapı
    C(0.55, 0.55, 0.6); Rectangle(pos=(16, 29), size=(8, 3))


def _bowl(full):
    def fn():
        C(0.5, 0.33, 0.17); oval(16, 13, 12, 7)
        C(0.62, 0.43, 0.23); oval(16, 17, 12, 5)
        C(*((0.3, 0.55, 0.9) if full else (0.4, 0.26, 0.13))); oval(16, 17, 9.5, 3.5)
    return fn


def _wall_h():
    C(0.28, 0.18, 0.1); Rectangle(pos=(0, 6), size=(32, 26))
    C(0.48, 0.32, 0.18); Rectangle(pos=(0, 8), size=(32, 16))
    C(0.62, 0.44, 0.25); Rectangle(pos=(0, 24), size=(32, 10))
    C(0.36, 0.23, 0.12)
    for x in (8, 16, 24):
        Line(points=[x, 8, x, 24], width=0.7)
    Line(points=[0, 24, 32, 24], width=0.8)


def _wall_v():
    C(0.28, 0.18, 0.1); Rectangle(pos=(9, 0), size=(14, 40))
    C(0.62, 0.44, 0.25); Rectangle(pos=(10, 6), size=(12, 34))
    C(0.48, 0.32, 0.18); Rectangle(pos=(10, 0), size=(12, 8))
    C(0.4, 0.27, 0.14)
    for y in (14, 22, 30):
        Line(points=[10, y, 22, y], width=0.6)


def _door_v(open_):
    def fn():
        C(0.28, 0.18, 0.1); Rectangle(pos=(10, 0), size=(12, 4)); Rectangle(pos=(10, 30), size=(12, 10))
        if open_:
            C(0.42, 0.28, 0.15); Rectangle(pos=(10, 4), size=(26, 4))
        else:
            C(0.5, 0.34, 0.19); Rectangle(pos=(12, 4), size=(8, 26))
            C(0.85, 0.75, 0.3); circle(16, 17, 1.5)
    return fn


def _roof():
    C(0.5, 0.22, 0.14); Rectangle(pos=(0, 0), size=(32, 32))
    C(0.62, 0.3, 0.18)
    for y in range(0, 32, 8):
        Rectangle(pos=(0, y + 4), size=(32, 4))
    C(0.4, 0.17, 0.1)
    for y in range(0, 32, 8):
        Line(points=[0, y, 32, y], width=0.8)


def _bed(rot):
    def fn():
        C(0, 0, 0, 0.25); oval(16, 4, 15, 3)
        if rot == 0:
            C(0.42, 0.27, 0.14); Rectangle(pos=(1, 4), size=(30, 22))
            C(0.85, 0.85, 0.82); Rectangle(pos=(3, 8), size=(26, 16))
            C(0.3, 0.45, 0.7); Rectangle(pos=(11, 8), size=(18, 16))
            C(0.95, 0.95, 0.93); Rectangle(pos=(3, 11), size=(7, 10))
        else:
            C(0.42, 0.27, 0.14); Rectangle(pos=(5, 1), size=(22, 30))
            C(0.85, 0.85, 0.82); Rectangle(pos=(7, 3), size=(18, 26))
            C(0.3, 0.45, 0.7); Rectangle(pos=(7, 3), size=(18, 17))
            C(0.95, 0.95, 0.93); Rectangle(pos=(9, 21), size=(14, 6))
    return fn


def _table():
    C(0, 0, 0, 0.25); oval(16, 5, 14, 3.5)
    C(0.38, 0.24, 0.12)
    for x in (4, 25):
        Rectangle(pos=(x, 3), size=(3, 12))
    C(0.6, 0.42, 0.24); Rectangle(pos=(1, 13), size=(30, 13))
    C(0.7, 0.52, 0.31); Rectangle(pos=(1, 22), size=(30, 4))


def _chair():
    C(0, 0, 0, 0.2); oval(16, 6, 9, 3)
    C(0.38, 0.24, 0.12)
    for x in (9, 21):
        Rectangle(pos=(x, 4), size=(2, 9))
    C(0.58, 0.4, 0.22); Rectangle(pos=(8, 12), size=(16, 5))
    C(0.5, 0.33, 0.18); Rectangle(pos=(8, 17), size=(16, 11))
    C(0.4, 0.26, 0.13); Line(points=[8, 23, 24, 23], width=0.7)


def _shelf():
    C(0, 0, 0, 0.2); oval(16, 4, 14, 3)
    C(0.36, 0.23, 0.12); Rectangle(pos=(2, 3), size=(3, 28)); Rectangle(pos=(27, 3), size=(3, 28))
    C(0.6, 0.42, 0.24)
    for y in (4, 14, 24):
        Rectangle(pos=(2, y), size=(28, 3))
    C(0.75, 0.3, 0.25); Rectangle(pos=(7, 17), size=(5, 7))
    C(0.5, 0.5, 0.55); Rectangle(pos=(14, 7), size=(7, 7))


def _lamp():
    C(0, 0, 0, 0.25); oval(16, 4, 7, 2.5)
    C(0.45, 0.45, 0.48); Rectangle(pos=(12, 2), size=(8, 4))
    C(0.38, 0.25, 0.13); Rectangle(pos=(14.5, 4), size=(3, 24))
    C(1.0, 0.85, 0.4); Rectangle(pos=(11, 27), size=(10, 9))
    C(0.3, 0.3, 0.32); Rectangle(pos=(10, 36), size=(12, 2)); Rectangle(pos=(10, 26), size=(12, 1.5))
    Line(rectangle=(11, 27, 10, 9), width=0.7)


# ------------------------------------------------------------------ karakterler
def _player(direction, frame):
    def fn():
        C(0, 0, 0, 0.25); oval(16, 5, 9, 3.5)
        leg = 2.5 if frame else -2.5
        C(0.25, 0.22, 0.35)
        if direction in ("left", "right"):
            Rectangle(pos=(12 + leg, 3), size=(3.5, 9)); Rectangle(pos=(16.5 - leg, 3), size=(3.5, 9))
        else:
            Rectangle(pos=(11.5, 3 + max(0, leg)), size=(3.5, 9)); Rectangle(pos=(17, 3 + max(0, -leg)), size=(3.5, 9))
        C(0.2, 0.5, 0.42); Rectangle(pos=(9.5, 10), size=(13, 11))      # gömlek
        C(0.15, 0.4, 0.33); Rectangle(pos=(9.5, 10), size=(13, 2))
        C(0.93, 0.76, 0.6)                                                # kollar
        arm = 2 if frame else -2
        Rectangle(pos=(7, 12 + arm), size=(3, 7)); Rectangle(pos=(22, 12 - arm), size=(3, 7))
        circle(16, 25, 6.5)                                               # baş
        C(0.35, 0.22, 0.12)                                               # saç
        if direction == "up":
            circle(16, 25.5, 6.5)
        else:
            oval(16, 29, 6.5, 3.2)
        C(0.1, 0.1, 0.12)
        if direction == "down":
            circle(13.5, 24.5, 1); circle(18.5, 24.5, 1)
        elif direction == "left":
            circle(12.5, 24.5, 1)
        elif direction == "right":
            circle(19.5, 24.5, 1)
    return fn


def _animal(kind, frame):
    """Sağa bakan çizim; sola bakış doku koordinatı çevrilerek elde edilir."""
    def fn():
        leg = 2 if frame else -2
        if kind == "rabbit":
            C(0, 0, 0, 0.2); oval(16, 6, 7, 2.5)
            C(0.62, 0.55, 0.47)
            oval(14, 11, 7, 5); circle(21, 14, 4)
            Rectangle(pos=(10 + leg, 6), size=(2, 3)); Rectangle(pos=(17 - leg, 6), size=(2, 3))
            C(0.7, 0.62, 0.54); oval(19, 21, 1.5, 4.5); oval(22, 21, 1.5, 4.5)
            C(0.95, 0.95, 0.95); circle(7.5, 12, 2.2)
            C(0.1, 0.1, 0.1); circle(22.5, 15, 0.9)
        elif kind == "deer":
            C(0, 0, 0, 0.2); oval(16, 4, 12, 3)
            C(0.55, 0.36, 0.2)
            for x in (8, 12, 20, 24):
                Rectangle(pos=(x + (leg if x in (8, 20) else -leg) * 0.6, 3), size=(2, 9))
            oval(16, 14, 11, 5.5)
            Rectangle(pos=(23, 14), size=(4, 8)); oval(28, 22, 4, 3)
            C(0.92, 0.86, 0.76); circle(11, 15, 1.2); circle(15, 16, 1.2); circle(19, 15, 1.2)
            C(0.4, 0.28, 0.16)
            Line(points=[26, 24, 24, 31, 22, 33], width=0.8); Line(points=[28, 24, 29, 31, 32, 33], width=0.8)
            Line(points=[24, 29, 21, 30], width=0.7)
            C(0.1, 0.1, 0.1); circle(29.5, 23, 0.8)
        elif kind == "fox":
            C(0, 0, 0, 0.2); oval(16, 5, 10, 2.5)
            C(0.88, 0.45, 0.12)
            for x in (10, 13, 19, 22):
                Rectangle(pos=(x + (leg if x in (10, 19) else -leg) * 0.6, 4), size=(2, 6))
            oval(16, 12, 8, 4.5); circle(25, 15, 4.5)
            Triangle(points=[22, 18, 25, 18, 23, 23]); Triangle(points=[25, 18, 28, 18, 27, 23])
            oval(6, 13, 6, 3.5)
            C(0.98, 0.95, 0.9); circle(2, 13, 2.5); oval(27, 13.5, 2.5, 1.5)
            C(0.1, 0.1, 0.1); circle(26.5, 16, 0.8); circle(29.5, 14, 0.8)
        elif kind == "wolf":
            C(0, 0, 0, 0.25); oval(16, 4, 13, 3)
            C(0.38, 0.38, 0.42)
            for x in (8, 11, 20, 23):
                Rectangle(pos=(x + (leg if x in (8, 20) else -leg) * 0.6, 3), size=(2.5, 9))
            oval(16, 13, 11, 6)
            C(0.48, 0.48, 0.52); oval(15, 15, 8, 3)
            C(0.38, 0.38, 0.42)
            circle(27, 17, 5); oval(31, 15.5, 3, 2)
            Triangle(points=[23, 20, 26, 20, 24, 26]); Triangle(points=[27, 20, 30, 20, 29, 26])
            oval(4, 15, 5, 2.5)
            C(0.95, 0.8, 0.2); circle(28.5, 18.5, 1)
            C(0.1, 0.1, 0.1); circle(33, 16, 0.9)
    return fn


# ------------------------------------------------------------------ eşya ikonları
def _icon(item_id):
    def fn():
        if item_id == "wood":
            C(0.45, 0.3, 0.16); Rectangle(pos=(5, 8), size=(22, 7)); Rectangle(pos=(7, 17), size=(20, 7))
            C(0.7, 0.55, 0.35); oval(5, 11.5, 2.5, 3.5); oval(7, 20.5, 2.5, 3.5)
        elif item_id == "stone":
            C(0.5, 0.5, 0.53); oval(13, 13, 9, 7); C(0.62, 0.62, 0.65); oval(20, 18, 7, 6)
        elif item_id == "fiber":
            C(0.45, 0.7, 0.3)
            for x in (10, 14, 18, 22):
                Line(points=[x, 5, x + 2, 27], width=1.2)
            C(0.7, 0.55, 0.3); Rectangle(pos=(9, 14), size=(16, 3))
        elif item_id == "berry":
            C(0.2, 0.5, 0.2); oval(16, 22, 6, 3)
            C(0.85, 0.12, 0.28); circle(12, 13, 5); circle(20, 13, 5); circle(16, 19, 4.5)
        elif item_id == "mushroom":
            _mushroom()
        elif item_id in ("raw_meat", "cooked_meat"):
            C(*((0.85, 0.3, 0.35) if item_id == "raw_meat" else (0.55, 0.3, 0.15)))
            oval(14, 16, 10, 8)
            C(0.95, 0.92, 0.85); Rectangle(pos=(22, 13), size=(7, 4)); circle(29, 17, 2.5); circle(29, 13, 2.5)
        elif item_id in ("axe", "pickaxe", "club", "spear"):
            C(0.5, 0.33, 0.17); Line(points=[7, 5, 25, 27], width=1.8)
            if item_id == "axe":
                C(0.6, 0.6, 0.64); Triangle(points=[19, 20, 27, 26, 25, 14])
            elif item_id == "pickaxe":
                C(0.6, 0.6, 0.64); Line(points=[14, 28, 22, 26, 30, 18], width=2)
            elif item_id == "club":
                C(0.45, 0.3, 0.15); oval(23, 24, 5, 5)
            else:
                C(0.6, 0.6, 0.64); Triangle(points=[23, 25, 28, 30, 27, 23])
        elif item_id == "campfire":
            _campfire(True)()
        elif item_id == "wood_floor":
            _floor()
        elif item_id == "wood_wall":
            Scale(1, 0.8, 1); _wall()
        elif item_id == "wood_door":
            Scale(1, 0.8, 1); _door(False)()
        elif item_id == "chest":
            _chest()
        elif item_id == "workbench":
            _workbench()
        elif item_id == "wood_roof":
            _roof()
        elif item_id == "bed":
            _bed(0)()
        elif item_id == "table":
            _table()
        elif item_id == "chair":
            _chair()
        elif item_id == "shelf":
            _shelf()
        elif item_id == "lamp":
            Scale(0.85, 0.85, 1); _lamp()
        elif item_id == "wooden_bowl":
            _bowl(False)()
        elif item_id == "bowl_water":
            _bowl(True)()
        elif item_id == "toxic_mushroom":
            _toxic_mushroom()
        elif item_id == "boiled_water":
            _bowl(True)()
            C(1, 1, 1, 0.7)
            for x in (11, 16, 21):
                Line(bezier=[x, 22, x - 2, 25, x + 2, 28, x, 31], width=1)
        elif item_id == "bandage":
            C(0.95, 0.93, 0.88); oval(16, 16, 10, 7)
            C(0.85, 0.82, 0.76); oval(16, 16, 4, 3)
            C(0.95, 0.93, 0.88); Rectangle(pos=(16, 9), size=(12, 5))
        elif item_id == "herbal_remedy":
            C(0.5, 0.35, 0.2); oval(16, 12, 9, 7)
            C(0.35, 0.65, 0.3); oval(16, 16, 8, 4)
            C(0.25, 0.55, 0.2); Triangle(points=[12, 18, 16, 28, 18, 18]); Triangle(points=[17, 18, 22, 26, 21, 17])
        elif item_id == "medicine":
            C(0.85, 0.85, 0.9); Rectangle(pos=(10, 5), size=(12, 20))
            C(0.4, 0.3, 0.2); Rectangle(pos=(11, 25), size=(10, 4))
            C(0.85, 0.15, 0.15); Rectangle(pos=(14, 9), size=(4, 12)); Rectangle(pos=(10, 13), size=(12, 4))
        elif item_id == "antidote":
            C(0.3, 0.6, 0.85); oval(16, 12, 8, 8)
            C(0.85, 0.85, 0.9); Rectangle(pos=(13, 19), size=(6, 8))
            C(0.4, 0.3, 0.2); Rectangle(pos=(12, 26), size=(8, 3))
        elif item_id == "rope":
            C(0.7, 0.58, 0.35)
            for i in range(3):
                Line(ellipse=(6 + i * 2, 8 + i * 2, 20 - i * 4, 16 - i * 4), width=1.6)
            Line(points=[22, 12, 28, 6], width=1.6)
    return fn


# ------------------------------------------------------------------ arazi
TILE_COLORS = {
    DEEP: (34, 74, 120), WATER: (54, 110, 160), SAND: (206, 190, 138),
    GRASS: (98, 156, 70), FOREST: (64, 118, 52), ROCKY: (120, 128, 98),
    MOUNTAIN: (92, 90, 96),
}
PX = 4  # karo başına doku pikseli


_VARIANTS = None


def _variants():
    global _VARIANTS
    if _VARIANTS is None:
        _VARIANTS = {}
        for t, (r, g, b) in TILE_COLORS.items():
            vs = []
            for v in range(4):
                rows = []
                for py in range(PX):
                    row = bytearray()
                    for px in range(PX):
                        n = hash2(t * 31 + v, px, py)
                        k = int((n - 0.5) * (18 if t not in (DEEP, WATER) else 8))
                        if t == MOUNTAIN and (px + py + v) % 3 == 0:
                            k += 22          # zirve dokusu
                        row += bytes((max(0, min(255, r + k)), max(0, min(255, g + k)),
                                      max(0, min(255, b + k)), 255))
                    rows.append(bytes(row))
                vs.append(rows)
            _VARIANTS[t] = vs
    return _VARIANTS


def build_chunk_texture(world, cx, cy):
    """Bir chunk'ın arazisini 64×64 dokuya çizer (chunk yüklenince bir kez)."""
    var = _variants()
    tiles = world.chunks.get((cx, cy))
    x0, y0 = cx * CHUNK, cy * CHUNK
    buf = bytearray()
    for ly in range(CHUNK):
        if tiles is not None:
            row_t = tiles[ly * CHUNK:(ly + 1) * CHUNK]
        else:
            row_t = [world.tile_at(x0 + lx, y0 + ly) for lx in range(CHUNK)]
        sel = [var[row_t[lx]][int(hash2(7, x0 + lx, y0 + ly) * 4) % 4] for lx in range(CHUNK)]
        for py in range(PX):
            buf += b"".join(s_[py] for s_ in sel)
    tex = Texture.create(size=(CHUNK * PX, CHUNK * PX), colorfmt="rgba")
    tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    tex.mag_filter = "nearest"
    tex.min_filter = "linear"
    return tex


class Sprites:
    def __init__(self):
        self.tex = {}
        s = self.tex
        s["tree"] = make(32, 48, _tree)
        s["stump"] = make(32, 32, _stump)
        s["rock"] = make(32, 32, _rock)
        s["boulder"] = make(32, 32, _boulder)
        s["pebble"] = make(32, 32, _pebble)
        for st in ("berries", "picked", "bare"):
            s["bush_" + st] = make(32, 32, _bush(st))
        s["tall_grass"] = make(32, 32, _tall_grass)
        s["mushroom"] = make(32, 32, _mushroom)
        s["mushroom_toxic"] = make(32, 32, _toxic_mushroom)
        s["campfire"] = make(32, 32, _campfire(False))
        s["campfire_lit"] = make(32, 32, _campfire(True))
        s["wood_floor"] = make(32, 32, _floor)
        s["floor_inner"] = make(32, 32, _floor_inner)
        s["wood_wall"] = make(32, 40, _wall)
        s["wood_door"] = make(32, 40, _door(False))
        s["wood_door_open"] = make(32, 40, _door(True))
        s["chest"] = make(32, 32, _chest)
        s["workbench"] = make(32, 32, _workbench)
        s["wall_h"] = make(32, 40, _wall_h)
        s["wall_v"] = make(32, 40, _wall_v)
        s["wood_door_v"] = make(32, 40, _door_v(False))
        s["wood_door_v_open"] = make(32, 40, _door_v(True))
        s["wood_roof"] = make(32, 32, _roof)
        s["bed"] = make(32, 32, _bed(0))
        s["bed_v"] = make(32, 32, _bed(1))
        s["table"] = make(32, 32, _table)
        s["chair"] = make(32, 32, _chair)
        s["shelf"] = make(32, 32, _shelf)
        s["lamp"] = make(32, 40, _lamp)
        for d in ("up", "down", "left", "right"):
            for f in (0, 1):
                s["player_%s_%d" % (d, f)] = make(32, 36, _player(d, f))
        for k in ("rabbit", "deer", "fox", "wolf"):
            for f in (0, 1):
                s["%s_%d" % (k, f)] = make(36, 36, _animal(k, f))
        self.icons = {}
        from game.items import ITEMS
        for item_id in ITEMS:
            self.icons[item_id] = make(32, 32, _icon(item_id))
        self.shadow = make(14, 5, lambda: (C(0, 0, 0, 0.3), oval(7, 2.5, 7, 2.5)))
        self.white = Texture.create(size=(1, 1))
        self.white.blit_buffer(b"\xff\xff\xff\xff", colorfmt="rgba", bufferfmt="ubyte")

    def obj_texture(self, obj):
        k = obj["kind"]
        if k == "bush":
            return self.tex["bush_" + (obj["state"] or "berries")]
        if k == "mushroom" and obj["data"].get("toxic"):
            return self.tex["mushroom_toxic"]
        if k == "campfire":
            return self.tex["campfire_lit" if obj["state"] == "lit" else "campfire"]
        if k == "wood_door":
            v = "_v" if obj.get("_vert") else ""
            return self.tex["wood_door%s%s" % (v, "_open" if obj["state"] == "open" else "")]
        if k == "bed":
            return self.tex["bed_v" if obj.get("rot") else "bed"]
        return self.tex[k]
