"""1.0.0.4.3 Tarım ve Doğa: moda özgü nesnelerin çizimi ve hedef satırı (çizimler tools/make_v1043_ever.py)."""
import math

from game.config import TILE
from game.items import ITEMS
from game.v1043 import ever43 as E
from game.v1043 import ever_data as D

PLANT = ("ev_n_bell", "ev_n_moon")


def tall(k):
    """Ekranın altından taşan yüksek yapılar: tabanı görünmese de çizilir."""
    return k == "ev_bld" or k in ("v_house", "v_well", "v_board", "ev_lift")


def below(w, tx0, tx1, ty0, out):
    for ty in range(ty0 - 3, ty0):
        for tx in range(tx0 - 2, tx1 + 2):
            o = w.obj_at(tx, ty)
            if o is not None and (o["tx"], o["ty"]) == (tx, ty) and tall(o["kind"]):
                out.append((ty * TILE, 0, o))


def draw_obj(r, pool, o):
    k, d, g, T = o["kind"], o.get("data") or {}, r.game, r.sprites.tex
    if k == "ev_blk":
        return
    cx, by = (o["tx"] + .5) * TILE, o["ty"] * TILE + 2
    sh = g.hit_fx.get(o["id"], 0)
    if sh:
        cx += math.sin(sh * 90) * 2
    t = g.play_time
    if k == "ev_bld":
        tex = T.get(E.b_spr(d.get("b", "house"), d.get("l", 1)))
        if tex is not None:
            r._put(pool, tex, cx - (TILE / 2 if d.get("w", 2) % 2 == 0 else 0), by)
        return
    if k in ("ev_gate", "ev_gate2", "ev_glass"):
        r._put(pool, T.get(k + ("_v" if d.get("v") else "")) or T["rock"], cx, by - (2 if k == "ev_glass" else 0))
        return
    if k == "ev_token":
        tex = T.get("ev_token_" + str(d.get("f"))) or T["ev_token_cicek"]
        pool.draw(r.sprites.shadow, cx - 9, by + 1, 18, 6, (1, 1, 1, .6))
        r._put(pool, tex, cx, by + 6 + math.sin(t * 4 + o["tx"]) * 4)
        return
    if k in D.MACH:
        run = bool(d.get("n"))
        done = run and E.m_ready(g, o)
        tex = T.get(k + ("_on" if run and not done and int(t * 3) % 2 else "")) or T["rock"]
        r._put(pool, tex, cx + (math.sin(t * 22) if run and not done else 0), by)
        lv = d.get("lv", 0)
        for i in range(lv):                                                                 # geliştirme yıldızları
            pool.draw(T["ev_q3"], cx - 16 + i * 10, by - 1, 9, 9)
        if run and not done:
            f = 1 - max(0.0, d["dur"] - (t - d["t0"])) / max(.01, d["dur"])
            pool.draw(r.sprites.white, cx - 15, by + 36, 30, 5, (.12, .08, .05, .85))
            pool.draw(r.sprites.white, cx - 14, by + 37, 28 * f, 3, (.5, .85, .35, 1))
        elif done:
            q = E.recipe(k, d["in"])
            b = math.sin(t * 3 + o["tx"]) * 2
            pool.draw(r.sprites.white, cx - 13, by + 36 + b, 26, 24, (.1, .07, .04, .75))
            if q:
                pool.draw(r.sprites.icon(q[0]), cx - 11, by + 37 + b, 22, 22)
        return
    if k == "ev_sign" and int(t) % 2 == 0:
        pool.draw(r.sprites.icon("hammer") if "hammer" in ITEMS else r.sprites.white, cx - 8, by + 48, 16, 16, (1, 1, 1, .9))
    sway = math.sin(t * 2.2 + o["tx"]) * 1.5 if k in PLANT else 0
    r._put(pool, T.get(k) or T["rock"], cx + sway, by)


def ready_live(r, pool, a, top):
    """Ürünü hazır hayvanın üstünde ürün simgesi, hasta olanın üstünde ilaç."""
    it = a.ev_it
    if it:
        b = math.sin(r.game.play_time * 3 + a.uid) * 2
        pool.draw(r.sprites.white, a.x - 11, top + 2 + b, 22, 20, (.1, .07, .04, .7))
        pool.draw(r.sprites.icon(it), a.x - 9, top + 3 + b, 18, 18)


def hint(g, o):
    """Hedef satırı: ad ve ne işe yaradığı."""
    k, d = o["kind"], o.get("data") or {}
    if k == "ev_blk":
        o = g.world.obj_at(*d.get("of", (0, 0)))
        if o is None:
            return ""
        k, d = o["kind"], o["data"]
    y = lambda a, b: "%s  ·  [color=ffd27a]%s[/color]" % (a, b)
    if (k in ("ev_bld", "ev_sign") and d.get("b") not in D.BUILD) or (k in ("ev_gate", "ev_gate2") and d.get("a") not in D.AREAS):
        return ""
    if k == "ev_bld":
        return y(D.BUILD[d["b"]][0], "Seviye %d" % d.get("l", 1))
    if k == "ev_sign":
        return y(D.BUILD[d["b"]][0], "Burada yapılabilir")
    if k in ("ev_gate", "ev_gate2"):
        from game.v1043.ever_hooks import gate_text
        return y(D.AREAS[d["a"]][0], gate_text(d["a"]).split(": ", 1)[1])
    if k in D.MACH:
        return y(ITEMS[k]["name"], ("Ürünü al" if E.m_ready(g, o) else E.m_left(g, o)) if d.get("n") else "Malzemeyi eline alıp dokun")
    if k == "ev_bin":
        return y("Satış Kutusu", "İçindekiler gece satılır")
    if k == "ev_lift":
        return y("Maden Asansörü", "Kat seç")
    if k == "ev_glass":
        return "Sera Camı"
    from game.nature import NATURE
    nm = (NATURE.get(k) or ITEMS.get(k) or {}).get("name", "")
    return y(nm, "Elle toplanır") if k in PLANT else nm
