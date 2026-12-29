"""1.0.0.4.3 Yapı Planı (kullanıcı 2026-12-28 00:25: "İkisi de"): kurulan yapı alan seçilip kaydedilir, malzeme yetince başka
yere tek seferde kurulur. Planlar dünyanın kaydındadır ve iki oyuncu ortak kullanır. Saf Python."""

import math

from ..config import TILE
from ..items import ITEMS
from ..net import sync43

SIDE = 16                          # en çok 16×16 karo
MAX_PLANS = 12
REACH = 14                         # karo: kaydedilecek ya da kurulacak alan bu uzaklıkta olmalı
ORDER = {"wood_floor": 0, "wood_roof": 9}


def clip_rect(a, b, n=SIDE):
    from ..v1039.build_area import area_rect
    return area_rect(a, b, n)


def capture(g, x0, y0, x1, y1):
    """Alandaki inşa parçaları: [dx, dy, parça, malzeme, yön, kenar]."""
    from ..game_state import BUILD_PIECES
    w = g.world
    out = []
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            for o in (w.floor_at(x, y), w.obj_at(x, y), w.roof_at(x, y)):
                if o is None or o["kind"] not in BUILD_PIECES or (o["tx"], o["ty"]) != (x, y):
                    continue
                d = o.get("data") or {}
                side = d.get("side") if o["kind"] == "wood_wall" else None
                kind, rot = o["kind"], int(o.get("rot", 0) or 0)
                if kind == "wood_wall" and d.get("v"):            # Köşe Duvar çizimini ve yerini korur
                    from .walls43 import CORNER, CORNERS
                    if d["v"] in CORNERS:
                        kind, rot = CORNER, CORNERS.index(d["v"])
                    side = "j" + "".join(d["j"])
                out.append([x - x0, y - y0, kind, d.get("wood"), rot, side])
    return out


def part_needs(g, piece, mat):
    r = g.recipe_by_id.get(piece)
    if r is None:
        return {piece: 1}
    need = {k: -(-v // r["n"]) for k, v in r["needs"].items()}
    if mat and "wood" in need:
        need[mat] = need.pop("wood")
    return need


def needs(g, plan):
    out = {}
    for _dx, _dy, piece, mat, _r, _s in plan["parts"]:
        for k, v in part_needs(g, piece, mat).items():
            out[k] = out.get(k, 0) + v
    return out


def lacking(g, plan):
    """{eşya: eksik adet}; boşsa malzeme yeter."""
    if g.rules.get("creative"):
        return {}
    out = {}
    group = 0
    nd = needs(g, plan)
    for k, v in nd.items():
        have = g.inventory.count(k)
        if k == "wood":
            group = v
            continue
        if have < v:
            out[k] = v - have
    if group:                                       # "herhangi bir odun": belirli odunlara ayrılandan artan sayılır
        from ..woods import WOOD_GROUP
        have = sum(max(0, sum(s[1] for s in g.inventory.slots if s and s[0] == w) - (nd.get(w, 0) if w != "wood" else 0))
                   for w in WOOD_GROUP)
        if have < group:
            out["wood"] = group - have
    return out


def cells(g, plan, tx, ty):
    """Kurulacak parçalar ve uygunlukları: [(x, y, parça, malzeme, yön, uygun)]; (tx, ty) planın sol alt karosu."""
    out = []
    for dx, dy, piece, mat, rot, _s in plan["parts"]:
        x, y = tx + dx, ty + dy
        kind = ITEMS[piece]["place"]
        out.append((x, y, piece, mat, rot, bool(g._placement_ok(kind, x, y) or g._wall_join_ok(kind, x, y, rot))))
    return out


def _near(g, x0, y0, x1, y1):
    px, py = g.player.x / TILE, g.player.y / TILE
    dx = max(x0 - px, 0, px - x1 - 1)
    dy = max(y0 - py, 0, py - y1 - 1)
    return math.hypot(dx, dy) <= REACH


@sync43.command("plan_save")
def save(g, x0, y0, x1, y1):
    x0, y0, x1, y1 = clip_rect((int(x0), int(y0)), (int(x1), int(y1)))
    if not _near(g, x0, y0, x1, y1):
        g.msg("Alan çok uzak.", 2)
        return False
    if len(g.plans43) >= MAX_PLANS:
        g.msg("En çok %d plan saklanır: önce birini sil." % MAX_PLANS, 2.5)
        return False
    parts = capture(g, x0, y0, x1, y1)
    if not parts:
        g.msg("Bu alanda yapı yok.", 2)
        return False
    mx, my = min(p[0] for p in parts), min(p[1] for p in parts)
    for p in parts:
        p[0] -= mx
        p[1] -= my
    used = {p["name"] for p in g.plans43}
    n = next(i for i in range(1, 99) if "Plan %d" % i not in used)
    g.plans43.append({"name": "Plan %d" % n, "w": max(p[0] for p in parts) + 1, "h": max(p[1] for p in parts) + 1,
                      "parts": parts})
    g.msg("Plan %d kaydedildi: %d parça." % (n, len(parts)), 2.5)
    g.sound("craft")
    return True


@sync43.command("plan_del")
def delete(g, i):
    if 0 <= int(i) < len(g.plans43):
        p = g.plans43.pop(int(i))
        g.msg("%s silindi." % p["name"], 1.6)


@sync43.command("plan_name")
def rename(g, i, name):
    if 0 <= int(i) < len(g.plans43) and isinstance(name, str) and name.strip():
        g.plans43[int(i)]["name"] = name.strip()[:24]


@sync43.command("plan_put")
def put(g, i, tx, ty):
    """Planı tek seferde kurar: bütün karolar uygun ve malzeme yeterli olmalı."""
    if not sync43.allowed(g, "build"):
        g.msg("Host inşa iznini kapattı.", 2)
        return False
    if not 0 <= int(i) < len(g.plans43):
        return False
    plan = g.plans43[int(i)]
    tx, ty = int(tx), int(ty)
    if not _near(g, tx, ty, tx + plan["w"] - 1, ty + plan["h"] - 1):
        g.msg("Burası çok uzak.", 2)
        return False
    lack = lacking(g, plan)
    if lack:
        g.msg("Eksik: " + ", ".join("%d %s" % (n, ITEMS[k]["name"]) for k, n in list(lack.items())[:4]) + ".", 3.5)
        return False
    if not all(c[5] for c in cells(g, plan, tx, ty)):
        g.msg("Kırmızı karolara kurulamaz: başka yer seç.", 2.5)
        return False
    keep, snap = g.build, [list(m) for m in g.messages]
    w = g.world
    n = 0
    for dx, dy, piece, mat, rot, side in sorted(plan["parts"], key=lambda p: ORDER.get(p[2], 5)):
        x, y = tx + dx, ty + dy
        if not g.rules.get("creative"):
            for it, q in part_needs(g, piece, mat).items():
                if it == "wood" and mat == "wood":
                    g._remove_exact("wood", q)
                else:
                    g.inventory.remove(it, q)
        kind = ITEMS[piece]["place"]
        if side and str(side).startswith("j"):
            o = w.place(kind, x, y, rot)
            o["data"]["j"] = [side[1], side[2]]
        elif kind == "wood_wall" and side:
            o = w.place(kind, x, y, rot, side=side)
            o["data"].pop("auto", None)
            o["data"]["manual"] = True
        else:
            o = w.place(kind, x, y, rot)
        if mat:
            o["data"]["wood"] = mat
        w.mark_changed(o)
        g.note_build(kind, x, y)
        n += 1
    g.build = keep
    g.messages[:] = snap
    w.__dict__.pop("lit43", None)
    g.msg("%s kuruldu: %d parça." % (plan["name"], n), 2.5)
    g.sound("build")
    return True


def install(Game):
    from ..items import ITEMS as I
    Game.plans43 = []

    def ok(p):
        try:
            parts = [[int(a[0]), int(a[1]), str(a[2]), a[3] if a[3] in I else None, int(a[4]), a[5]] for a in p["parts"]
                     if a[2] in I and 0 <= int(a[0]) < SIDE and 0 <= int(a[1]) < SIDE]
            return {"name": str(p["name"])[:24], "w": int(p["w"]), "h": int(p["h"]), "parts": parts} if parts else None
        except (KeyError, TypeError, ValueError, IndexError):
            return None
    _ts, _fs, _init = Game._to_save, Game.from_save.__func__, Game.__init__

    def __init__(self, *a, **k):
        _init(self, *a, **k)
        self.plans43 = []
    Game.__init__ = __init__

    def _to_save(self):
        d = _ts(self)
        d["plans43"] = self.plans43
        return d

    def from_save(cls, data):
        g = _fs(cls, data)
        g.plans43 = [q for q in (ok(p) for p in data.get("plans43") or () if isinstance(p, dict)) if q][:MAX_PLANS]
        return g
    Game._to_save, Game.from_save = _to_save, classmethod(from_save)

    def write(g, v):
        g.plans43 = [q for q in (ok(p) for p in v or ()) if q]
    sync43.state("plans", lambda g: g.plans43 or None, write)


@sync43.command("bmat")
def build_mat(g, mat):
    """Misafirin inşa malzemesi: sonraki yerleştirmelerinde Host bunu kullanır."""
    from ..v1037 import materials as M
    from ..woods import WOOD_GROUP
    g._cur_actor.bmat43 = mat if mat in M.MATS or mat in WOOD_GROUP else None
