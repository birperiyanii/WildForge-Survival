"""1.0.0.4.4 tapınak ve dev yapıların dıştan görünüşü (kullanıcı 2026-12-30: "Ama dışarıdan çok kötü görünüyor").

Planın çatı maskesinden bir yapı kurulur: ön cephe duvarı ve kapı (derinliğe göre, oyuncunun arkasında), kenarı
korkuluklu çatı, ortada yükselen ikinci kat ve tapınağın simgesi, yerde gölge. Dev ağaç yaprak öbekleriyle, dev mantar
benekli şapkayla örtülür. İçeri girince yine yalnız girilen odanın üstü açılır; iç düzen değişmedi.
Parçalar gri tonlu (tools/make_v1044_roofs.py), 1 piksel = 2 birim."""
import math

from game.v1042.sites import plans_in
from game.v1042.temples import THEME_OF
from .v1042_sites import cols, TILE
from .v1044_see import RoofPool, ease, strength

FACE = 56                       # ön cephenin yüksekliği
LIFT = 24                       # çatı kendi karosundan bu kadar yukarıda
# tema: (desen, duvar rengi, çatı rengi, süs rengi). Duvar biyomun taş rengine, süs biyomun süs rengine yaklaştırılır.
LOOK = {
    "kok": ("kaba", (178, 164, 138), (142, 100, 70), (104, 176, 78)),
    "gunes": ("blok", (236, 206, 150), (52, 142, 156), (255, 206, 84)),
    "buz": ("duz", (206, 226, 244), (86, 124, 178), (150, 228, 255)),
    "kor": ("kaba", (104, 92, 104), (142, 52, 44), (255, 148, 56)),
    "gelgit": ("blok", (222, 214, 196), (44, 132, 140), (255, 168, 150)),
    "spor": ("kaba", (206, 188, 200), (116, 72, 132), (238, 92, 104)),
    "yildiz": ("duz", (150, 154, 206), (58, 58, 112), (255, 234, 140)),
    "dag": ("blok", (178, 174, 168), (92, 108, 122), (222, 168, 84)),
    "g_buz": ("duz", (190, 218, 246), (112, 164, 218), (168, 236, 255)),
    "g_kristal": ("duz", (198, 204, 236), (122, 132, 196), (170, 220, 255)),
    "g_magara": ("kaba", (186, 176, 166), (146, 134, 124), (240, 200, 120)),
}
CROWN = {"g_buz": "buz", "g_kristal": "kristal", "g_magara": "magara"}
_REG = {}


def _mix(a, b, k):
    return tuple(min(1.0, (a[i] * (1 - k) + b[i] * 255 * k) / 255.0) for i in range(3))


def _dim(c, k, a=1.0):
    return (min(1.0, c[0] * k), min(1.0, c[1] * k), min(1.0, c[2] * k), a)


def reg(r, name, x, y, w, h, tw, th):
    """Parça levhasından bölge (x, y üst soldan, çizim pikseli); her doku paketi çözünürlüğünde doğru."""
    t = r.sprites.tex.get(name)
    if t is None:
        return None
    k = (id(t), x, y, w, h)
    q = _REG.get(k)
    if q is None:
        if len(_REG) > 600:
            _REG.clear()
        sx, sy = t.width / float(tw), t.height / float(th)
        q = _REG[k] = (t, t.get_region(x * sx, (th - y - h) * sy, w * sx, h * sy))
    return q[1]


def shape(p):
    """Planın dış görünüşü: bir kez hesaplanır."""
    s = p.get("ext44")
    if s is not None:
        return s
    roof = p["roof"]
    cx, cy = p["c"]
    giant = p.get("giant")
    th = "g_" + giant if giant else THEME_OF.get(p["b"], "dag")
    front = {c for c in roof if (c[0], c[1] - 1) not in roof}
    y0 = min(c[1] for c in roof)
    gx = [x for x, y in front if y == y0]
    s = p["ext44"] = {"th": th, "front": front, "gate": (cx, y0) if cx in gx else (sorted(gx)[len(gx) // 2], y0), "tier": None,
                      "blob": giant in ("agac", "kok", "mantar", "kristal"), "clumps": {}, "no": -1}
    if s["blob"]:
        s["clumps"] = _clumps(roof, front, giant)
        return s
    if giant:
        t = _inner(roof)
    else:
        t = (cx - 5, cy - 1, cx + 5, cy + 4)
        s["no"] = 4
    s["tier"] = t
    return s


def _inner(roof):
    """Çatının ortasındaki dikdörtgen (kenardan üç karo içeride)."""
    xs, ys = [c[0] for c in roof], [c[1] for c in roof]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    mx, my = (x0 + x1) // 2, (y0 + y1) // 2 + 1
    hw, hh = 5, 2
    while hw > 2 and not all((mx + sx * (hw + 2), my + j) in roof for sx in (-1, 1) for j in range(-hh - 2, hh + 3)):
        hw -= 1
    return (mx - hw, my - hh, mx + hw, my + hh)


def _h(x, y, k=0):
    n = (x * 374761393 + y * 668265263 + k * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65536.0


def _clumps(roof, front, giant):
    """Karo -> üstündeki yaprak öbekleri / şapka dilimleri: kenarı yuvarlatır, merdiven görünüşü kalmaz."""
    out = {}
    xs, ys = [c[0] for c in roof], [c[1] for c in roof]
    mx, my = (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0
    rx, ry = (max(xs) - min(xs)) / 2.0 + 0.5, (max(ys) - min(ys)) / 2.0 + 0.5
    for (x, y) in roof:
        if (x, y) in front and (x, y - 1) not in roof and y <= min(ys) + 1:
            continue                                                  # kapının önü kapanmasın
        edge = any((x + i, y + j) not in roof for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if giant in ("agac", "kok") and not edge and (x + y) % 2:
            continue
        d = math.hypot((x - mx) / rx, (y - my) / ry)
        lit = 1.08 - 0.30 * d - 0.16 * (my - y) / ry - 0.10 * (x - mx) / rx
        if giant in ("mantar", "kristal"):
            lit = (1.14 if giant == "mantar" else 1.22) - 0.10 * int(4.2 * math.hypot((x - mx) / rx + 0.18, (y - my) / ry - 0.22))
        out[(x, y)] = ((_h(x, y) - 0.5) * 26, (_h(x, y, 1) - 0.5) * 20, lit + (0 if giant in ("mantar", "kristal") else (_h(x, y, 2) - 0.5) * 0.16),
                       int(_h(x, y, 3) * 2), edge)
    return out


def fades(r, p):
    """Odaların saydamlığı: yalnız girilen odanın üstü kalkar. Kare başına bir kez ilerler."""
    g = r.game
    memo = r.__dict__.setdefault("_fade44", {})
    now = g.__dict__.get("play_time", 0), r.__dict__.get("_frame44", 0)
    q = memo.get(p["id"])
    if q is not None and q[0] == now:
        return q[1]
    px, py = int(g.player.x // TILE), int(g.player.y // TILE)
    seen = g.__dict__.setdefault("_rooms42", {})
    fade = r.__dict__.setdefault("_roof42", {})
    roof, rooms = p["roof"], p.get("rooms") or {}
    here = rooms.get((px, py)) if (px, py) in roof or (px, py) in rooms else None
    op_ = seen.setdefault(p["id"], set())
    if here:
        op_.update(here)
    live = op_ if here else ()
    al = {}
    for n in {q_ for v in rooms.values() for q_ in v} | {-1}:
        k = (p["id"], n)
        f = fade.get(k, 1.0)
        on = n in live or (n == -1 and here)
        al[n] = fade[k] = max(0.0, f - 0.09) if on else min(1.0, f + 0.09)
    if len(memo) > 40:
        memo.clear()
    memo[p["id"]] = (now, al)
    return al


def _plans(r, tx0, tx1, ty0, ty1):
    return [p for p in plans_in(r.game.world, tx0 - 2, ty0 - 3, tx1 + 2, ty1 + 2) if p["roof"]]


def _look(p, s):
    q = s.get("look")
    if q is None:
        c = cols(p["b"])
        k, wall, roof, trim = LOOK.get(s["th"], LOOK["dag"])
        q = s["look"] = (k, _mix(wall, c["m"], 0.3 if p.get("giant") else 0.55), _mix(roof, c["m"], 0.12), _mix(trim, c["a"], 0.25))
    return q


# ====================================================================== yerdeki gölge
def shadows(r, fp, tx0, tx1, ty0, ty1):
    w = r.sprites.white
    for p in _plans(r, tx0, tx1, ty0, ty1):
        roof = p["roof"]
        for (x, y) in roof:
            if (x + 1, y) not in roof and tx0 - 1 <= x < tx1 and ty0 - 1 <= y < ty1:
                for i, (d, a) in enumerate(((10, 0.20), (18, 0.14), (24, 0.08))):
                    if (x + 1, y - 1) in roof or (x, y - 1) in roof or i == 0:
                        fp.draw(w, (x + 1) * TILE, y * TILE, d, TILE, (0.04, 0.03, 0.10, a))
        for (x, y) in shape(p)["front"]:
            if tx0 <= x < tx1 and ty0 <= y - 1 < ty1:
                for d, a in ((6, 0.24), (12, 0.12)):
                    fp.draw(w, x * TILE, y * TILE - d, TILE, d, (0.04, 0.03, 0.10, a))


# ====================================================================== ön cephe ve kapı (derinliğe göre)
def fronts(r, drawables, tx0, tx1, ty0, ty1):
    r._frame44 = r.__dict__.get("_frame44", 0) + 1
    for p in _plans(r, tx0, tx1, ty0, ty1):
        s = shape(p)
        al = fades(r, p)
        rooms = p.get("rooms") or {}
        gx, gy = s["gate"]
        for (x, y) in s["front"]:
            if not (tx0 - 1 <= x <= tx1 and ty0 - 3 <= y <= ty1):
                continue
            f = min(al[n] for n in rooms.get((x, y), (-1,)))
            if f > 0.01:
                drawables.append((y * TILE - 0.5, 10, (_face, p, s, x, y, f)))
        if tx0 - 3 <= gx <= tx1 + 2 and ty0 - 4 <= gy <= ty1:
            f = min(al[n] for n in rooms.get((gx, gy), (-1,)))
            if f > 0.01:
                drawables.append((gy * TILE - 1.0, 10, (_gate, p, s, gx, gy, f)))


def _trunk(p):
    m = cols(p["b"])["m"]
    return _mix((238, 226, 208), m, 0.2) if p["giant"] == "mantar" else m


def _face(r, op, p, s, x, y, f):
    if s["blob"] and p["giant"] != "kristal":
        c, k = _trunk(p), 1.0
        t = r.sprites.tex.get("s44b_bark")
        if t is not None:
            op.draw(t, x * TILE, y * TILE, TILE, FACE, _dim(c, 1.1 * k, f))
        return
    kind, wall, _, trim = _look(p, s)
    fr = s["front"]
    left, right = (x - 1, y) not in fr, (x + 1, y) not in fr
    i = 2 if left else 3 if right else 1 if (x - s["gate"][0]) % 2 == 0 else 0
    op.draw(reg(r, "s44x_" + kind, i * 16, 0, 16, 28, 160, 64), x * TILE, y * TILE, TILE, FACE, _dim(wall, 1.0, f))
    op.draw(reg(r, "s44x_" + kind, 84, 32, 16, 5, 160, 64), x * TILE, y * TILE + FACE - 10, TILE, 10, _dim(trim, 1.0, f))


def _gate(r, op, p, s, x, y, f, top=False):
    """Kapı: alt yarısı oyuncunun arkasında, çatıya taşan alınlığı çatının üstünde. Tapınakta kemer nesnesi önde durur."""
    kind, wall, _, trim = ("kaba", _trunk(p), None, cols(p["b"])["a"]) if s["blob"] and p["giant"] != "kristal" else _look(p, s)
    name = "s44g_" + kind
    X, Y = (x + 0.5) * TILE - 48, y * TILE - (6 if p.get("giant") else 0)
    h = 15 if p.get("giant") else 18                                  # alınlık (çizim pikseli)
    a, b = (0, h) if top else (h, 46 - h)
    q = _dim(wall, 1.12, f)
    op.draw(reg(r, name, 0, a, 48, b, 96, 46), X, Y + (46 - a - b) * 2, 96, b * 2, q)
    if top:
        op.draw(reg(r, name, 48, a, 48, b, 96, 46), X, Y + (46 - a - b) * 2, 96, b * 2, _dim(trim, 1.0, f))


# ====================================================================== çatı
def draw(r, pool, tx0, tx1, ty0, ty1):
    pl = r.game.player
    px, py = int(pl.x // TILE), int(pl.y // TILE)
    top = 0.0
    for p in _plans(r, tx0, tx1, ty0, ty1):
        s = shape(p)
        al = fades(r, p)
        x0, y0, x1, y1 = _box(p, s)
        key = ("r", p["id"])
        near = x0 - 5 <= px <= x1 + 5 and y0 - 5 <= py <= y1 + 7
        see = strength(r, key)
        op = pool
        if near or see:                                              # oyuncuyu örten çatı çevresinde açılır
            op = RoofPool(pool, pl, see)
            if see:
                _covers(r, pool, p, s, al, px, py)
        (_blob if s["blob"] else _stone)(r, op, p, s, al, tx0, tx1, ty0, ty1)
        gx, gy = s["gate"]
        f = min(al[n] for n in (p.get("rooms") or {}).get((gx, gy), (-1,)))
        if f > 0.01 and tx0 - 3 <= gx <= tx1 + 2 and ty0 - 4 <= gy <= ty1:
            _gate(r, op, p, s, gx, gy, f, top=True)
        if op is not pool:
            top = max(top, ease(r, key, op.hit))
    r._roofsee44 = top


def _box(p, s):
    q = s.get("box")
    if q is None:
        xs, ys = [c[0] for c in p["roof"]], [c[1] for c in p["roof"]]
        q = s["box"] = (min(xs), min(ys), max(xs), max(ys))
    return q


def _covers(r, op, p, s, al, px, py):
    """Açılan çatının altında kalan odalar görünmesin: girilmemiş odanın üstü düz çatıyla kapalı kalır."""
    rooms = p.get("rooms") or {}
    if s["blob"]:
        c, t = _dim(cols(p["b"])["m"], 0.5), r.sprites.white
        q = [(t, c)] * 4
    else:
        kind, _, rc, _ = _look(p, s)
        q = [(reg(r, "s44x_" + kind, 96 + i * 16, j * 16, 16, 16, 160, 64), _dim(rc, 0.62)) for j in (1, 0) for i in (0, 1)]
    for y in range(py - 6, py + 7):
        for x in range(px - 6, px + 7):
            v = rooms.get((x, y))
            if v is None or (x, y) not in p["roof"] or (x, y) in s["front"]:
                continue
            f = min(al[n] for n in v)
            if f <= 0.01:
                continue
            t, c = q[(x % 2) + 2 * (y % 2)]
            dy = 24 if (x, y - 1) in s["front"] else 0
            op.draw(t, x * TILE, y * TILE + dy, TILE, TILE - dy, (c[0], c[1], c[2], f))


def _stone(r, op, p, s, al, tx0, tx1, ty0, ty1):
    roof, rooms, fr = p["roof"], p.get("rooms") or {}, s["front"]
    kind, wall, rc, trim = _look(p, s)
    name = "s44x_" + kind
    fill = [reg(r, name, 96 + i * 16, j * 16, 16, 16, 160, 64) for j in (1, 0) for i in (0, 1)]
    bn, bs = reg(r, name, 0, 32, 16, 8, 160, 64), reg(r, name, 16, 42, 16, 6, 160, 64)
    bw, be = reg(r, name, 32, 32, 8, 16, 160, 64), reg(r, name, 58, 32, 6, 16, 160, 64)
    cr = reg(r, name, 70, 32, 10, 14, 160, 64)
    late = []
    for (x, y) in roof:
        if not (tx0 - 1 <= x <= tx1 and ty0 - 2 <= y <= ty1) or (x, y) in fr:
            continue                                                  # ön sıranın yerinde cephe durur
        f = min(al[n] for n in rooms.get((x, y), (-1,)))
        if f <= 0.01:
            continue
        X, Y = x * TILE, y * TILE + LIFT
        k = 0.97 + 0.03 * ((x * 7 + y * 3) % 3)
        op.draw(fill[(x % 2) + 2 * (y % 2)], X, Y, TILE, TILE, _dim(rc, k, f))
        n, so = (x, y + 1) not in roof, (x, y - 1) in fr
        w, e = (x - 1, y) not in roof, (x + 1, y) not in roof
        if n:
            late.append((bn, X, Y + TILE - 16, TILE, 16, wall, f))
        if w:
            late.append((bw, X, Y, 16, TILE, wall, f))
        if e:
            late.append((be, X + TILE - 12, Y, 12, TILE, wall, f))
        if so:
            late.append((bs, X, Y - 2, TILE, 12, wall, f))
        if (n or so) and (w or e):
            late.append((cr, X - 4 if w else X + TILE - 16, Y + (TILE - 18 if n else -4), 20, 28, trim, f))
    for t, X, Y, w, h, c, f in late:
        op.draw(t, X, Y, w, h, _dim(c, 1.0, f))
    if s["tier"] is None:
        return
    x0, y0, x1, y1 = s["tier"]
    f = al.get(s["no"], 1.0) if s["no"] in al else min(al.values())
    if f <= 0.01 or x1 < tx0 - 2 or x0 > tx1 + 2 or y1 < ty0 - 4 or y0 > ty1 + 1:
        return
    white = r.sprites.white
    Y0 = y0 * TILE + LIFT
    op.draw(white, (x1 + 1) * TILE, Y0 + 4, 12, (y1 - y0 + 1) * TILE + 10, (0, 0, 0.05, 0.26 * f))
    op.draw(white, x0 * TILE + 6, Y0 - 8, (x1 - x0 + 1) * TILE + 6, 8, (0, 0, 0.05, 0.26 * f))
    tf = [reg(r, name, 64 + i * 16, 0, 16, 14, 160, 64) for i in (0, 1)]
    for x in range(x0, x1 + 1):
        X = x * TILE
        op.draw(tf[(x - x0) % 2], X, Y0, TILE, 28, _dim(wall, 1.0, f))
        for y in range(y0, y1 + 1):
            op.draw(fill[(x % 2) + 2 * (y % 2)], X, y * TILE + LIFT + 28, TILE, TILE, _dim(rc, 1.16, f))
        op.draw(bn, X, (y1 + 1) * TILE + LIFT + 12, TILE, 16, _dim(wall, 1.06, f))
        op.draw(bs, X, Y0 + 26, TILE, 12, _dim(wall, 1.06, f))
    for y in range(y0, y1 + 1):
        op.draw(bw, x0 * TILE, y * TILE + LIFT + 28, 16, TILE, _dim(wall, 1.06, f))
        op.draw(be, (x1 + 1) * TILE - 12, y * TILE + LIFT + 28, 12, TILE, _dim(wall, 1.06, f))
    for X in (x0 * TILE - 4, (x1 + 1) * TILE - 16):
        for Y in (Y0 + 24, (y1 + 1) * TILE + LIFT + 10):
            op.draw(cr, X, Y, 20, 28, _dim(trim, 1.0, f))
    ck = "s44c_" + CROWN.get(s["th"], s["th"])
    k = 2.0
    W, H = 112 * k / 2 * 1.25, 104 * k / 2 * 1.25
    X, Y = (x0 + x1 + 1) / 2.0 * TILE - W / 2, y0 * TILE + LIFT + 28 + 22
    op.draw(white, X + 14, Y - 4, W - 20, 10, (0, 0, 0.05, 0.22 * f))
    glow = 1.0
    if s["th"] in ("kor", "yildiz", "g_kristal"):
        glow = 0.94 + 0.10 * math.sin(r.game.play_time * 3.0)
    op.draw(reg(r, ck, 0, 0, 56, 52, 112, 52), X, Y, W, H, _dim(wall, 1.05, f))
    op.draw(reg(r, ck, 56, 0, 56, 52, 112, 52), X, Y, W, H, _dim(trim, glow, f))


CAP = {"meadow": (0.93, 0.47, 0.26)}       # çayırda biyomun süsü yeşil: şapka çimenden ayrılsın


def _ribs(r, op, p, f):
    """Kristal kubbenin kaburgaları ve parıltısı."""
    if f <= 0.01:
        return
    xs, ys = [c[0] for c in p["roof"]], [c[1] for c in p["roof"]]
    mx, my = (min(xs) + max(xs) + 1) / 2.0 * TILE, (min(ys) + max(ys) + 1) / 2.0 * TILE + LIFT + 30
    rx, ry = (max(xs) - min(xs) + 1) / 2.0 * TILE - 6, (max(ys) - min(ys) + 1) / 2.0 * TILE - 26
    w = r.sprites.white
    for i in range(12):
        t = i * math.pi / 6
        n = 26
        for j in range(3, n):
            k = j / float(n)
            X, Y = mx + math.cos(t) * rx * k, my + math.sin(t) * ry * k
            op.draw(w, round(X / 2) * 2, round(Y / 2) * 2, 6, 6, (0.86, 0.94, 1.0, 0.75 * f))
    for k in (0.36, 0.70):
        n = int(150 * k)
        for i in range(n):
            t = i * 2 * math.pi / n
            op.draw(w, round((mx + math.cos(t) * rx * k) / 2) * 2, round((my + math.sin(t) * ry * k) / 2) * 2, 6, 6, (0.86, 0.94, 1.0, 0.7 * f))
    tw = 0.6 + 0.4 * math.sin(r.game.play_time * 2.2)
    for dx, dy, s in ((-0.45, 0.42, 14), (-0.36, 0.52, 8), (0.30, 0.22, 8), (0.05, -0.45, 6)):
        op.draw(w, mx + dx * rx, my + dy * ry, s, s, (1, 1, 1, 0.8 * tw * f))


def _blob(r, op, p, s, al, tx0, tx1, ty0, ty1):
    """Dev ağacın yaprakları, dev mantarın şapkası."""
    rooms, tex = p.get("rooms") or {}, r.sprites.tex
    glass = p["giant"] == "kristal"
    cap = p["giant"] == "mantar" or glass
    c = (0.60, 0.72, 0.96) if glass else CAP.get(p["b"], cols(p["b"])["a"]) if cap else cols(p["b"])["a"]
    leaf = [tex.get("s44b_leaf0"), tex.get("s44b_leaf1")]
    q = [(y, x, v) for (x, y), v in s["clumps"].items() if tx0 - 2 <= x <= tx1 + 1 and ty0 - 3 <= y <= ty1 + 1]
    q.sort(key=lambda e: (-e[0], e[1]))
    rim, fill, sp = [], [], []
    for y, x, (dx, dy, lit, n, edge) in q:
        f = min(al[i] for i in rooms.get((x, y), (-1,)))
        if f <= 0.01:
            continue
        X, Y = x * TILE + 16 - 44, y * TILE + LIFT + 26 - 40
        if not cap:
            op.draw(leaf[n], X + dx, Y + dy, 88, 80, _dim(c, lit, f))
            continue
        if edge:
            rim.append((X, Y, lit, f))
        fill.append((X, Y + 3, lit, f))
        u, v = x // 4, y // 3
        if not edge and not glass and x == u * 4 + int(_h(u, v, 7) * 4) and y == v * 3 + int(_h(u, v, 8) * 3):
            sp.append((X + 12, Y + 12, int(_h(u, v, 9) * 3), lit, f))
    if cap:
        a, b = reg(r, "s44b_cap", 0, 0, 44, 40, 88, 40), reg(r, "s44b_cap", 44, 0, 44, 40, 88, 40)
        for t, w in ((a, rim), (b, fill)):
            for X, Y, lit, f in w:
                op.draw(t, X, Y, 88, 80, _dim(c, lit, f))
        if glass:
            _ribs(r, op, p, min(al.values()))
        for X, Y, i, lit, f in sp:
            op.draw(reg(r, "s44b_spot", i * 32, 0, 32, 28, 96, 28), X, Y, 64, 56, (min(1, lit), min(1, lit), min(1, lit), f))
