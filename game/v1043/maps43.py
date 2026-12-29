"""1.0.0.4.3 terk edilmiş kamplar (52 biyom) ve yer gösteren haritalar.

Kamplar 1.0.0.4.2 yapı düzeninin yeni bir üreticisidir (sites.PROVIDERS "camp43"); eskiden görünmeyen, yalnız işaret
olan 1.0.0.3.5 kamplarının yerini alır. Haritalar: Hazine (gömülü sandık), Tapınak, Damar, Yapı (tek yapı, adında yazar)."""

import json
import math
import os
import random

from ..config import TILE
from ..items import ITEMS
from ..v1042 import sites as S
from ..v1042.layouts import PIECES, Sketch
from ..world import derive_seed, hash2
from . import camp_data as D

CELL, CHANCE = 88, 0.62
CAVE_CELL, CAVE_CHANCE = 88, 0.62
OLD_PAD = 34
COMMON = ("green_forest", "meadow", "dense_forest", "autumn_forest", "snowy_forest", "savanna", "desert", "tundra", "swamp",
          "rocky_mountains", "snowy_mountains", "tropical_forest")


# ====================================================================== kamp
def sketch(rng, b):
    _nm, sh, props, _l = D.CAMPS[b]
    s = Sketch(rng)
    s.put(0, 2, "k_" + sh)
    s.put(0, -1, "firepit" if "stew" not in props else "k_stew")
    side = rng.choice((-1, 1))
    s.put(3 * side, 2, "k_chest")
    spots = [(-3 * side, 1), (-3, -1), (3, -1), (-2, -3), (2, -3)]
    rng.shuffle(spots)
    for q in props:
        if q != "stew":
            for i, (x, y) in enumerate(spots):
                if s.put(x, y, "k_" + q):
                    spots.pop(i)
                    break
    for y in range(-3, 3):
        for x in range(-4, 5):
            s.clear.add((x, y))
    return s


def camp_plan(w, cx, cy):
    d = getattr(w, "depth", 0)
    s = derive_seed(w.seed, "camp43-%d" % d)
    k = getattr((w.surface or w) if d else w, "structure_mult", 1.0)
    if hash2(s, cx, cy) >= min(0.95, (CAVE_CHANCE if d else CHANCE) * (k if k > 0 else 0)):
        return None
    from ..v1042.temples import _clash
    old = w.__dict__.get("k43_old") or ()
    cand = []
    for n in range(12):
        x = cx * CELL + 9 + int(hash2(s + 11 + n, cx, cy) * (CELL - 18))
        y = cy * CELL + 9 + int(hash2(s + 41 + n, cx, cy) * (CELL - 18))
        b = S.biome_for(w, x, y, hash2(s + 3 + n, cx, cy))
        if b in D.CAMPS:
            cand.append((0 if b not in COMMON else 1, n, x, y, b))
    for _r, _n, x, y, b in sorted(cand)[:12 if d else 8]:         # küçük ve nadir biyomlar önce: onların kampı da bulunur
        sk = sketch(random.Random(int(hash2(s + 71, cx, cy) * 2 ** 31)), b)
        bb = sk.bbox()
        bb = (x + bb[0], y + bb[1], x + bb[2], y + bb[3])
        if old and any((qx, qy) in old for qy in range((bb[1] - OLD_PAD) >> 4, ((bb[3] + OLD_PAD) >> 4) + 1)
                       for qx in range((bb[0] - OLD_PAD) >> 4, ((bb[2] + OLD_PAD) >> 4) + 1)):
            return None                                       # gezilmiş yerde yeni kamp doğmaz, eski yapılar değişmez
        if (S.cave_ok if d else S.surface_ok)(w, bb) and not _clash(w, "camp43", bb):
            return S.make_plan(sk, x, y, b, D.CAMPS[b][0], "camp43")
    return None


def register():
    from .. import world as W
    from ..nature import NATURE
    if "camp43" in [q[0] for q in S.PROVIDERS]:
        return
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "camp_pieces.json")) as f:
        PIECES.update(json.load(f))
    S.NAMES.update(D.NAMES)
    S.DOES.update(D.DOES)
    S.HINT.update(D.HINT)
    S.DAILY.add("kazan43")
    for p in D.NAMES:
        k = "s42_" + p
        NATURE[k] = {"name": D.NAMES[p], "type": "s42", "hp": 99, "block": p not in D.SOFT}
        if p in ("k_lamp", "k_dome", "k_mine", "k_stew", "k_cryst"):
            NATURE[k]["light"] = 130.0 if p in ("k_lamp", "k_stew") else 80.0
            W.GLOW_KINDS.add(k)
        W.OBJ_SPECS[k] = {"hp": 99, "block": p not in D.SOFT}
    NATURE["treasure_x43"] = {"name": "Gömülü Hazine", "type": "treasure43", "hp": 3, "block": False}
    W.OBJ_SPECS["treasure_x43"] = {"hp": 3, "block": False}
    S.PROVIDERS.insert([q[0] for q in S.PROVIDERS].index("struct"), ("camp43", CELL, camp_plan))
    from .. import equipment as EQ
    for k, (nm, desc, price) in D.MAPS.items():
        EQ._reg_item(k, {"name": nm, "desc": desc, "cat": "resource", "stack": 1, "use": "map43", "value": price})
    ITEMS["ore_map"].update({"use": "map43", "desc": "Kullan: yakındaki zengin bir maden damarı haritana işlenir. Müzeye de bağışlanır."})
    from ..v1037.trade import MERCHANTS
    MERCHANTS["traveling"][1].extend(["treasure_map", "site_map43", "temple_map", "ore_map"])
    MERCHANTS["antique"][1].extend(["site_map43"])
    for t in S.LOOT:
        S.LOOT[t] = tuple(S.LOOT[t]) + (("site_map43", 1, 1),)


def roll_map(rng):
    h = rng.random() * sum(n for _k, n in D.MAP_ODDS)
    for k, n in D.MAP_ODDS:
        h -= n
        if h <= 0:
            return k
    return "site_map43"


# ====================================================================== hedef bulma
def _seen(g, layer):
    s = {(m["tx"], m["ty"]) for m in g.map_markers if m["layer"] == layer}
    for a in g.all_actors() if hasattr(g, "all_actors") else ():
        inv = getattr(a, "inventory", None) or getattr(g, "inventory", None)
        for q in inv.slots if inv is not None else ():
            if q and q[0] == "site_map43" and len(q) > 3 and q[3]:
                s.add(tuple(q[3].get("c", ())))
    return s


def _rings(cx, cy, n):
    yield cx, cy
    for r in range(1, n + 1):
        c = [(cx + i, cy + j) for i in range(-r, r + 1) for j in range(-r, r + 1) if max(abs(i), abs(j)) == r]
        c.sort(key=lambda q: (q[0] - cx) ** 2 + (q[1] - cy) ** 2)
        for q in c:
            yield q


def nearest_plan(g, name, rings, lo=0):
    w = g.world
    cs = next((c for n, c, _f in S.PROVIDERS if n == name), None)
    tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
    seen = _seen(g, getattr(g, "depth", 0))
    best = None
    for i, (cx, cy) in enumerate(_rings(tx // cs, ty // cs, rings)):
        r = max(abs(cx - tx // cs), abs(cy - ty // cs))
        if best is not None and r * cs > best[0] + cs:
            break
        p = S.plan(w, name, cx, cy)
        if p is None or tuple(p["c"]) in seen:
            continue
        q = math.hypot(p["c"][0] - tx, p["c"][1] - ty)
        if q >= lo and (best is None or q < best[0]):
            best = (q, p)
    return best[1] if best else None


def pick_site(g):
    """Yapı Haritası'nın göstereceği tek yer: (ad, tx, ty, katman)."""
    d = getattr(g, "depth", 0)
    w, rng = g.world, g.rng
    tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
    seen = _seen(g, d)
    h = rng.random()
    if d == 0 and h < 0.10:
        from ..villages import villages_near_tile
        v = [q for q in villages_near_tile(w, tx, ty, 2) if (q["cx"], q["cy"]) not in seen]
        if v:
            q = min(v, key=lambda q: (q["cx"] - tx) ** 2 + (q["cy"] - ty) ** 2)
            return "%s Köyü" % q.get("name", "Bilinmeyen"), q["cx"], q["cy"], d
    if d == 0 and h < 0.20:
        c = [q for q in w._site_points_near(tx, ty, 130) if (q[1], q[2]) not in seen and S._real(w, *q)]
        if c:
            _r, x, y = rng.choice(c)
            o = w.gen_object_kind(x, y, w.gen_tile(x, y))
            nm = {"cave_entrance": "Mağara Girişi", "mine_entrance": "Maden Girişi", "fire_shrine": "Ateş Sunağı", "dig_site": "Kazı Alanı"}.get(o)
            if nm:
                return nm, x, y, d
    if h < 0.40:
        p = nearest_plan(g, "camp43", 3, 20)
        if p:
            return p["name"], p["c"][0], p["c"][1], d
    if d == 0 and h < 0.50:
        p = nearest_plan(g, rng.choice(("giant", "water")), 2, 20)
        if p:
            return p["name"], p["c"][0], p["c"][1], d
    a0 = rng.random() * math.tau
    for i in range(60):
        r = 45 + i * 2.2
        x, y = int(tx + math.cos(a0 + i * 2.4) * r), int(ty + math.sin(a0 + i * 2.4) * r)
        p = S.plan(w, "struct", x // S.CELL, y // S.CELL)
        if p and tuple(p["c"]) not in seen:
            return p["name"], p["c"][0], p["c"][1], d
    p = S.nearest_unseen(g)
    return (p["name"], p["c"][0], p["c"][1], d) if p else None


def pick_treasure(g):
    """60-130 karo uzakta kazılabilir, boş bir kara karosu."""
    from ..biomes import LAND_WALK
    w, rng = g.world, g.rng
    tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
    if getattr(g, "depth", 0):
        return None
    for i in range(200):
        a, r = rng.random() * math.tau, rng.uniform(50, 120) + i * 0.4
        x, y = int(tx + math.cos(a) * r), int(ty + math.sin(a) * r)
        if all(w.gen_tile(x + dx, y + dy) in LAND_WALK for dx in (-1, 0, 1) for dy in (-1, 0, 1)) and S.at(w, x, y, 2) is None and \
                w.obj_at(x, y) is None and w.floor_at(x, y) is None:
            from ..villages import villages_near_tile
            if all(max(abs(v["cx"] - x), abs(v["cy"] - y)) > 24 for v in villages_near_tile(w, x, y, 1)):
                return x, y
    return None


def pick_vein(g):
    """(maden adı, tx, ty, katman): 40 karo çevrede en değerli büyük damar. Yüzeydeyken 1. katta ararsın."""
    from ..underground import ORES
    from ..biomes import LAND_WALK
    d = getattr(g, "depth", 0) or 1
    w = g.world if getattr(g, "depth", 0) else g.layer_world43(1)
    tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
    seen = {(m["tx"], m["ty"]) for m in g.map_markers if m["layer"] == d}
    best = None
    for cy in range(ty // 10 - 5, ty // 10 + 6):
        for cx in range(tx // 10 - 5, tx // 10 + 6):
            if hash2(w.c_vein, cx, cy) > min(0.6, 0.34 * getattr(w.surface, "ore_mult", 1.0)):
                continue
            ore = w._vein_ore(cx, cy)
            if ore is None:
                continue
            x, y = int(cx * 10 + hash2(w.c_vein + 2, cx, cy) * 10), int(cy * 10 + hash2(w.c_vein + 3, cx, cy) * 10)
            if any(abs(q[0] - x) <= 3 and abs(q[1] - y) <= 3 for q in seen):
                continue
            n = sum(w._vein(x + i, y + j) == ore and w.gen_object_kind(x + i, y + j, w.gen_tile(x + i, y + j)) is not None
                    for i in range(-3, 4) for j in range(-3, 4))
            v = {"Yaygın": 1, "Sıradan": 1, "Nadir": 2.2, "Destansı": 3.4, "Efsanevi": 4.5}.get(ORES[ore]["rarity"], 1.5) * (0.5 if ore == "coal" else 1)
            q = min(n, 12) * v - 0.05 * math.hypot(x - tx, y - ty)
            if n >= 3 and (best is None or q > best[0]):
                best = (q, ore, x, y)
    if best is None:
        return None
    return ORES[best[1]]["name"], best[2], best[3], d


def map_title(s):
    """Yuvadaki eşyanın adı; Yapı Haritası hangi yapıyı gösterdiğini adında taşır."""
    nm = ITEMS[s[0]]["name"]
    if s[0] == "site_map43" and len(s) > 3 and s[3] and s[3].get("t"):
        return "Harita: " + s[3]["t"]
    return nm


def assign_maps(g):
    """Çantaya yeni giren Yapı Haritası'na tek bir yapı seçer (saniyede en çok bir)."""
    for q in g.inventory.slots:
        if q and q[0] == "site_map43" and not (len(q) > 3 and q[3] and q[3].get("t")):
            r = pick_site(g)
            if r is None:
                return
            while len(q) < 4:
                q.append(None)
            q[3] = dict(q[3] or {}, t=r[0], c=[r[1], r[2]], l=r[3])
            g.msg("Bulduğun harita bir yer gösteriyor: %s" % r[0], 2.6)
            return


def use_map(g, i):
    """Haritayı okur; True dönerse harita tükenir."""
    s = g.inventory.slots[i]
    it = s[0]
    if it == "site_map43":
        assign_maps(g)
        m = s[3] if len(s) > 3 and s[3] else None
        if not m or not m.get("t"):
            g.msg("Bu haritadaki yer okunmuyor. Başka bir yerde yeniden dene.", 2.4)
            return False
        g.add_marker(m["t"], "map43", m["c"][0], m["c"][1], layer=m.get("l", 0))
        nm, c, ly = m["t"], m["c"], m.get("l", 0)
    elif it == "temple_map":
        if getattr(g, "depth", 0):
            g.msg("Tapınak Haritası yeryüzünde okunur.", 2.2)
            return False
        p = nearest_plan(g, "temple", 5)
        if p is None:
            g.msg("Yakınlarda bilmediğin bir tapınak yok.", 2.4)
            return False
        nm, c, ly = p["name"], p["c"], 0
        g.add_marker(nm, "s42_big", c[0], c[1], layer=0)
    elif it == "ore_map":
        r = pick_vein(g)
        if r is None:
            g.msg("Bu haritadaki damar bulunamadı. Madende yeniden dene.", 2.4)
            return False
        nm, c, ly = "Zengin damar: " + r[0], (r[1], r[2]), r[3]
        g.add_marker(nm, "vein43", c[0], c[1], layer=ly)
    else:
        c = pick_treasure(g)
        if c is None:
            g.msg("Hazine Haritası yeryüzünde okunur.", 2.2)
            return False
        nm, ly = "Gömülü hazine", 0
        g.add_marker(nm, "treasure43", c[0], c[1], layer=0)
        g.treasure43.append([c[0], c[1]])
    tx, ty = g.player.x / TILE, g.player.y / TILE
    dx, dy = c[0] - tx, c[1] - ty
    a = int(((math.degrees(math.atan2(dy, dx)) + 382.5) % 360) // 45)
    g.sound("discover")
    g.msg("%s haritana işlendi: %d kare %s%s." % (nm, math.hypot(dx, dy), ("doğuda", "kuzeydoğuda", "kuzeyde", "kuzeybatıda", "batıda",
          "güneybatıda", "güneyde", "güneydoğuda")[a % 8], "" if ly == getattr(g, "depth", 0) else ", %d. maden katında" % ly), 4.0)
    return True


# ====================================================================== oyun
def dig_treasure(g, obj, cx, cy):
    from ..items import tool_base
    ok = any(q and tool_base(q[0]) == "shovel" for q in list(g.inventory.slots) + list(getattr(g, "kit", {}).values()
             if isinstance(getattr(g, "kit", None), dict) else ()))
    if not ok and not getattr(g, "creative", False):
        g.msg("Kazmak için Kürek gerekli.", 1.8)
        return None
    g.player.action_cd = 0.4
    obj["hp"] -= 1
    g.hit_fx[obj["id"]] = 0.15
    g.sound("dig" if obj["hp"] else "open")
    g.burst(cx, cy, (0.5, 0.36, 0.24), 8)
    if obj["hp"] > 0:
        g.world.mark_changed(obj)
        return True
    c = [obj["tx"], obj["ty"]]
    g.world.remove_object(obj)
    g.treasure43 = [q for q in g.treasure43 if q != c]
    g.map_markers = [m for m in g.map_markers if not (m["kind"] == "treasure43" and [m["tx"], m["ty"]] == c)]
    out = {}
    for _ in range(5):
        i, a, z = D.TREASURE[g.rng.randrange(len(D.TREASURE))]
        out[i] = out.get(i, 0) + g.rng.randint(a, z)
    out["coin"] = out.get("coin", 0) + g.rng.randint(25, 60)
    g.drop_items(out, cx, cy)
    g.sound("discover")
    g.burst(cx, cy, (1.0, 0.85, 0.35), 20)
    g.msg("Gömülü sandığı çıkardın!", 3.0)
    g.stat_add("treasures43", 1)
    return True


def tick(g, dt):
    g._map43t = getattr(g, "_map43t", 0.0) - dt
    if g._map43t > 0:
        return
    g._map43t = 1.0
    for a in g.actors_here():
        with g.acting(a):
            assign_maps(g)
    if getattr(g, "depth", 0) == 0:
        for x, y in g.treasure43:
            if (x >> 4, y >> 4) in g.world.chunks and g.world.obj_at(x, y) is None:
                g.world.place("treasure_x43", x, y)


def install(Game):
    register()
    from .. import map_markers as MM
    from ..world import World
    MM.wild_camps_near = lambda *a, **k: []                     # eski görünmez kampların yerini gerçek kamplar aldı
    MM.STYLES["map43"] = {"name": "Haritadaki Yer", "color": (1.0, 0.85, 0.4, 1), "icon": "house"}
    _init, _save = World.__init__, World.to_save

    def __init__(self, seed, gen_version=None, scarcity=0.0, saved=None, opts=None):
        sv = saved or {}
        self.k43_old = {tuple(c) for c in (sv["k43_old"] if "k43_old" in sv else sv.get("explored", []))}
        _init(self, seed, gen_version, scarcity, saved, opts)

    def to_save(self):
        d = _save(self)
        d["k43_old"] = sorted(list(c) for c in self.k43_old)
        return d
    World.__init__, World.to_save = __init__, to_save

    def layer_world43(self, d):
        """Haritanın baktığı maden katı; oyuncu orada değilken de okunur (dünyaya dokunmaz)."""
        return self.get_layer(d)
    Game.layer_world43 = layer_world43

    def _site_kazan43(self, obj, k, p, cx, cy):
        q = self.player
        if self.rules.get("needs"):
            q.hunger = min(100.0, q.hunger + 35)
            q.thirst = min(100.0, q.thirst + 15)
        self.sound("eat")
        self.msg("Kazandaki çorbadan içtin.", 2.0)
        return True

    def _site_erzak43(self, obj, k, p, cx, cy):
        i, a, z = self.rng.choice(D.SMALL.get(k, D.SMALL["k_pack"]))
        self.drop_items({i: self.rng.randint(a, z)}, cx, cy - 14)
        self.sound("gather")
        return True

    def _site_kamp43(self, obj, k, p, cx, cy):
        b = obj["data"].get("b")
        out = {i: n for i, n in D.CAMPS.get(b, ("", "", (), {}))[3].items() if i in ITEMS}
        for _ in range(2):
            i, a, z = D.LOOT[self.rng.randrange(len(D.LOOT))]
            out[i] = out.get(i, 0) + self.rng.randint(a, z)
        if self.rng.random() < 0.55:
            out[roll_map(self.rng)] = 1
        self.drop_items(out, cx, cy - 14)
        self.sound("open")
        self.burst(cx, cy, (0.95, 0.85, 0.4), 8)
        self.stat_add("wild_camps", 1)
        return True
    Game._site_kazan43, Game._site_erzak43, Game._site_kamp43 = _site_kazan43, _site_erzak43, _site_kamp43

    _nat = Game._interact_nature

    def _interact_nature(self, obj, spec, cx, cy):
        if spec.get("type") == "treasure43":
            return dig_treasure(self, obj, cx, cy)
        return _nat(self, obj, spec, cx, cy)
    Game._interact_nature = _interact_nature
    _oc = Game._open_container

    def _open_container(self, obj):                              # eski sandıklardan harita
        r = _oc(self, obj)
        if self.rng.random() < 0.18 and obj["kind"] == "old_chest" and not obj["data"].get("map43"):
            obj["data"]["map43"] = 1
            self.drop_items({roll_map(self.rng): 1}, (obj["tx"] + 0.5) * TILE, obj["ty"] * TILE - 10)
        return r
    Game._open_container = _open_container
    _us = Game.use_selected

    def use_selected(self):
        if ITEMS.get(self.selected_item() or "", {}).get("use") == "map43" and not getattr(self, "ghost", False):
            i = self.hotbar_index
            if use_map(self, i):
                self.inventory.remove_from_slot(i, 1)
            return
        return _us(self)
    Game.use_selected = use_selected
    _ca = Game.context_action

    def context_action(self):
        if ITEMS.get(self.selected_item() or "", {}).get("use") == "map43" and not self.dead:
            return "use"
        o = self.find_target_object() if not self.dead else None
        if o is not None and o["kind"] == "treasure_x43":
            return "interact"
        return _ca(self)
    Game.context_action = context_action
    _um = Game._update_mechanics

    def _update_mechanics(self, dt):
        _um(self, dt)
        tick(self, dt)
    Game._update_mechanics = _update_mechanics
    _ts, _fs = Game._to_save, Game.from_save.__func__

    def _to_save(self):
        d = _ts(self)
        d["treasure43"] = [list(q) for q in self.treasure43]
        return d

    def from_save(cls, d, *a, **k):
        g = _fs(cls, d, *a, **k)
        g.treasure43 = [list(q) for q in d.get("treasure43", [])]
        return g
    Game._to_save, Game.from_save = _to_save, classmethod(from_save)
    Game.treasure43 = property(lambda self: self.__dict__.setdefault("_tr43", []),
                               lambda self, v: self.__dict__.__setitem__("_tr43", v))
