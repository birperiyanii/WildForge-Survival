"""1.0.0.4.3 çiftçilik, mutfak, arıcılık, korkuluk, zararlılar ve yemek bozulması (veri: farm_data.py). Saf Python.

* 20 yeni ekin ve tohumu; 4 meyve ağacı (balta tutmadan dokununca meyvesi toplanır, ağaç kesilmez).
* Mutfak Tezgâhı pişmeden yapılanları, Kurutma Askısı ve Tütsüleme Dolabı bozulmayan yiyecekleri yapar.
* Baharat: Kullan → sonraki yemek o baharatın etkisini de verir.
* Arı Kovanı çevresinde çiçek varsa bal ve balmumu biriktirir, yakındaki ekinleri hızlandırır; kışın uyur.
* t_pests: karga ve tavşan korumasız ekini yer. t_spoil: yiyecek her oyun günü bozulabilir."""

import math

from ..config import DAY_LENGTH, TILE
from ..items import ITEMS
from . import farm_data as FD
from .farm_data import CROPS43, DISHES43, FRUIT_TREES, FRUITS43, OBJECTS43, ROTTEN, SPICE

SHELF = {}                                      # eşya → ömür (gün)
SEASON_TR = {"spring": "İlkbahar", "summer": "Yaz", "autumn": "Sonbahar", "winter": "Kış"}
FLOWERS = {"flower_red", "flower_yellow", "flower_blue", "lily", "mountain_flower", "desert_flower", "volcanic_flower", "autumn_flower",
           "tropical_flower", "sky_bloom", "lotus", "edelweiss", "jungle_orchid", "ember_bloom", "flower_pot", "cherry_tree",
           "pond_rose_lotus", "pond_violet_lily", "pond_ruby_bell"}
PESTS = ("rabbit", "crow")
LOOT_SEEDS = tuple("seed_" + k for k in CROPS43)
HIVE_FULL = 3


def on(g, key):
    return bool((getattr(g, "rules", None) or {}).get(key, True))


def register():
    from .. import equipment as EQ, npcs, world as W, market
    from ..farming import CROPS
    from ..recipes import RECIPES, STATIONS
    from ..nature import NATURE
    from ..biomes import BIOMES, GRASS, FOREST, MOSS, MEADOW, DRY, SAND, MUD, LEAVES, JUNGLE
    from ..v1037.ecology import _cum
    from . import woods43 as WO, woods_data as WD
    if "pepper" in ITEMS:
        return
    P = npcs.PRICE
    for k, (nm, typ, seasons, climates, days, (lo, hi), regrow, food, water, val, look) in CROPS43.items():
        CROPS[k] = {"name": nm, "seasons": seasons, "climates": climates, "days": days, "yield": (k, lo, hi), "color": look[2]}
        if regrow:
            CROPS[k]["regrow"] = regrow
        d = {"name": nm, "stack": 30, "value": val, "crop_item": True}
        if typ == "spice":
            fx = SPICE[k]
            d.update({"cat": "resource", "sub": "spice", "use": "spice", "material": True,
                      "desc": "Baharat. Kullan: sonraki yemeğin %s de verir." % fx[3]})
        elif food:
            d.update({"cat": "food", "food": food, "water": water, "nutr": food + 2,
                      "desc": "%s tohumundan yetişir." % nm})
        else:
            d.update({"cat": "resource", "material": True, "desc": "Yağı çıkarılır; kovana yakın ekersen arılar sever."})
        EQ._reg_item(k, d)
        EQ._reg_item("seed_" + k, {"name": "%s Tohumu" % nm, "cat": "resource", "stack": 50, "seed": k, "value": 1 if val < 15 else 6,
                                   "desc": "Sürülmüş tarlaya ek (tohumu seç, tarlaya bakıp Kullan). Mevsim: %s."
                                   % ", ".join(SEASON_TR[s] for s in seasons)})
        P.setdefault(k, val)
        P.setdefault("seed_" + k, 2 if val < 15 else 8)
    for k, (nm, food, water, val, desc) in FRUITS43.items():
        EQ._reg_item(k, {"name": nm, "cat": "food", "stack": 20, "food": food, "water": water, "nutr": food + 2, "value": val, "desc": desc})
        P.setdefault(k, val)
    # her meyve ve sebzenin tohumu kendisinden de çıkarılır
    for c, spec in list(CROPS.items()):
        out = spec["yield"][0]
        EQ._reg_recipe("seed43_" + c, "seed_" + c, {out: 1}, None, 0.8, 2 if spec.get("regrow") else 1)
    EQ._reg_item(ROTTEN, {"name": "Çürük Yiyecek", "cat": "resource", "stack": 50, "value": 0,
                          "desc": "Yenmez. Kompost Kutusu'nda gübreye dönüşür."})
    EQ._reg_item("any_fruit43", {"name": "Herhangi bir meyve", "cat": "resource", "stack": 1, "hidden": True,
                                 "desc": "Tariflerde herhangi bir meyve kullanılabilir.",
                                 "group": ["apple", "orange", "cherry", "strawberry", "raspberry", "blueberry", "berry", "grape", "banana",
                                           "tropical_fruit", "melon", "pineapple", "winter_berry"]})
    EQ._reg_item("any_waste43", {"name": "Çürük, yaprak ya da lif", "cat": "resource", "stack": 1, "hidden": True,
                                 "desc": "Kompost Kutusu'na atılabilen artıklar.", "group": [ROTTEN, "dry_leaves", "fiber"]})
    for k, (nm, food, water, st, needs, n, t, buff, _life, desc) in DISHES43.items():
        drink = not food and water > 0
        d = {"name": nm, "cat": "drink" if drink else "food" if food else "resource", "stack": 10, "value": max(4, (food + max(0, water)) // 3),
             "desc": desc, "dish": True}
        if food:
            d.update({"food": food, "nutr": food - 4})
        if water:
            d["water"] = water
        if not food and not water:
            d["material"] = True
        if buff:
            d["buff"] = buff
        if "bowl_milk" in needs or "bowl_water" in needs or "boiled_water" in needs or "wooden_bowl" in needs:
            if k != "pickles":
                d["returns"] = "wooden_bowl"
        EQ._reg_item(k, d)
        EQ._reg_recipe("d43_" + k, k, needs, st, float(min(t, 8) if st in (FD.DRY, FD.SMOKE) else t), n)
        P.setdefault(k, d["value"])
    for sid, (nm, desc, needs, st) in OBJECTS43.items():
        station = sid in (FD.K, FD.DRY, FD.SMOKE, "compost_bin")
        d = {"name": nm, "cat": "placeable", "stack": 2 if station else 5, "place": sid, "desc": desc, "value": 12}
        if station:
            d["sub"] = "station"
            STATIONS[sid] = {"name": nm, "object": sid, "range": 2.5}
            EQ.STATION_DEFS.setdefault(sid, (nm, desc))
        EQ._reg_item(sid, d)
        EQ._reg_recipe("st_" + sid if station else sid, sid, needs, st, 4.0)
        W.OBJ_SPECS.setdefault(sid, {"hp": 8, "block": True})
        W.STRUCTURES.add(sid)
        if isinstance(W.FLIP_ROTATABLE, set):
            W.FLIP_ROTATABLE.add(sid)
    EQ._reg_recipe("compost43", "compost", {"any_waste43": 4}, "compost_bin", 4.0, 2)
    for r in RECIPES:
        o = r["out"]
        if o in FD.MOVED and r.get("station") != FD.MOVED[o]:
            r["station"] = FD.MOVED[o]
    # meyve ağaçları
    soil = {GRASS, FOREST, MOSS, MEADOW, DRY, SAND, MUD, LEAVES, JUNGLE}
    for k, (nm, fruit, sap_nm, _grow, every, n, _s, _c) in FRUIT_TREES.items():
        iid = "sap_" + fruit
        NATURE[k] = {"name": nm, "type": "tree", "hp": 6, "block": True, "regrow": 900.0, "drops": {"wood": 4, "leaves": 1}
                     if "leaves" in ITEMS else {"wood": 4}}
        W.OBJ_SPECS.setdefault(k, {"hp": 6, "block": True})
        W.REGROW.setdefault(k, _grow * DAY_LENGTH)
        W.TREE_KINDS.add(k)
        EQ._reg_item(iid, {"name": sap_nm, "cat": "placeable", "sub": "seed", "stack": 30, "place": iid, "value": 12,
                           "desc": "Toprağa dik: %s olur. Meyvesini dokunarak toplarsın, ağaç kesilmez." % nm})
        W.OBJ_SPECS[iid] = {"hp": 1, "block": False}
        WD.SAPLINGS[k] = (iid, sap_nm)
        WO.SAP_TREE[iid] = k
        EQ._reg_recipe("sap43_" + fruit, iid, {fruit: 3, "compost": 1}, None, 1.5, 1)
        P.setdefault(iid, 12)
    for k, bs in FD.TREE_BIOMES.items():
        for bid, p in bs.items():
            b = BIOMES.get(bid)
            if b is None:
                continue
            f = {t: list(r) for t, r in (b.get("flora43") or b.get("flora13") or b["flora"]).items()}
            for t in f:
                if t in soil:
                    f[t].append((k, p))
            b["flora43"] = f
            b["_flora_cum43"] = _cum(f)
    F = npcs.PROFS
    F["farmer"]["sells"] += [("seed_pepper", 4, 1), ("seed_cucumber", 4, 1), ("seed_lettuce", 4, 1), ("seed_eggplant", 4, 2),
                             ("seed_cabbage", 4, 2), ("seed_garlic", 4, 1), ("seed_sunflower", 4, 2), ("seed_mint", 3, 2),
                             ("sap_apple", 1, 2), ("sap_lemon", 1, 3), ("sap_orange", 1, 3), ("sap_olive", 1, 3), ("honey", 2, 2)]
    F["farmer"]["buys"] += list(CROPS43) + list(FRUITS43)
    F["cook"]["sells"] += [("seed_thyme", 3, 1), ("seed_basil", 3, 1), ("seed_cumin", 3, 2), ("seed_black_pepper", 3, 2),
                           ("seed_saffron", 2, 3), ("plant_oil", 2, 1)]
    F["cook"]["buys"] += [k for k in CROPS43] + list(DISHES43)
    market.CATALOG += [("seed_" + k, 4, 9, "Tohum") for k in ("pepper", "cucumber", "lettuce", "raspberry", "sunflower", "mint")] + \
        [("sap_apple", 1, 20, "Tohum")]
    for days, ids in FD.SPOIL.items():
        for i in ids:
            if i in ITEMS:
                SHELF[i] = days
    for i in ITEMS:
        if i.startswith("fish_") and i != "fish_bait" and ITEMS[i].get("fish"):
            SHELF[i] = 4
    for k, v in DISHES43.items():
        if v[8]:
            SHELF[k] = v[8] * 2 + 2


# ---------------------------------------------------------------- bozulma
def shelf(iid):
    return SHELF.get(iid)


def cold_place(g):
    """Soğukta yiyecek yarı hızda bozulur."""
    try:
        return g.climate() == "cold" or (g.climate() != "hot" and g.season == "winter")
    except Exception:
        return False


def spoil_slots(slots, days, rng, k=1.0):
    """Yuvalardaki yiyeceği bozar → çürüyen toplam. Yuvada kalan yer çürük yiyeceğe döner."""
    lost = 0
    for i, s in enumerate(slots):
        if not s or len(s) > 2 and ITEMS[s[0]].get("durability"):
            continue
        life = SHELF.get(s[0])
        if not life:
            continue
        p = 1.0 - (1.0 - 1.0 / life) ** (days * k)
        n = sum(1 for _ in range(int(s[1])) if rng.random() < p)
        if not n:
            continue
        lost += n
        if n >= s[1]:
            slots[i] = [ROTTEN, n]
        else:
            s[1] -= n
    return lost


def rot_into(inv_slots, had, lost):
    """spoil_slots'tan sonra yığından eksilen çürükleri boş yuvaya ya da var olan çürük yığınına koyar."""
    now = sum(s[1] for s in inv_slots if s and s[0] == ROTTEN)
    left = had + lost - now
    if left <= 0:
        return
    for s in inv_slots:
        if s and s[0] == ROTTEN and s[1] < 50:
            k = min(left, 50 - s[1])
            s[1] += k
            left -= k
        if left <= 0:
            return
    for i, s in enumerate(inv_slots):
        if s is None and left > 0:
            inv_slots[i] = [ROTTEN, min(50, left)]
            left -= inv_slots[i][1]


def _rot(slots, days, rng, k):
    had = sum(s[1] for s in slots if s and s[0] == ROTTEN)
    lost = spoil_slots(slots, days, rng, k)
    if lost:
        rot_into(slots, had, lost)
    return lost


def spoil_tick(g):
    """Oyun günü değişince: oyuncu çantaları ve gezilen sandıklar (sandık içi yarı hız)."""
    day = int(g.day)
    k = 0.5 if cold_place(g) else 1.0
    last = g.__dict__.get("spoil43")
    if last is None:
        g.spoil43 = last = day
    if on(g, "t_spoil") and not g.rules.get("creative"):
        if day > last:
            days = min(10, day - last)
            for a in g.all_actors():
                with g.acting(a):
                    inv = g.inventory
                    lost = _rot(inv.slots, days, g.rng, k)
                    for s in inv.slots:
                        if s and len(s) > 3 and isinstance(s[3], dict) and s[3].get("storage"):
                            lost += _rot(s[3]["storage"], days, g.rng, k)
                    if lost:
                        inv._changed()
                        g.msg("Çantandaki %d yiyecek çürüdü." % lost, 3.0)
            for v in getattr(g, "bond43", {}).values():
                _rot(v, days, g.rng, 0.5)
        for o in list(g.world.objects.values()):
            it = o["data"].get("items") if isinstance(o.get("data"), dict) else None
            if not isinstance(it, list) or not it:
                continue
            if o["kind"] == "icebox43" or any(s and s[0] == "night_ice" for s in it):         # Gece Buzu olan sandıkta yiyecek bozulmaz
                o["data"]["sp43"] = day
                continue
            sp = o["data"].get("sp43")
            if sp is None or sp > day:
                if any(s and s[0] in SHELF for s in it):
                    o["data"]["sp43"] = day
                continue
            if day > sp:
                o["data"]["sp43"] = day
                if _rot(it, min(20, day - sp), g.rng, 0.5 * k):
                    g.world.mark_changed(o)
    g.spoil43 = day


# ---------------------------------------------------------------- kovan, korkuluk, zararlılar
def around(w, tx, ty, r, kinds):
    r2 = r * r
    for y in range(ty - r, ty + r + 1):
        for x in range(tx - r, tx + r + 1):
            if (x - tx) ** 2 + (y - ty) ** 2 <= r2:
                o = w.obj_at(x, y)
                if o is not None and o["kind"] in kinds:
                    yield o


def flowers_near(w, tx, ty):
    n = sum(1 for _ in around(w, tx, ty, FD.HIVE_R, FLOWERS))
    for y in range(ty - FD.HIVE_R, ty + FD.HIVE_R + 1):
        for x in range(tx - FD.HIVE_R, tx + FD.HIVE_R + 1):
            f = w.floor_at(x, y)
            if f is not None and f["kind"] == "farmland" and f["data"].get("crop") == "sunflower":
                n += 1
    return n


def objs(g, kind):
    """Yüklü bölümlerdeki o türden nesneler (2 saniyede bir tazelenir)."""
    c = g.__dict__.setdefault("_farm43", {})
    if c.get("t", -9) + 2.0 < g.play_time or c.get("t", -9) > g.play_time or c.get("w") is not g.world:
        c.clear()
        c.update({"t": g.play_time, "w": g.world, "beehive": [], "scarecrow": []})
        for o in g.world.objects.values():
            if o["kind"] in c:
                c[o["kind"]].append(o)
    return c[kind]


def guarded(g, tx, ty):
    return any((o["tx"] - tx) ** 2 + (o["ty"] - ty) ** 2 <= FD.SCARE_R ** 2 for o in objs(g, "scarecrow"))


def hive_boost(g, tx, ty):
    if g.season == "winter":
        return 1.0
    return FD.HIVE_BOOST if any((o["tx"] - tx) ** 2 + (o["ty"] - ty) ** 2 <= FD.HIVE_R ** 2 for o in objs(g, "beehive")) else 1.0


def hive_tick(g):
    """Kovan: çevrede en az 2 çiçek varken her oyun günü 1 petek (en çok 3) dolar. Kışın durur."""
    now = g.play_time
    for o in objs(g, "beehive"):
        d = o["data"]
        el = max(0.0, now - d.get("t", now))
        d["t"] = now
        if g.season == "winter" or d.get("n", 0) >= HIVE_FULL:
            continue
        if d.get("ft", -99) + 20.0 < now or d.get("ft", 0) > now:
            d["ft"], d["fl"] = now, flowers_near(g.world, o["tx"], o["ty"])
        if d.get("fl", 0) < 2:
            continue
        d["g"] = d.get("g", 0.0) + el / (FD.HIVE_DAYS * DAY_LENGTH) * min(1.5, 0.7 + d["fl"] * 0.1)
        if d["g"] >= 1.0:
            d["g"] = 0.0
            d["n"] = d.get("n", 0) + 1
            g.world.mark_changed(o)


def calm_bees(g, obj):
    if g.selected_item() in ("torch", "miner_lantern") or g.near_kind("campfire", 3.5) or g.near_kind("torch", 3.5):
        return True
    return False


def take_honey(g, obj):
    d = obj["data"]
    n = d.get("n", 0)
    if n <= 0:
        if g.season == "winter":
            g.msg("Arılar kış uykusunda. İlkbaharda yine bal yapar.", 2.5)
        elif d.get("fl", 0) < 2:
            g.msg("Çevrede en az 2 çiçek olmalı. Kovanın yanına çiçek ek ya da saksı koy.", 3.0)
        else:
            g.msg("Bal henüz hazır değil.", 1.8)
        return
    d["n"] = 0
    g.world.mark_changed(obj)
    g.give({"honey": n, "beeswax": 1 + n // 2}, (obj["tx"] + .5) * TILE, (obj["ty"] + .5) * TILE)
    g.sound("gather")
    g.stat_add("honey", n)
    if not calm_bees(g, obj):
        g.player.damage(3, "Arı sokması")
        g.sound("sfx_bees43")
        g.msg("Arılar soktu! Elinde meşale varken ya da ateş yanındayken sokmazlar.", 3.0)


def pest_tick(g, dt):
    """Karga ve tavşan korumasız, filizi geçmiş ekine yönelir ve yer."""
    c = g.__dict__.setdefault("_pest43", {"n": 60.0, "goal": {}})
    c["goal"] = {}
    if not on(g, "t_pests") or g.rules.get("creative") or getattr(g, "depth", 0) > 0:
        return
    w, p = g.world, g.player
    crops = [o for o in w.objects.values() if o["kind"] == "farmland" and o["data"].get("crop") and o["data"].get("g", 0) >= 0.4
             and w.roof_at(o["tx"], o["ty"]) is None and abs(o["tx"] * TILE - p.x) < 900 and abs(o["ty"] * TILE - p.y) < 900]
    if not crops:
        return
    free = [o for o in crops if not guarded(g, o["tx"], o["ty"])]
    near = [a for a in g.animals.animals if a.kind in PESTS and a.alive and not a.pet]
    for a in near:
        if guarded(g, int(a.x // TILE), int(a.y // TILE)):
            continue
        best, bd = None, (FD.PEST_R * TILE) ** 2
        for o in free:
            q = ((o["tx"] + .5) * TILE - a.x) ** 2 + ((o["ty"] + .5) * TILE - a.y) ** 2
            if q < bd:
                best, bd = o, q
        if best is None:
            continue
        c["goal"][a.uid] = ((best["tx"] + .5) * TILE, (best["ty"] + .5) * TILE)
        if bd < 26 ** 2 and a.state != "flee":
            d = best["data"]
            d["g"] = max(0.0, d["g"] - 0.12)
            a.hunger = min(100.0, getattr(a, "hunger", 50) + 10)
            g.sound("gather")
            if g.play_time - c.get("msg", -99) > 40:
                c["msg"] = g.play_time
                g.msg("%s ekinlerini yiyor! Korkuluk kuş ve tavşanları uzak tutar." % a.spec["name"], 3.0)
            if d["g"] < 0.15:
                d.update({"crop": None, "g": 0.0, "sick": False})
            w.mark_changed(best)
    # çevrede zararlı yoksa ara sıra bir tane gelir
    c["n"] -= dt
    if c["n"] <= 0 and len(free) >= 3:
        c["n"] = g.rng.uniform(150.0, 300.0)
        if len(near) < 2 and not g.is_night():
            o = g.rng.choice(free)
            for _ in range(12):
                a = g.rng.uniform(0, math.tau)
                tx, ty = o["tx"] + int(math.cos(a) * 8), o["ty"] + int(math.sin(a) * 8)
                if w.obj_at(tx, ty) is None and w.floor_at(tx, ty) is None:
                    g.animals.spawn_at(g.rng.choice(PESTS), tx, ty, 120)
                    break


# ---------------------------------------------------------------- meyve ağacı
def pick_fruit(g, obj):
    """Meyveli ağaçtan toplar; ağaç kalır."""
    nm, fruit, _s, _grow, every, (lo, hi), seasons, _c = FRUIT_TREES[obj["kind"]]
    if obj.get("state") == "bare":
        due = next((e[0] for e in g.world.regrow if e[1] == obj["id"]), None)
        m = max(1, round((due - g.play_time) / DAY_LENGTH)) if due else 1
        g.msg("%s yeniden meyve verecek (~%d gün). Kesmek için baltanı eline al." % (nm, m), 2.5)
        return
    if g.give({fruit: g.rng.randint(lo, hi)}, (obj["tx"] + .5) * TILE, (obj["ty"] + .5) * TILE):
        obj["state"] = "bare"
        g.world.mark_changed(obj)
        k = 1.0 if g.season in seasons else 2.0
        g.world.schedule(g.play_time, every * DAY_LENGTH * k, obj["id"], "fruit43")
        g.sound("gather")
        g.stat_add("harvested", 1)
        g.quest_event("harvest", fruit, 1)


def install(Game):
    register()
    from .. import game_state as GS
    from ..entities import AnimalManager as AM
    from ..items import tool_base
    from ..world import World
    GS.COOK_STATIONS = tuple(GS.COOK_STATIONS) + (FD.SMOKE,)
    _uf = Game.update_farming

    def update_farming(self, dt):
        due = self._farm_t + dt >= 2.0
        r = _uf(self, dt)
        if due:
            spoil_tick(self)
            if getattr(self, "depth", 0) == 0:
                hive_tick(self)
                pest_tick(self, 2.0)
        return r
    Game.update_farming = update_farming
    _fit = Game.crop_fit

    def crop_fit(self, crop, obj):
        k, why = _fit(self, crop, obj)
        return (k * hive_boost(self, obj["tx"], obj["ty"]) if k > 0 else k), why
    Game.crop_fit = crop_fit
    _calm = AM._calm

    def calm(self, a, dt):
        goal = (self.game.__dict__.get("_pest43") or {}).get("goal", {}).get(a.uid) if a.kind in PESTS else None
        if goal and not a.sleep and a.hidden <= 0:
            dx, dy = goal[0] - a.x, goal[1] - a.y
            if dx * dx + dy * dy > 18 ** 2:
                a.state = "walk"
                self._set_vel(a, dx, dy, a.spec["speed"])
            else:
                a.state = "eat"
                a.vx = a.vy = 0.0
            return
        return _calm(self, a, dt)
    AM._calm = calm
    _ur = World.update_regrowth

    def update_regrowth(self, now, occupied):
        due = [e for e in self.regrow if e[2] == "fruit43" and e[0] <= now]
        if due:
            self.regrow = [e for e in self.regrow if e not in due]
            for e in due:
                o = self.objects.get(e[1])
                if o is not None and o["kind"] in FRUIT_TREES:
                    o["state"] = ""
                    self.mark_changed(o)
        return _ur(self, now, occupied)
    World.update_regrowth = update_regrowth
    _io = Game._interact_object

    def _interact_object(self, obj):
        k = obj["kind"]
        if k in FRUIT_TREES and ITEMS.get(self.selected_item() or "", {}).get("tool") != "axe":
            return pick_fruit(self, obj)
        if k == "beehive" and ITEMS.get(self.selected_item() or "", {}).get("sub") != "hammer":
            return take_honey(self, obj)
        if k == "scarecrow" and self._demolish_tool() is None:
            self.msg("Korkuluk %d kare çevresini kuşlardan koruyor. Sökmek için baltanı ya da çekicini eline al." % FD.SCARE_R, 2.2)
            return None
        grass = k == "tall_grass"
        r = _io(self, obj)
        if grass and self.world.objects.get(obj["id"]) is None and self.rng.random() < 0.08:
            pool = [s for s in LOOT_SEEDS if self.season in CROPS43[s[5:]][2] and self.climate() in CROPS43[s[5:]][3]
                    and s != "seed_saffron"]
            if pool:
                s = self.rng.choice(pool)
                self.give({s: 1}, (obj["tx"] + .5) * TILE, (obj["ty"] + .5) * TILE)
        return r
    Game._interact_object = _interact_object
    _us = Game.use_selected

    def use_selected(self):
        it = self.selected_item()
        if it in SPICE and not getattr(self, "ghost", False) and not self.fishing:
            if getattr(self.player, "spice43", None) == it:
                self.msg("%s zaten hazır: sıradaki yemeğine katılacak." % ITEMS[it]["name"], 2.0)
                return
            self.player.spice43 = it
            self.inventory.remove_from_slot(self.hotbar_index, 1)
            self.sound("gather")
            self.msg("%s hazır: sıradaki yemeğin %s de verecek." % (ITEMS[it]["name"], SPICE[it][3]), 2.5)
            return
        return _us(self)
    Game.use_selected = use_selected
    _wu = Game.would_use_now

    def would_use_now(self, it, info=None):
        return True if it in SPICE else _wu(self, it, info)
    Game.would_use_now = would_use_now
    _eat = Game.eat

    def eat(self, slot_idx):
        s = self.inventory.slots[slot_idx]
        iid = s[0] if s else None
        r = _eat(self, slot_idx)
        sp = getattr(self.player, "spice43", None)
        if r and sp and ITEMS.get(iid, {}).get("dish"):
            k, v, dur, txt = SPICE[sp]
            old = self.buffs.get(k)
            self.buffs[k] = [max(v, old[0]) if old else v, float(dur)]
            self.player.spice43 = None
            self.msg("%s katıldı: %s" % (ITEMS[sp]["name"], txt), 2.5)
        return r
    Game.eat = eat
    _ts, _fs = Game._to_save, Game.from_save.__func__

    def _to_save(self, *a, **k):
        d = _ts(self, *a, **k)
        d["spoil43"] = self.__dict__.get("spoil43")
        return d
    Game._to_save = _to_save

    def from_save(cls, data, *a, **k):
        g = _fs(cls, data, *a, **k)
        g.spoil43 = data.get("spoil43")
        return g
    Game.from_save = classmethod(from_save)
