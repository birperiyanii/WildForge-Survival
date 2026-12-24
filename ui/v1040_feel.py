"""1.0.0.4 kazılacak karo işareti, geçit oku ve bir seviyelik basamakta karakterin hareketi (game/v1040/feedback.py)."""
import math

TILE = 32
COL = {"dig": (1.0, 0.86, 0.32), "raise": (0.45, 0.95, 0.5), "no": (1.0, 0.36, 0.3)}


def draw_target(r, op):
    """Kazılacak / yükseltilecek karo: köşe işaretleri, hafif dolgu ve aşağı (yukarı) giden küçük ok."""
    from game.v1040.feedback import dig_target
    g, w = r.game, r.sprites.white
    q = dig_target(g)
    if q is None:
        return
    tx, ty, kind, _lvl = q
    c = COL[kind]
    x, y = tx * TILE, ty * TILE
    pulse = 0.5 + 0.5 * math.sin(g.play_time * 5.0)
    op.draw(w, x, y, TILE, TILE, c + (0.10 + 0.08 * pulse,))
    k = 2 if pulse > 0.5 else 0                       # köşeler açılıp kapanır
    L, T = 10, 4
    for px, py, sx, sy in ((x - k, y - k, 1, 1), (x + TILE + k, y - k, -1, 1), (x - k, y + TILE + k, 1, -1),
                           (x + TILE + k, y + TILE + k, -1, -1)):
        for e, col in ((1, (0.13, 0.09, 0.12, 0.95)), (0, c + (1,))):      # koyu dış çizgi, sonra renk
            x0, y0 = px - (e * sx if sx > 0 else -e), py - (e * sy if sy > 0 else -e)
            lw, th = L + 2 * e, T + 2 * e - 1
            op.draw(w, x0 if sx > 0 else x0 - lw, y0 if sy > 0 else y0 - th, lw, th, col)
            op.draw(w, x0 if sx > 0 else x0 - th, y0 if sy > 0 else y0 - lw, th, lw, col)
    cx, cy = x + TILE / 2, y + TILE / 2
    if kind == "no":
        for i in range(-3, 4):
            op.draw(w, cx + i * 2 - 1, cy + i * 2 - 1, 2, 2, c + (0.95,))
            op.draw(w, cx + i * 2 - 1, cy - i * 2 - 1, 2, 2, c + (0.95,))
        return
    d = -1 if kind == "dig" else 1
    cy += d * 2 * round(pulse * 1.5)
    arrow(op, w, cx, cy, d, c)


def arrow(op, w, cx, cy, d, c, a=1.0):
    """Piksel ok: d = -1 aşağı, +1 yukarı."""
    rows = ((-4, 1), (-2, 1), (0, 3), (2, 2), (4, 1))    # (uç yönünde y, yarı genişlik)
    for off, col in ((2, (0.13, 0.09, 0.12, 0.9 * a)), (0, c + (a,))):
        for yy, hw in rows:
            op.draw(w, cx - hw * 2 - off, cy + d * yy - 1 - off, hw * 4 + 2 * off, 2 + 2 * off, col)


def draw_pickups(r, op):
    """Çantaya giren kazı malzemesi: simge ve sayı karodan yükselip karaktere doğru süzülür."""
    from game.v1040.digloot import POP_T
    from game.game_state import item_name
    g, sp = r.game, r.sprites
    lst = g.__dict__.get("pickup40")
    if not lst:
        return
    p = g.player
    for i, (it, n, x, y, t) in enumerate(lst):
        k = min(1.0, t / 0.45)
        a = 1.0 if t < POP_T - 0.4 else max(0.0, (POP_T - t) / 0.4)
        ex, ey = p.x, p.y + 44 + 20 * (len(lst) - 1 - i)
        px, py = x + (ex - x) * k, y + (ey - y) * k + 14 * math.sin(k * math.pi)
        tex = r._text_tex("+%d %s" % (n, item_name(it)), 15, (1.0, 0.95, 0.72, 1))
        d = r._dk(tex)
        w, h = tex.width / 2 / d, tex.height / 2 / d
        L = 20 + 3 + w
        op.draw(sp.white, round(px - L / 2 - 4), round(py - 2), round(L + 8), 23, (0.08, 0.06, 0.09, 0.62 * a))
        op.draw(sp.icon(it), round(px - L / 2), round(py), 20, 20, (1, 1, 1, a))
        op.draw(tex, round(px - L / 2 + 23), round(py + 10 - h / 2), w, h, (1, 1, 1, a))


def draw_portal_arrows(r, op, tx0, tx1, ty0, ty1):
    """İp ve çukurun üstünde yön oku: yakındayken belirgin."""
    g, w = r.game, r.sprites.white
    p = g.player
    for oid in g.world.glows:
        o = g.world.objects.get(oid)
        if o is None or o["kind"] not in ("cave_up", "cave_hole"):
            continue
        if not (tx0 <= o["tx"] <= tx1 and ty0 <= o["ty"] <= ty1):
            continue
        cx, cy = (o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE
        d = math.hypot(cx - p.x, cy - p.y)
        if d > 260:
            continue
        up = o["kind"] == "cave_up"
        h = (66 if up else 30) + 2 * round(1.5 + 1.5 * math.sin(g.play_time * 4))
        arrow(op, w, cx, o["ty"] * TILE + h, 1 if up else -1, (1.0, 0.86, 0.32) if up else (0.6, 0.85, 1.0),
              0.95 if d < 150 else 0.6)


def step_pose(e):
    """(yükseklik kayması, eğilme pikseli) — bir seviye çıkınca/inince. Oyuncu ve uzak oyuncular."""
    st = getattr(e, "step40", None)
    if not st:
        return 0.0, 0.0
    from game.v1040.feedback import STEP_T
    k = max(0.0, min(1.0, 1.0 - st[1] / STEP_T))        # 0 → 1
    if st[0] < 0:                                       # iniş: yukarıdan düşer, yere basınca çöker ve öne sendeler
        y = 10.0 * (1 - k / 0.45) ** 2 if k < 0.45 else -4.0 * math.sin((k - 0.45) / 0.55 * math.pi)
        lean = 4.0 * math.sin(k * math.pi) + (2.0 if 0.5 < k < 0.8 else 0.0)
    else:                                               # çıkış: önce aşağıda, iki hamlede tırmanır
        y = -10.0 * (1 - k) + 5.0 * math.sin(min(1.0, k * 1.25) * math.pi)
        lean = -2.0 if k < 0.35 else 2.0 * (1 - k)
    return round(y / 2) * 2, round(lean / 2) * 2


def track_remote(e, ter, dt):
    """Uzak oyuncunun basamağı: konumundan bulunur (ağ mesajı gerekmez)."""
    from game.v1040.feedback import step_start
    st = getattr(e, "step40", None)
    if st:
        st[1] -= dt
        if st[1] <= 0:
            e.step40 = None
    if ter is None:
        return
    c = (int(e.x // TILE), int(e.y // TILE))
    last = getattr(e, "_t40", None)
    if last is not None and last[0] != c and abs(last[0][0] - c[0]) + abs(last[0][1] - c[1]) <= 2:
        d = ter.h(*c) - last[1]
        if abs(d) == 1:
            step_start(e, d)
    if last is None or last[0] != c:
        e._t40 = (c, ter.h(*c))
