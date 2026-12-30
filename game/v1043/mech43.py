"""1.0.0.4.3 mekanizmalar: devreler, mantık, otomasyon, ulaşım parçaları, su altyapısı ve maden araçları. Saf Python.

* Parçalar Bağlantı Aleti'yle bağlanır: kaynak nesnenin data["ln"] listesi hedeflerin kimlikleridir (en çok 12 kare, 8 bağ).
* Sinyal data["on"] içindedir; 0,2 saniyede bir, bir önceki adımın değerleriyle hesaplanır (döngü kurulabilir, oyun kilitlenmez).
* Yalnız yüklü bölümlerdeki parçalar çalışır; değişen parça mark_changed ile misafire gider."""

import math

from ..config import TILE
from ..items import ITEMS, tool_base
from .mech_data import DEV, DIRV, GATES, INPUTS, ITEM43, NEXT, OUTS, TIMES

LINK_R, MAX_LINKS = 12, 8
STEP = 0.2
KINDS = set(DEV) | INPUTS | OUTS
FLOORS = tuple(k for k, v in DEV.items() if v[5].get("floor"))
DIRS = {k for k, v in DEV.items() if v[5].get("dir")}
MEALS = ("cooked_meat", "cooked_fish", "vegetable_soup", "mushroom_soup", "rice_beans", "stir_fry", "omelette", "grilled_fish",
         "swamp_stew", "snow_broth", "tomato_soup", "broccoli_soup", "beet_soup", "pea_rice", "menemen", "stuffed_pepper",
         "cabbage_roll", "karniyarik", "cooked_crab", "grilled_shrimp", "grilled_octopus", "roasted_corn", "baked_potato", "fries")
FIRE = ((1.0, .45, .4), (.45, .8, 1.0), (1.0, .85, .35), (.6, 1.0, .55), (.95, .55, 1.0))


def register():
    from .. import equipment as EQ, npcs, world as W
    from ..recipes import STATIONS
    if "lever43" in ITEMS:
        return
    for k, (nm, desc, needs, st, n, q) in DEV.items():
        W.OBJ_SPECS[k] = dict({"hp": 8, "block": bool(q.get("block"))}, **{a: q[a] for a in ("floor", "light") if a in q})
        W.STRUCTURES.add(k)
        d = {"name": nm, "cat": "placeable", "stack": 1 if q.get("slots") else 20, "place": k, "desc": desc, "value": 10}
        if q.get("station"):
            d["sub"] = "station"
            STATIONS[k] = {"name": nm, "object": k, "range": 2.5}
            EQ.STATION_DEFS.setdefault(k, (nm, desc))
        if q.get("slots"):
            W.STORAGE[k] = q["slots"]
        if q.get("light") and isinstance(W.GLOW_KINDS, set):
            W.GLOW_KINDS.add(k)
        EQ._reg_item(k, d)
        EQ._reg_recipe("mk_" + k, k, needs, st, 3.0, n)
        npcs.PRICE.setdefault(k, 10)
    EQ._reg_item("any_meal43", {"name": "Herhangi bir pişmiş yemek", "cat": "resource", "stack": 1, "hidden": True,
                                "desc": "Tariflerde herhangi bir pişmiş yemek kullanılabilir.", "group": [m for m in MEALS if m in ITEMS]})
    for k, (nm, desc, needs, st, n, q) in ITEM43.items():
        EQ._reg_item(k, dict({"name": nm, "desc": desc, "value": 8}, **q))
        EQ._reg_recipe("mi_" + k, k, needs, st, 3.0, n)
        npcs.PRICE.setdefault(k, 8)
    EQ._reg_recipe("filter43", "boiled_water", {"bowl_water": 1}, "water_filter43", 2.0, 1)


# ====================================================================== bağlar
def label(o):
    return ITEMS.get(o["kind"], {}).get("name", o["kind"])


def can_out(o):
    return o["kind"] in INPUTS or o["kind"] in GATES


def can_in(o):
    return o["kind"] in GATES or o["kind"] in OUTS


def mech_near(g):
    """Bağlantı Aleti'nin hedefi: önündeki karo, yoksa bir karo çevresindeki en yakın devre parçası (zemin parçaları da)."""
    p, w = g.player, g.world
    fx, fy = g.front_tile()
    best, bd = None, 9e9
    for y in range(fy - 1, fy + 2):
        for x in range(fx - 1, fx + 2):
            for o in (w.obj_at(x, y), w.floor_at(x, y)):
                if o is not None and o["kind"] in KINDS:
                    q = abs(x - fx) + abs(y - fy) + (0.5 if o["kind"] in FLOORS else 0)
                    if q < bd:
                        best, bd = o, q
    return best if best is not None and math.hypot((best["tx"] + .5) * TILE - p.x, (best["ty"] + .5) * TILE - p.y) < 90 else None


def link(g, a, b):
    """a → b bağını kurar ya da çözer. Dönüş: mesaj."""
    if a is b:
        return "Bağlantı iptal edildi."
    if not can_out(a) and can_out(b) and can_in(a):
        a, b = b, a                                        # ters sırada dokunulduysa da çalışır
    if not can_out(a):
        return "%s güç vermez. Kol, Düğme, Sensör, Pil ya da mantık kapısından başla." % label(a)
    if not can_in(b):
        return "%s güç almaz." % label(b)
    ln = a["data"].setdefault("ln", [])
    if b["id"] in ln:
        ln.remove(b["id"])
        g.world.mark_changed(a)
        if not any(b["id"] in (o["data"].get("ln") or ()) for o in g.world.objects.values()):
            b["data"].pop("sig", None)
            g.world.mark_changed(b)
        return "%s ile %s arasındaki bağ çözüldü." % (label(a), label(b))
    if abs(a["tx"] - b["tx"]) > LINK_R or abs(a["ty"] - b["ty"]) > LINK_R:
        return "Çok uzak: en çok %d kare." % LINK_R
    if len(ln) >= MAX_LINKS:
        return "%s en çok %d parçaya bağlanır." % (label(a), MAX_LINKS)
    ln.append(b["id"])
    g.world.mark_changed(a)
    return "%s, %s ile bağlandı." % (label(a), label(b))


def use_link(g):
    o = mech_near(g)
    p = g.player
    first = getattr(p, "link43", None)
    if o is None:
        if first:
            p.link43 = None
            g.msg("Bağlantı iptal edildi.", 1.5)
        else:
            g.msg("Önünde bağlanacak bir parça yok.", 1.8)
        return
    a = g.world.objects.get(first) if first else None
    if a is None:
        p.link43 = o["id"]
        g.sound("click")
        g.msg("%s seçildi. Şimdi bağlanacak parçanın önünde Kullan." % label(o), 3.0)
        return
    p.link43 = None
    g.sound("place")
    g.msg(link(g, a, o), 2.5)
    g.__dict__.pop("_mech43", None)


# ====================================================================== sinyal
def index(g):
    """Yüklü devre parçaları; 1 saniyede bir ya da nesne sayısı değişince yenilenir."""
    c = g.__dict__.get("_mech43")
    w = g.world
    if c is None or c["w"] is not w or c["n"] != len(w.objects) or not 0 <= g.play_time - c["t"] < 1.0:
        old = c["mem"] if c is not None and c["w"] is w else {}
        devs = [o for o in w.objects.values() if o["kind"] in KINDS]
        inp = {}
        for o in devs:
            for t in o["data"].get("ln") or ():
                inp.setdefault(t, []).append(o)
        c = g._mech43 = {"w": w, "n": len(w.objects), "t": g.play_time, "devs": devs, "inp": inp, "mem": old}
    return c


def bodies(g):
    """Devrenin gördüğü bedenler: (x, y, nesne, tür) — oyuncular ve canlılar."""
    acts = g.actors_here() if getattr(g, "guests", None) else None
    if acts:
        for a in acts:
            pl = g.actor_state(a, "player")
            if pl is not None:
                yield pl.x, pl.y, a, "p"
    else:
        yield g.player.x, g.player.y, None, "p"
    for a in g.animals.animals:
        if a.alive and not a.ambient:
            yield a.x, a.y, a, "a"


def hostile(a):
    from ..entities import HOSTILE_AI
    return a.spec["ai"] in HOSTILE_AI and not a.pet


def beam(w, o):
    """Işın Sensörü'nün gördüğü karolar: 8 kare, aynada döner, engelde biter."""
    dx, dy = DIRV[o["data"].get("d", "right")]
    x, y = o["tx"], o["ty"]
    out = []
    for _ in range(8 * 3):
        x, y = x + dx, y + dy
        q = w.obj_at(x, y)
        if q is not None and q["kind"] == "wall_mirror":
            m = DIRV[q["data"].get("d", "right")]
            if m == (-dx, -dy) or m == (dx, dy):
                break
            dx, dy = m
            out.append((x, y))
            continue
        if w.tile_blocked(x, y) or len(out) >= 16:
            break
        out.append((x, y))
    return out


def set_on(g, o, v, key="on"):
    if bool(o["data"].get(key)) != bool(v):
        o["data"][key] = bool(v)
        g.world.mark_changed(o)
        return True
    return False


def signals(g, c):
    w, now, mem = g.world, g.play_time, c["mem"]
    occ = {}
    for x, y, _o, _k in bodies(g):
        occ[(int(x // TILE), int(y // TILE))] = 1
    prev = {o["id"]: bool(o["data"].get("on")) for o in c["devs"]}
    for o in c["devs"]:
        k, d = o["kind"], o["data"]
        if k in INPUTS:
            if k == "button43":
                v = d.get("till", -1) > now
                if d.get("till", -1) > now + 5:
                    d["till"] = now
            elif k == "battery43":
                v = True
            elif k == "day_sensor":
                v = g.is_night() != bool(d.get("inv"))
            elif k == "pressure_plate":
                v = (o["tx"], o["ty"]) in occ or any(int(q["x"] // TILE) == o["tx"] and int(q["y"] // TILE) == o["ty"] for q in w.drops)
            elif k == "beam_sensor":
                v = any(t in occ for t in beam(w, o))
            else:
                continue                                      # Kol: dokununca değişir; Ayna: sinyal vermez
            set_on(g, o, v)
        elif k in GATES:
            src = c["inp"].get(o["id"], ())
            q = [prev.get(s["id"], False) for s in src]
            m = mem.setdefault(o["id"], {})
            if k == "gate_and":
                v = bool(q) and all(q)
            elif k == "gate_or":
                v = any(q)
            elif k == "gate_not":
                v = bool(q) and not any(q)
            elif k == "latch43":
                v = bool(d.get("on"))
                if any(q) and not m.get("p"):
                    v = not v
                m["p"] = any(q)
            elif k == "timer43":
                s = TIMES[d.get("s", 1) % len(TIMES)]
                run = not q or any(q)
                if not run:
                    m["t"] = now + s
                    v = False
                else:
                    if not now - 1 <= m.get("t", now + s) <= now + s:
                        m["t"] = now + s
                    if now >= m.setdefault("t", now + s):
                        m["t"], m["on"] = now + s, now + min(0.6, s * 0.5)
                    v = m.get("on", -1) > now
            else:                                              # Geciktirici
                s = TIMES[d.get("s", 1) % len(TIMES)]
                h = m.setdefault("h", [])
                if not h or h[-1][1] != any(q):
                    h.append((now, any(q)))
                    del h[:-12]
                v = bool(d.get("on"))
                for t, x in h:
                    if t + s <= now:
                        v = x
            set_on(g, o, v)
    # çıkışlar: bağlı kaynaklardan biri açıksa güç var
    for o in c["devs"]:
        if o["kind"] in OUTS:
            src = c["inp"].get(o["id"])
            if src:
                set_on(g, o, any(s["data"].get("on") for s in src), "sig")
                o["data"]["wired"] = 1
            elif "sig" in o["data"] or o["data"].get("wired"):
                o["data"].pop("sig", None)
                o["data"].pop("wired", None)
                w.mark_changed(o)


def powered(o):
    """Bağsız parça hep çalışır; bağlı parça yalnız güç varken."""
    return bool(o["data"].get("sig")) if o["data"].get("wired") else True


# ====================================================================== çıkışlar
def near_hostiles(g, x, y, r):
    for a in g.animals.animals:
        if a.alive and not a.ambient and hostile(a) and (a.x - x) ** 2 + (a.y - y) ** 2 < r * r:
            yield a


def hurt(g, a, dmg):
    if g.animals.hit(a, dmg):
        g._loot_animal(a)


def explode_mine(g, o):
    cx, cy = (o["tx"] + .5) * TILE, (o["ty"] + .5) * TILE
    g.world.remove_object(o)
    g.burst(cx, cy, (1.0, .45, .15), 16)
    g.burst(cx, cy, (1.0, .8, .3), 8)
    g.sound("crumble")
    for a in list(near_hostiles(g, cx, cy, 2.4 * TILE)):
        hurt(g, a, 30)
    for b in getattr(g, "bosses", []):
        if b.alive and (b.x - cx) ** 2 + (b.y - cy) ** 2 < (2.6 * TILE) ** 2 and hasattr(g, "hit_boss"):
            g.hit_boss(b, 20)


def launcher(g, o, edge):
    d = o["data"]
    if d.get("ammo", 0) <= 0 or d.get("cd", 0) > g.play_time:
        return
    dx, dy = DIRV[d.get("d", "right")]
    cx, cy = (o["tx"] + .5) * TILE, (o["ty"] + .5) * TILE
    tgt, bd = None, 9e9
    for a in near_hostiles(g, cx, cy, 8 * TILE):
        ax, ay = a.x - cx, a.y - cy
        f, s = ax * dx + ay * dy, abs(ax * dy - ay * dx)
        if f > 0 and s < 20 and f < bd:
            tgt, bd = a, f
    if tgt is None and not edge or (d.get("wired") and not d.get("sig")):
        return
    d["ammo"] -= 1
    d["cd"] = g.play_time + 1.0
    g.world.mark_changed(o)
    g.sound("shoot")
    dist = min(bd, 8 * TILE)
    g.projectiles.append({"x": cx + dx * 18, "y": cy + dy * 18, "vx": dx * 420.0, "vy": dy * 420.0, "left": dist, "dmg": 0, "owner": "mech",
                          "kind": "bow", "cause": "", "effect": None})
    if tgt is not None:
        hurt(g, tgt, 9)


def containers(g, tx, ty):
    from ..world import STORAGE
    o = g.world.obj_at(tx, ty)
    return o if o is not None and o["kind"] in STORAGE and o["kind"] not in ("safe43", "lock_chest", "bond_chest") else None


def put_item(g, o, slot):
    """Eşyayı kaba koyar → yerleşti mi."""
    if g.open_chest is o:
        return False
    inv = g.chest_inventory(o)
    if len(slot) > 2:
        i = next((i for i, s in enumerate(inv.slots) if s is None), None)
        if i is None:
            return False
        inv.slots[i] = list(slot)
    elif inv.add(slot[0], slot[1]):
        return False
    g.store_chest(o, inv)
    return True


def station_out(o):
    return o["data"].get("out") if isinstance(o["data"].get("out"), list) else None


def mover(g, o):
    d = o["data"]
    if d.get("cd", 0) > g.play_time:
        return
    d["cd"] = g.play_time + 1.0
    dx, dy = DIRV[d.get("d", "right")]
    w = g.world
    bx, by, fx, fy = o["tx"] - dx, o["ty"] - dy, o["tx"] + dx, o["ty"] + dy
    dst, belt = containers(g, fx, fy), w.floor_at(fx, fy)
    belt = belt if belt is not None and belt["kind"] == "conveyor43" else None
    if dst is None and belt is None:
        return
    src = w.obj_at(bx, by)
    items = None
    if src is not None and g.open_chest is not src:
        if containers(g, bx, by) is not None:
            items = src["data"].get("items")
        elif station_out(src):
            items = src["data"]["out"]
    i = next((i for i, s in enumerate(items or ()) if s), None)
    if i is not None:
        s = items[i]
        one = [s[0], 1] if len(s) < 3 else list(s)
    else:
        q = next((q for q in w.drops if q["delay"] <= 0 and int(q["x"] // TILE) == bx and int(q["y"] // TILE) == by), None)
        if q is None:
            return
        one = [q["item"], 1] if "dur" not in q else [q["item"], 1, q["dur"]] + ([q["meta"]] if "meta" in q else [])
    if dst is not None:
        if not put_item(g, dst, one):
            return
    else:
        w.spawn_drop(one, (fx + .5) * TILE, (fy + .5) * TILE, delay=0.2)
    if i is not None:
        if len(s) > 2 or s[1] <= 1:
            items[i] = None
        else:
            s[1] -= 1
        w.mark_changed(src)
    else:
        q["n"] -= 1
        if q["n"] <= 0:
            w.drops.remove(q)
    d["sw"] = g.play_time
    w.mark_changed(o)


def harvester(g, o):
    from ..farming import CROPS
    d = o["data"]
    if d.get("cd", 0) > g.play_time:
        return
    d["cd"] = g.play_time + 4.0
    w = g.world
    box = next((c for c in (containers(g, o["tx"] + a, o["ty"] + b) for a, b in DIRV.values()) if c is not None), None)
    n = 0
    for y in range(o["ty"] - 3, o["ty"] + 4):
        for x in range(o["tx"] - 3, o["tx"] + 4):
            f = w.floor_at(x, y)
            if f is None or f["kind"] != "farmland" or not f["data"].get("crop") or f["data"].get("g", 0) < 1.0:
                continue
            fd = f["data"]
            c = CROPS[fd["crop"]]
            it, lo, hi = c["yield"]
            k = g.rng.randint(lo, hi)
            if box is None or not put_item(g, box, [it, k]):
                w.spawn_drop([it, k], (x + .5) * TILE, (y + .5) * TILE, delay=0.5)
            fd["g"] = c.get("regrow") or 0.0                       # tek ürünlükler yeniden ekilir
            fd["t"] = g.play_time
            w.mark_changed(f)
            n += k
    if n:
        d["sw"] = g.play_time
        g.sound("harvest")
        g.burst((o["tx"] + .5) * TILE, (o["ty"] + .5) * TILE, (.6, .8, .3), 4)
        w.mark_changed(o)


# ====================================================================== su
def water_net(g, c):
    """Çalışan pompalardan borularla ulaşılan karolar (3 saniyede bir)."""
    m = c["mem"]
    if 0 <= g.play_time - m.get("_wt", -99) < 3.0 and "_wet" in m:
        return m["_wet"]
    w, wet = g.world, set()
    for o in c["devs"]:
        if o["kind"] != "water_pump" or not powered(o):
            continue
        if not w.water_near((o["tx"] + .5) * TILE, (o["ty"] + .5) * TILE, 60):
            set_on(g, o, False)
            continue
        set_on(g, o, True)
        todo = [(o["tx"], o["ty"])]
        wet.add(todo[0])
        while todo and len(wet) < 600:
            x, y = todo.pop()
            for dx, dy in DIRV.values():
                q = (x + dx, y + dy)
                if q in wet:
                    continue
                f = w.floor_at(*q)
                b = w.obj_at(*q)
                if f is not None and f["kind"] == "water_pipe":
                    wet.add(q)
                    todo.append(q)
                elif b is not None and b["kind"] in ("water_tap", "sprinkler43"):
                    wet.add(q)
    m["_wt"], m["_wet"] = g.play_time, wet
    return wet


def supplied(g, o):
    return (o["tx"], o["ty"]) in (index(g)["mem"].get("_wet") or ())


def sprinkle(g, o, wet):
    from ..config import DAY_LENGTH
    d = o["data"]
    if d.get("cd", 0) > g.play_time:
        return
    d["cd"] = g.play_time + 8.0
    piped = (o["tx"], o["ty"]) in wet
    if not piped and d.get("w", 0) <= 0:
        return
    n = 0
    for y in range(o["ty"] - 2, o["ty"] + 3):
        for x in range(o["tx"] - 2, o["tx"] + 3):
            f = g.world.floor_at(x, y)
            if f is not None and f["kind"] == "farmland" and f["data"].get("w", -1) < g.play_time + 60:
                f["data"]["w"] = g.play_time + DAY_LENGTH * 0.5
                g.world.mark_changed(f)
                n += 1
    if n:
        if not piped:
            d["w"] -= 1
        d["sw"] = g.play_time
        g.world.mark_changed(o)


# ====================================================================== adım
def tick(g, dt):
    g._mech43_t = g.__dict__.get("_mech43_t", 0.0) + dt
    if g._mech43_t < STEP:
        return
    step, g._mech43_t = min(0.5, g._mech43_t), 0.0
    c = index(g)
    if not c["devs"]:
        return
    was = {o["id"]: bool(o["data"].get("sig")) for o in c["devs"] if o["kind"] in OUTS}
    signals(g, c)
    wet = water_net(g, c)
    w, now = g.world, g.play_time
    for o in c["devs"]:
        k, d = o["kind"], o["data"]
        if k not in OUTS or w.objects.get(o["id"]) is not o:
            continue
        edge = bool(d.get("sig")) and not was.get(o["id"])
        cx, cy = (o["tx"] + .5) * TILE, (o["ty"] + .5) * TILE
        if k == "arrow_launcher":
            launcher(g, o, edge)
        elif k == "electric_fence":
            if d.get("sig") and d.get("cd", 0) <= now:
                for a in list(near_hostiles(g, cx, cy, 1.35 * TILE)):
                    d["cd"] = now + 1.0
                    hurt(g, a, 5)
                    g.burst(a.x, a.y, (.6, .85, 1.0), 5)
                    g.sound("zap")
        elif k == "poison_trap":
            if d.get("cd", 0) <= now and powered(o):
                for a in list(near_hostiles(g, cx, cy, 20)):
                    d["cd"] = now + 4.0
                    g.__dict__.setdefault("_pois43", []).append([a.uid, 5, now + 1.0])
                    g.burst(cx, cy, (.5, .9, .3), 8)
                    g.sound("trap")
                    w.mark_changed(o)
                    break
        elif k == "ember_mine":
            if edge or (not d.get("wired") and next(near_hostiles(g, cx, cy, 20), None) is not None):
                explode_mine(g, o)
        elif k == "silver_bell":
            if edge:
                g.sound("bell")
                d["sw"] = now
                w.mark_changed(o)
            if g.is_night():
                for a in near_hostiles(g, cx, cy, 9 * TILE):
                    a.angry = 0
                    a.flee_timer = max(a.flee_timer, 0.6)
                    g.animals._flee_from(a, cx, cy)
        elif k == "mover_arm":
            if powered(o):
                mover(g, o)
        elif k == "harvester43":
            if powered(o):
                harvester(g, o)
        elif k == "sprinkler43":
            if powered(o):
                sprinkle(g, o, wet)
        elif k == "launch_pad":
            pass
        elif k == "rail_switch":
            if edge:
                d["d"] = NEXT[d.get("d", "right")]
                w.mark_changed(o)
        elif k == "lamp":
            lit = not d.get("wired") or bool(d.get("sig"))
            (w.lamps.add if lit else w.lamps.discard)(o["id"])
        elif k == "star_lantern":
            (w.glows.add if powered(o) else w.glows.discard)(o["id"])
        elif k in ("mech_door", "blast_door", "wood_door"):
            if d.get("wired"):
                want = "open" if d.get("sig") else "closed"
                if o["state"] != want and not (want == "closed" and any(
                        int(x // TILE) == o["tx"] and int(y // TILE) == o["ty"] for x, y, _q, _k in bodies(g))):
                    o["state"] = want
                    g.sound("open")
                    w.mark_changed(o)
            elif k == "blast_door":
                want = "open" if any(abs(x - cx) < 48 and abs(y - cy) < 48 for x, y, _q, kk in bodies(g) if kk == "p") else "closed"
                if o["state"] != want and not (want == "closed" and any(
                        int(x // TILE) == o["tx"] and int(y // TILE) == o["ty"] for x, y, _q, _k in bodies(g))):
                    o["state"] = want
                    w.mark_changed(o)
        elif k == "bear_trap":
            if edge:
                d["sprung"] = False
                w.mark_changed(o)
        elif k == "spike_trap":
            if edge:
                d["uses"] = max(d.get("uses", 8), 8)
                for a in list(near_hostiles(g, cx, cy, 22)):
                    hurt(g, a, 10)
                g.sound("trap")
                w.mark_changed(o)
        elif k == "tnt":
            if edge:
                g.ignite_tnt(o)
    ps = g.__dict__.get("_pois43")
    if ps:
        for q in list(ps):
            if q[2] <= now:
                a = g.animals._by_uid(q[0])
                q[1], q[2] = q[1] - 1, now + 1.0
                if a is None or not a.alive or q[1] <= 0:
                    ps.remove(q)
                if a is not None and a.alive:
                    hurt(g, a, 3)
                    g.burst(a.x, a.y, (.5, .9, .3), 2)


def belts(g, dt):
    """Her karede: Yürüyen Bant üstündekileri taşır, Sıçrama Pedi fırlatır."""
    c = g.__dict__.get("_mech43")
    if c is None or c["w"] is not g.world:
        return
    w = g.world
    b = {(o["tx"], o["ty"]): o for o in c["devs"] if o["kind"] == "conveyor43" and powered(o)}
    if b:
        v = 58.0 * dt
        for q in list(w.drops):
            o = b.get((int(q["x"] // TILE), int(q["y"] // TILE)))
            if o is None:
                continue
            dx, dy = DIRV[o["data"].get("d", "right")]
            cx, cy = (o["tx"] + .5) * TILE, (o["ty"] + .5) * TILE
            q["vx"] = q["vy"] = 0.0
            nx, ny = o["tx"] + dx, o["ty"] + dy
            at_end = (q["x"] - cx) * dx + (q["y"] - cy) * dy > 10
            if at_end and (nx, ny) not in b:
                box = containers(g, nx, ny)
                if box is not None:
                    if q["delay"] <= 0 and put_item(g, box, [q["item"], q["n"]] + ([q["dur"]] if "dur" in q else []) + (
                            [q["meta"]] if "meta" in q and "dur" in q else [])):
                        w.drops.remove(q)
                    continue
                if w.tile_blocked(nx, ny):
                    continue
            q["x"] += dx * v + (cx - q["x"]) * min(1.0, 6 * dt) * (dx == 0)
            q["y"] += dy * v + (cy - q["y"]) * min(1.0, 6 * dt) * (dy == 0)
            q["delay"] = max(q["delay"], 0.0)
        for a in g.animals.animals:
            o = b.get((int(a.x // TILE), int(a.y // TILE))) if a.alive and not a.ambient else None
            if o is not None:
                dx, dy = DIRV[o["data"].get("d", "right")]
                if not w.collides(a.x + dx * v, a.y + dy * v, a.radius):
                    a.x += dx * v
                    a.y += dy * v
    acts = g.actors_here() if getattr(g, "guests", None) else [None]
    for a in acts:
        p = g.player if a is None else g.actor_state(a, "player")
        if p is None or p.health <= 0:
            continue
        h = getattr(p, "hop43", None)
        if h:
            h[4] += dt / h[5]
            t = min(1.0, h[4])
            p.x, p.y = h[0] + (h[2] - h[0]) * t, h[1] + (h[3] - h[1]) * t
            if t >= 1.0:
                p.hop43 = None
            continue
        if (g.ride if a is None else g.actor_state(a, "ride")) or (g.boat if a is None else g.actor_state(a, "boat")) is not None:
            continue
        key = (int(p.x // TILE), int(p.y // TILE))
        o = b.get(key)
        if o is not None:
            dx, dy = DIRV[o["data"].get("d", "right")]
            if not w.collides(p.x + dx * v, p.y + dy * v, p.radius):
                p.x += dx * v
                p.y += dy * v
        q = w.obj_at(*key)
        if q is not None and q["kind"] == "launch_pad" and powered(q) and getattr(p, "pad43", None) != key:
            dx, dy = DIRV[q["data"].get("d", "right")]
            for n in range(6, 1, -1):
                x, y = (key[0] + dx * n + .5) * TILE, (key[1] + dy * n + .5) * TILE
                if not w.collides(x, y, p.radius):
                    p.hop43 = [p.x, p.y, x, y, 0.0, 0.16 * n]
                    g.sound("jump")
                    g.burst(p.x, p.y, (.8, .8, .7), 5)
                    break
        p.pad43 = key if q is not None and q["kind"] == "launch_pad" else None


# ====================================================================== dokunma ve kullanma
def tap(g, o):
    """Devre parçasına dokunma. True: işlendi."""
    k, d, w = o["kind"], o["data"], g.world
    it = g.selected_item()
    if k == "lever43":
        set_on(g, o, not d.get("on"))
        g.sound("click")
    elif k == "button43":
        d["till"] = g.play_time + 2.0
        set_on(g, o, True)
        g.sound("click")
    elif k == "day_sensor":
        d["inv"] = not d.get("inv")
        w.mark_changed(o)
        g.msg("%s olunca güç verir." % ("Gündüz" if d["inv"] else "Gece"), 2.0)
    elif k in ("timer43", "delay43"):
        d["s"] = (d.get("s", 1) + 1) % len(TIMES)
        w.mark_changed(o)
        g.sound("click")
        g.msg("%s: %d saniye." % (label(o), TIMES[d["s"]]), 2.0)
    elif k == "arrow_launcher" and it and tool_base(it) == "arrow" or k == "arrow_launcher" and it == "arrow":
        s = g.inventory.slots[g.hotbar_index]
        n = min(s[1], 64 - d.get("ammo", 0))
        if n <= 0:
            g.msg("Ok Fırlatıcı dolu (64 ok).", 1.8)
            return True
        g.inventory.remove_from_slot(g.hotbar_index, n)
        d["ammo"] = d.get("ammo", 0) + n
        w.mark_changed(o)
        g.sound("place")
        g.msg("%d ok kondu, içinde %d ok var." % (n, d["ammo"]), 2.0)
    elif k == "sprinkler43" and it in ("bowl_water", "boiled_water", "watering_can"):
        if it == "watering_can":
            s = g.inventory.slots[g.hotbar_index]
            if len(s) < 3 or s[2] <= 0:
                g.msg("Sulama kabı boş.", 1.8)
                return True
            s[2] -= 1
            g.inventory._changed()
        else:
            g.inventory.remove_from_slot(g.hotbar_index, 1)
            g.give({"wooden_bowl": 1})
        d["w"] = min(40, d.get("w", 0) + 8)
        w.mark_changed(o)
        g.sound("pour")
        g.msg("Sulayıcıda %d sulamalık su var." % d["w"], 2.0)
    elif k == "sprinkler43":
        g.msg("Borudan su geliyor." if supplied(g, o) else "%d sulamalık su var. Boru bağla ya da su dolu kaseyle doldur." % d.get("w", 0), 2.5)
    elif k == "water_tap":
        if not supplied(g, o):
            g.msg("Su gelmiyor. Suyun yanına Pompa kur, borularla Musluğa bağla.", 2.8)
        elif it == "wooden_bowl":
            g.inventory.remove_from_slot(g.hotbar_index, 1)
            g.give({"bowl_water": 1})
            g.sound("pour")
        elif it == "watering_can":
            s = g.inventory.slots[g.hotbar_index]
            while len(s) < 3:
                s.append(0)
            s[2] = ITEMS["watering_can"]["durability"]
            g.inventory._changed()
            g.sound("pour")
            g.msg("Sulama kabı dolduruldu.", 1.5)
        else:
            g.drink_from_well()
    elif k == "safe43":
        from .chests43 import is_owner
        if not is_owner(g, o):
            g.msg("Bu Kasa'yı yalnız kuran açabilir.", 2.0)
            return True
        return False
    elif k in DIRS and k != "conveyor43":
        if k == "arrow_launcher" and not d.get("ammo"):
            g.msg("Boş. Eline ok alıp dokun.", 2.0)
        d["d"] = NEXT[d.get("d", "right")]
        w.mark_changed(o)
        g.sound("click")
    elif k in DEV and k not in ("icebox43", "water_filter43"):
        g.msg("%s: %s" % (label(o), DEV[k][1]), 3.0)
    else:
        return False
    return True


def use_item(g, it):
    if it == "firework43":
        p = g.player
        for _ in range(4):
            x, y = p.x + g.rng.uniform(-110, 110), p.y + g.rng.uniform(70, 190)
            c = FIRE[g.rng.randrange(len(FIRE))]
            for _i in range(3):
                g.burst(x, y, c, 14)
        g.sound("sfx_firework43")
        return True
    if it == "bug_spray":
        fx, fy = g.front_tile()
        n = 0
        for y in range(fy - 1, fy + 2):
            for x in range(fx - 1, fx + 2):
                f = g.world.floor_at(x, y)
                if f is not None and f["kind"] == "farmland":
                    f["data"]["spray"], f["data"]["sick"] = g.day + 3, False
                    g.world.mark_changed(f)
                    n += 1
        if not n:
            g.msg("Böcek İlacı'nı tarlanın önünde kullan.", 2.0)
            return False
        g.sound("pour")
        g.msg("%d tarla 3 gün korunuyor." % n, 2.0)
        return True
    return False


ROOM_R = 3                                              # kendisi ortada 7x7 kare


def room_air(g):
    """(ısınıyor, serinliyor): Yakut Soba / Serinletici yalnız 7x7 karede ve yalnız kendi kapalı odasında etkilidir."""
    w, p = g.world, g.player
    tx, ty = int(p.x // TILE), int(p.y // TILE)
    found = []
    for y in range(ty - ROOM_R, ty + ROOM_R + 1):
        for x in range(tx - ROOM_R, tx + ROOM_R + 1):
            o = w.obj_at(x, y)
            if o is not None and o["kind"] in ("ruby_stove", "cooler43") and powered(o):
                found.append((o["kind"], x, y))
    if not found:
        return False, False
    closed, tiles = w.enclosed(tx, ty)
    if not closed:
        return False, False
    kinds = {k for k, x, y in found if (x, y) in tiles}
    return "ruby_stove" in kinds, "cooler43" in kinds


def blastproof(o):
    return o["kind"] in ("safe43", "blast_door") or str((o.get("data") or {}).get("wood") or "").startswith("obsidian")


def install(Game):
    register()
    from ..world import World
    from . import farm43
    # ------------------------------------------------ dünya
    _can = World.can_place

    def can_place(self, kind, tx, ty):
        if kind in ("rail_boost", "rail_switch"):
            return self.is_rail(tx, ty) and (tx, ty) not in self.tile_obj
        return _can(self, kind, tx, ty)
    World.can_place = can_place
    _pl = World.place

    def place(self, kind, *a, **k):
        o = _pl(self, kind, *a, **k)
        if kind == "star_lantern":
            self.glows.add(o["id"])
        elif kind == "blast_door":
            o["state"] = "closed"
        return o
    World.place = place
    _ob = World.obj_blocks

    def obj_blocks(self, obj):
        if obj["kind"] == "blast_door" and obj["state"] == "open":
            return False
        return _ob(self, obj)
    World.obj_blocks = obj_blocks
    # ------------------------------------------------ oyun döngüsü
    _um = Game._update_mechanics

    def _update_mechanics(self, dt):
        tick(self, dt)
        _um(self, dt)
        belts(self, dt)
    Game._update_mechanics = _update_mechanics
    _ps = Game.place_selected

    def place_selected(self):
        it = self.selected_item()
        kind = ITEMS.get(it or "", {}).get("place")
        prev = self.placement_preview() if kind in DEV else None
        r = _ps(self)
        if r and prev:
            w = self.world
            o = w.floor_at(prev[1], prev[2]) if kind in FLOORS else w.obj_at(prev[1], prev[2])
            if o is not None and o["kind"] == kind:
                if kind in DIRS:
                    o["data"]["d"] = self.player.dir if self.player.dir in DIRV else "right"
                if kind == "safe43":
                    from .chests43 import who
                    o["data"]["own"] = who(self)
                w.mark_changed(o)
        return r
    Game.place_selected = place_selected
    _io = Game._interact_object

    def _interact_object(self, obj):
        if (obj["kind"] in DEV) and (not self._demolish_tool() or obj["kind"] in ("lever43", "button43") and
                                     ITEMS[self._demolish_tool()].get("sub") != "hammer"):
            if tap(self, obj):
                return None
        elif obj["kind"] == "safe43":
            from .chests43 import is_owner
            if not is_owner(self, obj):
                self.msg("Kasa'yı yalnız kuran sökebilir.", 2.0)
                return None
        elif obj["kind"] == "wood_door" and obj["data"].get("wired") and not self._demolish_tool():
            self.msg("Bu kapı devreye bağlı.", 1.8)
            return None
        return _io(self, obj)
    Game._interact_object = _interact_object
    _us = Game.use_selected

    def use_selected(self):
        it = self.selected_item()
        u = ITEMS.get(it or "", {}).get("use")
        if u in ("link43", "mech43") and not getattr(self, "ghost", False):
            if u == "link43":
                use_link(self)
            elif use_item(self, it):
                self.inventory.remove_from_slot(self.hotbar_index, 1)
            return
        return _us(self)
    Game.use_selected = use_selected
    _ca = Game.context_action

    def context_action(self):
        if ITEMS.get(self.selected_item() or "", {}).get("use") in ("link43", "mech43") and not self.dead:
            return "use"
        return _ca(self)
    Game.context_action = context_action
    # ------------------------------------------------ patlama, ölüm, ısı, ekin
    _dd = Game._drop_on_death

    def _drop_on_death(self):
        if self.inventory.count("wish_stone") > 0:
            self.inventory.remove("wish_stone", 1)
            self.corpse_note = "Dilek Taşı eşyalarını korudu ve ufalandı."
            return
        _dd(self)
    Game._drop_on_death = _drop_on_death
    _st = Game.update_status

    def update_status(self):
        _st(self)
        hot, cold = room_air(self)
        if hot:
            self.warm = True
        self.player.cool43 = cold
    Game.update_status = update_status
    _te = Game.season_temp

    def season_temp(self):
        t = _te(self)
        if getattr(self.player, "cool43", False) and (self.climate() in ("hot", "tropical") or self.season == "summer"):
            t -= 12.0
        return t
    Game.season_temp = season_temp
    _pt = farm43.guarded

    def guarded(g, tx, ty):
        f = g.world.floor_at(tx, ty)
        if f is not None and f["kind"] == "farmland" and f["data"].get("spray", -1) >= g.day:
            return True
        return _pt(g, tx, ty)
    farm43.guarded = guarded
    _uf = Game.update_farming

    def update_farming(self, dt):
        r = _uf(self, dt)
        c = self.__dict__.get("_farm43")
        if c is not None and self._farm_t == 0.0:
            for o in self.world.objects.values():
                if o["kind"] == "farmland" and o["data"].get("sick") and o["data"].get("spray", -1) >= self.day:
                    o["data"]["sick"] = False
        return r
    Game.update_farming = update_farming
