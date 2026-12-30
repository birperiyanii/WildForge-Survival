"""1.0.0.4.3 mekanizmaların dünya üstündeki çizimleri: bağ çizgileri, ışın, fıskiye damlaları, fırlayan oyuncu."""
import math

from game.config import TILE
from game.v1043 import mech43 as M
from game.v1043.mech_data import DIRV

PIPE = ("water_pump", "water_tap", "sprinkler43")


def pipe_mask(w, tx, ty):
    m = 0
    for b, (dx, dy) in ((1, (-1, 0)), (2, (1, 0)), (4, (0, -1)), (8, (0, 1))):
        f, o = w.floor_at(tx + dx, ty + dy), w.obj_at(tx + dx, ty + dy)
        if (f is not None and f["kind"] == "water_pipe") or (o is not None and o["kind"] in PIPE):
            m |= b
    return m


def _mid(o):
    return (o["tx"] + .5) * TILE, (o["ty"] + .5) * TILE


def _line(op, white, a, b, col, th=3):
    """Köşeli bağ çizgisi: önce yatay, sonra dikey."""
    (x0, y0), (x1, y1) = a, b
    op.draw(white, min(x0, x1), y0 - th / 2, abs(x1 - x0) + th / 2, th, col)
    op.draw(white, x1 - th / 2, min(y0, y1), th, abs(y1 - y0), col)


def draw_over(r, op):
    g, w = r.game, r.game.world
    white = r.sprites.white
    hold = g.selected_item() == "link_tool" if g.player is not None and not g.dead else False
    x0, y0, x1, y1 = r.cam_x - 40, r.cam_y - 40, r.cam_x + r.view_w + 40 if hasattr(r, "view_w") else r.cam_x + 4000, r.cam_y + 4000
    t = g.play_time
    c = g.__dict__.get("_mech43")
    devs = c["devs"] if c is not None and c["w"] is w else (
        [o for o in w.objects.values() if o["kind"] in M.KINDS] if hold else ())
    for o in devs:
        k, d = o["kind"], o["data"]
        cx, cy = _mid(o)
        if not (x0 < cx < x1 and y0 < cy < y1):
            continue
        if k == "beam_sensor":
            col = (0.6, 1.0, 0.4, 0.5) if d.get("on") else (1.0, 0.3, 0.35, 0.38 + 0.1 * math.sin(t * 6))
            for tx, ty in M.beam(w, o):
                op.draw(white, tx * TILE + 6, (ty + .5) * TILE - 1, TILE - 12, 2, col) if _horiz(o, tx, ty, w) else \
                    op.draw(white, (tx + .5) * TILE - 1, ty * TILE + 6, 2, TILE - 12, col)
        elif k == "sprinkler43" and 0 <= t - d.get("sw", -9) < 1.6:
            q = t - d["sw"]
            for i in range(10):
                a = i * 0.628 + q * 2
                rr = 12 + q * 42
                op.draw(white, cx + math.cos(a) * rr, cy + math.sin(a) * rr * 0.8 + 12, 4, 4, (0.5, 0.8, 1.0, max(0.0, 0.9 - q * 0.5)))
        elif k == "silver_bell" and 0 <= t - d.get("sw", -9) < 0.8:
            q = t - d["sw"]
            op.draw(white, cx - 20 - q * 14, cy + 20, 3, 10, (1, 1, 0.8, 0.9 - q))
            op.draw(white, cx + 18 + q * 14, cy + 20, 3, 10, (1, 1, 0.8, 0.9 - q))
        if hold:
            for i in d.get("ln") or ():
                b = w.objects.get(i)
                if b is not None:
                    on = d.get("on")
                    _line(op, white, (cx, cy), _mid(b), (0.4, 1.0, 0.5, 0.95) if on else (1.0, 0.75, 0.35, 0.85))
                    bx, by = _mid(b)
                    op.draw(white, bx - 4, by - 4, 8, 8, (0.4, 1.0, 0.5, 1) if on else (1.0, 0.75, 0.35, 1))
            if o["id"] == getattr(g.player, "link43", None):
                a = 0.35 + 0.2 * math.sin(t * 6)
                op.draw(white, o["tx"] * TILE, o["ty"] * TILE, TILE, TILE, (0.4, 0.8, 1.0, a))
    if getattr(r, "link44", None):                 # 1.0.0.4.4: dokunarak bağlama
        from .v1044_dev import draw_link
        draw_link(r, op, r.link44)


def _horiz(o, tx, ty, w):
    """Işın bu karoda yatay mı: komşu karoların sırasından."""
    b = M.beam(w, o)
    i = b.index((tx, ty))
    px, py = b[i - 1] if i else (o["tx"], o["ty"])
    return py == ty and px != tx or (i == 0 and DIRV[o["data"].get("d", "right")][0] != 0)
