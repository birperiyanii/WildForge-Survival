"""1.0.0.4.2 yapı çizimi: katmanlı parçalar biyomun malzeme / süs / ışık rengiyle boyanır (tools/art42.py), taş
döşeme ve çatı planın kendisinden çizilir."""
import math

from game.v1042.layouts import PIECES, span
from game.v1042.sites import plans_in, at
from game.v1042.struct_data import PAL

TILE = 32
DEF = ((160, 150, 140), (120, 150, 90), (240, 220, 140))
SLABS = ("s42t_slab0", "s42t_slab1", "s42t_slab2", "s42t_pit", "s42t_inner")
_C = {}
FACES = {}                      # parça -> fn(nesne, oyun) -> çizilecek parça adı (açık / kapalı görünüşler)


def _faces():
    """Düzeneklerin açık / kapalı görünüşü."""
    def on(a, b):
        return lambda o, g: b if o["data"].get("on") else a

    def until(a, b):
        return lambda o, g: b if (o["data"].get("on") or 0) > g.play_time else a
    FACES.update(lever=on("lever", "lever_on"), plate=on("plate", "plate_on"), receiver=on("receiver", "receiver_on"),
                 brazier=until("brazier", "brazier_on"), spikes=until("plate", "spikes"),
                 goldchest=lambda o, g: "goldchest_open" if o["data"].get("open") else "goldchest",
                 sfmark=on("sfmark", "sfmark_on"), sfsurv=on("sfsurv", "sfsurv_up"), sfdig=on("sfdig", "sfdig_on"),
                 sfrelic=on("sfrelic", "sfrelic_on"),
                 mirror_d=lambda o, g: "mirror_" + o["data"].get("f", "d"))


_faces()


def draw_guard(r, pool, a):
    """Tapınak Muhafızı: tapınağının renginde taş gövde."""
    from game.v1042.sites import at as _at
    b = a.__dict__.get("b42")
    if b is None:
        p = _at(r.game.world, int(a.x // TILE), int(a.y // TILE), 2)
        b = a.__dict__["b42"] = p["b"] if p else "forgotten_ruins"
    f = int(a.anim * 2) % 2 if abs(a.vx) + abs(a.vy) > 1 else 0
    pool.draw(r.sprites.shadow, a.x - 24, a.y - a.radius - 8, 48, 14, (1, 1, 1, 0.8))
    draw_piece(r, pool, "guard_1" if f else "guard", b, a.x, a.y - a.radius - 3, k=1.5 if a.hurt > 0 else 1.0,
               t=r.game.play_time * 2, flip=a.face_left)


def draw_over(r, op, tx0, tx1, ty0, ty1):
    """Düzeneklerin üstündeki ışıklar: basamak işaretleri, güvenli yol, takımyıldız, güneş ışını."""
    from game.v1042 import mechanics as M
    g = r.game
    tex, white = r.sprites.tex, r.sprites.white
    t = g.play_time
    for p in plans_in(g.world, tx0, ty0, tx1, ty1):
        if p["kind"] != "temple":
            continue
        px, py = int(g.player.x // TILE), int(g.player.y // TILE)
        if 4 not in p["rooms"].get((px, py), ()):
            continue
        c = cols(p["b"])["c"]
        st = M.tst(g, p)
        done = st.get("solved")
        pz = p["puz"]
        pulse = 0.75 + 0.25 * math.sin(t * 3)
        if pz == "order":
            for (x, y), o in M.pieces(g, p, "plate"):
                k = o["data"].get("g", 0)
                on = o["data"].get("on")
                op.draw(tex["s42g_%d" % k], x * TILE + 5, y * TILE + 5, 22, 22, c + (1.0,) if on else (1, 1, 1, 0.8 * pulse))
        elif pz == "path" and not done and st.get("show", 0) > t:
            for (x, y), v in p["obj"].items():
                if v[0] == "plate" and v[1].get("ok"):
                    op.draw(white, x * TILE + 4, y * TILE + 4, 24, 24, c + (0.65 * pulse,))
        elif pz == "stars":
            gs = next((q for q, v in p["obj"].items() if v[0] == "glyphstone"), None)
            if gs:                                               # yazıtın camında küçük desen
                m = p["m"]
                for i in range(9):
                    x = gs[0] * TILE + 16 + (i % 3 - 1) * 9 * 1 - 3
                    y = gs[1] * TILE + 34 - (i // 3) * 8
                    op.draw(white, x, y, 6, 6, c + (1.0,) if p["pat"][i] else (1, 1, 1, 0.16))
            for (x, y), o in M.pieces(g, p, "plate"):
                if o["data"].get("on"):
                    op.draw(tex["s42g_2"], x * TILE + 5, y * TILE + 5, 22, 22, c + (1.0,))
        elif pz == "mirror":
            for x0, y0, x1, y1 in M.beam(g, p)[0]:
                a, b = min(x0, x1) * TILE + 16, min(y0, y1) * TILE + 30
                w, h = abs(x1 - x0) * TILE, abs(y1 - y0) * TILE
                for k, al in ((8, 0.22), (4, 0.5), (2, 1.0)):
                    op.draw(white, a - k / 2.0, b - k / 2.0, max(k, w), max(k, h), (1.0, 0.92, 0.55, al * (0.8 + 0.2 * pulse)))
        elif pz == "bells":
            for (x, y), o in M.pieces(g, p, "bell"):
                n = o["data"].get("n", 0)
                on = o["data"].get("on", 0) > t
                q = st.get("play")
                if q is not None and not done:
                    i = int((t - q) / 0.7)
                    if 0 <= i < 5 and p["tune"][i] == n and (t - q) % 0.7 < 0.5:
                        on = True
                        if st.get("_pi") != i:
                            st["_pi"] = i
                            g.sound(("coin", "crystal", "discover", "block")[n])
                    elif i >= 5:
                        st.pop("play", None)
                        st.pop("_pi", None)
                if on:
                    for k, al in ((58, 0.18), (40, 0.28)):
                        op.draw(r.sprites.puff if hasattr(r.sprites, "puff") else white, (x + 0.5) * TILE - k / 2.0, y * TILE + 30 - k / 2.0, k, k, c + (al * 2,))


DOME = (0.72, 0.8, 1.0)                    # Kristal Kubbe duvarı: biyom ışığı sarı/pembe, duvar buz mavisi


def cols(b):
    c = _C.get(b)
    if c is None:
        p = PAL.get(b, DEF)
        c = _C[b] = {r: tuple(v / 255.0 for v in p[i]) for i, r in enumerate("mac")}
        c["n"] = (1.0, 1.0, 1.0)
    return c


def draw_piece(r, pool, piece, b, cx, by, a=1.0, k=1.0, t=0.0, flip=False):
    """Parçanın bütün katmanları."""
    tex, c = r.sprites.tex, cols(b)
    for ro in PIECES[piece]["r"]:
        im = tex.get("s42_%s%s" % (piece, "" if ro == "m" else "_" + ro))
        if im is None:
            continue
        q = DOME if piece in ("crystwall", "crystal") and ro == "c" and b in ("starfall_fields", "coral_shores") else c[ro]
        m = k
        if ro == "c":
            m = k * (0.86 + 0.14 * math.sin(t * 2.2 + cx * 0.05))
        r._put(pool, im, cx, by, (min(1.0, q[0] * m), min(1.0, q[1] * m), min(1.0, q[2] * m), a), flip)


def draw_obj(r, pool, obj):
    k = obj["kind"][4:]
    if k == "block":
        return
    g = r.game
    if k in FACES:
        k = FACES[k](obj, g)
        if not k:
            return
    d = obj["data"]
    cx = (obj["tx"] + 0.5) * TILE
    if span(k) % 2 == 0:
        cx += TILE / 2.0
    sh = g.hit_fx.get(obj["id"], 0)
    if sh:
        cx += math.sin(sh * 90) * 2
    from game.liquids import LIQUID_TILES
    if g.world.tile_at(obj["tx"], obj["ty"]) in LIQUID_TILES:      # batık: suyun altından görünür
        y = obj["ty"] * TILE - 4 + math.sin(g.play_time * 1.3 + obj["tx"]) * 1.5
        draw_sunk(r, pool, k, d.get("b"), cx, y, g.play_time, d.get("open"))
        return
    draw_piece(r, pool, k, d.get("b"), cx, obj["ty"] * TILE + 1, t=g.play_time, flip=bool(d.get("fl")))


def draw_sunk(r, pool, piece, b, cx, by, t, empty):
    """Su altındaki parça: mavi, yarı saydam; dolu olanın üstünde ara sıra ışıltı ve hava kabarcığı."""
    tex, c = r.sprites.tex, cols(b)
    for ro in PIECES[piece]["r"]:
        im = tex.get("s42_%s%s" % (piece, "" if ro == "m" else "_" + ro))
        if im is not None:
            q = c[ro]
            r._put(pool, im, cx, by, (q[0] * 0.72, q[1] * 0.9, min(1.0, q[2] * 0.95 + 0.15), 0.42 if empty else 0.82))
    if empty or piece not in ("sunkchest", "clam", "wreckship", "statue", "anchor", "shell", "star"):
        return
    w = r.sprites.white
    for i in range(3):
        ph = (t * 0.35 + i * 0.37 + cx * 0.013) % 1.0
        pool.draw(w, cx - 8 + i * 8 + math.sin(t * 2 + i) * 3, by + 18 + ph * 34, 4, 4, (0.85, 0.97, 1.0, 0.8 * (1 - ph)))
    k = max(0.0, math.sin(t * 1.7 + cx))
    if k > 0.6:
        pool.draw(w, cx - 1, by + 20, 2, 10, (1, 1, 0.8, k))
        pool.draw(w, cx - 5, by + 24, 10, 2, (1, 1, 0.8, k))


def draw_prism(r, op, tx0, tx1, ty0, ty1):
    """Prizma elindeyken tuzaklar, tuzaklı sandıklar ve sahte duvarlar parlar."""
    g = r.game
    if g.selected_item() != "prism_eye":
        return
    px, py = g.player.x / TILE, g.player.y / TILE
    a = 0.3 + 0.2 * math.sin(g.play_time * 4)
    for ty in range(ty0, ty1):
        for tx in range(tx0, tx1):
            if (tx - px) ** 2 + (ty - py) ** 2 > 81:
                continue
            o = g.world.obj_at(tx, ty)
            if o is None or not o["kind"].startswith("s42_"):
                continue
            k = o["kind"][4:]
            if k == "wall_fake" or k in ("vent", "spikes") and o["data"].get("trap") or \
                    k == "tchest" and not o["data"].get("done"):
                col = (0.4, 0.9, 1.0) if k == "wall_fake" else (1.0, 0.35, 0.3)
                op.draw(r.sprites.white, tx * TILE, ty * TILE, TILE, TILE, col + (a,))


def draw_slabs(r, fp, tx0, tx1, ty0, ty1):
    w = r.game.world
    tex = r.sprites.tex
    from game.biomes import LAND_WALK
    for p in plans_in(w, tx0, ty0, tx1, ty1):
        c = cols(p["b"])["m"]
        k = 1.12
        q = (min(1, c[0] * k), min(1, c[1] * k), min(1, c[2] * k), 1)
        for (x, y), v in p["slab"].items():
            if tx0 <= x < tx1 and ty0 <= y < ty1 and (x, y) not in w.slab43 and w.tile_at(x, y) in LAND_WALK:
                fp.draw(tex[SLABS[v]], x * TILE, y * TILE, TILE, TILE, q)


def draw_roofs(r, op, tx0, tx1, ty0, ty1):
    """Büyük yapıların çatısı: yalnız girilen odanın üstünden kalkar, girilmemiş odalar görünmez."""
    g = r.game
    w = g.world
    tex = r.sprites.tex
    px, py = int(g.player.x // TILE), int(g.player.y // TILE)
    seen = g.__dict__.setdefault("_rooms42", {})                       # plan -> bu oturumda girilen odalar
    fade = r.__dict__.setdefault("_roof42", {})                        # (plan, oda) -> saydamlık
    for p in plans_in(w, tx0, ty0, tx1, ty1):
        roof = p["roof"]
        if not roof:
            continue
        rooms = p.get("rooms") or {}
        here = rooms.get((px, py)) if (px, py) in roof or (px, py) in rooms else None
        op_ = seen.setdefault(p["id"], set())
        if here:
            op_.update(here)
        live = op_ if here else ()                                     # dışarıdayken bütün çatı kapalı
        al = {}
        for n in {q for v in rooms.values() for q in v} | {-1}:
            k = (p["id"], n)
            f = fade.get(k, 1.0)
            on = n in live or (n == -1 and here)
            f = fade[k] = max(0.0, f - 0.09) if on else min(1.0, f + 0.09)
            al[n] = f
        c = cols(p["b"])
        for (x, y), v in roof.items():
            if not (tx0 <= x < tx1 and ty0 <= y < ty1 + 1):
                continue
            f = min(al[n] for n in rooms.get((x, y), (-1,)))
            if f <= 0.01:
                continue
            q = c["a" if v == "canopy" else "m"]
            k = 0.92 if (x, y + 1) in roof else 1.12
            if (x, y - 1) not in roof:
                k = 0.72
            op.draw(tex["s42t_" + v], x * TILE, y * TILE + 24, TILE, TILE,
                    (min(1, q[0] * k), min(1, q[1] * k), min(1, q[2] * k), f))
