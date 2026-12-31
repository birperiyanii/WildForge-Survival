"""1.0.0.4.4 çocuk köylülerin çizimi: 24 biyom x kız/erkek x 3 görünüş (assets/kids44, tools/make_v1044_kids.py)."""
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "kids44")
_IDX, _SHEET, _REG = {}, {}, {}


def _tex(name):
    if name not in _SHEET:
        p, t = os.path.join(ROOT, name + ".png"), None
        if os.path.exists(p):
            from kivy.core.image import Image as CI
            t = CI(p, mipmap=False, nocache=True).texture
            t.mag_filter = t.min_filter = "nearest"
        _SHEET[name] = t
    return _SHEET[name]


def look(biome, girl, k, d="down", f=0):
    """-> (doku, ayna)"""
    if not _IDX:
        with open(os.path.join(ROOT, "index.json")) as fh:
            _IDX.update(json.load(fh))
    flip = d == "left"
    d = "right" if flip else d if d in _IDX["dirs"] else "down"
    key = (biome, bool(girl), k, d, f % 3)
    t = _REG.get(key)
    if t is None:
        s = _tex(biome) or _tex("green_forest")
        w, h = _IDX["w"], _IDX["h"]
        r = _IDX["dirs"].index(d) * 3 + f % 3
        t = _REG[key] = s.get_region((bool(girl) * _IDX["looks"] + k) * w, s.height - (r + 1) * h, w, h)
    return t, flip


def put_all(rd, out, x0, y0, x1, y1):
    from game.v1044.kids44 import balls
    g = rd.game
    for k in g.kids44:
        if not k.inside and x0 < k.x < x1 and y0 < k.y < y1:
            out.append((k.y - 10, 10, (draw, k)))
    for b in balls(g):
        if x0 < b[0] < x1 and y0 < b[1] < y1:
            out.append((b[1] - 6, 10, (draw_ball, b)))


def draw(rd, pool, k):
    from .v1043_npcs import biome_of
    t, flip = look(biome_of(rd.game, k), k.d["female"], k.look, k.dir, (1 + int(k.anim) % 2) if k.moving else 0)
    hop = 2 if k.moving and int(k.anim * 2) % 2 else 0
    rd._put(pool, t, k.x, k.y - 12 + hop, (1, 1, 1, 1), flip)
    p = rd.game.player
    if (k.x - p.x) ** 2 + (k.y - p.y) ** 2 < 140 * 140:
        rd._tag(pool, k.x, k.y + 36, k.name, (1, 0.92, 0.6, 1), stack=True)
    if k.bubble_t > 0 and k.bubble:
        from .i18n import t as tr
        bt = rd._text_tex(tr(k.bubble), 12, (1, 1, 1, 1))
        pool.draw(rd.sprites.white, k.x - bt.width / 4 - 4, k.y + 49, bt.width / 2 + 8, bt.height / 2 + 4, (0.1, 0.08, 0.06, 0.8))
        pool.draw(bt, k.x - bt.width / 4, k.y + 51, bt.width / 2, bt.height / 2)


def draw_ball(rd, pool, b):
    t = _tex("ball")
    if t is not None:
        z = b[4]
        up = 26 * z * (1 - z) * 2
        pool.draw(rd.sprites.white, b[0] - 5, b[1] - 9, 10, 3, (0, 0, 0, 0.22))
        pool.draw(t, b[0] - 9, b[1] - 8 + up, 18, 18)
